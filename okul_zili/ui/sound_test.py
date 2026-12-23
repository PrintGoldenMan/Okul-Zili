"""«Ses Testi» penceresi: hoparlörleri yumuşak deneme sesleriyle (kısa, uzun, yüksek, kısık, sol/sağ…) dener."""

import threading

import customtkinter as ctk

from .. import config, rotation, schedule, test_sounds
from ..config import BELL_NAMES, BELL_TYPES
from . import theme
from .widgets import center_over, fit_to_screen

ICONS = {"kisa": "🔔", "uzun": "🎶", "yuksek": "🔊", "kisik": "🔈", "sol": "◀", "sag": "▶",
         "gezinen": "↔", "bas": "▼", "tiz": "▲"}
ANNOUNCEMENT = "Bu bir ses denemesidir. Bu sesi duyuyorsanız hoparlörler çalışıyor."


class SoundTestDialog(ctk.CTkToplevel):
    def __init__(self, master, app):
        super().__init__(master)
        self.app = app
        self.title("Ses Testi")
        self.configure(fg_color=theme.WINDOW_BG)
        self.transient(master)
        fit_to_screen(self, 860, 640)
        self.protocol("WM_DELETE_WINDOW", self._close)
        test_sounds.prepare_all()   # ilk basışta beklenmesin

        top = ctk.CTkFrame(self, fg_color=theme.HEADER_BG, corner_radius=0)
        top.pack(fill="x")
        ctk.CTkLabel(top, text="🔊  Ses Testi", font=theme.font(20, "bold"), text_color="white").pack(
            anchor="w", padx=20, pady=(14, 0))
        self.levels = ctk.CTkLabel(top, text="", font=theme.font(12), text_color="#b9c7da", anchor="w",
                                   justify="left")
        self.levels.pack(anchor="w", padx=20, pady=(0, 12))

        body = ctk.CTkScrollableFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=12, pady=(10, 0))
        body.grid_columnconfigure((0, 1, 2), weight=1, uniform="t")

        self._section(body, 0, "Deneme sesleri", "Yumuşak çan ve marimba tınıları. Hoparlörün sesi, iki "
                                                 "kanalı ve kalın/ince sesleri doğru verip vermediğini dener.")
        for i, (key, title, desc, *_rest) in enumerate(test_sounds.TESTS):
            self._tile(body, 1 + i // 3, i % 3, f"{ICONS.get(key, '♪')}  {title}", desc,
                       lambda k=key: self._play_test(k))

        row = 1 + (len(test_sounds.TESTS) + 2) // 3
        self._section(body, row, "Okulun zil sesleri", "Şu an seçili zil sesleri, gerçekte çalacakları süreyle.")
        bells = ctk.CTkFrame(body, fg_color="transparent")
        bells.grid(row=row + 1, column=0, columnspan=3, sticky="ew", padx=6, pady=(2, 6))
        cfg = app.cfg
        kinds = list(BELL_TYPES) + (["toplanma"] if cfg["timing"].get("assembly_bell") else [])
        for kind in kinds:
            name = schedule.assembly_name(cfg) if kind == "toplanma" else BELL_NAMES[kind]
            ctk.CTkButton(bells, text=name, height=36, font=theme.font(13, "bold"),
                          fg_color=theme.BELL_COLORS[kind], hover_color=theme.BELL_HOVER[kind],
                          command=lambda k=kind: self._play_bell(k)).pack(side="left", padx=(0, 8))

        self._section(body, row + 2, "Sesli anons", "Anons ayarlarındaki sesle kısa bir deneme cümlesi okunur "
                                                    "(doğal ses için ilk seferde internet gerekir).")
        ctk.CTkButton(body, text="📢  Anons denemesi", height=36, font=theme.font(13, "bold"),
                      command=self._announce).grid(row=row + 3, column=0, sticky="w", padx=6, pady=(2, 10))

        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.pack(fill="x", padx=16, pady=(6, 14))
        self.status = ctk.CTkLabel(bottom, text="", anchor="w", font=theme.font(13))
        self.status.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(bottom, text="Kapat", width=100, fg_color="transparent", hover_color=theme.ROW_ALT, border_width=1,
                      text_color=theme.TEXT, command=self._close).pack(side="right")
        ctk.CTkButton(bottom, text="■  Durdur", width=110, fg_color=theme.DANGER, hover_color=theme.DANGER_HOVER,
                      command=self._stop).pack(side="right", padx=8)

        self._message = ""
        self.bind("<Escape>", lambda e: self._close())
        self._center_job = self.after(50, lambda: (center_over(self), self.lift(), self.focus_force()))
        self._poll_job = None
        self._req = 0          # son deneme isteğinin sırası: üretilmekte olan eski istek çalmaz
        self._poll()

    # -- yapı --------------------------------------------------------------------

    def _section(self, parent, row, title, subtitle):
        box = ctk.CTkFrame(parent, fg_color="transparent")
        box.grid(row=row, column=0, columnspan=3, sticky="ew", padx=6, pady=(10, 2))
        ctk.CTkLabel(box, text=title, font=theme.font(15, "bold"), anchor="w").pack(anchor="w")
        ctk.CTkLabel(box, text=subtitle, font=theme.font(12), text_color=theme.MUTED, anchor="w",
                     justify="left", wraplength=780).pack(anchor="w")

    def _tile(self, parent, row, column, title, desc, command):
        card = ctk.CTkFrame(parent, fg_color=theme.CARD_BG, corner_radius=12)
        card.grid(row=row, column=column, sticky="nsew", padx=6, pady=6)
        ctk.CTkButton(card, text=title, height=38, font=theme.font(14, "bold"), command=command).pack(
            fill="x", padx=10, pady=(10, 4))
        ctk.CTkLabel(card, text=desc, font=theme.font(12), text_color=theme.MUTED, wraplength=230,
                     justify="left", anchor="w").pack(fill="x", padx=12, pady=(0, 10))

    # -- çalma -------------------------------------------------------------------

    def _blocked(self) -> bool:
        if self.app.player.ceremony_active:
            self._message = "Tören sürerken ses denemesi yapılamaz."
            return True
        return False

    def _play_test(self, key):
        if self._blocked():
            return
        self._message = "Hazırlanıyor…"
        self._req += 1
        req = self._req

        def work():   # ses dosyası henüz üretilmediyse arayüz donmasın
            try:
                path = test_sounds.path(key)
            except Exception:  # noqa: BLE001
                self._message = "Deneme sesi hazırlanamadı."
                return
            if req != self._req:   # bu arada başka bir deneme istendi, Durdur ya da kapatma geldi
                return
            if not self.app.player.preview_file(path, label=f"Ses testi: {test_sounds.NAMES[key]}"):
                self._message = "Tören sürerken ses denemesi yapılamaz."
            else:
                self._message = ""
        threading.Thread(target=work, name="ses-testi", daemon=True).start()

    def _play_bell(self, kind):
        if self._blocked():
            return
        bell = self.app.cfg["bells"][kind]
        self.app.player.preview_sound(rotation.effective_sound(bell), config.ring_seconds(bell.get("duration")))

    def _announce(self):
        if self._blocked():
            return
        self.app.player.say(ANNOUNCEMENT, preview=True)
        self._message = "Anons hazırlanıyor…"

    # -- durum -------------------------------------------------------------------

    def _poll(self):
        if not self.winfo_exists():
            return
        player = self.app.player
        if player.playing:
            self._message = ""
            text, color = f"▶  Çalıyor: {self.app.now_playing}", theme.SUCCESS
        else:
            text, color = self._message or "Bir sese basın.", theme.MUTED
        if self.status.cget("text") != text:
            self.status.configure(text=text, text_color=color)
        levels = f"Programın ses düzeyi: %{self.app.cfg['master_volume']}"
        state = self.app.volume.state
        if state:
            if not state.get("device"):
                levels += "   ·   ⚠ Hoparlör / ses aygıtı bulunamadı"
            elif state.get("muted"):
                levels += "   ·   ⚠ Bilgisayarın sesi KAPALI"
            else:
                levels += f"   ·   Bilgisayarın ses düzeyi: %{state.get('level', 0) * 100:.0f}"
        levels += "\nZil çalarken denemeyin: deneme sesi, gerçek zil bitince çalar."
        if self.levels.cget("text") != levels:
            self.levels.configure(text=levels)
        self._poll_job = self.after(250, self._poll)

    def _stop(self):
        self._req += 1         # üretilmekte olan deneme de çalmasın
        self.app.player.stop_preview()

    def _close(self):
        self._stop()           # yalnızca deneme seslerini durdurur, gerçek zillere dokunmaz
        self.destroy()

    def destroy(self):
        for job in (self._center_job, self._poll_job):   # kapanınca bekleyen zamanlayıcılar iptal edilir
            if job is not None:
                try:
                    self.after_cancel(job)
                except Exception:  # noqa: BLE001
                    pass
        super().destroy()
