"""
Grzebień-przelotka whis.li: Hager KN26 (N/E/P) QuickConnect, 20 push-in + 6 śrubowych.
Wspólna geometria: ../../lib/fanout_lib.py     Uruchomienie: python fanout_comb.py

ZAŁOŻENIA (do weryfikacji suwmiarką, potem poprawić tutaj):
  - blok 105 x 33 x 34 mm (dane Hager)
  - push-in: 20 szt. co 5,0 mm, środek listwy = środek bloku
    (wyliczone z KN26 vs KN18N: moduł 15 mm = 1 śruba + 3 push-in;
     test: środek 1. do środka 20. otworu powinno dać ~95 mm)
  - wysokość wejścia push-in nad płytą (z uchwytem VZ710/VZ711): 30 mm
  - wszystkie 26 przewodów 1,5 mm2 w jednej wiązce, wiązka od góry

6 przewodów do zacisków śrubowych idzie razem jednym szerokim kanałem z daszkiem
z boku grzebienia (AUX_SIDE), dalej formowane ręcznie do zacisków.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "lib"))
from fanout_lib import Config, build_and_export  # noqa: E402

cfg = Config(
    N=20,              # push-in
    PITCH=5.0,         # ZAŁOŻENIE: rozstaw push-in
    WIRE_D=3.2,
    WIRE_Z=30.0,       # ZAŁOŻENIE: wysokość wejścia push-in nad płytą
    AUX_N=6,           # przewody do zacisków śrubowych - wspólny kanał z daszkiem
    AUX_SIDE=1,        # +1 prawa strona, -1 lewa (patrząc na płytę)
    COMB_H=12.0,
    BUNDLE_D=22.0,     # 26 x 1,5 mm2: teoria ~19, realnie 20-22
)

if __name__ == "__main__":
    build_and_export(cfg, HERE, f"fanout_comb_KN26_{cfg.N}+{cfg.AUX_N}_wz{cfg.WIRE_Z:g}")
