from collections import Counter
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from typing import NoReturn

import pytest

from aristech.application.use_cases import CampaignConfig, RecordCampaign
from aristech.domain import RigState, SegmentMetadata

_NOON = datetime(2026, 8, 15, 12, 0, tzinfo=UTC)
_MIDNIGHT = datetime(2026, 8, 15, 0, 0, tzinfo=UTC)


class _FakeClock:
    def __init__(self, now: datetime) -> None:
        self.current = now
        self.clock_source = "ntp"

    def now(self) -> datetime:
        return self.current

    def source(self) -> str:
        return self.clock_source

    def advance(self, seconds: float) -> None:
        self.current += timedelta(seconds=seconds)


class _FakeCamera:
    def __init__(self) -> None:
        self.ok = True
        self.motion = False
        self.clips: list[str] = []
        self.open_clip: str | None = None
        self.first_frame: datetime | None = None
        self.closed = False
        # False: the pending close already fired, so a reopen within the ring is a new clip (#178).
        self.resumable = False
        self.resumed = 0
        self.lost = False  # like the adapter: a loss is reported once, then the camera reopens

    def healthy(self) -> bool:
        if self.lost:
            self.lost = False
            return False
        return self.ok

    def motion_detected(self) -> bool:
        return self.motion

    def start_clip(self, path: str) -> datetime | None:
        self.clips.append(path)
        self.open_clip = path
        return self.first_frame

    def stop_clip(self) -> None:
        self.open_clip = None

    def resume_clip(self) -> bool:
        if self.resumable:
            self.resumed += 1
            self.open_clip = self.clips[-1]
        return self.resumable

    def settings(self) -> Mapping[str, str | int | float]:
        return {"fps": 30}

    def close(self) -> None:
        self.closed = True


class _FakeAudio:
    def __init__(self) -> None:
        self.ok = True
        self.missing: tuple[str, ...] = ()
        self.segments: list[str] = []
        self.open_segment: str | None = None
        self.closed = False
        self.span: tuple[datetime, datetime] | None = None

    def healthy(self) -> bool:
        return self.ok

    def missing_channels(self) -> tuple[str, ...]:
        return self.missing

    def start_segment(self, path: str) -> None:
        self.segments.append(path)
        self.open_segment = path

    def stop_segment(self) -> tuple[datetime, datetime] | None:
        self.open_segment = None
        span, self.span = self.span, None  # like the adapter: a second stop has no span
        return span

    def settings(self) -> Mapping[str, str | int | float]:
        return {"sample_rate_hz": 48_000}

    def close(self) -> None:
        self.closed = True


class _FakeStore:
    def __init__(self) -> None:
        self.free = 0.5
        self.sidecars: dict[str, SegmentMetadata] = {}
        self.writes: Counter[str] = Counter()
        self.deletable = 0
        self.deleted = 0
        self._count = 0

    def path_for(self, kind: str, start: datetime) -> str:
        self._count += 1
        return f"{kind}-{self._count}"

    def write_sidecar(self, path: str, metadata: SegmentMetadata) -> None:
        self.sidecars[path] = metadata
        self.writes[path] += 1

    def free_fraction(self) -> float:
        return self.free

    def delete_oldest_unflagged(self) -> bool:
        if self.deletable == 0:
            return False
        self.deletable -= 1
        self.deleted += 1
        self.free += 0.05
        return True


class _Rig:
    def __init__(self, now: datetime = _NOON) -> None:
        self.clock = _FakeClock(now)
        self.camera = _FakeCamera()
        self.audio = _FakeAudio()
        self.store = _FakeStore()
        config = CampaignConfig(
            rig_id="rig-1", hive_id="hive-a", site="home", latitude=48.85, longitude=2.35
        )
        self.campaign = RecordCampaign(config, self.clock, self.camera, self.audio, self.store)

    def run(self, seconds: int) -> None:
        for _ in range(seconds):
            self.campaign.tick()
            self.clock.advance(1)


