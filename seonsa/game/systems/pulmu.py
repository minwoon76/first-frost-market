"""전기 풀무 (삼백쉰넷째 장 "전기 풀무").

- 발명(invent): 전기 풀무(구리 2 + 쇠 1 + 가죽 1 + 대나무 1, 돌도끼): 전동기에 대나무 날개를 달아 가죽 통 속으로 바람을 밀어 넣는 풀무.
  발로 밟지 않아도 쉬지 않고 바람을 불어 넣는다.
- 가마나 쇠부리 가마 곁에서 쓰면(use "전기 풀무") 그 가마 아궁이에 단다 (짐 inv "전기 풀무" = 1). 하나에 하나.
- 전기가 들면 굽는(녹이는) 동안 불이 B["bf.k"]배 빨리 달아오른다 (kiln._step_kiln, iron._step_iron → bf_k).
  쇠부리 가마에선 곁에서 밟는 풀무질(두 배)보다 세고, 지핀 사람이 자리를 비워도 된다.
  전기: 발전기·전기 든 전봇대 곁(grid_near)이면 그냥, 아니면 bf_on{id}로 전지를 이어 B["bf.charge"]초 (짐 inv "전기"). 녹이는 동안만 닳는다.
- 기록: bf_made, bf_fits, bf_ons, bf_secs(빨라져 아낀 초).
"""
from ..config import B
from ..terrain import dist

BELLOWS, CELL = "전기 풀무", "전지"
FITS = ("가마", "쇠부리 가마")


class PulmuSystem:
    COMMANDS = {"bf_on": ("_cmd_bf_on", True)}

    def bf_made(self, p, name):
        if name != BELLOWS:
            return
        p.bf_made = getattr(p, "bf_made", 0) + 1
        if p.bf_made <= 1 and not p.bot:
            p.say("전동기에 대나무 날개를 물리고 가죽 통을 씌웠다. 가마 곁에서 쓰면 아궁이에 달 수 있다.", "good")

    def bf_fit(self, p):
        """items._use "전기 풀무": 곁 가마에 단다"""
        s = min((s for s in self.structs.values() if s.kind in FITS and not s.inv.get(BELLOWS) and dist(s.x, s.y, p.x, p.y) <= 3.5),
                key=lambda s: dist(s.x, s.y, p.x, p.y), default=None)
        if not s:
            return p.say("전기 풀무는 가마나 쇠부리 가마 곁에서 단다 (풀무를 안 단 것).")
        p.take(BELLOWS)
        s.inv[BELLOWS] = 1
        self.structs_changed = True
        p.bf_fits = getattr(p, "bf_fits", 0) + 1
        live = self.grid_near(s.x, s.y)
        p.say(f"{s.kind} 아궁이에 전기 풀무를 물렸다." + (" 전봇대 전기가 들어 지피기만 하면 저절로 바람이 들어간다!" if live else " 전지를 이으면 녹이는 동안 저절로 바람을 불어 넣는다."), "good")
        return True

    def _cmd_bf_on(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind not in FITS or not s.inv.get(BELLOWS) or dist(s.x, s.y, p.x, p.y) > 3.5:
            return p.say("전기 풀무 단 가마 곁에서 전지를 잇는다.")
        if not p.has(CELL):
            return p.say("전지가 있어야 풀무가 돈다.")
        p.take(CELL)
        s.inv["전기"] = min(B["bf.charge"] * 2, s.inv.get("전기", 0) + B["bf.charge"])
        self.structs_changed = True
        p.bf_ons = getattr(p, "bf_ons", 0) + 1
        p.say(f"전지를 이었다. 가마를 지피면 휘이잉- 풀무가 돈다. 녹이는 동안 {round(s.inv['전기'] / 60)}분쯤 간다.", "good")
        return True

    def bf_powered(self, s):
        return bool(s.inv.get(BELLOWS)) and (s.inv.get("전기", 0) > 0 or self.grid_near(s.x, s.y))

    def bf_k(self, s, step):
        """kiln._step_kiln, iron._step_iron: 녹이는 동안 불을 빨리 달군다"""
        if not s.inv.get(BELLOWS):
            return 1.0
        if not self.grid_near(s.x, s.y):
            if s.inv.get("전기", 0) <= 0:
                return 1.0
            s.inv["전기"] = max(0.0, s.inv["전기"] - step)
            if s.inv["전기"] <= 0:
                s.inv.pop("전기", None)
            self.structs_changed = True
        k = B["bf.k"]
        o = self.people.get(getattr(s, "smelter", None) or s.owner)
        if o is not None:
            o.bf_secs = getattr(o, "bf_secs", 0.0) + step * (k - 1)
        if not s.inv.get("바람"):
            s.inv["바람"] = 1
            self.structs_changed = True
        return k

    def bf_rest(self, s):
        """다 녹으면 바람을 멈춘다 (그림)"""
        if s.inv.pop("바람", None):
            self.structs_changed = True
