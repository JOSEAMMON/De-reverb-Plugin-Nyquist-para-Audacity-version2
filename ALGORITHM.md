# How it works

Late reverberation is, statistically, the energy of the *recent past* of the signal, delayed by a few tens of milliseconds and decaying exponentially at the room's RT60. The plug-in estimates that energy per frequency band and removes it with a Wiener-style gain.

All filters are native Nyquist primitives (`lowpass4`, `lp`), so it runs well over 100x real time, and no output is ever longer or shorter than the selection.

## Signal flow (per channel / per band)

1. **Band split.** With crossover frequencies `f_1..f_(n-1)` log-spaced from 120 Hz to ~9 kHz (capped at 0.42 x sample rate):

   `band_k = LP4(f_k) - LP4(f_(k-1))`, first band `LP4(f_1)`, last band `x - LP4(f_(n-1))`

   The bands telescope, so **they add back to the input exactly**. With Strength = 0 the audio is returned unchanged (error ~6e-8).

2. **Short-term power** `P(t) = lp1(b^2, tau_p)` with `tau_p = max(response, 2.5 / f_c)`. For stereo, the power is the average of both channels, so one gain is shared (stereo image stays put).

3. **Late reverb estimate**
   `L(t) = lp1( lp1^4(b^2, 15 ms each) , tau_d )`

   - Four cascaded one-pole filters (15 ms each) give a delay of roughly 60 ms: energy that just arrived is *direct* sound, not reverb.
   - `tau_d = RT60_k / 13.8155` is the **energy** time constant (60 dB = e^-13.8). `RT60_k = RT60 x clamp((1000 / f_c)^0.15, 0.6, 1.6)`: lows ring longer than highs.

4. **Gain.** `G^2 = max(g_min^2, 1 - alpha * L / (P + 1e-9))`, with `alpha = 0.95 x Strength/100` and `g_min = -Maximum reduction (dB)`.
   Where direct sound dominates (`P >> L`) `G ~ 1`; in tails (`P ~ L`) the gain drops to the floor.

5. **Smoothing.** The *reduction* `1 - G` is smoothed with a one-pole filter (`tau_g = max(2 ms, 1.5 / f_c)`), so the gain starts at exactly 1.0 and there is no fade-in at the start of the selection.

6. **Output.** Bands are multiplied by their gains and summed. *Only the removed reverb* outputs `input - cleaned`.

## Why not the simpler approach?

An earlier version compared a fast and a slow peak envelope. During any sustained sound both envelopes agree and the ratio is ~1, so it attenuated voice and tail almost equally (+0.5 dB contrast at best, +1.5 dB with extreme settings).

## Known limit of the model

In steady state `L -> P`, so a sustained sound is treated as `1 - alpha` reverb and attenuated (~ -3.7 dB for a long note at 60 %). That is the price of not knowing whether a constant sound is direct or reverberant. It is why the plug-in is aimed at speech, where syllables are shorter than the room decay.

## Benchmark methodology (`tests/nyeval.py`)

- **Dry signal**: syllables of 120-300 ms: harmonic source with vibrato, three formant band-pass filters, attack/decay envelope, plus short high-pass noise bursts as consonants.
- **Room**: synthetic impulse response: direct path, four early reflections, and an exponentially decaying noise tail with a different RT60 in four bands. The direct-to-reverb ratio is set explicitly.
- **Metrics**: *tail* = 60-350 ms after each syllable (consonants excluded); *voice* = syllables and consonants. *Contrast* = change of (voice RMS / tail RMS) in dB.
- **Oracle** (upper bound): the same measurement with a gain computed from the known clean voice (~ +17 dB).

Synthetic data cannot replace real recordings; treat the numbers as a regression guard and a comparison between algorithms.
