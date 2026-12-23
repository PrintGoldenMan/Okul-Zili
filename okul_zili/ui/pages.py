"""Ana penceredeki sayfalar: Ana Ekran, Bugünün Zilleri, Zil Çal, Zil Geçmişi ve Yardım.

Her sayfa bir işi yapar. Sayfalar ilk açıldıklarında kurulur; ana pencere görünen sayfanın update_page
işlevini saniyede bir çağırır.
"""

import datetime as dt
import webbrowser

import customtkinter as ctk

from .. import APP_NAME, ISSUES_URL, __version__, ceremony, clock, config, history, rotation, schedule, sounds
from ..config import BELL_NAMES
from ..turkish import long_date
from . import dialogs, theme
from .icons import icon
from .widgets import Card, Scroll, elide


def put(widget, **kw):
    """Yalnızca değişen özellikleri yazar (saniyede bir güncellenen yazılar titremesin)."""
    old = getattr(widget, "_last_put", {})
    new = {k: v for k, v in kw.items() if old.get(k, _NONE) != v}
    if new:
        widget.configure(**new)
        widget._last_put = {**old, **new}


_NONE = object()


def on_width(frame, fn):
    """Kutunun genişliği değişince fn(ölçeklenmemiş genişlik) çağrılır (yazılar genişliğe göre sarılsın)."""
    last = [0]

    def changed(event):
        width = int(event.width / frame._get_widget_scaling())
        if abs(width - last[0]) > 4:
            last[0] = width
            fn(width)
    frame.bind("<Configure>", changed, add="+")


MAX_LATER = 7      # ana ekrandaki «Sonrakiler» listesinin en çok satırı


def countdown(event, now) -> str:
    secs = max(0, event.minute * 60 - (now.hour * 3600 + now.minute * 60 + now.second))
    h, rem = divmod(secs, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h} saat {m} dakika sonra"
    return f"{m} dakika {s:02d} saniye sonra" if m else f"{s} saniye sonra"


class Page(ctk.CTkFrame):
    """Başlıklı sayfa. scroll=True ise içerik (self.body) dikey kaydırılır."""

    TITLE = ""
    SUBTITLE = ""
    SCROLL = False

    def __init__(self, master, window):
        super().__init__(master, fg_color="transparent")
        self.window = window
        self.app = window.app
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.head = None
        if self.TITLE:
            self.head = ctk.CTkFrame(self, fg_color="transparent")
            self.head.grid(row=0, column=0, sticky="ew", padx=24, pady=(18, 4))
            self.head.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(self.head, text=self.TITLE, font=theme.font(26, "bold"), anchor="w").grid(
                row=0, column=0, sticky="w")
            self.subtitle = ctk.CTkLabel(self.head, text=self.SUBTITLE, font=theme.font(15),
                                         text_color=theme.MUTED, anchor="w")
            self.subtitle.grid(row=1, column=0, sticky="w")
        if self.SCROLL:
            self.body = Scroll(self, fg_color="transparent")
            self.body.grid(row=1, column=0, sticky="nsew", padx=(14, 8), pady=(4, 8))
        else:
            self.body = ctk.CTkFrame(self, fg_color="transparent")
            self.body.grid(row=1, column=0, sticky="nsew", padx=24, pady=(8, 14))
        self.body.grid_columnconfigure(0, weight=1)
        self.build(self.body)

    def build(self, b):
        raise NotImplementedError

    def refresh(self):
        """Ayarlar değişti ya da sayfa yeniden açıldı."""

    def update_page(self, now):
        """Saniyede bir (yalnızca sayfa görünürken)."""


# -- Ana Ekran --------------------------------------------------------------------------------------------


