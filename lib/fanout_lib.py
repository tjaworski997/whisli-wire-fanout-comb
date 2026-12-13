"""
Wspólna biblioteka grzebieni-przelotek (wire fan-out comb) whis.li.
Każdy wariant (złączka / liczba torów) to krótki skrypt z obiektem Config.

Układ współrzędnych:
  X  - wzdłuż listwy złączek
  Y  - pionowo; y=0 to dolna krawędź (strona złączek), wiązka wchodzi od góry
  Z  - od płyty montażowej (z=0 = powierzchnia płyty, tym też drukujemy na stół)

Wymaga: pip install build123d
"""
import math
from dataclasses import dataclass, field
from pathlib import Path

from build123d import (Text, Align, Box, Cylinder, Polygon, Plane, Pos, Rot, extrude,
                       offset, fillet, export_step, export_stl, Kind, Axis)


@dataclass
class Config:
    # --- tory przednie (główny grzebień) ---
    N: int = 22                 # liczba przewodów w przednim rzędzie
    PITCH: float = 5.2          # rozstaw złączek [mm]
    WIRE_D: float = 3.2         # średnica przewodu w izolacji (1,5 mm2 H07V-K ~3,0-3,4)
    WIRE_Z: float = 26.0        # oś przewodu nad płytą = wysokość wejścia złączki

    # --- kanał zbiorczy z daszkiem (opcjonalny, np. przewody do zacisków śrubowych) ---
    AUX_N: int = 0              # liczba przewodów w kanale (0 = brak kanału)
    AUX_SIDE: int = 1           # +1 = po prawej (patrząc na płytę), -1 = po lewej
    AUX_WALL: float = 2.5       # ścianka między grzebieniem a kanałem
    AUX_CLEAR: float = 1.6      # luz na szerokość
    AUX_H_CLEAR: float = 1.0    # luz na wysokość (pod daszkiem)

    # --- gniazdo zatrzaskowe ---
    LEADIN_W: float = 4.0       # faza wejściowa na górze zęba
    NECK_H: float = 0.8         # wysokość zatrzasku nad gniazdem
    GUIDE_H: float = 3.0        # prosty kanał prowadzący nad zatrzaskiem

    # --- bryła ---
    COMB_H: float = 10.0        # długość grzebienia (Y)
    FAN_LEN: float = 40.0       # długość wachlarza (wiązka -> grzebień)
    BUNDLE_D: float = 20.0      # średnica wiązki; kołyska = +1 mm
    SADDLE_LEN: float = 24.0
    SADDLE_W: float = 54.0
    PLATE_T: float = 3.0
    RIM_H: float = 8.0
    RIM_W: float = 3.0
    SIDE_W: float = 2.0

    # --- wypustki w wachlarzu ---
    PEG_STEP: float = 10.0
    PEG_W: float = 2.2
    PEG_L: float = 5.0
    STACK: float = 0.85         # ile szerokości przewodu zajmuje przewód w grupie (1 = płasko)

    # --- opaski ---
    TIE_W: float = 5.5
    TIE_T: float = 2.5
    TIE_WALL: float = 4.0       # ścianka kołyska-szczelina (przenosi naciąg opaski)
    TIE_PITCH: float = 12.0

    # --- uszy montażowe ---
    EAR_W: float = 18.0
    EAR_H: float = 20.0
    EAR_T: float = 8.0
    GUSSET_T: float = 4.0
    GUSSET_L: float = 10.0
    GUSSET_H: float = 14.0
    SCREW_D: float = 4.5
    SLOT_TRAVEL: float = 4.0
    # dolne mocowanie: "pocket" = wpuszczone kieszenie w półce nad grzebieniem (nie poszerza części),
    #                  "ears"   = uszy po bokach grzebienia
    BOTTOM_MOUNT: str = "pocket"
    POCKET_FLOOR: float = 6.0   # grubość dna kieszeni (to dociska wkręt)
    HEAD_D: float = 9.5         # łeb wkrętu M4 / 4,2 (pan head ~8 mm) + luz
    POCKET_INSET: float = 16.0  # odległość środka kieszeni od krawędzi grzebienia

    # --- logo ---
    LOGO: str = "whis.li"
    LOGO_SIZE: float = 4.0
    LOGO_DEPTH: float = 0.6


