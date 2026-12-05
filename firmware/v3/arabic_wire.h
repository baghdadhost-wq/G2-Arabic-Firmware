/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include <stdint.h>
/* Private experimental op 11 payload: right:s16 LE, baseline:s16 LE,
 * len:u8, UTF8. Same bytes for preflight/apply; target is packed 4bpp.
 * No new transport, no device memory addresses. */
int g2_ar_wire(uint8_t *dst,uint32_t w,uint32_t h,uint32_t stride,
               int shift,int x0,int y0,int x1,int y1,
               const uint8_t *p,uint32_t len,int apply);
