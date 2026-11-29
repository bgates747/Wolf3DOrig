// Native-pointer fixture extension. Target modules include the real ESP32 SDK.
#pragma once
#include "vdplet_host_shim.h"

struct vdplet_host_v1_10 {
    vdplet_host_v1_6 base;
    int32_t (*bitmap_plots)(void *, const uint8_t *, uint32_t, uint32_t);
};

// Use the SDK accessors themselves in both target and native checks.
extern "C" const vdplet_host_v1_1 *wolf_native_vdu(const vdplet_host_v1 *);
extern "C" const vdplet_host_v1_10 *wolf_native_plots(const vdplet_host_v1 *);
#define vdplet_vdu_host wolf_native_vdu
#define vdplet_bitmap_plots_host wolf_native_plots
