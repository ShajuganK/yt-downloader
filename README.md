# YouTube Downloader

A clean, dark-themed desktop app for downloading YouTube videos in any available quality, from **144p up to 4K**, or as **MP3 audio**.
Paste a link, pick a quality, choose a folder, click **Download**.

Built with **Python**, **Tkinter** and **[yt-dlp](https://github.com/yt-dlp/yt-dlp)**. It can be packaged as a Windows `.exe` and installer.

![App screenshot](docs/screenshot.png)

---

## Table of contents

- [Features](#features)
- [How it works](#how-it-works)
- [Project structure](#project-structure)
- [Requirements](#requirements)
- [Run from source](#run-from-source)
- [How to use the app](#how-to-use-the-app)
- [Build a Windows .exe and installer](#build-a-windows-exe-and-installer)
- [Customising the look](#customising-the-look)
- [Troubleshooting](#troubleshooting)
- [Tech stack](#tech-stack)
- [Disclaimer](#disclaimer)

---

## Features

- **Lists the qualities a video really has.** Every resolution YouTube offers for that video, sorted low to high, with an estimated file size.
- **Audio only (MP3).** Extracts and converts the audio at 192 kbps.
- **Choose where to save.** A folder picker that remembers your last folder.
- **Live progress.** Percentage, downloaded/total size, speed and time remaining.
- **Cancel any time.** Stops the download cleanly.
- **Open Folder.** Jumps to the downloaded file.
- **Responsive UI.** Downloads run in a background thread, so the window never freezes.
- **Dark-blue theme.** Custom styled buttons, cards and progress bar, with a dark title bar on Windows 10 and 11.
- **Packaging ready.** One script builds a standalone `.exe`, and an Inno Setup script builds a proper installer.

## How it works

```
 Paste URL ─► "Get Qualities" ─► yt-dlp reads the video's format list ─► dropdown (144p … 4K, MP3)
                                                                              │
 Choose folder ─► "Download" ─► worker thread: yt-dlp downloads video + audio streams
                                              ffmpeg merges them into one .mp4 (or converts to .mp3)
                                              progress events ─► queue ─► GUI updates the progress bar
```

1. **Reading qualities.** `yt-dlp` asks YouTube for the video's details without downloading anything. YouTube serves HD video and audio as **separate streams**, so the app groups the video streams by resolution and adds the best audio stream's size to estimate the total.
2. **Downloading.** Each quality in the dropdown maps to a yt-dlp *format selector*, for example `bestvideo[height=1080]+bestaudio`. yt-dlp downloads both streams and **ffmpeg** merges them into a single `.mp4`.
3. **Threading.** Tkinter widgets may only be updated from the main thread. The download runs on a worker thread that puts progress messages into a thread-safe `queue.Queue`. The main thread reads that queue every 100 ms and updates the UI.
4. **JavaScript runtime.** YouTube now requires a JavaScript engine to unlock its streams. yt-dlp uses **Deno** (or Node.js 22+) for this, through the `yt-dlp-ejs` package.

## Project structure

```
yt-downloader/
├── main.py               # Entry point: python main.py
├── app/
│   ├── __init__.py
│   ├── downloader.py     # Core logic: read qualities, download, progress, cancel (no UI code)
│   ├── gui.py            # Tkinter window, background threads, event queue
│   └── theme.py          # Colours, fonts, button/progress styles, logo, dark title bar
├── tools/
│   └── make_icon.py      # Generates assets/icon.ico for the .exe and installer
├── bin/
│   └── README.txt        # Put deno.exe here to bundle it into the .exe (optional)
├── docs/
│   └── screenshot.png
├── requirements.txt      # Runtime dependencies
├── requirements-dev.txt  # Build-only dependencies (PyInstaller, Pillow)
├── run_windows.bat       # One-click launcher (Windows)
├── run_mac_linux.sh      # Launcher (macOS / Linux)
├── build_exe.bat         # Builds dist\YouTubeDownloader\YouTubeDownloader.exe
├── installer.iss         # Inno Setup script -> YouTubeDownloader-Setup-x.y.z.exe
└── .gitignore
```

## Requirements

| Requirement | Notes |
|---|---|
| **Python 3.10+** | Tkinter is included in the python.org installers for Windows and macOS. On Linux: `sudo apt install python3-tk python3-venv` |
| **Deno** *(or Node.js 22+)* | Needed by yt-dlp for YouTube. Windows: `winget install DenoLand.Deno` · macOS: `brew install deno` · Linux: `curl -fsSL https://deno.land/install.sh \| sh` |
| **ffmpeg** | Nothing to install. A copy is bundled through the `imageio-ffmpeg` package. A system ffmpeg is used if you have one. |

## Run from source

**Quick start (Windows):** double-click `run_windows.bat`. It creates a virtual environment, installs the dependencies on the first run and starts the app.

**Quick start (macOS / Linux):**
```bash
chmod +x run_mac_linux.sh
./run_mac_linux.sh
```

**Manual setup:**
```bash
git clone https://github.com/YOUR-USERNAME/yt-downloader.git
cd yt-downloader

python -m venv .venv
# Windows:      .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate

pip install -r requirements.txt
python main.py
```

## How to use the app

1. **Paste** a YouTube video URL and press **Enter** or click **Get Qualities**.
2. **Pick a quality** from the dropdown. The highest is pre-selected. Choose *Audio only* for MP3.
3. **Choose a folder** with **Browse…**. The default is your Downloads folder or the last folder you used.
4. Click **Download**. Watch the progress, click **Cancel** to stop, or **Open Folder** when it's done.

Files are saved as `Video Title [1080p].mp4` or `Video Title.mp3`.

## Build a Windows .exe and installer

1. **(Recommended) Bundle Deno**, so users don't need to install it:
   download `deno-x86_64-pc-windows-msvc.zip` from [Deno releases](https://github.com/denoland/deno/releases/latest), extract it and put `deno.exe` in `bin\`.
2. **Build the app:**
   ```powershell
   .\build_exe.bat
   ```
   The result is `dist\YouTubeDownloader\YouTubeDownloader.exe`, plus an `_internal` folder it needs.
3. **Build the installer:** install [Inno Setup](https://jrsoftware.org/isdl.php), open `installer.iss` and press **Build → Compile**.
   The result is `installer_output\YouTubeDownloader-Setup-1.0.0.exe`, a single file that installs the app with Start Menu and desktop shortcuts and an uninstaller.

**Releasing a new version:** change `MyAppVersion` in `installer.iss`, run `build_exe.bat` again and recompile.

> Windows SmartScreen may show *"Windows protected your PC"* because the app isn't code-signed. Click **More info → Run anyway**.

## Customising the look

All colours live in the `C` class at the top of [`app/theme.py`](app/theme.py):

```python
class C:
    BG = "#0a1224"       # window background
    CARD = "#121f3d"     # panels
    ACCENT = "#3b82f6"   # buttons and progress bar
    CYAN = "#22d3ee"     # headings and percentage
    ...
```

Change a value and restart the app.

## Troubleshooting

| Problem | Fix |
|---|---|
| "No supported JavaScript runtime", missing formats, or HTTP 403 | Install Deno (see [Requirements](#requirements)) and restart the app. |
| It worked before but fails now | YouTube changes often. Update yt-dlp: `pip install -U "yt-dlp[default]" yt-dlp-ejs` (or rebuild the `.exe`). |
| "Sign in to confirm you're not a bot" / age-restricted videos | Not supported. These need browser cookies. |
| `No module named tkinter` (Linux) | `sudo apt install python3-tk` |
| `.\build_exe.bat` "is not recognized" | Run it from the project folder, and check that the file exists there (`dir *.bat`). |
| Antivirus flags the `.exe` | A known false positive with PyInstaller apps. Add an exception for the `dist` folder. |

## Tech stack

| Part | Technology |
|---|---|
| Language | Python 3 |
| GUI | Tkinter / ttk (`clam` theme, custom styles) |
| Download engine | [yt-dlp](https://github.com/yt-dlp/yt-dlp) + `yt-dlp-ejs` |
| JavaScript runtime | [Deno](https://deno.com/) (or Node.js 22+) |
| Media processing | ffmpeg via [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) |
| Packaging | [PyInstaller](https://pyinstaller.org/) |
| Installer | [Inno Setup](https://jrsoftware.org/isinfo.php) |

## Disclaimer

This project is for personal and educational use. Only download videos that you own, that are licensed for download (for example Creative Commons), or that you have permission to save. Downloading other content may violate [YouTube's Terms of Service](https://www.youtube.com/t/terms) and copyright law. You are responsible for how you use this tool.