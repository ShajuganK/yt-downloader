"""
Dark-blue theme for the Tkinter / ttk widgets.

All colours live in the `C` class so you can tweak the look in one place.
"""
from __future__ import annotations

import platform
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk


class C:
    BG = "#0a1224"          # window background (deep navy)
    HEADER = "#0d1a36"      # header strip
    CARD = "#121f3d"        # card panels
    INPUT = "#0b1530"       # entry / combobox fields
    BORDER = "#22365f"      # subtle borders
    BORDER_FOCUS = "#3b82f6"
    TEXT = "#e6edf9"        # main text
    MUTED = "#8ea3c9"       # secondary text
    ACCENT = "#3b82f6"      # primary blue
    ACCENT_HOVER = "#2563eb"
    ACCENT_PRESSED = "#1d4ed8"
    CYAN = "#22d3ee"        # highlight
    SECONDARY = "#1c2d52"   # secondary buttons
    SECONDARY_HOVER = "#263c6b"
    DANGER = "#e11d48"
    DANGER_HOVER = "#be123c"
    SUCCESS = "#10b981"
    DISABLED_BG = "#18243f"
    DISABLED_FG = "#56688d"
    RED = "#ff2d46"         # YouTube-ish logo red


def pick_font_family(root: tk.Tk) -> str:
    available = set(tkfont.families(root))
    for fam in ("Segoe UI", "SF Pro Text", "Helvetica Neue", "Ubuntu", "Cantarell", "DejaVu Sans", "Arial"):
        if fam in available:
            return fam
    return "TkDefaultFont"


def apply_theme(root: tk.Tk) -> dict:
    """Configure ttk styles. Returns a dict of fonts used by the GUI."""
    fam = pick_font_family(root)
    fonts = {
        "base": (fam, 10),
        "label": (fam, 10, "bold"),
        "title": (fam, 16, "bold"),
        "subtitle": (fam, 9),
        "video": (fam, 11, "bold"),
        "button": (fam, 10, "bold"),
        "percent": (fam, 18, "bold"),
        "small": (fam, 9),
    }

    root.configure(bg=C.BG)
    style = ttk.Style(root)
    style.theme_use("clam")  # 'clam' is the most colour-customisable built-in theme

    style.configure(".", background=C.BG, foreground=C.TEXT, font=fonts["base"],
                    bordercolor=C.BORDER, lightcolor=C.BORDER, darkcolor=C.BORDER,
                    troughcolor=C.INPUT, focuscolor=C.ACCENT, selectbackground=C.ACCENT,
                    selectforeground="#ffffff", insertcolor=C.TEXT)

    # Frames & labels
    style.configure("TFrame", background=C.BG)
    style.configure("Header.TFrame", background=C.HEADER)
    style.configure("Card.TFrame", background=C.CARD)
    style.configure("TLabel", background=C.BG, foreground=C.TEXT)
    style.configure("Card.TLabel", background=C.CARD, foreground=C.TEXT, font=fonts["label"])
    style.configure("CardMuted.TLabel", background=C.CARD, foreground=C.MUTED, font=fonts["small"])
    style.configure("Video.TLabel", background=C.CARD, foreground=C.TEXT, font=fonts["video"])
    style.configure("Percent.TLabel", background=C.CARD, foreground=C.CYAN, font=fonts["percent"])
    style.configure("PercentDone.TLabel", background=C.CARD, foreground=C.SUCCESS, font=fonts["percent"])
    style.configure("Status.TLabel", background=C.CARD, foreground=C.MUTED, font=fonts["small"])
    style.configure("HeaderTitle.TLabel", background=C.HEADER, foreground=C.TEXT, font=fonts["title"])
    style.configure("HeaderSub.TLabel", background=C.HEADER, foreground=C.MUTED, font=fonts["subtitle"])

    # Entry
    style.configure("TEntry", fieldbackground=C.INPUT, foreground=C.TEXT, padding=(10, 7),
                    bordercolor=C.BORDER, lightcolor=C.BORDER, darkcolor=C.BORDER, insertcolor=C.CYAN)
    style.map("TEntry",
              bordercolor=[("focus", C.BORDER_FOCUS)],
              lightcolor=[("focus", C.BORDER_FOCUS)],
              darkcolor=[("focus", C.BORDER_FOCUS)])

    # Combobox (+ its popup list, which is a plain Tk Listbox)
    style.configure("TCombobox", fieldbackground=C.INPUT, background=C.SECONDARY, foreground=C.TEXT,
                    arrowcolor=C.CYAN, padding=(10, 7), bordercolor=C.BORDER,
                    lightcolor=C.BORDER, darkcolor=C.BORDER, arrowsize=14)
    style.map("TCombobox",
              fieldbackground=[("readonly", C.INPUT), ("disabled", C.DISABLED_BG)],
              foreground=[("disabled", C.DISABLED_FG), ("readonly", C.TEXT)],
              selectbackground=[("readonly", C.INPUT)],
              selectforeground=[("readonly", C.TEXT)],
              background=[("active", C.SECONDARY_HOVER), ("disabled", C.DISABLED_BG)],
              arrowcolor=[("disabled", C.DISABLED_FG)],
              bordercolor=[("focus", C.BORDER_FOCUS)])
    root.option_add("*TCombobox*Listbox.background", C.INPUT)
    root.option_add("*TCombobox*Listbox.foreground", C.TEXT)
    root.option_add("*TCombobox*Listbox.selectBackground", C.ACCENT)
    root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")
    root.option_add("*TCombobox*Listbox.font", fonts["base"])
    root.option_add("*TCombobox*Listbox.borderWidth", 0)

    # Buttons
    def button(name: str, bg: str, hover: str, pressed: str, fg: str = "#ffffff") -> None:
        style.configure(name, background=bg, foreground=fg, font=fonts["button"], padding=(18, 9),
                        borderwidth=0, bordercolor=bg, lightcolor=bg, darkcolor=bg, focusthickness=0,
                        focuscolor=bg, relief="flat")
        style.map(name,
                  background=[("disabled", C.DISABLED_BG), ("pressed", pressed), ("active", hover)],
                  foreground=[("disabled", C.DISABLED_FG)],
                  bordercolor=[("disabled", C.DISABLED_BG), ("pressed", pressed), ("active", hover)],
                  lightcolor=[("disabled", C.DISABLED_BG), ("pressed", pressed), ("active", hover)],
                  darkcolor=[("disabled", C.DISABLED_BG), ("pressed", pressed), ("active", hover)],
                  focuscolor=[("active", hover)])

    button("Accent.TButton", C.ACCENT, C.ACCENT_HOVER, C.ACCENT_PRESSED)
    button("Secondary.TButton", C.SECONDARY, C.SECONDARY_HOVER, C.BORDER, fg=C.TEXT)
    button("Danger.TButton", C.DANGER, C.DANGER_HOVER, C.DANGER_HOVER)
    button("Success.TButton", C.SUCCESS, "#059669", "#047857")

    # Progress bars
    for name, color in (("Blue.Horizontal.TProgressbar", C.ACCENT),
                        ("Done.Horizontal.TProgressbar", C.SUCCESS)):
        style.configure(name, troughcolor=C.INPUT, background=color, bordercolor=C.INPUT,
                        lightcolor=color, darkcolor=color, thickness=14)

    return fonts


