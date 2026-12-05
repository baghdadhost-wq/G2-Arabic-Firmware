#!/usr/bin/env python3
"""Use Unicode decomposition tags, not guessed presentation-form numbers."""
import pathlib,sys,unicodedata as ud
forms={i:[0]*4 for i in list(range(0x621,0x63b))+list(range(0x641,0x64b))}
tags={'<isolated>':0,'<final>':1,'<initial>':2,'<medial>':3}
for cp in range(0xfe70,0xfefd):
    parts=ud.decomposition(chr(cp)).split()
    if len(parts)==2 and parts[0] in tags:
        base=int(parts[1],16)
        if base in forms: forms[base][tags[parts[0]]]=cp
assert all(v[0] for v in forms.values())
assert all(bool(v[2])==bool(v[3]) for v in forms.values())
assert forms[0x628]==[0xfe8f,0xfe90,0xfe91,0xfe92]
assert forms[0x627]==[0xfe8d,0xfe8e,0,0]
pathlib.Path(sys.argv[1]).write_text('/* Unicode Arabic Presentation Forms-B */\nstatic const uint16_t forms[42][4]={\n'+''.join('  [%d]={%s},\n'%(cp-0x621,','.join(hex(x) for x in v)) for cp,v in forms.items())+'};\n')
