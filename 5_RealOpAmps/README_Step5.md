# Step 5 (plan step 11): Real op-amp models

## Why these two op-amps
| | LT1128 (bipolar input) | LT1792 (JFET input) |
|---|---|---|
| Voltage noise at 1 kHz | 0.85 nV/rtHz | 4.2 nV/rtHz |
| Current noise at 1 kHz | 1.0 pA/rtHz | 10 fA/rtHz (100x lower) |
| GBW / slew rate | 20 MHz / 6 V/us | 5.6 MHz / 3.4 V/us |
| Stable at gain +1 | yes | yes |

(LT1028 was the first choice, but it is only stable at gains of 2 or more, so it would oscillate in the Sallen-Key followers.
The LT1128 is its unity-gain-stable version with the same noise. LT6230 was dropped because its library model uses a different 6-pin layout.)

The two parts represent the classic choice between low voltage noise (bipolar) and low current noise (JFET).
The models come from LTspice's own library (LTC.lib) and run from +/-15 V supplies.
Nothing needs to be downloaded or installed.

## IMPORTANT: Tow-Thomas + LT1128 uses the fixed files
Without a fix, the LT1128 oscillates in the Tow-Thomas inverter stages (1.05 V p-p; see `Stability_Checks`).
`Step5_TowThomas_LT1128fix_*` add 10 pF across each inverter's feedback resistor, which moves fc by +0.6 %. The invalid
unfixed logs are kept in `Superseded_Logs` for reference only.

The loop-gain tests (`Stability_Checks/*_LoopGain.asc`) measured the inverter phase margin:

| Feedback capacitor | LT1128 phase margin | LT1792 phase margin |
|---|---|---|
| none (1 fF) | -2.2 deg (unstable) | 32.7 deg |
| 10 pF | 34.7 deg | 58.0 deg |
| 22 pF | 47.4 deg (recommended) | 70.7 deg |

## Files (12)
`Step5_<Topology>_<OpAmp>_THD.asc` and `Step5_<Topology>_<OpAmp>_Noise.asc`
for Sallen-Key, MFB and Tow-Thomas, each with LT1128 and LT1792.

- **THD files:** 2 kHz is dropped. Steps 1-3 are 1 kHz at 0.5, 1, 2 V; steps 4-6 are 5 kHz at 0.5, 1, 2 V. Same measurements as Step 2.
- **Noise files:** steps 1-3 are R = 1k, 10k, 100k. Same measurements as Step 3, except that DR_dB uses 10 V peak as
  the largest output, which these op-amps can deliver on +/-15 V.

## How to run
Run all 12 files (each THD file may take a few minutes).

## Expected noise (approximate)
These numbers are an independent estimate from the datasheet noise specs
(white noise + 1/f noise) applied to an analytical noise model (`7_Validation_Scripts/noise2.py`). Expect LTspice to land within about 20-30 %.
A bigger difference would point to something worth investigating.

| Op-amp | Topology | R | en_1k (nV/rtHz) | vn_audio (uV) | vn_total (uV) |
|---|---|---|---|---|---|
| LT1128 | Sallen-Key | 1k / 10k / 100k | 8.9 / 40.9 / 325 | 1.78 / 7.2 / 51.8 | 3.4 / 8.4 / 56.8 |
| LT1128 | MFB | 1k / 10k / 100k | 15.2 / 65.3 / 492 | 2.80 / 11.1 / 78.2 | 4.1 / 12.5 / 85.5 |
| LT1128 | Tow-Thomas | 1k / 10k / 100k | 16.7 / 58.7 / 350 | 2.05 / 7.1 / 41.8 | 3.5 / 7.8 / 43.5 |
| LT1792 | Sallen-Key | 1k / 10k / 100k | 10.4 / 26.9 / 82.8 | 2.59 / 5.6 / 16.7 | 10.5 / 12.1 / 21.3 |
| LT1792 | MFB | 1k / 10k / 100k | 18.8 / 46.7 / 143 | 3.85 / 8.8 / 26.5 | 10.9 / 14.1 / 31.0 |
| LT1792 | Tow-Thomas | 1k / 10k / 100k | 29.6 / 55.4 / 158 | 3.71 / 6.9 / 19.5 | 10.8 / 12.5 / 22.4 |

What to look for:
1. **The crossover.** At 1k the bipolar LT1128 is quieter. At 100k the JFET LT1792 is 3x quieter, because LT1128's
   1 pA/rtHz current noise flowing through 100k produces 100 nV/rtHz.
2. **The best impedance depends on the op-amp.** With the LT1128 stay at 1k-10k; with the LT1792, 10k-100k costs much less.
3. **The topology ranking can change.** With the LT1128 at 100k, Tow-Thomas becomes quieter than Sallen-Key.
   In Sallen-Key, current noise flows through both series resistors into the + input.

## Expected THD
The slew-rate distortion that dominated Step 2 falls to about -140 dB (LT1792) and -160 dB (LT1128)
at 5 kHz, 2 V. These op-amps are 4-20x faster than the Step 2 op-amp. Whatever THD LTspice reports here therefore comes from
other parts of the real models (output stage, input capacitance, bias currents). That result is not predicted by the simple model,
and is part of what this step measures. Sanity checks:
- H1 (the fundamental) should match Step 2's values (about 1.0 x amplitude), because the filters are the same.
- THD should be far below Step 2's (-80 to -85 dB at 5 kHz, 2 V). A value above about -100 dB would be suspicious.
- Values near -150 dB or lower are at LTspice's numerical floor. Report them as "below -140 dB".