def test_daylight_records_audio_continuously_and_no_clip_without_motion() -> None:
    rig = _Rig()

    assert rig.campaign.tick() is RigState.RECORDING
    assert rig.audio.open_segment == "audio-1"
    assert rig.camera.clips == []


def test_audio_segments_rotate_every_ten_minutes_with_sidecar() -> None:
    rig = _Rig()

    rig.run(601)

    assert rig.audio.segments == ["audio-1", "audio-2"]
    sidecar = rig.store.sidecars["audio-1"]
    assert sidecar.end_utc - sidecar.start_utc == timedelta(minutes=10)
    assert (sidecar.hive_id, sidecar.kind, sidecar.trigger) == ("hive-a", "audio", "continuous")
    assert sidecar.clock_source == "ntp"


def test_motion_clip_has_pre_roll_and_closes_after_post_roll() -> None:
    rig = _Rig()
    rig.camera.motion = True
    rig.run(3)
    rig.camera.motion = False

    rig.run(6)

    assert rig.camera.clips == ["video-2"]
    assert rig.camera.open_clip is None
    assert "video-2" not in rig.store.sidecars  # the ring still flushes its last frames
    rig.run(8)
    sidecar = rig.store.sidecars["video-2"]
    assert sidecar.start_utc == _NOON - timedelta(seconds=8)
    assert sidecar.end_utc == _NOON + timedelta(seconds=7)
    assert sidecar.trigger == "motion"


def test_clip_sidecar_starts_one_ring_before_the_tick_that_opened_it() -> None:
    # Fallback: the camera reports no first-frame time.
    rig = _Rig()
    rig.camera.motion = True
    rig.campaign.tick()

    sidecar_path = rig.camera.clips[0]
    rig.camera.motion = False
    rig.run(15)

    assert rig.store.sidecars[sidecar_path].start_utc == _NOON - timedelta(seconds=8)


def test_margin_covers_a_slow_tick_the_latch_and_one_gop() -> None:
    # Worst case (#174, AC7): motion just after a tick that took 0.5 s of work is read at the
    # next tick; the clip then starts up to one 1 s GOP after the fallback `start_utc`.
    rig = _Rig()
    rig.campaign.tick()
    rig.clock.advance(1.5)
    first_motion = rig.clock.now() - timedelta(seconds=1.5) - timedelta(seconds=0.1)
    rig.camera.motion = True
    rig.campaign.tick()
    rig.camera.motion = False
    rig.run(15)

    first_frame = rig.store.sidecars[rig.camera.clips[0]].start_utc + timedelta(seconds=1)
    assert first_motion - first_frame >= timedelta(seconds=5)


def test_continuous_motion_is_capped_at_five_minutes() -> None:
    rig = _Rig()
    rig.camera.motion = True

    rig.run(300)

    assert len(rig.camera.clips) == 2


def test_clip_reopened_within_one_ring_ends_at_the_ring_front_without_camera_time() -> None:
    # #178: the old output closes when the next clip opens, at the ring front (fallback start).
    rig = _Rig()
    rig.camera.motion = True
    rig.run(1)
    rig.camera.motion = False
    rig.run(6)  # closed at the tick _NOON + 5 s
    rig.run(3)
    rig.camera.motion = True

    rig.run(1)  # opens at _NOON + 10 s

    old, new = rig.store.sidecars["video-2"], rig.camera.clips[1]
    assert old.end_utc == _NOON + timedelta(seconds=2)
    rig.campaign.close()
    assert rig.store.sidecars[new].start_utc == old.end_utc


def test_capped_clip_ends_at_the_ring_front_of_the_next() -> None:
    # Fallback start (no camera time): the ring front, where the old output closed.
    rig = _Rig()
    rig.camera.motion = True

    rig.run(301)

    first, second = rig.camera.clips
    rig.campaign.close()
    assert rig.store.sidecars[first].end_utc == rig.store.sidecars[second].start_utc


