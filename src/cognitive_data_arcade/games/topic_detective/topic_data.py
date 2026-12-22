from __future__ import annotations

TOPICS: dict[str, dict] = {
    "sport": {
        "label_pl": "Sport",
        "label_en": "Sport",
        "color": (231, 76, 60),
        "words": [
            "bieg",
            "medal",
            "trening",
            "zawodnik",
            "turniej",
            "rekord",
            "trener",
            "stadion",
            "piłka",
            "wynik",
            "mecz",
            "liga",
        ],
    },
    "nauka": {
        "label_pl": "Nauka",
        "label_en": "Science",
        "color": (52, 152, 219),
        "words": [
            "atom",
            "wzór",
            "badanie",
            "teoria",
            "eksperyment",
            "cząstka",
            "reakcja",
            "laboratorium",
            "hipoteza",
            "odkrycie",
            "pierwiastek",
            "fala",
        ],
    },
    "zdrowie": {
        "label_pl": "Zdrowie",
        "label_en": "Health",
        "color": (39, 174, 96),
        "words": [
            "dieta",
            "witamina",
            "sen",
            "lekarstwo",
            "ruch",
            "choroba",
            "lekarz",
            "szpital",
            "odporność",
            "profilaktyka",
            "kaloria",
            "terapia",
        ],
    },
    "polityka": {
        "label_pl": "Polityka",
        "label_en": "Politics",
        "color": (241, 196, 15),
        "words": [
            "wybory",
            "ustawa",
            "rząd",
            "minister",
            "partia",
            "parlament",
            "debata",
            "koalicja",
            "opozycja",
            "głosowanie",
            "senat",
            "prawo",
        ],
    },
    "tech": {
        "label_pl": "Tech",
        "label_en": "Tech",
        "color": (155, 89, 182),
        "words": [
            "komputer",
            "algorytm",
            "sieć",
            "dane",
            "program",
            "serwer",
            "model",
            "baza",
            "interfejs",
            "chmura",
            "robot",
            "sensor",
        ],
    },
}

