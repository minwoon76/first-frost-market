"""낙엽 더미 (팔백열셋째 장 "낙엽").

- 가을, 활엽수(소나무 빼고)가 B["nky.trees"]그루 넘게 선 곳(B["nky.r"]m)에서 낙엽 그러모으기(nky_rake, B["nky.gap"]초에 한 번):
  곁(B["nky.reach"]m)에 낙엽 더미가 있으면 B["nky.add"]만큼 더 쌓고, 없으면 새 **낙엽 더미**(Struct, inv "낙엽")를 만든다.
  더미는 많아야 B["nky.max"].
- 낙엽 더미가 B["nky.full"] 넘게 쌓이면 풍덩 뛰어들기(nky_jump{id}): 바스락! 하루 한 번 크게 기쁘고(B["nky.joy"]),
  고단함이 B["nky.rest"] 풀리고, 외로움이 B["nky.lonely"] 가신다 (oeroum.lonely_ease). 더미는 B["nky.scatter"]만큼 흩어진다.
  곁(B["nky.with"]m)에 사람이 있으면 함께 깔깔: 그 사람도 기쁘다 (nky_with).
- 낙엽 태우기(nky_burn{id}, 비 오면 안 됨, 더미 B["nky.burn"] 넘게): 더미가 타 없어진다. 가방의 고구마(많아야 B["nky.potato"]개)가
  군고구마가 되고, 매캐하고 구수한 가을 냄새에 고향 생각이 B["nky.hyang"] 가신다 (gohyang._hyang_cure).
  곁(B["nky.smell"]m) 사람들도 냄새를 맡는다.
- 겨울이 오면(가을이 아니면) 더미는 아침에 삭아 없어진다 (_step_nakyeop).
- 기록: nky_rakes, nky_jumps, nky_day, nky_with, nky_burns, nky_roast.
"""
from ..config import B
from ..terrain import dist
from .solbang import is_pine

PILE = "낙엽 더미"
LEAF = "낙엽"