def test_clip_reopened_after_one_ring_keeps_its_close_tick() -> None:
    rig = _Rig()
    rig.camera.motion = True
    rig.run(1)
    rig.camera.motion = False
    rig.run(15)
    rig.camera.motion = True

    rig.run(1)

    assert rig.store.sidecars["video-2"].end_utc == _NOON + timedelta(seconds=5)


def test_motion_within_the_ring_resumes_the_same_clip() -> None:
    # #191: the pending close is dropped, so no frame falls between two files.
    rig = _closed_clip_rig()
    rig.camera.resumable = True
    rig.camera.motion = True
    rig.run(1)  # + 8 s, within the ring of the stop at + 5 s
    rig.camera.motion = False

    rig.run(6)  # quiet again: stopped at + 13 s

    assert rig.camera.clips == ["video-2"]
    assert rig.camera.resumed == 1
    assert "video-2" not in rig.store.sidecars
    rig.run(8)
    sidecar = rig.store.sidecars["video-2"]
    assert sidecar.start_utc == _NOON - timedelta(seconds=8)
    assert sidecar.end_utc == _NOON + timedelta(seconds=13)


def test_resumed_clip_keeps_its_start_for_the_five_minute_cap() -> None:
    rig = _closed_clip_rig()
    rig.camera.resumable = True
    rig.camera.motion = True

    rig.run(292)  # + 300 s: the cap counts from the first open at _NOON

    assert rig.camera.clips == ["video-2", "video-3"]


def test_capped_clip_is_not_resumed() -> None:
    rig = _Rig()
    rig.camera.resumable = True
    rig.camera.motion = True

    rig.run(301)

    assert rig.camera.resumed == 0
    assert len(rig.camera.clips) == 2


def test_clip_closed_by_a_camera_loss_is_not_resumed() -> None:
    rig = _Rig()
    rig.camera.resumable = True
    rig.camera.motion = True
    rig.run(1)
    rig.camera.ok = False
    rig.run(1)  # lost: the adapter released the camera and the clip's output
    rig.camera.ok = True

    rig.run(1)

    assert rig.camera.resumed == 0
    assert rig.camera.clips == ["video-2", "video-3"]


def test_closing_clip_whose_camera_is_lost_is_not_resumed() -> None:
    # Its file ended at the loss: the next motion opens a new clip.
    rig = _closed_clip_rig()
    rig.camera.resumable = True
    rig.camera.ok = False
    rig.run(1)  # + 8 s: lost within the ring
    rig.camera.ok = True
    rig.camera.motion = True

    rig.run(1)

    assert rig.camera.resumed == 0
    assert rig.camera.clips == ["video-2", "video-3"]
    assert rig.store.sidecars["video-2"].end_utc == _NOON + timedelta(seconds=5)


def test_resumed_clip_records_inputs_missing_at_the_resume_tick() -> None:
    rig = _closed_clip_rig()
    rig.camera.resumable = True
    rig.audio.missing = ("mic-2",)
    rig.camera.motion = True
    rig.run(1)
    rig.audio.missing = ()
    rig.camera.motion = False

    rig.run(20)

    assert rig.store.sidecars["video-2"].missing_inputs == ("mic-2",)


def test_clip_resume_refused_opens_a_new_clip() -> None:
    rig = _closed_clip_rig()  # the fake's close fired: resume_clip() answers False
    rig.camera.motion = True

    rig.run(1)

    assert rig.camera.clips == ["video-2", "video-3"]


def _closed_clip_rig() -> _Rig:
    """A rig whose clip `video-2` was stopped at the tick _NOON + 5 s; the clock is at + 8 s."""
    rig = _Rig()
    rig.camera.motion = True
    rig.run(1)
    rig.camera.motion = False
    rig.run(7)
    return rig


