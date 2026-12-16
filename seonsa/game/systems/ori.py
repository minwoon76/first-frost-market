"""논오리 (이백열넷째 장 "논오리").

- 봄·여름 강가 풀숲(yeon_bank 물가)을 베다 보면 B["duck.find"] 확률로 물오리 둥지의 **오리알**을 줍는다.
- 품은 알(레시피, 오리알 1 + 마른풀 1): 마른풀에 폭 싸 둔 알. 들고 타는 불 곁(B["duck.warm_r"]m)이나 지붕 밑에 있으면
  따뜻한 시간이 쌓여 B["duck.hatch"]초가 되면 톡 깨져 **새끼오리**가 나온다 (_step_ori).
- 오리 풀기(duck_set{id}): 물 댄 내 논(물 ≥ B["duck.wet"])에 새끼오리를 푼다 (논 inv "오리", 한 논에 B["duck.max"]마리).
  오리가 김을 쪼아 먹어 김이 오리 수만큼 B["duck.kim"]배씩 덜 돋고 (kimmae kim_roll), 거둬도 오리는 남는다 (_clear_field).
- 오리알 낳기: 겨울만 빼고 날마다 아침 오리 한 마리마다 B["duck.lay"] 확률로 논 inv "알" 하나 (논에 B["duck.eggs"]개까지).
  duck_egg{id}(주인)로 줍는다. 삶은 오리알(레시피, 오리알 2, 토기, 불).
- 기록: duck_found, duck_hatched, duck_set, duck_eggs, duck_warm.
"""
from ..config import B
from ..terrain import dist

EGG = "오리알"
BROOD = "품은 알"
DUCKLING = "새끼오리"
DUCK = "오리"


class OriSystem:
    COMMANDS = {
        "duck_set": ("_cmd_duck_set", True),
        "duck_egg": ("_cmd_duck_egg", True),
    }

    def duck_find(self, p, r):
        if p.bot or r.kind != "grass" or self.season not in ("봄", "여름") or not self.yeon_bank(r.x, r.y) \
                or self.rng.random() >= B["duck.find"]:
            return False
        if p.add(EGG, 1) <= 0:
            return False
        p.duck_found = getattr(p, "duck_found", 0) + 1
        p.out.append({"k": "got", "m": "+오리알", "item": EGG})
        if p.duck_found <= 2:
            p.say("물가 풀숲에 물오리 둥지가 있다. 푸르스름한 알 하나를 주웠다. 마른풀에 싸서 따뜻하게 품으면 새끼가 나올지도.", "good")
        return True

    def duck_kim(self, s):
        n = s.inv.get(DUCK, 0)
        return B["duck.kim"] ** n if n else 1.0

    def _duck_paddy(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != "논" or dist(p.x, p.y, s.x, s.y) > B["duck.reach"]:
            p.say("논 곁에 서야 한다.")
            return None
        if s.owner != p.id:
            p.say("남의 논이다.")
            return None
        return s

    def _cmd_duck_set(self, p, msg):
        s = self._duck_paddy(p, msg)
        if not s:
            return
        if not p.has(DUCKLING):
            return p.say("풀어 줄 새끼오리가 없다. 오리알을 품어 깨우자.")
        if s.inv.get("물", 0) < B["duck.wet"]:
            return p.say("논에 물이 없다. 물을 대야 오리가 헤엄친다.")
        if s.inv.get(DUCK, 0) >= B["duck.max"]:
            return p.say("이 논엔 오리가 넉넉하다.")
        p.take(DUCKLING, 1)
        s.inv[DUCK] = s.inv.get(DUCK, 0) + 1
        self.structs_changed = True
        p.duck_set = getattr(p, "duck_set", 0) + 1
        p.say("새끼오리를 논물에 살며시 놓았다. 꽥꽥 헤엄치며 벼 포기 사이 김과 벌레를 쪼아 먹는다.", "good")

    def _cmd_duck_egg(self, p, msg):
        s = self._duck_paddy(p, msg)
        if not s:
            return
        n = s.inv.get("알", 0)
        if n <= 0:
            return p.say("오늘은 오리알이 없다. 아침에 다시 와 보자.")
        got = p.add(EGG, n)
        if got <= 0:
            return p.say("가방이 꽉 찼다.")
        s.inv["알"] = n - got
        if not s.inv["알"]:
            del s.inv["알"]
        self.structs_changed = True
        p.duck_eggs = getattr(p, "duck_eggs", 0) + got
        p.out.append({"k": "got", "m": f"+오리알 {got}", "item": EGG})
        p.say(f"논둑 풀숲에서 오리알 {got}개를 주웠다. 삶아 먹거나 다시 품어 오리를 늘리자.", "good")

    def _duck_warm_here(self, p):
        if self.fire_at(p.x, p.y, B["duck.warm_r"]):
            return True
        return self.is_safe(p) in ("shelter", "fire")

    def _step_ori(self, dt):
        self._ori_acc = getattr(self, "_ori_acc", 0.0) + dt
        if self._ori_acc < 2.0:
            return
        step, self._ori_acc = self._ori_acc, 0.0
        for p in self.people.values():
            if not p.alive or not p.present or p.bot or not p.has(BROOD):
                continue
            if not self._duck_warm_here(p):
                continue
            p.duck_warm = getattr(p, "duck_warm", 0.0) + step
            if p.duck_warm < B["duck.hatch"]:
                continue
            p.duck_warm = 0.0
            p.take(BROOD, 1)
            p.add(DUCKLING, 1)
            p.duck_hatched = getattr(p, "duck_hatched", 0) + 1
            p.out.append({"k": "got", "m": "+새끼오리", "item": DUCKLING})
            p.say("품에서 톡, 톡 소리가 나더니 알이 깨졌다! 노란 새끼오리가 삐약거리며 고개를 내민다. 물 댄 논에 풀어 주자.", "good")
        day = self.day_no
        if getattr(self, "_ori_day", None) == day:
            return
        self._ori_day = day
        if self.season == "겨울":
            return
        for s in self.structs.values():
            n = s.inv.get(DUCK, 0) if s.kind == "논" else 0
            if not n:
                continue
            lay = sum(1 for _ in range(n) if self.rng.random() < B["duck.lay"])
            if lay:
                s.inv["알"] = min(int(B["duck.eggs"]), s.inv.get("알", 0) + lay)
                self.structs_changed = True
