# G2 Arabic Firmware — handoff

## Confirmed baseline
- Source imported exactly at 9b178fb6c2f9a3d09646159420d652f7b57cccb0 from immutable Faceclaw-Extended revision 35821573380445408b1bd51b4cb47ddf9a6a0ae5.
- Run 47542011709 passed both jobs. Host tests 1544 passed, 0 failed, 4 skipped (1548 total); font provisioning and 4 font-audit tests passed. Amiri coverage: 36/36 base letters, 151/151 presentation forms, 22/22 basic marks, 28/62 extended marks, 16/16 digits/punctuation.
- Candidate ad46beb9f69d7ce15f706843c5521f278ea29067 adds Arabic UI policy, Amiri default for fresh G2 settings subject to native line-height checks, original fallback, automatic logical Arabic processing for Amiri only, no reordering of already-shaped lines, four pure tests and standalone iOS CI. Runs 47542480628 (host), 47542480718 (iOS) pending at checkpoint.
- Candidate 90f4d5002dcfac5b5d0c73f73ca76ca3cf3f77b5 adds Arabic font-picker preview (right-aligned sample) and Android debug APK workflow, plus this handoff. Exact candidate workflows: host 47542554676, iOS 47542554704, Android 47542554717. All pending/in progress at checkpoint; check actual logs before marking verified. Earlier candidate host 47542480628 has completed npm ci and font fetch, npm test in progress. No signed iOS or Android package claimed.

## Remaining
Native glyph raster and contextual mark placement, real Arabic line wrapping, menu localization and RTL layout, Android/iOS build and physical display verification. Native firmware-side Arabic is not implemented; g2flash remains a pinned reference and no firmware is flashed. No vendor binaries, signing keys, or physical claims. Preserve all other repositories read-only.

## Regression review
- 47542480628 / 47542480718 failed the old Roboto default assertion; 47542554676 / 47542554704 failed the same assertion plus font-picker instanceof on an object-shaped host mock. Android 47542554717 stopped before compilation because sdkmanager was not on PATH. No build artifact claimed.
- Fix: structural font path check, intentional Arabic default assertion with native fallback and line-height cases, real picker paint test for Arabic sample and alignment. Android SDK setup with explicit NDK and CMake versions. Host workflow now checks the exact triggering revision instead of drifting main. New CI pending.

- Android retry 47542996639 reached SDK setup; action default packages included obsolete `tools`, which returned package not found. Set action packages to platform-tools only; retain explicit SDK36, NDK, CMake and artifact checks.
- Host retry 47542996697 and iOS 47542996679 still running when this batch was prepared. Add cluster-preserving truncation for Arabic marks and supplementary codepoints; keep existing one-cluster minimum at tiny widths and preserve ASCII behavior. New test cases included; no full grapheme-break or native positioning claim.

- Candidate 0bc105f51ff51f0a4b7e293de78055ccb6e721ce workflows host 47543151687, iOS 47543151689, Android 47543151696 (not completed at checkpoint).
- First settings localization scope: 13 section headings and 4 standard row labels, only display text changes for Amiri; right-align translated labels, preserve English internal keys and callbacks. Other fonts remain English. Custom-rendered rows, submenu values, independent language preference, complete RTL layout and physical rendering remain pending. Tests cover real settings panel paint and navigation, unknown-label fallback. CI pending.

## Verified checkpoint
- Exact revision bea66c434983ce961d3149b1ad50013e0b5a930e, host run 47542996697/job 145745300745 passed: 1555 total, 1551 passed, 0 failed, 4 skipped; font audit 4 tests and Amiri pinned coverage passed. Android retry with obsolete tools removed passed SDK setup and reached host regression (47543151696), no APK yet.
- Exact localization candidate add778cff3f09d72aaf8e8f6f8cfb18fd225fb15: host 47543229788, iOS 47543229749, Android 47543229827; all pending/in progress when recorded. Resume by inspecting these runs and earlier active jobs, not restarting. No physical flash, other repository edits, or verified native Arabic firmware.

## Locale and Android toolchain checkpoint
- add778cff3f09d72aaf8e8f6f8cfb18fd225fb15: host run 47543229788/job 145746423618 passed 1558 total, 1554 passed, 0 failed, 4 skipped. Font audit passed. Android 47543229827 passed host tests but NativeScript doctor rejected SDK emulator configuration; install official emulator and add PATH, retain doctor validation. iOS 47543229749 reached Kotlin native build, not complete.
- New candidate: independent persistent ar/en settings-label preference in Customization; 31 additional settings labels, plain and standard custom enum/toggle/text row rendering. Original navigation IDs untouched. English works with Amiri; Arabic still uses Amiri availability gate, other fonts fall back to English. Choice names and modal values, whole app, native positioning and physical display remain incomplete. New host tests pending.