@pytest.mark.parametrize("stop", ["night", "camera_lost", "disk_full"])
def test_closing_clip_sidecar_is_written_once_the_ring_elapses(stop: str) -> None:
    rig = _closed_clip_rig()

    if stop == "night":
        rig.clock.current = _NOON.replace(hour=23)
    elif stop == "camera_lost":
        rig.camera.ok = False
    else:
        rig.store.free = 0.01
    rig.run(6)

    assert rig.store.sidecars["video-2"].end_utc == _NOON + timedelta(seconds=5)


def test_close_ends_the_closing_clip_at_the_release() -> None:
    # #180: releasing the camera writes the ring into the closing clip first.
    rig = _closed_clip_rig()

    rig.campaign.close()

    assert rig.store.sidecars["video-2"].end_utc == rig.clock.now()


def test_close_keeps_the_end_of_a_clip_whose_output_already_closed() -> None:
    # The ring elapsed (+13 s) but no tick wrote the sidecar yet: the file ends at the stop.
    rig = _closed_clip_rig()
    rig.clock.advance(5)

    rig.campaign.close()

    assert rig.store.sidecars["video-2"].end_utc == _NOON + timedelta(seconds=5)


def test_close_keeps_the_end_of_a_clip_closed_by_a_reopen_whose_sidecar_failed() -> None:
    rig = _closed_clip_rig()
    rig.clock.advance(1)
    rig.camera.motion = True
    rig.store.write_sidecar = _raise  # type: ignore[method-assign]
    assert rig.campaign.tick() is RigState.FAULT  # + 9 s: reopen, the old sidecar failed
    del rig.store.write_sidecar
    rig.clock.advance(0.5)

    rig.campaign.close()

    assert rig.store.sidecars["video-2"].end_utc == _NOON + timedelta(seconds=1)


@pytest.mark.parametrize("audio_lost", [False, True])
def test_close_keeps_the_end_of_a_clip_closed_by_a_camera_loss(audio_lost: bool) -> None:
    # The adapter flushed the ring when it released the lost camera: the file ends at the loss.
    rig = _closed_clip_rig()
    rig.camera.motion = True
    rig.run(1)  # + 8 s: a new clip opens
    rig.camera.ok = False
    rig.audio.ok = not audio_lost  # both lost: the FAULT branch closes the clip
    rig.run(1)  # + 9 s: camera lost, clip closed
    rig.clock.advance(2)

    rig.campaign.close()  # + 12 s, within one ring of the loss

    assert rig.store.sidecars["video-3"].end_utc == _NOON + timedelta(seconds=9)


def test_fault_within_the_ring_still_dates_the_end_at_the_next_clip() -> None:
    rig = _closed_clip_rig()
    rig.store.free_fraction = _raise  # type: ignore[method-assign]
    assert rig.campaign.tick() is RigState.FAULT  # + 8 s
    del rig.store.free_fraction
    rig.clock.advance(1)
    rig.camera.motion = True

    rig.campaign.tick()  # + 9 s: the next clip opens

    assert rig.store.sidecars["video-2"].end_utc == _NOON + timedelta(seconds=1)


def test_closing_clip_sidecar_is_retried_after_a_write_error() -> None:
    rig = _closed_clip_rig()
    rig.run(5)  # the clock reaches + 13 s, one ring after the stop
    rig.store.write_sidecar = _raise  # type: ignore[method-assign]
    assert rig.campaign.tick() is RigState.FAULT
    del rig.store.write_sidecar
    rig.clock.advance(1)

    assert rig.campaign.tick() is RigState.RECORDING
    assert rig.store.sidecars["video-2"].end_utc == _NOON + timedelta(seconds=5)


def test_failed_sidecar_at_reopen_keeps_the_end_dated_at_the_next_clip() -> None:
    rig = _closed_clip_rig()
    rig.clock.advance(1)
    rig.camera.motion = True
    rig.store.write_sidecar = _raise  # type: ignore[method-assign]

    assert rig.campaign.tick() is RigState.FAULT  # + 9 s: the next clip opened, write failed
    del rig.store.write_sidecar
    rig.camera.motion = False
    rig.run(1)

    assert rig.store.sidecars["video-2"].end_utc == _NOON + timedelta(seconds=1)


