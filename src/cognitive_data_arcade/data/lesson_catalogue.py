"""The course catalogue: lessons, modules and the numbers students see.

This module is the single source of every lesson name, description and displayed
lesson number. Internal lesson numbers (``Lesson.num``) key the game registry, the
lesson content modules and the saved progress; they never change. Students see
``Lesson.display_num``, the position in course order (1-31).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

LessonType = Literal["arcade", "lab", "puzzle"]


@dataclass(frozen=True)
class Lesson:
    num: int
    display_num: int
    name: str
    type: LessonType
    module_idx: int
    desc_pl: str
    desc_en: str
    goals_pl: tuple[str, ...] = ()
    goals_en: tuple[str, ...] = ()

    def desc(self, lang: str) -> str:
        return self.desc_pl if lang == "pl" else self.desc_en

    def goals(self, lang: str) -> tuple[str, ...]:
        """The lesson's "what you'll learn" goals in *lang* (Polish for "pl")."""
        return self.goals_pl if lang == "pl" else self.goals_en


@dataclass(frozen=True)
class Module:
    idx: int
    name_pl: str
    name_en: str
    lessons: tuple[Lesson, ...]

    def name(self, lang: str) -> str:
        return self.name_pl if lang == "pl" else self.name_en

    def title(self, lang: str) -> str:
        prefix = "Moduł" if lang == "pl" else "Module"
        return f"{prefix} {self.idx + 1} · {self.name(lang)}"


# (name_pl, name_en) per module, in course order.
_MODULE_NAMES: tuple[tuple[str, str], ...] = (
    ("Dane i podstawy", "Data basics"),
    ("Eksperymenty kognitywne", "Cognitive experiments"),
    ("Statystyka", "Statistics"),
    ("Machine learning", "Machine learning"),
    ("Język i NLP", "Language & NLP"),
    ("Sieci, etyka i finał", "Networks, ethics & finale"),
)

