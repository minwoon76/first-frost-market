"""동식물 도감 (사백여든한째 장 "도감").

- **도감**(손물건: 가죽 1 + 숯 1 + 끈 1): 가죽 표지에 숯으로 그려 넣는 공책.
- 도감을 지니고 있으면, 처음 손에 넣은 들풀·열매·물고기·짐승·벌레를 저절로 그려 넣는다 (CATALOG, p.dgm).
  - B["dgm.step"]쪽마다 기쁨 B["dgm.joy"]초. 다 채우면 "박물학자".
- 도감 보기(쓰기 "도감"): 몇 쪽 채웠는지, 아직 못 그린 것을 갈래마다 하나씩 귀띔해 준다.
- 곁(B["dgm.r"]m) 주민은 하루 한 번 도감을 들여다보고 신기해한다 (B["dgm.show"]쪽 넘으면, helped).
  그러고는 아직 못 그린 것 하나가 어디 있는지 알려 준다.
- 회사 엑셀 대신, 내 손으로 그린 산과 강의 목록.
- 기록: dgm(목록), dgm_made, dgm_reads, dgm_shown, dgm_done.
"""
from ..config import B
from ..terrain import dist

BOOK = "도감"
CATALOG = {
    "열매와 나물": ("열매", "산딸기", "오디", "다래", "머루", "도토리", "밤", "고사리", "쑥", "나물", "도라지", "산삼", "표고", "버섯", "독버섯",
                 "머위", "찔레순", "부추", "개암", "대추", "앵두", "민들레"),
    "꽃과 나무": ("진달래", "봉숭아꽃", "국화", "솔방울", "송진", "버들가지", "해바라기씨"),
    "물살이": ("물고기", "빙어", "연어", "가재", "다슬기", "참게", "미꾸라지", "개구리", "메기", "우렁이"),
    "짐승과 새": ("꿩 알", "오리알", "깃털", "뱀", "여우 가죽", "곰가죽", "녹각", "스라소니 가죽", "호랑이 가죽", "고슴도치"),
    "벌레": ("메뚜기", "매미 허물", "꿀", "방아깨비", "무당벌레", "잠자리"),
    "돌과 옛것": ("화석", "수정", "옥돌", "별똥돌"),
}
WHERE = {"열매와 나물": "덤불과 숲 그늘", "꽃과 나무": "들판과 강가 나무", "물살이": "강물 속", "짐승과 새": "깊은 숲", "벌레": "여름 풀숲", "돌과 옛것": "바위 언덕과 굴"}
ALL = [n for v in CATALOG.values() for n in v]
GROUP = {n: g for g, v in CATALOG.items() for n in v}


class DogamSystem:
    COMMANDS = {}

    def dgm_made_hook(self, p, name):
        if name != BOOK:
            return
        p.dgm_made = getattr(p, "dgm_made", 0) + 1
        if p.dgm_made <= 1 and not p.bot:
            p.say("가죽 표지에 숯 한 자루. 도감이 생겼다! 지니고 다니면 처음 보는 풀·열매·물고기·짐승을 그려 넣게 된다.", "good")

    def _dgm(self, p):
        if not isinstance(getattr(p, "dgm", None), list):
            p.dgm = []
        return p.dgm

    def dgm_missing(self, p):
        have = set(self._dgm(p))
        return [n for n in ALL if n not in have]

    def dgm_read(self, p):
        if not p.has(BOOK):
            return
        got = self._dgm(p)
        p.dgm_reads = getattr(p, "dgm_reads", 0) + 1
        miss = self.dgm_missing(p)
        if not miss:
            p.say(f"도감 {len(ALL)}쪽을 다 채웠다. 이 땅의 풀과 짐승을 다 안다. 나는 이제 박물학자다.", "good")
            return True
        hints = []
        for g, v in CATALOG.items():
            m = [n for n in v if n in miss]
            if m:
                hints.append(f"{g} {len(v) - len(m)}/{len(v)} (다음: {WHERE[g]}의 {m[0]})")
        p.say(f"도감을 펼쳤다. {len(got)}/{len(ALL)}쪽. " + " · ".join(hints[:3]), "info")
        return True

    def dgm_view(self, p):
        return [len(self._dgm(p)), len(ALL)]

    def _dgm_add(self, p, name):
        got = self._dgm(p)
        got.append(name)
        n = len(got)
        p.out.append({"k": "good", "m": f"도감에 새로 그렸다: {name} ({n}/{len(ALL)})"})
        if n >= len(ALL):
            p.dgm_done = 1
            p.joy = max(getattr(p, "joy", 0.0), B["dgm.joy"] * 3)
            p.say("마지막 쪽까지 다 그렸다! 손때 묻은 도감 한 권. 이 땅의 박물학자가 되었다.", "good")
        elif n % int(B["dgm.step"]) == 0:
            p.joy = max(getattr(p, "joy", 0.0), B["dgm.joy"])
            p.say(f"도감이 {n}쪽이 되었다. 넘겨 보면 그날그날이 떠오른다.", "good")

    def _step_dogam(self, dt):
        self._dgm_acc = getattr(self, "_dgm_acc", 0.0) + dt
        if self._dgm_acc < 3.0:
            return
        self._dgm_acc = 0.0
        day = self.day_no
        for p in self.people.values():
            if p.bot or not p.alive or not p.present or not p.inv.get(BOOK):
                continue
            have = set(self._dgm(p))
            for name in list(p.inv):
                if name in GROUP and name not in have and p.inv.get(name):
                    self._dgm_add(p, name)
                    have.add(name)
            if len(have) < B["dgm.show"]:
                continue
            for q in self.people.values():
                if not q.bot or not q.alive or not q.present or dist(q.x, q.y, p.x, p.y) > B["dgm.r"]:
                    continue
                if getattr(q, "_dgm_day", None) == day:
                    continue
                q._dgm_day = day
                q.bot.helped[p.id] = q.bot.helped.get(p.id, 0) + 1
                p.dgm_shown = getattr(p, "dgm_shown", 0) + 1
                miss = self.dgm_missing(p)
                tip = f" {miss[0]}은(는) {WHERE[GROUP[miss[0]]]}에서 봤어요." if miss else ""
                p.say(f"{q.name}이(가) 어깨 너머로 도감을 들여다본다. \"이걸 다 직접 그렸어요?{tip}\"", "info")
                break
