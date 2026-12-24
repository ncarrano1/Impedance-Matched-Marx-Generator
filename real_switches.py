"""Does a prefire still fire the whole 10-stage IMG once switches have capacitance and a breakdown delay?"""
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from img_model import IMG, simulate, real_switch

N = 10
KW = dict(n_sub=20, full=False)
only = np.where(np.eye(N, dtype=bool), 0, np.inf)      # row k: only stage k+1 fires
cascades = lambda r: int((np.isfinite(r["t_close"]).sum(1) == N).sum())
P0 = simulate(IMG(N), **KW)["P"].max()
base = real_switch(0.6)
print(f"breakdown delay at self-break, 60 % operating point: {base.t_delay*1e9:.1f} ns")

R = simulate(base, only, **KW)
print("60 %, 50 pF: stages closed", np.isfinite(R["t_close"]).sum(1),
      "\n  last closure (ns)", (R["t_close"].max(1) * 1e9).round(0), "\n  peak power / normal", (R["P"].max(0) / P0).round(2))

print("\noperating point | delay | prefires (of 10) that fire the whole stack: progress kept / progress reset")
for f in (.6, .55, .5, .45, .4, .35):
    a, b = (cascades(simulate(real_switch(f, heal=h), only, **KW)) for h in (False, True))
    print(f"{100*f:.0f} % | {real_switch(f).t_delay*1e9:4.1f} ns | {a} / {b}")

fire = np.arange(N) * base.tau + 100e-9 + 2e-9 * np.random.default_rng(1).standard_normal((1000, N))
j = simulate(base, fire, **KW); p = j["P"].max(0) / P0
print(f"\n2 ns jitter: peak power {100*(p.mean()-1):+.1f} %, self-breaks in {100*(j['t_close'] < fire-1e-12).any(1).mean():.0f} % of shots")

delays, caps = [0, 6, 12, 24, 48], [0, 20, 50, 100, 200]
grid = {h: np.array([[cascades(simulate(IMG(N, v_break=1/.6, t_delay=d*1e-9, C_sw=c*1e-12, heal=h), only, **KW))
                      for d in delays] for c in caps]) for h in (False, True)}
print("\nkept\n", grid[False], "\nreset\n", grid[True])

INK, MUT, GRID, CAT = "#1c1c1c", "#6b6b6b", "#e4e4e4", ["#257de0", "#f47230", "#00b894"]
plt.rcParams.update({"font.size": 10, "axes.edgecolor": MUT, "axes.labelcolor": INK,
    "xtick.color": MUT, "ytick.color": MUT, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": .8, "axes.titlesize": 11,
    "axes.titlelocation": "left", "axes.titleweight": "bold", "axes.axisbelow": True})
fig, ax = plt.subplots(2, 2, figsize=(12, 8.6), constrained_layout=True)
k = np.arange(1, N + 1)

a = ax[0, 0]
ideal = simulate(IMG(N, v_break=1/.6), only, **KW)["t_close"][4] * 1e9
a.plot(k, ideal, "-o", ms=5, lw=2, color=CAT[0], label="instant breakdown, no capacitance")
a.plot(k, R["t_close"][4] * 1e9, "-o", ms=5, lw=2, color=CAT[1], label="12 ns delay, 50 pF")
SP = [60.07, 46.14, 33.01, 17.80, 0, 16.61, 29.23, 38.42, 46.14, 51.91]   # sim/img_10stage_prefire_real.cir
a.plot(k, SP, "o", ms=10, mfc="none", mec=INK, mew=1.2, label="LTspice")
a.legend(frameon=False, loc="upper center")
a.set(title="Stage 5 prefires: slower, but every stage still closes", xlabel="Stage", ylabel="Time it closes (ns)",
      xticks=k, ylim=(-3, 90))

a = ax[0, 1]
for c, col in zip((0, 50, 200), CAT):
    w = simulate(IMG(N, C_sw=c*1e-12), only, t_end=300e-9, **KW)["Vsw_max"] / 200e3
    np.fill_diagonal(w, 0); a.plot(k, w.max(1), "-o", ms=5, lw=2, color=col, label=f"{c} pF")
for f in (.6, .5):
    a.axhline(1/f, color=MUT, lw=1, ls="--"); a.text(.68, 1/f - .03, f"self-break at {100*f:.0f} %", color=MUT, va="top", fontsize=9)
a.legend(frameon=False, title="Switch capacitance", alignment="left", loc="upper center")
a.set(title="Capacitance softens the overvoltage only a little", xlabel="Stage that prefires",
      ylabel="Worst voltage on another switch\n(x charge voltage)", xticks=k, ylim=(1, 3.5), xlim=(.6, 10.4))

cmap = LinearSegmentedColormap.from_list("b", ["#ffffff", "#9dc8f7", "#338ced", "#0e3d7e"])
for a, h, ttl in ((ax[1, 0], False, "Whole-stack prefires if breakdown progress is kept"),
                  (ax[1, 1], True, "Whole-stack prefires if progress resets between peaks")):
    g = grid[h]; a.imshow(g, cmap=cmap, vmin=0, vmax=10, aspect="auto", origin="lower"); a.grid(False)
    for (y, x), v in np.ndenumerate(g):
        a.text(x, y, v, ha="center", va="center", color="white" if v >= 6 else INK)
    a.add_patch(plt.Rectangle((1.5, 1.5), 1, 1, fill=False, ec=CAT[1], lw=2.5))
    a.set(title=ttl, xlabel="Breakdown delay at self-break voltage (ns)", ylabel="Switch capacitance (pF)")
    a.set_xticks(range(len(delays)), delays); a.set_yticks(range(len(caps)), caps)
fig.supxlabel("Lower panels: number of the 10 possible prefires that fire every stage, run at 60 % of self-break. Orange box: baseline case.",
              fontsize=10, color=MUT)
fig.savefig("plots/img_real_switches.png", dpi=150, facecolor="white")
