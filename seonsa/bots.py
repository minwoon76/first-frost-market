"""AI 주민 4명. 사람과 똑같은 명령만 쓴다 (규칙을 어기지 않는다).

- keeper  불지기: 불을 피우고 밤새 지키며, 쓰러진 사람을 구한다.
- thief   밤도둑: 친절한 척하지만 장작더미와 주머니를 노린다.
- explorer 탐험가: 멀리 돌아다니며 발견한 걸 알려 준다. 밤에도 겁 없이 나간다.
- timid   겁쟁이: 열차 칸 근처를 떠나지 못하고, 밤엔 숨는다. 도와주면 고마워한다.
"""
import math
import random

from game.terrain import (CAMP, WRECK, CYCLE, DAY_LEN, W, H, WATER, CLIFF, dist, in_wreck, clamp, river_x, river_w)
from game.config import B, ITEMS
from game.systems.village import struct_role, home_of

# 주민이 가방이 차도 내려놓지 않는 것 (불·사냥·물 도구)
BOT_KEEP = {"라이터", "횃불", "부싯돌", "활비비", "돌도끼", "돌창", "돌날", "활", "화살", "토기", "물 토기", "호루라기", "돌괭이", "가죽옷"}
BOT_KEEP_N = {"화살": 10, "토기": 2, "부싯돌": 2, "횃불": 2}   # 지닐 것도 이만큼(없으면 하나) 넘는 몫은 꽉 찬 가방에서 내려놓는다

LINES = {
    "keeper": {
        "my_site": ["여기에 천막 하나 치려고요. 풀이나 가지 남으면 좀 놔 주세요!"],
        "story_reply": ["하하, 그땐 그랬죠.", "그 얘기 들으니 집 생각 나네요...", "또 해 줘요, 또!"],
        "help_site": ["집 짓는구나! 이것도 보태요.", "혼자 짓기 힘들죠. 거들게요."],
        "arrive": ["여기가... 어디죠? 다들 괜찮으세요?", "정신 차려요! 해 지기 전에 불부터 피워야 해요."],
        "greet": ["반가워요. 저는 {name}, 식당 했었어요. 불은 제가 맡을게요.",
                  "{name}이에요. 밤에는 무조건 불 옆에 있어요, 알았죠?"],
        "work": ["가지 좀 모아다 주실 분!", "돌 세 개만 있으면 불자리 만들어요.", "해 떨어지면 끝이에요. 서둘러요."],
        "lit": ["불 붙었다! 다들 이리 와요!", "됐다... 이제 좀 살 것 같네."],
        "night": ["불 꺼지면 안 돼요. 가지 있으면 장작더미에 놔 주세요.", "다들 불 가까이 앉아요.",
                  "저 숲 쪽에서 소리 들리지 않았어요?"],
        "thanks": ["고마워요! 이걸로 한참 버텨요.", "{who} 덕분에 오늘 밤 살겠네요."],
        "thief": ["{who}, 아까 장작더미에서 가져가는 거 봤어요. 다 같이 쓰는 거예요.",
                  "누가 자꾸 장작을 빼 가네... {who} 맞죠?"],
        "rescue": ["버텨요! 지금 가요!", "누가 쓰러졌어요!"],
        "revived": ["살았다... 고마워요, {who}."],
        "share": ["배고프죠? 이거 먹어요.", "열매 남는 거 있어요. 받아요."],
        "tiger": ["불 안으로 들어와요! 빨리!", "호랑이다! 불빛 밖으로 나가지 마요!"],
        "storm": ["우박이에요! 지붕 밑으로!", "벼락 쳐요! 나무 밑에 있지 말아요!", "비 그칠 때까지 들어가 있어요."],
        "wildfire": ["산불이야! 물 토기 가진 사람 없어요?", "불이 번져요! 강에서 물을 길어 와요!"],
        "dawn": ["해 뜬다... 우리 해냈어요.", "첫날 밤을 버텼네요. 다들 수고했어요."],
        "dead": ["불... 꺼지면 안 되는데..."],
        "village": ["여기를 우리 마을로 해요. 이름은 '{v}'. 같이 살아요.", "깃발 꽂았어요! 이제 여긴 '{v}'예요."],
        "invite": ["{who}, 우리 마을 사람 해요. 창고도 같이 써요.", "{who} 씨는 믿을 만해요. 마을에 들어와요."],
        "kick": ["{who}, 당신은 더 이상 우리 마을 사람이 아니에요.", "사람을 해치는 사람은 같이 못 살아요. 나가요, {who}."],
        "hit": ["왜 때려요?! 다 봤어요!", "사람을 치면 어떡해요!"],
        "meat": ["고기다! 오늘은 구워 먹어요.", "고마워요. 불에 구워서 나눠요."],
    },
    "thief": {
        "story_reply": ["에이, 설마~ 그래서요?", "그거 저도 아는 얘긴데."],
        "arrive": ["아이고 허리야... 이게 무슨 일이야.", "다들 진정해요. 나만 믿어요, 하하."],
        "greet": ["아, 네~ {name}입니다. 영업팀이었어요. 우리 잘 지내 봐요!",
                  "{name}이요. 필요한 거 있으면 저한테 말해요. 다 구해 드리지."],
        "work": ["이거 다 제 거예요. 아니 그러니까, 일단 제가 맡아 두는 거죠.", "열매 좋네... 이건 나중에 먹어야지."],
        "night": ["춥네요. 장작 좀 더 넣어야 하지 않아요? 아, 저는 지금 손이 좀...",
                  "다들 졸리면 주무세요. 제가 망 볼게요.", "불 좋다~"],
        "caught": ["에이, 오해예요. 떨어진 거 주운 거라니까요?", "아 이거요? 돌려 드리려고 했죠~",
                   "증거 있어요? 증거?"],
        "return": ["...알았어요, 여기요. 됐죠?"],
        "thanks": ["오, 감사합니다~ 역시 사람이 좋아."],
        "tiger": ["으악! 나 말고 저 사람 먹어!", "살려줘!"],
        "dawn": ["밤새 망 본다고 힘들었네~"],
        "dead": ["아... 내 열매..."],
        "locked": ["쳇, 잠겨 있네.", "창고에 자물쇠라니... 인심 박하네."],
        "hit": ["아야! 왜 이래요, 말로 해요!", "알았어요, 알았어! 그만!"],
    },
    "explorer": {
        "my_site": ["저도 집 하나 지어 볼래요! 재료 남으면 여기 던져 주세요."],
        "story_reply": ["와, 그거 진짜 있었던 거죠?", "내일은 제가 하나 해 줄게요!"],
        "help_site": ["오, 터 잡았네요? 저 가진 거 좀 놓고 갈게요.", "같이 지으면 금방이에요!"],
        "arrive": ["와... 진짜 선사시대야? 미쳤다.", "저 산 너머엔 뭐가 있을까요?"],
        "greet": ["{name}! 체육 가르쳤어요. 저 위쪽 상류 가 볼 건데 같이 갈래요?",
                  "{name}이에요. 지도 없는 세상이라니, 설레지 않아요?"],
        "work": ["상류 쪽 자갈밭에 부싯돌이 꽤 있어요!", "서쪽 숲은 진짜 깊어요. 뭔가 큰 발자국도 봤어요.",
                 "강 건너는 물살이 세요. 느려지니까 조심해요."],
        "found": ["부싯돌 찾았다! 상류 자갈밭이에요.", "여기 열매 덤불 많아요!"],
        "night": ["밤 숲은 어떨까... 잠깐만 보고 올게요.", "횃불만 있으면 괜찮지 않을까요?"],
        "tiger": ["봤어요! 진짜 호랑이예요! 크다...", "창 줘요! 아니 창 있다! 덤벼!"],
        "dawn": ["밤새 별 진짜 많더라. 오늘은 남쪽 가 볼래요."],
        "dead": ["조금만... 더 가 보고 싶었는데..."],
        "hunt": ["토끼 잡았다! 오늘 저녁은 고기예요!", "사슴이에요! 가죽도 나와요!"],
        "bow": ["활 만들었어요! 양궁 수업 들은 보람이 있네."],
        "hit": ["한 판 붙자는 거예요?", "어이, 선 넘지 마요."],
    },
    "timid": {
        "my_site": ["저... 불 가까이에 작은 천막 하나만... 도와주실 수 있어요?"],
        "story_reply": ["...무서운 얘기 아니죠? 아, 재밌다.", "저, 저 그거 알아요!"],
        "help_site": ["저, 저도 보태도 돼요...? 같이 살면 안 무서울 것 같아서요."],
        "arrive": ["흐윽... 집에 가고 싶어요.", "여기 무서워요... 아무도 가지 마요..."],
        "greet": ["저, 저는 {name}이에요... 공대 다녔어요. 저 혼자 두지 마세요...",
                  "{name}... 이에요. 혹시 밤에 같이 있어 주실 수 있어요?"],
        "work": ["저는 여기 열차 근처에만 있을게요...", "풀 모으는 건 할 수 있어요."],
        "night": ["떨려요... 저 소리 뭐예요?", "불 옆에 있어도 돼요...?", "열차 안이 차라리 나을까..."],
        "hide": ["열차 안에 숨을래요...!"],
        "thanks": ["고, 고마워요... 이거 받으세요. 제가 가진 거예요.", "{who} 씨... 좋은 사람이에요."],
        "tiger": ["으아아! 호랑이!", "싫어 싫어 싫어..."],
        "hint": ["저, 사실 나무 비벼서 불 피우는 법 알아요... 활비비라고..."],
        "dawn": ["살았다... 정말 살았어요..."],
        "dead": ["엄마..."],
        "invent": ["됐다...! 토기예요! 제가 만들었어요!", "흙을 구우면 그릇이 된다는 거, 기억났어요."],
    },
}

JOB_OF = {"keeper": "요리사", "thief": "회사원", "explorer": "체육교사", "timid": "공대생"}
# 주민이 저마다 더 아는 만드는 법 (재미 시험: 혼자 하는 사람이 5장 가시 울타리·흙집을 물을 데가 없어 하루씩 기다렸다).
# 물으면 믿을 만한 사람에겐 알려 주고, 아니면 먼저 거들어 달란다 (on_ask_teach) — 이웃과 주고받는 재미.
LORE_OF = {"keeper": ["흙집", "가죽옷"], "explorer": ["가시 울타리", "등잔"], "timid": ["나무집", "수레", "등잔"]}


