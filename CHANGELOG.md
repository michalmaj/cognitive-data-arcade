# Changelog

All notable changes to Cognitive Data Arcade are documented here.

## [Unreleased]

Visual refresh — engine-wide typography and a new main menu. Students said the app looked like a cheap 90s game; this pass replaces the font, makes small text readable, fixes fullscreen and rebuilds the main menu around the course modules.

### Added

- **What you'll learn** — students said the course had no clear goal. Every lesson now has three short learning goals in Polish and English, shown under "Czego się nauczysz" in the menu's lesson panel and on the how-to-play screen, and again after the game under "Sprawdź się" on the session summary, so the student can check what they took away. The goals are plain infinitive phrases written from each lesson's theory and game; the Markdown "Cele kształcenia" in `lessons/01–10` stay as the instructor-facing version.
- **Error report file** — since the macOS app and the Windows `.exe` have no console, a crash used to leave nothing behind. The app now writes `~/.cognitive_data_arcade/last-error.txt` with the version, the system and the traceback. Home paths, the user name and the nickname are replaced with `~`, `<user>` and `<nick>`; nothing is sent anywhere, and the student decides whether to show it. `--self-check` gains a 21st item that proves this scrubbing inside each built app.

### Changed

- **Inter typography** — every screen and game now renders in Inter (Regular, Medium, SemiBold; static TTFs bundled with the SIL Open Font License in `assets/fonts/`). Polish diacritics and arrows render correctly.
- **Readable size rule** — existing `get_font(size)` calls map to `max(13, round(size * 0.72) + 2)` px, and nominal sizes of 26 and above use SemiBold, so no text is smaller than 13 px. New code can ask for exact pixels with `get_font_px(px, weight)`. `fonts.fit_text(font, text, max_w)` shortens text with "…" to fit a width.
- **Charts** — in-game Matplotlib charts use Inter with a 13 px floor for tick labels, titles and legends, enforced in `figure_to_surface`.
- **Contrast** — `colors.DIM` is brightened to `(129, 136, 180)` and `PURPLE` to `(169, 112, 192)` so hints and secondary text meet WCAG AA (4.5:1) on the dark background. New design tokens (`SURFACE`, `LINE`, `TEXT_3`, …) and helpers `contrast_ratio()` / `readable_on()` live in `engine/colors.py`. Text that overflowed, overlapped or lacked contrast after the font change was fixed in the menu, profile, pause overlay, syllabus, quiz, act intro, session summary and other shared screens, and in 17 games.
- **Fullscreen** — F11 now keeps the 1024×768 layout, scaled uniformly with black bars (letterbox), instead of stretching it. Mouse positions are mapped back to the canvas, so clicks, hovers and slider drags land where they appear.
- **Polish diacritics** — Polish text that students read (menus, how-to-play screens, in-game labels and feedback, scenario and concept texts, lessons) now uses ą, ć, ę, ł, ń, ó, ś, ź, ż instead of plain ASCII ("Jezyk" → "Język"). Game data that games compute on (corpora, stop-word lists, lexicons, tokenizer presets) is unchanged for now.
- **Real symbols** — ASCII stand-ins (`->`, `>=`, `*`, `>>`, `ESC`, `UP/DN`) are replaced with →, ≥, ★, ▶, Esc, ↑↓ where Inter supports them.
- **Key names** — hints, how-to-play screens and instructions in every game write keys the way they are labelled (Enter, Esc, Tab, Backspace, Spacja / Space) and show arrow keys as ← → ↑↓, instead of ALL-CAPS stand-ins such as `ENTER`, `SPACJA`, `UP/DN` or `LEWO / PRAWO`.
- **Main menu** — the course is shown as six modules with their progress. Modules open and close independently, like folders: click a module header, or use → to open and ← to close (→ on an open module steps into its lessons, ← on a lesson goes back to its module). "Expand all" and "Collapse all" sit above the list (also + and −), and the expanded modules are remembered in the profile. The list scrolls only when it does not fit and always keeps the selected item in view, so a student returning from a game sees the lesson they played. Enter on a module plays the whole module in order, and a selected module shows a module card with its description, lesson count and progress. The "Continue course" banner moved from the top bar into the lesson panel, the top bar shows streak, progress and language chips, and the Play / Theory buttons and the hint bar show their keys as keycaps. Lesson numbers are the same on every screen that shows one — menu, module runner, checkpoint quiz, concept map, Cognitive Dashboard, home prompts and the You Were the Dataset prerequisites (The Architect's Trial is 30, You Were the Dataset is 31); the concept map ring follows that order and keeps node labels from overlapping. The lesson list now lives in `data/lesson_catalogue.py`, and shared widgets (keycap, button, chip, progress bar) in `ui/widgets.py`.
- **Description screens** — the how-to-play screen shown before a game now says where the student is in the course ("Moduł 2 · Eksperymenty kognitywne · Lekcja 06"), lays the description out as paragraphs next to a "Sterowanie" / "Controls" card in which real keys are drawn as keycaps (mouse actions and other phrases stay text), and starts with a "Zaczynamy" / "Let's go" button; "Esc wróć do menu" is shown when Esc leads out of the game. Opened from the pause menu, the same screen ends with a "Wstecz" / "Back" button that returns to the pause menu. The lesson reader has a top bar with the lesson name, section tabs that show their slide counts and a Contents button; a progress bar; a 660 px reading column in larger type; tasks on their own cards; and Wstecz / Dalej (and Graj) buttons around dots for the slides of the section (a "4 / 14" counter for long sections). The table of contents is restyled, scrolls with the wheel and opens on the current slide. Spaced hyphens used as dashes in lesson texts are now em dashes (—); minus signs such as "Q3 - Q1" stay hyphens.
- **Game polish (batch 1)** — Feature Hunter, Word Weight Factory, Text Tokenizer Lab and Human vs Model use the shared look. Colours come from the design tokens, with a new `ERROR` red for wrong answers, noise and the hard level; Inter text follows the type scale; buttons, segmented step/phase tabs, keycap hints, callouts, tooltips and checkboxes are shared widgets. Polish labels replace leftover English ("Małe litery", "Łatwy") and dashes are em dashes. The Word Weight Factory matrices no longer overlap, Feature Hunter's reveal marks are visible again, Text Tokenizer Lab's phases fill the screen, and the Human vs Model detection answers read "Tekst 1" / "Tekst 2" like the texts they pick.
- **Game polish (batch 2)** — the module "Dane i podstawy" (concept map, Reaction Time Lab, Event Log Detective, Data Quality Lab, EDA Sandbox) and the screens between games (act intro, module runner, quiz, session summary, reflection, module complete) use the shared colours, type and controls; their Polish copy is fixed. The concept map is clipped between its bars and its module labels match the menu; Reaction Time Lab now shows its fixation cross, which used to be hidden behind the target (a change to what students see, so RTs from before and after may differ); Event Log Detective's fourth experiment (A/B Test) can be chosen; the Data Quality Lab legend gives the same value ranges as the data generator; EDA Sandbox's outlier bars are visible and its help fills the panel; buttons on the module runner and module complete screens click where they are drawn, and the runner's hint bar sits at the bottom of the 768 px canvas.
- **Game polish (batch 3)** — the module "Eksperymenty kognitywne" (Stroop Challenge, Flanker Arena, Go/No-Go Guard, N-Back Memory Grid, Visual Search Lab, Cognitive Dashboard) and the Reaction Time analysis use the shared colours, type and controls, with the stimuli themselves unchanged. Every level picker is drawn by one shared helper and has a "Graj" / "Play" button with its Enter keycap; a click on a tile only selects it (N-Back's list became a row of four tiles). Stroop is chosen once, in its level picker, instead of a second time inside the game. The analysis screens share one layout — the chart on a card, stat tiles with the key effect highlighted, Polish lesson terms (zgodne / niezgodne, trafienia, fałszywe alarmy, cecha / koniunkcja) — and show "—" instead of a made-up 0 when a condition has no trials. The Reaction Time and Stroop session lists have column headings and scroll to keep the selected session visible, so sessions past the tenth can be opened. Feedback is a drawn check or cross beside the reaction time. The Stroop fixation cross and the Cognitive Dashboard mini tasks' crosses are now clearly visible (a change to what students see). The Cognitive Dashboard's "Moje dane" tile is disabled when no sessions are saved, and its buttons click where they are drawn.
- **Game polish (batch 4)** — the module "Statystyka" (Distribution Playground, Correlation Trap, Hypothesis Arena, Prediction Slider) uses the shared colours, type and controls. All four share one phase bar: clickable A / B / C tabs next to the ← → keycaps and a "Q zakończ" / finish hint that can also be clicked; switching phases mid-drag no longer leaves a slider dragging. Every game ends on a summary panel with the session time and the phases visited. Right-click explanations are announced in each phase's footer ("PPM — wyjaśnienie") and use the new popup style. Statistics read as label / value rows with real minus signs, R² and Polish terms; charts use the app colours. Hypothesis Arena's scrolling charts gain a scrollbar and its error matrix marks correct decisions and errors; Distribution Playground shows the target and the student's distribution in one chart, so there is something to match; Correlation Trap's hint no longer covers the TAK / NIE buttons and a verdict says whether the student was right; Prediction Slider's vertical sliders now sit on their guide lines, with their values beside the thumb.
- **Game polish (batch 5)** — the module "Uczenie maszynowe" (Classifier Battle, Overfitting Monster, Anomaly Alert) uses the shared colours, type and controls. All three share one round bar: the round and scenario on the left, a dot per round and the running score. The games start straight in round 1 — the second, in-game intro is gone and what it said is now in "Jak grać". Enter triggers the main button on every screen, and right-click hints use the new popup style. The two classes are amber and cyan, so they are told apart also by colour-blind students, and no point on the edge of a plot is cut. Overfitting Monster draws its stars as shapes and gets a proper session table; Anomaly Alert draws every point, bar and cell in one colour and no longer previews hits during a round, so an anomaly is found by its value alone — hits, misses and false alarms are shown once the round is confirmed.
- **Game polish (batch 6)** — the module "Język i NLP" (Emotion Classifier, Semantic Space, Topic Detective, Human vs Model) uses the shared round look: the round bar with a dot per round and the running score, the task in a card on the left and the answers, verdict and buttons in a column on the right. The games start straight in round 1 — the in-game intros are gone and what they said is in "Jak grać", which lessons 23–26 now show from the lesson reader too. Enter triggers the main button on every screen, right-click hints use the new popup style, and right and wrong answers are marked with a check or a cross. Session results keep their charts, gain a round-by-round table with marks, and end with "Zakończ" / "Zagraj ponownie". Dashes and minus signs in the explanations and hints are typographic, and Polish copy is gender-neutral ("Twoja ocena", "Pokonane AI").
- **Game polish (batch 7)** — the module "Sieci, etyka i finał" (Social Network Simulator, Misinformation, Recommendation Bubble, Bias Blind Spot, You Were the Dataset, The Architect's Trial) uses the shared colours, type and controls. Social Network Simulator gets the lab look: the student's network and a generated one to compare side by side on two cards, the build and epidemic tools below them (the build tools are disabled while an epidemic runs), a title bar with a clickable "Q zakończ", and Polish names for the network types and parameters. The four act games share the round bar with one dot per act or round ("Akt 2 / 3 · Kurator", "Runda 1 / 3 · Fact-checker"), a result screen after each act and a session table, and end with "Zakończ" / "Zagraj ponownie"; the Architect's Trial shows no points in its bar, since its three criteria are scored separately. The in-game intros are gone — what they said is in "Jak grać", which lessons 28, 29, 30 and 32 now show from the lesson reader too. Choices are selected first and then confirmed with "Zatwierdź" (also Enter), and right and wrong are marked with a check or a cross. The Misinformation roles are no longer whole screens tinted red or blue, Recommendation Bubble's categories use the shared palette and always show their names, and You Were the Dataset's five stages follow one layout with a decimal comma and real minus signs in the profile. Dashes in the explanations are typographic and the Polish copy is gender-neutral ("Zarażone: 80% sieci", "Usunięto kod pocztowy", "to Ty tworzysz dane.", "Te konsekwencje mnie zaskoczyły.").
- **Downloads start with a double-click** — students struggled with the terminal. The macOS download is now `CognitiveDataArcade-macos.zip` with `CognitiveDataArcade.app` inside: unzip, double-click, and confirm once with Open Anyway in Privacy & Security, with no Terminal. The Windows `.exe` no longer opens a console window next to the game. The release notes now give the same steps as README, and `scripts/build.sh` builds the same per-OS packages as the Release workflow.
- **Setup guide for students** — `SETUP.md` / `SETUP.pl.md` now cover only the downloaded app: download, first launch on each system, where the data lives and how to open the hidden folder, updating, removing and troubleshooting. Running from source stays in README; building the app moved to CONTRIBUTING. Matplotlib's font cache now lives in `~/.cognitive_data_arcade/matplotlib`, so deleting that one folder removes everything the app wrote. The release notes link the guide.

### Removed

- **Space Grotesk** — the previous font files are no longer bundled.

### Fixed

- **Release binaries use their bundled files** — the downloadable binaries looked for `assets/` one folder too high and never bundled the daily-challenge questions, so they showed a system font instead of Inter, had no badge icons, and pressing D could crash. They now find fonts, badges and questions inside the binary. `CognitiveDataArcade --self-check` reports whether every bundled file loads, and the Release workflow runs it after each build on Windows, macOS and Linux. Pull requests that change packaging now build and check all three binaries; only `v*` tags publish a release. `scripts/build.sh` uses the same bundling flags. The Release workflow pins Nuitka (4.4.4), because 4.5 crashed while compiling numpy.
- **Go/No-Go and N-Back never counted as completed** — the session summary looked the two games up as "go_no_go" and "n_back", but they report "gono" and "nback", so lessons 9 and 10 never got their tick, Module 2 could not be completed, the Module 2 and "all lessons" badges could not be earned, and their summary showed no lesson name. Finishing either game now marks its lesson complete. Sessions played before this fix are not counted retroactively: playing the game once more marks it.
- **Misinformation fact-checker** — the fact-checker act started with one infected node and a goal of "at most 20 % infected", so it ended on its first frame and the student never played it. It now starts from the spreader's head start (40–55 % of the network reached, the same on every run), lasts until no node is infected or the minute runs out, and scores the share of the healthy nodes that stay healthy, with a bonus at 50 %; a node cured by a click does not count as protected.
- **Nested replays in module 6** — "Zagraj ponownie" built a new game inside the old one: a second Misinformation session earned 0 AP, and You Were the Dataset's replay trapped the session summary. Every module-6 game now starts the next session in the same scene, and it records and awards points like the first.
- **Finishing a session in module 6** — the session results had "Menu" next to "Zagraj ponownie"; they now have "Zakończ" (also Enter), which opens the summary with points and badges outside the game, so Esc on it no longer opens the game's pause menu.
- **English labels on Polish screens** — "Random", "Scale-free", "p_infect", "data present", the Bias Blind Spot feature keys (`zip_code`, `debt_ratio`) and applicant values ("stable", "good"), and the Architect's Trial's "Fairness / Compliance" are now Polish.
- **Architect's Trial misclicks** — a click on a decision card committed it at once, so a misclick cost the act; a click now only selects the card, and "Zatwierdź" (or Enter) confirms it. The consequences and the verdict no longer skip on any key or click.
- **Finishing a session in the module-5 games** — Emotion Classifier, Semantic Space and Topic Detective ended a session only on Esc, which the pause menu took first, and Human vs Model only on a click on "Menu"; the summary with points and badges could not be reached. All four now have "Zakończ" (also Enter), and the summary runs outside the game, so Esc on it no longer opens the game's pause menu.
- **Emotion Classifier verdict** — the student's verdict was computed from the dictionary weights of the words they tagged, so a student who read a negation correctly lost points and the lexicon could not be beaten. The student now tags the words as the dictionary sees them and then rates the whole sentence (Pozytywny / Negatywny / Neutralny, also keys 1–3); the beat bonus goes to a right verdict where the lexicon is wrong.
- **Semantic Space labels** — word labels and cluster names overlapped each other and the points where the sport and science clusters meet; every label now has a free spot next to its point.
- **Missing feedback** — Topic Detective moved on after "Nazwij temat" and "Intruz" without saying whether the answer was right, and Semantic Space flashed "Dobrze!" / "Niestety." for 1.5 s on an empty screen. Both now show the result where the question was, with the right answer marked and the explanation, and wait for "Dalej".
- **Human vs Model** — the human text was always "Tekst 1", so one button always won; each detection round now puts it first or second from a per-session draw, with the same scoring. The round counter restarted with each task ("Runda 1 / 3" three times); it now counts the session's nine rounds.
- **Finishing a session in the module-4 games** — Classifier Battle, Overfitting Monster and Anomaly Alert had no visible way to end a session (only "Zagraj ponownie", or an Esc the pause menu took first); their session results now have "Zakończ", which opens the summary with points and badges.
- **Overfitting Monster result upside down** — the round result drew the plot with y flipped, so the points jumped to the other half of the chart; they now stay exactly where the student saw them.
- **Anomaly Alert clock** — the round clock was drawn under the side panel and could not be seen; it now shows the elapsed time and when the time bonus ends (0:45).
- **"Jak grać" from the lesson reader** — lessons 17–19 started without the "Jak grać" screen when opened from a lesson; they now show it, unless intros are turned off.
- **Skip-intro option in level pickers** — N-Back, Visual Search and Event Log Detective opened "Jak grać" even when the student had turned intros off in Options; they now start the game straight away, as Stroop, Flanker and Go/No-Go do.
- **Leaving an analysis screen** — closing an analysis opened from a session list or a session summary returned to a screen that reopened the analysis at once, so the two swapped every frame and only closing the window helped. The list or summary now stays open.
- **Stroop by mouse** — the instructions and the break screen also continue on a click, so a student can play Stroop with the mouse alone.
- **Timeouts** — a Flanker trial with no answer and a missed Go/No-Go trial show "Za wolno" instead of the time limit as an RT or a bare cross.

---

## [v1.0.0b1] — 2026-08-21

Beta stabilisation — static typing, hardened packaging, smoke test suite, documentation sync.

### Changed

- **Data storage path** — generated CSV files now written to `~/.cognitive_data_arcade/data/generated/` (previously `data/generated/` inside the repo). Applies to all platforms; Windows uses `%USERPROFILE%\.cognitive_data_arcade`. Code that references `Path("data/generated/...")` must be updated to `Path.home() / ".cognitive_data_arcade" / "data" / "generated" / ...`.
- **Asset resolution** — `default_app_paths().asset_dir` now delegates to `assets_dir()` which correctly handles both dev-mode and frozen (Nuitka) builds. Previously broken in packaged builds.

### Added

- **Targeted static typing** — mypy 2.3.1 checks analytics, engine core, profile, and provenance modules. CI fails on type errors in these modules.
- **Nuitka build script** — `scripts/build.sh` produces a standalone `dist/CognitiveDataArcade` executable; assets must be distributed alongside it.
- **Beta smoke suite** — `tests/test_smoke.py`: 5 cross-component journey tests (`@pytest.mark.smoke`) covering the full data pipeline from game completion to CSV persistence and dashboard visibility.

### Fixed

- **`PausableGame.is_paused()`** — added public accessor; previously internal state was read via `_paused` in tests.
- **`CognitiveDashboardScene.show_synthetic_button()`** — renamed from `_show_synthetic_button` (private) to public API.
- **`level_title()`** — added missing return statement for the unreachable final case (mypy violation).
- **Stale data paths in lesson content** — all lesson Markdown files and in-app lesson text now reference `~/.cognitive_data_arcade/data/generated/` (previously showed the old repo-relative `data/generated/`). Regression tests (`tests/test_lesson_content.py`) enforce this going forward.

### Known Limitations

The following are accepted beta limitations. They are not blockers for classroom use and will be addressed in v1.0.0 or later.

- **Dashboard shows 6 game types only.** The Cognitive Dashboard reads session CSVs for Reaction Time, Stroop, Flanker, Go/No-Go, N-Back, and Visual Search. The remaining 25 games record gameplay events to CSV but those files are not yet visualised in the dashboard.
- **Synthetic placeholder on first visit.** The dashboard displays example data from `data/synthetic/` until at least one supported game session has been played. A notice is shown to the student.
- **Standalone build is manual.** `scripts/build.sh` produces a portable binary via Nuitka; a C compiler is required. No prebuilt binaries are distributed with this release. The `uv run cognitive-data-arcade` workflow remains the supported path for students.
- **Data is single-device and local.** All CSV files are written to `~/.cognitive_data_arcade/data/generated/` on the host machine. There is no cloud sync or cross-device sharing.
- **Shell examples use Unix path syntax.** All lesson tasks and student guide examples show `~/.cognitive_data_arcade/...`. Windows students must substitute `%USERPROFILE%\.cognitive_data_arcade` when using Command Prompt or PowerShell.

---

## [v1.0.0a] — 2026-06-29

Student-Ready Alpha — onboarding flow, profile data stats, home-prompt system, and pre-release hardening.

### Added

- **OnboardingScene** — first-launch screen (triggered when `onboarding_done == False`) collects alias and preferred language (PL/EN); TAB toggles language, ENTER or button submits, ESC-safe; profile saved and `onboarding_done` set before routing to TitleScene
- **"Moje dane / My Data" stats card** — new section in `ProfileScene` showing sessions recorded, data points logged, active days (counted from CSV files in `data/generated/`), and quiz accuracy percentage; backed by `ui/data_stats.py` (`compute_data_stats`, `compute_quiz_accuracy`) using stdlib `csv` only
- **LogoutConfirmScene** — reached via "Wyloguj / Log out" link in ProfileScene; ENTER deletes profile JSON + generated data and routes to OnboardingScene; ESC returns to a fresh ProfileScene (avoids stale scene routing)
- **HOME_PROMPTS** — `data/home_prompts.py` contains bilingual (PL/EN) per-module study prompts (6 modules) grounded in real game names (RT Lab, N-Back, Distribution Playground, etc.)
- **"Co zrobić przed kolejnymi zajęciami?" button** — orange border button at the bottom of `ModuleCompleteScene`; opens a full-screen overlay with the module-specific HOME_PROMPT; ESC closes overlay first, then menu

### Fixed

- **`ModuleCompleteScene` unreachable** — `_refresh_and_check_complete()` was defined but never called; now called in `ModuleRunnerScene.__init__` (when no pending quiz) and in `update()` after a quiz-less lesson completes
- **Corrupted `profile.json` crash** — `ProfileManager.load()` now wraps `json.loads()` in `try/except (json.JSONDecodeError, OSError)` and recovers with a fresh profile instead of raising
- **Version string** — `pyproject.toml` corrected from `0.0.1` to `1.0.0a0`; description updated to "31 data science games"
- **ProfileScene lesson dots** — grid was capped at 30 dots; corrected to show all 31 lessons using explicit list `[1,2,3,4] + list(range(6,33))`
- **OnboardingScene game count** — tagline showed `32 gier`; corrected to `31`
- **Level title emoji rendering** — `🌱 📊 🧠 ⚡` in level strings rendered as tofu boxes in Space Grotesk TTF; emoji removed from all EN and PL `level_*` strings in `i18n.py`; `ProfileScene` avatar now shows two-letter initials (e.g. `SD` for "Siewca Danych")
- **Polish diacritics in OnboardingScene** — `"Jezyk"` → `"Język"`, `"zmien jezyk"` → `"zmień język"`, `"wysylamy"` → `"wysyłamy"`

---

## [v0.10.0] — 2026-06-28

Learning Content — post-session reflection screens for all 32 lessons and an expanded daily challenge bank.

### Added

- **Reflection scenes** — `ReflectionScene` displays 3 concept cards (label + short text) and a reflection question after completing any content lesson; triggered automatically by `SessionSummaryScene._maybe_reflection()` for all 23 task names across modules 1–6; L03 Event Log Detective exits directly to reflection on ESC
- **REFLECTION dicts** — bilingual (`pl`/`en`) content added to 19 lesson files: `lesson_01`, `lesson_03`, `lesson_04`, `lesson_06`, `lesson_13`–`lesson_32`; each dict has a title, three cards (indigo/orange/green), and a reflection question grounded in lesson content
- **Daily challenge bank** — expanded from 20 to 62 questions across 6 modules: Data Basics (dc021–dc027), Cognitive Experiments (dc028–dc034), Statistics (dc035–dc041), Machine Learning (dc042–dc048), NLP (dc049–dc055), Networks & Ethics (dc056–dc062)
- **`tests/test_reflection_scene.py`** — 6 unit tests for `ReflectionScene` (construct, draw PL/EN, ESC/mouse events, next_scene routing)
- **`tests/test_reflection_content.py`** — parametrized structural test verifying all 19 `REFLECTION` dicts have the correct shape
- **`tests/test_session_summary.py`** — routing tests confirming `SessionSummaryScene` returns `ReflectionScene` for lesson task names and `LessonMenuScene` for arcade-only task names

---

## [v0.9.0] — 2026-06-26

Distribution & Instructor Tools — standalone binaries and aggregate progress reporting.

### Added

- **Standalone executables** — Nuitka `--onefile` builds for Windows, macOS, and Linux; no Python installation required on student machines
- **GitHub Actions release workflow** — triggered on `v*` tags; matrix build across all three platforms; artifacts attached automatically to GitHub Release
- **`engine/assets.py`** — `assets_dir()` helper resolves `assets/` directory in both dev mode and Nuitka frozen mode; replaces all `Path("assets")` hardcodes in `fonts.py`, `audio.py`, `badges.py`
- **`engine/lesson_registry.py`** — `lesson_available(n)` backed by a frozenset; replaces unreliable `importlib.util.find_spec()` in Nuitka onefile builds
- **`__main__.py`** — explicit entry point required by Nuitka (`from cognitive_data_arcade import main; main()`)
- **Rich profile export** — `ProfileManager.export_progress()` now writes a flat, instructor-friendly JSON with `app_version`, `completed_count`, `sp_points`, `quiz_accuracy_pct`, and per-module `module_completion` dictionary; same `X` key and filename as before
- **`tools/aggregate_progress.py`** — standalone instructor script (stdlib + optional `openpyxl`); reads all `*.json` exports from a directory and produces a CSV or Excel summary with one row per student; malformed files skipped with a warning

---

## [v0.8.0] — 2026-06-26

Streak + Daily Challenge — daily habit loop and standalone quiz mode.

### Added

- **Streak tracking** — `Profile` gains `streak_days` and `last_active_date`; `ProfileManager.touch_streak()` increments on consecutive days, resets on gap; called at game start (`ModuleRunnerScene`) and after Daily Challenge
- **Streak badges** — `streak_3` (3 dni z rzędu), `streak_7` (Tygodniowy), `streak_30` (Miesięczny); awarded automatically when threshold is first crossed; visible in ProfileScene badge gallery
- **Daily Challenge** — 20-question TOML bank (`data/daily_challenges.toml`); deterministic daily selection (`pick_daily` seeds on `date.toordinal()`); same 5 questions for all students on a given day
- **DailyChallengeScene** — 4-state flow: TITLE → QUESTION → RESULT → SUMMARY; A/B/C/D keys or mouse click; explanation shown after each answer; wrapped in `PausableGame` (ESC opens pause menu)
- **`D` key in menu** — opens Daily Challenge; streak chip `* Nd` shown in topbar when streak > 0
- **Streak row in ProfileScene** — displayed between SP total and lesson dots
- **RESULT polish** — verdict prefixed with `✓` (correct) or `✗` (wrong); question text word-wraps on long strings
- **SUMMARY badge reveal** — if a streak milestone was crossed, SUMMARY shows "Nowa odznaka! / New badge!" with the badge name
- **Tests** — `tests/test_streak.py` and `tests/test_challenge_loader.py`

---

## [v0.7.0] — 2026-06-25

Semester Platform — act narrative layer, checkpoint quizzes, syllabus overview, and full diacritics audit.

### Added

- **Act intro screens** (`ActIntroScene`) — narrative text shown once per act before the first game; skipped on repeat visits; `seen_act_intros: list[int]` in Profile
- **Checkpoint quizzes** (`QuizScene`) — 3-option quiz after each lesson (31 questions in `data/quiz_data.py`); result stored once in `quiz_results: dict[str, bool]`; wired via `pending_quiz_lesson` in `ModuleRunnerScene`
- **Act bridge texts** — motivational paragraph in `ModuleCompleteScene` connecting acts narratively (`data/act_content.py`)
- **SyllabusScene** — 2×3 grid of all 6 acts with completion status; `S` key from menu and profile screen; Polish titles, descriptions, and act-click navigation to the corresponding module
- **Progress export** — `X` key in ProfileScene exports full profile JSON to `~/cda_progress_<alias>.json`; footer layout and success toast polished

### Fixed

- **Polish diacritics** — comprehensive audit: `i18n.py`, `act_content.py`, `quiz_data.py` (P1); 26 lesson files (P2); 27 game files (P3); residual cleanup (P4) — ą/ę/ś/ź/ż/ó/ń/ł/ć now consistent throughout
- `SyllabusScene` back-scene creates a fresh `LessonMenuScene` to avoid stale state
- Pygame mixer segfault in CI caused by stale `Sound` objects on re-import

---

## [v0.6.0] — 2026-06-24

Game Quality Audit — UX review of all 31 games: feedback, session results, and HowToPlay wiring.

### Added

- **SessionResult wiring** — `SessionResult` → `BadgeEngine` → `SessionSummaryScene` wired for all 26 games that were missing it; sandbox games get Q-key exit with exploration-depth score; phase-delegation and phase-carousel games get correct routing
- **Per-decision feedback and session summary overlays** — L10 N-Back: 600 ms OK/X overlay after each trial; L24 Semantic Space: 1.5 s feedback screen between missions; L01/L06/L13/L21/L22/L27: Q-key summary overlay with stats then auto-exit; L18/L19: verdict line on PhaseRoundResultScene; L29: diversity verdict; L31: synthesis sentence based on cognitive profile
- **HowToPlay wiring** — `make_how_to_play()` wired for 10 games that were missing the intro screen
- **Reset progress dialog** — ProfileScene shows a confirmation dialog before wiping completed lessons and arcade points

### Fixed

- **L04 Data Quality Lab** — critical bug that blocked game completion; `SessionResult` and `HowToPlayScene` now wired correctly

---

## [v0.5.0] — 2026-06-23

Data & Gamification — Cognitive Dashboard wired to real data, module completion badges, sequential learning mode.

### Added

- **Cognitive Dashboard wiring** — L12 (`CognitiveDashboardModeScene`) reads real CSV files logged by RT Lab, Stroop, Flanker, GoNoGo, N-Back; cross-task profile with per-game mean RT, accuracy, and what-if sliders now show actual student data instead of placeholders
- **Module completion badges** — 6 PNG badge icons (one per module) + 2 special badges (first lesson, all 31 done); `ModuleBadge` dataclass and `_MODULE_BADGES` registry in `engine/badges.py`; `earned_badges()` and `module_complete()` helpers; badge icon shown in sidebar header when module is done
- **Session achievement badges with PNG icons** — existing 5 `Badge` types (quick reflex, sharpshooter, high accuracy, clean data, first game) now display MIT-licensed Tabler Icons PNG in `ProfileScene` instead of emoji
- **Profile gallery** — `ProfileScene` shows two rows: session achievement cards and an 8-slot module badge strip; earned badges bright, unearned dimmed with `BLEND_RGBA_MULT`
- **Sequential learning mode** — clicking a module header opens `ModuleRunnerScene`: horizontal stepper (circles + connecting lines), lesson card with equal **Teoria** / **Zagraj** buttons, step auto-advances after completing a lesson, soft recommendation (no hard locks)
- **ModuleCompleteScene** — badge glow reveal, lesson count stats, next-module routing (`Moduł N+1 →`) or back to menu for the last module; calls `clear_current_module()` on init
- **`current_module_idx`** field on `Profile` — persists which module the student is running through; `set_current_module()` / `clear_current_module()` on `ProfileManager`
- **Topbar continuation hint** — when `current_module_idx` is set, `LessonMenuScene` topbar shows `"Kontynuuj: <ModuleName>"` in indigo
- **Module header affordance** — headers have subtle background, brighter label, stronger hover, and an indigo `> Start` pill button to signal interactivity
- **Mouse click in runner** — stepper circles and mini-bar cells are clickable (in addition to arrow keys)
- **`game_launcher.py`** — `game_factory_for()` and `game_factory_for_with_back()` extracted from `LessonMenuScene` to a standalone module; runner reuses it without circular imports

---

## [v0.4.0] — 2026-06-23

Progress & Settings — progress tracking, OptionsScene wiring, ELD Scenario 4.

### Added

- **Progress tracking** — `complete_lesson()` called on game launch; `_completed` cache in `LessonMenuScene`; green dot in sidebar (5px), type-colored dot when not done (4px); `X / 31` counter in topbar (green when at least one done)
- **Skip-intro wiring** — `make_how_to_play()` helper reads `profile.seen_intro`; Options → Tutorial OFF skips `HowToPlayScene` in all 6 wired games (BigDataMap, RT Lab, EDA, Stroop, Flanker, GoNoGo)
- **ELD Scenario 4** — A/B Test: Online Experiment; 6 decisions covering sample size calculation, test duration (weekly seasonality), primary metric, traffic split, multiple comparisons, and pre-registration

### Already present (confirmed in v0.4.0 review)

- **PL/EN language toggle** — K_l in menu, persists to profile, restores on startup
- **OptionsScene** — music + SFX volume sliders and toggles, fullscreen toggle, Tutorial toggle (now wired)

---

## [v0.3.0] — 2026-06-23

Content & Discovery — diacritics fix and interactive concept network.

### Added

- **Concept network** (`L01 Big Data Map`) — redesigned as an interactive graph linking all 31 lessons across 6 modules; ~77 cross-module edges with PL/EN rationale per connection; sequential display numbers 1-31; connected-node highlighting; zoom (scroll wheel) + reset (R)
- **ConceptDetailScene** — full-screen detail panel opened on double-click or ENTER; shows description, up to 5 logical connections with reasons; BACKSPACE returns to network, ESC shows pause menu
- **DISPLAY_NUM** mapping — circles show sequential 1-31 (lesson file numbers skip 5, end at 32)
- **EDGE_REASONS** dict — ~77 canonical edges with PL+EN explanation driving both graph rendering and the detail panel

### Fixed

- **Polish diacritics** — lessons 29-32 (Recommendation Bubble, Bias Blind Spot, You Were the Dataset, Architect's Trial) rewritten with correct ą/ę/ś/ź/ż/ó/ń/ł/ć in Polish content
- Concept network node labels no longer overlap circles (two-pass drawing)
- Zoom centres on canvas centre for predictable behaviour; R key resets zoom
- BACKSPACE from detail panel goes to network directly (not HowToPlay screen)

---

## [v0.2.0] — 2026-06-21

UX consistency pass across the entire app.

### Added

- New lesson menu: sidebar + panel layout, indigo palette (`#6366f1` / `#0d0f1a`)
- Centralized color palette in `engine/colors.py` (130 files migrated)
- Space Grotesk Regular + Medium as the primary typeface (replaces Inter and SysFont)
- Keyboard and mouse hints added to all interactive game phases
- Lesson reader: mouse click on Teoria / Notatki / Zadania tabs
- Lesson reader: TOC dropdown overlay (T key or hamburger button) with section navigation and hover highlight
- Expanded lesson content for all 31 games — 2-4 new theory slides per lesson with named researchers, dates, and quantitative facts
- README status table, STUDENT_GUIDE, GitHub PR template and issue templates, CI badge
- Polish diacritics audit and em-dash → hyphen pass across all lesson text

### Fixed

- Standardized game resolution to 1024×768 across all 64 game files
- Correct lesson count label and row order for lessons 30-31
- TOC dropdown: pixel-based text truncation with "…" (replaces 48-char limit)

---

## [v0.1.0] — 2026-06-21

First complete release: 31 playable games, full CI, analysis scenes.

### Games (by module)

**Module 1 — Data & Cognition Basics**
- L01 Big Data Map — interactive concept overview
- L02 Reaction Time Lab — chronometric measurement, CSV logging
- L03 Event Log Detective — data parsing puzzle
- L04 Data Quality Lab — missing values, outliers, cleaning
- L06 EDA Sandbox — interactive RT experiment designer with live charts

**Module 2 — Cognitive Science**
- L07 Stroop Challenge — interference effect arcade game
- L08 Flanker Task — executive attention, congruent/incongruent trials
- L09 Go/No-Go — inhibitory control, false-alarm tracking
- L10 N-Back — working memory load levels
- L11 Visual Search Lab — feature vs conjunction search
- L12 Cognitive Dashboard — cross-task profile with what-if sliders

**Module 3 — Statistics**
- L13 Distribution Playground — shape, parameters, CLT
- L14 Correlation Trap — causation fallacies, Pearson r
- L15 Hypothesis Arena — p-values, effect size, statistical power
- L16 Prediction Slider — linear regression, Cook's distance

**Module 4 — Machine Learning**
- L17 Feature Hunter — drag-and-drop feature selection game
- L18 Classifier Battle — perceptron, SVM, decision tree comparison
- L19 Overfitting Monster — bias-variance tradeoff sandbox
- L20 Anomaly Alert — Isolation Forest, Mahalanobis distance

**Module 5 — Natural Language Processing**
- L21 Text Tokenizer Lab — Zipf's law, BPE, corpus statistics
- L22 Word Weight Factory — BoW / TF-IDF pipeline sandbox
- L23 Emotion Classifier — sentiment analysis with VADER
- L24 Semantic Space Explorer — word embeddings, cosine similarity
- L25 Topic Detective — LDA topic modeling missions
- L26 Human vs Model Challenge — negation, sarcasm, Winograd schemas

**Module 6 — Networks & Ethics**
- L27 Social Network Simulator — SIR epidemic on random/scale-free graphs
- L28 Misinformation Spread — spreader vs fact-checker asymmetry
- L29 Recommendation Bubble — filter bubble mechanics, diversity scoring
- L30 Bias Blind Spot — proxy features, fairness impossibility theorem
- L31 You Were the Dataset — behavioural data, Hawthorne effect, GDPR
- L32 The Architect's Trial — AI ethics decision game (Goodhart's law, EU AI Act)

### Infrastructure

- `uv` + `pyproject.toml` project setup
- GitHub Actions CI (lint + 1200 tests on push/PR)
- `engine/` shared subsystems: fonts, colors, audio, scrollbar, i18n, PausableGame
- `SessionSummaryScene` for arcade games, phase-result screens for lab games
- CSV logging for RT, Stroop, Flanker, Go/No-Go, N-Back

---

## Roadmap

| Version | Theme | Key deliverables |
|---------|-------|-----------------|
| **v0.3.0** ✅ | Content & Discovery | Diacritics fix (L29-32) · Concept network map |
| **v0.4.0** ✅ | Progress & Settings | Progress tracking · Skip-intro wiring · ELD Scenario 4 |
| **v0.5.0** ✅ | Data & Gamification | Cognitive Dashboard wiring (real CSV) · Badges · Sequential learning mode |
| **v0.6.0** ✅ | Game quality | SessionResult + HowToPlay wiring for all 31 games · Per-decision feedback overlays · Reset progress |
| **v0.7.0** ✅ | Semester Platform | Act intros · Checkpoint quizzes · SyllabusScene · Progress export · Diacritics audit |
| **v0.8.0** ✅ | Streak + Daily | Streak tracking · Daily Challenge scene · 20-question bank · Streak badges |
| **v0.9.0** ✅ | Distribution & Instructor | Standalone exe (Win/Mac/Linux) · GitHub Releases · Rich profile export · Instructor aggregator script |
| **v0.10.0** ✅ | Content completion | Lesson content for all 31 lessons · 60+ daily challenge questions · Analysis scenes (ML/NLP) · Quiz audit |
| **v1.0.0a** ✅ | Student-Ready Alpha | Onboarding flow · Profile data stats · Home prompts · Pre-release hardening |
| **v1.0.0** | Release | October 2026 · student assessment target |
