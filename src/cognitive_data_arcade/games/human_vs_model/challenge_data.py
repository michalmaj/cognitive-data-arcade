from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ClassifyChallenge:
    text: str
    options: list[str]
    answer: str
    model_answer: str
    explanation: str
    difficulty: int


@dataclass
class DetectChallenge:
    human_text: str
    ai_text: str
    explanation: str
    difficulty: int


@dataclass
class CompleteChallenge:
    stem: str
    options: list[str]
    answer: str
    model_answer: str
    explanation: str
    difficulty: int


CLASSIFY_CHALLENGES: list[ClassifyChallenge] = [
    ClassifyChallenge(
        text="To nie był zły film.",
        options=["Pozytywny", "Negatywny", "Neutralny"],
        answer="Pozytywny",
        model_answer="Negatywny",
        explanation="AI myli się na negacji: 'nie był zły' znaczy 'był dobry'.",
        difficulty=1,
    ),
    ClassifyChallenge(
        text="No jasne, wszyscy to uwielbiają...",
        options=["Pozytywny", "Negatywny", "Neutralny"],
        answer="Negatywny",
        model_answer="Pozytywny",
        explanation="AI nie wykrywa sarkazmu -- 'wszyscy uwielbiają' to ironiczne narzekanie.",
        difficulty=1,
    ),
    ClassifyChallenge(
        text="Mimo kilku błędów projekt był naprawdę udany.",
        options=["Pozytywny", "Negatywny", "Neutralny"],
        answer="Pozytywny",
        model_answer="Pozytywny",
        explanation="AI i człowiek zgadzają się -- 'naprawdę udany' to wyraźny sygnał pozytywny.",
        difficulty=1,
    ),
]

DETECT_CHALLENGES: list[DetectChallenge] = [
    DetectChallenge(
        human_text="Wczoraj totalnie olałem egzamin bo zasnąłem. Klasyka. Nie wiem co mi odbiło.",
        ai_text="Nieobecność na egzaminie może wynikać z różnych przyczyn, takich jak choroba lub nieprzewidziane zdarzenia.",
        explanation="Człowiek: slang, osobisty ton, krótkie zdania. AI: formalne, ogólne, brak kontekstu.",
        difficulty=2,
    ),
    DetectChallenge(
        human_text="Ten film był okropny, wyszłam po pół godziny i nie żałuje. Zmarnowane kasę.",
        ai_text="Film nie spełnił oczekiwań widzów pod względem scenariusza i realizacji technicznej.",
        explanation="Człowiek: emocje, osobiste doświadczenie, język potoczny. AI: neutralny, brak emocji.",
        difficulty=2,
    ),
    DetectChallenge(
        human_text="Chyba nie da się bardziej spać na wykładzie? A ty co -- notatki piszesz??",
        ai_text="Aktywne uczestnictwo w zajęciach akademickich pozytywnie wpływa na wyniki nauczania.",
        explanation="Człowiek: pytanie retoryczne, sarkazm wobec znajomego. AI: ogólna prawda, brak osoby.",
        difficulty=2,
    ),
]

COMPLETE_CHALLENGES: list[CompleteChallenge] = [
    CompleteChallenge(
        stem="Po długim maratonie zawodnik był tak zmęczony, że...",
        options=[
            "zasnął przy mecie",
            "zjadł kolacje",
            "pobiegł dalej",
            "zadzwonił do mamy",
        ],
        answer="zasnął przy mecie",
        model_answer="zjadł kolacje",
        explanation="AI wybiera przewidywalne 'zjadł kolacje'. Człowiek wybiera humorystyczne 'zasnął przy mecie'.",
        difficulty=3,
    ),
    CompleteChallenge(
        stem="Kiedy powiedziałem mu prawdę, on...",
        options=[
            "wyszedł jak burza",
            "usłyszał moje słowa",
            "odpowiedział ze spokojem",
            "przetworzy informacje",
        ],
        answer="wyszedł jak burza",
        model_answer="odpowiedział ze spokojem",
        explanation="AI pomija idiom 'wyszedł jak burza'. Człowiek rozumie że to naturalne dramatyczne zakończenie.",
        difficulty=3,
    ),
    CompleteChallenge(
        stem="Na weselu cioci Haliny wszyscy tańcowali, tylko stryj Heniek...",
        options=[
            "siedział przy barze",
            "uczestniczył w uroczystości",
            "wyrąbał figury",
            "poruszał się rytmicznie",
        ],
        answer="siedział przy barze",
        model_answer="uczestniczył w uroczystości",
        explanation="AI nie zna polskiego kontekstu weselnego. 'Siedział przy barze' to obrazek z życia.",
        difficulty=3,
    ),
]
