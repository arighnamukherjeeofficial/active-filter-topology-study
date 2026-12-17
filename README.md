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
| `7_Validation_Scripts` | - | Independent Python solvers that produced the expected values, and the batch-run checker |
| `run_all.bat` | - | Runs all schematics in one go and checks the results ([details](#run-everything-at-once-recommended)) |

Full instructions are in [Step-by-step reproduction](#step-by-step-reproduction) below.

Each step folder has its own README with the test description, expected values and findings.

Every schematic is drawn with titled boxes for the input source, each filter stage (with its Q), the simulation
commands, the op-amp model and the measurement block. Parts are spaced so that names, values and net labels do not overlap.

## Files that belong together
Every schematic `X.asc` has `X_results.csv` beside it (and `logs/X.log` where the log was saved as a file).
- CSV columns = the `.step` parameters (e.g. `amp`, `fin`, `r`, `gbw`) followed by every `.meas` result in that schematic.
- Column units: `fc` in Hz; `*_dB`, `thd_db`, `imd3_*` in dB; noise in V/rtHz (`en_1k`) and V rms (`vn_*`), except Step 1
  and Step 3 CSVs, whose column names state their units. `h1`-`h5` are harmonic amplitudes in V peak.
- Steps 1 and 3 CSVs were transcribed from the LTspice simulation output (the `.log` files of those runs were not archived).
  All other CSVs are read directly from the `.log` files by `6_Analysis/make_results_csv.py`.

## Step-by-step reproduction

### 0. Requirements
- **LTspice** 24 or newer (results produced with LTspice 26.0.2 for Windows). The LT1128 and LT1792 models ship with LTspice
  (`LTC.lib`), so no extra libraries are needed.
- **Python 3.10+** with `numpy`, `scipy`, `matplotlib` (`pip install numpy scipy matplotlib`). Only needed for the
  data, figures and independent validation; not needed for the LTspice runs.

### Run everything at once (recommended)
LTspice runs one analysis type per simulation (`.ac`, `.tran` or `.noise`), so the 32 tests cannot be merged into a single
schematic without changing them. Instead, `run_all.bat` (Windows) runs every schematic in LTspice batch mode, one after
another, with no clicking:

| Command | Runs |
|---|---|
| `run_all.bat` (or double-click it) | all 32 schematics |
| `run_all.bat 2` | only Step 2 (any step number 1-5 works) |
| `run_all.bat all keepraw` | all, keeping the `.raw` waveform files for plotting |

For each schematic it creates the netlist (`LTspice -netlist`), simulates it (`LTspice -b`) and saves the log to
`batch_run/logs/`. If Python is installed it then runs `7_Validation_Scripts/check_batch_run.py`, which writes one results
CSV per schematic to `batch_run/csv/` and compares every value with the archived `_results.csv`:
0.1 dB for dB values (both below -140 dB counts as a match), 0.5 deg for phase, 0.5 % for everything else, and
mean/standard deviation for the Monte Carlo files (their random values change every run). The report, one PASS/FAIL line
per schematic, is printed and saved to `batch_run/check_report.txt`. The schematics themselves are not modified.

LTspice is found in its standard install folders. If it is elsewhere, set its path first:
`set LTSPICE=D:\path\to\LTspice.exe`, then run `run_all.bat` from the same Command Prompt.

### General procedure for every schematic (one file at a time)
1. Open the `.asc` file in LTspice (File > Open).
2. Click **Run**. Each file holds all its own settings (`.param`, `.step`, analysis, `.meas`), so nothing needs editing.
3. Press **Ctrl+L** (View > SPICE Error Log) to see the measurements. Each `.step` line lists the parameter values for that run.
4. Compare with the `_results.csv` beside the schematic (same name + `_results.csv`). One CSV row = one `.step` run.
5. To plot: click the `out` label (or right-click the plot > Add Traces).

Notes:
- "Direct Newton iteration failed ... Gmin stepping succeeded" in the Step 5 logs is normal for the vendor models.
- Monte Carlo (Step 4) uses random values, so every run differs slightly. Compare statistics, not individual rows.
- THD values below about -150 dB are at LTspice's numerical floor. Treat them as "below -150 dB".

### Step 1: AC response vs. op-amp GBW (`1_AC_Response`)
| File | Topology |
|---|---|
| `Step1_SallenKey_AC.asc` | Sallen-Key (2 op-amps) |
| `Step1_MFB_AC.asc` | Multiple feedback (2 op-amps) |
| `Step1_TowThomas_AC.asc` | Tow-Thomas (6 op-amps) |

- **Analysis:** `.ac` 10 Hz-10 MHz; `.step param GBW list 100k 300k 1Meg 3Meg 10Meg 100Meg` (steps 1-6).
- **Op-amp:** single-pole model `FOPAMP` (GBW stepped, open-loop gain 1M, 50 ohm output).
- **Measurements:** `fc` (-3 dB frequency, Hz), `peak` (max gain), `g100k`, `g1M`, `g10M` (gain at those frequencies),
  `sbmin` (lowest gain above 20 kHz). Gains print as `(x dB, 0 deg)`.
- **Check values** (step 1, GBW = 100 kHz / step 6, GBW = 100 MHz):

| | fc step 1 | fc step 6 | peak step 1 | g10M step 1 |
|---|---|---|---|---|
| Sallen-Key | 9653.8 Hz | 10001.7 Hz | 0.842 dB | -92.3 dB |
| MFB | 8908.9 Hz | 10000.8 Hz | 0.431 dB | -216.2 dB |
| Tow-Thomas | 10430.6 Hz | 9999.7 Hz | 5.713 dB | -184.4 dB |

- **Tolerance:** fc within 0.02 %, gains within 0.1 dB (values below about -150 dB are numerical-floor values).
- **Figures:** Fig. 1 (cutoff error) and Fig. 2 (peaking).

### Step 2: distortion, THD and two-tone IMD (`2_Distortion_THD_IMD`)
| File | Test |
|---|---|
| `Step2_SallenKey_THD.asc`, `Step2_MFB_THD.asc`, `Step2_TowThomas_THD.asc` | THD, single sine |
| `Step2_SallenKey_IMD.asc`, `Step2_MFB_IMD.asc`, `Step2_TowThomas_IMD.asc` | IMD3, two tones (FT and FT + 200 Hz) |

- **Op-amp:** `FOPAMP_NL`: GBW 1 MHz, gain 100k, slew rate 0.3 V/us (tanh input stage), output limit +/-4.5 V.
- **THD files:** `.tran` 12 ms; amplitude `AMP` 0.1/0.5/1/2 V peak at `FIN` 1/2/5 kHz (12 runs, about 25 s).
  Steps 1-4 = 1 kHz, 5-8 = 2 kHz, 9-12 = 5 kHz (amplitude changes fastest).
  Harmonics come from Fourier integrals over 2-12 ms (`h1`-`h5`); results: `THD_dB`, `H2_dB`, `H3_dB`.
- **IMD files:** total peak `AMP` 0.5/1/2 V with `FT` 1 kHz (steps 1-3) and 5 kHz (steps 4-6); results
  `IMD3_low_dBc` (at FT-200 Hz) and `IMD3_high_dBc` (at FT+400 Hz).
- **Check values** (5 kHz, 2 V = THD step 12, IMD step 6):

| | THD_dB | IMD3 low / high (dBc) |
|---|---|---|
| Sallen-Key | -83.61 | -87.06 / -85.78 |
| MFB | -81.29 | -83.13 / -82.07 |
| Tow-Thomas | -85.19 | -86.18 / -84.87 |

- **Tolerance:** within 0.1 dB. Logs: `logs/`. Figures: Fig. 3 (THD vs. amplitude), Fig. 4 (THD vs. frequency).

### Step 3: noise and dynamic range (`3_Noise`)
| File | Topology |
|---|---|
| `Step3_SallenKey_Noise.asc`, `Step3_MFB_Noise.asc`, `Step3_TowThomas_Noise.asc` | one per topology |

- **Analysis:** `.noise V(out) V1` 1 Hz-10 MHz. `.step param R list 1k 10k 100k` (all capacitors scale by 10k/R, so fc stays
  10 kHz) and `.step param ENOISE list 0 10n` (noiseless vs. 10 nV/rtHz op-amp).
  Steps 1-3: ENOISE = 0, R = 1k/10k/100k; steps 4-6: ENOISE = 10n.
- **Measurements:** `en_1k` (V/rtHz at 1 kHz), `vn_audio` (V rms, 20 Hz-20 kHz), `vn_total` (V rms, 1 Hz-10 MHz),
  `DR_dB` (4.5 V peak / vn_total).
- **Check values** (`vn_audio`, step 5 = R 10k with 10 nV/rtHz op-amp): Sallen-Key 7.03 uV, MFB 10.54 uV, Tow-Thomas 9.87 uV.
  Noiseless op-amp, R 10k (step 2) `en_1k`: 26.11 / 45.11 / 49.43 nV/rtHz.
- **Tolerance:** within 0.1 %. Figure: Fig. 5.

### Step 4: Monte Carlo tolerance (`4_MonteCarlo`)
| File | Topology |
|---|---|
| `Step4_SallenKey_MonteCarlo.asc`, `Step4_MFB_MonteCarlo.asc`, `Step4_TowThomas_MonteCarlo.asc` | one per topology |

- **Analysis:** `.ac`; `.step param run 1 200 1` (200 runs). Every R is `mc(value,TR)` with TR = 1 %, every C is
  `mc(value,TC)` with TC = 5 % (uniform). Op-amp: near-ideal `FOPAMP` (GBW 100 MHz).
- **Measurements per run:** `gdc` (gain at 10 Hz), `fc` (-3 dB below gdc), `peak`, `g20k`.
- **Statistics:** `python 7_Validation_Scripts/mcstats.py 4_MonteCarlo/logs/*.log` (or your own new logs).
- **Expected** (20,000-run reference; a 200-run set should fall inside these ranges):

| | fc mean | fc sd | DC-gain sd |
|---|---|---|---|
| Sallen-Key | 10.000 kHz (+/-30 Hz) | 2.07 % (+/-10 %) | 0 dB |
| MFB | 10.001 kHz (+/-30 Hz) | 2.10 % (+/-10 %) | 0.10 dB |
| Tow-Thomas | 9.993 kHz (+/-30 Hz) | 2.24 % (+/-10 %) | 0.14 dB |

- **Archived run:** 9.983 / 9.992 / 9.984 kHz mean; 2.13 / 2.21 / 2.23 % sd. Figure: Fig. 6.
- **Resistor-only or capacitor-only spread:** set `TC=0` or `TR=0` in the `.param` line and re-run.

### Step 5: real op-amp models (`5_RealOpAmps`)
LT1128 (bipolar) and LT1792 (JFET), from LTspice's `LTC.lib`, powered from +/-15 V through the wrapper `OA_<part>`.

| Case | LT1128 file | LT1792 file |
|---|---|---|
| Sallen-Key THD | `Step5_SallenKey_LT1128_THD.asc` | `Step5_SallenKey_LT1792_THD.asc` |
| Sallen-Key noise | `Step5_SallenKey_LT1128_Noise.asc` | `Step5_SallenKey_LT1792_Noise.asc` |
| MFB THD | `Step5_MFB_LT1128_THD.asc` | `Step5_MFB_LT1792_THD.asc` |
| MFB noise | `Step5_MFB_LT1128_Noise.asc` | `Step5_MFB_LT1792_Noise.asc` |
| Tow-Thomas THD | `Step5_TowThomas_LT1128fix_THD.asc` (with 10 pF) | `Step5_TowThomas_LT1792_THD.asc` |
| Tow-Thomas noise | `Step5_TowThomas_LT1128fix_Noise.asc` (with 10 pF) | `Step5_TowThomas_LT1792_Noise.asc` |

- **THD files:** steps 1-3 = 1 kHz at 0.5/1/2 V, steps 4-6 = 5 kHz at 0.5/1/2 V. Check (step 6, 5 kHz 2 V):
  LT1792: -143.1 / -140.2 / -144.9 dB; LT1128: -172.0 / -168.8 / -175.3 dB (Sallen-Key / MFB / Tow-Thomas).
- **Noise files:** steps 1-3 = R 1k/10k/100k. Check `vn_audio` at 1k and 100k:
  LT1128: 1.77 / 44.8 uV (Sallen-Key), 2.79 / 71.2 uV (MFB), 2.06 / 39.0 uV (Tow-Thomas);
  LT1792: 2.55 / 14.7 uV, 3.81 / 27.5 uV, 3.64 / 19.7 uV. `DR_dB` uses a 10 V peak output.
- **Figures:** Fig. 7 (noise crossover), Fig. 8 (THD for the three op-amp types).

**Stability checks (`5_RealOpAmps/Stability_Checks`)**, Tow-Thomas only:

| File | What it shows | Check values |
|---|---|---|
| `Step5_TowThomas_LT1128_StepCheck.asc` | 1 V step, LT1128 without fix: sustained oscillation | `pp_v3_1` = 1.05 V p-p after settling |
| `Step5_TowThomas_LT1128fix_StepCheck.asc` | same with 10 pF fix | `pp_v3_1` = 0, `dc_out` = 1.00 V, `peak_out` = 1.113 V |
| `Step5_TowThomas_LT1792_StepCheck.asc` | LT1792, no fix needed | `pp_v3_1` = 0, `peak_out` = 1.112 V |
| `Step5_TowThomas_LT1128_LoopGain.asc` | inverter loop gain (Middlebrook injection), `CF` stepped 1f/2p/5p/10p/22p | phase margin -2.2 / 7.3 / 19.8 / 34.7 / 47.4 deg |
| `Step5_TowThomas_LT1792_LoopGain.asc` | same for LT1792 | phase margin 32.7 / 38.6 / 46.9 / 58.0 / 70.7 deg |

In the loop-gain logs, `PM_deg` prints as `(0dB, X deg)`; X is the phase margin. `f_cross` is the crossover frequency.
`Superseded_Logs/` holds the invalid unfixed Tow-Thomas LT1128 THD/noise logs and the first (flawed) no-input check,
for reference only.

### Step 6: data and figures (`6_Analysis`)
Run from the repository root:
```
python 6_Analysis/make_results_csv.py   # rebuilds every *_results.csv from the .log files in each logs/ folder
python 6_Analysis/build_dataset.py      # rebuilds 6_Analysis/results_all.csv (2,862 rows, long format)
python 6_Analysis/make_figures.py       # rebuilds 6_Analysis/figures/fig1-fig8 (300 dpi)
```
To use your own runs, save each LTspice `.log` under the step's `logs/` folder with the schematic's name
(e.g. `2_Distortion_THD_IMD/logs/Step2_MFB_THD.log`) and re-run the three commands.

| Figure | Source data |
|---|---|
| `fig1_fc_error_vs_gbw.png`, `fig2_peaking_vs_gbw.png` | Step 1 |
| `fig3_thd_vs_amplitude.png`, `fig4_thd_vs_frequency.png` | Step 2 THD |
| `fig5_noise_vs_impedance.png` | Step 3 |
| `fig6_montecarlo_fc.png` | Step 4 |
| `fig7_real_opamp_noise.png` | Step 5 noise |
| `fig8_thd_opamps.png` | Step 2 + Step 5 THD |

### Step 7: independent validation (`7_Validation_Scripts`)
Run from inside `7_Validation_Scripts`:

| Command | Reproduces | Compare with |
|---|---|---|
| `python verify.py` | Step 1 fc, peaking, stopband for all GBW values | `expected_ac.txt`, Step 1 CSVs |
| `python run_thd.py SK THD` (also `MFB`, `TT`; `IMD` instead of `THD`) | Step 2 THD / IMD (about 15-25 s each) | `expected_step2.txt`, Step 2 CSVs |
| `python noise.py` | Step 3 noise (all 18 cases) | `expected_noise.txt`, Step 3 CSVs |
| `python mc.py` | Step 4 20,000-run reference statistics | Step 4 table above |
| `python noise2.py` | Step 5 noise estimate from datasheet specs | `expected_noise_real.txt`, Step 5 noise CSVs |
| `python ascheck.py ../1_AC_Response/Step1_MFB_AC.asc` | wiring check of any `.asc` (rebuilds the circuit from its wires) | "warnings: none" and fc = 10 kHz |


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
| Layout revision | `equiv.py`: every part, value, connection and directive vs. the files that produced the results | 32/32 identical |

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