def smooth(u):
    return 3 * u * u - 2 * u ** 3


def build(c: Config):
    """Zwraca (part, info)."""
    ch_d = c.WIRE_D + 0.3
    ch_open = c.WIRE_D - 0.5
    r_ch = ch_d / 2
    neck_top = c.WIRE_Z + r_ch + c.NECK_H
    comb_top = neck_top + c.GUIDE_H
    deck_z = c.WIRE_Z - c.WIRE_D / 2 - 0.2
    xs = [(k - (c.N - 1) / 2) * c.PITCH for k in range(c.N)]

    y_fan0 = c.COMB_H
    y_fan1 = y_fan0 + c.FAN_LEN
    y_top = y_fan1 + c.SADDLE_LEN
    bar_margin = c.PITCH / 2 + 0.4 + 1.0 + c.SIDE_W

    # tory w wachlarzu: x końcowe, liczba przewodów
    lane_x = list(xs)
    lane_w = [1] * c.N
    xr_bar, xl_bar = max(xs) + bar_margin, min(xs) - bar_margin
    aux = None
    if c.AUX_N:
        aux_w = c.AUX_N * c.WIRE_D + c.AUX_CLEAR
        aux_h = c.WIRE_D + c.AUX_H_CLEAR
        edge = max(xs) if c.AUX_SIDE > 0 else -min(xs)
        xc = c.AUX_SIDE * (edge + c.PITCH / 2 + c.AUX_WALL + aux_w / 2)
        aux = (xc, aux_w, aux_h)
        if c.AUX_SIDE > 0:
            lane_x.append(xc); lane_w.append(c.AUX_N)
            xr_bar = xc + aux_w / 2 + 1.0 + c.SIDE_W
        else:
            lane_x.insert(0, xc); lane_w.insert(0, c.AUX_N)
            xl_bar = xc - aux_w / 2 - 1.0 - c.SIDE_W
    L = len(lane_x)
    n_wires = sum(lane_w)
    hw = [w * c.WIRE_D * c.STACK / 2 if w > 1 else c.WIRE_D / 2 for w in lane_w]   # pół-szerokość toru
    if aux:                              # tor kanału = pełna szerokość tunelu (ścianka nie zasłania wlotu)
        hw[-1 if c.AUX_SIDE > 0 else 0] = aux[1] / 2 - 1.0

    # wyjście z wiązki: tory rozłożone proporcjonalnie do liczby przewodów
    span = c.BUNDLE_D - c.WIRE_D
    cum, xb = 0, []
    for w in lane_w:
        xb.append(-span / 2 + span * (cum + w / 2) / n_wires)
        cum += w

    def path_x(k, y):
        u = (y_fan1 - y) / c.FAN_LEN
        return xb[k] + (lane_x[k] - xb[k]) * smooth(min(max(u, 0), 1))

    def edge_r(y):
        return max(c.SADDLE_W / 2, path_x(L - 1, y) + hw[-1] + 1.0 + c.SIDE_W)

    def edge_l(y):
        return min(-c.SADDLE_W / 2, path_x(0, y) - hw[0] - 1.0 - c.SIDE_W)

    # --- płyta tylna + żebro ---
    ys = [y_fan0 + c.FAN_LEN * i / 16 for i in range(1, 17)]
    right = [(xr_bar, 0), (xr_bar, y_fan0)] + [(edge_r(y), y) for y in ys] + [(c.SADDLE_W / 2, y_top)]
    left = [(-c.SADDLE_W / 2, y_top)] + [(edge_l(y), y) for y in reversed(ys)] + [(xl_bar, y_fan0), (xl_bar, 0)]
    outline = Polygon(*right, *left, align=None)
    outline = fillet(outline.vertices().filter_by_position(Axis.Y, -1, 1) +
                     outline.vertices().filter_by_position(Axis.Y, y_top - 1, y_top + 1), radius=2.5)
    part = extrude(outline, c.PLATE_T)
    part += extrude(outline, c.RIM_H) - extrude(offset(outline, -c.RIM_W, kind=Kind.INTERSECTION), c.RIM_H)

    # --- półka wachlarza + ścianki boczne ---
    fan_zone = Pos(0, (y_fan0 + y_fan1) / 2, 50) * Box(400, c.FAN_LEN, 100)
    part += extrude(outline, deck_z) & fan_zone
    part += (extrude(outline, comb_top) -
             extrude(offset(outline, -c.SIDE_W, kind=Kind.INTERSECTION), comb_top)) & fan_zone

    # --- grzebień ---
    def front_cutter(x):
        a, b, cw = ch_open, c.LEADIN_W, ch_d
        prof = Polygon((-a/2, c.WIRE_Z), (a/2, c.WIRE_Z), (a/2, neck_top), (cw/2, neck_top + 0.4),
                       (cw/2, comb_top - 0.5), (b/2, comb_top), (b/2, comb_top + 1),
                       (-b/2, comb_top + 1), (-b/2, comb_top), (-cw/2, comb_top - 0.5),
                       (-cw/2, neck_top + 0.4), (-a/2, neck_top), align=None)
        slot = extrude(Plane.XZ * prof, amount=c.COMB_H / 2 + 1, both=True)
        cyl = Rot(90, 0, 0) * Cylinder(r_ch, c.COMB_H + 2)
        return Pos(x, c.COMB_H / 2, 0) * (slot + Pos(0, 0, c.WIRE_Z) * cyl)

    bar = Pos((xr_bar + xl_bar) / 2, c.COMB_H / 2, comb_top / 2) * Box(xr_bar - xl_bar, c.COMB_H, comb_top)
    for x in xs:
        bar -= front_cutter(x)
    if aux:
        xc, aux_w, aux_h = aux          # tunel pod daszkiem, dno = półka wachlarza
        bar -= Pos(xc, c.COMB_H / 2, deck_z + aux_h / 2) * Box(aux_w, c.COMB_H + 2, aux_h)
        # faza wejściowa daszka od strony wachlarza
        bar -= Pos(xc, c.COMB_H, deck_z + aux_h) * Rot(45, 0, 0) * Box(aux_w, 2.0, 2.0)
    part += bar

    # --- kieszenie montażowe nad grzebieniem ---
    pockets = []
    if c.BOTTOM_MOUNT == "pocket":
        py = y_fan0 + c.HEAD_D / 2 + 0.6
        pockets = [(xr_bar - c.POCKET_INSET, py), (xl_bar + c.POCKET_INSET, py)]
    p_hx = c.SLOT_TRAVEL + c.HEAD_D / 2          # pół-wymiary kieszeni
    p_hy = c.HEAD_D / 2

    def hits_pocket(x, y, margin):
        return any(abs(x - px) < p_hx + margin and abs(y - py) < p_hy + margin for px, py in pockets)

    # --- wypustki ---
    peg_h = comb_top - deck_z
    peg_rows = []
    i = 1
    while y_fan1 - i * c.PEG_STEP - c.PEG_L / 2 > y_fan0 + 1.0:
        y = y_fan1 - i * c.PEG_STEP
        def bx(b, yy):                 # granica między torem b-1 i b
            return (path_x(b - 1, yy) + hw[b - 1] + path_x(b, yy) - hw[b]) / 2

        def groups_for(g):
            m = L // g if L % g == 0 else -(-L // g)
            b = sorted({int(L * j / m + 0.5) for j in range(1, m)})
            edges = [0] + b + [L]
            return b, [(edges[j], edges[j + 1]) for j in range(len(edges) - 1)]

        def fits(g):
            b, grp = groups_for(g)
            for lo, hi in grp:
                left = bx(lo, y) if lo > 0 else path_x(0, y) - hw[0] - 1.0
                right = bx(hi, y) if hi < L else path_x(L - 1, y) + hw[-1] + 1.0
                nw = sum(lane_w[lo:hi])
                need = max(nw * c.WIRE_D * c.STACK, c.WIRE_D + 0.2)
                if right - left - c.PEG_W < need:
                    return False
            return True

        g = next((g for g in range(1, L // 2 + 1) if fits(g)), None)
        bounds = groups_for(g)[0] if g else [L // 2]
        row = []
        for b in bounds:
            x = bx(b, y)
            if hits_pocket(x, y, c.PEG_L / 2 + 0.5):
                continue
            dy = 0.5
            ang = -math.degrees(math.atan2(bx(b, y + dy) - x, dy))
            peg = Box(c.PEG_W, c.PEG_L, peg_h)
            peg = fillet(peg.edges().filter_by(Axis.Z), radius=c.PEG_W / 2 - 0.05)
            part += Pos(x, y, deck_z + peg_h / 2) * Rot(0, 0, ang) * peg
            row.append(x)
        peg_rows.append((y_fan1 - y, len(row)))
        i += 1

    # --- siodło z kołyską i 2 opaskami ---
    bundle_z = deck_z + c.BUNDLE_D / 2 + 0.5
    sad_h = bundle_z
    yc_s = y_fan1 + c.SADDLE_LEN / 2
    saddle = Pos(0, yc_s, sad_h / 2) * Box(c.SADDLE_W, c.SADDLE_LEN, sad_h)
    saddle -= Pos(0, yc_s, bundle_z) * Rot(90, 0, 0) * Cylinder(c.BUNDLE_D / 2 + 0.5, c.SADDLE_LEN + 2)
    x_tie = c.BUNDLE_D / 2 + 0.5 + c.TIE_WALL + c.TIE_T / 2
    for yt in (yc_s - c.TIE_PITCH / 2, yc_s + c.TIE_PITCH / 2):
        for sx in (-1, 1):
            saddle -= Pos(sx * x_tie, yt, sad_h / 2) * Box(c.TIE_T, c.TIE_W, sad_h + 2)
        saddle -= Pos(0, yt, c.TIE_T / 2 - 0.01) * Box(2 * x_tie + c.TIE_T, c.TIE_W, c.TIE_T + 0.02)
    part += saddle

    if c.LOGO:
        cheek_x = (x_tie + c.TIE_T / 2 + c.SADDLE_W / 2) / 2
        txt = Text(c.LOGO, font_size=c.LOGO_SIZE, align=(Align.CENTER, Align.CENTER))
        part -= Pos(cheek_x, yc_s, sad_h - c.LOGO_DEPTH) * Rot(0, 0, 90) * extrude(txt, c.LOGO_DEPTH + 1)

    # --- uszy montażowe ---
    def ear(cx_inner, sx, yc, body_x):
        cx = sx * (cx_inner + c.EAR_W / 2)
        x_out = cx_inner + c.EAR_W
        x_in = min(body_x(yc - c.EAR_H / 2), body_x(yc + c.EAR_H / 2)) - 2.0
        e = Pos(sx * (x_in + x_out) / 2, yc, c.EAR_T / 2) * Box(x_out - x_in, c.EAR_H, c.EAR_T)
        slot = (Pos(cx, yc, c.EAR_T / 2) * Box(2 * c.SLOT_TRAVEL, c.SCREW_D, c.EAR_T + 2)
                + Pos(cx - c.SLOT_TRAVEL, yc, c.EAR_T / 2) * Cylinder(c.SCREW_D / 2, c.EAR_T + 2)
                + Pos(cx + c.SLOT_TRAVEL, yc, c.EAR_T / 2) * Cylinder(c.SCREW_D / 2, c.EAR_T + 2))
        for gy in (yc - c.EAR_H / 2 + c.GUSSET_T / 2, yc + c.EAR_H / 2 - c.GUSSET_T / 2):
            bx = body_x(gy) - 0.5
            tri = Polygon((sx * bx, c.EAR_T - 0.01), (sx * (cx_inner + c.GUSSET_L), c.EAR_T - 0.01),
                          (sx * bx, c.EAR_T + c.GUSSET_H), align=None)
            e += Pos(0, gy, 0) * extrude(Plane.XZ * tri, amount=c.GUSSET_T / 2, both=True)
        return e, slot

    ears = [] if pockets else [
            (xr_bar, 1, c.EAR_H / 2, lambda y: xr_bar if y <= y_fan0 else edge_r(y)),
            (-xl_bar, -1, c.EAR_H / 2, lambda y: -xl_bar if y <= y_fan0 else -edge_l(y))]
    ears += [(c.SADDLE_W / 2, 1, yc_s, lambda y: c.SADDLE_W / 2),
            (c.SADDLE_W / 2, -1, yc_s, lambda y: c.SADDLE_W / 2)]
    for cx_in, sx, yc, bfn in ears:
        e, slot = ear(cx_in, sx, yc, bfn)
        part += e
        part -= slot

    for px, py in pockets:
        top = deck_z + 1
        part -= Pos(px, py, c.POCKET_FLOOR + (top - c.POCKET_FLOOR) / 2) * (
            Box(2 * c.SLOT_TRAVEL, c.HEAD_D, top - c.POCKET_FLOOR)
            + Pos(-c.SLOT_TRAVEL, 0, 0) * Cylinder(c.HEAD_D / 2, top - c.POCKET_FLOOR)
            + Pos(c.SLOT_TRAVEL, 0, 0) * Cylinder(c.HEAD_D / 2, top - c.POCKET_FLOOR))
        part -= Pos(px, py, c.POCKET_FLOOR / 2) * (
            Box(2 * c.SLOT_TRAVEL, c.SCREW_D, c.POCKET_FLOOR + 2)
            + Pos(-c.SLOT_TRAVEL, 0, 0) * Cylinder(c.SCREW_D / 2, c.POCKET_FLOOR + 2)
            + Pos(c.SLOT_TRAVEL, 0, 0) * Cylinder(c.SCREW_D / 2, c.POCKET_FLOOR + 2))

    info = dict(comb_top=comb_top, deck_z=deck_z, peg_h=peg_h, tooth_min=c.PITCH - ch_d,
                n_wires=n_wires, peg_rows=peg_rows, W=xr_bar - xl_bar, aux=aux)
    return part, info


def build_and_export(c: Config, out_dir, name):
    part, info = build(c)
    out_dir = Path(out_dir)
    export_step(part, str(out_dir / f"{name}.step"))
    export_stl(part, str(out_dir / f"{name}.stl"), tolerance=0.01, angular_tolerance=0.1)
    bb = part.bounding_box()
    print(f"{name}: valid={part.is_valid}  bbox X={bb.size.X:.1f} Y={bb.size.Y:.1f} "
          f"Z={bb.size.Z:.1f} mm  volume={part.volume/1000:.1f} cm3")
    print(f"  przewodów={info['n_wires']} comb_top={info['comb_top']:.2f} deck_z={info['deck_z']:.2f} "
          f"peg_h={info['peg_h']:.2f} tooth_min={info['tooth_min']:.2f}")
    for d, n in info["peg_rows"]:
        print(f"  rząd {d:.0f} mm pod wiązką: {n} wypustek")
    return part, info
