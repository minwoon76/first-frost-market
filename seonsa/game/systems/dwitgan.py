"""뒷간 (삼백아흔일곱째 장 "뒷간").

- 발명(invent): 뒷간(장작 3 + 돌 4 + 마른풀 3, 돌도끼; Struct "뒷간", place "outhouse"):
  집에서 조금 떨어진 곳에 구덩이를 파고 돌을 두른 뒤 널빤지 두 장을 걸치고 이엉 지붕을 얹었다.
  회사 화장실 칸이 이렇게 그리울 줄이야.
- 뒷간 둘레 B["dg.r"]m 안에 사는 사람은 덜 앓는다:
  돌림병이 옮을 확률(plague) × B["dg.plague"], 주민이 저절로 배탈·고뿔 나는 확률(sickness) × B["dg.belly"].
- 날마다 첫 새벽에 뒷간에 똥이 찬다 (짐 inv "똥" += 둘레 B["dg.r"]m 안에 있는 사람 수, 최대 B["dg.max"]).
  퍼내기(dg_scoop{id}): 곁(3.5m)에서 똥 B["dg.per"]마다 거름 하나 (밭에 뿌리면 땅심이 오른다, compost.py 거름).
- 기록: dg_built, dg_scoops, dg_manure, dg_spared(뒷간 덕에 비껴간 병).
"""
from ..config import B
from ..terrain import dist

DG = "뒷간"


class DwitganSystem:
    COMMANDS = {"dg_scoop": ("_cmd_dg_scoop", True)}

    def dg_built(self, p, name):
        if name != DG:
            return
        p.dg_built = getattr(p, "dg_built", 0) + 1
        if p.dg_built <= 1 and not p.bot:
            p.say("구덩이에 돌을 두르고 널빤지 두 장을 걸쳐 이엉을 얹었다. 이제 아무 풀숲에나 볼일 안 봐도 된다. 회사 화장실 칸이 이렇게 그리울 줄이야.", "good")

    def dg_near(self, x, y):
        r = B["dg.r"]
        return any(s.kind == DG and dist(s.x, s.y, x, y) <= r for s in self.structs.values())

    def dg_guard(self, p):
        """plague 옮을 확률 배율"""
        return B["dg.plague"] if self.dg_near(p.x, p.y) else 1.0

    def dg_belly(self, p):
        """sickness: 주민이 저절로 앓는 확률 배율"""
        return B["dg.belly"] if self.dg_near(p.x, p.y) else 1.0

    def _step_dwitgan(self, dt):
        if getattr(self, "_dg_day", None) == self.day_no:
            return
        self._dg_day = self.day_no
        r, cap = B["dg.r"], int(B["dg.max"])
        for s in self.structs.values():
            if s.kind != DG:
                continue
            n = sum(1 for q in self.people.values() if q.alive and q.present and dist(q.x, q.y, s.x, s.y) <= r)
            if n <= 0:
                continue
            s.inv["똥"] = min(cap, int(s.inv.get("똥", 0)) + n)
            self.structs_changed = True

    def _cmd_dg_scoop(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != DG or dist(s.x, s.y, p.x, p.y) > 3.5:
            return p.say("뒷간 곁에서 퍼낸다.")
        per = max(1, int(B["dg.per"]))
        have = int(s.inv.get("똥", 0))
        n = have // per
        if n <= 0:
            return p.say(f"아직 덜 찼다. 똥 {per}통마다 거름 하나.")
        n = p.add("거름", n)
        if n <= 0:
            return p.say("가방이 꽉 찼다.")
        s.inv["똥"] = have - n * per
        if s.inv["똥"] <= 0:
            s.inv.pop("똥", None)
        self.structs_changed = True
        p.dg_scoops = getattr(p, "dg_scoops", 0) + 1
        p.dg_manure = getattr(p, "dg_manure", 0) + n
        p.stamina = max(0.0, p.stamina - 4.0)
        if p.dg_scoops == 1 and not p.bot:
            p.say(f"코를 막고 똥장군으로 퍼냈다. 거름 {n}. 밭에 뿌리면 땅심이 오른다. 옛사람 말이 맞다, 똥이 곧 밥이다.", "good")
        else:
            p.say(f"뒷간을 퍼냈다. 거름 {n}.", "good")
        return True
