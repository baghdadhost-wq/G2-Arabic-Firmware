/* SPDX-License-Identifier: GPL-3.0-only
 * Original experimental packed-4bpp diagnostic label renderer.
 * No platform calls, fixed addresses, or allocation.
 */
#include <stdint.h>
#include "arabic_label_bitmap.h"

static int arabic_label_draw(uint8_t *dst, uint32_t w, uint32_t h, int x, int y) {
    if (!dst || !w || !h || w > 640u || h > 480u ||
        x < -640 || x > 640 || y < -480 || y > 480) return 0;
    const uint32_t stride = (w + 1u) >> 1;
    for (uint32_t row=0; row<AR_LABEL_H; ++row) {
        int dy=y+(int)row;
        if (dy<0 || (uint32_t)dy>=h) continue;
        for (uint32_t col=0; col<AR_LABEL_W; ++col) {
            int dx=x+(int)col;
            if (dx<0 || (uint32_t)dx>=w) continue;
            uint8_t packed=ar_label_pixels[row*((AR_LABEL_W+1u)>>1)+(col>>1)];
            uint8_t v=(col&1u)?(packed&15u):(packed>>4);
            /* Opaque diagnostic box, as with the upstream ASCII overlay. */
            uint8_t *p=dst+(uint32_t)dy*stride+((uint32_t)dx>>1);
            *p=(dx&1)?(uint8_t)((*p&0xf0u)|v):(uint8_t)((*p&15u)|(v<<4));
        }
    }
    return 1;
}
