"""품앗이 (예순넷째 장 "품앗이").

- 마을 사람(주민)이 B["pumasi.range"] m 안에 있으면 품앗이를 청할 수 있다 (pumasi_call, 하루 한 번).
  주민 B["pumasi.max"] 명까지가 B["pumasi.time"] 초 동안 곁을 따라다니며 일손을 보탠다 (bots.pumasi_maybe).
- 일손이 곁(B["pumasi.near"] m)에 있으면 채집할 때마다 한 사람에 하나씩 더 거둔다 (gathering → pumasi_extra).
- 받은 품은 갚아야 한다: 도와준 주민마다 p.pumasi_owe 에 올라가고, 그 주민에게 먹을 것을 건네면 갚은 셈이 된다
  (social._give → pumasi_repay). 갚지 않으면 다음 품앗이에 덜 온다.
- 기록: pumasi_calls, pumasi_extra(일손 덕에 더 거둔 수), pumasi_repaid.
"""
from ..config import B, ITEMS
from ..terrain import dist


class PumasiSystem:
    COMMANDS = {
        "pumasi_call": ("_cmd_pumasi_call", True),
    }

    def pumasi_helpers(self, p):
        return [o for o in self.people.values() if o.bot and o.alive and o.present and not o.downed
                and getattr(o, "pumasi_for", None) == p.id and self.t < getattr(o, "pumasi_until", 0)]

    def _cmd_pumasi_call(self, p, msg):
        v = self.villages.get(getattr(p, "village", None))
        if not v:
            return p.say("품앗이는 마을 사람끼리 하는 것이다. 마을부터 꾸리자.")
        if getattr(p, "pumasi_day", -1) == self.day_no:
            return p.say("오늘은 이미 품앗이를 청했다. 내일 또 청하자.")
        owe = getattr(p, "pumasi_owe", {}) or {}
        cands = [o for o in self.people.values() if o.bot and o is not p and o.alive and o.present and not o.downed
                 and o.bot.role != "thief" and dist(o.x, o.y, p.x, p.y) < B["pumasi.range"]
                 and (o.id in v["members"] or o.id in p.known or not self.villages.get(getattr(o, "village", None))) and (not owe.get(str(o.id)) or self.msn_willing(p, o))]
        cands.sort(key=lambda o: dist(o.x, o.y, p.x, p.y))
        cands = cands[:int(B["pumasi.max"])]
        if not cands:
            p.pumasi_nope_t = self.t   # 재미 시험: 와 줄 이웃이 없는데 단추가 그대로 떠 33번 헛손질 → 잠시 단추를 감춘다 (view pumasiNope)
            return p.say("와 줄 이웃이 없다." + (" 지난번 품을 아직 안 갚았다. 먹을 것을 건네 갚자." if owe else " 이웃 곁에서 청하자."))
        p.pumasi_day = self.day_no
        p.pumasi_calls = getattr(p, "pumasi_calls", 0) + 1
        for o in cands:
            o.pumasi_for, o.pumasi_until = p.id, self.t + B["pumasi.time"] * self.msn_time(p, o)   # 머슴날 (meoseumnal.py)
            owe[str(o.id)] = 1
            o.bot.line("pumasi")
        p.pumasi_owe = owe
        p.say(f"품앗이를 청했다. 이웃 {len(cands)}명이 일손을 보태러 온다! 곁에 있으면 거둘 때마다 더 거둔다. (나중에 먹을 것으로 품을 갚자)", "good")
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) 품앗이를 청했다.", p.x, p.y)
        return True

    def pumasi_extra(self, p, item):
        """채집 한 번에 곁의 일손 수만큼 더 거둔다 (gathering 이 부른다)."""
        n = sum(1 for o in self.pumasi_helpers(p) if dist(o.x, o.y, p.x, p.y) <= B["pumasi.near"])
        if n <= 0:
            return 0
        got = max(0, p.add(item, n))
        if got:
            p.pumasi_extra = getattr(p, "pumasi_extra", 0) + got
            p.out.append({"k": "got", "m": f"+{item} (일손 {got})", "item": item})
        return got

    def pumasi_repay(self, p, o, item):
        owe = getattr(p, "pumasi_owe", {}) or {}
        if str(o.id) not in owe or not (ITEMS.get(item) or {}).get("food"):
            return
        owe.pop(str(o.id), None)
        p.pumasi_owe = owe
        p.pumasi_repaid = getattr(p, "pumasi_repaid", 0) + 1
        if o.bot:
            o.bot.line("pumasi_thanks")
        if not p.bot:
            p.say(f"{self.label_for(p, o)}에게 품을 갚았다. 다음에 또 와 줄 것이다.", "good")
