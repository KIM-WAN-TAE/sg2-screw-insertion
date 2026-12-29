"""Replay one late action chunk with synthetic targets and no ROS transport."""
import numpy as np

from runtime.main_runtime.tt_rtc_timeline import TTActionTimeline


def replay(hz, gap_ms=30):
    """Exercise both arm channels with opposite unit slopes in source time."""
    if gap_ms <= 0 or gap_ms * hz % 1000:
        raise ValueError("The gap must cover a positive whole number of control ticks")
    ticks = gap_ms * hz // 1000
    timeline = TTActionTimeline(source_hz=15, control_hz=hz)
    ramp = np.arange(17, dtype=float)
    actions = np.column_stack((ramp, -ramp))
    timeline.push_actions(actions[:7])
    # Six intervals at 15 Hz span 400 ms. Include the endpoint at t = 0.4 s.
    for _ in range(round(0.4 * hz) + 1):
        if timeline.pop_action() is None:
            raise ValueError("Unexpected early underrun")
    np.testing.assert_allclose(timeline.last_action, actions[6])
    for _ in range(ticks):
        if timeline.pop_action() is not None:
            raise ValueError("A target was emitted without an interpolation endpoint")
    timeline.push_actions(actions[7:])
    np.testing.assert_array_equal(timeline.peek_actions(), actions[7:])
    samples = [timeline.last_action] + [timeline.pop_action() for _ in range(hz // 5 + 1)]
    # The first resumed tick repeats the held anchor at relative time zero.
    np.testing.assert_allclose(samples[1], samples[0])
    delta = np.diff(samples, axis=0)
    stats = timeline.timing_stats
    if stats["underrun_events"] != 1 or stats["underrun_ticks"] != ticks:
        raise ValueError("The gap was counted incorrectly")
    if np.abs(delta).max() > 15 / hz + 1e-12 or np.any(delta[:, 0] < -1e-12):
        raise ValueError("Recovery jumped or reversed the synthetic ramp")
    np.testing.assert_allclose(samples[-1], actions[9])
    return ticks, float(np.abs(delta).max())


if __name__ == "__main__":
    for rate in (100, 200):
        missing, step = replay(rate)
        print(f"{rate} Hz | 1 gap | {missing} missing ticks | max step {step:.3f}")