class NakyeopSystem:
    COMMANDS = {"nky_rake": ("_cmd_nky_rake", True), "nky_jump": ("_cmd_nky_jump", True), "nky_burn": ("_cmd_nky_burn", True)}

    def _nky_pile(self, p, sid=None):
        if sid is not None:
            s = self.structs.get(sid)
            return s if s and s.kind == PILE and dist(s.x, s.y, p.x, p.y) <= B["nky.reach"] else None
        return min((s for s in self.structs.values() if s.kind == PILE and dist(s.x, s.y, p.x, p.y) <= B["nky.reach"]),
                   key=lambda s: dist(s.x, s.y, p.x, p.y), default=None)

    def nky_can_rake(self, p):
        if self.season != "가을":
            return False
        n = sum(1 for _, r in self.res_near(p.x, p.y, B["nky.r"], "tree") if not is_pine(r))
        return n >= int(B["nky.trees"])

    def _cmd_nky_rake(self, p, msg):
        if self.season != "가을":
            return p.say("낙엽은 가을에 수북이 진다.") or True
        if self.t - getattr(p, "nky_rake_t", -1e9) < B["nky.gap"]:
            return True
        if not self.nky_can_rake(p):
            return p.say("곁에 잎 지는 나무가 적다. 활엽수 숲으로 가서 긁어모으자.") or True
        p.nky_rake_t = self.t
        p.nky_rakes = getattr(p, "nky_rakes", 0) + 1
        s = self._nky_pile(p)
        if s is None:
            import math
            fa = getattr(p, "facing", 0.0) or 0.0
            px, py = p.x + math.cos(fa) * 1.6, p.y + math.sin(fa) * 1.6   # 발 앞에 쌓는다 (발밑이면 사람에 가려 안 보인다)
            if any(dist(o.x, o.y, px, py) < 2.5 for o in self.structs.values()):
                return p.say("여긴 다른 것이 있어 낙엽을 쌓을 자리가 없다.") or True
            from ..entities import Struct
            s = Struct(self.nid(), PILE, round(px, 1), round(py, 1), p.id)
            s.inv = {LEAF: 0}
            self.structs[s.id] = s
        s.inv[LEAF] = min(int(B["nky.max"]), int(s.inv.get(LEAF, 0)) + int(B["nky.add"]))
        self.structs_changed = True
        n = s.inv[LEAF]
        if n >= int(B["nky.full"]):
            p.say(f"낙엽을 그러모아 수북이 쌓았다 ({n}). 바스락바스락… 뛰어들고 싶다!", "good")
        else:
            p.say(f"울긋불긋 낙엽을 그러모았다 ({n}/{int(B['nky.full'])}).", "info")
        return True

    def _cmd_nky_jump(self, p, msg):
        s = self._nky_pile(p, msg.get("id"))
        if not s:
            return p.say("낙엽 더미 곁에서 뛰어들 수 있다.") or True
        if s.inv.get(LEAF, 0) < B["nky.full"]:
            return p.say("더미가 아직 낮다. 뛰어들면 엉덩방아만 찧는다. 낙엽을 더 그러모으자.") or True
        s.inv[LEAF] = max(0, int(s.inv[LEAF]) - int(B["nky.scatter"]))
        self.structs_changed = True
        p.nky_jumps = getattr(p, "nky_jumps", 0) + 1
        first = getattr(p, "nky_day", None) != self.day_no
        p.nky_day = self.day_no
        if first:
            p.joy = max(getattr(p, "joy", 0.0), B["nky.joy"])
            self._mom_set(p, self.fatigue_of(p) - B["nky.rest"])   # 몸살 (gwaro.py)
            self.lonely_ease(p, B["nky.lonely"])   # 외로움 (oeroum.py)
        friends = [o for o in self.people.values() if o is not p and o.alive and not o.waiting_train and dist(o.x, o.y, s.x, s.y) < B["nky.with"]]
        for o in friends:
            o.joy = max(getattr(o, "joy", 0.0), B["nky.joy"] * 0.6)
            if o.active and not o.bot:
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 낙엽 더미에 풍덩! 낙엽이 머리에 잔뜩 붙었다. 깔깔 웃음이 터진다."})
        if friends:
            p.nky_with = getattr(p, "nky_with", 0) + 1
        p.say("풍덩! 바스락바스락— 낙엽 더미에 몸을 던졌다. 하늘에서 울긋불긋 잎이 쏟아진다." + (" 곁의 이웃도 깔깔 웃는다." if friends else ""), "good")
        return True

    def _cmd_nky_burn(self, p, msg):
        s = self._nky_pile(p, msg.get("id"))
        if not s:
            return p.say("낙엽 더미 곁에서 태울 수 있다.") or True
        if self.weather in ("rain", "storm"):
            return p.say("비에 젖은 낙엽은 연기만 나고 안 탄다.") or True
        if s.inv.get(LEAF, 0) < B["nky.burn"]:
            return p.say("태우기엔 낙엽이 적다. 더 그러모으자.") or True
        del self.structs[s.id]
        self.structs_changed = True
        p.nky_burns = getattr(p, "nky_burns", 0) + 1
        roast = 0
        for _ in range(int(B["nky.potato"])):
            if not p.take("고구마", 1):
                break
            p.add("군고구마", 1)
            roast += 1
        p.nky_roast = getattr(p, "nky_roast", 0) + roast
        if getattr(p, "hyang", 0.0) > 0:
            self._hyang_cure(p, B["nky.hyang"])   # 고향 생각 (gohyang.py)
        for o in self.people.values():
            if o is not p and o.alive and o.active and not o.bot and dist(o.x, o.y, s.x, s.y) < B["nky.smell"]:
                o.out.append({"k": "info", "m": "어디선가 낙엽 타는 냄새가 매캐하고 구수하게 풍긴다. 가을이구나."})
        if roast:
            p.say(f"낙엽 더미에 불을 붙이고 고구마 {roast}개를 묻었다. 매캐하고 구수한 냄새… 재를 헤치니 군고구마가 노릇노릇!", "good")
        else:
            p.say("낙엽 더미에 불을 붙였다. 매캐하고 구수한 냄새가 퍼진다. 어릴 적 운동장에서 낙엽 태우던 냄새다. 고구마가 있었으면 좋았을걸.", "good")
        return True

    def _step_nakyeop(self, dt):
        if getattr(self, "_nky_day", None) == self.day_no:
            return
        self._nky_day = self.day_no
        if self.season == "가을":
            return
        gone = [k for k, s in self.structs.items() if s.kind == PILE]
        for k in gone:
            del self.structs[k]
        if gone:
            self.structs_changed = True

    def nky_view(self, p):
        return [1 if self.nky_can_rake(p) else 0, 1 if getattr(p, "nky_day", None) == self.day_no else 0,
                getattr(p, "nky_jumps", 0), getattr(p, "nky_burns", 0), getattr(p, "nky_rakes", 0)]
