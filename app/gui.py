"""
Tkinter desktop GUI.

Flow:  paste URL -> [Get Qualities] -> pick quality -> choose folder -> [Download]
All network work runs on background threads; the UI is updated through a queue.
"""
from __future__ import annotations

import json
import os
import platform
import queue
import subprocess
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from . import downloader
from .downloader import Progress, QualityOption, VideoInfo, human_size
from .theme import C, apply_theme, dark_title_bar, make_logo

APP_TITLE = "EasyYT"
SETTINGS_FILE = Path.home() / ".yt_downloader_settings.json"


def _load_settings() -> dict:
    try:
        return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save_settings(data: dict) -> None:
    try:
        SETTINGS_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except Exception:
        pass


def _default_download_dir() -> str:
    downloads = Path.home() / "Downloads"
    return str(downloads if downloads.exists() else Path.home())


def _open_folder(path: str) -> None:
    folder = path if os.path.isdir(path) else os.path.dirname(path)
    system = platform.system()
    if system == "Windows":
        os.startfile(folder)  # type: ignore[attr-defined]
    elif system == "Darwin":
        subprocess.Popen(["open", folder])
    else:
        subprocess.Popen(["xdg-open", folder])


def _fmt_duration(seconds) -> str:
    if not seconds:
        return ""
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


