# 의존성 관리

QMaxent의 모델링 엔진은 [elapid](https://github.com/earth-chris/elapid) Python
라이브러리입니다. elapid는 [rasterio](https://rasterio.readthedocs.io/),
[geopandas](https://geopandas.org/), [scikit-learn](https://scikit-learn.org/),
[matplotlib](https://matplotlib.org/), 그리고 수치 계산 패키지인 NumPy, SciPy, pandas와
함께 동작합니다. 이 가운데 일부는 QGIS에 이미 들어 있습니다. QMaxent는 **QGIS가 가진
패키지는 그대로 사용하고, 없는 패키지만** QGIS의 패키지와 맞는 버전으로 QMaxent 전용
폴더에 설치합니다. QGIS나 시스템 Python 안의 것은 바꾸지 않습니다(아래
[설치 위치와 방식](#install-location) 참고).

처음 한 번만 하면 되고, 보통 1분 안팎이면 끝납니다.

## 단계별 따라하기

### 1단계. QMaxent 의존성 패널 열기

플러그인을 설치하면 이 패널이 저절로 열립니다. 메뉴에서 언제든 다시 열 수도 있습니다.

![플러그인 메뉴에서 QMaxent와 QMaxent 의존성이 강조된 화면](images/steps/ko/i04_menu_qmaxent_deps.png){ .qm-shot width="562" }

1. **플러그인** 메뉴를 엽니다.
2. **QMaxent**에 마우스를 올립니다.
3. **QMaxent 의존성**을 누릅니다.

### 2단계. 의존성 설치

![설치 전 QMaxent 의존성 패널](images/steps/ko/d01_deps_not_installed.png){ .qm-shot width="380" }

1. **환경 상태**에 *Dependencies not installed*가 표시됩니다.
2. **의존성 설치 / 업데이트**를 누릅니다.

패널에는 QGIS의 것을 사용할 패키지와 QMaxent가 설치할 패키지가 나뉘어 표시됩니다.
없는 패키지는 [PyPI](https://pypi.org)에서 받아 패널 아래쪽에 표시된 경로
`~/.qgis_qmaxent`(Windows는 `%USERPROFILE%\.qgis_qmaxent`)에 설치됩니다. 설치 후 용량은
Windows와 macOS에서 약 150 MB이고, QGIS가 가진 패키지가 적은 Linux에서는 약 350 MB입니다.
일반 인터넷 환경에서 1~3분 걸립니다. 기다리는 동안 버튼 아래에 진행 막대와 설치 중인
패키지 이름이 표시됩니다.

![패키지를 설치하고 있는 QMaxent 의존성 패널](images/steps/ko/d02_deps_installing.png){ .qm-shot width="380" }

### 3단계. 준비 완료 확인

![설치가 끝나 초록색 준비 완료 상태가 표시된 QMaxent 의존성 패널](images/steps/ko/d03_deps_ready.png){ .qm-shot width="380" }

1. **환경 상태**가 초록색 *✓ QMaxent environment ready*로 바뀝니다. 패널을 닫고
   **QMaxent 분석**을 열면 됩니다.

## 환경 상태 메시지

| 메시지 | 의미 |
|---|---|
| ✗ **Dependencies not installed** | 처음 한 번 설치가 필요합니다 |
| ✓ **QMaxent environment ready** | 모두 설치되어 모델링을 시작할 수 있습니다 |
| ✗ **Dependencies need updating** | 플러그인 업그레이드로 패키지 목록이나 설치 방식이 바뀌었습니다. **의존성 설치 / 업데이트**를 다시 누르세요 |
| ⚠ **설치했습니다. QGIS를 다시 시작하면 완료됩니다.** | 설치는 끝났지만, 이전 QMaxent 버전의 패키지가 지금 QGIS 세션에 아직 올라와 있습니다(예: 플러그인을 방금 업그레이드한 경우). QGIS를 한 번 다시 시작하면 됩니다. 더 설치할 것은 없습니다 |

설치가 끝나면 QMaxent는 실행 중인 QGIS 안에서 패키지를 실제로 불러와 확인합니다.
**Maxent 실행**, 내보내기, **기존 모델 불러오기**를 누를 때도 같은 확인을 하고, Python
오류로 멈추는 대신 무엇을 하면 되는지(설치, 복구, 재시작) 알려 줍니다.

## 설치 위치와 방식 {#install-location}

QMaxent가 설치하는 패키지는 모두 `~/.qgis_qmaxent`(Windows는
`%USERPROFILE%\.qgis_qmaxent`) 안의 폴더 하나에 들어갑니다. 폴더 이름에는 QGIS의 Python
버전과 NumPy 계열이 들어갑니다(예: `env_py3.12_np1.26`, `env_py3.12_np2.4`). 그래서
NumPy 계열이 다른 QGIS를 두 개 설치해 써도 폴더가 따로 만들어져 서로 영향을 주지
않습니다.

| 운영체제 | 방식 | 설치 위치 (예) |
|---|---|---|
| Windows | QGIS 자체 Python의 pip로 없는 패키지만 QMaxent 폴더에 설치 (`pip install --target`), 별도 인터프리터 없음 | `%USERPROFILE%\.qgis_qmaxent\env_py3.12_np2.4\Lib\site-packages` |
| macOS | Windows와 같은 방식. QGIS.app 안에 있는 Python의 pip 사용 | `~/.qgis_qmaxent/env_py3.12_np2.5/lib/python3.12/site-packages` |
| Linux | QGIS Python의 패키지가 보이는 가상환경(`venv`)을 만들고 그 안의 pip로 없는 패키지만 설치. 배포판 Python에는 pip가 없는 경우가 많아 가상환경이 pip를 제공함. Debian과 Ubuntu는 `python3-venv` 패키지 필요 | `~/.qgis_qmaxent/env_py3.12_np1.26/lib/python3.12/site-packages` |

QMaxent는 설치한 패키지를 QGIS 안에서 불러오기만 하므로 자체 인터프리터가 필요
없습니다. Windows에서는 QGIS 3.44.15 이상에서 가상환경을 만들 수 없어("ensurepip ...
returned non-zero exit status 1") v0.2.0부터 이 방식을 쓰고, macOS의 QGIS.app 안
Python도 같은 문제가 있어 v0.2.1부터 같은 방식을 씁니다.

두 환경변수로 동작을 바꿀 수 있습니다. QGIS를 시작하기 전에 설정하세요.

| 환경변수 | 효과 |
|---|---|
| `QMAXENT_CACHE_DIR` | 기본 `~/.qgis_qmaxent` 대신 다른 위치에 설치 (예: 홈 폴더에 쓸 수 없거나 공간이 부족할 때) |
| `QMAXENT_FORCE_VENV=1` | Windows와 macOS에서도 가상환경 방식을 사용. 문제 해결 용도로만 쓰세요 |

## 사용하는 패키지와 설치하는 패키지

QMaxent에 필요한 패키지는 아래와 같습니다. 이 가운데 무엇이 QGIS의 것이고 무엇을
QMaxent가 설치했는지는 의존성 패널에 표시됩니다.

- **[elapid](https://github.com/earth-chris/elapid)**: Maxent 엔진(maxnet 알고리즘,
    공간 교차검증, 투영). 항상 QMaxent가 설치하며 1.0.3으로 고정
- **[scikit-learn](https://scikit-learn.org/)**: 교차검증, ROC, AUC. QMaxent가 설치
    (elapid 1.0.3과 맞는 1.5 계열)
- **[rasterio](https://rasterio.readthedocs.io/)**: 래스터 입출력
- **[geopandas](https://geopandas.org/)**, **pandas**: 출현 지점 벡터와 표 입출력
- **[numpy](https://numpy.org/)**, **[scipy](https://scipy.org/)**: 수치 연산 핵심
- **[matplotlib](https://matplotlib.org/)**: 반응곡선, ROC, Jackknife 그래프
- **rtree**, **tqdm**, **openpyxl**, **pyproj**와 작은 보조 패키지 몇 개

QGIS가 어떤 패키지를 갖고 있는지는 운영체제와 QGIS 버전에 따라 다릅니다. QGIS 3.44의
예는 다음과 같습니다.

| QGIS | QGIS의 것을 사용 | QMaxent가 설치 |
|---|---|---|
| Windows 설치본 3.44.3 | NumPy 1.26, SciPy, pandas, pyproj, Matplotlib, GeoPandas, openpyxl | elapid, scikit-learn, rasterio 1.4, rtree, tqdm |
| Windows 설치본 3.44.15 | NumPy 2.4, SciPy, pandas, pyproj, Matplotlib, GeoPandas, openpyxl | elapid, scikit-learn, rasterio 1.5, rtree, tqdm |
| macOS dmg 3.44.16 | NumPy 2.5, SciPy, pandas, pyproj, Matplotlib, GeoPandas, rasterio | elapid, scikit-learn, rtree, tqdm, openpyxl |
| Ubuntu 24.04 시스템 패키지 | NumPy 1.26, SciPy, pyproj, Matplotlib | elapid, scikit-learn, rasterio, pandas, GeoPandas, rtree, tqdm, openpyxl |

!!! note "NumPy를 따로 설치하지 않는 이유"
    실행 중인 QGIS는 플러그인이 시작되기 전에 자기 NumPy를 이미 불러옵니다. 하나의
    프로세스는 같은 패키지를 한 벌만 가질 수 있습니다. 플러그인이 더 새로운 NumPy와
    SciPy를 따로 설치하면, 새 SciPy가 QGIS의 옛 NumPy와 만나 학습이
    *"module 'numpy' has no attribute 'long'"* 같은 오류로 멈춥니다. v0.2.0에서 이런
    일이 생길 수 있었습니다. v0.2.1부터는 QGIS가 가진 패키지의 버전을 고정해 둔 채로
    없는 패키지의 버전을 고르므로, 모든 패키지가 QGIS가 불러온 NumPy와 맞습니다.

## v0.2.0 이하에서 업데이트한 경우

플러그인을 v0.2.1로 올리면 의존성 패널이 열리고 *Dependencies not installed*가
표시됩니다. 패키지를 새 폴더에 설치하기 때문입니다. **의존성 설치 / 업데이트**를 한 번
누르세요. 같은 QGIS 세션에서 이미 모델을 학습한 적이 있다면 설치 후
*설치했습니다. QGIS를 다시 시작하면 완료됩니다.*가 표시됩니다. QGIS를 다시 시작한 뒤
계속하면 됩니다.

이전 버전의 패키지 폴더(`venv_py3.12`, 약 590 MB)는 더 이상 쓰지 않습니다. 그대로 두어도
문제는 없고, 패널의 **이전 버전 패키지 폴더** 항목에 표시되며 **이전 폴더 삭제...**
버튼으로 지워 디스크 공간을 되찾을 수 있습니다. 삭제하기 전에 확인을 묻습니다.

## Remove Environment

**Remove Environment** 는 QMaxent 패키지 폴더 전체를 디스크에서 삭제합니다. QGIS의 패키지는 건드리지 않습니다. 다음과
같은 경우에 사용합니다:

- QMaxent를 더 이상 사용하지 않아 디스크 공간 확보
- 무언가 망가졌을 때 깨끗한 재설치 강제
- 다른 패키지 버전을 핀하는 다른 QMaxent 버전으로 전환

제거 후 상태 배너는 *Dependencies not installed* 로 돌아가고, **Install / Update
Dependencies** 가 다시 활성화됩니다.

## 문제 해결

??? warning "네트워크 또는 SSL 오류로 설치 실패"
    대부분 회사 프록시나 방화벽이 [PyPI](https://pypi.org) 를 차단하기 때문입니다.
    관리자에게 `pypi.org` 와 `files.pythonhosted.org` 허용을 요청하세요. 설치 도구는
    QGIS의 프록시 설정을 따르므로, **설정 → 옵션 → 네트워크** 를 구성하면 보통 해결됩니다.

??? warning "Windows에서 'ensurepip ... returned non-zero exit status 1' 오류"
    v0.1.x를 QGIS 3.44.15 이상의 Windows판에서 쓸 때 생기던 오류입니다. 플러그인을
    v0.2.0 이상으로 업데이트한 뒤 **Install / Update Dependencies** 를 다시
    클릭하세요. v0.2.0은 가상환경을 만들지 않고 QGIS 자체 pip로 설치하므로 이
    단계를 거치지 않습니다([설치 위치와 방식](#install-location) 참고).
    `QMAXENT_FORCE_VENV=1` 을 설정해 두었다면 해제하세요.

??? warning "학습이 \"module 'numpy' has no attribute 'long'\" 오류로 멈춤"
    NumPy 1.x가 들어 있는 QGIS에서 v0.2.0을 쓸 때 생기는 오류입니다. 패널에는 준비
    완료로 표시되지만, 플러그인이 설치한 새 SciPy가 QGIS가 불러온 NumPy와 맞지
    않습니다. 플러그인을 v0.2.1 이상으로 업데이트하고 **의존성 설치 / 업데이트**를 한 번
    누르세요. Python 콘솔에서 따로 조치할 필요는 없습니다.

??? warning "설치 중 디스크 공간 부족"
    설치 중에는 임시로 최종 크기의 약 두 배가 필요합니다. 홈 디렉터리가 있는 드라이브에
    최소 1 GB를 확보하고 다시 시도하세요.

??? warning "성공적인 설치 후에도 "No module named …" 오류"
    QGIS를 한 번 재시작하세요. 이전 설치본에서 불러온 패키지는 프로세스가 끝날 때까지
    메모리에 남습니다. v0.2.1부터는 패널이 직접 재시작을 안내합니다.

??? warning "플러그인은 시작되지만 Run Maxent 버튼이 비활성화"
    **Dependencies** 다이얼로그를 열어 상태가 초록인지 확인하세요. 초록이면 QGIS를
    재시작, 그렇지 않으면 **Install / Update Dependencies** 를 다시 클릭하세요.

## 패키지 폴더 보안 안내

QMaxent의 패키지 폴더는 Windows와 macOS에서는 QGIS 자체 Python의 pip로, Linux에서는
표준 Python `venv`로 채워지며, 어느 경우든 PyPI에서만 설치됩니다.
플러그인은 런타임에 원격 소스의 임의 코드를 실행하지 않습니다. 저장된 모델 파일
(`.pkl`)은 별도의 고려사항이며, 신뢰할 수 없는 소스의 pickle을 불러올 때의 보안
주의는 [모델 저장 및 재사용](saving-models.md)을 참고하세요.
