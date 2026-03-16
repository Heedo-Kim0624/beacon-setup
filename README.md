# nRF52840 Dongle BLE Beacon Firmware

nRF52840 USB Dongle(PCA10059)용 BLE 비콘 펌웨어입니다.
전원만 연결하면 자동으로 BLE Advertising을 시작하며, GUI 도구로 비콘 이름별 HEX 파일을 간편하게 생성할 수 있습니다.

## 주요 특징

- **Non-connectable BLE Advertising** — 전원 인가 즉시 자동 광고 시작
- **Dongle(PCA10059) 최적화** — 내부 RC 오실레이터 사용 (외부 32kHz 크리스탈 불필요)
- **GUI HEX 빌더** — 디바이스 이름만 입력하면 해당 이름의 HEX 파일 자동 생성
- **SoftDevice S140 v7.2.0** 기반
- **200ms 광고 간격**, Manufacturer Specific Data 포함

## 프로젝트 구조

```
beacon-setup/
├── main.c                          # 펌웨어 소스 코드
├── sdk_config.h                    # nRF5 SDK 설정 (RC 오실레이터 설정 포함)
├── Makefile                        # ARM GCC 빌드 스크립트
├── beacon_attendance_gcc_nrf52.ld  # 링커 스크립트 (S140 SoftDevice 영역 보호)
├── beacon_hex_builder.py           # GUI HEX 빌더 (Python/Tkinter)
├── HEX빌더.bat                     # GUI 실행 바로가기
└── nRF52840_비콘_펌웨어_가이드.md     # 상세 개발 가이드
```

## 사전 준비

### 필수 설치 항목

| 항목 | 버전 | 다운로드 |
|------|------|----------|
| nRF5 SDK | v17.1.0 | [Nordic Semiconductor](https://www.nordicsemi.com/Products/Development-software/nRF5-SDK/Download) |
| GNU ARM Toolchain | 10.3 | [ARM Developer](https://developer.arm.com/downloads/-/gnu-rm) |
| GNU Make | 3.81+ | 프로젝트에 포함 (`make-3.81.exe`) |
| Python | 3.10+ | [python.org](https://www.python.org/downloads/) |
| nRF Connect for Desktop | 최신 | [Nordic Semiconductor](https://www.nordicsemi.com/Products/Development-tools/nRF-Connect-for-Desktop) |

### SDK 설치

1. nRF5 SDK v17.1.0을 `Device/` 폴더에 압축 해제
2. SDK 내 `components/toolchain/gcc/Makefile.windows`에서 툴체인 경로 설정:

```makefile
GNU_INSTALL_ROOT := C:/Program Files (x86)/GNU Arm Embedded Toolchain/10 2021.10/bin/
GNU_VERSION := 10.3.1
GNU_PREFIX := arm-none-eabi
```

## 사용법

### GUI로 HEX 파일 생성 (권장)

1. `HEX빌더.bat` 더블클릭
2. 디바이스 이름 입력 (예: `BEACON-001`, 최대 20자)
3. **"HEX 파일 생성"** 버튼 클릭
4. 프로젝트 폴더에 `{입력한이름}.hex` 파일 생성됨

### 명령줄로 빌드

```bash
cd Device/nRF5_SDK_17.1.0_ddde560/projects/beacon_attendance/pca10056/s140/armgcc
make
# 결과: _build/nrf52840_xxaa.hex
```

디바이스 이름을 변경하려면 `main.c`에서 수정:

```c
#define DEVICE_NAME  "원하는이름"
```

## Dongle 플래싱 방법

nRF52840 Dongle은 J-Link가 없으므로 **USB DFU 방식**으로 플래싱합니다.

### 방법 1: nRF Connect Programmer (GUI)

1. **nRF Connect for Desktop** 실행 → **Programmer** 앱 설치
2. Dongle의 **리셋 버튼을 누른 채로 USB에 삽입** → DFU 모드 진입 (LED 빨간색 깜빡임)
3. Programmer에서 장치 선택
4. **Add file** → SoftDevice HEX (`s140_nrf52_7.2.0_softdevice.hex`) 추가
5. **Add file** → 펌웨어 HEX (`{이름}.hex`) 추가
6. **Write** 클릭

### 방법 2: nrfutil CLI

```bash
# DFU 패키지 생성
nrfutil pkg generate --hw-version 52 --sd-req 0x00 \
  --application {이름}.hex \
  --softdevice s140_nrf52_7.2.0_softdevice.hex \
  --application-version 1 \
  beacon_dfu_package.zip

# 플래싱 (DFU 모드로 연결 후)
nrfutil dfu usb-serial -pkg beacon_dfu_package.zip -p COM포트
```

## 동작 확인

1. 플래싱된 Dongle을 USB 전원에 연결
2. 스마트폰에서 **nRF Connect** 앱으로 BLE 스캔
3. 설정한 디바이스 이름 (예: `BEACON-001`)이 표시되면 정상

## 펌웨어 설정

### BLE 광고 간격

`main.c`에서 수정:

```c
#define NON_CONNECTABLE_ADV_INTERVAL  160   // 100ms (빠른 응답)
#define NON_CONNECTABLE_ADV_INTERVAL  320   // 200ms (기본값)
#define NON_CONNECTABLE_ADV_INTERVAL  1600  // 1초 (배터리 절약)
```

### TX Power (송신 출력)

`advertising_start()` 함수에서 광고 시작 전에 추가:

```c
int8_t tx_power = 0;  // -40, -20, -16, -12, -8, -4, 0, +3, +4, +8 dBm
sd_ble_gap_tx_power_set(BLE_GAP_TX_POWER_ROLE_ADV, m_adv_handle, tx_power);
```

| TX Power | 대략적 범위 | 용도 |
|----------|-----------|------|
| +8 dBm | 50m+ | 넓은 공간 |
| 0 dBm | 30m | 일반 사무실 (기본) |
| -8 dBm | 15m | 작은 공간 |
| -20 dBm | 5m | 근접 감지 |

## Dongle vs DK 주요 차이점

| 항목 | DK (PCA10056) | Dongle (PCA10059) |
|------|---------------|-------------------|
| 클럭 소스 | 외부 32kHz 크리스탈 | **내부 RC 오실레이터** |
| `NRF_SDH_CLOCK_LF_SRC` | 1 (XTAL) | **0 (RC)** |
| `NRF_SDH_CLOCK_LF_ACCURACY` | 7 (20ppm) | **1 (500ppm)** |
| 플래싱 방식 | J-Link / nrfjprog | **USB DFU** |
| 부트로더 | 없음 | MBR + Open Bootloader |

## 라이선스

이 프로젝트는 Nordic Semiconductor nRF5 SDK를 기반으로 합니다.
SDK 관련 코드는 Nordic Semiconductor의 라이선스를 따릅니다.
