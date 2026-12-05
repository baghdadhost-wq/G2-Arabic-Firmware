#!/usr/bin/env python3
"""Print real XML failure details; the original Gradle step remains authoritative."""
import pathlib,sys,xml.etree.ElementTree as ET
root=pathlib.Path(sys.argv[1])
files=sorted(root.rglob('TEST-*.xml'))
if not files:
    print('No native test XML available; no new evidence')
for p in files:
    suite=ET.parse(p).getroot()
    for case in suite.iter('testcase'):
        for tag in ('failure','error'):
            for issue in case.findall(tag):
                print(f"{case.get('classname')}::{case.get('name')} {tag}: {issue.get('message','')}")
                print((issue.text or '')[:6000])
