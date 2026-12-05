#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "arabic_dynamic.h"
#define TEXT(s) (const uint8_t*)(s),(uint32_t)strlen(s)
#define MARK(c) (1u<<((c)-0x64b))
static void expected(const char *s,const uint16_t *p,int n){
    g2_ar_glyph v[64];assert(g2_ar_visual(TEXT(s),v,64)==n);
    for(int i=0;i<n;i++)assert(v[i].cp==p[i]);
}
int main(void){
    expected("سلام G2 ١٢٣",(uint16_t[]){'G','2',32,0x661,0x662,0x663,32,0xfee1,0xfefc,0xfeb3},10);
    expected("بG2ت",(uint16_t[]){0xfe95,'G','2',0xfe8f},4);
    expected("ب12.5ت",(uint16_t[]){0xfe95,'1','2','.','5',0xfe8f},6);
    expected("ب١٢٫٥ت",(uint16_t[]){0xfe95,0x661,0x662,0x66b,0x665,0xfe8f},6);
    expected("ب،ت",(uint16_t[]){0xfe95,0x60c,0xfe8f},3);
    g2_ar_glyph v[64];
    assert(g2_ar_visual(TEXT("بَّتِ"),v,64)==2);
    assert(v[0].cp==0xfe96&&v[0].mark==MARK(0x650));
    assert(v[1].cp==0xfe91&&v[1].mark==(MARK(0x651)|MARK(0x64e)));
    assert(g2_ar_visual(TEXT("لَا"),v,64)==1&&v[0].cp==0xfefb&&v[0].mark==MARK(0x64e));
    enum {W=127,H=80,S=(W+1)/2,N=S*H};uint8_t box[N+32],before[N+32];
    memset(box,0,sizeof box);memset(box,0xa5,16);memset(box+N+16,0xa5,16);
    const char *samples[]={"سلام G2 ١٢٣","بَّتِ","لَا","ب12.5ت","النظام ١","أخطاء"};
    for(unsigned i=0;i<sizeof samples/sizeof *samples;i++){
        memset(box+16,0,N);assert(g2_ar_draw(box+16,W,H,W,40,TEXT(samples[i]))>0);
        unsigned ink=0;for(unsigned j=16;j<N+16;j++)if(box[j])ink++;
        assert(ink>0);for(int j=0;j<16;j++)assert(box[j]==0xa5&&box[N+16+j]==0xa5);
    }
    memcpy(before,box,sizeof box);
    const char *bad[]={"بَُ","بّّ","َب","\xd8","\xe2\x80\x8f","😀"};
    for(unsigned i=0;i<sizeof bad/sizeof *bad;i++)assert(g2_ar_draw(box+16,W,H,W,40,TEXT(bad[i]))<0);
    assert(g2_ar_draw(box+16,W,H,1,40,TEXT("سلام"))<0);
    assert(memcmp(before,box,sizeof box)==0);
    puts("NATIVE_ARABIC_V2_SUBSET_PASS");return 0;
}
