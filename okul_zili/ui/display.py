"""Tam ekran gösterge: koridordaki ekran ya da televizyon için büyük saat, şu anki ders ve kalan süre."""

import logging

import customtkinter as ctk

from .. import clock
from ..turkish import long_date
from . import theme

log = logging.getLogger(__name__)

BG, FG, SOFT, BLUE = "#0d1a2d", "#ffffff", "#a9bdd8", "#7db4ff"


class DisplayWindow(ctk.CTkToplevel):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.app = window.app
        self.title("Okul Zili – Tam ekran")
        self.configure(fg_color=BG, cursor="none")
        x, y = window.winfo_rootx(), window.winfo_rooty()
        self.geometry(f"900x560+{max(0, x)}+{max(0, y)}")    # programın bulunduğu ekranda açılsın
        self.grid_columnconfigure(0, weight=1)
        for row, weight in ((0, 1), (2, 3), (4, 2), (7, 2)):
            self.grid_rowconfigure(row, weight=weight)

        def label(row, color, weight="normal", sticky=""):
            lbl = ctk.CTkLabel(self, text="", text_color=color, font=ctk.CTkFont(size=30, weight=weight))
            lbl.grid(row=row, column=0, sticky=sticky, padx=30)
            return lbl
        self.school = label(0, SOFT, "bold", "s")
        self.date = label(1, SOFT)
        self.clock = label(2, FG, "bold")
        self.status = label(3, BLUE, "bold")
        self.detail = label(4, FG, "normal", "n")
        self.bar = ctk.CTkProgressBar(self, height=22, corner_radius=11, progress_color=BLUE, fg_color="#22385a")
        self.bar.grid(row=5, column=0, sticky="ew")
        self.next = label(6, FG, "bold")
        self.hint = ctk.CTkLabel(self, text="Çıkmak için Esc tuşuna ya da ekrana basın", text_color=SOFT,
                                 font=theme.font(18))
        self.hint.grid(row=7, column=0, sticky="s", pady=18)
        # Oranlar: (yazı, ekran yüksekliğine göre boy, en uzun yazının sığması için genişlik payı)
        self._sizes = ((self.school, .042), (self.date, .040), (self.clock, .27), (self.status, .075),
                       (self.detail, .050), (self.next, .055))
        self._size = None
        self._job = None
        self.bind("<Configure>", self._fit)
        for event in ("<Escape>", "<F11>"):
            self.bind(event, lambda e: self.close())
        self.after(400, lambda: self.winfo_exists() and self.bind("<Button-1>", lambda e: self.close()))
        self.after(8000, lambda: self.winfo_exists() and self.hint.configure(text=""))
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.after(60, self._go_full)
        self._tick()

    def _go_full(self):
        try:
            self.attributes("-fullscreen", True)
        except Exception:  # noqa: BLE001 - pencere yöneticisi desteklemiyorsa ekranı kapla
            log.info("Tam ekran açılamadı", exc_info=True)
            self.geometry(f"{self.winfo_screenwidth()}x{self.winfo_screenheight()}+0+0")
        self.lift()
        self.focus_force()

    def _fit(self, _event=None):
        size = (self.winfo_width(), self.winfo_height())
        if size == self._size or size[1] < 50:
            return
        self._size = size
        try:
            scale = ctk.ScalingTracker.get_window_scaling(self)
        except Exception:  # noqa: BLE001
            scale = 1.0
        # Dar ve uzun (dikey) ekranlarda da sığsın diye genişlik de hesaba katılır.
        h = min(size[1], size[0] * 0.62) / scale
        for lbl, ratio in self._sizes:
            lbl.configure(font=ctk.CTkFont(size=max(14, int(h * ratio)),
                                           weight="normal" if lbl in (self.date, self.detail) else "bold"),
                          wraplength=size[0] / scale * 0.92)
        self.bar.grid_configure(padx=int(size[0] / scale * 0.14))

    def _tick(self):
        if not self.winfo_exists():
            return
        now = clock.now()
        self._job = self.after(1000 - now.microsecond // 1000 + 5, self._tick)
        try:
            self._update(now)
        except Exception:  # noqa: BLE001
            log.exception("Tam ekran güncellenemedi")

    def _update(self, now):
        from .pages import countdown, put
        cfg = self.app.cfg
        put(self.school, text=cfg.get("school_name") or "Okul Zili")
        put(self.date, text=long_date(now.date()))
        put(self.clock, text=now.strftime("%H:%M:%S"))
        title, detail, prog = self.window.status_now(now)
        put(self.status, text=title)
        put(self.detail, text=detail)
        if prog is None:
            self.bar.grid_remove()
        else:
            self.bar.grid()
            self.bar.set(prog)
        silent = not cfg.get("auto_ring", True) or cfg.get("skip_date") == now.date().isoformat()
        nxt = None if silent else self.app.scheduler.next_event(now)
        put(self.next, text=f"{nxt.time_str}  {nxt.label}  ·  {countdown(nxt, now)}" if nxt else
            ("Ziller kapalı" if silent else ""))

    def close(self):
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None
        self.destroy()
