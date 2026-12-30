# Interfejs SSVEP do sterowania protezą ręki (OpenBCI Cyton)

Projekt inżynierski: *Detekcja SSVEP w sygnałach EEG w czasie rzeczywistym w kontekście sterowania bioniczną
protezą kończyny górnej*, Urszula Dulak, AGH Kraków, 2027.

Na ekranie migają cztery ikony chwytów protezy: **fist**, **open**, **pinch** i **point**, z częstotliwościami odpowiednio
7,5; 8,57; 10 i 12 Hz. Użytkownik patrzy na dowolną z nich, a dekoder na podstawie potencjałów SSVEP w sygnale EEG rozpoznaje, na którą ikonę patrzy. Gdy wybrany chwyt się zmieni, program wypowiada na głos jego nazwę.

## Działanie dekodera
1. **Pomiar:** Cyton, 3 elektrody potyliczne (kanał 2 = Oz, 4 = O2, 5 = O1), 250 Hz.
2. **Przetwarzanie:** okno 3 s przesuwane co 0,5 s; usunięcie składowej stałej, filtr sieciowy 50 Hz, filtr pasmowy 5–35 Hz.
3. **Klasyfikator:** CCA (analiza korelacji kanonicznej) trzech kanałów z sinusami i cosinusami częstotliwości każdej ikony, z uwzględnieniem częstotliwości f i 2f; wygrywa chwyt o najwyższej korelacji.
4. **Decyzja:** głos liczy się, gdy przewaga zwycięzcy nad drugim wynikiem wynosi co najmniej 0,05; decyzja zapada,
   gdy ten sam chwyt wygra w 2 z 3 ostatnich kroków.
5. **Zmiana chwytu:** gdy decyzja zmieni się na inny chwyt, nowy chwyt jest ogłaszany głosem. Brak decyzji nie zmienia chwytu: utrzymywany jest ostatni.
   Opcjonalnie można wymagać, żeby nowa decyzja utrzymała się przez określony czas, poprzez zmianę `POTWIERDZENIE_S` w `config.py`
   (domyślnie 0 s).

Pierwsza nazwa chwytu pada zwykle ok. 3–4 s po przeniesieniu wzroku. 

