#include "vdplet_image.h"
#include <cassert>
#include <cstdlib>
#include <fstream>
#include <iterator>
#include <vector>

int main(int argc, char **argv) {
    assert(argc == 3);
    const auto alloc = [](uint32_t bytes, bool) { return std::malloc(bytes); };
    for (int arm = 1; arm <= 2; ++arm) {
        std::ifstream input(argv[arm], std::ios::binary);
        std::vector<uint8_t> file(std::istreambuf_iterator<char>{input}, {});
        assert(file.size() > 64);
        for (uint32_t caps : {0x011fu, 0x211fu}) {
            vdpl::Image image{};
            const int expected = arm == 2 && !(caps & VDPL_CAP_BITMAP_PLOTS) ? vdpl::ABI : vdpl::OK;
            assert(vdpl::load(file.data(), file.size(), image, alloc, std::free, caps) == expected);
            if (expected == vdpl::OK) vdpl::dispose(image, std::free);
        }
    }
}