class DownloaderApp(tk.Tk):
    START_WIDTH = 720

    def __init__(self) -> None:
        super().__init__()
        self.title(APP_TITLE)
        # Width can be changed by the user; height always fits the content exactly.
        self.resizable(True, False)

        self.fonts = apply_theme(self)
        self.logo = make_logo(self, 40)
        self.iconphoto(True, make_logo(self, 32))

        self.settings = _load_settings()
        self.events: "queue.Queue[tuple]" = queue.Queue()
        self.cancel_event = threading.Event()
        self.video_info: VideoInfo | None = None
        self.last_file: str | None = None
        self._last_width = 0

        self.url_var = tk.StringVar()
        self.quality_var = tk.StringVar()
        self.dest_var = tk.StringVar(value=self.settings.get("last_dir") or _default_download_dir())
        self.title_var = tk.StringVar(value="No video loaded yet")
        self.meta_var = tk.StringVar(value="Paste a YouTube link above and click \u201cGet Qualities\u201d.")
        self.status_var = tk.StringVar(value="Ready")
        self.percent_var = tk.StringVar(value="0%")

        self._build_ui()
        self._place_window()
        for var in (self.title_var, self.meta_var, self.status_var):
            var.trace_add("write", lambda *_: self.after_idle(self._fit_height))
        dark_title_bar(self)
        self.after(100, self._poll_events)

    # ------------------------------------------------------------------ UI
    def _card(self, parent, title: str, last: bool = False) -> ttk.Frame:
        """A panel with a 1px border and a small cyan heading."""
        outer = tk.Frame(parent, bg=C.BORDER)
        outer.pack(fill="x", pady=(0, 0 if last else 12))
        card = ttk.Frame(outer, style="Card.TFrame", padding=(16, 12, 16, 14))
        card.pack(fill="both", expand=True, padx=1, pady=1)
        tk.Label(card, text=title.upper(), bg=C.CARD, fg=C.CYAN,
                 font=self.fonts["small"] + ("bold",)).grid(row=0, column=0, columnspan=3,
                                                            sticky="w", pady=(0, 8))
        card.columnconfigure(0, minsize=72)   # label column -> left edges line up
        card.columnconfigure(1, weight=1)
        return card

    def _build_ui(self) -> None:
        # ---- Header -------------------------------------------------------
        header = ttk.Frame(self, style="Header.TFrame", padding=(20, 12))
        header.pack(fill="x")
        tk.Label(header, image=self.logo, bg=C.HEADER).pack(side="left", padx=(0, 12))
        titles = ttk.Frame(header, style="Header.TFrame")
        titles.pack(side="left")
        ttk.Label(titles, text=APP_TITLE, style="HeaderTitle.TLabel").pack(anchor="w")
        ttk.Label(titles, text="Paste a link  \u2022  pick a quality  \u2022  download",
                  style="HeaderSub.TLabel").pack(anchor="w")
        tk.Label(header, text="v1.0", bg=C.SECONDARY, fg=C.MUTED, padx=8, pady=2,
                 font=self.fonts["small"]).pack(side="right")
        tk.Frame(self, bg=C.ACCENT, height=2).pack(fill="x")   # accent line

        body = ttk.Frame(self, padding=(20, 16, 20, 14))
        body.pack(fill="x")

        # ---- Card 1: URL + video info ------------------------------------
        c1 = self._card(body, "1 \u00b7 Video link")
        url_entry = ttk.Entry(c1, textvariable=self.url_var, font=self.fonts["base"])
        url_entry.grid(row=1, column=0, columnspan=2, sticky="ew", padx=(0, 10))
        url_entry.bind("<Return>", lambda _e: self.on_fetch())
        url_entry.focus_set()
        self.fetch_btn = ttk.Button(c1, text="Get Qualities", style="Accent.TButton", width=13,
                                    command=self.on_fetch, cursor="hand2")
        self.fetch_btn.grid(row=1, column=2, sticky="ew")

        self.video_lbl = ttk.Label(c1, textvariable=self.title_var, style="Video.TLabel")
        self.video_lbl.grid(row=2, column=0, columnspan=3, sticky="w", pady=(10, 0))
        self.meta_lbl = ttk.Label(c1, textvariable=self.meta_var, style="CardMuted.TLabel")
        self.meta_lbl.grid(row=3, column=0, columnspan=3, sticky="w", pady=(2, 0))

        # ---- Card 2: quality + destination ---------------------------------
        c2 = self._card(body, "2 \u00b7 Options")
        ttk.Label(c2, text="Quality", style="Card.TLabel").grid(row=1, column=0, sticky="w")
        self.quality_box = ttk.Combobox(c2, textvariable=self.quality_var, state="disabled",
                                        font=self.fonts["base"])
        self.quality_box.grid(row=1, column=1, columnspan=2, sticky="ew")

        ttk.Label(c2, text="Save to", style="Card.TLabel").grid(row=2, column=0, sticky="w", pady=(10, 0))
        ttk.Entry(c2, textvariable=self.dest_var, font=self.fonts["base"]).grid(
            row=2, column=1, sticky="ew", padx=(0, 10), pady=(10, 0))
        ttk.Button(c2, text="Browse\u2026", style="Secondary.TButton", width=13, command=self.on_browse,
                   cursor="hand2").grid(row=2, column=2, sticky="ew", pady=(10, 0))

        # ---- Card 3: actions + progress -----------------------------------
        c3 = self._card(body, "3 \u00b7 Download", last=True)
        btns = ttk.Frame(c3, style="Card.TFrame")
        btns.grid(row=1, column=0, columnspan=3, sticky="ew")
        self.download_btn = ttk.Button(btns, text="\u2b07  Download", style="Accent.TButton",
                                       command=self.on_download, state="disabled", cursor="hand2")
        self.download_btn.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.cancel_btn = ttk.Button(btns, text="\u2715  Cancel", style="Danger.TButton", width=11,
                                     command=self.on_cancel, state="disabled", cursor="hand2")
        self.cancel_btn.pack(side="left", padx=(0, 10))
        self.open_btn = ttk.Button(btns, text="Open Folder", style="Secondary.TButton", width=13,
                                   command=self.on_open_folder, state="disabled", cursor="hand2")
        self.open_btn.pack(side="left")

        info = ttk.Frame(c3, style="Card.TFrame")
        info.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(14, 6))
        info.columnconfigure(0, weight=1)
        self.status_lbl = ttk.Label(info, textvariable=self.status_var, style="Status.TLabel")
        self.status_lbl.grid(row=0, column=0, sticky="sw")
        self.percent_lbl = ttk.Label(info, textvariable=self.percent_var, style="Percent.TLabel")
        self.percent_lbl.grid(row=0, column=1, sticky="se")

        self.progress = ttk.Progressbar(c3, mode="determinate", maximum=100,
                                        style="Blue.Horizontal.TProgressbar")
        self.progress.grid(row=3, column=0, columnspan=3, sticky="ew")

        # ---- Footer ---------------------------------------------------------
        footer = ttk.Frame(self, padding=(20, 0, 20, 12))
        footer.pack(fill="x")
        ttk.Label(footer, text="Powered by yt-dlp & ffmpeg", foreground=C.DISABLED_FG,
                  font=self.fonts["small"]).pack(side="left")
        ttk.Label(footer, text="Only download videos you have the right to save",
                  foreground=C.DISABLED_FG, font=self.fonts["small"]).pack(side="right")

        # Long titles / paths wrap to the window width, then the height is re-fitted.
        def on_resize(event):
            if event.width == self._last_width:
                return
            self._last_width = event.width
            wrap = max(240, event.width - 95)
            for lbl in (self.video_lbl, self.meta_lbl):
                lbl.configure(wraplength=wrap)
            self.status_lbl.configure(wraplength=max(200, wrap - 110))
            self.after_idle(self._fit_height)
        body.bind("<Configure>", on_resize)

    def _fit_height(self) -> None:
        """Shrink/grow the window so it is exactly as tall as its content."""
        self.update_idletasks()
        width = max(self.winfo_width(), self.START_WIDTH if self._last_width == 0 else 1)
        height = self.winfo_reqheight()
        if self.winfo_height() != height:
            self.geometry(f"{width}x{height}")

    def _place_window(self) -> None:
        """Size to content and centre on screen at start-up."""
        self.update_idletasks()
        w, h = self.START_WIDTH, self.winfo_reqheight()
        x = max(0, (self.winfo_screenwidth() - w) // 2)
        y = max(0, (self.winfo_screenheight() - h) // 3)
        self.geometry(f"{w}x{h}+{x}+{y}")
        self.minsize(600, 1)

    # ------------------------------------------------------------- actions
    def on_fetch(self) -> None:
        url = self.url_var.get().strip()
        if not url:
            messagebox.showwarning(APP_TITLE, "Please paste a YouTube URL first.")
            return
        self._set_busy(True, fetching=True)
        self.quality_box.set("")
        self.quality_box.configure(values=[], state="disabled")
        self.title_var.set("Looking up video\u2026")
        self.meta_var.set("")
        self.status_var.set("Fetching available qualities\u2026")
        self.percent_var.set("")
        self.progress.configure(mode="indeterminate", style="Blue.Horizontal.TProgressbar")
        self.percent_lbl.configure(style="Percent.TLabel")
        self.progress.start(12)
        threading.Thread(target=self._fetch_worker, args=(url,), daemon=True).start()

    def on_browse(self) -> None:
        folder = filedialog.askdirectory(initialdir=self.dest_var.get() or _default_download_dir(),
                                         title="Choose download folder")
        if folder:
            self.dest_var.set(folder)

    def on_download(self) -> None:
        if not self.video_info:
            return
        idx = self.quality_box.current()
        if idx < 0:
            messagebox.showwarning(APP_TITLE, "Please choose a quality.")
            return
        dest = self.dest_var.get().strip()
        if not dest:
            messagebox.showwarning(APP_TITLE, "Please choose a destination folder.")
            return
        try:
            os.makedirs(dest, exist_ok=True)
        except OSError as exc:
            messagebox.showerror(APP_TITLE, f"Cannot use that folder:\n{exc}")
            return

        self.settings["last_dir"] = dest
        _save_settings(self.settings)

        option = self.video_info.options[idx]
        self.cancel_event.clear()
        self._set_busy(True)
        self.cancel_btn.configure(state="normal")
        self.open_btn.configure(state="disabled")
        self.progress.configure(mode="determinate", value=0, style="Blue.Horizontal.TProgressbar")
        self.percent_lbl.configure(style="Percent.TLabel")
        self.percent_var.set("0%")
        self.status_var.set(f"Starting download: {option.label}")
        threading.Thread(target=self._download_worker,
                         args=(self.url_var.get().strip(), option, dest), daemon=True).start()

    def on_cancel(self) -> None:
        self.cancel_event.set()
        self.status_var.set("Cancelling...")
        self.cancel_btn.configure(state="disabled")

    def on_open_folder(self) -> None:
        target = self.last_file or self.dest_var.get()
        try:
            _open_folder(target)
        except Exception as exc:
            messagebox.showerror(APP_TITLE, f"Could not open folder:\n{exc}")

    # ------------------------------------------------------------- workers
    def _fetch_worker(self, url: str) -> None:
        try:
            self.events.put(("info", downloader.fetch_video_info(url)))
        except Exception as exc:
            self.events.put(("error", f"Could not read video info:\n{_clean_error(exc)}"))

    def _download_worker(self, url: str, option: QualityOption, dest: str) -> None:
        try:
            path = downloader.download(url, option, dest,
                                       on_progress=lambda p: self.events.put(("progress", p)),
                                       cancel_event=self.cancel_event)
            self.events.put(("done", path))
        except Exception as exc:
            if self.cancel_event.is_set():
                self.events.put(("cancelled", None))
            else:
                self.events.put(("error", f"Download failed:\n{_clean_error(exc)}"))

    # ---------------------------------------------------- event dispatching
    def _poll_events(self) -> None:
        try:
            while True:
                kind, payload = self.events.get_nowait()
                getattr(self, f"_handle_{kind}")(payload)
        except queue.Empty:
            pass
        self.after(100, self._poll_events)

    def _handle_info(self, info: VideoInfo) -> None:
        self._stop_spinner()
        self.video_info = info
        self.title_var.set(info.title)
        self.meta_var.set("  \u2022  ".join(x for x in (info.uploader, _fmt_duration(info.duration)) if x))
        labels = [o.label for o in info.options]
        self.quality_box.configure(values=labels, state="readonly")
        # Pre-select the highest video quality (last video entry, before "Audio only")
        video_idx = [i for i, o in enumerate(info.options) if not o.audio_only]
        self.quality_box.current(video_idx[-1] if video_idx else 0)
        self.status_var.set(f"{len(labels)} quality options found \u2014 choose one and click Download.")
        self.percent_var.set("0%")
        self._set_busy(False)

    def _handle_progress(self, p: Progress) -> None:
        if p.total or p.percent:
            self.progress.configure(mode="determinate", value=p.percent)
            self.percent_var.set(f"{p.percent:.0f}%")
        parts = [p.stage]
        if p.total:
            parts.append(f"{human_size(p.downloaded)} / {human_size(p.total)}")
        if p.speed:
            parts.append(f"{human_size(p.speed)}/s")
        if p.eta:
            parts.append(f"ETA {_fmt_duration(p.eta)}")
        self.status_var.set("   \u2022   ".join(parts))

    def _handle_done(self, path: str) -> None:
        self.last_file = path
        self.progress.configure(value=100, style="Done.Horizontal.TProgressbar")
        self.percent_var.set("\u2714 100%")
        self.percent_lbl.configure(style="PercentDone.TLabel")
        self.status_var.set(f"Saved: {os.path.basename(path)}")
        self._set_busy(False)
        self.cancel_btn.configure(state="disabled")
        self.open_btn.configure(state="normal")
        messagebox.showinfo(APP_TITLE, f"Download complete!\n\n{path}")

    def _handle_cancelled(self, _payload) -> None:
        self.progress.configure(value=0)
        self.percent_var.set("0%")
        self.status_var.set("Download cancelled. (Partial .part files can be deleted or resumed.)")
        self._set_busy(False)
        self.cancel_btn.configure(state="disabled")

    def _handle_error(self, message: str) -> None:
        self._stop_spinner()
        self.progress.configure(value=0)
        self.status_var.set("Something went wrong \u2014 see the message.")
        self.percent_var.set("")
        if self.video_info is None:
            self.title_var.set("No video loaded yet")
            self.meta_var.set("Paste a YouTube link above and click \u201cGet Qualities\u201d.")
        self._set_busy(False)
        self.cancel_btn.configure(state="disabled")
        messagebox.showerror(APP_TITLE, message)

    # ------------------------------------------------------------- helpers
    def _stop_spinner(self) -> None:
        self.progress.stop()
        self.progress.configure(mode="determinate", value=0)

    def _set_busy(self, busy: bool, fetching: bool = False) -> None:
        self.fetch_btn.configure(state="disabled" if busy else "normal")
        can_download = (not busy) and self.video_info is not None
        self.download_btn.configure(state="normal" if can_download else "disabled")
        if fetching:
            self.video_info = None


def _clean_error(exc: Exception) -> str:
    text = str(exc)
    return text.replace("ERROR: ", "").strip() or exc.__class__.__name__


def run() -> None:
    app = DownloaderApp()
    app.mainloop()
