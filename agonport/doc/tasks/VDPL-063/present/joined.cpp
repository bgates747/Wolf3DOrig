// Use the provider's exported dispatcher, C3 selector and controlled row-zero events.
#include "wire_helpers.h"
#include <iostream>
#include <fstream>
#include <array>

int main() {
    const bool direct = std::string(std::getenv("WOLF_ARM")) == "b";
    std::ifstream wire(std::getenv("WOLF_WIRE"), std::ios::binary);
    std::vector<uint8_t> body(16);
    if (!wire.read(reinterpret_cast<char*>(body.data()), 16)) return 2;
    std::ifstream frames(std::getenv("WOLF_PIXELS"), std::ios::binary);
    std::array<std::vector<uint8_t>, 3> pages;
    for (auto &page : pages) page.resize(320 * 240);
    std::vector<uint8_t> frame(320 * 240);
    VDUStreamProcessor p;
    processor = &p;
    fixture::start();
    auto action = [&](unsigned op, unsigned epoch=0, unsigned token=0, unsigned seq=0) {
        put16(body, 2, ++tag);
        put16(body, 6, op); put16(body, 8, epoch);
        put16(body, 10, token); put16(body, 12, seq);
        return answer(p, body, op == 3 || op == 5 ? VDPL_REPLY_DONE : VDPL_REPLY_VALUE);
    };
    auto common = [&]() {
        uint32_t serial = action(8);
        serial |= uint32_t(action(9)) << 16;
        uint32_t time = action(10);
        time |= uint32_t(action(11)) << 16;
        return std::make_pair(serial,time);
    };
    auto previous = common();
    const auto epoch = direct ? action(1) : 0;
    for (unsigned seq=1; seq<=600; ++seq) {
        const auto token = direct ? action(2,epoch,0,seq) : 0;
        if (!frames.read(reinterpret_cast<char*>(frame.data()), frame.size())) return 3;
        const auto back = fixture::controller.m_viewPort;
        expect(back != fixture::controller.vdplFront(), "drawable distinct from displayed");
        pages.at(back) = frame;
        if (direct) {
            action(3,epoch,token,seq);
            expect(action(4,epoch,token,seq)==1, "pending before row event");
        } else {
            fixture::stockCommand(VDP_SWITCHBUFFER);
        }
        const uint32_t stamp = 0xffff0000u + seq * 33333u;
        fixture::prepareRowZero();
        fixture::firstRow(stamp);
        if (direct) expect(action(4,epoch,token,seq)==7,"retired after row event");
        const auto current = common();
        expect(current.first-previous.first == 1 && current.second==stamp,"common serial/time");
        if (direct) {
            uint32_t own = action(6,epoch,token,seq);
            own |= uint32_t(action(7,epoch,token,seq)) << 16;
            expect(own==stamp,"submitted latch matches common observation");
        }
        expect(pages.at(fixture::controller.vdplFront())==frame,"entire displayed page");
        previous = current;
    }
    if (direct) action(5,epoch);
    expect(pages.at(fixture::controller.vdplFront())==frame,"preserved final page");
    std::cout << "PASS 600 changed pages, 46080000 pixel bytes, timestamps, final display\n";
}
