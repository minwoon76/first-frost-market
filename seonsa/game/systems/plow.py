"""말 쟁기 (예순다섯째 장 "말 쟁기").

- 청동 보습을 단 쟁기(recipes "쟁기", after 말)를 만들어 말에 메면, 빈 밭을 깊이 갈아엎는다 (plow).
  갈아 둔 밭은 짐에 "갈이": 1 을 적고 땅심이 B["plow.soil"] 오른다.
- 갈아 둔 밭에 심어 거두면 B["plow.yield"] 배 더 거둔다. 거두고 나면 "갈이"는 지워진다 (한 번 갈면 한 철).
- 기록: plowed(갈아엎은 밭 수), plow_sown(갈아 둔 밭에 심은 수), plow_harvests.
"""
from ..config import B
from .farming import FIELD_KINDS, planted, soil

PLOW = "쟁기"


class PlowSystem:
    COMMANDS = {
        "plow": ("_cmd_plow", True),
    }

    def _cmd_plow(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind not in FIELD_KINDS:
            return p.say("밭 곁에서 쟁기질을 할 수 있다.")
        if not self.may_use(p, s):
            return p.say("남의 밭이다.")
        tiller = self.till_ready(p)   # 경운기 (gyeongun.py): 말 없이 간다
        if not tiller and not p.inv.get(PLOW):
            return p.say("쟁기가 없다. 청동 보습을 깎아 쟁기부터 만들자.")
        if not tiller and not p.inv.get("말") and not p.inv.get("소"):
            return p.say("쟁기는 말이나 소가 끌어야 깊이 간다. 들말을 길들이거나 송아지를 키우자.")
        if planted(s)[0]:
            return p.say("이미 무언가 심은 밭이다. 거둔 뒤에 갈자.")
        if s.inv.get("갈이"):
            return p.say("벌써 갈아 둔 밭이다. 씨를 뿌리자.")

        def plow_one(f, check=False):
            if check:
                return f.kind in FIELD_KINDS and self.may_use(p, f) and not planted(f)[0] and not f.inv.get("갈이")
            f.inv["갈이"] = 1
            f.inv["땅심"] = round(min(100.0, soil(f) + B["plow.soil"]), 1)
            self.structs_changed = True
            p.plowed = getattr(p, "plowed", 0) + 1
            return True
        if tiller:
            n = self.till_plow(p, s, plow_one)
            p.say(f"통통통통-! 경운기 날이 돌며 검은 흙을 뒤집는다. 밭 {n}뙈기를 단숨에 갈았다. (땅심 {int(s.inv['땅심'])})", "good")
            self.broadcast("", "sound", p.x, p.y, 30, snd="saw")
            self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 통통거리는 쇠 수레로 밭을 갈았다.", p.x, p.y)
            return True
        plow_one(s)
        ox = self.cow_plow(p, s)   # 소 (cow.py)
        if ox:
            p.say(f"{ox} 검은 흙이 뒤집혀 나온다. 깊이 간 밭이라 더 거둘 것이다. (땅심 {int(s.inv['땅심'])})", "good")
            return True
        p.say(f"말이 쟁기를 끌자 검은 흙이 뒤집혀 나온다. 깊이 간 밭이라 더 거둘 것이다. (땅심 {int(s.inv['땅심'])})", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 말에 쟁기를 메어 밭을 갈았다.", p.x, p.y)
        if not getattr(self, "_first_plow", False):
            self._first_plow = True
            self.broadcast(f"{p.name}이(가) 처음으로 말 쟁기로 밭을 갈았다. 한 사람이 열 사람 몫을 간다.", "legend")
        return True

    def plow_sow_note(self, p, s):
        """sow 가 부른다: 갈아 둔 밭에 심은 것을 센다."""
        if s.inv.get("갈이"):
            p.plow_sown = getattr(p, "plow_sown", 0) + 1
            return " 깊이 간 밭이라 뿌리가 잘 내린다."
        return ""

    def plow_yield(self, p, s, n):
        """harvest 가 부른다: 갈아 둔 밭이면 더 거둔다."""
        if not s.inv.get("갈이"):
            return n, ""
        p.plow_harvests = getattr(p, "plow_harvests", 0) + 1
        return max(n + 1, round(n * B["plow.yield"])), " 깊이 간 밭이라 이삭이 묵직했다."
