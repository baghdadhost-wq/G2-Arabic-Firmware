#!/usr/bin/env python3
"""Generate a small fixed RTL Arabic bitmap from the pinned licensed font."""
import hashlib, pathlib, sys
from PIL import Image, ImageDraw, ImageFont, features
font_path=pathlib.Path(sys.argv[1])
out=pathlib.Path(sys.argv[2])
assert features.check_feature('raqm'), 'RAQM contextual Arabic shaping required'
data=font_path.read_bytes()
assert len(data)==431116
assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()=='14dfa0d6c80db50460d23daa306a7ac92e74676f'
font=ImageFont.truetype(str(font_path),18,layout_engine=ImageFont.Layout.RAQM)
label='العربية'
l,t,r,b=font.getbbox(label,direction='rtl',language='ar')
w,h=r-l+4,b-t+4
assert 0<w<=128 and 0<h<=40
im=Image.new('L',(w,h),0)
ImageDraw.Draw(im).text((2-l,2-t),label,font=font,fill=255,direction='rtl',language='ar')
pixels=im.load()
packed=[]
for y in range(h):
    for x in range(0,w,2):
        hi=(pixels[x,y]*15+127)//255
        lo=(pixels[x+1,y]*15+127)//255 if x+1<w else 0
        packed.append((hi<<4)|lo)
assert any(packed)
out.write_text('#pragma once\n#define AR_LABEL_W '+str(w)+'u\n#define AR_LABEL_H '+str(h)+'u\nstatic const uint8_t ar_label_pixels[] = {\n'+','.join('0x%02x'%n for n in packed)+'\n};\n')
im.save(out.with_suffix('.png'))
print({'label':label,'width':w,'height':h,'packed_bytes':len(packed),'sha256':hashlib.sha256(bytes(packed)).hexdigest()})
