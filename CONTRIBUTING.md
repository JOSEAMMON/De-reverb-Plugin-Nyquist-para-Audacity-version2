# Contributing

Issues and pull requests are welcome.

- **Real-world feedback is the most useful contribution.** Tell us the room, microphone distance, settings and what you hear (artifacts, pumping, voice getting thin...).
- **Do not attach private recordings.** Voices are personal data. Use a short, non-sensitive clip you are allowed to share.
- Edit `src/template.ny` (code) or the labels in `build.py`, then run `python build.py`. CI fails if `plugins/` is out of date.
- Keep dialog texts **ASCII only** (no accents, no n-tilde) and at most 12 widgets.
- Before opening a PR: `bash tests/build_nyquist.sh` (once) and `python tests/battery.py`.

Ideas: automatic RT60 estimation, a noise-floor control to avoid slight "breathing" of constant noise, a de-reverb preset per room type, a sustained-sound protection mode.
