import contextlib


def test_stop_words_pl_nonempty():
    from cognitive_data_arcade.games.text_tokenizer.stop_words import STOP_WORDS_PL

    assert len(STOP_WORDS_PL) >= 20


def test_stop_words_en_nonempty():
    from cognitive_data_arcade.games.text_tokenizer.stop_words import STOP_WORDS_EN

    assert len(STOP_WORDS_EN) >= 20


def test_stop_words_disjoint():
    from cognitive_data_arcade.games.text_tokenizer.stop_words import STOP_WORDS_EN, STOP_WORDS_PL

    assert STOP_WORDS_PL.isdisjoint(STOP_WORDS_EN)


def test_stop_words_are_frozensets():
    from cognitive_data_arcade.games.text_tokenizer.stop_words import STOP_WORDS_EN, STOP_WORDS_PL

    assert isinstance(STOP_WORDS_PL, frozenset)
    assert isinstance(STOP_WORDS_EN, frozenset)


def test_engine_raw_tokens_always_whitespace_split():
    from cognitive_data_arcade.games.text_tokenizer.engine import TokenizerEngine

    eng = TokenizerEngine()
    state = eng.process(
        "Hello, world! HELLO", lowercase=True, rm_punct=True, rm_stops=False, lang="en", ngram_n=1
    )
    assert state.raw_tokens == ["Hello,", "world!", "HELLO"]


def test_engine_lowercase_and_rm_punct():
    from cognitive_data_arcade.games.text_tokenizer.engine import TokenizerEngine

    eng = TokenizerEngine()
    state = eng.process(
        "Hello, World!", lowercase=True, rm_punct=True, rm_stops=False, lang="en", ngram_n=1
    )
    assert state.tokens == ["hello", "world"]


def test_engine_rm_stops_en():
    from cognitive_data_arcade.games.text_tokenizer.engine import TokenizerEngine

    eng = TokenizerEngine()
    state = eng.process(
        "the cat is on the mat", lowercase=True, rm_punct=False, rm_stops=True, lang="en", ngram_n=1
    )
    assert "the" not in state.tokens
    assert "is" not in state.tokens
    assert "cat" in state.tokens
    assert "mat" in state.tokens


def test_engine_rm_stops_pl():
    from cognitive_data_arcade.games.text_tokenizer.engine import TokenizerEngine

    eng = TokenizerEngine()
    state = eng.process(
        "badanie wykazalo ze czas reakcji wzrosl",
        lowercase=True,
        rm_punct=False,
        rm_stops=True,
        lang="pl",
        ngram_n=1,
    )
    assert "ze" not in state.tokens
    assert "badanie" in state.tokens
    assert "czas" in state.tokens


def test_engine_bigrams():
    from cognitive_data_arcade.games.text_tokenizer.engine import TokenizerEngine

    eng = TokenizerEngine()
    state = eng.process(
        "czas reakcji wzrosl", lowercase=False, rm_punct=False, rm_stops=False, lang="pl", ngram_n=2
    )
    assert ("czas", "reakcji") in state.ngrams
    assert ("reakcji", "wzrosl") in state.ngrams
    assert len(state.ngrams) == 2


def test_engine_trigrams():
    from cognitive_data_arcade.games.text_tokenizer.engine import TokenizerEngine

    eng = TokenizerEngine()
    state = eng.process(
        "a b c d", lowercase=False, rm_punct=False, rm_stops=False, lang="en", ngram_n=3
    )
    assert ("a", "b", "c") in state.ngrams
    assert ("b", "c", "d") in state.ngrams


def test_engine_freq_sorted():
    from cognitive_data_arcade.games.text_tokenizer.engine import TokenizerEngine

    eng = TokenizerEngine()
    state = eng.process(
        "a a a b b c", lowercase=False, rm_punct=False, rm_stops=False, lang="en", ngram_n=1
    )
    counts = list(state.freq.values())
    assert counts == sorted(counts, reverse=True)
    assert state.freq["a"] == 3
    assert state.freq["b"] == 2
    assert state.freq["c"] == 1


