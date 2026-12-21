"""Record a capture campaign (UC7, spec capture-rig): daylight audio, motion clips, rotation.

`tick()` is called about once a second by the composition root. Each tick is the self-check of
the state diagram: it re-reads free space, the daylight window and device health, then opens or
closes segments. Segment times come from the device where it knows better (audio sample
times, a clip's first-frame sensor time), otherwise from the `Clock`; all are UTC wall time. A
clip's file starts on a keyframe up to one GOP after the ring front, hence the camera's time
(#179); a time more than one GOP before the ring front or after the tick (wrong units or
origin) is rejected for the fallback, one ring before the tick.

A closed clip keeps receiving frames for one ring (the camera delays every frame by it), so its
sidecar is written only when the clip really ends. Motion within that ring after a post-roll
close resumes the same clip and file, losing no frame (#191). Otherwise it ends one ring after
the close, or when the next clip opens sooner (the 5 min cap, or the camera could not resume,
#178): the old file then ends at the ring front, one ring before the tick (never after the new
clip's start), and the frames up to the new clip's first keyframe (under one GOP) are in
neither file. A clip whose camera was lost is never resumed and keeps its end. `close()`
releases the camera, which writes the ring into a clip stopped less than one ring before
(#180): that clip ends at the release; one whose output already closed (ring elapsed, next clip
opened, camera lost) keeps its end.

A failed tick (FAULT) still gives every open segment its sidecar, best-effort (#185): the clip
stopped by a live camera closes through the ring, never resumed, otherwise it ends at the
failed tick; the audio segment ends at its last sample, else at the failed tick. Their
`missing_inputs` are those seen while they ran. A sidecar that cannot be written then is queued
in memory and retried at each tick, after rotation, and on `close()`; a failing write stays
queued and never blocks recording or the FAULT path, but the queue is lost if the process exits.
"""

import logging
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from typing import TypeVar

from aristech.application.ports.capture import (
    AudioRecorder,
    CameraRecorder,
    Clock,
    SegmentStore,
    Settings,
)
from aristech.domain import RigState, SegmentMetadata, daylight_window

_log = logging.getLogger("aristech.capture")
_T = TypeVar("_T")
_GOP = timedelta(seconds=1)  # the camera adapter pins one keyframe a second


@dataclass(frozen=True, slots=True)
class CampaignConfig:
    """Campaign identity and recording policy; defaults are the spec's."""

    rig_id: str
    hive_id: str
    site: str
    latitude: float
    longitude: float
    software_version: str = "unknown"
    audio_segment: timedelta = timedelta(minutes=10)
    pre_roll: timedelta = timedelta(seconds=5)
    # Budget between the first motion frame and the clip's first frame (#174, AC7): one tick
    # (1 s sleep + the tick's work) + the motion latch (0.1 s) + one GOP, since a clip starts on
    # a keyframe (1 s, the adapter pins it). The ring holds this margin on top of the pre-roll,
    # so 5 s hold while a tick's work stays under about 0.9 s. The opening tick then waits up to
    # one GOP for the clip's first frame (#179); the pre-roll is already fixed by then.
    pre_roll_margin: timedelta = timedelta(seconds=3)
    post_roll: timedelta = timedelta(seconds=5)
    max_clip: timedelta = timedelta(minutes=5)
    daylight_margin: timedelta = timedelta(minutes=30)
    rotate_below: float = 0.10
    stop_below: float = 0.02

    @property
    def ring(self) -> timedelta:
        """Length of the camera ring buffer: what a clip holds before the tick that opened it."""
        return self.pre_roll + self.pre_roll_margin


@dataclass(slots=True)
class _OpenSegment:
    path: str
    start: datetime
    trigger: str
    missing: set[str] = field(default_factory=set)
    end: datetime | None = None  # set once stopped, so a failed sidecar write keeps it (#185)


@dataclass(frozen=True, slots=True)
class _Sidecar:
    segment: _OpenSegment
    kind: str
    end: datetime
    settings: Settings


