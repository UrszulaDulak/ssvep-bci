# processing.py: filtracja okna EEG i wyniki CCA dla czterech chwytów.
import numpy as np
from scipy.signal import butter, iirnotch, tf2sos, sosfiltfilt
from . import config as C

def korelacja_kanoniczna(X, Y):
    """Pierwsza korelacja kanoniczna między kolumnami X i Y: największa wartość iloczynu
    ich ortonormalnych baz. Kierunki zależne liniowo są odrzucane."""
    Q = []
    for A in (X, Y):
        U, s, _ = np.linalg.svd(A - A.mean(axis=0), full_matrices=False)
        if s[0] == 0:
            return 0.0
        Q.append(U[:, s > 1e-8 * s[0]])
    return float(np.clip(np.linalg.svd(Q[0].T @ Q[1], compute_uv=False)[0], 0.0, 1.0))

def sygnaly_odniesienia(fr, n):
    t = np.arange(n) / C.FS
    return np.array([g(2 * np.pi * fr * h * t) for h in C.CCA_HARMONICS for g in (np.sin, np.cos)]).T

class EEGProcessor:

    def __init__(self):
        self.sos_bp = butter(C.BP_ORDER, [C.BP_LO, C.BP_HI], btype="bandpass", fs=C.FS, output="sos")
        self.sos_notch = tf2sos(*iirnotch(C.NOTCH_HZ, C.NOTCH_Q, fs=C.FS))
        self.freqs = [C.CZESTOTLIWOSCI[n] for n in C.CELE]

    def preprocess(self, okno):
        x = okno - okno.mean(axis=1, keepdims=True)            
        x = sosfiltfilt(self.sos_notch, x, axis=1)            
        x = sosfiltfilt(self.sos_bp, x, axis=1)               
        return x

    def cca_scores(self, x):
        return np.array([korelacja_kanoniczna(x.T, sygnaly_odniesienia(fr, x.shape[1])) for fr in self.freqs])

    def scores(self, okno):
        return self.cca_scores(self.preprocess(okno))
