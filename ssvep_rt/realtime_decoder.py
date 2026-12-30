# realtime_decoder.py: dekoder SSVEP. Czyta EEG z Cytona, liczy CCA w oknie przesuwnym, podejmuje decyzję
# i wysyła ją przez UDP do flickers_rt.py. Zapisuje do folderu sesje/ surowe EEG z markerami i tabelę decyzji.
import argparse
import csv
import os
import time
from . import config as C
from .eegsource import BrainFlowSource, ReplaySource
from .pipeline import StreamDecoder
from .decision import VoteDecision
from .udp_link import UdpReceiver, UdpSender

def nazwa(klasa):
    return "brak" if klasa is None else C.CELE[klasa]

def main():
    ap = argparse.ArgumentParser(description="Dekoder SSVEP w czasie rzeczywistym")
    zrodla = ap.add_mutually_exclusive_group(required=True)
    zrodla.add_argument("--port", help="port szeregowy Cytona (Mac: /dev/cu.usbserial-..., Windows: COM5)")
    zrodla.add_argument("--replay", help="odtwarza zapisaną sesję w tempie nagrania (bez Cytona)")
    zrodla.add_argument("--synthetic", action="store_true", help="sztuczna płytka BrainFlow (bez Cytona)")
    a = ap.parse_args()

    if a.replay:
        zrodlo = ReplaySource(a.replay)
    else:
        zrodlo = BrainFlowSource(port=a.port, sztuczna=a.synthetic)
    dekoder = StreamDecoder(regula=VoteDecision())
    odbior = UdpReceiver(C.UDP_DEKODER_PORT, C.UDP_HOST)         # markery z flickers_rt.py
    nadawca = UdpSender(C.UDP_HOST, C.UDP_INTERFEJS_PORT)        # decyzje do flickers_rt.py

    print(f"CCA, kanały Cytona {C.KANALY} | okno {C.WINDOW_SEC} s, krok {C.STEP_SEC} s | "
          f"reguła {C.VOTE_K} z {C.VOTE_N}, próg przewagi {C.MIN_MARGIN}")
    if a.replay:
        print(f"ODTWARZANIE: {a.replay} (start i koniec migania z markerów w pliku)")
    print("Gotowy. Uruchom interfejs (ssvep-flickers). Zamknięcie interfejsu (ESC) albo Ctrl+C kończy.\n")

    folder_sesji = os.path.join(C.FOLDER_DANYCH, "sesje")
    os.makedirs(folder_sesji, exist_ok=True)
    znacznik = time.strftime("%Y%m%d_%H%M%S")
    plik_decyzji_sciezka = os.path.join(folder_sesji, f"decyzje_{znacznik}.csv")
    plik_decyzji = open(plik_decyzji_sciezka, "w", newline="")
    tabela = csv.writer(plik_decyzji)
    tabela.writerow(["id_migania", "t_od_startu_s"] + [f"wynik_{n}" for n in C.CELE] + ["przewaga", "glos", "decyzja"])

    try:
        while True:
            koniec = False
            for msg in odbior.poll():                            # markery wstawiane do strumienia EEG
                if msg.get("type") == "marker":
                    zrodlo.insert_marker(msg["value"])
                elif msg.get("type") == "quit":                  # interfejs został zamknięty
                    koniec = True
            if koniec:
                print("\nInterfejs zamknięty, kończę pracę dekodera.")
                break

            dane = zrodlo.read()                                 # nowe próbki od ostatniego odczytu
            if dane is None:                                     # koniec odtwarzanego pliku
                print("\nKoniec odtwarzanego nagrania.")
                break
            eeg, markery = dane
            wyniki = dekoder.push(eeg, markery) if eeg.shape[1] else []

            for rodzaj, id_ in dekoder.zdarzenia:
                print(f"\n--- {'START' if rodzaj == 'start' else 'KONIEC'} migania #{id_} ---")
            dekoder.zdarzenia.clear()

            for w in wyniki:
                wyniki_txt = "  ".join(f"{n} {s:5.2f}" for n, s in zip(C.CELE, w.scores))
                print(f"t={w.t_od_startu:5.1f} s | {wyniki_txt} | przewaga {w.przewaga:5.2f} | "
                      f"głos: {nazwa(w.glos):5s} | DECYZJA: {nazwa(w.decyzja)}")
                tabela.writerow([w.id_migania, w.t_od_startu] + [f"{x:.4f}" for x in w.scores]
                                + [f"{w.przewaga:.4f}", nazwa(w.glos), nazwa(w.decyzja)])
                nadawca.send({"type": "decision", "decision": None if w.decyzja is None else C.CELE[w.decyzja],
                              "margin": w.przewaga, "t": w.t_od_startu, "id": w.id_migania})
            time.sleep(0.02)                                     # dekoder odczytuje próbki co 20 ms
    except KeyboardInterrupt:
        print("\nPrzerwano (Ctrl+C).")
    finally:
        plik_decyzji.close()
        if a.replay:
            print(f"Zapisano: {plik_decyzji_sciezka}")
        else:
            plik = os.path.join(folder_sesji, f"sesja_{znacznik}.csv")
            zrodlo.zapisz(plik)
            print(f"Zapisano: {plik} (EEG z markerami) i {plik_decyzji_sciezka} (decyzje)")
        zrodlo.stop()
        odbior.close()

if __name__ == "__main__":
    main()