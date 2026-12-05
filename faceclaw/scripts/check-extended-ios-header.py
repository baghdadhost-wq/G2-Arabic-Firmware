#!/usr/bin/env python3
"""Require the bridge's actual ObjC-exported snapshot size API before bundling."""
import re
import sys
from pathlib import Path

def check(text):
    match = re.search(r"@interface\s+FaceclawKitIosTextureFrame\b.*?@end", text, re.S)
    if not match:
        raise ValueError("IosTextureFrame interface missing")
    for name in ("pixels", "width", "height"):
        declarations = re.findall(r"@property\b[^;]*;", match.group())
        # Kotlin/Native appends swift_name attributes to exported declarations.
        if not any(re.search(r"\b" + name + r"\s*;", re.sub(r"__attribute__.*$", ";", d, flags=re.S)) for d in declarations):
            raise ValueError("IosTextureFrame property missing: " + name)

if __name__ == "__main__":
    check(Path(sys.argv[1]).read_text(encoding="utf-8"))
    print("Native snapshot pixels, width and height verified")
