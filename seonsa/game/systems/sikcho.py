"""식초 (칠백예순아홉째 장 "식초").

- 초 앉히기 (cho_set): 막걸리 1을 들고 내 집 곁(B["cho.reach"]m) → 부뚜막에 초단지를 앉힌다 (집 inv "초단지" = 앉힌 날, "초말" = 말 건 번).
- 초는 말을 걸어야 잘 익는다 — "초야 초야, 나하고 살자" (cho_talk): 하루 한 번, 초단지를 살살 흔들며 말을 건다.
  말 건 번마다 B["cho.talk"]일씩 빨리 익고, 작은 기쁨 B["cho.joy"]초.
- (지난 날 + 말 건 번 × B["cho.talk"]) ≥ B["cho.days"] 이면 초가 익는다. 초 뜨기 (cho_take): 식초 B["cho.yield"]. 단지는 비고 막걸리로 또 앉힌다.
- 식초 쓰기 (items._use → cho_drink): 찬물에 식초를 타 마시면 뭉친 몸이 풀린다 — 고단함 -B["cho.ease"] (gwaro).
  여름이면 더위에 달아오른 몸이 시원해져 체온이 B["cho.cool"] 내린다 (70 아래로는 안 내림).
- 기록: cho_sets, cho_talks, cho_takes, cho_drinks.
"""
from ..config import B
from ..terrain import dist
from .village import struct_role

JAR = "초단지"
VINEGAR = "식초"


class SikchoSystem:
    COMMANDS = {"cho_set": ("_cmd_cho_set", True), "cho_talk": ("_cmd_cho_talk", True), "cho_take": ("_cmd_cho_take", True)}

    def _cho_home(self, p, r=None):
        r = B["cho.reach"] if r is None else r
        best = None
        for s in self.structs.values():
            if s.owner == p.id and struct_role(s.kind) == "shelter":
                d = dist(s.x, s.y, p.x, p.y)
                if d <= r and (best is None or d < best[0]):
                    best = (d, s)
        return best[1] if best else None

    def cho_ripe(self, s):
        if s.inv.get(JAR) is None:
            return False
        return (self.day_no - s.inv[JAR]) + s.inv.get("초말", 0) * B["cho.talk"] >= B["cho.days"]

    def _cmd_cho_set(self, p, msg):
        s = self._cho_home(p)
        if s is None:
            return p.say("내 집 부뚜막에 앉히자. 집 곁으로 가자.") or True
        if s.inv.get(JAR) is not None:
            return p.say("초단지는 벌써 앉혀 두었다.") or True
        if not p.take("막걸리"):
            return p.say("막걸리가 있어야 초를 앉힌다.") or True
        s.inv[JAR] = self.day_no
        s.inv["초말"] = 0
        self.structs_changed = True
        p.cho_sets = getattr(p, "cho_sets", 0) + 1
        p.say(f"막걸리를 단지에 붓고 삼베로 덮어 부뚜막 따뜻한 데 앉혔다. 날마다 말을 걸어 주면 빨리 익는다던데. ({int(B['cho.days'])}일쯤)", "good")
        return True

    def cho_can_talk(self, p):
        s = self._cho_home(p)
        return bool(s and s.inv.get(JAR) is not None and not self.cho_ripe(s) and getattr(p, "cho_talk_day", None) != self.day_no)

    def _cmd_cho_talk(self, p, msg):
        s = self._cho_home(p)
        if s is None or s.inv.get(JAR) is None:
            return p.say("앉힌 초단지가 없다.") or True
        if self.cho_ripe(s):
            return p.say("초가 다 익었다. 떠 내자.") or True
        if getattr(p, "cho_talk_day", None) == self.day_no:
            return p.say("오늘은 벌써 말을 걸었다. 너무 흔들면 초가 성낸다.") or True
        p.cho_talk_day = self.day_no
        s.inv["초말"] = s.inv.get("초말", 0) + 1
        self.structs_changed = True
        p.cho_talks = getattr(p, "cho_talks", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["cho.joy"])
        if self.cho_ripe(s):
            p.say("\"초야 초야, 나하고 살자.\" 단지를 살살 흔드니 시큼한 냄새가 확 올라온다. 다 익었다!", "good")
        else:
            p.say("\"초야 초야, 나하고 살자.\" 단지를 살살 흔들며 말을 걸었다. 안에서 보글보글 대답하는 것 같다. 혼자 사는 집에 말동무가 생겼다.", "good")
        return True

    def _cmd_cho_take(self, p, msg):
        s = self._cho_home(p)
        if s is None or s.inv.get(JAR) is None:
            return p.say("앉힌 초단지가 없다.") or True
        if not self.cho_ripe(s):
            return p.say("아직 덜 익었다. 시큼한 냄새가 더 나야 한다.") or True
        n = int(B["cho.yield"])
        if p.add(VINEGAR, n) <= 0:
            return p.say("가방이 꽉 찼다.") or True
        s.inv.pop(JAR, None)
        s.inv.pop("초말", None)
        self.structs_changed = True
        p.cho_takes = getattr(p, "cho_takes", 0) + 1
        p.out.append({"k": "got", "m": f"+식초 {n}", "item": VINEGAR})
        p.say("초단지 위에 뜬 하얀 초막을 걷어 내고 맑은 초를 떴다. 찬물에 타 마시면 뭉친 몸이 풀린다.", "good")
        return True

    def cho_drink(self, p):
        if not p.take(VINEGAR):
            return
        p.cho_drinks = getattr(p, "cho_drinks", 0) + 1
        before = self.fatigue_of(p)
        if not p.bot:
            self._mom_set(p, before - B["cho.ease"])
        cool = self.season == "여름" and p.warmth > 70.0
        if cool:
            p.warmth = max(70.0, p.warmth - B["cho.cool"])
        msg = "찬물에 식초를 타 들이켰다. 크… 시큼한 게 온몸에 퍼지며 뭉친 어깨가 풀린다."
        if cool:
            msg += " 더위에 늘어졌던 몸이 시원해진다."
        p.say(msg, "good")

    def cho_view(self, p):
        """[초단지 있나 1/0, 익었나 1/0, 오늘 말 걸 수 있나 1/0, 앉힐 수 있나 1/0, 집 x, 집 y] 또는 None."""
        if p.bot:
            return None
        mine = [s for s in self.structs.values() if s.owner == p.id and struct_role(s.kind) == "shelter"]
        if not mine:
            return None
        h = min(mine, key=lambda s: dist(s.x, s.y, p.x, p.y))
        jar = next((s for s in mine if s.inv.get(JAR) is not None), None)
        near = self._cho_home(p)
        can_set = 1 if (jar is None and near is not None and p.has("막걸리")) else 0
        ripe = 1 if (jar is not None and self.cho_ripe(jar)) else 0
        if jar is None and not p.has("막걸리") and not p.has(VINEGAR):
            return None
        return [1 if jar else 0, ripe, 1 if self.cho_can_talk(p) else 0, can_set, round(h.x, 1), round(h.y, 1)]
