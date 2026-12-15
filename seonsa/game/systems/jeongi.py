"""전기 울타리 (삼백스물일곱째 장 "전기 울타리").

- 발명(invent): 전기 울타리(쇠 2 + 구리 1 + 장작 4 + 끈 1, 돌도끼; Struct "전기 울타리", place "efence"):
  말뚝을 박고 쇠줄을 두 겹 늘인 뒤 구리 줄로 전지에 잇는다. 시골 밭가의 멧돼지 막이 전깃줄.
- 잇기(ef_on{id}): 전지 하나를 이으면 B["ef.charge"]초 동안 줄에 전기가 흐른다 (짐 inv "전기" = 남은 초, 많아야 두 배).
- 전기가 흐르는 울타리 B["ef.range"]m 안 밭은
  - 토끼가 줄에 코를 대면 파직! 놀라 달아난다 (farming._field_pests → ef_guard).
  - 밤에 내려온 고라니도 파직! 달아난다 (gorani → ef_guard).
  지킨 일은 주인 ef_zaps에 센다. 비가 오면 줄이 젖어 전기가 B["ef.rain"]배 빨리 샌다.
- 기록: ef_built, ef_ons, ef_zaps.
"""
from ..config import B
from ..terrain import dist

FENCE, CELL = "전기 울타리", "전지"


class JeongiSystem:
    COMMANDS = {"ef_on": ("_cmd_ef_on", True)}

    def ef_built(self, p, name):
        if name != FENCE:
            return
        p.ef_built = getattr(p, "ef_built", 0) + 1
        if p.ef_built <= 1 and not p.bot:
            p.say("말뚝마다 쇠줄을 두 겹 늘였다. 전지를 이으면 줄에 전기가 흐른다. 시골 할머니 밭가에도 이런 줄이 있었지.", "good")

    def _cmd_ef_on(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != FENCE or dist(s.x, s.y, p.x, p.y) > 3.5:
            return p.say("전기 울타리 곁에서 전지를 잇는다.")
        if not p.has(CELL):
            return p.say("전지가 있어야 줄에 전기가 흐른다.")
        p.take(CELL)
        was = s.inv.get("전기", 0)
        s.inv["전기"] = min(B["ef.charge"] * 2, was + B["ef.charge"])
        self.structs_changed = True
        p.ef_ons = getattr(p, "ef_ons", 0) + 1
        hrs = round(s.inv["전기"] / 60)
        if was > 0:
            p.say(f"전지를 하나 더 이었다. {hrs}분은 더 버티겠다.", "good")
        else:
            p.say(f"구리 줄을 잇자 쇠줄이 지잉- 운다. 풀잎을 대 보니 찌릿! 이제 짐승이 밭에 못 든다. {hrs}분쯤 간다.", "good")
        return True

    def ef_live(self, s):
        return s.kind == FENCE and s.inv.get("전기", 0) > 0

    def ef_guard(self, field, beast):
        """밭 곁에 전기가 흐르는 울타리가 있으면 짐승을 쫓고 참. beast: "토끼"/"고라니"."""
        for s in self.structs.values():
            if not self.ef_live(s) or dist(s.x, s.y, field.x, field.y) > B["ef.range"]:
                continue
            s.inv["찌릿"] = s.inv.get("찌릿", 0) + 1
            self.structs_changed = True
            o = self.people.get(field.owner)
            if o:
                o.ef_zaps = getattr(o, "ef_zaps", 0) + 1
            for p in self.people.values():
                if p.active and not p.bot and dist(p.x, p.y, s.x, s.y) <= B["gor.hear"]:
                    p.out.append({"k": "sound", "m": f"파직-! 밭가 쇠줄에서 불꽃이 튄다. {beast}이(가) 화들짝 놀라 달아난다.", "snd": "zap", "x": s.x, "y": s.y})
            return True
        return False

    def _step_jeongi(self, dt):
        self._ef_acc = getattr(self, "_ef_acc", 0.0) + dt
        if self._ef_acc < 1.0:
            return
        step, self._ef_acc = self._ef_acc, 0.0
        wet = B["ef.rain"] if getattr(self, "weather", None) in ("rain", "storm") else 1.0
        for s in self.structs.values():
            if not self.ef_live(s):
                continue
            s.inv["전기"] = max(0.0, s.inv["전기"] - step * wet)
            if s.inv["전기"] <= 0:
                s.inv.pop("전기", None)
                self.structs_changed = True
                o = self.people.get(s.owner)
                if o and o.active and not o.bot and dist(o.x, o.y, s.x, s.y) < 60:
                    o.out.append({"k": "", "m": "울타리 쇠줄의 지잉- 소리가 멎었다. 전지가 다 됐다.", "x": s.x, "y": s.y})
