# tests/test_architects_trial.py
"""Tests for L30 The Architect's Trial."""

from __future__ import annotations


def test_game_state_defaults():
    from cognitive_data_arcade.games.architects_trial.game_state import GameState

    s = GameState()
    assert s.domain == ""
    assert s.decisions == []
    assert s.fairness_score == 0
    assert s.compliance_score == 0
    assert s.effectiveness_score == 0
    assert s.tribunal_response == ""


def test_domain_data_has_all_domains():
    from cognitive_data_arcade.games.architects_trial.domain_data import DOMAIN_DATA

    for domain in ("social", "hiring", "triage"):
        assert domain in DOMAIN_DATA
        d = DOMAIN_DATA[domain]
        assert "title" in d
        assert "institution" in d
        assert len(d["act1_cards"]) >= 2
        assert len(d["act2_cards"]) >= 2
        assert len(d["act3_cards"]) >= 2
        assert isinstance(d["act4_consequences"], dict)
        assert len(d["act4_consequences"]) >= 3


def test_decision_card_deltas_reasonable():
    from cognitive_data_arcade.games.architects_trial.domain_data import DOMAIN_DATA

    for domain_data in DOMAIN_DATA.values():
        for act_key in ("act1_cards", "act2_cards", "act3_cards"):
            for card in domain_data[act_key]:
                assert -40 <= card.fairness_delta <= 40
                assert -40 <= card.compliance_delta <= 40
                assert -40 <= card.effectiveness_delta <= 40


def test_compute_verdict_zatwierdzony():
    from cognitive_data_arcade.games.architects_trial.game_state import compute_verdict

    assert compute_verdict(70, 65, 80) == "ZATWIERDZONY"


def test_compute_verdict_odrzucony_low_fairness():
    from cognitive_data_arcade.games.architects_trial.game_state import compute_verdict

    assert compute_verdict(15, 60, 70) == "ODRZUCONY"


def test_compute_verdict_odrzucony_low_compliance():
    from cognitive_data_arcade.games.architects_trial.game_state import compute_verdict

    assert compute_verdict(60, 18, 70) == "ODRZUCONY"


def test_compute_verdict_zawieszony():
    from cognitive_data_arcade.games.architects_trial.game_state import compute_verdict

    assert compute_verdict(25, 55, 70) == "ZAWIESZONY"


def test_compute_verdict_zalecenia():
    from cognitive_data_arcade.games.architects_trial.game_state import compute_verdict

    assert compute_verdict(45, 55, 50) == "ZATWIERDZONY Z ZALECENIAMI"


def test_score_clamped_to_100():
    from cognitive_data_arcade.games.architects_trial.game_state import GameState

    s = GameState()
    s.fairness_score = 90
    s.fairness_score = min(100, max(0, s.fairness_score + 50))
    assert s.fairness_score == 100


def test_phase_domain_picker_renders():
    import pygame

    pygame.init()
    surface = pygame.Surface((1024, 720))
    from cognitive_data_arcade.games.architects_trial.game_state import GameState
    from cognitive_data_arcade.games.architects_trial.phase_domain_picker import (
        PhaseDomainPickerScene,
    )

    state = GameState()
    scene = PhaseDomainPickerScene(state)
    scene.update(0)
    scene.draw(surface)
    assert not scene.is_done()
    pygame.quit()


def test_phase_act_renders():
    import pygame

    pygame.init()
    surface = pygame.Surface((1024, 720))
    from cognitive_data_arcade.games.architects_trial.game_state import GameState
    from cognitive_data_arcade.games.architects_trial.phase_act import PhaseActScene

    state = GameState()
    state.domain = "social"
    scene = PhaseActScene(state, act_num=1)
    scene.update(0)
    scene.draw(surface)
    assert not scene.is_done()
    pygame.quit()


def test_phase_act_applies_score_deltas():
    import pygame

    from cognitive_data_arcade.games.architects_trial.game_state import GameState
    from cognitive_data_arcade.games.architects_trial.phase_act import PhaseActScene

    pygame.init()
    state = GameState()
    state.domain = "social"
    scene = PhaseActScene(state, act_num=1)
    scene._selected = 0  # "registries": f+10, c+20, e+10
    scene.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0, unicode=""))
    assert state.fairness_score == 10
    assert state.compliance_score == 20
    assert state.effectiveness_score == 10
    assert state.decisions == ["registries"]


