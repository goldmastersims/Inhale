// (inhale) The software keyboard (issue #30): what it shows and the frames it is shown in. host/kirby_swkbd.c has the wait, the
// typing and the game's own answer; this draws it with the rest of the overlays (vk_paint.h, the painter) and presents it
// through present_image with nothing of the game's under it, as the start-up screen's thread does while the shaders are made.
#include "kirby_swkbd.h"

#include <algorithm>
#include <atomic>
#include <cfloat>
#include <mutex>

#include "vk_framegen.h"   // (present_image)
#include "vk_internal.h"   // (dev: the window's size, and whether there is a window at all)
#include "vk_paint.h"   // (the overlays' list and fonts)

namespace mkwvk {
void kirby_window_size(uint32_t* w, uint32_t* h);   // (vk_main.cpp: 0x0 minimized)
}

namespace mkwvk::kirby_swkbd {
namespace {

std::atomic<bool> open_now{false};
std::mutex state_mu;   // (the game's thread writes a frame's state, any presenter reads it: never held across a present)
MkwVkSwkbd state_now{};

}  // namespace

bool up() { return open_now.load(std::memory_order_relaxed); }

int frame(const MkwVkSwkbd* state) {
    // (no window: HOS_HEADLESS=1 draws into an image of its own, and no swapchain has none: the game is then answered as the
    // player's cancel, at once, as it was before there was a keyboard)
    if (dev.offscreen || !dev.swap_extent.width || !dev.swap_extent.height) return 0;
    {
        std::lock_guard lk(state_mu);
        state_now = *state;
    }
    open_now.store(true, std::memory_order_relaxed);
    // (a minimized window: no frame presented, as the start-up screen presents none, and the keyboard stays up with what was
    // typed until the window is shown again)
    uint32_t w = 0, h = 0;
    kirby_window_size(&w, &h);
    if (w && h) present_image(nullptr, dev.swap_extent.width, dev.swap_extent.height, nullptr);   // (a cleared window, the overlays on it)
    return 1;
}

void close() { open_now.store(false, std::memory_order_relaxed); }

namespace {
using paint::Col;
using paint::Font;
using paint::Vec2;
using paint::rgba;
// (the colours and corners of the Insert menu's Modern theme, as upstream's renderer had them before the menu left it)
constexpr Col kInk = rgba(226, 230, 238), kSoft = rgba(190, 197, 210), kEdge = rgba(255, 255, 255, 24), kBox = rgba(21, 23, 30, 250);
constexpr float kRound = 4;
Vec2 size_of(Font* f, float px, const char* t) { return f->CalcTextSizeA(px, FLT_MAX, 0, t); }
/// t drawn with its top left at p: its width
float text(paint::List* d, Font* f, float px, Vec2 p, Col col, const char* t) {
    d->AddText(f, px, p, col, t);
    return size_of(f, px, t).x;
}
/// The top to draw at for capitals centred on y: from the font's own ascent, a cap height of 0.7 em
float mid_top(Font* f, float px, float y) { return y - f->ascent(px) + 0.35f * px; }
/// t centred on cx, its top at y
void text_centre(paint::List* d, Font* f, float px, float cx, float y, Col col, const char* t) {
    text(d, f, px, Vec2{cx - size_of(f, px, t).x * 0.5f, y}, col, t);
}
/// The largest size from hi down to lo, by step, whose width fits room; 0 when not even lo fits
template <class Width>
float fit_px(float hi, float lo, float step, float room, Width width) {
    for (float px = hi; px >= lo; px -= step)
        if (width(px) <= room) return px;
    return 0;
}
}  // namespace

void draw(paint::List* d, uint32_t width, uint32_t height) {
    const ui::Fonts& f = ui::fonts();
    if (!d || !f.body || !f.strong || !f.heading) return;
    MkwVkSwkbd kb;
    {
        std::lock_guard lk(state_mu);
        kb = state_now;
    }
    if (kb.len < 0) kb.len = 0;
    if (kb.len > (int)sizeof kb.text - 1) kb.len = (int)sizeof kb.text - 1;
    kb.caret = std::clamp(kb.caret, 0, kb.len);
    const float s = 1.0f, w = (float)width, h = (float)height, cx = w * 0.5f;   // (s: pixels per point)
    d->AddRectFilled(Vec2{0, 0}, Vec2{w, h}, rgba(0, 0, 0));   // (the game's own picture, stopped)
    const float bw = std::min(w - 2 * (24 * s), 760 * s), bh = 96 * s;
    const float bx = cx - bw * 0.5f, by = h * 0.5f - bh * 0.5f, cy = by + bh * 0.5f;
    text_centre(d, f.heading, 22 * s, cx, by - 56 * s, kInk, "Enter the text");
    d->AddRectFilled(Vec2{bx, by}, Vec2{bx + bw, by + bh}, kBox, kRound * s);
    d->AddRect(Vec2{bx, by}, Vec2{bx + bw, by + bh}, kEdge, kRound * s, std::max(1.0f, s));
    // (what has been typed, a caret between the characters: the largest size that fits the box, down to 14 points)
    const float room = bw - 44 * s;
    const auto line_width = [&](float px) {
        float x = std::max(2.0f, 2 * s) + 2 * s;   // (the caret's bar and its gap)
        for (int i = 0; i < kb.len; i++) {
            const char ch[2] = {kb.text[i], 0};
            x += size_of(f.strong, px, ch).x + 2 * s;
        }
        return x;
    };
    const float px = fit_px(34 * s, 14 * s, 1 * s, room, line_width);   // (0: not even the smallest fits: the box alone)
    float x = bx + 22 * s;
    for (int i = 0; px > 0 && i <= kb.len; i++) {
        if (i == kb.caret) {
            const float bar = std::max(2.0f, 2 * s);
            d->AddRectFilled(Vec2{x, cy - px * 0.62f}, Vec2{x + bar, cy + px * 0.62f}, kInk);
            x += bar + 2 * s;
        }
        if (i < kb.len) {
            const char ch[2] = {kb.text[i], 0};
            x += text(d, f.strong, px, Vec2{x, mid_top(f.strong, px, cy)}, kInk, ch) + 2 * s;
        }
    }
    // (how to accept and leave, under the box: Enter and Escape, or the buttons the Switch's A and B are bound to, as
    // host/kirby_swkbd.c takes them. Both: the renderer no longer knows which was used last, the game's menu does)
    text_centre(d, f.body, 18 * s, cx, by + bh + 28 * s, kSoft, "Enter or A  Accept      Esc or B  Cancel");
}

}  // namespace mkwvk::kirby_swkbd
