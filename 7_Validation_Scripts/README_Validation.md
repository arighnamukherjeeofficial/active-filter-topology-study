# Validation scripts (independent of LTspice)

These Python scripts produced the reference values that the LTspice results were checked against.
They use the same circuits and op-amp models but solve the equations independently. Requires Python with numpy and scipy.

| Script | What it does | Checks step |
|---|---|---|
| `mna.py`, `circuits.py` | Exact AC solver and the three filter circuits | all |
| `verify.py` | Cutoff, peaking and stopband vs. op-amp GBW (output: `expected_ac.txt`) | 1 |
| `tran.py`, `run_thd.py` | Transient simulator with the slew-limited op-amp; THD and IMD (output: `expected_step2.txt`) | 2 |
| `noise.py` | Exact noise analysis (output: `expected_noise.txt`) | 3 |
| `mc.py`, `mcstats.py` | 20,000-run Monte Carlo reference and statistics of the LTspice logs | 4 |
| `noise2.py` | Noise estimate from datasheet specs of LT1128 / LT1792 (output: `expected_noise_real.txt`) | 5 |
| `ascheck.py`, `render.py` | Rebuild a circuit from an `.asc` file's wires (checks wiring), draw it | all |
| `ascgen*.py` | Generators that wrote the `.asc` files (`ascgen.py` holds the boxed layout) | all |
| `equiv.py` | Proves two `.asc` files are the same circuit and simulation, ignoring layout: `python equiv.py old.asc new.asc` | all |
| `render2.py` | Draws a preview PNG of an `.asc` file (wires, parts, labels, boxes) | all |
| `check_batch_run.py` | Called by `run_all.bat`: turns the new logs into CSVs and compares them with the archived results (PASS/FAIL per schematic) | all |

Agreement with the LTspice runs: Steps 1-3 within about 0.1 %; Step 4 within the statistical range for 200 runs;
Step 5 noise within 8-15 % (en_1k, vn_audio). Step 5 THD (LT1792) was within 2 dB of the slew-rate estimate.

To run, `cd` into this folder, e.g. `python verify.py`. The `ascgen*.py` generators write into an `asc/`
subfolder (create it first). They exist to document how each file was built; they do not need to be run.
