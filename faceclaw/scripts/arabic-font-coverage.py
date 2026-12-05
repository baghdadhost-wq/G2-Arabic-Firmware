#!/usr/bin/env python3
"""Static cmap/BDF coverage for actual bundled font files; no native raster or fallback claim."""
import argparse
import hashlib
import json
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
def u16(data, off):
    return struct.unpack_from(">H", data, off)[0]
def u32(data, off):
    return struct.unpack_from(">I", data, off)[0]
def section(data, off, length):
    if off < 0 or length < 0 or off + length > len(data):
        raise ValueError("font section outside file")
    return data[off:off + length]

def cmap_subtables(font):
    if font[:4] not in (b"\x00\x01\x00\x00", b"OTTO", b"true"):
        raise ValueError("not an SFNT font")
    tables = {}
    for i in range(u16(font, 4)):
        pos = 12 + i * 16
        tag, _, off, length = struct.unpack_from(">4sIII", font, pos)
        tables[tag] = section(font, off, length)
    cmap = tables[b"cmap"]
    glyph_count = u16(tables[b"maxp"], 4)
    if glyph_count == 0 or u16(cmap, 0) != 0:
        raise ValueError("invalid cmap/maxp")
    subtables = []
    seen = set()
    for i in range(u16(cmap, 2)):
        platform, encoding, off = struct.unpack_from(">HHI", cmap, 4 + i * 8)
        if platform != 0 and (platform, encoding) not in ((3, 1), (3, 10)):
            continue
        if off in seen:
            continue
        seen.add(off)
        fmt = u16(cmap, off)
        if fmt == 4:
            subtables.append((fmt, section(cmap, off, u16(cmap, off + 2))))
        elif fmt == 12:
            subtables.append((fmt, section(cmap, off, u32(cmap, off + 4))))
    if not subtables:
        raise ValueError("no supported Unicode cmap 4/12")
    return glyph_count, subtables

def lookup(fmt, data, cp):
    if fmt == 12:
        groups = u32(data, 12)
        if groups > (len(data) - 16) // 12:
            raise ValueError("truncated cmap12")
        lo, hi = 0, groups
        while lo < hi:
            mid = (lo + hi) // 2
            start, end, glyph = struct.unpack_from(">III", data, 16 + mid * 12)
            if cp < start:
                hi = mid
            elif cp > end:
                lo = mid + 1
            else:
                return glyph + cp - start
        return 0
    if cp > 0xffff:
        return 0
    n2 = u16(data, 6)
    if n2 == 0 or n2 % 2:
        raise ValueError("invalid cmap4 segments")
    n = n2 // 2
    end_base, start_base, delta_base, offset_base = 14, 16 + n2, 16 + 2*n2, 16 + 3*n2
    if offset_base + n2 > len(data):
        raise ValueError("truncated cmap4")
    lo, hi = 0, n
    while lo < hi:
        mid = (lo + hi) // 2
        if cp > u16(data, end_base + mid * 2):
            lo = mid + 1
        else:
            hi = mid
    if lo == n or cp < u16(data, start_base + lo * 2):
        return 0
    delta = u16(data, delta_base + lo * 2)
    ptr = offset_base + lo * 2
    offset = u16(data, ptr)
    if offset == 0:
        return (cp + delta) & 0xffff
    glyph = u16(data, ptr + offset + 2 * (cp - u16(data, start_base + lo * 2)))
    return (glyph + delta) & 0xffff if glyph else 0

def requirements():
    rtl = (ROOT / "app/graphics/rtl-text.ts").read_text(encoding="utf-8")
    forms = rtl.split("const ARABIC_FORMS:", 1)[1].split("const HAMZA", 1)[0]
    shaped = {int(v, 16) for v in re.findall(r"0x(?:fb|fe)[0-9a-f]{2}\b", forms)}
    if len(shaped) < 100:
        raise ValueError("shaping table extraction incomplete")
    return {
        "arabic_base": set(range(0x621, 0x63b)) | set(range(0x641, 0x64b)),
        "presentation_forms": shaped,
        "basic_marks": set(range(0x64b, 0x660)) | {0x670},
        "extended_marks": set(range(0x897, 0x8a0)) | set(range(0x8ca, 0x8e2)) | set(range(0x8e3, 0x900)),
        "digits_punctuation": set(range(0x660, 0x66a)) | {0x60c, 0x61b, 0x61f, 0x66a, 0x66b, 0x66c},
    }

def inspect_font(file, groups):
    raw = file.read_bytes()
    if file.suffix.lower() == ".bdf":
        points = {int(x) for x in re.findall(rb"^ENCODING (\d+)\s*$", raw, re.M)}
        covers = points.__contains__
        kind = "BDF exact encodings, before runtime fallback"
    else:
        count, subtables = cmap_subtables(raw)
        covers = lambda cp: any(0 < lookup(fmt, sub, cp) < count for fmt, sub in subtables)
        kind = "SFNT Unicode cmap 4/12, before native fallback"
    coverage = {}
    for name, required in groups.items():
        missing = sorted(cp for cp in required if not covers(cp))
        coverage[name] = {"required": len(required), "covered": len(required)-len(missing),
                          "missing": [f"U+{cp:04X}" for cp in missing]}
    return {"file": str(file.relative_to(ROOT)), "sha256": hashlib.sha256(raw).hexdigest(),
            "scope": kind, "coverage": coverage}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--require-arabic-font", action="store_true")
    args = parser.parse_args()
    groups = requirements()
    fonts = sorted(p for p in (ROOT / "app/fonts").rglob("*") if p.suffix.lower() in (".ttf", ".otf", ".bdf"))
    if not fonts:
        raise ValueError("no bundled fonts")
    results = [inspect_font(f, groups) for f in fonts]
    report = {"schema": 1, "scope": "static bundled glyph mappings only; no native raster/mark positioning or OS fallback evidence",
              "fonts": results, "excluded": ["app/fonts/source-han-sans/*.lvgl.bin (separate format)"]}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
    for f in results:
        print(f["file"] + ": " + ", ".join(f"{k} {v['covered']}/{v['required']}" for k,v in f["coverage"].items()))
    if args.require_arabic_font:
        selected = next((f for f in results if f["file"] == "app/fonts/ttf/Amiri-Regular.ttf"), None)
        if selected is None:
            raise ValueError("required Arabic font missing")
        for group in ("arabic_base", "presentation_forms", "digits_punctuation"):
            if selected["coverage"][group]["missing"]:
                raise ValueError("Amiri missing required glyphs: " + group + " " + str(selected["coverage"][group]["missing"]))
        count, subtables = cmap_subtables((ROOT / selected["file"]).read_bytes())
        if not all(any(0 < lookup(fmt, sub, cp) < count for fmt, sub in subtables) for cp in range(0x64b, 0x653)):
            raise ValueError("Amiri missing core Arabic harakat")

if __name__ == "__main__":
    main()
