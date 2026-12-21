# State diagram — capture-rig — rig lifecycle

> **Feature**: capture-rig (brick C1) · **Spec**: [capture-rig](../../specs/capture-rig.md)

## Diagram

```mermaid
stateDiagram-v2
    [*] --> SelfCheck: boot or service restart
    SelfCheck --> Idle: checks done, outside daylight
    SelfCheck --> Recording: checks done, in daylight
    Idle --> SelfCheck: daylight window opens
    Recording --> Idle: daylight window closes

    state Recording {
        [*] --> Buffering
        Buffering --> SavingClip: motion in ROI
        SavingClip --> SavingClip: motion again (extend clip)
        SavingClip --> Buffering: 5 s post-roll elapsed or 5 min cap
        Buffering --> SavingClip: motion within 8 s of a post-roll stop (resume the same clip, #191)
    }

    Recording --> Degraded: one mic or camera lost
    Degraded --> Recording: device back
    Degraded --> Idle: daylight window closes
    Degraded --> Fault: all inputs lost
    Recording --> Fault: free space < 2 %
    Recording --> Fault: recording step failed / close segments, queue sidecars
    Degraded --> Fault: recording step failed / close segments, queue sidecars
    Fault --> SelfCheck: retry every 60 s / Researcher action
```

## Notes

- *Degraded* follows the daylight window like *Recording*; the next window opens through
  *SelfCheck* again (*Idle* → *SelfCheck*), which re-detects a still-missing device and
  re-enters *Degraded*.
- *Degraded* keeps recording the remaining streams (spec A2, A3); the gap goes in the sidecars.
- Audio streams continuously in both *Buffering* and *SavingClip*.
- *motion in ROI* is read at the next tick (1 s + the tick's work after the motion) and a clip
  starts on a keyframe (one per second); the ring holds the 5 s pre-roll plus a 3 s margin for
  both, so *SavingClip* starts ≥ 5 s before the first motion frame while a tick's work stays under
  about 0.9 s (spec AC7, #174).
- Leaving *SavingClip* stops the clip, but its file keeps receiving the ring for 8 s; motion within
  that ring after a post-roll stop resumes the same clip and file (#191). Otherwise its sidecar
  ends at the stop tick, or at the next clip's start if *SavingClip* is re-entered sooner (#178),
  or at the release on `close()` within that ring, which writes the ring into it first, unless
  the camera was lost (its file ended at the loss) (#180).
- Entering *Fault* on a failed step closes the open audio segment and clip, best-effort, and
  queues their sidecars; the queue is written at each later tick, after rotation, and on
  `close()`, so a segment's metadata survives a store error (#185); a sidecar still unwritable
  stays queued without stopping the recording. A failed step from any state enters *Fault* the
  same way. `missing_inputs` holds the inputs missing while it ran.
- Power loss or a process exit from any state restarts at *SelfCheck* (spec A5): the systemd
  unit `deploy/systemd/aristech-record.service` starts the recorder at boot and restarts it
  10 s after any exit (see [05-deployment](05-deployment.md)).
