#   1) próg przewagi: głos oddawany tylko wtedy, gdy zwycięzca wygrywa z drugim wynikiem o co najmniej MIN_MARGIN
#   2) głosowanie K z N: decyzja zapada dopiero, gdy ta sama klasa wygra w K z ostatnich N kroków
#   3) zmiana chwytu: nowa decyzja jest ogłaszana dopiero, gdy utrzyma się przez POTWIERDZENIE_S (domyślnie 0) sekund
from collections import Counter, deque
import numpy as np
from . import config as C

class VoteDecision:

    def __init__(self, n=C.VOTE_N, k=C.VOTE_K, min_margin=C.MIN_MARGIN):
        self.n, self.k, self.min_margin = n, k, min_margin
        self.reset()

    def reset(self):
        self.glosy = deque(maxlen=self.n)                       # ostatnie głosy (numer klasy albo None)

    def update(self, scores):
        """scores: wyniki 4 celów z jednego okna. Zwraca (głos, decyzja, przewaga).
        głos = numer klasy albo None (zbyt mała przewaga); decyzja = numer klasy albo None (brak decyzji)."""
        najlepszy, drugi = np.argsort(scores)[::-1][:2]
        przewaga = float(scores[najlepszy] - scores[drugi])
        glos = int(najlepszy) if przewaga >= self.min_margin else None
        self.glosy.append(glos)
        policzone = Counter(g for g in self.glosy if g is not None).most_common(1)
        decyzja = policzone[0][0] if policzone and policzone[0][1] >= self.k else None
        return glos, decyzja, przewaga

class ZmianaChwytu:
    """Ogłasza nowy chwyt, kiedy dekoder zmieni decyzję.
    Nowa decyzja musi się utrzymać przez C.POTWIERDZENIE_S sekund (liczone czasem okien z dekodera),
    dopiero wtedy jest ogłaszana. "Brak decyzji": proteza trzyma ostatni chwyt."""

    def __init__(self, potwierdzenie_s=C.POTWIERDZENIE_S):
        self.potwierdzenie_s = potwierdzenie_s
        self.reset()

    def reset(self):
        self.aktualny = None                                    # ostatnio ogłoszony chwyt
        self.kandydat = None                                    # nowa decyzja czekająca na potwierdzenie
        self.t_kandydata = 0.0

    def update(self, decyzja, t):
        """decyzja: nazwa celu albo None, t: czas okna od startu migania [s].
        Zwraca nazwę chwytu do ogłoszenia albo None."""
        if decyzja is None:                                     # brak decyzji nic nie zmienia
            return None
        if decyzja == self.aktualny:                           
            self.kandydat = None
            return None
        if decyzja != self.kandydat:                            # nowa decyzja: zaczyna liczyć czas potwierdzenia
            self.kandydat, self.t_kandydata = decyzja, t
        if t - self.t_kandydata >= self.potwierdzenie_s:
            self.aktualny, self.kandydat = decyzja, None
            return decyzja
        return None
