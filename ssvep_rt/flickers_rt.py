# flickers_rt.py: interfejs. Wyświetla cztery migające ikony chwytów, wysyła markery do dekodera
# i ogłasza głosem nowy chwyt na podstawie decyzji z realtime_decoder.py.
import os
import subprocess
import sys
import time
from psychopy import visual, core, event, sound
from . import config as C
from .udp_link import UdpSender, UdpReceiver
from .decision import ZmianaChwytu

FOLDER = os.path.dirname(os.path.abspath(__file__))         

names = C.CELE
frames = [8, 7, 6, 5]                                          # długość jednego cyklu migania w klatkach
frames_on = [4, 4, 3, 3]                                       # ile klatek z cyklu ikona jest widoczna
positions = [(0, 250), (0, -250), (-450, 0), (450, 0)]
AREA = {"fist": 11141, "open": 22866, "pinch": 17209, "point": 19217}   # pole ikony w pikselach 
sizes = [round(250 * (max(AREA.values()) / AREA[n]) ** 0.5) for n in names]


def przygotuj_glosy():
    """Nagrania nazw chwytów robi syntezator mowy systemu, raz, PRZED otwarciem okna.
    Syntezator blokuje program na czas mówienia, dlatego w trakcie migania odtwarzamy tylko gotowe pliki."""
    folder = os.path.join(C.FOLDER_DANYCH, C.FOLDER_DZWIEKOW)
    os.makedirs(folder, exist_ok=True)
    pliki = {n: os.path.join(folder, f"{n}.wav") for n in names}
    brakujace = {n: p for n, p in pliki.items() if not os.path.exists(p)}
    if brakujace:
        print("Tworze nagrania nazw chwytow:", ", ".join(brakujace))
        if sys.platform == "darwin":                            # Mac: polecenie say, głos angielski
            for n, p in brakujace.items():
                polecenie = ["say", "-o", p, "--data-format=LEI16@22050", n]
                if subprocess.run(polecenie[:1] + ["-v", C.GLOS] + polecenie[1:]).returncode != 0:
                    print(f"Brak glosu {C.GLOS}, uzywam domyslnego glosu systemu.")
                    subprocess.run(polecenie, check=True)
        else:                                                   # Windows / Linux: pyttsx3, głos angielski
            import pyttsx3
            silnik = pyttsx3.init()
            angielskie = [v for v in silnik.getProperty("voices")
                          if "english" in v.name.lower() or "en" in str(v.languages).lower()]
            if angielskie:
                silnik.setProperty("voice", angielskie[0].id)
            for n, p in brakujace.items():
                silnik.save_to_file(n, p)
            silnik.runAndWait()
    return pliki

def marker(wartosc, opis=""):
    """Wysyła marker do dekodera i wypisuje go w konsoli."""
    udp_do_dekodera.send({"type": "marker", "value": int(wartosc), "t": time.time()})
    print(f"   [marker {wartosc}] {opis}")

def markery_ikon(baza, tekst):
    """Cztery markery (po jednym na ikonę), wysyłane w chwili wyświetlenia następnej klatki."""
    for i, nazwa in enumerate(names):
        win.callOnFlip(marker, baza + i + 1, f"{tekst}: {nazwa}")

def powiedz(nazwa):
    """Odtwarza nagranie nazwy chwytu; poprzednie nagranie jest przerywane."""
    for g in glosy.values():
        g.stop()
    glosy[nazwa].play()


def main():
    global win, glosy, udp_do_dekodera                         # używane też w funkcjach marker, markery_ikon i powiedz

    pliki_glosow = przygotuj_glosy()
    udp_do_dekodera = UdpSender(C.UDP_HOST, C.UDP_DEKODER_PORT)
    udp_z_dekodera = UdpReceiver(C.UDP_INTERFEJS_PORT, C.UDP_HOST)

    win = visual.Window(fullscr=True, color=[-1, -1, -1], units="pix")
    win.recordFrameIntervals = True

    fps = win.getActualFrameRate()
    print(f"Zmierzone odswiezanie monitora: {fps if fps is None else round(fps, 2)} Hz")
    if fps is None or abs(fps - 60) > 1.0:
        print("UWAGA: odswiezanie inne niz 60 Hz -> sprawdź faktyczne czestotliwosci migania")

    glosy = {n: sound.Sound(p) for n, p in pliki_glosow.items()}
    for g in glosy.values():                                   # rozgrzewka dźwięku
        g.setVolume(0.0); g.play(); core.wait(0.4); g.stop(); g.setVolume(1.0)

    stims = [visual.ImageStim(win, image=os.path.join(FOLDER, "ikony", f"{n}.png"), size=(s, s), pos=pos)
             for n, s, pos in zip(names, sizes, positions)]
    podpis = visual.TextStim(win, text=C.PODPIS, units="norm", pos=(0.97, -0.96), height=0.035,
                             color=(0.4, 0.4, 0.4), anchorHoriz="right", anchorVert="bottom")
    for i in range(120):                                       # 2 s rozgrzewki okna
        for stim in stims:
            stim.opacity = 1.0 if (i // 2) % 2 == 0 else 0.0
            stim.draw()
        podpis.draw()
        win.flip()
    for stim in stims:
        stim.opacity = 1.0
    win.nDroppedFrames = 0
    win.frameIntervals = []

    miganie = False
    n_klatek = 0                                               # ile klatek migania minęło od startu
    chwyt = ZmianaChwytu()                                     # kiedy ogłosić nowy chwyt

    try:
        print("SPACJA wlacza/wylacza miganie. Patrz na dowolna ikone: po zmianie chwytu uslyszysz jego nazwe. ESC konczy.")

        while True:
            klawisze = event.getKeys(keyList=["space", "escape"])
            if "escape" in klawisze:
                break

            if "space" in klawisze:
                if miganie:
                    miganie = False
                    print("STOP migania")
                    markery_ikon(C.MARK_REST, "STOP migania")
                else:
                    miganie = True
                    n_klatek = 0
                    chwyt.reset()
                    print("START migania")
                    markery_ikon(C.MARK_FLICKER, "START migania")

            # Decyzje z dekodera
            for msg in udp_z_dekodera.poll():
                if msg.get("type") != "decision" or not miganie:
                    continue
                nowy = chwyt.update(msg.get("decision"), msg.get("t", 0.0))
                if nowy is not None:
                    win.callOnFlip(marker, C.MARK_CHWYT + names.index(nowy) + 1, f"CHWYT: {nowy}")
                    win.callOnFlip(powiedz, nowy)
                    print(f">>> CHWYT: {nowy} ({msg.get('t', 0):.1f} s od startu migania)")

            # Rysowanie
            for i, stim in enumerate(stims):
                stim.opacity = 1.0 if (not miganie or n_klatek % frames[i] < frames_on[i]) else 0.0
                stim.draw()
            if miganie:
                n_klatek += 1
            podpis.draw()
            win.flip()

        if miganie:
            marker(C.MARK_REST + 1, "STOP migania (ESC)")
            core.wait(1.0)

    finally:
        udp_do_dekodera.send({"type": "quit"})                 # dekoder kończy pracę i zapisuje sesję
        print(f"Zgubione klatki: {getattr(win, 'nDroppedFrames', None)} (0 = miganie bylo czyste)")
        win.close()
        udp_z_dekodera.close()
        core.quit()


if __name__ == "__main__":
    main()