def make_logo(root: tk.Tk, size: int = 44) -> tk.PhotoImage:
    """Draw a rounded red 'play' logo pixel-by-pixel (no image files needed)."""
    img = tk.PhotoImage(width=size, height=size)
    r = size * 0.24
    rows = []
    for y in range(size):
        row = []
        for x in range(size):
            # rounded-rectangle test (body slightly shorter than wide, like a play button)
            top, bottom = size * 0.14, size * 0.86
            inside = top <= y <= bottom
            if inside:
                cx = min(max(x, r), size - 1 - r)
                cy = min(max(y, top + r), bottom - r)
                inside = (x - cx) ** 2 + (y - cy) ** 2 <= r * r
            # triangle
            tx0, tx1 = size * 0.39, size * 0.67
            half = (tx1 - x) / (tx1 - tx0) * size * 0.17 if tx0 <= x <= tx1 else -1
            in_tri = half >= 0 and abs(y - size / 2) <= half
            if in_tri and inside:
                row.append("#ffffff")
            elif inside:
                row.append(C.RED)
            else:
                row.append(C.HEADER)
        rows.append("{" + " ".join(row) + "}")
    img.put(" ".join(rows))
    return img


def dark_title_bar(root: tk.Tk) -> None:
    """Make the Windows 10/11 title bar dark (no-op elsewhere)."""
    if platform.system() != "Windows":
        return
    try:
        import ctypes
        root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
        value = ctypes.c_int(1)
        for attr in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE (new / old builds)
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(value),
                                                          ctypes.sizeof(value)) == 0:
                break
        # Windows 11: tint the caption to match the header
        color = ctypes.c_int(0x00361A0D)  # COLORREF is 0x00BBGGRR -> #0d1a36
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(color), ctypes.sizeof(color))
    except Exception:
        pass
