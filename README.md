# Video Clip Tool — Setup & Usage Guide

This tool searches through large collections of home videos (`.mov` and `.mts` files), finds one specific person using reference photos, and saves short clips of every time they appear.

You run it in three steps:

1. **Index** — Scan all videos once and remember every face found (slow; usually run overnight).
2. **Search** — Compare your reference photos against that index (fast; minutes).
3. **Export** — Cut the matching sections into new video files.

After the first index, you only repeat steps 2 and 3 if you want to search for a different person or adjust settings.

---

## Table of contents

- [What you need](#what-you-need)
- [Folder setup](#folder-setup-before-you-install)
- [Install on macOS](#install-on-macos)
- [Install on Windows](#install-on-windows)
- [Configure the tool](#configure-the-tool)
- [How to use the tool](#how-to-use-the-tool)
- [Adjusting accuracy](#adjusting-accuracy-if-results-are-wrong)
- [Where files are saved](#where-files-are-saved)
- [Troubleshooting](#troubleshooting)
- [Quick command reference](#quick-command-reference)
- [Technical overview](#technical-overview)

---

## What you need


| Item                 | Details                                                                              |
| -------------------- | ------------------------------------------------------------------------------------ |
| **Computer**         | Mac (Apple Silicon M1/M2/M3/M4 recommended) or Windows 10/11                         |
| **Disk space**       | Same drive as your videos, plus a few GB for the index and exported clips            |
| **Videos**           | `.mov` or `.mts` files in folders on your computer or external drive                 |
| **Reference photos** | 3–10 clear pictures of the person’s face (see [Reference photos](#reference-photos)) |
| **Internet**         | Only for the first install (downloads required software)                             |
| **Patience**         | Indexing thousands of videos can take several hours                                  |


You do **not** need programming experience. You will copy and paste commands into a text window called **Terminal** (Mac) or **Command Prompt** / **PowerShell** (Windows).

---

## Folder setup before you install

Put the project and your data in easy-to-find places.

**Recommended layout:**

```
video-clip-tool/          ← this project (from GitHub or a zip)
reference_faces/          ← photos of the person you are looking for
data/                     ← created automatically (index, results, clips)
```

Your **video library** can live anywhere (external drive is fine). You will point the tool at it in `config.yaml`.

### Reference photos

Create a folder (for example `reference_faces`) with several images:

- Face clearly visible, not tiny in the frame
- Mix of angles: front, left profile, right profile
- Different lighting if possible
- Formats: `.jpg`, `.jpeg`, `.png`, `.webp`, or `.bmp`
- One face per photo (the main person centered)

Example:

```
reference_faces/
  front.jpg
  side_left.jpg
  side_right.jpg
```

---

## Install on macOS

These steps are for Mac with **Apple Silicon** (M1/M2/M3/M4). Intel Macs work but indexing is slower; keep `use_coreml: false` in config if you see errors about CoreML.

### Step 1 — Install Homebrew (one-time)

Homebrew installs other tools this project needs.

1. Open **Terminal** (Applications → Utilities → Terminal, or Spotlight: type `Terminal`).
2. Paste this line and press **Enter**:

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

1. Follow the on-screen instructions. If it asks for your Mac password, type it (nothing will appear as you type — that is normal) and press Enter.

### Step 2 — Install ffmpeg and Python (one-time)

In Terminal, run:

```bash
brew install ffmpeg python@3.12
```

When finished, check ffmpeg:

```bash
ffmpeg -version
```

You should see version text, not “command not found.”

### Step 3 — Open the project folder

If the project is in Documents:

```bash
cd ~/Documents/GitHub/video-clip-tool
```

Change the path if yours is different. Tip: type `cd`  (with a space), then drag the `video-clip-tool` folder into Terminal and press Enter.

### Step 4 — Create a virtual environment and install (one-time)

Copy and paste these lines **one at a time**:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

The last line may take several minutes. The first time you **index** or **search**, extra face-recognition files (~hundreds of MB) download automatically.

When you see `(.venv)` at the start of your Terminal line, the environment is active. You need this for every session before running commands below.

### Step 5 — Create your config file (one-time)

```bash
cp config.example.yaml config.yaml
```

Open `config.yaml` in TextEdit or any text editor. Set `video_root` to the folder that contains all your video folders (see [Configure the tool](#configure-the-tool)).

On Mac, leave:

```yaml
use_coreml: true
```

---

## Install on Windows

### Step 1 — Install Python (one-time)

1. Go to [https://www.python.org/downloads/](https://www.python.org/downloads/)
2. Download **Python 3.12** (or 3.11+).
3. Run the installer.
4. **Important:** On the first screen, check **“Add python.exe to PATH”**, then click **Install Now**.

### Step 2 — Install ffmpeg (one-time)

**Option A — winget (Windows 11 / recent Windows 10)**

1. Open **PowerShell** (right-click Start → Windows PowerShell or Terminal).
2. Run:

```powershell
winget install ffmpeg
```

**Option B — Manual install**

1. Download a build from [https://www.gyan.dev/ffmpeg/builds/](https://www.gyan.dev/ffmpeg/builds/) (release “ffmpeg-release-essentials.zip”).
2. Unzip it (e.g. to `C:\ffmpeg`).
3. Add the `bin` folder to your PATH:
  - Press Windows key, type **environment variables**, open **Edit the system environment variables**.
  - Click **Environment Variables** → under **User variables**, select **Path** → **Edit** → **New** → enter `C:\ffmpeg\bin` (or your actual path) → OK on all dialogs.
4. **Close and reopen** PowerShell.

Check ffmpeg:

```powershell
ffmpeg -version
```

You should see version information.

### Step 3 — Open the project folder

In PowerShell:

```powershell
cd C:\Users\YourName\Documents\GitHub\video-clip-tool
```

Replace with your real path. Tip: type `cd`  then drag the folder into the window.

### Step 4 — Create a virtual environment and install (one-time)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
```

If PowerShell says running scripts is disabled, run this **once** (as Administrator optional):

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

Then activate again:

```powershell
.\.venv\Scripts\Activate.ps1
pip install -e .
```

You should see `(.venv)` at the start of the prompt. Use this environment every time before running tool commands.

**Alternative — Command Prompt instead of PowerShell:**

```cmd
python -m venv .venv
.venv\Scripts\activate.bat
pip install -e .
```

### Step 5 — Create your config file (one-time)

```powershell
copy config.example.yaml config.yaml
```

Open `config.yaml` in Notepad. Set `video_root` to your video library (see below).

**On Windows you must set:**

```yaml
use_coreml: false
```

CoreML is Mac-only. The tool will use the CPU; indexing takes longer but works the same.

---

## Configure the tool

Edit `config.yaml` in the project folder with any text editor.

### Most important setting: `video_root`

This is the **top folder** that contains your video folders (the tool searches all subfolders for `.mov` and `.mts` files).

**macOS example:**

```yaml
video_root: /Users/jane/Documents/FamilyVideos
```

**Windows example:**

```yaml
video_root: D:/FamilyVideos
```

Use forward slashes on Windows in this file — that is fine.

**How to find the path:**


| macOS                                                                                                       | Windows                                                                                                       |
| ----------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| In Finder, right-click the folder → hold **Option** → **Copy … as Pathname**, then paste into `config.yaml` | Open the folder in File Explorer, click the address bar, copy the path, change backslashes to forward slashes |


### Other settings (usually leave as-is at first)


| Setting           | What it does                                                 | Default      |
| ----------------- | ------------------------------------------------------------ | ------------ |
| `padding_sec`     | Extra seconds before and after each clip                     | `3.0`        |
| `gap_merge_sec`   | Merge appearances if the person looks away briefly (seconds) | `2.5`        |
| `match_threshold` | How strict the face match is (higher = fewer false matches)  | `0.45`       |
| `sample_fps`      | How many frames per second to analyze when indexing          | `1.0`        |
| `output_dir`      | Where exported clips are saved                               | `data/clips` |
| `use_coreml`      | Mac acceleration (`true` on Mac, `**false` on Windows**)     | see above    |


Save the file when done.

---

## How to use the tool

Every time you open a new Terminal or PowerShell window, go to the project folder and **activate** the environment first.

**macOS:**

```bash
cd ~/Documents/GitHub/video-clip-tool
source .venv/bin/activate
```

**Windows (PowerShell):**

```powershell
cd C:\Users\YourName\Documents\GitHub\video-clip-tool
.\.venv\Scripts\Activate.ps1
```

You should see `(.venv)` in the prompt.

---

### Step 1 — Index your videos (run once, or again after adding new videos)

This reads every video and builds a searchable database. For ~2,000 files, plan to **leave the computer on overnight**.

**macOS / Windows (same command):**

```bash
video-clip-tool index --config config.yaml
```

If you did not set `video_root` in config, you can pass the folder directly:

```bash
video-clip-tool index "D:/FamilyVideos" --config config.yaml
```

**What you will see:** A progress bar counting files. When finished, it reports how many files were indexed vs skipped (unchanged files are skipped on later runs).

**Re-running index:** Safe. New or changed videos are processed; unchanged ones are skipped.

---

### Step 2 — Search for the person

Uses your `reference_faces` folder and finds matching moments in all indexed videos.

```bash
video-clip-tool search --refs reference_faces --person "Mom" --config config.yaml
```

Replace `"Mom"` with any label you like (used for the output folder name). Replace `reference_faces` with your folder name if different.

**Preview results without saving** (recommended the first time):

```bash
video-clip-tool search --refs reference_faces --person "Mom" --config config.yaml --dry-run
```

This prints a list of video files and time ranges on screen.

**Output:** `data/matches.json` (list of segments to export).

---

### Step 3 — Export clips

Creates short `.mp4` files in `data/clips/PersonName/` (or your `output_dir`).

```bash
video-clip-tool export --matches data/matches.json --config config.yaml
```

**Preview what would be created (no files written):**

```bash
video-clip-tool export --matches data/matches.json --config config.yaml --list-only
```

**If clips start at the wrong time** (common with `.mts` camcorder files), use re-encode (slower, more accurate):

```bash
video-clip-tool export --matches data/matches.json --config config.yaml --reencode
```

When export finishes, open the `data/clips` folder (or your `output_dir`) in Finder or File Explorer. A `manifest.csv` file lists every source video and output clip.

---

### Typical workflow summary

```
┌─────────────────────────────────────────────────────────────┐
│  ONE TIME (or when you add many new videos)                 │
│  1. Install software (see macOS or Windows section)         │
│  2. Edit config.yaml (video_root, use_coreml on Windows)    │
│  3. video-clip-tool index --config config.yaml              │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│  EACH PERSON YOU SEARCH FOR                                 │
│  4. Put photos in reference_faces/                          │
│  5. video-clip-tool search --refs reference_faces ...         │
│  6. video-clip-tool export --matches data/matches.json ...  │
└─────────────────────────────────────────────────────────────┘
```

---

## Adjusting accuracy if results are wrong

Try these in order. You can edit `config.yaml` or add options to the `search` command.

### Too few clips (person was missed)

1. Add more reference photos (side angles).
2. Run search with a **lower** threshold:

```bash
video-clip-tool search --refs reference_faces --person "Mom" --threshold 0.40 --config config.yaml --dry-run
```

1. If still missing people, increase `sample_fps` to `2.0` in `config.yaml`, then run **index** again (takes longer).

### Too many wrong clips (someone else matched)

1. Add more photos of the **correct** person only.
2. Use a **higher** threshold:

```bash
video-clip-tool search --refs reference_faces --person "Mom" --threshold 0.50 --config config.yaml --dry-run
```

### One appearance split into multiple clips (head turned away)

Increase gap merging in config:

```yaml
gap_merge_sec: 4.0
```

Or on the command line:

```bash
video-clip-tool search --refs reference_faces --person "Mom" --gap-merge 4.0 --config config.yaml
```

### Clips start too late or end too early

Increase padding in config:

```yaml
padding_sec: 5.0
```

Or:

```bash
video-clip-tool search --refs reference_faces --person "Mom" --padding 5 --config config.yaml
```

---

## Where files are saved

All of these are inside your `video-clip-tool` folder unless you changed paths in config:


| File / folder                | Purpose                                                                                       |
| ---------------------------- | --------------------------------------------------------------------------------------------- |
| `data/index.db`              | Searchable database built by **index** (do not delete unless you want to re-index everything) |
| `data/matches.json`          | Results from **search**                                                                       |
| `data/clips/YourPersonName/` | Exported `.mp4` clips                                                                         |
| `data/clips/manifest.json`   | Machine-readable list of exports                                                              |
| `data/clips/manifest.csv`    | Same list, open in Excel or Numbers                                                           |


Your **original videos are never modified or deleted.**

---

## Troubleshooting

### “command not found: video-clip-tool” or “ffmpeg”

- Make sure the virtual environment is activated — you should see `(.venv)` in the prompt.
- **ffmpeg:** Reinstall (Mac: `brew install ffmpeg`, Windows: winget or PATH step above). Close and reopen Terminal/PowerShell.

### “No face detected in reference image”

- Use a clearer, closer photo with one face.
- Try a different image format (`.jpg`).

### “No images found in reference_faces”

- Check the folder name and that it contains `.jpg` / `.png` files.
- Run commands from the `video-clip-tool` folder, or use the full path: `--refs C:/Users/You/reference_faces`

### Index is very slow

- Normal for large libraries. Leave the computer plugged in and awake.
- Windows: ensure `use_coreml: false` (CPU is slower than Mac with CoreML).
- Close other heavy apps.

### Search returns zero segments

- Confirm **index** finished successfully (`data/index.db` should exist and be large).
- Lower `--threshold` slightly (e.g. `0.40`).
- Verify reference photos are the same person as in the videos.

### InsightFace `FutureWarning` during index

If you see repeated messages like ``estimate` is deprecated ... SimilarityTransform` from `insightface/utils/face_align.py`, indexing is still working. That comes from InsightFace 0.7.3 with scikit-image 0.26+; the tool suppresses it so progress output stays readable.

### CoreML warnings (Mac)

- Set `use_coreml: false` in `config.yaml` — the tool falls back to CPU.

### PowerShell “cannot be loaded because running scripts is disabled” (Windows)

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

Or use **Command Prompt** with `.venv\Scripts\activate.bat` instead.

### Exported clip timing is slightly off (especially `.mts`)

Use `--reencode` on export (see Step 3).

### First run downloads fail

- Check internet connection and firewall.
- Run `pip install -e .` again with the venv activated.

---

## Quick command reference

Activate environment first (see [How to use the tool](#how-to-use-the-tool)).


| What you want     | Command                                                                              |
| ----------------- | ------------------------------------------------------------------------------------ |
| Index all videos  | `video-clip-tool index --config config.yaml`                                         |
| Search for person | `video-clip-tool search --refs reference_faces --person "Name" --config config.yaml` |
| Preview search    | Add `--dry-run` to search                                                            |
| Export clips      | `video-clip-tool export --matches data/matches.json --config config.yaml`            |
| Preview export    | Add `--list-only` to export                                                          |
| Help              | `video-clip-tool --help`                                                             |


---

## Technical overview

For developers or curious users:

- **Index** — Samples video at 1 fps via ffmpeg, detects faces with InsightFace (`buffalo_l`), stores embeddings in SQLite.
- **Search** — Cosine similarity against multiple reference photos; merges nearby hits with configurable padding and gap bridging.
- **Export** — ffmpeg stream copy (fast) or H.264 re-encode (accurate cuts on MTS).

Supported inputs: `.mov`, `.mts` (case-insensitive). Default output: `.mp4`.

Requirements: Python 3.11+, ffmpeg, dependencies in `pyproject.toml`.