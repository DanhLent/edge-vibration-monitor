# Git workflow and ownership

Repository: [DanhLent/edge-vibration-monitor](https://github.com/DanhLent/edge-vibration-monitor).
Danh (`@DanhLent`) maintains the repository. Nhat is `@GreeenyB` and Dat is `@nguyenngac214`.

| Lead | Owned functionality | Reviewer |
| --- | --- | --- |
| Danh | Backend, MQTT, dashboard, governance; backend/MQTT tests | Dat |
| Nhat | ML/FFT, generated model.h/model.c, parity and ML tests | Danh; Dat for C integration |
| Dat | Acquisition, simulation, wiring, Wokwi; firmware tests | Nhat |
| All affected leads | MQTT/API/C contract changes | Every affected lead |

Ownership assigns a lead, not an exclusive editing permission. Changes across a boundary require
that lead's review. The firmware directory belongs to Dat except generated model artifacts owned
by Nhat. Put model CODEOWNERS rules after the general firmware rule because the last match wins.

## Pull requests and reviews

Main requires pull requests, an up-to-date branch, passing `Baseline checks` and `Conventional commits`,
and resolved review conversations. It accepts standard merge commits. Branch protection blocks force
pushes and deletion of main.

Keep one lead per path in CODEOWNERS. Request review from the relevant leads in the table.
After both teammates have write access, verify the CODEOWNERS entries and require one non-author
approval. Code owner approval is optional while each path has one lead.

## Branches and commits

Start short-lived topic branches from updated main. Update an existing branch with `git fetch origin`
and `git merge origin/main` to preserve published history. Use a separate checkout when working
concurrently. GitHub deletes finished topic branches after merging.

Keep teammate reference drafts local until the responsible member can review, adapt, and commit
their work. Each member manages their own remote branches.

Conventional Commits: `type(scope): summary`. Types: feat, fix, docs, test, refactor, perf, build,
ci, chore, revert. Recommended scopes: repo, backend, mqtt, dashboard, firmware, wokwi, ml, fft,
docs, tests. Use `!` plus a BREAKING CHANGE body when needed. CI checks authored non-merge
commit subjects and PR titles. Examples: `fix(mqtt): preserve mode across old windows`,
`feat(ml): export depth-three baseline tree`, `test(firmware): cover mode-change boundaries`.

Configure your own repository-local Git name and a verified GitHub email or account noreply address.
Never impersonate another member, backdate contributions, or add co-author credit without real work.
The bootstrap records Danh's TH4 provenance and AI assistance; later contributions belong to their
actual human authors. Each member must explain and modify their submitted work during oral assessment.

## Shared documents and artifacts

Record verified progress in `STATE.md` and AI assistance in the member logs under `docs/ai/`.
Put subsystem details in the owning specification and use the README for entry points and verified results.

Track source, cleared-output notebooks, safe dataset manifests, small CSV measurements, and final
PDF/slide evidence under `deliverables/`. Keep scratch output under ignored `artifacts/`. Publish
large demo videos as release assets. Do not commit the full course workbook, raw/derived official
TH5 records, credentials, databases, environments, or toolchain/build caches. Review staged contents
and notebook outputs before pushing. Dataset metadata must not embed private records.

## Reproduce checks

Use Python 3.12, Node 22, Arduino CLI 1.6.0, ESP32 core 4.0.0, PubSubClient 2.8.0, and ArduinoJson 7.4.3.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.lock
bash scripts/setup_arduino.sh arduino-cli
.venv/bin/python -m unittest discover -s tests -p 'test_*.py' -v
node scripts/check_dashboard.js
.venv/bin/python scripts/check_firmware.py --cli arduino-cli
.venv/bin/python scripts/check_commits.py --base origin/main
```

The setup script writes only project-local `.tools/`. Host protocol tests use its ArduinoJson headers;
set `ARDUINOJSON_INCLUDE` if you install the library elsewhere. Original-workbook verification is
optional on public clones; scoped-document/routing/AGENTS line-limit checks always run.

Run the separate ML suite with the environment and commands in the [ML guide](../ml/README.md).
