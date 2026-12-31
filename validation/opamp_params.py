"""Datasheet-based single-pole and noise parameters of the real op-amps (used for estimates only).
GB: gain-bandwidth (Hz), AV: DC gain, RO: output resistance (ohm), en: input voltage noise (V/rtHz),
fce: voltage-noise 1/f corner (Hz), inn: input current noise (A/rtHz), fci: current-noise 1/f corner (Hz)."""
OPS = {'LT1128': dict(GB=20e6, AV=2e7, RO=80, en=0.85e-9, fce=3.9, inn=1.0e-12, fci=213),
       'LT1792': dict(GB=5.6e6, AV=4.8e6, RO=50, en=4.2e-9, fce=29.3, inn=10e-15, fci=0)}
