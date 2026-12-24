"""Impedance-matched Marx generator (IMG): circuit + travelling-wave solver.

Each stage is a series R-L-C-switch sitting between two line segments:

  seg j-1 (Z=(j-1)Z1) --[ C_s  L_s  R_s  switch ]-- seg j (Z=j*Z1) -- ...

Lines are ideal and are handled by the method of characteristics; the lumped
stage is integrated with the trapezoidal rule. Independent of LTspice.
"""
from dataclasses import dataclass
import numpy as np


@dataclass
class IMG:
    n_stages: int = 4
    n_bricks: int = 1          # bricks in parallel per stage
    C: float = 159.9e-9        # one capacitor (two in series per brick)
    L: float = 86e-9           # half-brick inductance
    R: float = 0.035           # half-brick resistance
    V_brick: float = 200e3     # +/-100 kV charge
    tau: float = 1.51e-9       # line transit time per stage
    Z1: float = None           # impedance step per stage (None -> matched)
    R_load: float = None       # None -> equal to last segment
    t_sw: float = 1e-11        # switch closing time constant
    R_open: float = 1e5
    v_break: float = np.inf    # self-break voltage / charge voltage (inf = ideal switch)
    t_delay: float = 0.0       # breakdown delay at exactly the self-break voltage
    heal: bool = False         # True: breakdown progress resets whenever V drops below self-break
    C_sw: float = 0.0          # capacitance across each switch

    def __post_init__(self):
        self.Cs = self.n_bricks * self.C / 2
        self.Ls = 2 * self.L / self.n_bricks
        self.Rs = 2 * self.R / self.n_bricks
        self.Zc = np.sqrt(self.Ls / self.Cs)
        if self.Z1 is None:                       # Stygar matched value
            self.Z1 = 1.1 * self.Zc + 0.8 * self.Rs
        if self.R_load is None:
            self.R_load = self.n_stages * self.Z1

    @property
    def E0(self):
        return 0.5 * self.n_stages * self.Cs * self.V_brick**2


