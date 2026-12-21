# Project Log — aristech

Chronological operational logbook for the aristech project. Complements `git log` (per-commit detail) and `CHANGELOG.md` (published versions) with the human context — reviews, decisions, deferred work — that those two cannot capture.

One entry per merged PR, tag, release, or significant decision. Entries are appended in chronological order (oldest first).

---

## 2026-05-19

First entry. Retroactive audit scope: repo inception through PR #1 merge.

- **PR #1 merged** (`f5cc31c`) — `refactor: Clean Architecture migration + packaging + repo cleanup`. Branch `refactor/clean-architecture`, 97 files changed (+1622 / -963), merged 04:38 CEST. Complete refactor of the legacy flat layout into a Clean Architecture src-layout with PEP 621 packaging, strict quality tooling, and an 80 MB repo slim-down. Delivered in 11 commits over a single overnight session, then 3 review-cycle passes before merge.

  - **Legacy cleanup** (`cf5556a`) — removed 23 empty scaffolding stubs (`src/coil_gun_control.py`, `src/hornet_detection.py`, `src/modules/*`) and broken tests inherited from the original flat layout.
  - **src-layout adoption** (`26f7fa2`) — moved `src/model_training/` under `src/aristech/training/`, extracted shared `distribute_files()` helper between `distribute_images.py` and `distribute_videos.py`, reorganised tests into `tests/unit/`, `tests/integration/`, `tests/e2e/`.
  - **Domain and application layers** (`6f0607b`) — introduced frozen-dataclass entities (`Species`, `Detection`, `Target`, `Media`, `Geometry`), 8 `Protocol` ports (`VideoSource`, `AudioSource`, `HornetDetector`, `SoundClassifier`, `DistanceSensor`, `Actuator`, `Notifier`, `Clock`), the `DetectHornetVisual` use case, and the `aristech` CLI entry point (composition root). 7 unit tests added, all green in under 0.1 s with no hardware required.
  - **Packaging modernisation** (`f4531c7`) — replaced `setup.py` with `pyproject.toml` (PEP 621), added `ruff`, `mypy --strict`, `pre-commit`, `Makefile`, and GitHub Actions CI workflow.
  - **Repo slim-down** (`9b01216`) — removed ~80 MB of tracked binaries: two duplicated model files (`hornet_recognition_model.h5`, `model.keras`, ~40 MB each) and the obsolete `update_requirements.py`. Working tree dropped from ~80 MB to 504 KB. Note: `.git/` still holds the blobs and stays around 61 MB until the `git filter-repo` procedure documented in `docs/MAINTENANCE.md` is executed.
  - **Documentation alignment** (`6c3455d`) — rewrote `README.md`, `docs/INSTALL.md`, `docs/architecture.md` to match the new layout; added `docs/MAINTENANCE.md` with the post-merge `git filter-repo` procedure.
  - **Final cleanup** (`b9304d9`) — dropped a dangling `tests/utils/__init__.py` left over from the legacy test tree.

- **Review cycle** — three corrective passes on PR #1 before merge:
  - `d65e37c` — critical findings: tightened `pyproject.toml` metadata, fixed argument handling in `DetectHornetVisual`, hardened CLI entry point, expanded use case test coverage.
  - `388c607` — polish findings: `.env.example` placeholders, CI workflow tweak, markdownlint config tightening, `distribute_videos.py` clarification, added `tests/e2e/README.md` and package marker.
  - `43e2b60` — fixed French accent regressions in the four package-level docstrings (`application`, `infrastructure`, `interface`, `training`).

- **Decisions**:
  - `clean-architecture-adoption` — adopted Bob Martin's Clean Architecture with src-layout and `Protocol` ports (DIP). Rejected alternative: keep the flat `src/<module>.py` layout. Rationale: the legacy layout coupled hardware concerns (GPIO, OpenCV, audio capture) directly to detection logic, blocking unit testing without hardware. Ports let the domain and use cases run in pure Python with fakes.
  - `packaging-pep621` — moved from `setup.py` to `pyproject.toml`. Rejected alternative: `setup.cfg`. Rationale: PEP 621 is now the canonical static metadata format; aligns with the `ruff` / `mypy` ecosystem which reads `pyproject.toml` natively.
  - `models-out-of-tree` — `.h5` / `.keras` model artefacts removed from version control. Redistribution channel **not yet chosen** (candidates: GitHub Releases, HuggingFace Hub, S3). Decision deferred until the next training pipeline run produces a canonical artefact to publish.
  - `neutralize-target-deferred` — the `NeutralizeTarget` use case is intentionally not implemented. It is gated on three open product questions: lethality (coil-gun vs non-lethal vs alert-only), multi-modal fusion (vision AND audio concordant vs either-or), and fail-safe default (`dry-run` by default, live fire behind explicit flag). See the "Open decisions" section of `docs/architecture.md` (currently authored in French under the heading "Décisions ouvertes", which is also the live anchor).

- **Deferred technical debt** (post-merge, not yet executed):
  - Run `git filter-repo` per `docs/MAINTENANCE.md` to purge the model blobs from history (expected `.git/` reduction: 61 MB → ~1 MB). History-rewriting operation; requires coordination with any other collaborator or clone of the repository before execution.
  - Regenerate `requirements.txt` on the deployment platform via `make lock`. The current lockfile was produced on Linux with CUDA-specific wheels and is not portable.
  - Delete the local `refactor/clean-architecture` branch and run `git remote prune origin` per the global post-merge cleanup workflow.

- **Layer status after PR #1**:
  - `domain/` — populated, frozen dataclasses, no I/O.
  - `application/` — 8 ports defined, 1 use case (`DetectHornetVisual`) implemented. `DetectHornetAudio` and a multi-modal `DetectHornet` are not yet started.
  - `infrastructure/` — empty (`__init__.py` only). No concrete adapter wired yet (OpenCV, Keras inference, GPIO, audio capture, MQTT notifier).
  - `interface/cli/` — minimal `aristech` entry point in place; not yet wired to real adapters.

