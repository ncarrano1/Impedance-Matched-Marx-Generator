# Impedance-Matched Marx Generator (simulation only)

An independent design study: a basic circuit model of an impedance-matched Marx generator (IMG),
built to be extended.
All component values come from one open-access paper (reference 1). No hardware.

## How it works

Each stage is a "brick" (two charged capacitors and a switch in series), so it behaves as a
series $RLC$ source. Stage $j$ drives a coaxial line segment of impedance $jZ_1$. If the stages
fire one line transit time apart, each one adds its voltage to the passing wave while the
current stays the same, so no segment reflects.

The load for peak power is

$$Z = 1.1\sqrt{L/C} + 0.8R$$

## Basic design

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

## Not modeled yet

Switch jitter and prefire, realistic switch resistance, trigger and charging circuits,
line losses, stray capacitance.

## Files

- `img_4stage.asc`: LTspice schematic. Open it and press Run.
- `sim/`: LTspice netlists. `img_30stage.cir` steps through the three trigger orders.
- `img_model.py`: independent Python solver. `plots.py` runs the studies and draws the figure.
- `make_spice.py`, `make_schematic.py`: regenerate the LTspice files from the design values.
- `check_schematic.py`: turns the drawn schematic into a netlist to confirm the wiring.

## References

1. D. V. Rose et al., Phys. Rev. Accel. Beams 27, 120401 (2024). Component values and benchmark.
2. W. A. Stygar et al., Phys. Rev. Accel. Beams 20, 040402 (2017). IMG concept.
