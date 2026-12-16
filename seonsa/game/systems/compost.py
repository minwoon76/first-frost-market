"""두엄 (아흔셋째 장 "두엄").

- 밭 곁 **두엄 더미**(Struct "두엄 더미", place "compost": 나뭇가지 4, 마른풀 4)에 마른풀·비지·뼈·상한 것·짚을 쌓으면(compost_put)
  B["compost.batch"]개마다 B["compost.time"]초 동안 삭아 **거름** 하나가 된다 (짐 "삭는"=쌓인 수, "익음"=다음 거름까지 남은 초, "거름").
  비가 오면 빨리 삭고(1.5배) 겨울엔 거의 멈춘다(0.3배).
- 거름을 밭에 뿌리면(manure{id}) 땅심이 B["compost.soil"] 오른다 (지친 땅을 콩 없이도 되살린다).
- 기록: compost_puts, manures.
"""
from ..config import B
from .farming import FIELD_KINDS, soil, planted

HEAP = "두엄 더미"
STUFF = ("마른풀", "낙엽", "비지", "뼈", "짚", "열매", "버섯", "독버섯", "생고기", "물고기")


class CompostSystem:
    COMMANDS = {
        "compost_put": ("_cmd_compost_put", True),
        "compost_take": ("_cmd_compost_take", True),
        "manure": ("_cmd_manure", True),
    }

    def init_compost(self):
        self._compost_acc = 0.0

    def _cmd_compost_put(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != HEAP:
            return p.say("두엄 더미 곁에서 쌓는다.")
        room = int(B["compost.cap"]) - int(s.inv.get("삭는", 0))
        if room <= 0:
            return p.say("두엄 더미가 가득 찼다. 삭기를 기다리자.")
        want = msg.get("item")
        order = [want] if want in STUFF else ["비지", "뼈", "독버섯", "짚", "마른풀"]   # 먹을 것은 일부러 고를 때만
        put = 0
        for k in order:
            n = min(p.inv.get(k, 0), room - put)
            if n > 0:
                p.take(k, n)
                put += n
        if not put:
            return p.say("쌓을 것이 없다. 마른풀·비지·뼈 같은 것을 모으자.")
        s.inv["삭는"] = s.inv.get("삭는", 0) + put
        if s.inv.get("익음", 0) <= 0:
            s.inv["익음"] = B["compost.time"]
        self.structs_changed = True
        p.compost_puts = getattr(p, "compost_puts", 0) + put
        p.say(f"두엄 더미에 {put}개를 쌓고 흙을 덮었다. 김이 모락모락 나며 삭을 것이다.", "good")
        return True

    def _cmd_compost_take(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != HEAP or s.inv.get("거름", 0) < 1:
            return p.say("아직 다 삭은 거름이 없다.")
        n = int(s.inv["거름"])
        got = max(0, p.add("거름", n))
        s.inv["거름"] = n - got
        if s.inv["거름"] <= 0:
            del s.inv["거름"]
        self.structs_changed = True
        if got:
            p.out.append({"k": "got", "m": f"+거름 {got}", "item": "거름"})
            p.say(f"검게 삭은 거름 {got}덩이를 퍼 담았다. 구수한 흙냄새가 난다.", "good")
        return got > 0

    def _cmd_manure(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind not in FIELD_KINDS:
            return p.say("밭 곁에서 거름을 뿌린다.")
        if not self.may_use(p, s):
            return p.say("남의 밭이다.")
        what = "거름" if p.has("거름") else "박쥐똥" if p.has("박쥐똥") else None   # 박쥐똥: 굴에서 (cave.py)
        if not what:
            return p.say("거름이 없다. 두엄 더미에서 삭혀 오자.")
        if soil(s) >= 100:
            return p.say("땅심이 가득하다.")
        p.take(what)
        extra, usn = self.usu_manure(p, s, planted(s)[0])   # 우수 거름 (usu.py)
        s.inv["땅심"] = round(min(100.0, soil(s) + (B["cave.guano_soil"] if what == "박쥐똥" else B["compost.soil"]) + extra), 1)
        self.structs_changed = True
        p.manures = getattr(p, "manures", 0) + 1
        p.say(f"밭에 거름을 골고루 뿌렸다. 땅이 검고 기름지다. (땅심 {int(s.inv['땅심'])}){usn}", "good")
        return True

    def _step_compost(self, dt):
        self._compost_acc += dt
        if self._compost_acc < 2.0:
            return
        step, self._compost_acc = self._compost_acc, 0.0
        k = 0.3 if self.season == "겨울" else 1.5 if getattr(self, "weather", None) in ("rain", "storm") else 1.0
        batch = max(1, int(B["compost.batch"]))
        for s in self.structs.values():
            if s.kind != HEAP or s.inv.get("삭는", 0) < batch:
                continue
            s.inv["익음"] = round(s.inv.get("익음", B["compost.time"]) - step * k, 1)
            if s.inv["익음"] <= 0:
                s.inv["삭는"] -= batch
                if s.inv["삭는"] <= 0:
                    del s.inv["삭는"]
                s.inv["거름"] = s.inv.get("거름", 0) + 1
                s.inv["익음"] = B["compost.time"] if s.inv.get("삭는", 0) >= batch else 0
                self.structs_changed = True
                o = self.people.get(s.owner)
                if o and o.active and s.inv["거름"] == 1:
                    o.out.append({"k": "good", "m": "두엄 더미가 검게 삭았다. 거름을 퍼서 밭에 뿌리자."})
