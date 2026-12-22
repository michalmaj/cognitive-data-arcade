from __future__ import annotations

# ── Design tokens (visual refresh) ──────────────────────────────────────────
# Text tokens meet WCAG AA (>= 4.5:1) on BG, CANVAS and SURFACE.
CANVAS = (13, 15, 26)  # #0d0f1a  screen background of redesigned screens
SURFACE = (22, 24, 40)  # #161828  cards, chips, secondary buttons
SURFACE_2 = (30, 32, 56)  # #1e2038  tracks, number circles
LINE = (35, 38, 63)  # #23263f  separators, borders, decorative lines
ACCENT = (99, 102, 241)  # #6366f1  primary buttons, selection bar
ACCENT_LIGHT = (129, 140, 248)  # #818cf8  links, progress, active keycap text
ACCENT_BG = (22, 26, 61)  # #161a3d  selected row, banners, task card
ACCENT_BORDER = (59, 63, 143)  # #3b3f8f  banner / task card border
KEYCAP_BORDER = (58, 62, 99)  # #3a3e63  keycaps, dashed slots
TEXT = (240, 241, 255)  # #f0f1ff  primary text
TEXT_2 = (163, 169, 209)  # #a3a9d1  body and secondary text (~8.3:1)
TEXT_3 = (129, 136, 180)  # #8188b4  captions, numbers, hints (~5.6:1)
READING = (217, 220, 245)  # #d9dcf5  lesson-reader body text
DONE = (74, 222, 128)  # #4ade80  completed
LAB = (34, 211, 238)  # #22d3ee  lesson type: lab
PUZZLE = (251, 191, 36)  # #fbbf24  lesson type: puzzle

# ── Legacy palette used by existing scenes ──────────────────────────────────
BG = (10, 10, 20)
WHITE = (240, 240, 240)
DIM = TEXT_3  # was (100, 100, 150), ~3.5:1 — below AA for body text
ORANGE = (243, 156, 18)
GREEN = (39, 174, 96)
RED = (231, 76, 60)
BLUE = (52, 152, 219)
YELLOW = (241, 196, 15)
CYAN = (26, 188, 156)
PURPLE = (169, 112, 192)  # was (155, 89, 182), 3.9-4.2:1 as text on dark panels
