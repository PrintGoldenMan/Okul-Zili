"""Soru ve bilgi pencereleri.

tkinter.messagebox yerine kullanılır (aynı işlev adları): düğmeler her bilgisayarda Türkçe ve büyüktür
(Linux'ta sistem penceresi «Yes / No» gösteriyordu). Tehlikeli sorularda Enter «Hayır» sayılır.
"""

import customtkinter as ctk

from . import icons, theme

_LOOK = {"question": ("help", theme.ACCENT), "warning": ("warning", ("#b45309", "#f59e0b")),
         "info": ("info", theme.ACCENT), "error": ("warning", theme.DANGER)}


class _Dialog(ctk.CTkToplevel):
    """buttons: [(yazı, sonuç, tür)] – tür: "main", "danger" ya da "plain". Soldan sağa dizilir."""

    def __init__(self, parent, title, message, icon, buttons, default, cancel, entry=None):
        super().__init__(parent)
        self.withdraw()
        self.title(title)
        self.resizable(False, False)
        self.configure(fg_color=theme.CARD_BG)
        self.result = self._cancel_value = cancel
        self._default = default
        self.entry = None
        try:
            if parent is not None and parent.winfo_viewable():
                self.transient(parent)   # sahibi gizliyse (tepside) pencere de gizli kalırdı
        except Exception:  # noqa: BLE001
            pass
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=28, pady=(26, 10))
        name, color = _LOOK.get(icon, _LOOK["question"])
        ctk.CTkLabel(body, text="", image=icons.icon(name, 40, color)).pack(side="left", anchor="n", padx=(0, 18))
        right = ctk.CTkFrame(body, fg_color="transparent")
        right.pack(side="left", fill="both", expand=True)
        ctk.CTkLabel(right, text=title, font=theme.font(20, "bold"), anchor="w", justify="left",
                     wraplength=440).pack(anchor="w")
        ctk.CTkLabel(right, text=message, font=theme.font(15), anchor="w", justify="left",
                     wraplength=440).pack(anchor="w", pady=(8, 0))
        if entry is not None:
            self.entry = ctk.CTkEntry(right, width=440, height=42, font=theme.font(16))
            self.entry.insert(0, entry)
            self.entry.pack(anchor="w", pady=(14, 0))
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", padx=28, pady=(14, 24))
        for text, value, kind in reversed(buttons):
            style = {"main": {"fg_color": theme.ACCENT, "hover_color": theme.ACCENT_HOVER, "text_color": "white"},
                     "danger": {"fg_color": theme.DANGER, "hover_color": theme.DANGER_HOVER, "text_color": "white"},
                     "plain": theme.OUTLINE}[kind]
            ctk.CTkButton(row, text=text, height=46, width=max(120, 14 * len(text)), font=theme.font(16, "bold"),
                          command=lambda v=value: self._close(v), **style).pack(side="right", padx=(10, 0))
        self.protocol("WM_DELETE_WINDOW", lambda: self._close(self._cancel_value))
        self.bind("<Escape>", lambda e: self._close(self._cancel_value))
        self.bind("<Return>", lambda e: self._close(self._default))
        self.after(10, self._show)

    def _show(self):
        from .widgets import center_over
        center_over(self)
        self.deiconify()
        self.lift()
        (self.entry or self).focus_force()
        if self.entry is not None:
            self.entry.select_range(0, "end")
        self._grab()

    def _grab(self, tries=40):
        if not self.winfo_exists():
            return
        try:
            self.grab_set()
        except Exception:  # noqa: BLE001 - pencere henüz ekranda değil
            if tries:
                self.after(50, lambda: self._grab(tries - 1))

    def _close(self, value):
        if self.entry is not None and value is True:
            value = self.entry.get()
        self.result = value
        try:
            self.grab_release()
        except Exception:  # noqa: BLE001
            pass
        self.destroy()


def _ask(parent, *args, **kw):
    top = parent.winfo_toplevel() if parent is not None else None
    grabbed = None
    try:
        grabbed = top.grab_current() if top is not None else None
    except Exception:  # noqa: BLE001
        pass
    dlg = _Dialog(top, *args, **kw)
    dlg.master.wait_window(dlg)
    try:
        if grabbed is not None and grabbed.winfo_exists():
            grabbed.grab_set()     # soruyu soran pencere yeniden önde ve kilitli kalsın
    except Exception:  # noqa: BLE001
        pass
    return dlg.result


def askyesno(title, message, icon="question", default=None, parent=None, yes="Evet", no="Hayır") -> bool:
    risky = icon == "warning"
    default_yes = not risky if default is None else default != "no"
    return bool(_ask(parent, title, message, icon,
                     [(no, False, "plain"), (yes, True, "danger" if risky else "main")], default_yes, False))


def askyesnocancel(title, message, icon="question", parent=None, yes="Evet", no="Hayır", cancel="Vazgeç"):
    """True / False / None (vazgeçildi)."""
    return _ask(parent, title, message, icon, [(cancel, None, "plain"), (no, False, "plain"), (yes, True, "main")],
                True, None)


def askstring(title, message, initial="", parent=None, ok="Tamam"):
    """Yazılan metin; vazgeçildiyse None."""
    return _ask(parent, title, message, "question", [("Vazgeç", None, "plain"), (ok, True, "main")], True, None,
                entry=initial)


def _tell(icon, title, message, parent):
    _ask(parent, title, message, icon, [("Tamam", True, "main")], True, True)


def showinfo(title, message, parent=None):
    _tell("info", title, message, parent)


def showwarning(title, message, parent=None):
    _tell("warning", title, message, parent)


def showerror(title, message, parent=None):
    _tell("error", title, message, parent)
