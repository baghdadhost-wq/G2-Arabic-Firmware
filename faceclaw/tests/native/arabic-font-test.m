#import <Foundation/Foundation.h>
#import "FaceclawFontRenderer.h"
#import <CoreText/CoreText.h>
static unsigned U16(const uint8_t *p) {return p[0]|p[1]<<8;}
static void Require(BOOL ok, NSString *message) {if(!ok){NSLog(@"FAIL: %@",message);exit(1);}}
int main(int argc,const char **argv){@autoreleasepool{
 Require(argc==3,@"font and output paths");
 NSString *font=@(argv[1]), *dir=@(argv[2]);
 Require([FaceclawFontRenderer canLoadFont:font],@"Amiri loads");
 NSArray *samples=@[@"السلام عليكم",@"بِسْمِ اللَّهِ الرَّحْمَنِ الرَّحِيمِ",@"مرحبا Faceclaw 123",@"لا لأ لإ لآ",@"اللغة العربية ١٢٣"];
 NSMutableArray *reports=[NSMutableArray new];
 NSUInteger index=0;
 for(NSString *text in samples){
   NSData *packet=[FaceclawFontRenderer renderText:font text:text size:24 gamma:1];
   Require(packet.length>4,@"nonempty native packet");
   const uint8_t *p=packet.bytes;unsigned w=U16(p),h=U16(p+2);
   Require(w>0&&h>0&&packet.length==4+(NSUInteger)w*h,@"packet dimensions");
   NSUInteger ink=0;for(NSUInteger i=4;i<packet.length;i++)if(p[i])ink++;
   Require(ink>0,@"native ink");
   NSData *ui=[FaceclawFontRenderer renderUiLine:font text:text size:24 gamma:1];
   Require(ui.length>6,@"UI contextual packet");
   const uint8_t *u=ui.bytes;
   Require(U16(u+2)==w && U16(u+4)==h && ui.length==packet.length+2,@"UI and preview dimensions match");
   Require(memcmp(u+6,p+4,w*h)==0,@"UI and preview native ink match");
   Require((int16_t)U16(u)<=0,@"baseline offset");
   NSData *again=[FaceclawFontRenderer renderText:font text:text size:24 gamma:1];
   Require([again isEqualToData:packet],@"deterministic native render");
   NSMutableData *pgm=[NSMutableData dataWithData:[[NSString stringWithFormat:@"P5\n%u %u\n255\n",w,h] dataUsingEncoding:NSUTF8StringEncoding]];
   [pgm appendBytes:p+4 length:packet.length-4];
   Require([pgm writeToFile:[dir stringByAppendingPathComponent:[NSString stringWithFormat:@"arabic-%lu.pgm",(unsigned long)index++]] atomically:YES],@"write raster");
   [reports addObject:@{@"text":text,@"width":@(w),@"height":@(h),@"ink":@(ink)}];
 }
 NSData *plain=[FaceclawFontRenderer renderText:font text:@"بسم" size:24 gamma:1];
 NSData *marked=[FaceclawFontRenderer renderText:font text:@"بِسْمِ" size:24 gamma:1];
 Require(![plain isEqualToData:marked],@"diacritics change native raster");
 NSData *json=[NSJSONSerialization dataWithJSONObject:reports options:NSJSONWritingPrettyPrinted error:nil];
 Require([json writeToFile:[dir stringByAppendingPathComponent:@"report.json"] atomically:YES],@"write report");
 NSLog(@"Arabic Core Text raster checks passed: %lu samples",(unsigned long)samples.count);
}return 0;}