def simulate(m, t_fire=None, t_end=600e-9, n_sub=60, full=True):
    """Integrate the IMG and return waveforms.

    t_fire : firing time of each stage; default j*tau (follows the wave). Use inf
             for a switch that never closes. Shape (N,) for one shot or
             (M, N) for M independent shots solved together.
    Switches also close by themselves when |V| exceeds m.v_break * m.V_brick;
    the time each one actually closed is returned as t_close. With m.t_delay set, closing
    takes t_delay at self-break voltage and less above it; progress is kept between peaks.
    full   : also keep stage currents and node, segment and switch voltages.
    """
    N, dt = m.n_stages, m.tau / n_sub
    if t_fire is None:
        t_fire = np.arange(N) * m.tau
    t_fire = np.asarray(t_fire, float)
    single = t_fire.ndim == 1
    t_fire = np.atleast_2d(t_fire)
    t_close = t_fire.copy()                       # moves earlier if a switch self-breaks
    M = len(t_fire); S = (M, N)
    steps = int(t_end / dt)
    t = np.arange(steps) * dt
    Zr = m.Z1 * np.arange(1, N + 1)               # segment after stage j
    Zl = m.Z1 * np.arange(0, N)                   # segment before stage j (0 = short)
    f = np.zeros((n_sub, *S)); b = np.zeros((n_sub, *S))   # waves in flight
    Vc = np.full(S, m.V_brick, float); drive = np.zeros(S)
    I = Vc / m.R_open                             # open-switch leakage
    gam = (m.R_load - Zr[-1]) / (m.R_load + Zr[-1])
    out = np.zeros((steps, M))
    Vsw_max = np.zeros(S); Vseg_max = np.zeros(S); I_max = np.zeros(S); Vc_min = Vc.copy(); E_sw = np.zeros(M)
    if full:
        Is, Vsw, Vnode, Vseg = (np.zeros((steps, *S)) for _ in range(4))
    a = dt / (2 * m.Ls); c = dt / (2 * m.Cs)
    Rt_old = m.Rs + m.R_open + Zl + Zr
    f_in = np.zeros(S)
    Vs = I * m.R_open; damage = np.zeros(S)       # switch voltage, breakdown progress (closes at 1)
    g = dt / (2 * m.C_sw) if m.C_sw else 0.0
    for k in range(steps):
        i = k % n_sub
        f_end, b_start = f[i].copy(), b[i].copy()        # arrivals, launched tau ago
        f_in[:, 1:] = f_end[:, :-1]
        drv = 2 * f_in - 2 * b_start
        Rsw = m.R_open * np.exp(-np.clip((t[k] - t_close) / m.t_sw, 0, 60))
        if m.C_sw:                                       # switch voltage is a state variable
            R0 = m.Rs + Zl + Zr
            h = Rsw / (Rsw + dt / m.C_sw)
            I_new = ((I * (1 - a * R0 - a * c - a * h * g) + a * (2 * Vc + drv + drive - (1 + h) * Vs))
                     / (1 + a * R0 + a * c + a * h * g))
            Vs = h * (Vs + g * (I + I_new)); Rt = R0
        else:
            Rt = m.Rs + Rsw + Zl + Zr
            I_new = (I * (1 - a * Rt_old - a * c) + a * (2 * Vc + drv + drive)) / (1 + a * Rt + a * c)
            Vs = Rsw * I_new
        Vc = Vc - c * (I + I_new)
        I, Rt_old, drive = I_new, Rt, drv
        f[i] = b_start + Zr * I                          # launched forward
        # backward wave launched at the end of each segment
        b[i, :, :-1] = f_end[:, :-1] - Zr[:-1] * I[:, 1:]
        b[i, :, -1] = gam * f_end[:, -1]
        out[k] = (1 + gam) * f_end[:, -1]
        vsw, vseg = Vs, 2 * b_start + Zr * I
        np.maximum(Vsw_max, np.abs(vsw), out=Vsw_max)
        x = np.abs(vsw) / (m.v_break * m.V_brick)
        if m.t_delay:                                    # T. H. Martin law, delay ~ V^-3.44
            damage += np.where(x > 1, x**3.44, 0) * dt / m.t_delay
            over = (damage >= 1) & (t[k] < t_close)
            if m.heal:
                damage[(x <= 1) & (damage < 1)] = 0
        else:
            over = (x > 1) & (t[k] < t_close)
        t_close[over] = t[k]
        np.maximum(Vseg_max, np.abs(vseg), out=Vseg_max)
        np.maximum(I_max, np.abs(I), out=I_max); np.minimum(Vc_min, Vc, out=Vc_min)
        E_sw += np.sum(vsw * I, axis=1) * dt
        if full:
            Vnode[k, :, :-1] = 2 * f_end[:, :-1] - Zr[:-1] * I[:, 1:]  # end = next stage input
            Vnode[k, :, -1] = out[k]
            Is[k], Vsw[k], Vseg[k] = I, vsw, vseg
    P = out**2 / m.R_load
    r = dict(V=out, I=out / m.R_load, P=P, E_load=np.trapezoid(P, t, axis=0), E_sw=E_sw)
    if full:
        r.update(Is=Is, Vsw=Vsw, Vnode=Vnode, Vseg=Vseg)
    if single:                                    # drop the shot axis
        r = {k: (v[:, 0] if v.ndim > 1 else v[0]) for k, v in r.items()}
        r.update(Vc=Vc[0], t_close=t_close[0], Vsw_max=Vsw_max[0], Vseg_max=Vseg_max[0],
                 I_max=I_max[0], Vc_min=Vc_min[0])
    else:
        r.update(Vc=Vc, t_close=t_close, Vsw_max=Vsw_max, Vseg_max=Vseg_max, I_max=I_max, Vc_min=Vc_min)
    r["t"] = t
    return r


def metrics(m, r):
    t, V, P = r["t"], r["V"], r["P"]
    k = P.argmax(); pk = V[k]
    first = lambda x: t[np.argmax(V >= x * pk)]
    half = t[P >= P[k] / 2]
    return dict(Vpk=pk, Ipk=pk / m.R_load, Ppk=P[k], tpk=t[k],
                rise=first(.9) - first(.1), fwhm=half[-1] - half[0],
                eff=r["E_load"] / m.E0)


def air_gap_delay(psia, gap_cm, V_kV):
    """T. H. Martin (1989): rho*tau = 97800 (E/rho)^-3.44, in g/cc, s and kV/cm (dry air, 20 C)."""
    rho = 1.204e-3 * psia / 14.696
    return 97800 * (V_kV / gap_cm / rho) ** -3.44 / rho


def real_switch(fraction, C_sw=50e-12, n_stages=10, **kw):
    """IMG with air switches run at this fraction of self-break.

    Reference point: 0.95 cm gap, 242 psia, 60 % of self-break at 200 kV. Other fractions
    are reached by changing pressure, taking self-break as proportional to pressure.
    """
    delay = air_gap_delay(242 * 0.6 / fraction, 0.95, 200 / fraction)
    return IMG(n_stages, v_break=1 / fraction, t_delay=delay, C_sw=C_sw, **kw)
