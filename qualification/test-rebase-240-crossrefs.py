#!/usr/bin/env python3
import importlib.util,pathlib,struct,unittest
p=pathlib.Path(__file__).with_name('rebase-240-crossrefs.py')
spec=importlib.util.spec_from_file_location('crossrefs',p)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Crossrefs(unittest.TestCase):
    def test_context(self):
        b=bytes(range(80)); self.assertEqual(m.unique_context(b,b'\0'*20+b,m.BASE+32),(m.BASE+52,24))
        self.assertIsNone(m.unique_context(b,b+b,m.BASE+32))
        self.assertIsNone(m.unique_context(b,b'\0'+b,m.BASE+32))
    def test_literal(self):
        # ldr r0,[pc,#4]; pool at +8
        b=bytes.fromhex('014800bf00bf00bf')+struct.pack('<I',0x20001000)
        self.assertEqual(m.literal(b,m.BASE)[:2],(m.BASE+8,0x20001000))
        self.assertIsNone(m.literal(b,m.BASE+2))
        self.assertIsNone(m.literal(b,m.BASE+1))
    def test_site_conflict(self):
        site={'oldAddress':hex(m.BASE+4),'length':2,'writeSize':2,'context':[{'radius':8,'matchCount':1,'candidateSiteAddresses':[hex(m.BASE+8)]}]}
        guard={'address':m.BASE,'length':12,'candidate':m.BASE+8}
        r=m.resolve_site(site,[guard],b'0'*24,b'0'*32)
        self.assertEqual(r['status'],'conflict');self.assertFalse(r['approved'])
    def test_site_no_short_match(self):
        s={'oldAddress':hex(m.BASE+4),'length':2,'writeSize':2,'context':[],'candidateAddresses':[hex(m.BASE+8)]}
        self.assertEqual(m.resolve_site(s,[],b'0'*24,b'0'*32)['status'],'unresolved')
if __name__=='__main__':unittest.main()