def test_phase_consequences_renders():
    import pygame

    pygame.init()
    surface = pygame.Surface((1024, 720))
    from cognitive_data_arcade.games.architects_trial.game_state import GameState
    from cognitive_data_arcade.games.architects_trial.phase_consequences import (
        PhaseConsequencesScene,
    )

    state = GameState()
    state.domain = "social"
    state.decisions = ["registries", "minimize_fn", "kpi_interventions"]
    scene = PhaseConsequencesScene(state)
    scene.update(500)
    scene.draw(surface)
    assert not scene.is_done()
    pygame.quit()


def test_phase_tribunal_renders():
    import pygame

    pygame.init()
    surface = pygame.Surface((1024, 720))
    from cognitive_data_arcade.games.architects_trial.game_state import GameState
    from cognitive_data_arcade.games.architects_trial.phase_tribunal import PhaseTribunalScene

    state = GameState()
    state.domain = "social"
    state.decisions = ["registries", "minimize_fn", "kpi_interventions"]
    state.fairness_score = 15
    state.compliance_score = 40
    state.effectiveness_score = 60
    scene = PhaseTribunalScene(state)
    scene.update(0)
    scene.draw(surface)
    assert not scene.is_done()
    pygame.quit()


def test_phase_result_renders():
    import pygame

    pygame.init()
    surface = pygame.Surface((1024, 720))
    from cognitive_data_arcade.games.architects_trial.game_state import GameState
    from cognitive_data_arcade.games.architects_trial.phase_result import PhaseResultScene

    state = GameState()
    state.domain = "social"
    state.fairness_score = 45
    state.compliance_score = 55
    state.effectiveness_score = 70
    scene = PhaseResultScene(state)
    scene.update(0)
    scene.draw(surface)
    assert not scene.is_done()
    pygame.quit()


def test_game_renders_3_frames():
    import pygame

    pygame.init()
    surface = pygame.Surface((1024, 720))
    from cognitive_data_arcade.games.architects_trial.game import ArchitectsTrialScene

    scene = ArchitectsTrialScene()
    for _ in range(3):
        scene.update(16)
        scene.draw(surface)
    assert not scene.is_done()
    pygame.quit()


def test_lesson_32_structure():
    from cognitive_data_arcade.lessons.lesson_32 import CONTENT

    for lang in ("pl", "en"):
        assert lang in CONTENT
        assert len(CONTENT[lang]["theory"]) >= 4
        assert len(CONTENT[lang]["notes"]) >= 2
        assert len(CONTENT[lang]["tasks"]) == 3


def test_menu_has_architects_trial():
    from cognitive_data_arcade.ui.menu import _LESSONS

    nums = [n for n, _ in _LESSONS]
    assert 32 in nums


def test_menu_order_30_before_31():
    from cognitive_data_arcade.ui.menu import _LESSONS

    nums = [n for n, _ in _LESSONS]
    assert nums.index(32) < nums.index(31)


# ---------------------------------------------------------------------------
# Batch 7 — act bar, confirmed decisions, verdict marks
# ---------------------------------------------------------------------------

import pygame  # noqa: E402
import pytest  # noqa: E402

from cognitive_data_arcade.engine.i18n import PL  # noqa: E402
from cognitive_data_arcade.games.architects_trial.domain_data import DOMAIN_DATA  # noqa: E402
from cognitive_data_arcade.games.architects_trial.game_state import (  # noqa: E402
    GameState,
    compute_verdict,
)
from cognitive_data_arcade.profile.manager import ProfileManager  # noqa: E402


@pytest.fixture
def pm(tmp_path):
    pygame.init()
    return ProfileManager(tmp_path / "profile.json")


def _key(key: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode="")


def _click(pos: tuple[int, int], button: int = 1) -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=button, pos=pos)


def _traced(scene):
    from tools.gallery import CANVAS_SIZE, TracingCanvas, _patched

    with _patched():
        canvas = TracingCanvas(CANVAS_SIZE)
        scene.draw(canvas)
    return canvas


