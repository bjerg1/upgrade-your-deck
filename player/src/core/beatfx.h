/* Beat FX: eine Einheit, wahlweise auf einem Kanal oder dem Master. Rechenkern aus dem Mixer des CDJ-Emulators,
 * erweitert auf die 14 Rasten des DDJ-1000. */
#pragma once
#include "reverb.h"
#ifdef __cplusplus
extern "C" {
#endif
enum { FX_LOWCUT_ECHO, FX_ECHO, FX_MT_DELAY, FX_SPIRAL, FX_REVERB, FX_TRANS, FX_ENIGMA, FX_FLANGER, FX_PHASER, FX_PITCH,
       FX_SLIP_ROLL, FX_ROLL, FX_MOBIUS_SAW, FX_MOBIUS_TRI, FX_COUNT };
/* level: 0..1 wie der Regler LEVEL/DEPTH; in der Mitte ist der Effekt zu drei Vierteln da.
 * val: Schläge, bei REVERB und PITCH Prozent. Das Vorzeichen gibt bei ENIGMA JET und MOBIUS die Richtung an. */
typedef struct { volatile int type, on; volatile float val, level; } FxParams;
#define FX_MOB 9
typedef struct {
    float fs, wet, lv, pa, dly, tg, fb_sm;
    int last, on_last, roll_len, roll_rec, roll_pos, roll_cap;
    float roll_val;
    Delay dl[2], fl[2];
    float *roll[2];
    Reverb rev;
    Allpass dif[2][3];
    BqCoef lpc, hpc, lcut;
    BqState lp[2], hp[2], lc[2];
    float ph_z[2][6], ph_fb[2];
    double psh, mob[FX_MOB];
} BeatFx;
void beatfx_init(BeatFx *b, float fs);
/* beat: Stelle im Takt in Schlägen am Anfang von buf, dbeat: Zuwachs je Sample */
void beatfx_process(BeatFx *b, const FxParams *p, float *buf, int n, float bpm, double beat, double dbeat);
#ifdef __cplusplus
}
#endif