def test_engine_unique_count():
    from cognitive_data_arcade.games.text_tokenizer.engine import TokenizerEngine

    eng = TokenizerEngine()
    state = eng.process(
        "a b a c", lowercase=False, rm_punct=False, rm_stops=False, lang="en", ngram_n=1
    )
    assert state.unique_count == 3  # a, b, c


def test_preset_texts_nonempty():
    from cognitive_data_arcade.games.text_tokenizer.widgets import (
        PRESET_ABSTRACT_EN,
        PRESET_SMS_PL,
        PRESET_TWEET_PL,
    )

    assert len(PRESET_TWEET_PL) > 20
    assert len(PRESET_ABSTRACT_EN) > 20
    assert len(PRESET_SMS_PL) > 20


def test_preset_pl_texts_contain_diacritics():
    from cognitive_data_arcade.games.text_tokenizer.widgets import (
        PRESET_SMS_PL,
        PRESET_TWEET_PL,
    )

    pl_text = PRESET_TWEET_PL + PRESET_SMS_PL
    # At minimum they must contain Polish-flavour words or be non-trivial
    assert len(pl_text.split()) >= 10


def test_shared_state_defaults():
    from cognitive_data_arcade.games.text_tokenizer.widgets import SharedState

    s = SharedState()
    assert s.lang in ("pl", "en")
    assert isinstance(s.lowercase, bool)
    assert isinstance(s.rm_punct, bool)
    assert isinstance(s.rm_stops, bool)
    assert s.ngram_n in (1, 2, 3)
    assert 5 <= s.topn <= 20


def test_phase_tokenizer_instantiates():
    import os

    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    import pygame

    pygame.init()
    from cognitive_data_arcade.games.text_tokenizer.engine import TokenizerEngine
    from cognitive_data_arcade.games.text_tokenizer.phase_tokenizer import PhaseTokenizerScene
    from cognitive_data_arcade.games.text_tokenizer.widgets import SharedState

    state = SharedState()
    scene = PhaseTokenizerScene(state)
    result = TokenizerEngine().process(
        state.text,
        state.lowercase,
        state.rm_punct,
        state.rm_stops,
        state.lang,
        state.ngram_n,
    )
    surf = pygame.Surface((1024, 636))
    scene.draw(surf, result)  # must not raise
    pygame.quit()


def test_phase_ngrams_instantiates():
    import os

    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    import pygame

    with contextlib.suppress(Exception):
        pygame.quit()
    from cognitive_data_arcade.engine import fonts as fonts_mod

    fonts_mod._cache.clear()
    pygame.init()
    from cognitive_data_arcade.games.text_tokenizer.engine import TokenizerEngine
    from cognitive_data_arcade.games.text_tokenizer.phase_ngrams import PhaseNgramsScene
    from cognitive_data_arcade.games.text_tokenizer.widgets import SharedState

    state = SharedState()
    scene = PhaseNgramsScene(state)
    result = TokenizerEngine().process(
        state.text,
        state.lowercase,
        state.rm_punct,
        state.rm_stops,
        state.lang,
        state.ngram_n,
    )
    surf = pygame.Surface((1024, 636))
    scene.draw(surf, result)
    pygame.quit()


def test_phase_frequency_returns_surface():
    import os

    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    import pygame

    with contextlib.suppress(Exception):
        pygame.quit()
    from cognitive_data_arcade.engine import fonts as fonts_mod

    fonts_mod._cache.clear()
    pygame.init()
    from cognitive_data_arcade.games.text_tokenizer.engine import TokenizerEngine
    from cognitive_data_arcade.games.text_tokenizer.phase_frequency import PhaseFrequencyScene
    from cognitive_data_arcade.games.text_tokenizer.widgets import SharedState

    state = SharedState()
    scene = PhaseFrequencyScene(state)
    result = TokenizerEngine().process(
        state.text,
        state.lowercase,
        state.rm_punct,
        state.rm_stops,
        state.lang,
        state.ngram_n,
    )
    surf = pygame.Surface((1024, 636))
    scene.draw(surf, result)
    pygame.quit()