def _texts(scene) -> list[str]:
    return [b.text for b in _traced(scene).blits]


def _clamp(value: int) -> int:
    return min(100, max(0, value))


def _state(
    domain: str = "hiring", picks: tuple[int, int, int] = (0, 0, 0), acts: int = 3
) -> GameState:
    """A state after one decision in each of the first *acts* acts, the deltas applied as
    the game does."""
    state = GameState(domain=domain)
    for act, idx in list(zip((1, 2, 3), picks, strict=True))[:acts]:
        card = DOMAIN_DATA[domain][f"act{act}_cards"][idx]
        state.decisions.append(card.key)
        state.fairness_score = _clamp(state.fairness_score + card.fairness_delta)
        state.compliance_score = _clamp(state.compliance_score + card.compliance_delta)
        state.effectiveness_score = _clamp(state.effectiveness_score + card.effectiveness_delta)
    return state


def _picker():
    from cognitive_data_arcade.games.architects_trial.phase_domain_picker import (
        PhaseDomainPickerScene,
    )

    pygame.init()
    return PhaseDomainPickerScene(GameState())


def _act(act: int = 1, domain: str = "hiring"):
    from cognitive_data_arcade.games.architects_trial.phase_act import PhaseActScene

    pygame.init()
    return PhaseActScene(_state(domain, acts=act - 1), act)


def _consequences(t: float = 5_000, state: GameState | None = None):
    from cognitive_data_arcade.games.architects_trial.phase_consequences import (
        PhaseConsequencesScene,
    )

    pygame.init()
    scene = PhaseConsequencesScene(state or _state())
    scene.update(t)
    return scene


def _judge(state: GameState | None = None):
    from cognitive_data_arcade.games.architects_trial.phase_tribunal import PhaseTribunalScene

    pygame.init()
    return PhaseTribunalScene(state or _state())


def _verdict(t: float = 2_000, state: GameState | None = None):
    scene = _judge(state)
    for _ in range(3):
        scene._respond(1)
    scene.update(t)
    return scene


def _result(state: GameState | None = None):
    from cognitive_data_arcade.games.architects_trial.phase_result import PhaseResultScene

    pygame.init()
    return PhaseResultScene(state or _state())


def _all_screens():
    picked = _picker()
    picked._selected = 1
    chosen = _act(2)
    chosen._selected = 2
    return [
        _picker(),
        picked,
        _act(1),
        chosen,
        _act(3),
        _consequences(),
        _judge(),
        _verdict(),
        _result(),
    ]


def test_click_selects_and_confirm_commits():
    from cognitive_data_arcade.games.architects_trial.phase_act import PhaseActScene

    scene = _act(1)
    state = scene._state
    card = scene._cards[1]
    scene.handle_event(_click(scene._card_rect(1).center))
    assert scene._selected == 1
    assert (state.fairness_score, state.compliance_score, state.effectiveness_score) == (0, 0, 0)
    assert state.decisions == []
    assert not scene.is_done()
    scene.handle_event(_key(pygame.K_RETURN))
    assert scene.is_done()
    assert state.decisions == [card.key]
    assert state.fairness_score == _clamp(card.fairness_delta)
    assert state.compliance_score == _clamp(card.compliance_delta)
    assert state.effectiveness_score == _clamp(card.effectiveness_delta)
    nxt = scene.next_scene()
    assert isinstance(nxt, PhaseActScene) and nxt._act_num == 2 and nxt._selected is None


def test_the_confirm_button_commits_a_decision():
    scene = _act(1)
    scene.handle_event(_key(pygame.K_3))
    assert scene._selected == 2
    scene.handle_event(_click(scene._button_rect().center))
    assert scene.is_done()
    assert scene._state.decisions == [scene._cards[2].key]


def test_the_third_act_leads_to_the_consequences():
    from cognitive_data_arcade.games.architects_trial.phase_consequences import (
        PhaseConsequencesScene,
    )

    scene = _act(3)
    scene.handle_event(_key(pygame.K_1))
    scene.handle_event(_key(pygame.K_RETURN))
    assert isinstance(scene.next_scene(), PhaseConsequencesScene)
    assert len(scene._state.decisions) == 3


