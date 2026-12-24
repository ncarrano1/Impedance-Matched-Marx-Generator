"""What a whole-stack prefire does to the line, capacitors and switches (10 stages, run at 60 %)."""
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from img_model import simulate, real_switch

N = 10
KW = dict(n_sub=20, full=False)
only = np.where(np.eye(N, dtype=bool), 0, np.inf)      # row k: only stage k+1 fires
m = real_switch(0.6)
seq = (np.arange(N) * m.tau)[None]
n, r = simulate(m, seq, **KW), simulate(m, only, **KW)
held = simulate(real_switch(0.35), only, **KW)         # prefire contained: the other nine hold

print("line segment peak, normal (kV)        ", (n["Vseg_max"][0] / 1e3).round())
print("line segment peak, worst prefire (kV) ", (r["Vseg_max"].max(0) / 1e3).round())
print("  ratio                               ", (r["Vseg_max"].max(0) / n["Vseg_max"][0]).round(1))
print("line segment peak, contained (kV)     ", (held["Vseg_max"].max(0) / 1e3).round())
print("peak stage current: normal %.1f kA, by prefiring stage" % (n["I_max"].max() / 1e3), (r["I_max"].max(1) / 1e3).round(0))
print("capacitor reversal: normal %.1f %%, worst prefire %.1f %%" % (-100 * n["Vc_min"].min() / m.V_brick, -100 * r["Vc_min"].min() / m.V_brick))
print("peak load voltage: normal %.0f kV, by prefiring stage / normal" % (n["V"].max() / 1e3), (r["V"].max(0) / n["V"].max()).round(2))

print("\nline and load impedance vs matched | peak power | stage current | reversal | worst prefire current")
for s in (1, 1.34, 1.6, 1.8):
    q = real_switch(0.6, Z1=s * m.Z1)
    a, b = simulate(q, seq, **KW), simulate(q, only, **KW)
    print(f"{s:.2f}x | {a['P'].max()/1e9:.1f} GW ({100*(a['P'].max()/n['P'].max()-1):+.0f} %) | {a['I_max'].max()/1e3:.0f} kA | "
          f"{max(0, -100*a['Vc_min'].min()/m.V_brick):.0f} % | {b['I_max'].max()/1e3:.0f} kA | cascades {int((np.isfinite(b['t_close']).sum(1)==N).sum())}/10")

INK, MUT, GRID, CAT = "#1c1c1c", "#6b6b6b", "#e4e4e4", ["#257de0", "#f47230", "#00b894"]
plt.rcParams.update({"font.size": 10, "axes.edgecolor": MUT, "axes.labelcolor": INK,
    "xtick.color": MUT, "ytick.color": MUT, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": .8, "axes.titlesize": 11,
    "axes.titlelocation": "left", "axes.titleweight": "bold", "axes.axisbelow": True})
fig, ax = plt.subplots(1, 2, figsize=(12, 4.6), constrained_layout=True)
k = np.arange(1, N + 1)
a = ax[0]
a.plot(k, r["Vseg_max"][8] / 1e6, "-o", ms=5, lw=2, color=CAT[1], label="stage 9 prefires, all stages fire")
SP = [.7851, .8814, 1.0516, 1.2485, 1.3843, 1.7600, 1.7877, 2.1053, 1.7289, 1.6163]   # sim/img_10stage_prefire_stress.cir
a.plot(k, SP, "o", ms=10, mfc="none", mec=INK, mew=1.2, label="same, LTspice")
a.plot(k, n["Vseg_max"][0] / 1e6, "-o", ms=5, lw=2, color=CAT[0], label="normal shot")
a.legend(frameon=False, loc="upper left")
a.set(title="Line: a prefire overvolts every segment", xlabel="Line segment", ylabel="Peak voltage (MV)", xticks=k, ylim=(0, 3))
a = ax[1]
a.bar(k, r["I_max"].max(1) / 1e3, width=.62, color=CAT[1], label="prefire, all stages fire")
for y, txt, st, c in ((n["I_max"].max() / 1e3, "normal shot", "-", CAT[0]), (50, "50 kA rated, comparable capacitor", "--", MUT),
                      (75, "75 kA fault limit, same capacitor", ":", INK)):
    a.axhline(y, color=c, ls=st, lw=1.8, label=txt)
a.grid(axis="x", visible=False)
a.legend(frameon=False, loc="upper center", ncol=2, fontsize=9)
a.set(title="Current: every prefire exceeds the fault limit", xlabel="Stage that prefires",
      ylabel="Highest stage current (kA)", xticks=k, ylim=(0, 150))
fig.savefig("plots/img_stress.png", dpi=150, facecolor="white")
