#include "vdplet.h"

const vdplet_host_v1_1 *wolf_native_vdu(const vdplet_host_v1 *host) {
    return vdplet_vdu_host(host);
}

const vdplet_host_v1_10 *wolf_native_plots(const vdplet_host_v1 *host) {
    return vdplet_bitmap_plots_host(host);
}
