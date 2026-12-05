# Room De-Reverb for Audacity

**English** · [Español](#español)

A Nyquist plug-in for Audacity that reduces the **echo / reverb of a room** in voice recordings made with the microphone away from your mouth in a large, untreated room.

It splits the sound into frequency bands, estimates the *late reverberation* of each band from a model of how the room decays, and subtracts it with a smooth gain. Direct speech passes almost untouched; the decaying tails between words are pushed down. Everything runs inside Audacity, offline, on your own computer.

> **Status: beta.** It was developed and measured on synthetic speech in synthetic rooms. Real recordings vary: feedback with real clips is very welcome (see [Contributing](CONTRIBUTING.md)).

## Install

Download [`plugins/dereverb.ny`](plugins/dereverb.ny) (English) or [`plugins/dereverb-es.ny`](plugins/dereverb-es.ny) (Spanish). Install **only one** of them.

**Audacity 4**

1. *Tools → Nyquist plugin installer*, pick the `.ny` file with the file button (its label may differ in your language).
2. If you are updating, set *Allow overwriting* to *Allow*.
3. Open the *Plugin Manager* (Effect menu) and **enable** the plug-in.
4. It appears in the **Effect** menu as *Room De-Reverb...* (*Quitar reverb de sala...*).

**Audacity 3.x** — copy the file into your user plug-ins folder (directly inside it, **not** in a sub-folder), restart Audacity, then enable it in the Plugin Manager:

| System | Folder |
|---|---|
| Windows | `%AppData%\audacity\Plug-Ins` |
| macOS | `~/Library/Application Support/audacity/Plug-Ins` |

or use the *Nyquist plugin installer* from the Tools menu, as above.

> The Spanish file uses **no accents and no ñ on purpose**: Nyquist/Audacity garbles them in the dialog.

## Use

1. Select the voice (or the whole track).
2. Leave **Strength** at 60 % and set **Reverb time of the room**: about 0.4 s for a small room, 1 s for a large one, 2 s or more for a hall or church.
3. Choose **Output → Only the removed reverb** and press *Preview*. If you can hear words or syllables, you are removing too much: lower Strength or *Maximum reduction*. Then switch back to *Cleaned audio* and apply.

| Control | What it does |
|---|---|
| Strength | How much reverb is assumed and removed (0 = audio returned unchanged). |
| Reverb time of the room | Decay time (RT60) of the room. Low bands ring slightly longer than high bands automatically. |
| Quality | Number of frequency bands (4 / 6 / **8** / 12). More bands follow the room more finely. |
| Maximum reduction | Floor for the attenuation, in dB. |
| Response time | How fast the level is tracked, in ms. Lower reacts faster; higher is smoother. |
| Output | *Cleaned audio* or *Only the removed reverb* (to check what is taken out). |

Stereo tracks use one shared gain per band, so the stereo image does not move.

## How well does it work?

Measured with the test-suite in this repository (synthetic voice-like signal convolved with a synthetic room, *voice-to-tail contrast* = how much louder the voice gets relative to the tail between syllables):

| Room | This plug-in (60 %) | Simple envelope-follower approach (v1) |
|---|---|---|
| Large, RT 1.0 s | **+5.7 dB** (voice −1.2 dB) | +0.5 dB |
| Medium, RT 0.6 s, close mic | **+3.9 dB** | +0.5 dB |
| Very reverberant, RT 1.5 s | **+4.9 dB** | +0.1 dB |

At 100 % strength the large-room case reaches about **+8 dB**. An oracle that knows the clean voice would reach about +17 dB, so there is headroom; this is a statistical estimator, not a miracle. Details: [docs/ALGORITHM.md](docs/ALGORITHM.md).

## Limitations

- **Designed for speech.** Long sustained sounds look like reverb to the model: a 3-second held vowel is attenuated ~5 dB and constant background noise ~3.6 dB at 60 %. Lower the strength for music or steady tones.
- It **reduces tails, it does not recover a dry recording.** Recording closer to the microphone always beats any plug-in.
- Nyquist plug-ins process the whole selection at once: no real-time use during playback.
- Tested against the Nyquist engine of Audacity 3.4.2 (3.16). Confirmed to install and show its dialog in Audacity 4.

## Development

```bash
python build.py            # regenerate plugins/ from src/template.ny
python build.py --check    # verify they are up to date and headers are valid (CI does this)

bash tests/build_nyquist.sh   # once: builds a command-line Nyquist from Audacity's sources
pip install numpy scipy
python tests/battery.py       # runs ~40 checks inside a real Nyquist
```

Edit `src/template.ny` (code) or the labels in `build.py`, never the generated files in `plugins/`.

## License

MIT, see [LICENSE](LICENSE).

---

## Español

Plugin Nyquist para Audacity que reduce el **eco / reverb de la sala** en grabaciones de voz hechas con el micrófono lejos de la boca, en una habitación grande sin tratamiento acústico.

Divide el sonido en bandas de frecuencia, estima la *reverberación tardía* de cada banda con un modelo de cómo decae la sala y la resta con una ganancia suave. La voz directa pasa casi intacta y las colas entre palabras bajan. Todo funciona dentro de Audacity, sin conexión, en tu ordenador.

> **Estado: beta.** Se ha desarrollado y medido con voz y salas sintéticas. Con grabaciones reales puede variar: se agradecen mucho las pruebas con audios reales.

### Instalación

Descarga [`plugins/dereverb-es.ny`](plugins/dereverb-es.ny) (español) o [`plugins/dereverb.ny`](plugins/dereverb.ny) (inglés). Instala **solo uno**.

**Audacity 4:** *Herramientas → Nyquist plugin installer*, elige el archivo `.ny` (el botón puede llamarse *Examinar*…). Si estás actualizando, pon *Allow overwriting* en *Allow*. Después **actívalo** en el *Gestor de plugins* (menú Efecto). Aparece en **Efecto → Quitar reverb de sala...**.

**Audacity 3.x:** copia el archivo directamente en `%AppData%\audacity\Plug-Ins` (Windows) o `~/Library/Application Support/audacity/Plug-Ins` (macOS), **sin subcarpetas**, reinicia y actívalo en el Gestor de plugins.

> El archivo en español **no lleva acentos ni ñ a propósito**: Nyquist/Audacity los muestra mal.

### Uso

1. Selecciona la voz.
2. Deja **Intensidad** en 60 % y ajusta **Tiempo de reverb de la sala**: 0,4 s cuarto chico, 1 s sala grande, 2 s o más iglesia o auditorio.
3. En **Salida** elige *Solo la reverb eliminada* y pulsa *Previsualizar*. Si oyes palabras o sílabas, estás quitando demasiado: baja la intensidad o *Reducir hasta*. Luego vuelve a *Audio limpio* y aplica.

### Resultados y límites

En el banco de pruebas del repositorio (voz sintética en sala sintética) mejora el contraste entre la voz y la cola en **+4 a +6 dB** con intensidad 60 % (hasta ~+8 dB al 100 %), frente a +0,1 a +0,5 dB de un enfoque simple de seguidores de envolvente.

Está pensado para voz: sonidos largos y sostenidos (una vocal de 3 s, ruido de fondo constante) se atenúan unos 4-5 dB. **Reduce las colas, no recupera una grabación seca**: grabar más cerca del micrófono siempre gana a cualquier plugin.

Desarrollo y pruebas: ver arriba (`build.py`, `tests/`). Licencia MIT.
