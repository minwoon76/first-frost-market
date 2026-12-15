"""약장수 (오백마흔일곱째 장 "약장수").

- B["ykj.every"]일마다(엿장수·보부상과 엇갈려) 낮에 떠돌이 약장수가 사람 사는 집 곁에 판을 편다 (Struct "약장수", 주인 없음).
  북을 둥둥 치며 "애들은 가라! 한 병이면 고뿔·배탈·허리병이 싹!" 만병통치약을 조가비 B["ykj.price"]에 판다.
- 곁(B["ykj.crowd"]m)에 모인 주민은 10초마다 B["ykj.fool"] 확률로 하나씩 산다 (속는다).
- 약장수가 떠날 때(해 질 녘·날이 바뀌면) 산 주민은 B["ykj.sick"] 확률로 배탈이 난다 (sickness.fall_ill → 약손·약탕으로 돌볼 수 있다).
- 나는:
  · 사 보기 (ykj_buy): 먹어 보면 물엿에 쑥물이다 (ykj_fake). 속은 셈이지만 정체를 안다.
  · 냄새 맡기 (ykj_sniff): 쑥을 알면(가방에 쑥이 있거나 뜯어 본 적이 있으면) 물엿에 쑥물인 걸 맡아 낸다.
  · 정체 밝히기 (ykj_expose): 가짜인 걸 알면 사람들 앞에서 밝힌다. 약장수는 줄행랑, 곁 아는 주민 정 +1 (산 이는 조가비 돌려받아 +1 더),
    배탈도 안 난다. 마을 연대기에 남는다.
- 기록: ykj_seen, ykj_bought, ykj_fake, ykj_known_day, ykj_exposed.
"""
import math

from ..config import B
from ..terrain import CLIFF, WATER, dist, in_wreck
from .village import struct_role

SELLER = "약장수"
FAKE = "만병통치약"


