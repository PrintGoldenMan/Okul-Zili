"""Arayüz duman testi: ana pencere, her düzeyde her ayar sekmesi ve pencereler hatasız açılmalı.

Ekran yoksa (ör. sanal ekransız Linux) atlanır. CI'da Windows'ta doğrudan, Linux'ta xvfb-run ile çalışır.
"""

import os
import shutil
import tempfile
import time
import unittest

os.environ.setdefault("SDL_AUDIODRIVER", "dummy")


def _display_available():
    try:
        import tkinter
        root = tkinter.Tk()
        root.destroy()
        return True
    except Exception:  # noqa: BLE001
        return False


def config_default(kind, key):
    from okul_zili import config
    return config.DEFAULTS["bells"][kind][key]


@unittest.skipUnless(_display_available(), "ekran yok")
class UISmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._home = tempfile.mkdtemp(prefix="okulzili_ui_")
        cls._old = {k: os.environ.get(k) for k in ("HOME", "APPDATA", "XDG_DATA_HOME", "XDG_CONFIG_HOME")}
        for k in cls._old:
            os.environ[k] = cls._home
        import customtkinter as ctk
        from okul_zili import app as appmod, config, system, updater
        from okul_zili.ui import theme
        from okul_zili.ui.main_window import MainWindow
        # Ağ ve sistem değişikliği yapan parçalar testte çalışmasın.
        system.set_watchdog = lambda enabled: None
        system.set_keep_awake = lambda on: None
        updater.UpdateChecker.__init__ = lambda self, *a, **k: setattr(self, "latest", None)
        cfg = config.default_config()
        cfg.update(setup_done=True, level="basit", check_clock=False, check_volume=False, watchdog=False,
                   school_name="Deneme Okulu")
        config.save(cfg)
        ctk.set_default_color_theme("blue")
        theme.apply_overrides()
        cls.app = appmod.App()
        cls.errors = []
        cls.app.window = cls.win = MainWindow(cls.app)
        cls.win.report_callback_exception = lambda exc, val, tb: cls.errors.append(val)
        cls.win.update()

    @classmethod
    def tearDownClass(cls):
        try:
            cls.win.destroy()
        except Exception:  # noqa: BLE001
            pass
        for k, v in cls._old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(cls._home, ignore_errors=True)

    def _settings_page(self):
        self.win.open_settings()
        return self.win._settings

    def tearDown(self):
        self.win.update()
        self.assertEqual(self.errors, [], "arayüz geri çağrısında hata")

    def test_every_page_opens(self):
        import datetime as dt
        from okul_zili.ui.main_window import MENU
        self.app.history.add(dt.date.today(), "08:30", "Öğretmen Zili", "ogretmen", "missed", "Deneme")
        for key, _, _ in MENU:
            with self.subTest(page=key):
                self.assertTrue(self.win.show_page(key))
                self.win.update()
                self.assertEqual(self.win.page, key)
                self.win._update(dt.datetime(2026, 10, 26, 10, 5, 3))
                self.win.update()
        self.assertTrue(self.win.show_page("home"))

    def test_day_mode_buttons(self):
        import datetime as dt
        today = dt.date.today().isoformat()
        from unittest import mock
        with mock.patch("okul_zili.ui.dialogs.askyesno", return_value=True):
            self.win.set_day_mode("off")
            self.assertEqual(self.app.cfg["skip_date"], today)
            self.win.set_day_mode("normal")
        self.assertNotEqual(self.app.cfg["skip_date"], today)
        self.assertTrue(self.app.cfg["auto_ring"])

    def test_display_opens_and_closes(self):
        self.win.open_display()
        self.win.update()
        d = self.win._display
        self.assertTrue(d.winfo_exists())
        d.close()
        self.win.update()
        self.assertFalse(d.winfo_exists())

    def test_dialog_answers(self):
        from okul_zili.ui import dialogs

        def answer(value):
            def click():
                d = next(w for w in self.win.winfo_children() if isinstance(w, dialogs._Dialog))
                d._close(value)
            self.win.after(150, click)
        answer(True)
        self.assertIs(dialogs.askyesno("Soru", "Emin misiniz?", parent=self.win), True)
        answer(None)
        self.assertIsNone(dialogs.askyesnocancel("Soru", "Kaydedilsin mi?", parent=self.win))
        answer(True)
        self.assertEqual(dialogs.askstring("Ad", "Yeni ad", initial="Zil", parent=self.win), "Zil")

    def test_leaving_settings_asks_about_changes(self):
        from unittest import mock
        s = self._settings_page()
        self.assertTrue(self.win.show_page("home"))          # değişiklik yok: sorulmaz
        self.assertFalse(s.winfo_exists())
        s = self._settings_page()
        s.cfg["school_name"] = "Değişti"
        entry = self._find(s.tabs.tab("Genel"), __import__("customtkinter").CTkEntry)[0]
        entry.delete(0, "end")
        entry.insert(0, "Yeni Okul")
        with mock.patch("okul_zili.ui.dialogs.askyesnocancel", return_value=None):
            self.assertFalse(self.win.show_page("home"))
        self.assertEqual(self.win.page, "settings")
        with mock.patch("okul_zili.ui.dialogs.askyesnocancel", return_value=True):
            self.assertTrue(self.win.show_page("home"))
        self.assertEqual(self.app.cfg["school_name"], "Yeni Okul")
        self.app.update_config(school_name="Deneme Okulu")

    def test_invalid_field_does_not_hide_other_changes(self):
        from unittest import mock
        self.app.update_config(school_name="")
        s = self._settings_page()
        s.cfg["master_volume"] = 33                          # başka bir bölümde değişiklik
        with mock.patch("okul_zili.ui.dialogs.askyesnocancel", return_value=None) as ask:
            self.assertFalse(self.win.show_page("home"))
        ask.assert_called_once()
        s._cancel_without_prompt()
        self.app.update_config(school_name="Deneme Okulu")

    def test_second_shift_keeps_its_own_mode(self):
        self.app.update_config(level="gelismis", second_shift=dict(
            self.app.cfg["second_shift"], enabled=True, schedule_mode="manual",
            manual_lessons=[["16:30", "17:10"], ["17:20", "18:00"]]))
        s = self._settings_page()
        s._ensure_built("Ders Saatleri")
        s._save()
        self.assertEqual(self.app.cfg["second_shift"]["schedule_mode"], "manual")
        self.app.update_config(level="basit", second_shift=dict(
            self.app.cfg["second_shift"], enabled=False, schedule_mode="auto", manual_lessons=[]))

    def test_help_link_opens_tab_without_changing_level(self):
        self.app.update_config(level="kolay")
        self.win.go("settings:Ders Saatleri")
        end = time.monotonic() + 2           # sekme, sayfa ekrana gelince değişir
        while self.win._settings.tabs.get() != "Ders Saatleri" and time.monotonic() < end:
            self.win.update()
        s = self.win._settings
        self.assertEqual(s.tabs.get(), "Ders Saatleri")
        self.assertTrue(self.win.show_page("home"))          # sorulmadan çıkılır
        self.assertEqual(self.app.cfg["level"], "kolay")
        self.app.update_config(level="basit")

    def test_choosing_temporarily_shown_level_is_kept(self):
        self.app.update_config(level="kolay")
        self.win.go("settings:Zil Sesleri")
        s = self.win._settings
        s._on_level("Basit")
        s._save()
        self.assertEqual(self.app.cfg["level"], "basit")

    def test_manual_to_auto_with_overlapping_hidden_times(self):
        import customtkinter as ctk
        old = {k: self.app.cfg[k] for k in ("schedule_mode", "manual_lessons", "second_shift")}
        self.app.update_config(level="gelismis", schedule_mode="manual", manual_lessons=[["08:00", "12:40"]],
                               second_shift=dict(old["second_shift"], enabled=True, schedule_mode="manual",
                                                 manual_lessons=[["13:00", "14:30"]]))
        s = self._settings_page()
        s._ensure_built("Ders Saatleri")
        seg = next(w for w in self._find(s.tabs.tab("Ders Saatleri"), ctk.CTkSegmentedButton))
        seg._command("Süreleri gireyim, saatler hesaplansın")
        self.assertEqual((s.cfg["schedule_mode"], s.cfg["second_shift"]["schedule_mode"]), ("auto", "auto"))
        s._cancel_without_prompt()
        self.app.update_config(level="basit", **old)

    def test_wheel_scrolls_and_short_list_is_visible(self):
        import datetime as dt
        day = dt.date.today()
        for i in range(60):
            self.app.history.add(day, "09:00", f"Zil {i}", "ogretmen", "rang")
        self.win.show_page("history")
        page = self.win.pages["history"]
        for _ in range(5):
            self.win.update()
        canvas = page.list._parent_canvas
        label = page.pool[3]._parts[3]
        for _ in range(5):
            label._label.event_generate("<Button-5>")
        self.win.update()
        self.assertGreater(canvas.yview()[0], 0)
        page._move(-30)                                       # kayıt olmayan gün
        for _ in range(5):
            self.win.update()
        self.assertEqual(canvas.yview()[0], 0)
        self.assertTrue(page.empty_lbl.winfo_viewable())
        page._move(30)
        self.win.show_page("home")

    def test_reset_keeps_school(self):
        from unittest import mock
        s = self._settings_page()
        with mock.patch("okul_zili.ui.dialogs.askyesno", return_value=True), \
                mock.patch("okul_zili.ui.dialogs.showinfo"):
            s._reset()
        self.assertEqual((s.cfg["school_name"], s.cfg["setup_done"]), ("Deneme Okulu", True))
        s._cancel_without_prompt()

    def test_settings_every_tab_every_level(self):
        from okul_zili import config
        for level in config.LEVELS:
            with self.subTest(level=level):
                self.app.cfg["level"] = level
                s = self._settings_page()
                s.update()
                for tab in list(s.tabs._name_list):
                    s._ensure_built(tab)
                    s.tabs.set(tab)
                    s.update()
                self.assertTrue(s._collect(show_errors=False), level)
                s._cancel_without_prompt()
        self.app.cfg["level"] = "basit"

    def test_settings_save_keeps_background_changes(self):
        import customtkinter as ctk

        def buttons(widget, text):
            found = [widget] if isinstance(widget, ctk.CTkButton) and widget.cget("text") == text else []
            for child in widget.winfo_children():
                found += buttons(child, text)
            return found
        self.app.cfg["level"] = "uzman"
        self.app.cfg["tts"]["offline_voice"] = "HKEY\\Voices\\TTS_MS_TR-TR_TOLGA_11.0"
        s = self._settings_page()
        try:
            for tab in list(s.tabs._name_list):
                s._ensure_built(tab)
            s.update()
            # Ayarlar açıkken ana ekrandan / arka planda yapılan değişiklikler
            self.app.cfg["holidays"] = [{"start": "2026-11-10", "end": "2026-11-10", "name": "Ara tatil"}]
            self.app.cfg["meb_applied"] = {"2026-2027": "abc"}
            # Ek ziller: ortadaki kart silinip yenisi eklenince kartlar üst üste binmemeli
            extra = s.tabs.tab("Ek Ziller")
            flag, friday = buttons(extra, "Pazartesi bayrak töreni")[0], buttons(extra, "Cuma haftayı kapatma")[0]
            flag.invoke()
            friday.invoke()
            buttons(extra, "+ Ek zil ekle")[0].invoke()
            buttons(extra, "Sil")[1].invoke()
            friday.invoke()
            s.update()
            cards = [b.master.master for b in buttons(extra, "Sil")]
            rows = [int(c.grid_info()["row"]) for c in cards]
            self.assertEqual(len(rows), len(set(rows)), rows)
            s._save()
        finally:
            if s.winfo_exists():
                s._cancel_without_prompt()
        cfg = self.app.cfg
        self.assertEqual(cfg["holidays"][0]["name"], "Ara tatil")
        self.assertEqual(cfg["meb_applied"], {"2026-2027": "abc"})
        self.assertEqual(len(cfg["extra_bells"]), 3)
        self.assertEqual(cfg["tts"]["offline_voice"], "HKEY\\Voices\\TTS_MS_TR-TR_TOLGA_11.0")
        self.app.update_config(level="basit", holidays=[], extra_bells=[], meb_applied={})

    def test_dialogs(self):
        from okul_zili.ui.credits import CreditsDialog
        from okul_zili.ui.level_dialog import LevelDialog
        from okul_zili.ui.library_window import LibraryWindow
        from okul_zili.ui.setup_wizard import SetupWizard
        from okul_zili.ui.sound_test import SoundTestDialog
        for make in (lambda: SoundTestDialog(self.win, self.app),
                     lambda: LibraryWindow(self.win, self.app), lambda: LevelDialog(self.win, "basit"),
                     lambda: CreditsDialog(self.win), lambda: SetupWizard(self.win, self.app, on_done=lambda: None)):
            d = make()
            d.update()
            d.destroy()

    def _find(self, widget, cls):
        found = [widget] if isinstance(widget, cls) else []
        for child in widget.winfo_children():
            found += self._find(child, cls)
        return found

    def test_assembly_fields_follow_switch(self):
        # Toplanma zili, Zil Sesleri ve Sesli Anons sekmeleri çizildikten sonra açılınca kartı/metni görünür,
        # kapatılınca gizlenir; kaydedince ses ve metin korunur.
        import customtkinter as ctk
        self.app.cfg["level"] = "uzman"
        self.app.cfg["timing"]["assembly_bell"] = False
        s = self._settings_page()
        try:
            for tab in ("Zil Sesleri", "Sesli Anons", "Ders Saatleri"):
                s._ensure_built(tab)
            s.update()

            def shown():
                return [bool(w.grid_info()) for w in s._assembly_widgets]
            cards = [c for c in self._find(s.tabs.tab("Zil Sesleri"), ctk.CTkLabel)
                     if c.cget("text") == "Toplanma Zili"]
            self.assertEqual(len(cards), 1)
            self.assertTrue(s._assembly_widgets)
            self.assertFalse(any(shown()))
            switch = next(w for w in self._find(s.tabs.tab("Ders Saatleri"), ctk.CTkSwitch)
                          if "toplanır" in w.cget("text"))
            switch.toggle()
            s.update()
            self.assertTrue(all(shown()))
            switch.toggle()
            self.assertFalse(any(shown()))
            switch.toggle()
            s._save()
        finally:
            if s.winfo_exists():
                s._cancel_without_prompt()
        cfg = self.app.cfg
        self.assertTrue(cfg["timing"]["assembly_bell"])
        self.assertEqual(cfg["bells"]["toplanma"]["sound"], config_default("toplanma", "sound"))
        self.assertEqual(cfg["bells"]["toplanma"]["text"], config_default("toplanma", "text"))
        self.app.update_config(level="basit", timing=dict(cfg["timing"], assembly_bell=False))

    def test_morning_card_follows_first_lesson(self):
        # İlk ders 08:30 → 09:00 yapılıp sabit toplanma saati 08:45 girilince kabul edilmeli; yazılar güncellenmeli.
        import customtkinter as ctk
        self.app.cfg["level"] = "uzman"
        s = self._settings_page()
        try:
            s._ensure_built("Ders Saatleri")
            s.update()
            tab = s.tabs.tab("Ders Saatleri")
            entries = self._find(tab, ctk.CTkEntry)
            first = entries[0]
            fixed = [e for e in entries if e.cget("placeholder_text") == "SS:DD"][-1]
            first.delete(0, "end")
            first.insert(0, "09:00")
            first._entry.event_generate("<FocusOut>")
            s.update()
            texts = [w.cget("text") for w in self._find(tab, ctk.CTkSwitch)]
            self.assertIn("09:00  Öğretmen zili (1. ders başlar)", texts)
            self.assertIn("08:58  Öğrenci zili (sabah öğrenciler sınıfa girer)", texts)
            self.assertIn("08:50  Toplanma Zili (öğrenciler toplanır)", texts)
            fixed.insert(0, "08:45")
            self.assertTrue(s._collect(show_errors=False))
            self.assertEqual(s.cfg["timing"]["assembly_time"], "08:45")
            fixed.delete(0, "end")
            fixed.insert(0, "09:05")
            self.assertFalse(s._collect(show_errors=False))   # ilk dersten sonra: reddedilir
        finally:
            s._cancel_without_prompt()
        self.app.cfg["level"] = "basit"

    def test_morning_card_shows_saved_advanced_values(self):
        # Uzman altındaki düzeyde kayıtlı ad, sabit saat ve «öğrenci zili de çalsın» yazılara yansır.
        import customtkinter as ctk
        old = dict(self.app.cfg["timing"])
        self.app.cfg["level"] = "gelismis"
        self.app.cfg["timing"].update(assembly_bell=True, assembly_keep_student=True, assembly_time="08:15",
                                      assembly_name="Bayrak")
        s = self._settings_page()
        try:
            s._ensure_built("Ders Saatleri")
            s.update()
            switches = {w.cget("text"): w.cget("state") for w in self._find(s.tabs.tab("Ders Saatleri"), ctk.CTkSwitch)}
            self.assertIn("08:15  Bayrak (öğrenciler toplanır)", switches)
            self.assertEqual(switches["08:28  Öğrenci zili (sabah öğrenciler sınıfa girer)"], "normal")
        finally:
            s._cancel_without_prompt()
            self.app.cfg["timing"] = old
            self.app.cfg["level"] = "basit"

    def test_main_window_ceremony_state(self):
        import time
        p = self.app.player
        p._ceremony = {"gen": p._gen, "key": "istiklal", "title": "İstiklal Marşı", "started": time.monotonic(),
                       "length": 59.0}
        try:
            self.win._update(__import__("datetime").datetime.now())
            self.assertIn("Durdur", self.win.cer_btns["istiklal"].cget("text"))
        finally:
            p._ceremony = None
        self.win._update(__import__("datetime").datetime.now())


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(_display_available(), "ekran yok")
class StartHiddenTests(unittest.TestCase):
    """Bilgisayar açılınca tepside başlama: simge görünüyorsa pencere gizlenir, görünmüyorsa küçültülür."""

    def _window(self, visible):
        import tkinter
        from types import SimpleNamespace
        from okul_zili.ui.main_window import MainWindow

        class FakeTray:
            available = True

            def is_visible(self):
                return visible

        win = tkinter.Tk()
        win.app = SimpleNamespace(tray=FakeTray())
        win._tray_visible = MainWindow._tray_visible.__get__(win)
        win.start_hidden = MainWindow.start_hidden.__get__(win)
        win.update()
        return win

    def test_hidden_when_tray_visible(self):
        win = self._window(True)
        try:
            win.start_hidden(tries=0)
            win.update()
            self.assertEqual(win.state(), "withdrawn")
        finally:
            win.destroy()

    def test_minimized_when_no_tray(self):
        win = self._window(False)
        calls = []
        win.iconify = lambda: calls.append("iconify")   # sanal ekranda pencere yöneticisi yok
        try:
            win.start_hidden(tries=0)
            win.update()
            self.assertEqual(calls, ["iconify"])
            self.assertNotEqual(win.state(), "withdrawn")   # gizlenmedi: görev çubuğundan geri açılabilir
        finally:
            win.destroy()