@pytest.mark.parametrize(("key", "idx"), [(pygame.K_1, 0), (pygame.K_2, 1), (pygame.K_3, 2)])
def test_keys_choose_the_domain(key, idx):
    from cognitive_data_arcade.games.architects_trial.look import DOMAINS
    from cognitive_data_arcade.games.architects_trial.phase_act import PhaseActScene

    scene = _picker()
    scene.handle_event(_key(key))
    assert scene._selected == idx
    assert not scene.is_done()
    scene.handle_event(_key(pygame.K_RETURN))
    assert scene._state.domain == DOMAINS[idx].key
    nxt = scene.next_scene()
    assert isinstance(nxt, PhaseActScene) and nxt._act_num == 1


def test_arrows_and_clicks_select_a_domain():
    scene = _picker()
    scene.handle_event(_key(pygame.K_DOWN))
    assert scene._selected == 0
    scene.handle_event(_key(pygame.K_DOWN))
    assert scene._selected == 1
    scene.handle_event(_key(pygame.K_UP))
    assert scene._selected == 0
    scene.handle_event(_click(scene._card_rect(2).center))
    assert scene._selected == 2
    assert not scene.is_done()


def test_enter_without_a_choice_does_nothing():
    picker = _picker()
    picker.handle_event(_key(pygame.K_RETURN))
    picker.handle_event(_click(picker._button_rect().center))
    assert not picker.is_done()
    assert picker._state.domain == ""
    act = _act(1)
    act.handle_event(_key(pygame.K_RETURN))
    act.handle_event(_click(act._button_rect().center))
    assert not act.is_done()
    assert act._state.decisions == []
    judge = _judge()
    judge.handle_event(_key(pygame.K_RETURN))
    assert judge._judge_idx == 0 and judge._phase == "questioning"


def test_bar_shows_no_score():
    for scene in _all_screens():
        for text in _texts(scene):
            assert "pkt" not in text, text


def test_bar_titles_name_the_act():
    def title(scene) -> str:
        return next(b.text for b in _traced(scene).blits if b.rect[1] < 48)

    assert title(_picker()) == "The Architect's Trial — wybór projektu"
    assert title(_act(1)) == "Akt 1 / 5 · Dane"
    assert title(_act(2)) == "Akt 2 / 5 · Model"
    assert title(_act(3)) == "Akt 3 / 5 · Sukces"
    assert title(_consequences()) == "Akt 4 / 5 · Konsekwencje"
    assert title(_judge()) == "Akt 5 / 5 · Trybunał"
    assert title(_verdict()) == "Akt 5 / 5 · Trybunał — wynik"
    assert title(_result()) == "The Architect's Trial — wyniki sesji"


def test_consequences_wait_for_dalej():
    from cognitive_data_arcade.games.architects_trial.phase_tribunal import PhaseTribunalScene

    scene = _consequences(t=500)
    scene.handle_event(_key(pygame.K_RETURN))
    assert not scene.is_done()
    scene.update(1_000)
    scene.handle_event(_key(pygame.K_a))
    scene.handle_event(_click((5, 5)))
    assert not scene.is_done()
    scene.handle_event(_click(scene._button_rect().center))
    assert scene.is_done()
    assert isinstance(scene.next_scene(), PhaseTribunalScene)


def test_consequences_show_one_card_per_decision():
    scene = _consequences()
    joined = " ".join(_texts(scene))
    for key in scene._state.decisions:
        first_words = " ".join(DOMAIN_DATA["hiring"]["act4_consequences"][key].split()[:3])
        assert first_words in joined


def test_judge_keys_answer_and_the_last_answer_opens_the_verdict():
    scene = _judge()
    assert "Sędzia 1 / 3" in _texts(scene)
    scene.handle_event(_key(pygame.K_1))
    assert "Sędzia 2 / 3" in _texts(scene)
    scene.handle_event(_click(scene._response_rect(1).center))
    assert "Sędzia 3 / 3" in _texts(scene)
    scene.handle_event(_key(pygame.K_2))
    assert scene._phase == "verdict"
    assert scene._state.tribunal_response == "reflective"


