# Cognitive Data Arcade

[English](README.md) | **Polski**

[![CI](https://github.com/michalmaj/cognitive-data-arcade/actions/workflows/ci.yml/badge.svg)](https://github.com/michalmaj/cognitive-data-arcade/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/michalmaj/cognitive-data-arcade)](https://github.com/michalmaj/cognitive-data-arcade/releases/latest)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/code-MIT-yellow)](LICENSE)
[![License: CC BY 4.0](https://img.shields.io/badge/content-CC%20BY%204.0-lightgrey)](LICENSE-CONTENT.md)

**Nauka analizy danych przez gry, na danych, które tworzysz podczas grania.**

## Po co to powstało

Cognitive Data Arcade to kurs złożony z 31 krótkich gier dla osób, które nigdy nie
analizowały danych ani nie pisały kodu. Gry to zadania z psychologii poznawczej: jak
szybko reagujesz, jak dobrze ignorujesz to, co rozprasza, ile potrafisz zapamiętać.
Podczas gry aplikacja zapisuje Twoje wyniki. Potem na tych wynikach uczysz się analizy
danych, statystyki, uczenia maszynowego i przetwarzania języka naturalnego (NLP).
Czyścisz dane, szukasz wzorców, sprawdzasz pomysły i widzisz, gdzie modele się mylą.

```
gra → dane → analiza → interpretacja → refleksja
```

Kurs ma 6 modułów, a aplikacja działa po polsku i po angielsku. Każda lekcja przed grą
mówi, czego się nauczysz, a po grze daje krótką listę do samodzielnego sprawdzenia.

## Pobierz i uruchom

Pobierz plik dla swojego systemu z
**[najnowszego wydania](https://github.com/michalmaj/cognitive-data-arcade/releases/latest)**.
Pobierasz jeden plik. Nie potrzebujesz Pythona ani niczego więcej.

- **Windows**: `CognitiveDataArcade-windows.exe`. Kliknij go dwukrotnie. Jeśli pojawi
  się okno Windows SmartScreen, kliknij **Więcej informacji → Uruchom mimo to**.
- **macOS** (Apple Silicon, M1 lub nowszy): `CognitiveDataArcade-macos.zip`.
  1. Otwórz pobrany plik zip (Safari zrobi to sam). Pojawi się
     `CognitiveDataArcade.app`, który możesz przeciągnąć do folderu **Aplikacje**.
  2. Kliknij dwukrotnie `CognitiveDataArcade.app`. Za pierwszym razem macOS napisze,
     że nie może zweryfikować aplikacji. Zamknij komunikat przyciskiem **Gotowe**
     (w starszym macOS: **Anuluj** lub **OK**), nie **Przenieś do Kosza**.
  3. Otwórz **Ustawienia systemowe → Prywatność i ochrona**, przewiń w dół, kliknij
     **Otwórz mimo to** i potwierdź, że chcesz otworzyć aplikację (macOS może poprosić
     o hasło).

  Od tej pory wystarczy dwuklik.
- **Linux**: `CognitiveDataArcade-linux`. W terminalu przejdź do folderu z pobranym
  plikiem (zwykle `cd ~/Downloads`, w polskim systemie często `cd ~/Pobrane`), wpisz
  `chmod +x CognitiveDataArcade-linux`, a potem `./CognitiveDataArcade-linux`.

Coś nie działa? W [przewodniku instalacji](SETUP.pl.md) znajdziesz opis krok po kroku
i rozwiązania częstych problemów.

## Jak grać

1. Przy pierwszym uruchomieniu wpisz pseudonim i wybierz język. Później możesz zmienić
   język klawiszem **L** w menu.
2. W menu otwórz moduł i wybierz lekcję. Możesz używać myszy albo strzałek.
3. Przeczytaj **Czego się nauczysz**: trzy rzeczy, których uczy ta lekcja.
4. Naciśnij **Enter** (**Graj**), żeby zacząć grę, albo **T** (**Teoria**), żeby
   najpierw przeczytać teorię i zadania.
5. Po grze zobaczysz swoje punkty i odznaki oraz krótką listę **Sprawdź się**.
   Sprawdź, czy umiesz już zrobić każdą rzecz z tej listy.

Przechodź lekcje po kolei, bo każda opiera się na poprzednich.

Gry pomiarowe (czas reakcji i eksperymenty z modułu 2) zapisują Twoje wyniki jako pliki
CSV w `~/.cognitive_data_arcade/data/generated/`, w osobnym folderze dla każdej gry.
`~` oznacza Twój folder domowy (w Windows: `C:\Users\<Twoja nazwa>`). Dane zostają na
Twoim komputerze i nic nie jest nigdzie wysyłane. [Przewodnik dla studentów](STUDENT_GUIDE.pl.md)
wyjaśnia, jak otworzyć i odczytać te pliki.

## Kurs

| # | Moduł | Lekcje | Czego się uczysz |
|--:|-------|:------:|------------------|
| 1 | Dane i podstawy | 5 | Skąd biorą się dane o zachowaniu, jak się je zapisuje oraz jak je czyścić i eksplorować |
| 2 | Eksperymenty kognitywne | 6 | Klasyczne zadania na uwagę i pamięć (Stroop, Flanker, Go/No-Go, N-Back, wyszukiwanie wzrokowe) i to, co pokazują Twoje czasy reakcji |
| 3 | Statystyka | 4 | Rozkłady, korelacja a przyczynowość, testy hipotez i proste prognozy |
| 4 | Machine learning | 4 | Cechy, klasyfikatory, przeuczenie i wykrywanie anomalii |
| 5 | Język i NLP | 6 | Jak komputer czyta tekst: słowa jako tokeny, TF-IDF, emocje, znaczenia słów i tematy, a także jak model wypada w porównaniu z Tobą |
| 6 | Sieci, etyka i finał | 6 | Jak rozchodzą się informacje, bańki filtrujące i stronniczość (bias). Na końcu projektujesz własne badanie i przyglądasz się danym, które zebrały o Tobie gry |

## Dla prowadzących

- Każda lekcja ma w aplikacji teorię, notatki i zadania (**Teoria**, klawisz **T**),
  po polsku i po angielsku.
- Wersje Markdown z notatkami dla prowadzących (podział czasu, spodziewane trudności,
  przykładowe odpowiedzi) są w [`lessons/`](lessons/). Na razie obejmują tylko pierwsze
  lekcje.
- Plan kursu (sylabus) jest w aplikacji pod klawiszem **S**. Postępy można wyeksportować
  z profilu (**P**, potem **X**). Eksport to plik JSON zapisywany w folderze domowym.
- Treści edukacyjne są na licencji CC BY 4.0. Można je wykorzystywać i przerabiać pod
  warunkiem podania autorstwa.

## Dla programistów

Uruchomienie ze źródeł wymaga Pythona 3.12+ i [uv](https://docs.astral.sh/uv/):

```bash
git clone https://github.com/michalmaj/cognitive-data-arcade.git
cd cognitive-data-arcade
uv sync
uv run cognitive-data-arcade
```

```bash
uv run pytest          # testy
uv run ruff check .    # lint
uv run ruff format .   # formatowanie
```

W [CONTRIBUTING.pl.md](CONTRIBUTING.pl.md) znajdziesz bramki jakości, konwencje commitów
i sposób sprawdzania zmian lokalnie. Jak samodzielnie zbudować aplikację do pobrania,
opisuje [Budowanie samodzielnej aplikacji](CONTRIBUTING.pl.md#budowanie-samodzielnej-aplikacji).

Stos technologiczny: Python 3.12 · Pygame · Pandas · NumPy · Matplotlib · scikit-learn ·
uv · Ruff · pytest

## Licencja

Kod jest na licencji [MIT](LICENSE). Treści edukacyjne (lekcje, teoria, zadania,
notatki) są na licencji [CC BY 4.0](LICENSE-CONTENT.md).
