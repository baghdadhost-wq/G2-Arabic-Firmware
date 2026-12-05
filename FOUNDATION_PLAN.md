# Foundation-first execution plan

User decision: defer new app-specific features and translation until foundations pass. Preserve previous app changes. Only modify this repository; external repositories are immutable references. No physical flash.

| Lane | Status | Next acceptance gate |
|---|---|---|
| A: Arabic shaping and raster transport | in progress | Real Android + iOS rendering, marks/bidi, bounds, baseline, exact wire/render tests |
| B: Firmware responsibilities and reference reconstruction | reference verified | Determine which native features actually need new firmware; preserve reference hashes; no unnecessary flash |
| C: Native board and integration | reference startup verified | Full custom display/input/boot evidence from native emulator; no board modifications to make guest pass |
| D: Packaging and recovery | in progress | Native test failures resolved; signed/installed package validation; virtual failure and restore |
| E: Apps and final interface | deferred | After A–D foundations qualified |
| F: Physical acceptance and release | blocked | Explicit approval, recovery and compatibility evidence, then real device tests |

## Evidence at 024ae779c476333126aa3d319886e15d07c5b3f4
- Host 47548567304: 1570 total / 1566 pass / 0 fail / 4 skipped.
- Native reference 47548567305: /45 raw SHA256 c7b97cdaa82d1a0614cb1e6d5027a63885f6ec14be2675a777f457dea52b0e58, 3,829,744 mapped bytes, 82/82 anchors, 80,582,187 executed instructions, PC 5375086, CFSR/HFSR/guards/memory/observer dropped all 0. Scope main-reset-to-activation-hold only. No full boot or physical parity.
- Integration 47548567316: exact upstream patch identity and reconstructed bundle; behavioral Arabic tests succeeded.
- iOS native stock prompt regression remains open.
- Do not estimate percentage from task count or treat a package build as a native physical test.
