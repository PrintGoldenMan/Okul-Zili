"""Ana pencere: solda menü, sağda seçilen sayfa, altta durum yazısı ve her sayfada aynı yerde duran «Sustur»."""

import logging
import os
import queue
import threading
import time

import customtkinter as ctk

from .. import APP_NAME, __version__, ceremony, clock, paths, schedule, system, updater
from ..config import BELL_NAMES
from . import dialogs as messagebox
from . import theme
from .icons import icon
from .pages import HelpPage, HistoryPage, HomePage, RingPage, TodayPage, missing_sounds, on_width, put
from .widgets import fit_to_screen, install_wheel

log = logging.getLogger(__name__)

MENU = [("home", "Ana Ekran", "home"), ("today", "Bugünün Zilleri", "list"), ("ring", "Zil Çal", "bell"),
        ("library", "Sesler", "music"), ("history", "Zil Geçmişi", "history"), ("settings", "Ayarlar", "gear"),
        ("help", "Yardım", "help")]
# Güncelleme, bir zile bu kadar saniyeden az kalmışken ya da ses çalarken uygulanmaz.
UPDATE_QUIET_SECONDS = 180


class MainWindow(ctk.CTk):
    def __init__(self, app):
        super().__init__(className="OkulZili")   # Linux: WM_CLASS, masaüstü dosyasıyla eşleşir
        self.app = app
        self.title(f"{APP_NAME} – {app.cfg['school_name']}")
        fit_to_screen(self, 1240, 800)
        self.minsize(900, 500)
        self.configure(fg_color=theme.WINDOW_BG)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self._set_icon()
        install_wheel(self)
        self.pages = {}
        self.page = None
        self._settings = None
        self._display = None
        self._flash_until = 0.0
        self._flash_text = ""
        self._fonts = {False: theme.font(15), True: theme.font(15, "bold")}
        self._cer_state = None
        self._stop_state = None
        self._narrow = None
        self._size_state = None
        self.config_version = 0      # ayarlar her değiştiğinde artar (sayfalar yeniden hesaplasın diye)
        self.ui_jobs = queue.Queue()

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._build_sidebar()
        main = ctk.CTkFrame(self, fg_color="transparent", corner_radius=0)
        main.grid(row=0, column=1, sticky="nsew")
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(1, weight=1)
        self._main = main
        self._build_banner()
        self.content = ctk.CTkFrame(main, fg_color="transparent", corner_radius=0)
        self.content.grid(row=1, column=0, sticky="nsew")
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)
        self._build_statusbar()
        self.show_page("home")
        for i, (key, _, _) in enumerate(MENU, start=1):
            self.bind(f"<Control-Key-{i}>", lambda e, k=key: self.show_page(k))
        self.bind("<F11>", lambda e: self.open_display())
        self.bind("<F1>", lambda e: self.show_page("help"))
        self.after(200, self._poll_background)
        self.refresh_all()
        self._tick()
        self._size_job = None
        self.bind("<Configure>", self._on_configure)

    def _on_configure(self, event):
        """Pencere boyutu değişince düzen beklemeden (saniyelik güncellemeyi beklemeden) ayarlanır."""
        if event.widget is self and self._size_job is None:
            def run():
                self._size_job = None
                self._check_size()
            self._size_job = self.after(60, run)

    # -- yapı --------------------------------------------------------------

    def _build_sidebar(self):
        bar = self.sidebar = ctk.CTkFrame(self, fg_color=theme.SIDEBAR_BG, corner_radius=0, width=232)
        bar.grid(row=0, column=0, sticky="nsw")
        bar.grid_columnconfigure(0, weight=1)
        bar.grid_rowconfigure(20, weight=1)
        self.school_lbl = ctk.CTkLabel(bar, text="", font=theme.font(18, "bold"), text_color="white",
                                       image=icon("bell", 26, "#ffd166"), compound="left", justify="left",
                                       wraplength=160, anchor="w", padx=8)
        self.school_lbl.grid(row=0, column=0, sticky="ew", padx=12, pady=(18, 14))
        self.menu_btns = {}
        for r, (key, text, img) in enumerate(MENU, start=1):
            btn = self._side_button(text, img, lambda k=key: self.show_page(k))
            btn.grid(row=r, column=0, sticky="ew", padx=10, pady=2)
            btn._img = img
            self.menu_btns[key] = btn
        self.update_btn = ctk.CTkButton(bar, text="", height=44, corner_radius=12, font=theme.font(14, "bold"),
                                        fg_color=theme.SUCCESS, hover_color=theme.SUCCESS_HOVER,
                                        image=icon("download", 18), command=self.open_update)
        self.display_btn = self._side_button("Tam ekran", "screen", self.open_display)
        self.display_btn.grid(row=22, column=0, sticky="ew", padx=10, pady=2)
        self.quit_btn = self._side_button("Programı kapat", "power", self._confirm_quit)
        self.quit_btn.grid(row=23, column=0, sticky="ew", padx=10, pady=(2, 12))

    def _side_button(self, text, img, command):
        return ctk.CTkButton(self.sidebar, text=f"  {text}", image=icon(img, 22, theme.SIDEBAR_TEXT), anchor="w",
                             width=208, height=46, corner_radius=12, font=theme.font(16, "bold"),
                             fg_color="transparent", hover_color=theme.SIDEBAR_HOVER,
                             text_color=theme.SIDEBAR_TEXT, command=command)

    def _set_icon(self):
        try:
            if os.name == "nt":
                self.iconbitmap(default=str(paths.resource("assets/okul_zili.ico")))
            else:
                import tkinter
                self._icon_img = tkinter.PhotoImage(file=str(paths.resource("assets/okul_zili.png")))
                self.iconphoto(True, self._icon_img)
        except Exception:  # noqa: BLE001 - simge bulunamazsa varsayılan kalır
            log.debug("Simge yüklenemedi", exc_info=True)

    def _check_size(self):
        """Küçük pencerede (ör. 1024x600 ya da 1366x768 ve %125 ölçek) menü ve sayfalar sıkışık düzene geçer."""
        try:
            scale = ctk.ScalingTracker.get_window_scaling(self)
        except Exception:  # noqa: BLE001
            scale = 1.0
        height = self.winfo_height()
        if height <= 1:
            return
        h = height / scale
        # Uyarı şeridi de yer kaplar. Eşikler arasında boşluk var ki düzen sürekli gidip gelmesin.
        room = h - (56 if self.banner.winfo_ismapped() else 0)
        narrow = room < (720 if self._narrow else 690)
        state = (narrow, h < 560)
        if state != self._size_state:
            self._size_state = state
            self._narrow = narrow
            menu = 46 if not narrow else 36 if h >= 560 else 31
            self.update_btn.configure(height=34 if narrow else 44)
            for btn in [*self.menu_btns.values(), self.display_btn, self.quit_btn]:
                btn.configure(height=menu)
                btn.grid_configure(pady=1 if narrow else 2)
            self.school_lbl.grid_configure(pady=(8, 6) if narrow else (18, 14))
            self.stop_btn.configure(height=38 if narrow else 48)
        self.pages["home"].layout(narrow, room)

    def _build_banner(self):
        """Dikkat gerektiren durumlarda her sayfanın üstünde görünen uyarı şeridi."""
        self.banner = ctk.CTkFrame(self._main, fg_color=theme.DANGER, corner_radius=0)
        self.banner.grid_columnconfigure(0, weight=1)
        self.banner_lbl = ctk.CTkLabel(self.banner, text="", text_color="white", font=theme.font(16, "bold"),
                                       anchor="w", compound="left", justify="left", wraplength=640)
        self.banner_lbl.grid(row=0, column=0, sticky="ew", padx=20, pady=9)
        self.banner_btn = ctk.CTkButton(self.banner, text="", width=170, height=38, font=theme.font(15, "bold"),
                                        fg_color="white", text_color=("#9e2f23", "#9e2f23"), hover_color="#fbe3e0",
                                        command=self._banner_action)
        self.banner_btn.grid(row=0, column=1, padx=20)
        on_width(self.banner, lambda w: self.banner_lbl.configure(wraplength=max(200, w - 300)))

    def _update_banner(self, cfg, now):
        danger = True
        if not cfg.get("auto_ring", True):
            text, btn, self._banner_kind = "ZİLLER KAPALI – otomatik zil çalmayacak", "Zilleri aç", "auto"
        elif cfg.get("skip_date") == now.date().isoformat():
            text, btn, self._banner_kind = ("BUGÜN ZİLLER KAPALI – yarın otomatik olarak açılır",
                                            "Bugün de çalsın", "skip")
        elif (cfg.get("short_day") or {}).get("date") == now.date().isoformat() and \
                schedule.is_school_day(cfg, now.date()):
            minutes = cfg["short_day"].get("lesson_minutes", 30)
            text, btn, danger, self._banner_kind = (f"Bugün kısaltılmış ders ({minutes} dakika) – yarın ders "
                                                    "saatleri normale döner", "Normale dön", False, "short")
        elif self._volume_problem(cfg):
            text, btn = self._volume_problem(cfg), "Ses ayarlarını aç"
            self._banner_kind = "volume"
        elif cfg.get("check_clock", True) and not clock.network_active() and self.app.clock.offset is not None \
                and abs(self.app.clock.offset) > 60:
            # İnternet saati kullanılıyorsa bilgisayar saatinin yanlış olması zilleri etkilemez.
            off = self.app.clock.offset
            amount = f"{abs(off) / 60:.0f} dakika" if abs(off) >= 90 else f"{abs(off):.0f} saniye"
            text = (f"Bilgisayarın saati {amount} {'geri' if off > 0 else 'ileri'} – ziller yanlış zamanda "
                    f"çalabilir")
            btn, danger, self._banner_kind = "Saati düzelt", False, "clock"
        else:
            missing = missing_sounds(cfg)
            if missing:
                danger = False
                self._banner_kind = "sound"
                text = (f"Zil sesi seçilmedi: {', '.join(missing)} – şimdilik uyarı sesi çalacak")
                btn = "Ses seç"
            else:
                text = None
        if text is None:
            if self.banner.winfo_ismapped():
                self.banner.grid_remove()
            return
        color = theme.DANGER if danger else theme.WARNING
        if self.banner_lbl.cget("text") != "  " + text:
            self.banner_lbl.configure(text="  " + text, text_color="white" if danger else theme.WARNING_TEXT,
                                      image=icon("warning", 24, "#ffffff" if danger else theme.WARNING_TEXT))
            self.banner_btn.configure(text=btn, text_color="#9e2f23" if danger else "#7a4b00")
            self.banner.configure(fg_color=color)
        if not self.banner.winfo_ismapped():
            self.banner.grid(row=0, column=0, sticky="ew")

    def _banner_action(self):
        kind = getattr(self, "_banner_kind", "")
        if kind == "sound":
            self.open_library()
            return
        if kind == "short":
            self.app.update_config(short_day=dict(self.app.cfg.get("short_day") or {}, date=None))
            self.flash("Ders saatleri normale döndü")
            return
        if kind == "volume":
            if not system.open_sound_settings():
                messagebox.showinfo("Ses ayarları", "Ses ayarları programı açılamadı. Ekranın sağ altındaki "
                                                    "hoparlör simgesinden sesi açın.", parent=self)
            return
        if kind == "clock":
            if not system.open_time_settings():
                messagebox.showinfo("Saat ayarı", "Saat ayarları açılamadı. Uçbirimde (terminal) şu komut saati "
                                                  "internetten otomatik ayarlar:\n\nsudo timedatectl set-ntp true",
                                    parent=self)
            self.app.clock.check_now()
            return
        if kind == "auto":
            self.app.update_config(auto_ring=True)
        else:
            self.app.update_config(skip_date=None)
        self.flash("Ziller yeniden açıldı")

    def _build_statusbar(self):
        bar = ctk.CTkFrame(self._main, fg_color=theme.CARD_BG, corner_radius=0)
        bar.grid(row=2, column=0, sticky="ew")
        bar.grid_columnconfigure(0, weight=1)
        self.statusbar = ctk.CTkLabel(bar, text="", anchor="w", font=theme.font(15), compound="left", padx=8)
        self.statusbar.grid(row=0, column=0, sticky="ew", padx=(18, 8), pady=8)
        self.stop_btn = ctk.CTkButton(bar, text="  Sustur", width=170, height=48, corner_radius=12,
                                      font=theme.font(18, "bold"), command=self.app.player.stop)
        self.stop_btn.grid(row=0, column=1, padx=(8, 24), pady=8)

    # -- sayfalar ----------------------------------------------------------------

    def show_page(self, key):
        """Sayfayı açar. Ayarlar'da kaydedilmemiş değişiklik varsa önce sorulur; vazgeçilirse False döner."""
        if key == self.page:
            return True
        if self.page == "settings" and self._settings is not None and not self._settings.leave():
            return False
        if key not in self.pages:
            self.pages[key] = self._make_page(key)
        if self.page is not None and self.page in self.pages:
            self.pages[self.page].grid_remove()
        self.page = key
        page = self.pages[key]
        page.grid(row=0, column=0, sticky="nsew")
        page.refresh()
        if hasattr(page, "update_page"):
            page.update_page(clock.now())
        for k, btn in self.menu_btns.items():
            on = k == key
            btn.configure(fg_color=theme.SIDEBAR_ACTIVE if on else "transparent",
                          hover_color=theme.SIDEBAR_ACTIVE if on else theme.SIDEBAR_HOVER,
                          text_color=theme.SIDEBAR_ACTIVE_TEXT if on else theme.SIDEBAR_TEXT,
                          image=icon(btn._img, 22, theme.SIDEBAR_ACTIVE_TEXT if on else theme.SIDEBAR_TEXT))
        return True

    def _make_page(self, key):
        if key == "library":
            from .library_window import LibraryPanel
            return LibraryPanel(self.content, self.app)
        if key == "settings":
            from .settings_window import SettingsWindow
            self._settings = SettingsWindow(self.content, self.app, on_close=self._settings_closed)
            return self._settings
        return {"home": HomePage, "today": TodayPage, "ring": RingPage, "history": HistoryPage,
                "help": HelpPage}[key](self.content, self)

    def _settings_closed(self):
        """Ayarlar kaydedildi ya da vazgeçildi: sayfa silinir (bir dahaki açılışta güncel ayarlarla kurulur)."""
        self.pages.pop("settings", None)
        self._settings = None
        if self.page == "settings":
            self.page = None
            self.show_page("home")

    def go(self, target):
        """Yardım sayfasındaki «… git» düğmeleri."""
        if target == "sound_test":
            self.open_sound_test()
        elif target == "display":
            self.open_display()
        elif target.startswith("settings:"):
            if self.show_page("settings"):
                self._settings.show_tab(target.split(":", 1)[1])
        else:
            self.show_page(target)

    # -- güncelleme ---------------------------------------------------------

    def refresh_all(self):
        cfg = self.app.cfg
        self.config_version += 1
        ctk.set_appearance_mode({"light": "light", "dark": "dark"}.get(cfg["theme"], "system"))
        name = cfg.get("school_name") or APP_NAME
        self.title(f"{APP_NAME} – {name}" if cfg.get("school_name") else APP_NAME)
        put(self.school_lbl, text=name if len(name) <= 60 else name[:58] + "…")
        page = self.pages.get(self.page)
        if page is not None and self.page != "settings":
            page.refresh()
        self._tick(reschedule=False)

    def _tick(self, reschedule=True):
        now = clock.now()
        if reschedule:
            # Önce bir sonraki güncellemeyi planla: bir hata olsa bile saat durmasın.
            self.after(1000 - now.microsecond // 1000 + 5, self._tick)
        try:
            self._update(now)
        except Exception:  # noqa: BLE001
            log.exception("Ana ekran güncellenemedi")

    def _volume_problem(self, cfg):
        if not cfg.get("check_volume", True):
            return None
        state = self.app.volume.state
        if not state:
            return None
        if not state.get("device"):
            return "Hoparlör / ses aygıtı bulunamadı – ziller DUYULMAZ"
        if state.get("muted"):
            return "Bilgisayarın sesi KAPALI (sessiz) – ziller DUYULMAZ"
        if state.get("level", 1) < 0.15:
            return f"Bilgisayarın ses düzeyi çok düşük (%{state['level'] * 100:.0f}) – ziller duyulmayabilir"
        return None

    def status_now(self, now):
        """(başlık, ayrıntı, ilerleme) – ana ekran ve tam ekran gösterge için."""
        cer = self.app.player.ceremony_info
        if cer:
            left = self._ceremony_left(cer)
            return (f"{cer['title']} çalıyor", f"Kalan süre {left}" if left else "Bitene kadar ziller bekler", None)
        return schedule.current_status(self.app.cfg, now)

    @staticmethod
    def _ceremony_left(cer) -> str:
        if not cer.get("length"):
            return ""
        secs = max(0, int(cer["length"] - (time.monotonic() - cer["started"]) + 0.99))
        return f"{secs // 60}:{secs % 60:02d}"

    def _update(self, now):
        self._check_size()
        self.app.check_rotation(now)
        self.app.check_calendar(now)
        if self.app.player.ceremony_active or self.display_open():
            system.set_keep_awake(True)   # tören ya da koridor ekranı okul saati dışında da kesilmesin
        elif self.app.cfg.get("keep_awake", True) and schedule.is_school_day(self.app.cfg, now.date()):
            system.set_keep_awake(system.keep_awake_needed(self.app.scheduler.today_events(), now))
        else:
            system.set_keep_awake(False)
        latest = self.app.updates.latest
        if latest and not self.update_btn.winfo_manager():
            self.update_btn.configure(text=f"  Yeni sürüm: {latest['version']}")
            self.update_btn.grid(row=21, column=0, sticky="ew", padx=10, pady=4)
        self._update_ceremony(self.app.cfg, self.app.player.ceremony_info)
        page = self.pages.get(self.page)
        if hasattr(page, "update_page"):
            page.update_page(now)
        self._update_statusbar(self.app.cfg, now)
        self._update_banner(self.app.cfg, now)

    def flash(self, text, seconds=5):
        """Alttaki durum çubuğunda kısa süreli bilgi gösterir (ör. «Ayarlar kaydedildi»)."""
        self._flash_text = text
        self._flash_until = time.monotonic() + seconds if text else 0.0
        self._update_statusbar(self.app.cfg, clock.now())

    def _update_statusbar(self, cfg, now):
        playing = self.app.player.playing or self.app.player.ceremony_active
        if playing != self._stop_state:
            self._stop_state = playing
            color = "#ffffff" if playing else theme.MUTED
            self.stop_btn.configure(state="normal" if playing else "disabled", image=icon("stop", 20, color),
                                    fg_color=theme.DANGER if playing else theme.DONE_CHIP, text_color="white",
                                    hover_color=theme.DANGER_HOVER, text_color_disabled=theme.MUTED)
        img, color, bold = "check", theme.SUCCESS_TEXT, False
        if time.monotonic() < self._flash_until:
            text, bold = self._flash_text, True
        elif playing:
            text, img, color, bold = f"Çalıyor: {self.app.now_playing}", "speaker", theme.ACCENT, True
        elif not self.app.player.available:
            text, img, color = "Ses sistemi başlatılamadı. Hoparlörü kontrol edin.", "warning", theme.DANGER_TEXT
        elif not cfg.get("auto_ring", True):
            text, img, color = "Otomatik ziller kapalı.", "bell_off", theme.DANGER_TEXT
        elif cfg.get("skip_date") == now.date().isoformat():
            text, img, color = "Ziller bugün kapalı, yarın kendiliğinden açılır.", "bell_off", theme.DANGER_TEXT
        else:
            text = "Program çalışıyor, ziller otomatik çalacak."
            if clock.enabled() and not clock.network_active():
                text += "  (İnternet saati alınamadı, bilgisayar saati kullanılıyor.)"
        put(self.statusbar, text=text, text_color=color, image=icon(img, 20, color),
            font=self._fonts[bold])

    # -- ziller ---------------------------------------------------------------

    def ring_now(self, kind):
        name = schedule.assembly_name(self.app.cfg) if kind == "toplanma" else BELL_NAMES[kind]
        if self._confirm_ring(name):
            self.app.ring_now(kind)

    def ring_extra(self, extra):
        if self._confirm_ring(extra.get("label") or "Ek Zil"):
            self.app.ring_extra(extra)

    def _confirm_ring(self, name) -> bool:
        # Tören sürüyorsa tek soru sorulur; tören yalnızca onaylanırsa durdurulur.
        if self.app.player.ceremony_info:
            return self._interrupt_ceremony(f"{name} çalınsın mı?")
        return messagebox.askyesno(name, "Şimdi bütün okulda çalınsın mı?", parent=self, yes="Evet, çal")

    def _interrupt_ceremony(self, question) -> bool:
        """Tören çalıyorsa önce sorulur; onaylanırsa tören durdurulur. False: hiçbir şey yapma."""
        cer = self.app.player.ceremony_info
        if not cer:
            return True
        if not messagebox.askyesno("Tören sürüyor", f"Şu an «{cer['title']}» çalıyor.\n\nTören durdurulup "
                                                    f"{question}", icon="warning", parent=self):
            return False
        self.app.player.stop()
        return True

    def say(self, text) -> bool:
        if not self._interrupt_ceremony("anons okunsun mu?"):
            return False
        self.app.player.say(text)
        self.flash("Anons okunuyor…")
        return True

    def ceremony_click(self, key):
        from . import ceremony_ui
        cer = self.app.player.ceremony_info
        if cer:
            if cer["key"] != key:
                return   # öbür tören çalarken bu düğme kapalıdır
            # Çift tıklama töreni başlar başlamaz durdurmasın.
            if time.monotonic() - cer["started"] < 1.5:
                return
            self.app.player.stop()
            self.flash(f"{cer['title']} durduruldu")
            return

        def start():
            if self.app.player.ceremony_active:
                return
            if ceremony_ui.confirm_start(self, self.app, key):
                self.app.start_ceremony(key)
                self._update_ceremony(self.app.cfg, self.app.player.ceremony_info)
        ceremony_ui.ensure_sound(self, self.app, key, start)

    @property
    def cer_btns(self):
        """Ana ekrandaki tören düğmeleri."""
        return self.pages["home"].cer_btns

    def ceremony_changed(self):
        """Zil Çal sayfası düğmelerini yeniden çizdi: yazıları bir sonraki güncellemede yazılsın."""
        self._cer_state = None

    def _update_ceremony(self, cfg, cer):
        show = (cfg.get("ceremony") or {}).get("show", True)
        for btn in self.cer_btns.values():
            if show != bool(btn.winfo_manager()):
                btn.grid() if show else btn.grid_remove()
        if cer:
            left = self._ceremony_left(cer)
            state = ("play", cer["key"], left)
        else:
            left = ""
            state = ("idle", tuple(ceremony.is_ready(cfg, k) for k in ceremony.KEYS))
        if state == self._cer_state:
            return
        self._cer_state = state
        groups = [self.cer_btns]
        if "ring" in self.pages:
            groups.append(getattr(self.pages["ring"], "cer_btns", {}))
        for buttons in groups:
            for key, btn in buttons.items():
                active = bool(cer) and key == cer["key"]
                ready = cer or ceremony.is_ready(cfg, key)
                name = ceremony.name(key)
                name = name.replace(" + ", " +\n  ")      # uzun ad dar pencerede de sığsın
                btn.configure(text=f"  Durdur  {left}" if active else "  " + name,
                              image=icon("stop" if active else "flag" if ready else "download", 22),
                              state="disabled" if cer and not active else "normal")

    # -- bugünkü düzen ----------------------------------------------------------

    def set_auto(self, on):
        if not on and not messagebox.askyesno(
                "Bütün ziller kapatılsın mı?", "Siz yeniden açana kadar HİÇBİR zil çalmaz.", icon="warning",
                parent=self, yes="Zilleri kapat"):
            return
        self.app.update_config(auto_ring=on)

    def set_day_mode(self, mode):
        """Ana ekran: bugün ziller normal çalsın / dersler kısa olsun / hiç çalmasın."""
        cfg = self.app.cfg
        iso = clock.today().isoformat()
        normal_short = dict(cfg.get("short_day") or {}, date=None)
        if mode == "normal":
            if not cfg.get("auto_ring", True) or cfg.get("skip_date") == iso \
                    or (cfg.get("short_day") or {}).get("date") == iso:
                self.app.update_config(auto_ring=True, skip_date=None, short_day=normal_short)
                self.flash("Bugün ziller normal çalacak")
        elif mode == "short":
            self.open_short_day()
        elif cfg.get("skip_date") != iso and messagebox.askyesno(
                "Bugün ziller çalmasın mı?", "Bugün kalan bütün ziller susar. Yarın kendiliğinden yeniden çalar.",
                icon="warning", parent=self, yes="Bugün çalmasın"):
            self.app.update_config(skip_date=iso)

    def toggle_bell_today(self, event):
        today = clock.today().isoformat()
        skip = dict(self.app.cfg.get("skip_today") or {})
        ids = list(skip.get("ids", [])) if skip.get("date") == today else []
        off = event.bell_id not in ids
        if off:
            ids.append(event.bell_id)
        else:
            ids.remove(event.bell_id)
        self.app.update_config(skip_today={"date": today, "ids": ids})
        self.flash(f"{event.time_str} {event.label} " + ("bugün çalmayacak" if off else "yeniden açıldı"))

    # -- pencereler ---------------------------------------------------------------

    def open_setup_wizard(self):
        from .setup_wizard import SetupWizard
        if getattr(self, "_wizard", None) is not None and self._wizard.winfo_exists():
            self._wizard.lift()
            return
        self._wizard = SetupWizard(self, self.app)

    def open_sound_test(self, master=None):
        """Ses Testi penceresi (tek kopya)."""
        from .sound_test import SoundTestDialog
        win = getattr(self, "_sound_test", None)
        if win is not None and win.winfo_exists():
            win.lift()
            win.focus_force()
            return
        self._sound_test = SoundTestDialog(self, self.app)

    def open_credits(self):
        from .credits import CreditsDialog
        if getattr(self, "_credits", None) is not None and self._credits.winfo_exists():
            self._credits.lift()
            return
        self._credits = CreditsDialog(self)

    def open_short_day(self):
        from .short_day import ShortDayDialog
        if not schedule.is_school_day(self.app.cfg, clock.today()):
            messagebox.showinfo("Kısa dersler", "Bugün okul günü değil.", parent=self)
            return
        if getattr(self, "_short_day", None) is not None and self._short_day.winfo_exists():
            self._short_day.lift()
            return
        self._short_day = ShortDayDialog(self, self.app)

    def open_library(self):
        self.show_page("library")

    def open_settings(self):
        self.show_page("settings")

    def display_open(self) -> bool:
        return self._display is not None and bool(self._display.winfo_exists())

    def open_display(self):
        from .display import DisplayWindow
        if self.display_open():
            self._display.lift()
            return
        self._display = DisplayWindow(self)

    # -- sistem tepsisi ----------------------------------------------------------

    def _poll_background(self):
        """Arka plan iş parçacıklarından (tepsi menüsü, güncelleme) gelen işleri ana iş parçacığında yapar."""
        try:
            while True:
                self.ui_jobs.get_nowait()()
        except queue.Empty:
            pass
        except Exception:  # noqa: BLE001
            log.exception("Arka plan işi başarısız")
        tray = self.app.tray
        if tray is not None:
            try:
                while True:
                    cmd = tray.commands.get_nowait()
                    if cmd == "show":
                        self.show_window()
                    elif cmd == "about":
                        self.show_window()
                        self.open_credits()
                    elif cmd == "silence":
                        self.app.player.stop()
                    elif cmd == "quit":
                        self.show_window()
                        # Soru penceresi açıkken de arka plan işleri ve tepsi komutları işlensin diye
                        # kapatma sorusu bu döngünün dışında sorulur.
                        self.after(0, self._confirm_quit)
            except queue.Empty:
                pass
        self.after(200, self._poll_background)

    def show_window(self):
        self.deiconify()
        self.lift()
        self.focus_force()

    def _tray_visible(self) -> bool:
        tray = self.app.tray
        return tray is not None and tray.is_visible()

    def start_hidden(self, tries=15):
        """Bilgisayar açılınca (otomatik başlatma / bekçi): pencere açılmadan tepside başla. Oturum açılırken
        panel henüz hazır olmayabilir; o sırada pencere görev çubuğunda küçük bekler, simge görününce gizlenir."""
        if self._tray_visible():
            self.withdraw()
            log.info("Program tepside başladı")
            return
        if self.state() != "iconic":
            self.iconify()
        if tries > 0:
            self.after(2000, lambda: self.state() == "iconic" and self.start_hidden(tries - 1))
        else:
            log.info("Tepsi simgesi gösterilemiyor; program görev çubuğunda küçük başladı")

    def _on_close(self):
        tray = self.app.tray
        if system.IS_LINUX and self.app.cfg.get("tray_on_close", True) and not self._tray_visible():
            # Paneli tepsi simgesi göstermeyen masaüstlerinde gizlenen pencereye geri dönülemezdi:
            # pencere görev çubuğuna küçülür, program çalışmaya devam eder.
            self.iconify()
            if not getattr(self, "_tray_hint_shown", False):
                self._tray_hint_shown = True
                self.after(300, lambda: self.flash("Okul Zili görev çubuğunda çalışmaya devam ediyor. Kapatmak "
                                                   "için soldaki «Programı kapat».", seconds=10))
            return
        if self.app.cfg.get("tray_on_close", True) and self._tray_visible():
            # Pencere gizlenir; program ve ziller çalışmaya devam eder.
            if not getattr(self, "_tray_hint_shown", False):
                self._tray_hint_shown = True
                hint = ("Okul Zili arka planda çalışmaya devam ediyor; ziller çalacak. Kapatmak için saatin "
                        "yanındaki zil simgesine sağ tıklayıp «Programı kapat»ı seçin.")
                if not tray.notify(hint) and not self.app.cfg.get("tray_hint_shown"):
                    # Bildirim gösterilemiyor (Linux'ta AppIndicator simgesi): açıklama bir kez, pencere
                    # gizlenmeden önce gösterilir ve bir daha sorulmaz.
                    messagebox.showinfo("Okul Zili", hint, parent=self)
                    self.app.update_config(tray_hint_shown=True)
            self.withdraw()
            return
        self._confirm_quit()

    def _confirm_quit(self):
        if getattr(self, "_asking_quit", False):
            return   # soru zaten açık (ör. tepsiden iki kez «Programı kapat» seçildi)
        self._asking_quit = True
        try:
            if self.app.cfg.get("confirm_exit", True) and not messagebox.askyesno(
                    "Programı kapat",
                    "Program kapatılırsa ziller ÇALMAZ.\n\nYine de kapatmak istiyor musunuz?",
                    icon="warning", parent=self, yes="Programı kapat", no="Açık kalsın"):
                return
        finally:
            self._asking_quit = False
        self.app.quit()

    # -- güncelleme ----------------------------------------------------------------

    def _wait_quiet(self, limit=1800):
        """Güncelleme iş parçacığında: zil, tören ya da anons çalarken ve zile az kalmışken bekler."""
        end = time.monotonic() + limit
        told = False
        while time.monotonic() < end:
            now = clock.now()
            nxt = self.app.scheduler.next_event(now)
            secs = nxt.minute * 60 - (now.hour * 3600 + now.minute * 60 + now.second) if nxt else None
            busy = self.app.player.playing or self.app.player.ceremony_active or self.app.scheduler.held
            if not busy and (secs is None or secs > UPDATE_QUIET_SECONDS):
                return
            if not told:
                told = True
                self.ui_jobs.put(lambda: self.flash("Güncelleme indirildi, zil çaldıktan sonra kurulacak",
                                                    seconds=limit))
            time.sleep(2)
        raise OSError("Uygun bir an bulunamadı. Lütfen ziller bitince tekrar deneyin.")

    def open_update(self):
        latest = self.app.updates.latest
        if not latest:
            return
        if self.page == "settings" and not self.show_page("home"):
            return      # kaydedilmemiş ayarlar kaybolmasın
        if not messagebox.askyesno(
                "Yeni sürüm hazır", f"Okul Zili {latest['version']} kurulsun mu? (Şu anki: {__version__})\n\n"
                                    "Program yaklaşık 1 dakika kapanır ve kendiliğinden yeniden açılır. Zil "
                                    "saatine denk gelmez. Ayarlar ve sesler korunur.", parent=self,
                yes="Güncelle", no="Sonra"):
            return
        self.flash("Güncelleme indiriliyor…", seconds=600)
        self.update_btn.configure(state="disabled", text="  İndiriliyor…")

        def work():
            try:
                launched = updater.prepare_and_launch(latest, wait_ready=self._wait_quiet)
                self.ui_jobs.put(lambda: self.app.quit_for_update() if launched else self._update_done(None))
            except Exception as exc:  # noqa: BLE001
                log.exception("Güncelleme başarısız")
                self.ui_jobs.put(lambda err=exc: self._update_done(err))
        threading.Thread(target=work, daemon=True).start()

    def _update_done(self, error):
        self.update_btn.configure(state="normal", text=f"  Yeni sürüm: {self.app.updates.latest['version']}")
        self.flash("")
        if error:
            messagebox.showerror("Güncelleme yapılamadı", f"İnternet bağlantısını kontrol edip tekrar deneyin."
                                                          f"\n\n({error})", parent=self)
