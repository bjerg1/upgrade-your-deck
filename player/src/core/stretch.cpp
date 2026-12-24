#include "stretch.h"
#include "signalsmith-stretch.h"

namespace {
template <class T> struct Chan { T* p; T& operator[](int i) const { return p[i * 2]; } };
template <class T> struct Pair { T* p; Chan<T> operator[](int c) const { return {p + c}; } };
}
struct Stretch::Impl {
    signalsmith::stretch::SignalsmithStretch<float> s{1};
};
Stretch::Stretch(double rate) : d_(new Impl)
{
    d_->s.configure(2, (int)(rate * BLOCK_S), (int)(rate * HOP_S), true);      // Rechnung über die Puffer verteilt, sonst gäbe es Lastspitzen
}
Stretch::~Stretch() = default;
int Stretch::lat_in() const { return d_->s.inputLatency(); }
int Stretch::lat_out() const { return d_->s.outputLatency(); }
int Stretch::block() const { return d_->s.blockSamples(); }
int Stretch::history() const { return d_->s.seekLength(); }
void Stretch::start(const float* in, int n, double rate) { d_->s.reset(); d_->s.seek(Pair<const float>{in}, n, rate); }
void Stretch::run(const float* in, int n, float* out, int m) { d_->s.process(Pair<const float>{in}, n, Pair<float>{out}, m); }
