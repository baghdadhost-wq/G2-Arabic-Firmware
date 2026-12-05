#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "arabic_shape.h"
static void expect(const char *input,const uint16_t *expected,unsigned n){
    uint16_t output[66];
    for(unsigned i=0;i<66;i++)output[i]=0xa55a;
    int got=g2_arabic_shape((const uint8_t*)input,(uint32_t)strlen(input),output+1,64);
    assert(got==(int)n && memcmp(output+1,expected,n*2)==0);
    assert(output[0]==0xa55a && output[n+1]==0xa55a && output[65]==0xa55a);
}
int main(void){
    expect("ببب",(uint16_t[]){0xfe90,0xfe92,0xfe91},3);
    expect("سلام",(uint16_t[]){0xfee1,0xfefc,0xfeb3},3);
    expect("لا",(uint16_t[]){0xfefb},1);
    expect("لأ",(uint16_t[]){0xfef7},1);
    expect("بلإ",(uint16_t[]){0xfefa,0xfe91},2);
    expect("ب ب",(uint16_t[]){0xfe8f,0x20,0xfe8f},3);
    expect("اب",(uint16_t[]){0xfe8f,0xfe8d},2);
    expect("بـب",(uint16_t[]){0xfe90,0x640,0xfe91},3);
    uint16_t out[64];
    for(unsigned i=0;i<64;i++)out[i]=0xbeef;
    const char *bad[]={"بَ","abc","123","ب1","\xc0\xaf","\xd8","\xd8\x20","\xe2\x80\x8f","😀"};
    for(unsigned i=0;i<sizeof bad/sizeof *bad;i++)
        assert(g2_arabic_shape((const uint8_t*)bad[i],(uint32_t)strlen(bad[i]),out,64)==-1);
    assert(g2_arabic_shape((const uint8_t*)"بب",4,out,1)==-2);
    assert(g2_arabic_shape(NULL,2,out,64)==-1);
    assert(g2_arabic_shape((const uint8_t*)"ب",2,NULL,64)==-2);
    assert(g2_arabic_shape(NULL,0,NULL,0)==0);
    uint8_t many[130];for(unsigned i=0;i<130;i+=2){many[i]=0xd8;many[i+1]=0xa8;}
    assert(g2_arabic_shape(many,130,out,64)==-1);
    for(unsigned i=0;i<64;i++)assert(out[i]==0xbeef);
    assert(g2_arabic_shape(many,128,out,64)==64);
    puts("NATIVE_ARABIC_SHAPING_SUBSET_PASS");
    return 0;
}
