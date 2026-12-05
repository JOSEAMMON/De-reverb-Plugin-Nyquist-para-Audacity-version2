# Changelog

## 2.0.0
- New multiband late-reverb estimator (statistical room-decay model) replacing the fast/slow envelope-follower ratio.
- Voice-to-tail contrast on the synthetic benchmark: +0.5 dB -> +5.7 dB (60 %), up to +8 dB (100 %).
- Strength = 0 returns the audio unchanged; stereo uses one linked gain per band.
- Cleaner dialog: units, static help text, quality selector, *Only the removed reverb* monitoring output.
- Removed `;preview linear` (the effect is not linear) and the obsolete `;action`; `real` -> `float`.
- Spanish version is ASCII-only (accents / n-tilde are garbled by Nyquist in Audacity 4).
- Test-suite running inside a real Nyquist interpreter.

## 1.0.0
- Initial version: dual envelope-follower tail suppressor.
