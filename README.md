# G2 Arabic Firmware

Independent Arabic-first Faceclaw companion project for Even Realities G2. GPL-3.0 Faceclaw source is imported from an immutable reviewed revision into `faceclaw/`, with its original license and credits. Existing projects are read-only references.

## Source pins
- Faceclaw Extended: `35821573380445408b1bd51b4cb47ddf9a6a0ae5` (already contains Arabic contextual shaping, reduced bidi, Amiri font provisioning and teleprompter RTL work).
- Original Faceclaw base: `9d8d25092fed24c700c5b55da09f3251a8a2090e`.
- Compatible g2flash reference: `f6fdd42389563af9954c4e5321cdeaa02d9ff286` (Faceclaw/45). Not modified or flashed.

## Scope / acceptance
Import complete companion sources, verify font assets and host tests, improve Arabic rendering and localization, then build and verify Android/iOS independently. Native glasses firmware modifications are a separate later gate. No physical flashing or safety claim. Existing upstream CI evidence is not evidence of this repository's own builds.

## Status
Bootstrap only until source import commit is visible. See Actions for actual import/test results. After import: `cd faceclaw && npm ci && npm run fonts:arabic && npm test`. The Amiri font is selectable in Display UI font settings; the original default is retained pending native layout validation.

No vendor firmware binaries, private data, signing keys or automatic flashing.
