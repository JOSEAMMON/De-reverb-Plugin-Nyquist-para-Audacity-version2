#!/usr/bin/env bash
# Compila un interprete Nyquist de linea de comandos (nyrun) a partir del codigo fuente de Audacity 3.4.2.
# Solo es necesario para ejecutar las pruebas. Requiere: git, curl, gcc, g++ y conexion a internet.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="$HERE/.nyquist"; mkdir -p "$OUT/obj" "$OUT/inc"; cd "$OUT"
TAG="${AUDACITY_TAG:-Audacity-3.4.2}"

if [ ! -d audacity ]; then
  git clone -q --depth 1 --filter=blob:none --sparse --branch "$TAG" https://github.com/audacity/audacity.git audacity
  (cd audacity && git sparse-checkout set lib-src/libnyquist nyquist)
fi
[ -f inc/sndfile.h ]    || curl -fsSL -o inc/sndfile.h    https://raw.githubusercontent.com/libsndfile/libsndfile/master/include/sndfile.h
[ -f inc/portaudio.h ]  || curl -fsSL -o inc/portaudio.h  https://raw.githubusercontent.com/PortAudio/portaudio/master/include/portaudio.h

LIB="$OUT/audacity/lib-src/libnyquist"; cd "$LIB"
{ grep -v '^\s*#' CMakeLists.txt | grep -oE 'nyquist/[A-Za-z0-9_/.+-]+\.(c|cpp|cc)' | sort -u; echo nyx.c; } > "$OUT/srcs.txt"

cat > "$OUT/compile_one.sh" <<'EOS'
#!/usr/bin/env bash
f="$1"; OUT="$2"
o="$OUT/obj/$(echo "$f" | tr '/' '_').o"
INC="-Inyquist/cmt -Inyquist/cmupv/src -Inyquist/ffts/src -Inyquist/nyqsrc -Inyquist/nyqstk -Inyquist/nyqstk/include -Inyquist/tran -Inyquist/xlisp -Inyquist/sys/unix -I. -I$OUT/inc"
DEF="-DCMTSTUFF -DEXT -DUSE_NYQUIST=1 -DUNIX -DHAVE_LIBSNDFILE"
case "$f" in
  *.cpp|*.cc) g++ -O1 -w -fpermissive $DEF $INC -c "$f" -o "$o" ;;
  *)          gcc -O1 -w -std=gnu99 -fcommon $DEF $INC -c "$f" -o "$o" ;;
esac
EOS
chmod +x "$OUT/compile_one.sh"
xargs -P "$(nproc 2>/dev/null || echo 4)" -I{} "$OUT/compile_one.sh" {} "$OUT" < "$OUT/srcs.txt"

gcc -O1 -w -DCMTSTUFF -DEXT -DUSE_NYQUIST=1 -DUNIX -I. -I"$OUT/inc" -c "$HERE/nyrun.c" -o "$OUT/nyrun.o"
g++ "$OUT"/obj/*.o "$OUT/nyrun.o" -o "$OUT/nyrun" -lm -lpthread -Wl,--unresolved-symbols=ignore-all

# runtime Lisp de Nyquist (init.lsp referencia una funcion que Audacity define por su cuenta)
rm -rf "$OUT/runtime"; cp -r "$OUT/audacity/nyquist" "$OUT/runtime"
sed -i 's/^(setfn underscore _)/;(setfn underscore _)/' "$OUT/runtime/init.lsp"
echo "Listo: $OUT/nyrun"
