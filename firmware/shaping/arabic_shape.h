/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef G2_ARABIC_SHAPE_H
#define G2_ARABIC_SHAPE_H
#include <stdint.h>
/* Restricted logical Arabic line -> visual presentation forms.
 * Up to 128 input bytes, 64 codepoints. Explicitly reject unsupported
 * scripts, combining marks, controls and malformed UTF-8. Output is
 * unchanged on failure; no allocation or global writable state.
 * Return 0..64 glyphs or -1 on invalid input, -2 on insufficient output.
 */
int g2_arabic_shape(const uint8_t *input, uint32_t bytes, uint16_t *output, uint32_t capacity);
#endif
