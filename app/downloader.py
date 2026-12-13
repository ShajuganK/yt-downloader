"""
Core download logic (no GUI code here).

Wraps yt-dlp so the GUI only has to call two functions:
    fetch_video_info(url)                -> VideoInfo (title + list of QualityOption)
    download(url, option, dest_dir, ...) -> path of the finished file
"""
from __future__ import annotations

import os
import shutil
import sys
import threading
from pathlib import Path
from dataclasses import dataclass, field
from typing import Callable, Optional

import yt_dlp
from yt_dlp.utils import DownloadCancelled


# --------------------------------------------------------------------------- #
# Data classes
# --------------------------------------------------------------------------- #
@dataclass
class QualityOption:
    label: str                      # what the user sees, e.g. "1080p60  (~245 MB)"
    format_selector: str            # yt-dlp -f expression
    audio_only: bool = False
    height: Optional[int] = None    # video height used for sorting


@dataclass
class VideoInfo:
    title: str
    duration: Optional[int]
    uploader: Optional[str]
    options: list[QualityOption] = field(default_factory=list)


@dataclass
class Progress:
    percent: float          # 0 - 100
    downloaded: int         # bytes
    total: Optional[int]    # bytes (may be unknown)
    speed: Optional[float]  # bytes / sec
    eta: Optional[int]      # seconds
    stage: str              # human-readable stage text


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _ffmpeg_location() -> Optional[str]:
    """Prefer a system ffmpeg; fall back to the binary bundled by imageio-ffmpeg."""
    if shutil.which("ffmpeg"):
        return None  # yt-dlp will find it on PATH
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def _bundled_deno() -> Optional[str]:
    """Return the path of a deno binary shipped with the app (bin/deno[.exe]), if any.

    Works both when running from source (project/bin) and from a PyInstaller build
    (files are unpacked under sys._MEIPASS).
    """
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    exe = "deno.exe" if os.name == "nt" else "deno"
    candidate = base / "bin" / exe
    return str(candidate) if candidate.is_file() else None


def _js_runtimes() -> dict:
    deno = _bundled_deno()
    return {"deno": {"path": deno} if deno else {}, "node": {}}


def _base_opts() -> dict:
    opts = {
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,          # progress goes to our hook, not the console
        "noplaylist": True,          # a watch?v=..&list=.. URL downloads just the video
        # YouTube needs a JavaScript runtime (Deno recommended, Node >= 22 also works)
        "js_runtimes": _js_runtimes(),
    }
    ffmpeg = _ffmpeg_location()
    if ffmpeg:
        opts["ffmpeg_location"] = ffmpeg
    return opts


def human_size(num: Optional[float]) -> str:
    if not num:
        return "?"
    for unit in ("B", "KB", "MB", "GB"):
        if num < 1024:
            return f"{num:.0f} {unit}" if unit in ("B", "KB") else f"{num:.1f} {unit}"
        num /= 1024
    return f"{num:.1f} TB"


def _fmt_size(f: dict) -> Optional[int]:
    return f.get("filesize") or f.get("filesize_approx")


