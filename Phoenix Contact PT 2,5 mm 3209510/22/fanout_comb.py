"""
Grzebień-przelotka whis.li: Phoenix Contact PT 2,5 (3209510), 22 przewody 1,5 mm2.
Wspólna geometria: ../../lib/fanout_lib.py     Uruchomienie: python fanout_comb.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "lib"))
from fanout_lib import Config, build_and_export  # noqa: E402

cfg = Config(
    N=22,
    PITCH=5.2,       # szerokość złączki PT 2,5
    WIRE_D=3.2,      # 1,5 mm2 H07V-K
    WIRE_Z=26.0,     # ZAŁOŻENIE: wysokość wejścia przewodu nad płytą (szyna 35x7,5) - zmierzyć
    BUNDLE_D=20.0,   # 22 x 1,5 mm2: teoria 17,4, realnie 18-20
)

if __name__ == "__main__":
    build_and_export(cfg, HERE, f"fanout_comb_PT2.5_{cfg.N}x{cfg.PITCH}_wz{cfg.WIRE_Z:g}")
