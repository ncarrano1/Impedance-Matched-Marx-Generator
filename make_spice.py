"""Write compact LTspice netlists from an IMG definition (one X line per stage)."""
import numpy as np
from img_model import IMG, real_switch

def netlist(m, title, tstop=600e-9, tmax=0.1e-9, steps=""):
    N = m.n_stages
    L = [f"* {title}",
         f".param N={N} Cs={m.Cs:.6g} Ls={m.Ls:.6g} Rs={m.Rs:.6g} V0={m.V_brick:.6g}",
         f".param Z1={m.Z1:.8g} tau={m.tau:.6g} RL={m.R_load:.8g} tsw={m.t_sw:.3g} E0={m.E0:.6g}",
         "* ord: 1 = sequential (follows the wave), 0 = simultaneous, -1 = reversed",
         steps or ".param ord=1",
         ".subckt stage in out params: j=1",
         ".param tf={if(ord>0,(j-1)*tau,if(ord<0,(N-j)*tau,0))}",
         "C1 c in {Cs} IC={V0}", "L1 c k {Ls} IC=0 Rser=0", "R1 k s {Rs}",
         "RSW s n R=1u+1e5*exp(-limit((time-{tf})/{tsw},0,60))",
         "T1 n 0 out 0 Z0={j*Z1} Td={tau}", ".ends"]
    L += [f"X{j} {'0' if j == 1 else 'r%d' % (j-1)} {'load' if j == N else 'r%d' % j} stage j={j}"
          for j in range(1, N + 1)]
    L += ["RLOAD load 0 {RL}", f".tran 0 {tstop:.4g} 0 {tmax:.4g} uic",
          ".meas tran Vpk MAX V(load)", ".meas tran Ppk PARAM Vpk*Vpk/RL",
          ".meas tran tpk WHEN V(load)=Vpk*0.99999 RISE=1",
          "* power 10-90%: V = sqrt(0.1), sqrt(0.9) of peak",
          ".meas tran p10 WHEN V(load)=0.3162278*Vpk RISE=1",
          ".meas tran p90 WHEN V(load)=0.9486833*Vpk RISE=1",
          ".meas tran prise PARAM p90-p10",
          ".meas tran h1 WHEN V(load)=0.7071068*Vpk RISE=1",
          ".meas tran h2 WHEN V(load)=0.7071068*Vpk FALL=1",
          ".meas tran pfwhm PARAM h2-h1",
          ".meas tran Eload INTEG V(load)*V(load)/RL", ".meas tran eff PARAM Eload/E0",
          ".options plotwinsize=0", ".end"]
    return "\n".join(L) + "\n"