- Exact candidate a7fcc3e497725bac7c1618a3d9ae404cdce3f9a2: 48 mapped settings labels total; host 47543941843, iOS 47543941976, Android 47543941856. Earlier exact candidate iOS 47543229749 completed Kotlin native build and is preparing NativeScript; no IPA confirmed. Resume by inspecting exact run results. All writes only to this repository.

## Enum localization and build remediation
- Run 47543941843 completed successfully (language preference candidate); 1560 total, 1556 passed, 0 failed, 4 skipped; pinned Amiri audit passed. Android 47543941856 failed because official emulator's QEMU lacked libpulse.so.0; install runner host libraries before SDK checks, not bypass doctor. iOS prior runs still compiling/preparing at checkpoint.
- Add 47 known enum display-value translations and opt-in localization callbacks scoped to settings tree, including modal title and right-aligned translated option display. Preserve enum storage and selection identity, unknown values and English fallback. No claim of full application translation, native Arabic glyph positioning or firmware modification. CI pending.

- Exact candidate 22515942911e99354377fc8595b8eef781473028: host 47544232467, iOS 47544232480, Android 47544232506. All newly launched, not verified. Before advancing, inspect actual results. The previous iOS 47543941976 is building Kotlin; earlier 47543229749 preparing NativeScript. Android last known issue libpulse dependency; do not claim repaired until its new workflow passes. No modifications outside this repository.

## Contextual width and native raster candidate
- Run 47544232467 passed 1561 total, 1557 passed, 0 failed, 4 skipped; font audit passed. iOS run 47543229749 produced unsigned IPA artifact 15943155766 (38,816,621 byte ZIP), native simulator tests still in progress when observed. Android 47544232506 passed setup and reached APK build; no APK claim.
- New candidate: opt-in contextual span-width wrapping on logical Arabic Amiri UI text, preserves existing pre-shaped/LTR behavior and cluster boundaries; two-cluster lookahead for ligature contraction. Add host tests and independent macOS Core Text production renderer test producing five PGM rasters plus JSON (ink, dimensions, deterministic, marks differ). Native diagnostic does not validate actual deferred glyph placement, Android raster or optics; no firmware edit or flash. CI pending.

- iOS 47543229749 now completed successfully including native simulator/device compilation. Exact candidate 57fc518bbe4d332d00b8424bd143296db2c664b4: Arabic Faceclaw Android qualification: 47544997909; Arabic Faceclaw iOS qualification: 47544997874; Arabic native raster qualification: 47544997806; Import and qualify Arabic Faceclaw: 47544997801. Native raster run listed. No later run qualified yet. Earlier Android 47544232506 building APK, iOS 47544232480 building device app. Resume from actual CI results.

## Qualified packages and native UI candidate
- Host 47544997801 passed 1563 tests total, 1559 passed, 0 failed, 4 skipped. Both builds at 22515942911e99354377fc8595b8eef781473028 succeeded: iOS 47544232480 artifact 15943142505 SHA256 81263cb563ef09497be5a8cf01538213865a70ed2d6e1e6a9a6522712244eaa9; Android 47544232506 artifact 15943397385 SHA256 244c6c791c615efe84abfbb36799e21eaac03b02e70b77696a06e75f5ed8ffc8. Both packaged pinned Amiri and license.
- Native diagnostic 47544997806 failed compiling because FaceclawKit is iOS-only. Build dedicated monochrome diagnostic mode, reject color glyphs in that mode (production unchanged). Add Core Text logical-line packet with signed baseline offset and exact ink comparison to preview renderer; integrate bounded cached bitmap path for logical Amiri iOS UI only, retain legacy glyph fallback for Android, presentation forms, unsupported/color text, old bridge, malformed packet. No Android contextual integration, teleprompter visual run change, physical optics or native firmware claim. CI pending.

- Exact iOS logical-line candidate 3d056fba41a4138b873e8321448a49f6ffb60ac9 runs: host 47546020233, iOS 47546020262, Android 47546020207, monochrome Core Text 47546020208. Added direct TtfFont integration regression for cache sharing, logical input and presentation-form fallback. Prior contextual-wrap Android 47544997909 succeeded. New integration test requires fresh CI; no physical testing.
