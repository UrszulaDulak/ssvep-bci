# start.py: uruchamia dekoder i interfejs jednym poleceniem.
# ssvep --port COM5   |   ssvep --port /dev/cu.usbserial-XXXX   |   ssvep --replay plik.csv
import subprocess
import sys
import time

def main():
    argumenty = sys.argv[1:]                                   # --port / --replay / --synthetic do dekodera
    dekoder = subprocess.Popen([sys.executable, "-m", "ssvep_rt.realtime_decoder"] + argumenty)
    time.sleep(3)                                              # czas na połączenie z Cytonem
    if dekoder.poll() is not None:                          
        sys.exit("Dekoder nie wystartował, sprawdź komunikat powyżej.")
    try:
        subprocess.run([sys.executable, "-m", "ssvep_rt.flickers_rt"])
    finally:
        try:
            dekoder.wait(timeout=10)                           # dekoder sam kończy pracę po zamknięciu interfejsu
        except subprocess.TimeoutExpired:
            dekoder.terminate()

if __name__ == "__main__":
    main()