"""Draw the circuit schematic, the cutaway and the line-voltage map used in the README."""
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
import schemdraw, schemdraw.elements as e
from img_model import IMG, simulate, real_switch

INK, MUT, GRID, CAT = "#1c1c1c", "#6b6b6b", "#e4e4e4", ["#257de0", "#f47230", "#00b894"]
TINT = "#eef4fc"


def schematic():
    """Complete 4-stage circuit, two stages per row."""
    m = IMG(4)
    schemdraw.config(fontsize=12, lw=1.6, color=INK, font="DejaVu Sans")
    fig, ax = plt.subplots(figsize=(14, 7.6))
    d = schemdraw.Drawing(canvas=ax, show=False)
    U = 2.1                                            # element length
    def stage(j, x, y):
        ax.add_patch(Rectangle((x + .15, y - 1.45), 4 * U - .3, 3.05, fc=TINT, ec="none", zorder=-5))
        when = "$t = 0$" if j == 1 else (r"$t = \tau$" if j == 2 else rf"$t = {j-1}\tau$")
        ax.text(x + .35, y + 1.27, f"Stage {j}", weight="bold", color=INK, fontsize=12, va="center")
        ax.text(x + 4 * U - .35, y + 1.27, f"fires at {when}", color=MUT, fontsize=11, va="center", ha="right")
        d.add(e.Capacitor().at((x, y)).right(U))
        ax.text(x + U / 2 - .33, y + .12, "−", fontsize=12, ha="center"); ax.text(x + U / 2 + .33, y + .12, "+", fontsize=11, ha="center")
        d.add(e.Inductor2(loops=3).right(U))
        d.add(e.Resistor().right(U))
        d.add(e.Switch().right(U))
        for i, v in enumerate("CLRS"):
            ax.text(x + U * (i + .5), y + .78, f"${v}_{j}$", fontsize=12.5, ha="center", va="center")
        for i, v in enumerate(("80 nF\n200 kV", "172 nH", "70 mΩ")):
            ax.text(x + U * (i + .5), y - .42, v, fontsize=10.5, color=MUT, ha="center", va="top")
        return x + 4 * U
    def line(j, x, y):
        a, b, h = x + .35, x + 2.35, .3
        d.add(e.Line().at((x, y)).to((x + 2.7, y)))
        ax.add_patch(Rectangle((a, y - h), b - a, 2 * h, fc="white", ec=INK, lw=1.6, zorder=3))
        ax.plot([x, x + 2.7], [y, y], color=INK, lw=1.6, zorder=4, solid_capstyle="round")
        ax.text((a + b) / 2, y + .75, f"$Z = {j if j > 1 else ''}Z_1$", ha="center", va="center", fontsize=12)
        ax.text((a + b) / 2, y + 1.27, f"{j*m.Z1:.2f} Ω", ha="center", va="center", fontsize=10.5, color=MUT)
        gx = (a + b) / 2
        d.add(e.Line().at((gx, y - h)).to((gx, y - .8))); d.add(e.Ground().at((gx, y - .8)))
        return x + 2.7
    for row, y in ((0, 0), (1, -4.6)):
        x = 0
        if row == 0:
            d.add(e.Line().at((-.5, y)).to((0, y))); d.add(e.Line().at((-.5, y)).to((-.5, y - .8)))
            d.add(e.Ground().at((-.5, y - .8)))
        for j in (1 + 2 * row, 2 + 2 * row):
            x = line(j, stage(j, x, y), y)
        if row == 0:                                   # wrap to the next row
            ym = -2.55
            for p, q in (((x, y), (x + .4, y)), ((x + .4, y), (x + .4, ym)), ((x + .4, ym), (-.5, ym)),
                         ((-.5, ym), (-.5, -4.6)), ((-.5, -4.6), (0, -4.6))):
                d.add(e.Line().at(p).to(q))
        else:
            d.add(e.Line().at((x, y)).to((x + .4, y)))
            d.add(e.Resistor().at((x + .4, y)).down(U)); d.add(e.Ground())
            ax.text(x + .85, y - U / 2, f"$R_L$\n{m.R_load:.2f} Ω", va="center", fontsize=12)
    d.draw(show=False)
    ax.text(-.5, 2.35, "4-stage impedance-matched Marx generator", fontsize=15, weight="bold")
    ax.text(-.5, -8.35, rf"Each stage is two 159.9 nF, 100 kV capacitors in series with one switch. Every line segment is $\tau$ = {m.tau*1e9:.2f} ns long. "
            rf"$Z_1 = 1.1\sqrt{{L/C}} + 0.8R$ = {m.Z1:.2f} Ω.", fontsize=11, color=MUT)
    ax.set_xlim(-1.2, 24.6); ax.set_ylim(-8.7, 2.9); ax.set_aspect("equal"); ax.axis("off")
    fig.savefig("plots/schematic.png", dpi=150, facecolor="white", bbox_inches="tight"); plt.close(fig)


