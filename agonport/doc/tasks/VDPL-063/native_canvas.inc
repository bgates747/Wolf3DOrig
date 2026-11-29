// Minimal Canvas and Context for the candidate provider's actual foreground
// method. Keep selection and clip in the same Screen used by stock command 3.
namespace provider {
struct Point { int X, Y; };
struct Canvas {
    Screen &screen;
    Rect getClippingRect() const { return screen.clip; }
    Point getOrigin() const { return {0, 0}; }
    void setClippingRect(const Rect &clip) { screen.clip = clip; }
    int getViewPortWidth() const { return 320; }
    int getViewPortHeight() const { return 240; }
};
enum class VDUProcessorState { Active };
struct Context {
    Screen &screen;
    VDUProcessorState getProcessorState() const { return VDUProcessorState::Active; }
    bool readVariable(unsigned id, uint16_t *value) const {
        if (id != 0x58 && id != 0x402) return false;
        *value = id == 0x402 ? 65535 : 0;
        return true;
    }
    void setCurrentBitmap(uint16_t id) { screen.selected = id; }
    void vdpletBitmapSetPaint() {}
    void drawBitmap(int x, int y, bool compensate, bool force) {
        require(!compensate && force, "unexpected typed draw options");
        screen.enqueue(x, y);
    }
};
static Canvas *canvas, *_VGAController;
static const Crop *getBitmap(unsigned id) {
    if (id < 0x5700 || id >= 0x5714 || !canvas->screen.buffers.count(id)) return nullptr;
    return &rectangles[id - 0x5700];
}
static bool printerOn, ttxtMode;
struct VDUStreamProcessor {
    Context *context;
    bool echoEnabled = false, echoBuffering = false, commandsEnabled = true;
    std::vector<char> echoBuffer;
    bool ctrlKeyPressed() const { return false; }
    int32_t vdpletBitmapPlots(const uint8_t *, uint32_t, uint32_t);
};
#include "provider_draw.inc"

int32_t submit(Screen &screen, const uint8_t *p, uint32_t size, uint32_t count) {
    Canvas target{screen};
    Context state{screen};
    VDUStreamProcessor processor{&state};
    canvas = _VGAController = &target;
    const auto result = processor.vdpletBitmapPlots(p, size, count);
    canvas = _VGAController = nullptr;
    return result;
}
}
