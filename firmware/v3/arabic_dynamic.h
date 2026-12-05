/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include <stdint.h>
/* Bounded RTL paragraph subset. mark is a bitmask for U+064B..U+0652.
 * One shadda and one other vowel per cluster, including lam-alef.
 * Latin/digit runs and selected punctuation; not full UAX #9/GPOS.
 * 128 UTF-8 bytes, 64 codepoints, no heap; output unchanged on error.
 */
typedef struct {uint16_t cp,mark;} g2_ar_glyph;
int g2_ar_visual(const uint8_t *s,uint32_t len,g2_ar_glyph *out,uint32_t cap);
int g2_ar_draw(uint8_t *dst,uint32_t w,uint32_t h,int right,int baseline,const uint8_t *s,uint32_t len);

int g2_ar_draw_clipped(uint8_t *dst,uint32_t w,uint32_t h,int right,int baseline,const uint8_t *s,uint32_t len,int x0,int y0,int x1,int y1,int apply);
