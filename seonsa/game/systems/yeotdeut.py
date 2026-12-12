"""엿듣기 (오백쉰다섯째 장 "낮말은 새가 듣고").

- 아는 주민 둘이 B["eav.pair"]m 안에서 수다를 떨면, 그 둘 사이 한가운데에서 B["eav.min"]~B["eav.r"]m 떨어져 엿들을 수 있다
  (eav_listen{a, b}, 둘마다 하루 한 번).
- 숨어 있으면(집 안, B["eav.tree"]m 안 나무 뒤, 어둠 ≥ 0.5) 들킬 확률 B["eav.hid"], 아니면 B["eav.open"].
- 안 들키면: a 가 나를 두고 하는 말(정과 앙금으로 좋음·그저·나쁨)과, b 가 요즘 갖고 싶다는 것(취향 최애, chwihyang _cwi_learn)을 알아낸다.
- 들키면: 둘 다 앙금 +1, "남의 얘기를 엿듣다니!" (eav_caught).
- 기록: eav_heard, eav_caught, eav_day{"a:b": 날}.
"""
from ..config import B
from ..terrain import dist


class YeotdeutSystem:
    COMMANDS = {"eav_listen": ("_cmd_eav_listen", True)}

    def _eav_key(self, a, b):
        return f"{min(a.id, b.id)}:{max(a.id, b.id)}"

    def eav_hidden(self, p):
        if self.in_shelter(p.x, p.y) or self.dark >= 0.5:
            return True
        return bool(self.res_near(p.x, p.y, B["eav.tree"], kind="tree", need_amt=False))

    def eav_pair(self, p, reach):
        """곁에서 수다 떠는 아는 주민 둘: (a, b, 한가운데까지 거리)."""
        days = getattr(p, "eav_day", None) or {}
        bots = [o for o in self.people.values() if o.bot and o.alive and o.active and not o.downed and o.id in p.known
                and dist(o.x, o.y, p.x, p.y) < reach + B["eav.pair"]]
        best = None
        for i, a in enumerate(bots):
            for b in bots[i + 1:]:
                if dist(a.x, a.y, b.x, b.y) > B["eav.pair"] or days.get(self._eav_key(a, b)) == self.day_no:
                    continue
                d = dist((a.x + b.x) / 2, (a.y + b.y) / 2, p.x, p.y)
                if d <= reach and (best is None or d < best[2]):
                    best = (a, b, d)
        return best

    def _eav_opinion(self, a, p):
        good = a.bot.helped.get(p.id, 0) - 2 * a.bot.memory_bad.get(p.id, 0)
        if good >= 3:
            return 0, f"\"{p.name} 말이야, 볼수록 괜찮은 사람이야. 어려울 때 꼭 와 주더라.\""
        if good >= 0:
            return 1, f"\"{p.name}? 글쎄, 아직 잘 모르겠어. 나쁜 사람 같진 않던데.\""
        return 2, f"\"{p.name} 얘기는 꺼내지도 마. 아직도 생각하면 속상해.\""

    def _cmd_eav_listen(self, p, msg):
        a, b = self.people.get(msg.get("a")), self.people.get(msg.get("b"))
        pr = self.eav_pair(p, B["eav.r"])
        if not pr or not a or not b or {a.id, b.id} != {pr[0].id, pr[1].id}:
            return p.say("엿들을 수다가 곁에 없다.") or True
        if pr[2] < B["eav.min"]:
            return p.say("너무 가깝다. 이러면 대놓고 듣는 거다. 조금 떨어져서 귀를 기울이자.") or True
        days = dict(getattr(p, "eav_day", None) or {})
        days[self._eav_key(a, b)] = self.day_no
        p.eav_day = days
        hid = self.eav_hidden(p)
        if self.rng.random() < (B["eav.hid"] if hid else B["eav.open"]):
            p.eav_caught = getattr(p, "eav_caught", 0) + 1
            for o in (a, b):
                o.bot.memory_bad[p.id] = o.bot.memory_bad.get(p.id, 0) + 1
            return p.say(f"바스락! {b.name}이(가) 홱 돌아본다. \"어머, 남의 얘기를 엿듣고 있었어요?\" {a.name}도 눈살을 찌푸린다.", "danger") or True
        p.eav_heard = getattr(p, "eav_heard", 0) + 1
        _, line = self._eav_opinion(a, p)
        extra = ""
        if hasattr(self, "cwi_taste"):
            best = self.cwi_taste(b.id)[2]
            self._cwi_learn(p, b.id, 2)
            extra = f" {b.name}: \"요즘은 {best} 생각만 나. 누가 하나 주면 좋겠다.\""
        p.say(f"({'몸을 숨기고 ' if hid else ''}귀를 기울였다) {a.name}: {line}{extra}", "info")
        return True

    def eav_view(self, p):
        if p.bot:
            return None
        pr = self.eav_pair(p, B["eav.r"] * 3)
        if not pr:
            return None
        a, b, d = pr
        return [a.id, a.name, b.id, b.name, round((a.x + b.x) / 2, 1), round((a.y + b.y) / 2, 1),
                1 if B["eav.min"] <= d <= B["eav.r"] else 0, 1 if self.eav_hidden(p) else 0]
