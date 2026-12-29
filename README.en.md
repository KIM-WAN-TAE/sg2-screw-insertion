[한국어](README.md) · **English**　·　[Source history](SOURCES.md) · [Checks](.github/workflows/offline.yml)

# SG2 · Screw insertion and operator intervention

When the drill meets the screw, the next policy prediction can arrive late. I worked on two separate transitions. The controller must resume smoothly when a new action chunk arrives, and an operator taking over must start from the robot’s current pose.

I integrated relative control for the Mini Leader and updated the action timeline and waypoint interface. The [hardware study](https://github.com/ROBOTIS-GIT/docs/pull/136) reports team fastening results. This repository isolates command timing and operator handoff.

[![SG2 policy and teleoperation data flow](docs/architecture/system.svg)](docs/architecture/system.svg)

## Reproduce a 30 ms delay

Run with Python 3.12 and NumPy. The replay uses two synthetic channels and opens no robot connection.

```bash
python3 -m pip install numpy
python3 replay_timing.py
```

| Control rate | Missing ticks | Underrun events | Largest step on recovery |
|---|---:|---:|---:|
| 100 Hz | 3 | 1 | 0.150 |
| 200 Hz | 6 | 1 | 0.075 |

The channels change by one unit in opposite directions at 15 Hz. After the final target at 400 ms, the timeline returns `None` for 30 ms. Recovery starts at the held target. The step sizes above are in synthetic units.

## Follow the command paths

| Component | Design decision |
|---|---|
| [TTActionTimeline](runtime/main_runtime/tt_rtc_timeline.py) | Keep the policy queue at source rate so interpolation leaves the next inference prefix intact. |
| [CompatibilityBridge](official_relative_teleop/scripts/compatibility_bridge.py) | Track measured joints in standby and cancel pending presets before accepting a new enable request. |
| [Relative teleoperation](official_relative_teleop/README.md) | Connect a 50 Hz Mini Leader to a 100 Hz follower using the upstream relative mapping and QP solver. |
| [Waypoint editor](waypoint_telep/) | Preview approach paths and adjust timing by arm and segment. |

For the geometry and timing tests on Ubuntu 24.04, install `python3-pykdl python3-numpy python3-pytest` and run `/usr/bin/python3 -m pytest -q waypoint_telep/test/test_curve_generator.py runtime/tests`. Hardware operation also requires the [AI Worker arbiter](https://github.com/KIM-WAN-TAE/ai_worker/blob/14324daab8728bf873aaa8b9eb060738ddad14c9/ffw_bringup/ffw_bringup/command_source_arbiter.py) and a configured ROS 2 workspace.
