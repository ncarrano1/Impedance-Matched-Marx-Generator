"""Draw the 4-stage IMG as an LTspice .asc (one row per stage)."""
from img_model import IMG
m = IMG(4)
W, S, D = [], [], []
wire = lambda a, b, c, d: W.append(f"WIRE {a} {b} {c} {d}")
flag = lambda x, y, n: W.append(f"FLAG {x} {y} {n}")
def sym(kind, x, y, rot, name, val=None, attrs=()):
    S.append(f"SYMBOL {kind} {x} {y} {rot}")
    if rot == "R90":
        S.extend(["WINDOW 0 0 56 VBottom 2", f"WINDOW 3 {72 if name.startswith('RSW') else 32} 56 VTop 2"])
    if name.startswith("T"):
        S.extend(["WINDOW 0 0 -52 Bottom 2", "WINDOW 3 0 92 Top 2"])
    S.append(f"SYMATTR InstName {name}")
    if val: S.append(f"SYMATTR Value {val}")
    S.extend(f"SYMATTR {k} {v}" for k, v in attrs)
for j in range(1, 5):
    y = 224 * (j - 1)
    inn = "0" if j == 1 else f"r{j-1}"
    out = "load" if j == 4 else f"r{j}"
    wire(-32, y, 32, y); flag(-32, y, inn)
    # R90: cap pins at x-0,x-64; res/ind pins at x-16,x-96 ; y+16
    sym("cap", 96, y - 16, "R90", f"C{j}", "{Cs}", [("SpiceLine", "IC={V0}")])
    wire(96, y, 160, y)
    sym("ind", 256, y - 16, "R90", f"L{j}", "{Ls}", [("SpiceLine", "IC=0 Rser=0")])
    wire(240, y, 304, y)
    sym("res", 400, y - 16, "R90", f"R{j}", "{Rs}")
    wire(384, y, 448, y)
    sym("res", 544, y - 16, "R90", f"RSW{j}",
        f"R=1u+1e5*exp(-limit((time-{j-1}*tau)/tsw,0,60))")
    wire(528, y, 848, y)
    sym("tline", 896, y + 16, "R0", f"T{j}", f"Td={{tau}} Z0={{{j}*Z1}}")
    wire(848, y + 32, 832, y + 32); wire(832, y + 32, 832, y + 64); flag(832, y + 64, "0")
    wire(944, y + 32, 960, y + 32); wire(960, y + 32, 960, y + 64); flag(960, y + 64, "0")
    wire(944, y, 1072, y); flag(1072, y, out)
    if j == 4:
        wire(1072, y, 1136, y); wire(1136, y, 1136, y + 16)
        sym("res", 1120, y, "R0", "RLOAD", "{RL}")
        wire(1136, y + 80, 1136, y + 96); flag(1136, y + 96, "0")
T = lambda x, y, s: D.append(f"TEXT {x} {y} Left 2 {s}")
T(-32, 832, f"!.param Cs={m.Cs:.6g} Ls={m.Ls:.6g} Rs={m.Rs:.6g} V0={m.V_brick:.6g}")
T(-32, 864, f"!.param Z1={m.Z1:.7g} tau={m.tau:.6g} RL={m.R_load:.7g} tsw={m.t_sw:.3g}")
T(-32, 896, "!.tran 0 600n 0 0.1n uic")
T(-32, 928, "!.meas tran Vpk MAX V(load)")
T(-32, 960, "!.meas tran Ppk PARAM Vpk*Vpk/RL")
T(-32, 992, "!.meas tran Eload INTEG V(load)*V(load)/RL")
T(-32, 1024, f"!.meas tran eff PARAM Eload/{m.E0:.6g}")
T(-32, 1056, "!.options plotwinsize=0")
T(-32, -112, ";4-stage impedance-matched Marx generator: each row is one stage (charged brick + switch) feeding a line segment of impedance j*Z1")
open("img_4stage.asc", "w", newline="\n").write("\n".join(["Version 4", "SHEET 1 1500 1200"] + W + S + D) + "\n")
