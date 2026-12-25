# src/cognitive_data_arcade/games/data_cleaning/ui_report.py
from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import colors
from cognitive_data_arcade.engine.fonts import get_font_px
from cognitive_data_arcade.engine.i18n import Strings
from cognitive_data_arcade.games.data_cleaning.generator import (
    CleaningSession,
    apply_fixes,
    compute_score,
    compute_stats,
)
from cognitive_data_arcade.ui.widgets import draw_eyebrow, draw_key_hints

_MARGIN = 40
_COL_W = 360
_ROW_STEP = 24


def draw_report(
    surface: pygame.Surface,
    session: CleaningSession,
    flagged: set[int],
    fixes: dict[int, str],
    strings: Strings,
) -> None:
    w, h = surface.get_size()
    font_title = get_font_px(24, "semibold")
    font_score = get_font_px(16)
    font_cell = get_font_px(14)

    title = font_title.render(strings.data_cleaning_report_title, True, colors.TEXT)
    surface.blit(title, title.get_rect(midtop=(w // 2, 32)))

    d, f, total = compute_score(session, flagged, fixes)
    score = font_score.render(strings.dq_score_fmt.format(total=total, d=d, f=f), True, colors.TEXT)
    surface.blit(score, score.get_rect(midtop=(w // 2, 76)))
    pygame.draw.line(surface, colors.LINE, (_MARGIN, 110), (w - _MARGIN, 110), 1)

    # Stats before / after
    stats_before = compute_stats(session.rows)
    stats_after = compute_stats(apply_fixes(session, flagged, fixes))
    for cx, label, stats in zip(
        (_MARGIN, w // 2 + 20), strings.dq_before_after, (stats_before, stats_after), strict=True
    ):
        draw_eyebrow(surface, (cx, 128), label)
        values = (
            f"{int(stats['n_rows'])}",
            f"{stats['mean_rt']:.1f} ms",
            f"{stats['std_rt']:.1f} ms",
            f"{stats['mean_accuracy']:.3f}",
        )
        y = 152
        for name, value in zip(strings.dq_stat_labels, values, strict=True):
            surface.blit(font_cell.render(name, True, colors.TEXT_2), (cx, y))
            rendered = font_cell.render(value, True, colors.TEXT)
            surface.blit(rendered, rendered.get_rect(topright=(cx + _COL_W, y)))
            y += _ROW_STEP

    # Detection summary
    pygame.draw.line(surface, colors.LINE, (_MARGIN, 260), (w - _MARGIN, 260), 1)
    truth = set(session.ground_truth.keys())
    found = len(flagged & truth)
    lines = [
        strings.dq_errors_fmt.format(total=len(truth)),
        strings.dq_found_fmt.format(
            found=found, missed=len(truth) - found, false_pos=len(flagged - truth)
        ),
    ]
    y = 276
    for line in lines:
        surface.blit(font_cell.render(line, True, colors.TEXT_2), (_MARGIN, y))
        y += _ROW_STEP

    draw_key_hints(surface, (w // 2, h - 28), strings.dq_report_hints)
