# Przewodnik instalacji

[English](SETUP.md) | **Polski**

Ten przewodnik jest dla osób, które korzystają z pobranej aplikacji. Krótką wersję
znajdziesz w [README](README.pl.md#pobierz-i-uruchom). Nie musisz instalować Pythona ani
niczego innego, a wszystko, co zapisuje aplikacja, zostaje na Twoim komputerze.

## 1. Pobieranie

Otwórz [najnowsze wydanie](https://github.com/michalmaj/cognitive-data-arcade/releases/latest)
i pobierz plik dla swojego systemu:

| System | Plik |
|--------|------|
| Windows | `CognitiveDataArcade-windows.exe` |
| macOS (Apple Silicon: M1 lub nowszy) | `CognitiveDataArcade-macos.zip` |
| Linux | `CognitiveDataArcade-linux` |

Na razie nie ma wersji dla Maców z procesorem Intel. Jeśli masz taki komputer, powiedz
o tym prowadzącemu.

Przeglądarka może ostrzec, że plik jest rzadko pobierany albo może być szkodliwy. To
normalne: aplikacja jest nowa i nie ma płatnego certyfikatu wydawcy. Jeśli plik pochodzi
ze strony wydania podanej wyżej, otwórz w przeglądarce listę pobranych plików i zdecyduj,
że chcesz zachować plik. Nie pobieraj aplikacji z żadnego innego miejsca.

## 2. Pierwsze uruchomienie

### Windows

1. Kliknij dwukrotnie `CognitiveDataArcade-windows.exe`. Plik może zostać w folderze
   Pobrane albo możesz go przenieść do dowolnego folderu, na przykład do Dokumentów.
2. Jeśli pojawi się okno Windows SmartScreen, kliknij **Więcej informacji → Uruchom mimo
   to**.
3. Każde uruchomienie trwa kilka sekund, bo aplikacja najpierw się rozpakowuje. To
   normalne.

Jeśli program antywirusowy zablokuje albo usunie plik, pobierz go ponownie ze strony
wydania. Jeśli nadal jest blokowany, powiedz o tym prowadzącemu. Nie wyłączaj programu
antywirusowego.

### macOS

1. Otwórz pobrany plik zip (Safari zrobi to sam). Pojawi się `CognitiveDataArcade.app`,
   który możesz przeciągnąć do folderu **Aplikacje**.
2. Kliknij dwukrotnie `CognitiveDataArcade.app`. Za pierwszym razem macOS napisze, że
   nie może zweryfikować aplikacji. Zamknij komunikat przyciskiem **Gotowe** (w starszym
   macOS: **Anuluj** lub **OK**), nie **Przenieś do Kosza**.
3. Otwórz **Ustawienia systemowe → Prywatność i ochrona**, przewiń w dół i kliknij
   **Otwórz mimo to**. Potem potwierdź przyciskiem **Otwórz** (macOS może poprosić
   o hasło).

Od tej pory wystarczy dwuklik. Po każdej aktualizacji wykonaj jeszcze raz kroki 2 i 3.

### Linux

1. Otwórz terminal i przejdź do folderu z pobranym plikiem (zwykle `cd ~/Downloads`,
   w polskim systemie często `cd ~/Pobrane`).
2. Wpisz `chmod +x CognitiveDataArcade-linux`, a potem `./CognitiveDataArcade-linux`.

Bez terminala: w menedżerze plików otwórz właściwości pliku i pozwól na uruchamianie go
jako programu (nazwa tej opcji zależy od systemu), a potem kliknij plik dwukrotnie. Jeśli
nic się nie dzieje, użyj kroków z terminalem opisanych wyżej.

## 3. Twoje dane

Aplikacja zapisuje:

- Twój profil: pseudonim, język, postęp, punkty, odznaki i ustawienia;
- jeden plik CSV na każdą sesję gier pomiarowych (czas reakcji i eksperymenty
  z modułu 2);
- pamięć podręczną fontów do wykresów;
- `last-error.txt`, tylko jeśli aplikacja uległa awarii (zobacz
  [Aplikacja sama się zamknęła](#aplikacja-sama-się-zamknęła)).

Nic nie jest nigdzie wysyłane. Wszystko leży w jednym folderze,
`~/.cognitive_data_arcade`. `~` oznacza Twój folder domowy (w Windows:
`C:\Users\<Twoja nazwa>`).

```
.cognitive_data_arcade/
  profile.json              Twój profil
  data/generated/<gra>/     pliki CSV, po jednym na sesję, nazwane datą i godziną
  exports/                  pusty (na razie nieużywany)
  matplotlib/               pamięć podręczna fontów do wykresów
  last-error.txt            tylko po awarii
```

Jeśli wyeksportujesz swój postęp (profil **P**, potem **X**), aplikacja zapisze
`cda_progress_<pseudonim>.json` bezpośrednio w Twoim folderze domowym.

### Jak otworzyć folder

W macOS i Linuksie foldery, których nazwa zaczyna się od kropki, są ukryte.

- **macOS**: w Finderze wybierz **Idź → Idź do folderu** (Shift-Command-G), wpisz
  `~/.cognitive_data_arcade` i naciśnij Return.
- **Windows**: w Eksploratorze plików kliknij pasek adresu, wpisz
  `%USERPROFILE%\.cognitive_data_arcade` i naciśnij Enter.
- **Linux**: w menedżerze plików otwórz swój folder domowy i naciśnij Ctrl+H, żeby
  pokazać ukryte foldery.

### Usuwanie danych w aplikacji

Otwórz profil klawiszem **P**, a potem naciśnij **R**. Naciśnij numer opcji i potwierdź
klawiszem Enter (Esc anuluje).

| Klawisz | Opcja | Co usuwa |
|:-------:|-------|----------|
| 1 | **Wyczyść punkty i odznaki** | punkty, odznaki i listę ukończonych lekcji |
| 2 | **Zresetuj postęp modułów** | Twoje miejsce w modułach; wprowadzenie pokaże się ponownie |
| 3 | **Pełny reset** | cały postęp; przy następnym uruchomieniu znów pojawi się ekran startowy |
| 4 | **Usuń pliki CSV** | wszystkie pliki CSV gier pomiarowych; profil zostaje |

**Wyloguj i zresetuj dane** (na dole po lewej w profilu): kliknij i potwierdź klawiszem
Enter. Aplikacja usunie Twój profil i wszystkie pliki CSV, a potem znów zapyta
o pseudonim.

## 4. Aktualizacja

1. Pobierz nową wersję z
   [najnowszego wydania](https://github.com/michalmaj/cognitive-data-arcade/releases/latest).
2. Zastąp stary plik nowym. W macOS przeciągnij nowy `CognitiveDataArcade.app` do
   folderu **Aplikacje** i wybierz zastąpienie starej wersji. Potem jeszcze raz wykonaj
   kroki 2 i 3 z części [macOS](#macos).

Twój postęp i dane zostają, bo są zapisane w `~/.cognitive_data_arcade`, a nie
w aplikacji.

## 5. Usuwanie aplikacji

1. Usuń aplikację: `CognitiveDataArcade-windows.exe`, `CognitiveDataArcade.app` albo
   `CognitiveDataArcade-linux`.
2. Usuń folder `~/.cognitive_data_arcade` (zobacz
   [Jak otworzyć folder](#jak-otworzyć-folder)).
3. Jeśli eksportowano postęp, usuń z folderu domowego plik
   `cda_progress_<pseudonim>.json`.

Starsze wersje (v1.0.0b1 i wcześniejsze) trzymały pamięć podręczną fontów do wykresów
w `~/.matplotlib` (w Linuksie: `~/.cache/matplotlib`). Ten folder też możesz usunąć,
chyba że używasz Matplotlib poza tą aplikacją.

## 6. Rozwiązywanie problemów

### Aplikacja sama się zamknęła

Otwórz ją ponownie. Postęp zapisuje się po każdej zmianie, a wyniki gier po każdej
próbie, więc co najwyżej niepełna będzie gra, która właśnie trwała.

Zwykle aplikacja zostawia też plik `last-error.txt` w `~/.cognitive_data_arcade`. Opisuje
on błąd: wersję aplikacji, Twój system i miejsce w kodzie, w którym wystąpił błąd. Nie
zawiera danych osobowych: Twój folder domowy, nazwa użytkownika i pseudonim są zastąpione
przez `~`, `<user>` i `<nick>`. Nic nie jest nigdzie wysyłane. Możesz pokazać ten plik
prowadzącemu, ale nie musisz.

### macOS pisze, że aplikacja jest uszkodzona albo nie da się jej otworzyć

Usuń aplikację, pobierz plik zip ponownie i otwórz go dwuklikiem w Finderze.

### macOS nie pokazuje przycisku Otwórz mimo to

Kliknij aplikację dwukrotnie jeszcze raz i zamknij komunikat przyciskiem **Gotowe**.
Potem znów otwórz **Ustawienia systemowe → Prywatność i ochrona** i przewiń w dół.

### Windows: nic się nie dzieje albo plik zniknął

Program antywirusowy mógł zablokować plik. Pobierz go ponownie ze strony wydania. Jeśli
nadal jest blokowany, powiedz o tym prowadzącemu. Nie wyłączaj programu antywirusowego.

### Linux: okno się nie pojawia

Uruchom aplikację z terminala w ten sposób:

```bash
SDL_VIDEODRIVER=x11 ./CognitiveDataArcade-linux
```

### Okno jest za małe albo za duże

Naciśnij **F11**, żeby włączyć albo wyłączyć pełny ekran.

### Jak poprosić o pomoc

Powiedz prowadzącemu na zajęciach, co się działo, gdy pojawił się problem. Jeśli istnieje
plik `last-error.txt`, możesz go pokazać.
