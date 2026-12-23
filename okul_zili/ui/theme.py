"""Renkler ve yazı tipleri. Her renk (açık tema, koyu tema) çifti olarak verilir."""

import customtkinter as ctk

ACCENT = ("#1f5fae", "#3b82d6")
ACCENT_HOVER = ("#174b8a", "#2f6db5")
HEADER_BG = ("#1f3b63", "#16263d")
CARD_BG = ("#ffffff", "#1f2329")
WINDOW_BG = ("#eef2f7", "#14171c")
MUTED = ("#4b5563", "#a3adba")
TEXT = ("#1b2430", "#e7ebf0")
ROW_ALT = ("#f5f7fa", "#242930")
ROW_NEXT = ("#fff4d6", "#3a3220")
DANGER = ("#c0392b", "#d9534f")
CEREMONY = ("#b3121c", "#c41e28")        # tören düğmeleri (bayrak kırmızısı)
CEREMONY_HOVER = ("#8f0e16", "#a3171f")
DANGER_HOVER = ("#9e2f23", "#b8443f")
SUCCESS = ("#1e8449", "#1e8449")
SUCCESS_HOVER = ("#176b3a", "#176b3a")
WARNING_BG = ("#fdecea", "#4a1f1c")
WARNING = ("#fbbf24", "#f59e0b")          # sarı uyarı şeridi (ör. zil sesi seçilmedi)
WARNING_TEXT = ("#3b2600", "#2a1b00")
DONE_CHIP = ("#e1e5ea", "#353b43")      # çalmış/kapalı zil etiketi
DONE_CHIP_TEXT = ("#4b5563", "#a3adba")

SIDEBAR_BG = ("#1b3558", "#101c2e")
SIDEBAR_HOVER = ("#28497a", "#1c3150")
SIDEBAR_ACTIVE = ("#ffffff", "#2a4a78")
SIDEBAR_TEXT = "#dbe6f5"
SIDEBAR_ACTIVE_TEXT = ("#1b3558", "#ffffff")
BORDER = ("#d3dae4", "#343b45")
SOFT_BLUE = ("#e3edfa", "#1d2f49")       # seçili seçenek, ilerleme çubuğu zemini
SOFT_GREEN = ("#e2f4e8", "#1a3325")
SUCCESS_TEXT = ("#176b3a", "#6fd79a")
DANGER_TEXT = ("#a93226", "#ff8a80")

# Çerçeveli (ikincil) düğme: bütün ekranlarda aynı görünür, üzerine gelince yazısı okunur kalır.
OUTLINE = {"fg_color": "transparent", "border_width": 1, "border_color": ("#9aa7b8", "#5b6675"),
           "text_color": TEXT, "hover_color": ("#e3e9f1", "#2f3640")}

BELL_COLORS = {
    "ogrenci": ("#21804a", "#25894f"),     # beyaz yazıyla karşıtlık en az 4,5
    "ogretmen": ("#b35c0c", "#b9620f"),
    "cikis": ("#7341bd", "#7f52c7"),
    "ek": ("#20789a", "#24809f"),
    "toplanma": ("#96690a", "#a87a14"),
    "toren": CEREMONY,
}
BELL_HOVER = {
    "ogrenci": ("#19663a", "#1e7241"),
    "ogretmen": ("#934a08", "#9c510b"),
    "cikis": ("#5e339e", "#6c43b0"),
    "ek": ("#185f7b", "#1c6a85"),
    "toplanma": ("#7a5507", "#8b640f"),
    "toren": CEREMONY_HOVER,
}


LINUX_FONTS = ("Noto Sans", "Ubuntu", "Cantarell", "Inter", "DejaVu Sans", "Liberation Sans", "FreeSans")


def _linux_font():
    """Linux'ta customtkinter'ın varsayılan yazı tipi (Roboto) çoğunlukla yüklü değildir; yüklü olan
    ilk okunaklı yazı tipi seçilir (Lubuntu: Noto Sans). Bulunamazsa None (varsayılan kalır)."""
    import shutil
    import subprocess
    import sys
    if not sys.platform.startswith("linux") or not shutil.which("fc-list"):
        return None
    for family in LINUX_FONTS:
        try:
            if subprocess.run(["fc-list", "-q", family], timeout=5).returncode == 0:
                return family
        except (OSError, subprocess.SubprocessError):
            return None
    return None


def apply_overrides():
    """customtkinter'ın varsayılan renklerini okunaklı olacak şekilde değiştirir.
    set_default_color_theme() çağrısından sonra, pencereler oluşturulmadan önce çağrılmalıdır."""
    t = ctk.ThemeManager.theme
    family = _linux_font()
    if family:
        t["CTkFont"]["family"] = family
    t["CTkFont"]["size"] = 14           # varsayılan 13; uzaktan ve yaşlı gözlerle de okunsun
    seg = t["CTkSegmentedButton"]
    seg["fg_color"] = ("#5f6b7a", "#3a4048")
    seg["unselected_color"] = ("#5f6b7a", "#3a4048")      # beyaz yazı ile yeterli karşıtlık
    seg["unselected_hover_color"] = ("#4b5563", "#4a515a")
    seg["selected_color"] = ACCENT
    seg["selected_hover_color"] = ACCENT_HOVER
    seg["text_color"] = ("#ffffff", "#ffffff")
    sw = t["CTkSwitch"]
    sw["fg_color"] = ("#b4bdc9", "#4a515a")
    sw["progress_color"] = ACCENT
    sw["button_color"] = ("#1b3558", "#e7ebf0")
    sw["button_hover_color"] = ("#10233c", "#ffffff")
    t["CTkButton"]["fg_color"] = ACCENT
    t["CTkButton"]["text_color"] = ("#ffffff", "#ffffff")
    t["CTkButton"]["hover_color"] = ACCENT_HOVER
    t["CTkCheckBox"]["fg_color"] = ACCENT
    t["CTkCheckBox"]["hover_color"] = ACCENT_HOVER
    t["CTkOptionMenu"]["fg_color"] = ACCENT
    t["CTkOptionMenu"]["button_color"] = ACCENT_HOVER
    t["CTkSlider"]["button_color"] = ACCENT
    t["CTkSlider"]["progress_color"] = ACCENT


MIN_FONT = 13


def font(size=14, weight="normal"):
    size = max(MIN_FONT, size)
    return ctk.CTkFont(size=size, weight=weight)
