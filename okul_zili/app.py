"""Programın giriş noktası: ayarları yükler, zamanlayıcıyı ve pencereyi başlatır."""

import logging
import logging.handlers
import os
import shutil
import sys
import threading
import time

import customtkinter as ctk

from . import APP_NAME, __version__, autostart, ceremony, clock, config, history, meb_takvim, paths, rotation, schedule, sounds, system, updater
from .audio import Player
from .config import BELL_NAMES, ring_seconds
from .scheduler import BellScheduler
from .schedule import BellEvent

log = logging.getLogger("okul_zili")


def _setup_logging():
    handler = logging.handlers.RotatingFileHandler(paths.log_file(), maxBytes=512_000, backupCount=2,
                                                   encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s  %(levelname)-7s  %(message)s", "%d.%m.%Y %H:%M:%S"))
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(handler)
    if sys.stderr is not None:
        root.addHandler(logging.StreamHandler())


def _remove_old_builtin_sounds():
    """Eski sürümlerin ürettiği hazır ses dosyalarını siler (artık kütüphane kullanılıyor)."""
    old = paths.data_dir() / "hazir_sesler"
    if old.exists():
        shutil.rmtree(old, ignore_errors=True)
        log.info("Eski hazır ses dosyaları silindi")


class App:
    def __init__(self):
        self.cfg = config.load()
        if autostart.supported():
            # Kurulum programı da otomatik başlatmayı açıp kapatabilir; kayıt defteri esas alınır.
            self.cfg["autostart"] = autostart.is_enabled()
        # Saat kaynağı ilk iş ayarlanır: aşağıdaki tarih hesapları (değişen ses) da onu kullansın.
        if not self.cfg.get("level"):
            self.cfg["level"] = "basit"    # sorulmaz; Ayarlar'ın üstünden değiştirilebilir
        self.clock = system.ClockMonitor(network_time=lambda: self.cfg.get("use_network_time", False),
                                         first_delay=3 if self.cfg.get("use_network_time") else 20)
        clock.configure(self.cfg.get("use_network_time", False), on_jump=self.clock.check_now)
        if rotation.update_all(self.cfg):
            self._save_quietly()
        self._rotation_checked = None
        self.now_playing = ""
        self.player = Player(lambda: self.cfg, on_state=self._on_player_state)
        self.player.on_ceremony_end = self._on_ceremony_end
        self.history = history.History()
        self.player.on_event_end = self._on_event_end
        self._manual_records = {}      # elle çalınan zil (id(event)) -> geçmiş kaydı
        self._ceremony_record = None
        self.scheduler = BellScheduler(lambda: self.cfg, self.player, history=self.history)
        self.window = None
        self.tray = None
        self.volume = system.VolumeMonitor()
        self.updates = updater.UpdateChecker(lambda: self.cfg.get("check_updates", True))
        self.calendar = meb_takvim.CalendarUpdater()
        self._calendar_checked = None
        if self.cfg.get("watchdog", True) != system.watchdog_installed():
            threading.Thread(target=system.set_watchdog, args=(self.cfg.get("watchdog", True),), daemon=True).start()
        elif self.cfg.get("watchdog", True) and system.watchdog_supported() and \
                (system.IS_LINUX or "--oz-watchdog" not in sys.argv):
            # Program dosyası taşınmış ya da güncellenmiş olabilir: bekçi yeni yolu kullansın. Windows'ta
            # bekçinin açtığı program görevin içinde çalışır; görev o sırada yeniden kurulmaz.
            threading.Thread(target=system.refresh_watchdog, daemon=True).start()
        if self.cfg.get("autostart"):
            autostart.refresh()   # otomatik başlatma kaydı programın güncel yolunu göstersin

    def _save_quietly(self):
        try:
            config.save(self.cfg)
        except OSError as exc:
            log.error("Ayarlar kaydedilemedi: %s", exc)

    def check_rotation(self, now):
        """Yeni gün/hafta/ay başladıysa değişen zil seslerinden yenisini seçer (ana ekran her saniye çağırır)."""
        minute = now.replace(second=0, microsecond=0)
        if minute == self._rotation_checked:
            return
        self._rotation_checked = minute
        before = {k: rotation.effective_sound(b) for k, b in self.cfg["bells"].items()}
        if rotation.update_all(self.cfg, now.date()):
            self._save_quietly()
            self.scheduler.reload()
            for k, b in self.cfg["bells"].items():
                after = rotation.effective_sound(b)
                if after != before.get(k):
                    log.info("Değişen ses: %s artık «%s»", BELL_NAMES[k], sounds.display_name(after))
            if self.window is not None:
                self.window.refresh_all()

    def check_calendar(self, now):
        """İnternetten yeni MEB takvimi geldiyse ya da gün değiştiyse tatilleri günceller (MEB takvimini kullananlarda)."""
        if not self.calendar.changed and self._calendar_checked == now.date():
            return
        self.calendar.changed = False
        self._calendar_checked = now.date()
        changed = meb_takvim.auto_apply(self.cfg, now.date())
        if changed:
            log.info("MEB takvimi tatilleri güncellendi (%d kayıt)", changed)
            self._save_quietly()
            self.scheduler.reload()
            if self.window is not None:
                self.window.flash(f"📅  MEB takvimi güncellendi ({changed} tatil)")
                self.window.refresh_all()

    def _on_player_state(self, playing, text):
        self.now_playing = text if playing else ""

    def _on_event_end(self, event, outcome):
        """Zil sorunsuz çalmadıysa (susturuldu, ses dosyası yok) geçmişteki kaydı düzeltir."""
        rec = self._manual_records.pop(id(event), None)
        if rec:
            self.history.update(rec, outcome)
        else:
            self.history.update_event(clock.today(), event.key, outcome)

    def start_ceremony(self, key):
        """Ana ekrandaki tören düğmesi: sesin hazır olduğu ve kullanıcının onayladığı varsayılır."""
        cer = self.cfg["ceremony"]
        sound_id = ceremony.sound_of(self.cfg, key)
        log.info("Tören başlatıldı (elle): %s", ceremony.name(key))
        now = clock.now()
        self._ceremony_record = self.history.add(now.date(), now.strftime("%H:%M"), ceremony.name(key), "toren",
                                                 "ceremony")
        self.player.ceremony(key, sound_id, ceremony.name(key), volume=int(cer.get("volume", 100)))

    def _on_ceremony_end(self, title, ok, stopped):
        """Oynatıcının iş parçacığından çağrılır; arayüz işi ana iş parçacığına aktarılır."""
        if self._ceremony_record and (stopped or not ok):
            self.history.update(self._ceremony_record, "stopped" if stopped else "failed")
        window = self.window
        if window is None:
            return
        if not ok and not stopped:
            def show():
                from .ui import dialogs as messagebox
                messagebox.showerror("Tören sesi çalınamadı",
                                     f"«{title}» çalınamadı. Ses dosyası silinmiş ya da bozulmuş olabilir; hoparlörü "
                                     "de kontrol edin.\n\nAyarlar → Zil Sesleri → Tören Sesleri bölümünden sesi "
                                     "yeniden indirebilirsiniz.", parent=window)
            window.ui_jobs.put(show)
        elif ok and not stopped:
            window.ui_jobs.put(lambda: window.flash(f"✓  {title} bitti"))

    def update_config(self, **changes):
        self.cfg.update(changes)
        self.apply_config(self.cfg)

    # Ana ekrandaki anahtarlarla değişen ayarlar: ayarlar penceresi açıkken değişmiş olabilirler,
    # pencere kaydedilince eski değerlerle ezilmemeleri için güncel halleri korunur.
    RUNTIME_KEYS = ("auto_ring", "skip_date", "skip_today", "short_day")

    def apply_config(self, new_cfg, keep_runtime=False, base=None):
        """base: ayarlar penceresi açılırken alınan kopya. Verilirse pencere açıkken başka yerden yapılan
        değişiklikler (ana ekran, MEB takvimi, kütüphane, değişen ses) pencerenin eski kopyasıyla ezilmez."""
        if base is not None:
            new_cfg = config.merge_changes(base, new_cfg, self.cfg)
        if keep_runtime:
            for key in self.RUNTIME_KEYS:
                new_cfg[key] = self.cfg.get(key, new_cfg.get(key))
            # Ayarlar penceresi açıkken ana ekrandan indirilen tören sesi, pencerenin eski
            # (boş) seçimiyle ezilmesin.
            for key in ceremony.KEYS:
                if not ceremony.is_ready(new_cfg, key) and ceremony.is_ready(self.cfg, key):
                    new_cfg["ceremony"]["items"][key]["sound"] = ceremony.sound_of(self.cfg, key)
        self.cfg = new_cfg
        if self.cfg.get("use_network_time", False) != clock.enabled():
            clock.configure(self.cfg.get("use_network_time", False))
            log.info("Saat kaynağı: %s", "internet saati" if clock.enabled() else "bilgisayar saati")
            self.clock.check_now()
            self.scheduler.reload()
        rotation.update_all(self.cfg)   # havuz değiştiyse ya da yeni açıldıysa bu dönemin sesini seç
        try:
            config.save(self.cfg)
        except OSError as exc:
            log.error("Ayarlar kaydedilemedi: %s", exc)
            if self.window is not None:
                from .ui import dialogs as messagebox
                messagebox.showerror("Ayarlar kaydedilemedi",
                                     f"Ayarlar diske yazılamadı. Program şimdilik bu ayarlarla çalışacak, "
                                     f"ancak yeniden açılınca eski ayarlar yüklenir.\n\n{exc}", parent=self.window)
        self.scheduler.reload()
        if self.cfg.get("watchdog", True) != system.watchdog_installed():
            threading.Thread(target=system.set_watchdog, args=(self.cfg.get("watchdog", True),), daemon=True).start()
        if self.cfg.get("autostart") != autostart.is_enabled():
            autostart.set_enabled(bool(self.cfg.get("autostart")))
        if self.window is not None:
            self.window.refresh_all()

    def quit(self):
        """Kullanıcı programı bilerek kapattı: bekçi görevi onu yeniden açmasın."""
        log.info("Program kullanıcı tarafından kapatıldı")
        try:
            user_closed_marker().write_text(time.strftime("%Y-%m-%d %H:%M"), encoding="utf-8")
        except OSError:
            pass
        self.player.stop()
        system.set_keep_awake(False)
        if self.tray is not None:
            self.tray.stop()
        _release_instance()
        os._exit(0)

    def quit_for_update(self):
        """Güncelleme kurulumu başlatıldı: program kapanır (kullanıcı kapatması sayılmaz)."""
        log.info("Güncelleme için program kapanıyor")
        self.player.stop()
        system.set_keep_awake(False)
        if self.tray is not None:
            self.tray.stop()
        _release_instance()
        os._exit(0)

    def restart(self):
        """Programı kapatıp yeniden açar (yt-dlp ya da program güncellemesinden sonra)."""
        import subprocess
        log.info("Program yeniden başlatılıyor")
        self.player.stop()
        system.set_keep_awake(False)
        flags = {"creationflags": 0x00000008 | 0x00000200} if os.name == "nt" else {"start_new_session": True}
        subprocess.Popen(launch_args("--oz-restart"), close_fds=True, env=updater.relaunch_env(), **flags)
        _release_instance()
        os._exit(0)

    def ring_now(self, kind):
        b = self.cfg["bells"][kind]
        name = schedule.assembly_name(self.cfg) if kind == "toplanma" else BELL_NAMES[kind]
        event = BellEvent(minute=0, kind=kind, label=name, sound=rotation.effective_sound(b),
                          duration=ring_seconds(b.get("duration")), volume=int(b.get("volume", 100)))
        self._play_manual(event, clock.now())

    def ring_extra(self, extra):
        """Zil Çal sayfasından bir ek zili hemen çalar (anons metni varsa okunur)."""
        now = clock.now()
        event = BellEvent(minute=0, kind="ek", label=extra.get("label") or "Ek Zil", sound=extra.get("sound") or "",
                          duration=None if extra.get("full") else ring_seconds(extra.get("duration")),
                          volume=int(extra.get("volume", 100)), text=schedule._fill(extra.get("text") or "", 0, now.hour * 60 + now.minute),
                          tts=bool(extra.get("text")) and self.cfg["tts"].get("enabled", False))
        self._play_manual(event, now)

    def _play_manual(self, event, now):
        log.info("Elle çalındı: %s", event.label)
        # Yalnızca son elle zil izlenir: olay nesnesi de saklanır ki kimliği (id) yeniden kullanılmasın.
        self._manual_event = event
        self._manual_records = {id(event): self.history.add(now.date(), now.strftime("%H:%M"), event.label,
                                                            event.kind, "manual")}
        self.player.ring(event)

    def run(self):
        ctk.set_default_color_theme("blue")
        from .ui import theme
        theme.apply_overrides()
        ctk.set_appearance_mode({"light": "light", "dark": "dark"}.get(self.cfg["theme"], "system"))
        _remove_old_builtin_sounds()
        from .ui.main_window import MainWindow
        self.window = MainWindow(self)
        from .tray import Tray
        self.tray = Tray()
        self.scheduler.start()
        if not self.cfg.get("setup_done", True):
            self.window.after(300, self.window.open_setup_wizard)
        elif self.cfg.get("start_in_tray", True) and \
                (autostart.BACKGROUND_FLAG in sys.argv or "--oz-watchdog" in sys.argv):
            # Bilgisayar açılınca ya da bekçi yeniden açınca pencere açılmadan tepside başlanır.
            self.window.after(500, self.window.start_hidden)
        self.window.mainloop()


_instance_handle = None


def _already_running() -> bool:
    """Program ikinci kez açılırsa ziller iki kez çalmasın diye tek kopya çalışmasını sağlar."""
    global _instance_handle
    if os.name == "nt":
        import ctypes
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        _instance_handle = kernel32.CreateMutexW(None, False, "Local\\OkulZili.TekKopya")
        return ctypes.get_last_error() == 183  # ERROR_ALREADY_EXISTS
    import fcntl
    _instance_handle = open(paths.data_dir() / "calisiyor.lock", "w")
    try:
        fcntl.flock(_instance_handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return False
    except OSError:
        return True


def _release_instance():
    global _instance_handle
    if _instance_handle is None:
        return
    try:
        if os.name == "nt":
            import ctypes
            ctypes.WinDLL("kernel32").CloseHandle(_instance_handle)
        else:
            _instance_handle.close()
    except Exception:  # noqa: BLE001
        pass
    _instance_handle = None


def _acquire_instance(wait_seconds=0.0) -> bool:
    """Tek kopya kilidini alır. Yeniden başlatmada eski kopyanın kapanması wait_seconds kadar beklenir."""
    import time
    deadline = time.monotonic() + wait_seconds
    while True:
        if not _already_running():
            return True
        _release_instance()
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.5)


def launch_args(*extra) -> list:
    """Programı yeniden başlatmak için komut satırı (paketlenmiş ya da kaynak koddan)."""
    if getattr(sys, "frozen", False):
        return [sys.executable, *extra]
    main_py = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "main.py")
    exe = sys.executable
    if os.name == "nt":
        pythonw = os.path.join(os.path.dirname(exe), "pythonw.exe")
        exe = pythonw if os.path.exists(pythonw) else exe
    return [exe, main_py, *extra]


