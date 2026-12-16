# Comparative Study of Active Filter Topologies in LTspice
**Sallen-Key vs. Multiple-Feedback (MFB) vs. Tow-Thomas: 4th-order Butterworth low-pass, fc = 10 kHz, unity gain**

This repository holds every resource of the project: LTspice schematics, a results CSV for every
schematic, the raw LTspice logs, the combined dataset, report figures, and the independent validation scripts.

## Folder structure
| Folder | Plan steps | Contents |
|---|---|---|
| `1_AC_Response` | 3-6 | 3 schematics + results CSVs: cutoff, peaking and stopband vs. op-amp GBW |
| `2_Distortion_THD_IMD` | 7-8 | 6 schematics + CSVs + logs: THD and two-tone IMD with a slew-limited op-amp |
| `3_Noise` | 9 | 3 schematics + CSVs: noise and dynamic range vs. resistor value |
| `4_MonteCarlo` | 10 | 3 schematics + CSVs (200 runs each) + logs: tolerance spread |
| `5_RealOpAmps` | 11 | 12 schematics + CSVs + logs: LT1128 (bipolar) and LT1792 (JFET) |
| `5_RealOpAmps/Stability_Checks` | 11 | 3 step-response tests + 2 loop-gain (phase margin) tests: the LT1128 Tow-Thomas oscillation and its fix |
| `5_RealOpAmps/Superseded_Logs` | - | Invalid logs kept for reference (unfixed oscillating circuit, flawed first check) |
| `6_Analysis` | 12 | `results_all.csv` (all 2,862 results), 8 report figures, scripts |
| `7_Validation_Scripts` | - | Independent Python solvers that produced the expected values |

Each step folder has its own README with the test description, expected values and findings.

## Files that belong together
Every schematic `X.asc` has `X_results.csv` beside it (and `logs/X.log` where the log was saved as a file).
- CSV columns = the `.step` parameters (e.g. `amp`, `fin`, `r`, `gbw`) followed by every `.meas` result in that schematic.
- Column units: `fc` in Hz; `*_dB`, `thd_db`, `imd3_*` in dB; noise in V/rtHz (`en_1k`) and V rms (`vn_*`), except Step 1
  and Step 3 CSVs, whose column names state their units. `h1`-`h5` are harmonic amplitudes in V peak.
- Steps 1 and 3 CSVs were transcribed from the LTspice simulation output (the `.log` files of those runs were not archived).
  All other CSVs are read directly from the `.log` files by `6_Analysis/make_results_csv.py`.

## How to reproduce
1. Open any `.asc` in LTspice and click Run (LT1128/LT1792 models come with LTspice; nothing to install).
2. Press Ctrl+L for the measurements and compare them with the matching `_results.csv`.
3. To rebuild the data and figures: `pip install numpy matplotlib`, then in `6_Analysis` run
   `python make_results_csv.py`, `python build_dataset.py`, `python make_figures.py`.

## Corrections applied during the project (all already in these files)
1. Step 1: the input source got a value of 0 (it had none, which would have stopped the simulation from running).
2. Step 1: `db(V(out))` measurements changed to `mag(V(out))`. LTspice treats db() as complex in AC analysis.
3. Step 5: in Tow-Thomas, the LT1128 oscillates (1.05 V p-p on the inverter outputs). Fixed with 10 pF across each
   inverter feedback resistor (`*_LT1128fix_*`), which moves fc by +0.6 %. A loop-gain test (Middlebrook voltage injection)
   confirms it: inverter phase margin is -2.2 deg with no capacitor, 34.7 deg with 10 pF and 47.4 deg with 22 pF (LT1792: 32.7 deg with no capacitor).
   Crossover is similar for both op-amps (1.7 vs 1.3 MHz), so the cause is not higher bandwidth. The data fit phase lag at the
   inverting input (op-amp input capacitance with the 10 kOhm network) on top of the LT1128's smaller phase reserve.
   This also explains why the Sallen-Key followers (no input resistor) were stable.
4. Step 5: the no-input oscillation check could not show an oscillation and was replaced by a 1 V step test.
5. LT1028 was replaced by the LT1128 (the LT1028 is not stable at a gain of +1), and LT6230 by the LT1792 (the LT6230 model uses a different 6-pin layout).

## Validation summary
| Step | Checked against | Agreement |
|---|---|---|
| 1 AC response | Exact AC solver | fc within 0.02 %, gains within 0.1 dB |
| 2 THD / IMD | Independent transient simulator | within 0.1 dB (even down to -180 dB) |
| 3 Noise | Exact noise analysis | within 0.1 % |
| 4 Monte Carlo | 20,000-run reference | mean and spread inside the 95 % range for 200 runs |
| 5 Real op-amps | Datasheet-based estimates | noise within 8-15 %; LT1792 THD within 2 dB |
| All schematics | Wiring rebuilt from the `.asc` files | no open pins; fc = 10.00 kHz (10.06 kHz with the 10 pF fix) |

## Key results
| | Sallen-Key | MFB | Tow-Thomas |
|---|---|---|---|
| fc error, GBW = 10 x fc | -3.5 % | -10.9 % | +4.3 % |
| Peaking, GBW = 10 x fc | 0.84 dB | 0.43 dB | 5.71 dB |
| THD, 5 kHz 2 V (slew-limited op-amp) | -83.6 dB | -81.3 dB | -85.2 dB |
| Audio-band noise, 10 kOhm, 10 nV/rtHz | 7.03 uV | 10.54 uV | 9.87 uV |
| Monte Carlo fc spread (1 sigma) | 2.13 % | 2.21 % | 2.23 % |
| DC gain spread | 0 dB | 0.094 dB | 0.144 dB |
| THD, 5 kHz 2 V, LT1792 / LT1128 | -143 / -172 dB | -140 / -169 dB | -145 / -175 dB |
| Op-amp count | 2 | 2 | 6 |

**Conclusion:** no topology wins everything.
- Sallen-Key is the best general choice: quietest, most robust to tolerances, and fewest op-amps.
- Tow-Thomas has the lowest distortion. In return it is the most sensitive to resistor tolerance and op-amp speed, and needed a stability fix.
- The op-amp should suit the impedance level: bipolar (LT1128) below about 5 kOhm, JFET (LT1792) above.
