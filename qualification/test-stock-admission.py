import importlib.util,pathlib,unittest
s=importlib.util.spec_from_file_location('admission',pathlib.Path(__file__).with_name('stock-admission.py'));a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
class Admission(unittest.TestCase):
    def test_reference(self):
        self.assertTrue(a.classify(a.PIN['stockSha256'],'2.3.0.24')['eligibleForOfflineReferenceRebuild'])
    def test_backup(self):
        r=a.classify(a.REPORTED_BACKUP_SHA,'2.4.0.24')
        self.assertEqual(r['identity'],'reported_user_backup_different_base')
        self.assertFalse(r['eligibleForOfflineReferenceRebuild'])
    def test_mismatch(self):
        for digest,version in [(a.REPORTED_BACKUP_SHA,'2.3.0.24'),(a.PIN['stockSha256'],'2.4.0.24'),('0'*64,'2.3.0.24')]:
            self.assertFalse(a.classify(digest,version)['eligibleForOfflineReferenceRebuild'])
    def test_no_physical(self):
        for digest,version in [(a.PIN['stockSha256'],'2.3.0.24'),(a.REPORTED_BACKUP_SHA,'2.4.0.24')]:
            r=a.classify(digest,version);self.assertFalse(r['physicalFlashAuthorized']);self.assertFalse(r['productionReleaseAuthorized'])
if __name__=='__main__':unittest.main()
