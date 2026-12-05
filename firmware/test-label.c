#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "arabic_label.c"

static uint8_t pixel(const uint8_t *p,unsigned stride,unsigned x,unsigned y) {
    uint8_t b=p[y*stride+(x>>1)]; return x&1u?b&15u:b>>4;
}
int main(void) {
    enum {W=129,H=45,S=(W+1)/2,N=S*H};
    uint8_t box[N+32], before[N+32];
    for(int dy=-4;dy<=H;dy+=7) for(int dx=-5;dx<=W;dx+=9) {
        memset(box,0xab,sizeof box);
        assert(arabic_label_draw(box+16,W,H,dx,dy));
        for(unsigned i=0;i<16;i++){assert(box[i]==0xab);assert(box[N+16+i]==0xab);}
        for(unsigned y=0;y<H;y++) {
            for(unsigned x=0;x<W;x++) {
                int sx=(int)x-dx,sy=(int)y-dy;
                unsigned expected=(x&1)?11:10;
                if(sx>=0&&sy>=0&&(unsigned)sx<AR_LABEL_W&&(unsigned)sy<AR_LABEL_H)
                    expected=pixel(ar_label_pixels,(AR_LABEL_W+1)/2,(unsigned)sx,(unsigned)sy);
                assert(pixel(box+16,S,x,y)==expected);
            }
            assert((box[16+y*S+S-1]&15)==11);
        }
    }
    memcpy(before,box,sizeof box);
    assert(!arabic_label_draw(box+16,641,H,0,0));
    assert(!arabic_label_draw(box+16,W,481,0,0));
    assert(!arabic_label_draw(box+16,W,H,2147483647,0));
    assert(!arabic_label_draw(box+16,0,H,0,0));
    assert(!arabic_label_draw(0,W,H,0,0));
    assert(memcmp(before,box,sizeof box)==0);
    puts("NATIVE_ARABIC_LABEL_PIXEL_CANARIES_PASS");
    return 0;
}