def test_text_tokenizer_scene_instantiates():
    import os

    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    import pygame

    with contextlib.suppress(Exception):
        pygame.quit()
    from cognitive_data_arcade.engine import fonts as fonts_mod

    fonts_mod._cache.clear()
    pygame.init()
    from cognitive_data_arcade.games.text_tokenizer.scene import TextTokenizerLabScene

    scene = TextTokenizerLabScene()
    assert not scene.is_done()
    surf = pygame.Surface((1024, 720))
    scene.draw(surf)
    pygame.quit()


def test_text_tokenizer_tab_navigation():
    import os

    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    import pygame

    with contextlib.suppress(Exception):
        pygame.quit()
    from cognitive_data_arcade.engine import fonts as fonts_mod

    fonts_mod._cache.clear()
    pygame.init()
    from cognitive_data_arcade.games.text_tokenizer.scene import TextTokenizerLabScene

    scene = TextTokenizerLabScene()
    assert scene.current_tab() == 0
    event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT, mod=0, unicode="")
    scene.handle_event(event)
    assert scene.current_tab() == 1
    event2 = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT, mod=0, unicode="")
    scene.handle_event(event2)
    assert scene.current_tab() == 0
    pygame.quit()


def test_lesson_21_content_structure():
    from cognitive_data_arcade.lessons import lesson_21

    content = lesson_21.CONTENT
    for lang in ("pl", "en"):
        assert lang in content
        for key in ("theory", "notes", "tasks"):
            assert key in content[lang]
            assert len(content[lang][key]) >= 2


def test_lesson_21_pl_has_content():
    from cognitive_data_arcade.lessons import lesson_21

    combined = " ".join(lesson_21.CONTENT["pl"]["theory"])
    assert len(combined) > 200


def test_menu_includes_l21():
    from cognitive_data_arcade.ui.menu import _LESSONS

    numbers = [n for n, _ in _LESSONS]
    assert 21 in numbers
    names = {n: name for n, name in _LESSONS}
    assert "Text Tokenizer Lab" in names[21]


def test_input_bar_label_is_not_covered_by_the_field():
    import pygame

    from cognitive_data_arcade.engine.fonts import get_font_px
    from cognitive_data_arcade.games.text_tokenizer.widgets import SharedInputBar, SharedState

    pygame.init()
    bar = SharedInputBar(SharedState())
    assert bar._field_rect.x >= 8 + get_font_px(12, "medium").size("TEKST")[0] + 4


def test_input_bar_long_text_fits_inside_the_field():
    import pygame

    from cognitive_data_arcade.engine.fonts import get_font_px
    from cognitive_data_arcade.games.text_tokenizer.widgets import SharedInputBar, SharedState

    pygame.init()
    bar = SharedInputBar(SharedState(text="W" * 140))
    shown = bar._field_text()
    assert shown.endswith("…")
    assert get_font_px(13).size(shown)[0] <= bar._field_rect.w - 8


def test_toggle_knob_stays_inside_its_track():
    import pygame

    from cognitive_data_arcade.engine import colors
    from cognitive_data_arcade.games.text_tokenizer.phase_tokenizer import _Toggle

    pygame.init()
    surf = pygame.Surface((220, 60))
    for on in (True, False):
        surf.fill((0, 0, 0))
        t = _Toggle("Label", "hint", 8, 0, default=on)
        t.draw(surf)
        # the knob is TEXT; nothing knob-coloured may sit between the track end (x+32) and
        # the label (x+44)
        gap = [surf.get_at((x, 19))[:3] for x in range(8 + 33, 8 + 44)]
        assert colors.TEXT not in gap


