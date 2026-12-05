#!/usr/bin/env python3
import copy,importlib.util,pathlib,unittest
p=pathlib.Path(__file__).with_name('audit-offline-rc.py')
spec=importlib.util.spec_from_file_location('audit',p);a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
class Policy(unittest.TestCase):
    def setUp(self):
        self.m=a.read_json(a.ROOT/'firmware/offline-rc.json')
        self.p=a.read_json(a.ROOT/'firmware/experiment-4-lock.json')
    def test_valid_offline(self):a.validate_policy(self.m,self.p)
    def test_no_promotion(self):
        for k in ('physicalFlashAuthorized','productionReleaseAuthorized','liveTransportEnabled'):
            m=copy.deepcopy(self.m);m[k]=True
            with self.assertRaises(ValueError):a.validate_policy(m,self.p)
    def test_wrong_identity(self):
        for k in ('firmwareSha256','stockSha256','firmwareSourceCommit','stockVersion'):
            m=copy.deepcopy(self.m);m[k]='wrong'
            with self.assertRaises(ValueError):a.validate_policy(m,self.p)
    def test_missing_blocker(self):
        m=copy.deepcopy(self.m);del m['blocked']['fullBoot']
        with self.assertRaises(ValueError):a.validate_policy(m,self.p)
    def test_missing_evidence(self):
        for key in ('runs','artifacts'):
            m=copy.deepcopy(self.m);m[key].pop()
            with self.assertRaises(ValueError):a.validate_policy(m,self.p)
    def test_tampered_archive(self):
        with self.assertRaises(ValueError):a.check_archive(self.m['artifacts'][0],b'fake',self.m,self.p)
if __name__=='__main__':unittest.main()
