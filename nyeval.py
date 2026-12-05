import numpy as np, subprocess, os, re, tempfile
from pathlib import Path
from scipy import signal
SR = 44100
HERE = Path(__file__).parent
NYRUN = os.environ.get('NYRUN', str(HERE / '.nyquist' / 'nyrun'))
NYQUIST_LIB = os.environ.get('NYQUIST_LIB', str(HERE / '.nyquist' / 'runtime') + '/')
WORK = tempfile.mkdtemp(prefix='dereverb_')

def gen_dry(seed=1, dur=9.0):
    """Señal tipo voz: sílabas con vibración de cuerdas (armónicos) y formantes."""
    rng = np.random.default_rng(seed); n = int(dur * SR); x = np.zeros(n); mask = np.zeros(n, bool)
    t = 0.25
    while t < dur - 0.8:
        L = rng.uniform(0.12, 0.30); f0 = rng.uniform(100, 190)
        i0, i1 = int(t * SR), int((t + L) * SR)
        tt = np.arange(i1 - i0) / SR
        ph = 2 * np.pi * np.cumsum(f0 * (1 + 0.03 * np.sin(2 * np.pi * 5 * tt)) / SR)
        src = sum(np.sin(k * ph) / k for k in range(1, 40))
        F = rng.choice([(700, 1200, 2600), (400, 2000, 2800), (300, 800, 2400), (550, 1700, 2500)])
        y = np.zeros_like(src)
        for fc in F:
            b, a = signal.butter(2, [fc * 0.85, fc * 1.15], 'band', fs=SR); y += signal.lfilter(b, a, src)
        env = np.minimum(1, tt / 0.012) * np.minimum(1, (L - tt) / 0.03)
        x[i0:i1] += y * env * rng.uniform(0.6, 1.0); mask[i0:i1] = True
        # consonante corta (ruido) al inicio de algunas sílabas
        if rng.random() < 0.5:
            c = rng.standard_normal(int(0.04 * SR)); b, a = signal.butter(2, 3500, 'high', fs=SR)
            c = signal.lfilter(b, a, c) * np.hanning(len(c)) * 0.5
            x[i0 - len(c):i0] += c; mask[i0 - len(c):i0] = True
        t += L + rng.uniform(0.08, 0.40)
    return (x / np.abs(x).max() * 0.5).astype(np.float32), mask

def make_ir(rt60=1.0, drr_db=-3.0, seed=7):
    """RIR sintética: directo + primeras reflexiones + cola exponencial (más larga en graves)."""
    rng = np.random.default_rng(seed); n = int(rt60 * 1.3 * SR); h = np.zeros(n)
    h[0] = 1.0
    for d, g in [(0.011, .45), (0.017, .4), (0.026, .33), (0.034, .28)]: h[int(d * SR)] += g
    tail = np.zeros(n)
    bands = [(20, 250, 1.35), (250, 1000, 1.0), (1000, 4000, 0.8), (4000, 16000, 0.6)]
    for lo, hi, k in bands:
        noise = rng.standard_normal(n); b, a = signal.butter(2, [lo, min(hi, SR * 0.49)], 'band', fs=SR)
        t = np.arange(n) / SR
        tail += signal.lfilter(b, a, noise) * 10 ** (-3 * t / (rt60 * k))
    tail[: int(0.040 * SR)] *= np.linspace(0, 1, int(0.040 * SR))
    te = np.sum(tail ** 2); de = np.sum(h[:int(0.005 * SR)] ** 2)
    tail *= np.sqrt(de * 10 ** (-drr_db / 10) / te)
    return (h + tail)

def reverberate(dry, rt60=1.0, drr_db=-3.0):
    h = make_ir(rt60, drr_db); wet = signal.fftconvolve(dry, h)[:len(dry)]
    return (wet / np.abs(wet).max() * 0.5).astype(np.float32)

def run_plugin(plugin_path, controls, x, workdir=None, tag='r'):
    workdir = workdir or WORK
    """x: (n,) mono o (2,n). controls: dict nombre->valor (cadenas se entrecomillan)."""
    x = np.atleast_2d(x).astype('<f4'); nch, n = x.shape
    inp, outp, lsp = f'{workdir}/{tag}_in.f32', f'{workdir}/{tag}_out.f32', f'{workdir}/{tag}.lsp'
    x.tofile(inp)
    pre = ''.join(f'(setf {k} {v})\n' for k, v in controls.items())
    open(lsp, 'w').write(pre + open(plugin_path).read())
    if os.path.exists(outp): os.remove(outp)
    r = subprocess.run([NYRUN, inp, str(nch), str(SR), lsp, outp], capture_output=True, text=True, env=dict(os.environ, NYQUIST_LIB=NYQUIST_LIB))
    log = '\n'.join(l for l in (r.stdout + r.stderr).splitlines() if 'error' in l.lower() or '[nyx]' in l)
    if not os.path.exists(outp): return None, log
    y = np.fromfile(outp, '<f4'); m = len(y) // nch
    return y.reshape(nch, m).squeeze(), log

def env_db(x, win=0.01):
    k = int(win * SR); e = np.sqrt(np.convolve(x ** 2, np.ones(k) / k, 'same') + 1e-12); return 20 * np.log10(e)

def metrics(inp, out, dry, mask):
    n = min(len(inp), len(out), len(dry)); inp, out, dry, mask = inp[:n], out[:n], dry[:n], mask[:n]
    # cola = pausas, a partir de 60 ms tras acabar la sílaba hasta 350 ms
    tail = np.zeros(n, bool)
    edges = np.flatnonzero(np.diff(mask.astype(int)) == -1)
    for e in edges: tail[e + int(0.06 * SR): e + int(0.35 * SR)] = True
    tail &= ~mask
    act = mask
    rms = lambda s, m: np.sqrt(np.mean(s[m] ** 2) + 1e-20)
    tail_red = 20 * np.log10(rms(out, tail) / rms(inp, tail))
    act_chg = 20 * np.log10(rms(out, act) / rms(inp, act))
    ed, ei, eo = env_db(dry), env_db(inp), env_db(out)
    sel = ed > -80
    c = lambda a, b: np.corrcoef(a[sel], b[sel])[0, 1]
    # contraste voz/cola (dB): cuánto más fuerte suena la voz que la cola
    contrast_in = 20 * np.log10(rms(inp, act) / rms(inp, tail)); contrast_out = 20 * np.log10(rms(out, act) / rms(out, tail))
    return dict(cola_dB=round(tail_red, 1), voz_dB=round(act_chg, 1), contraste_dB=round(contrast_out - contrast_in, 1),
                corr_in=round(c(ei, ed), 3), corr_out=round(c(eo, ed), 3))
