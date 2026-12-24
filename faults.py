"""Timing faults in a 10-stage IMG: random jitter, one late switch, one prefire."""
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from img_model import IMG, simulate

N, VB = 10, 2.0                       # self-break at 2x charge voltage (run at 50 %)
SEQ, OFF = np.arange(N) * 1.51e-9, 100e-9
KW = dict(n_sub=20, full=False)
Z = np.random.default_rng(1).standard_normal((1000, N))
INK, MUT, GRID, CAT = "#1c1c1c", "#6b6b6b", "#e4e4e4", ["#257de0", "#f47230", "#00b894"]

def half_time(r):
    """Time each shot's load voltage first reaches half its peak (interpolated)."""
    V, t = r["V"], r["t"]; h = V.max(0) / 2
    k = np.argmax(V >= h, axis=0); i = np.arange(V.shape[1])
    return t[k - 1] + t[1] * (h - V[k - 1, i]) / (V[k, i] - V[k - 1, i])

ideal = simulate(IMG(N, v_break=VB), (SEQ + OFF)[None], **KW)
P0, h0, seg0 = ideal["P"].max(), half_time(ideal)[0], ideal["Vseg_max"][0]
print(f"ideal 10-stage: {P0/1e9:.1f} GW")

print("\njitter rms | peak power, mean and sd vs ideal | output timing sd | p95 line stress | shots with a self-break")
bands = {}
for s in (1, 2, 5, 10):
    fire = SEQ + OFF + s * 1e-9 * Z
    r = simulate(IMG(N, v_break=VB), fire, **KW)
    p = r["P"].max(0) / P0; sb = (r["t_close"] < fire - 1e-12).any(1).mean()
    print(f"{s:4d} ns    | {100*(p.mean()-1):+5.1f} % +/- {100*p.std():.1f} % | {1e9*half_time(r).std():5.2f} ns | "
          f"{np.percentile((r['Vseg_max']/seg0).max(1), 95):.2f}x | {100*sb:.0f} %")
    bands[s] = np.percentile(r["P"], [5, 95], axis=1) / 1e9

late = np.arange(0, 30.5, .5); LV = {}
for j in (2, 5, 10):
    T = np.tile(SEQ, (len(late), 1)); T[:, j - 1] += late * 1e-9
    LV[j] = simulate(IMG(N), T, t_end=200e-9, **KW)["Vsw_max"][:, j - 1] / 200e3
    print(f"stage {j}: late switch reaches 2x at {np.interp(2, LV[j], late):.1f} ns")

only = np.where(np.eye(N, dtype=bool), 0, np.inf)      # row k: only stage k+1 fires
held = simulate(IMG(N), only, **KW)["Vsw_max"] / 200e3
np.fill_diagonal(held, 0); worst = held.max(1)
casc = simulate(IMG(N, v_break=VB), only, **KW)
print("\nprefire at stage k: worst voltage on another switch", worst.round(2))
print("with 2x self-break: stages closed", np.isfinite(casc["t_close"]).sum(1),
      "\n  peak power / normal", (casc["P"].max(0) / P0).round(2),
      "\n  last closure (ns)", (casc["t_close"].max(1) * 1e9).round(0))
for vb in (1.82, 2.5, 3.0):
    c = simulate(IMG(N, v_break=vb), only, **KW)
    print(f"  self-break {vb}x: stages closed", np.isfinite(c["t_close"]).sum(1))

plt.rcParams.update({"font.size": 10, "axes.edgecolor": MUT, "axes.labelcolor": INK,
    "xtick.color": MUT, "ytick.color": MUT, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": .8, "axes.titlesize": 11,
    "axes.titlelocation": "left", "axes.titleweight": "bold", "axes.axisbelow": True})
fig, ax = plt.subplots(2, 2, figsize=(12, 8.2), constrained_layout=True)
t = (ideal["t"] - OFF) * 1e9

a = ax[0, 0]
a.fill_between(t, *bands[10], color=CAT[1], alpha=.30, lw=0, label="10 ns rms jitter, 5th to 95th percentile")
a.fill_between(t, *bands[2], color=CAT[0], alpha=.45, lw=0, label="2 ns rms jitter, 5th to 95th percentile")
a.plot(t, ideal["P"][:, 0] / 1e9, color=INK, lw=1.5, label="no jitter")
a.legend(frameon=False, loc="upper right")
a.set(title="Jitter: 2 ns barely changes the pulse", xlabel="Time (ns)", ylabel="Load power (GW)", xlim=(0, 450), ylim=(0, 125))

a = ax[0, 1]
for (j, v), c in zip(LV.items(), CAT):
    a.plot(late, v, color=c, lw=2, label=f"stage {j}")
a.axhline(VB, color=MUT, lw=1, ls="--"); a.text(29.8, VB + .15, "self-break at 2x", color=MUT, ha="right")
a.legend(frameon=False, title="Late stage", alignment="left")
a.set(title="Late switch: overvolted within about 5 to 12 ns", xlabel="How late it fires (ns)",
      ylabel="Peak voltage / charge voltage", xlim=(0, 30), ylim=(0, 10))

a = ax[1, 0]; k = np.arange(1, N + 1)
q = np.linspace(1, 9, 200)
a.plot(q, 1 + 2 * q / (2 * q - 1), color=MUT, lw=1.5, label=r"estimate, $1+\frac{2k}{2k-1}$")
a.plot(k, worst, "o", ms=8, color=CAT[0], label="simulated")
a.axhline(1 / .55, color=CAT[1], lw=1.5, ls="--", label="self-break if run at 55 %, as on Z")
a.legend(frameon=False, loc="upper center")
a.set(title="Prefire: neighbours always see more than 2x", xlabel="Stage k that prefires",
      ylabel="Worst voltage on another switch\n(x charge voltage)", ylim=(1, 3.5), xticks=k)

a = ax[1, 1]
# LTspice closing times (ns), sim/img_10stage_prefire.cir
SP5 = [51.08, 39.76, 31.39, 23.78, 0, 10.67, 16.19, 21.06, 25.45, 29.47]
for j, c in zip((1, 5, 10), CAT):
    a.plot(k, casc["t_close"][j - 1] * 1e9, "-o", ms=5, color=c, lw=2, label=f"stage {j}")
a.plot(k, SP5, "o", ms=10, mfc="none", mec=INK, mew=1.2, label="LTspice (stage 5)")
a.legend(frameon=False, title="Prefiring stage", alignment="left", loc="upper center")
a.set(title="Prefire at 2x self-break: the whole stack fires itself", xlabel="Stage",
      ylabel="Time it closes (ns)", xticks=k, ylim=(-2, 95))
fig.savefig("plots/img_faults.png", dpi=150, facecolor="white")
