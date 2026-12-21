# Local review — aristech (#191, keep the frames between back-to-back clips)

- Date: 2026-12-21
- Scope: branch diff `origin/dev...fix/191-keep-frames-between-clips` (`CameraRecorder.resume_clip`,
  `RecordCampaign` resume of a clip stopped by the post-roll, `Picamera2Recorder` deferred close
  under `_close_lock`, spec capture-rig, sequence and state diagrams, tests)
- Option chosen by MCDA: resume the closing clip [445/500] over a tee output feeding two files
  [290] and closing the old output at the new first keyframe [285]; stable with the data-loss
  weight raised to 60
- Checks run: adversarial review (findings, verify) · `mise x -- just check`
- Verdict: push gate open after round 2 and the filelock fix on `dev` (#208) · Must 3 (fixed) ·
  Should 3 (fixed) · Nice 3 (1 fixed, 2 noted)

## Pre-push checks

| Step | Result |
|---|---|
| Tests | ✅ `just check` green after the rebase on #208; coverage above the 80 % floor |
| Security | ✅ semgrep, osv, gitleaks clean |

## 🔴 Must Have

- `picamera2_recorder.py` / `record_campaign.py` · a clip whose camera was lost within its ring
  was "resumed" into an output that no longer existed: `_release` now drops the pending close
  under the lock, and `_close_clip(on_ring=False)` marks the closing clip off the ring and not
  resumable; a reopen keeps its end at the stop. Fixed, two tests.
- `picamera2_recorder.py` · a stale timer could close the output of a newer stop after a resume:
  the deferred close acts only while it is still the pending timer (`current_thread()`). Fixed;
  the test drives a timer already past `cancel()` and fails without the check.
- `specs/capture-rig.md` · stale clip-end rule (#178 only). Fixed.

## 🟡 Should Have

- `record_campaign.py` · a resumed clip missed the inputs missing at its resume tick. Fixed, test.
- `02-sequence-recording.md` · the cases that open a new clip omitted the camera loss. Fixed.
- First stale-timer test passed for the wrong reason (`Timer.run` skips a cancelled callback).
  Fixed, see above.

## 🔵 Nice to Have

- Diagram 02 unwrapped paragraph. Fixed.
- Inputs missing on the ticks between a post-roll stop and its resume are not recorded in the
  resumed clip. Noted (low value).
- The shared lock also fixes the timer race of #190, closed by this PR.

## Residual

- A clip split by the 5 min cap still loses up to one GOP before the next clip's first keyframe
  (#178 design), at most once every 5 minutes of continuous motion.
