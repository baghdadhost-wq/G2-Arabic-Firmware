# G2 Arabic Firmware

Independent Arabic-first Faceclaw companion project for Even Realities G2. GPL-3.0 Faceclaw source is imported from an immutable reviewed revision into `faceclaw/`, with its original license and credits. Existing projects are read-only references.

## Source pins
- Faceclaw Extended: `35821573380445408b1bd51b4cb47ddf9a6a0ae5` (already contains Arabic contextual shaping, reduced bidi, Amiri font provisioning and teleprompter RTL work).
- Original Faceclaw base: `9d8d25092fed24c700c5b55da09f3251a8a2090e`.
- Compatible g2flash reference: `f6fdd42389563af9954c4e5321cdeaa02d9ff286` (Faceclaw/45). Not modified or flashed.

## Scope / acceptance
Import complete companion sources, verify font assets and host tests, improve Arabic rendering and localization, then build and verify Android/iOS independently. Native glasses firmware modifications are a separate later gate. No physical flashing or safety claim. Existing upstream CI evidence is not evidence of this repository's own builds.

## Status
Source import verified: commit `9b178fb6c2f9a3d09646159420d652f7b57cccb0`, [run 47542011709](https://github.com/baghdadhost-wq/G2-Arabic-Firmware/actions/runs/47542011709), import job passed with exact Git tree equality. First attempt [47541939098](https://github.com/baghdadhost-wq/G2-Arabic-Firmware/actions/runs/47541939098) correctly rejected line-ending normalization; fixed with direct Git tree import. Host qualification is separate; check actual run conclusion. After import: `cd faceclaw && npm ci && npm run fonts:arabic && npm test`. The Amiri font is selectable in Display UI font settings; the original default is retained pending native layout validation.

No vendor firmware binaries, private data, signing keys or automatic flashing.

## Next development checkpoint
1. Check the host run above and fix actual failures without weakening tests.
2. Qualify native Arabic glyph placement, mixed-direction layout, and font selection on Android/iOS; translate interface labels independently.
3. Add standalone Android/iOS build workflows at the root (the copied upstream workflows under faceclaw/.github are reference files, not active workflows).
4. Keep g2flash pinned and read-only until a demonstrated firmware-side limitation requires changes; qualify exact firmware on the emulator before any physical test.

All work must stay in this repository. Do not edit Faceclaw-Extended, G2-Virtual-Lab, G2-Development-Hub, Even-G2 or the original upstream projects. No claim of native Arabic firmware, complete localization, signed app or verified physical display.