class HomePage(Page):
    def build(self, b):
        self.grid_rowconfigure(0, weight=0)
        self._compact = None
        self._tiny = False
        self._later_count = 3
        b.grid_rowconfigure(1, weight=1)

        # Şu an
        self.now_card = ctk.CTkFrame(b, fg_color=theme.CARD_BG, corner_radius=18)
        self.now_card.grid(row=0, column=0, sticky="ew")
        self.now_card.grid_columnconfigure(1, weight=1)
        left = ctk.CTkFrame(self.now_card, fg_color="transparent")
        left.grid(row=0, column=0, padx=(28, 24), pady=14)
        self.date_lbl = ctk.CTkLabel(left, text="", font=theme.font(16), text_color=theme.MUTED)
        self.date_lbl.pack(anchor="w")
        self.clock_lbl = ctk.CTkLabel(left, text="", font=ctk.CTkFont(size=72, weight="bold"))
        self.clock_lbl.pack(anchor="w")
        right = ctk.CTkFrame(self.now_card, fg_color="transparent")
        right.grid(row=0, column=1, sticky="ew", padx=(8, 28), pady=8)
        ctk.CTkLabel(right, text="ŞU AN", font=theme.font(13, "bold"), text_color=theme.MUTED, height=20).pack(
            anchor="w")
        self.status_lbl = ctk.CTkLabel(right, text="", font=theme.font(26, "bold"), text_color=theme.ACCENT,
                                       anchor="w", justify="left", wraplength=420)
        self.status_lbl.pack(anchor="w")
        self.status_detail = ctk.CTkLabel(right, text="", font=theme.font(16), text_color=theme.MUTED, anchor="w",
                                          justify="left", wraplength=420)
        self.status_detail.pack(anchor="w")
        self.progress = ctk.CTkProgressBar(right, height=14, corner_radius=7, progress_color=theme.ACCENT,
                                           fg_color=theme.SOFT_BLUE)
        self.progress.pack(fill="x", pady=(10, 0))

        # Sıradaki zil + sonrakiler
        mid = ctk.CTkFrame(b, fg_color="transparent")
        mid.grid(row=1, column=0, sticky="nsew", pady=14)
        mid.grid_columnconfigure((0, 1), weight=1, uniform="m")
        mid.grid_rowconfigure(0, weight=1)
        nxt = Card(mid, "Sıradaki zil", corner_radius=18)
        nxt.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        n = nxt.body
        n.grid_columnconfigure(9, weight=0)
        n.grid_columnconfigure(1, weight=1)
        n.grid_rowconfigure((0, 4), weight=1)
        self.next_time = ctk.CTkLabel(n, text="", font=theme.font(60, "bold"))
        self.next_time.grid(row=1, column=0, sticky="w", padx=(0, 18))
        self.next_chip = ctk.CTkLabel(n, text="", corner_radius=9, text_color="white", font=theme.font(19, "bold"),
                                      height=42, padx=6)
        self.next_chip.grid(row=1, column=1, sticky="w")
        self.next_left = ctk.CTkLabel(n, text="", font=theme.font(22, "bold"), text_color=theme.ACCENT, anchor="w")
        self.next_left.grid(row=2, column=0, columnspan=2, sticky="w")
        self.next_note = ctk.CTkLabel(n, text="", font=theme.font(16), text_color=theme.MUTED, anchor="w",
                                      justify="left", wraplength=380)
        self.next_note.grid(row=3, column=0, columnspan=2, sticky="w", pady=(4, 0))

        later = Card(mid, "Sonrakiler", corner_radius=18)
        later.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
        ctk.CTkButton(later, text="Hepsini gör", width=110, height=30, font=theme.font(14),
                      command=lambda: self.window.show_page("today"), **theme.OUTLINE).grid(
            row=0, column=0, sticky="e", padx=14, pady=(12, 0))
        self.later_body = later.body
        self.later_body.grid_columnconfigure(2, weight=1)
        self.later_body.grid_columnconfigure(9, weight=0)
        self._later_width = 200
        on_width(later, self._set_later_width)
        self.later_rows = []
        for i in range(MAX_LATER):
            row = (ctk.CTkLabel(later.body, text="", font=theme.font(18, "bold"), width=62, anchor="w"),
                   ctk.CTkLabel(later.body, text="", font=theme.font(16), text_color=theme.TEXT, anchor="w"),
                   ctk.CTkLabel(later.body, text="", font=theme.font(15), text_color=theme.MUTED, anchor="w"))
            for c, w in enumerate(row):
                w.grid(row=i, column=c, sticky="w", padx=(0, 12), pady=3)
            self.later_rows.append(row)

        # Büyük düğmeler
        self.actions = ctk.CTkFrame(b, fg_color="transparent")
        self.actions.grid(row=2, column=0, sticky="ew")
        self.actions.grid_columnconfigure((0, 1, 2), weight=1, uniform="a")
        self.ring_btn = ctk.CTkButton(self.actions, text="  Zil çal", height=60, corner_radius=14,
                                      font=theme.font(18, "bold"), image=icon("bell", 24),
                                      command=lambda: self.window.show_page("ring"))
        self.ring_btn.grid(row=0, column=0, sticky="ew", padx=(0, 7))
        self.cer_btns = ceremony_buttons(self.actions, self.window, 60)
        for i, btn in enumerate(self.cer_btns.values()):
            btn.grid(row=0, column=i + 1, sticky="ew", padx=(7, 7 if i == 0 else 0))

        # Bugün nasıl bir gün?
        self.day_card = ctk.CTkFrame(b, fg_color=theme.CARD_BG, corner_radius=18)
        self.day_card.grid(row=3, column=0, sticky="ew", pady=(14, 0))
        self.day_card.grid_columnconfigure((0, 1, 2), weight=1, uniform="d")
        self.day_title = ctk.CTkLabel(self.day_card, text="Bugün ziller nasıl çalsın?", font=theme.font(17, "bold"),
                                      anchor="w")
        self.day_title.grid(row=0, column=0, columnspan=3, sticky="w", padx=20, pady=(12, 6))
        self.day_btns = {}
        for i, (key, text, img) in enumerate((("normal", "Normal", "bell"), ("short", "Kısa dersler", "short"),
                                              ("off", "Bugün çalmasın", "bell_off"))):
            btn = ctk.CTkButton(self.day_card, text=f"  {text}", height=50, corner_radius=12, border_width=2,
                                font=theme.font(16, "bold"), image=icon(img, 22, theme.TEXT),
                                command=lambda k=key: self.window.set_day_mode(k))
            btn.grid(row=1, column=i, sticky="ew", padx=(16 if i == 0 else 6, 16 if i == 2 else 6), pady=(0, 14))
            btn._img = img
            self.day_btns[key] = btn

    def layout(self, compact, room):
        """Kısa ekranlarda (ör. 1366x768 ve %125 ölçek, 1024x600) her şey kaydırmadan sığsın.
        room: pencerenin kullanılabilir yüksekliği; «Sonrakiler» listesi buna göre uzar."""
        count = max(2, min(3, int((room - 470) // 34))) if compact else max(3, min(MAX_LATER, int((room - 520) // 34)))
        if count != self._later_count:
            self._later_count = count
            for i, row in enumerate(self.later_rows):
                for w in row:
                    w.grid() if i < count else w.grid_remove()
            self.update_page(clock.now())
        tiny = room < 480        # en küçük pencere ve uyarı şeridi birlikte: başlık satırı da kaldırılır
        if tiny != self._tiny:
            self._tiny = tiny
            self.day_title.grid_remove() if tiny else self.day_title.grid()
        if compact == self._compact:
            return
        self._compact = compact
        self.next_left.configure(font=theme.font(18 if compact else 22, "bold"))
        self.clock_lbl.configure(font=ctk.CTkFont(size=46 if compact else 72, weight="bold"))
        self.status_lbl.configure(font=theme.font(21 if compact else 26, "bold"))
        self.next_time.configure(font=theme.font(38 if compact else 60, "bold"))
        for w in [self.ring_btn, *self.cer_btns.values()]:
            w.configure(height=46 if compact else 60, font=theme.font(16 if compact else 18, "bold"))
        for w in self.day_btns.values():
            w.configure(height=40 if compact else 50)
        self.day_title.grid_configure(pady=(6, 2) if compact else (12, 6))
        for w in self.day_btns.values():
            w.grid_configure(pady=(0, 8 if compact else 14))
        self.day_card.grid_configure(pady=(8 if compact else 14, 0))
        self.actions.master.winfo_children()[1].grid_configure(pady=8 if compact else 14)
        self.clock_lbl.master.grid_configure(pady=4 if compact else 14)
        self.body.grid_configure(pady=(10, 6) if compact else (18, 14))
        self.update_page(clock.now())

    def update_page(self, now):
        cfg = self.app.cfg
        put(self.clock_lbl, text=now.strftime("%H:%M:%S"))
        put(self.date_lbl, text=long_date(now.date()))
        title, detail, prog = self.window.status_now(now)
        put(self.status_lbl, text=title)
        put(self.status_detail, text=detail)
        if prog is None:
            if self.progress.winfo_manager():
                self.progress.pack_forget()
        else:
            if not self.progress.winfo_manager():
                self.progress.pack(fill="x", pady=(10, 0))
            self.progress.set(prog)

        silent = not cfg.get("auto_ring", True) or cfg.get("skip_date") == now.date().isoformat()
        nxt = None if silent else self.app.scheduler.next_event(now)
        if nxt is None:
            put(self.next_time, text="—")
            put(self.next_chip, text="Ziller kapalı" if silent else "Bugün başka zil yok", fg_color=theme.DONE_CHIP,
                text_color=theme.DONE_CHIP_TEXT)
            put(self.next_left, text="")
            self._show_next_day(now)
        else:
            put(self.next_time, text=nxt.time_str)
            put(self.next_chip, text=nxt.label, fg_color=theme.BELL_COLORS[nxt.kind], text_color="white")
            put(self.next_left, text=countdown(nxt, now))
            put(self.next_note, text=nxt.note)
        # Dar düzende not yalnızca başka zil yokken (ör. «Sonraki okul günü…») gösterilir.
        show_note = not self._compact or nxt is None
        if show_note != bool(self.next_note.winfo_manager()):
            self.next_note.grid() if show_note else self.next_note.grid_remove()
        events = self.app.scheduler.today_events()
        later = [e for e in events if nxt is not None and not e.off
                 and (e.minute, events.index(e)) > (nxt.minute, next(i for i, x in enumerate(events)
                                                                     if x.key == nxt.key))][:self._later_count]
        for i, row in enumerate(self.later_rows):
            e = later[i] if i < len(later) else None
            empty = "Bugün başka zil yok." if i == 0 and nxt is not None else ""
            put(row[0], text=e.time_str if e else "")
            put(row[1], text=elide(e.label, row[1].cget("font"), 125) if e else empty)
            put(row[2], text=self._short_note(e.note) if e else "")
        self._update_day(cfg, now)

    def _short_note(self, note):
        """Dar pencerede not kesilmesin: önce ayrıntı («· Teneffüs (10 dk)») atılır, sonra «…» konur."""
        font, width = self.later_rows[0][2].cget("font"), self._later_width
        if font.measure(note) > width:
            note = note.split(" · ")[0]
        return elide(note, font, width)

    def _set_later_width(self, width):
        self._later_width = width - 230

    def _show_next_day(self, now):
        """Bugün zil kalmadıysa sonraki okul gününü söyler (saatte bir değil, gün ve ayar değişince hesaplanır)."""
        sig = (now.date(), self.window.config_version)
        if getattr(self, "_next_day_sig", None) != sig:
            self._next_day_sig = sig
            found = schedule.next_school_day(self.app.cfg, now.date())
            self._next_day = f"Sonraki okul günü: {long_date(found[0])}, ilk zil {found[1].time_str}" if found else ""
        text = self._next_day if self.app.cfg.get("auto_ring", True) else "Açılana kadar hiçbir zil çalmaz."
        put(self.next_note, text=text)

    def _update_day(self, cfg, now):
        iso = now.date().isoformat()
        school = schedule.is_school_day(cfg, now.date())
        if not cfg.get("auto_ring", True):
            mode = None
        elif cfg.get("skip_date") == iso:
            mode = "off"
        elif (cfg.get("short_day") or {}).get("date") == iso:
            mode = "short"
        else:
            mode = "normal"
        state = (mode, school)
        if state == getattr(self, "_day_state", None):
            return
        self._day_state = state
        put(self.day_title, text="Bugün ziller nasıl çalsın?" if school else "Bugün okul yok, ziller çalmayacak")
        for key, btn in self.day_btns.items():
            on = school and key == mode
            color = theme.DANGER if key == "off" else theme.ACCENT
            btn.configure(state="normal" if school else "disabled",
                          fg_color=color if on else "transparent", border_color=color if on else theme.BORDER,
                          text_color="white" if on else theme.TEXT, hover_color=color if on else theme.ROW_ALT,
                          image=icon(btn._img, 22, "#ffffff" if on else theme.TEXT))


def ceremony_buttons(parent, window, height):
    out = {}
    for key in ceremony.KEYS:
        out[key] = ctk.CTkButton(parent, text="  " + ceremony.name(key), height=height, corner_radius=14,
                                 font=theme.font(18, "bold"), fg_color=theme.CEREMONY, image=icon("flag", 22),
                                 hover_color=theme.CEREMONY_HOVER, command=lambda k=key: window.ceremony_click(k))
    return out


# -- Bugünün zilleri --------------------------------------------------------------------------------------


class TodayPage(Page):
    TITLE = "Bugünün Zilleri"

    def build(self, b):
        self.rows = []          # bugünün zillerini gösteren satırlar
        self.pool = []          # kurulmuş bütün satırlar (yeniden kullanılır; silip çizmek yavaştı)
        self._note_width = 300
        self._sig = self._row_state = None
        box = ctk.CTkFrame(self.head, fg_color=theme.CARD_BG, corner_radius=14)
        box.grid(row=0, column=1, rowspan=2, sticky="e")
        self.auto_var = ctk.BooleanVar(value=True)
        ctk.CTkSwitch(box, text="Ziller otomatik çalsın", variable=self.auto_var, font=theme.font(16, "bold"),
                      switch_width=52, switch_height=26, command=self._toggle_auto).pack(padx=18, pady=12)
        b.grid_rowconfigure(0, weight=1)
        card = ctk.CTkFrame(b, fg_color=theme.CARD_BG, corner_radius=18)
        card.grid(row=0, column=0, sticky="nsew")
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(0, weight=1)
        self.list = Scroll(card, fg_color="transparent")
        self.list.grid(row=0, column=0, sticky="nsew", padx=8, pady=10)
        self.list.grid_columnconfigure(0, weight=1)
        self.empty_lbl = ctk.CTkLabel(self.list, text="", text_color=theme.MUTED, font=theme.font(19),
                                      justify="center")
        self.empty_lbl.grid(row=0, column=0, pady=60, sticky="ew")
        self.empty_lbl.grid_remove()
        on_width(card, self._fit)

    def refresh(self):
        self.auto_var.set(self.app.cfg.get("auto_ring", True))
        self._sig = None

    def _toggle_auto(self):
        self.window.set_auto(bool(self.auto_var.get()))
        self.auto_var.set(self.app.cfg.get("auto_ring", True))

    def update_page(self, now):
        cfg = self.app.cfg
        events = self.app.scheduler.today_events()
        sig = (now.date(), tuple(e.key + e.note + e.off for e in events))
        if sig != self._sig:
            self._sig = sig
            self._row_state = None
            put(self.subtitle, text=self._summary(cfg, now, events))
            self._rebuild(events)
        silent = not cfg.get("auto_ring", True) or cfg.get("skip_date") == now.date().isoformat()
        self._style(None if silent else self.app.scheduler.next_event(now), silent)

    def _summary(self, cfg, now, events):
        name = schedule.holiday_name(cfg, now.date())
        if name:
            return f"Tatil: {name}"
        if not events:
            return "Bugün okul günü değil"
        shifts = schedule.shifts_for_weekday(schedule.config_for_date(cfg, now.date()), now.weekday())
        active = sum(1 for e in events if not e.off)
        if len(shifts) > 1:
            text = " + ".join(f"{n} {len(rows)} ders" for _, n, rows, _ in shifts)
        else:
            text = f"{len(shifts[0][2])} ders"
        text += f", {active} zil"
        if active != len(events):
            text += f" ({len(events) - active} zil kapalı)"
        profile = schedule.profile_name_for_date(cfg, now.date())
        return text + (f" · Program: {profile}" if profile else "")

    def _rebuild(self, events):
        self.rows = []
        put(self.empty_lbl, text="")
        self.empty_lbl.grid_remove()
        if not events:
            for row in self.pool:
                row.grid_remove()
            self.list.to_top()
            today = clock.today()
            holiday = schedule.holiday_name(self.app.cfg, today)
            text = (f"Bugün tatil: {holiday}" if holiday else "Bugün okul günü değil.") + "\nZil çalmayacak."
            nxt = schedule.next_school_day(self.app.cfg, today)
            if nxt:
                text += f"\n\nSonraki okul günü: {long_date(nxt[0])}\nİlk zil: {nxt[1].time_str}"
            put(self.empty_lbl, text=text)
            self.empty_lbl.grid()
            return
        for i, e in enumerate(events):
            if i == len(self.pool):
                self.pool.append(self._new_row(i))
            row = self.pool[i]
            row._event = e
            _, time, chip, _, btn = row._parts
            put(time, text=e.time_str)
            put(chip, text=e.label)
            put(btn, text="Geri aç" if e.off else "Bugün çalma")
            btn.grid() if e.off in ("", "Bugün kapalı") else btn.grid_remove()
            row.grid()
            self.rows.append(row)
        for row in self.pool[len(events):]:
            row.grid_remove()

    def _new_row(self, i):
        row = ctk.CTkFrame(self.list, corner_radius=10)
        row.grid(row=i + 1, column=0, sticky="ew", pady=2, padx=4)
        row.grid_columnconfigure(3, weight=1)
        mark = ctk.CTkLabel(row, text="", width=26)
        mark.grid(row=0, column=0, padx=(10, 2), pady=8)
        time = ctk.CTkLabel(row, text="", font=theme.font(18, "bold"), width=64)
        time.grid(row=0, column=1)
        chip = ctk.CTkLabel(row, text="", width=132, height=30, corner_radius=8, font=theme.font(14, "bold"))
        chip.grid(row=0, column=2, padx=10)
        note = ctk.CTkLabel(row, text="", anchor="w", justify="left", font=theme.font(15),
                            wraplength=self._note_width)
        note.grid(row=0, column=3, sticky="ew")
        btn = ctk.CTkButton(row, text="", width=112, height=32, font=theme.font(14),
                            command=lambda: self.window.toggle_bell_today(row._event), **theme.OUTLINE)
        btn.grid(row=0, column=4, padx=(6, 10))
        row._parts = (mark, time, chip, note, btn)
        return row

    def _fit(self, width):
        self._note_width = max(120, width - 420)
        for row in self.pool:
            row._parts[3].configure(wraplength=self._note_width)

    def _style(self, nxt, silent):
        sched = self.app.scheduler
        rows = self.rows
        state = (nxt.key if nxt else None, silent, tuple(sched.was_fired(r._event) for r in rows))
        if state == self._row_state:
            return
        self._row_state = state
        for i, row in enumerate(rows):
            e = row._event
            mark, time, chip, note, btn = row._parts
            done = sched.was_fired(e)
            is_next = nxt is not None and e.key == nxt.key
            grey = done or bool(e.off) or silent
            put(row, fg_color=theme.ROW_NEXT if is_next else (theme.ROW_ALT if i % 2 else "transparent"))
            put(time, text_color=theme.MUTED if grey else theme.TEXT)
            put(note, text_color=theme.MUTED if grey else theme.TEXT,
                           text=f"{e.off} – {e.note}" if e.off else
                           (f"{e.note}  ·  SIRADAKİ" if is_next else e.note))
            put(chip, fg_color=theme.DONE_CHIP if grey else theme.BELL_COLORS[e.kind],
                           text_color=theme.DONE_CHIP_TEXT if grey else "white")
            put(mark, image=icon("bell_off", 18, theme.MUTED) if e.off else
                           icon("check", 18, theme.MUTED) if done else
                           icon("bell", 18, theme.BELL_COLORS[e.kind]))
            if done:
                btn.grid_remove()
        if nxt is not None and rows:
            idx = next((i for i, r in enumerate(rows) if r._event.key == nxt.key), 0)
            try:   # sıradaki zil, üstünde birkaç satır geçmişle görünsün
                self.list.update_idletasks()
                self.list._parent_canvas.yview_moveto(max(0.0, (idx - 2) / len(rows)))
            except Exception:  # noqa: BLE001 - customtkinter iç yapısı değişirse kaydırma yapılmaz
                pass


# -- Zil Çal ----------------------------------------------------------------------------------------------


class RingPage(Page):
    TITLE = "Zil Çal"
    SUBTITLE = "Bir düğmeye basın. Çalmadan önce sorulur; durdurmak için aşağıdaki «Sustur»a basın."
    SCROLL = True

    def build(self, b):
        self._sig = None

    def refresh(self):
        cfg = self.app.cfg
        extras = [e for e in cfg.get("extra_bells", []) if e.get("enabled", True)]
        sig = (cfg["timing"].get("assembly_bell"), schedule.assembly_name(cfg), bool(cfg["tts"].get("enabled")),
               (cfg.get("ceremony") or {}).get("show", True), str(extras))
        if sig == self._sig:
            return
        self._sig = sig
        b = self.body
        for w in b.winfo_children():
            w.destroy()
        r = 0
        bells = Card(b, "Okul zilleri", corner_radius=18)
        bells.grid(row=r, column=0, sticky="ew", padx=8, pady=7)
        bells.body.grid_columnconfigure(9, weight=0)
        bells.body.grid_columnconfigure((0, 1, 2), weight=1, uniform="z")
        notes = {"ogrenci": "Sınıfa giriş", "ogretmen": "Ders başlar", "cikis": "Ders biter",
                 "toplanma": "Öğrenciler toplanır"}
        kinds = list(config.BELL_TYPES) + (["toplanma"] if cfg["timing"].get("assembly_bell") else [])
        for i, kind in enumerate(kinds):
            name = schedule.assembly_name(cfg) if kind == "toplanma" else BELL_NAMES[kind]
            self._big(bells.body, i, name, notes[kind], theme.BELL_COLORS[kind], theme.BELL_HOVER[kind],
                      lambda k=kind: self.window.ring_now(k))
        for j, e in enumerate(extras):
            self._big(bells.body, len(kinds) + j, e.get("label") or "Ek Zil", "Ek zil", theme.BELL_COLORS["ek"],
                      theme.BELL_HOVER["ek"], lambda e=e: self.window.ring_extra(e))
        r += 1
        self.cer_btns = {}
        if (cfg.get("ceremony") or {}).get("show", True):
            cer = Card(b, "Tören", "Tören çalarken ziller bekler, tören bitince devam eder.", corner_radius=18)
            cer.grid(row=r, column=0, sticky="ew", padx=8, pady=7)
            cer.body.grid_columnconfigure(9, weight=0)
            cer.body.grid_columnconfigure((0, 1), weight=1, uniform="t")
            self.cer_btns = ceremony_buttons(cer.body, self.window, 64)
            for i, btn in enumerate(self.cer_btns.values()):
                btn.grid(row=0, column=i, sticky="ew", padx=5, pady=4)
            r += 1
        self.window.ceremony_changed()
        if cfg["tts"].get("enabled"):
            say = Card(b, "Sesli anons", "Yazdığınız cümle bütün okula okunur.", corner_radius=18)
            say.grid(row=r, column=0, sticky="ew", padx=8, pady=7)
            say.body.grid_columnconfigure(9, weight=0)
            say.body.grid_columnconfigure(0, weight=1)
            self.say_entry = ctk.CTkEntry(say.body, height=48, font=theme.font(16),
                                          placeholder_text="ör. Bütün öğretmenler toplantı salonuna.")
            self.say_entry.grid(row=0, column=0, sticky="ew", padx=(5, 10))
            self.say_entry.bind("<Return>", lambda e: self._say())
            ctk.CTkButton(say.body, text="  Oku", width=130, height=48, font=theme.font(17, "bold"),
                          image=icon("megaphone", 22), command=self._say).grid(row=0, column=1)
            r += 1
        test = Card(b, "Hoparlörler çalışıyor mu?", corner_radius=18)
        test.grid(row=r, column=0, sticky="ew", padx=8, pady=7)
        ctk.CTkButton(test.body, text="  Ses testini aç", height=44, width=190, font=theme.font(16, "bold"),
                      image=icon("speaker", 20, theme.TEXT), command=self.window.open_sound_test,
                      **theme.OUTLINE).grid(row=0, column=0, padx=5)

    def _big(self, parent, i, name, note, color, hover, command):
        ctk.CTkButton(parent, text=f"{name}\n{note}", height=88, corner_radius=14, font=theme.font(18, "bold"),
                      image=icon("bell", 28), fg_color=color, hover_color=hover, command=command).grid(
            row=i // 3, column=i % 3, sticky="ew", padx=5, pady=5)

    def _say(self):
        text = self.say_entry.get().strip()
        if text and self.window.say(text):
            self.say_entry.delete(0, "end")


# -- Zil geçmişi ------------------------------------------------------------------------------------------


class HistoryPage(Page):
    TITLE = "Zil Geçmişi"
    SUBTITLE = "Hangi zil çaldı, hangisi neden çalmadı?"

    def build(self, b):
        self.day = self._today = clock.today()
        self.pool = []          # satırlar yeniden kullanılır
        self._note_width = 400
        self._fonts = {False: theme.font(15), True: theme.font(15, "bold")}
        self._sig = None
        nav = ctk.CTkFrame(b, fg_color=theme.CARD_BG, corner_radius=18)
        nav.grid(row=0, column=0, sticky="ew")
        nav.grid_columnconfigure(1, weight=1)
        self.prev_btn = ctk.CTkButton(nav, text="  Önceki gün", image=icon("left", 18, theme.TEXT), height=42,
                                      width=150, font=theme.font(15), command=lambda: self._move(-1), **theme.OUTLINE)
        self.prev_btn.grid(row=0, column=0, rowspan=2, padx=14, pady=12)
        self.day_lbl = ctk.CTkLabel(nav, text="", font=theme.font(19, "bold"))
        self.day_lbl.grid(row=0, column=1, pady=(10, 0))
        self.sum_lbl = ctk.CTkLabel(nav, text="", font=theme.font(15), text_color=theme.MUTED)
        self.sum_lbl.grid(row=1, column=1, pady=(0, 10))
        self.next_btn = ctk.CTkButton(nav, text="Sonraki gün  ", image=icon("right", 18, theme.TEXT), height=42,
                                      compound="right", width=150, font=theme.font(15),
                                      command=lambda: self._move(1), **theme.OUTLINE)
        self.next_btn.grid(row=0, column=2, rowspan=2, padx=14)
        b.grid_rowconfigure(1, weight=1)
        card = ctk.CTkFrame(b, fg_color=theme.CARD_BG, corner_radius=18)
        card.grid(row=1, column=0, sticky="nsew", pady=(14, 0))
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(0, weight=1)
        self.list = Scroll(card, fg_color="transparent")
        self.list.grid(row=0, column=0, sticky="nsew", padx=8, pady=10)
        self.list.grid_columnconfigure(0, weight=1)
        self.empty_lbl = ctk.CTkLabel(self.list, text="", text_color=theme.MUTED, font=theme.font(19),
                                      justify="center")
        self.empty_lbl.grid(row=0, column=0, pady=60, sticky="ew")
        self.empty_lbl.grid_remove()
        on_width(card, self._fit)

    def refresh(self):
        self._sig = None

    def _move(self, days):
        self.day = min(clock.today(), max(clock.today() - dt.timedelta(days=history.KEEP_DAYS),
                                          self.day + dt.timedelta(days=days)))
        self.update_page(clock.now())

    def update_page(self, now):
        today = now.date()
        if self._today != today:
            if self.day == self._today:
                self.day = today        # gün değişti: bugün gösterilmeye devam edilsin
            self._today = today
        sig = (self.day, today, self.app.history.version)
        if sig == self._sig:
            return
        if self._sig is None or self._sig[0] != self.day:
            self.list.to_top()
        self._sig = sig
        self._draw_day(today)

    def _draw_day(self, today):
        items = self.app.history.for_date(self.day)
        prefix = {0: "Bugün, ", 1: "Dün, "}.get((today - self.day).days, "")
        self.day_lbl.configure(text=prefix + long_date(self.day))
        self.next_btn.configure(state="normal" if self.day < today else "disabled")
        self.prev_btn.configure(
            state="normal" if (today - self.day).days < history.KEEP_DAYS else "disabled")
        rang = sum(1 for r in items if r["status"] in ("rang", "manual", "ceremony", "stopped", "beep"))
        silent = sum(1 for r in items if r["status"] == "off")
        bad = sum(1 for r in items if r["status"] in ("missed", "failed"))
        parts = [f"{rang} zil çaldı"] if items else []
        if silent:
            parts.append(f"{silent} zil kapalıydı")
        if bad:
            parts.append(f"{bad} zil kaçırıldı")
        self.sum_lbl.configure(text=" · ".join(parts), text_color=theme.DANGER_TEXT if bad else theme.MUTED)
        if not items:
            put(self.empty_lbl, text="Bu gün için kayıt yok.")
            self.empty_lbl.grid()
        else:
            self.empty_lbl.grid_remove()
        for i, r in enumerate(items):
            if i == len(self.pool):
                self.pool.append(self._new_row(i))
            _, text, good = history.STATUS[r["status"]]
            off = r["status"] == "off"
            img = ("bell_off", theme.MUTED) if off else ("check", theme.SUCCESS_TEXT) if good else \
                ("warning", theme.DANGER_TEXT)
            if r["status"] == "stopped":
                img = ("stop", theme.MUTED)
            row = self.pool[i]
            mark, time, label, note = row._parts
            put(mark, image=icon(img[0], 20, img[1]))
            put(time, text=r["time"])
            put(label, text=elide(r["label"], self._fonts[False], 185))
            put(note, text=text + (f": {r['reason']}" if r.get("reason") else ""), font=self._fonts[not good],
                text_color=theme.MUTED if off else theme.TEXT if good else theme.DANGER_TEXT)
            row.grid()
        for row in self.pool[len(items):]:
            row.grid_remove()

    def _new_row(self, i):
        row = ctk.CTkFrame(self.list, corner_radius=10, fg_color=theme.ROW_ALT if i % 2 else "transparent")
        row.grid(row=i + 1, column=0, sticky="ew", padx=4, pady=2)
        row.grid_columnconfigure(3, weight=1)
        mark = ctk.CTkLabel(row, text="", width=28)
        mark.grid(row=0, column=0, padx=(10, 4), pady=8)
        time = ctk.CTkLabel(row, text="", font=theme.font(18, "bold"), width=64)
        time.grid(row=0, column=1)
        label = ctk.CTkLabel(row, text="", font=self._fonts[False], width=190, anchor="w")
        label.grid(row=0, column=2, padx=10)
        note = ctk.CTkLabel(row, text="", font=self._fonts[False], anchor="w", justify="left",
                            wraplength=self._note_width)
        note.grid(row=0, column=3, sticky="ew", padx=(0, 10))
        row._parts = (mark, time, label, note)
        return row

    def _fit(self, width):
        self._note_width = max(120, width - 370)
        for row in self.pool:
            row._parts[3].configure(wraplength=self._note_width)


# -- Yardım -----------------------------------------------------------------------------------------------

# (soru, simge, adımlar, düğme yazısı, gidilecek yer). Adımlardaki [köşeli] sözcükler ekrandaki düğmelerdir.
HELP = [
    ("Zili şimdi nasıl çalarım?", "bell",
     ["Soldaki menüden [Zil Çal]'a basın.", "Çalmak istediğiniz zile basın.", "Çıkan soruda [Evet, çal]'a basın."],
     "Zil Çal'a git", "ring"),
    ("Çalan sesi nasıl durdururum?", "stop",
     ["Ekranın sağ altındaki kırmızı [Sustur] düğmesine basın. Her sayfada aynı yerdedir."], None, None),
    ("Bugün ziller hiç çalmasın", "bell_off",
     ["[Ana Ekran]'ı açın.", "En altta [Bugün çalmasın]'a basın.", "Yarın ziller kendiliğinden yeniden çalar."],
     "Ana Ekran'a git", "home"),
    ("Yalnızca bir zil bugün çalmasın", "list",
     ["[Bugünün Zilleri]'ni açın.", "O zilin satırındaki [Bugün çalma] düğmesine basın."],
     "Bugünün Zilleri'ne git", "today"),
    ("Bugün dersler kısa (ör. karne günü)", "short",
     ["[Ana Ekran]'ı açın.", "En altta [Kısa dersler]'e basın.", "Ders süresini seçip [Bugün uygula]'ya basın."],
     "Ana Ekran'a git", "home"),
    ("İstiklal Marşı'nı nasıl çalarım?", "flag",
     ["[Ana Ekran]'da kırmızı [İstiklal Marşı] düğmesine basın.", "Çıkan soruda [Evet, başlat]'a basın.",
      "Marş çalarken ziller bekler."], "Ana Ekran'a git", "home"),
    ("Ders saatlerini nasıl değiştiririm?", "gear",
     ["[Ayarlar]'ı açın.", "Üstteki [Ders Saatleri]'ne basın.", "Saatleri düzeltip [Kaydet]'e basın."],
     "Ders saatlerine git", "settings:Ders Saatleri"),
    ("Zil sesini nasıl değiştiririm?", "music",
     ["[Sesler]'i açın.", "İnternet bağlantısı yapıştırın ya da [Bilgisayardan ekle]'ye basın.",
      "Sesin yanındaki [Zile ata]'dan zili seçin."], "Sesler'e git", "library"),
    ("Bir zil çalmadı, neden?", "history",
     ["[Zil Geçmişi]'ni açın.", "Zilin yanında nedeni yazar (ör. ziller kapalıydı, program kapalıydı)."],
     "Zil Geçmişi'ne git", "history"),
    ("Ses gelmiyor ya da çok kısık", "speaker",
     ["Hoparlörün açık ve takılı olduğuna bakın.", "Bilgisayarın sesini açın.",
      "[Ses testi] ile sol ve sağ hoparlörü deneyin."], "Ses testini aç", "sound_test"),
    ("Koridordaki ekranda saati nasıl gösteririm?", "screen",
     ["Soldaki menünün altındaki [Tam ekran]'a basın.", "Çıkmak için Esc tuşuna ya da ekrana basın."],
     "Tam ekranı aç", "display"),
    ("Programı kapatırsam ne olur?", "power",
     ["Pencereyi kapatmak programı kapatmaz: ziller çalmaya devam eder.",
      "[Programı kapat] derseniz ziller ÇALMAZ."], None, None),
]


class HelpPage(Page):
    TITLE = "Yardım"
    SUBTITLE = "Yapmak istediğiniz işe basın, adımları görün."
    SCROLL = True

    def build(self, b):
        self._sig = None

    def refresh(self):
        """Adımlar ayarlara uyar: ör. tören düğmeleri gizliyse nasıl açılacağı anlatılır."""
        cfg = self.app.cfg
        cer = cfg.get("ceremony") or {}
        sig = (cer.get("show", True), cer.get("confirm", True), cfg.get("tray_on_close", True))
        if sig == self._sig:
            return
        self._sig = sig
        b = self.body
        for w in b.winfo_children():
            w.destroy()
        self.cards = []
        for i, item in enumerate(HELP):
            item = list(item)
            if item[1] == "flag" and not sig[0]:
                item[2:] = [["[Ayarlar]'da [Zil Sesleri]'ni açın.",
                             "En altta [Ana ekranda tören düğmeleri görünsün]'ü işaretleyip [Kaydet]'e basın.",
                             "[Ana Ekran]'da kırmızı [İstiklal Marşı] düğmesine basın."],
                            "Zil Sesleri ayarlarına git", "settings:Zil Sesleri"]
            elif item[1] == "flag" and not sig[1]:
                item[2] = [s for s in item[2] if "Evet, başlat" not in s]
            elif item[1] == "power" and not sig[2]:
                item[2] = ["Pencereyi kapatmak programı da kapatır: ziller ÇALMAZ.",
                           "Ziller çalsın istiyorsanız pencereyi kapatmayın, simge durumuna küçültün."]
            self._card(b, i, *item)
        foot = Card(b, "Yine de olmadı mı?", corner_radius=16)
        foot.grid(row=len(HELP), column=0, sticky="ew", padx=8, pady=(14, 8))
        ctk.CTkButton(foot.body, text="Sorun bildir (internet sayfası)", height=42, font=theme.font(15),
                      command=lambda: webbrowser.open(ISSUES_URL), **theme.OUTLINE).grid(row=0, column=0)
        ctk.CTkButton(foot.body, text="Program hakkında", height=42, font=theme.font(15),
                      command=self.window.open_credits, **theme.OUTLINE).grid(row=0, column=1, padx=10)
        ctk.CTkLabel(foot.body, text=f"{APP_NAME} {__version__}", text_color=theme.MUTED).grid(row=0, column=2)

    def _card(self, b, i, question, img, steps, action, target):
        card = ctk.CTkFrame(b, fg_color=theme.CARD_BG, corner_radius=16)
        card.grid(row=i, column=0, sticky="ew", padx=8, pady=4)
        card.grid_columnconfigure(0, weight=1)
        head = ctk.CTkButton(card, text=f"  {question}", image=icon(img, 24, theme.ACCENT), anchor="w", height=54,
                             corner_radius=14, font=theme.font(17, "bold"), fg_color="transparent",
                             text_color=theme.TEXT, hover_color=theme.ROW_ALT, command=lambda: self.toggle(i))
        head.grid(row=0, column=0, sticky="ew", padx=4, pady=4)
        body = ctk.CTkFrame(card, fg_color="transparent")
        for r, step in enumerate(steps):
            ctk.CTkLabel(body, text=str(r + 1), width=32, height=32, corner_radius=16, fg_color=theme.ACCENT,
                         text_color="white", font=theme.font(16, "bold")).grid(row=r, column=0, padx=(18, 12), pady=5)
            line = ctk.CTkFrame(body, fg_color="transparent")
            line.grid(row=r, column=1, sticky="w")
            self._step(line, step)
        if action:
            ctk.CTkButton(body, text=action, height=44, width=220, font=theme.font(16, "bold"),
                          command=lambda: self.window.go(target)).grid(row=len(steps), column=1, sticky="w",
                                                                       pady=(8, 4))
        self.cards.append(body)

    @staticmethod
    def _step(parent, text):
        """[Düğme] biçimindeki sözcükler, ekrandaki düğmeye benzeyen bir etiketle gösterilir."""
        for k, part in enumerate(text.replace("[", "]").split("]")):
            if not part:
                continue
            if k % 2:
                ctk.CTkLabel(parent, text=part, corner_radius=8, height=30, fg_color=theme.SOFT_BLUE,
                             text_color=theme.ACCENT, font=theme.font(15, "bold")).pack(side="left", padx=2)
            else:
                ctk.CTkLabel(parent, text=part, font=theme.font(16)).pack(side="left")

    def toggle(self, i):
        for k, body in enumerate(self.cards):
            if k == i and not body.winfo_manager():
                body.grid(row=1, column=0, sticky="ew", pady=(0, 14))
            else:
                body.grid_forget()


def missing_sounds(cfg) -> list:
    return [BELL_NAMES[k] for k in config.BELL_TYPES
            if sounds.is_missing(rotation.effective_sound(cfg["bells"][k]))]


__all__ = ["HomePage", "TodayPage", "RingPage", "HistoryPage", "HelpPage", "put", "missing_sounds", "dialogs"]
