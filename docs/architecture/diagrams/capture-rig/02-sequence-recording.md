# Sequence diagram — capture-rig — synchronised recording

> **Feature**: capture-rig (brick C1) · **Spec**: [capture-rig](../../specs/capture-rig.md)
> **Related ADRs**: ADR-0017

## Context

One daylight window: both audio channels stream continuously; video frames fill a RAM ring
buffer and a motion event saves pre-roll + live frames. Segment times come from the device where
it knows better (audio sample times, a clip's first-frame sensor time), otherwise from the
`Clock`; all are UTC wall time, which is what makes AC1 testable.

## Diagram

```mermaid
sequenceDiagram
    autonumber
    actor R as Researcher
    participant UC as RecordCampaign (application)
    participant CK as Clock (port)
    participant AU as AudioRecorder (port)
    participant CA as CameraRecorder (port)
    participant ST as SegmentStore (port)

    R->>UC: start(campaign config)
    UC->>CK: now(), source()
    UC->>AU: open(2 ch, 48 kHz)
    UC->>CA: open(1080p30, ring 8 s, GOP 1 s)
    loop while in daylight window
        AU-->>UC: audio block (t_start from Clock)
        UC->>ST: append audio block
        alt 10-min boundary
            UC->>ST: close audio segment + sidecar
            opt free space < 10 %
                UC->>ST: delete oldest non-flagged
            end
        end
        CA-->>UC: motion latched (t_first), read at the next tick t_tick ≈ t_first + 1 s + tick work
        UC->>CA: save_clip(from t_tick − 8 s)
        Note over CA: ring from its first keyframe (5 s pre-roll + 3 s margin), then live frames
        CA-->>UC: t_start = first frame's sensor time in UTC, within one GOP (else t_tick − 8 s)
        CA-->>UC: motion ended (t_last)
        UC->>CA: stop_clip(at t_close = t_last + 5 s)
        Note over CA: the ring still flushes the clip's last frames for 8 s
        alt motion again at t_next < t_close + 8 s, clip closed by the post-roll
            UC->>CA: resume_clip()
            CA-->>UC: true: the pending close is dropped, the same file goes on (#191)
        else next clip opens at t_next < t_close + 8 s (5 min cap, camera lost, or the close already fired)
            UC->>ST: clip sidecar, end = min(t_next − 8 s, t_start) (the ring front when its output closed)
        else 8 s elapse first
            UC->>ST: clip sidecar, end = t_close
        end
        opt free space < 10 %
            UC->>ST: delete oldest non-flagged
        end
    end
    UC->>ST: close audio segment + sidecar
    UC->>CA: stop_clip()
    UC->>CA: close()
    Note over CA: stopping the encoder flushes the ring into a clip still within it (#180)
    UC->>AU: close()
    UC->>ST: clip sidecar (ends at the release if still within the ring and the camera was not lost)
```

## Notes

- The free-space check runs after every closed audio segment and every stored clip, so audio
  alone (no motion) still triggers rotation (spec A1).
- A closed clip's sidecar waits one ring. Motion back within that ring after a post-roll stop
  resumes the same clip: the camera drops its pending close and the file goes on, with no frame
  lost and the clip's start kept, so the 5 min cap still counts from it (#191). If the next clip
  opens instead (the 5 min cap during continuous motion, a camera lost within the ring, or the
  camera's close already fired), the camera closes the old file where the new one opens: the
  old file ends at the ring front, `t_next − 8 s` (#178), and the frames up to the new clip's
  first keyframe, `t_start`, are in neither file (a gap under one GOP; the old end is capped at
  `t_start`). A fault or the end of the window during that ring changes nothing; releasing the
  camera (`close()`) within that ring drops the pending close and stops the ring, which writes
  all its frames into the clip first, so there the clip ends at the release (#180); a clip whose
  output already closed, or whose camera was lost (its file ended at the loss), keeps its end.
- A clip starts on the first keyframe old enough to leave the ring, up to one GOP (1 s) after
  `t_tick − 8 s`; the camera reports that frame's sensor time (CLOCK_BOOTTIME) mapped to UTC, so the
  sidecar matches the file to within the boot-to-wall mapping, not the GOP (AC1, #179). The tick
  waits up to 1.2 s for it (one GOP and a few frames); if it is unknown or outside
  `[t_tick − 9 s, t_tick]` (one GOP of slack for the pipeline latency), the sidecar falls back to `t_tick − 8 s`.
  libcamera documents the sensor time as CLOCK_BOOTTIME; the Pi never suspends, so it equals
  CLOCK_MONOTONIC there.
- A failed tick (an adapter or store error) still closes every open segment with its sidecar,
  best-effort (#185): the clip is stopped and closes through the ring as above, never resumed
  (or ends at the failed tick if the camera could not stop it or was lost); the audio segment
  ends at its last sample, else at the failed tick. A sidecar the store cannot write is queued
  in memory and retried at each tick and on `close()` without stopping the recording; no
  release or write error can keep the rig out of *Fault*.
- Fault branches (mic, camera, disk) are in the [state diagram](04-state.md).