def cutaway():
    """Side view of the coaxial layout above the simulated voltage on each segment."""
    m = IMG(4); r = simulate(m, n_sub=20); k = r["P"].argmax()
    V, I = r["Vseg_max"] / 1e3, r["I"][k] / 1e3
    fig, (a, b) = plt.subplots(2, 1, figsize=(12, 7.4), height_ratios=[2.1, 1], sharex=True, constrained_layout=True)
    radii = [1.65, 1.35, 1.05, .75, .75]               # inner conductor narrows toward the load
    for j in range(5):
        a.add_patch(Rectangle((j, -radii[j]), 1.004, 2 * radii[j], fc="#c9ced6", ec="none"))
    for s in (1, -1):
        for j in range(4):
            y0 = 2.0 if s > 0 else -2.9
            a.add_patch(Rectangle((j + .06, y0), .88, .9, fc=TINT, ec=CAT[0], lw=1.5))
            for dx in (.12, .62):
                a.add_patch(Rectangle((j + dx, y0 + .2), .26, .5, fc=CAT[0], ec="none"))
            a.plot([j + .38, j + .45], [y0 + .45] * 2, color=INK, lw=1.8)
            a.plot([j + .55, j + .62], [y0 + .45] * 2, color=INK, lw=1.8)
            a.plot([j + .45, j + .53], [y0 + .45, y0 + .66], color=CAT[1], lw=2.6, solid_capstyle="round")
        for x0 in (-.02, .94, 1.94, 2.94, 3.94):       # stages are joined in series
            a.add_patch(Rectangle((x0, 2.0 if s > 0 else -2.15), .12 if x0 > 0 else .08, .15, fc="#8a919c", ec="none"))
        a.add_patch(Rectangle((4, 2.0 if s > 0 else -2.15), 1, .15, fc="#8a919c", ec="none"))
    a.add_patch(Rectangle((-.09, -2.9), .09, 5.8, fc="#8a919c", ec="none"))
    a.add_patch(Rectangle((5, -2.15), .16, 4.3, fc=CAT[2], ec="none")); a.text(5.24, 0, "load", va="center", fontsize=12)
    for j in range(4):
        a.text(j + .5, 3.12, f"stage {j+1}", ha="center", fontsize=12, weight="bold")
        for s in (1, -1):
            a.annotate("", (j + .88, s * (radii[j] + 2.0) / 2), (j + .12, s * (radii[j] + 2.0) / 2),
                       arrowprops=dict(arrowstyle="-|>", color=CAT[1], lw=1.2 + .8 * j, mutation_scale=12 + 2 * j))
    a.text(2.5, 0, "stepped inner conductor", ha="center", va="center", fontsize=12)
    a.annotate("wave grows as it\npasses each stage", (3.92, 1.36), (4.42, 2.72), fontsize=11, color=CAT[1], ha="left", va="center",
               arrowprops=dict(arrowstyle="-", color=CAT[1], lw=1))
    a.text(.5, -3.25, "two capacitors", color=CAT[0], ha="center", fontsize=11); a.text(1.5, -3.25, "one switch per brick", color=CAT[1], ha="center", fontsize=11)
    a.text(5.72, -3.25, "drawn with two bricks per stage, the basic design has one", color=MUT, ha="right", fontsize=11)
    a.set(xlim=(-.2, 5.75), ylim=(-3.5, 3.5)); a.axis("off")
    a.set_title("How the stages stack up (cutaway, not to scale)", loc="left", weight="bold", fontsize=13)
    for j in range(4):
        b.add_patch(Rectangle((j, 0), .985, V[j], fc=CAT[0], ec="none", alpha=.35 + .2 * j))
        b.text(j + .5, V[j] + 14, f"{V[j]:.0f} kV", ha="center", fontsize=12)
        b.text(j + .5, V[j] / 2, f"{(j+1)*m.Z1:.2f} Ω", ha="center", va="center", fontsize=11, color="white" if j > 1 else INK)
    b.text(4.12, V[3] / 2, f"peak current is\n{I:.0f} kA everywhere", fontsize=11, color=MUT, va="center")
    b.set(ylabel="Peak line voltage (kV)", ylim=(0, 540), xticks=[]); b.spines[["top", "right"]].set_visible(False)
    b.set_title("Voltage and impedance rise together, so the current stays the same", loc="left", weight="bold", fontsize=11)
    fig.savefig("plots/cutaway.png", dpi=150, facecolor="white"); plt.close(fig)


def voltage_map():
    """Voltage on every line segment against time: normal shot and a stage 5 prefire."""
    N, m = 10, real_switch(0.6)
    pre = np.full(N, np.inf); pre[4] = 0
    shots = [simulate(m, t, t_end=400e-9, n_sub=20) for t in (np.arange(N) * m.tau, pre)]
    lim = max(np.abs(r["Vseg"]).max() for r in shots) / 1e6
    cmap = LinearSegmentedColormap.from_list("d", ["#1757ac", "#84b9f3", "#f2f2f2", "#f7ab83", "#b8430c"])
    fig, ax = plt.subplots(1, 2, figsize=(12, 5.4), sharey=True, constrained_layout=True)
    for a, r, ttl in zip(ax, shots, ("Normal shot: a smooth pulse, rising toward the load", "Stage 5 prefires: the line rings to both polarities")):
        t = r["t"] * 1e9
        im = a.imshow(r["Vseg"] / 1e6, aspect="auto", origin="lower", extent=(.5, N + .5, 0, t[-1]),
                      cmap=cmap, vmin=-lim, vmax=lim, interpolation="nearest")
        a.plot(np.arange(1, N + 1), r["t_close"] * 1e9, "o-", color=INK, ms=5, lw=1.3, label="switch closes")
        a.set(xlabel="Line segment (load is after 10)", xticks=range(1, N + 1), ylim=(-4, 300))
        a.set_title(ttl, loc="left", weight="bold", fontsize=11); a.legend(frameon=False, loc="upper left")
        a.spines[["top", "right"]].set_visible(False)
        print(ttl, "| max |V| %.2f MV, min %.2f MV" % (np.abs(r["Vseg"]).max() / 1e6, r["Vseg"].min() / 1e6))
    ax[0].set_ylabel("Time (ns)")
    fig.colorbar(im, ax=ax, label="Line voltage (MV)", shrink=.85)
    fig.savefig("plots/voltage_map.png", dpi=150, facecolor="white"); plt.close(fig)


if __name__ == "__main__":
    schematic(); cutaway(); voltage_map()