def _show_already_running():
    import tkinter
    from tkinter import messagebox
    root = tkinter.Tk()
    root.withdraw()
    messagebox.showinfo(APP_NAME, "Okul Zili programı zaten açık.\n\n"
                                  "Görev çubuğundaki zil simgesine tıklayarak açık olan pencereye geçebilirsiniz.")
    root.destroy()


def self_test(out_path):
    """Paketlenmiş programın indirme/dönüştürme/çalma parçalarını dener (derleme denetimi için).
    Sonuç JSON olarak out_path dosyasına yazılır; çıkış kodu 0 = başarılı."""
    import json
    import subprocess
    import tempfile
    result = {}
    try:
        from . import downloader
        result["ytdlp"] = downloader.ytdlp_version()
        import importlib
        importlib.import_module("yt_dlp_ejs")  # YouTube için gerekli bileşen paketlenmiş mi?
        result["ejs"] = True
        ffmpeg = downloader.ffmpeg_exe()
        result["ffmpeg"] = os.path.basename(ffmpeg)
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "deneme.opus")
            subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                            "sine=frequency=440:duration=2", "-c:a", "libopus", "-b:a", "96k", out],
                           check=True, **downloader._hidden_window_flags())
            result["opus_bytes"] = os.path.getsize(out)
            import pygame
            if not pygame.mixer.get_init():
                os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
                pygame.mixer.init()
            pygame.mixer.music.load(out)
            pygame.mixer.music.unload()
            result["opus_playable"] = True
        # Yalnızca gerektiğinde açılan pencereler de pakette olmalı (tören, hakkında).
        for mod in ("okul_zili.ui.ceremony_ui", "okul_zili.ui.credits", "okul_zili.ui.short_day",
                    "okul_zili.ui.setup_wizard", "okul_zili.ui.main_window", "okul_zili.ui.settings_window",
                    "okul_zili.ui.library_window", "okul_zili.ui.display", "okul_zili.ui.level_dialog"):
            importlib.import_module(mod)
        result["ui_modules"] = True
        if sys.platform.startswith("linux") and (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
            # Eski libXft sürümleri renkli emojide X hatasıyla programı çökertir: emoji ve Türkçe harfler
            # gerçekten çizdirilir; geliştirici resmi (PIL.ImageTk) de yüklenir.
            import customtkinter as ctk
            from PIL import Image
            from .ui import theme
            theme.apply_overrides()
            root = ctk.CTk(className="OkulZili")
            for text in ("🔔 🎵 ⏻ ⚙ ⏱ 🔊 🔇 📅 ✓ ⚠ ■ ⓘ ⬇ ▶", "İstiklal Marşı – ğüşıöçĞÜŞİÖÇ"):
                ctk.CTkLabel(root, text=text, font=ctk.CTkFont(size=20)).pack()
            image = Image.open(paths.resource("assets/gelistirici.png"))
            pic = ctk.CTkImage(light_image=image, dark_image=image, size=(64, 64))
            ctk.CTkLabel(root, text="", image=pic).pack()
            for _ in range(5):
                root.update()
                time.sleep(0.1)
            root.destroy()
            result["linux_render"] = theme.ctk.ThemeManager.theme["CTkFont"]["family"]
        if sys.platform.startswith("linux") and getattr(sys, "frozen", False):
            # Tepsi simgesi (StatusNotifierItem / AppIndicator) pakette olmalı.
            import gi
            gi.require_version("AyatanaAppIndicator3", "0.1")
            importlib.import_module("gi.repository.AyatanaAppIndicator3")
            import pystray
            result["tray_backend"] = pystray.Icon.__module__
            if not result["tray_backend"].endswith("_appindicator"):
                raise RuntimeError(f"Tepsi altyapısı yanlış: {result['tray_backend']}")
        if os.name == "nt":
            importlib.import_module("PIL.ImageTk")           # geliştirici resmi (Hakkında)
            importlib.import_module("pystray._win32")       # sistem tepsisi
            from . import system
            result["volume"] = system.read_system_volume()  # Windows ses düzeyi (aygıt yoksa device=False)
            if result["volume"] is None:
                raise RuntimeError("Windows ses düzeyi okunamadı (pycaw)")
        result["ok"] = True
    except Exception as exc:  # noqa: BLE001
        result["ok"] = False
        result["error"] = repr(exc)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    return 0 if result["ok"] else 1


def user_closed_marker():
    return paths.data_dir() / "kullanici_kapatti"


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "--oz-selftest":
        sys.exit(self_test(sys.argv[2]))
    _setup_logging()
    watchdog = "--oz-watchdog" in sys.argv
    if watchdog:
        # Windows Görev Zamanlayıcı her 5 dakikada bir buraya gelir. Program açıksa, kullanıcı bilerek
        # kapattıysa ya da güncelleme sürüyorsa hiçbir şey yapılmaz (sessizce çıkılır).
        if user_closed_marker().exists() or updater.updating_recently():
            return
        if not _acquire_instance():
            return
        log.warning("Program kapalı bulundu; bekçi görevi yeniden başlattı")
        if system.IS_LINUX:
            # systemd zamanlayıcısı bu süreci bekler: program ayrı bir süreç olarak açılır, bekçi çıkar.
            import subprocess
            _release_instance()
            subprocess.Popen(launch_args(autostart.BACKGROUND_FLAG), start_new_session=True, close_fds=True,
                             env=updater.relaunch_env())
            return
    elif not _acquire_instance(wait_seconds=20 if "--oz-restart" in sys.argv else 0):
        log.info("Program zaten açık; ikinci kopya kapatıldı")
        _show_already_running()
        return
    else:
        try:
            user_closed_marker().unlink()   # elle açıldı: bekçi yeniden devrede
        except OSError:
            pass
    updater.clear_updating_mark()
    updater.note_installed_version()
    log.info("%s %s başlatıldı (veri klasörü: %s)", APP_NAME, __version__, paths.data_dir())
    if os.name == "nt":
        try:  # Görev çubuğunda Python simgesi yerine programın kendi kimliği görünsün.
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("OkulZili.App")
        except Exception:  # noqa: BLE001
            pass
    App().run()