def test_judge_shows_its_score_out_of_100():
    state = _state()
    scene = _judge(state)
    criterion = scene._current_judge()[0]
    assert f"{getattr(state, f'{criterion}_score')} / 100" in _texts(scene)


def test_verdict_has_a_mark_and_waits_for_its_delay(monkeypatch):
    from cognitive_data_arcade.games.architects_trial import look
    from cognitive_data_arcade.games.architects_trial.phase_result import PhaseResultScene

    marks: list[bool] = []
    monkeypatch.setattr(look, "draw_mark", lambda _s, _r, ok: marks.append(ok))
    scene = _verdict(t=500)
    joined = " ".join(_texts(scene))
    assert marks == [scene._verdict.startswith("ZATWIERDZONY")]
    assert scene._verdict in joined
    assert "Nie ma neutralnych decyzji" not in joined
    scene.handle_event(_key(pygame.K_RETURN))
    assert not scene.is_done()
    scene.update(1_000)
    assert "Nie ma neutralnych decyzji" in " ".join(_texts(scene))
    scene.handle_event(_key(pygame.K_RETURN))
    assert scene.is_done()
    assert isinstance(scene.next_scene(), PhaseResultScene)


def test_verdicts_have_their_token_and_mark():
    from cognitive_data_arcade.engine import colors
    from cognitive_data_arcade.games.architects_trial.look import VERDICT_STYLE

    assert VERDICT_STYLE == {
        "ZATWIERDZONY": (colors.DONE, True),
        "ZATWIERDZONY Z ZALECENIAMI": (colors.ACCENT_LIGHT, True),
        "ZAWIESZONY": (colors.PUZZLE, False),
        "ODRZUCONY": (colors.ERROR, False),
    }


def test_card_notes_judge_in_tokens():
    from cognitive_data_arcade.engine import colors
    from cognitive_data_arcade.games.architects_trial.look import NOTE_COLORS

    assert NOTE_COLORS == {"green": colors.DONE, "orange": colors.PUZZLE, "red": colors.ERROR}


def test_result_names_the_criteria_in_polish():
    for scene in (_verdict(), _result()):
        joined = " ".join(_texts(scene))
        for name in ("Sprawiedliwość", "Zgodność", "Skuteczność"):
            assert name in joined, name
    for scene in _all_screens():
        for text in _texts(scene):
            assert "fairness" not in text.lower(), text
            assert "compliance" not in text.lower(), text


def test_result_lists_the_domain_and_the_decisions():
    state = _state("triage", (1, 2, 0))
    joined = " ".join(_texts(_result(state)))
    assert "Triage SOR" in joined
    for act, key in zip((1, 2, 3), state.decisions, strict=True):
        label = next(c.label for c in DOMAIN_DATA["triage"][f"act{act}_cards"] if c.key == key)
        assert label in joined


def test_explanation_strings_use_typographic_dashes_and_questions_stay():
    for data in DOMAIN_DATA.values():
        for act in (1, 2, 3):
            for card in data[f"act{act}_cards"]:
                assert "--" not in card.note, card.note
        for text in data["act4_consequences"].values():
            assert "--" not in text, text
    assert DOMAIN_DATA["hiring"]["act2_question"] == "Na czym uczy się Twój model?"
    assert any(
        card.note == "Amazon 2018 — bias płciowy" for card in DOMAIN_DATA["hiring"]["act2_cards"]
    )


def test_no_gendered_copy():
    from cognitive_data_arcade.games.architects_trial.phase_tribunal import _RESPONSES

    assert _RESPONSES["reflective"] == "Te konsekwencje mnie zaskoczyły. To był błąd projektowy."
    for scene in _all_screens():
        for text in _texts(scene):
            assert "Nie przewidziałem" not in text, text


def test_screen_text_stays_inside():
    from cognitive_data_arcade.ui.round_bar import BAR_H, CARD, COLUMN

    zones = [pygame.Rect(0, 0, 1024, BAR_H), CARD, COLUMN]
    for scene in _all_screens():
        for blit in _traced(scene).blits:
            assert any(z.contains(blit.rect) for z in zones), (blit.text, blit.rect)


