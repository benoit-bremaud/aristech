# Local review — aristech (#185, write a sidecar for a segment abandoned on a fault)

- Date: 2026-12-21
- Scope: branch diff `dev...fix/185-sidecar-abandoned-clip` (`RecordCampaign._abandon_segments`
  closes the audio segment and clip best-effort, a queue of unwritten sidecars retried at each
  tick and on `close()`, tests, sequence and state diagrams)
- Option chosen by MCDA (computed by script, stable when the first two weights swap): reuse the
  normal close paths best-effort, the clip through the ring [435/500] over writing both sidecars
  at once with end = now [350] and a `fault` marker in `missing_inputs` [330]
- Checks run: adversarial review (findings, verify) · `mise x -- just check`
- Verdict: push gate open after round 4 · Must 0 · Should 9 (fixed) · Nice 12 (fixed)

## Pre-push checks

| Step | Result |
|---|---|
| Tests | ✅ `just check` green; coverage 97.37 %, `record_campaign.py` 100 % |
| Security | ✅ semgrep, osv, gitleaks clean |

## 🟡 Should Have

- `record_campaign.py` · one permanently unwritable queued sidecar failed every tick, so the rig
  stayed in *Fault* and recorded nothing · **Fixed**: each queued write is best-effort, a failing
  one stays queued and recording goes on; test `test_one_unwritable_sidecar_does_not_stop_recording`.
- `record_campaign.py` · a clip abandoned after a camera loss kept `on_ring`, so `close()` within
  the ring moved its end past the loss · **Fixed** (round 2): `on_ring`
  needs the camera this tick saw healthy, never a second `healthy()` call, which reopens a lost
  camera in the adapter; the fake camera now reports a loss once, like the adapter (round 3),
  so `test_abandoned_clip_of_a_lost_camera_keeps_the_failed_tick_as_end` fails with a second
  call; `test_camera_loss_on_a_failed_tick_is_still_seen_at_the_next_one` covers a loss on a
  tick that fails before its health check, with no other missing input (round 4).
- `record_campaign.py` · an audio segment whose sidecar failed inside `_close_audio` lost its
  last-sample end (the adapter has no span on a second stop) · **Fixed**: `_OpenSegment.end` keeps
  it; the fake now drops its span after one stop, like the adapter; test
  `test_audio_sidecar_failed_at_rotation_keeps_its_last_sample`.
- Docs · queue order ("first"), a claim that metadata is never lost (the queue is in memory), and
  "closes through the ring as above" (an abandoned clip is never resumed) · **Fixed** in the module
  docstring, `02-sequence-recording.md` and `04-state.md`.
- Review report path · **Fixed**: this file, per the project rule `reviews/<branch>.md`.
- Module docstring still said the abandoned clip "closes like any other" · **Fixed** (round 2).

## 🔵 Nice to Have

- Failing-store test claimed a retry it did not prove · **Fixed**: no reopen on that tick; it now
  asserts recording goes on.
- Duplicate sidecar writes invisible to the fake · **Fixed**: `_FakeStore.writes` counter, asserted
  once each.
- `audio.settings` failing in the abandon path untested · **Fixed**.
- State diagram: a failed step from any state · **Fixed** in a note.
- Review report content · **Fixed** (round 2).
- Stuck-sidecar warning without its cause · **Fixed**: the error message, no traceback, so a
  sidecar stuck for long does not flood the journal (round 3).
- Docstring wrapping · **Fixed** (round 3).
- Over-long lines in `02-sequence-recording.md` · **Fixed**.
- Over-long comment line in `record_campaign.py` · **Fixed** (round 4).

## PR review (#215)

- `record_campaign.py` · a closing clip's sidecar that stays unwritable was kept in `_closing`
  and retried before any device step, so every later tick failed and recording stopped ·
  **Fixed**: `_flush_closing` clears `_closing` and queues a failed write in `_unwritten`
  (best-effort retries) before raising; the failed-reopen branch of `_abandon_segments` is gone;
  test `test_unwritable_closing_clip_sidecar_does_not_stop_recording`.

## Known limit

- A camera lost on a tick that fails before its health check: the abandoned clip follows the
  stop through the ring; the next tick sees the loss and takes it off the ring. Only a `close()`
  before that tick dates its end late, by under one tick. Asking `healthy()` again would reopen
  the camera, so the use case cannot know sooner.

## Out of scope (pre-existing, noted for follow-up)

- `file_segment_store.py`: a media file whose sidecar write failed loses its rotation protection.
- `RecordCampaign.close()` is not exception-safe: a store error skips the device release.
- `_log.exception` every second during a persistent failure can flood the journal.
- `04-state.md`: "retry every 60 s" while the code retries every tick.
