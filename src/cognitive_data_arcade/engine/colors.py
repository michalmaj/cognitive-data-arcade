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
ERROR = (248, 113, 113)  # #f87171  wrong, noise, hard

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


# ── Contrast helpers ────────────────────────────────────────────────────────

RGB = tuple[int, int, int]


def _channel(v: int) -> float:
    c = v / 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def _luminance(c: RGB) -> float:
    r, g, b = (_channel(v) for v in c[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(a: RGB, b: RGB) -> float:
    """WCAG 2.x contrast ratio between two RGB colours (1.0 – 21.0)."""
    la, lb = _luminance(a), _luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def mix(a: RGB, b: RGB, t: float) -> RGB:
    """Blend *a* toward *b*: 0 gives *a*, 1 gives *b*."""
    return (
        round(a[0] + (b[0] - a[0]) * t),
        round(a[1] + (b[1] - a[1]) * t),
        round(a[2] + (b[2] - a[2]) * t),
    )


def readable_on(fg: RGB, bg: RGB, minimum: float = 4.5) -> RGB:
    """Return *fg*, or the closest shade of it that reaches *minimum* contrast on *bg*.

    The shade is *fg* mixed toward white or toward black, whichever needs the
    smaller step. If neither direction reaches *minimum*, the end with the
    higher contrast (white or black) is returned.
    """
    if contrast_ratio(fg, bg) >= minimum:
        return fg
    best: tuple[int, RGB] | None = None
    for end in ((255, 255, 255), (0, 0, 0)):
        for step in range(1, 101):
            shade = mix(fg, end, step / 100)
            if contrast_ratio(shade, bg) >= minimum:
                if best is None or step < best[0]:
                    best = (step, shade)
                break
    if best is not None:
        return best[1]
    white, black = (255, 255, 255), (0, 0, 0)
    return white if contrast_ratio(white, bg) >= contrast_ratio(black, bg) else black
