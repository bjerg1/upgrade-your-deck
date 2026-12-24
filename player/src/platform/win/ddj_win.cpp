#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <mmsystem.h>
#include <setupapi.h>
extern "C" {
#include <hidsdi.h>
}
#include <avrt.h>
#include <atomic>
#include <condition_variable>
#include <cstring>
#include <mutex>
#include <thread>
#include "ddj_win.h"

namespace {
DdjHooks H;
HMIDIIN hin;
HMIDIOUT hout;
HANDLE hid_r = INVALID_HANDLE_VALUE, hid_w = INVALID_HANDLE_VALUE;
std::atomic<bool> quit{false};
std::mutex out_m;
constexpr int NSX = 8;
MIDIHDR sx[NSX];
char sxb[NSX][512];

// Der MIDI-Callback darf nichts senden: er legt nur ab, ein eigener Faden arbeitet ab
std::mutex qm;
std::condition_variable qc;
std::vector<std::pair<DWORD, MIDIHDR*>> qu;
std::thread worker, reader;

void CALLBACK in_cb(HMIDIIN, UINT msg, DWORD_PTR, DWORD_PTR p1, DWORD_PTR)
{
    if (msg != MIM_DATA && msg != MIM_LONGDATA) return;
    { std::lock_guard<std::mutex> l(qm); qu.push_back(msg == MIM_DATA ? std::make_pair((DWORD)p1, (MIDIHDR*)nullptr) : std::make_pair(0ul, (MIDIHDR*)p1)); }
    qc.notify_one();
}
void work()
{
    std::vector<std::pair<DWORD, MIDIHDR*>> v;
    while (!quit) {
        { std::unique_lock<std::mutex> l(qm); qc.wait_for(l, std::chrono::milliseconds(200), [] { return !qu.empty(); }); v.swap(qu); }
        for (auto& [m, h] : v) {
            if (!h) { H.midi((uint8_t)m, (uint8_t)(m >> 8), (uint8_t)(m >> 16)); continue; }
            if (h->dwBytesRecorded) { H.sysex((const uint8_t*)h->lpData, (int)h->dwBytesRecorded); if (!quit) midiInAddBuffer(hin, h, sizeof *h); }
        }
        v.clear();
    }
}
HANDLE hid_open()
{
    GUID g;
    HidD_GetHidGuid(&g);
    HDEVINFO di = SetupDiGetClassDevsA(&g, nullptr, nullptr, DIGCF_PRESENT | DIGCF_DEVICEINTERFACE);
    SP_DEVICE_INTERFACE_DATA ifd{};
    ifd.cbSize = sizeof ifd;
    HANDLE h = INVALID_HANDLE_VALUE;
    for (DWORD i = 0; h == INVALID_HANDLE_VALUE && SetupDiEnumDeviceInterfaces(di, nullptr, &g, i, &ifd); i++) {
        alignas(8) char buf[1024];
        auto* d = (SP_DEVICE_INTERFACE_DETAIL_DATA_A*)buf;
        d->cbSize = sizeof *d;
        if (!SetupDiGetDeviceInterfaceDetailA(di, &ifd, d, sizeof buf, nullptr, nullptr)) continue;
        if (strstr(d->DevicePath, "vid_2b73&pid_0020"))
            h = CreateFileA(d->DevicePath, GENERIC_READ | GENERIC_WRITE, FILE_SHARE_READ | FILE_SHARE_WRITE, nullptr, OPEN_EXISTING, FILE_FLAG_OVERLAPPED, nullptr);
    }
    SetupDiDestroyDeviceInfoList(di);
    return h;
}
void read_hid()
{
    boost_thread("Pro Audio");
    OVERLAPPED o{};
    o.hEvent = CreateEventA(nullptr, TRUE, FALSE, nullptr);
    uint8_t b[65];
    while (!quit) {
        DWORD n = 0;
        ResetEvent(o.hEvent);
        if (!ReadFile(hid_r, b, sizeof b, nullptr, &o) && GetLastError() != ERROR_IO_PENDING) { Sleep(200); continue; }
        while (WaitForSingleObject(o.hEvent, 200) == WAIT_TIMEOUT && !quit) {}
        if (quit) { CancelIo(hid_r); break; }
        double t = now_s();
        if (GetOverlappedResult(hid_r, &o, &n, FALSE) && n == 65) H.hid(b + 1, 64, t);
    }
    CloseHandle(o.hEvent);
}
}