def _inside(scene) -> None:
    from cognitive_data_arcade.ui.round_bar import CARD, COLUMN

    for blit in _traced(scene).blits:
        rect = pygame.Rect(blit.rect)
        if rect.y >= CARD.y:
            assert CARD.contains(rect) or COLUMN.contains(rect), (blit.text, rect)


@pytest.mark.parametrize("domain", list(DOMAIN_DATA))
def test_longest_texts_stay_inside(domain):
    data = DOMAIN_DATA[domain]
    for idx in range(3):
        picker = _picker()
        picker._selected = idx
        _inside(picker)
        for act in (1, 2, 3):
            scene = _act(act, domain)
            scene._selected = idx
            _inside(scene)
    consequences = data["act4_consequences"]
    longest = tuple(
        max(range(3), key=lambda i, a=a: len(consequences.get(data[f"act{a}_cards"][i].key, "")))
        for a in (1, 2, 3)
    )
    state = _state(domain, longest)
    _inside(_consequences(state=state))
    _inside(_result(state))
    for scores in ((10, 50, 90), (50, 90, 10), (90, 10, 50), (70, 70, 70), (45, 55, 50)):
        scored = _state(domain, longest)
        scored.fairness_score, scored.compliance_score, scored.effectiveness_score = scores
        judge = _judge(scored)
        for i in range(3):
            judge._judge_idx = i
            _inside(judge)
        _inside(_verdict(state=scored))
        _inside(_result(scored))


def test_game_starts_at_the_domain_picker():
    from cognitive_data_arcade.games.architects_trial.game import ArchitectsTrialScene
    from cognitive_data_arcade.games.architects_trial.phase_domain_picker import (
        PhaseDomainPickerScene,
    )

    pygame.init()
    assert isinstance(ArchitectsTrialScene()._current, PhaseDomainPickerScene)


def test_one_enter_moves_one_screen():
    from cognitive_data_arcade.games.architects_trial.game import ArchitectsTrialScene
    from cognitive_data_arcade.games.architects_trial.phase_act import PhaseActScene

    pygame.init()
    game = ArchitectsTrialScene()
    game.handle_event(_key(pygame.K_1))
    game.handle_event(_key(pygame.K_RETURN))
    game.handle_event(_key(pygame.K_RETURN))  # a second Enter in the same frame
    game.update(0)
    act1 = game._current
    assert isinstance(act1, PhaseActScene) and act1._act_num == 1
    game.handle_event(_key(pygame.K_RETURN))  # no decision chosen yet
    game.update(0)
    assert game._current is act1
    game.handle_event(_key(pygame.K_1))
    game.handle_event(_key(pygame.K_RETURN))
    game.handle_event(_key(pygame.K_RETURN))
    game.update(0)
    act2 = game._current
    assert isinstance(act2, PhaseActScene) and act2._act_num == 2
    assert act1._state.decisions == [DOMAIN_DATA["social"]["act1_cards"][0].key]


def _play_session(game) -> None:
    from cognitive_data_arcade.games.architects_trial.phase_result import PhaseResultScene

    game.handle_event(_key(pygame.K_2))
    game.handle_event(_key(pygame.K_RETURN))
    game.update(0)
    for _ in range(3):
        game.handle_event(_key(pygame.K_1))
        game.handle_event(_key(pygame.K_RETURN))
        game.update(0)
    game.update(2_000)  # the consequences' delay
    game.handle_event(_key(pygame.K_RETURN))
    game.update(0)
    for _ in range(3):
        game.handle_event(_key(pygame.K_1))
        game.update(0)
    game.update(2_000)  # the verdict's delay
    game.handle_event(_key(pygame.K_RETURN))
    game.update(0)
    assert isinstance(game._current, PhaseResultScene)


def _expected_ap(state: GameState) -> int:
    return min(
        100, (state.fairness_score + state.compliance_score + state.effectiveness_score) // 3
    )


def test_replay_opens_the_domain_picker_in_the_same_scene(pm):
    from cognitive_data_arcade.games.architects_trial.game import ArchitectsTrialScene
    from cognitive_data_arcade.games.architects_trial.phase_domain_picker import (
        PhaseDomainPickerScene,
    )

    game = ArchitectsTrialScene(pm, PL)
    _play_session(game)
    result = game._current
    result.handle_event(_click(result._button_rects()[0].center))
    game.update(0)
    assert isinstance(game._current, PhaseDomainPickerScene)
    assert game._current._state.decisions == []
    assert game._current._selected is None


