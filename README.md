# Nookboard Plugins

[Nookboard Core](https://github.com/nookboard/core)의 공식 플러그인 모음입니다. 폴더 하나가 플러그인 하나입니다.
`main` 브랜치의 내용이 관리 화면의 스토어에 그대로 나타납니다. 업데이트를 내보내려면 `manifest.json`의 `version`을 올리세요.

| 플러그인 | 위젯 | 설명 |
|---|---|---|
| [`clock`](clock) | `digital` | 시간과 날짜, 날씨 |
| [`world-clock`](world-clock) | `cities` | 최대 네 도시의 시각과 시차, 낮과 밤 |
| [`calendar`](calendar) | `month` | 이번 달 달력과 오늘 날짜, 한국 공휴일 |
| [`pi-status`](pi-status) | `overview` | Pi의 온도, CPU, 메모리, 저장 공간, 켜진 시간. 전원 전압이 부족하면 경고 |
| [`weather`](weather) | `today`, `week` | 시간대별 날씨와 5일 예보 |
| [`andong-bus`](andong-bus) | `stop` | 안동 시내버스 정류장의 도착 예정 버스 |
| [`home-assistant`](home-assistant) | `sensor`, `list` | Home Assistant의 센서 값과 기기 상태. 읽기만 하고 기기를 조작하지 않음 |

모두 플러그인 API 1을 씁니다.
테마 7종(여백, 포스터, 꽃잎, 물결, 픽셀, 공항, 창밖)은 모든 위젯에서 같고, 코어 0.8.0부터 코어에 있습니다.
플러그인에는 데이터와 배치만 두고 색이나 모양은 적지 않습니다. 테마를 고치거나 추가하는 방법은 [테마 문서](https://github.com/nookboard/core/blob/main/docs/themes.md)를 참고하세요.
`manifest.json`의 `core`보다 낮은 코어에는 설치되지 않으므로 코어를 먼저 배포하세요.

플러그인 작성법은 [플러그인 API 문서](https://github.com/nookboard/core/blob/main/docs/plugin-api.md)를 참고하세요.

## 외부 데이터

`clock`의 날씨는 [Open-Meteo.com](https://open-meteo.com/)의 데이터([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/))이며,
기온을 정수로 반올림해 표시합니다. 무료 API는 비상업용으로만 쓸 수 있습니다. 날씨는 기본으로 꺼져 있고,
켜면 선택한 지역의 좌표와 Pi의 IP 주소가 Open-Meteo로 전달됩니다.

`weather`도 Open-Meteo를 쓰며, 화면에 놓으면 바로 선택한 지역의 좌표와 Pi의 IP 주소가 전달됩니다.

`andong-bus`는 [안동시 버스정보시스템](https://bus.andong.go.kr)의 공개되지 않은 API를 씁니다. 예고 없이 바뀌거나 막힐 수 있습니다.
화면에 놓으면 정류장 ID와 Pi의 IP 주소가 전달됩니다. 다가오는 버스가 있으면 15초, 없으면 60초마다 새로 읽습니다.

`home-assistant`는 설정한 주소의 Home Assistant에만 연결합니다. 고른 엔티티의 상태를 10초마다 읽습니다.
설정에서 엔티티를 고를 때는 모든 엔티티의 상태와 방을 읽습니다.

### Home Assistant 설정

1. Home Assistant의 **사용자 프로필 → 보안**에서 장기 액세스 토큰을 만듭니다.
2. 위젯을 놓고, 위젯 설정 위에 나오는 **공통 설정**에서 Home Assistant 주소와 토큰을 입력합니다. 주소는 `http://192.168.0.10:8123`처럼 IP 주소로 적으세요.
   `http://`를 빼고 `192.168.0.10`만 적으면 포트 8123을 씁니다.
   토큰을 저장하면 연결 결과가 나옵니다. **연결 확인**으로 다시 확인할 수 있습니다(코어 0.13.0부터).
3. 엔티티 칸을 눌러 목록에서 고르거나 이름, 방, 종류(조명, 센서), 엔티티 ID로 찾습니다. 숨긴 엔티티와 진단용 엔티티는 맨 뒤에 나옵니다.
   값 하나를 크게 보려면 **Home Assistant 값**, 최대 네 개를 함께 보려면 **Home Assistant 목록**을 쓰세요.

토큰에는 만든 사용자의 권한이 그대로 있습니다. 플러그인은 상태를 읽기만 하지만, 토큰이 새면 기기도 조작할 수 있으니 공유하지 마세요.
토큰을 거절당하면 Home Assistant가 Pi를 차단하지 않도록 5분 뒤에 다시 시도합니다. 토큰을 고치면 바로 다시 연결합니다.

### 안동 버스 설정

정류장마다 위젯을 하나씩 놓고, 위젯 설정에서 이름이나 여섯 자리 번호로 정류장을 찾아 고릅니다.
이름이 같은 정류장은 다음 정류장을 보고 구분하세요. 이름 검색은 코어 0.6.0부터 됩니다. 노선이 많은 정류장에서는 볼 노선만 적으세요.
운행 중인 버스는 지금 있는 정류장과 남은 정거장 수를, 아직 출발하지 않은 버스는 종점을 "○○행"으로 보여 줍니다.
"기점 출발"이 붙은 시각은 이 정류장에 오는 시각이 아니라 버스가 첫 정류장을 떠나는 시각입니다.

정류장 목록은 `andong-bus/stops.json`에 있습니다. 정류장이 바뀌면 `python3 tools/andong_stops.py`로 다시 만들고 `version`을 올리세요.

### 공휴일

`calendar/backend/holidays.json`에 2036년까지의 한국 공휴일과 대체공휴일이 있습니다. 임시공휴일이 생기거나 법이 바뀌면 다시 만들고 `version`을 올리세요.

```bash
uv run --no-project --with holidays python tools/korean_holidays.py
```

## 테스트

`core`를 이 저장소 옆에 받고, 플러그인을 검사할 서버를 한 번 빌드한 뒤 실행합니다.

```bash
cargo build --release --manifest-path ../core/Cargo.toml
uv run --no-project --with pytest --with jsonschema pytest tests
```

모든 위젯과 테마를 한눈에 보고, 고치기 전과 비교할 수도 있습니다.

```bash
uv run --no-project tools/gallery.py /tmp/before
uv run --no-project tools/gallery.py /tmp/after --against /tmp/before
```

`/tmp/after/index.html`을 브라우저로 여세요. 브라우저가 그리므로 글자 모양은 Pi와 조금 다를 수 있습니다.

위젯이나 테마의 모양을 바꿨으면 관리 화면에 나오는 예시도 다시 만듭니다. 오래된 예시는 테스트가 찾아냅니다.

```bash
uv run --no-project tools/samples.py
```