# (num, name, type, desc_pl, desc_en) per module, in course order.
_COURSE: tuple[tuple[tuple[int, str, LessonType, str, str], ...], ...] = (
    # ── Module 1 ──
    (
        (
            1,
            "Big Data in Cognitive Science",
            "lab",
            (
                "Skąd pochodzi big data w nauce kognitywnej?\n"
                "Odkryj, jak dane z tysięcy uczestników\n"
                "rozkładają się i co nam o nich mówią."
            ),
            (
                "Where does cognitive big data come from?\n"
                "Explore how data from thousands of participants\n"
                "distributes and what patterns it reveals."
            ),
        ),
        (
            2,
            "Reaction Time Lab",
            "arcade",
            (
                "Jak szybko reagujesz na bodziec wizualny?\n"
                "Naciśnij Spację, gdy zaświeci kółko — mierzysz\n"
                "czas reakcji, kluczową zmienną w badaniach."
            ),
            (
                "How fast do you react to a visual stimulus?\n"
                "Press Space when the circle lights up and measure\n"
                "reaction time, a key variable in research."
            ),
        ),
        (
            3,
            "Event Log Detective",
            "puzzle",
            (
                "Detektyw danych: zbadaj zdarzenia w logu\n"
                "eksperymentu i wykryj co poszło nie tak.\n"
                "Poznaj formaty danych w psychologii."
            ),
            (
                "Data detective: investigate events in an\n"
                "experiment log and find what went wrong.\n"
                "Learn data formats used in psychology research."
            ),
        ),
        (
            4,
            "Data Quality Lab",
            "lab",
            (
                "Czy Twoje dane są gotowe do analizy?\n"
                "Wykryj błędy, wartości odstające i braki\n"
                "w surowym zbiorze danych z eksperymentu."
            ),
            (
                "Are your data ready for analysis?\n"
                "Detect errors, outliers and missing values\n"
                "in a raw dataset from a psychology experiment."
            ),
        ),
        (
            6,
            "EDA Sandbox",
            "lab",
            (
                "Zanim uruchomisz model — poznaj swoje dane.\n"
                "Eksploruj rozkłady, korelacje i wzorce\n"
                "w interaktywnej piaskownicy EDA."
            ),
            (
                "Before running a model — understand your data.\n"
                "Explore distributions, correlations and patterns\n"
                "in an interactive EDA sandbox."
            ),
        ),
    ),
    # ── Module 2 ──
    (
        (
            7,
            "Stroop Challenge",
            "arcade",
            (
                "Nazwij kolor tuszu — nie słowo!\n"
                "Efekt Stroopa mierzy konflikt poznawczy\n"
                "między automatycznym czytaniem a uwagą."
            ),
            (
                "Name the ink colour — not the word!\n"
                "The Stroop effect measures cognitive conflict\n"
                "between automatic reading and attention."
            ),
        ),
        (
            8,
            "Flanker Arena",
            "arcade",
            (
                "Ignoruj otaczające strzałki, reaguj na środek.\n"
                "Zadanie Eriksena testuje selektywną uwagę\n"
                "i zdolność do ignorowania dystraktorów."
            ),
            (
                "Ignore surrounding arrows, react to the centre.\n"
                "The Eriksen Flanker tests selective attention\n"
                "and the ability to suppress distractors."
            ),
        ),
        (
            9,
            "Go/No-Go Guard",
            "arcade",
            (
                "Reaguj na zielony sygnał, hamuj na czerwony.\n"
                "Mierz czas reakcji i kontrolę impulsów —\n"
                "kluczowe zmienne w badaniach nad uwagą."
            ),
            (
                "React to green signals, stop for red ones.\n"
                "Measure reaction time and impulse control —\n"
                "key variables in attention and inhibition research."
            ),
        ),
        (
            10,
            "N-Back Memory Grid",
            "arcade",
            (
                "Czy ta figura pojawiała się N kroków temu?\n"
                "N-Back obciąża pamięć roboczą i testuje\n"
                "jej pojemność w czasie rzeczywistym."
            ),
            (
                "Did that shape appear N steps ago?\n"
                "N-Back loads working memory and tests\n"
                "its capacity in real time."
            ),
        ),
        (
            11,
            "Visual Search Lab",
            "arcade",
            (
                "Znajdź cel ukryty wśród dystraktorów.\n"
                "Czas przeszukiwania ujawnia strategie uwagi\n"
                "i efektywność wzrokowego filtrowania."
            ),
            (
                "Find the target hidden among distractors.\n"
                "Search time reveals attentional strategies\n"
                "and the efficiency of visual filtering."
            ),
        ),
        (
            12,
            "Cognitive Dashboard",
            "lab",
            (
                "Zestawienie Twoich wyników z wszystkich\n"
                "gier kognitywnych. Porównaj swój profil\n"
                "poznawczy z danymi referencyjnymi."
            ),
            (
                "A summary of your results across all\n"
                "cognitive games. Compare your cognitive\n"
                "profile against reference data."
            ),
        ),
    ),
    # ── Module 3 ──
    (
        (
            13,
            "Distribution Playground",
            "lab",
            (
                "Zmień parametry, obserwuj jak zmienia się rozkład.\n"
                "Normalne, Poissona, t-Studenta — intuicyjnie\n"
                "zrozum kształty danych w psychologii."
            ),
            (
                "Change parameters, watch the distribution shift.\n"
                "Normal, Poisson, t-Student — build intuition\n"
                "for data shapes in psychology research."
            ),
        ),
        (
            14,
            "Correlation Trap",
            "lab",
            (
                "Korelacja to nie przyczynowość! Odkryj\n"
                "fałszywe zależności w danych i naucz się\n"
                "odróżniać związek statystyczny od przyczynowego."
            ),
            (
                "Correlation is not causation! Discover\n"
                "spurious relationships in data and learn to\n"
                "distinguish statistical from causal links."
            ),
        ),
        (
            15,
            "Hypothesis Arena",
            "lab",
            (
                "Testuj hipotezy na symulowanych danych.\n"
                "Poznaj p-value, poziom istotności i moc testu —\n"
                "filary wnioskowania statystycznego."
            ),
            (
                "Test hypotheses on simulated data.\n"
                "Learn p-values, significance levels and power —\n"
                "the pillars of statistical inference."
            ),
        ),
        (
            16,
            "Prediction Slider",
            "lab",
            (
                "Przesuń suwakiem i przewiduj wyniki.\n"
                "Odkryj, jak model liniowy minimalizuje błąd\n"
                "i kiedy prognoza zawodzi."
            ),
            (
                "Drag the slider and make predictions.\n"
                "See how a linear model minimises error\n"
                "and when predictions break down."
            ),
        ),
    ),
    # ── Module 4 ──
    (
        (
            17,
            "Feature Hunter",
            "arcade",
            (
                "Które cechy najbardziej wpływają na predykcję?\n"
                "Odkryj ważność zmiennych przez eliminację\n"
                "i zbuduj intuicję feature selection."
            ),
            (
                "Which features most influence the prediction?\n"
                "Discover variable importance through elimination\n"
                "and build intuition for feature selection."
            ),
        ),
        (
            18,
            "Classifier Battle",
            "arcade",
            (
                "Wybierz klasyfikator, dostosuj hiperparametry.\n"
                "Porównaj SVM, las losowy i sieć neuronową\n"
                "na rzeczywistych danych psychologicznych."
            ),
            (
                "Pick a classifier, tune hyperparameters.\n"
                "Compare SVM, random forest and neural nets\n"
                "on real psychology data."
            ),
        ),
        (
            19,
            "Overfitting Monster",
            "arcade",
            (
                "Czy Twój model zapamiętał dane treningowe?\n"
                "Odkryj overfitting przez krzywą uczenia\n"
                "i regularyzację jako lekarstwo."
            ),
            (
                "Did your model memorise the training data?\n"
                "Discover overfitting through learning curves\n"
                "and regularisation as the cure."
            ),
        ),
        (
            20,
            "Anomaly Alert",
            "arcade",
            (
                "Wykryj anomalie w strumieniu danych.\n"
                "Poznaj algorytmy detekcji wartości odstających\n"
                "i zastosowania w analizie danych kognitywnych."
            ),
            (
                "Detect anomalies in a data stream.\n"
                "Learn outlier detection algorithms and their\n"
                "applications in cognitive data analysis."
            ),
        ),
    ),
    # ── Module 5 ──
    (
        (
            21,
            "Text Tokenizer Lab",
            "lab",
            (
                "Jak komputer widzi tekst? Tokenizuj zdania,\n"
                "usuń stop words, stwórz bag-of-words —\n"
                "pierwsze kroki w NLP."
            ),
            (
                "How does a computer see text? Tokenise sentences,\n"
                "remove stop words, build a bag-of-words —\n"
                "first steps in NLP."
            ),
        ),
        (
            22,
            "Word Weight Factory",
            "lab",
            (
                "TF-IDF waży słowa według ważności.\n"
                "Odkryj, które słowa najlepiej opisują dokument\n"
                "w zbiorze tekstów psychologicznych."
            ),
            (
                "TF-IDF weights words by importance.\n"
                "Discover which words best characterise a document\n"
                "in a psychology text corpus."
            ),
        ),
        (
            23,
            "Emotion Classifier",
            "lab",
            (
                "Czy komputer rozpozna emocje w tekście?\n"
                "Wytrenuj i oceń klasyfikator uczuć\n"
                "na danych z opisów eksperymentów."
            ),
            (
                "Can a computer recognise emotion in text?\n"
                "Train and evaluate a sentiment classifier\n"
                "on data from experiment descriptions."
            ),
        ),
        (
            24,
            "Semantic Space Explorer",
            "lab",
            (
                "Zbadaj przestrzeń semantyczną słów.\n"
                "Odkryj jak word embeddings reprezentują\n"
                "znaczenie i relacje językowe."
            ),
            (
                "Explore the semantic space of words.\n"
                "See how word embeddings represent\n"
                "meaning and language relationships."
            ),
        ),
        (
            25,
            "Topic Detective",
            "puzzle",
            (
                "Jakie tematy kryją się w korpusie tekstów?\n"
                "Użyj LDA do odkrycia ukrytych tematów\n"
                "i zidentyfikuj kto o czym pisał."
            ),
            (
                "What topics hide in a text corpus?\n"
                "Use LDA to uncover latent topics\n"
                "and identify who wrote about what."
            ),
        ),
        (
            26,
            "Human vs Model",
            "arcade",
            (
                "Czy model językowy przechytrzy Ciebie?\n"
                "Porównaj swoje klasyfikacje z modelem\n"
                "i odkryj gdzie AI wygrywa, a gdzie przegrywa."
            ),
            (
                "Can a language model outsmart you?\n"
                "Compare your classifications against a model's\n"
                "and see where AI wins and where it fails."
            ),
        ),
    ),
    # ── Module 6 ──
    (
        (
            27,
            "Social Network Simulator",
            "lab",
            (
                "Jak informacja rozprzestrzenia się w sieci?\n"
                "Symuluj model SIR na grafie społecznym\n"
                "i obserwuj dynamikę szerzenia się treści."
            ),
            (
                "How does information spread in a network?\n"
                "Simulate an SIR model on a social graph\n"
                "and watch the dynamics of content spread."
            ),
        ),
        (
            28,
            "Misinformation Spread",
            "arcade",
            (
                "Powstrzymaj fake newsy zanim się rozejdą!\n"
                "Decyduj co moderować w sieci społecznej —\n"
                "uczysz się o wirusowości dezinformacji."
            ),
            (
                "Stop fake news before they spread!\n"
                "Decide what to moderate in a social network —\n"
                "learn about the virality of misinformation."
            ),
        ),
        (
            29,
            "Recommendation Bubble",
            "lab",
            (
                "Czy algorytmy rekomendacji tworzą bańkę filtrującą?\n"
                "Symuluj personalizację treści i zmierz\n"
                "jak komora pogłosowa informacyjna się nasila."
            ),
            (
                "Do recommendation algorithms create filter bubbles?\n"
                "Simulate content personalisation and measure\n"
                "how information echo chambers intensify."
            ),
        ),
        (
            30,
            "Bias Blind Spot",
            "puzzle",
            (
                "Czy rozpoznasz bias w projekcie badania?\n"
                "Zidentyfikuj ukryte założenia i błędy metodologiczne\n"
                "w opisach eksperymentów naukowych."
            ),
            (
                "Can you spot bias in a research design?\n"
                "Identify hidden assumptions and methodological flaws\n"
                "in scientific experiment descriptions."
            ),
        ),
        (
            32,
            "The Architect's Trial",
            "arcade",
            (
                "Finalne wyzwanie: zaprojektuj własne badanie.\n"
                "Połącz wiedzę ze wszystkich modułów\n"
                "i obróń swój projekt przed krytykami."
            ),
            (
                "The final challenge: design your own study.\n"
                "Combine knowledge from all modules\n"
                "and defend your research design."
            ),
        ),
        (
            31,
            "You Were the Dataset",
            "lab",
            (
                "Przez cały kurs byłeś częścią datasetu.\n"
                "Przeanalizuj swoje własne dane kognitywne\n"
                "i napisz raport z badań nad sobą."
            ),
            (
                "Throughout the course you were part of the dataset.\n"
                "Analyse your own cognitive data collected\n"
                "and write a report on your own research."
            ),
        ),
    ),
)


