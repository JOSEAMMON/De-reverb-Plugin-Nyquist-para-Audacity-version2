#!/usr/bin/env python3
"""Bateria de pruebas del plugin, ejecutada en un interprete Nyquist real.

    bash tests/build_nyquist.sh      # una sola vez
    python tests/battery.py

Sale con codigo != 0 si alguna prueba falla.
"""
import sys
from pathlib import Path

import numpy as np
from scipy import signal

sys.path.insert(0, str(Path(__file__).parent))
import nyeval  # noqa: E402
from nyeval import SR, gen_dry, make_ir, metrics, reverberate, run_plugin  # noqa: E402

ROOT = Path(__file__).parent.parent
EN, ES = ROOT / "plugins" / "dereverb.ny", ROOT / "plugins" / "dereverb-es.ny"
DEFAULTS = dict(strength=60, rt60=1.0, quality=2, maxred=18, response=5, **{"output-mode": 0})
fails = []


def check(cond, msg):
    print(("  OK     " if cond else "  FALLA  ") + msg)
    if not cond:
        fails.append(msg)


def run(x, plugin=EN, rate=44100, tag="b", **kw):
    c = dict(DEFAULTS); c.update(kw)
    nyeval.SR = rate
    y, log = run_plugin(str(plugin), c, x, tag=tag)
    nyeval.SR = 44100
    return y, log


dry, mask = gen_dry()
wet = reverberate(dry, 1.0, -3.0)

print("== 1. Calidad de la reduccion (voz sintetica en sala reverberante)")
for name, rt, drr, min_contrast in [("sala grande   RT 1.0 s", 1.0, -3, 4.0), ("sala media    RT 0.6 s", 0.6, 0, 2.5), ("muy reverb    RT 1.5 s", 1.5, -6, 3.5)]:
    w = reverberate(dry, rt, drr)
    y, _ = run(w, rt60=rt)
    m = {k: float(v) for k, v in metrics(w, y, dry, mask).items()}
    print(f"   {name}: contraste voz/cola {m['contraste_dB']:+.1f} dB, cola {m['cola_dB']:+.1f} dB, voz {m['voz_dB']:+.1f} dB")
    check(m["contraste_dB"] >= min_contrast and m["voz_dB"] >= -2.5, f"{name}: contraste >= {min_contrast} dB y voz no baja mas de 2,5 dB")

print("== 2. Intensidad 0 deja el audio identico")
y, _ = run(wet, strength=0)
check(len(y) == len(wet) and np.abs(y - wet).max() < 2e-6, "longitud igual y error < 2e-6")

print("== 3. 'Solo la reverb eliminada' + 'audio limpio' = original")
yc, _ = run(wet); yr, _ = run(wet, **{"output-mode": 1})
check(np.abs(yc + yr - wet).max() < 2e-6, "suma exacta")

print("== 4. Estereo")
R = signal.fftconvolve(dry, make_ir(1.0, -3, seed=99))[: len(dry)].astype(np.float32) * 0.5
st = np.stack([wet, R]); y, _ = run(st, tag="st")
check(y is not None and y.shape == st.shape, "forma (2, n) conservada")

print("== 5. Frecuencias de muestreo")
for sr in (8000, 16000, 22050, 48000, 96000):
    x = signal.resample_poly(wet, sr, 44100).astype(np.float32); y, _ = run(x, rate=sr, tag="sr")
    check(y is not None and len(y) == len(x) and np.isfinite(y).all(), f"{sr} Hz")

print("== 6. Casos limite")
seg = wet[int(0.30 * SR): int(0.35 * SR)]
cases = {"silencio": np.zeros(44100, np.float32), "ruido -100 dB": (np.random.randn(44100) * 1e-5).astype(np.float32),
         "cuadrada a fondo de escala": np.sign(np.sin(2 * np.pi * 200 * np.arange(44100) / 44100)).astype(np.float32),
         "continua 0.5": np.full(44100, 0.5, np.float32), "50 ms con voz": seg, "100 muestras": wet[1000:1100]}
for k, x in cases.items():
    y, _ = run(x, tag="lim")
    check(y is not None and len(y) == len(x) and np.isfinite(y).all() and np.abs(y).max() <= np.abs(x).max() * 1.01 + 1e-9, k)

print("== 7. Ajustes extremos y calidades")
for kw in [dict(strength=100), dict(rt60=0.2), dict(rt60=3.0), dict(maxred=3), dict(maxred=30), dict(response=2), dict(response=20),
           dict(quality=0), dict(quality=1), dict(quality=3), dict(strength=100, rt60=3.0, maxred=30, response=2, quality=3)]:
    y, _ = run(wet, **kw)
    check(y is not None and len(y) == len(wet) and np.isfinite(y).all() and np.abs(y).max() <= np.abs(wet).max() * 1.01, str(kw))

print("== 8. La version en espanol da el mismo resultado")
a, _ = run(wet); b, _ = run(wet, plugin=ES)
check(b is not None and np.array_equal(a, b), "dereverb-es.ny == dereverb.ny")

print("\n%s" % ("TODO OK" if not fails else "FALLARON %d PRUEBAS" % len(fails)))
sys.exit(1 if fails else 0)