# --------------------------------------------------------------------------- #
# Step 1: read the available qualities
# --------------------------------------------------------------------------- #
def fetch_video_info(url: str) -> VideoInfo:
    """Ask YouTube which formats exist for this video and build a quality list."""
    with yt_dlp.YoutubeDL({**_base_opts(), "skip_download": True}) as ydl:
        info = ydl.extract_info(url, download=False)

    if info.get("_type") == "playlist":
        raise ValueError("That is a playlist link. Please paste a single video URL.")

    formats = info.get("formats") or []

    # Best audio stream (used to estimate total size of video+audio)
    audio_formats = [f for f in formats
                     if f.get("acodec") not in (None, "none") and f.get("vcodec") in (None, "none")]
    best_audio = max(audio_formats, key=lambda f: f.get("abr") or 0, default=None)
    audio_size = _fmt_size(best_audio) if best_audio else None

    # Group video streams by height
    by_height: dict[int, dict] = {}
    for f in formats:
        if f.get("vcodec") in (None, "none"):
            continue
        h, w = f.get("height"), f.get("width")
        if not h:
            continue
        entry = by_height.setdefault(h, {"fps": 0, "size": None, "short_side": min(h, w) if w else h})
        entry["fps"] = max(entry["fps"], int(f.get("fps") or 0))
        size = _fmt_size(f)
        if size and (entry["size"] is None or size > entry["size"]):
            entry["size"] = size

    options: list[QualityOption] = []
    for h in sorted(by_height):                       # low -> high
        e = by_height[h]
        name = f"{e['short_side']}p" + (str(e["fps"]) if e["fps"] > 30 else "")
        total = (e["size"] or 0) + (audio_size or 0) if e["size"] else None
        selector = (
            f"bestvideo[height={h}][ext=mp4]+bestaudio[ext=m4a]/"
            f"bestvideo[height={h}]+bestaudio/"
            f"best[height<={h}]"
        )
        options.append(QualityOption(
            label=f"{name}  (~{human_size(total)})  MP4",
            format_selector=selector,
            height=h,
        ))

    options.append(QualityOption(
        label=f"Audio only  (~{human_size(audio_size)})  MP3",
        format_selector="bestaudio/best",
        audio_only=True,
    ))

    if len(options) == 1 and not audio_formats:
        raise ValueError("No downloadable formats were found for this video.")

    return VideoInfo(
        title=info.get("title") or "Unknown title",
        duration=info.get("duration"),
        uploader=info.get("uploader"),
        options=options,
    )


# --------------------------------------------------------------------------- #
# Step 2: download the chosen quality
# --------------------------------------------------------------------------- #
def download(
    url: str,
    option: QualityOption,
    dest_dir: str,
    on_progress: Callable[[Progress], None],
    cancel_event: threading.Event,
) -> str:
    """Download `url` in the chosen quality into `dest_dir`. Returns the final file path."""
    os.makedirs(dest_dir, exist_ok=True)
    final_path: dict[str, str] = {}
    part = {"n": 0}

    def progress_hook(d: dict) -> None:
        if cancel_event.is_set():
            raise DownloadCancelled("Cancelled by user")

        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            done = d.get("downloaded_bytes") or 0
            pct = (done / total * 100) if total else 0.0
            kind = "audio" if (d.get("info_dict") or {}).get("vcodec") == "none" else "video"
            on_progress(Progress(pct, done, total, d.get("speed"), d.get("eta"),
                                 f"Downloading {kind} stream"))
        elif d["status"] == "finished":
            part["n"] += 1
            on_progress(Progress(100, 0, None, None, None, "Stream downloaded, processing..."))

    def postprocessor_hook(d: dict) -> None:
        if d["status"] == "started":
            name = d.get("postprocessor", "")
            text = {"Merger": "Merging video + audio...",
                    "ExtractAudio": "Converting to MP3...",
                    "MoveFiles": "Finishing..."}.get(name, f"Post-processing ({name})...")
            on_progress(Progress(100, 0, None, None, None, text))

    def post_hook(filepath: str) -> None:
        final_path["path"] = filepath

    if option.audio_only:
        outtmpl = os.path.join(dest_dir, "%(title)s.%(ext)s")
    else:
        outtmpl = os.path.join(dest_dir, "%(title)s%(height& [{}p]|)s.%(ext)s")

    opts = {
        **_base_opts(),
        "format": option.format_selector,
        "outtmpl": outtmpl,
        "progress_hooks": [progress_hook],
        "postprocessor_hooks": [postprocessor_hook],
        "post_hooks": [post_hook],
        "overwrites": False,
        "continuedl": True,
    }
    if option.audio_only:
        opts["postprocessors"] = [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        }]
    else:
        opts["merge_output_format"] = "mp4"

    with yt_dlp.YoutubeDL(opts) as ydl:
        ydl.download([url])

    return final_path.get("path", dest_dir)
