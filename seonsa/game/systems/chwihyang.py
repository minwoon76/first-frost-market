"""취향 (오백스물둘째 장 "취향").

- 주민마다 좋아하는 갈래(단것·고기·꽃·반짝이는 것·따뜻한 것·나물)와 아주 좋아하는 물건 하나, 싫어하는 갈래 하나가 있다
  (이름으로 정해짐). 물건을 건네면 (social._give → cwi_gift) 주민마다 하루 한 번:
  아주 좋아하는 물건 → 정 B["cwi.best"], 좋아하는 갈래 → 정 B["cwi.like"], 싫어하는 갈래 → "아… 고마워요" (정 없음).
- 아는 주민에게 뭘 좋아하는지 물을 수 있다 (cwi_ask{id}, 주민마다 하루 한 번). 처음엔 좋아하는 갈래를 귀띔하고,
  다시 물으면 싫어하는 것, 그다음엔 아주 좋아하는 물건을 수줍게 털어놓는다. 알아낸 것은 기억해 둔다 (cwi_known).
- 기록: cwi_known {봇: [갈래 알았나, 싫은 것 알았나, 최애 알았나]}, cwi_asks, cwi_hits(좋아하는 걸 준 번), cwi_best_n, cwi_day{봇: 날}.
"""
import zlib

from ..config import B
from ..terrain import dist

CATS = {
    "단것": ("꿀", "엿", "약과", "곶감", "산딸기", "오디", "앵두", "머루", "다래", "꿀떡", "식혜", "강정", "참외", "군밤"),
    "고기": ("구운 고기", "육포", "삼계탕", "구운 물고기", "훈제 연어", "구운 연어", "절인 고기", "말린 생선"),
    "꽃": ("꽃다발", "꽃반지", "국화", "진달래", "봉숭아꽃", "철쭉", "민들레", "네잎클로버"),
    "반짝이는 것": ("진주", "옥돌", "수정", "구슬", "청동 거울", "옥 귀걸이", "별똥돌", "조가비"),
    "따뜻한 것": ("털장갑", "털신", "버선", "솜옷", "손난로", "탕파", "짚신"),
    "나물": ("나물무침", "고사리나물", "죽순나물", "쑥떡", "도토리묵", "메밀묵", "나물"),
}
NAMES = list(CATS)
HINTS = {"단것": "입이 심심할 땐 달달한 게 최고죠.", "고기": "기운 없을 땐 고기 한 점이면 살아나요.",
         "꽃": "길가에 핀 꽃만 봐도 마음이 놓여요.", "반짝이는 것": "반짝반짝하는 걸 보면 괜히 갖고 싶어요.",
         "따뜻한 것": "저는 추위를 많이 타서요. 따뜻한 게 좋아요.", "나물": "어릴 적 할머니가 무쳐 주던 나물이 그리워요."}


def cat_of(item):
    for c, items in CATS.items():
        if item in items:
            return c
    return None


