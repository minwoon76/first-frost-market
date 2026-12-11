"""전기 건조기 (삼백쉰여섯째 장 "건조기").

- 발명(invent): 건조기(구리 2 + 쇠 1 + 대나무 2 + 진흙 1, 돌도끼): 진흙 판에 구리 줄을 감아 데우고, 대나무 날개가 더운 바람을 분다.
  난로와 선풍기를 하나로 합친 셈.
- 덕장 곁에서 쓰면(use "건조기") 그 덕장에 단다 (짐 inv "건조기" = 1). 하나에 하나.
- 전기가 들면 덕장에 건 것이 B["dry.k"]배 빨리 마르고, 비가 와도, 겨울이어도 마른다 (rack._step_rack → dry_k).
  전기: 발전기·전기 든 전봇대 곁(grid_near)이면 그냥, 아니면 dry_on{id}로 전지를 이어 B["dry.charge"]초 (짐 inv "전기"). 말리는 동안만 닳는다.
- 기록: dry_made, dry_fits, dry_ons, dry_secs(빨라져 아낀 초), dry_rain(비 오는 날 말린 초).
"""
from ..config import B
from ..terrain import dist

DRYER, CELL, RACK = "건조기", "전지", "덕장"


class GeonjoSystem:
    COMMANDS = {"dry_on": ("_cmd_dry_on", True)}

    def dry_made(self, p, name):
        if name != DRYER:
            return
        p.dry_made = getattr(p, "dry_made", 0) + 1
        if p.dry_made <= 1 and not p.bot:
            p.say("구리 줄 감은 진흙 판 뒤에 대나무 날개를 달았다. 덕장 곁에서 쓰면 더운 바람으로 비 오는 날에도 말린다.", "good")

    def dry_fit(self, p):
        """items._use "건조기": 곁 덕장에 단다"""
        s = min((s for s in self.structs.values() if s.kind == RACK and not s.inv.get(DRYER) and dist(s.x, s.y, p.x, p.y) <= 3.5),
                key=lambda s: dist(s.x, s.y, p.x, p.y), default=None)
        if not s:
            return p.say("건조기는 덕장 곁에서 단다 (건조기를 안 단 덕장).")
        p.take(DRYER)
        s.inv[DRYER] = 1
        self.structs_changed = True
        p.dry_fits = getattr(p, "dry_fits", 0) + 1
        live = self.grid_near(s.x, s.y)
        p.say("덕장 아래에 건조기를 놓았다." + (" 전봇대 전기가 들어 더운 바람이 솔솔 올라간다!" if live else " 전지를 이으면 비가 와도 더운 바람으로 말린다."), "good")
        return True

    def _cmd_dry_on(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != RACK or not s.inv.get(DRYER) or dist(s.x, s.y, p.x, p.y) > 3.5:
            return p.say("건조기 단 덕장 곁에서 전지를 잇는다.")
        if not p.has(CELL):
            return p.say("전지가 있어야 건조기가 돈다.")
        p.take(CELL)
        s.inv["전기"] = min(B["dry.charge"] * 2, s.inv.get("전기", 0) + B["dry.charge"])
        self.structs_changed = True
        p.dry_ons = getattr(p, "dry_ons", 0) + 1
        p.say(f"전지를 이었다. 우웅- 더운 바람이 덕장을 훑는다. 말리는 동안 {round(s.inv['전기'] / 60)}분쯤 간다.", "good")
        return True

    def dry_k(self, s, step, rain=False):
        """rack._step_rack: 건조기가 돌면 빨리, 비 와도 마른다. 돌지 않으면 0 (그대로 둔다)"""
        if not s.inv.get(DRYER):
            return 0.0
        if not self.grid_near(s.x, s.y):
            if s.inv.get("전기", 0) <= 0:
                s.inv.pop("바람", None)
                return 0.0
            s.inv["전기"] = max(0.0, s.inv["전기"] - step)
            if s.inv["전기"] <= 0:
                s.inv.pop("전기", None)
        k = B["dry.k"]
        o = self.people.get(s.owner)
        if o is not None:
            o.dry_secs = getattr(o, "dry_secs", 0.0) + step * (k - 1)
            if rain:
                o.dry_rain = getattr(o, "dry_rain", 0.0) + step
        s.inv["바람"] = 1
        self.structs_changed = True
        return k
