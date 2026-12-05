#!/usr/bin/env python3
"""Offline identification only. Never approves flashing or downgrading."""
import argparse,hashlib,json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
PIN=json.loads((ROOT/'firmware/experiment-4-lock.json').read_text())
REPORTED_BACKUP_SHA='363198f8d543a5c1181d8a213e9077285cb865700a1885c8dc7c1b9324fd0e05'
def classify(digest,version):
    if digest==PIN['stockSha256'] and version=='2.3.0.24':
        identity='exact_reference_stock';eligible=True
    elif digest==REPORTED_BACKUP_SHA and version=='2.4.0.24':
        identity='reported_user_backup_different_base';eligible=False
    else:
        identity='unknown_or_mismatched_version';eligible=False
    return {'sha256':digest,'reportedVersion':version,'identity':identity,'eligibleForOfflineReferenceRebuild':eligible,'physicalFlashAuthorized':False,'productionReleaseAuthorized':False}
def main():
    p=argparse.ArgumentParser();p.add_argument('file',type=pathlib.Path);p.add_argument('--reported-version',required=True);a=p.parse_args()
    if a.file.stat().st_size>32*1024*1024:raise ValueError('unexpected file size')
    digest=hashlib.sha256(a.file.read_bytes()).hexdigest()
    report=classify(digest,a.reported_version);report['bytesVerifiedLocally']=True
    print(json.dumps(report,indent=2))
    return 0 if report['eligibleForOfflineReferenceRebuild'] else 2
if __name__=='__main__':raise SystemExit(main())
