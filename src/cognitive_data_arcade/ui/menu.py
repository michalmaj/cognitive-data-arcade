from __future__ import annotations

import pygame

from cognitive_data_arcade.engine import audio, colors, display
from cognitive_data_arcade.engine.badges import (
    _MODULE_BADGES,
    load_badge_icon,
    module_complete,
)
from cognitive_data_arcade.engine.fonts import get_font, get_font_medium
from cognitive_data_arcade.engine.i18n import Strings, get_strings
from cognitive_data_arcade.engine.scene import Scene
from cognitive_data_arcade.engine.scrollbar import ScrollBar
from cognitive_data_arcade.profile.manager import ProfileManager

# ── Layout ──────────────────────────────────────────────────────────────────
_W, _H = 1024, 640
_TOPBAR_H = 56
_HINTBAR_H = 28
_SIDEBAR_W = 340
_SIDEBAR_H = _H - _TOPBAR_H - _HINTBAR_H  # 556
_PANEL_X = _SIDEBAR_W + 1  # 341
_PANEL_W = _W - _PANEL_X  # 683
_SB_TRACK_W = 4
_SB_X = _SIDEBAR_W - _SB_TRACK_W - 2  # 334

# ── Palette ─────────────────────────────────────────────────────────────────
_C_BG = (13, 15, 26)
_C_SURFACE = (22, 24, 40)
_C_SURFACE2 = (30, 32, 56)
_C_ACCENT = (99, 102, 241)
_C_ACCENT_LIGHT = (129, 140, 248)
_C_ACCENT_BG = (20, 22, 52)
_C_HOVER_BG = (19, 21, 34)
_C_TEXT = (240, 241, 255)
_C_TEXT_DIM = (90, 96, 144)
_C_TEXT_DARK = (61, 64, 96)
_C_TEXT_XDARK = (45, 48, 82)

_TYPE_COLORS: dict[str, tuple[int, int, int]] = {
    "arcade": _C_ACCENT,
    "lab": (34, 211, 238),
    "puzzle": (251, 191, 36),
}
_C_DONE = (74, 222, 128)

