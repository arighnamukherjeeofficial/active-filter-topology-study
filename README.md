# Comparative Study of Active Filter Topologies in LTspice
**Sallen-Key vs. Multiple-Feedback (MFB) vs. Tow-Thomas: frequency response, distortion, noise, tolerance, stability and high-Q behaviour**

Main design: 4th-order Butterworth low-pass, fc = 10 kHz, unity gain (stage Q = 0.541 and 1.307).
High-Q extension: single 2nd-order stage, f0 = 10 kHz, Q = 1 to 10.

Every test is an LTspice schematic. Every result in this README comes from the LTspice logs in `results/logs`,
and every one of them was checked against an independent prediction (1,020 checks, 0 failures; see
[Validation](#validation)).

---

## Contents
1. [Repository structure](#repository-structure)
2. [Circuits](#circuits)
3. [How to reproduce everything](#how-to-reproduce-everything)
4. [The tests](#the-tests)
5. [Results](#results)
6. [Conclusions](#conclusions)
7. [Assumptions and limitations](#assumptions-and-limitations)
8. [Validation](#validation)

---

## Repository structure

| Path | Contents |
|---|---|
| `ltspice/` | The 15 test schematics (`.asc`) and `opamps.lib`, the op-amp models shared by all of them |
| `run_all.bat` | Runs every schematic in LTspice batch mode and checks the results (Windows) |
| `results/logs/` | LTspice log of every schematic (all `.meas` results) |
| `results/csv/` | One results table per schematic, made from its log |
| `results/check_report.txt` | PASS/FAIL of every schematic against the independent predictions |
| `tools/` | `check_results.py` (log parser and checker) and `expected.json` (the predictions) |
| `figures/` | Figures 1-8, drawn from `results/csv` by `analysis/make_figures.py`, and the circuit drawings from `analysis/make_schematics.py` |
| `validation/` | Schematic generator, wiring checker and the independent solvers that produced the predictions |

All three filters of a test sit in the same schematic, driven by one source, so each test is one file.
Component values are not typed in: they are computed in each schematic from the design equations
(`.param` lines), so one drawing serves every resistor level, Q value and tolerance run.

| Topology | Design (all resistors equal to R) |
|---|---|
| Sallen-Key, unity gain | C_feedback = 2Q/(w0 R), C_ground = 1/(2Q w0 R) |
| MFB, gain -1 per stage | C_ground = 3Q/(w0 R), C_feedback = 1/(3Q w0 R) |
| Tow-Thomas | C = 1/(w0 R), R_Q = Q R |

## Circuits

One second-order low-pass section of each topology. All resistors marked R are 10 kΩ.

**Sallen-Key (unity gain)**

![Sallen-Key section](figures/circuit_sallen_key.png)

**Multiple feedback (MFB, gain -1)**

![MFB section](figures/circuit_mfb.png)

**Tow-Thomas** (U1 lossy integrator, U2 integrator and output, U3 inverter; C_F only with the real op-amps)

![Tow-Thomas section](figures/circuit_tow_thomas.png)

Component values (R = 10 kΩ, f0 = 10 kHz):

| Topology | Part | Butterworth stage 1 (Q = 0.5412) | Butterworth stage 2 (Q = 1.3066) | High-Q stage (Q = 10) |
|---|---|---|---|---|
| Sallen-Key | C1 (feedback) | 1.723 nF | 4.159 nF | 31.83 nF |
| | C2 (ground) | 1.470 nF | 609.1 pF | 79.58 pF |
| MFB | C1 (ground) | 2.584 nF | 6.238 nF | 47.75 nF |
| | C2 (feedback) | 980.3 pF | 406.0 pF | 53.05 pF |
| Tow-Thomas | C (both integrators) | 1.592 nF | 1.592 nF | 1.592 nF |
| | R_Q | 5.412 kΩ | 13.07 kΩ | 100.0 kΩ |
| | C_F (real op-amps) | 22 pF | 22 pF | - |

## How to reproduce everything

Requirements: LTspice (any recent version; the logs here are from 26.2.1). Optional: Python 3 for the automatic check
(standard library only), plus matplotlib for the figures (and schemdraw for the circuit drawings) and numpy and scipy for the validation scripts.

1. Download the repository (Code > Download ZIP) and extract it to a short path such as `C:\Filters`.
2. Double-click `run_all.bat`. It runs all 15 schematics (about 10-15 minutes) and writes the logs to `results\logs`.
3. With Python installed, it then prints a PASS/FAIL line per schematic and saves `results\check_report.txt`.

To run one test: `run_all.bat T2` (any name prefix). To look at waveforms, open a schematic in LTspice,
click Run and click an `out_...` label. Keep `opamps.lib` next to the schematics.

To redraw the figures: `python analysis/make_figures.py`. To redraw the circuits: `python analysis/make_schematics.py`.
To rebuild the predictions: see [validation/README_validation.md](validation/README_validation.md).

## The tests

| File | Test | Op-amp model | Sweep |
|---|---|---|---|
| `T1_AC_GBW` | AC response vs. op-amp gain-bandwidth | single pole (FOPAMP) | GBW 100 kHz-100 MHz |
| `T2_THD` | THD vs. amplitude and frequency | slew-limited (FOPAMP_NL) | 0.1-2 V, 1/2/5 kHz |
| `T2_THD_Mechanisms` | Slew limit vs. common-mode distortion vs. capacitor voltage coefficient | FOPAMP_NL | 5 mechanisms, 1/2 V, 1/5 kHz |
| `T2_IMD` | Two-tone intermodulation | FOPAMP_NL | 0.5-2 V, 1/5 kHz |
| `T3_Noise` | Output noise vs. resistor level | FOPAMP_N, 10 nV/rtHz | R = 1k-100k (7 values) |
| `T4_MonteCarlo` | fc spread: R+C, R only, C only | FOPAMP | 1000 runs per case |
| `T5_Real_AC` | Cut-off, peaking, stopband feedthrough | LT1128, LT1792 | |
| `T5_Real_THD` | THD with real op-amps | LT1128, LT1792 | 0.5/2/8 V, 1/5 kHz |
| `T5_Real_Noise` | Noise with real op-amps | LT1128, LT1792 | R = 1k-100k (7 values) |
| `T5_TT_LoopGain` | Tow-Thomas loop gain at the stage-1 inverter output | LT1128, LT1792 | C_F = 0-47 pF |
| `T5_TT_StepCheck` | Tow-Thomas step response: settling and sustained oscillation | LT1128, LT1792 | C_F = 0/10/22 pF |
| `T5_OpAmp_Char` | Open-loop gain/phase and + input capacitance | LT1128, LT1792 | |
| `T6_HighQ_AC` | f0 and Q accuracy at high Q | FOPAMP | Q = 1-10, GBW 1-100 MHz |
| `T6_HighQ_MC` | f0 and Q spread: passive tolerance, op-amp GBW ±30 % | FOPAMP, 3 MHz | Q = 2/5/10, 300 runs |
| `T6_HighQ_Noise` | Noise vs. Q | FOPAMP_N, 10 MHz | Q = 1-10 |

Op-amp models (`ltspice/opamps.lib`): FOPAMP is a single-pole op-amp (gain AOL, unity-gain frequency GBW,
50 ohm output). FOPAMP_NL adds a tanh input stage (slew rate), output clipping and an input-referred
common-mode error CMK(Vcm² + Vcm³). FOPAMP_N adds white input voltage noise. The real op-amps are the
LTspice library models of the LT1128 (bipolar, 0.85 nV/rtHz) and LT1792 (JFET, 4.2 nV/rtHz) on ±15 V.
All real-op-amp Tow-Thomas filters use 22 pF across the inverter feedback resistor (see test 5d).

## Results

### 1. Frequency response and op-amp bandwidth (`T1_AC_GBW`, Fig. 1)

| GBW | fc Sallen-Key | fc MFB | fc Tow-Thomas | Peaking (SK / MFB / TT) |
|---|---|---|---|---|
| 100 kHz | 9652 Hz | 8907 Hz | 10434 Hz | 0.84 / 0.43 / 5.71 dB |
| 1 MHz | 9995 Hz | 9904 Hz | 10243 Hz | 0.06 / 0.04 / 0.27 dB |
| 100 MHz | 10000 Hz | 9999 Hz | 10003 Hz | 0.00 / 0.00 / 0.00 dB |

![Fig. 1: cut-off error vs. op-amp GBW](figures/fig1_fc_vs_gbw.png)

With a slow op-amp, Sallen-Key and MFB lose bandwidth while Tow-Thomas gains bandwidth and peaking (Q enhancement).
Sallen-Key stopband feedthrough: the output at 10 MHz stays near -92 dB for GBW up to 3 MHz, then falls to
-98 dB (10 MHz GBW) and -132 dB (100 MHz GBW). The floor depends on how much loop gain is left to lower the
op-amp output impedance. With the real op-amps it is -80.6 dB (LT1128) and -83.5 dB (LT1792), because their
output impedance rises with frequency (test 5a). MFB and Tow-Thomas stay below -150 dB.

### 2. Distortion (`T2_THD`, `T2_THD_Mechanisms`, `T2_IMD`, Fig. 2)

With only the slew-rate limit (1 MHz, 0.3 V/µs op-amp), THD at 5 kHz, 2 V is -83.6 (SK), -81.3 (MFB) and
-85.2 dB (TT); IMD3 at 5 kHz, 2 V is -87.1, -83.1 and -86.2 dBc. These differences are 2-4 dB and depend on the
model, as the mechanism test shows (2 V peak, 1 kHz):

| Mechanism | Sallen-Key | MFB | Tow-Thomas |
|---|---|---|---|
| Slew limit only | -128.2 dB | -123.3 dB | -130.2 dB |
| + common-mode distortion, CMK = 1e-5 | -89.1 dB | -123.3 dB | -130.2 dB |
| + common-mode distortion, CMK = 1e-4 | -69.1 dB | -123.3 dB | -130.2 dB |
| + capacitor voltage coefficient 1e-4 /V² | -91.7 dB | -91.8 dB | -91.5 dB |
| + capacitor voltage coefficient 1e-3 /V² | -71.6 dB | -71.6 dB | -71.5 dB |

![Fig. 2: distortion mechanisms](figures/fig2_thd_mechanisms.png)

Common-mode distortion affects only Sallen-Key, whose op-amp inputs follow the signal; MFB and Tow-Thomas
inputs sit at virtual ground. Capacitor voltage coefficient affects all three equally and dominates at 1 kHz
once it reaches 1e-4 /V². So a distortion ranking is only meaningful for a stated op-amp and capacitor type.

![Fig. 8: THD with real op-amps](figures/fig8_real_thd.png)

With the real op-amps (test 5b, Fig. 8), THD stays below -116 dB even at 8 V peak and 5 kHz. Values below about
-140 dB are at the simulator's numerical floor and are reported only as "below -140 dB". The one case clearly
above the floor (LT1792, 8 V, 5 kHz) gives -118.9 (SK), -116.1 (MFB) and -120.5 dB (TT): a 4 dB spread.

### 3. Noise (`T3_Noise`, `T5_Real_Noise`, Fig. 3)

Ideal op-amp with 10 nV/rtHz, R = 10k, 20 Hz-20 kHz: 7.03 (SK), 10.54 (MFB), 9.87 µV (TT).
With this op-amp, Tow-Thomas (six op-amps) is the noisiest below about 5 kΩ and MFB above. MFB's op-amps run at
a noise gain of 2 at low frequency, falling towards 1 at high frequency (all resistors equal).

Real op-amps, R = 10k: LT1128 6.86 / 10.70 / 7.05 µV, LT1792 5.52 / 8.81 / 6.90 µV (SK / MFB / TT).
With both real op-amps MFB is the noisiest at every resistor level.
![Fig. 3: noise vs. resistor level with real op-amps](figures/fig3_noise_vs_R.png)

The bipolar LT1128 is quieter only at low resistance: the crossover is at **4.2 kΩ (SK), 4.0 kΩ (MFB) and
9.0 kΩ (TT)**. Above that, its 1 pA/rtHz current noise in the resistors dominates. With 10 kΩ resistors (13 nV/rtHz
each) the LT1128's 0.85 nV/rtHz voltage noise is wasted; it pays off only with resistors of about 1-2 kΩ.

### 4. Component tolerance (`T4_MonteCarlo`, Fig. 4)

Standard deviation of fc over 1000 runs (uniform tolerances, op-amps fixed):

| Tolerances | Sallen-Key | MFB | Tow-Thomas |
|---|---|---|---|
| R 1 % and C 5 % | 2.09 % | 2.06 % | 2.24 % |
| R 1 % only | 0.30 % | 0.41 % | 0.96 % |
| C 5 % only | 2.05 % | 2.08 % | 2.04 % |

![Fig. 4: Monte Carlo spread of fc](figures/fig4_montecarlo.png)

With realistic capacitors (5 %) the three are indistinguishable: capacitor tolerance sets the spread.
The resistor-only case shows the real difference in sensitivity: Tow-Thomas is about 3 times more sensitive
to resistor tolerance than Sallen-Key, because more resistors set its f0.

### 5. Real op-amps and stability (`T5_*`, Fig. 5)

**Cut-off with real op-amps.** fc: SK 9935 / 9839 Hz, MFB 9986 / 9987 Hz, TT 10141 / 10164 Hz (LT1128 / LT1792).
The Sallen-Key shift comes from the op-amp's + input capacitance, which adds to the grounded capacitors:
5.45 pF (LT1128) and 14.0 pF (LT1792), measured in `T5_OpAmp_Char`, reproduce it within 6 %.
MFB and Tow-Thomas inputs sit at virtual ground and are unaffected. The Tow-Thomas rise of 1.4-1.6 % and
0.07-0.09 dB peaking is caused by the 22 pF stabilising capacitor.

**Tow-Thomas stability.** Phase margin of the loop gain at the stage-1 inverter output (U3). The injection
point breaks both the inverter's own loop and the outer biquad loop, so this is the loop gain at that node:

| C_F | 0 pF | 2 pF | 5 pF | 10 pF | 22 pF | 47 pF |
|---|---|---|---|---|---|---|
| LT1128 | -2.2° | 7.3° | 19.8° | 34.7° | **47.4°** | 50.1° |
| LT1792 | 32.7° | 38.6° | 46.9° | 58.0° | **70.7°** | 74.7° |

![Fig. 5: Tow-Thomas phase margin vs. stabilising capacitor](figures/fig5_loopgain.png)

Without the capacitor the LT1128 version oscillates (1.05 V peak-to-peak at the inverter output in the step
test); with 10 or 22 pF it settles fully. The step test cannot separate 10 pF from 22 pF: its ringing probe
(100 kHz high-pass) mainly responds to the filter's own step response and reads the same in both cases.
22 pF is chosen on the phase-margin data: 10 pF leaves 35°, below the usual 45° target; 22 pF gives 47°.
The loop crosses over at 1.7-2.9 MHz, well below the 10 MHz expected from a 20 MHz single-pole op-amp with a
feedback factor of 0.5. Test 5f shows why: the LT1128 model's open-loop gain falls faster than a single pole above
1 MHz (8 dB at 2 MHz, unity at 3.75 MHz, phase -131° there), so |A·β| reaches 1 near 2-2.5 MHz; the op-amp's
input capacitance lowers the feedback factor and the crossover a little further.

### 6. High Q (`T6_HighQ_*`, Figs. 6 and 7)

Single stage, f0 = 10 kHz, 3 MHz op-amp (TL07x class), Q = 10:

| | Sallen-Key | MFB | Tow-Thomas |
|---|---|---|---|
| f0 error | -3.2 % | -4.7 % | -0.5 % |
| Q error | +2.7 % | +0.9 % | +15.6 % |
| f0 spread, op-amp GBW ±30 % | 0.59 % | 0.84 % | 0.07 % |
| Q spread, op-amp GBW ±30 % | 0.51 % | 0.14 % | 1.77 % |
| Q spread, R 1 % and C 5 % | 2.0 % | 2.0 % | 2.6 % |
| Output noise (10 nV/rtHz, 20 Hz-20 kHz) | 126 µV | 187 µV | 18 µV |

All three stages use the equal-resistor design. At Q = 10 this gives Sallen-Key a 400:1 and MFB a 900:1 capacitor
ratio, so part of the noise and sensitivity differences comes from the design rule, not only the topology;
other designs (for example equal capacitors with gain) were not tested.

![Fig. 6: Q error and Q spread at high Q](figures/fig6_highq_accuracy.png)

![Fig. 7: noise vs. Q](figures/fig7_highq_noise.png)

At high Q the ranking changes. Tow-Thomas keeps f0 accurate and is 7-10 times quieter, but its Q is the most
sensitive to op-amp bandwidth (uncompensated Q enhancement). MFB holds Q best; Sallen-Key sits between.
With equal-R designs, passive-tolerance sensitivity of Q barely grows with Q for any topology (2.0-2.6 % at Q = 10):
the high-Q differences come mainly from the op-amp.

## Conclusions

For a **low-Q (Q ≤ 1.3), unity-gain Butterworth low-pass with equal-resistor designs**:
- All three meet the response with a fast op-amp; with a slow op-amp Sallen-Key loses least bandwidth and
  Tow-Thomas peaks (Q enhancement).
- Sallen-Key is the quietest at resistor levels up to about 10 kΩ and needs the fewest parts, but it is the only
  one exposed to op-amp common-mode distortion and input capacitance, and it has the worst stopband feedthrough.
- MFB is the noisiest with both real op-amps (about 50 % more noise than Sallen-Key at 10 kΩ).
- Tolerance spread is set by the capacitors and is the same for all three; Tow-Thomas is the most sensitive to resistors.
- Tow-Thomas needs a stabilising capacitor across the inverter feedback resistor: without it the LT1128 version
  oscillates and the LT1792 version has only 33° phase margin (22 pF gives 47° and 71°).
- Distortion differences are model-dependent: with good op-amps and C0G/film capacitors all three are far below
  -100 dB; with ceramic capacitors or op-amps with poor common-mode linearity the ranking is set by those effects.

For **high Q (5-10), equal-resistor designs**: Tow-Thomas gives the most accurate and stable f0 and by far the lowest
noise, but needs fast op-amps or Q compensation; MFB gives the most stable Q.

## Assumptions and limitations
- Simulation only; no hardware measurement.
- One response type: low-pass. Main study: 4th-order Butterworth (Q = 0.541, 1.307); high-Q study: single stage.
- Equal-resistor designs for all topologies; other design methods (equal-capacitor, gain > 1) have different sensitivities.
- Tolerances are uniform (LTspice `mc()`), and op-amps do not vary except in test 6b.
- Common-mode distortion and capacitor voltage coefficient are parameter studies with illustrative coefficients,
  not models of specific parts.
- Real-op-amp results depend on the LTspice library macromodels of the LT1128 and LT1792.
- Tow-Thomas Q compensation (phase-lead) is not studied.
- THD below about -140 dB is at the numerical floor of the simulator (reltol 1e-5, 0.1 µs step).

## Validation
The schematics and results were checked in four independent ways:

1. **Wiring.** Every `.asc` file is read back from its wires and pin positions only, and its AC response is
   compared with a reference circuit built directly from the design equations: all 15 files agree to better
   than 1e-13 (relative). The check detects a deliberately wrong part value or a missing wire.
2. **Predictions.** Independent solvers (own MNA AC and noise solvers, a trapezoidal transient solver with the
   same non-linear op-amp model, and 100,000-run Monte Carlo references) predict 1,020 values before LTspice runs.
3. **Comparison.** `tools/check_results.py` compares every LTspice result with its prediction:
   0.1 dB for dB values (0.3 dB in the mechanism test), 0.5 deg for phase, 0.1-1 % for frequencies and noise, and
   99.99 % ranges for Monte Carlo statistics. Real-op-amp predictions use datasheet single-pole estimates and are
   checked only where those are valid (cut-off of MFB/TT, audio-band noise, ±20 %). Result: 14 of 14 files PASS,
   1,020 checks, 0 failures (`results/check_report.txt`). `T5_Real_THD` has no independent prediction.
4. **Cross-checks between tests.** The + input capacitance measured in test 5f matches the value needed to explain
   the Sallen-Key cut-off shift in test 5a within 6 %; loop gain (5d) and step response (5e) agree on which
   configurations are stable.