def fault_netlist(m, t_fire, title, tstop=600e-9, tmax=0.05e-9, stress=False):
    """Explicit firing time per stage, plus self-breakdown at m.v_break * charge voltage.

    Node q latches: it holds the time since closing, in ns, once the trigger arrives or
    the switch is overvolted. stress=True also brings out the line voltage (vn), capacitor
    voltage (vc) and stage current in amps (ir) and measures their extremes.
    """
    N = m.n_stages
    vb = m.v_break if m.v_break < 1e6 else 1e6
    broke = "(V(d)>1)" if m.t_delay else "(abs(V(s)-V(n))>{vb*V0})"
    extra = []
    if m.C_sw:
        extra.append(f"CSW s n {m.C_sw:.4g} IC={{V0}}")
    if m.t_delay:                      # node d: breakdown progress, closes at 1 (delay ~ V^-3.44)
        extra += [f"BD 0 d I=if(abs(V(s)-V(n))>{{vb*V0}},pwr(abs(V(s)-V(n))/{{vb*V0}},3.44)/{m.t_delay*1e9:.5g},0)",
                  "CD d 0 1n IC=0"]
    if stress:
        extra += ["BVN vn 0 V=V(n)", "RVN vn 0 1k", "BVC vc 0 V=V(c)-V(in)", "RVC vc 0 1k",
                  "BIR ir 0 V=(V(k)-V(s))/{Rs}", "RIR ir 0 1k"]
    L = [f"* {title}",
         f".param Cs={m.Cs:.6g} Ls={m.Ls:.6g} Rs={m.Rs:.6g} V0={m.V_brick:.6g} vb={vb:g}",
         f".param Z1={m.Z1:.8g} tau={m.tau:.6g} RL={m.R_load:.8g} tsw={m.t_sw:.3g}",
         f".subckt stage in out q sv{' vn vc ir' if stress else ''} params: j=1 tf=0",
         "C1 c in {Cs} IC={V0}", "L1 c k {Ls} IC=0 Rser=0", "R1 k s {Rs}",
         "RSW s n R=1u+1e5*exp(-limit(V(q)*1n/{tsw},0,60))",
         "BQ 0 q I=if((time>{tf})|" + broke + "|(V(q)>1m),1,0)",
         "CQ q 0 1n IC=0", "BV sv 0 V=abs(V(s)-V(n))", "RV sv 0 1k",
         *extra, "T1 n 0 out 0 Z0={j*Z1} Td={tau}", ".ends"]
    for j in range(1, N + 1):
        tf = t_fire[j - 1] if t_fire[j - 1] < 1 else 1        # 1 s = never triggered
        L.append(f"X{j} {'0' if j == 1 else 'r%d' % (j-1)} {'load' if j == N else 'r%d' % j} q{j} sv{j}{f' vn{j} vc{j} ir{j}' if stress else ''} stage j={j} tf={tf:.6g}")
    L += ["RLOAD load 0 {RL}", f".tran 0 {tstop:.4g} 0 {tmax:.4g} uic",
          ".meas tran Vpk MAX V(load)", ".meas tran Ppk PARAM Vpk*Vpk/RL"]
    L += [f".meas tran sw{j} MAX V(sv{j})" for j in range(1, N + 1)]
    L += [f".meas tran tc{j} WHEN V(q{j})=1m RISE=1" for j in range(1, N + 1)]
    if stress:
        L += [f".meas tran seg{j} MAX abs(V(vn{j}))" for j in range(1, N + 1)]
        L += [f".meas tran imax{j} MAX abs(V(ir{j}))" for j in range(1, N + 1)]
        L += [f".meas tran vcmin{j} MIN V(vc{j})" for j in range(1, N + 1)]
    L += [".options plotwinsize=0", ".end"]
    return "\n".join(L) + "\n"

def fault_cases():
    """The 10-stage timing faults checked in both LTspice and Python."""
    seq = np.arange(10) * 1.51e-9
    never = np.full(10, np.inf)
    jit = seq + 20e-9 + 5e-9 * np.random.default_rng(3).standard_normal(10)
    late = seq.copy(); late[4] += 20e-9
    pre = never.copy(); pre[4] = 0
    return [("img_10stage_jitter", IMG(10, v_break=2.0), jit, "10-stage IMG, one draw of 5 ns rms jitter"),
            ("img_10stage_late", IMG(10), late, "10-stage IMG, stage 5 fires 20 ns late, ideal switches"),
            ("img_10stage_prefire", IMG(10, v_break=2.0), pre, "10-stage IMG, only stage 5 fires, 2.0x self-break"),
            ("img_10stage_prefire_held", IMG(10, v_break=2.5), pre, "10-stage IMG, only stage 5 fires, 2.5x self-break"),
            ("img_10stage_prefire_real", real_switch(0.6), pre, "10-stage IMG, stage 5 prefires, 50 pF switches with delay, run at 60 %"),
            ("img_10stage_prefire_real_held", real_switch(0.5), pre, "10-stage IMG, stage 5 prefires, 50 pF switches with delay, run at 50 %")]


if __name__ == "__main__":
    st = ".step param ord list 1 0 -1"
    open("sim/img_1stage.cir", "w").write(netlist(IMG(1), "Single IMG stage into matched load"))
    open("sim/img_4stage.cir", "w").write(netlist(IMG(4), "Basic 4-stage IMG, one brick per stage"))
    sweep = netlist(IMG(4), "4-stage IMG, load sweep", tmax=0.025e-9,
                    steps=".param ord=1\n.step param RL list 3.3388 6.6777 10 11 12 13.3554 20")
    open("sim/img_4stage_loadsweep.cir", "w").write(sweep.replace(" RL=6.6776835", ""))
    open("sim/img_30stage.cir", "w").write(netlist(IMG(30, 2, Z1=1.1171333, R_load=33.514),
         "30-stage idealized IMG benchmark (Rose 2024), three trigger orders", steps=st))
    for name, m, tf, title in fault_cases():
        open(f"sim/{name}.cir", "w").write(fault_netlist(m, tf, title))
    pre9 = np.full(10, np.inf); pre9[8] = 0
    open("sim/img_10stage_prefire_stress.cir", "w").write(fault_netlist(
        real_switch(0.6), pre9, "10-stage IMG, stage 9 prefires, run at 60 %, line and capacitor stress", stress=True))
