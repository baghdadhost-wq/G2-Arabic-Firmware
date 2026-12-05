#!/usr/bin/env python3
import importlib.util
import pathlib
import unittest
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_MCLASS
p=pathlib.Path(__file__).with_name('rebase-240-structural.py')
spec=importlib.util.spec_from_file_location('structural',p)
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class StructuralTests(unittest.TestCase):
    def setUp(self):
        self.d=Cs(CS_ARCH_ARM,CS_MODE_THUMB|CS_MODE_MCLASS)
        self.a=bytes.fromhex('38b505000c00fff7b6fd002802d07ff0050014e0')
        self.b=bytes.fromhex('38b505000c00fff797fd002802d07ff0050014e0')
    def test_relocated_bl(self):
        mask,calls=m.normalize(self.a,0x438000,self.d)
        self.assertEqual(calls,[6])
        self.assertEqual(m.normalize(self.b,0x438020,self.d),(mask,calls))
        self.assertEqual(m.locate(self.a,mask,b'\0'*32+self.b),( [32],True))
    def test_nonbranch_change(self):
        mask,_=m.normalize(self.a,0x438000,self.d)
        bad=bytearray(self.b);bad[2]^=1
        self.assertEqual(m.locate(self.a,mask,bytes(bad)),([],True))
    def test_ambiguity_and_alignment(self):
        mask,_=m.normalize(self.a,0x438000,self.d)
        self.assertEqual(m.locate(self.a,mask,self.b+self.b),([0,len(self.b)],True))
        self.assertEqual(m.locate(self.a,mask,b'\0'+self.b),([],True))
    def test_weak_and_truncated(self):
        self.assertIsNone(m.normalize(b'\x00\xbf',0x438000,self.d))
        self.assertIsNone(m.normalize(self.a+b'\xff',0x438000,self.d))
        self.assertEqual(m.locate(b'\0'*8,b'\0'*8,self.b),([],False))
    def test_limit_fail_closed(self):
        mask,_=m.normalize(self.a,0x438000,self.d)
        self.assertEqual(m.locate(self.a,mask,self.b*3,limit=1),([0],False))
if __name__=='__main__': unittest.main()
