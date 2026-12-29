**한국어** · [English](README.en.md)　·　[원본 커밋과 라이선스](SOURCES.md) · [자동 검증](.github/workflows/offline.yml)

# SG2 · 드릴 나사 삽입과 원격조작

드릴 끝이 나사에 닿을 때 다음 정책 출력이 늦어지면 어떻게 해야 할까? SG2에서는 **정책이 늦어졌을 때 목표를 이어 가는 문제**와 **사람이 팔 제어를 넘겨받는 문제**를 분리했습니다.

저는 Mini Leader의 상대 자세 조작을 연결하고, 작업자가 개입할 때 이전 목표가 재생되지 않도록 전환 로직을 다뤘습니다. 정책 출력 쪽에서는 15 Hz 동작을 보간하면서 원래 동작 순서를 유지하는 코드를 수정했습니다. [팀의 실물 체결 실험](https://github.com/ROBOTIS-GIT/docs/pull/136)과 아래의 제어 주기 검증은 평가 범위가 다릅니다.

[![SG2 policy and teleoperation data flow](docs/architecture/system.svg)](docs/architecture/system.svg)

## 30 ms 늦게 도착하는 동작 재현

Python 3.12와 NumPy만 사용합니다. 로봇으로 명령을 보내지 않습니다.

```bash
python3 -m pip install numpy
python3 replay_timing.py
```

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
