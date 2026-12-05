/* SPDX-License-Identifier: GPL-3.0-only */
#include "arabic_dynamic.h"
#include "arabic_shape.h"
#include "arabic_atlas.h"

static int ar_digit(uint16_t c){return (c>=0x30&&c<=0x39)||(c>=0x660&&c<=0x669)||(c>=0x6f0&&c<=0x6f9);}
static int ar_latin(uint16_t c){return (c>=0x41&&c<=0x5a)||(c>=0x61&&c<=0x7a);}
static int ar_letter(uint16_t c){return (c>=0x621&&c<=0x63a)||(c>=0x640&&c<=0x64a);}
static int ar_mark(uint16_t c){return c>=0x64b&&c<=0x652;}
static int ar_lamalef(uint16_t c){return c==0x622||c==0x623||c==0x625||c==0x627;}

int g2_ar_visual(const uint8_t *s,uint32_t len,g2_ar_glyph *out,uint32_t cap){
    if(len>128||(!s&&len))return -1;
    uint16_t cp[64];uint32_t n=0;
    for(uint32_t i=0;i<len;){
        uint16_t c=s[i++];
        if(c>=0xc2&&c<=0xdf){
            if(i==len||(s[i]&0xc0)!=0x80)return -1;
            c=(uint16_t)(((c&31)<<6)|(s[i++]&63));
        }else if(c>=0x80)return -1;
        if(n==64)return -1;
        cp[n++]=c;
    }
    g2_ar_glyph visual[64];uint32_t count=0,end=n;
    while(end){
        if(cp[end-1]==32){visual[count].cp=32;visual[count].mark=0;count++;end--;continue;}
        uint32_t start=end-1;
        while(start&&cp[start-1]!=32)start--;
        if(ar_latin(cp[start])||ar_digit(cp[start])){
            for(uint32_t i=start;i<end;i++){
                if(!ar_latin(cp[i])&&!ar_digit(cp[i]))return -1;
                visual[count].cp=cp[i];visual[count].mark=0;count++;
            }
        }else{
            uint8_t clean[128];uint16_t letters[64],marks[64],forms_out[64];
            uint32_t m=0,bytes=0;
            for(uint32_t i=start;i<end;i++){
                uint16_t c=cp[i];
                if(ar_mark(c)){
                    if(!m||marks[m-1])return -1;
                    marks[m-1]=c;continue;
                }
                if(!ar_letter(c))return -1;
                letters[m]=c;marks[m]=0;m++;
                clean[bytes++]=(uint8_t)(0xc0|(c>>6));
                clean[bytes++]=(uint8_t)(0x80|(c&63));
            }
            int k=g2_arabic_shape(clean,bytes,forms_out,64);
            if(k<0)return -1;
            uint16_t cluster_marks[64];uint32_t clusters=0;
            for(uint32_t i=0;i<m;i++){
                if(letters[i]==0x644&&i+1<m&&ar_lamalef(letters[i+1])){
                    if(marks[i]||marks[i+1])return -1;
                    i++;cluster_marks[clusters++]=0;
                }else cluster_marks[clusters++]=marks[i];
            }
            if(clusters!=(uint32_t)k)return -1;
            for(uint32_t i=0;i<clusters;i++){visual[count].cp=forms_out[i];visual[count].mark=cluster_marks[clusters-1-i];count++;}
        }
        end=start;
    }
    if(count>cap||(!out&&count))return -2;
    for(uint32_t i=0;i<count;i++){out[i].cp=visual[i].cp;out[i].mark=visual[i].mark;}
    return (int)count;
}
static const ar_atlas_glyph *ar_find(uint16_t cp){
    unsigned lo=0,hi=AR_ATLAS_COUNT;
    while(lo<hi){unsigned mid=lo+(hi-lo)/2;if(ar_atlas[mid].cp<cp)lo=mid+1;else hi=mid;}
    return lo<AR_ATLAS_COUNT&&ar_atlas[lo].cp==cp?&ar_atlas[lo]:0;
}
static void ar_put(uint8_t *dst,uint32_t w,uint32_t h,int x,int y,uint8_t v){
    if(x<0||y<0||(uint32_t)x>=w||(uint32_t)y>=h)return;
    uint8_t *p=dst+(uint32_t)y*((w+1u)>>1)+((uint32_t)x>>1);
    uint8_t old=(x&1)?*p&15u:*p>>4;
    if(v>old)*p=(x&1)?(uint8_t)((*p&0xf0u)|v):(uint8_t)((*p&15u)|(v<<4));
}
static void ar_blit(uint8_t *dst,uint32_t w,uint32_t h,const ar_atlas_glyph *g,int x,int y){
    for(unsigned row=0;row<g->h;row++)for(unsigned col=0;col<g->w;col++){
        uint8_t p=ar_atlas_pixels[g->offset+row*((g->w+1u)>>1)+(col>>1)];
        ar_put(dst,w,h,x+(int)col,y+(int)row,(col&1)?p&15u:p>>4);
    }
}
int g2_ar_draw(uint8_t *dst,uint32_t w,uint32_t h,int right,int baseline,const uint8_t *s,uint32_t len){
    if(!dst||!w||!h||w>640||h>480||right<0||right>(int)w||baseline<0||baseline>(int)h)return -1;
    g2_ar_glyph visual[64];
    int n=g2_ar_visual(s,len,visual,64),width=0;
    if(n<0)return n;
    /* Validate everything before touching pixels. */
    for(int i=0;i<n;i++){
        const ar_atlas_glyph *g=ar_find(visual[i].cp);
        if(!g||(visual[i].mark&&!ar_find(visual[i].mark)))return -1;
        width+=g->advance;
    }
    if(width>right)return -2;
    int x=right-width;
    for(int i=0;i<n;i++){
        const ar_atlas_glyph *g=ar_find(visual[i].cp);
        ar_blit(dst,w,h,g,x+g->left,baseline+g->top);
        if(visual[i].mark){
            const ar_atlas_glyph *m=ar_find(visual[i].mark);
            /* Initial simple center placement, not full OpenType mark anchors.
             * Kasra/kasratan below baseline; other supported marks above ink.
             */
            int below=visual[i].mark==0x64d||visual[i].mark==0x650;
            ar_blit(dst,w,h,m,x+g->left+((int)g->w-(int)m->w)/2,
                below?baseline+2:baseline+g->top-(int)m->h-1);
        }
        x+=g->advance;
    }
    return width;
}
