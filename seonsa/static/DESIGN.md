# 선사시대 화면 디자인 안내

땅은 위에서 내려다보고, 사람·짐승·나무·모닥불·움막·열차는 서 있는 모습(3/4 시점)으로 그립니다. 굵은 잉크 외곽선의 카툰풍이고, 그림은 모두 코드로 그립니다(외부 그림 파일 없음). 서버가 모든 판정을 하고 이 폴더는 그리기, 입력, 소리만 맡습니다.

## 자주 하는 수정

| 하고 싶은 것 | 고칠 곳 |
|---|---|
| 게임 속 색(땅, 물, 옷, 호랑이, 밤 어둠, 불빛) | `js/theme.js` |
| 화면이 얼마나 가까이 보이는지, 사람 크기 | `js/theme.js` 의 `viewMeters`, `viewMetersPhone`, `personScale` |
| 메뉴·버튼·글자 색, 둥근 정도, 글꼴 | `style.css` 맨 위 `:root` |
| 물건 아이콘 추가·수정 | `js/art/icons.js` 의 `ICON_PAINT` 에 한 줄. 없으면 이름 첫 글자 주머니가 나온다 |
| 새 직업의 겉모습 | `js/theme.js` 의 `jobs` (옷 색은 서버가 보내는 색과 같게) |
| 시작 화면 장면 | `js/ui/titlescene.js` 의 `TITLE_SCENE` |

고친 뒤에는 `/dev/gallery.html`(예: http://127.0.0.1:8770/dev/gallery.html)을 열면 모든 사람·짐승·물건 그림을 한 화면에서 확인할 수 있습니다. "밤"을 켜면 밤 색도 봅니다.

## 파일 나눔

`index.html` 이 아래 순서로 읽습니다. 모두 보통 스크립트라 위에서 만든 이름을 아래에서 씁니다.

- `js/theme.js`: 그림 색과 크기
- `js/core.js`: 공통 도구, 게임 상태 `S`, 강 모양 식(서버와 같음)
- `js/audio.js`: 소리 (즉석 합성)
- `js/art/kit.js`: 카툰 그림 도구(외곽선 칠하기, 그림자, 미리 그려 두기)
- `js/art/terrain.js`: 땅과 강
- `js/art/characters.js`: 사람 (직업별 옷·모자, 앞·옆·뒤, 걷기, 쓰러짐, 횃불)
- `js/art/creatures.js`: 호랑이, 사슴, 토끼
- `js/art/sprites.js`: 나무, 덤불, 마른풀, 돌, 부싯돌, 진흙, 모닥불, 무덤, 움막, 창고, 깃발, 열차 칸, 이름표
- `js/art/fx.js`: 홍수, 비·눈, 말풍선, 불티
- `js/art/icons.js`: 물건 아이콘
- `js/ui/titlescene.js`: 시작 화면 그림
- `js/ui/screens.js`: 시작·사고 장면·직업 고르기
- `js/ui/hud.js`: 게임 중 판(시계, 몸 상태, 목표, 가방, 만들기·기억·기록 창, 주변 행동)
- `js/net.js`: 서버 접속과 메시지 (`content` 메시지로 관리자 화면의 레시피·물건·직업 변경을 바로 반영)
- `js/input.js`: 키보드·터치 입력, 내 움직임 예측
- `js/render.js`: 한 장면 그리기(땅 → 서 있는 것들을 발밑 높이 순으로 → 어둠과 불빛 → 이름표·말풍선 → 날씨)

## 그리는 규칙

- 서 있는 것은 모두 **발밑**이 기준점입니다. 위로 그립니다.
- 화면 아래에 있는 것이 앞에 그려집니다(발밑 y 순서). 열차 칸처럼 긴 것은 `wreckSortKey` 가 앞뒤를 정합니다.
- 내가 나무·움막·열차 뒤에 들어가면 그 그림이 반투명해집니다.
- 많이 나오는 그림(나무, 덤불, 돌, 움막, 창고)은 `cachedSprite` 로 한 번 그려 두고 다시 씁니다.

## 글꼴 (자체 포함, SIL Open Font License 1.1)

- Jua: 버튼·제목·숫자 (`fonts/jua`)
- Black Han Sans: 게임 로고·큰 알림 (`fonts/black-han-sans`)
- Gowun Dodum: 본문 (`fonts/gowun-dodum`)

모두 Google Fonts 의 OFL 글꼴이며 @fontsource 5.3 패키지에서 woff2 파일만 가져왔습니다. 각 폴더에 라이선스 전문이 있습니다. 브라우저는 화면에 나오는 글자 조각만 내려받습니다.