class ChwihyangSystem:
    COMMANDS = {"cwi_ask": ("_cmd_cwi_ask", True)}

    def cwi_taste(self, bid):
        h = zlib.crc32(f"cwi:{bid}".encode())
        like = NAMES[h % len(NAMES)]
        hate = NAMES[(h // 7 + 1 + (h % len(NAMES))) % len(NAMES)]
        if hate == like:
            hate = NAMES[(NAMES.index(like) + 1) % len(NAMES)]
        best = CATS[like][(h // 101) % len(CATS[like])]
        return like, hate, best

    def cwi_gift(self, p, o, item):
        if p.bot or not o or not o.bot:
            return
        c = cat_of(item)
        if not c:
            return
        like, hate, best = self.cwi_taste(o.id)
        days = dict(getattr(p, "cwi_day", None) or {})
        if days.get(str(o.id)) == self.day_no:
            return
        if item == best:
            days[str(o.id)] = self.day_no
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["cwi.best"])
            p.cwi_hits = getattr(p, "cwi_hits", 0) + 1
            p.cwi_best_n = getattr(p, "cwi_best_n", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["cwi.joy"])
            self._cwi_learn(p, o.id, 2)
            p.say(f"{o.name}의 눈이 동그래진다. \"{item}! 제가 제일 좋아하는 거 어떻게 알았어요?\" 한참을 웃는다.", "good")
        elif c == like:
            days[str(o.id)] = self.day_no
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["cwi.like"])
            p.cwi_hits = getattr(p, "cwi_hits", 0) + 1
            self._cwi_learn(p, o.id, 0)
            p.say(f"{o.name}: \"와, {c}! 딱 제 취향이에요.\"", "good")
        elif c == hate:
            days[str(o.id)] = self.day_no
            self._cwi_learn(p, o.id, 1)
            p.say(f"{o.name}: \"아… 고마워요.\" 웃는 얼굴이 어딘가 어색하다. ({c}은(는) 별로인가 보다)", "info")
        p.cwi_day = days

    def _cwi_learn(self, p, bid, i):
        known = dict(getattr(p, "cwi_known", None) or {})
        k = list(known.get(str(bid)) or [0, 0, 0])
        k[i] = 1
        known[str(bid)] = k
        p.cwi_known = known

    def cwi_can(self, p):
        if p.bot:
            return None
        asked = getattr(p, "cwi_ask_day", None) or {}
        best, bd = None, 30.0
        for o in self.people.values():
            if o.bot and o.alive and o.active and o.id in p.known and asked.get(str(o.id)) != self.day_no:
                d = dist(o.x, o.y, p.x, p.y)
                if d < bd:
                    best, bd = o.id, d
        return best

    def cwi_view(self, p):
        """곁 주민들의 알아낸 취향: [[id, 좋아하는 갈래|None, 싫은 것|None, 최애|None]]"""
        out = []
        known = getattr(p, "cwi_known", None) or {}
        for sid, k in known.items():
            o = self.people.get(int(sid))
            if not o or not o.alive or dist(o.x, o.y, p.x, p.y) > B["cwi.r"] * 2:
                continue
            like, hate, best = self.cwi_taste(o.id)
            out.append([o.id, like if k[0] else None, hate if k[1] else None, best if k[2] else None])
        return out

    def _cmd_cwi_ask(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["cwi.r"]:
            return p.say("물어볼 이웃이 곁에 없다.")
        asked = dict(getattr(p, "cwi_ask_day", None) or {})
        if asked.get(str(o.id)) == self.day_no:
            return p.say(f"{o.name}: \"오늘은 제 얘기 많이 했어요. 이번엔 당신 얘기 해 봐요.\"")
        asked[str(o.id)] = self.day_no
        p.cwi_ask_day = asked
        p.cwi_asks = getattr(p, "cwi_asks", 0) + 1
        like, hate, best = self.cwi_taste(o.id)
        k = list((getattr(p, "cwi_known", None) or {}).get(str(o.id)) or [0, 0, 0])
        if not k[0]:
            self._cwi_learn(p, o.id, 0)
            p.say(f"{o.name}: \"저요? 음… {HINTS[like]}\" ({o.name}은(는) {like}을(를) 좋아한다)", "info")
        elif not k[1]:
            self._cwi_learn(p, o.id, 1)
            p.say(f"{o.name}: \"싫어하는 거요? {hate}… 그건 좀. 미안해요, 까다롭죠?\"", "info")
        elif not k[2] and o.bot.helped.get(p.id, 0) >= B["cwi.trust"]:
            self._cwi_learn(p, o.id, 2)
            p.say(f"{o.name}이(가) 귓속말을 한다. \"사실… 제일 좋아하는 건 {best}예요. 비밀이에요!\"", "good")
        elif not k[2]:
            p.say(f"{o.name}: \"제일 좋아하는 거요? 헤헤, 그건 좀 더 친해지면 말해 줄게요.\"", "info")
        else:
            p.say(f"{o.name}: \"이제 저보다 저를 더 잘 아시네요!\"", "good")
        return True
