# Validation scripts

Everything here runs with Python 3, numpy and scipy (matplotlib for previews). Run the commands from this folder.

## 1. Schematic generator
| File | Purpose |
|---|---|
| `sch.py` | Drawing primitives for LTspice `.asc` files (parts, wires, labelled boxes) |
| `filters.py` | The three topologies, drawn from design-equation parameters |
| `tests.py` | Builds all 15 test schematics: `python tests.py` writes them to `../ltspice` |

Regenerating gives files identical to those in `../ltspice`.

## 2. Wiring check
| File | Purpose |
|---|---|
| `netlist.py` | Reads an `.asc` back into a netlist from wires and pin positions only; evaluates the `.param` expressions |
| `ref.py` | Reference circuits written directly from the design equations |
| `mna.py` | Modified nodal analysis AC solver |
| `check_wiring.py` | `python check_wiring.py ../ltspice`: compares every filter in every schematic with its reference |
| `render2.py` | `python render2.py ../ltspice/T1_AC_GBW.asc`: draws a preview PNG of a schematic |

## 3. Independent predictions
| File | Produces | Method |
|---|---|---|
| `expect_main.py` | `expected_main.json` | AC (tests 1, 5a, 6a), noise (3, 5c, 6c), prior loop-gain runs (5d), oscillation bounds (5e) |
| `thd_expect.py`, `thd_all.py`, `tran3.py` | `expected_T2.json` | Trapezoidal transient solver with the FOPAMP_NL model, Fourier integrals as in LTspice (tests 2a-2c) |
| `mc_expect.py` | `expected_mc.json` | 100,000-run Monte Carlo from exact biquad formulas, ranges for a 1000-run sample (test 4) |
| `mc6_expect.py` | `expected_mc6.json` | Batched MNA Monte Carlo with the op-amp pole in every run (test 6b) |
| `expected_char.json` | | + input capacitance needed to explain the Sallen-Key cut-off shift (test 5f) |
| `opamp_params.py` | | Datasheet single-pole and noise parameters of the LT1128 and LT1792 (estimates only) |
| `prior_runs/` | | Loop-gain results of the earlier, separate LTspice runs of the same circuit |
| `merge.py` | `../tools/expected.json` | Collects all predictions and sets the tolerances |
| `sim_mc_test.py` | | Feeds the checker simulated Monte Carlo logs to confirm correct results are not flagged |

Full rebuild: `python expect_main.py`, `python thd_all.py` (a few minutes), `python mc_expect.py`,
`python mc6_expect.py`, then `python merge.py`.