- **PR #2 merged** (`2a5f5a7`) — `docs: initialize PROJECT_LOG.md with retrospective entry for PR #1`. Branch `docs/project-log-init`, single file added (+43 lines), squash-merged at 13:37 UTC. Bootstraps this logbook with the retroactive audit entry above.

  - **Review cycle** — single Copilot pass on the original PR branch raised two Should-Have findings, both addressed in a follow-up commit before merge (intermediate PR-branch SHAs are not durable after squash-merge; see the PR conversation at <https://github.com/benoit-bremaud/aristech/pull/2> for the inline review threads):
    - English-only consistency: the reference to `docs/architecture.md` mentioned the French heading `Décisions ouvertes`; reframed in English while keeping the French anchor visible to preserve the link target (the heading itself stays in French until `docs/architecture.md` is translated).
    - Durability of phrasing: replaced the local-perspective wording "outside this machine" with "any other collaborator or clone of the repository" so the guidance reads correctly from any environment.
  - Copilot's second pass on the corrected branch returned no further comments.

- **Project tracking** — GitHub Project `aristech` #57 created (node `PVT_kwHOB8rwIc4BYKoi`). PR #2 attached. Future aristech PRs and issues should be routed here.

- **PR #4 merged** (`76e74ab`) — `docs(research): inaugural state-of-the-art survey for hornet detection and deterrence`. Branch `research/state-of-the-art-detection`, 3 files added/changed, +770 lines, squash-merged at 18:25 UTC. First formal literature review of the project, covering five axes (Kaggle, GitHub, academic + HuggingFace, auto-aim turret prior art, French/EU legal framework). Adds `docs/research/state-of-the-art.md` (narrative survey) and `docs/research/references.md` (centralised bibliography), and disables markdownlint rule `MD060` (table column alignment) to allow variable-content tables.

  - **Review cycle** — single Copilot pass raised five Should-Have findings, all addressed in a follow-up commit before merge (see PR conversation at <https://github.com/benoit-bremaud/aristech/pull/4>): stale `pending` status header; AI/process attribution (`Agent #5`) leaked into the narrative; missing cross-link between the two new documents; `Code rural et de la pêche maritime` cited without a Légifrance URL; bibliography conventions claiming columns the actual sections do not honour. Each fix replied to inline with the corrective commit SHA. Codex did not auto-review this PR (unlike PR #3).

- **Decisions**:
  - `neutralize-target-non-lethal-water-jet` — **closes one of the three open product questions from PR #1's `neutralize-target-deferred`** (lethality). Direction validated: non-lethal water-jet deterrent. Rejected alternatives: coil-gun (lethal — unacceptable under L411-1 risk of harming non-target species) and alert-only (insufficient to protect the colony during sustained attacks). Documented as decided in `docs/architecture.md` by this same PR. The two remaining questions stay open: multi-modal fusion (vision-only vs vision-and-audio confirm), and fail-safe default policy (`dry-run` vs live). They will be locked in dedicated PRs once a first prototype produces evidence on kinematics and false-positive rates.
  - `legal-floor-hard-architectural-guard` — the survey identified that harming a protected pollinator is criminal under **Art. L411-1 + L415-3 Code de l'environnement** (up to 3 years prison + 150 000 € fine, 7 years + 750 000 € en bande organisée). The "never spray a bee" requirement is therefore not just ethics but a binding criminal-law constraint. Architectural consequence: the species classifier must default to _abstain → do not act_ on low confidence, and a geometric "no-spray" exclusion zone around the hive landing board must be enforced independently of the classifier.
  - `multimodal-vision-plus-audio-as-niche` — the survey found **no published fusion baseline** for V. velutina detection. Hall et al. 2025 reports 98.7% accuracy on hovering acoustic signature alone, complementary to vision. Architectural target retained: always-on acoustic wake-up signal trigger the vision pipeline only when an acoustic candidate is detected. Saves energy, robust to occlusion, exploits an open scientific niche.

- **Open research debt** — six second-priority axes identified by the survey, not yet investigated: behavioural biology of V. velutina at the hive entrance (A), hive geometry and ergonomy (B), hardware BOM and energy autonomy (C), real-world deterrent efficacy and habituation (D), environmental robustness (E), FMEA (F). Plus strategic axes: commercial competitors, funding sources, patent landscape, field partners, own-corpus annotation. Each will be tackled in dedicated PRs as the project progresses.

- **PR #6 merged** (`9daf5a5`) — `docs(research): prototype foundations on biology, geometry, BOM`. Branch `research/prototype-foundations`, 2 files added/modified, +835 lines, squash-merged at 20:55 UTC. Closes the three Priority-1 axes (A, B, C) identified by PR #4, plus a focused synthesis of Éric Darrouzet's body of work on the French side.

  - **Added** `docs/research/prototype-foundations.md` (729 lines): four sections of applied engineering inputs — A. Behavioural biology at the hive entrance (predation cycle, diel/seasonal/weather pattern, flight kinematics, visual discrimination, colony stress response, deterrent efficacy); A.bis. Synthesis of Éric Darrouzet (IRBI / Université de Tours) — 11 peer-reviewed papers 2015-2024, books, talks, operational positions on selective trapping / spring queens / harps / acoustic / nest localisation; B. Hive geometry and sensor mounting (Dadant 10 cadres dominant FR, FOV/lens sizing, mounting strategies, IP65 enclosure, calibration flow); C. Hardware BOM and energy autonomy (Pi 5 + Hailo-8L AI HAT+ recommended, Pi HQ + 6 mm lens, MG996R + PCA9685 v1 servos, VL53L5CX ToF, SPH0645 mic, 12 V diaphragm pump fluid path, 100 W panel + 100 Ah LiFePO4 solar stack).
  - **Extended** `docs/research/references.md` with four new sections (13-16) centralising every new source.
  - **Review cycle** — single Codex pass raised two P1 findings, both addressed in `a624c94` before merge (see PR conversation at <https://github.com/benoit-bremaud/aristech/pull/6>): daily Wh totals were internally inconsistent (143 / 179 Wh actual vs the stated 180 / 215; sizing arithmetic propagated); Total BOM table understated versus documented per-component minima (rebuilt: v1 perception+actuation without solar 447-500 EUR vs stated 360; v1 autonomous with solar 787-880 EUR vs stated 720). Copilot did not auto-review this PR.

- **Decisions** (informed by PR #6, formal lock-in in this entry):
  - `strike-rate-baseline` — adopted **2.4% overall predation success at hive entrance, density-dependent peak around ~8 simultaneous hornets** ([Robinet/Darrouzet 2023, Sci. Reports][lpr6-1]) as the engineering "miss-reduction" baseline. Aristech's deterrent efficacy will be measured as percentage drop in successful strikes when active vs the same colony without it.
  - `selectivity-floor-vs-harp-benchmark` — adopted **> 90% V. velutina in catch, < 2% non-target** ([Thiéry & Darrouzet 2023, Entomologia Generalis][lpr6-2]) as the published selectivity bar. Aristech's vision classifier must meet or exceed this without making contact with any insect.
  - `camera-lens-v1` — Pi HQ Camera (IMX477) + 6 mm M12 wide lens, 30° downward tilt, ~80 cm in front of the planche d'envol. Hornet projects to ~47 px at 1 m, comfortably above the YOLO recall floor (30 px). Reconciles the geometry vs BOM survey divergence (wide FOV wins over telephoto because the hovering volume must be observed, not just the impact zone).
  - `compute-platform-v1` — Raspberry Pi 5 8GB + AI HAT+ Hailo-8L (13 TOPS NPU). Best perf/€/W; Jetson Orin Nano wins on raw FPS but doubles power draw and halves the solar budget.
  - `aristech-positioning-vs-harp` — non-lethal, non-contact **complement** to the electric harp (Darrouzet's published benchmark), not a competitor. Value proposition: zero non-target kill, no carcass disposal, no daily maintenance. Side-by-side validation against a harp on the same rucher is the planned protocol.

[lpr6-1]: https://pmc.ncbi.nlm.nih.gov/articles/PMC10049882/
[lpr6-2]: https://www.schweizerbart.de/papers/entomologia/detail/43/103168/

- **In-house first-publication opportunities** — four open biological measurements that no peer-reviewed paper has produced, all directly available from aristech's annotated video + audio corpus: hover distance / height in front of the planche, strike rate per minute per hornet, hover jitter / turn radius / reaction latency, V. velutina wingbeat fundamental frequency. Each would be a publishable contribution. Decision on annotation pipeline (LabelStudio / CVAT / Roboflow Annotate) deferred to a dedicated PR.

- **Documentation tooling** — `aristech-research-navigation` skill added at `~/.claude/skills/aristech-research-navigation/SKILL.md` (outside the repo, machine-local). Acts as the authoring rules and doc map for the three-document research discipline (SOTA + foundations + bibliography). `docs/INDEX.md` added in the same follow-up PR as this log entry — entry-point map for every doc in the repo.

---

## 2026-05-20

State-of-the-art audit session (codename: audit-2026-05-20). Closed the two PRs left open from the previous day and ran the full merge gate on each (CI green + automated review posted + every comment addressed inline + explicit owner approval before merge).

- **PR #7 merged** (`2837afb`) — `docs: add docs/INDEX.md and log PR #6 in PROJECT_LOG.md`. Branch `docs/index-and-log-pr-6`, squash-merged. Adds `docs/INDEX.md` (documentation entry-point map) plus the PR #6 log entry above.

  - **Review cycle** — two automated review passes. The first raised one P2: the INDEX Reports section linked to `coverage_report.txt` / `coverage.xml`, which do not exist — fixed on the branch before merge by repointing to the artefacts actually present in `docs/reports/`. The second pass posted five comments; four addressed in one commit (list `docs/README.md` and narrow the "every document" claim to "key documents"; mark the empty `docs/usage.md` as a placeholder; replace the French "tranché" with "decided" for English-only consistency; relax the one-sentence-per-row maintenance rule to allow the existing "Authority on …" qualifier). The fifth — a claimed line-count drift on `prototype-foundations.md` — was declined after verifying the count matched the file; exact line counts are noted as brittle and avoided in future entries.

- **PR #8 merged** (`23d8ed4`) — `docs: reframe README + CONTRIBUTING for private R&D, add PR template`. Branch `docs/p1-public-presentation` (the "public" in the branch name is a misnomer kept from before the private re-scoping; content is explicitly private-framed). Squash-merged. Reframes `README.md` and `docs/CONTRIBUTING.md` from open-source contributor recruitment to a private solo-maintainer R&D project, repairs the broken `CONTRIBUTING.md` (the MIT licence text had been pasted into the middle of the contribution steps), and adds `.github/PULL_REQUEST_TEMPLATE.md`.

  - **Review cycle** — the automated review flagged that `README.md` and `CONTRIBUTING.md` linked to `docs/INDEX.md` while that file did not yet exist on the branch; resolved by merging `main` into the branch once PR #7 had landed INDEX.md (dependency ordering, no content change). A second pass posted two comments, both addressed: capitalise "Aristech" as a proper noun in the positioning prose (lowercase `aristech` retained for package / CLI identifiers such as `python -m aristech`); add an inline caveat to the cleanup snippet that `git branch -d` may report a branch as unmerged after a squash-merge (use `-D` if needed).

- **Audit findings (not yet actioned)** — the session's repo audit surfaced quick-win debt for a follow-up PR: empty placeholders (`docs/usage.md` is 0 lines; both `docs/reports/*.pdf` are 0 bytes) and missing domain unit tests (the `geometry`, `species`, `target`, `media` entities have no test module — only `detection` does). Larger items stay explicitly deferred: the empty `infrastructure/` layer (first vision adapter is a foundation-sized chunk), the `git filter-repo` history purge of the model blobs (still ~61 MB in `.git/`), and UML diagrams — held until the open product decisions (multi-modal fusion, fail-safe default) stabilise the scope enough for diagrams to be worth drawing.

- **PR #9 merged** (`471b326`) — `docs: log PR #7 and #8 closure in PROJECT_LOG.md`. Branch `docs/log-pr-7-8`, squash-merged. Adds the two PR #7 / #8 entries above.

  - **Review cycle** — automated review posted two comments, both addressed before merge (see PR conversation at <https://github.com/benoit-bremaud/aristech/pull/9>): the draft entry named the review tools, breaking the agent-agnostic log rule — redacted to generic wording ("automated review"); and an exact line-count claim was flagged as brittle — the figure was dropped, exact counts avoided in future entries.

- **PR #10 merged** (`11cc61a`) — `chore: clear empty doc placeholders and add domain entity tests`. Branch `chore/quick-wins-cleanup`, squash-merged. Closes two of the quick-win audit findings above: removes three empty placeholders (`docs/usage.md` and the two 0-byte `docs/reports/*.pdf`) with their `docs/INDEX.md` rows and `docs/README.md` references; adds unit tests for the `geometry`, `species`, `target`, and `media` domain entities (previously only `detection` was covered). 33 unit tests pass; ruff clean. Verified locally in a venv before push.

  - **Review cycle** — automated review posted no comments.

---

## 2026-05-21

Audit session continued past midnight: closed the planning and hygiene work opened the day before.

- **PR #11 merged** (`804b864`) — `docs: add v1 requirements and detection-first roadmap`. Branch `docs/v1-requirements-and-roadmap`, squash-merged. The project's first written plan, produced from a needs-first brainstorming session: `docs/requirements.md` (vision, scope, functional / non-functional needs, hard constraints, detection decisions with rationale) and `docs/ROADMAP.md` (the detection staircase M0–M6, each step with sub-tasks and an explicit gate), plus a Planning section in `docs/INDEX.md`. Method: Dependency Inversion applied at project level — needs are the stable high-level policy; the stack (board, sensors, model) is a downstream detail that conforms to them.

  - **Decisions** (detection v1): wrap the VespAI baseline first, fine-tune on own data later; vision first, audio later; three classes (velutina / bee / other); detection output = 2D bbox + species + confidence (the `Detection` entity), 3D distance deferred; fixed camera over the flight volume; operating point = ~100% precision on bee (legal floor) with relaxed hornet recall + abstention by default. v1 scope = detection + alert (no actuator); alert kept provisional.
  - **Review cycle** — automated review posted four comments, all addressed before merge (see PR conversation at <https://github.com/benoit-bremaud/aristech/pull/11>): a wrong PR reference for the non-lethal decision (decided in PR #4, not #5) was corrected and pointed at `docs/architecture.md`; three English-consistency fixes (replaced French terms in the otherwise-English docs).

- **PR #12 merged** (`1681c3f`) — `fix: repair .gitignore patterns neutralised by inline comments`. Branch `chore/fix-gitignore`, squash-merged. An audit finding turned out to be larger than expected: nearly every `.gitignore` pattern carried a trailing inline comment, which Git treats literally (it only honours `#` at line start), so the patterns were inert — `__pycache__/`, `*.egg-info/`, build artefacts, `data/**`, and **notably `.env`** were not ignored (a latent secret-leak risk, now closed). Moved every comment to its own line, fixed two stray negation (`!`) bugs, and removed a few duplicates.

  - **Review cycle** — automated review posted one P2: the directory-level ignores (`data/foo/`) made the `!.../.gitkeep` re-includes ineffective, because Git will not re-include a file beneath an ignored parent directory. Fixed before merge (see PR conversation at <https://github.com/benoit-bremaud/aristech/pull/12>) by ignoring content (`data/**` + `!data/**/` + `!data/**/.gitkeep`) so Git still descends and the markers survive at any depth, including for newly added files. Verified with `git check-ignore --no-index`.

- **Project tracking** — the detection plan in `docs/ROADMAP.md` was mirrored as a GitHub **Epic #19** (v1 Detection — vision) with five native sub-issues **M0–M4 (#14–#18)** on Project #57. Each sub-issue carries the milestone's sub-tasks and gate.

- **PR #20 merged** (`2336ddd`) — `docs(requirements): record M0 VespAI findings (classes, licence)`. Branch `docs/m0-vespai-findings`, squash-merged. Closes **#14 (M0)**. The VespAI feasibility spike: the model is usable for v1 (detects _V. velutina_ + _V. crabro_, weights provided, F1 ≥ 0.99, Pi-4 deployable), with two plan adjustments — its output classes are **only velutina + crabro (no bee class)**, so the bee is handled as a negative and an explicit bee class is deferred to the M5 fine-tune; and its **CC BY-NC-SA** licence is accepted for non-commercial v1 only (a permissively-licensed model is needed before any product). `requirements.md` revised and the research SOTA doc aligned.

  - **Review cycle** — automated review posted three comments, all addressed before merge (see PR conversation at <https://github.com/benoit-bremaud/aristech/pull/20>): clarified that _V. crabro_ is a non-target, reworded the operating point in v1 (alert, no actuator) terms, and aligned the SOTA doc on VespAI's actual classes.

- **PR #21 merged** (`34ec9b3`) — `docs(research): M1 data-inventory findings`. Branch `docs/m1-data-inventory`, squash-merged. Part of **#15 (M1)**. Recorded that vespCV's training dataset is not shared (code + a pretrained YOLOv11s model only) and that a Roboflow Universe set labels three classes including the bee (~118 images; exact URL + licence still `to-verify`) — the most direct seed for the deferred explicit-bee class (M5). The "run VespAI on a batch" half of M1 was then completed in an isolated spike (the model confirmed: two output classes, high-confidence _V. velutina_ detection, distinguishes the two hornet species), closing **#15**.

  - **Review cycle** — automated review posted one comment, addressed before merge (see PR conversation at <https://github.com/benoit-bremaud/aristech/pull/21>): made the GPL-3.0 copyleft wording precise and consistent between the repo table and the synthesis.

- **PR #22 merged** (`aba2e28`) — `feat(vision): VespAI detection adapters wired into DetectHornetVisual`. Branch `feat/m2-vision-adapters`, squash-merged. Closes **#16 (M2)**. The first real infrastructure code: `OpenCVVideoSource` + `VespAIDetector` + `LoggingNotifier` wired into the `DetectHornetVisual` use case via the CLI composition root — **aristech now detects hornets end-to-end** (verified: 60 _V. velutina_ threats logged on a clip). Heavy dependencies were reorganised into optional extras (`vision` / `audio` / `training` / `connectivity`); the core install is now light. VespAI weights (CC BY-NC-SA) are loaded from a supplied path, never bundled; torch / YOLOv5 (BSD / AGPL) are wrapped at runtime, not vendored.

  - **Decisions** — `torch` moved to an optional `vision` extra rather than a base dependency, realising the project's DIP / Clean-Architecture decision (infrastructure is an interchangeable detail); the bee stays a negative in v1 (confirmed by the model's two output classes).
  - **Review cycle** — two automated review passes posted seven comments total, all addressed before merge (see PR conversation at <https://github.com/benoit-bremaud/aristech/pull/22>): a `--confidence` out-of-range crash, a too-narrow logging fallback, an ambiguous camera-index/path heuristic, missing `--weights` / `--yolov5-dir` path validation, a non-thread-safe `torch.load` monkeypatch (now lock-guarded), a security warning on `weights_only=False` pickle loading, and a misleading "threat" log label (now neutral with a `threat=<bool>` field).

---

## 2026-05-22

- **PR #23 merged** (`71850ce`) — `docs: log PR #20-#22 (M0/M1/M2 milestones) in PROJECT_LOG.md`. Branch `docs/log-pr-20-to-22`, squash-merged. Logbook catch-up for the M0/M1/M2 milestones plus the Epic #19 tracking note above.

  - **Review cycle** — automated review posted one comment, addressed before merge (see PR conversation at <https://github.com/benoit-bremaud/aristech/pull/23>): mirror the `to-verify` qualifier on the Roboflow set, so the log does not overstate dataset certainty.

- **PR #24 merged** (`6bf9469`) — `feat(evaluation): detection metrics harness`. Branch `feat/m3-eval-harness`, squash-merged. Part of **#17 (M3)** — the **code half**. Adds `aristech.evaluation`: a pure metrics harness — IoU, greedy confidence-ordered location-based matching of predictions to ground truth, per-class precision / recall / F1, and a confusion matrix (with a `background` label for false positives and misses), plus threshold validation. No I/O, no torch → unit-tested in CI, including the legal-floor case (a bee location predicted as a hornet counts as a _V. velutina_ false positive). The **dataset half** of M3 (an annotated test set + a runner producing the per-class report on a frozen set — the gate) stays open on **#17**, pending a Roboflow download or own footage.

  - **Review cycle** — two automated review passes posted four comments total, all addressed before merge (see PR conversation at <https://github.com/benoit-bremaud/aristech/pull/24>): validate the IoU / confidence thresholds and fail fast (which also closed an IoU=0 matching loophole), add `slots=True` to `EvaluationReport`, and annotate the test helpers.

- **PR #25 merged** (`9183075`) — `docs: log PR #23-#24 (M3 code half) in PROJECT_LOG.md`. Branch `docs/log-pr-24`, squash-merged. Logbook catch-up for PR #23 and the M3 code half (#24).

  - **Review cycle** — automated review posted one comment, addressed before merge (see PR conversation at <https://github.com/benoit-bremaud/aristech/pull/25>): give the PR #23 entry its full title and a nested Review-cycle bullet, consistent with the other entries.

- **PR #26 merged** (`930c676`) — `docs(requirements): adopt observability/health model over per-detection alerts`. Branch `docs/observability-health-decision`, squash-merged. Reframes notifications for an autonomous, unattended, outdoor device, in `requirements.md` and `ROADMAP.md`.

  - **Decisions** — `observability-over-alerts` — three distinct signal types: **detections → structured local log** (statistics + the data flywheel, never pushed); **heartbeat** (periodic liveness ping; liveness judged by its _absence_ via a server-side watchdog — a dead man's switch); **faults → push notification** only when something is wrong, and only for faults the device can both detect and deliver (connectivity loss is surfaced by the watchdog instead). Rejected the earlier provisional "alert" defaults (Telegram push of aggregated detections) as the wrong model — "no per-detection notification". v1 scope = detection + logging; the heartbeat / fault-alerting / watchdog are implemented with the embedded deployment (M6).
  - **Review cycle** — three comments across two automated review passes, all addressed before merge (see PR conversation at <https://github.com/benoit-bremaud/aristech/pull/26>): a v1-vs-M6 scope contradiction, a leftover deterrence fragment on the health requirement, and the connectivity-loss-can't-self-push nuance.

- **PR #27 merged** (`b6c1f70`) — `docs: log PR #25-#26 (observability/health decision) in PROJECT_LOG.md`. Branch `docs/log-pr-25-26`, squash-merged. Logbook catch-up for PR #25 and the observability/health decision (PR #26). One review comment (a verb-agreement fix) addressed before merge (see PR conversation at <https://github.com/benoit-bremaud/aristech/pull/27>).

- **PR #28 merged** (`b10e853`) — `feat(evaluation): YOLO label reader`. Branch `feat/m3-yolo-label-reader`, squash-merged. Part of **#17 (M3)** — the dataset plumbing. Adds `aristech.evaluation.parse_yolo_labels`: a pure parser turning normalised YOLO label lines (`<class_id> <cx> <cy> <w> <h>`) into pixel-space domain `Annotation`s (configurable class-id → `Species` map, unknown ids → `UNKNOWN`), ready to feed `evaluate`. Malformed lines / out-of-range values / non-positive image size raise `ValueError` with line context. Unit-tested in CI. The full runner (walk a dataset, run VespAI, evaluate → report) still stays open on **#17**, deferred until the real dataset layout is known.

  - **Review cycle** — automated review posted one comment, addressed before merge (see PR conversation at <https://github.com/benoit-bremaud/aristech/pull/28>): wrap the numeric `int()`/`float()` parse failures so a non-numeric field raises a `ValueError` naming the offending line, consistent with the other validation branches.

- **PR #29 merged** (`bba1ac6`) — `docs: log PR #27-#28 (YOLO label reader) in PROJECT_LOG.md`. Branch `docs/log-pr-28`, squash-merged. Logbook catch-up for PR #27 and the YOLO label reader (PR #28). One review comment (disambiguate PR refs) addressed before merge (see PR conversation at <https://github.com/benoit-bremaud/aristech/pull/29>).

- **PR #30 merged** (`7726714`) — `docs: product strategy from debrief — deterrence D0 gate, v1 standalone, DIP decoupling`. Branch `docs/product-strategy-from-debrief`, squash-merged. Captures, in `requirements.md` and `ROADMAP.md`, the strategy decided in a product debrief with the owner.

  - **Decisions**:
    - `deterrence-efficacy-objective-90pct` — deterrence efficacy is measured as the **% drop in successful strikes** (a hornet snatching a forager) on an equipped hive vs the same hive without the system, against the published ~2.4% predation-success baseline. Aspirational target **~90%**, explicitly an _objective_, **not** an acceptance gate.
    - `deterrence-hypothesis-unvalidated` — that a non-lethal water jet actually deters _V. velutina_ (it breaks off and leaves rather than habituates) has never been observed and is the project's **risk #1**. A new ROADMAP milestone **D0** (a cheap, manual, seasonal field test) gates it: **no actuator / aiming engineering starts until D0 is positive**; otherwise reorient (another modality, or monitoring-only).
    - `v1-monitoring-standalone-value` — the v1 (detection + structured logging) is a **deployable monitoring deliverable** on its own (hornet-pressure statistics + gold footage for the M5 fine-tune), not just a stepping stone.
    - `detection-deterrence-decoupling-dip` — detection and deterrence are **complementary, decoupled modules** wired only by the detection signal: deterrence depends on the abstractions the detector emits (`Detection` / `Target`) and on the ports, never on the concrete detector (Dependency Inversion). Detection is validated/shipped alone; deterrence plugs into its output later.
  - **Review cycle** — automated review posted two comments, both addressed before merge (see PR conversation at <https://github.com/benoit-bremaud/aristech/pull/30>): reword the D0 break-off / return / habituation criteria into plain grammatical English, and cite the strike-rate baseline to its actual section (§ A) rather than a non-existent anchor.

- **PR #31 merged** (`84ee4a3`) — `docs: log PR #29-#30 (product strategy decisions) in PROJECT_LOG.md`. Branch `docs/log-pr-30`, squash-merged. Logbook catch-up for PR #29 and the product-strategy decisions (PR #30); merged without review comments (see PR conversation at <https://github.com/benoit-bremaud/aristech/pull/31>).

---

## 2026-05-23

- **PR #32 merged** (`dbf3b74`) — `feat(evaluation): dataset runner (M3 — detector × YOLO dataset → report)`. Branch `feat/m3-eval-runner`, squash-merged. Closes **#17 (M3)** — the **dataset half**, completing the milestone. Adds `aristech.evaluation.evaluate_on_dataset`: walks a YOLO-format dataset (Roboflow YOLOv5 layout — `<split>/images` + `<split>/labels`), runs an injected `HornetDetector` per frame, parses the labels as ground truth, and aggregates into one `EvaluationReport` — the one-command, recomputable per-class precision / recall the M3 gate asked for. Both the detector (port) and the image reader are injected (Dependency Inversion); the default reader lazy-imports cv2, so the orchestration is unit-tested with fakes (no torch / cv2 in CI). Exercised end-to-end against a 364-image annotated Roboflow _V. crabro_ / _V. velutina_ set; the formal frozen-set figures are the next deliverable (the M3 gate evidence).

  - **Note** — **#17** had been closed prematurely after the code half (#24); it was reopened so this PR could close it on completion of the runner, keeping the issue trail coherent.
  - **Review cycle** — two automated review passes posted three comments total, all addressed before merge (see PR conversation at <https://github.com/benoit-bremaud/aristech/pull/32>): a missing requested split is now a fail-fast `FileNotFoundError` instead of a silent all-zero report (which would otherwise corrupt a misconfigured run, e.g. default `splits=("test",)` on a `valid`-only dataset); a missing label file now logs a warning before being treated as a negative image (so a truncated export isn't mistaken for legitimately empty images), with a dedicated test; and the samples are now streamed across splits (`itertools.chain.from_iterable`) rather than materialised into a list, since `evaluate` consumes the iterable exactly once — keeping memory flat over large datasets.

- **PR #33 merged** (`2245152`) — `docs: log PR #31-#32 (M3 milestone complete) in PROJECT_LOG.md`. Branch `docs/log-pr-31-32`, squash-merged. Logbook catch-up for PR #31 and the M3-completing dataset runner (PR #32).

  - **Review cycle** — automated review posted one comment, addressed before merge (see PR conversation at <https://github.com/benoit-bremaud/aristech/pull/33>): the new PR #31 entry was missing its PR-conversation URL, restored for traceability consistency with the surrounding entries.

- **PR #34 merged** (`31854c2`) — `docs(deterrent): research biodegradable impact media + D0 multi-arm comparison`. Branch `docs/deterrent-media-hydrogel-research`, squash-merged. Sourced research, triggered by an owner idea to replace the pure-water jet with swelling gel beads, on whether a more **visibly impactful** deterrent medium could be both effective and biodegradable. Extends `state-of-the-art.md` (new "Deterrent media beyond pure water" survey), `prototype-foundations.md` (§ A efficacy-table row + D0 multi-arm comparison grid and protocol notes), `architecture.md` (open decision #5), and `references.md` (§ 9.6, 12 sources).

  - **Decisions**:
    - `deterrent-medium-pure-water-vs-projectile` — the deterrent **modality** (non-lethal jet) is settled (cf. decision #1), but the **medium** is **open, default = pure water**. Research finding: pure water and an **air pulse / vortex** are the only candidates as eco-clean as water; solid projectiles cumulate poor hit-probability on an agile flying target, a lethal-velocity tension with the non-lethal guard, and dispersed waste. The cheap "Orbeez"-type bead (sodium polyacrylate) is **excluded outright** as a non-biodegradable microplastic; calcium-alginate is too fragile (dissolves); starch-SAP and gelatin/PEG pellets are genuinely biodegradable but remain dispersed single-use consumables. Any solid projectile is **hard-blocked** by three guards (legal floor _pure water only_ / leave-no-trace / non-lethal envelope), so it is **not a D0 arm**; the **D0 multi-arm** field test compares only the eco-clean arms (pulsed water vs air pulse). Nothing is committed — the medium is decided later by D0.
  - **Review cycle** — Copilot posted a clean review (0 comments); Codex posted one comment, addressed before merge (see PR conversation at <https://github.com/benoit-bremaud/aristech/pull/34>): the "hard-blocked solid projectile" language contradicted listing a throttled-pellet D0 arm — resolved by putting solid-projectile arms explicitly out of D0 scope in both `architecture.md` and `prototype-foundations.md`, so the protocol is unambiguous.

- **PR #35 merged** (`4713a20`) — `docs: log PR #33-#34 (deterrent media research) in PROJECT_LOG.md`. Branch `docs/log-pr-33-34`, squash-merged. Logbook catch-up for PR #33 and the deterrent-media research (PR #34); merged without review comments (see PR conversation at <https://github.com/benoit-bremaud/aristech/pull/35>).

---

## 2026-05-24

- **PR #36 merged** (`e3ab5d9`) — `feat(evaluation): operating-point selection + explicit abstention policy (M4)`. Branch `feat/m4-operating-point`, squash-merged. Part of **#18 (M4)**. Adds `aristech.evaluation.operating_point` (`threshold_sweep`, `bees_as_target_count`, `select_operating_point`): the operating point is the lowest confidence threshold at which **zero honeybees are classified as the target** (_V. velutina_), maximising hornet recall under that legal-floor zero; it raises when no threshold reaches zero. `collect_samples()` is extracted from the runner so detection runs once at confidence 0 and thresholds are swept downstream. `application/decision.py` adds a `Decision` enum (ACT / ABSTAIN / IGNORE) and a pure `decide()`; a below-threshold target now explicitly abstains. `DetectHornetVisual` routes through `decide()` with unchanged behaviour.

  - **Review cycle** — automated review raised one comment (the detector must run unfiltered during threshold sweeps), handled before merge through the confidence-0 contract of `collect_samples` (see PR conversation at <https://github.com/benoit-bremaud/aristech/pull/36>).

---

## 2026-10-15

- **Project resumed after audit** — aristech was paused on 2026-05-24 and audited on 2026-10-15. The owner decided the project follows the full method (design dossier, ADRs, UML, review gates) given its size and complexity. Brick order: close PR #37, security CI baseline, method foundation, live-path double-threshold fix, tests, YAGNI cleanup, docs.

- **Repository made public** — per the owner rule that personal repositories stay public until their first production deployment. Full-history secret scan clean; CI secret detection is still missing and lands with the security CI baseline brick.

- **PR #37 merged** (`b131ad1`) — `chore(scripts): add measure_operating_point for the M4 on-set sweep`. Branch `feat/m4-measure-script`, squash-merged. Part of **#18 (M4)**. Adds `scripts/measure_operating_point.py`: runs VespAI once at confidence 0 over a YOLO dataset, prints the per-threshold curve and the selected legal-floor operating point. Runs locally only (needs the `vision` extra, operator-supplied weights and the annotated set). **#18 stays open**: the on-set measurement and the live-path double-threshold fix are still pending.

  - **Review cycle** — automated review raised one comment, addressed before merge (see PR conversation at <https://github.com/benoit-bremaud/aristech/pull/37>): the class map is now validated after parsing — no `vespa_velutina` id fails fast with exit 2; no `apis_mellifera` id only warns, since bees-as-target is then vacuously 0 and the legal-floor gate is not exercised (the Roboflow set has no bee class). Unit tests added for the parser and both paths.

---

## 2026-10-16

- **PR #39 merged** (`d5ede54`) — `ci(security): add Gitleaks, CodeQL, dependency review, Scorecard and Dependabot`. Branch `ci/security-baseline`, squash-merged. Security CI baseline brick of the post-audit plan, closing the last open item of the public-release checklist (CI secret detection). Adds one workflow per tool: Gitleaks (full history, blocking, SARIF), CodeQL Python (`security-extended`), dependency review on PRs (fails on high/critical), OSSF Scorecard (main + weekly), plus Dependabot weekly grouped updates for `pip` and `github-actions`. All actions pinned by SHA, least-privilege job permissions; `ci.yml` unchanged. Repository settings enabled alongside: secret scanning, push protection, Dependabot security updates.
  - **Decisions** — Gitleaks via its official action rather than a pinned CLI (weighted matrix 430 vs 420); Scorecard included now rather than deferred (340 vs 310).
  - **Review cycle** — automated reviewers unavailable (out of credit); the owner accepted the local pre-push review report as the review (Must 0, Should 1 handled through the repository settings, Nice 1 filed as #40 — SARIF upload fails on fork PRs). See PR conversation at <https://github.com/benoit-bremaud/aristech/pull/39>.

- **PR #44 merged** (`6c8c208`) — `docs: log PR #39 (security CI baseline) in PROJECT_LOG.md`. Logbook catch-up for PR #39.

- **Dependabot security PRs #41, #42, #43 merged** (`9b95572`, `4254a11`, `007c5f0`) — transitive security bumps of urllib3 (2.2.1 → 2.8.0), werkzeug (3.0.3 → 3.1.9) and fsspec (2024.5.0 → 2026.6.0), CI green. Triage of the backlog opened by the new Dependabot configuration (weighted matrix: merge now 470 vs defer 320 vs group with the pip bump 265).
  - **Deferred** — grouped pip bump #45 fails dependency review (keras 3.12.4, two high advisories, plus major torch / opencv / tensorflow jumps): tracked in #47. Grouped github-actions bump #46 left to the owner (workflow files).

- **PR #51 merged** (`268b1b1`) — `chore(sonar): onboard aristech on the local SonarQube`. Branch `chore/sonarqube-onboarding`, squash-merged. Adds `sonar-project.properties` (key `aristech`, Python 3.10, coverage report, legacy `training/` excluded) and a `make sonar` target (unit-test coverage XML, then the scanner; token read from `SONAR_TOKEN`). First scan of `main`: quality gate passed, coverage 84.3 %, 0 bugs, 0 vulnerabilities, 0 security hotspots, 0 % duplication, 2 code smells (tracked in #50 for the test-hygiene brick).
  - **Decisions** — local scanner rather than a pinned container (weighted matrix 410 vs 400 vs docs-only 335); no CI scan, since hosted runners cannot reach the local instance and the Community Build analyses `main` only.

- **PR #49 merged** (`4a4d162`) — `docs: method foundation — CLAUDE.md, design dossier skeleton, audit report (B1 part 1)`. Branch `docs/b1-foundation`, squash-merged. First of three method-foundation PRs (audit finding M7): project `CLAUDE.md`, the `docs/architecture/` dossier skeleton (specs, diagrams, traceability, gates, reviews) and the `docs/decisions/` ADR index; ships the 2026-10-15 audit report (`docs/architecture/reviews/audit-2026-10-15.md`, original commit cherry-picked); `docs/INDEX.md` marks `architecture.md` as legacy and routes decisions to ADRs.
  - **Decisions** — audit imported by cherry-pick (weighted matrix 470 vs merge 380 vs copy 330); the local pre-push review report is the review for the B1 PRs (415 vs 330).
  - **Review cycle** — local report: Must 2, Should 4, Nice 2, all handled before push except one intentional (dev-env install command). Automated reviewer unavailable (usage limit). See <https://github.com/benoit-bremaud/aristech/pull/49>.

- **PR #52 merged** (`3f347c0`) — `docs(decisions): retroactive ADRs 0001-0008 (B1 part 2)`. Branch `docs/b1-adrs`, squash-merged. Records the eight decisions taken before the ADR practice: Clean Architecture + optional extras, VespAI baseline, legal floor (abstain by default), zero-bee operating point, non-lethal decoupled deterrent gated by D0, observability over alerts, security CI + local SonarQube, adoption of the working method. Scores are reconstructed retroactively and flagged as such; totals recomputed by script (12 addition errors corrected before review, no ranking change). `CLAUDE.md` documents `make sonar`.
  - **Review cycle** — local report: Must 0, Should 3 (2 fixed, 1 deferred to this log entry), Nice 3 fixed. The root `pytest` collection error (audit M1, pre-existing) stays in the test-hygiene brick by owner decision (430 vs 420).

- **PR #53 merged** (`3fd36f7`) — `docs(detection/architecture): add as-built UML deliverables for detection (B1 part 3)`. Branch `docs/b1-uml`, squash-merged. Use-case, sequence (live loop), component and class diagrams of the current detection path, plus the first traceability matrix. The sequence diagram makes the double confidence filter visible: the detector and `decide()` filter at the same threshold, so ABSTAIN never fires live (audit M3) — the input of the next brick (B4).
  - **Review cycle** — local report checked every arrow against the code: Must 2, Should 4, Nice 1, all fixed before push; diagrams render-checked.

- **PR #55 merged** (`8c66fe3`) — `chore(sonar): read the aristech project token file in make sonar`. Branch `chore/sonar-project-token`, squash-merged. `make sonar` reads the project analysis token `project-aristech-local-2026` from `~/.config/sonar-tokens/aristech` (mode 600, outside the repo) and falls back to `SONAR_TOKEN`. The auto-created SonarQube project was private with no grants (invisible in the UI); it is now public on the local instance. Control scan with the project token: analysis successful.
  - **Decisions** — dedicated project token rather than the global analysis token (owner choice).
  - **Review cycle** — local report: no Must/Should; one Nice (reading results needs a user token, out of scope). Automated reviewer unavailable (usage limit).

- **PR #46 merged** (`92ae322`) — `chore(ci): bump the github-actions group with 2 updates`. Dependabot, squash-merged. `actions/checkout` v4 → v7 and `actions/setup-python` v5 → v7 in `ci.yml`; all checks green on the Python 3.10–3.12 matrix.
- **Branch cleanup** — local `docs/audit-2026-10-15` and its detached worktree branch deleted: the audit commit landed on `main` by cherry-pick in #49.
  - **Decisions** — closure plan "merge #46 + delete the audit branches, defer the shell-profile change" (weighted matrix 455 vs everything 395 vs #46 only 385 vs defer all 255).

- **PR #58 merged** (`96bf8d7`) — `fix(cli): separate detector floor from operating threshold so ABSTAIN fires live`. Branch `fix/b4-double-threshold`, squash-merged. Brick B4, audit M3 fixed: new `--detector-floor` (default `min(0.1, --confidence)`, must be `<= --confidence`); the detector runs at the floor and only `decide()` applies the operating threshold, so uncertain *V. velutina* detections now reach ABSTAIN. `Notifier.notify_abstention()` logs them at INFO; `DetectHornetVisual.run()` returns `DetectionRun` counts (threats, abstentions). Dossier: spec `live-abstain`, ADR-0009, sequence + class diagrams, traceability, conception gate signed by the owner before code.
  - **Decisions** — ADR-0009: separate floor flag (440 vs detector at 0.0 410 vs derived floor 370); abstentions through the notifier port (470 vs returned list 370 vs direct logging 300); abstentions logged at INFO (owner choice at the gate).
  - **Review cycle** — local report: Must 1 (run results kept in memory without bound on a live camera → counts), Should 3 fixed, 1 disagree (INFO volume, intentional); Nice items deferred to the test-hygiene brick. CI green. Post-merge SonarQube on `main`: gate OK, coverage 88.5 %.
  - **Issue #18** — kept open by owner decision (470 vs split 430 vs close 240): abstention sub-tasks ticked; the measured zero-bee threshold still waits for an annotated own-data set (M5).
- **PR #60 merged** (`85b0226`) — `test: fix root collection, deselect integration by default, fill test gaps (B3)`. Branch `test/b3-test-hygiene`, squash-merged. Brick B3, audit M1, M2, S5, S7, N3, N4 fixed: root `pytest` collects without tensorflow; `integration`/`e2e` deselected by default (`make test-integration` still selects them); CI and `make sonar` run the default selection, with headless OpenCV so the video-source tests run on every PR; `VespAIDetector` load/detect unit-tested with fake `torch`/`cv2` modules (including the `torch.load` restore on failure); B4 deferred test items done. S6 left to the `training/` removal brick. Dossier: spec `test-hygiene`, conception gate signed by the owner before code.
  - **Decisions** — `importorskip` + default marker deselection (455 vs `collect_ignore` 380 vs deleting the training tests 305); detector tests in this brick with boundary fakes (370 vs deferring to own-data integration 360); headless OpenCV in CI (440 vs local-only 310 vs fake cv2 270).
  - **Review cycle** — local report: Must 0, Should 4 fixed (tautological operating-point invariant, explicit-path deselection documented, `make sonar` aligned with CI, OpenCV tests not run in CI). CI green. Post-merge SonarQube on `main`: gate OK, coverage 96.9 %.
- **PR #62 merged** (`dd03e1b`) — `refactor: remove speculative ports and the legacy Keras training package (B5)`. Branch `refactor/b5-yagni-training-removal`, squash-merged. Brick B5, audit S1, S3, S6 fixed: the five ports without consumer (`Actuator`, `AudioSource`, `Clock`, `DistanceSensor`, `SoundClassifier`) and `Target`, `Point3D`, `AudioSample` deleted; `training/`, `tests/model_training/` and `scripts/train_model.py` deleted; the tensorflow-free `distribute_files` helper moved to `aristech.datasets.distribute` with its tests; `training`, `audio`, `connectivity` extras dropped and `requirements.txt` relocked without tensorflow. Dossier: spec `yagni-training-removal`, ADR-0010 (supersedes the extras list of ADR-0001), UML notes, conception gate signed by the owner before code.
  - **Decisions** — ADR-0010: move `distribute_files` (370 vs delete 360 vs keep a reduced `training/` 310); delete the extras without adapter (470 vs keep 250). Merge rule (owner, 2026-10-16): local checks all green authorise the merge; external automated reviewers no longer count.
  - **Review cycle** — local report: Must 0, Should 2 fixed (stale `models/README.md`, removed extras still listed in `architecture.md`), Nice 3 (1 fixed, 2 deferred to B6), `pandas` kept on purpose (YOLOv5 results). Integration selection fails identically on `main` (needs `.env` and data). CI green. Post-merge SonarQube on `main`: gate OK, coverage 92.6 %.
- **PR #66 merged** (`1f721da`) — `chore: drop the Sphinx stub and clean repository tooling (B6a)`. Branch `chore/b6a-repo-hygiene`, squash-merged. Brick B6a, audit S9, S10, S11, S12, S14, S15 fixed: Sphinx stub, `docs` extra and `sphinx` removed (lock relocked, removals only); duplicated `docs/LICENSE.md` deleted; `make lint` runs `ruff format --check` like CI; PR template allows sober AI attribution; `.env.example` lists only the variables the code reads; pre-commit hooks updated and ruff hooks scoped to `src/` and `tests/`. Dossier: spec and gate `repo-hygiene` (signed by the owner before code), ADR-0011.
  - **Decisions** — B6 split in three PRs (450 vs two PRs 350 vs one PR 230); `docs/architecture.md` becomes a short as-built overview pointing to the dossier (445 vs delete 345 vs full rewrite 265), done in B6b; ADR-0011: delete the Sphinx stub (475 vs make it work 300 vs keep it marked 320), lint parity in `make lint` (500 vs CONTRIBUTING only 250). Dependabot relock (torch, pillow) becomes a dedicated brick B7 after B6 (440 vs inside B6a 255).
  - **Review cycle** — local report: Must 0, Should 1 fixed (ruff hooks scoped like CI), Nice 1 deferred to B6b (English pass). CI green. Post-merge SonarQube on `main`: gate OK, coverage 96.4 %.
- **PR #69 merged** (`c871147`) — `docs: rewrite architecture.md as-built and move the docs to English (B6b)`. Branch `docs/b6b-architecture-english`, squash-merged. Brick B6b, audit S2 and the English rule: `docs/architecture.md` becomes a one-page as-built overview pointing to the design dossier and ADRs; `Target` / `NeutralizeTarget` leave ROADMAP and requirements; the 2024 `BOM.md` / `DIY_INSTRUCTIONS.md` are deleted in favour of `prototype-foundations.md` § B, § C; README, CONTRIBUTING, INSTALL, MAINTENANCE and the `models` / `tests/e2e` READMEs are in English and match the current state. Dossier: spec and gate `docs-freshness-english`, signed by the owner before writing.
  - **Decisions** — BOM/DIY: delete and point to the research foundations (485 vs rewrite 380 vs translate 180); French in `docs/research/` stays as verbatim citation (470 vs translate 290).
  - **Review cycle** — local report: Must 0, Should fixed while translating (stale port count, "empty adapters", private-repository claim, solar/LoRaWAN settings, external reviewers named in CONTRIBUTING), Nice deferred to B6c (French in code and project files). CI green. Post-merge SonarQube on `main`: gate OK, coverage 96.4 %.
- **PR #71 merged** (`bb5a237`) — `docs: document the public API and move code text to English (B6c)`. Branch `docs/b6c-docstrings-english`, squash-merged, closes #65. Brick B6c, audit S8 and the English rule: public docstring coverage of `src/aristech` 84/84 (was 35/84), including the ports, `is_hornet` vs `is_threat` and the metrics zero-division convention; comments, CLI help, log messages, scripts, `pyproject.toml`, `Makefile` and `config/` in English; `config/config.yaml` keeps only the `app` section the CLI reads. Dossier: spec and gate `docstrings-english-code`, signed by the owner before code. Closes brick B6 and the audit plan B0–B6.
  - **Decisions** — docstring scope: whole public API and modules at ≥ 90 % (440 vs audit list only 360 vs public and private 300); `scripts/` included in the English pass (470 vs 360).
  - **Review cycle** — local report: Must 0, Should 2 fixed (dead 2024 sections in `config.yaml`, operating-point script pointing to an unread config key), Nice 1 pre-existing (default logging file handler needs `logs/`). CI green. Post-merge SonarQube on `main`: gate OK, coverage 96.4 %.
- **PR #73 merged** (`09c3673`) — `chore(deps): raise vision extra security floors and relock (B7)`. Branch `chore/b7-dependabot-relock`, squash-merged. Brick B7: the 32 open Dependabot alerts on `requirements.txt` (1 critical, 13 high, 13 medium, 5 low) are closed; 0 open after merge. torch 2.3.0 → 2.14.1 (critical `torch.load` RCE), Pillow 10.3.0 → 12.3.0 (`<12` cap lifted), jinja2 3.1.6, filelock 4.1.0, python-dotenv 1.2.4; torchvision 0.29.1 added to the lock. Dossier: spec and gate `dependabot-relock` signed by the owner before the change, ADR-0012.
  - **Decisions** — ADR-0012: security floors while keeping `numpy<2` and `opencv-python<5` (435 vs minimum torch/Pillow only 385 vs everything to latest 365).
  - **Review cycle** — local report: Must 0, Should 0, Nice 1 (the YOLOv5 commit pinned by VespAI needs `setuptools<81` for `pkg_resources`; to document in `INSTALL.md`). Real-weights check: VespAI `yolov5s-all-data.pt` on 12 example frames gives byte-identical detections on torch 2.3.0 and 2.14.1; integration test green. CI green. Post-merge SonarQube on `main`: gate OK, coverage 92.7 % (scan venv without `cv2`, OpenCV tests skipped; no code change).
- **PR #76 merged** (`060f242`) — `docs: complete the B7 dossier (spec scenarios, traceability, VespAI install)`. Owner rule of 2026-10-16: the design dossier holds the same bar as V-SEA, complete against its templates on every brick. Self-audit of B7: spec `dependabot-relock` gains actors, main and alternative scenarios and its outcome; the traceability matrix links UC1 to ADR-0012 and the relock spec; `docs/INSTALL.md` documents where the VespAI weights and the pinned YOLOv5 commit come from, `setuptools<81` (Nice from the B7 review, now closed) and the trusted `weights_only=False` load. CI green.
- **PR #78 merged** (`6bb89f1`) — `ci(deps): hold numpy 2 and opencv-python 5 majors in Dependabot (ADR-0012)`. B7 follow-up: `.github/dependabot.yml` ignores `version-update:semver-major` for `numpy` and `opencv-python`, so the weekly pip group no longer contradicts ADR-0012; every other update keeps flowing. Dependabot PR #75 (numpy 2.2.6, opencv-python 5.0.0.93, pandas, PyYAML, setuptools) closed with a pointer to ADR-0012. Dossier: spec and gate `dependabot-major-holds` (owner-signed), review report, traceability note.
  - **Risk accepted** — a security fix that exists only in the next major gets no Dependabot PR; the alert stays visible and triggers a new ADR.
- **PR #81 merged** (`0adb0df`) — `docs: record the needs re-targeting brainstorm (ADR-0013 to ADR-0016)`. Branch `docs/needs-retarget-2026-10`, squash-merged. Needs brainstorm held after the audit plan B0–B7, before any M3/M5 feature work, one MCDA-scored question at a time. Dossier: record `reviews/needs-brainstorm-2026-10-16.md` (Q1–Q12), ADR-0013 to ADR-0016, Proposed specs `attack-alert`, `own-vision-model`, `capture-rig`, `acoustic-feasibility`, `deterrence-field-test`, `product/` use-case (UC6–UC10) and data-flow diagrams, traceability, `requirements.md`, `ROADMAP.md` re-targeted plan.
  - **Decisions** — product goal = monitoring + one aggregated attack alert per episode (ADR-0013, supersedes 0006; 445 vs monitoring only 440 vs automatic deterrence 305); ACT (zero-bee) and COUNT (high-precision) operating points (ADR-0014, supersedes 0004; 425 vs single threshold 410); own vision model on a permissively licensed pre-trained base, VespAI kept as baseline (ADR-0015, supersedes 0002; 410 vs fine-tune VespAI 300); synchronised audio recorded first, role decided at gate A0, audio only reinforces abstention (ADR-0016; 455 vs design fusion now 350); deterrence unchanged, D0 protocol written (455 vs freeze 395); capture rig first, ready by July 2027 (440 vs model first 285); C1 = fixed watchtower on a stake, solar on its own stake sized from measured consumption (440 vs rotating 360° 215); continuous audio + buffered video around motion (360 vs continuous 340 vs motion-only 335); next brick C1 with the M3 report interleaved (420 vs M3 first 365). Captive *V. velutina* kept as a complementary lab source (reference wingbeat signatures, robustness map, enclosure deterrence pre-test), never in the frozen test set.
  - **Review cycle** — local report: Must 0, Should 9 fixed (stale single-threshold and "never pushed" wording, roadmap key risk, traceability rows, alert timing). Several MCDA totals and sensitivity figures stated during the session were wrong; all were recomputed by script, corrected and disclosed in the record — no ranking at the validated weights changed, but Q1, Q2, Q10 and Q12 flip under plausible weight shifts. CI green.

## 2026-10-19

- **PR #83 merged** (`89a75a8`) — `docs: C1 capture-rig dossier (spec, UML, ADR-0017, signed gate)`. Branch `docs/c1-capture-rig-dossier`, squash-merged. Brick C1 conception: spec `capture-rig` refined (actors, A1–A6, AC1–AC9 with verification; 10 s RAM ring, 5 s pre/post-roll, daylight audio 48 kHz FLAC), UML `diagrams/capture-rig/` (use-case, sequence, component, state), ADR-0017, gate `capture-rig` signed by the owner on 2026-10-19 before any code.
  - **Decisions** — ADR-0017, MCDA computed by `docs/decisions/mcda/adr_0017_capture_rig_hardware.py`: Raspberry Pi 5 8 GB (400 vs Pi 4 350 vs Zero 2 W 305 vs Jetson 265); Camera Module 3 (400 vs HQ + 6 mm 355; flips to HQ if pixels or low light weigh more); 2 × ICS-43434 on one I²S bus (425 vs SPH0645 395 vs USB audio 330); NVMe 1 TB on M.2 HAT+ (410 vs USB SSD 395; flips if simplicity weighs 25); PVC watchtower enclosure. BOM ≈ 345 € (estimates, to confirm at order).
  - **Review cycle** — local report: Must 0, Should 1 fixed (MCDA script failed lint). External review: disk rotation now also runs after audio segments; the Degraded state follows the daylight window. Claimed EOL of the ICS-43434 not verified, tracked in #84 before ordering. CI green.
- **PR #86 merged** (`bac603d`) — `feat(capture): C1 recording code — daylight audio + motion clips on one clock`. Branch `feat/c1-recording-code`, squash-merged, after the signed gate `capture-rig`. Domain `RigState`, `SegmentMetadata`, `daylight_window` (sunrise equation, no network); ports `Clock`, `CameraRecorder`, `AudioRecorder`, `SegmentStore`, each with a real adapter and a hand-written fake; use case `RecordCampaign.tick()` (10-min audio segments, motion clips with 5 s pre/post-roll and a 5-min cap, oldest-first rotation below 10 % free, FAULT below 2 % or on any adapter error, DEGRADED on a missing input); adapters behind the new `capture` extra (Picamera2 with a pre-roll ring and 10 Hz lores motion thread, sounddevice + soundfile 24-bit FLAC through a writer thread, file store with JSON sidecars, system clock ntp / rtc / unsynced); CLI `aristech-record`; INSTALL section for the Pi 5.
  - **Review cycle** — local report: Must 2 fixed (stalled audio stream never reopened; one adapter error ended the recorder), Should 5 fixed (disk I/O in the audio callback, stale clip after camera loss, `missing_inputs` snapshot, orphan segments never rotated, full-disk rescans), 1 deferred (a camera freezing without raising is not detected). External review, 5 fixed: frame rate through controls, clip closed only after the ring has flushed, motion at 10 Hz instead of per tick, segments being written excluded from rotation, audio write errors surfaced by `healthy()`. 163 unit tests, coverage 95 %. CI green.
  - **Open** — field ACs (AC1 clap sync, AC2 7 days, AC6 ruler, AC9 power) wait for the hardware; ICS-43434 lifecycle to verify before ordering (#84).
- **PR #89 merged** (`013eb4c`) — `fix(capture): date audio segments from the samples written (local QA)`. First local QA of `aristech-record` on a laptop (report `docs/architecture/qa/2026-10-19-c1-recorder-laptop.md`): FLAC 48 kHz / 2 ch / 24-bit, complete sidecars, DEGRADED without camera, clean stop — but audio sidecars started ~0.5 s before the first sample (stream start-up), breaking AC1. `AudioRecorder.stop_segment()` now returns the UTC times of the first and last sample, stamped in the input callback; re-run: file vs sidecar −1.9 ms. External review caught that a duration anchored on the tick time could still drift; fixed by the sample-stamped span. 164 unit tests, CI green. Camera path still untested without the Pi.
- **PR #92 merged** (`71c1224`) — `fix(capture): drop dead noqa markers flagged by Sonar S7632`. The SonarQube gate on `main` was red (4 new violations, S7632) on the `# noqa: BLE001 — <reason>` comments of the capture adapters. `BLE` is not selected in ruff, so the seven markers suppressed nothing; they are now plain comments, no behaviour change. Gate re-run on `main`: OK (0 new violations, new-code coverage 97.5 %). CI green.
- **PR #91 merged** (`9f919fc`) — `feat(evaluation): reproducible M3 VespAI baseline report`. Branch `research/m3-vespai-baseline`, squash-merged, after the signed gate `m3-report` (spec AC1–AC6). `make m3-report` (`scripts/vespai_baseline_report.py`) recomputes VespAI per-class precision / recall / F1 from the M3 harness with one detector pass; the report `docs/research/m3-vespai-baseline.md` records the numbers, the dataset (Roboflow `hornet-behavior` "[Original] Vespa crabro and Vespa Velutina" v1, CC BY 4.0, 364 images, train 255 / valid 73 / test 36), the weights provenance (`yolov5s-all-data.pt`, VespAI commit `004f3d8`, SHA-256, CC BY-NC-SA, never committed), YOLOv5 commit `23701ea`, a pinned vision environment and the reproduction steps. Third-party datasets go under the git-ignored `data/external/`.
  - **Result** — IoU ≥ 0.5, all 364 images: at conf ≥ 0.5, _V. velutina_ P 0.186 / R 0.063, _V. crabro_ P 0.084 / R 0.013; at conf ≥ 0.8, _V. velutina_ R 0.007. Three runs, including one in a fresh environment built from the pinned requirements, gave identical tables. VespAI's published F1 ≈ 0.99 does not transfer: ADR-0015 (own model) is reinforced; this is the baseline M5 must beat.
  - **Gap with the 2026-05-23 exploratory figures** — the May measurement gave _V. velutina_ P 0.49 / R 0.10 at conf 0.5 on the same dataset version and weights; its throwaway scripts are gone, so the gap cannot be traced. The committed figures are the reference from now on.
  - **Detector floor** — at confidence floor 0, YOLOv5's CPU NMS exceeded its time limit and could drop boxes; the floor is the lowest reported threshold (0.5), which leaves the tables unchanged except for boxes at exactly 0.500 (YOLOv5 keeps `> conf`, the harness counts `>= threshold`).
  - **Review cycle** — local report: Must 0, Should 6 fixed (Makefile path quoting and interpreter, split check before the detector, missing-path / split / default tests, floor wording). External review, 2 fixed: check out the recorded VespAI commit; install from a pinned requirements file. The merge waited for PR #92, which turned the SonarQube gate on `main` green. CI green; gate OK on the merged code.
  - **Open** — no bee class in this set, so the legal floor (M4) is not exercised by this baseline.
- **PR #96 merged** (`da9f17e`) — `docs(dataset): annotation pipeline dossier — spec, UML, ADR-0018..0022`. Branch `docs/annotation-pipeline-dossier`, squash-merged. Brick "annotation pipeline + first pre-field model" (issue #95), PR 1 of 4: spec `annotation-pipeline` (owner goal: own hornet photo database with four classes — _V. velutina_, _V. crabro_, _Apis mellifera_, other — able to ingest C1 captures; AC1–AC9, A1–A7), UML `diagrams/annotation-pipeline/` (use-case, sequence, class, data-flow), gate signed by the owner on 2026-10-19 before any code.
  - **Decisions** — MCDA computed by `docs/decisions/mcda/adr_0018_0022_annotation_pipeline.py`: ADR-0018 X-AnyLabeling + YOLO txt (455 vs CVAT 415; flips if longevity weighs 30, reversible since the format is the contract); ADR-0019 committed CSV manifest + licence register, pixels git-ignored, allow-list CC BY / CC BY-SA / CC0 / own (435 vs DVC 395; revisit at C1 scale); ADR-0020 frozen test set split by group key, hash-listed, versioned `test-vN`, append-only (460, robust); ADR-0021 Roboflow hornet-behavior + Sledevic bee set (CC BY 4.0) first, then iNaturalist CC BY / CC0 (400 vs 390, staircase); ADR-0022 RF-DETR, Apache-2.0 sizes only (415 vs YOLOX-S 370; ties if Hailo weighs 30, edge model decided at M6).
  - **Review cycle** — local report: Must 0, Should 6 fixed (registry whitelist still to do, duplicate images across groups merge them, UC8 naming, `other` = `Species.UNKNOWN`, public group key as a weaker proxy, Hailo scores marked as estimates). External review, 2 fixed: each frozen version keeps a committed label snapshot so it stays re-scorable; the M5 gate is measured on field rows only. CI green.
  - **Open** — unverified: YOLOX / RT-DETR weights licences, Hailo support for RF-DETR, other Roboflow sets' licences. Next: PR 2 (registry, import, group split, freeze).

## 2026-10-22

- **PR #99 merged** (`12a198b`) — `feat(dataset): licence register, import, group split and frozen test sets`. Branch `feat/dataset-registry-import-split`, squash-merged. Issue #95, PR 2 of 4: stdlib module `aristech.datasets` (licence register with allow-list, YOLO import with explicit class map into a sha256-addressed store, union-find group join, seeded group split stratified on classes, frozen `test-vN` with digest and committed label snapshot), CLI `scripts/dataset.py` (`import`, `split`, `freeze`, exit 2 on refusal), committed `data/registry/` (Roboflow hornet-behavior CC BY 4.0, 364 rows, 19 groups; split seed 0 → 257 / 44 / 63). UML class / sequence / data-flow redrawn as built.
  - **Review cycle** — local report: Must 2 fixed (`split` now enforces every frozen set found in the registry; groups sharing an image are all joined), Should 5 fixed (duplicates inside one import, atomic freeze, snapshot verification, error messages, stricter tests). External review, 3 fixed: licences re-checked on split and freeze, freeze ids restricted to `test-v<N>`, duplicate images with conflicting labels refused. QA on the real export (freeze, re-split, re-freeze and tamper refusals). CI green, quality gate OK (new-code coverage 97.5 %).
  - **Deviation** — Sledevic bee set moved to PR 3 (download needs the owner's Mendeley login), recorded in the gate.
  - **Next** — PR 3: Sledevic + iNaturalist CC BY / CC0 import, annotation, freeze `test-v1`.

## 2026-10-23

- **PR #101 merged** (`04d5647`) — `feat(dataset): Sledevic and iNaturalist import, frozen test-v1`. Branch `feat/95-sledevic-inat-test-v1`, squash-merged. Issue #95, PR 3 of 4.
  - **Sledevic**: 1,453-frame sample of the Sledevic bee set (CC BY 4.0) from 8 landing boards.
    - Fetched through the Mendeley public API with SHA-256 checks; no login was needed after all.
    - One group per board.
  - **iNaturalist**: research-grade CC BY / CC0 photos.
    - Fetched by `scripts/inat_fetch.py` (ADR-0023), with one attribution row per photo and the new group rule `observation`.
    - Boxes pre-annotated zero-shot, then reviewed: 282 of 450 kept (one correct box only).
  - **test-v1 frozen**: 288 images, digest `6d4f5dc5…`. Every class is present in train, validation and test.
  - **Fix**: `split_by_group` sends non-frozen groups to train/validation only once a set is frozen. A re-split had grown test from 288 to 556.
  - **Review cycle**:
    - Local report: Must 1 fixed (attribution rows survive a failed run) and Should 3 fixed (keyset paging, failure tests, split fix).
    - External finding fixed: a URL substring check in a test.
    - A server upgrade enabled new rules on test code. 30 findings were fixed, a cognitive-complexity refactor of `import_yolo_source` was done, and two seeded-shuffle hotspots were reviewed as safe.
    - CI green, quality gate OK (new-code coverage 98.1 %).
  - **Open**:
    - test-v1's bee frames come from a single board.
    - The boxes were not reviewed by a human; a human spot check before training is advised.
    - `scripts/` is not linted by CI.
  - **Next**: PR 4, the first pre-field model.

- **PR #103 merged** (`a178c83`) — `feat(model): first pre-field RF-DETR model scored on test-v1`. Issue #95, PR 4 of 4.
  - **Decisions** (ADR-0024): RF-DETR Small (Apache-2.0; owner choice, tied with Nano at 410/500), scoring through a `RFDETRDetector` adapter and the UC3 harness, and a 30-image owner spot check of the iNaturalist boxes before training (all accepted). Spec AC11, sequence diagram 05.
  - **Code**: `dataset.py export` writes a YOLO view (train / valid / one folder per frozen set, snapshot labels, exit 2 on a frozen-set violation); optional extra `train` (`rfdetr[train]==1.11.2`); `scripts/train_rfdetr.py` and `scripts/prefield_report.py`.
  - **Run**: 32 epochs on a laptop GPU, best epoch 21 (validation mAP 0.557). Weights and pixels stay git-ignored; hashes are in the report.
  - **Results on test-v1 at conf ≥ 0.5**: velutina P 0.571 / R 0.480 (VespAI 0 / 0), crabro 0.885 / 0.719, bees 0.964 / 0.860, other 0.545 / 0.667; no bee predicted as a hornet. At 0.8 velutina recall falls to 0.010. Velutina errors come mostly from the crowded Roboflow apiary frames.
  - **Review cycle**: local report, Must 2 fixed (the export no longer replaces a directory that is not a view; diagram 05 matched to the scripts), Should 9 fixed (missing label, shared file hash, class map from the canonical list, stale-view check in the report, docs and tests). CI dependency review flagged pillow 12.3.0 in the environment record; the record was renamed so it is not read as an install manifest and now warns to upgrade pillow. CI green, quality gate OK (new-code coverage 98.3 %).
  - **Open**: pre-field only, the M5 gate needs field rows (`test-v2`); velutina recall is the first number to improve (more hive-entrance velutina images, larger resolution or Medium size, per-class thresholds); the local training environment still has pillow 12.3.0.

## 2026-10-30

- **PR #113 merged** (`b1d23cb`) — `docs(adr): branching and promotion model (dev, main, staging environment, signed tags)`. Issue #112, prerequisite of the move to a local CI (#111 → #109 → #110, cross-project wave benoit-bremaud/agents-skills#259).
  - **Why first**: the wave deletes the GitHub check workflows, but `ci.yml` is the project's only automated check and no local tier exists yet (no `justfile`, no git hook; a `.pre-commit-config.yaml` is present but was never installed). The owner chose to build the local tiers first, and to settle the branching model before them.
  - **Decisions** (ADR-0025, owner, MCDA by script):
    - Branching: a `dev` integration branch, `main` field-ready, staging as an environment (bench device) deployed from `dev`, signed `v*` tags as the only trigger of GitHub Actions; no `staging` branch. Convention B scored 440, the chosen C 430; the owner weighs contributors and multi-week training experiments higher (owner-weights scenario C 450). Derogation to the cross-project "no `dev`" rule.
    - `dev` is the GitHub default branch (445 vs 300): Dependabot security updates always target the default branch.
    - Squash into `dev`; merge commit only from `dev` into `main`, so the QA-passed SHA reaches `main`; hotfix from `main`, back-merged into `dev` by a merge-commit PR.
  - **Bootstrap** (same day, GitHub settings): `dev` created from `b1d23cb` and made default; rulesets `protect-main` (PR required, merge commit only), `protect-dev` (PR required, squash or merge commit), `protect-release-tags` (`v*` admin-only, signed), all with an admin bypass; Dependabot PRs #106–#108 retargeted to `dev`. No required status check yet: the `gate` status comes with the cross-project attestation tooling.
  - **Review cycle**: local report `docs/architecture/reviews/docs-112-branching-model.md`, Must 0, Should 8 fixed (Mermaid partition edges, default branch, bootstrap order, hotfix back-merge via PR, CONTRIBUTING and gate wording, stale statements tracked for #109/#110). Local checks green on the head SHA (270 tests, coverage 98 %, ruff, mypy, gitleaks); CI green.
  - **Measured for #109** (baseline of the future `just check`): coverage 98 %, gitleaks clean on 148 commits, Semgrep `p/python` 0 findings, zizmor 4 unpinned actions + 3 credential-persistence findings, typos 45 false positives on French words, osv-scanner 4 vulnerable packages in `requirements.txt` (pillow 12.3 → 13.0 major, filelock, certifi, setuptools); estimated `just check` about 35 s.
  - **Next**: #111 fix the vulnerable vision pins, then #109 local CI tiers (lefthook + mise, `.pre-commit-config.yaml` retired), then #110 the workflows: `gitleaks.yml` removed, `ci.yml` reduced or removed, `codeql.yml`, `scorecard.yml` and `dependency-review.yml` kept (owner, cross-project decision 2026-10-30: public repositories keep them).

- **PR #115 merged** (`2ab68b9`) — `fix(deps): require Python 3.11 and bump vulnerable vision pins`. Issue #111, first brick of the local CI wave.
  - **Why**: osv-scanner flagged pillow 12.3.0 (41 advisories, highest 9.8), filelock and setuptools in `requirements.txt`. Every Pillow fix is in 13.0.0, which requires Python ≥ 3.11; Python 3.10 reached end of life on 2026-10-01.
  - **Decision** (ADR-0026, owner, MCDA by script): Python ≥ 3.11 + Pillow 13 (420) over a time-boxed waiver on Pillow 12.3 (380) and per-version markers (290). Pillow `>=13.0,<14`, filelock `>=4.2.1`; lock compiled by `uv pip compile -p 3.11` (`make lock`); ruff `py311` (`datetime.UTC`, `StrEnum` for `Species`, `Split`, `Decision`); CI on 3.11 and 3.12.
  - **Verification**: 270 tests, coverage 98 %, ruff, mypy, gitleaks, osv-scanner (no issues), SonarQube gate passed; real-weights run on a fresh 3.11 venv (Pillow 13.0.0, torch 2.14.1 + CUDA) reproduced `docs/research/prefield-model-test-v1-tables.md` byte for byte. The training venv also needed a newer `typing_extensions` than the lock's 4.12.0 and `setuptools<81` for YOLOv5.
  - Dependabot PR #106 (setuptools 84.1.0) closed as superseded (84.2.1 in the lock).
  - **Next**: #109 local CI tiers (exclude the frozen environment records from osv-scanner, typos config for French), then #110.

- **PR #118 merged** (`10ce28e`) — `ci: add local CI tiers (just check, lefthook pre-push)`. Issue #109, second brick of the local CI wave.
  - **Decision** (ADR-0027, owner, MCDA by script): just + lefthook + mise (470) over the pre-commit framework (325) and hand-written hooks (250); Semgrep with an unreachable rule registry prints a visible warning and goes on (430, over vendored rules 420 and a hard failure 350).
  - **Tiers**: `just fast` on pre-commit (gitleaks staged, ruff, typos, actionlint; under 1 s), commit-msg Conventional Commits check, `just check` on pre-push (ruff, mypy, typos, actionlint, zizmor, wiring test, unit tests with an 80 % floor, Semgrep `p/python`, osv-scanner on `requirements.txt`, gitleaks full history; 15–36 s), `just gate` before merge (check + SonarQube quality gate; 26 s). Toolchain pinned in `mise.toml` / `mise.lock`.
  - **Also**: `.pre-commit-config.yaml` retired; `_typos.toml` for French and author names; every workflow action pinned by SHA with `persist-credentials: false`; Semgrep forced to its posix I/O backend (io_uring failed under the locked-memory limit).
  - **Incident**: the first real pre-push ran the wiring test inside the hook, where `GIT_DIR` points at the repository; its throwaway `git init` set `core.bare=true` in the shared git config. Restored to `false`, index checked clean; the script now clears the `GIT_*` variables.
  - **Next**: #110 — remove `gitleaks.yml`, reduce or remove `ci.yml`, keep `codeql.yml`, `scorecard.yml`, `dependency-review.yml`.

- **PR #120 merged** (`cc979b2`) — `chore(ci): remove dead GitHub workflows (wave 0 bis)`. Issue #110, last brick of the local CI wave (benoit-bremaud/agents-skills#259).
  - **Decision** (ADR-0028, owner, MCDA by script): remove `ci.yml` (400) over reducing it to `just check` (325) or keeping it (190); `gitleaks.yml` removed too. `codeql.yml`, `scorecard.yml` and `dependency-review.yml` kept (public-repository baseline).
  - `just gate` now also runs the unit tests on Python 3.12 (`just test-312`, throwaway uv environment), replacing the CI matrix; 53 s with SonarQube.
  - Merge rule rewritten (CONTRIBUTING step 5, PR template, `CLAUDE.md`): `just gate` green on the head SHA, GitHub security checks green, every comment handled.
  - **Open**: nothing on GitHub proves `just gate` ran until the cross-project `gate` commit status (ADR-0025) lands.

- **PR #123 merged** (`1d60095`) — `chore(deps): bump pandas, pyyaml and codeql-action`. Issue #122, post-wave cleanup.
  - pandas 2.2.2 → 2.3.3 (held below 3), pyyaml 6.0.1 → 6.0.3, `codeql-action` v4.39.0 → v4.39.1; replaces Dependabot #107 and #108, both stuck in conflict after the removal of `gitleaks.yml`. Real-weights report reproduced with pandas 2.3.3 (ADR-0012); `just gate` green.
  - Closed: Dependabot #117 (it edited the frozen environment records, ADR-0026), issues #40 (`gitleaks.yml` removed, ADR-0028) and #47 (keras no longer a dependency, ADR-0010).
  - **Next**: #105 and #50 (small quality leftovers), then the first `dev` → `main` promotion (ADR-0025).

- **PR #125 merged** (`5c0605c`) — `ci: lint and format-check scripts/ in CI`. Issues #105 and #50.
  - `scripts/prepare_directories.py` and `scripts/prepare_images.py` removed (preprocessing of the legacy Keras training, ADR-0010); ruff now covers `scripts/` in `just lint`, the pre-commit hook and the Makefile.
  - SonarQube python:S7517 fixed in `EvaluationReport.all_class_metrics` (open issues 2 → 0).
  - osv-scanner runs with `--no-resolve`: the lock is complete and the transitive resolution (deps.dev) failed twice in a row.
  - **Next**: first `dev` → `main` promotion (ADR-0025), then C1 hardware (#84).

- **PR #128 merged** (`69a8dcf`, merge commit on `main`) — `chore(release): promote dev to main (first promotion)`. Issue #127.
  - First `dev` → `main` promotion under ADR-0025: the eleven commits from PR #113 to PR #126 (branching model, Python 3.11, local CI tiers, removal of the check workflows, dependency bumps, `scripts/` lint).
  - **Verification**: `just gate` on `e7b0a68` (270 tests on 3.11 and 3.12, coverage 97.7 %, SonarQube gate passed, no leaks); CodeQL and dependency review green. The gate stands in for the staging QA pass until the Pi 5 bench exists.
  - No tag yet: the signed `v*` tag is the owner's call.
  - **Next**: C1 hardware — #84 (microphone end of life), then the order list for the bench Pi 5.

## 2026-11-02

- **PR #130 merged** (`59c770e`) — `docs(c1): record ICS-43434 EOL check and microphone fallback`. Issue #84.
  - The ICS-43434 chip is end of life (TDK PCN-000772: last-time buy 2026-06-15, last-time ship 2027-01-15); the Adafruit 6049 breakout is still in stock.
  - ADR-0017 stands (MCDA A 410 / B 330 / C 285): keep the ICS-43434 and order 4 breakouts (2 + 2 spares, +24 €). Fallback for later units: TDK T5848 (I²S, 1.8 V I/O, needs a level shifter); it ranks first only if longevity weighs 35.
  - **Verification**: `just gate` green on `509a3a2` (SonarQube gate passed); CodeQL and dependency review green.
  - **Next**: order list for the bench Pi 5 (separate issue).

- **PR #133 merged** (`a83c1ab`) — `docs(c1): add priced bench Pi 5 hardware order list`. Issue #132.
  - Bill of materials for the bench rig (also the staging device, ADR-0025), every price and stock status read live on 2026-11-02: 666.32 EUR incl. VAT, shipping excluded, against ~369 EUR estimated in ADR-0017 (Pi 5 8 GB 213 EUR, SSD 146 EUR: 2026 memory prices).
  - Storage (MCDA C 390 / B 380 / A 375 / D 345): M.2 HAT+ with a 512 GB 2230 SSD for the bench; 1 TB ranks first only if capacity weighs 35. ADR-0017 stands.
  - Unpriced: RTC battery (out of stock), insect mesh (buy in store). No order placed: the owner orders.
  - **Verification**: `just gate` green (SonarQube gate passed); CodeQL and dependency review green.
  - **Next**: owner orders the bench hardware; #134 (QA checklist).

- **PR #136 merged** (`1886461`) — `chore(qa): add a QA checklist that tracks the test matrix and executed checks`. Issue #134.
  - `docs/architecture/qa/checklist-template.md`, copied to `qa/<date>-<topic>.md` at every QA pass: coverage of the use cases and requirement sections the diff touches, then each planned check run with its evidence (matrix format of the QA pass, plus a `Covers` column).
  - Hooked into pre-merge gate step 5: CONTRIBUTING, PR template, design dossier and review READMEs; first filled checklist on the branch itself.
  - Left open: `docs/requirements.md` has no stable requirement IDs, so coverage rows cite use cases or section names.
  - **Verification**: `just gate` green on `9de1d4f` (SonarQube gate passed); CodeQL and dependency review green.
  - **Next**: owner orders the bench hardware; C1 field acceptance criteria once it arrives.

- **PR #138 merged** (`c3b32ff`) — `feat(evaluation): measure the ACT operating point with margin and false-alert cap`. Issue #18 (M4).
  - ADR-0029 (MCDA C 360 / D 335 / A 330 / B 270; C first in 70 % of weight vectors): the ACT threshold has zero bees as target at its grid point and the one below, at most 2.5 % of target-free images alerting, and is published with the rule-of-three bound. The legal floor is a constraint, not a criterion.
  - RF-DETR Small on test-v1: provisional ACT threshold **0.45** — 0 of 780 bees as target (bound ≤ 0.38 %), 5/238 false-alert images, 86 % of hornet images caught. No bee is read as target at any threshold, so the false-alert cap decides; box precision (0.52) understates image precision (0.90) because of duplicate boxes.
  - The live `--confidence` default is unchanged; the threshold is re-measured on the field set (M5). The COUNT point waits for the `attack-alert` gate.
  - **Verification**: `just gate` green on `69e56ed` (SonarQube gate passed); CodeQL and dependency review green.
  - **Next**: owner orders the bench hardware; C1 field acceptance criteria once it arrives.
- **PR #141 merged** (`ae8b0af`) — `feat(cli): run live detection with the RF-DETR detector at the ACT threshold`. Issue #140 (M6).
  - ADR-0030 (MCDA B 475 / D 385 / C 345 / A 280; B first in 99 % of weight vectors): `--detector {vespai,rfdetr}` with `--checkpoint`; `--confidence` defaults to 0.45 for RF-DETR (ADR-0029) and 0.5 for VespAI; a warning when the checkpoint sha256 is not the measured model. The ADR-0009 floor is unchanged.
  - Every run logs the warm-up, FPS and detect latency p50 / p95, also on failure; ignored species are logged at debug level.
  - Laptop CPU baseline (i9-13900H, 60-frame sample made from test-v1 images): 16–44 FPS, p50 18–37 ms, warm-up 9–17 s; the spread follows machine load (`docs/research/live-fps-laptop-cpu.md`).
  - **Verification**: `just gate` green (295 tests, coverage 97.8 %, SonarQube gate passed); end-to-end `--video` run with the real checkpoint: 16 ACT, 48 ABSTAIN; CodeQL and dependency review green.
  - **Next**: measure on the idle bench Pi 5 once it arrives; `config/logging.yaml` file handler fails without a `logs/` folder (pre-existing).

- **PR #145 merged** (`2d06513`, merge commit on `main`) — `chore(release): promote dev to main (second promotion)`. Issue #144.
  - Second `dev` → `main` promotion under ADR-0025: the eleven commits from PR #129 to PR #142 (C1 microphone EOL check and bench order list, QA checklist, M4 operating point ADR-0029, live RF-DETR detection ADR-0030).
  - **Verification**: `just gate` on `721e14a` (295 tests, coverage 97 %, SonarQube gate passed, no leaks); CodeQL and dependency review green. The gate stands in for the staging QA pass until the Pi 5 bench exists.
  - The documented venv setup (`uv pip install -e . --no-deps pytest …`) misses `pluggy` and `numpy` on a fresh worktree; to fix separately.
  - No tag yet: the signed `v*` tag is the owner's call.
  - **Next**: owner orders the bench hardware; #143 (`logs/` folder).

- **PR #147 merged** (`720a996`) — `fix(logging): create the logs folder before the file handler opens it`. Issue #143.
  - MCDA: create the parent folder of each file handler in the CLI (475) over committing `logs/.gitkeep` (295) or `delay=True` (230); A stays first with simplicity weighted 40.
  - `_ensure_log_dirs` runs before `dictConfig`; the basicConfig fallback is unchanged. A unit test runs the CLI in an empty folder and checks `logs/app.log` (red without the fix).
  - **Verification**: `just gate` green (296 tests, coverage 97.7 %, SonarQube gate passed); QA on a fresh clone: CLI exits 0 and writes `logs/app.log`; CodeQL and dependency review green.
  - **Next**: brick C, COUNT point and attack alert (ADR-0014, spec attack-alert).

- **PR #150 merged** (`be5a83a`) — `feat(alert): measure the COUNT point and raise one attack alert per episode`. Issue #149, ADR-0031.
  - COUNT target: image precision ≥ 0.80 (410) over ≥ 0.85 (400), COUNT = ACT (365) and the ≈ 95 % of ADR-0014 (195, infeasible: max 0.938 at 0.75). Episode rule E1, N hit frames in a sliding window W then cool-down T (415), over first-hit (315) and N consecutive frames (360).
  - RF-DETR Small on test-v1: COUNT **0.15** (image P 0.800, R 0.96) ≤ ACT 0.45; it sits exactly on the target, so re-measure on the field set.
  - Live path: `AttackEpisodeTracker` (N = 3, W = 10 s, T = 60 s, provisional, `config/config.yaml`), two new `Notifier` methods, `--count-confidence`; video files are stamped with video time instead of processing time.
  - **Verification**: `just gate` green (329 tests, coverage 97.86 %, SonarQube gate passed); sample clip from test-v1 images: two bursts 70 s apart → 2 alerts, 40 s apart → 1 alert.
  - **Next**: push channel (M6) for the alert; COUNT and episode values from the field set (M5).

- **PR #153 merged** (`136dca8`) — `feat(alert): send the attack alert on a push channel`. Issue #152, ADR-0032.
  - Channel MCDA: Telegram bot (410) over self-hosted ntfy (395) and email (295); Telegram first in 79 % of weight vectors, ntfy passes it once privacy weighs 35. Pushed content is minimal (time, counts, no image or location).
  - `TelegramNotifier` decorates the log notifier and pushes only episode start and end (AC5); `--push telegram`; token and chat id from the environment only; API URL https (or http on 127.0.0.1 for a stub), parsed so look-alike hosts are refused.
  - A3: a failed push is logged as `FAULT push channel` with the token masked, never raised. A1: bounded in-memory queue replayed as `[delayed]`. Push is synchronous (3-s timeout); a persistent queue and a background sender wait for M6.
  - **Verification**: `just gate` green (339 tests, coverage 96.75 %, SonarQube gate passed); 80-s sample clip with RF-DETR Small against a local Bot API stub: 1 alert + 1 summary; stub down: FAULT logged, run exits 0; CodeQL and dependency review green.
  - **Next**: owner test on a real bot; fault and heartbeat pushes (ADR-0006) can reuse the adapter.

- **PR #156 merged** (`cc34500`, merge commit on `main`) — `chore(release): promote dev to main (third promotion)`. Issue #155.
  - Third `dev` → `main` promotion under ADR-0025: the seven commits from PR #146 to PR #154 (logs folder fix, COUNT point and attack episodes ADR-0031, Telegram push channel ADR-0032).
  - **Verification**: `just gate` on `44fddc9` (341 tests, coverage 98 %, SonarQube gate passed, no leaks); CodeQL and dependency review green. The gate stands in for the staging QA pass until the Pi 5 bench exists.
  - No tag yet: the signed `v*` tag is the owner's call.
  - **Next**: owner test on a real Telegram bot; bench hardware.

- **PR #159 merged** (`172c017`) — `feat(notify): push fault and heartbeat messages on the alert channel`. Issue #158, ADR-0033.
  - MCDA: daily heartbeat (395) over 6 h (380) and hourly (315), C first in 67 % of weight vectors; faults `loop_error` + `source_ended` (440) over loop error only (380) and hardware faults (320); one push per fault kind per hour, muted faults counted (450) over none (360) and a token bucket (315).
  - `HealthMonitor` in `application/health.py` (pure, wall `Clock` injected); `Notifier` gains `notify_heartbeat` and `notify_fault`; the Telegram adapter pushes them through the delayed queue, the fault without exception text. `health` section in `config/config.yaml`. Spec health-push, UC11.
  - Heartbeat ticks per processed frame: a hung or dead unit sends none, so the beekeeper is the dead man's switch until the server watchdog (M6).
  - Known limits: the rate limit is per process (restart delay must be ≥ cool-down); a stream URL ends like a file.
  - **Verification**: `just gate` green (364 tests, coverage 98 %, SonarQube gate passed); pre-push review without Must; checks green.
  - **Next**: owner test on a real Telegram bot (alert, heartbeat, fault); bench hardware.

- **PR #162 merged** (`8f49338`) — `chore(release): prepare v1.0.0-rc.1`. Issue #161.
  - Owner choice (MCDA): release candidate `v1.0.0-rc.1` (425) over no tag yet (365) and stable `v1.0.0` (305); the stable version waits for a test on a real Telegram bot and the QA pass on the bench Pi 5.
  - `pyproject.toml` and `__version__` set to `1.0.0rc1` (PEP 440 form of the tag); `CHANGELOG.md` in Keep a Changelog format; `.github/tag-protection.md` documents the live `protect-release-tags` ruleset.
  - **Verification**: `just gate` green (364 tests, SonarQube gate passed).

- **PR #163 merged** (`a9065b9`) — `docs: reference the v1.0.0-rc.1 release in the dossier`. Issue #161.
  - INDEX, ROADMAP v1 row and CONTRIBUTING release step point to the release candidate and its exit criteria.
  - **Verification**: `just gate` green; markdownlint clean.

## 2026-11-05

- **PR #166 merged** (`c578cf5`) — `fix(cli): log the package version instead of a copy in config.yaml`. Issue #161.
  - Found in review of the promotion PR: the start-up line read `app.version` (`0.1.0`) from `config/config.yaml`. The CLI now logs `aristech.__version__`; the unread `app` section leaves the config; a test pins `__version__` to `pyproject.toml`.
  - Pre-push review: 0 Must, 2 Should and 3 Nice fixed, among them a test that passed only by test order (a logging fixture disabled the `aristech` logger).
  - **Verification**: `just check` green (366 tests, coverage 98 %); `just gate` on the merged SHA `c578cf5` (PR #165); CodeQL and dependency review green.

- **PR #165 merged** (`6ada973`, merge commit on `main`) — `chore(release): promote dev to main (fourth promotion)`. Issue #161.
  - Fourth `dev` → `main` promotion under ADR-0025: the six commits from PR #157 to PR #166 (fault and heartbeat pushes ADR-0033, release preparation, version log fix).
  - **Verification**: `just gate` on `c578cf5` (366 tests, coverage 98 %, SonarQube gate passed, no leaks); CodeQL and dependency review green. The gate stands in for the staging QA pass until the Pi 5 bench exists.

- **Release `v1.0.0-rc.1`** — first release candidate of v1, detection + alert. Issue #161; Epic #19 closed.
  - Signed tag on `6ada973` (SSH signature, verified by GitHub), cut by the owner; GitHub pre-release published from the `CHANGELOG.md` section.
  - The repository had no signing configuration, so `git tag -s` fell back to GPG without a key; it now signs with SSH (local config only; prerequisite added to CONTRIBUTING step 9).
  - **Next**: align the published release notes with the `CHANGELOG.md` section (it gained the #166 fix after publication; owner OK); stable `v1.0.0` after a test on a real Telegram bot and the QA pass on the bench Pi 5; then the M5 preparation brick (pre-trained models and free training GPUs).

- **PR #169 merged** (`db176da`) — `docs(research): survey pre-trained detectors and free training GPUs for M5`. Issue #168.
  - Research note `docs/research/2026-11-05-m5-models-and-free-gpus.md` with an MCDA script. No product-usable pre-trained hornet model was found (Hugging Face Hub and GitHub searches); datasets in use are confirmed and Zenodo 15622033 (CC BY, bees only) is a new candidate.
  - Base detector (MCDA): RF-DETR 400 over YOLOX-S 370, RT-DETR 330, D-FINE/DEIM 320; ADR-0022 stands. The ranking flips when the Hailo path weighs 30. Prerequisite before M5 product training: check the Objects365 terms of the RF-DETR weights. M6 starts by compiling RF-DETR for Hailo-8L on an x86 host; YOLOX-S (`yolox_s_leaky`) is the fallback.
  - Training compute (MCDA): local RTX 4070 450, Kaggle 390, Modal 365, Colab 360. Local by default; Kaggle then Modal only above 8 GB. Cloud training needs an ADR before the first run.
  - Pre-push review: 4 Must, 11 Should and 4 Nice handled; 2 hosted review findings fixed (Objects365 prerequisite, Hailo compile host).
  - **Verification**: `just gate` green on `88b3ad7` (SonarQube gate passed); CodeQL and dependency review green.
  - **Next**: acceptance criteria for the C1 capture rig on the bench Pi 5.

## 2026-11-06

- **PR #172 merged** (`908c667`) — `docs(c1): add acceptance criteria for the C1 rig on the bench Pi 5`. Issue #171.
  - New spec `docs/architecture/specs/bench-acceptance.md`: 20 criteria (BA1–BA20) on capture, recording, detection latency, alert and health push, power and heat, each with a threshold, a procedure and the evidence to keep.
  - Criteria in a new spec (MCDA 435) over a section in capture-rig (340) and spread over four specs (325). Detection latency target on the Pi 5 CPU (MCDA): p95 ≤ 500 ms and ≥ 2 FPS (455) over ≤ 1 s / 1 FPS and ≤ 200 ms / 5 FPS (425 each) and measure only (260), on a clip of at least 5 min; heat limit 75 °C with no throttling flag; supply checked on the since-boot under-voltage bit. `requirements.md` states the latency target as proposed.
  - Follow-ups named in the spec: a service unit that starts the recorder at boot (BA7 and BA10 blocked until then), and a pre-roll possibly shorter than 5 s (motion checked once per second).
  - Pre-push review: 8 Must, 10 Should and 11 Nice handled over two rounds; 1 hosted review finding fixed (minimum clip length for the p95).
  - **Verification**: `just gate` green on `3905aa9` (SonarQube gate passed); CodeQL and dependency review green.
  - **Next**: run the bench pass once the hardware is delivered; follow-ups #173 (recorder service unit) and #174 (pre-roll).

- **PR #176 merged** (`7c45c65`) — `feat(capture): start the recorder at boot and restart it on exit`. Issue #173.
  - `deploy/systemd/aristech-record.service` with its env example (per-rig config in `/etc/aristech/record.env`, outside git): `Restart=always` with no start limit, stop by SIGINT so the open segment is closed, a mount check run outside the sandbox so nothing is written to the SD card without the SSD, and `Wants=mnt-ssd.mount` so a missing SSD is retried rather than fatal; hardened (`ProtectSystem=strict`, writes only under `/mnt/ssd`).
  - Mechanism (MCDA): systemd unit 485 over a container restart policy 290 and cron `@reboot` with a shell loop 285. No ADR (deployment detail); the matrix is in the PR.
  - New deployment diagram `capture-rig/05-deployment.md`; state diagram, spec A5, INSTALL (SSD fstab, `/opt/aristech`, service user, version update), bench BA6–BA13 wording, traceability matrix and gate updated. BA7 and BA10 are no longer blocked.
  - Test parses the unit and runs its `ExecStart` through the real `aristech-record` parser with the example env.
  - Pre-push review: 4 Must, 9 Should and 7 Nice handled over three rounds.
  - **Verification**: `just gate` green on `fb9126f` (370 tests, coverage 97 %, SonarQube gate passed, no leaks); CodeQL green.
  - **Next**: on the bench, check the hardening against libcamera (BA7 journal) and the ~40 s retry with the SSD unplugged (BA10); follow-up #174 (pre-roll).

- **PR #182 merged** (`07bd91f`) — `fix(capture): guarantee 5 s of pre-roll before the first motion frame`. Issue #174.
  - The motion latch is read once per tick and a clip starts on a keyframe, so a 5 s ring could leave under 3 s of pre-roll (AC7, BA5).
  - Fix (MCDA): ring = pre-roll + margin 490 over a faster motion check (10 Hz tick) 275 and trimming the clip start to 5 s 220 (matrix in the plan validated by the owner). `CampaignConfig.pre_roll_margin` 3 s (ring 8 s), sidecar `start_utc` dated from the ring, encoder GOP pinned to 1 s. Budget tick + latch + GOP leaves ≥ 5 s while a tick's work stays under about 0.9 s.
  - Spec, sequence and state diagrams, BA5 wording updated; worst-case unit test with fakes.
  - Pre-push review: 1 Must, 7 Should and 5 Nice handled over two rounds; 1 Should deferred.
  - **Verification**: `just gate` green on `2732c8f` (372 tests, coverage 98 %, SonarQube gate passed, no leaks); CodeQL and dependency review green.
  - **Next**: BA5 on the bench (check the GOP there); follow-ups #178 (clip reopened within one ring), #179 (clip start from the sensor timestamp), #180 (flush the ring on shutdown), #181 (`timedatectl` out of the tick).

- **PR #187 merged** (`8bf5183`) — `fix(capture): keep the end of a clip closed less than one ring before the next opens`. Issue #178.
  - A closed clip keeps receiving frames for one ring (8 s); when the next clip opens sooner (motion back within 8 s, or the 5 min cap), the camera closes the old file at the new clip's start, but its sidecar `end_utc` said the close tick (error up to 7 s).
  - Fix (MCDA): defer the video sidecar (460) over merging the clips plus deferring (430), merging only (345) and delaying the new clip (280, loses the pre-roll); matrix in the plan validated by the owner. The sidecar is written when the ring elapses (end = stop tick), when the next clip opens (end = its start), or on `close()` (end = release − ring, #180); kept through faults with its end and retried on a write error; rotation runs before the retry.
  - Spec, sequence and state diagrams updated; unit tests with fakes for reopen, cap, fault, write error and release.
  - Pre-push review: 1 Must, 2 Should and 8 Nice handled over two rounds; 2 Nice declined; 1 hosted review finding fixed (track the new clip before the old sidecar is written).
  - **Verification**: `just gate` green on `1f08e38` (380 tests, coverage 97 %, SonarQube gate passed, no leaks); CodeQL and dependency review green.
  - **Next**: follow-ups #184 (pending close after a camera loss), #185 (sidecar for a clip abandoned on a fault), #186 (spec says monotonic clock), #180 comment on waiting for the pending close.

- **PR #189 merged** (`827b35e`) — `fix(capture): date a clip from its first frame's sensor timestamp`. Issue #179.
  - A clip's sidecar `start_utc` was tick − ring, but the file starts on the first keyframe old enough to leave the ring, up to one GOP (1 s) later, against AC1 (≤ 33 ms).
  - Fix (MCDA): the camera port's `start_clip` returns the first frame's UTC time (450) over a query method read at sidecar time (385), a callback (350) and keeping tick − ring with a documented bound (325); matrix in the plan validated by the owner with a 0.5 s wait and the old end at the new start, which review changed to 1.2 s and the ring front. The Picamera2 adapter taps the clip output and maps that keyframe's sensor time (CLOCK_BOOTTIME) to UTC, waiting up to 1.2 s; it relies on a private attribute of the picamera2 ring, so a missing attribute or a time outside [tick − ring − one GOP, tick] falls back to tick − ring.
  - The previous clip (#178) ends at the ring front, capped at the new clip's start; the frames up to the new first keyframe are in neither file (gap under one GOP). One wording for the clock rule in the port, the use case and the sequence diagram.
  - Pre-push review: 4 Must, 4 Should and 6 Nice handled over three rounds; 1 hosted review finding fixed (sidecars could overlap inside the one-GOP slack), checked by a fourth round (1 Should and 2 Nice fixed).
  - **Verification**: `just gate` green on `52d35d5` (393 tests, coverage 98 %, SonarQube gate passed, no leaks); CodeQL and dependency review green.
  - **Next**: check the first-frame time on the bench (clap test, AC1); follow-ups #190 (close timer racing a reopen), #191 (frames lost between back-to-back clips).

- **PR #193 merged** (`c4a5d95`) — `fix(capture): flush the ring into the open clip on shutdown`. Issue #180.
  - On shutdown the camera adapter cut the open or pending clip at once and dropped the last ring (8 s); the sidecar dated the end at release − ring.
  - Fix (MCDA): let the encoder stop flush the ring into the attached clip [445/500] over waiting for the pending close timer [370] and the status quo [325]; stable under ±10 on every weight. Upstream `CircularOutput2.stop()` flushes the whole ring into the attached output; `close_output()` drops it.
  - The adapter cancels the pending close (joining it if it is already finishing the file) and releases in three steps (encoder, camera stop, camera close), each logged on failure, so the file is finished even on a dead camera. A clip stopped less than one ring before, with the camera healthy, ends at the release; a clip whose output already closed (ring elapsed, next clip opened, camera lost) keeps its end.
  - Port contract (`healthy()` False after a loss means the camera was released), sequence and state diagrams updated; unit tests with fakes for each case.
  - Pre-push review: 1 Must, 4 Should and 9 Nice handled over four rounds (1 Nice noted as a known limit); 2 hosted review findings: 1 fixed (clip closed by a camera loss, alone or with the audio), 1 kept (release end read slightly before the encoder stop, never over-claims).
  - **Verification**: `just gate` green on `b13e20c` (400 tests, coverage 97 %, SonarQube gate passed, no leaks); CodeQL and dependency review green.
  - **Next**: check the shutdown flush on the bench; follow-ups #184 (pending close after a camera loss), #185 (sidecar for a clip abandoned on a fault), #190 (close timer racing a reopen).

## 2026-12-21

- **PR #208 merged** (`f6d5863`) — `fix(deps): bump filelock to 4.7.0 past 30 OSV advisories`. Issue #206.
  - osv-scanner failed `just check` on `filelock==4.2.4` (30 advisories, 5 Medium, 25 Low, fixed in 4.3.0); relock moves only filelock, and the `requirements.in` floor is now `>=4.3.0`.
  - Not run with torch itself or the VespAI weights; the resolver accepts 4.7.0 with torch 2.14.1 and a scratch venv exercises the `FileLock` API.
  - **Verification**: `just gate` green on `cb7f766` (SonarQube gate passed, osv and gitleaks clean); merged by owner waiver (no gate attestation in this repo).
- **PR #212 merged** (`46e9383`) — `fix(capture): resume a clip stopped within its ring instead of reopening`. Issues #191, #190.
  - A clip reopened within one ring lost up to one GOP (about 29 frames) between the two files.
  - Fix (MCDA): resume the closing clip [445/500] over a tee output [290] and closing at the new first keyframe [285]. Motion within the ring after a post-roll stop drops the pending close (`CameraRecorder.resume_clip`) and the same file goes on; the 5 min cap still counts from the first open.
  - A new clip still opens after the cap, a camera lost within the ring (never resumed, keeps its end), or a close that already fired. The deferred close, the resume and the release share one lock, and the deferred close acts only while it is still the pending timer: this fixes the #190 race.
  - Spec capture-rig, sequence and state diagrams updated first; tests for each case, including a timer already past `cancel()`.
  - Pre-push review: 3 Must, 3 Should and 1 Nice fixed over two rounds; 2 Nice noted (inputs missing between the stop and the resume; residual gap at the 5 min cap).
  - **Verification**: `just gate` green on `e5b0e5a` (414 tests, coverage 97 %, SonarQube gate passed, no leaks); merged by owner waiver (no gate attestation in this repo).
  - **Next**: check the resume on the bench; follow-ups #184, #185, #186, #181; vision extra in `pyproject.toml` has no filelock or jinja2 floor.
- **PR #215 merged** (`6ec75fb`) — `fix(capture): write a sidecar for a segment abandoned on a fault`. Issue #185.
  - A failed tick stopped the open clip and audio segment without writing their sidecars (spec capture-rig AC3).
  - Fix (MCDA): reuse the normal close paths best-effort [435/500] over immediate sidecars ending at the fault [350] and a `fault` marker in `missing_inputs` [330]. The clip, stopped by a live camera, closes through the ring (never resumed), else ends at the failed tick; audio ends at its last sample, else at the failed tick; `missing_inputs` keeps the inputs missing while the segment ran.
  - A sidecar that fails to write (abandoned or closing clip, audio) is queued in memory and retried at each tick, after rotation, and on `close()`; a stuck one never stops the recording. The fault path reuses the tick's own camera check (the adapter reopens a lost camera on a second `healthy()` call).
  - Sequence and state diagrams updated; test fakes now mirror the adapters (one-time loss report, no audio span on a second stop).
  - Pre-push review: 9 Should and 12 Nice fixed over five rounds; one PR review finding (closing-clip sidecar blocking every tick) fixed and verified. Known limit: a loss on a tick that fails before its camera check, then `close()` before the next tick, dates the clip end late by under one tick.
  - **Verification**: `just gate` green on `ff78620` (428 tests, coverage 97 %, SonarQube gate passed, no leaks; 2 cv2 tests skipped in the worktree venv); merged by owner waiver (no gate attestation in this repo).
  - **Next**: follow-ups #186, #181, #214; pre-existing items in `docs/architecture/reviews/fix-185-sidecar-abandoned-clip.md` (store rotation protection, `close()` exception safety, journal flood, state diagram retry period).
