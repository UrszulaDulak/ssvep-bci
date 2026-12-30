# pipeline.py: dekoder strumieniowy. Dostaje kolejne kawałki EEG z markerami, pilnuje bufora i okna przesuwnego,
# liczy wyniki CCA i stosuje regułę decyzji.
from dataclasses import dataclass
import numpy as np
from . import config as C
from .processing import EEGProcessor

@dataclass
class Wynik:
    id_migania: int     
    t_od_startu: float       # sekundy od startu migania do końca okna
    scores: np.ndarray       # wyniki czterech chwytów
    glos: object             # numer klasy albo None
    decyzja: object          # numer klasy albo None (brak decyzji)
    przewaga: float          # różnica między najlepszym a drugim wynikiem

class StreamDecoder:

    def __init__(self, regula):
        self.proc = EEGProcessor()
        self.regula = regula                                    # VoteDecision
        self.okno = int(C.WINDOW_SEC * C.FS)                    # długość okna w próbkach
        self.krok = int(C.STEP_SEC * C.FS)                      # krok w próbkach
        self.bufor = np.zeros((len(C.KANALY), 0))               # ostatnie próbki
        self.pocz_bufora = 0                                    # numer 1. próbki w buforze od początku strumienia
        self.razem = 0                                          # ile próbek dotychczas
        self.miganie = False
        self.start_migania = 0                                  # numer próbki, w której zaczęło się miganie
        self.nastepny_krok = self.okno                          # po ilu próbkach od startu migania liczymy kolejny wynik
        self.id_migania = 0
        self.zdarzenia = []                                     # ("start"/"stop", id_migania), do wypisania w konsoli

    def push(self, eeg, markery):
        """Dodaje kawałek EEG z markerami, zwraca listę wyników.
        Kawałek jest dzielony w miejscach markerów, żeby okna kończące się tuż przed końcem migania
        zostały policzone, zanim miganie zostanie uznane za zakończone."""
        znaczniki = []                                       
        for i in np.flatnonzero(markery):
            kod = int(markery[i])
            if C.MARK_FLICKER < kod <= C.MARK_FLICKER + 4:
                znaczniki.append((int(i), "start"))
            elif C.MARK_REST < kod <= C.MARK_REST + 4:
                znaczniki.append((int(i), "stop"))

        wyniki, poprzednia = [], 0
        for pozycja, rodzaj in znaczniki:
            wyniki += self._dodaj(eeg[:, poprzednia:pozycja])
            poprzednia = pozycja
            if rodzaj == "start" and not self.miganie:
                self.miganie = True
                self.start_migania = self.razem
                self.nastepny_krok = self.okno
                self.id_migania += 1
                self.zdarzenia.append(("start", self.id_migania))
                self.regula.reset()
            elif rodzaj == "stop" and self.miganie:
                self.miganie = False
                self.zdarzenia.append(("stop", self.id_migania))
        wyniki += self._dodaj(eeg[:, poprzednia:])
        return wyniki

    def _dodaj(self, eeg):
        """Dopisuje próbki do bufora i liczy wszystkie wyniki, które juz są."""
        self.bufor = np.concatenate([self.bufor, eeg], axis=1)
        self.razem += eeg.shape[1]
        wyniki = []
        while self.miganie and self.razem - self.start_migania >= self.nastepny_krok:
            koniec = self.start_migania + self.nastepny_krok      # numer próbki za końcem okna
            a = koniec - self.okno - self.pocz_bufora
            scores = self.proc.scores(self.bufor[:, a:a + self.okno])
            glos, decyzja, przewaga = self.regula.update(scores)
            wyniki.append(Wynik(self.id_migania, self.nastepny_krok / C.FS, scores, glos, decyzja, przewaga))
            self.nastepny_krok += self.krok
        # z bufora usuwa próbki, które nie będą już potrzebne 
        potrzebne_od = self.start_migania + self.nastepny_krok - self.okno if self.miganie else self.razem
        nadmiar = potrzebne_od - self.pocz_bufora
        if nadmiar > 0:
            self.bufor = self.bufor[:, nadmiar:]
            self.pocz_bufora += nadmiar
        return wyniki
