/* SPDX-License-Identifier: GPL-3.0-only */
#include "arabic_dynamic.h"
#include "arabic_shape.h"
#include "arabic_atlas.h"

static int ar_digit(uint16_t c){return (c>=0x30&&c<=0x39)||(c>=0x660&&c<=0x669)||(c>=0x6f0&&c<=0x6f9);}
static int ar_latin(uint16_t c){return (c>=0x41&&c<=0x5a)||(c>=0x61&&c<=0x7a);}
static int ar_letter(uint16_t c){return (c>=0x621&&c<=0x63a)||(c>=0x640&&c<=0x64a);}
static int ar_mark(uint16_t c){return c>=0x64b&&c<=0x652;}
static int ar_lamalef(uint16_t c){return c==0x622||c==0x623||c==0x625||c==0x627;}

static int ar_punct(uint16_t c){
    switch(c){case ' ':case '.':case ',':case ':':case ';':case '-':case '/':case '+':case '!':case '?':case '(':case ')':case 0x60c:case 0x61b:case 0x61f:case 0x66b:case 0x66c:return 1;default:return 0;}
}
static int ar_addmark(uint16_t *mask,uint16_t c){
    uint16_t bit=(uint16_t)(1u<<(c-0x64b));
    /* Shadda plus a single vowel/sukun. Reject duplicates and conflicts. */
    const uint16_t shadda=1u<<(0x651-0x64b);
    if((*mask&bit)|| (bit!=shadda && (*mask&~shadda)))return 0;
    *mask|=bit;return 1;
}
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
    g2_ar_glyph visual[64];uint8_t level[64];uint32_t count=0;
    /* Shape contiguous Arabic clusters in logical order first. */
    for(uint32_t i=0;i<n;){
        uint16_t c=cp[i];
        if(ar_letter(c)){
            uint8_t clean[128];uint16_t letters[64],marks[64],forms_out[64];
            uint32_t m=0,bytes=0;
            while(i<n&&(ar_letter(cp[i])||ar_mark(cp[i]))){
                c=cp[i++];
                if(ar_mark(c)){
                    if(!m||!ar_addmark(&marks[m-1],c))return -1;
                }else{
                    letters[m]=c;marks[m]=0;m++;
                    clean[bytes++]=(uint8_t)(0xc0|(c>>6));clean[bytes++]=(uint8_t)(0x80|(c&63));
                }
            }
            int k=g2_arabic_shape(clean,bytes,forms_out,64);
            if(k<=0)return -1;
            uint32_t j=0;
            for(uint32_t t=0;t<m;t++){
                uint16_t mask=marks[t];
                if(letters[t]==0x644&&t+1<m&&ar_lamalef(letters[t+1])){
                    uint16_t next=marks[++t];
                    for(uint16_t mark=0x64b;mark<=0x652;mark++)
                        if((next&(1u<<(mark-0x64b)))&&!ar_addmark(&mask,mark))return -1;
                }
                if(j>=(uint32_t)k)return -1;
                visual[count].cp=forms_out[k-1-j++];visual[count].mark=mask;level[count++]=1;
            }
            if(j!=(uint32_t)k)return -1;
        }else{
            if(!ar_latin(c)&&!ar_digit(c)&&!ar_punct(c))return -1;
            visual[count].cp=c;visual[count].mark=0;
            level[count++]=(ar_latin(c)||ar_digit(c))?2:0;
            i++;
        }
    }
    /* Resolve selected neutral sequences between equal-direction runs.
     * RTL base direction, numbers and Latin kept in forward order.
     * Explicit embedding/isolate controls, other scripts and full UBA
     * bracket/weak-type semantics deliberately remain unsupported. */
    for(uint32_t i=0;i<count;){
        if(level[i]){i++;continue;}
        uint32_t end=i+1;while(end<count&&!level[end])end++;
        unsigned left=i?level[i-1]:1,right=end<count?level[end]:1;
        for(uint32_t j=i;j<end;j++){
            level[j]=(left==2&&right==2)?2:1;
            if(level[j]==1){
                if(visual[j].cp=='(')visual[j].cp=')';
                else if(visual[j].cp==')')visual[j].cp='(';
            }
        }
        i=end;
    }
    if(count>cap||(!out&&count))return -2;
    /* Reverse the RTL paragraph, then restore each contiguous level-2 run. */
    for(uint32_t i=0;i<count;){
        uint32_t end=i+1;
        if(level[i]==2)while(end<count&&level[end]==2)end++;
        for(uint32_t j=i;j<end;j++){
            uint32_t src=level[i]==2?j:end-1;
            uint32_t dst=level[i]==2?count-end+j-i:count-1-i;
            out[dst].cp=visual[src].cp;out[dst].mark=visual[src].mark;
        }
        i=end;
    }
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
static void ar_blit(uint8_t *dst,uint32_t w,uint32_t h,const ar_atlas_glyph *g,int x,int y,int x0,int y0,int x1,int y1){
    int left=x<x0?x0-x:0,top=y<y0?y0-y:0;
    int right=(int)g->w,bottom=(int)g->h;
    if(x+right>x1)right=x1-x;
    if(y+bottom>y1)bottom=y1-y;
    for(int row=top;row<bottom;row++){
        const uint8_t *pixels=ar_atlas_pixels+g->offset+(unsigned)row*((g->w+1u)>>1);
        for(int col=left;col<right;col++){
            uint8_t p=pixels[(unsigned)col>>1],v=(col&1)?p&15u:p>>4;
            if(v)ar_put(dst,w,h,x+col,y+row,v);
        }
    }
}
int g2_ar_draw_clipped(uint8_t *dst,uint32_t w,uint32_t h,int right,int baseline,const uint8_t *s,uint32_t len,int x0,int y0,int x1,int y1,int apply){
    if(!dst||!w||!h||w>640||h>480||right<0||right>(int)w||baseline<0||baseline>(int)h||x0<0||y0<0||x1<x0||y1<y0||x1>(int)w||y1>(int)h)return -1;
    g2_ar_glyph visual[64];
    int n=g2_ar_visual(s,len,visual,64),width=0;
    if(n<0)return n;
    /* Validate everything before touching pixels. */
    for(int i=0;i<n;i++){
        const ar_atlas_glyph *g=ar_find(visual[i].cp);
        if(!g)return -1;
        for(uint16_t mark=0x64b;mark<=0x652;mark++)if((visual[i].mark&(1u<<(mark-0x64b)))&&!ar_find(mark))return -1;
        width+=g->advance;
    }
    if(width>right)return -2;
    if(!apply)return width;
    int x=right-width;
    for(int i=0;i<n;i++){
        const ar_atlas_glyph *g=ar_find(visual[i].cp);
        ar_blit(dst,w,h,g,x+g->left,baseline+g->top,x0,y0,x1,y1);
        /* Place shadda closest to base, then the vowel. Below-baseline
         * kasra/tanwin remain separate. Approximation, not GPOS anchors. */
        int upper=baseline+g->top-1;
        const uint16_t order[]={0x651,0x64b,0x64c,0x64d,0x64e,0x64f,0x650,0x652};
        for(unsigned j=0;j<8;j++){
            uint16_t mark=order[j];
            if(!(visual[i].mark&(1u<<(mark-0x64b))))continue;
            const ar_atlas_glyph *m=ar_find(mark);
            int below=mark==0x64d||mark==0x650;
            int y=below?baseline+2:upper-(int)m->h;
            ar_blit(dst,w,h,m,x+g->left+((int)g->w-(int)m->w)/2,y,x0,y0,x1,y1);
            if(!below)upper=y-1;
        }
        x+=g->advance;
    }
    return width;
}

int g2_ar_draw(uint8_t *dst,uint32_t w,uint32_t h,int right,int baseline,const uint8_t *s,uint32_t len){
    return g2_ar_draw_clipped(dst,w,h,right,baseline,s,len,0,0,(int)w,(int)h,1);
}
