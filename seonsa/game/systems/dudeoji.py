"""두더지 (백예순두째 장 "두더지").

- 봄·여름·가을, 싹이 난 밭(밭만, 논은 물이 차 안 온다)엔 두더지가 땅속으로 들어온다 (5초마다
  B["mole.chance"] × 분 확률, 바람개비 꽂힌 밭은 B["mole.pinwheel"]배). 밭 Struct inv "두더지" = 1.
- 두더지가 든 밭은 뿌리가 들떠 B["mole.grow"]배로 더디 자라고, 분마다 B["mole.bite"] 확률로 포기 하나가 쓰러진다.
- 두더지 잡기(mole_catch{id}): 밭 곁(B["mole.reach"]m)에서 두둑을 밟아 굴을 찾고 막대로 판다 (B["mole.time"]초).
  돌괭이가 있으면 B["mole.hoe"], 맨손·작대기는 B["mole.hand"] 확률로 잡는다. 놓치면 두더지는 그대로 남는다.
  잡으면 굴 흙이 부슬부슬해 땅심 +B["mole.soil"].
- 바람개비(한지 1 + 나뭇가지 1): 밭 곁에서 꽂으면(pinwheel_set{id}) 바람에 돌며 땅을 울려 두더지가 덜 온다. 밭을 거둬도 남는다.
- 기록: mole_catches, mole_miss, mole_lost(쓰러진 포기), mole_pinwheels.
"""
from ..config import B
from ..terrain import dist

MOLE = "두더지"
WHEEL = "바람개비"


def _planted(s):
    from .farming import planted
    return planted(s)


class DudeojiSystem:
    COMMANDS = {
        "mole_catch": ("_cmd_mole_catch", True),
        "pinwheel_set": ("_cmd_pinwheel_set", True),
    }

    def mole_grow(self, s):
        return B["mole.grow"] if s.inv.get(MOLE) else 1.0

    def mole_roll(self, s, step):
        """_step_farming 에서 자라는 밭마다 부른다."""
        if s.kind != "밭" or self.season == "겨울" or s.inv.get("온실"):
            return
        crop, n = _planted(s)
        if not crop or n <= 0:
            return
        mins = step / 60.0
        o = self.people.get(s.owner)
        if o and not o.bot and (not o.active or (o.action or {}).get("kind") == "sleep"):
            return   # 재미 시험 24: 자는 사이·자리 비운 사이엔 두더지가 들지도 갉지도 않는다 (깨어 보니 63% 자란 밭이 통째로 쓰러져 있었다)
        if not s.inv.get(MOLE):
            k = (B["mole.pinwheel"] if s.inv.get(WHEEL) else 1.0) * self.owl_mole(s) * self.tgj_mole(s)
            if self.rng.random() < B["mole.chance"] * mins * k:
                s.inv[MOLE] = 1
                self.structs_changed = True
                if o and o.active and not o.bot:
                    o.out.append({"k": "warn", "m": "밭 두둑에 흙더미가 봉긋봉긋 솟았다. 두더지가 땅속을 헤집는다! 돌괭이로 굴을 파 잡자."})
            return
        if self.rng.random() < B["mole.bite"] * mins:
            s.inv[crop] = n - 1
            self.structs_changed = True
            if o:
                o.mole_lost = getattr(o, "mole_lost", 0) + 1
            if n - 1 <= 0:
                self._clear_field(s)
                if o and o.active:
                    o.out.append({"k": "warn", "m": "두더지가 뿌리 밑을 다 헤집어 밭의 포기가 모두 쓰러졌다..."})
            elif o and o.active:
                o.out.append({"k": "warn", "m": f"두더지 굴 위의 포기 하나가 뿌리째 들떠 쓰러졌다 (남은 포기 {n - 1})."})

    def _mole_field(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != "밭" or dist(p.x, p.y, s.x, s.y) > B["mole.reach"]:
            return None
        return s

    def _cmd_mole_catch(self, p, msg):
        s = self._mole_field(p, msg)
        if not s:
            return p.say("두더지가 든 밭 곁에 서야 한다.")
        if not s.inv.get(MOLE):
            return p.say("이 밭엔 두더지 굴이 없다.")
        self._set_action(p, "mole", B["mole.time"], {"sid": s.id})

    def _finish_mole(self, p, a):
        s = self.structs.get(a.get("sid"))
        if not s or not s.inv.get(MOLE):
            return p.say("두더지는 벌써 어디론가 갔다.")
        hoe = p.has("돌괭이")
        if self.rng.random() >= (B["mole.hoe"] if hoe else B["mole.hand"]):
            p.mole_miss = getattr(p, "mole_miss", 0) + 1
            return p.say("굴을 파 들어가자 두더지가 쏙 더 깊이 숨었다. 놓쳤다! 다시 파 보자." + ("" if hoe else " 돌괭이가 있으면 깊이 팔 수 있다."), "warn")
        s.inv.pop(MOLE, None)
        s.inv["땅심"] = round(min(100.0, s.inv.get("땅심", 0) + B["mole.soil"]), 1)
        self.structs_changed = True
        p.mole_catches = getattr(p, "mole_catches", 0) + 1
        msg = "흙을 뒤집자 앞발 넓적한 두더지가 버둥거린다. 잡아서 먼 숲에 놓아 주었다. 헤집힌 흙은 부슬부슬해 땅심이 조금 올랐다."
        o = self.people.get(s.owner)
        if o and o is not p and o.active:
            o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 우리 밭 두더지를 잡아 줬다."})
            msg += " 이웃 밭을 지켜 주었다."
        p.say(msg, "good")

    def _cmd_pinwheel_set(self, p, msg):
        s = self._mole_field(p, msg)
        if not s:
            return p.say("밭 곁에 서야 한다.")
        if s.inv.get(WHEEL):
            return p.say("이 밭엔 벌써 바람개비가 돈다.")
        if not p.has(WHEEL):
            return p.say("바람개비가 없다. 한지와 나뭇가지로 만들자.")
        p.take(WHEEL, 1)
        s.inv[WHEEL] = 1
        self.structs_changed = True
        p.mole_pinwheels = getattr(p, "mole_pinwheels", 0) + 1
        p.say("밭 두둑에 바람개비를 꽂았다. 바람에 팔랑팔랑 돌며 땅을 울린다. 두더지가 싫어한다.", "good")
