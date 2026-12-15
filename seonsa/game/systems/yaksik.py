"""약식 (칠백여든아홉째 장 "약식").

- 약식(레시피, 쌀 2 + 대추 1 + 밤 1 + 꿀 1, 토기, 불, 대추를 얻고 나서): 쌀을 쪄 꿀·대추·밤을 버무려 다시 찐
  달고 쫀득한 밥. 세 덩이. 상하지 않는다.
- 까마귀 밥 (yks_offer{id}): 정월 대보름(bureom_day) 날 내 밭·논 곁(B["yks.reach"]m)에서 약식 한 덩이를 밭머리
  돌 위에 놓아 까마귀에게 준다 ("까마귀가 임금을 살렸다"는 옛이야기, 까마귀 제삿날).
  · 그 밭은 그해 농사철(B["yks.days"]일) 동안 새벽 까마귀가 씨를 쪼지 않는다 (kkamagwi.py yks_guard).
  · 이튿날 아침 그 밭머리에 까마귀가 반짝이는 것을 물어다 놓는다: 조가비 B["yks.gift"] (한 해 한 번).
- 먹기: 달고 든든하다 (food).
- 세계 저장: yks_fields {밭 id: [준 날, 준 사람 id, 선물 줬나]}. 기록: yks_offers, yks_saved, yks_gifts.
"""
from ..config import B
from ..terrain import dist

CAKE = "약식"


class YaksikSystem:
    COMMANDS = {"yks_offer": ("_cmd_yks_offer", True)}

    def _yks(self):
        d = getattr(self, "yks_fields_map", None)
        if d is None:
            d = self.yks_fields_map = {}
        return d

    def yks_guard(self, s):
        """kkamagwi 새벽 쪼기에서: 약식을 받은 밭인가."""
        e = self._yks().get(str(s.id))
        return bool(e) and 0 <= self.day_no - e[0] < B["yks.days"]

    def yks_field(self, p):
        best, bd = None, B["yks.reach"]
        for s in self.structs.values():
            if s.kind not in ("밭", "논") or s.owner != p.id:
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if d <= bd:
                best, bd = s, d
        return best

    def _cmd_yks_offer(self, p, msg):
        if not self.bureom_day():
            return p.say("까마귀에게 약식을 주는 건 정월 대보름날이다.")
        if not p.has(CAKE):
            return p.say("까마귀에게 놓아 줄 약식이 없다. (쌀 2, 대추·밤·꿀 하나씩을 토기에 쪄 낸다)")
        s = self.structs.get(msg.get("id")) if msg.get("id") is not None else self.yks_field(p)
        if not s or s.kind not in ("밭", "논") or s.owner != p.id or dist(s.x, s.y, p.x, p.y) > B["yks.reach"]:
            return p.say("내 밭이나 논 곁에서 밭머리 돌 위에 놓아 준다.")
        if self.yks_guard(s):
            return p.say("이 밭엔 벌써 약식을 놓아 주었다.")
        p.take(CAKE, 1)
        self._yks()[str(s.id)] = [self.day_no, p.id, 0]
        p.yks_offers = getattr(p, "yks_offers", 0) + 1
        p.say("밭머리 넓적한 돌 위에 약식 한 덩이를 놓았다. \"까마귀야, 옛날 임금님 살린 은혜 갚는다. 우리 씨는 쪼지 마라.\" 까악— 미루나무 위에서 대답한다.", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 밭머리 돌 위에 약식을 놓고 까마귀를 부른다.", p.x, p.y)
        return True

    def yks_saved(self, s, o):
        if o:
            o.yks_saved = getattr(o, "yks_saved", 0) + 1

    def _step_yaksik(self, dt):
        if getattr(self, "_yks_day", None) == self.day_no or self.dark > 0.5:
            return
        self._yks_day = self.day_no
        for k, e in list(self._yks().items()):
            if self.day_no - e[0] >= B["yks.days"]:
                del self._yks()[k]
                continue
            if e[2] or self.day_no <= e[0]:
                continue
            o = self.people.get(e[1])
            if not o or not o.alive or o.bot or not o.present:
                continue   # 주인이 접속해 있을 때 (하루 한 번 사건)
            e[2] = 1
            n = int(B["yks.gift"])
            if n > 0:
                o.add("조가비", n)
            o.yks_gifts = getattr(o, "yks_gifts", 0) + 1
            o.say(f"아침에 밭머리 돌 위를 보니 약식은 간데없고, 반들반들한 조가비 {n}개가 놓여 있다. 까마귀가 갚았나 보다!", "good")

    def yks_view(self, p):
        mine = [int(k) for k, e in self._yks().items() if e[1] == p.id]
        if not (mine or p.inv.get(CAKE) or getattr(p, "yks_offers", 0)):
            return None
        return [mine, getattr(p, "yks_offers", 0), getattr(p, "yks_saved", 0)]
