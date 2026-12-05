#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "arabic_wire.h"
#include "arabic_dynamic.h"
enum {W=127,H=80,S=(W+1)/2,N=S*H};
static uint8_t pixel(const uint8_t *p,int x,int y){uint8_t b=p[y*S+x/2];return x&1?b&15:b>>4;}
static unsigned payload(uint8_t *p,const char *text,int right,int baseline){
    size_t n=strlen(text);assert(n<=128);
    p[0]=right&255;p[1]=(right>>8)&255;p[2]=baseline&255;p[3]=(baseline>>8)&255;p[4]=n;
    memcpy(p+5,text,n);return n+5;
}
int main(void){
    uint8_t a[N+32],b[N+32],gold[N+32],before[N+32],p[133];
    memset(a,0x22,sizeof a);memcpy(b,a,sizeof a);memcpy(gold,a,sizeof a);memcpy(before,a,sizeof a);
    unsigned len=payload(p,"السَّلَام G2 ١٢.٥",120,40);
    assert(g2_ar_wire(a+16,W,H,S,0,21,15,110,50,p,len,0)==0);
    assert(memcmp(a,before,sizeof a)==0);
    assert(g2_ar_wire(a+16,W,H,S,0,21,15,110,50,p,len,1)==0);
    assert(g2_ar_wire(b+16,W,H,S,0,21,15,110,50,p,len,1)==0);
    assert(memcmp(a,b,sizeof a)==0);
    assert(g2_ar_draw(gold+16,W,H,120,40,p+5,p[4])>0);
    unsigned changed=0;
    for(int y=0;y<H;y++)for(int x=0;x<W;x++){
        uint8_t expected=(x>=21&&x<110&&y>=15&&y<50)?pixel(gold+16,x,y):2;
        assert(pixel(a+16,x,y)==expected);
        if(expected!=2)changed++;
    }
    assert(changed>0);
    for(int i=0;i<16;i++)assert(a[i]==0x22&&a[N+16+i]==0x22);
    memcpy(before,a,sizeof a);
    assert(g2_ar_wire(a+16,W,H,S,0,0,0,W,H,p,len-1,1)<0);
    assert(g2_ar_wire(a+16,W,H,S+1,0,0,0,W,H,p,len,1)<0);
    assert(g2_ar_wire(a+16,W,H,S,0,0,0,W+1,H,p,len,1)<0);
    assert(g2_ar_wire(a+16,W,H,S,641,0,0,W,H,p,len,1)<0);
    assert(memcmp(before,a,sizeof a)==0);
    len=payload(p,"بَّ",110,40);
    memset(a,0,sizeof a);memset(b,0,sizeof b);
    assert(g2_ar_wire(a+16,W,H,S,-3,0,0,W,H,p,len,1)==0);
    assert(g2_ar_draw(b+16,W,H,107,40,p+5,p[4])>0);
    assert(memcmp(a,b,sizeof a)==0);
    puts("ARABIC_WIRE_PREVALIDATE_CLIP_PAIR_PASS");return 0;
}