def _open_clip_rig() -> _Rig:
    """A rig recording `audio-1` and clip `video-2` (motion on), the colony mic missing; + 2 s."""
    rig = _Rig()
    rig.audio.missing = ("colony",)
    rig.camera.motion = True
    rig.run(2)
    return rig


def _fail_next_tick(rig: _Rig) -> None:
    rig.camera.motion_detected = _raise  # type: ignore[method-assign]
    assert rig.campaign.tick() is RigState.FAULT
    del rig.camera.motion_detected


def test_fault_writes_the_abandoned_audio_sidecar_at_the_next_tick() -> None:
    rig = _open_clip_rig()
    rig.audio.span = (_NOON, _NOON + timedelta(seconds=1.9))
    _fail_next_tick(rig)  # + 2 s
    assert rig.audio.open_segment is None
    rig.clock.advance(1)

    rig.campaign.tick()

    sidecar = rig.store.sidecars["audio-1"]
    assert (sidecar.start_utc, sidecar.end_utc) == (_NOON, _NOON + timedelta(seconds=1.9))
    assert sidecar.missing_inputs == ("colony",)


def test_fault_without_an_audio_span_ends_the_audio_sidecar_at_the_failed_tick() -> None:
    rig = _open_clip_rig()
    _fail_next_tick(rig)
    rig.clock.advance(1)

    rig.campaign.tick()

    assert rig.store.sidecars["audio-1"].end_utc == _NOON + timedelta(seconds=2)


def test_fault_closes_the_abandoned_clip_through_the_ring() -> None:
    rig = _open_clip_rig()
    rig.camera.motion = False
    _fail_next_tick(rig)  # + 2 s: the clip is stopped
    assert rig.camera.open_clip is None
    rig.clock.advance(1)
    rig.run(7)  # ticks + 3 s to + 9 s, within the ring
    assert "video-2" not in rig.store.sidecars

    rig.run(1)  # + 10 s: one ring after the fault

    sidecar = rig.store.sidecars["video-2"]
    assert sidecar.end_utc == _NOON + timedelta(seconds=2)
    assert sidecar.missing_inputs == ("colony",)


def test_release_within_the_ring_ends_the_abandoned_clip_at_the_release() -> None:
    rig = _open_clip_rig()
    _fail_next_tick(rig)
    rig.clock.advance(3)

    rig.campaign.close()

    assert rig.store.sidecars["video-2"].end_utc == _NOON + timedelta(seconds=5)


def test_abandoned_clip_whose_stop_failed_keeps_the_failed_tick_as_end() -> None:
    rig = _open_clip_rig()
    rig.camera.stop_clip = _raise  # type: ignore[method-assign]
    _fail_next_tick(rig)
    del rig.camera.stop_clip
    rig.clock.advance(3)

    rig.campaign.close()

    assert rig.store.sidecars["video-2"].end_utc == _NOON + timedelta(seconds=2)


def test_fault_with_a_failing_store_still_enters_fault_and_retries_the_sidecars() -> None:
    rig = _open_clip_rig()
    rig.store.write_sidecar = _raise  # type: ignore[method-assign]
    rig.audio.stop_segment = _raise  # type: ignore[method-assign]
    rig.camera.settings = _raise  # type: ignore[method-assign]
    rig.audio.settings = _raise  # type: ignore[method-assign]
    _fail_next_tick(rig)  # + 2 s
    del rig.audio.stop_segment, rig.camera.settings, rig.audio.settings
    rig.camera.motion = False  # no reopen, whose own flush would fail the tick
    assert rig.campaign.tick() is RigState.DEGRADED  # the queued sidecars fail; recording goes on
    del rig.store.write_sidecar
    rig.clock.advance(1)

    rig.campaign.tick()
    rig.campaign.close()

    assert rig.store.sidecars["audio-1"].end_utc == _NOON + timedelta(seconds=2)
    assert rig.store.sidecars["audio-1"].settings == {}
    assert rig.store.sidecars["video-2"].settings == {}