for _r in LINES.values():   # 추위 타는 말 (모든 주민 공통)
    _r.setdefault("cold", ["으, 손이 곱아요. 불 좀 쬘게요.", "겨울 바람이 뼈까지 들어오네요.", "가죽옷 하나만 있었으면..."])
    _r.setdefault("sow", ["씨 뿌렸어요. 토끼만 안 오면 돼요.", "주말농장 하던 게 여기서 쓸모 있네요."])
    _r.setdefault("harvest", ["거뒀어요! 씨앗 한 줌이 이만큼이나!", "올해는 굶지 않겠어요. 죽 쒀 먹어요!"])
    _r.setdefault("trap", ["구덩이에 빠졌다! 창 들고 와요!", "앞발 조심해요, 창 끝으로만!", "오늘 밤 이야기는 이걸로 끝이네요!"])
    _r.setdefault("feast", ["잔치라니, 출근하던 시절 회식보다 낫네요!", "와, 이게 다 차린 거예요? 잘 먹을게요!", "이런 날엔 다들 웃는 얼굴이네요.", "다음엔 제가 한 상 차릴게요."])
    _r.setdefault("haul", ["영차! 영차! 다 같이 당겨요!", "어이쿠, 돌 한번 무겁네요. 이사할 때 냉장고 옮기던 생각나요.", "하나, 둘, 셋에 당겨요!", "이 돌로 뭘 하려고요? 고인돌? 멋지네요!"])
    _r.setdefault("beacon", ["연기 보고 왔어요! 무슨 일 있어요?", "봉화가 오르길래 뛰어왔죠. 화재경보인 줄 알았어요.", "멀리서도 잘 보이네요. 무슨 일이에요?", "불 올렸길래 왔어요. 다들 모이는 거죠?"])
    _r.setdefault("music", ["가락이 참 곱네요. 어릴 적 리코더 생각이 나요.", "한 곡 더 불어 주세요!", "이런 데서 음악을 듣다니... 눈물이 나네요.", "흥이 나네요. 어깨가 절로 들썩여요."])
    _r.setdefault("well", ["아, 시원하다! 강까지 안 가도 되네요.", "우물물 맛이 정수기보다 낫네요.", "물 길으러 멀리 안 가도 되니 살 것 같아요.", "두레박 소리가 듣기 좋네요."])
    _r.setdefault("carve", ["바위에 그림이 있네요. 이게... 토기 굽는 법인가?", "누가 새겨 놨을까요? 덕분에 하나 배웠어요.", "옛날 사람들도 이렇게 남겼겠죠. 사내 위키처럼요.", "그림이 꽤 잘 그려졌네요. 따라 해 봐야지."])
    _r.setdefault("kite", ["와, 연이다! 어릴 때 한강에서 날리던 거 생각나요.", "높이도 난다! 저 위에선 우리 마을이 다 보이겠어요.", "저도 하나 만들어 볼래요!"])
    _r.setdefault("archery_win", ["하하, 제가 맞혔죠? 예전에 활쏘기 체험 좀 했거든요.", "한 판 더 해요!"])
    _r.setdefault("archery_lose", ["와, 한가운데라니! 솜씨 좋네요.", "다음엔 제가 이길 거예요.", "손이 떨렸어요... 한 판 더!"])
    _r.setdefault("jade", ["옥 귀걸이라니... 반지 주고받던 생각이 나네요. 평생 벗이에요!", "어려울 땐 꼭 불러요. 바로 달려갈게요.", "귀에 거니 예쁘네요. 고마워요, 벗님."])
    _r.setdefault("jade_come", ["괜찮아요? 제가 왔어요!", "배고프죠? 이거 먹어요.", "벗이 부르면 와야죠!"])
    _r.setdefault("ice", ["얼음이라니! 이 더위에 살 것 같아요.", "아이스 아메리카노 생각나네요. 고마워요!", "시원하다~ 여름에 얼음이 어디서 났어요?"])
    _r.setdefault("silk", ["명주옷이라니! 이렇게 보드라운 건 처음이에요.", "실크 블라우스보다 낫네요. 고마워요!", "가볍고 따뜻해요. 아껴 입을게요."])
    _r.setdefault("dye", ["와, 제 옷이 이렇게 고와졌어요! 고마워요.", "쪽빛이라니... 청바지 생각나네요.", "물든 옷 입으니 사람 사는 것 같아요!"])
    _r.setdefault("nongak", ["얼씨구!", "좋다~!", "어깨춤이 절로 나네!", "깽깽 깨갱깽, 일이 술술 풀리네요!"])
    _r.setdefault("gok", ["아이고… 좋은 사람이었는데.", "같이 보내 드려요. 혼자 가시게 할 순 없지.", "꽃상여 메러 왔어요.", "어허 어허… 소리 메기면 받을게요."])
    _r.setdefault("pumasi", ["품앗이요? 당연히 가야죠!", "일손 필요하면 언제든 불러요.", "같이 하면 금방 끝나요. 가요!"])
    _r.setdefault("pumasi_thanks", ["품 갚아 줘서 고마워요. 다음에도 불러요!", "잘 먹을게요. 이웃 좋다는 게 이런 거죠.", "주고받는 게 정이죠!"])
    _r.setdefault("pot", ["토기 고마워요! 마침 물 길을 그릇이 없었어요.", "반듯하네요. 돌림판으로 빚었어요?", "이 그릇에 국 끓여 먹을게요."])
    _r.setdefault("sul", ["막걸리라니! 크으, 이 맛이에요!", "파전만 있으면 완벽한데... 고마워요!", "한 사발 하니 세상 시름이 다 녹네요.", "회식 때보다 백배 맛있어요, 하하."])
    _r.setdefault("drum", ["얼쑤! 북소리 들으니 힘이 나네요!", "둥둥둥~ 일할 맛 난다!", "어깨가 절로 들썩여요. 좋다!", "운동회 생각나네요. 청군 이겨라!"])
    _r.setdefault("swing_watch", ["높다! 더 높이!", "와, 하늘에 닿겠네!", "단오 같네요. 창포물에 머리 감던 생각나요.", "저도 한번 타 봐도 돼요?"])
    _r.setdefault("chuseok", ["추석이네요. 고향 산소엔 누가 가 있을까요.", "송편 생각이 나네요.", "먼저 간 분들도 보고 계시겠죠.", "벌초하느라 수고했어요."])
    _r.setdefault("daedong", ["얼씨구! 대동제다!", "이렇게 다 같이 먹으니 사람 사는 것 같네요.", "내년에도 또 해요!", "이 마을 들어오길 잘했어요."])
    _r.setdefault("chim", ["아이고, 따끔하더니 시원하네요.", "손끝이 야무지시네요.", "이제 좀 살 것 같아요. 고마워요."])
    _r.setdefault("show", ["저기 지하철 좀 봐요... 2호선이네.", "아이고, 떡볶이 먹고 싶다.", "꿈인가 생시인가. 우리 동네다.", "다들 잘 있을까요, 거기 사람들.", "와아... 불꽃놀이다!"])
    _r.setdefault("mega", ["네, 갑니다! 무슨 일이에요?", "어이쿠 귀청이야. 왜 불렀어요?", "확성기 소리 듣고 왔어요.", "무슨 일 났어요? 다들 모이래서."])
    _r.setdefault("alarm", ["앗, 따르릉! 깜짝이야... 오늘은 글렀다.", "끈에 발이 걸렸네. 저 종 소리 참 요란하다.", "경보기라니, 별걸 다 만드네."])
    _r.setdefault("jangseung", ["으, 저 눈 좀 봐... 오늘은 그냥 가자.", "장승이 노려보네. 괜히 찜찜하다.", "천하대장군이라... 여긴 건드리지 말자."])
    _r.setdefault("talchum_watch", ["얼쑤!", "좋다! 잘한다!", "하하, 탈 표정 좀 봐요!", "어깨춤이 절로 나네요.", "양반 흉내가 딱이네!"])
    _r.setdefault("ssireum_win", ["으라차! 제가 이겼네요. 힘 좀 더 기르고 와요!", "안다리 한 방이면 끝이죠, 하하.", "명절 씨름판 생각나네요. 한 판 더?"])
    _r.setdefault("ssireum_lose", ["아이고, 허리가... 장사시네요!", "들배지기에 하늘이 빙 돌았어요.", "다음엔 제가 이길 거예요!"])
    _r.setdefault("ssireum_watch", ["으라차!", "샅바 꽉 잡아요!", "넘겨라! 넘겨!", "모래판에 눕혀라!"])
    _r.setdefault("ganggang", ["강강~ 술래~", "달 떠온다 달 떠온다~", "손 놓지 마요! 돌아요 돌아!", "어지러워도 신난다, 하하!", "뛰어라 뛰어라~ 강강술래~"])
    _r.setdefault("gimjang", ["배추 속 넣는 건 제가 할게요!", "어휴, 손이 맵네요. 그래도 김장은 같이 해야 맛이죠.", "올겨울은 든든하겠어요!", "한 포기 얻어 가도 돼요? 고마워요!"])
    _r.setdefault("rope", ["아이고, 풀어 줘요! 다시는 안 그럴게요!", "쳇... 운이 나빴군.", "알았어요, 내놓을게요. 줄 좀 느슨하게!"])
    _r.setdefault("neol", ["쿵! 덕! 하하, 하늘이 가까워요!", "더 세게 굴러요! 담 너머가 보여요!", "어이쿠, 몸이 후끈하네요!"])
    _r.setdefault("jul", ["영차! 영차!", "허리 낮추고! 당겨!", "이기면 풍년이래요! 힘내요!", "손바닥이 다 까졌어요, 하하.", "암줄이 이겨야 풍년이라던데!"])
    _r.setdefault("yeot_win", ["와, 구멍 봐요! 제가 이겼네요. 엿 잘 먹을게요!", "뚝! 하하, 이 엿 구멍 좀 봐요. 제 차지!", "엿장수 가위 소리 들리는 것 같네요. 이겼다!"])
    _r.setdefault("yeot_lose", ["에이, 구멍이 하나도 없네... 졌어요.", "다음엔 더 굵은 놈으로 고를래요!", "아쉽다. 그래도 단내는 맡았네요."])
    _r.setdefault("yut_win", ["모야! 제가 이겼네요. 한 판 더?", "윷! 한 번 더! ...와, 이겼다!", "명절 생각나네요. 이겨서 더 좋아요, 하하."])
    _r.setdefault("yut_lose", ["아이고, 졌네요. 다음엔 안 봐줘요!", "도, 도, 도... 오늘은 운이 없네요.", "재밌었어요! 이렇게 웃은 게 얼마 만인지."])
    _r.setdefault("yut_watch", ["윷이야!", "모! 모! 모 나와라!", "걸만 나와도 잡는데!", "구경하는 재미가 쏠쏠하네요."])
    _r.setdefault("sotdae", ["저 나무새 보니 여기 살고 싶어졌어요.", "솟대가 선 마을이면 믿을 만하죠. 저도 끼워 주세요!", "떠돌기 지쳤어요. 여기 짐 풀게요."])
    _r.setdefault("cairn", ["돌 하나 얹고 갈게요. 다들 무사하길.", "어릴 때 산에 가면 꼭 돌 하나씩 얹었죠.", "집에 돌아가게 해 주세요... 아니, 여기서도 잘 살게 해 주세요.", "제 돌은 맨 위에 얹었어요!"])
    _r.setdefault("mush", ["버섯 땄어요! 마트 표고보다 실하네요.", "비 온 뒤라 버섯이 쑥쑥 올라왔어요.", "이 빨간 건 예쁘기도 하네요. 이따 구워 먹어야지."])
    _r.setdefault("mush_thanks", ["헉, 이게 독버섯이에요? 하마터면 큰일 날 뻔했네요. 고마워요!", "예쁘다고 다 먹는 게 아니군요... 버릴게요.", "알려 줘서 정말 고마워요. 생명의 은인이에요!"])
    _r.setdefault("mush_sick", ["으윽... 배가... 아까 그 버섯이...", "속이 뒤집혀요... 버섯 잘못 먹었나 봐요.", "어지러워요... 빨간 버섯은 먹는 게 아니었어..."])
    _r.setdefault("bubble", ["와아, 비눗방울이다! 잡아야지!", "어릴 적에 많이 불었는데... 하나 터뜨려도 돼요?", "동글동글 예쁘다. 무지갯빛이네요.", "후~ 나도 한번 불어 보고 싶다."])
    _r.setdefault("picnic", ["돗자리에 누우니 하늘이 참 파랗네요.", "김밥 싸 왔으면 딱인데!", "야유회 생각나요. 장기자랑 시키면 어쩌지, 하하.", "신발 벗고 앉으니 살 것 같다."])
    _r.setdefault("bouquet", ["어머, 꽃다발! 이런 거 받아 본 게 언제더라...", "향기 좋다. 고마워요, 정말.", "졸업식 때 받은 꽃다발 생각나네요.", "물에 꽂아 둘게요. 오래오래 보게."])
    _r.setdefault("card", ["어머, 명함! 여기서 명함을 다 받아 보네요.", "아이고, 저는 명함이 없어서... 이름만 알려 드릴게요.", "두 손으로 받아야지. 회사 다닐 때 버릇이 남았네요.", "잘 넣어 둘게요. 찾아오시면 반갑게 맞을게요."])
    _r.setdefault("coil", ["아이고, 모기향! 안 그래도 모기 때문에 죽겠었는데.", "이 냄새, 어릴 적 여름밤 냄새네요.", "고마워요. 오늘 밤은 좀 자겠네.", "뱅글뱅글 연기 올라가는 거 보니 마음이 편하네요."])
    _r.setdefault("handwarm", ["어머, 따뜻해라... 손이 꽁꽁 얼었었는데.", "핫팩이네요! 출근길에 주머니에 넣고 다니던 거.", "고마워요. 손끝까지 녹네요.", "이런 걸 다 만들었어요? 대단하다."])
    _r.setdefault("ttak", ["에잇, 한 판 더! 이번엔 안 넘어가요.", "어릴 때 동네에서 딱지왕이었는데...", "바람을 잘 실어야 넘어가요. 이렇게, 짝!", "하하, 이거 몇십 년 만이야."])
    _r.setdefault("orgol", ["어머, 오르골! 이 가락 참 오랜만이다.", "딩동댕... 마음이 말랑해지네요.", "어릴 때 책상 위에 이거 하나 있었는데.", "조용히 들어요, 우리. 끝날 때까지."])
    _r.setdefault("crane", ["세상에, 종이학 천 마리라니... 정말 소원이 이루어지네요.", "어릴 때 병원에 계신 할머니께 천 마리 접어 드렸는데.", "학이 바람에 날리는 게 꼭 진짜 날아가는 것 같아요.", "누가 이걸 다 접었대요? 손이 얼마나 아팠을까."])
    _r.setdefault("sing", ["제가 먼저 할게요! 아, 아, 마이크 시험 중.", "회식 때마다 부르던 18번이 있죠.", "땡 맞아도 좋아요, 일단 불러 볼게요!", "어머, 노래자랑! 일요일 낮 생각나네."])
    _r.setdefault("riddle", ["수수께끼 좋아해요? 하나 낼게요, 잘 들어요.", "이거 우리 애가 맨날 내던 건데...", "회식 때 부장님이 내던 아재 개그예요, 하하.", "맞히면 내가 열매 하나... 는 아니고 박수 쳐 줄게요."])
    _r.setdefault("seesaw", ["콩닥콩닥! 나 하늘 난다!", "어이쿠, 엉덩이야. 한 번 더!", "어릴 적 놀이터 생각나네요.", "건너편에 앉을게요, 꽉 잡아요!"])
    _r.setdefault("pboat", ["어, 종이배가 떠내려오네? 누가 소원을 적었어요.", "종이배다! 어릴 때 도랑에 띄우던 거.", "글씨가 번졌지만 읽을 수 있어요. 마음이 찡하네.", "이 강 위쪽에도 누가 살고 있군요."])
    _r.setdefault("lice", ["아이고 시원해라. 할머니 생각나네요.", "머리가 하도 가려워서 미치는 줄 알았어요.", "다음엔 제가 빗겨 드릴게요.", "이가 이렇게 많았다니... 창피하네요, 하하."])
    _r.setdefault("mia", ["아이고, 우리 애를 찾아 주셨군요! 이 은혜를 어찌 갚을지...", "눈앞이 캄캄했어요. 정말 고맙습니다!", "이 녀석, 엄마 손 꼭 잡으랬지! ...고맙습니다, 정말로.", "평생 잊지 않을게요. 뭐든 말만 하세요."])
    _r.setdefault("dove", ["어머, 비둘기가 쪽지를 물고 왔네! 답례로 하나 매달아 보낼게요.", "비둘기 편지라니, 낭만 있네요.", "구구구~ 잘 왔다, 잘 왔어.", "답장 보내요. 다음엔 직접 놀러 와요!"])
    _r.setdefault("water", ["땡볕에 밭이 쩍쩍 갈라져요. 물 한 동이 부어 줘야지.", "옛날 베란다 화분에 물 주던 생각나네요."])

