#!/usr/bin/env python3
"""Genera plugins/dereverb.ny (EN) y plugins/dereverb-es.ny (ES) a partir de src/template.ny.

  python build.py          genera los plugins
  python build.py --check  comprueba que los plugins versionados estan al dia y que las cabeceras son validas

Los textos de la interfaz son ASCII puro: Nyquist/Audacity no muestra bien acentos ni la letra n con tilde.
"""
import shlex
import sys
from pathlib import Path

ROOT = Path(__file__).parent
TEMPLATE = ROOT / "src" / "template.ny"

LOCALES = {
    "dereverb.ny": dict(NAME="Room De-Reverb...", CTRL="""
;control text "Reduces the echo / reverb of a room in voice recordings."
;control strength "Strength" float "%" 60 0 100
;control rt60 "Reverb time of the room" float "s" 1.0 0.2 3.0
;control text "Small room 0.4 s  |  Large room 1 s  |  Hall or church 2 s or more"
;control quality "Quality" choice "4 bands - fast,6 bands,8 bands - recommended,12 bands - best" 2
;control maxred "Maximum reduction" float "dB" 18 3 30
;control response "Response time" float "ms" 5 2 20
;control output-mode "Output" choice "Cleaned audio,Only the removed reverb" 0
;control text "Tip: choose Only the removed reverb to hear what is being taken out."
"""),
    "dereverb-es.ny": dict(NAME="Quitar reverb de sala...", CTRL="""
;control text "Reduce el eco / reverb de la sala en grabaciones de voz."
;control strength "Intensidad" float "%" 60 0 100
;control rt60 "Tiempo de reverb de la sala" float "s" 1.0 0.2 3.0
;control text "Cuarto chico 0,4 s  |  Sala grande 1 s  |  Iglesia o auditorio desde 2 s"
;control quality "Calidad" choice "4 bandas - veloz,6 bandas,8 bandas - recomendado,12 bandas - la mejor" 2
;control maxred "Reducir hasta" float "dB" 18 3 30
;control response "Tiempo de respuesta" float "ms" 5 2 20
;control output-mode "Salida" choice "Audio limpio,Solo la reverb eliminada" 0
;control text "Consejo: elige Solo la reverb eliminada para escuchar lo que se quita."
"""),
}


def render(spec):
    return TEMPLATE.read_text(encoding="ascii").replace("@NAME@", spec["NAME"]).replace("@CTRL@", spec["CTRL"].strip("\n"))


def validate(text, name):
    errs = []
    if not text.isascii():
        errs.append("contiene caracteres no ASCII")
    lines = text.splitlines()
    for req in (";nyquist plug-in", ";version 4", ";type process"):
        if req not in lines:
            errs.append("falta la cabecera " + req)
    n = 0
    for l in lines:
        if not l.startswith(";control "):
            continue
        n += 1
        t = shlex.split(l[9:])
        if t[0] == "text":
            ok = len(t) == 2
        elif len(t) >= 3 and t[2] in ("float", "int"):
            ok = len(t) == 7
        elif len(t) >= 3 and t[2] == "choice":
            ok = len(t) == 5 and t[4].isdigit() and int(t[4]) < len(t[3].split(","))
        else:
            ok = False
        if not ok:
            errs.append("widget mal formado: " + l)
    if n > 12:
        errs.append("mas de 12 widgets (no caben en pantallas pequenas)")
    if ";maxlen" in text or ";preview linear" in text:
        errs.append("cabecera peligrosa (maxlen / preview linear)")
    return ["%s: %s" % (name, e) for e in errs]


def main():
    check = "--check" in sys.argv
    problems = []
    for fname, spec in LOCALES.items():
        out = ROOT / "plugins" / fname
        text = render(spec)
        problems += validate(text, fname)
        if check:
            if not out.exists() or out.read_text(encoding="ascii") != text:
                problems.append("%s: no esta al dia, ejecuta python build.py" % fname)
        else:
            out.write_text(text, encoding="ascii")
            print("generado", out.relative_to(ROOT))
    if problems:
        print("\n".join(problems))
        sys.exit(1)
    print("OK" if check else "listo")


if __name__ == "__main__":
    main()