def test_failed_reopen_keeps_both_clips_sidecars() -> None:
    rig = _closed_clip_rig()
    rig.clock.advance(1)
    rig.camera.motion = True
    rig.store.write_sidecar = _raise  # type: ignore[method-assign]
    assert rig.campaign.tick() is RigState.FAULT  # + 9 s: video-3 opened, video-2's write failed
    del rig.store.write_sidecar
    rig.clock.advance(1)

    rig.campaign.close()

    assert rig.store.sidecars["video-2"].end_utc == _NOON + timedelta(seconds=1)
    assert rig.store.sidecars["video-3"].end_utc == _NOON + timedelta(seconds=10)
    assert set(rig.store.writes.values()) == {1}


def test_abandoned_clip_of_a_lost_camera_keeps_the_failed_tick_as_end() -> None:
    rig = _open_clip_rig()
    rig.camera.lost = True
    rig.audio.ok = False
    rig.store.write_sidecar = _raise  # type: ignore[method-assign]
    assert rig.campaign.tick() is RigState.FAULT  # + 2 s: both lost, the audio sidecar fails
    del rig.store.write_sidecar
    rig.clock.advance(3)

    rig.campaign.close()

    assert rig.store.sidecars["video-2"].end_utc == _NOON + timedelta(seconds=2)


def test_camera_loss_on_a_failed_tick_is_still_seen_at_the_next_one() -> None:
    rig = _open_clip_rig()
    rig.camera.lost = True
    rig.store.free_fraction = _raise  # type: ignore[method-assign]
    assert rig.campaign.tick() is RigState.FAULT  # fails before the health check
    del rig.store.free_fraction
    rig.audio.missing = ()  # only the camera loss can degrade the next tick
    rig.clock.advance(1)

    assert rig.campaign.tick() is RigState.DEGRADED  # RECORDING if the loss was swallowed


def test_unwritable_closing_clip_sidecar_does_not_stop_recording() -> None:
    rig = _closed_clip_rig()
    write = rig.store.write_sidecar

    def fails_for_video_2(path: str, metadata: SegmentMetadata) -> None:
        if path == "video-2":
            raise OSError("folder gone")
        write(path, metadata)

    rig.store.write_sidecar = fails_for_video_2  # type: ignore[method-assign]
    rig.run(6)  # the tick at + 13 s: the ring elapses, the write fails

    assert rig.campaign.tick() is RigState.RECORDING  # + 14 s
    assert rig.audio.open_segment is not None


def test_audio_sidecar_failed_at_rotation_keeps_its_last_sample() -> None:
    rig = _Rig()
    rig.run(600)
    first = _NOON + timedelta(seconds=0.2)
    last = _NOON + timedelta(seconds=599.7)
    rig.audio.span = (first, last)
    rig.store.write_sidecar = _raise  # type: ignore[method-assign]
    assert rig.campaign.tick() is RigState.FAULT  # + 600 s: rotation, the write failed
    del rig.store.write_sidecar
    rig.clock.advance(1)

    rig.campaign.tick()

    sidecar = rig.store.sidecars["audio-1"]
    assert (sidecar.start_utc, sidecar.end_utc) == (first, last)


def test_one_unwritable_sidecar_does_not_stop_recording() -> None:
    rig = _open_clip_rig()
    _fail_next_tick(rig)
    write = rig.store.write_sidecar

    def fails_for_audio_1(path: str, metadata: SegmentMetadata) -> None:
        if path == "audio-1":
            raise OSError("folder gone")
        write(path, metadata)

    rig.store.write_sidecar = fails_for_audio_1  # type: ignore[method-assign]
    rig.clock.advance(1)

    assert rig.campaign.tick() is RigState.DEGRADED  # colony mic still missing
    assert rig.audio.open_segment is not None


