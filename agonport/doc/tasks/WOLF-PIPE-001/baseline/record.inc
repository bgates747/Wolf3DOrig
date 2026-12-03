// Fixture-only native samples. Readout acquires a buffer once after drawing.
static constexpr uint32_t kBaselineCapacity = 1024;
static constexpr uint32_t kBaselineOutput = 0xf000;
static uint32_t baseline_samples[kBaselineCapacity];
static uint32_t baseline_count, baseline_core, baseline_draw;
static bool baseline_active;

static inline uint32_t baseline_ticks() {
    uint32_t ticks;
    __asm__ __volatile__("rsr.ccount %0" : "=a"(ticks) :: "memory");
    return ticks;
}

static inline uint32_t baseline_prid() {
    uint32_t core;
    __asm__ __volatile__("rsr.prid %0" : "=a"(core) :: "memory");
    return core;
}

static void baseline_word(uint8_t *out, uint32_t value) {
    for (unsigned i = 0; i < 4; ++i) out[i] = uint8_t(value >> (8 * i));
}

static int32_t baseline_export(const vdplet_host_v1 *host) {
    if (!baseline_active || !baseline_count) return VDPL_E_ARGUMENT;
    baseline_active = false;
    vdplet_view_v1 out = {sizeof(out), 0, nullptr, 0, 0};
    constexpr uint32_t bytes = 16 + sizeof baseline_samples;
    const int32_t acquired = host->buffer_acquire(
        host->context, kBaselineOutput, VDPL_WRITE, 0, bytes, &out);
    if (acquired != VDPL_OK) return acquired;
    int32_t status = VDPL_E_BOUNDS;
    if (out.data && out.bytes == bytes) {
        baseline_word(out.data, 0x31544252); // RBT1
        baseline_word(out.data + 4, baseline_count);
        baseline_word(out.data + 8, baseline_core);
        baseline_word(out.data + 12, kBaselineCapacity);
        for (uint32_t i = 0; i < baseline_count; ++i) {
            baseline_word(out.data + 16 + i * 4, baseline_samples[i]);
        }
        status = VDPL_OK;
    }
    const int32_t released = host->buffer_release(host->context, out.lease);
    return status == VDPL_OK ? released : status;
}
