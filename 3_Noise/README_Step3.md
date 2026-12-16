# Step 3 (plan step 9): Noise and dynamic range

## Files
- `Step3_SallenKey_Noise.asc`
- `Step3_MFB_Noise.asc`
- `Step3_TowThomas_Noise.asc`

## What is tested
Each file runs 6 noise analyses (`.noise`, 1 Hz to 10 MHz):
- **Impedance level R = 1k, 10k, 100k.** Every capacitor is scaled by 10k/R, so the filter response is unchanged
  and only the noise changes.
- **Op-amp noise EN = 0 or 10 nV/rtHz.** EN = 0 is a noiseless op-amp, so only the resistors make noise.
  The difference between the two runs shows how much noise comes from the op-amps.

The op-amp model (FOPAMP_N) is the Step 2 op-amp (GBW 1 MHz, gain 100 dB, 50 ohm output) plus white input
voltage noise of 10 nV/rtHz. It has no 1/f noise and no current noise; the real op-amp models in step 11 add both.
All resistors produce thermal noise at 27 C, which LTspice adds automatically.

## Measurements in the log
| Name | Meaning |
|---|---|
| en_1k | Output noise density at 1 kHz (V/rtHz) |
| vn_audio | RMS output noise from 20 Hz to 20 kHz |
| vn_total | RMS output noise from 1 Hz to 10 MHz (everything) |
| DR_dB | Dynamic range: largest output (4.5 V peak = 3.18 V rms) divided by vn_total |

## How to run
1. Open the file and click Run. It takes a few seconds.
2. Press Ctrl+L to view the measurements and compare them with the matching `_results.csv`.
3. To see the noise spectrum: in the plot window, right-click, choose Add Traces and pick V(onoise).

Step order (R changes fastest). Check the `.step` lines at the top of the log to confirm:
- Steps 1, 2, 3: noiseless op-amp, R = 1k, 10k, 100k
- Steps 4, 5, 6: 10 nV/rtHz op-amp, R = 1k, 10k, 100k

## Expected results (independent calculation)
| Topology | R | Op-amp noise | en_1k (nV/rtHz) | vn_audio (uV) | vn_total (uV) | DR (dB) |
|---|---|---|---|---|---|---|
| Sallen-Key | 1k | 0 | 8.26 | 1.66 | 3.15 | 120.1 |
| Sallen-Key | 10k | 0 | 26.11 | 5.24 | 6.37 | 114.0 |
| Sallen-Key | 100k | 0 | 82.56 | 16.56 | 18.50 | 104.7 |
| Sallen-Key | 1k | 10n | 16.91 | 4.98 | 12.92 | 107.8 |
| Sallen-Key | 10k | 10n | 29.99 | 7.03 | 14.43 | 106.9 |
| Sallen-Key | 100k | 10n | 83.87 | 17.21 | 22.61 | 103.0 |
| MFB | 1k | 0 | 14.26 | 2.61 | 3.83 | 118.4 |
| MFB | 10k | 0 | 45.11 | 8.24 | 9.40 | 110.6 |
| MFB | 100k | 0 | 142.64 | 26.06 | 28.65 | 100.9 |
| MFB | 1k | 10n | 32.19 | 7.07 | 13.97 | 107.2 |
| MFB | 10k | 10n | 53.54 | 10.54 | 16.72 | 105.6 |
| MFB | 100k | 10n | 145.53 | 26.87 | 31.83 | 100.0 |
| Tow-Thomas | 1k | 0 | 15.63 | 1.97 | 3.27 | 119.8 |
| Tow-Thomas | 10k | 0 | 49.43 | 6.22 | 6.86 | 113.3 |
| Tow-Thomas | 100k | 0 | 156.32 | 19.65 | 20.18 | 104.0 |
| Tow-Thomas | 1k | 10n | 61.02 | 7.95 | 14.35 | 106.9 |
| Tow-Thomas | 10k | 10n | 76.96 | 9.87 | 15.85 | 106.1 |
| Tow-Thomas | 100k | 10n | 167.08 | 21.09 | 24.74 | 102.2 |

LTspice should agree to within about 1-2 %. The integrals depend slightly on the frequency grid.

## What the results show
1. **Resistor noise grows with impedance (proportional to sqrt R).** Going from 1k to 100k makes resistor
   noise 10x (20 dB) larger in every topology.
2. **Op-amp noise dominates at low impedance.** At R = 1k, adding a 10 nV/rtHz op-amp roughly triples the audio-band noise.
   At R = 100k it hardly matters, because resistor noise dominates.
3. **Sallen-Key is the quietest.** It has the lowest audio-band noise at every impedance level.
   MFB is the noisiest with a noiseless op-amp. With real op-amp noise at low impedance, Tow-Thomas is about as noisy,
   because it has 6 op-amps rather than 2.
4. **Op-amp noise leaks past the filter.** With EN = 10n and R = 1k-10k, vn_total is 1.6-2.6x vn_audio. In all three
   topologies, op-amp noise reaches the output with a gain of about 1 at high frequency, well above the 10 kHz cutoff,
   up to the op-amp's 1 MHz bandwidth. The filter does not remove its own op-amps' noise. A practical fix is a
   passive RC low-pass after the filter.
5. **Choosing the impedance level is a trade-off.** Low R means less resistor noise, but more op-amp loading and
   distortion, and bigger capacitors. 1k-10k is the usual sweet spot.
