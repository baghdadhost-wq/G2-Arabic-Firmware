/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include <stdint.h>
typedef struct {uint16_t cp,mark;} g2_ar_glyph;
/* Restricted RTL paragraph, 128 bytes/64 glyphs. Mixed runs must be
 * separated by ASCII spaces. Each Arabic cluster supports one basic
 * mark, except marked lam-alef. Reject unsupported input atomically.
 */
int g2_ar_visual(const uint8_t *s,uint32_t len,g2_ar_glyph *out,uint32_t cap);
int g2_ar_draw(uint8_t *dst,uint32_t w,uint32_t h,int right,int baseline,const uint8_t *s,uint32_t len);
