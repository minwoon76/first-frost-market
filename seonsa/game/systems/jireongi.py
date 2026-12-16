"""지렁이 (이백마흔째 장 "지렁이").

- 비가 오거나 막 그친 진창(jinchang.jin_mud, 겨울 아님)에 풀을 뜯다 보면 B["jiren.find"] 확률로 땅 위로 나온
  **지렁이** B["jiren.n"]마리를 줍는다.
- 낚시 미끼: 지렁이를 지니고 낚시하면 입질이 B["jiren.bite"]배 (매미·잠자리 미끼가 없을 때). 낚으면 한 마리 쓴다.
- 밭에 놓아주기 (명령 jiren_put{밭 id}): 내 밭·논 곁에서 지렁이 B["jiren.put"]마리를 풀면 땅을 일궈 땅심이 B["jiren.soil"] 오른다.
- 기록: jiren_found, jiren_fish(지렁이 미끼로 낚은 수), jiren_put(놓아준 번).
"""
from ..config import B
from ..terrain import dist

WORM = "지렁이"


class JireongiSystem:
    COMMANDS = {"jiren_put": ("_cmd_jiren_put", True)}

    def jiren_find(self, p, r):
        """gathering 이 풀을 뜯은 뒤 부른다."""
        if p.bot or r.kind != "grass" or not self.jin_mud() or self.rng.random() >= B["jiren.find"]:
            return False
        n = p.add(WORM, int(B["jiren.n"]))
        if n <= 0:
            return False
        p.jiren_found = getattr(p, "jiren_found", 0) + 1
        p.out.append({"k": "got", "m": f"+지렁이 {n}", "item": WORM})
        if p.jiren_found <= 2:
            p.say("비에 젖은 흙 위로 지렁이가 꿈틀꿈틀 나왔다. 낚시 미끼로 좋고, 밭에 놓아주면 흙을 일군다.", "good")
        return True

    def jiren_bite(self, p):
        """fishing 입질 배율 (매미 미끼가 없을 때)."""
        if self.river_frozen or not p.has(WORM) or self.maemi_bite(p) > 1.0:
            return 1.0
        return B["jiren.bite"]

    def jiren_bait_used(self, p, used):
        """낚은 뒤: 지렁이 미끼였으면 한 마리 쓴다."""
        if used > 1.0 and p.take(WORM, 1):
            p.jiren_fish = getattr(p, "jiren_fish", 0) + 1
            if p.jiren_fish <= 2:
                p.say("지렁이 미끼를 덥석 물었다! 지렁이 한 마리를 썼다.", "good")

    def _cmd_jiren_put(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind not in ("밭", "논") or dist(s.x, s.y, p.x, p.y) > 3.5:
            return p.say("밭 곁에서 지렁이를 놓아준다.")
        if not self.may_use(p, s):
            return p.say("남의 밭이다.")
        need = int(B["jiren.put"])
        if p.inv.get(WORM, 0) < need:
            return p.say(f"지렁이가 {need}마리는 있어야 한다.")
        sl = s.inv.get("땅심", 100.0)
        if sl >= 100:
            return p.say("땅심이 가득하다.")
        p.take(WORM, need)
        s.inv["땅심"] = round(min(100.0, sl + B["jiren.soil"]), 1)
        self.structs_changed = True
        p.jiren_put = getattr(p, "jiren_put", 0) + 1
        p.say(f"밭흙에 지렁이를 놓아주었다. 꿈틀꿈틀 파고들어 흙을 부드럽게 일군다. (땅심 {int(s.inv['땅심'])})", "good")
