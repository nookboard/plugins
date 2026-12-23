# Nookboard Plugins

[Nookboard Core](https://github.com/nookboard/core)의 공식 플러그인 모음입니다. 폴더 하나가 플러그인 하나입니다.
`main` 브랜치의 내용이 관리 화면의 스토어에 그대로 나타납니다. 업데이트를 내보내려면 `manifest.json`의 `version`을 올리세요.

| 플러그인 | 위젯 | 설명 |
|---|---|---|
| [`clock`](clock) | `digital` | 시간과 날짜, 날씨 |
| [`calendar`](calendar) | `month` | 이번 달 달력과 오늘 날짜 |
| [`pi-status`](pi-status) | `overview` | Pi의 온도, CPU, 메모리, 저장 공간, 켜진 시간. 전원 전압이 부족하면 경고 |
| [`weather`](weather) | `today`, `week` | 시간대별 날씨와 5일 예보 |
| [`andong-bus`](andong-bus) | `stop` | 안동 시내버스 정류장의 도착 예정 버스 |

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

### 안동 버스 설정

정류장마다 위젯을 하나씩 놓고, 위젯 설정에서 이름이나 여섯 자리 번호로 정류장을 찾아 고릅니다.
이름이 같은 정류장은 다음 정류장을 보고 구분하세요. 이름 검색은 코어 0.6.0부터 됩니다. 노선이 많은 정류장에서는 볼 노선만 적으세요.
"기점 출발"이 붙은 시각은 이 정류장에 오는 시각이 아니라 버스가 첫 정류장을 떠나는 시각입니다.

정류장 목록은 `andong-bus/stops.json`에 있습니다. 정류장이 바뀌면 `python3 tools/andong_stops.py`로 다시 만들고 `version`을 올리세요.

## 테스트

`core`를 이 저장소 옆에 받아 설치한 뒤 실행합니다.

```bash
../core/.venv/bin/pytest tests
```

모든 위젯과 테마를 한눈에 보고, 고치기 전과 비교할 수도 있습니다.

```bash
../core/.venv/bin/python tools/gallery.py /tmp/before
../core/.venv/bin/python tools/gallery.py /tmp/after --against /tmp/before
```

`/tmp/after/index.html`을 브라우저로 여세요. 브라우저가 그리므로 글자 모양은 Pi와 조금 다를 수 있습니다.