# ── Lesson catalogue ──────────────────────────────────────────────────────────
_LESSON_DATA: list[dict] = [
    # ── Module 1 ──
    {
        "num": 1,
        "name": "Big Data in Cognitive Science",
        "type": "lab",
        "desc_pl": (
            "Skąd pochodzi big data w nauce kognitywnej?\n"
            "Odkryj, jak dane z tysięcy uczestników\n"
            "rozkładają się i co nam o nich mówią."
        ),
        "desc_en": (
            "Where does cognitive big data come from?\n"
            "Explore how data from thousands of participants\n"
            "distributes and what patterns it reveals."
        ),
    },
    {
        "num": 2,
        "name": "Reaction Time Lab",
        "type": "arcade",
        "desc_pl": (
            "Jak szybko reagujesz na bodziec wizualny?\n"
            "Naciśnij SPACJĘ gdy zaświeci kółko - mierzysz\n"
            "czas reakcji, kluczową zmienną w badaniach."
        ),
        "desc_en": (
            "How fast do you react to a visual stimulus?\n"
            "Press SPACE when the circle lights up and measure\n"
            "reaction time, a key variable in research."
        ),
    },
    {
        "num": 3,
        "name": "Event Log Detective",
        "type": "puzzle",
        "desc_pl": (
            "Detektyw danych: zbadaj zdarzenia w logu\n"
            "eksperymentu i wykryj co poszło nie tak.\n"
            "Poznaj formaty danych w psychologii."
        ),
        "desc_en": (
            "Data detective: investigate events in an\n"
            "experiment log and find what went wrong.\n"
            "Learn data formats used in psychology research."
        ),
    },
    {
        "num": 4,
        "name": "Data Quality Lab",
        "type": "lab",
        "desc_pl": (
            "Czy Twoje dane są gotowe do analizy?\n"
            "Wykryj błędy, wartości odstające i braki\n"
            "w surowym zbiorze danych z eksperymentu."
        ),
        "desc_en": (
            "Are your data ready for analysis?\n"
            "Detect errors, outliers and missing values\n"
            "in a raw dataset from a psychology experiment."
        ),
    },
    {
        "num": 6,
        "name": "EDA Sandbox",
        "type": "lab",
        "desc_pl": (
            "Zanim uruchomisz model - poznaj swoje dane.\n"
            "Eksploruj rozkłady, korelacje i wzorce\n"
            "w interaktywnej piaskownicy EDA."
        ),
        "desc_en": (
            "Before running a model - understand your data.\n"
            "Explore distributions, correlations and patterns\n"
            "in an interactive EDA sandbox."
        ),
    },
    # ── Module 2 ──
    {
        "num": 7,
        "name": "Stroop Challenge",
        "type": "arcade",
        "desc_pl": (
            "Nazwij kolor tuszu - nie słowo!\n"
            "Efekt Stroopa mierzy konflikt poznawczy\n"
            "między automatycznym czytaniem a uwagą."
        ),
        "desc_en": (
            "Name the ink colour - not the word!\n"
            "The Stroop effect measures cognitive conflict\n"
            "between automatic reading and attention."
        ),
    },
    {
        "num": 8,
        "name": "Flanker Arena",
        "type": "arcade",
        "desc_pl": (
            "Ignoruj otaczające strzałki, reaguj na środek.\n"
            "Zadanie Eriksena testuje selektywną uwagę\n"
            "i zdolność do ignorowania dystraktorów."
        ),
        "desc_en": (
            "Ignore surrounding arrows, react to the centre.\n"
            "The Eriksen Flanker tests selective attention\n"
            "and the ability to suppress distractors."
        ),
    },
    {
        "num": 9,
        "name": "Go/No-Go Guard",
        "type": "arcade",
        "desc_pl": (
            "Reaguj na zielony sygnał, hamuj na czerwony.\n"
            "Mierz czas reakcji i kontrolę impulsów -\n"
            "kluczowe zmienne w badaniach nad uwagą."
        ),
        "desc_en": (
            "React to green signals, stop for red ones.\n"
            "Measure reaction time and impulse control -\n"
            "key variables in attention and inhibition research."
        ),
    },
    {
        "num": 10,
        "name": "N-Back Memory Grid",
        "type": "arcade",
        "desc_pl": (
            "Czy ta figura pojawiała się N kroków temu?\n"
            "N-Back obciąża pamięć roboczą i testuje\n"
            "jej pojemność w czasie rzeczywistym."
        ),
        "desc_en": (
            "Did that shape appear N steps ago?\n"
            "N-Back loads working memory and tests\n"
            "its capacity in real time."
        ),
    },
    {
        "num": 11,
        "name": "Visual Search Lab",
        "type": "arcade",
        "desc_pl": (
            "Znajdź cel ukryty wśród dystraktorów.\n"
            "Czas przeszukiwania ujawnia strategie uwagi\n"
            "i efektywność wzrokowego filtrowania."
        ),
        "desc_en": (
            "Find the target hidden among distractors.\n"
            "Search time reveals attentional strategies\n"
            "and the efficiency of visual filtering."
        ),
    },
    {
        "num": 12,
        "name": "Cognitive Dashboard",
        "type": "lab",
        "desc_pl": (
            "Zestawienie Twoich wyników z wszystkich\n"
            "gier kognitywnych. Porównaj swój profil\n"
            "poznawczy z danymi referencyjnymi."
        ),
        "desc_en": (
            "A summary of your results across all\n"
            "cognitive games. Compare your cognitive\n"
            "profile against reference data."
        ),
    },
    # ── Module 3 ──
    {
        "num": 13,
        "name": "Distribution Playground",
        "type": "lab",
        "desc_pl": (
            "Zmień parametry, obserwuj jak zmienia się rozkład.\n"
            "Normalne, Poissona, t-Studenta - intuicyjnie\n"
            "zrozum kształty danych w psychologii."
        ),
        "desc_en": (
            "Change parameters, watch the distribution shift.\n"
            "Normal, Poisson, t-Student - build intuition\n"
            "for data shapes in psychology research."
        ),
    },
    {
        "num": 14,
        "name": "Correlation Trap",
        "type": "lab",
        "desc_pl": (
            "Korelacja to nie przyczynowość! Odkryj\n"
            "fałszywe zależności w danych i naucz się\n"
            "odróżniać związek statystyczny od przyczynowego."
        ),
        "desc_en": (
            "Correlation is not causation! Discover\n"
            "spurious relationships in data and learn to\n"
            "distinguish statistical from causal links."
        ),
    },
    {
        "num": 15,
        "name": "Hypothesis Arena",
        "type": "lab",
        "desc_pl": (
            "Testuj hipotezy na symulowanych danych.\n"
            "Poznaj p-value, poziom istotności i moc testu -\n"
            "filary wnioskowania statystycznego."
        ),
        "desc_en": (
            "Test hypotheses on simulated data.\n"
            "Learn p-values, significance levels and power -\n"
            "the pillars of statistical inference."
        ),
    },
    {
        "num": 16,
        "name": "Prediction Slider",
        "type": "lab",
        "desc_pl": (
            "Przesuń suwakiem i przewiduj wyniki.\n"
            "Odkryj, jak model liniowy minimalizuje błąd\n"
            "i kiedy prognoza zawodzi."
        ),
        "desc_en": (
            "Drag the slider and make predictions.\n"
            "See how a linear model minimises error\n"
            "and when predictions break down."
        ),
    },
    # ── Module 4 ──
    {
        "num": 17,
        "name": "Feature Hunter",
        "type": "arcade",
        "desc_pl": (
            "Które cechy najbardziej wpływają na predykcję?\n"
            "Odkryj ważność zmiennych przez eliminację\n"
            "i zbuduj intuicję feature selection."
        ),
        "desc_en": (
            "Which features most influence the prediction?\n"
            "Discover variable importance through elimination\n"
            "and build intuition for feature selection."
        ),
    },
    {
        "num": 18,
        "name": "Classifier Battle",
        "type": "arcade",
        "desc_pl": (
            "Wybierz klasyfikator, dostosuj hiperparametry.\n"
            "Porównaj SVM, las losowy i sieć neuronową\n"
            "na rzeczywistych danych psychologicznych."
        ),
        "desc_en": (
            "Pick a classifier, tune hyperparameters.\n"
            "Compare SVM, random forest and neural nets\n"
            "on real psychology data."
        ),
    },
    {
        "num": 19,
        "name": "Overfitting Monster",
        "type": "arcade",
        "desc_pl": (
            "Czy Twój model zapamiętał dane treningowe?\n"
            "Odkryj overfitting przez krzywą uczenia\n"
            "i regularyzację jako lekarstwo."
        ),
        "desc_en": (
            "Did your model memorise the training data?\n"
            "Discover overfitting through learning curves\n"
            "and regularisation as the cure."
        ),
    },
    {
        "num": 20,
        "name": "Anomaly Alert",
        "type": "arcade",
        "desc_pl": (
            "Wykryj anomalie w strumieniu danych.\n"
            "Poznaj algorytmy detekcji wartości odstających\n"
            "i zastosowania w analizie danych kognitywnych."
        ),
        "desc_en": (
            "Detect anomalies in a data stream.\n"
            "Learn outlier detection algorithms and their\n"
            "applications in cognitive data analysis."
        ),
    },
    # ── Module 5 ──
    {
        "num": 21,
        "name": "Text Tokenizer Lab",
        "type": "lab",
        "desc_pl": (
            "Jak komputer widzi tekst? Tokenizuj zdania,\n"
            "usuń stop words, stwórz bag-of-words -\n"
            "pierwsze kroki w NLP."
        ),
        "desc_en": (
            "How does a computer see text? Tokenise sentences,\n"
            "remove stop words, build a bag-of-words -\n"
            "first steps in NLP."
        ),
    },
    {
        "num": 22,
        "name": "Word Weight Factory",
        "type": "lab",
        "desc_pl": (
            "TF-IDF waży słowa według ważności.\n"
            "Odkryj, które słowa najlepiej opisują dokument\n"
            "w zbiorze tekstów psychologicznych."
        ),
        "desc_en": (
            "TF-IDF weights words by importance.\n"
            "Discover which words best characterise a document\n"
            "in a psychology text corpus."
        ),
    },
    {
        "num": 23,
        "name": "Emotion Classifier",
        "type": "lab",
        "desc_pl": (
            "Czy komputer rozpozna emocje w tekście?\n"
            "Wytrenuj i oceń klasyfikator uczuć\n"
            "na danych z opisów eksperymentów."
        ),
        "desc_en": (
            "Can a computer recognise emotion in text?\n"
            "Train and evaluate a sentiment classifier\n"
            "on data from experiment descriptions."
        ),
    },
    {
        "num": 24,
        "name": "Semantic Space Explorer",
        "type": "lab",
        "desc_pl": (
            "Zbadaj przestrzeń semantyczną słów.\n"
            "Odkryj jak word embeddings reprezentują\n"
            "znaczenie i relacje językowe."
        ),
        "desc_en": (
            "Explore the semantic space of words.\n"
            "See how word embeddings represent\n"
            "meaning and language relationships."
        ),
    },
    {
        "num": 25,
        "name": "Topic Detective",
        "type": "puzzle",
        "desc_pl": (
            "Jakie tematy kryją się w korpusie tekstów?\n"
            "Użyj LDA do odkrycia ukrytych tematów\n"
            "i zidentyfikuj kto o czym pisał."
        ),
        "desc_en": (
            "What topics hide in a text corpus?\n"
            "Use LDA to uncover latent topics\n"
            "and identify who wrote about what."
        ),
    },
    {
        "num": 26,
        "name": "Human vs Model",
        "type": "arcade",
        "desc_pl": (
            "Czy model językowy przechytrzy Ciebie?\n"
            "Porównaj swoje klasyfikacje z modelem\n"
            "i odkryj gdzie AI wygrywa, a gdzie przegrywa."
        ),
        "desc_en": (
            "Can a language model outsmart you?\n"
            "Compare your classifications against a model's\n"
            "and see where AI wins and where it fails."
        ),
    },
    # ── Module 6 ──
    {
        "num": 27,
        "name": "Social Network Simulator",
        "type": "lab",
        "desc_pl": (
            "Jak informacja rozprzestrzenia się w sieci?\n"
            "Symuluj model SIR na grafie społecznym\n"
            "i obserwuj dynamikę szerzenia się treści."
        ),
        "desc_en": (
            "How does information spread in a network?\n"
            "Simulate an SIR model on a social graph\n"
            "and watch the dynamics of content spread."
        ),
    },
    {
        "num": 28,
        "name": "Misinformation Spread",
        "type": "arcade",
        "desc_pl": (
            "Powstrzymaj fake newsy zanim się rozejdą!\n"
            "Decyduj co moderować w sieci społecznej -\n"
            "uczysz się o wirusowości dezinformacji."
        ),
        "desc_en": (
            "Stop fake news before they spread!\n"
            "Decide what to moderate in a social network -\n"
            "learn about the virality of misinformation."
        ),
    },
    {
        "num": 29,
        "name": "Recommendation Bubble",
        "type": "lab",
        "desc_pl": (
            "Czy algorytmy rekomendacji tworzą bańkę filtrującą?\n"
            "Symuluj personalizację treści i zmierz\n"
            "jak komora pogłosowa informacyjna się nasila."
        ),
        "desc_en": (
            "Do recommendation algorithms create filter bubbles?\n"
            "Simulate content personalisation and measure\n"
            "how information echo chambers intensify."
        ),
    },
    {
        "num": 30,
        "name": "Bias Blind Spot",
        "type": "puzzle",
        "desc_pl": (
            "Czy rozpoznasz bias w projekcie badania?\n"
            "Zidentyfikuj ukryte założenia i błędy metodologiczne\n"
            "w opisach eksperymentów naukowych."
        ),
        "desc_en": (
            "Can you spot bias in a research design?\n"
            "Identify hidden assumptions and methodological flaws\n"
            "in scientific experiment descriptions."
        ),
    },
    {
        "num": 32,
        "name": "The Architect's Trial",
        "type": "arcade",
        "desc_pl": (
            "Finalne wyzwanie: zaprojektuj własne badanie.\n"
            "Połącz wiedzę ze wszystkich modułów\n"
            "i obróń swój projekt przed krytykami."
        ),
        "desc_en": (
            "The final challenge: design your own study.\n"
            "Combine knowledge from all modules\n"
            "and defend your research design."
        ),
    },
    {
        "num": 31,
        "name": "You Were the Dataset",
        "type": "lab",
        "desc_pl": (
            "Przez cały kurs byłeś częścią datasetu.\n"
            "Przeanalizuj swoje własne dane kognitywne\n"
            "i napisz raport z badań nad sobą."
        ),
        "desc_en": (
            "Throughout the course you were part of the dataset.\n"
            "Analyse your own cognitive data collected\n"
            "and write a report on your own research."
        ),
    },
]

