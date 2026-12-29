[한국어](README.md) · **English**　·　[Source history](SOURCES.md) · [Checks](.github/workflows/offline.yml)

# SG2 · Screw insertion and operator intervention

When the drill meets the screw, the next policy prediction can arrive late. I worked on two separate transitions. The controller must resume smoothly when a new action chunk arrives, and an operator taking over must start from the robot’s current pose.

I integrated relative control for the Mini Leader and updated the action timeline and waypoint interface. The [hardware study](https://github.com/ROBOTIS-GIT/docs/pull/136) reports team fastening results. This repository isolates command timing and operator handoff.

[![SG2 policy and teleoperation data flow](docs/architecture/system.svg)](docs/architecture/system.svg)

## Full task scope and code map

This repository documents more than the waypoint editor. The original SG2 work
lives in the [AI Worker `rl_intern_sg2` branch](https://github.com/KIM-WAN-TAE/ai_worker/tree/rl_intern_sg2)
and the [Cyclo Intelligence `feature/rl_playground_simplify` branch](https://github.com/KIM-WAN-TAE/cyclo_intelligence/tree/feature/rl_playground_simplify).
This repository presents the complete task flow across relative teleoperation,
policy timing, waypoint planning, and offline checks.

| Area | Main code | What I worked on |
|---|---|---|
| Command arbitration and recovery | [AI Worker `rl_intern_sg2`](https://github.com/KIM-WAN-TAE/ai_worker/tree/rl_intern_sg2) | Updated policy/teleoperation arbitration, camera zoom, watchdog recovery, and control diagnostics for SG2 |
| Relative teleoperation | [`compatibility_bridge.py`](official_relative_teleop/scripts/compatibility_bridge.py), [`official_relative_teleop/`](official_relative_teleop/) | Connected Mini Leader relative poses to follower control and managed intervention, cancel, and re-enable order |
| Policy timeline | [`tt_rtc_timeline.py`](runtime/main_runtime/tt_rtc_timeline.py), [`replay_timing.py`](replay_timing.py) | Interpolated 15 Hz policy chunks at the control rate and resumed safely from the held target after underruns |
| Waypoint planning | [`waypoint_telep/`](waypoint_telep/) | Edited approach paths, arm-specific segments, speed, and target timing with preview-only execution |
| Learning and inference context | [Cyclo `feature/rl_playground_simplify`](https://github.com/KIM-WAN-TAE/cyclo_intelligence/tree/feature/rl_playground_simplify) | Connected TT-RTC inference, RLT training, and camera previews to the SG2 task flow |
| Validation | [`runtime/tests/`](runtime/tests), [`waypoint_telep/test/`](waypoint_telep/test/), [`replay_timing.py`](replay_timing.py) | Tested the timeline, mock integration, path curves, UI, and 30 ms recovery without hardware |

The complete flow is `command arbitration → policy/teleoperation selection →
relative mapping → action-timeline interpolation → follower output → operator
handoff or recovery`. The project is therefore about a safe control pipeline
when policy delays and human intervention occur, not only about generating
waypoints.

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