## Instalacja
Wymagany **Python 3.10**. W środowisku conda
([Miniconda](https://docs.conda.io/en/latest/miniconda.html)):

    conda create -n ssvep python=3.10
    conda activate ssvep
    pip install git+https://github.com/UrszulaDulak/ssvep-bci.git

Środowisko przystosowane jest do pracy na macOS, Windows i Linuxie. Testowano na macOS.

## Uruchomienie
Jedno polecenie uruchamia dekoder i interfejs:

    ssvep --port /dev/cu.usbserial-XXXX     # macOS
    ssvep --port COM5                       # Windows (numer portu: Menedżer urządzeń → Porty COM)

W oknie interfejsu: **SPACJA** włącza/wyłącza miganie, **ESC** kończy pracę (dekoder zapisuje wtedy sesję i kończy
się sam).

**Test bez podłączonej płytki:**
- `ssvep --replay ścieżka/do/sesja_XXXX_XXXX.csv` odtwarza zapisaną sesję w tempie odpowiadającym czasowi rzeczywistemu. 
  Markery start / stop migania brane są z pliku csv.
- `ssvep --synthetic` używa sztucznej płytki BrainFlow: służy do sprawdzenia, czy program działa.

## Zapis danych
W folderze użytkownika, w `ssvep_rt_dane/` (macOS: `/Users/<nazwa>/ssvep_rt_dane`,
Windows: `C:\Users\<nazwa>\ssvep_rt_dane`):
- `sesje/sesja_*.csv`: surowe EEG z markerami (format BrainFlow),
- `sesje/decyzje_*.csv`: wyniki CCA i decyzja dla każdego okna,
- `dzwieki/`: nagrania nazw chwytów, tworzone przy pierwszym uruchomieniu (głos angielski: na macOS polecenie `say`,
  na Windows `pyttsx3`). Żeby zmienić głos, ustaw `GLOS` w `config.py` i usuń folder `dzwieki/`.

## Uwagi dla Windows
- Sterownik do klucza USB Cytona zwykle instaluje się automatycznie; przed uruchomieniem należy sprawdzić port w Menedżerze urządzeń.
- OpenBCI zaleca zmniejszenie *latency timer* sterownika FTDI z 16 ms do 1 ms (Menedżer urządzeń → port COM →
 Właściwości → Ustawienia portu → Zaawansowane).
- Przy pierwszym uruchomieniu zapora systemu może zapytać o dostęp do sieci: programy komunikują się lokalnie przez UDP.

## Wymagania sprzętowe
- monitor 60 Hz (częstotliwości migania to 60 / liczba klatek; program sprawdza odświeżanie przy starcie i na końcu
  wypisuje liczbę zgubionych klatek). Przy innej częstotliwości odświeżania program wyświetli ostrzeżenie, a ikony będą migać z innymi częstotliwościami.
- OpenBCI Cyton z elektrodami na Oz, O2 i O1 (kanały 2, 4, 5; inne podłączenie: zmień `KANALY` w `config.py`),
  elektroda odniesienia na płatku ucha, uziemienie na AF3.

## Pliki
| Plik | Zawartość |
|---|---|
| `ssvep_rt/start.py` | polecenie `ssvep`: uruchamia dekoder i interfejs |
| `ssvep_rt/realtime_decoder.py` | dekoder: odczyt EEG, przetwarzanie, decyzje, zapis sesji |
| `ssvep_rt/flickers_rt.py` | interfejs: migające ikony, komunikaty głosowe |
| `ssvep_rt/config.py` | parametry |
| `ssvep_rt/eegsource.py` | źródła danych (Cyton, sztuczna płytka, odtworzenie zapisanej sesji) |
| `ssvep_rt/processing.py` | filtracja i CCA |
| `ssvep_rt/pipeline.py` | okno przesuwne na strumieniu danych |
| `ssvep_rt/decision.py` | reguła decyzji i zmiany chwytu |
| `ssvep_rt/udp_link.py` | komunikacja między dekoderem a interfejsem |
| `ssvep_rt/ikony/` | ikony chwytów |

## Markery w nagraniu
21–24: start migania; 31–34: stop migania; 41–44: ogłoszony chwyt (fist, open, pinch, point).

## Praca nad kodem
Po pobraniu repozytorium (`git clone`) zainstaluj w trybie edycji:

    pip install -e .

## Źródła

**Opis metody i wyniki:** U. Dulak, *Detekcja SSVEP w sygnałach EEG w czasie rzeczywistym w kontekście
sterowania bioniczną protezą kończyny górnej*, projekt inżynierski, AGH Kraków, 2027.

**Interfejs SSVEP, CCA:**
- Z. Lin i in., „Frequency Recognition Based on Canonical Correlation Analysis for SSVEP-Based BCIs”,
  IEEE Transactions on Biomedical Engineering 53(12), 2006, s. 2610–2614.
  https://doi.org/10.1109/TBME.2006.886577
- C. Areses Sánchez, *MindAid – SSVEP Assistive BCI*, https://github.com/CarmenEngBio/mindaid-ssvep-bci. 
  Struktura modułów `config.py`, `eegsource.py` i `processing.py` oraz sposób filtracji i generowania sygnałów
  odniesienia zostały zaadaptowane z tego projektu. Licencja MIT, Copyright (c) 2026 Carmen Areses Sánchez;
  pełny tekst licencji: `licencje/mindaid-ssvep-bci-LICENSE.txt`.

**Materiały pomocnicze:**
- Komunikacja przez UDP między dekoderem a interfejsem bodźców wzorowana na architekturze frameworka Pyff:
  B. Venthur i in., „Pyff — A Pythonic Framework for Feedback Applications and Stimulus Presentation
  in Neuroscience”, Frontiers in Neuroscience, 2010, https://pmc.ncbi.nlm.nih.gov/articles/PMC3001756;
  kod: https://github.com/venthur/pyff
- Dokumentacja modułu `socket` w Pythonie: https://docs.python.org/3/library/socket.html

**Biblioteki:** BrainFlow (https://brainflow.org), PsychoPy (J. Peirce i in., „PsychoPy2: Experiments in behavior
made easy”, Behavior Research Methods 51, 2019, s. 195–203), NumPy, SciPy.

## Licencja
MIT (plik `LICENSE`). Fragmenty zaadaptowane z projektu MindAid: licencja MIT, patrz `licencje/`.

## Wykorzystanie narzędzi AI
Przy tworzeniu, porządkowaniu i debugowaniu kodu oraz dokumentacji korzystano z asystenta AI Claude (Anthropic).
Kod został przetestowany i zweryfikowany przez autorkę.