# Arabic firmware responsibility and change gates

Reference: upstream g2flash f6fdd42389563af9954c4e5321cdeaa02d9ff286, companion patch contract Faceclaw/45. This project has NOT built a distinct native Arabic firmware.

| Requirement | Current implementation boundary | Native change needed? |
|---|---|---|
| Arabic shaping, bidi, diacritics | Phone Core Text / StaticLayout, gray4 bitmap upload | Not demonstrated; reference transport already carries arbitrary pixels |
| Arabic settings/launcher/reader | Companion UI and layout | Not demonstrated |
| Standalone stock menus, stock prompts without phone raster | Firmware built-in glyph/text and input paths | Potentially; require exact native trace and font/flash/RAM bounds first |
| Arabic text entered via phone | Companion Unicode input | Not demonstrated |
| Native on-glasses Arabic text API | Firmware font/glyph/cache path | Investigate only after native UI/transport test |

## Release gates
1. Verify exact source, image and per-lens identity; maintain the existing upstream compatibility contract while byte-identical.
2. Qualify native display/input and full boot before touching startup, memory or peripheral code.
3. If a native gap is demonstrated, design a narrowly scoped original patch with exact old bytes, checked bounds and independent version identifier. Do not hand-edit generated patch offsets or apply to unmatched stock images.
4. Verify new exact bytes in emulator; prove rejection of wrong image and interrupted update, both-lens recovery and restoration. No install or public binary before authorization and real recovery evidence.
5. If phone-side bitmap path meets all Arabic requirements, retain reviewed reference firmware rather than create needless risk. Explicitly document any standalone stock feature not translated.

Current blocker: the native model has evidence only through activation hold. A synthetic renderer or phone raster is not native G2 display or optical evidence. External Even-G2 and lab are read-only; do not alter board to pass a guest.
