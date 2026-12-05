// Mini host de Nyquist: ejecuta un plugin sobre un archivo de audio crudo (float32, canales contiguos).
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include "nyx.h"

static float *inbuf; static int64_t N; static int NCH;
static float *outbuf; static int64_t outN; static int outCH;

static int in_cb(float *buffer, int channel, int64_t start, int64_t len, int64_t totlen, void *ud) {
  for (int64_t i = 0; i < len; i++) buffer[i] = (start + i < N) ? inbuf[(int64_t)channel * N + start + i] : 0;
  return 0;
}
static int out_cb(float *buffer, int channel, int64_t start, int64_t len, int64_t totlen, void *ud) {
  if (!outbuf) { outN = totlen; outbuf = calloc((size_t)totlen * outCH, sizeof(float)); }
  memcpy(outbuf + (int64_t)channel * outN + start, buffer, (size_t)len * sizeof(float));
  return 0;
}
static void print_cb(int c, void *ud) { putchar(c); }

int main(int argc, char **argv) {
  if (argc < 6) { fprintf(stderr, "uso: nyrun in.f32 canales rate codigo.lsp out.f32\n"); return 2; }
  FILE *f = fopen(argv[1], "rb"); fseek(f, 0, SEEK_END); long sz = ftell(f); fseek(f, 0, SEEK_SET);
  NCH = atoi(argv[2]); double rate = atof(argv[3]); N = sz / sizeof(float) / NCH;
  inbuf = malloc(sz); fread(inbuf, 1, sz, f); fclose(f);
  FILE *c = fopen(argv[4], "rb"); fseek(c, 0, SEEK_END); long cs = ftell(c); fseek(c, 0, SEEK_SET);
  char *code = calloc(cs + 1, 1); fread(code, 1, cs, c); fclose(c);

  { const char *lib = getenv("NYQUIST_LIB"); nyx_set_xlisp_path(lib ? lib : "./runtime/"); }
  nyx_init();
  nyx_capture_output(print_cb, NULL);
  nyx_set_audio_name("*TRACK*");
  nyx_set_audio_params(rate, N);
  nyx_set_input_audio(in_cb, NULL, NCH, N, rate);
  nyx_rval r = nyx_eval_expression(code);
  fprintf(stderr, "[nyx] resultado tipo=%d\n", (int)r);
  if (r == nyx_error) { fprintf(stderr, "[nyx] ERROR: %s\n", nyx_get_error_str()); return 1; }
  if (r == nyx_string) { fprintf(stderr, "[nyx] cadena: %s\n", nyx_get_string()); return 0; }
  if (r == nyx_double) { fprintf(stderr, "[nyx] double: %g\n", nyx_get_double()); return 0; }
  if (r == nyx_int) { fprintf(stderr, "[nyx] int: %d\n", nyx_get_int()); return 0; }
  if (r == nyx_audio) {
    outCH = nyx_get_audio_num_channels();
    if (!nyx_get_audio(out_cb, NULL)) { fprintf(stderr, "[nyx] fallo al leer audio\n"); return 1; }
    FILE *o = fopen(argv[5], "wb"); fwrite(outbuf, sizeof(float), (size_t)outN * outCH, o); fclose(o);
    fprintf(stderr, "[nyx] audio OK: %d canales, %lld muestras (entrada %lld)\n", outCH, (long long)outN, (long long)N);
  }
  nyx_cleanup();
  return 0;
}
