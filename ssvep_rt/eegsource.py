#   BrainFlowSource - Cyton albo sztuczna płytka BrainFlow
#   ReplaySource - zapisana sesja odtwarzana w tempie nagrania (test bez Cytona)
# read() zwraca nowe próbki od ostatniego wywołania: (eeg, markery)
import time
import numpy as np
from . import config as C

class BrainFlowSource:
    """Cyton albo sztuczna płytka BrainFlow."""
    def __init__(self, port=None, sztuczna=False, kanaly=C.KANALY):
        from brainflow.board_shim import BoardShim, BrainFlowInputParams, BoardIds
        BoardShim.disable_board_logger()
        params = BrainFlowInputParams()
        if sztuczna:
            board_id = BoardIds.SYNTHETIC_BOARD.value
        else:
            board_id = BoardIds.CYTON_BOARD.value
            params.serial_port = port                         
        self.board = BoardShim(board_id, params)
        wiersze_eeg = BoardShim.get_eeg_channels(board_id)
        self.wiersze = [wiersze_eeg[k - 1] for k in kanaly]     # numer kanału
        self.wiersz_markerow = BoardShim.get_marker_channel(board_id)
        self.zapis = []                                         # kopia danych do zapisania
        self.board.prepare_session()
        self.board.start_stream()

    def read(self):
        dane = self.board.get_board_data()                      # nowe próbki od ostatniego wywołania
        if dane.shape[1]:
            self.zapis.append(dane)
        return dane[self.wiersze, :], dane[self.wiersz_markerow, :]

    def insert_marker(self, wartosc):
        self.board.insert_marker(float(wartosc))

    def zapisz(self, plik):
        """Zapisuje całą sesję w formacie BrainFlow."""
        from brainflow.data_filter import DataFilter
        if self.zapis:
            DataFilter.write_file(np.hstack(self.zapis), plik, "w")

    def stop(self):
        try:
            self.board.stop_stream()
        finally:
            self.board.release_session()

class ReplaySource:
    """Odtwarza sesję zapisaną przez BrainFlowSource w tempie nagrania Cytona. Korzysta z markerów w pliku."""

    def __init__(self, sciezka, kanaly=C.KANALY):
        dane = np.loadtxt(sciezka, delimiter="\t")[1:]          # pierwszy wiersz = nagłówek BrainFlow, pomijany
        self.eeg = dane[:, kanaly].T.astype(float)             
        self.markery = dane[:, -1].copy()                       # ostatnia kolumna = markery
        self.pozycja = 0
        self.t0 = None                                          # chwila pierwszego odczytu

    def read(self):
        """Zwraca (eeg, markery) albo None, gdy plik się skończył."""
        if self.pozycja >= self.eeg.shape[1]:
            return None
        if self.t0 is None:
            self.t0 = time.perf_counter()
        b = max(self.pozycja, int((time.perf_counter() - self.t0) * C.FS))   
        a, self.pozycja = self.pozycja, b
        return self.eeg[:, a:b], self.markery[a:b]

    def insert_marker(self, wartosc):                         
        pass

    def zapisz(self, plik):                                    
        pass

    def stop(self):
        pass
