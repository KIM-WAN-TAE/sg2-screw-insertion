**한국어** · [English](README.en.md)　·　[원본 커밋과 라이선스](SOURCES.md) · [자동 검증](.github/workflows/offline.yml)

# SG2 · 드릴 나사 삽입과 원격조작

## 언제 사용하나요?

양팔 로봇으로 나사를 조일 때, 드릴이 나사에 닿는 순간 다음 동작 예측이 늦어질 수 있습니다. 이 코드는 느린 예측을 빠른 팔 제어 주기에 맞추고, 필요하면 작업자가 팔을 직접 조작할 수 있게 합니다.

> **예시** · 100 Hz 제어기는 10 ms마다 목표가 필요합니다. 예측이 30 ms 늦으면 세 번의 제어 주기가 비게 됩니다. 이때 보간 시간도 함께 멈춰야 새 목표를 받았을 때 팔이 앞으로 튀지 않습니다.

## 핵심 기능과 동작 원리

| 기능별 코드 | 처리 방식과 결과 |
| --- | --- |
| [주기 변환](runtime/main_runtime/tt_rtc_timeline.py#L215-L262) | 15 Hz로 도착하는 두 목표 사이에서 현재 시점의 관절 목표를 계산합니다. |
| [지연 복구](replay_timing.py#L7-L36) | 다음 목표가 없으면 `pop_action()`이 `None`을 반환합니다. 위치 제어기는 마지막 목표를 유지하고, 재개 첫 틱에도 같은 값을 씁니다. |
| [제어권 전환](official_relative_teleop/scripts/compatibility_bridge.py#L244-L322) | 작업자가 개입할 때 현재 팔 자세를 기준으로 잡아 이전 자동 동작이 다시 실행되는 것을 막습니다. |

**주요 기여** · Mini Leader 상대 조작을 연동하고 지연 복구 로직을 수정했습니다. 아래 재생 예제는 명령의 연속성을 확인합니다. [실물 체결 결과](https://github.com/ROBOTIS-GIT/docs/pull/136)는 팀의 별도 실험입니다.

[아키텍처](#시스템-아키텍처) · [빠른 실행](#빠른-실행)

<a name="system-architecture"></a>

## 시스템 아키텍처

**한국어** · [English](README.en.md#system-architecture)

자동 제어는 예측이 늦으면 **마지막 관절 목표에서 보간을 멈추고 같은 값에서 재개**합니다. 작업자가 개입하면 현재 팔 자세를 기준으로 수동 목표를 다시 계산합니다. 두 경로 중 중재기가 선택한 명령만 팔에 전달됩니다.

[![SG2 · 자동 제어와 수동 개입의 전환](docs/architecture/system.ko.svg)](docs/architecture/system.ko.svg)

<details>
<summary>단계별 동작 설명</summary>

1. **자동 제어** · 정책이 15 Hz 기준으로 예측한 동작 묶음을 큐에 넣습니다. `pop_action()`은 이웃한 두 목표 사이를 보간해 100 Hz 또는 200 Hz 제어 시점의 값을 꺼냅니다.
2. **지연 복구** · 다음 목표가 없으면 새 값을 만들지 않고 `None`을 반환합니다. 제어기는 마지막 목표를 유지합니다. 큐가 채워져도 첫 주기에는 그 값을 한 번 더 써서 건너뛴 시간만큼 팔이 튀지 않게 합니다.
3. **수동 개입** · Mini Leader의 상대 움직임을 양팔 목표로 바꿉니다. 브리지는 선택된 제어원과 피드백 시각을 확인하고, 대기 중에는 250 ms 이내에 받은 실제 관절값으로 기준을 갱신합니다.
4. **실행과 피드백** · AI Worker의 중재기가 선택한 한쪽 명령만 팔로워로 보냅니다. 선택 상태는 브리지로 돌아옵니다. 아래 재생 검사는 자동 경로의 시간 연속성만 확인합니다.

</details>

<details>
<summary>세부 처리 흐름 보기 · Mermaid</summary>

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
    classDef source fill:#f2f5f9,stroke:#728399,color:#2b435e,stroke-width:2px
    class A,B source
    classDef operation fill:#ebf4ff,stroke:#447bbc,color:#123f77,stroke-width:2px
    class C,D,H,I,J operation
    classDef decision fill:#fff5dc,stroke:#b7761a,color:#7a4505,stroke-width:2px
    class E,F,G decision
    classDef result fill:#e4f7f1,stroke:#238270,color:#085949,stroke-width:2px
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
<summary>관련 소스와 인터페이스</summary>

[`tt_rtc_timeline.py`](runtime/main_runtime/tt_rtc_timeline.py) · [`replay_timing.py`](replay_timing.py) · [`compatibility_bridge.py`](official_relative_teleop/scripts/compatibility_bridge.py)

</details>

## 빠른 실행

<details>
<summary>이 브랜치 내려받기</summary>

```bash
git clone --branch main --single-branch https://github.com/KIM-WAN-TAE/sg2-screw-insertion.git
cd sg2-screw-insertion
```

</details>

**Python 3.12 · NumPy** · 저장소 루트에서 실행합니다.

```bash
python3 -m pip install numpy
python3 replay_timing.py
```

30 ms 공백이 100 Hz에서는 3틱, 200 Hz에서는 6틱입니다. 둘 다 지연 이벤트는 한 번입니다. 합성 신호 테스트입니다.

### 실제 구동 조건과 순서

ROS 2 작업 공간에 `ffw_bringup`, KDL 및 [패키지 의존성](waypoint_telep/package.xml)을 준비합니다. 아래 명령은 로봇 명령 발행을 끈 채 미리보기를 엽니다. 관절 경로 계산에는 로봇 상태와 TF가 필요합니다.

```bash
colcon build --packages-select waypoint_telep
source install/setup.bash
ros2 launch waypoint_telep waypoint_telep.launch.py publish_enabled:=false ui_host:=127.0.0.1
```

## 작업 범위와 전체 코드 지도

이 레포지토리는 waypoint 편집기만 설명하는 프로젝트가 아닙니다. SG2 작업의
원본 구현은 [AI Worker `rl_intern_sg2` 브랜치](https://github.com/KIM-WAN-TAE/ai_worker/tree/rl_intern_sg2)와
[Cyclo Intelligence `feature/rl_playground_simplify` 브랜치](https://github.com/KIM-WAN-TAE/cyclo_intelligence/tree/feature/rl_playground_simplify)에
있으며, 이 레포지토리는 상대 텔레옵, 정책 타이밍, waypoint와 오프라인 검증을
하나의 작업 흐름으로 정리한 포트폴리오 뷰입니다.

| 영역 | 주요 코드 | 작업 내용 |
|---|---|---|
| 명령 중재·안전 복구 | [AI Worker `rl_intern_sg2`](https://github.com/KIM-WAN-TAE/ai_worker/tree/rl_intern_sg2) | 정책·텔레옵 명령 중재, camera zoom, watchdog recovery와 제어 진단을 SG2 작업에 맞게 수정 |
| 상대 텔레옵 | [`compatibility_bridge.py`](official_relative_teleop/scripts/compatibility_bridge.py), [`official_relative_teleop/`](official_relative_teleop/) | Mini Leader의 상대 자세 입력을 follower 제어로 연결하고, 개입·취소·재활성화 순서를 관리 |
| 정책 타임라인 | [`tt_rtc_timeline.py`](runtime/main_runtime/tt_rtc_timeline.py), [`replay_timing.py`](replay_timing.py) | 15 Hz policy chunk를 제어 주기로 보간하고, 지연·underrun 뒤 held target에서 안전하게 재개 |
| waypoint 계획 | [`waypoint_telep/`](waypoint_telep/) | 접근 경로, 팔별 구간, 속도와 목표 시간을 편집하고 preview-only 실행 지원 |
| 학습·추론 연계 | [Cyclo `feature/rl_playground_simplify`](https://github.com/KIM-WAN-TAE/cyclo_intelligence/tree/feature/rl_playground_simplify) | TT-RTC inference, RLT training, 카메라 preview를 SG2 작업의 상위 실행 흐름과 연결 |
| 검증 | [`runtime/tests/`](runtime/tests), [`waypoint_telep/test/`](waypoint_telep/test/), [`replay_timing.py`](replay_timing.py) | 타임라인, mock integration, 경로 곡선, UI와 30 ms 지연 복구를 장비 없이 검사 |

정책 타임라인은 대기 중인 동작을 보간합니다. 원격조작 브리지는 제어권과 팔로워 피드백의 유효 시간을 확인합니다. 두 경로 중 실제 팔로워를 구동할 입력은 상위 명령 중재기가 선택합니다.

## 30 ms 늦게 도착하는 동작 재현

Python 3.12와 NumPy만 사용합니다. 로봇으로 명령을 보내지 않습니다.

| 제어 주기 | 누락된 틱 | 지연 구간 | 재개 후 최대 변화량 |
|---|---:|---:|---:|
| 100 Hz | 3 | 1회 | 0.150 |
| 200 Hz | 6 | 1회 | 0.075 |

두 채널이 반대 방향으로 한 단위씩 변하는 합성 입력을 사용했습니다. 400 ms에 마지막 목표를 출력한 뒤 30 ms 동안 다음 목표가 없으면 타임라인이 `None`을 반환합니다. 새 동작이 도착하면 유지하던 목표에서 다시 시작합니다. 표의 변화량은 합성 입력 기준입니다.

## 제어 경로별 구현

| 코드 | 설계와 확인 지점 |
|---|---|
| [TTActionTimeline](runtime/main_runtime/tt_rtc_timeline.py) | 원본 동작 큐와 출력 시계를 분리합니다. 다음 추론에 전달할 동작은 원래 주기로 보관합니다. |
| [CompatibilityBridge](official_relative_teleop/scripts/compatibility_bridge.py) | 개입 대기 중 실측 관절을 추종합니다. 프리셋 취소와 재활성화 순서를 관리합니다. |
| [원격조작 구성](official_relative_teleop/README.md) | Mini의 50 Hz 입력과 100 Hz 팔 제어를 연결합니다. 상대 좌표 변환과 QP는 공식 구현을 사용합니다. |
| [경로 편집기](waypoint_telep/) | 접근 경로를 편집하고 팔별 구간과 속도를 조정합니다. |

Ubuntu 24.04에서는 `python3-pykdl`, `python3-numpy`, `python3-pytest` 설치 후 `/usr/bin/python3 -m pytest -q waypoint_telep/test/test_curve_generator.py runtime/tests`로 기하와 시간축 검사를 실행할 수 있습니다. 실물 제어에는 [AI Worker 명령 중재 노드](https://github.com/KIM-WAN-TAE/ai_worker/blob/14324daab8728bf873aaa8b9eb060738ddad14c9/ffw_bringup/ffw_bringup/command_source_arbiter.py)와 별도 ROS 2 환경이 필요합니다.
