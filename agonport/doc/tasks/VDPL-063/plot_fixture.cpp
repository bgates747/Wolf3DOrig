// Reuse the production RUN descriptors, world, buffer leases and native row layout.
#define main wolf_existing_module_tests
#include "test_module.cpp"
#undef main
#include "vdplet_bitmap_plots.h"

namespace {
struct Crop { int x, y, width, height; };
struct Rect {
    int X1, Y1, X2, Y2;
    Rect(int l, int t, int r, int b) : X1(l), Y1(t), X2(r), Y2(b) {}
};
constexpr Crop rectangles[] = {
#include "weapon_rectangles.inc"
};
struct Draw { uint16_t id; int x, y; Rect clip; };

struct Screen : Context {
    int selected = -1;
    std::vector<Draw> pending;
    Rect clip{0, 0, 319, 239};

    void enqueue(int x, int y) {
        if (buffers.count(selected))
            pending.push_back({uint16_t(selected), x, y, clip});
    }
    void fence() {
        for (const auto draw : pending) {
            require(draw.id >= 0x5700 && draw.id < 0x5714, "unexpected bitmap at fence");
            const auto &r = rectangles[draw.id - 0x5700];
            const auto &image = buffers.at(draw.id);
            for (int row = 0; row < r.height; ++row)
                for (int col = 0; col < r.width; ++col) {
                    const int x = draw.x + col, y = draw.y + row;
                    if (x < 0 || y < 0 || x >= 320 || y >= 240) continue;
                    if (x < draw.clip.X1 || x > draw.clip.X2 ||
                        y < draw.clip.Y1 || y > draw.clip.Y2) continue;
                    const auto pixel = image.at(row * r.width + col);
                    if (pixel & 0xc0) hidden[y * 320 + x] = pixel & 0x3f;
                }
        }
        pending.clear();
    }
};

#include "native_canvas.inc"

void check_plot_boundary(Screen &s) {
    require(s.color_end_calls == 1 && !s.color_active && s.leases.empty(),
            "plot submitted before frame END or buffer release");
}
uint16_t le16(const uint8_t *p) { return p[0] | (uint16_t(p[1]) << 8); }

int32_t stock(void *opaque, const uint8_t *p, uint32_t size) {
    auto &s = static_cast<Screen &>(*static_cast<Context *>(opaque));
    check_plot_boundary(s);
    if (size == 12 && p[0] == 23 && p[1] == 27 && p[2] == 32) {
        s.selected = le16(p + 3);
        p += 5;
        size -= 5;
    }
    if (size != 7 || p[0] != 23 || p[1] != 27 || p[2] != 3 || s.selected < 0)
        return VDPL_E_ARGUMENT;
    s.enqueue(int16_t(le16(p + 3)), int16_t(le16(p + 5)));
    return VDPL_OK;
}

int32_t typed(void *opaque, const uint8_t *p, uint32_t size, uint32_t count) {
    auto &s = static_cast<Screen &>(*static_cast<Context *>(opaque));
    check_plot_boundary(s);
    require(p && count == 1 && size == VDPL_BITMAP_PLOT_BYTES, "expected a single typed record");
    require(le16(p + 6) == 0 && le16(p + 8) == 0, "expected a whole-bitmap record");
    return provider::submit(s, p, size, count);
}

std::vector<uint8_t> read_file(const std::filesystem::path &path) {
    std::ifstream f(path, std::ios::binary);
    require(bool(f), "missing " + path.string());
    return {std::istreambuf_iterator<char>(f), {}};
}

void case_run(const std::filesystem::path &data, const std::filesystem::path &out,
              const std::string &arm, int shape, int shift, bool clipped, bool missing = false) {
    Screen screen;
    install_assets(screen);
    if (clipped) screen.clip = Rect(155, 118, 202, 171);
    const bool eligible = shape >= 416 && !shift && arm != "reference";
    if (shape >= 416) {
        const auto raw = read_file(data / "weapons.raw");
        auto pos = raw.begin() + (shape - 416) * 4096;
        screen.buffers[fixture::kSpriteBase + shape].assign(pos, pos + 4096);
        if (eligible && !missing)
            screen.buffers[0x5700 + shape - 416] = read_file(data / ("weapon-" + std::to_string(shape) + ".rgba2222"));
    }
    vdplet_host_v1_10 api{};
    auto &vdu = api.base.base.base.base.base.base;
    auto &h = vdu.base;
    h.struct_bytes = arm == "typed" ? sizeof(api) : sizeof(api.base);
    h.abi_major = 1;
    h.abi_minor = arm == "typed" ? 10 : 6;
    h.capabilities = VDPL_CAP_BUFFERS | VDPL_CAP_COLOR_FRAME | VDPL_CAP_VDU;
    if (arm == "typed") h.capabilities |= VDPL_CAP_BITMAP_PLOTS;
    h.context = static_cast<Context *>(&screen);
    h.buffer_acquire = acquire;
    h.buffer_release = release;
    api.base.color_frame = color_frame;
    vdu.vdu_submit = arm == "stock" ? stock : nullptr;
    api.bitmap_plots = arm == "typed" ? typed : nullptr;
    const auto init = request(VDPL_INIT), fini = request(VDPL_FINI);
    const auto config = request(VDPL_RUN, W3P_ENTRY_CONFIG, kArgumentId, W3P_ARGUMENT_BYTES);
    const auto run = request(VDPL_RUN, W3P_ENTRY_APPLY_AND_RENDER, kArgumentId, W3P_ARGUMENT_BYTES);
    expect("init", vdplet_entry(&h, &init), VDPL_OK);
    expect("config", vdplet_entry(&h, &config), VDPL_OK);
    auto batch = full_batch();
    for (size_t i = W3P_BATCH_HEADER_BYTES; i < batch.size(); i += 2 + batch[i+1]) {
        if (batch[i] == W3P_RECORD_HUD) batch.at(i+13) = shift;
        if (batch[i] == W3P_RECORD_VIEW_WEAPON) Batch::store_u16(batch, i+2, uint16_t(shape));
    }
    screen.buffers[kUpdateId] = batch;
    expect("render", vdplet_entry(&h, &run), missing ? VDPL_E_BUFFER : VDPL_OK);
    require_clean(screen, "RUN");
    require(screen.color_end_calls == 1 && !screen.color_active, "frame still held");
    require(screen.pending.size() == size_t(eligible && !missing), "unexpected submission count");
    if (!missing) {
        if (eligible) {
            const auto &r = rectangles[shape - 416];
            const auto &d = screen.pending.front();
            require(d.id == 0x5700 + shape - 416 && d.x == r.x && d.y == r.y, "wrong record");
        }
        const auto path = out / (std::to_string(shape) + "-" + std::to_string(shift) +
                                 (clipped ? "-clip" : "-full"));
        screen.fence();
        write_file(path, screen.hidden);
        if (eligible) {
            if (arm == "typed") {
                const uint8_t invalid_suffix[20] = {0,0x57,1,0,1,0,0,0,0,0,
                                                     1,0x57,2,0,2,0,3,0,0,0};
                expect("mixed suffix", provider::submit(screen, invalid_suffix, sizeof(invalid_suffix), 2),
                       VDPL_E_ARGUMENT);
                require(screen.pending.empty() && screen.selected == 0x5700 + shape - 416,
                        "rejected batch changed state");
            }
            const uint8_t next[] = {23,27,3,151,0,111,0};
            expect("next stock command 3", stock(h.context, next, sizeof(next)), VDPL_OK);
            screen.fence();
            write_file(path.string() + "-next", screen.hidden);
        }
    }
    expect("fini", vdplet_entry(&h, &fini), VDPL_OK);
}
}

int main(int argc, char **argv) {
    if (argc != 4) return 2;
    try {
        for (int shape = 416; shape <= 435; ++shape) {
            case_run(argv[1], argv[2], argv[3], shape, 0, false);
            if (std::string(argv[3]) != "reference")
                case_run(argv[1], argv[2], argv[3], shape, 0, true);
        }
        case_run(argv[1], argv[2], argv[3], -1, 0, false);
        case_run(argv[1], argv[2], argv[3], 421, 3, false);
        case_run(argv[1], argv[2], argv[3], 433, 131, false);
        if (std::string(argv[3]) != "reference")
            case_run(argv[1], argv[2], argv[3], 421, 0, false, true);
    } catch (const std::exception &error) {
        std::cerr << error.what() << "\n";
        return 1;
    }
}