@unittest.skipUnless(_display_available(), "ekran yok")
class SoundTestDialogTests(unittest.TestCase):
    """Ses Testi penceresi: düğmeler doğru sesi çalmaya gönderir."""

    def test_buttons_send_sounds_to_player(self):
        import time
        import tkinter
        from types import SimpleNamespace
        from okul_zili import config
        from okul_zili.ui.sound_test import SoundTestDialog

        class FakePlayer:
            ceremony_active = False
            playing = False

            def __init__(self):
                self.calls = []

            def preview_file(self, path, label=""):
                self.calls.append(("file", label))
                return True

            def preview_sound(self, sid, duration):
                self.calls.append(("sound", sid, duration))

            def say(self, text, preview=False):
                self.calls.append(("say", preview))

            def stop_preview(self):
                self.calls.append(("stop",))

        root = tkinter.Tk()
        player = FakePlayer()
        app = SimpleNamespace(cfg=config.default_config(), player=player, now_playing="",
                              volume=SimpleNamespace(state={"device": True, "muted": False, "level": 0.6}))
        try:
            d = SoundTestDialog(root, app)
            d._play_test("sol")
            for _ in range(100):
                if player.calls:
                    break
                time.sleep(0.05)
            d._play_bell("ogretmen")
            d._announce()
            root.update()
            self.assertEqual(player.calls[0], ("file", "Ses testi: Sol hoparlör"))
            self.assertEqual(player.calls[1], ("sound", config.DEFAULT_BELL_SOUND, config.DEFAULT_BELL_SECONDS))
            self.assertEqual(player.calls[2], ("say", True))
            self.assertIn("%60", d.levels.cget("text"))
            player.ceremony_active = True
            d._play_bell("cikis")
            self.assertEqual(len(player.calls), 3)          # tören sürerken çalınmaz
            d._close()
            self.assertEqual(player.calls[-1], ("stop",))
        finally:
            root.destroy()
