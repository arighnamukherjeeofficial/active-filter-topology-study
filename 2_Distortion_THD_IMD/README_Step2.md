# Step 2: Distortion (THD) and two-tone intermodulation (IMD)

## Files
| File | What it tests | Runs |
|---|---|---|
| `Step2_SallenKey_THD.asc`, `Step2_MFB_THD.asc`, `Step2_TowThomas_THD.asc` | THD with a single sine: 0.1, 0.5, 1 and 2 V peak, at 1, 2 and 5 kHz | 12 per file |
| `Step2_SallenKey_IMD.asc`, `Step2_MFB_IMD.asc`, `Step2_TowThomas_IMD.asc` | Two tones (FT and FT + 200 Hz), 0.5, 1 and 2 V total peak, with FT = 1 kHz and 5 kHz | 6 per file |

## The op-amp model (FOPAMP_NL)
The op-amp behaves like a general-purpose part in the LM358 class:
- GBW 1 MHz, open-loop gain 100 dB, output resistance 50 ohm
- Slew rate 0.3 V/us: the input-stage current saturates smoothly (tanh), like a real differential pair. This is the source of the distortion.
- Output limited to +/-4.5 V. The highest op-amp output in these tests is 2.1 V, so the limit is never reached.

## How to run
1. Open the file and click Run. Each file takes roughly 1 to 3 minutes.
2. Press Ctrl+L. The log gives THD_dB, H2_dB and H3_dB for every step (or IMD3_low_dBc and IMD3_high_dBc).
3. Compare the measurements with the matching `_results.csv`.

The log numbers each step. In the THD files the steps run in this order:
- Steps 1 to 4: 1 kHz at 0.1, 0.5, 1 and 2 V
- Steps 5 to 8: 2 kHz at the same amplitudes
- Steps 9 to 12: 5 kHz at the same amplitudes

If the log orders them differently, use the `.step` lines at the top of the log to see which step is which.

For report figures: in the plot window, plot V(out), then choose View > FFT. Pick one step, for example 5 kHz at 2 V.

## How THD is calculated
The schematic computes the Fourier components of V(out) directly. It multiplies V(out) by sine and cosine at
each harmonic and integrates over 2 ms to 12 ms, which is a whole number of periods. It skips the first 2 ms so start-up transients are excluded.

THD_dB = 20 log10( sqrt(H2^2 + H3^2 + H4^2 + H5^2) / H1 )

## Expected THD in dB (independent simulation)
| Topology | Freq | 0.1 V | 0.5 V | 1 V | 2 V |
|---|---|---|---|---|---|
| Sallen-Key | 1 kHz | (-180) | (-152) | (-140) | (-128) |
| Sallen-Key | 2 kHz | (-158) | (-130) | -118.1 | -106.0 |
| Sallen-Key | 5 kHz | (-136) | -108.0 | -95.9 | -83.6 |
| MFB | 1 kHz | (-175) | (-147) | (-135) | (-123) |
| MFB | 2 kHz | (-155) | (-127) | -114.6 | -102.5 |
| MFB | 5 kHz | (-134) | -105.6 | -93.5 | -81.3 |
| Tow-Thomas | 1 kHz | (-182) | (-154) | (-142) | (-130) |
| Tow-Thomas | 2 kHz | (-160) | (-132) | -119.6 | -107.5 |
| Tow-Thomas | 5 kHz | (-138) | -109.6 | -97.5 | -85.2 |

H2 is essentially zero (below -280 dB), so THD = H3. Values in brackets are below about -120 dB, where
LTspice's numerical accuracy runs out. LTspice will show a noisy floor there instead of these numbers,
so don't compare them. The other values should match to within about 1 dB.

## Expected IMD3 in dBc (independent simulation)
dBc means relative to one tone. The low product is at FT - 200 Hz and the high product at FT + 400 Hz.

| Topology | FT | 0.5 V | 1 V | 2 V |
|---|---|---|---|---|
| Sallen-Key | 1 kHz | (-156 / -154) | (-144 / -142) | (-132 / -130) |
| Sallen-Key | 5 kHz | -111.4 / -110.1 | -99.3 / -98.0 | -87.1 / -85.8 |
| MFB | 1 kHz | (-150 / -148) | (-137 / -136) | (-125 / -124) |
| MFB | 5 kHz | -107.4 / -106.4 | -95.3 / -94.3 | -83.1 / -82.1 |
| Tow-Thomas | 1 kHz | (-158 / -156) | (-146 / -144) | (-134 / -132) |
| Tow-Thomas | 5 kHz | -110.5 / -109.2 | -98.4 / -97.1 | -86.2 / -84.9 |

## What the results show
1. **The distortion is pure 3rd-order**, the signature of a symmetrical input stage that slews.
   THD rises 12 dB per doubling of amplitude (proportional to amplitude squared).
2. **It rises steeply with frequency**: about +22 dB from 1 to 2 kHz and again from 2 to 5 kHz.
   The op-amp has less loop gain at higher frequency, so its input stage works harder.
3. **MFB distorts most, Tow-Thomas least, Sallen-Key in between.** The spread is about 4 dB at 5 kHz.
   A likely reason: MFB's op-amps run at a noise gain of 3 rather than 1,
   so they need more error voltage at the input. Tow-Thomas uses more op-amps, but each one sees a gentler signal.
4. **IMD3 tracks THD.** At 5 kHz it sits 0.3 to 3.5 dB below THD at the same total peak. Theory for a 3rd-order
   nonlinearity predicts 2.5 dB lower (a factor of 3/4). The small gap comes from the 3rd harmonic
   and the IMD products sitting at different frequencies.

Step 11 repeats this with real op-amp models (LT1028, LT6230). Those add output-stage and crossover distortion,
which this model does not include, and may change the ranking.
