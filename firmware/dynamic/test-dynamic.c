#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "arabic_dynamic.h"
#define TEXT(s) (const uint8_t*)(s),(uint32_t)strlen(s)
int main(void){
    g2_ar_glyph v[64];
    int n=g2_ar_visual(TEXT("سلام G2 ١٢٣"),v,64);
    uint16_t expected[]={0x661,0x662,0x663,32,'G','2',32,0xfee1,0xfefc,0xfeb3};
    assert(n==10);
    for(int i=0;i<n;i++)assert(v[i].cp==expected[i]&&!v[i].mark);
    assert(g2_ar_visual(TEXT("بَتِ"),v,64)==2);
    assert(v[0].cp==0xfe96&&v[0].mark==0x650&&v[1].cp==0xfe91&&v[1].mark==0x64e);
    enum {W=127,H=80,S=(W+1)/2,N=S*H};
    uint8_t box[N+32],before[N+32];memset(box,0,sizeof box);
    memset(box,0xa5,16);memset(box+N+16,0xa5,16);
    assert(g2_ar_draw(box+16,W,H,W,40,TEXT("سلام G2 ١٢٣"))>0);
    unsigned ink=0;
    for(unsigned i=16;i<N+16;i++)if(box[i])ink++;
    assert(ink>20);
    for(int i=0;i<16;i++)assert(box[i]==0xa5&&box[N+16+i]==0xa5);
    memcpy(before,box,sizeof box);
    assert(g2_ar_draw(box+16,W,H,W,40,TEXT("ب1"))<0);
    assert(g2_ar_draw(box+16,W,H,W,40,TEXT("بَّ"))<0);
    assert(g2_ar_draw(box+16,W,H,W,40,TEXT("لَا"))<0);
    assert(g2_ar_draw(box+16,W,H,1,40,TEXT("سلام"))<0);
    assert(g2_ar_draw(box+16,W,H,W,40,TEXT("\xd8"))<0);
    assert(memcmp(box,before,sizeof box)==0);
    memset(box+16,0,N);
    assert(g2_ar_draw(box+16,W,H,W,40,TEXT("بَتِ"))>0);
    for(int i=0;i<16;i++)assert(box[i]==0xa5&&box[N+16+i]==0xa5);
    puts("NATIVE_DYNAMIC_ARABIC_SUBSET_PASS");
    return 0;
}
