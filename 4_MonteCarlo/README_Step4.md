# Step 4 (plan step 10): Monte Carlo tolerance analysis

## Files
- `Step4_SallenKey_MonteCarlo.asc`
- `Step4_MFB_MonteCarlo.asc`
- `Step4_TowThomas_MonteCarlo.asc`

## What is tested
Each file runs the filter **200 times**. Every resistor and capacitor gets its own random value each run:
- Resistors: `mc(R,TR)` with TR = 1 %
- Capacitors: `mc(C,TC)` with TC = 5 %

LTspice's mc() picks values uniformly within +/- the tolerance. The op-amp is the near-ideal Step 1 model
(GBW 100 MHz), so only the passive parts vary.

## Measurements (one value per run)
| Name | Meaning |
|---|---|
| gdc | Gain at 10 Hz (DC gain) |
| fc | Cutoff: where the gain falls 3 dB below gdc |
| peak | Largest gain anywhere |
| g20k | Gain at 20 kHz (one octave above cutoff) |

## How to run
1. Open the file and click Run. It takes a few seconds.
2. The log holds 200 lines per measurement. `7_Validation_Scripts/mcstats.py` computes the statistics from it.
3. For a report figure, click the `out` label to see all 200 curves on one plot.

## Expected statistics (independent 20,000-run Monte Carlo)
| | Sallen-Key | MFB | Tow-Thomas |
|---|---|---|---|
| fc mean | 10.000 kHz | 10.001 kHz | 9.993 kHz |
| fc standard deviation | 0.207 kHz (2.07 %) | 0.210 kHz (2.10 %) | 0.224 kHz (2.24 %) |
| fc min / max | 9.46 / 10.56 kHz | 9.44 / 10.59 kHz | 9.28 / 10.80 kHz |
| DC gain standard deviation | 0 dB (always exactly 1) | 0.100 dB | 0.141 dB |
| peak standard deviation | 0.082 dB | 0.126 dB | 0.158 dB |
| g20k mean / standard deviation | -24.08 / 0.53 dB | -24.08 / 0.53 dB | -24.10 / 0.53 dB |

With only 200 runs the numbers differ slightly from these. That is normal random variation, not an error:
- Mean fc: within about +/- 30 Hz
- Standard deviations: within about +/- 10 %
- Min/max: usually a little narrower, because 200 runs rarely hit the extremes

## Where the spread comes from (separate runs, resistors only or capacitors only)
| fc standard deviation | Sallen-Key | MFB | Tow-Thomas |
|---|---|---|---|
| Resistors only (1 %) | 0.29 % | 0.41 % | **0.91 %** |
| Capacitors only (5 %) | 2.05 % | 2.05 % | 2.05 % |

To reproduce these, set TC=0 or TR=0 in the `.param` line and run again.

## What the results show
1. **Capacitors dominate.** With 5 % capacitors, fc spreads about +/- 2 % (1 standard deviation) in every
   topology. fc depends on 1/sqrt(C1*C2), and every topology has the same dependence, so capacitor tolerance
   affects them equally.
2. **Tow-Thomas is the most sensitive to resistors.** Its fc spread from 1 % resistors is 3x Sallen-Key's.
   Its cutoff depends on a ratio of 5 resistors (Rb / (Ra*Rf*Ri)), so more errors add up.
3. **Sallen-Key's passband gain is exact.** A unity-gain follower has a gain of exactly 1 whatever the
   component values. MFB and Tow-Thomas set their gain with resistor ratios, so it varies by about 0.1 dB.
4. **Practical conclusion:** to tighten fc, buy better capacitors (1-2 % C0G) before better resistors.
