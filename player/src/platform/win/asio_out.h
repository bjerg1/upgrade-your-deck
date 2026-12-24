/* ASIO-Ausgabe. DDJ-1000: 1/2 Master, 3/4 Kopfhörer, 44,1 kHz, 256 Frames. */
#pragma once
#ifdef __cplusplus
extern "C" {
#endif

/* fills nframes x nch interleaved floats */
typedef void (*AsioRender)(float *out, int nch, int nframes);

void asio_list(void);
/* opens the first driver whose name contains name_part, nch outputs from
 * first_ch; returns 0 and the rate / block size it runs at */
int asio_open(const char *name_part, int first_ch, int nch, AsioRender render, float *rate, int *block,
              char *name_out, int name_len);
int asio_start(void);
typedef struct { volatile long blocks, late, over; volatile double load, load_max, gap_max; } AsioStat;
extern AsioStat g_asio;      /* Zähler seit dem Start; load = Anteil der Blockzeit */
void asio_close(void);

#ifdef __cplusplus
}
#endif