# Three student-facing learning goals per lesson, keyed by internal lesson number:
# (Polish goals, English goals). Each goal is an infinitive phrase with no final period,
# shown under "Czego się nauczysz" / "What you'll learn" and, after the game, under
# "Sprawdź się" / "Check that you can".
_GOALS: dict[int, tuple[tuple[str, str, str], tuple[str, str, str]]] = {
    # ── Module 1 ──
    1: (
        (
            "Rozpoznawać trzy cechy big data: ilość, szybkość i różnorodność danych",
            "Czytać sieć pojęć, w której węzły to idee, a krawędzie to ich powiązania",
            "Rozumieć, dlaczego duża ilość danych zmienia metody analizy",
        ),
        (
            "Recognise the three Vs of big data: volume, velocity and variety",
            "Read a concept network: nodes are ideas, edges link related ones",
            "Understand why large amounts of data change how we analyse them",
        ),
    ),
    2: (
        (
            "Mierzyć własny czas reakcji i rozumieć, z jakich etapów się składa",
            "Wyjaśniać, dlaczego dla czasów reakcji mediana jest lepsza niż średnia",
            "Odczytywać z histogramu kształt rozkładu i wartości odstające",
        ),
        (
            "Measure your own reaction time and understand the stages it is made of",
            "Explain why the median beats the mean for reaction times",
            "Read a histogram's shape and spot the outliers in it",
        ),
    ),
    3: (
        (
            "Rozumieć, co zapisuje log zdarzeń i po co jest każda jego kolumna",
            "Dobierać format danych (CSV, JSON, HDF5) do potrzeb badania",
            "Przewidywać, jak decyzje o zapisie danych wpływają na późniejszą analizę",
        ),
        (
            "Understand what an event log records and what each column is for",
            "Choose a data format (CSV, JSON, HDF5) that suits a study",
            "Foresee how choices about saving data affect the later analysis",
        ),
    ),
    4: (
        (
            "Rozpoznawać typowe błędy w danych: duplikaty, wartości niemożliwe, braki",
            "Stosować kryteria wykluczenia prób, np. odpowiedzi szybszych niż 100 ms",
            "Decydować, co zrobić z błędnym wierszem, i zapisywać powód tej decyzji",
        ),
        (
            "Spot typical data errors: duplicates, impossible values, gaps",
            "Apply trial exclusion rules, e.g. responses faster than 100 ms",
            "Decide what to do with a faulty row and record why",
        ),
    ),
    6: (
        (
            "Rozumieć, po co przegląda się dane, zanim testuje się hipotezy",
            "Opisywać rozkład medianą, rozrzutem i wykresem, a nie samą średnią",
            "Sprawdzać, jak liczba prób, wielkość efektu i szum zmieniają wynik",
        ),
        (
            "Understand why you explore data before testing hypotheses",
            "Describe a distribution with its median, spread and a plot",
            "See how sample size, effect size and noise change the result",
        ),
    ),
    # ── Module 2 ──
    7: (
        (
            "Wyjaśniać, dlaczego czytanie słowa spowalnia nazywanie koloru tuszu",
            "Liczyć efekt Stroopa jako różnicę czasów reakcji między warunkami",
            "Rozumieć, jak test Stroopa pomaga badać kontrolę poznawczą",
        ),
        (
            "Explain why reading the word slows down naming the ink colour",
            "Compute the Stroop effect as a reaction-time gap between conditions",
            "Understand how the Stroop test helps study cognitive control",
        ),
    ),
    8: (
        (
            "Wyjaśniać, jak sąsiednie bodźce utrudniają skupienie uwagi na celu",
            "Liczyć efekt flankera: różnicę czasów dla prób zgodnych i niezgodnych",
            "Porównywać, jak presja czasu zmienia szybkość i trafność odpowiedzi",
        ),
        (
            "Explain how nearby stimuli get in the way of focusing on the target",
            "Compute the flanker effect: congruent versus incongruent times",
            "Compare how time pressure trades speed against accuracy",
        ),
    ),
    9: (
        (
            "Rozumieć, czym jest hamowanie odpowiedzi i dlaczego bywa trudne",
            "Odróżniać fałszywe alarmy od pominięć i wiedzieć, o czym świadczą",
            "Odczytywać wskaźnik d-prime, który oddziela czułość od strategii odpowiedzi",
        ),
        (
            "Understand response inhibition and why stopping yourself is hard",
            "Tell false alarms from misses and what each one reveals",
            "Read d-prime, which separates sensitivity from response strategy",
        ),
    ),
    10: (
        (
            "Rozumieć, czym jest pamięć robocza i dlaczego ma ograniczoną pojemność",
            "Sprawdzać, jak przybywa błędów, gdy rośnie N",
            "Krytycznie oceniać obietnice, że trening N-Back podnosi inteligencję",
        ),
        (
            "Understand working memory and why its capacity is limited",
            "See how errors pile up as N grows",
            "Judge critically the claim that N-Back training raises intelligence",
        ),
    ),
    11: (
        (
            "Odróżniać przeszukiwanie cechowe (pop-out) od przeszukiwania złożonego",
            "Sprawdzać, jak liczba elementów wpływa na czas szukania celu",
            "Rozumieć, jak teoria integracji cech tłumaczy oba wzorce wyników",
        ),
        (
            "Tell feature search (pop-out) from conjunction search",
            "See how the number of items affects the time to find the target",
            "Understand how feature integration theory explains both patterns",
        ),
    ),
    12: (
        (
            "Rozumieć, że każde zadanie poznawcze mierzy inną zdolność umysłu",
            "Porównywać wyniki kilku zadań na jednym profilu poznawczym",
            "Traktować prosty czas reakcji jako punkt odniesienia dla innych zadań",
        ),
        (
            "Understand that each cognitive task measures a different ability",
            "Compare results from several tasks on one cognitive profile",
            "Use simple reaction time as the baseline for the other tasks",
        ),
    ),
    # ── Module 3 ──
    13: (
        (
            "Rozumieć, czym jest rozkład i jak pokazuje częstość różnych wartości",
            "Odróżniać rozkład normalny, jednostajny i Ex-Gaussian po kształcie",
            "Wyjaśniać, dlaczego czasy reakcji mają długi prawy ogon",
        ),
        (
            "Understand what a distribution is and how it shows how often values occur",
            "Tell normal, uniform and Ex-Gaussian distributions apart by shape",
            "Explain why reaction times have a long right tail",
        ),
    ),
    14: (
        (
            "Odczytywać siłę i kierunek korelacji z wykresu punktowego",
            "Odróżniać związek statystyczny od przyczynowego",
            "Rozpoznawać, kiedy ukryta trzecia zmienna tworzy pozorną zależność",
        ),
        (
            "Read the strength and direction of a correlation from a scatter plot",
            "Tell a statistical link from a causal one",
            "Spot when a hidden third variable creates a spurious link",
        ),
    ),
    15: (
        (
            "Rozumieć, co naprawdę mówi wartość p, a czego nie mówi",
            "Odróżniać istotność statystyczną od wielkości efektu (Cohen's d)",
            "Planować liczbę uczestników tak, by badanie miało wystarczającą moc",
        ),
        (
            "Understand what a p-value really tells you, and what it does not",
            "Tell statistical significance from effect size (Cohen's d)",
            "Plan the sample size so a study has enough statistical power",
        ),
    ),
    16: (
        (
            "Przewidywać wartości y z linii regresji dopasowanej do danych",
            "Odczytywać R² i reszty, by ocenić, jak dobrze model pasuje do danych",
            "Sprawdzać, jak jedna wartość odstająca może przesunąć całą linię",
        ),
        (
            "Predict y values from a regression line fitted to the data",
            "Read R² and the residuals to judge how well a model fits",
            "See how a single outlier can shift the whole line",
        ),
    ),
    # ── Module 4 ──
    17: (
        (
            "Odróżniać cechy przydatne dla modelu od cech, które są tylko szumem",
            "Oceniać cechę po trendzie na wykresie punktowym i po wartości r",
            "Rozumieć, dlaczego więcej cech nie zawsze daje lepszy model",
        ),
        (
            "Tell features that help a model from features that are just noise",
            "Judge a feature by the trend on its scatter plot and its r value",
            "Understand why more features do not always make a better model",
        ),
    ),
    18: (
        (
            "Rozumieć, czym jest klasyfikator i jego granica decyzyjna",
            "Porównywać regresję logistyczną, KNN i drzewo decyzyjne",
            "Rozpoznawać, kiedy prosta linia nie wystarcza do rozdzielenia klas",
        ),
        (
            "Understand what a classifier and its decision boundary are",
            "Compare logistic regression, KNN and a decision tree",
            "Recognise when a straight line cannot separate the classes",
        ),
    ),
    19: (
        (
            "Rozpoznawać przeuczenie: model zapamiętuje dane, zamiast się uczyć",
            "Porównywać dokładność na treningu i teście, by ocenić generalizację",
            "Dobierać złożoność modelu (k w KNN) tak, by działał na nowych danych",
        ),
        (
            "Recognise overfitting: a model that memorises instead of learning",
            "Compare training and test accuracy to judge generalisation",
            "Choose model complexity (k in KNN) so it works on new data",
        ),
    ),
    20: (
        (
            "Rozumieć, czym jest anomalia i dlaczego bywa błędem albo odkryciem",
            "Stosować proste reguły wykrywania anomalii, np. 3σ od średniej",
            "Wyszukiwać nietypowe punkty, pamiętając o koszcie fałszywych alarmów",
        ),
        (
            "Understand what an anomaly is and why it can be an error or a discovery",
            "Apply simple anomaly rules, such as 3σ from the mean",
            "Find odd points while keeping the cost of false alarms in mind",
        ),
    ),
    # ── Module 5 ──
    21: (
        (
            "Dzielić tekst na tokeny i rozumieć, po co jest normalizacja",
            "Wyjaśniać, po co usuwa się stop words i co wnoszą n-gramy",
            "Odczytywać częstości słów i rozpoznawać w nich prawo Zipfa",
        ),
        (
            "Split text into tokens and see why normalisation matters",
            "Explain why stop words are removed and what n-grams add",
            "Read word frequencies and recognise Zipf's law in them",
        ),
    ),
    22: (
        (
            "Rozumieć, jak tekst zamienia się w wektor liczb (bag of words)",
            "Wyjaśniać, dlaczego TF-IDF wyróżnia słowa typowe dla jednego dokumentu",
            "Sprawdzać, jak wstępne przetwarzanie tekstu zmienia wynik",
        ),
        (
            "Understand how text becomes a vector of numbers (bag of words)",
            "Explain why TF-IDF highlights words typical of one document",
            "See how text preprocessing changes the result",
        ),
    ),
    23: (
        (
            "Oceniać zdania tak jak klasyfikator leksykonowy: sumując wagi słów",
            "Rozpoznawać pułapki słownika: negację, ironię i intensywność",
            "Rozumieć, dlaczego modele uczące się z kontekstu radzą sobie lepiej",
        ),
        (
            "Score sentences the way a lexicon classifier does: by adding word weights",
            "Spot a lexicon's traps: negation, irony and intensity",
            "Understand why models that learn from context do better",
        ),
    ),
    24: (
        (
            "Rozumieć, że słowa można zapisać jako punkty w przestrzeni znaczeń",
            "Odczytywać podobieństwo słów z odległości i klastrów na mapie",
            "Rozwiązywać analogie wektorowe i rozumieć, skąd biorą się w nich uprzedzenia",
        ),
        (
            "Understand that words can be points in a space of meaning",
            "Read word similarity from distances and clusters on the map",
            "Solve vector analogies and see where their biases come from",
        ),
    ),
    25: (
        (
            "Rozumieć, jak LDA znajduje ukryte tematy bez żadnych etykiet",
            "Rozpoznawać temat po jego najczęstszych słowach",
            "Odczytywać dokument jako mieszaninę kilku tematów naraz",
        ),
        (
            "Understand how LDA finds hidden topics without any labels",
            "Recognise a topic from its most frequent words",
            "Read a document as a mixture of several topics at once",
        ),
    ),
    26: (
        (
            "Rozumieć, że model językowy przewiduje słowa na podstawie statystyki",
            "Rozpoznawać przypadki, w których model się myli: negację i sarkazm",
            "Porównywać ludzkie i maszynowe odpowiedzi w trzech zadaniach językowych",
        ),
        (
            "Understand that a language model predicts words from statistics",
            "Spot the cases where models fail: negation and sarcasm",
            "Compare human and model answers on three language tasks",
        ),
    ),
    # ── Module 6 ──
    27: (
        (
            "Czytać sieć jako węzły i krawędzie oraz rozpoznawać w niej huby",
            "Porównywać, jak epidemia rozchodzi się w sieci losowej i bezskalowej",
            "Rozumieć model SIR: kto jest podatny, zarażony, a kto odporny",
        ),
        (
            "Read a network as nodes and edges and spot its hubs",
            "Compare how an epidemic spreads in random and scale-free networks",
            "Understand the SIR model: susceptible, infected and recovered",
        ),
    ),
    28: (
        (
            "Rozumieć, dlaczego dezinformacja rozchodzi się jak epidemia",
            "Sprawdzać, jak huby przyspieszają rozprzestrzenianie się plotki",
            "Wyjaśniać, dlaczego prostowanie plotki jest trudniejsze niż jej szerzenie",
        ),
        (
            "Understand why misinformation spreads like an epidemic",
            "See how hubs speed up the spread of a rumour",
            "Explain why correcting a rumour is harder than spreading it",
        ),
    ),
    29: (
        (
            "Rozumieć, jak algorytm buduje Twój profil z kliknięć",
            "Mierzyć różnorodność treści i obserwować, jak powstaje bańka informacyjna",
            "Wyjaśniać, dlaczego pogoń za zaangażowaniem zawęża to, co widzisz",
        ),
        (
            "Understand how an algorithm builds your profile from clicks",
            "Measure content diversity and watch a filter bubble form",
            "Explain why optimising for engagement narrows what you see",
        ),
    ),
    30: (
        (
            "Rozumieć, jak historia zapisana w danych staje się biasem algorytmu",
            "Usuwać cechy zastępcze (proxy) i sprawdzać, ile kosztuje to dokładności",
            "Porównywać kryteria sprawiedliwości i to, co każde z nich kosztuje",
        ),
        (
            "Understand how history recorded in data becomes algorithmic bias",
            "Remove proxy features and see what it costs in accuracy",
            "Compare fairness criteria and what each of them costs",
        ),
    ),
    32: (
        (
            "Projektować system AI, wybierając dane, model i miarę sukcesu",
            "Przewidywać konsekwencje decyzji projektowych dla ludzi, których dotyczą",
            "Rozumieć, dlaczego nie da się spełnić naraz wszystkich definicji sprawiedliwości",
        ),
        (
            "Design an AI system by choosing its data, model and success measure",
            "Foresee what design choices mean for the people they affect",
            "Understand why no system can meet every definition of fairness at once",
        ),
    ),
    31: (
        (
            "Rozpoznawać, jakie dane zbierały o Tobie gry przez cały kurs",
            "Odczytywać swój profil poznawczy policzony z własnych plików CSV",
            "Rozumieć, dlaczego dane behawioralne mogą zdradzić, kim jesteś",
        ),
        (
            "Recognise what data the games collected about you during the course",
            "Read your cognitive profile computed from your own CSV files",
            "Understand why behavioural data can reveal who you are",
        ),
    ),
}