def _raise(*_: object) -> NoReturn:
    raise OSError("disk I/O error")


def test_outside_daylight_is_idle_and_closes_open_segments() -> None:
    rig = _Rig(now=_MIDNIGHT)

    assert rig.campaign.tick() is RigState.IDLE
    assert rig.audio.segments == []


def test_window_close_ends_recording() -> None:
    rig = _Rig()
    rig.campaign.tick()
    rig.clock.current = _NOON.replace(hour=23)

    assert rig.campaign.tick() is RigState.IDLE
    assert rig.audio.open_segment is None
    assert "audio-1" in rig.store.sidecars


def test_lost_microphone_degrades_and_video_goes_on() -> None:
    rig = _Rig()
    rig.campaign.tick()
    rig.audio.ok = False
    rig.camera.motion = True

    assert rig.campaign.tick() is RigState.DEGRADED
    assert rig.audio.open_segment is None
    assert rig.store.sidecars["audio-1"].missing_inputs == ("audio",)
    assert rig.camera.open_clip is not None


def test_silent_channel_is_degraded_and_recorded_in_sidecars() -> None:
    rig = _Rig()
    rig.audio.missing = ("colony",)
    rig.campaign.tick()
    rig.campaign.close()

    assert rig.campaign.state is RigState.DEGRADED
    assert rig.store.sidecars["audio-1"].missing_inputs == ("colony",)


def test_lost_camera_degrades_and_audio_goes_on() -> None:
    rig = _Rig()
    rig.camera.ok = False

    assert rig.campaign.tick() is RigState.DEGRADED
    assert rig.audio.open_segment == "audio-1"


def test_all_inputs_lost_is_fault_then_recovers() -> None:
    rig = _Rig()
    rig.camera.ok = rig.audio.ok = False
    assert rig.campaign.tick() is RigState.FAULT

    rig.camera.ok = rig.audio.ok = True

    assert rig.campaign.tick() is RigState.RECORDING


def test_low_disk_rotates_oldest_segments_without_motion() -> None:
    rig = _Rig()
    rig.store.free = 0.05
    rig.store.deletable = 3

    assert rig.campaign.tick() is RigState.RECORDING
    assert rig.store.deleted == 1


def test_disk_full_with_nothing_to_rotate_is_fault() -> None:
    rig = _Rig()
    rig.campaign.tick()
    rig.store.free = 0.01

    assert rig.campaign.tick() is RigState.FAULT
    assert rig.audio.open_segment is None


def test_close_releases_devices_and_closes_segments() -> None:
    rig = _Rig()
    rig.campaign.tick()

    rig.campaign.close()

    assert rig.camera.closed
    assert rig.audio.closed
    assert "audio-1" in rig.store.sidecars


def test_unsynced_clock_is_written_in_sidecars() -> None:
    rig = _Rig()
    rig.clock.clock_source = "unsynced"
    rig.campaign.tick()
    rig.campaign.close()

    assert rig.store.sidecars["audio-1"].clock_source == "unsynced"


@pytest.mark.parametrize("module", ["aristech.domain", "aristech.application"])
def test_core_layers_never_import_capture_libraries(module: str) -> None:
    import importlib
    import sys

    for name in ("picamera2", "sounddevice", "soundfile"):
        sys.modules.pop(name, None)
    importlib.import_module(module)
    importlib.import_module("aristech.application.use_cases.record_campaign")

    assert not {"picamera2", "sounddevice", "soundfile"} & set(sys.modules)