void boost_thread(const char* task)
{
    DWORD i = 0;
    HANDLE h = AvSetMmThreadCharacteristicsA(task, &i);
    if (h) AvSetMmThreadPriority(h, AVRT_PRIORITY_HIGH);
}

bool ddj_open(DdjHooks h, std::string& err)
{
    H = std::move(h);
    quit = false;
    int in = -1, out = -1;
    for (UINT i = 0; i < midiInGetNumDevs(); i++) { MIDIINCAPSA c; if (!midiInGetDevCapsA(i, &c, sizeof c) && strstr(c.szPname, "DDJ-1000")) { in = (int)i; break; } }
    for (UINT i = 0; i < midiOutGetNumDevs(); i++) { MIDIOUTCAPSA c; if (!midiOutGetDevCapsA(i, &c, sizeof c) && strstr(c.szPname, "DDJ-1000")) { out = (int)i; break; } }
    if (in < 0 || out < 0) { err = "DDJ-1000 not found"; return false; }
    if (midiOutOpen(&hout, (UINT)out, 0, 0, CALLBACK_NULL) || midiInOpen(&hin, (UINT)in, (DWORD_PTR)in_cb, 0, CALLBACK_FUNCTION)) { err = "DDJ-1000 is in use (is rekordbox still open?)"; ddj_close(); return false; }
    if ((hid_r = hid_open()) == INVALID_HANDLE_VALUE || (hid_w = hid_open()) == INVALID_HANDLE_VALUE) { err = "Jog displays not reachable"; ddj_close(); return false; }
    for (int i = 0; i < NSX; i++) {
        sx[i].lpData = sxb[i];
        sx[i].dwBufferLength = sizeof sxb[i];
        midiInPrepareHeader(hin, &sx[i], sizeof sx[i]);
        midiInAddBuffer(hin, &sx[i], sizeof sx[i]);
    }
    worker = std::thread(work);
    reader = std::thread(read_hid);
    midiInStart(hin);
    return true;
}

void ddj_midi(uint8_t s, uint8_t a, uint8_t b) { std::lock_guard<std::mutex> l(out_m); if (hout) midiOutShortMsg(hout, s | a << 8 | b << 16); }
void ddj_sysex(const uint8_t* m, int n)
{
    std::lock_guard<std::mutex> l(out_m);
    if (!hout) return;
    std::vector<char> b(m, m + n);
    MIDIHDR h{};
    h.lpData = b.data();
    h.dwBufferLength = (DWORD)n;
    midiOutPrepareHeader(hout, &h, sizeof h);
    midiOutLongMsg(hout, &h, sizeof h);
    for (int i = 0; i < 200 && !(h.dwFlags & MHDR_DONE); i++) Sleep(1);
    midiOutUnprepareHeader(hout, &h, sizeof h);
}
bool ddj_report(const uint8_t r[64])
{
    static OVERLAPPED o{};
    if (hid_w == INVALID_HANDLE_VALUE) return false;
    if (!o.hEvent) o.hEvent = CreateEventA(nullptr, TRUE, FALSE, nullptr);
    uint8_t b[65] = {0};
    memcpy(b + 1, r, 64);
    ResetEvent(o.hEvent);
    DWORD n = 0;
    if (!WriteFile(hid_w, b, sizeof b, nullptr, &o) && GetLastError() != ERROR_IO_PENDING) return false;
    if (WaitForSingleObject(o.hEvent, 200) != WAIT_OBJECT_0) { CancelIo(hid_w); GetOverlappedResult(hid_w, &o, &n, TRUE); return false; }
    return GetOverlappedResult(hid_w, &o, &n, FALSE) != 0;
}
void ddj_close()
{
    quit = true;
    qc.notify_all();
    if (worker.joinable()) worker.join();
    if (reader.joinable()) reader.join();
    if (hin) { midiInStop(hin); midiInReset(hin); for (auto& h : sx) midiInUnprepareHeader(hin, &h, sizeof h); midiInClose(hin); hin = nullptr; }
    { std::lock_guard<std::mutex> l(out_m); if (hout) { midiOutClose(hout); hout = nullptr; } }
    for (HANDLE* h : {&hid_r, &hid_w}) if (*h != INVALID_HANDLE_VALUE) { CloseHandle(*h); *h = INVALID_HANDLE_VALUE; }
}
