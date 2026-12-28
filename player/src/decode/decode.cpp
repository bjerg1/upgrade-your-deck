#define MA_NO_DEVICE_IO
#define MA_NO_ENCODING
#define MA_NO_GENERATION
#define MA_NO_ENGINE
#define MA_NO_NODE_GRAPH
#define MA_NO_RESOURCE_MANAGER
#define MINIAUDIO_IMPLEMENTATION
#include "../../third_party/miniaudio.h"
#include "decode.h"
#include <cstring>

// rekordbox legt Beatgrid, Cues und Waveform auf eine eigene Zeitachse. Bei mp3 beginnt sie früher als
// die des Dekoders: der Vorlauf des Encoders zählt mit. Hat der Info-Frame denselben Stereo-Modus wie der nächste,
// zählt auch er. Gemessen an rund 330 MP3 eines Sticks gegen die Waveform von rekordbox. Rückgabe: Frames Stille davor.
static int mp3_lead(const fs::path& file)
{
    std::ifstream f(file, std::ios::binary);
    uint8_t h[10] = {0};
    f.read((char*)h, 10);
    long o = memcmp(h, "ID3", 3) ? 0 : 10 + ((h[6] & 127) << 21 | (h[7] & 127) << 14 | (h[8] & 127) << 7 | (h[9] & 127));
    Bytes d(6000);
    f.clear();
    f.seekg(o);
    f.read((char*)d.data(), (std::streamsize)d.size());
    d.resize((size_t)f.gcount());
    size_t i = 0;
    while (i + 4 < d.size() && !(d[i] == 0xFF && (d[i + 1] & 0xE6) == 0xE2)) i++;
    for (size_t k = i; k < i + 60 && k + 160 < d.size(); k++) {
        if (memcmp(&d[k], "Info", 4) && memcmp(&d[k], "Xing", 4)) continue;
        int fl = d[k + 7];
        size_t q = k + 8 + (fl & 1 ? 4 : 0) + (fl & 2 ? 4 : 0) + (fl & 4 ? 100 : 0) + (fl & 8 ? 4 : 0);
        if (!d[q]) return 0;
        int delay = d[q + 21] << 4 | d[q + 22] >> 4;
        static const int KBIT[] = {0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 0}, HZ[] = {44100, 48000, 32000, 44100};
        size_t next = i + 3;                    // Länge nur für MPEG 1; andere sind auf Sticks kaum zu finden
        if ((d[i + 1] & 0x18) == 0x18) next += KBIT[d[i + 2] >> 4] * 144000 / HZ[d[i + 2] >> 2 & 3] + (d[i + 2] >> 1 & 1);
        bool counts = next > i + 3 && next < d.size() && !((d[i + 3] ^ d[next]) & 0xC0);
        return delay + 529 + (counts ? 1152 : 0);
    }
    return 0;
}

struct DecodeJob {
    ma_decoder dec{};
    bool open = false;
    int lead = 0;
    double seconds = 0;
    std::shared_ptr<Audio> a = std::make_shared<Audio>();
    ~DecodeJob() { if (open) ma_decoder_uninit(&dec); }
};

std::shared_ptr<DecodeJob> decode_open(const fs::path& file, double seconds, std::string& err)
{
    const fs::path ext = file.extension();
    std::string kind;
    for (auto c : ext.native()) kind += c > 0 && c < 128 ? (char)tolower((int)c) : '?';       // string() wirft bei Zeichen, die Windows nicht umsetzen kann
    // Hier käme ein zweiter Dekoder dazu (Windows: Media Foundation, Linux: z. B. FFmpeg). miniaudio kann kein AAC.
    if (kind == ".m4a" || kind == ".mp4" || kind == ".aac") { err = "AAC is not supported yet"; return nullptr; }
    auto j = std::make_shared<DecodeJob>();
    ma_decoder_config c = ma_decoder_config_init(ma_format_f32, 2, 0);      // Rate der Datei behalten
#ifdef _WIN32
    ma_result r = ma_decoder_init_file_w(file.c_str(), &c, &j->dec);
#else
    ma_result r = ma_decoder_init_file(file.c_str(), &c, &j->dec);
#endif
    if (r != MA_SUCCESS) { err = r == MA_DOES_NOT_EXIST ? "file is missing" : "format not readable"; return nullptr; }
    j->open = true;
    j->seconds = seconds;
    j->a->sr = j->dec.outputSampleRate;
    int64_t n = (int64_t)((seconds * 1.02 + 10) * j->a->sr);
    if (seconds < 1) {
        ma_uint64 len = 0;
        if (ma_decoder_get_length_in_pcm_frames(&j->dec, &len) != MA_SUCCESS || !len) { err = "unknown length"; return nullptr; }
        n = (int64_t)len + 16;
    }
    if (kind == ".mp3") j->lead = mp3_lead(file);
    n += j->lead;
    j->a->pcm = (float*)calloc((size_t)n * 2, sizeof(float));
    if (!j->a->pcm) { err = "not enough memory"; return nullptr; }
    j->a->cap = n;
    return j;
}

std::shared_ptr<Audio> decode_audio(const std::shared_ptr<DecodeJob>& j) { return j->a; }

void decode_run(const std::shared_ptr<DecodeJob>& j)
{
    Audio& a = *j->a;
    int64_t pos = j->lead;
    while (!a.stop && pos < a.cap) {
        ma_uint64 want = (ma_uint64)std::min<int64_t>(16384, a.cap - pos), got = 0;
        ma_result r = ma_decoder_read_pcm_frames(&j->dec, a.pcm + pos * 2, want, &got);
        pos += (int64_t)got;
        a.ready.store(pos, std::memory_order_release);
        if (r != MA_SUCCESS || got == 0) break;
    }
    a.cut = !a.stop && (pos - j->lead) / a.sr < j->seconds - 3;
    a.done = true;
}