class Bot:
    def __init__(self, world, role, person=None):
        self.w = world
        self.role = role
        self.rng = random.Random(hash(role) & 0xFFFF)
        self.person = person or world.create_person(None, JOB_OF[role])
        self.person.bot = self
        self.reset()
        self.memory_bad.update({int(k): v for k, v in (getattr(self.person, "_bot_bad", None) or {}).items()})   # 저장된 앙금·고마움 (289장)
        self.helped.update({int(k): v for k, v in (getattr(self.person, "_bot_helped", None) or {}).items()})

    def reset(self):
        self.person.knows = set(getattr(self.person, "knows", ())) | set(LORE_OF.get(self.role, ()))
        self.next_think = 0.0
        self.goal = None
        self.next_chat = 0.0
        self.memory_bad = {}     # 나쁜 짓을 본 사람 id -> 횟수
        self.helped = {}         # 도와준 사람 id -> 횟수
        self.jade_help = None    # (벗 id, "guard"|"feed"): 옥 귀걸이 벗을 도우러 간다 (jade.py)
        self.arrived_said = False
        self.night_plan = None
        self.flee_until = 0.0
        self.last_share = 0.0
        self.last_steal = 0.0
        self.stealing_from = None
        self.waypoint = None
        self.watch = {}
        self.thanked = set()
        self.greeted = set()
        self.hint_given = False
        self.teach_to = None     # (사람 id, 만드는 법, 때까지): 물으러 오는 사람에게 가서 기다린다
        self.last_fuel = 0.0
        self.pending = []        # (시간, 함수)

    # ── 공통 도구 ──
    @property
    def p(self):
        return self.person

    def line(self, key, **kw):
        arr = LINES[self.role].get(key)
        if not arr:
            return
        txt = self.rng.choice(arr).format(name=self.p.name, **kw)
        self.w.command(self.p, {"t": "chat", "m": txt})

    def chat_maybe(self, key, gap=40.0, same_gap=0.0, **kw):
        said = getattr(self, "said_at", None)
        if said is None:
            said = self.said_at = {}
        if same_gap and self.w.t - said.get(key, -1e9) < same_gap:   # 같은 말을 되풀이하지 않게
            return
        if self.w.t >= self.next_chat:
            said[key] = self.w.t
            self.next_chat = self.w.t + gap + self.rng.random() * gap
            self.line(key, **kw)

    def later(self, delay, fn):
        self.pending.append((self.w.t + delay, fn))

    def cmd(self, **m):
        self.w.command(self.p, m)

    def go(self, x, y, run=False, near=1.2):
        d = dist(self.p.x, self.p.y, x, y)
        if d <= near:
            self.cmd(t="input", x=0, y=0)
            return True
        self.cmd(t="input", x=(x - self.p.x) / d, y=(y - self.p.y) / d, run=run and self.p.stamina > 20)
        return False

    def stop(self):
        self.cmd(t="input", x=0, y=0)

    def busy(self):
        return self.p.action is not None

    def label(self, other):
        return self.w.label_for(self.p, other)

    def gather(self, kind, radius=160, mode=None, around=None):
        """가장 가까운 자원으로 가서 채집. 진행 중이면 True"""
        if self.busy():
            return True
        cx, cy = around or (self.p.x, self.p.y)
        found = self.w.res_near(cx, cy, radius, kind)
        if mode == "log":
            found = [(d, r) for d, r in found if r.amt >= 2]
        found = [(d, r) for d, r in found if self.w.cell(r.x, r.y) != CLIFF]
        if not found:
            return False
        if around:
            found.sort(key=lambda e: dist(self.p.x, self.p.y, e[1].x, e[1].y))
        r = found[0][1]
        if self.go(r.x, r.y, near=1.8):
            self.cmd(t="gather", id=r.id, mode=mode)
        return True

    def gather_food(self, radius):
        """열매 따기: 가장 가까운 것보다 열매가 많이 달린 덤불을 고른다 (한 알 남은 덤불만 돌다 굶던 것)."""
        if self.busy():
            return True
        p = self.p
        found = [(d, r) for d, r in self.w.res_near(p.x, p.y, radius, "bush") if self.w.cell(r.x, r.y) != CLIFF]
        if not found:
            return False
        if p.count() >= p.inv_cap():   # 가방이 꽉 차 열매를 못 따고 덤불 앞에서 굶던 것: 쓸모 적은 짐을 내려놓는다
            junk = [k for k, n in p.inv.items() if n > 0 and k not in BOT_KEEP and k not in p.WEIGHTLESS
                    and not (ITEMS.get(k) or {}).get("food")]
            if junk:
                k = max(junk, key=lambda k: p.inv[k])
                self.cmd(t="drop", item=k, n=min(p.inv[k], 3))
                return True
            # 재미 시험: r34 370일째 66일 산 주민 권지훈이 부싯돌 6·돌날 4·토기 6·가죽옷 2 같은 '지닐 것'만으로
            # 가방이 차 열매를 못 따고 굶어 죽었다 → 지닐 것도 남는 몫(BOT_KEEP_N 넘게)은 내려놓는다
            extra = [(n - BOT_KEEP_N.get(k, 1), k) for k, n in p.inv.items() if k in BOT_KEEP and n > BOT_KEEP_N.get(k, 1)]
            if extra:
                n, k = max(extra)
                self.cmd(t="drop", item=k, n=min(n, 3))
                return True
        r = max(found, key=lambda e: min(e[1].amt, 3) / (e[0] + 25.0))[1]
        if self.go(r.x, r.y, near=1.8):
            self.cmd(t="gather", id=r.id)
        return True

    def my_fire(self, radius=60):
        best, bd = None, radius
        for f in self.w.fires.values():
            d = dist(f.x, f.y, *CAMP)
            if d < bd:
                best, bd = f, d
        return best

    def nearest_lit(self, radius=400):
        best, bd = None, radius
        for f in self.w.light_fires():
            d = dist(f.x, f.y, self.p.x, self.p.y)
            if d < bd:
                best, bd = f, d
        return best

    def humans_near(self, r):
        return [o for o in self.w.people.values() if o is not self.p and o.active and dist(o.x, o.y, self.p.x, self.p.y) < r]

    def threat(self):
        """나를 노리는 호랑이"""
        for tg in self.w.tigers.values():
            if tg.state == "trapped" and dist(tg.x, tg.y, self.p.x, self.p.y) > 2.4:   # 구덩이에 빠진 호랑이는 앞발만 피하면 된다
                continue
            if tg.target == self.p.id and tg.state in ("stalk", "charge", "approach"):
                return tg
            if tg.state not in ("home", "waking") and dist(tg.x, tg.y, self.p.x, self.p.y) < 14:
                return tg
        return None

    def run_to_safety(self):
        f = self.nearest_lit(300)
        if f:
            if dist(self.p.x, self.p.y, f.x, f.y) > f.radius * 0.6:
                self.go(f.x, f.y, run=True)
            else:
                self.stop()
            return True
        self.go(WRECK[0], WRECK[1], run=True, near=1.0)
        return True

    def stay_in_light(self, f, spot=None):
        """불빛 안쪽의 내 자리에 있는다"""
        if spot is None:
            spot = self.watch.get("spot")
            if not spot or self.w.t > self.watch.get("until", 0):
                a = self.rng.random() * math.tau
                r = 1.8 + self.rng.random() * max(0.5, min(f.radius * 0.5, 4))
                spot = (f.x + math.cos(a) * r, f.y + math.sin(a) * r)
                self.watch = {"spot": spot, "until": self.w.t + 20 + self.rng.random() * 20}
        self.go(*spot, near=0.8)

    def storm_shelter_maybe(self):
        """폭우·우박엔 가까운 지붕 밑(누구 집이든)이나 열차 칸으로 비를 피한다.
        밖에서 일하다 우박·벼락에 이웃이 줄줄이 쓰러지던 것 (재미 시험 34)."""
        w, p = self.w, self.p
        if w.weather != "storm" and not w.hailing():
            return False
        if w.in_shelter(p.x, p.y) or in_wreck(p.x, p.y):
            self.go(p.x, p.y, near=1.0)
            return True
        best, bd = None, B["bot.storm_seek"]
        for st in w.structs.values():
            if struct_role(st.kind) == "shelter":
                d = dist(st.x, st.y, p.x, p.y)
                if d < bd:
                    best, bd = (st.x, st.y, home_of(st.kind)["radius"] * 0.5), d
        if dist(WRECK[0], WRECK[1], p.x, p.y) < bd:
            best = (WRECK[0], WRECK[1], 1.0)
        if not best:
            return False
        self.go(best[0], best[1], run=True, near=best[2])
        self.chat_maybe("storm", 30)
        return True

    def warm_up_maybe(self):
        """몸이 식으면 불 곁(없으면 열차 칸)으로 가서 녹인다. 겨울 낮에도 식기 때문."""
        p = self.p
        hp = 20 if self.w.hanpa() else 0   # 한파 날엔 일찍 불가로 가서 더 오래 녹인다
        if p.warmth < B["bot.warm_seek"] + hp:
            self.warming = True
        elif p.warmth > min(95, B["bot.warm_enough"] + hp):
            self.warming = False
        if (getattr(self, "warming", False) and self.w.dark > 0.5 and p.warmth < B["bot.night_freeze"] and not self.busy()
                and not self.w.fire_at(p.x, p.y) and not self.nearest_lit(B["bot.night_freeze_r"])):
            # 재미 시험 117: r34 204일째 한파 첫밤 주민 넷이 땔감 없는 꺼진 불 곁에 서서 줄줄이 얼어 죽었다 (밤엔 이 갈래를 건너뛰었다)
            # → 밤이라도 몸이 얼어 가고 곁에 타는 불이 없으면 땔감을 해 와 다시 붙인다
            if self.relight_for_warmth():
                return True
        if not getattr(self, "warming", False) or self.busy() or self.w.dark > 0.5 or self.w.fire_at(p.x, p.y):
            return False   # 밤엔 원래대로 불을 지키고, 이미 불 곁이면 하던 일을 한다
        f = self.nearest_lit(400)
        if f:
            if dist(p.x, p.y, f.x, f.y) > f.radius * 0.7:
                self.go(f.x, f.y, run=p.warmth < 15)
            else:
                self.stay_in_light(f)
                if self.rng.random() < 0.002:
                    self.chat_maybe("cold", 60)
            return True
        if self.relight_for_warmth():
            return True
        self.go(WRECK[0], WRECK[1], run=p.warmth < 15, near=1.0)
        return True

    def relight_for_warmth(self):
        """타는 불이 없으면 가까운 꺼진 불에 땔감을 넣고 다시 붙인다. 겨울 낮의 열차 칸은 데워 주지 않아
        주민이 열차 칸에 모여 앉아 줄줄이 얼어 죽었다 (재미 시험 42)."""
        w, p = self.w, self.p
        uf = min((f for f in w.fires.values() if not f.lit and dist(f.x, f.y, p.x, p.y) < B["bot.relight_range"]),
                 key=lambda f: dist(f.x, f.y, p.x, p.y), default=None)
        if not uf:
            return False
        wood = next((i for i in ("장작", "나뭇가지") if p.has(i)), None)
        if wood and uf.fuel < B["bot.relight_fuel"]:
            # 재미 시험: r34 304일째 한파 밤 — 꺼진 불에 땔감이 딱 60(가지 하나) 남아 '< 60' 을 빗나가
            # 든 가지를 넣지 않고 붙였다가 금세 꺼져 주민 열둘이 얼어 죽음. 밤을 날 만큼 넣고 붙인다
            if self.go(uf.x, uf.y, near=2.0):
                self.cmd(t="fuel", id=uf.id, item=wood)
            return True
        if uf.fuel < 60:
            pw = next((i for i in ("장작", "나뭇가지") if uf.pile.get(i)), None)
            if pw:
                if self.go(uf.x, uf.y, near=2.0):
                    self.cmd(t="pile_take", id=uf.id, item=pw, n=1)
                return True
            return self.gather("tree", 80, around=(uf.x, uf.y))
        if not self.can_light():
            need = self.light_need()
            if need == "grass":
                if uf.pile.get("마른풀"):
                    if self.go(uf.x, uf.y, near=2.0):
                        self.cmd(t="pile_take", id=uf.id, item="마른풀", n=1)
                    return True
                return self.gather("grass", 80, around=(uf.x, uf.y))
            if need == "stone":
                return self.gather("stone", 80, around=(uf.x, uf.y))
            return False
        if self.go(uf.x, uf.y, near=2.0) and not self.busy():
            self.cmd(t="light", id=uf.id)
        return True

    def night_kit_maybe(self):
        """겨울·한파엔 해 지기 전 불쏘시개(마른풀)와 가지 몇 개를 챙긴다. 불이 꺼진 밤에 맨손이면
        80m 밖으로 풀을 뜯으러 나섰다가 호랑이에 쫓겨 오가며 얼어 죽던 것 (재미 시험, r34 304일째)."""
        w, p = self.w, self.p
        if w.is_night or self.busy() or self.role == "thief" or not (w.season == "겨울" or w.hanpa()):
            return False
        if not self.dusk_soon(B["bot.night_food_before"]):
            return False
        need = self.light_need()
        if need and self.gather(need, 120):
            return True
        if p.inv.get("나뭇가지", 0) + p.inv.get("장작", 0) < B["bot.night_wood"]:
            return self.gather("tree", 120)
        return False

    def eat_if_hungry(self):
        hu = self.p.hunger
        # 일하는 중이어도 많이 배고프면 손을 멈추고 먹는다
        if hu < 45 and (not self.busy() or hu < 25):
            foods = ["쌀밥", "된장국", "떡", "고기 국", "콩조밥", "조 죽", "구운 고기", "구운 물고기", "육포", "열매", "초코바"]
            if hu < 15:
                foods.append("생고기")
            for item in foods:
                if self.p.has(item):
                    self.cmd(t="use", item=item)
                    return True
            if hu < 30:   # 날콩·나물·버섯이라도 (가방에 먹을 게 있는데 굶어 쓰러지던 것). 탈 날 것은 아주 배고플 때만
                for item in list(self.p.inv):
                    food = (ITEMS.get(item) or {}).get("food")
                    if food and self.p.inv[item] > 0 and item not in ("생고기", "독버섯") and (hu < 15 or not food.get("sick_chance")):
                        self.cmd(t="use", item=item)
                        return True
            if hu < 35 and not self.w.is_night and self.gather_food(200):
                return True
        # 해 지기 전에 밤에 먹을 열매를 챙긴다: 빈손으로 밤을 맞아 새벽마다 굶어 쓰러지던 것 (재미 시험 34)
        if hu < 80 and not self.w.is_night and self.dusk_soon(B["bot.night_food_before"]) and not self.busy():
            stock = sum(self.p.inv.get(k, 0) for k in ("쌀밥", "된장국", "떡", "고기 국", "콩조밥", "조 죽", "구운 고기", "구운 물고기", "육포", "열매", "초코바"))
            if stock < B["bot.night_food"] and self.gather_food(120):
                return True
        return False

    def can_light(self):
        p = self.p
        if p.torch > 0 or p.lighter > 0:
            return True
        return p.has("마른풀") and (p.has("활비비") or (p.has("부싯돌") and (p.has("돌날") or p.has("돌"))))

    def light_need(self):
        """불을 붙이려면 더 구할 것: None(붙일 수 있음/길 없음), "grass"(불쏘시개), "stone"(부싯돌 칠 돌).
        재미 시험 r34 304일째: 불지기가 마른풀·부싯돌만 들고 칠 돌이 없어 한파 낮 내내 꺼진 불 앞에서
        헛손질만 하다 장작더미도 못 쌓고 밤을 맞아 마을 넷이 얼어 죽었다."""
        p = self.p
        if self.can_light():
            return None
        striker = p.has("활비비") or (p.has("부싯돌") and (p.has("돌날") or p.has("돌")))
        if striker:
            return "grass"
        if p.has("부싯돌") and p.has("마른풀"):
            return "stone"
        if p.has("부싯돌"):
            return "grass" if p.has("돌날") or p.has("돌") else "stone"
        return None

    def relight_nearby(self):
        """해 질 녘이나 밤에 꺼진 불이 가까이 있으면 누구든 붙인다 (도둑은 밤에만)"""
        w, p = self.w, self.p
        if not (w.is_night or self.dusk_soon(240)) or self.busy():
            return False
        if self.role == "thief" and not w.is_night:
            return False
        f = min((f for f in w.fires.values() if not f.lit and f.fuel > 0 and dist(f.x, f.y, p.x, p.y) < 30),
                key=lambda f: dist(f.x, f.y, p.x, p.y), default=None)
        if not f or not self.can_light():
            return False
        if self.go(f.x, f.y, near=2.0):
            self.cmd(t="light", id=f.id)
        return True

    def dusk_soon(self, secs=180):
        return self.w.until_dusk() < secs or self.w.is_night

    # ── 사건 콜백 ──
    def on_chat(self, who, text):
        if who.bot:
            return
        t = text.replace(" ", "")
        role = self.role
        if any(k in t for k in ("안녕", "반가", "이름", "누구")) and who.id not in self.greeted:
            self.later(1.2, lambda: self._greet_back(who))
            return
        if role == "thief" and any(k in t for k in ("도둑", "훔", "내놔", "돌려")):
            self.later(1.0, lambda: self._thief_accused(who))
            return
        if role == "keeper" and ("불" in t or "어디" in t):
            f = self.my_fire()
            self.later(1.0, lambda: self.w.command(self.p, {"t": "chat", "m": (
                "불은 열차 칸 동쪽 평지에 있어요. 밝은 데로 오면 돼요." if f else
                "아직 불이 없어요! 가지 넷이랑 돌 셋 모아서 열차 옆으로 와요.")}))
            return
        if any(k in t for k in ("호랑이", "살려", "도와")):
            if role == "keeper":
                self.later(0.8, lambda: self.line("tiger"))
            elif role == "timid":
                self.later(0.8, lambda: self.line("tiger"))
            elif role == "explorer":
                self.later(0.8, lambda: self.w.command(self.p, {"t": "chat", "m": "어디요? 제가 갈게요!"}))
            return
        if role == "timid" and ("불" in t or "피우" in t) and not self.hint_given:
            self.hint_given = True
            self.later(1.5, lambda: self.line("hint"))
            return
        if role == "explorer" and ("같이" in t or "가요" in t):
            self.later(1.0, lambda: self.w.command(self.p, {"t": "chat", "m": "좋아요! 상류 자갈밭으로 가요. 따라와요!"}))
            self.follow_me = who.id

    def _greet_back(self, who):
        if not who.active or not self.p.active:
            return
        self.greeted.add(who.id)
        self.w.introduce(self.p, who, self.rng.choice(LINES[self.role]["greet"]).format(name=self.p.name))

    def on_greet(self, who, first):
        if who.bot:
            if self.p.id not in who.known:
                self.later(1.0 + self.rng.random(), lambda: self.w.introduce(self.p, who, f"{self.p.name}입니다."))
            return
        if who.id in self.greeted:
            return
        self.greeted.add(who.id)   # 대답을 기다리는 사이 또 인사해도 한 번만 소개한다
        self.later(1.0, lambda: self._greet_back(who))
        if self.role != "thief" and self.w.majung_new(who) and not self.w.majung_new(self.p):   # 마중 (majung.py): 갓 온 사람에게 먹을 것 하나
            food = next((k for k in self.p.inv if self.p.inv[k] > 0 and (ITEMS.get(k) or {}).get("food") and k not in ("생고기", "독버섯")), None)
            if food:
                self.later(2.0, lambda: self.cmd(t="give", id=who.id, item=food))
                return
        if self.role == "timid" and who.id not in self.thanked:
            self.thanked.add(who.id)
            self.later(3.0, lambda: self._give_gift(who))

    def _give_gift(self, who):
        for item in ("열매", "마른풀", "끈"):
            if self.p.has(item):
                self.cmd(t="give", id=who.id, item=item)
                self.line("thanks", who=self.label(who))
                return

    def on_gift(self, who, item):
        self.helped[who.id] = self.helped.get(who.id, 0) + 1
        if self.role == "timid" and not self.hint_given:
            self.hint_given = True
            self.later(2.0, lambda: self.line("hint"))
        elif who.bot is not None:   # 재미 시험: 주민끼리 주고받을 때마다 "고마워요" 12번 → 드물게
            self.later(0.8, lambda: self.chat_maybe("thanks", 20, same_gap=B["bot.thanks_bot_gap"], who=self.label(who)))
        else:
            self.later(0.8, lambda: self.line("thanks", who=self.label(who)))

    def on_ask_teach(self, who, name):
        """만드는 법을 물어 왔다: 알고 믿을 만하면 알려 주고, 모르면 아는 사람을 일러 준다.
        묻는 사람 화면의 안내가 다음 길을 알도록 대답 종류(ask)를 함께 보낸다."""
        def reply(res, m, hint=None):
            ev = {"k": "ask", "who": self.p.id, "r": name, "res": res}
            if hint:
                ev.update(hint=hint.id, hx=round(hint.x, 1), hy=round(hint.y, 1))
            self.later(1.0, lambda: (self.w.command(self.p, {"t": "chat", "m": m}), who.out.append(ev)))
        if name not in self.p.knows:
            o = self.knower(name, who)
            if o:
                if o.bot is not None and who.bot is None and o is not self.p:   # 아는 주민을 불러 준다: 그쪽이 묻는 사람에게 온다
                    o.bot.teach_to = (who.id, name, self.w.t + B["bot.teach_come"])
                    return reply("no", f"{name}요? 저는 몰라요. {self.label(o)}이(가) 알 거예요. 이리 오라고 불러 줄게요!", o)
                return reply("no", f"{name}요? 저는 몰라요. {self.label(o)}이(가) 알 거예요.", o)
            return reply("no", f"{name}요? 저도 그건 몰라요. 다른 분께 물어봐요.")
        self.teach_to = None
        if self.memory_bad.get(who.id, 0) >= 2 or self.role == "thief":
            return reply("no", "그걸 왜 알려 줘야 하죠?")
        by_fire = self.w.dark > 0.45 and self.w.fire_at(self.p.x, self.p.y, 2.0) is not None   # 밤 불가에선 다들 너그럽다
        if self.helped.get(who.id, 0) >= 1 or self.role in ("keeper", "explorer") or by_fire:
            self.later(1.5, lambda: (self.w.learn_from(self.p, who, name), self.w.command(self.p, {"t": "chat", "m": f"{name}요? {self.how_to(name)} 해 보면 알아요."})))
        else:
            reply("help", f"{self.label(who)}, 알려 줄게요. 대신 먼저 하나만 거들어 줘요. 먹을 거나 땔감 하나 건네 주면 돼요.")

    @staticmethod
    def how_to(name):
        from game.config import RECIPES
        h = (RECIPES.get(name) or {}).get("hint") or "이렇게 저렇게 하면 돼요."
        return h.split(". ")[0].rstrip(".") + "."

    def knower(self, name, asker):
        """이 만드는 법을 아는 가까운 사람 (묻는 사람에게 일러 줄 사람)."""
        best, bd = None, 600
        for o in self.w.people.values():
            if o is self.p or o is asker or not o.present or not o.alive or name not in getattr(o, "knows", ()) or getattr(o.bot, "role", None) == "thief":   # 도둑은 알아도 안 알려 준다
                continue
            d = dist(o.x, o.y, asker.x, asker.y)
            if d < bd:
                best, bd = o, d
        return best

    def on_ask_join(self, who, v):
        """누가 마을에 들어오고 싶다고 했다: 믿을 만하면 받고, 아니면 먼저 거들어 달라고 한다."""
        bad = self.memory_bad.get(who.id, 0)
        if bad >= 2 or self.role == "thief":
            self.later(1.0, lambda: self.w.command(self.p, {"t": "chat", "m": "음... 당신은 좀 더 지켜볼게요."}))
        elif self.helped.get(who.id, 0) >= 1 or self.role == "explorer":
            self.later(1.0, lambda: (self.cmd(t="invite", id=who.id), self.line("invite", who=self.label(who))))
        else:
            self.later(1.0, lambda: self.w.command(self.p, {"t": "chat", "m": f"{self.label(who)}, 좋아요. 대신 먼저 우리 일 하나만 거들어 줘요. 장작이든 먹을 거든 하나 나눠 주면 같이 살아요."}))

    def on_helped_fire(self, who, big=False):
        self.helped[who.id] = self.helped.get(who.id, 0) + 1
        if self.role == "keeper" and not who.bot and (big or self.rng.random() < 0.5):
            self.chat_maybe("thanks", 15, who=self.label(who))

    def on_witness(self, actor, text):
        if "훔쳤" in text or ("장작더미에서" in text and "가져갔" in text):
            self.memory_bad[actor.id] = self.memory_bad.get(actor.id, 0) + 1
            if self.role == "keeper" and actor is not self.p and self.memory_bad[actor.id] in (1, 3):
                if "장작더미에서" in text and self.w.is_night is False and self.memory_bad[actor.id] == 1 and actor.bot is None:
                    return  # 낮에 가져다 쓰는 건 봐준다
                self.later(1.5, lambda: self.line("thief", who=self.label(actor)))

    def on_stolen(self, thief, item, caught):
        if caught and self.role != "thief":
            self.memory_bad[thief.id] = self.memory_bad.get(thief.id, 0) + 2
            self.later(0.8, lambda: self.w.command(self.p, {"t": "chat", "m": f"야! 내 {item} 돌려줘요!"}))

    def on_revived(self, who):
        self.helped[who.id] = self.helped.get(who.id, 0) + 3
        self.later(1.0, lambda: self.line("revived", who=self.label(who)) if self.role == "keeper"
                   else self.line("thanks", who=self.label(who)))
        self.p.known.add(who.id)

    def on_downed(self, victim):
        if self.role == "keeper":
            self.later(0.5, lambda: self.line("rescue"))

    def on_tiger(self, tg):
        self.flee_until = self.w.t + 8
        seen = getattr(self, "tiger_seen", None)
        if seen is None:
            seen = self.tiger_seen = {}
        last = seen.get(tg.id, -1e9)
        seen[tg.id] = self.w.t
        if self.w.t - last < B["bot.tiger_same_gap"]:   # 재미 시험: 새벽 내내 곁을 맴도는 같은 호랑이에 "봤어요! 진짜 호랑이예요!"를 5분 동안 열 번 → 같은 호랑이는 눈에서 벗어났다 다시 볼 때만
            return
        self.chat_maybe("tiger", 10, same_gap=B["bot.tiger_chat_gap"])   # 재미 시험 48: 호랑이가 밤새 맴돌면 주민 넷이 "호랑이다! 불빛 밖으로…"를 2초마다 외쳤다

    def on_dead(self):
        pass

    def on_attacked(self, who):
        self.memory_bad[who.id] = self.memory_bad.get(who.id, 0) + 3
        self.flee_until = self.w.t + 6
        self.later(0.5, lambda: self.line("hit"))
        if self.role in ("keeper", "explorer") and (self.p.has("돌창") or self.p.has("돌도끼")) and self.rng.random() < 0.5:
            self.later(0.8, lambda: self.cmd(t="attack"))

    def on_saw_attack(self, attacker, victim):
        self.memory_bad[attacker.id] = self.memory_bad.get(attacker.id, 0) + 2
        if self.role == "keeper":
            v = self.w.villages.get(getattr(self.p, "village", None))
            if v and v["founder"] == self.p.id and attacker.id in v["members"] and self.memory_bad[attacker.id] >= 4:
                self.later(1.0, lambda: (self.cmd(t="kick", id=attacker.id), self.line("kick", who=self.label(attacker))))
            else:
                self.later(1.0, lambda: self.line("hit"))

    def on_kicked(self, by):
        self.later(1.0, lambda: self.w.command(self.p, {"t": "chat", "m": "...알았어요. 나가면 되잖아요."}))

    def on_locked(self):
        if self.role == "thief":
            self.chat_maybe("locked", 20)

    def _thief_accused(self, who):
        self.line("caught")
        if self.rng.random() < 0.5:
            for item in ("나뭇가지", "열매", "장작", "마른풀"):
                if self.p.has(item):
                    self.later(2.5, lambda item=item: (self.cmd(t="give", id=who.id, item=item), self.line("return")))
                    break

    # ── 매 틱 ──
    def think(self):
        w, p = self.w, self.p
        if self.pending:
            now = [f for t, f in self.pending if t <= w.t]
            self.pending = [(t, f) for t, f in self.pending if t > w.t]
            for f in now:
                try:
                    f()
                except Exception:
                    pass
        if not p.alive or p.waiting_train or p.downed:
            return
        if w.t < self.next_think:
            return
        self.next_think = w.t + 0.25
        if not self.arrived_said and w.t - p.born > 3:
            self.arrived_said = True
            self.later(self.rng.random() * 4, lambda: self.line("arrive"))
        if p.torch <= 0 and w.dark > 0.5 and p.has("횃불"):
            f = self.nearest_lit(30)
            if f and dist(p.x, p.y, f.x, f.y) < 3:
                self.cmd(t="torch", id=f.id)
        # 위험하면 먼저 산다
        tg = self.threat()
        if tg and not w.is_safe(p):
            if self.role == "explorer" and (p.has("돌창") or p.has("돌도끼")) and dist(tg.x, tg.y, p.x, p.y) < 3:
                self.cmd(t="attack")
                return
            if p.whistle > 0 and dist(tg.x, tg.y, p.x, p.y) < 15 and tg.state == "charge":
                self.cmd(t="use", item="호루라기")
            self.run_to_safety()
            return
        hot = w.wildfire_near(p.x, p.y, B["wildfire.heat"] + 2.5)   # 산불: 불길에서 물러선다 (물 토기가 있으면 끈다)
        if hot:
            f = min(hot, key=lambda h: dist(h["x"], h["y"], p.x, p.y))
            if p.has("물 토기") and self.role != "thief":
                self.cmd(t="douse", id=f["id"])
            else:
                d = max(dist(f["x"], f["y"], p.x, p.y), 0.01)
                self.cmd(t="input", x=(p.x - f["x"]) / d, y=(p.y - f["y"]) / d)
                self.chat_maybe("wildfire", 20)
            return
        duty = w.fbell_duty(p) if self.role != "thief" else None   # 불종이 울린다: 물을 들고 불 끄러 간다 (buljong.py)
        if duty and not self.busy():
            s, f = duty
            if p.has("물 토기"):
                self.go(f["x"], f["y"], run=True, near=B["wildfire.heat"] + 1.0)   # 가까이 가면 위 산불 갈래가 끼얹는다
                return
            if not p.has("토기"):
                if self.go(s.x, s.y, run=True, near=2.0):
                    w.fbell_take_jar(p, s)
                return
            rx = river_x(p.y)
            side = 1 if p.x > rx else -1
            bx = rx + side * (river_w(p.y) / 2 + 1.0)
            well = min((o for o in w.structs.values() if o.kind == "우물"), key=lambda o: dist(o.x, o.y, p.x, p.y), default=None)
            if well and dist(well.x, well.y, p.x, p.y) < abs(p.x - bx):
                if self.go(well.x, well.y, run=True, near=2.5):
                    self.cmd(t="draw", id=well.id)
            elif self.go(bx, p.y, run=True, near=1.2):
                self.cmd(t="draw")
            return
        # 함정에 빠진 호랑이: 창이 있는 이웃은 함께 잡으러 간다 (앞발이 안 닿는 창 거리에서 찌른다)
        if p.has("돌창") and not self.busy():
            for tg in w.tigers.values():
                if tg.state == "trapped" and dist(tg.x, tg.y, p.x, p.y) < 70:
                    d = dist(tg.x, tg.y, p.x, p.y)
                    if d > 2.7:
                        self.go(tg.x, tg.y, run=True, near=2.6)
                    elif d < 2.1:   # 너무 붙었다: 한 걸음 물러선다
                        self.cmd(t="input", x=(p.x - tg.x) / max(d, 0.01), y=(p.y - tg.y) / max(d, 0.01))
                    else:
                        self.stop()
                        self.cmd(t="attack")
                    self.chat_maybe("trap", 10)
                    return
        # 호랑이가 다른 사람을 물고 있을 때 탐험가는 창을 들고 덤빈다
        if self.role == "explorer" and (p.has("돌창")):
            for tg in w.tigers.values():
                if tg.state == "charge" and dist(tg.x, tg.y, p.x, p.y) < 25 and tg.target != p.id:
                    if self.go(tg.x, tg.y, run=True, near=2.2):
                        self.cmd(t="attack")
                    self.chat_maybe("tiger", 8)
                    return
        if self.tag_maybe():   # 술래잡기 (490장)
            return
        if self.jade_maybe():
            return
        if self.pumasi_maybe():
            return
        if self.eat_if_hungry():
            return
        if self.storm_shelter_maybe():
            return
        if self.night_kit_maybe():
            return
        if self.warm_up_maybe():
            return
        if self.relight_nearby():
            return
        if self.busy() and p.action.get("kind") in ("gather", "craft", "light"):   # 불 붙이기도: 재미 시험 — r34 258일째 밤 주민 셋이 꺼진 불 곁에서 부싯돌을 쳤다가 자기 갈래(15m 불가로 걷기)에 번번이 끊겨 얼어 죽음
            # 하던 채집·만들기는 끝낸다: 아래 버섯 따기 같은 갈래가 열매 따기를 매번 끊어 (걸으면 행동이 풀린다)
            # 덤불과 버섯 사이를 오가다 밤마다 굶어 쓰러지던 것 (재미 시험 35)
            return
        if w.t < getattr(p, "lull_until", 0.0) and w.dark > 0.3:   # 자장가를 들으면 꾸벅꾸벅, 밤길에 나서지 않는다 (488장)
            self.go(p.x, p.y, near=1.0)
            self.chat_maybe("music", 120)
            return
        if self.teach_come_maybe():
            return
        if self.shop_maybe():
            return
        if self.site_help_maybe():
            return
        if self.haul_maybe():
            return
        if self.mill_maybe():
            return
        if self.feast_maybe():
            return
        if self.beacon_maybe():
            return
        if self.listen_maybe():
            return
        if self.gok_maybe():
            return
        if self.archery_watch_maybe():
            return
        if self.dsn_shade_maybe():   # 여름 한낮엔 당산나무 그늘로 (575장)
            return
        if self.kite_watch_maybe():
            return
        if self.carve_maybe():
            return
        if self.well_maybe():
            return
        if self.mush_maybe():
            return
        if self.cairn_maybe():
            return
        if self.sotdae_maybe():
            return
        if self.home_site_maybe():
            return
        if self.farm_maybe():
            return
        if (not self.busy() and w.story_ready(p) and self.rng.random() < B["story.bot_rate"] * 0.25
                and any(not o.bot for o in w.story_listeners(p))):
            self.cmd(t="story")
            return
        getattr(self, "think_" + self.role)()

    def on_story(self, who):
        self.helped[who.id] = self.helped.get(who.id, 0) + 1
        self.later(1.0 + self.rng.random() * 2, lambda: self.chat_maybe("story_reply", 30))

    # ── 내 집 터 잡기: 둘째 날부터 낮에, 집도 터도 없으면 불 자리 곁에 풀 천막 터를 잡는다 ──
    def home_site_maybe(self):
        w, p = self.w, self.p
        spot = getattr(self, "home_spot", None)
        if spot:
            if w.dark > 0.4:
                self.home_spot = None
                return False
            if not self.go(*spot, near=0.8):
                return True
            self.home_spot = None
            self.cmd(t="site_start", r="풀 천막")
            self.later(1.0, lambda: self.chat_maybe("my_site", 30))
            return True
        if (self.role == "thief" or w.dark > 0.4 or w.day_no < 2
                or self.rng.random() > B["site.bot_home_rate"] * 0.25):
            return False
        if any(s.owner == p.id and (s.kind == "터" or struct_role(s.kind) == "shelter") for s in w.structs.values()):
            return False
        for _ in range(8):
            a = self.rng.random() * math.tau
            r = 9 + self.rng.random() * 8
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if w.cell(x, y) not in (WATER, CLIFF) and not in_wreck(x, y) and all(dist(s.x, s.y, x, y) > 6 for s in w.structs.values()):
                self.home_spot = (x, y)
                return False
        return False

    # ── 농사: 돌괭이를 아는 주민은 봄~가을 낮에 집 곁에 밭을 갈고, 씨를 뿌리고, 거둔다 ──
    def farm_maybe(self):
        w, p = self.w, self.p
        if w.season == "겨울" or w.dark > 0.4 or self.busy() or not w.knows(p, "돌괭이"):
            return False
        home = next((s for s in w.structs.values() if s.owner == p.id and struct_role(s.kind) == "shelter"), None)
        if not home:
            return False
        field = next((s for s in w.structs.values() if s.owner == p.id and s.kind == "밭"), None)
        if field and field.inv.get("자람", 0) >= 100:
            if self.go(field.x, field.y, near=2.5):
                self.cmd(t="harvest", id=field.id)
                self.chat_maybe("harvest", 20)
            return True
        if field and (field.inv.get("씨앗") or field.inv.get("콩")):
            return self.water_maybe(field)   # 자라는 중: 마르면 물을 댄다
        if self.rng.random() > 0.15 and not getattr(self, "farm_goal", None):
            return False   # 다른 일도 한다
        if p.inv.get("씨앗", 0) < 3 and not (p.inv.get("콩", 0) >= 2 and field and field.inv.get("땅심", 100) < B["farm.soil_tired"]):
            if p.has("마른풀", 2):
                self.cmd(t="craft", r="씨앗")
                return True
            self.farm_goal = "grass"
            if self.gather("grass", 60):
                return True
            self.farm_goal = None
            return False
        if not field:
            if not p.has("돌괭이"):
                if w.can_craft(p, "돌괭이"):
                    self.cmd(t="craft", r="돌괭이")
                    return True
                return False
            spot = (home.x + 4.5, home.y + 1.0)
            self.farm_goal = "field"
            if not self.go(*spot, near=0.8):
                return True
            self.farm_goal = None
            if w.can_craft(p, "밭") and not w.check_place(p, "밭"):
                self.cmd(t="craft", r="밭")
                return True
            if not p.has("나뭇가지", 4):
                return self.gather("tree", 40)
            return False
        self.farm_goal = "sow"
        if self.go(field.x, field.y, near=2.5):
            self.farm_goal = None
            self.cmd(t="sow", id=field.id)
            self.chat_maybe("sow", 20)
        return True

    def water_maybe(self, field):
        """밭이 마르면: 물 토기가 있으면 붓고, 빈 토기가 있으면 물독이나 강가에서 긷는다."""
        w, p = self.w, self.p
        if field.inv.get("물", 100) >= B["farm.thirsty"] + 5 or w.weather in ("rain", "storm"):
            return False
        if p.has("물 토기"):
            if self.go(field.x, field.y, near=2.5):
                self.cmd(t="water", id=field.id)
                self.chat_maybe("water", 30)
            return True
        if not p.has("토기"):
            return False
        jar = next((s for s in w.structs.values() if s.kind == "물독" and s.owner == p.id
                    and s.inv.get("물", 0) >= B["farm.pot_water"]), None)
        if jar:
            if self.go(jar.x, jar.y, near=2.5):
                self.cmd(t="draw", id=jar.id)
            return True
        rx = river_x(p.y)
        side = 1 if p.x > rx else -1
        bx = rx + side * (river_w(p.y) / 2 + 1.0)
        well = min((s for s in w.structs.values() if s.kind == "우물"), key=lambda s: dist(s.x, s.y, p.x, p.y), default=None)
        if well and dist(well.x, well.y, p.x, p.y) < abs(p.x - bx):   # 강보다 가까운 우물이 있으면 우물에서 긷는다 (남의 우물이어도)
            if self.go(well.x, well.y, near=2.5):
                self.cmd(t="draw", id=well.id)
            return True
        if self.go(bx, p.y, near=1.2):
            self.cmd(t="draw")
        return True

    # ── 터 돕기: 가까운 남의 터에 가진 재료를 보탠다 (도둑은 안 돕는다) ──
    # ── 잔치: 소식을 들으면 하던 일을 멈추고 잔칫상으로 가서 한 그릇 얻어먹는다 ──
    def feast_maybe(self):
        w, p = self.w, self.p
        sid = getattr(self, "feast_at", None)
        if sid is None:
            return False
        s = w.structs.get(sid)
        if not s or not w.feast_on(s) or p.id in getattr(s, "guests", ()) or w.dark > 0.5:
            self.feast_at = None
            return False
        if not self.go(s.x, s.y, near=2.4):
            return True
        self.feast_at = None
        self.cmd(t="feast_eat", id=s.id)
        return True

    def beacon_maybe(self):
        """봉화를 보면 봉화대로 모인다 (beacon.py 가 beacon_at 을 정한다). 꺼지거나 밤이 되면 그만둔다."""
        w = self.w
        sid = getattr(self, "beacon_at", None)
        if sid is None:
            return False
        s = w.structs.get(sid)
        if not s or not w.beacon_lit(s) or w.dark > 0.5:
            self.beacon_at = None
            return False
        if not self.go(s.x, s.y, near=B["beacon.gather"] - 2):
            return True
        self.beacon_at = None
        self.chat_maybe("beacon", 60)
        return True

    def teach_come_maybe(self):
        """누가 나를 찾아 만드는 법을 물으러 온다: 돌아다니지 말고 그 사람 곁으로 가서 기다린다 (재미 시험: 하루 종일 탐험가를 쫓았다)."""
        tc = getattr(self, "teach_to", None)
        if not tc:
            return False
        o = self.w.people.get(tc[0])
        if not o or not o.active or self.w.t >= tc[2] or tc[1] in getattr(o, "knows", ()) or self.w.dark > 0.6:
            self.teach_to = None
            return False
        self.go(o.x, o.y, near=2.0)
        return True

    def listen_maybe(self):
        """흙피리 소리가 들리면 다가가 곁에서 듣는다 (music.py 가 listen_to 를 정한다). 곡이 끝나면 그만둔다."""
        w = self.w
        pid = getattr(self, "listen_to", None)
        if pid is None:
            return False
        o = w.people.get(pid)
        tal = w.t < max(getattr(o, "talchum_until", 0), getattr(o, "giuje_until", 0), getattr(o, "mega_until", 0), getattr(o, "show_until", 0), getattr(o, "tel_until", 0), getattr(o, "class_until", 0), getattr(o, "flr_until", 0), getattr(o, "pop_until", 0), getattr(o, "pd_until", 0), getattr(o, "go_until", 0)) if o else False   # 신호탄(405장)도 달려온다 · 탈춤 구경·기우제·확성기·영사기·전화도 같이 모인다
        if o and o.active and w.t < getattr(o, "gather_until", 0):   # 집들이(437장)·평상(441장): 정한 자리로 모인다
            gx, gy = getattr(o, "gather_at", None) or (o.x, o.y)
            a = (self.p.id % 7) / 7.0 * 6.283
            if self.go(gx + math.cos(a) * 1.3, gy + math.sin(a) * 0.9, near=0.6):
                self.chat_maybe("music", 90)
            return True
        if not o or not o.active or (w.t >= getattr(o, "flute_until", 0) and not tal):
            self.listen_to = None
            return False
        if self.go(o.x, o.y, near=(B["talchum.watch"] if tal else B["flute.listen"]) - 1.5):
            self.chat_maybe("show" if w.t < getattr(o, "show_until", 0) else "mega" if w.t < max(getattr(o, "mega_until", 0), getattr(o, "tel_until", 0), getattr(o, "flr_until", 0), getattr(o, "pop_until", 0), getattr(o, "pd_until", 0), getattr(o, "go_until", 0)) else "talchum_watch" if tal else "music", 60)
        return True

    def gok_maybe(self):
        """곡소리를 들으면 무덤 곁으로 모여 상여를 멜 채비를 한다 (sangyeo.py 가 gok_to 를 정한다)."""
        w, p = self.w, self.p
        gt = getattr(p, "gok_to", None)
        if not gt:
            return False
        g = w.graves.get(gt[0])
        if not g or getattr(g, "funeral", 0) or w.t >= gt[1] or w.dark > 0.6 or p.hunger < 20:
            p.gok_to = None
            return False
        a = (p.id % 7) / 7.0 * 6.283
        if self.go(g.x + math.cos(a) * 2.5, g.y + math.sin(a) * 2.5, near=1.0):
            self.chat_maybe("gok", 40)
        return True

    def pumasi_maybe(self):
        """품앗이로 불려 오면 청한 사람 곁을 따라다니며 일손을 보탠다 (pumasi.py)."""
        w, p = self.w, self.p
        pid = getattr(p, "pumasi_for", None)
        if pid is None:
            return False
        o = w.people.get(pid)
        if not o or not o.alive or not o.present or w.t >= getattr(p, "pumasi_until", 0) or p.hunger < 25:
            p.pumasi_for = None
            return False
        if self.go(o.x + 2.0, o.y + 1.5, near=3.0):
            self.chat_maybe("pumasi", 60)
        return True

    def tag_maybe(self):
        """술래잡기: 술래면 가장 가까운 이를 쫓고, 아니면 술래를 피해 걷는다 (sullae.py)."""
        w, p = self.w, self.p
        if any((getattr(o, "arm", None) or {}).get("bot") == p.id or (getattr(o, "gonu", None) or {}).get("bot") == p.id or (getattr(o, "ggm", None) or {}).get("bot") == p.id or (getattr(o, "sil", None) or {}).get("bot") == p.id or (getattr(o, "mbl", None) or {}).get("bot") == p.id or (getattr(o, "dks", None) or {}).get("bot") == p.id or (getattr(o, "ddm", None) or {}).get("bot") == p.id or (getattr(o, "akc", None) or {}).get("bot") == p.id or (getattr(o, "sgg", None) or {}).get("bot") == p.id for o in w.people.values()) or p.id in ((getattr(w, "sgd", None) or {}).get("ring") or ()) or p.id in ([(getattr(w, "mgh", None) or {}).get("it")] + list((getattr(w, "mgh", None) or {}).get("runners") or ())):   # 무궁화 (502장)   # 수건돌리기 (501장): 둘레에 앉아 있다   # 팔씨름 (491장)·고누 (492장): 마주 앉은 채 제자리
            self.go(p.x, p.y, near=5.0)
            return True
        t = getattr(w, "tag", None)
        if not t or w.t >= t["end"] or p.id not in t["players"]:
            return False
        it = w.people.get(t["it"])
        if not it:
            return False
        if it is p:
            if w.t < t["freeze"]:
                self.go(p.x, p.y, near=5.0)
                self.chat_maybe("music", 60)
                return True
            sx, sy = w.gsb_vec() if t.get("shadow") else (0.0, 0.0)   # 그림자밟기 (510장): 그림자 끝을 쫓는다
            best, bd = None, 1e9
            for pid in t["players"]:
                o = w.people.get(pid)
                if o and o is not p and o.alive:
                    d = dist(o.x + sx, o.y + sy, p.x, p.y)
                    if d < bd:
                        best, bd = o, d
            if best:
                self.go(best.x + sx, best.y + sy, run=True, near=0.5)
            return True
        d = dist(it.x, it.y, p.x, p.y)
        if d < 10 and self.rng.random() < 0.45:   # 깔깔대느라 발이 엉킨다: 사람 술래가 뛰면 잡을 수 있게
            self.go(p.x, p.y, near=5.0)
            self.chat_maybe("music", 20)
            return True
        if d < 14:
            ux, uy = (p.x - it.x) / max(d, 0.1), (p.y - it.y) / max(d, 0.1)
            if dist(p.x + ux * 4, p.y + uy * 4, t["x"], t["y"]) > 30:   # 너무 멀리 달아나지 않는다: 놀이터 쪽으로 비켜 돈다
                ux, uy = -uy, ux
            self.go(p.x + ux * 4, p.y + uy * 4, near=0.5)
        else:
            self.go(t["x"], t["y"], near=8.0)
        return True

    def jade_maybe(self):
        """옥 귀걸이 벗이 위험하거나 몹시 배고프면 달려간다 (jade.py 가 jade_help 를 정한다)."""
        w = self.w
        h = self.jade_help
        if not h:
            return False
        o = w.people.get(h[0])
        if not o or not o.alive or not o.present:
            self.jade_help = None
            return False
        if h[1] == "guard":
            if not w.jade_danger(o):
                self.jade_help = None
                return False
            self.go(o.x + 1.5, o.y + 1.0, run=True, near=2.0)
            self.chat_maybe("jade_come", 15)
            return True
        if o.hunger >= B["jade.hungry"] + 20:
            self.jade_help = None
            return False
        if self.go(o.x + 1.5, o.y, run=True, near=2.5):
            w.jade_feed(self.p, o)
            self.line("jade_come")
            self.jade_help = None
        return True

    def dsn_shade_maybe(self):
        """여름 한낮, 그날 마음 내킨 주민은 당산나무 그늘에 와서 앉는다 (dangsan.py)."""
        w, p = self.w, self.p
        if not hasattr(w, "dsn_shade_time") or not w.dsn_shade_time(p) or p.hunger < 45 or self.busy():
            return False
        x, y = w.dsn_spot()
        if dist(p.x, p.y, x, y) > 220:
            return False
        a = (p.id * 2.4) % 6.283
        self.go(x + 3.0 * math.cos(a), y + 1.2 + 1.6 * math.sin(a), near=1.0)
        return True

    def kite_watch_maybe(self):
        """누가 연을 띄우면 곁에 와서 올려다본다 (kite.py 가 watch_kite 를 정한다)."""
        w = self.w
        pid = getattr(self, "watch_kite", None)
        if pid is None:
            return False
        o = w.people.get(pid)
        if not o or not o.active or not w.kite_flying(o):
            self.watch_kite = None
            return False
        self.go(o.x - 3, o.y + 2, near=2.0)
        return True

    def archery_watch_maybe(self):
        """누가 과녁을 쏘면 곁에 와서 구경하고 한 발씩 겨룬다 (archery.py 가 watch_archery 를 정한다)."""
        w = self.w
        pid = getattr(self, "watch_archery", None)
        if pid is None:
            return False
        o = w.people.get(pid)
        if not o or not o.active or w.dark > 0.5 or w.t - getattr(o, "archery_t", -1e9) > 40:
            self.watch_archery = None
            return False
        self.go(o.x + 3, o.y + 2, near=2.0)
        return True

    def sotdae_maybe(self):
        """마을 없는 떠돌이가 낮에 가끔 가까운 솟대를 보러 간다 (가면 SotdaeSystem 이 마을에 들지 정한다)."""
        w, p = self.w, self.p
        if w.dark > 0.5 or self.role == "thief" or getattr(p, "village", None):
            self.sotdaeing = None
            return False
        sid = getattr(self, "sotdaeing", None)
        s = w.structs.get(sid) if sid is not None else None
        if s is None or s.kind != "솟대":
            self.sotdaeing = None
            if w.t < getattr(self, "sotdae_next", 0) or B["sotdae.bot_chance"] <= 0:
                return False
            self.sotdae_next = w.t + self.rng.expovariate(B["sotdae.bot_chance"]) * 60.0
            near = [st for st in w.structs.values() if st.kind == "솟대" and 8 < dist(st.x, st.y, p.x, p.y) < 200]
            if near and getattr(p, "sotdae_seen_day", -1) != w.day_no:
                self.sotdaeing = min(near, key=lambda st: dist(st.x, st.y, p.x, p.y)).id
                return True
            return False
        if not self.go(s.x, s.y, near=6):
            return True
        self.sotdaeing = None
        return False

    def cairn_maybe(self):
        """낮에 가끔 가까운 돌탑에 돌을 하나 주워 얹고 소원을 빈다."""
        w, p = self.w, self.p
        if w.dark > 0.5 or self.role == "thief":
            self.cairning = None
            return False
        sid = getattr(self, "cairning", None)
        s = w.structs.get(sid) if sid is not None else None
        if s is None or s.kind != "돌탑":
            self.cairning = None
            if w.t < getattr(self, "cairn_next", 0) or B["cairn.bot_chance"] <= 0:
                return False
            self.cairn_next = w.t + self.rng.expovariate(B["cairn.bot_chance"]) * 60.0
            near = [st for st in w.structs.values() if st.kind == "돌탑" and dist(st.x, st.y, p.x, p.y) < 150 and st.inv.get("돌", 0) < B["cairn.cap"]]
            if near:
                self.cairning = min(near, key=lambda st: dist(st.x, st.y, p.x, p.y)).id
                return True
            return False
        if not self.go(s.x, s.y, near=2.5):
            return True
        self.cairning = None
        if not p.has("돌"):
            p.add("돌")   # 길에서 주운 돌 하나
        self.cmd(t="cairn_add", id=s.id)
        self.chat_maybe("cairn", 30)
        return True

    def mush_maybe(self):
        """낮에 가끔 숲 그늘의 버섯을 따러 간다. 버섯과 독버섯을 가리지 못한다 (mushroom.py)."""
        w, p = self.w, self.p
        if w.dark > 0.4 or self.role == "thief" or w.season == "겨울":
            self.mushing = None
            return False
        rid = getattr(self, "mushing", None)
        r = w.res.get(rid) if rid is not None else None
        if r is None or r.amt < 1:
            self.mushing = None
            if w.t < getattr(self, "mush_next", 0) or B["mush.bot_chance"] <= 0:
                return False
            self.mush_next = w.t + self.rng.expovariate(B["mush.bot_chance"]) * 60.0
            near = w.mush_near(p.x, p.y, 90)
            if near and not p.inv.get("독버섯"):
                self.mushing = self.rng.choice(near).id
                return True
            return False
        if not self.go(r.x, r.y, near=1.5):
            return True
        self.mushing = None
        if w.mush_bot_pick(p, r):
            self.chat_maybe("mush", 30)
        return True

    def well_maybe(self):
        """낮에 가끔 가까운 우물(누구 것이든)에 와서 물을 떠 마신다."""
        w, p = self.w, self.p
        if w.dark > 0.5 or self.role == "thief":
            self.drinking = None
            return False
        sid = getattr(self, "drinking", None)
        s = w.structs.get(sid) if sid is not None else None
        if s is None or s.kind != "우물":
            self.drinking = None
            if w.t < getattr(self, "well_next", 0) or B["well.bot_chance"] <= 0:
                return False
            self.well_next = w.t + self.rng.expovariate(B["well.bot_chance"]) * 60.0
            near = [st for st in w.structs.values() if st.kind == "우물" and dist(st.x, st.y, p.x, p.y) < 80]
            if near:
                self.drinking = min(near, key=lambda st: dist(st.x, st.y, p.x, p.y)).id
                return True
            return False
        if not self.go(s.x, s.y, near=2.5):
            return True
        self.drinking = None
        self.cmd(t="well_drink", id=s.id)
        self.chat_maybe("well", 30)
        return True

    def carve_maybe(self):
        """낮에 가끔 가까운 새김 바위를 찾아가 그림을 읽고 모르는 발명을 배운다 (배운 것은 나중에 사람에게 가르칠 수 있다)."""
        w, p = self.w, self.p
        if w.dark > 0.5 or self.role == "thief":
            self.reading = None
            return False
        sid = getattr(self, "reading", None)
        s = w.structs.get(sid) if sid is not None else None
        if s is None or s.kind != "새김 바위":
            self.reading = None
            if w.t < getattr(self, "carve_next", 0) or B["carve.bot_chance"] <= 0:
                return False
            self.carve_next = w.t + self.rng.expovariate(B["carve.bot_chance"]) * 60.0
            for st in w.structs.values():
                if st.kind == "새김 바위" and dist(st.x, st.y, p.x, p.y) < 120 and any(n not in p.knows for n in w.carved(st)):
                    self.reading = st.id
                    return True
            return False
        if not self.go(s.x, s.y, near=2.5):
            return True
        self.reading = None
        self.cmd(t="carve_read", id=s.id)
        self.chat_maybe("carve", 30)
        return True

    # ── 큰 돌 끌기: "영차!" 소리가 들리면 거들러 간다 (같은 마을이면 늘, 아니면 가끔) ──
    def mill_maybe(self):
        """곡식이 있으면 가끔 가까운 물레방아에 찧으러 간다 (삯은 주인에게). 찧은 가루는 다 되면 퍼 간다."""
        w, p = self.w, self.p
        if w.dark > 0.5 or self.role == "thief":
            self.milling = None
            return False
        sid = getattr(self, "milling", None)
        s = w.structs.get(sid) if sid is not None else None
        if s is None or s.kind != "물레방아":
            self.milling = None
            if w.t < getattr(self, "mill_next", 0) or B["mill.bot_chance"] <= 0:
                return False
            self.mill_next = w.t + self.rng.expovariate(B["mill.bot_chance"]) * 60.0
            grain = next((g for g in ("조", "쌀") if p.inv.get(g, 0) >= 2), None)
            if not grain:
                return False
            near = [st for st in w.structs.values() if st.kind == "물레방아" and st.owner != p.id and dist(st.x, st.y, p.x, p.y) < 200
                    and st.inv.get("곡식", 0) < B["mill.cap"]]
            if not near:
                return False
            s = min(near, key=lambda st: dist(st.x, st.y, p.x, p.y))
            self.milling, self.mill_grain = s.id, grain
        if not self.go(s.x, s.y, near=2.5):
            return True
        if not self.busy():
            g = getattr(self, "mill_grain", "조")
            if p.inv.get(g, 0) >= 1:
                self.cmd(t="mill_put", id=s.id, item=g, n=min(3, p.inv[g]))
            self.milling = None
        return True

    def haul_maybe(self):
        w, p = self.w, self.p
        if w.dark > 0.5 or self.role == "thief":
            self.hauling = None
            return False
        sid = getattr(self, "hauling", None)
        s = w.structs.get(sid) if sid is not None else None
        if s is None or s.kind != "큰 돌" or not w._leader(s):
            self.hauling = None
            if self.rng.random() > 0.3:
                return False
            for st in w.structs.values():
                if st.kind != "큰 돌" or "앞잡이" not in st.inv or dist(st.x, st.y, p.x, p.y) > B["dolmen.call_range"]:
                    continue
                lead = w._leader(st)
                if not lead or lead is p:
                    continue
                kin = getattr(p, "village", None) and getattr(p, "village", None) == getattr(lead, "village", None)
                if kin or self.helped.get(lead.id) or self.rng.random() < B["dolmen.bot_help"]:
                    self.hauling = st.id
                    self.later(0.5, lambda: self.chat_maybe("haul", 25))
                    return True
            return False
        if not self.go(s.x, s.y, near=B["dolmen.reach"] - 0.8):
            return True
        if not self.busy():
            self.cmd(t="haul", id=s.id)
            self.chat_maybe("haul", 40)
        return True

    def site_help_maybe(self):
        w, p = self.w, self.p
        sid = getattr(self, "helping", None)
        if sid is not None:
            s = w.structs.get(sid)
            if not s or s.kind != "터" or w.dark > 0.5:
                self.helping = None
                return False
            if not self.go(s.x, s.y, near=2.2):
                return True
            self.helping = None
            for it, n in w.site_need(s).items():
                if p.inv.get(it, 0) > 0:
                    give = min(n, max(1, p.inv[it] // 2))   # 가진 것의 절반까지만
                    self.cmd(t="site_give", id=s.id, item=it, n=give)
                    break
            return True
        if w.dark > 0.5 or self.rng.random() > B["site.bot_help_rate"] * 0.25:
            return False
        # 내 터에 끈이 모자라면 마른풀로 꼰다
        mine = next((s for s in w.structs.values() if s.kind == "터" and s.owner == p.id), None)
        if mine and "끈" in w.site_need(mine) and not p.has("끈") and p.inv.get("마른풀", 0) >= 3 and not self.busy():
            self.cmd(t="craft", r="끈")
            return True
        for s in w.structs.values():
            if s.kind == "터" and dist(s.x, s.y, p.x, p.y) < 15 and (self.role != "thief" or s.owner == p.id):
                if any(p.inv.get(it, 0) > 0 for it in w.site_need(s)):
                    self.helping = s.id
                    if s.owner != p.id:
                        self.later(0.5, lambda: self.chat_maybe("help_site", 45))
                    return False
        return False

    # ── 장보기: 낮에 가까운 가판에 들러 조가비로 산다 ──
    def shop_maybe(self):
        w, p = self.w, self.p
        if getattr(self, "shop_pid", None) != p.id:
            if getattr(self, "shop_pid", None) is not None:   # 다시 태어난 몸: 전 몸의 장보기는 잊는다 (장날 부름은 남긴다)
                self.shopping = None
            self.shop_pid = p.id
            p.add("조가비", int(B["market.bot_shells"]))
        jang = w.jangnal_day()
        if jang and getattr(self, "jang_day", -1) != w.day_no:   # 장날: 조가비를 더 챙겨 나온다
            self.jang_day = w.day_no
            p.add("조가비", int(B["jangnal.shells"]))
        sid = getattr(self, "shopping", None)
        if sid is not None:
            s = w.structs.get(sid)
            if not s or w.dark > 0.4:
                self.shopping = None
                return False
            if not self.go(s.x, s.y, near=2.2):
                return True
            self.shopping = None
            money = p.inv.get("조가비", 0)
            wares = [i for i in s.inv if i != "조가비" and w.stall_price(s, i) <= money]
            if wares:
                food = [i for i in wares if i in ("구운 고기", "고기 국", "열매")]
                item = self.rng.choice(food if food and p.hunger < 70 else wares)
                self.cmd(t="stall_buy", id=s.id, item=item)
            return True
        rate = B["market.bot_buy_rate"] * 0.25 * (B["jangnal.rate"] if jang else 1.0)
        if w.dark > 0.4 or self.rng.random() > rate or p.inv.get("조가비", 0) <= 0:
            return False
        rng = w.jangnal_shop_range()
        for s in sorted(w.structs.values(), key=lambda s: -w.scale_range(s) if s.kind == "가판" else 0):   # 저울로 다는 가판 먼저, 더 멀리서도 (416장)
            if (s.owner != p.id and s.kind == "가판" and any(i != "조가비" for i in s.inv)
                    and dist(s.x, s.y, p.x, p.y) < rng * w.scale_range(s) * w.gnp_range(s)):   # 간판 (ganpan.py)
                self.shopping = s.id
                return False
        return False

    # ── 불지기 ──
    def think_keeper(self):
        w, p = self.w, self.p
        # 쓰러진 사람 구하기
        for o in w.people.values():
            if o.downed and o.alive and dist(o.x, o.y, p.x, p.y) < 60:
                danger = any(dist(tg.x, tg.y, o.x, o.y) < 8 and tg.state not in ("fed", "flee") for tg in w.tigers.values())
                if not danger:
                    if self.go(o.x, o.y, run=True, near=1.6) and not self.busy():
                        self.cmd(t="revive", id=o.id)
                    return
        f = self.my_fire()
        if not f:
            if p.has("나뭇가지", 4) and p.has("돌", 3):
                if self.go(*CAMP, near=1.0) and not self.busy():
                    self.cmd(t="craft", r="모닥불 자리")
                return
            if not p.has("돌", 3):
                if self.gather("stone", 120, around=CAMP):
                    return
            if self.gather("tree", 140, around=CAMP):
                return
            self.chat_maybe("work", 60)
            return
        near_fire = dist(p.x, p.y, f.x, f.y)
        # 불씨 관리
        if not f.lit:
            if f.fuel < 60 or (f.fuel < B["bot.relight_fuel"] and p.has("나뭇가지")):
                if p.has("나뭇가지"):
                    if self.go(f.x, f.y, near=2.0):
                        self.cmd(t="fuel", id=f.id, item="나뭇가지")
                    return
                if f.pile.get("나뭇가지"):
                    if self.go(f.x, f.y, near=2.0):
                        self.cmd(t="pile_take", id=f.id, item="나뭇가지", n=2)
                    return
                # 재미 시험: r34 385일째 비 오는 밤 — 땔감이 0인 불에 가지 없이 '붙이기'만 매 틱 헛손질했다 → 곁 나무에서 가지부터
                if f.fuel < 60 and self.gather("tree", 60 if w.is_night else 120, around=(f.x, f.y)):
                    return
            if self.dusk_soon(420) or w.is_night or w.hanpa() or w.season == "겨울":   # 겨울엔 낮에도 식는다   # 재미 시험 32: 한파 낮에 꺼진 불을 아무도 안 붙여 주민 아홉이 얼어 죽었다
                need = self.light_need()
                if need and self.gather(need, 80 if need == "grass" else 120, around=(f.x, f.y)):
                    return
                if self.can_light():
                    if self.go(f.x, f.y, near=2.0) and not self.busy():
                        self.cmd(t="light", id=f.id)
                    return
                # 붙일 길이 없으면 낮 일(장작더미 쌓기)을 이어 한다
        else:
            if f.fuel < 200:
                for item in ("장작", "나뭇가지"):
                    if p.has(item):
                        if self.go(f.x, f.y, near=2.0):
                            self.cmd(t="fuel", id=f.id, item=item)
                        return
                for item in ("장작", "나뭇가지"):
                    if f.pile.get(item):
                        if self.go(f.x, f.y, near=2.0):
                            self.cmd(t="pile_take", id=f.id, item=item, n=1)
                        return
        # 나눔
        if w.t - self.last_share > 40 and p.has("열매"):
            for o in self.humans_near(6):
                if o.hunger < 35 and self.memory_bad.get(o.id, 0) < 2:
                    self.last_share = w.t
                    self.cmd(t="give", id=o.id, item="열매")
                    self.line("share")
                    return
        pile_n = sum(f.pile.values())
        lurk = w.dark > 0.4 and any(tg.state not in ("fed", "flee", "trapped") and dist(tg.x, tg.y, p.x, p.y) < 60 for tg in w.tigers.values())   # run34 269일째 새벽: 호랑이가 맴도는데 동트기 전 다들 흩어져 혼자 남은 사람이 물렸다
        if w.is_night or self.dusk_soon(90) or lurk:
            if w.is_night:
                self.chat_maybe("night", 70)
            # 장작이 바닥나면 근처 나무까지 뛰어간다
            if f.lit and f.fuel < 150 and pile_n == 0 and not p.has("나뭇가지"):
                if self.gather("tree", f.radius + 22, around=(f.x, f.y)):
                    return
            if near_fire > f.radius * 0.6 + 1 and not self.busy():
                self.go(f.x, f.y, near=f.radius * 0.5)
                return
            if not self.busy():
                self.stay_in_light(f)
            return
        # 2단계: 고기 굽기, 마을 세우기, 창고, 사람 받아들이기
        if f.lit and p.has("생고기") and not self.busy():
            if self.go(f.x, f.y, near=2.2):
                self.cmd(t="craft", r="구운 고기")
            return
        if not w.is_night and f.lit is not None:
            v = w.villages.get(getattr(p, "village", None))
            if v is None and w.day_no >= 2 and not self.dusk_soon(400):
                if p.has("가죽") and (p.has("끈") or p.has("넥타이")) and p.has("나뭇가지", 3):
                    spot = (f.x + 7, f.y - 5)
                    if self.go(*spot, near=0.8) and not self.busy():
                        p.facing = 0.0
                        self.cmd(t="craft", r="마을 깃발", name="강가 마을")
                    return
                if p.has("가죽") and not (p.has("끈") or p.has("넥타이")):
                    if p.has("마른풀", 3):
                        self.cmd(t="craft", r="끈")
                        return
                    if self.gather("grass", 80, around=(f.x, f.y)):
                        return
            if v is not None:
                if not getattr(self, "said_village", False):
                    self.said_village = True
                    self.line("village", v=v["name"])
                # 믿을 만한 사람 받아들이기
                for o in self.humans_near(4):
                    if o.id in v["members"] or o.id in v["banned"]:
                        continue
                    trusted = self.helped.get(o.id, 0) >= 1 and self.memory_bad.get(o.id, 0) < 2
                    bot_ok = o.bot is not None and o.bot.role in ("explorer", "timid")
                    if trusted or bot_ok:
                        self.cmd(t="invite", id=o.id)
                        if not o.bot:
                            self.line("invite", who=self.label(o))
                        return
                has_store = any(s.kind == "창고" and s.village == v["id"] for s in w.structs.values())
                if not has_store and "창고" in p.knows and not self.dusk_soon(500):
                    need = {"나뭇가지": 6, "돌": 4}
                    if not (p.has("끈", 2) or (p.has("끈") and p.has("넥타이"))):
                        if p.has("마른풀", 3):
                            self.cmd(t="craft", r="끈")
                            return
                        if self.gather("grass", 80, around=(f.x, f.y)):
                            return
                    for item, n in need.items():
                        if not p.has(item, n):
                            if item == "나뭇가지" and f.pile.get("나뭇가지", 0) >= n + 6:
                                if self.go(f.x, f.y, near=2.0):
                                    self.cmd(t="pile_take", id=f.id, item="나뭇가지", n=n)
                                return
                            if self.gather("tree" if item == "나뭇가지" else "stone", 120, around=(f.x, f.y)):
                                return
                    spot = (f.x - 6, f.y + 6)
                    if self.go(*spot, near=0.8) and not self.busy():
                        p.facing = 1.5
                        self.cmd(t="craft", r="창고")
                    return
                store = next((s for s in w.structs.values() if s.kind == "창고" and s.village == v["id"]), None)
                if store and (p.inv.get("열매", 0) > 5 or p.inv.get("구운 고기", 0) > 1):
                    if self.go(store.x, store.y, near=2.0):
                        item = "열매" if p.inv.get("열매", 0) > 5 else "구운 고기"
                        self.cmd(t="store_put", id=store.id, item=item, n=p.inv[item] - (3 if item == "열매" else 1))
                    return
        # 낮: 장작더미 쌓기
        carry = p.inv.get("나뭇가지", 0)
        if carry >= 6 or (carry > 0 and self.dusk_soon(200)):
            if self.go(f.x, f.y, near=2.0):
                keep = 2 if not f.lit else 0
                if carry - keep > 0:
                    self.cmd(t="pile_put", id=f.id, item="나뭇가지", n=carry - keep)
                if keep and f.fuel < 200:
                    self.cmd(t="fuel", id=f.id, item="나뭇가지")
            return
        if pile_n < 24:
            if self.gather("tree", 120, around=(f.x, f.y)):
                if self.rng.random() < 0.01:
                    self.chat_maybe("work", 60)
                return
        if p.inv.get("열매", 0) < 4 and self.gather("bush", 100, around=(f.x, f.y)):
            return
        if p.inv.get("마른풀", 0) < 2 and self.gather("grass", 60, around=(f.x, f.y)):
            return
        if p.lighter <= 0 and p.has("부싯돌") and not (p.has("돌") or p.has("돌날")):
            if self.gather("stone", 120, around=(f.x, f.y)):
                return
        self.stay_in_light(f)

    # ── 밤도둑 ──
    def think_thief(self):
        w, p = self.w, self.p
        f = self.my_fire()
        if self.stealing_from:
            o = w.people.get(self.stealing_from)
            if not o or not o.active or w.t - self.last_steal > 12:
                self.stealing_from = None
            elif not self.busy():
                if self.go(o.x, o.y, near=1.4):
                    self.cmd(t="steal", id=o.id)
                    self.stealing_from = None
                return
            else:
                return
        if f and (w.is_night or self.dusk_soon(100)):
            keeper = next((b.p for b in getattr(w, "bots", []) if b.role == "keeper" and b.p.active), None)
            guard = w.jangseung_near(f.x, f.y)   # 장승이 지키는 불가엔 손대지 못한다 (예순여덟째 장)
            if guard:
                w.jangseung_deter(p, guard)
            elif dist(p.x, p.y, f.x, f.y) < 25 and w.alarm_near(f.x, f.y):   # 경보기 끈 (336장)
                guard = w.alarm_near(f.x, f.y)
                w.alarm_deter(p, guard)
            # 장작더미 슬쩍
            if not guard and f.pile and w.t - self.last_steal > 75:
                watchers = [o for o in w.people.values() if o.active and o is not p and dist(o.x, o.y, f.x, f.y) < 6]
                if not watchers or self.rng.random() < 0.15:
                    if self.go(f.x, f.y, near=2.0):
                        item = "장작" if f.pile.get("장작") else next(iter(f.pile))
                        self.cmd(t="pile_take", id=f.id, item=item, n=min(3, f.pile[item]))
                        self.last_steal = w.t
                    return
            # 가만히 있는 사람 주머니
            if not guard and w.t - self.last_steal > 110:
                for o in self.humans_near(14):
                    if o.bot and o.bot.role == "keeper":
                        continue
                    robbed = getattr(self, "robbed", {})
                    if w.t - robbed.get(o.id, -1e9) < B["combat.thief_victim_gap"]:
                        continue   # 한 사람만 밤새 털지는 않는다
                    sh = w.in_shelter(o.x, o.y)
                    if sh and sh.owner == o.id:
                        continue   # 제 집 안에 든 사람은 건드리지 못한다
                    if w.jangseung_near(o.x, o.y) or w.alarm_near(o.x, o.y):
                        continue   # 장승·경보기 곁 사람도
                    still = w.t - o.last_move > 5 and o.inv
                    if still and self.rng.random() < 0.3:
                        self.stealing_from = o.id
                        self.last_steal = w.t
                        self.robbed = robbed; robbed[o.id] = w.t
                        return
            if w.is_night:
                self.chat_maybe("night", 90)
            if not self.busy():
                spot = self.watch.get("spot")
                if not spot or w.t > self.watch.get("until", 0):
                    a = self.rng.random() * math.tau
                    r = max(2.5, f.radius * 0.55)
                    self.watch = {"spot": (f.x + math.cos(a) * r, f.y + math.sin(a) * r), "until": w.t + 25}
                self.go(*self.watch["spot"], near=0.8)
            return
        if w.is_night:
            # 불이 없으면 열차 칸에 숨는다
            self.go(*WRECK, near=1.0)
            return
        # 낮: 자기 몫 챙기기
        if p.inv.get("열매", 0) < 8 and self.gather("bush", 160):
            self.chat_maybe("work", 90)
            return
        if p.inv.get("나뭇가지", 0) < 5 and self.gather("tree", 120):
            return
        if f:
            self.go(f.x + 5, f.y + 3, near=2.0)
        else:
            self.go(CAMP[0] + 6, CAMP[1] + 4, near=2.0)

    # ── 탐험가 ──
    def think_explorer(self):
        w, p = self.w, self.p
        fol = getattr(self, "follow_me", None)
        # 창 만들기
        if not p.has("돌창") and not self.busy():
            for r in ("끈", "돌날", "돌창", "횃불"):
                if r == "횃불" and (p.has("횃불") or p.torch > 0):
                    continue
                if r == "끈" and (p.has("끈") or p.has("넥타이")):
                    continue
                if r == "돌날" and p.has("돌날"):
                    continue
                if w.can_craft(p, r):
                    self.stop()
                    self.cmd(t="craft", r=r)
                    return
        if self.busy():
            return
        f = self.nearest_lit(500) or self.my_fire(200)
        if w.is_night or self.dusk_soon(60):
            if self.night_plan is None:
                self.night_plan = "out" if self.rng.random() < 0.45 else "fire"
                if self.night_plan == "out":
                    self.line("night")
            if self.night_plan == "out" and (p.torch > 0 or p.has("횃불")):
                if p.torch <= 0 and f and f.lit:
                    if self.go(f.x, f.y, near=2.0):
                        self.cmd(t="torch", id=f.id)
                    return
                if p.torch > 25:
                    if not self.waypoint or dist(p.x, p.y, *self.waypoint) < 3:
                        a = self.rng.random() * math.tau
                        base = (f.x, f.y) if f else CAMP
                        self.waypoint = (clamp(base[0] + math.cos(a) * 70, 50, W - 50), clamp(base[1] + math.sin(a) * 70, 50, H - 50))
                    self.go(*self.waypoint)
                    return
            if f and f.lit:
                if dist(p.x, p.y, f.x, f.y) > f.radius * 0.6:
                    self.go(f.x, f.y, run=w.is_night, near=f.radius * 0.5)
                else:
                    if p.has("나뭇가지", 2) and f.fuel < 400:
                        self.cmd(t="fuel", id=f.id, item="나뭇가지")
                    else:
                        self.stay_in_light(f)
                return
            if f:
                self.go(f.x, f.y, near=2)
                return
            self.go(*WRECK, near=1)
            return
        self.night_plan = None
        # 2단계: 활 만들기, 사냥, 고기·가죽 나누기
        if "활" in p.knows and not p.has("활") and not self.busy():
            if p.has("나뭇가지", 2) and (p.inv.get("끈", 0) + p.inv.get("넥타이", 0)) >= 2:
                self.cmd(t="craft", r="활")
                return
            if p.inv.get("끈", 0) < 2 and p.has("마른풀", 3):
                self.cmd(t="craft", r="끈")
                return
        if p.has("활") and p.inv.get("화살", 0) < 2 and w.can_craft(p, "화살"):
            self.cmd(t="craft", r="화살")
            return
        if p.has("활") and not getattr(self, "said_bow", False):
            self.said_bow = True
            self.line("bow")
        keeper = next((b.p for b in getattr(w, "bots", []) if b.role == "keeper" and b.p.active), None)
        if keeper and p.has("부싯돌") and not keeper.has("부싯돌") and keeper.lighter <= 1 \
                and dist(p.x, p.y, keeper.x, keeper.y) < 200:
            if self.go(keeper.x, keeper.y, near=2.5):
                self.cmd(t="give", id=keeper.id, item="부싯돌")
            return
        loot = (p.inv.get("생고기", 0) + p.inv.get("가죽", 0))
        if keeper and loot >= 2 and dist(p.x, p.y, keeper.x, keeper.y) < 200:
            if self.go(keeper.x, keeper.y, near=2.5):
                item = "가죽" if p.has("가죽") else "생고기"
                self.cmd(t="give", id=keeper.id, item=item)
            return
        for g in w.graves.values():
            if g.cause == "drop" and (g.inv.get("생고기") or g.inv.get("가죽")) and dist(g.x, g.y, p.x, p.y) < 30:
                if self.go(g.x, g.y, near=1.8):
                    self.cmd(t="loot", id=g.id)
                return
        armed = p.has("돌창") or (p.has("활") and p.has("화살"))
        if armed and w.until_dusk() > 300 and getattr(self, "hunted", 0) < 4:
            prey = min((a for a in w.animals.values() if dist(a.x, a.y, p.x, p.y) < 120),
                       key=lambda a: dist(a.x, a.y, p.x, p.y), default=None)
            if prey:
                d = dist(prey.x, prey.y, p.x, p.y)
                if p.has("활") and p.has("화살") and d < 14:
                    self.stop()
                    before = len(w.animals)
                    self.cmd(t="shoot")
                    if len(w.animals) < before:
                        self.hunted = getattr(self, "hunted", 0) + 1
                        self.chat_maybe("hunt", 5)
                    return
                if d < 2.6:
                    before = len(w.animals)
                    self.cmd(t="attack")
                    if len(w.animals) < before:
                        self.hunted = getattr(self, "hunted", 0) + 1
                        self.chat_maybe("hunt", 5)
                    return
                self.go(prey.x, prey.y, near=2.0)   # 살금살금 걷는다 (달리면 들킨다)
                return
        if p.inv.get("열매", 0) < 3 and w.res_near(p.x, p.y, 25, "bush") and self.gather("bush", 25):
            return
        if not p.has("횃불") and p.inv.get("마른풀", 0) < 2 and self.rng.random() < 0.3:
            if self.gather("grass", 40):
                return
        if not p.has("돌", 2) and not p.has("돌날") and not p.has("돌창"):
            if self.gather("stone", 60):
                return
        if not p.has("나뭇가지", 3) and not p.has("돌창") and self.gather("tree", 60):
            return
        # 가는 길에 보이는 부싯돌은 줍는다
        fl = w.res_near(p.x, p.y, 15, "flint")
        if fl and p.inv.get("부싯돌", 0) < 3:
            self.gather("flint", 15)
            if self.rng.random() < 0.3:
                self.chat_maybe("found", 30)
            return
        if not self.waypoint or dist(p.x, p.y, *self.waypoint) < 4:
            for _ in range(20):
                x, y = self.rng.uniform(80, W - 80), self.rng.uniform(80, H - 80)
                if dist(x, y, *CAMP) < 450 and w.cell(x, y) not in (WATER, CLIFF):
                    self.waypoint = (x, y)
                    break
            if self.rng.random() < 0.3:
                self.chat_maybe("work", 50)
        # 해 지기 전에 돌아올 수 있을 만큼만 간다
        home = (f.x, f.y) if f else CAMP
        if dist(p.x, p.y, *home) / 3.6 > w.until_dusk() - 40:
            self.go(*home, run=True)
            return
        self.go(*self.waypoint)

    # ── 겁쟁이 ──
    def think_timid(self):
        w, p = self.w, self.p
        f = self.nearest_lit(120)
        if w.is_night or self.dusk_soon(120):
            if f:
                if dist(p.x, p.y, f.x, f.y) > max(1.5, f.radius * 0.4):
                    self.go(f.x, f.y, run=w.is_night, near=max(1.2, f.radius * 0.35))
                    return
                if w.is_night:
                    self.chat_maybe("night", 80)
                if not self.busy():
                    self.stay_in_light(f)
                return
            # 불이 없으면 열차 칸에 숨는다
            if not in_wreck(p.x, p.y):
                if self.night_plan != "hide":
                    self.night_plan = "hide"
                    self.line("hide")
                self.go(*WRECK, run=w.is_night, near=0.8)
            else:
                self.stop()
                if w.is_night:
                    self.chat_maybe("night", 100)
            return
        self.night_plan = None
        if self.busy():
            return
        home = WRECK
        # 2단계: 진흙으로 토기 굽기 (공대생 기억)
        lit = self.nearest_lit(120)
        if "토기" in p.knows and not p.has("토기") and lit and w.day_no >= 1 and not self.dusk_soon(240):
            if not p.has("진흙", 3):
                if self.gather("clay", 90, around=(lit.x, lit.y)):
                    return
            elif self.go(lit.x, lit.y, near=2.2):
                had = "토기" in p.mastered
                self.cmd(t="craft", r="토기")
                self.watch_pottery = not had
            return
        if p.has("토기") and getattr(self, "watch_pottery", False):
            self.watch_pottery = False
            self.line("invent")
        if p.inv.get("마른풀", 0) < 6 and self.gather("grass", 50, around=home):
            return
        if p.inv.get("열매", 0) < 3 and self.gather("bush", 55, around=home):
            return
        if w.can_craft(p, "끈") and not p.has("끈"):
            self.cmd(t="craft", r="끈")
            return
        if p.has("끈") and w.can_craft(p, "활비비") and not p.has("활비비"):
            self.cmd(t="craft", r="활비비")
            return
        # 사람 곁에 붙어 있는다
        close = [o for o in self.humans_near(30)]
        if close:
            o = min(close, key=lambda o: dist(o.x, o.y, p.x, p.y))
            if dist(o.x, o.y, *home) < 70:
                self.go(o.x, o.y, near=4)
                return
        self.go(home[0] + 6, home[1] + 6, near=3)
        self.chat_maybe("work", 120)


def spawn_bots(world):
    saved = {getattr(p, "bot_role", None): p for p in world.people.values() if getattr(p, "bot_role", None)}
    bots = [Bot(world, r, saved.get(r)) for r in ("keeper", "thief", "explorer", "timid")]
    world.bots = bots
    # 첫 열차 전에 미리 탄 승객들
    return bots