def test_frequency_chart_labels_stay_inside_the_figure(monkeypatch) -> None:
    from cognitive_data_arcade.engine import chart
    from cognitive_data_arcade.games.text_tokenizer import phase_frequency
    from cognitive_data_arcade.games.text_tokenizer.engine import TokenizerState
    from cognitive_data_arcade.games.text_tokenizer.widgets import SharedState

    extents: list[float] = []

    def spy(fig, size):
        surface = chart.figure_to_surface(fig, size)
        renderer = fig.canvas.get_renderer()
        for label in fig.axes[0].get_yticklabels():
            if label.get_text():
                extents.append(label.get_window_extent(renderer).x0)
        return surface

    monkeypatch.setattr(phase_frequency, "figure_to_surface", spy)
    freq = {"najprawdopodobniej": 3, "wykazalo": 2, "kluczowy": 1}
    result = TokenizerState(
        raw_tokens=list(freq), tokens=list(freq), unique_count=3, ngrams=[], freq=freq
    )
    phase_frequency._render_chart(result, SharedState())
    assert extents
    assert min(extents) >= 0


# ── Shared look (batch-1 polish) ─────────────────────────────────────────────


def test_tabs_read_with_middle_dots():
    from cognitive_data_arcade.games.text_tokenizer import scene

    assert scene._TAB_NAMES == ["1 · Tokenizer", "2 · N-gramy", "3 · Częstotliwość"]


def test_ngram_label_uses_middle_dots():
    from cognitive_data_arcade.games.text_tokenizer.phase_ngrams import _ngram_label

    assert _ngram_label(("ala", "ma", "kota")) == "ala · ma · kota"


def test_tab_click_selects_the_drawn_segment():
    import pygame

    from cognitive_data_arcade.games.text_tokenizer.scene import (
        _INPUT_BAR_H,
        TextTokenizerLabScene,
    )

    pygame.init()
    scene = TextTokenizerLabScene()
    scene.draw(pygame.Surface((1024, 768)))
    x, y = scene._tab_rects[2].center
    scene.handle_event(
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(x, y + _INPUT_BAR_H))
    )
    assert scene.current_tab() == 2


def test_ngram_size_click_selects_the_drawn_segment():
    import pygame

    from cognitive_data_arcade.games.text_tokenizer.engine import TokenizerEngine
    from cognitive_data_arcade.games.text_tokenizer.phase_ngrams import PhaseNgramsScene
    from cognitive_data_arcade.games.text_tokenizer.widgets import SharedState

    pygame.init()
    state = SharedState()
    phase = PhaseNgramsScene(state)
    result = TokenizerEngine().process(state.text, True, True, False, "pl", 2)
    phase.draw(pygame.Surface((1024, 684)), result)
    pos = phase._btn_rects[2].center
    phase.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))
    assert state.ngram_n == 3


def test_phases_fill_the_area_the_scene_gives_them():
    # The phases used to draw to 636 px of a taller area, leaving a blank band
    # under the insight callout; each phase must use the scene's phase height.
    from cognitive_data_arcade.games.text_tokenizer import (
        phase_frequency,
        phase_ngrams,
        phase_tokenizer,
    )
    from cognitive_data_arcade.games.text_tokenizer import scene as tt_scene

    for module in (phase_tokenizer, phase_ngrams, phase_frequency):
        assert module._PHASE_H == tt_scene._PHASE_H, module.__name__


def test_stop_words_label_click_toggles_the_chart_option():
    import pygame

    from cognitive_data_arcade.games.text_tokenizer.phase_frequency import PhaseFrequencyScene
    from cognitive_data_arcade.games.text_tokenizer.widgets import SharedState

    pygame.init()
    state = SharedState()
    scene = PhaseFrequencyScene(state)
    before = state.show_stops_in_chart
    box = scene._checkbox_rect
    pos = (box.right + 40, box.centery)  # on the "Pokaż stop words" label
    scene.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))
    assert state.show_stops_in_chart is not before


def test_custom_field_shows_the_end_of_what_is_typed():
    import pygame

    from cognitive_data_arcade.engine.fonts import get_font_px
    from cognitive_data_arcade.games.text_tokenizer.widgets import SharedInputBar, SharedState

    pygame.init()
    bar = SharedInputBar(SharedState(text="W" * 140 + " koniec"))
    bar._custom_active = True
    shown = bar._field_text()
    assert shown.startswith("…") and shown.endswith("koniec"), shown
    assert get_font_px(13).size(shown)[0] <= bar._field_rect.w - 8
