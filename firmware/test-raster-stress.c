#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "arabic_wire.h"
static uint32_t rng=0x4a31c98u;
static uint32_t next(void){rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;return rng;}
enum {W=127,H=80,S=(W+1)/2,N=S*H};
static unsigned nib(const uint8_t *p,int x,int y){uint8_t b=p[y*S+x/2];return x&1?b&15:b>>4;}
int main(void){
    uint8_t a[N+32],b[N+32],before[N+32],p[133];
    unsigned valid=0,reject=0;
    const char *texts[]={"العربية","السَّلَام","G2 ١٢٣","بG2ت","مرحبا","لَا","بَّ"};
    for(unsigned trial=0;trial<5000;trial++){
        memset(a,0x22,sizeof a);memcpy(b,a,sizeof a);memcpy(before,a,sizeof a);
        int x0=next()%W,y0=next()%H,x1=x0+next()%(W+1-x0),y1=y0+next()%(H+1-y0);
        int right=W,baseline=next()%(H+1);
        const char *s=texts[next()%(sizeof texts/sizeof *texts)];unsigned n=strlen(s);
        p[0]=right;p[1]=0;p[2]=baseline;p[3]=0;p[4]=n;memcpy(p+5,s,n);
        if(trial%3==0){n=1+next()%128;p[4]=n;for(unsigned j=0;j<n;j++)p[5+j]=next()&255;}
        if(trial%7==0)p[4]^=1;
        int pre=g2_ar_wire(a+16,W,H,S,0,x0,y0,x1,y1,p,n+5,0);
        assert(memcmp(a,before,sizeof a)==0);
        int ret=g2_ar_wire(a+16,W,H,S,0,x0,y0,x1,y1,p,n+5,1);
        assert(ret==pre);
        if(ret<0){reject++;assert(memcmp(a,before,sizeof a)==0);}
        else{
            valid++;assert(g2_ar_wire(b+16,W,H,S,0,x0,y0,x1,y1,p,n+5,1)==0);
            assert(memcmp(a,b,sizeof a)==0);
            for(int y=0;y<H;y++)for(int x=0;x<W;x++)
                if(x<x0||x>=x1||y<y0||y>=y1)assert(nib(a+16,x,y)==2);
        }
        for(int i=0;i<16;i++)assert(a[i]==0x22&&a[N+16+i]==0x22);
    }
    assert(valid>1000&&reject>1000);
    printf("RASTER_STRESS_PASS cases=5000 valid=%u rejected=%u\n",valid,reject);
    return 0;
}
