# whis.li wire fan-out comb

Drukowane 3D grzebienie-przelotki porządkujące wiązkę przewodów przed listwą złączek.
Wiązka wchodzi od góry, jest mocowana dwiema opaskami w siodle, rozchodzi się wachlarzem
z wypustkami prowadzącymi i trafia w zatrzaskowe gniazda grzebienia dokładnie nad złączkami.

## Warianty

| Katalog | Złączki | Przewody | Status |
|---|---|---|---|
| `Phoenix Contact PT 2,5 mm 3209510/22` | PT 2,5, rozstaw 5,2 mm | 22 × 1,5 mm² | wysokość wejścia (26 mm) do weryfikacji |
| `Hager KN/26 (20+6)` | KN26 QuickConnect | 20 push-in (rozstaw 5,0 mm) + 6 w kanale z daszkiem | wymiary założone, do weryfikacji |

Każdy katalog zawiera `fanout_comb.py` (parametry) oraz wygenerowane `.step` (Fusion 360) i `.stl` (druk).

## Generowanie

```bash
pip install build123d
cd "Hager KN/26 (20+6)"
python fanout_comb.py
```

Cała geometria jest w `lib/fanout_lib.py` (klasa `Config` z parametrami domyślnymi).

## Druk

PETG lub ASA, tyłem na stół, bez podpór, warstwa 0,2 mm, 4 obrysy, 15–30 % gyroid.
Wkręty M4 / 4,2 × 16 mm, otwory podłużne dają ±4 mm regulacji wzdłuż listwy.
