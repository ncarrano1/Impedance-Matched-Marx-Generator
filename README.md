# Impedance-Matched Marx Generator (simulation only)

An independent design study: a basic circuit model of an impedance-matched Marx generator (IMG),
built to be extended.
All component values come from one open-access paper (reference 1), and switch figures from
references 3 to 7. No hardware.

## Summary

- The model reproduces the published 30-stage peak power (458 GW). LTspice and an independent
  Python solver agree throughout.
- Firing stages in step with the wave does not maximise peak power. It minimises stress on the line.
- Jitter of 2 ns per switch, which real switches achieve, barely changes the pulse.
- At the usual 60 % of self-break, one prefire fires all 10 stages. Running at 35 % contains it.
- A whole-stack prefire overvolts the line 1.4 to 6.9x and pushes stage current up to 1.6x normal.
- Raising the line and load impedance 34 % costs 2 % of peak power and cuts current 15 %.

## How it works

Each stage is a "brick" (two charged capacitors and a switch in series), so it behaves as a
series $RLC$ source. Stage $j$ drives a coaxial line segment of impedance $jZ_1$. If the stages
fire one line transit time apart, each one adds its voltage to the passing wave while the
current stays the same, so no segment reflects.

The load for peak power is

$$Z = 1.1\sqrt{L/C} + 0.8R$$

![Cutaway of the stage stack and the voltage on each segment](plots/cutaway.png)

## Basic design

![Circuit schematic](plots/schematic.png)

| Quantity | Value |
|---|---|
| Stages, bricks per stage | 4, 1 |
| Brick | 79.95 nF, 172 nH, 70 mΩ, charged to 200 kV |
| Line impedance | 1.67, 3.34, 5.01, 6.68 Ω, 1.51 ns each |
| Load | 6.68 Ω |
| Stored energy | 6.40 kJ |

## Results

| | 4 stages | 30 stages | Paper, 30 stages |
|---|---|---|---|
| Peak load power | 31.3 GW | 458.1 GW | 458 GW |
| Peak load voltage | 457 kV | 3.92 MV | |
| Time of peak | 142 ns | 172 ns | about 170 ns |
| Energy to load by 600 ns | 95.4 % | 96.9 % | about 97 % |

![Results](plots/img_results.png)

**Trigger order, 30 stages.** Following the wave does *not* give the highest peak power. It gives
the lowest stress on the line.

| Order | Peak power | Half-power width | First-segment voltage vs sequential |
|---|---|---|---|
| Sequential | 458 GW | 193 ns | 1.0x |
| Simultaneous | 507 GW | 162 ns | 2.4x |
| Reversed | 598 GW | 124 ns | 4.1x |

**Open item.** The paper states a 10-90 % power rise time of 126 ns; this model gives 74 ns.
The model's time from wave arrival at the load to peak is 126.6 ns, so the paper may be quoting that.

## Timing faults, 10 stages

Ten stages with one brick each give 78.2 GW when every switch fires on time. Switches can now
close by themselves when overvolted. The baseline self-break is 2x the charge voltage, meaning
the switches run at 50 % of self-break.

![Timing faults](plots/img_faults.png)

**Jitter** (1000 shots each, Gaussian, 2x self-break)

| Jitter per switch, rms | Mean peak power | Output timing, sd | Line overvoltage, 95th percentile | Shots with a self-break |
|---|---|---|---|---|
| 1 ns | +1.1 % | 0.9 ns | 1.13x | 0 % |
| 2 ns | +2.8 % | 1.8 ns | 1.29x | 12 % |
| 5 ns | +6.8 % | 3.9 ns | 1.79x | 90 % |
| 10 ns | +12.8 % | 7.0 ns | 2.51x | 100 % |

Published 200 kV brick switches achieve under 2 ns (reference 3). Stage errors do not average
out: the output carries about 90 % of a single switch's jitter at 1 to 2 ns.

**Late switch.** A switch that has not fired takes the wave from the stages before it. It reaches
2x its charge voltage when 11.5 ns late at stage 2 and 4.6 ns late at stage 10.

**Prefire.** When stage $k$ fires alone, the line segments on either side ring up like two
capacitors in series, so the next stage's switch sees about

$$\frac{V_{sw}}{V_0} \approx 1 + \frac{2k}{2k-1}$$

This is always above 2, and 3 at stage 1. The last stage is different because it connects to the load (2.5x).

| Self-break / charge voltage | Outcome of a prefire |
|---|---|
| 1.82x (run at 55 %, as on Z, reference 4) | every stage closes, whichever one prefires |
| 2.0x (50 %) | every stage closes within 44 to 64 ns, 1.2 to 1.9x normal peak power |
| 2.5x (40 %) | contained, except from stages 1 and 10 |
| 3.0x (33 %) | always contained |

LTspice matches the Python solver on four of these cases: peak power within 0.1 % and
cascade closing times within 0.2 ns.

## Prefire with more realistic switches

The study above lets switches close instantly and gives them no capacitance. This one adds both
and moves to the published operating point for these switches, about 60 % of self-break (reference 3).

![Realistic switches](plots/img_real_switches.png)

- **Breakdown delay.** From T. H. Martin's empirical law (reference 5),
  $\rho\tau = 97800\,(E/\rho)^{-3.44}$, in g/cm³, s and kV/cm. Dry air at 242 psia (reference 3) with
  a 0.95 cm gap (reference 6) gives 12 ns at self-break voltage, and less when overvolted.
