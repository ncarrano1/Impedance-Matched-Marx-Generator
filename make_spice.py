"""Write compact LTspice netlists from an IMG definition (one X line per stage)."""
from img_model import IMG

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

if __name__ == "__main__":
    st = ".step param ord list 1 0 -1"
    open("sim/img_1stage.cir", "w").write(netlist(IMG(1), "Single IMG stage into matched load"))
    open("sim/img_4stage.cir", "w").write(netlist(IMG(4), "Basic 4-stage IMG, one brick per stage"))
    sweep = netlist(IMG(4), "4-stage IMG, load sweep", tmax=0.025e-9,
                    steps=".param ord=1\n.step param RL list 3.3388 6.6777 10 11 12 13.3554 20")
    open("sim/img_4stage_loadsweep.cir", "w").write(sweep.replace(" RL=6.6776835", ""))
    open("sim/img_30stage.cir", "w").write(netlist(IMG(30, 2, Z1=1.1171333, R_load=33.514),
         "30-stage idealized IMG benchmark (Rose 2024), three trigger orders", steps=st))
