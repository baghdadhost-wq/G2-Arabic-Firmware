#!/usr/bin/env python3
"""Build a bounded glyph atlas from verified Amiri. No stock firmware data."""
import hashlib,pathlib,sys,unicodedata as ud
from PIL import Image,ImageDraw,ImageFont
from fontTools.ttLib import TTFont
font_path=pathlib.Path(sys.argv[1]); out=pathlib.Path(sys.argv[2])
data=font_path.read_bytes()
assert len(data)==431116 and hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()=='14dfa0d6c80db50460d23daa306a7ac92e74676f'
cmap=TTFont(font_path).getBestCmap()
cps={32,0x640,0x60c,0x61b,0x61f,0x66b,0x66c,*map(ord,'.,:;-/+!?()'),*range(0x30,0x3a),*range(0x41,0x5b),*range(0x61,0x7b),*range(0x660,0x66a),*range(0x6f0,0x6fa),*range(0x64b,0x653)}
for cp in range(0xfe70,0xfefd):
    parts=ud.decomposition(chr(cp)).split()
    if parts and parts[0] in ('<isolated>','<final>','<initial>','<medial>'):
        bases=[int(x,16) for x in parts[1:]]
        if all(0x621<=x<=0x63a or 0x641<=x<=0x64a for x in bases):cps.add(cp)
assert cps<=set(cmap),sorted(cps-set(cmap))
font=ImageFont.truetype(str(font_path),18,layout_engine=ImageFont.Layout.BASIC)
records=[];packed=bytearray()
for cp in sorted(cps):
    ch=chr(cp);l,t,r,b=font.getbbox(ch,anchor='ls')
    im=Image.new('L',(max(1,r-l),max(1,b-t)),0)
    ImageDraw.Draw(im).text((-l,-t),ch,font=font,fill=255,anchor='ls')
    bbox=im.getbbox()
    advance=round(font.getlength(ch))
    if bbox:
        il,it,ir,ib=bbox;im=im.crop(bbox);l+=il;t+=it
    else:
        assert cp==32
        im=Image.new('L',(1,1),0);l=t=0
    w,h=im.size
    assert -48<=l<=48 and -48<=t<=48 and 0<w<=48 and 0<h<=48 and 0<=advance<=48
    records.append((cp,len(packed),w,h,l,t,advance))
    for y in range(h):
        for x in range(0,w,2):
            hi=(im.getpixel((x,y))*15+127)//255
            lo=(im.getpixel((x+1,y))*15+127)//255 if x+1<w else 0
            packed.append((hi<<4)|lo)
assert len(packed)<32768 and all(r[1]<65536 for r in records)
out.write_text('#pragma once\n#include <stdint.h>\ntypedef struct {uint16_t cp,offset;uint8_t w,h;int8_t left,top;uint8_t advance;} ar_atlas_glyph;\n#define AR_ATLAS_COUNT '+str(len(records))+'u\nstatic const ar_atlas_glyph ar_atlas[]={\n'+''.join(' {'+','.join(str(v) for v in rec)+'},\n' for rec in records)+'};\nstatic const uint8_t ar_atlas_pixels[]={\n'+','.join('0x%02x'%b for b in packed)+'\n};\n')
print({'glyphs':len(records),'packedBytes':len(packed),'atlasSha256':hashlib.sha256(out.read_bytes()).hexdigest(),'scope':'pre-shaped forms, stacked basic marks with approximate placement'})
