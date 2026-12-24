"""Run the studies and draw the summary figure (lines: Python, dots: LTspice)."""
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from img_model import IMG, simulate, metrics

# LTspice samples from img_4stage.cir: t (ns), V after stages 1..4 (kV)
SP_T = np.array([0,20,40,60,80,100,120,140,160,180,200,240,280,320,360,400,450,500,550])
SP_V = np.array([
 [0,32.56,60.76,82.19,97.55,107.52,112.85,114.24,112.36,107.89,101.40,84.46,65.16,46.10,29.02,14.87,1.82,-6.31,-10.33],
 [0,60.30,117.75,161.60,193.17,213.89,225.18,228.52,225.21,216.60,203.90,170.33,131.81,93.59,59.24,30.69,4.28,-12.26,-20.51],
 [0,83.06,170.85,238.09,286.78,319.01,336.94,342.76,338.51,326.12,307.46,257.59,199.93,142.46,90.65,47.48,7.39,-17.84,-30.55],
 [0,100.69,219.95,311.59,378.27,422.79,448.06,456.93,452.17,436.40,412.06,346.24,269.51,192.76,123.28,65.23,11.15,-23.03,-40.41]])

INK, MUT, GRID = "#1c1c1c", "#6b6b6b", "#e4e4e4"
RAMP = ["#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]
CAT = ["#257de0", "#f47230", "#00b894"]
plt.rcParams.update({"font.size": 10, "axes.edgecolor": MUT, "axes.labelcolor": INK,
    "xtick.color": MUT, "ytick.color": MUT, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": .8, "axes.titlesize": 11,
    "axes.titlelocation": "left", "axes.titleweight": "bold", "axes.axisbelow": True})
fig, ax = plt.subplots(2, 2, figsize=(12, 8.2), constrained_layout=True)

# (a) voltage adds stage by stage
m = IMG(4); r = simulate(m); t = r["t"] * 1e9
a = ax[0, 0]
Vn = r["Vnode"] / 1e3
for j in range(4):
    a.plot(t, Vn[:, j], color=RAMP[j], lw=2)
    a.plot(SP_T, SP_V[j], "o", ms=5, mfc="white", mec=RAMP[j], mew=1.3)
    k = np.argmax(Vn[:, j]); a.text(t[k], Vn[k, j] + 9, f"{j+1} stage{'s' if j else ''}", color=INK, ha="center")
a.set(title="4 stages: each adds about 114 kV", xlabel="Time (ns)", ylabel="Line voltage (kV)", xlim=(0, 600), ylim=(-50, 510))
a.text(.98, .93, "line: Python solver\ncircles: LTspice", transform=a.transAxes, ha="right", va="top", color=MUT)
err = max(np.abs(np.interp(SP_T, t, Vn[:, j]) - SP_V[j]).max() for j in range(4))
print(f"max Python-LTspice difference {err:.2f} kV")

# (b) load sweep
a = ax[0, 1]
scale = np.geomspace(.3, 3, 25); P, E = [], []
for s in scale:                                     # only the load changes; the line stays put
    q = IMG(4, R_load=m.R_load * s); x = metrics(q, simulate(q, t_end=2000e-9, n_sub=20))
    P.append(x["Ppk"] / 1e9); E.append(x["eff"] * 100)
P, E = np.array(P), np.array(E)
a.plot(scale * m.R_load, P, color=CAT[0], lw=2)
a.plot([3.3388, 6.6777, 10, 11, 12, 13.3554, 20], [26.826, 31.279, 30.005, 29.369, 29.310, 29.276, 28.243],
       "o", ms=5, mfc="white", mec=CAT[0], mew=1.3)      # LTspice, img_4stage_loadsweep.cir
a.axvline(m.R_load, color=MUT, lw=1, ls="--")
a.text(m.R_load * 1.05, 10, f"matched load, {m.R_load:.2f} Ω", color=MUT)
a.text(.98, .06, "line: Python solver\ncircles: LTspice", transform=a.transAxes, ha="right", color=MUT)
a.set(title="4 stages: peak power is flat near the match", xlabel="Load resistance (Ω)", ylabel="Peak load power (GW)", ylim=(0, 35), xlim=(0, 20.5))
print("load sweep opt", scale[P.argmax()] * m.R_load, P.max(), "eff at .3/1/3", E[0], E[12], E[-1])
for s in (.5, 1, 2): print(s, np.interp(s, scale, P), np.interp(s, scale, E))

# (c) benchmark + (d) trigger order
b = IMG(30, 2, Z1=1.1171333, R_load=33.514); jt = np.arange(30) * b.tau
runs = {"sequential": jt, "simultaneous": 0 * jt, "reversed": jt[::-1]}
R = {k: simulate(b, v) for k, v in runs.items()}
a = ax[1, 0]; r = R["sequential"]
a.plot(r["t"] * 1e9, r["P"] / 1e9, color=CAT[0], lw=2)
a.axhline(458, color=MUT, lw=1, ls="--"); a.text(590, 468, "Rose et al. 2024 peak: 458 GW", color=MUT, ha="right")
a.set(title="30-stage check: 458.1 GW, matching the paper", xlabel="Time (ns)", ylabel="Load power (GW)", xlim=(0, 600), ylim=(0, 640))
a = ax[1, 1]
pos = {"sequential": (292, 235), "simultaneous": (182, 515), "reversed": (238, 602)}
for (k, r), c in zip(R.items(), CAT):
    a.plot(r["t"] * 1e9, r["P"] / 1e9, color=c, lw=2, label=k)
    x = metrics(b, r)
    seg = np.abs(r["Vseg"]).max(0); nom = np.abs(R["sequential"]["Vseg"]).max(0)
    print(k, {q: float(round(v, 9)) if v < 1 else float(round(v)) for q, v in x.items()}, "Vsw max kV", r["Vsw"].max()/1e3, "worst seg V / sequential", (seg / nom).max(), "at seg", (seg/nom).argmax()+1, "last seg", (seg/nom)[-1])
a.legend(frameon=False, title="Trigger order", alignment="left")
a.set(title="30 stages: trigger order reshapes the pulse", xlabel="Time (ns)", ylabel="Load power (GW)", xlim=(0, 600), ylim=(0, 640))
fig.savefig("plots/img_results.png", dpi=150, facecolor="white")
