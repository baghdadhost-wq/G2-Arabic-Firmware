# Task index

Status: implemented means code present, not verified; blocked means external prerequisite. Continue only after dependencies are verified.

| ID | Task | Dependencies | State |
|---|---|---|---|
| F001 | Migrate overlay to independent fork | — | verified |
| F002 | Resolve 11 prior harness failures and pass full regression | F001 | verified |
| F003 | Native iOS simulator and device compilation | F002 | verified |
| F004 | Unsigned IPA packaging and artifact validation | F003 | verified |
| F005 | Verify signed installation and original features on iPhone | F004 | blocked |
| F006 | Audit Arabic shaping/RTL and add regression fixtures | F002 | verified |
| F007 | Implement Arabic layout and Slides bitmap fidelity | F006 | in_progress |
| F008 | Investigate actual per-eye routing and capability handshake | F002 | in_progress |
| F009 | Implement safe opt-in per-eye presentation and recovery | F008 | pending |
| F010 | Depth and brightness controls with validated ranges | F009 | pending |
| F011 | Integrate Slides external presenter input | F007, F009 | pending |
| F012 | Native app runtime feasibility and bounded lifecycle | F009 | pending |
| F013 | Capture/audio/RPC extensions with privacy controls | F002 | in_progress |
| F014 | Physical acceptance and verified stock recovery | F005, F009 | blocked |
| F015 | Audit dependency vulnerabilities and mitigate verified runtime risk before release | F001 | in_progress |
| F016 | Cross-repository compatibility using fresh Kotlin recordings and transport packets | F002 | verified |

## Scoped integration audit (2026-12-05)
F007 layout and F008 synthetic transport policy subscopes are verified on exact app `5f5979aa349dda1e0c48deb0c5ffbe846efa6e33` / lab `a18f8071312f5e64bd80dee2834f29fb0e53321e` (14/14 fresh). Remaining native glyph and capability evidence stays open. F013 existing iOS composite export/lock guard is verified at host scope; do not reapply old overlay. F003/F004 newer Amiri IPA verified on eb85bda; latest code candidate native build separately tracked. F016 fresh result updated. H015 live host SessionLink adapter is an integration gap, not another copy of production BLE protocol or FakeLink.
