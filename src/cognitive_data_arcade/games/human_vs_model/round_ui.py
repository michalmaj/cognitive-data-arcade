"""Drawing shared by the three round phases (classify, detect, complete).

Each round screen is split in half: the player ("Ty") on the left and the
model ("AI") on the right, under a top bar with the level, round and score.
"""

from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.ui.widgets import KEYCAP_H, draw_eyebrow, draw_key_hint, wrap_text

RGB = tuple[int, int, int]

W, H = 1024, 768
TOP_H = 44
MID = 512
EDGE = 16
TASK_LABEL_Y = TOP_H + 40
TEXT_Y = TOP_H + 64

_BAR_PX = 14
_TEXT_PX = 16
_TEXT_STEP = 4
_OPTION_PX = 15
_HINT_PX = 13
_GAIN_PX = 20
_AI_PX = 16
_VERDICT_PX = 14
_BEAT_PX = 15
_EXPLAIN_PX = 14
_WAIT_MARK_PX = 24
_WAIT_PX = 14
_RADIUS = 6


def draw_top_bar(
    surface: pygame.Surface, level: tuple[str, RGB], round_idx: int, rounds: int, score: int
) -> None:
    """SURFACE bar: the level in its colour, "Runda n / N" centred, the score on the right."""
    pygame.draw.rect(surface, colors.SURFACE, (0, 0, W, TOP_H))
    pygame.draw.line(surface, colors.LINE, (0, TOP_H - 1), (W, TOP_H - 1))
    name, colour = level
    level_lbl = get_font_px(_BAR_PX, "medium").render(name, True, colour)
    surface.blit(level_lbl, (EDGE, (TOP_H - level_lbl.get_height()) // 2))
    rnd = get_font_px(_BAR_PX).render(f"Runda {round_idx + 1} / {rounds}", True, colors.TEXT_2)
    surface.blit(rnd, (W // 2 - rnd.get_width() // 2, (TOP_H - rnd.get_height()) // 2))
    score_lbl = get_font_px(_BAR_PX, "medium").render(f"{score} pkt", True, colors.TEXT)
    surface.blit(
        score_lbl, (W - score_lbl.get_width() - EDGE, (TOP_H - score_lbl.get_height()) // 2)
    )


def draw_halves(surface: pygame.Surface, task_label: str) -> None:
    """CANVAS halves split by a LINE, the "Ty" / "AI" eyebrows and the task label."""
    pygame.draw.line(surface, colors.LINE, (MID, TOP_H), (MID, H))
    for x0, x1, label in ((0, MID, "Ty"), (MID, W, "AI")):
        draw_eyebrow(surface, (x0 + EDGE, TOP_H + 10), label)
        pygame.draw.line(surface, colors.LINE, (x0, TOP_H + 30), (x1, TOP_H + 30))
    draw_eyebrow(surface, (EDGE, TASK_LABEL_Y), task_label)


def draw_text_block(
    surface: pygame.Surface,
    text: str,
    pos: tuple[int, int],
    max_w: int,
    px: int = _TEXT_PX,
    colour: RGB = colors.TEXT,
) -> int:
    """Wrap *text* to *max_w* and draw it from *pos*; returns the y after the last line."""
    font = get_font_px(px)
    x, y = pos
    for line in wrap_text(text, font, max_w):
        surface.blit(font.render(line, True, colour), (x, y))
        y += font.get_height() + _TEXT_STEP
    return y


def draw_option(
    surface: pygame.Surface,
    rect: pygame.Rect,
    label: str,
    state: str,
    selected: bool,
    correct: bool,
) -> None:
    """An answer button in the "task", "ai_thinking" or "reveal" state."""
    bg, border, width, fg = colors.SURFACE, colors.LINE, 1, colors.TEXT
    if state == "ai_thinking":
        if selected:
            bg, border = colors.ACCENT_BG, colors.ACCENT_LIGHT
        else:
            fg = colors.TEXT_3
    elif state == "reveal":
        if selected:
            border, width = (colors.DONE if correct else colors.ERROR), 2
        else:
            fg = colors.TEXT_3
    pygame.draw.rect(surface, bg, rect, border_radius=_RADIUS)
    pygame.draw.rect(surface, border, rect, width, border_radius=_RADIUS)
    lbl = get_font_px(_OPTION_PX).render(label, True, fg)
    surface.blit(lbl, (rect.centerx - lbl.get_width() // 2, rect.centery - lbl.get_height() // 2))


def draw_player_footer(surface: pygame.Surface, state: str, round_score: int, gain_y: int) -> None:
    """The click hint while answering; the points won and the Space hint on reveal."""
    if state == "task":
        hint = get_font_px(_HINT_PX).render("Kliknij odpowiedź", True, colors.TEXT_3)
        surface.blit(hint, (EDGE, H - EDGE - hint.get_height()))
    elif state == "reveal":
        if round_score > 0:
            gain = get_font_px(_GAIN_PX, "semibold").render(
                f"+{round_score} pkt", True, colors.DONE
            )
            surface.blit(gain, (EDGE, gain_y))
        draw_key_hint(surface, (EDGE, H - EDGE - KEYCAP_H), ["Spacja"], "następna runda")


def _centred(surface: pygame.Surface, rendered: pygame.Surface, y: int) -> None:
    surface.blit(rendered, (MID + MID // 2 - rendered.get_width() // 2, y))


def draw_ai_waiting(surface: pygame.Surface) -> None:
    _centred(surface, get_font_px(_WAIT_MARK_PX).render("?", True, colors.TEXT_3), H // 2 - 30)
    _centred(surface, get_font_px(_WAIT_PX).render("AI czeka…", True, colors.TEXT_3), H // 2 + 10)


def draw_ai_thinking(surface: pygame.Surface, dots: str) -> None:
    font = get_font_px(_AI_PX)
    # Anchor on the widest label so the text does not shift as the dots grow.
    x = MID + MID // 2 - font.size("AI analizuje...")[0] // 2
    surface.blit(font.render(f"AI analizuje{dots}", True, colors.ACCENT_LIGHT), (x, H // 2 - 16))


def draw_ai_reveal(
    surface: pygame.Surface,
    answer: str,
    ai_correct: bool,
    verdict: str,
    beat_bonus: int | None,
    explanation: str,
) -> None:
    """The model's answer and verdict, the beat-the-AI line and the explanation."""
    colour = colors.DONE if ai_correct else colors.ERROR
    _centred(
        surface, get_font_px(_AI_PX, "medium").render(f"AI: {answer}", True, colour), TOP_H + 60
    )
    _centred(surface, get_font_px(_VERDICT_PX).render(f"({verdict})", True, colour), TOP_H + 86)
    if beat_bonus is not None:
        beat = get_font_px(_BEAT_PX, "medium").render(
            f"Pokonano AI! +{beat_bonus} pkt bonusu", True, colors.ACCENT_LIGHT
        )
        _centred(surface, beat, TOP_H + 116)
    draw_text_block(
        surface, explanation, (MID + EDGE, TOP_H + 160), MID - 2 * EDGE, _EXPLAIN_PX, colors.TEXT_2
    )