class YakjangsuSystem:
    COMMANDS = {"ykj_buy": ("_cmd_ykj_buy", True), "ykj_sniff": ("_cmd_ykj_sniff", True), "ykj_expose": ("_cmd_ykj_expose", True)}

    def ykj_here(self):
        return next((s for s in self.structs.values() if s.kind == SELLER), None)

    def ykj_day(self):
        every = max(2, int(B["ykj.every"]))
        return self.day_no % every == 1 and self.dark < 0.4

    def _ykj_near(self, p, s):
        return s and dist(s.x, s.y, p.x, p.y) <= B["ykj.reach"]

    def _ykj_fooled(self):
        if not isinstance(getattr(self, "ykj_fooled_ids", None), list):
            self.ykj_fooled_ids = []
        return self.ykj_fooled_ids

    def ykj_knows(self, p):
        return getattr(p, "ykj_fake", 0) > 0 or getattr(p, "ykj_known_day", None) == self.day_no

    def _ykj_knows_ssuk(self, p):
        return bool(p.inv.get("쑥")) or getattr(p, "ssuk_found", 0) > 0

    def _ykj_leave(self, s, exposed):
        fooled = [self.people.get(i) for i in self._ykj_fooled()]
        del self.structs[s.id]
        self.structs_changed = True
        if not exposed:
            for o in fooled:
                if o and o.alive and not getattr(o, "ill", "") and self.rng.random() < B["ykj.sick"]:
                    self.fall_ill(o, "배탈")
        for p in self.people.values():
            if p.active and not p.bot and dist(p.x, p.y, s.x, s.y) <= B["ykj.hear"]:
                p.out.append({"k": "info", "m": "둥… 둥… 약장수 북소리가 고갯길 너머로 멀어진다." if not exposed
                              else "약장수가 짐을 둘러메고 허겁지겁 줄행랑을 친다!"})

    def _step_yakjangsu(self, dt):
        acc = getattr(self, "_ykj_acc", 0.0) + dt
        if acc < 10.0:
            self._ykj_acc = acc
            return
        self._ykj_acc = 0.0
        s = self.ykj_here()
        if s and (s.inv.get("날") != self.day_no or self.dark >= 0.5):
            self._ykj_leave(s, False)
            return
        if s:   # 모인 주민이 하나씩 산다
            fooled = self._ykj_fooled()
            for o in self.people.values():
                if (o.bot and o.alive and o.active and o.id not in fooled and dist(o.x, o.y, s.x, s.y) <= B["ykj.crowd"]
                        and self.rng.random() < B["ykj.fool"]):
                    fooled.append(o.id)
                    for p in self.people.values():
                        if p.active and not p.bot and dist(p.x, p.y, s.x, s.y) <= B["ykj.crowd"]:
                            p.out.append({"k": "info", "m": f"{o.name}이(가) 조가비를 세어 만병통치약 한 병을 샀다. \"이거면 허리가 낫는대!\""})
            return
        if getattr(self, "_ykj_day", None) == self.day_no or not self.ykj_day():
            return
        if not any(q.active and not q.bot for q in self.people.values()):
            return
        homes = [h for h in self.structs.values() if struct_role(h.kind) == "shelter" and h.owner is not None
                 and (o := self.people.get(h.owner)) and o.alive and not o.bot]
        if not homes:
            return
        self._ykj_day = self.day_no
        h = max(homes, key=lambda h: (sum(1 for q in self.people.values() if q.active and dist(q.x, q.y, h.x, h.y) <= 40), h.id))
        for k in range(8):
            a = k * math.pi / 4 + 0.7
            x, y = h.x + math.cos(a) * 7.5, h.y + math.sin(a) * 7.5
            if self.cell(x, y) not in (WATER, CLIFF) and not in_wreck(x, y) and not any(dist(o.x, o.y, x, y) < 2.5 for o in self.structs.values()):
                break
        else:
            return
        s = self._new_struct(SELLER, x, y)
        s.inv["날"] = self.day_no
        self.ykj_fooled_ids = []
        self.structs_changed = True
        for p in self.people.values():
            if p.active and not p.bot and dist(p.x, p.y, s.x, s.y) <= B["ykj.hear"]:
                p.ykj_seen = getattr(p, "ykj_seen", 0) + 1
                p.say("둥둥둥! \"애들은 가라~ 한 병이면 고뿔·배탈·허리병이 싹! 만병통치약이오!\" 약장수가 판을 폈다. 정말일까?", "info")

    def _cmd_ykj_buy(self, p, msg):
        s = self.ykj_here()
        if not self._ykj_near(p, s):
            return p.say("약장수 곁에서 산다.") or True
        price = int(B["ykj.price"])
        if p.inv.get("조가비", 0) < price:
            return p.say(f"조가비가 {price}개 있어야 한다.") or True
        p.inv["조가비"] -= price
        if p.inv["조가비"] <= 0:
            del p.inv["조가비"]
        p.add(FAKE, 1)
        p.ykj_bought = getattr(p, "ykj_bought", 0) + 1
        p.say(f"조가비 {price}개를 주고 만병통치약 한 병을 샀다. 약장수가 \"복 받으실 거요!\" 하고 싱글벙글.", "info")
        return True

    def ykj_ate(self, p, item):
        """items._eat: 만병통치약을 먹으면 정체를 안다."""
        if item != FAKE or p.bot:
            return
        p.ykj_fake = getattr(p, "ykj_fake", 0) + 1
        p.say("…달짝지근한 물엿에 쓴 쑥물. 이게 만병통치약이라고? 속았다!", "warn")

    def _cmd_ykj_sniff(self, p, msg):
        s = self.ykj_here()
        if not self._ykj_near(p, s):
            return p.say("약장수 곁에서 냄새를 맡아 보자.") or True
        if self.ykj_knows(p):
            return p.say("물엿에 쑥물이다. 틀림없다.") or True
        if not self._ykj_knows_ssuk(p):
            return p.say("병마개를 슬쩍 열어 냄새를 맡았다. 달큰하고 씁쓸한데… 뭔지 모르겠다. (쑥을 알면 맡아 낼 텐데)") or True
        p.ykj_known_day = self.day_no
        p.say("병마개를 슬쩍 열어 냄새를 맡았다. 이 냄새… 들판의 쑥이다! 물엿에 쑥물 탄 것뿐이잖아.", "good")
        return True

    def _cmd_ykj_expose(self, p, msg):
        s = self.ykj_here()
        if not self._ykj_near(p, s):
            return p.say("약장수 곁에서 말하자.") or True
        if not self.ykj_knows(p):
            return p.say("가짜라는 걸 알아야 따지지. 냄새를 맡아 보거나 먹어 보자.") or True
        fooled = set(self._ykj_fooled())
        thanked = 0
        for o in self.people.values():
            if not o.bot or not o.alive or o.id not in p.known or dist(o.x, o.y, s.x, s.y) > B["ykj.crowd"]:
                continue
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + (2 if o.id in fooled else 1)
            thanked += 1
        p.ykj_exposed = getattr(p, "ykj_exposed", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["ykj.joy"])
        self._ykj_leave(s, True)
        p.say("\"여러분, 이건 물엿에 쑥물 탄 겁니다!\" 사람들이 웅성웅성. 속아 산 이들이 조가비를 돌려받았다."
              + (f" 이웃 {thanked}이(가) 고맙다며 어깨를 두드린다." if thanked else ""), "good")
        if hasattr(self, "chr_add"):
            self.chr_add(f"{p.name}이(가) 떠돌이 약장수의 가짜 만병통치약을 밝혀냈다.")
        return True

    def ykj_view(self, p):
        s = self.ykj_here()
        if not s or not p or p.bot or dist(s.x, s.y, p.x, p.y) > B["ykj.hear"]:
            return None
        k = self.ykj_knows(p)
        return {"id": s.id, "price": int(B["ykj.price"]), "knows": 1 if k else 0, "nose": 1 if self._ykj_knows_ssuk(p) else 0,
                "fooled": len(self._ykj_fooled())}
