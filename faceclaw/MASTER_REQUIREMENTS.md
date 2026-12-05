# Master requirements
Goal: extend Faceclaw for Even G2, especially iPhone/iPad, Arabic and Slides. Existing Faceclaw functionality stays intact.

1. Foundation: preserve upstream GPL, separate repository, reproducible pinned builds, full original regression suite and extension tests, explicit progress and rollback.
2. iOS: native Kotlin/Native and app compilation; unsigned IPA artifact (not installable until signed); optional user-controlled signing later; Android regression.
3. Arabic: examine existing RTL/shaping, mixed text/numerals/punctuation, correct glyph order, wrap and pixel sizing; native and bitmap fallback validated, no unsupported stock text claim.
4. Display: left/right/both content routing with verified firmware capability, independent visible presentation, bounded restore, ACK/error/reconnect; depth, brightness, layout. No claim of electrical power control without measurements.
5. Slides: private presenter content, audience independent, offline Arabic, full vs text modes, documented transport and explicit privacy boundary.
6. Capture: explicit full/crop companion PNG, lock guard, no background collection; physical lens capture separately verified. Screen recording only if implemented and tested.
7. Local apps: independently specified catalog, bounded code/state/ABI, isolated lifecycle, paired results, failure recovery; native execution only after evidence. Existing phone-based apps remain.
8. Audio/voice/RPC: explicit consent, secure local transport, no raw microphone logs by default, stop control; no generic remote execution.
9. Firmware: pinned lawful inputs, integrity, stock recovery qualification, battery/thermal/optical tests, manual confirmation. Never flash from CI.
10. Acceptance: all existing tests, new regression tests, actual native build, signed install (when available), physical checks separately recorded. No percentages without defined metrics.
