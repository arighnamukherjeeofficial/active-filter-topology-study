# Step 1: AC response and op-amp GBW sweep

## Files
- `Step1_SallenKey_AC.asc`: Sallen-Key, 2 op-amps
- `Step1_MFB_AC.asc`: multiple feedback (MFB), 2 op-amps
- `Step1_TowThomas_AC.asc`: Tow-Thomas (state-variable), 6 op-amps
- `*_results.csv`: LTspice results for each file

All three are 4th-order Butterworth low-pass filters with fc = 10 kHz and unity gain.
They all use the same op-amp model: single pole, AOL = 1M (120 dB), ROUT = 50 ohm, GBW stepped from 100 kHz to 100 MHz.

## How to run
1. In LTspice, choose File > Open and open a schematic (`Step1_*_AC.asc`).
   The op-amp model is defined on the schematic itself, so no extra library files are needed.
2. Click Run. The plot window opens. Click the `out` label to see the six curves, one per GBW value.
3. Press Ctrl+L (View > SPICE Error Log) to see the measurement results for every GBW step.


## Expected results (independent exact calculation)
fc = cutoff frequency at -3 dB, peak = maximum gain, sbmin = minimum gain above 20 kHz

| Topology | GBW | fc (kHz) | peak (dB) | @100k (dB) | @1M (dB) |
|---|---|---|---|---|---|
| Sallen-Key | 100k | 9.654 | 0.842 | -87.2 | -92.4 |
| Sallen-Key | 300k | 9.951 | 0.250 | -82.2 | -93.1 |
| Sallen-Key | 1M | 9.997 | 0.057 | -80.5 | -98.3 |
| Sallen-Key | 3M | 10.001 | 0.014 | -80.2 | -112.1 |
| Sallen-Key | 10M | 10.002 | 0.004 | -80.0 | -131.9 |
| Sallen-Key | 100M | 10.002 | 0.001 | -80.0 | -158.2 |
| MFB | 100k | 8.909 | 0.431 | -87.9 | < -150 |
| MFB | 300k | 9.660 | 0.166 | -82.1 | < -150 |
| MFB | 1M | 9.906 | 0.041 | -80.5 | < -150 |
| MFB | 3M | 9.971 | 0.011 | -80.1 | < -150 |
| MFB | 10M | 9.993 | 0.003 | -80.0 | < -150 |
| MFB | 100M | 10.001 | 0.000 | -80.0 | < -150 |
| Tow-Thomas | 100k | 10.430 | 5.715 | -93.5 | < -150 |
| Tow-Thomas | 300k | 10.585 | 1.345 | -83.0 | < -150 |
| Tow-Thomas | 1M | 10.241 | 0.271 | -80.5 | < -150 |
| Tow-Thomas | 3M | 10.085 | 0.063 | -80.1 | < -150 |
| Tow-Thomas | 10M | 10.024 | 0.012 | -80.0 | < -150 |
| Tow-Thomas | 100M | 10.000 | 0.000 | -80.0 | < -150 |

Sallen-Key stopband floor: about -92 dB at 10 MHz, for every GBW. The other two keep falling.

LTspice should match fc and peak to within about 0.1%. Values below roughly -150 dB are at the
numerical noise floor, so don't compare them.

## What the results show 
1. **Tow-Thomas is most sensitive to GBW.** With slow op-amps, Q rises and the peak
   reaches +5.7 dB at 100 kHz GBW. The cause is the extra phase lag around its integrator loop.
2. **MFB loses bandwidth.** Its fc drops by 11% at 100 kHz GBW, but its peaking stays moderate.
3. **Sallen-Key's stopband stops improving at about -92 dB.** At high frequency the signal leaks
   through the feedback capacitor into the op-amp's output resistance. MFB and Tow-Thomas don't have this floor.
4. **Sallen-Key holds its fc best** (-3.5% at 100 kHz GBW).