# ── Module structure ──────────────────────────────────────────────────────────
# (header_pl, header_en, start_idx_in_LESSON_DATA, count)
_MODULES: list[tuple[str, str, int, int]] = [
    ("Modul 1 · Dane i Podstawy", "Module 1 · Data Basics", 0, 5),
    ("Modul 2 · Eksperymenty Kognitywne", "Module 2 · Cognitive Experiments", 5, 6),
    ("Modul 3 · Statystyka", "Module 3 · Statistics", 11, 4),
    ("Modul 4 · Machine Learning", "Module 4 · Machine Learning", 15, 4),
    ("Modul 5 · Jezyk i NLP", "Module 5 · Language & NLP", 19, 6),
    ("Modul 6 · Sieci Etyka i Final", "Module 6 · Networks, Ethics & Finale", 25, 6),
]

# ── Virtual sidebar row list ───────────────────────────────────────────────────
# Each entry: (kind, param, y_offset_px, height_px)
#   kind="header" → param = module index (0-5)
#   kind="item"   → param = _LESSON_DATA index (0-30)
_H_MODULE_ROW = 32
_H_ITEM_ROW = 36

_VIRTUAL_ROWS: list[tuple[str, int, int, int]] = []
_vy = 0
for _mi, (_mpl, _men, _mstart, _mcount) in enumerate(_MODULES):
    _VIRTUAL_ROWS.append(("header", _mi, _vy, _H_MODULE_ROW))
    _vy += _H_MODULE_ROW
    for _li in range(_mstart, _mstart + _mcount):
        _VIRTUAL_ROWS.append(("item", _li, _vy, _H_ITEM_ROW))
        _vy += _H_ITEM_ROW
