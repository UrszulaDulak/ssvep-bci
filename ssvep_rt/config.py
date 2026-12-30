import os

FOLDER_DANYCH = os.path.join(os.path.expanduser("~"), "ssvep_rt_dane")   # tu zapisują się sesje/ i dzwieki/
FS = 250                                
CELE = ["fist", "open", "pinch", "point"]
CZESTOTLIWOSCI = {"fist": 60 / 8, "open": 60 / 7, "pinch": 60 / 6, "point": 60 / 5}  
KANALY = [2, 4, 5]
MARK_FLICKER = 20                                   # start migania
MARK_REST = 30                                      # stop migania
MARK_CHWYT = 40                                     # ogłoszenie nowego chwytu
BP_LO, BP_HI, BP_ORDER = 5.0, 35.0, 4             
NOTCH_HZ, NOTCH_Q = 50.0, 30.0    
WINDOW_SEC = 3.0                          
STEP_SEC = 0.5                                   
CCA_HARMONICS = [1, 2]                              
VOTE_N, VOTE_K = 3, 2
MIN_MARGIN = 0.05
POTWIERDZENIE_S = 0
FOLDER_DZWIEKOW = "dzwieki"         
GLOS = "Samantha"                    # głos angielski na Macu; po zmianie usuń folder dzwieki/ w FOLDER_DANYCH
UDP_HOST = "127.0.0.1"
UDP_DEKODER_PORT = 5005              # interfejs -> dekoder (markery)
UDP_INTERFEJS_PORT = 5006            # dekoder -> interfejs (decyzje)
PODPIS = "Urszula Dulak · Projekt inżynierski AGH Kraków · 2027"      