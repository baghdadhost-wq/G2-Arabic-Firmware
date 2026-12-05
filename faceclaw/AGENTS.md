# Faceclaw Extended development rules

- Read MASTER_REQUIREMENTS.md, TASK_INDEX.md, task-state.json, PROGRESS.md and HANDOFF.md before changes. Inspect current code, git status and CI; do not overwrite prior work. Keep upstream GPL license, attribution and behavior.
- Work on one eligible task at a time, small commits, test before reporting success. Record test commands, actual results, commit and run URL; distinguish host tests, native compilation, unsigned builds and physical validation. Never mark a task verified based on a queued run.
- G2-Virtual-Lab is a separate simulator; no changes there unless a simulator task requires them. Pin cross-repo revisions. No FFS code copied. No external source, firmware, secrets, device logs or private captures in public artifacts.
- Default original behavior; new risky features opt-in with capability/version gating, failure rollback and explicit reconnect. Do not bypass stock auth, firmware compatibility, ACK or safety checks. No automatic flash. Do not claim display blanking is panel power-off. No actual firmware flash without separate informed user approval and documented recovery.
- Preserve Android and iOS, G1/iO compatibility. Test existing suites and extensions; fix harnesses without suppressing assertions. Build unsigned artifact separately from signing; never request or commit private certificates. Do not publish releases or firmware automatically.
- Update task-state.json, PROGRESS and HANDOFF after each change. Stop at real blockers, document exact prerequisites and resume first eligible task.
