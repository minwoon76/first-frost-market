"""쥐와 빗살무늬 곡식 독 (마흔둘째 장 "빗살무늬 독").

- **쥐**: B["mice.from_day"] 날부터, 창고에 곡식(MICE_FOOD)이 B["mice.min"] 넘게 쌓이면 쥐가 꼬인다. B["mice.every"] 초마다 B["mice.chance"] 로
  가장 많은 곡식 하나를 갉아 먹는다 (주인 mice_losses, 알림은 가끔). 적게 쌓아 두면 쥐가 덜 꾄다.
- **뼈빗**(뼈 1, 돌날)으로 젖은 흙에 빗금 무늬를 그어 구운 **빗살무늬 토기**(진흙 4, 불): 단단하고 아가리가 좁다.
- 빗살무늬 토기 2와 진흙 2로 **곡식 독**(Struct "곡식 독", place "grainjar")을 묻는다. 쥐가 못 들어간다.
  grainjar_put: 가방의 곡식을 모두 넣는다 (B["grainjar.cap"] 까지). grainjar_take: 한 가지를 몇 개 꺼낸다.
- 기록: mice_losses, jar_grain_puts.
"""
from ..config import B

JAR = "곡식 독"
GRAINS = ("조", "콩", "쌀", "도토리", "도토리 가루", "가루", "볍씨", "씨앗")
MICE_FOOD = ("조", "콩", "쌀", "도토리", "도토리 가루", "가루")   # 씨앗·볍씨는 쥐가 덜 탐낸다 (농사가 막히지 않게)


class GrainJarSystem:
    COMMANDS = {
        "grainjar_put": ("_cmd_grainjar_put", True),
        "grainjar_take": ("_cmd_grainjar_take", True),
    }

    def init_grainjar(self):
        self._mice_acc = 0.0

    def _grainjar(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        return s if s and s.kind == JAR else None

    @staticmethod
    def grain_in(inv):
        return sum(inv.get(k, 0) for k in GRAINS)

    def _cmd_grainjar_put(self, p, msg):
        s = self._grainjar(p, msg)
        if not s:
            return p.say("곡식 독 곁에서 넣을 수 있다.")
        room = int(B["grainjar.cap"]) - self.grain_in(s.inv)
        if room <= 0:
            return p.say("독이 꽉 찼다.")
        put = 0
        for k in GRAINS:
            n = min(p.inv.get(k, 0), room - put)
            if n > 0:
                p.take(k, n)
                s.inv[k] = s.inv.get(k, 0) + n
                put += n
        if not put:
            return p.say("넣을 곡식이 없다.")
        self.structs_changed = True
        p.jar_grain_puts = getattr(p, "jar_grain_puts", 0) + put
        p.say(f"곡식 {put}줌을 독에 붓고 뚜껑돌을 덮었다. 이제 쥐가 못 들어온다.", "good")
        return True

    def _cmd_grainjar_take(self, p, msg):
        s = self._grainjar(p, msg)
        item = msg.get("item")
        if not s or item not in GRAINS or not s.inv.get(item):
            return p.say("꺼낼 곡식이 없다.")
        want = max(1, min(int(msg.get("n") or 1), s.inv[item]))
        k = 0
        while k < want and p.add(item):
            k += 1
        s.inv[item] -= k
        if s.inv[item] <= 0:
            del s.inv[item]
        self.structs_changed = True
        return p.say(f"독에서 {item} {k}개를 꺼냈다." if k else "가방이 꽉 찼다.")

    def _step_grainjar(self, dt):
        self._mice_acc += dt
        if self._mice_acc < B["mice.every"]:
            return
        self._mice_acc = 0.0
        if self.day_no < B["mice.from_day"]:   # 쥐는 마을이 자리 잡은 뒤에 꼬인다
            return
        for s in list(self.structs.values()):
            if s.kind != "창고" or sum(s.inv.get(k, 0) for k in MICE_FOOD) < B["mice.min"] or self.rng.random() >= B["mice.chance"] * self.jwibul_mice(self.people.get(s.owner)) * self.cat_mice(s) * self.gamani_mice(s) * self.owl_mice(s) * self.gosa_mice(s) * self.gry_mice(s):
                continue
            if self.jt_catch(s):   # 쥐덫 (jwideot.py)
                continue
            k = max((g for g in MICE_FOOD if s.inv.get(g)), key=lambda g: s.inv[g])
            s.inv[k] -= 1
            if s.inv[k] <= 0:
                del s.inv[k]
            self.structs_changed = True
            self.cat_mice_lost(s)   # 쥐 냄새에 들고양이가 온다 (cat.py)
            o = self.people.get(s.owner)
            if o:
                o.mice_losses = getattr(o, "mice_losses", 0) + 1
                if o.active and self.t - getattr(o, "mice_told", -1e9) > 600:
                    o.mice_told = self.t
                    o.out.append({"k": "warn", "m": f"창고에서 바스락 소리... 쥐가 {k}을(를) 갉아 먹었다! 곡식은 쥐가 못 드는 독에 두자."})