DOCUMENTS: list[dict] = [
    # sport (3 documents)
    {
        "text_pl": "Zawodnik zdobył złoty medal na mistrzostwach świata. Trener świętuje to historyczne zwycięstwo.",
        "dominant": "sport",
        "weights": {"sport": 0.72, "nauka": 0.08, "zdrowie": 0.12, "polityka": 0.03, "tech": 0.05},
    },
    {
        "text_pl": "Liga piłkarska ogłosiła nowy rekord oglądalności. Kibice wypełnili stadion po brzegi.",
        "dominant": "sport",
        "weights": {"sport": 0.68, "nauka": 0.04, "zdrowie": 0.08, "polityka": 0.14, "tech": 0.06},
    },
    {
        "text_pl": "Biegacz pobił swój osobisty rekord na dystansie maraton. Intensywny trening przyniósł efekty.",
        "dominant": "sport",
        "weights": {"sport": 0.75, "nauka": 0.05, "zdrowie": 0.14, "polityka": 0.02, "tech": 0.04},
    },
    # nauka (3 documents)
    {
        "text_pl": "Naukowcy odkryli nową cząstkę w eksperymencie akceleratorowym. Teoria wymaga weryfikacji.",
        "dominant": "nauka",
        "weights": {"sport": 0.04, "nauka": 0.74, "zdrowie": 0.08, "polityka": 0.06, "tech": 0.08},
    },
    {
        "text_pl": "Hipoteza naukowa została potwierdzona w laboratorium. Wyniki opublikowano w prestiżowym czasopiśmie.",
        "dominant": "nauka",
        "weights": {"sport": 0.03, "nauka": 0.70, "zdrowie": 0.10, "polityka": 0.05, "tech": 0.12},
    },
    {
        "text_pl": "Badanie reakcji chemicznych ujawniło nowy pierwiastek. Odkrycie zmienia rozumienie atomu.",
        "dominant": "nauka",
        "weights": {"sport": 0.02, "nauka": 0.78, "zdrowie": 0.06, "polityka": 0.04, "tech": 0.10},
    },
    # zdrowie (3 documents)
    {
        "text_pl": "Lekarze zalecają regularny ruch i zbilansowaną dietę. Witaminy wzmacniają odporność.",
        "dominant": "zdrowie",
        "weights": {"sport": 0.12, "nauka": 0.08, "zdrowie": 0.70, "polityka": 0.04, "tech": 0.06},
    },
    {
        "text_pl": "Sen jest kluczowy dla regeneracji ciała. Brak snu zwiększa ryzyko chorób sercowych.",
        "dominant": "zdrowie",
        "weights": {"sport": 0.06, "nauka": 0.14, "zdrowie": 0.72, "polityka": 0.03, "tech": 0.05},
    },
    {
        "text_pl": "Nowe lekarstwo przeszło pomyślnie testy kliniczne. Terapia może pomóc milionom pacjentów.",
        "dominant": "zdrowie",
        "weights": {"sport": 0.03, "nauka": 0.18, "zdrowie": 0.68, "polityka": 0.05, "tech": 0.06},
    },
    # polityka (3 documents)
    {
        "text_pl": "Wybory parlamentarne przyciągnęły rekordową frekwencję. Koalicja rządząca straciła większość.",
        "dominant": "polityka",
        "weights": {"sport": 0.03, "nauka": 0.04, "zdrowie": 0.05, "polityka": 0.82, "tech": 0.06},
    },
    {
        "text_pl": "Minister ogłosił nową ustawę regulującą rynek pracy. Opozycja zapowiada debatę w parlamencie.",
        "dominant": "polityka",
        "weights": {"sport": 0.02, "nauka": 0.05, "zdrowie": 0.07, "polityka": 0.80, "tech": 0.06},
    },
    {
        "text_pl": "Senat przegłosował budżet na przyszły rok. Rząd broni swoich decyzji finansowych.",
        "dominant": "polityka",
        "weights": {"sport": 0.03, "nauka": 0.04, "zdrowie": 0.04, "polityka": 0.83, "tech": 0.06},
    },
    # tech (3 documents)
    {
        "text_pl": "Nowy algorytm sztucznej inteligencji bije rekordy na benchmarkach. Model uczy się na danych z chmury.",
        "dominant": "tech",
        "weights": {"sport": 0.04, "nauka": 0.15, "zdrowie": 0.03, "polityka": 0.04, "tech": 0.74},
    },
    {
        "text_pl": "Firma zaprezentowała nowy interfejs do obsługi robotów. Baza danych przechowuje miliony rekordów.",
        "dominant": "tech",
        "weights": {"sport": 0.03, "nauka": 0.10, "zdrowie": 0.04, "polityka": 0.06, "tech": 0.77},
    },
    {
        "text_pl": "Sieć neuronowa nauczona na miliardach parametrów tworzy tekst jak człowiek. Program analizuje wzory języka.",
        "dominant": "tech",
        "weights": {"sport": 0.02, "nauka": 0.12, "zdrowie": 0.03, "polityka": 0.05, "tech": 0.78},
    },
]

# 8 intruder sets: sport x2, nauka x2, zdrowie x2, polityka x1, tech x1
INTRUDER_SETS: list[dict] = [
    {
        "topic": "sport",
        "words": ["bieg", "medal", "trening", "zawodnik", "turniej", "rekord", "trener", "stadion"],
        "intruder": "algorytm",
    },
    {
        "topic": "sport",
        "words": ["piłka", "wynik", "mecz", "liga", "bieg", "turniej", "rekord", "trener"],
        "intruder": "ustawa",
    },
    {
        "topic": "nauka",
        "words": [
            "atom",
            "wzór",
            "badanie",
            "teoria",
            "eksperyment",
            "cząstka",
            "reakcja",
            "laboratorium",
        ],
        "intruder": "koalicja",
    },
    {
        "topic": "nauka",
        "words": [
            "hipoteza",
            "odkrycie",
            "pierwiastek",
            "fala",
            "wzór",
            "teoria",
            "reakcja",
            "badanie",
        ],
        "intruder": "dieta",
    },
    {
        "topic": "zdrowie",
        "words": ["dieta", "witamina", "sen", "lekarstwo", "ruch", "choroba", "lekarz", "szpital"],
        "intruder": "turniej",
    },
    {
        "topic": "zdrowie",
        "words": [
            "odporność",
            "profilaktyka",
            "kaloria",
            "terapia",
            "sen",
            "ruch",
            "lekarz",
            "choroba",
        ],
        "intruder": "program",
    },
    {
        "topic": "polityka",
        "words": [
            "wybory",
            "ustawa",
            "rząd",
            "minister",
            "partia",
            "parlament",
            "debata",
            "koalicja",
        ],
        "intruder": "sensor",
    },
    {
        "topic": "tech",
        "words": ["komputer", "algorytm", "sieć", "dane", "program", "model", "baza", "interfejs"],
        "intruder": "wybory",
    },
]
