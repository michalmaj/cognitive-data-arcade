# Setup guide

**English** | [Polski](SETUP.pl.md)

This guide is for students who use the downloaded app. The [README](README.md#download-and-run)
has the short version. You do not need to install Python or anything else, and
everything the app saves stays on your computer.

## 1. Download

Open the [latest release](https://github.com/michalmaj/cognitive-data-arcade/releases/latest)
and download the file for your system:

| System | File |
|--------|------|
| Windows | `CognitiveDataArcade-windows.exe` |
| macOS (Apple Silicon: M1 or newer) | `CognitiveDataArcade-macos.zip` |
| Linux | `CognitiveDataArcade-linux` |

There is no version for Macs with an Intel processor at the moment. If you have one,
tell your instructor.

Your browser may warn that the file is rarely downloaded or could be harmful. This is
expected: the app is new and has no paid publisher certificate. If you downloaded it
from the release page above, open the browser's list of downloads and choose to keep
the file. Do not download the app from anywhere else.

## 2. First launch

### Windows

1. Double-click `CognitiveDataArcade-windows.exe`. You can leave it in Downloads or
   move it to any folder, for example Documents.
2. If Windows SmartScreen appears, click **More info → Run anyway**.
3. Each start takes a few seconds, because the app unpacks itself first. This is
   normal.

If your antivirus blocks or removes the file, download it again from the release page.
If it is still blocked, tell your instructor. Do not turn off your antivirus.

### macOS

1. Open the downloaded zip (Safari opens it for you). You get `CognitiveDataArcade.app`,
   which you may drag to **Applications**.
2. Double-click `CognitiveDataArcade.app`. The first time, macOS says it cannot verify
   the app. Close the message with **Done** (older macOS: **Cancel** or **OK**), not
   **Move to Trash**.
3. Open **System Settings → Privacy & Security**, scroll down and click **Open Anyway**.
   Then click **Open** to confirm (macOS may ask for your password).

From then on, a double-click is enough. After each update, do steps 2 and 3 once more.

### Linux

1. Open a terminal and go to the download folder (usually `cd ~/Downloads`).
2. Run `chmod +x CognitiveDataArcade-linux`, then `./CognitiveDataArcade-linux`.

Without a terminal: in your file manager, open the file's properties and allow running
it as a program (the wording depends on your system), then double-click the file. If
nothing happens, use the terminal steps above.

## 3. Your data

The app saves:

- your profile: nickname, language, progress, points, badges and settings;
- one CSV file per session of the measurement games (reaction time and the Module 2
  experiments);
- a font cache for the charts;
- `last-error.txt`, only if the app has crashed (see
  [The app closed by itself](#the-app-closed-by-itself)).

Nothing is sent anywhere. Everything is in one folder, `~/.cognitive_data_arcade`.
`~` means your home folder (on Windows: `C:\Users\<your name>`).

```
.cognitive_data_arcade/
  profile.json              your profile
  data/generated/<game>/    CSV files, one per session, named by date and time
  exports/                  empty (not used yet)
  matplotlib/               font cache for the charts
  last-error.txt            only after a crash
```

If you export your progress (profile **P**, then **X**), the app saves
`cda_progress_<nickname>.json` directly in your home folder.

### Opening the folder

On macOS and Linux, folders whose names start with a dot are hidden.

- **macOS**: in Finder, choose **Go → Go to Folder** (Shift-Command-G), type
  `~/.cognitive_data_arcade` and press Return.
- **Windows**: in File Explorer, click the address bar, type
  `%USERPROFILE%\.cognitive_data_arcade` and press Enter.
- **Linux**: in the file manager, open your home folder and press Ctrl+H to show
  hidden folders.

### Deleting data in the app

Open your profile with **P**, then press **R**. Press the number of an option, then
confirm with Enter (Esc cancels).

| Key | Option | What it deletes |
|:---:|--------|-----------------|
| 1 | **Clear points and badges** | points, badges and the list of completed lessons |
| 2 | **Reset module progress** | your place in the modules; the introduction shows again |
| 3 | **Full reset** | all progress; the next start shows the first-launch screen again |
| 4 | **Delete CSV files** | all CSV files of the measurement games; the profile stays |

**Log out & reset data** (bottom left of the profile): click it and confirm with Enter.
The app deletes your profile and all CSV files, then asks for a nickname again.

## 4. Updating

1. Download the new version from the
   [latest release](https://github.com/michalmaj/cognitive-data-arcade/releases/latest).
2. Replace the old file with the new one. On macOS, drag the new
   `CognitiveDataArcade.app` to **Applications** and choose to replace the old one. Then
   do steps 2 and 3 of [macOS](#macos) once more.

Your progress and data stay, because they are kept in `~/.cognitive_data_arcade`, not
in the app.

## 5. Removing the app

1. Delete the app: `CognitiveDataArcade-windows.exe`, `CognitiveDataArcade.app` or
   `CognitiveDataArcade-linux`.
2. Delete the folder `~/.cognitive_data_arcade` (see
   [Opening the folder](#opening-the-folder)).
3. If you exported your progress, delete `cda_progress_<nickname>.json` from your home
   folder.

Older versions (v1.0.0b1 and earlier) kept the chart font cache in `~/.matplotlib`
(Linux: `~/.cache/matplotlib`). You can delete that folder too, unless you use
Matplotlib yourself.

## 6. Troubleshooting

### The app closed by itself

Open it again. Your progress is saved after every change and game results after every
trial, so at most the game you were playing is incomplete.

In most cases the app also leaves `last-error.txt` in `~/.cognitive_data_arcade`. It
describes the error: the app version, your system and the place in the code where the
error happened. It contains no personal data: your home folder, your user name and your
nickname are replaced with `~`, `<user>` and `<nick>`. Nothing is sent anywhere. You
may show the file to your instructor, but you do not have to.

### macOS says the app is damaged or cannot be opened

Delete the app, download the zip again and open it with a double-click in Finder.

### macOS does not show Open Anyway

Double-click the app again and close the message with **Done**. Then go back to
**System Settings → Privacy & Security** and scroll down.

### Windows: nothing happens, or the file is gone

Your antivirus may have blocked the file. Download it again from the release page. If
it is still blocked, tell your instructor. Do not turn off your antivirus.

### Linux: the window does not appear

Start the app from the terminal like this:

```bash
SDL_VIDEODRIVER=x11 ./CognitiveDataArcade-linux
```

### The window is too small or too big

Press **F11** to switch full screen on or off.

### Asking for help

Tell your instructor in class what you were doing when the problem appeared. If
`last-error.txt` exists, you may show it.