def _goals_of(num: int) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """(Polish goals, English goals) of lesson *num*; empty for a lesson without goals."""
    return _GOALS.get(num, ((), ()))


def _build() -> tuple[tuple[Lesson, ...], tuple[Module, ...]]:
    lessons: list[Lesson] = []
    modules: list[Module] = []
    for idx, ((name_pl, name_en), entries) in enumerate(zip(_MODULE_NAMES, _COURSE, strict=True)):
        mod_lessons = tuple(
            Lesson(
                num,
                len(lessons) + k + 1,
                name,
                kind,
                idx,
                desc_pl,
                desc_en,
                *_goals_of(num),
            )
            for k, (num, name, kind, desc_pl, desc_en) in enumerate(entries)
        )
        lessons.extend(mod_lessons)
        modules.append(Module(idx, name_pl, name_en, mod_lessons))
    return tuple(lessons), tuple(modules)


LESSONS, MODULES = _build()

_BY_NUM: dict[int, Lesson] = {lesson.num: lesson for lesson in LESSONS}
_ROW: dict[int, int] = {lesson.num: row for row, lesson in enumerate(LESSONS)}


def lesson_by_num(num: object) -> Lesson | None:
    """The lesson with internal number *num*, or None when the course has none."""
    return _BY_NUM.get(num) if isinstance(num, int) else None


def row_of(num: object) -> int | None:
    """Position of lesson *num* in course order (index into LESSONS), or None."""
    return _ROW.get(num) if isinstance(num, int) else None


def lesson_label(num: int) -> str:
    """The zero-padded number students see for lesson *num*, e.g. "05" for EDA (6)."""
    lesson = lesson_by_num(num)
    return f"{lesson.display_num if lesson else num:02d}"
