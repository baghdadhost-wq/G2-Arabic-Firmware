/* SPDX-License-Identifier: GPL-3.0-only */
#include "arabic_wire.h"
#include "arabic_dynamic.h"
int g2_ar_wire(uint8_t *dst,uint32_t w,uint32_t h,uint32_t stride,
               int shift,int x0,int y0,int x1,int y1,
               const uint8_t *p,uint32_t len,int apply){
    if(!p||len<5||len!=5u+p[4]||p[4]>128||!p[4]||!w||!h||
       w>640||h>480||stride!=(w+1u)/2||shift < -640||shift>640)return -1;
    int right=(int16_t)((uint16_t)p[0]|((uint16_t)p[1]<<8));
    int baseline=(int16_t)((uint16_t)p[2]|((uint16_t)p[3]<<8));
    int result=g2_ar_draw_clipped(dst,w,h,right+shift,baseline,p+5,p[4],x0,y0,x1,y1,apply);
    return result<0?-1:0;
}