def test_adapter_error_is_fault_and_next_tick_retries() -> None:
    rig = _Rig()

    def broken(path: str) -> None:
        raise OSError("disk I/O error")

    rig.audio.start_segment = broken  # type: ignore[method-assign]
    assert rig.campaign.tick() is RigState.FAULT

    del rig.audio.start_segment
    assert rig.campaign.tick() is RigState.RECORDING


def test_input_lost_mid_segment_is_kept_in_the_sidecar() -> None:
    rig = _Rig()
    rig.campaign.tick()
    rig.audio.missing = ("colony",)
    rig.campaign.tick()
    rig.audio.missing = ()
    rig.campaign.tick()

    rig.campaign.close()

    assert rig.store.sidecars["audio-1"].missing_inputs == ("colony",)


def test_audio_segment_is_dated_from_the_samples_written() -> None:
    rig = _Rig()
    rig.campaign.tick()
    rig.clock.advance(20)
    first = _NOON + timedelta(seconds=0.5)
    last = _NOON + timedelta(seconds=20.1)
    rig.audio.span = (first, last)

    rig.campaign.close()

    sidecar = rig.store.sidecars["audio-1"]
    assert (sidecar.start_utc, sidecar.end_utc) == (first, last)


def test_clip_starts_at_its_first_frame_when_the_camera_reports_it() -> None:
    # #179: the file starts on a keyframe up to one GOP after the ring front.
    rig = _Rig()
    rig.camera.first_frame = _NOON - timedelta(seconds=7.4)
    rig.camera.motion = True
    rig.campaign.tick()
    rig.camera.motion = False
    rig.run(15)

    assert rig.store.sidecars[rig.camera.clips[0]].start_utc == _NOON - timedelta(seconds=7.4)


def test_clip_reopened_within_one_ring_ends_at_the_ring_front() -> None:
    # The old file ends at the ring front; the frames up to the new first keyframe are in neither.
    rig = _Rig()
    rig.camera.motion = True
    rig.run(1)
    rig.camera.motion = False
    rig.run(9)  # closed at _NOON + 5 s, still in the ring
    rig.camera.first_frame = _NOON + timedelta(seconds=2.6)
    rig.camera.motion = True

    rig.run(1)  # opens at _NOON + 10 s

    old, new = rig.store.sidecars["video-2"], rig.camera.clips[1]
    assert old.end_utc == _NOON + timedelta(seconds=2)
    rig.campaign.close()
    assert rig.store.sidecars[new].start_utc == _NOON + timedelta(seconds=2.6)


@pytest.mark.parametrize("offset", [-9.1, 0.1])
def test_first_frame_time_outside_the_ring_falls_back(offset: float) -> None:
    rig = _Rig()
    rig.camera.first_frame = _NOON + timedelta(seconds=offset)
    rig.camera.motion = True
    rig.campaign.tick()
    rig.camera.motion = False
    rig.run(15)

    assert rig.store.sidecars[rig.camera.clips[0]].start_utc == _NOON - timedelta(seconds=8)


def test_first_frame_time_just_before_the_ring_front_is_kept() -> None:
    # The pipeline latency can put a correct first frame slightly before tick − ring.
    rig = _Rig()
    rig.camera.first_frame = _NOON - timedelta(seconds=8.05)
    rig.camera.motion = True
    rig.campaign.tick()
    rig.camera.motion = False
    rig.run(15)

    assert rig.store.sidecars[rig.camera.clips[0]].start_utc == _NOON - timedelta(seconds=8.05)


def test_reopened_clip_starting_before_the_ring_front_does_not_overlap_the_old_one() -> None:
    rig = _Rig()
    rig.camera.motion = True
    rig.run(1)
    rig.camera.motion = False
    rig.run(9)  # closed at _NOON + 5 s, still in the ring
    rig.camera.first_frame = _NOON + timedelta(seconds=1.95)  # 50 ms before the ring front
    rig.camera.motion = True

    rig.run(1)  # opens at _NOON + 10 s

    assert rig.store.sidecars["video-2"].end_utc == _NOON + timedelta(seconds=1.95)