def test_second_session_awards_ap_like_the_first(pm):
    from cognitive_data_arcade.games.architects_trial.game import ArchitectsTrialScene

    game = ArchitectsTrialScene(pm, PL)
    _play_session(game)
    game._current._replay()
    game.update(0)
    _play_session(game)
    expected = _expected_ap(game._current._state)
    before = pm.load().arcade_points
    game.handle_event(_key(pygame.K_RETURN))
    game.update(0)
    assert game.is_done()
    assert pm.load().arcade_points - before == expected


@pytest.mark.parametrize("how", ["click", "enter"])
def test_finish_opens_the_session_summary(pm, how):
    from cognitive_data_arcade.games.architects_trial.game import ArchitectsTrialScene
    from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

    game = ArchitectsTrialScene(pm, PL)
    _play_session(game)
    session = game._current
    if how == "click":
        session.handle_event(_click(session._button_rects()[1].center))
    else:
        session.handle_event(_key(pygame.K_RETURN))
    assert session.is_done()
    assert isinstance(session.next_scene(), SessionSummaryScene)


def test_space_does_not_finish_the_session(pm):
    from cognitive_data_arcade.games.architects_trial.game import ArchitectsTrialScene

    game = ArchitectsTrialScene(pm, PL)
    _play_session(game)
    game._current.handle_event(_key(pygame.K_SPACE))
    assert not game._current.is_done()


def test_finish_hands_the_summary_to_the_game_loop(pm):
    from cognitive_data_arcade.engine.pause import PausableGame
    from cognitive_data_arcade.games.architects_trial.game import ArchitectsTrialScene
    from cognitive_data_arcade.games.architects_trial.info import get_game_info
    from cognitive_data_arcade.ui.session_summary import SessionSummaryScene

    game = ArchitectsTrialScene(pm, PL)
    wrapper = PausableGame(game, get_game_info(PL), lambda: game, PL, pm)
    _play_session(game)
    wrapper.handle_event(_key(pygame.K_RETURN))
    wrapper.update(0)
    assert wrapper.is_done()
    assert isinstance(wrapper.next_scene(), SessionSummaryScene)


def test_session_records_the_verdict(pm):
    state = _state()
    scene = _result(state)
    scene._pm, scene._strings = pm, PL
    summary = scene._build_next_scene()
    assert summary._session.correct_trials == int(
        compute_verdict(state.fairness_score, state.compliance_score, state.effectiveness_score)
        == "ZATWIERDZONY"
    )


def test_reader_path_shows_how_to_play(pm):
    from cognitive_data_arcade.ui.game_launcher import game_factory_for
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene

    assert isinstance(game_factory_for(32, pm, PL)(), HowToPlayScene)


def test_reader_path_skips_how_to_play_when_intros_are_off(pm):
    from cognitive_data_arcade.ui.game_launcher import game_factory_for
    from cognitive_data_arcade.ui.how_to_play_scene import HowToPlayScene

    pm.set_seen_intro(True)
    assert not isinstance(game_factory_for(32, pm, PL)(), HowToPlayScene)


def test_info_names_enter():
    from cognitive_data_arcade.games.architects_trial.info import get_game_info

    assert "Enter" in [k for k, _ in get_game_info(PL).key_bindings]


def test_decision_column_wraps_long_labels():
    state = _state("hiring", (0, 0, 0), acts=2)  # act 2: "Ucz się na dotychczasowych…"
    from cognitive_data_arcade.games.architects_trial.phase_act import PhaseActScene

    texts = _texts(PhaseActScene(state, 3))
    assert not any(t.endswith("…") for t in texts), texts


@pytest.mark.parametrize("lang", ["pl", "en"])
def test_how_to_play_items_are_whole_sentences(lang):
    from cognitive_data_arcade.engine.i18n import EN
    from cognitive_data_arcade.games.architects_trial.info import get_game_info

    for line in get_game_info(PL if lang == "pl" else EN).description_lines:
        assert line.rstrip()[-1] in ".?!:", line
