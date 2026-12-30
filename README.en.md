[한국어](README.md) · **English**　·　[Source history](SOURCES.md) · [Checks](.github/workflows/offline.yml)

# SG2 · Screw insertion and operator intervention

## When to use it

During screw insertion, the next motion prediction can arrive late just as the drill touches the screw. This code feeds a fast arm controller from a slower policy and lets an operator take over.

> **Example** · A 100 Hz controller needs a target every 10 ms. A 30 ms delay leaves three ticks empty. Freezing the interpolation clock during that gap prevents a jump when the next prediction arrives.

## How it works

| Source by feature | What the code does |
| --- | --- |
| [Rate conversion](runtime/main_runtime/tt_rtc_timeline.py#L215-L262) | Interpolate between successive 15 Hz targets at each control tick. |
| [Delay recovery](replay_timing.py#L7-L36) | If the next target is missing, `pop_action()` returns `None`. Position control holds the last target. The first resumed tick repeats it. |
| [Operator takeover](official_relative_teleop/scripts/compatibility_bridge.py#L244-L322) | Use the measured arm pose as the reference when the operator intervenes and cancel stale commands. |

**My contribution** · I integrated Mini Leader relative control and revised the recovery logic. The replay checks command continuity. The [team hardware study](https://github.com/ROBOTIS-GIT/docs/pull/136) measures fastening success.

[Architecture](#system-architecture) · [Quick start](#quick-start)

## System architecture

[한국어](README.md#시스템-아키텍처) · **English**

When a prediction arrives late, **interpolation pauses and resumes at the last target**. On manual takeover, the bridge uses the arm’s measured pose as its reference. The arbiter forwards commands from only the selected source.

[![SG2 · Switching between policy and operator control](docs/architecture/system.svg)](docs/architecture/system.svg)

<details>
<summary>How each step works</summary>

1. **Schedule policy actions** · Queue action chunks sampled at 15 Hz. At each 100 or 200 Hz control tick, `pop_action()` interpolates between two neighboring targets.
2. **Recover from a delay** · Without the next endpoint the timeline returns `None`. The controller holds its last target. The first tick after refill repeats that target instead of jumping ahead by the elapsed delay.
3. **Handle takeover** · Convert relative Mini Leader motion to arm targets. The bridge checks source selection and feedback age. In standby it refreshes the reference from joint feedback less than 250 ms old.
4. **Route the command** · The AI Worker arbiter forwards one selected source to the follower and reports the selection back to the bridge. The standalone replay tests timing continuity on the policy path only.

</details>

<details>
<summary>View detailed flow · Mermaid</summary>

```mermaid
flowchart TB
    A(["TT-RTC policy · Action chunks · 15 Hz"])
    B(["Mini Leader · Relative input · 50 Hz"])
    C["TTActionTimeline · Keep the 15 Hz actions in a queue"]
    D["Relative controller · Convert leader motion to arm targets"]
    E{"pop_action() · Is a target ready at this control tick?"}
    F{"CompatibilityBridge · Teleop active and feedback &lt; 250 ms old?"}
    G(["Queue empty · Keep the last target"])
    H["Policy targets · Interpolate at 100 or 200 Hz"]
    I["JointTrajectory · /intervention/teleop/arm_*"]
    J["command_source_arbiter · Check both sources and select one"]
    K(["Follower arm · Execute the selected joint commands"])
    classDef source fill:#f3f7fb,stroke:#96b9de,color:#18324e,stroke-width:2px
    class A,B source
    classDef operation fill:#e0eaf5,stroke:#709fd2,color:#18324e,stroke-width:2px
    class C,D,H,I,J operation
    classDef decision fill:#bdd3ea,stroke:#3c7bbe,color:#162d46,stroke-width:2px
    class E,F,G decision
    classDef result fill:#22466d,stroke:#22466d,color:#ffffff,stroke-width:2px
    class K result
    classDef external stroke-dasharray:6 4
    class D,J external
    A -->|"push_actions"| C
    B -->|"change in pose"| D
    C -->|"next tick"| E
    D -->|"arm targets"| F
    E -->|"empty"| G
    E -->|"ready"| H
    F -->|"approved targets"| I
    H -->|"policy"| J
    I -->|"teleop"| J
    J -->|"selected source"| K
    G -.->|"resume when refilled"| C
    J -.->|"selected source"| F
```

</details>

<details>
<summary>Source files</summary>

[`tt_rtc_timeline.py`](runtime/main_runtime/tt_rtc_timeline.py) · [`replay_timing.py`](replay_timing.py) · [`compatibility_bridge.py`](official_relative_teleop/scripts/compatibility_bridge.py)

</details>

## Quick start

<details>
<summary>Get this branch</summary>

```bash
git clone --branch main --single-branch https://github.com/KIM-WAN-TAE/sg2-screw-insertion.git
cd sg2-screw-insertion
```

</details>

**Python 3.12 · NumPy** · From the repository root

```bash
python3 -m pip install numpy
python3 replay_timing.py
```

The synthetic 30 ms gap produces three missing ticks at 100 Hz and six at 200 Hz. Both runs count one gap.

### Run the full workflow

Use a ROS 2 workspace with `ffw_bringup`, KDL and the dependencies listed in [package.xml](waypoint_telep/package.xml). This starts the local preview with publishing disabled. Joint planning needs the robot state and TF tree.

```bash
colcon build --packages-select waypoint_telep
source install/setup.bash
ros2 launch waypoint_telep waypoint_telep.launch.py publish_enabled:=false ui_host:=127.0.0.1
```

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

The policy timeline interpolates queued actions. The teleoperation bridge checks the selected source and recent follower feedback. The upstream arbiter chooses which path may drive the follower.

## Reproduce a 30 ms delay

Run with Python 3.12 and NumPy. The replay uses two synthetic channels and opens no robot connection.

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
