# G2 Arabic Firmware
Independent Arabic-first Faceclaw experimental firmware and companion for Even Realities G2. Original GPL-3.0 license and credits retained in faceclaw/. Other repositories are read-only references.
## Current evaluation candidate
**G2Arabic/4 — offline qualified, not approved for physical flashing.**
Exact firmware source 161b1780df609dcb70ec953327be1e5b5107a130; candidate SHA256 1b428b309b872e77dcb23a95ff97c91262ca8dc3578e7bf6e713cf887ba13881. Base stock 2.3.0.24 only, not the user's 2.4.0.24 backup. See [firmware lock](firmware/experiment-4-lock.json), [acceptance state](firmware/acceptance-state.json), [offline candidate manifest](firmware/offline-rc.json), [final gate](firmware/BATCH_FIVE.md).
- [Firmware CI](https://github.com/baghdadhost-wq/G2-Arabic-Firmware/actions/runs/47557044729): exact ARM renderer/wire/sequence, stress, bounded startup and modeled OTA passed.
- [App offline integration](https://github.com/baghdadhost-wq/G2-Arabic-Firmware/actions/runs/47558123458): exact app-generated fixture passed with pinned firmware parser. Existing live compatibility unchanged.
- [Android debug APK](https://github.com/baghdadhost-wq/G2-Arabic-Firmware/actions/runs/47558123511/artifacts/15949086601), [unsigned iOS IPA](https://github.com/baghdadhost-wq/G2-Arabic-Firmware/actions/runs/47558123492/artifacts/15949855082): experimental phone artifacts, not approved for connection or flashing. Original archive retention applies.
## Source pins
Faceclaw Extended 35821573380445408b1bd51b4cb47ddf9a6a0ae5; original Faceclaw 9d8d25092fed24c700c5b55da09f3251a8a2090e; g2flash f6fdd42389563af9954c4e5321cdeaa02d9ff286.
The reference integration-lock.json concerns original Faceclaw/45 patch compatibility, not the independently built /4 experiment. Do not substitute it for the experiment lock.
## Limitations
No full boot, actual dual-lens output, physical inter-arm synchronization, physical interrupted-write recovery, complete localization or approved live /4 companion transport. No vendor binary artifacts, signing keys, private data or automatic physical flashing. See HANDOFF.md and BATCH_FIVE.md. All work stays in this repository.