@dataclass(frozen=True, slots=True)
class _ClosingClip:
    segment: _OpenSegment
    closed_at: datetime
    settings: Settings
    # Its output still takes the ring's frames: False once the camera was lost or the output
    # closed (ring elapsed, next clip opened), so a release cannot extend it (#180).
    on_ring: bool = True
    # Closed by the post-roll, not the 5 min cap: motion within the ring resumes it (#191).
    resumable: bool = False


class RecordCampaign:
    """Drive the rig from its ports; holds the open segments and the rig state."""

    def __init__(
        self,
        config: CampaignConfig,
        clock: Clock,
        camera: CameraRecorder,
        audio: AudioRecorder,
        store: SegmentStore,
    ) -> None:
        """Wire the ports; nothing is opened before the first `tick()`."""
        self._config = config
        self._clock = clock
        self._camera = camera
        self._audio = audio
        self._store = store
        self._state = RigState.IDLE
        self._audio_segment: _OpenSegment | None = None
        self._clip: _OpenSegment | None = None
        self._closing: _ClosingClip | None = None
        self._last_motion: datetime | None = None
        self._camera_lost = False  # seen by this tick's health check, for a failed tick
        self._unwritten: list[_Sidecar] = []  # sidecars of a failed tick, retried (#185)

    @property
    def state(self) -> RigState:
        """The state reached at the last tick."""
        return self._state

    def tick(self) -> RigState:
        """Run one self-check and recording step; return the new state.

        Any adapter error (disk, device, encoder) moves the rig to FAULT and is retried at the
        next tick: an unattended rig must never stop on one failure.
        """
        now = self._clock.now()
        try:
            return self._tick(now)
        except Exception:  # noqa: BLE001 — see docstring; logged with the traceback
            _log.exception("recording step failed")
            self._abandon_segments(now)
            return self._enter(RigState.FAULT, "recording step failed")

    def _tick(self, now: datetime) -> RigState:
        self._camera_lost = False
        space_ok = self._enough_space()  # rotation first, so a full disk can still recover
        self._write_unwritten()
        if self._closing is not None and now - self._closing.closed_at >= self._config.ring:
            self._flush_closing(self._closing.closed_at)
        if not space_ok:
            self._stop_all(now)
            return self._enter(RigState.FAULT, "free space below the stop threshold")
        start, end = daylight_window(
            now.date(), self._config.latitude, self._config.longitude, self._config.daylight_margin
        )
        if not start <= now < end:
            self._stop_all(now)
            return self._enter(RigState.IDLE, "outside the daylight window")
        camera_ok = self._camera.healthy()
        self._camera_lost = not camera_ok
        audio_ok = self._audio.healthy()
        if not camera_ok and not audio_ok:
            self._stop_all(now, on_ring=False)  # the adapter released the lost camera
            return self._enter(RigState.FAULT, "all inputs lost")
        missing = self._missing_inputs(camera_ok, audio_ok)
        for segment in (self._audio_segment, self._clip):
            if segment is not None:
                segment.missing.update(missing)
        self._step_audio(now, audio_ok, missing)
        self._step_video(now, camera_ok, missing)
        if missing:
            return self._enter(RigState.DEGRADED, f"missing inputs: {', '.join(missing)}")
        return self._enter(RigState.RECORDING, "all inputs present")

    def close(self) -> None:
        """Close open segments and release the devices."""
        now = self._clock.now()
        self._stop_all(now)
        self._camera.close()
        self._audio.close()
        closing = self._closing
        if closing is not None and closing.on_ring and now - closing.closed_at < self._config.ring:
            # Still on the ring: the release wrote it into the file up to now (#180).
            self._closing = replace(closing, closed_at=now)
        self._flush_closing(now)
        self._write_unwritten()

    def _enough_space(self) -> bool:
        while self._store.free_fraction() < self._config.rotate_below:
            if not self._store.delete_oldest_unflagged():
                _log.warning("disk nearly full and nothing left to rotate")
                break
            _log.warning("disk nearly full: deleted the oldest non-flagged segment")
        return self._store.free_fraction() >= self._config.stop_below

    def _missing_inputs(self, camera_ok: bool, audio_ok: bool) -> tuple[str, ...]:
        missing: list[str] = []
        if not camera_ok:
            missing.append("camera")
        if audio_ok:
            missing.extend(self._audio.missing_channels())
        else:
            missing.append("audio")
        return tuple(missing)

    def _step_audio(self, now: datetime, audio_ok: bool, missing: tuple[str, ...]) -> None:
        segment = self._audio_segment
        if segment is not None and (
            not audio_ok or now - segment.start >= self._config.audio_segment
        ):
            self._close_audio(now)
            segment = None
        if segment is None and audio_ok:
            path = self._store.path_for("audio", now)
            self._audio.start_segment(path)
            self._audio_segment = _OpenSegment(path, now, "continuous", set(missing))

    def _step_video(self, now: datetime, camera_ok: bool, missing: tuple[str, ...]) -> None:
        if not camera_ok:  # the adapter released the camera, flushing the ring, at the loss
            self._close_clip(now, on_ring=False)
            return
        if self._camera.motion_detected():
            self._last_motion = now
            if self._clip is None:
                self._resume_closing(missing)
            if self._clip is None:
                path = self._store.path_for("video", now)
                start = self._clip_start(now, self._camera.start_clip(path))
                self._clip = _OpenSegment(path, start, "motion", set(missing))
                # The old output closed when this one opened: its last frame was the ring front,
                # never after this clip's first frame (a latency-early start, #179). One already
                # off the ring (camera lost) ended before: it keeps its end.
                closing = self._closing
                on_ring = closing is not None and closing.on_ring
                self._flush_closing(min(now - self._config.ring, start) if on_ring else now)
        clip = self._clip
        if clip is None or self._last_motion is None:
            return
        quiet = now - self._last_motion >= self._config.post_roll
        too_long = now - clip.start >= self._config.max_clip
        if quiet or too_long:
            self._close_clip(now, resumable=not too_long)

    def _resume_closing(self, missing: tuple[str, ...]) -> None:
        """Reopen the clip closed by the post-roll within one ring, if the camera still can."""
        closing = self._closing
        if closing is None or not (closing.on_ring and closing.resumable):
            return
        if self._camera.resume_clip():
            closing.segment.missing.update(missing)
            self._clip = closing.segment
            self._closing = None

    def _clip_start(self, now: datetime, first_frame: datetime | None) -> datetime:
        """The camera's first-frame time if it is plausible, else one ring before `now`."""
        ring_front = now - self._config.ring
        if first_frame is None:
            return ring_front
        # One GOP of slack below: the ring ages frames against the newest one, which arrives a
        # pipeline latency after its sensor time, so a correct time can predate `ring_front`.
        if not ring_front - _GOP <= first_frame <= now:
            _log.warning("clip first-frame time %s outside the ring, ignored", first_frame)
            return ring_front
        return first_frame

    def _stop_all(self, now: datetime, on_ring: bool = True) -> None:
        self._close_audio(now)
        self._close_clip(now, on_ring)

    def _abandon_segments(self, now: datetime) -> None:
        """Best-effort close after a failed step, queueing the sidecars (#185).

        The next tick opens fresh segments and retries the queue. Nothing here may raise.
        """
        audio, clip = self._audio_segment, self._clip
        self._audio_segment = self._clip = None
        if audio is not None:
            end = audio.end or now
            if audio.end is None:  # not stopped yet: _close_audio did not get that far
                span = _best_effort(self._audio.stop_segment)
                if span is not None:
                    audio.start, end = span
            settings = _best_effort(self._audio.settings) or {}
            self._unwritten.append(_Sidecar(audio, "audio", end, settings))
        if clip is None:
            return
        if self._closing is not None:
            # A reopen failed to write the old clip's sidecar: its end is already final.
            closing = self._closing
            self._unwritten.append(
                _Sidecar(closing.segment, "video", closing.closed_at, closing.settings)
            )
        stopped = _best_effort(self._stop_camera_clip) is True
        # Never ask `healthy()` again: the adapter reports a loss once, then reopens the camera.
        on_ring = stopped and not self._camera_lost
        settings = _best_effort(self._camera.settings) or {}
        # Stopped by a live camera: its file takes the ring like any closed clip, but is never
        # resumed. Otherwise (stop failed, camera lost) the file ends here.
        self._closing = _ClosingClip(clip, now, settings, on_ring=on_ring)

    def _stop_camera_clip(self) -> bool:
        self._camera.stop_clip()
        return True

    def _write_unwritten(self) -> None:
        """Write the queued sidecars; one that fails stays queued and recording goes on."""
        pending, self._unwritten = self._unwritten, []
        for sidecar in pending:
            try:
                self._write_sidecar(sidecar.segment, sidecar.kind, sidecar.end, sidecar.settings)
            except Exception as error:  # noqa: BLE001 — one unwritable sidecar must not stop the rig
                _log.warning(
                    "queued sidecar for %s still unwritable: %s", sidecar.segment.path, error
                )
                self._unwritten.append(sidecar)

    def _close_audio(self, now: datetime) -> None:
        if self._audio_segment is None:
            return
        span = self._audio.stop_segment()
        end = now
        if span is not None:
            self._audio_segment.start, end = span
        self._audio_segment.end = end
        self._write_sidecar(self._audio_segment, "audio", end, self._audio.settings())
        self._audio_segment = None

    def _close_clip(self, now: datetime, on_ring: bool = True, resumable: bool = False) -> None:
        if not on_ring and self._closing is not None:
            # The camera was lost: the closing clip's file ended at the loss (#180, #191).
            self._closing = replace(self._closing, on_ring=False, resumable=False)
        if self._clip is None:
            return
        self._camera.stop_clip()
        self._closing = _ClosingClip(
            self._clip, now, self._camera.settings(), on_ring, on_ring and resumable
        )
        self._clip = None

    def _flush_closing(self, ends_by: datetime) -> None:
        """Write the closing clip's sidecar, ending at its close or `ends_by`, the earlier."""
        closing = self._closing
        if closing is not None:
            end = min(closing.closed_at, ends_by)
            # Kept with its end on a write error, retried at the next tick.
            # Its output has closed by now (ring elapsed or next clip opened).
            self._closing = _ClosingClip(closing.segment, end, closing.settings, on_ring=False)
            self._write_sidecar(closing.segment, "video", end, closing.settings)
            self._closing = None

    def _write_sidecar(
        self,
        segment: _OpenSegment,
        kind: str,
        end: datetime,
        settings: Settings,
    ) -> None:
        metadata = SegmentMetadata(
            rig_id=self._config.rig_id,
            hive_id=self._config.hive_id,
            site=self._config.site,
            kind=kind,
            trigger=segment.trigger,
            start_utc=segment.start,
            end_utc=end,
            clock_source=self._clock.source(),
            software_version=self._config.software_version,
            settings=dict(settings),
            missing_inputs=tuple(sorted(segment.missing)),
        )
        self._store.write_sidecar(segment.path, metadata)

    def _enter(self, state: RigState, reason: str) -> RigState:
        if state is not self._state:
            level = (
                logging.INFO if state in (RigState.IDLE, RigState.RECORDING) else logging.WARNING
            )
            _log.log(level, "rig %s -> %s (%s)", self._state.value, state.value, reason)
            self._state = state
        return state


def _best_effort(step: Callable[[], _T]) -> _T | None:
    """Run `step`, logging and swallowing its error: the rig is already in FAULT."""
    try:
        return step()
    except Exception:  # noqa: BLE001 — already in FAULT; keep releasing the others
        _log.debug("release after failure also failed", exc_info=True)
        return None