_VIRTUAL_H = _vy  # 1308

# Lesson numbers follow the course README. Lesson 5 is absent because lessons 04 and 05
# (Data Cleaning + Missing Values) are merged into a single game (entry 4, "Data Quality Lab").
# Compatibility shim: keep _LESSONS for any remaining references
_LESSONS = [(d["num"], d["name"]) for d in _LESSON_DATA]


_ITEM_COLOR = (160, 160, 160)


def _row_for_lesson(lesson_num: object) -> int:
    """Return the menu row showing *lesson_num*, or 0 when it is not in the menu."""
    for row, data in enumerate(_LESSON_DATA):
        if data["num"] == lesson_num:
            return row
    return 0


def _fit_text(font: pygame.font.Font, text: str, max_w: int) -> str:
    """Return *text*, or its longest prefix plus an ellipsis that fits in *max_w* pixels."""
    if font.size(text)[0] <= max_w:
        return text
    while text and font.size(text.rstrip() + "…")[0] > max_w:
        text = text[:-1]
    return text.rstrip() + "…"


class LessonMenuScene(Scene):
    def __init__(
        self, profile_manager: ProfileManager, strings: Strings, selected: int | None = None
    ) -> None:
        self._pm = profile_manager
        self._strings = strings
        profile = self._pm.load()
        if selected is None:
            selected = _row_for_lesson(profile.last_lesson_num)
        self._selected = selected
        self._hovered: int | None = None
        self._next: Scene | None = None
        self._done = False
        self._play_btn_rect: pygame.Rect | None = None
        self._teoria_btn_rect: pygame.Rect | None = None

        self._scrollbar = ScrollBar(
            total=_VIRTUAL_H,
            visible=_SIDEBAR_H,
            x=_SB_X,
            y=_TOPBAR_H,
            h=_SIDEBAR_H,
            width=_SB_TRACK_W,
        )
        # Scroll so that the initially selected item is vertically centred
        for kind, param, row_vy, _row_vh in _VIRTUAL_ROWS:
            if kind == "item" and param == selected:
                max_s = max(0, _VIRTUAL_H - _SIDEBAR_H)
                center = row_vy - (_SIDEBAR_H // 2)
                self._scrollbar.scroll_to(max(0, min(max_s, center)))
                break

        self._completed: set[int] = set(profile.completed_lessons)

        audio.play_music("menu")
        pygame.font.init()
        self._font_topbar_title = get_font_medium(28)
        self._font_topbar_sub = get_font(16)
        self._font_mod_header = get_font(13)
        self._font_item_num = get_font(14)
        self._font_item_name = get_font(18)
        self._font_panel_module = get_font(14)
        self._font_panel_badge = get_font(15)
        self._font_panel_title = get_font_medium(38)
        self._font_panel_desc = get_font(18)
        self._font_btn = get_font_medium(18)
        self._font_hintbar = get_font(14)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            self._handle_key(event)
        elif event.type == pygame.MOUSEMOTION:
            self._handle_mouse_motion(event)
        elif event.type == pygame.MOUSEWHEEL:
            self._scrollbar.handle_wheel(-event.y * _H_ITEM_ROW)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._handle_mouse_click(event)

    def _handle_key(self, event: pygame.event.Event) -> None:
        if event.key == pygame.K_ESCAPE:
            self._done = True
        elif event.key == pygame.K_UP:
            self._selected = max(0, self._selected - 1)
            self._ensure_visible()
            audio.play_sfx("navigate")
        elif event.key == pygame.K_DOWN:
            self._selected = min(len(_LESSON_DATA) - 1, self._selected + 1)
            self._ensure_visible()
            audio.play_sfx("navigate")
        elif event.key == pygame.K_RETURN:
            self._launch_selected_game()
        elif event.key == pygame.K_t:
            if self._teoria_available():
                lesson_num = _LESSON_DATA[self._selected]["num"]
                from cognitive_data_arcade.ui.lesson_reader import LessonReaderScene

                back = LessonMenuScene(self._pm, self._strings, self._selected)
                self._next = LessonReaderScene(
                    lesson_num,
                    self._strings,
                    back,
                    play_factory=self._game_factory_for(lesson_num),
                )
                self._done = True
        elif event.key == pygame.K_p:
            from cognitive_data_arcade.ui.profile_screen import ProfileScene

            back = LessonMenuScene(self._pm, self._strings, self._selected)
            self._next = ProfileScene(self._pm, self._strings, back)
            self._done = True
        elif event.key == pygame.K_l:
            new_lang = "en" if self._strings.language == "pl" else "pl"
            self._pm.set_language(new_lang)
            self._strings = get_strings(new_lang)
        elif event.key == pygame.K_a:
            from cognitive_data_arcade.ui.session_picker import SessionPickerScene

            sessions_dir = self._pm.paths.generated_data_dir / "reaction_time"
            self._next = SessionPickerScene(sessions_dir, self._strings, self._pm)
            self._done = True
        elif event.key == pygame.K_o:
            from cognitive_data_arcade.ui.options_scene import OptionsScene

            back = LessonMenuScene(self._pm, self._strings, self._selected)
            self._next = OptionsScene(self._pm, self._strings, back)
            self._done = True
        elif event.key == pygame.K_s:
            from cognitive_data_arcade.ui.syllabus_scene import SyllabusScene

            back = LessonMenuScene(self._pm, self._strings, self._selected)
            self._next = SyllabusScene(self._pm, self._strings, back)
            self._done = True
        elif event.key == pygame.K_d:
            self._next = self._make_daily_challenge()
            self._done = True
        elif event.key == pygame.K_z:
            self._launch_stroop_picker()

    def _handle_mouse_motion(self, event: pygame.event.Event) -> None:
        self._scrollbar.handle_mousemotion(event.pos, event.buttons)
        x, y = event.pos
        if 0 <= x < _SIDEBAR_W and _TOPBAR_H <= y < _TOPBAR_H + _SIDEBAR_H:
            self._hovered = self._lesson_idx_at(y)
        else:
            self._hovered = None

    def _handle_mouse_click(self, event: pygame.event.Event) -> None:
        x, y = event.pos
        if 0 <= x < _SIDEBAR_W and _TOPBAR_H <= y < _TOPBAR_H + _SIDEBAR_H:
            if self._scrollbar.handle_mousedown(event.pos):
                return
            vy = y - _TOPBAR_H + self._scrollbar.scroll
            for kind, param, row_vy, row_vh in _VIRTUAL_ROWS:
                if kind == "header" and row_vy <= vy < row_vy + row_vh:
                    from cognitive_data_arcade.ui.act_intro_scene import make_act_intro
                    from cognitive_data_arcade.ui.module_runner_scene import ModuleRunnerScene

                    self._pm.set_current_module(param)
                    _runner = ModuleRunnerScene(param, self._pm, self._strings)
                    self._next = make_act_intro(self._pm, param, self._strings, back_scene=_runner)
                    self._done = True
                    return
            idx = self._lesson_idx_at(y)
            if idx is not None:
                self._selected = idx
            return
        if self._play_btn_rect and self._play_btn_rect.collidepoint(x, y):
            audio.play_sfx("select")
            self._launch_selected_game()
        elif (
            self._teoria_btn_rect
            and self._teoria_btn_rect.collidepoint(x, y)
            and self._teoria_available()
        ):
            lesson_num = _LESSON_DATA[self._selected]["num"]
            from cognitive_data_arcade.ui.lesson_reader import LessonReaderScene

            back = LessonMenuScene(self._pm, self._strings, self._selected)
            self._next = LessonReaderScene(
                lesson_num,
                self._strings,
                back,
                play_factory=self._game_factory_for(lesson_num),
            )
            self._done = True

    def _lesson_idx_at(self, screen_y: int) -> int | None:
        vy = screen_y - _TOPBAR_H + self._scrollbar.scroll
        for kind, param, row_vy, row_vh in _VIRTUAL_ROWS:
            if kind == "item" and row_vy <= vy < row_vy + row_vh:
                return param
        return None

    def _ensure_visible(self) -> None:
        for kind, param, row_vy, row_vh in _VIRTUAL_ROWS:
            if kind == "item" and param == self._selected:
                scroll = self._scrollbar.scroll
                if row_vy < scroll:
                    self._scrollbar.scroll_to(row_vy)
                elif row_vy + row_vh > scroll + _SIDEBAR_H:
                    self._scrollbar.scroll_to(row_vy + row_vh - _SIDEBAR_H)
                break

    def _launch_selected_game(self) -> None:
        from cognitive_data_arcade.ui.game_launcher import game_factory_for_with_back

        audio.play_sfx("select")
        lesson_num = _LESSON_DATA[self._selected]["num"]
        back = LessonMenuScene(self._pm, self._strings, self._selected)
        scene = game_factory_for_with_back(lesson_num, self._pm, self._strings, back_scene=back)
        if scene is not None:
            self._next = scene
            self._done = True

    def _teoria_available(self) -> bool:
        from cognitive_data_arcade.engine.lesson_registry import lesson_available

        lesson_num = _LESSON_DATA[self._selected]["num"]
        return lesson_available(lesson_num)

    def _game_factory_for(self, lesson_num: int):
        from cognitive_data_arcade.ui.game_launcher import game_factory_for

        return game_factory_for(lesson_num, self._pm, self._strings)

    def _make_daily_challenge(self) -> Scene:
        from cognitive_data_arcade.engine.pause import GameInfo, PausableGame
        from cognitive_data_arcade.ui.daily_challenge_scene import DailyChallengeScene

        back = LessonMenuScene(self._pm, self._strings, self._selected)
        is_pl = self._strings.language == "pl"
        game_info = GameInfo(
            title=self._strings.daily_title,
            description_lines=[self._strings.daily_subtitle],
            key_bindings=[
                ("A/B/C/D", "wybierz odpowiedź" if is_pl else "select answer"),
                ("ENTER", "potwierdź" if is_pl else "confirm"),
                ("SPACJA", "dalej" if is_pl else "next"),
            ],
        )

        def _factory() -> Scene:
            return PausableGame(
                DailyChallengeScene(self._pm, self._strings, back),
                game_info,
                _factory,
                self._strings,
                self._pm,
            )

        return _factory()

    def _launch_stroop_picker(self) -> None:
        from cognitive_data_arcade.ui.stroop_session_picker import (
            StroopSessionPickerScene,
        )

        sessions_dir = self._pm.paths.generated_data_dir / "stroop"
        self._next = StroopSessionPickerScene(sessions_dir, self._strings, self._pm)
        self._done = True

    def update(self, dt_ms: float) -> None:
        pass

    def is_done(self) -> bool:
        return self._done

    def next_scene(self) -> Scene | None:
        return self._next

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(_C_BG)
        self._draw_topbar(surface)
        self._draw_sidebar(surface)
        self._draw_panel(surface)
        self._draw_hintbar(surface)

    def _draw_topbar(self, surface: pygame.Surface) -> None:
        pygame.draw.rect(surface, _C_BG, (0, 0, _W, _TOPBAR_H))
        pygame.draw.line(surface, _C_SURFACE, (0, _TOPBAR_H - 1), (_W, _TOPBAR_H - 1))

        title = self._font_topbar_title.render("Cognitive Data Arcade", True, _C_TEXT)
        ty = (_TOPBAR_H - title.get_height()) // 2
        surface.blit(title, (28, ty))

        sub = self._font_topbar_sub.render(self._strings.menu_topbar_subtitle, True, _C_TEXT_DARK)
        surface.blit(sub, (28 + title.get_width() + 14, ty + 2))

        badge_txt = self._font_topbar_sub.render(self._strings.menu_lang_badge, True, _C_TEXT_DARK)
        bw = badge_txt.get_width() + 18
        bh = badge_txt.get_height() + 8
        bx = _W - bw - 20
        by = (_TOPBAR_H - bh) // 2
        pygame.draw.rect(surface, _C_SURFACE, (bx, by, bw, bh), border_radius=4)
        pygame.draw.rect(surface, _C_SURFACE2, (bx, by, bw, bh), 1, border_radius=4)
        surface.blit(badge_txt, (bx + 9, by + 4))

        done_count = len(self._completed)
        prog_txt = self._font_topbar_sub.render(
            f"{done_count} / {len(_LESSON_DATA)}", True, _C_DONE if done_count > 0 else _C_TEXT_DARK
        )
        px = bx - prog_txt.get_width() - 20
        py = (_TOPBAR_H - prog_txt.get_height()) // 2
        surface.blit(prog_txt, (px, py))

        profile = self._pm.load()
        # Laid out right to left: language badge, progress, streak chip, continue hint.
        left_x = px
        if profile.streak_days > 0:
            streak_surf = self._font_topbar_sub.render(
                f"★ {profile.streak_days}d", True, colors.ACCENT_LIGHT
            )
            left_x = px - streak_surf.get_width() - 16
            surface.blit(streak_surf, (left_x, (_TOPBAR_H - streak_surf.get_height()) // 2))

        if profile.current_module_idx is not None:
            midx = profile.current_module_idx
            lang = self._strings.language
            mname = _MODULES[midx][0] if lang == "pl" else _MODULES[midx][1]
            hint_txt = f"Kontynuuj: {mname}" if lang == "pl" else f"Continue: {mname}"
            hint_surf = self._font_topbar_sub.render(hint_txt, True, _C_ACCENT)
            surface.blit(hint_surf, (left_x - hint_surf.get_width() - 24, py))

    def _draw_sidebar(self, surface: pygame.Surface) -> None:
        pygame.draw.rect(surface, _C_BG, (0, _TOPBAR_H, _SIDEBAR_W, _SIDEBAR_H))
        pygame.draw.line(
            surface,
            _C_SURFACE,
            (_SIDEBAR_W, _TOPBAR_H),
            (_SIDEBAR_W, _TOPBAR_H + _SIDEBAR_H - 1),
        )

        scroll_px = self._scrollbar.scroll

        for kind, param, vy, vh in _VIRTUAL_ROWS:
            sy = _TOPBAR_H + vy - scroll_px
            if sy + vh <= _TOPBAR_H or sy >= _TOPBAR_H + _SIDEBAR_H:
                continue

            if kind == "header":
                label = self._strings.menu_modules[param]
                if param > 0 and sy > _TOPBAR_H:
                    pygame.draw.line(surface, _C_SURFACE, (0, sy), (_SIDEBAR_W, sy))
                # Subtle permanent background to distinguish header from lesson rows
                pygame.draw.rect(surface, _C_SURFACE2, (0, sy, _SIDEBAR_W, vh))
                mx, my = display.mouse_pos()
                mvy = my - _TOPBAR_H + scroll_px
                if vy <= mvy < vy + vh:
                    pygame.draw.rect(surface, _C_ACCENT_BG, (0, sy, _SIDEBAR_W, vh))
                # Pill button signalling interactivity
                pill_lbl = "▶ Start"
                pill_surf = self._font_mod_header.render(pill_lbl, True, _C_TEXT)
                pill_px, pill_py = 10, 4
                pill_w = pill_surf.get_width() + pill_px * 2
                pill_h = pill_surf.get_height() + pill_py * 2
                pill_x = _SIDEBAR_W - pill_w - 12
                pill_y = sy + (vh - pill_h) // 2
                icon = (
                    load_badge_icon(_MODULE_BADGES[param], size=20)
                    if module_complete(param, self._completed)
                    else None
                )
                label_max = pill_x - 20 - 8 - (26 if icon else 0)
                label = _fit_text(self._font_mod_header, label, label_max)
                txt = self._font_mod_header.render(label, True, _C_TEXT_DIM)
                mid_y_h = sy + (vh - txt.get_height()) // 2
                surface.blit(txt, (20, mid_y_h))
                if icon:
                    ix = 20 + txt.get_width() + 6
                    surface.blit(icon, (ix, sy + (vh - 20) // 2))
                pygame.draw.rect(
                    surface, _C_ACCENT, (pill_x, pill_y, pill_w, pill_h), border_radius=4
                )
                surface.blit(pill_surf, (pill_x + pill_px, pill_y + pill_py))

            else:
                i = param
                d = _LESSON_DATA[i]
                is_active = i == self._selected
                is_hover = i == self._hovered

                if is_active:
                    pygame.draw.rect(surface, _C_ACCENT_BG, (0, sy, _SIDEBAR_W, vh))
                    pygame.draw.rect(surface, _C_ACCENT, (0, sy, 3, vh))
                elif is_hover:
                    pygame.draw.rect(surface, _C_HOVER_BG, (0, sy, _SIDEBAR_W, vh))

                num_color = _C_ACCENT if is_active else _C_TEXT_XDARK
                name_color = (
                    _C_TEXT if is_active else (_C_TEXT_DIM if not is_hover else (110, 120, 160))
                )

                num_surf = self._font_item_num.render(f"{i + 1:02d}", True, num_color)
                name_surf = self._font_item_name.render(d["name"], True, name_color)
                mid_y = sy + vh // 2

                surface.blit(num_surf, (20, mid_y - num_surf.get_height() // 2))
                surface.blit(name_surf, (48, mid_y - name_surf.get_height() // 2))

                lesson_num = d["num"]
                if lesson_num in self._completed:
                    pygame.draw.circle(surface, _C_DONE, (_SIDEBAR_W - 16, mid_y), 5)
                else:
                    dot_color = _TYPE_COLORS[d["type"]]
                    pygame.draw.circle(surface, dot_color, (_SIDEBAR_W - 16, mid_y), 4)

        self._scrollbar.draw(surface)

    def _draw_panel(self, surface: pygame.Surface) -> None:
        pygame.draw.rect(surface, _C_BG, (_PANEL_X, _TOPBAR_H, _PANEL_W, _SIDEBAR_H))

        d = _LESSON_DATA[self._selected]
        lang = self._strings.language

        mod_label = ""
        for mi, (_m_pl, _m_en, start, count) in enumerate(_MODULES):
            if start <= self._selected < start + count:
                mod_label = self._strings.menu_modules[mi]
                break

        x0 = _PANEL_X + 36
        y = _TOPBAR_H + max(20, (_SIDEBAR_H - 200) // 2)

        mod_surf = self._font_panel_module.render(mod_label, True, _C_TEXT_DARK)
        surface.blit(mod_surf, (x0, y))
        y += mod_surf.get_height() + 10

        lesson_label = f"{self._strings.menu_lesson_prefix} {self._selected + 1}"
        bl_surf = self._font_panel_badge.render(lesson_label, True, _C_TEXT_DARK)
        bw = bl_surf.get_width() + 18
        bh = bl_surf.get_height() + 8
        pygame.draw.rect(surface, _C_SURFACE, (x0, y, bw, bh), border_radius=4)
        pygame.draw.rect(surface, _C_SURFACE2, (x0, y, bw, bh), 1, border_radius=4)
        surface.blit(bl_surf, (x0 + 9, y + 4))

        tx = x0 + bw + 8
        panel_dot_color = _C_DONE if d["num"] in self._completed else _TYPE_COLORS[d["type"]]
        pygame.draw.circle(surface, panel_dot_color, (tx + 5, y + bh // 2), 5)
        type_surf = self._font_panel_badge.render(d["type"], True, _C_ACCENT_LIGHT)
        surface.blit(type_surf, (tx + 14, y + 4))
        y += bh + 16

        title_surf = self._font_panel_title.render(d["name"], True, _C_TEXT)
        surface.blit(title_surf, (x0, y))
        y += title_surf.get_height() + 14

        desc = d["desc_pl"] if lang == "pl" else d["desc_en"]
        for line in desc.split("\n"):
            line_surf = self._font_panel_desc.render(line, True, _C_TEXT_DIM)
            surface.blit(line_surf, (x0, y))
            y += line_surf.get_height() + 3
        y += 14

        self._play_btn_rect = self._draw_panel_button(
            surface, x0, y, self._strings.label_play_game, primary=True
        )
        teoria_ok = self._teoria_available()
        self._teoria_btn_rect = self._draw_panel_button(
            surface,
            x0 + self._play_btn_rect.width + 10,
            y,
            self._strings.label_theory_lesson,
            primary=False,
            disabled=not teoria_ok,
        )

    def _draw_panel_button(
        self,
        surface: pygame.Surface,
        x: int,
        y: int,
        label: str,
        primary: bool,
        disabled: bool = False,
    ) -> pygame.Rect:
        txt_color = (
            _C_TEXT
            if primary and not disabled
            else _C_ACCENT_LIGHT
            if not disabled
            else _C_TEXT_DARK
        )
        txt = self._font_btn.render(label, True, txt_color)
        w = txt.get_width() + 44
        h = 40
        rect = pygame.Rect(x, y, w, h)
        bg = _C_ACCENT if primary and not disabled else _C_SURFACE
        pygame.draw.rect(surface, bg, rect, border_radius=6)
        if not primary:
            pygame.draw.rect(surface, _C_SURFACE2, rect, 1, border_radius=6)
        surface.blit(txt, (x + 22, y + (h - txt.get_height()) // 2))
        return rect

    def _draw_hintbar(self, surface: pygame.Surface) -> None:
        by = _H - _HINTBAR_H
        pygame.draw.rect(surface, _C_BG, (0, by, _W, _HINTBAR_H))
        pygame.draw.line(surface, _C_SURFACE, (0, by), (_W, by))
        x = 20
        for item in self._strings.menu_hintbar_items:
            surf = self._font_hintbar.render(item, True, _C_TEXT_XDARK)
            surface.blit(surf, (x, by + (_HINTBAR_H - surf.get_height()) // 2))
            x += surf.get_width() + 20