- **Switch capacitance.** 50 pF is an assumed value. No published figure was found, so it is swept from 0 to 200 pF.

**The cascade survives.** At 60 %, a prefire at any stage still closes all 10, now in 58 to 87 ns.
Peak load power is 1.1 to 2.0x normal, so the instant-breakdown case was not a worst case for power.

![Line voltage against time, normal shot and prefire](plots/voltage_map.png)

Line voltage in a normal shot and in a stage 5 prefire. The V shape is the cascade spreading both ways from stage 5.

| Run at, % of self-break | Prefires (of 10) that fire every stage | Same, if breakdown progress resets between voltage peaks |
|---|---|---|
| 60 % | 10 | 10 |
| 55 % | 10 | 7 |
| 50 % | 5 | 3 |
| 45 % | 1 | 1 |
| 40 % | 1 | 1 |
| 35 % | 0 | 0 |

The one that persists down to 40 % is stage 1. Lower percentages are reached by raising the gas pressure.

**What could change this.** The delay is an estimate. If it were really 24 ns *and* a partial
breakdown healed between voltage peaks, only 4 of 10 prefires would cascade at 60 %. Capacitance
matters little up to about 50 pF.

**Normal shots are fine.** With 2 ns jitter, peak power rises 2.5 % and no switch self-breaks in 1000 shots.

LTspice matches the Python solver on two of these cases (stage 5 at 60 % and at 50 %): peak
power within 0.1 % and closing times within 0.15 ns.

## What a prefire does to the hardware

Ten stages, realistic switches, run at 60 %.

![Prefire stress](plots/img_stress.png)

| | Normal shot | Worst whole-stack prefire |
|---|---|---|
| First line segment, peak | 114 kV | 786 kV (6.9x) |
| Highest voltage anywhere on the line | 1.14 MV | 2.14 MV |
| Load voltage, peak | 1.14 MV | 1.62 MV (1.4x) |
| Stage current, peak | 68 kA | 110 kA (1.6x) |
| Capacitor voltage reversal | 10 % | 10 % |

The line insulation takes the worst of it, and near the grounded end most of all. The capacitors see
no extra reversal. If the prefire is contained (run at 35 %), the first segment still reaches 393 kV.

**Current is also high in a normal shot.** A comparable 100 kV, 140 nF brick capacitor is rated for 50 kA
peak, 75 kA in a fault, and 10 % reversal (reference 7). This design runs at 68 kA with one brick per stage.
Raising the line and load impedance together helps cheaply:

| Impedance vs matched | Peak power | Stage current | Reversal | Worst prefire current |
|---|---|---|---|---|
| 1.00x | 78.2 GW | 68 kA | 10 % | 110 kA |
| 1.34x (as in reference 1) | 76.3 GW | 58 kA | 2 % | 94 kA |
| 1.60x | 73.5 GW | 52 kA | 0 % | 86 kA |
| 1.80x | 71.0 GW | 49 kA | 0 % | 81 kA |

LTspice matches the Python solver within 0.4 % on line voltage, stage current and capacitor
voltage for a stage 9 prefire.

## Not modeled

Realistic switch resistance, trigger and charging circuits, line losses, stray capacitance to
ground, shot-to-shot scatter in breakdown voltage.

## Files

- `img_4stage.asc`: LTspice schematic. Open it and press Run.
- `sim/`: LTspice netlists. `img_30stage.cir` steps through the three trigger orders.
- `faults.py`: jitter, late-switch and prefire study. LTspice versions are `sim/img_10stage_*.cir`.
- `real_switches.py`: prefire study with switch capacitance and breakdown delay.
- `stress.py`: line, capacitor and current stress in a prefire, and the impedance trade-off.
- `diagrams.py`: draws the schematic, the cutaway and the line-voltage map.
- `img_model.py`: independent Python solver. `plots.py` runs the studies and draws the figure.
- `make_spice.py`, `make_schematic.py`: regenerate the LTspice files from the design values.
- `check_schematic.py`: turns the drawn schematic into a netlist to confirm the wiring.

## Running it

Needs Python 3 with NumPy 2 or newer and Matplotlib, plus schemdraw for the schematic (`pip install schemdraw`). From this folder:

```
python plots.py
python faults.py
python real_switches.py
python stress.py
python diagrams.py
```

Each script prints its numbers and redraws its figure. `real_switches.py` takes about a minute.
Netlists in `sim/` run directly in LTspice.

## References

1. D. V. Rose et al., Phys. Rev. Accel. Beams 27, 120401 (2024). Component values and benchmark.
2. W. A. Stygar et al., Phys. Rev. Accel. Beams 20, 040402 (2017). IMG concept.
3. Field-Distortion Air-Insulated Switches for Next-Generation Pulsed-Power Accelerators, Sandia
   National Laboratories, OSTI 1395749. Switch jitter, pressure and operating point.
4. M. E. Savage, 2017 IEEE Pulsed Power Conference (refurbished Z). Marx switch operating point.
5. T. H. Martin, An Empirical Formula for Gas Switch Breakdown Delay, IEEE Pulsed Power Conference (1989).
6. US Patent 9,294,085. Electrode gap of a 200 kV, 242 psia gas switch.
7. R. Shapovalov, PhD dissertation, Idaho State University (2016), arXiv:1907.05449. Capacitor ratings.
