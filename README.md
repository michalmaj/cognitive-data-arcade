# Cognitive Data Arcade

**English** | [Polski](README.pl.md)

[![CI](https://github.com/michalmaj/cognitive-data-arcade/actions/workflows/ci.yml/badge.svg)](https://github.com/michalmaj/cognitive-data-arcade/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/michalmaj/cognitive-data-arcade)](https://github.com/michalmaj/cognitive-data-arcade/releases/latest)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/code-MIT-yellow)](LICENSE)
[![License: CC BY 4.0](https://img.shields.io/badge/content-CC%20BY%204.0-lightgrey)](LICENSE-CONTENT.md)

**Learn data science by playing games, using data that you create yourself.**

## Why this exists

Cognitive Data Arcade is a course of 31 short games for people who have never analysed
data or written code. The games are tasks from cognitive psychology: how fast you react,
how well you ignore distractions, how much you can keep in memory. While you play, the
game records your results. Then you use those results to learn data analysis,
statistics, machine learning and language processing (NLP). You clean the data, look
for patterns, test ideas and see where models get things wrong.

```
game → data → analysis → interpretation → reflection
```

The course has 6 modules and the app works in Polish and English. Every lesson tells
you what you will learn before you play, and asks you to check yourself afterwards.

## Download and run

Download the file for your system from the
**[latest release](https://github.com/michalmaj/cognitive-data-arcade/releases/latest)**.
You download a single file. You do not need Python or anything else.

- **Windows**: `CognitiveDataArcade-windows.exe`. Double-click it. If Windows
  SmartScreen appears, click **More info → Run anyway**.
- **macOS** (Apple Silicon, M1 or newer): `CognitiveDataArcade-macos.zip`.
  1. Open the downloaded zip (Safari opens it for you). You get
     `CognitiveDataArcade.app`, which you may drag to **Applications**.
  2. Double-click `CognitiveDataArcade.app`. The first time, macOS says it cannot
     verify the app. Close the message with **Done** (older macOS: **Cancel** or
     **OK**), not **Move to Trash**.
  3. Open **System Settings → Privacy & Security**, scroll down, click **Open Anyway**
     and confirm that you want to open it (macOS may ask for your password).

  From then on, a double-click is enough.
- **Linux**: `CognitiveDataArcade-linux`. In a terminal, go to the download folder
  (usually `cd ~/Downloads`), run `chmod +x CognitiveDataArcade-linux`, then
  `./CognitiveDataArcade-linux`.

Something not working? The [setup guide](SETUP.md) has step-by-step instructions and
fixes for common problems.

## How to play

1. On the first launch, type a nickname and choose a language. You can switch the
   language later with **L** in the menu.
2. In the menu, open a module and pick a lesson. Use the mouse or the arrow keys.
3. Read **What you'll learn**: the three things this lesson teaches.
4. Press **Enter** (**Play**) to start the game, or **T** (**Theory**) to read the
   theory and tasks first.
5. After the game you see your points and badges, and a short **Check that you can**
   list. Check whether you can now do each thing on it.

Go through the lessons in order, because each one builds on the lessons before it.

The measurement games (reaction time and the Module 2 experiments) save your results as
CSV files in `~/.cognitive_data_arcade/data/generated/`, one folder per game. `~` means
your home folder (on Windows: `C:\Users\<your name>`). Your data stays on your computer
and nothing is sent anywhere. The [student guide](STUDENT_GUIDE.md) explains how to
open and read these files.

## The course

| # | Module | Lessons | What you learn |
|--:|--------|:-------:|----------------|
| 1 | Data basics | 5 | Where behavioural data comes from, how it is recorded, and how to clean and explore it |
| 2 | Cognitive experiments | 6 | Classic attention and memory tasks (Stroop, Flanker, Go/No-Go, N-Back, visual search) and what your reaction times show |
| 3 | Statistics | 4 | Distributions, correlation versus causation, hypothesis tests and simple predictions |
| 4 | Machine learning | 4 | Features, classifiers, overfitting and finding anomalies |
| 5 | Language & NLP | 6 | How computers read text: words as tokens, TF-IDF, emotions, word meanings and topics, and how a model compares with you |
| 6 | Networks, ethics & finale | 6 | How information spreads, filter bubbles and bias. At the end you design your own study and look back at the data you created |

## For instructors

- Every lesson has its theory, notes and tasks inside the app (**Theory**, key **T**),
  in Polish and English.
- Markdown versions with instructor notes (timing, expected difficulties, suggested
  answers) are in [`lessons/`](lessons/). For now they cover only the first lessons.
- The course plan (syllabus) is in the app under **S**. Students can export their
  progress from their profile (**P**, then **X**). The export is a JSON file saved in
  their home folder.
- The educational content is licensed under CC BY 4.0. You may reuse and adapt it if
  you give credit.

## For developers

Run from source with Python 3.12+ and [uv](https://docs.astral.sh/uv/):

```bash
git clone https://github.com/michalmaj/cognitive-data-arcade.git
cd cognitive-data-arcade
uv sync
uv run cognitive-data-arcade
```

```bash
uv run pytest          # tests
uv run ruff check .    # lint
uv run ruff format .   # format
```

[CONTRIBUTING.md](CONTRIBUTING.md) lists the quality gates, commit conventions and local
checks. To build the downloadable app yourself, see
[Building the standalone app](CONTRIBUTING.md#building-the-standalone-app).

Stack: Python 3.12 · Pygame · Pandas · NumPy · Matplotlib · scikit-learn · uv · Ruff ·
pytest

## License

The code is licensed under [MIT](LICENSE). The educational content (lessons, theory,
tasks, notes) is licensed under [CC BY 4.0](LICENSE-CONTENT.md).
