/* SPDX-License-Identifier: GPL-3.0-only */
#include "arabic_shape.h"
#include "arabic_forms.h"

static int supported(uint16_t cp) {
    return cp==0x20 || cp==0x640 || (cp>=0x621 && cp<=0x64a && forms[cp-0x621][0]);
}
static int prev_join(uint16_t cp) {
    return cp==0x640 || (cp>=0x621 && cp<=0x64a && forms[cp-0x621][1]);
}
static int next_join(uint16_t cp) {
    return cp==0x640 || (cp>=0x621 && cp<=0x64a && forms[cp-0x621][2]);
}
static uint16_t lam_alef(uint16_t cp) {
    switch(cp) {case 0x622:return 0xfef5;case 0x623:return 0xfef7;case 0x625:return 0xfef9;case 0x627:return 0xfefb;default:return 0;}
}
int g2_arabic_shape(const uint8_t *input, uint32_t bytes, uint16_t *output, uint32_t capacity) {
    if(bytes>128 || (bytes && !input)) return -1;
    uint16_t logical[64], shaped[64];
    uint32_t n=0,count=0;
    for(uint32_t i=0;i<bytes;) {
        uint16_t cp=input[i++];
        if(cp>=0xc2 && cp<=0xdf) {
            if(i==bytes || (input[i]&0xc0)!=0x80) return -1;
            cp=(uint16_t)(((cp&31)<<6)|(input[i++]&63));
        } else if(cp>=0x80) return -1;
        if(n==64 || !supported(cp)) return -1;
        logical[n++]=cp;
    }
    for(uint32_t i=0;i<n;i++) {
        uint16_t cp=logical[i];
        int before=i>0 && next_join(logical[i-1]) && prev_join(cp);
        int after=i+1<n && next_join(cp) && prev_join(logical[i+1]);
        uint16_t la=(cp==0x644 && i+1<n)?lam_alef(logical[i+1]):0;
        if(la) { shaped[count++]=(uint16_t)(la+before);i++;continue; }
        if(cp==0x20 || cp==0x640) shaped[count++]=cp;
        else shaped[count++]=forms[cp-0x621][before?(after?3:1):(after?2:0)];
    }
    if(count>capacity || (count && !output))return -2;
    for(uint32_t i=0;i<count;i++)output[i]=shaped[count-1-i];
    return (int)count;
}
