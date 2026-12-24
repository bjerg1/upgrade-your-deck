/* Hall für die Beat FX: Plattenhall nach dem Aufbau von Jon Dattorro (Effect Design, Teil 1, 1997).
 * Vier Allpässe verdichten das Signal, danach kreist es durch zwei verschränkte Hälften. Zwei Verzögerungen
 * schwanken langsam, dadurch klingt der Ausklang nicht metallisch. Stereo hinein (als Summe), breit heraus. */
#pragma once
#include "dsp.h"
#ifdef __cplusplus
extern "C" {
#endif
typedef struct {
    float fs, k, dec, dec_t, rt60, lfo, lp[2], fb[2], damp;
    Allpass in[4], ap2[2];
    Delay pre, mod[2], d1[2], d2[2], a2[2];             /* a2: Inhalt der zweiten Allpässe zum Abgreifen */
    BqCoef lc, hc;
    BqState lcs, hcs;
} Reverb;
void reverb_init(Reverb *r, float fs);
void reverb_set(Reverb *r, float rt60);                 /* Nachhallzeit in Sekunden, gleitet */
void reverb_clear(Reverb *r);
void reverb_run(Reverb *r, float inl, float inr, float *outl, float *outr);
#ifdef __cplusplus
}
#endif
