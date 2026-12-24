/* Kanalzug: Trim, 3-Band-EQ, Color FX. Übernommen aus dem Mixer des CDJ-Emulators. */
#pragma once
#include "dsp.h"
#ifdef __cplusplus
extern "C" {
#endif
enum { CFX_FILTER, CFX_DUBECHO, CFX_SPACE, CFX_NOISE, CFX_CRUSH, CFX_PITCH, CFX_COUNT };
/* Alle Regler 0..1, Mitte 0.5. Der Bedienfaden schreibt, der Audiofaden liest und glättet. */
typedef struct { volatile float trim, hi, mid, low, color, cfx_param; volatile int cfx_type; } StripParams;
typedef struct {
    float fs;
    BqCoef eq[3];                   /* LOW, MID, HI */
    BqState st[2][3];
    float g_trim, eq_db[3];
    int cfx_last;
    SvfCoef svc, svc2; Svf svf[2], svf2[2]; float wet, ka;
    Delay dub[2]; float dub_t; BqState dub_hp[2], dub_lp[2]; float dub_fb;
    Fdn space; SvfCoef space_c; Svf space_f[2];
    uint32_t seed;
    float crush_hold[2]; float crush_cnt;
    Delay psh[2]; float psh_ph;
} Strip;
void strip_init(Strip *s, float fs);
void strip_process(Strip *s, const StripParams *p, float *buf, int n, float bpm, float *peak);
#ifdef __cplusplus
}
#endif
