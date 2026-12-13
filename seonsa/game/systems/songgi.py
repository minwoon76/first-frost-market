"""송기떡 (오백아흔넷째 장 "송기떡").

- 봄, 물이 오른 소나무(is_pine)의 겉껍질을 벗기면 속껍질이 하얗고 달큼하다: **송기**.
  송기 벗기기 (sgi_peel{id}, 소나무 곁, 봄, 돌날·돌도끼): 송기 B["sgi.n"]줌. 하루 B["sgi.per_day"]그루까지.
  한 그루는 한 해에 한 번만 — 또 벗기면 나무가 말라 죽는다고 말리고 멈춘다. 벗긴 나무는 장작이 B["sgi.harm"] 준다.
- 송기는 날로 씹어도 되지만(조금 배부름) 가루와 함께 쪄서 **송기떡**(레시피: 송기 3, 가루 1, 불)을 빚으면 든든하다.
  송기떡을 먹으면 B["sgi.secs"]초 동안 배고픔이 B["sgi.slow"]배로 더디 준다 (보릿고개 버티기).
- 기록: sgi_day/sgi_today(오늘 벗긴 그루), sgi_peels, sgi_cakes. 마을: sgi_trees{나무 id: 해}(저장 안 함).
"""
from ..config import B
from ..terrain import dist
from .solbang import is_pine

SGI = "송기"
CAKE = "송기떡"


class SonggiSystem:
    COMMANDS = {"sgi_peel": ("_cmd_sgi_peel", True)}

    def _sgi_year(self):
        return (self.day_no - 1) // (int(B["time.season_days"]) * 4)

    def _sgi_trees(self):
        t = getattr(self, "sgi_trees", None)
        if t is None:
            t = self.sgi_trees = {}
        return t

    def sgi_peeled(self, r):
        return self._sgi_trees().get(r.id) == self._sgi_year()

    def sgi_left(self, p):
        if getattr(p, "sgi_day", None) != self.day_no:
            return int(B["sgi.per_day"])
        return max(0, int(B["sgi.per_day"]) - getattr(p, "sgi_today", 0))

    def _cmd_sgi_peel(self, p, msg):
        r = self.res.get(msg.get("id"))
        if not r or not is_pine(r) or r.amt <= 0 or dist(p.x, p.y, r.x, r.y) > 2.8:
            return p.say("소나무 곁에서 벗긴다.") or True
        if self.season != "봄":
            return p.say("소나무에 물이 올라야 속껍질이 잘 벗겨진다. 봄에 하자.") or True
        if not (p.has("돌날") or p.has("돌도끼")):
            return p.say("돌날이나 돌도끼로 겉껍질을 벗겨 내야 한다.") or True
        if self.sgi_peeled(r):
            return p.say("이 소나무는 올봄 벌써 벗겼다. 또 벗기면 말라 죽는다. 다른 소나무로 가자.", "warn") or True
        if self.sgi_left(p) <= 0:
            return p.say("오늘은 이만하자. 너무 많이 벗기면 산이 헐벗는다.") or True
        n = p.add(SGI, int(B["sgi.n"]))
        if not n:
            return p.say("가방이 꽉 찼다.", "warn") or True
        if getattr(p, "sgi_day", None) != self.day_no:
            p.sgi_day, p.sgi_today = self.day_no, 0
        p.sgi_today += 1
        self._sgi_trees()[r.id] = self._sgi_year()
        r.amt = max(1, r.amt - int(B["sgi.harm"]))
        self.res_changed.add(r.id)
        first = not getattr(p, "sgi_peels", 0)
        p.sgi_peels = getattr(p, "sgi_peels", 0) + 1
        p.out.append({"k": "got", "m": f"+{SGI} {n}", "item": SGI})
        if first:
            p.say("돌날로 거친 겉껍질을 벗겨 내니 하얀 속껍질이 드러난다. 한 줄 벗겨 씹어 보니 달큼하고 송진 향이 난다. "
                  "가루와 함께 쪄서 송기떡을 빚으면 배가 오래 든든하겠다.", "good")
        else:
            p.say(f"소나무 속껍질 송기 {n}줌을 벗겼다.", "good")
        return True

    def sgi_ate(self, p, item):
        """items._eat 뒤: 송기떡이면 배고픔이 더디 준다."""
        if item != CAKE:
            return
        p.sgi_until = self.t + B["sgi.secs"]
        p.sgi_cakes = getattr(p, "sgi_cakes", 0) + 1
        if p.sgi_cakes == 1:
            p.say("쫀득하고 쌉싸름한 송기떡. 옛날 어른들이 보릿고개를 이걸로 넘겼다더니, 속이 한참 든든하다.", "good")

    def sgi_hunger(self, p):
        """survival: 배고픔 주는 빠르기 배수."""
        return B["sgi.slow"] if self.t < getattr(p, "sgi_until", 0.0) else 1.0

    def sgi_view(self, p):
        """[오늘 더 벗길 수 있는 그루, 올해 벗긴 나무 id…] — 봄에만. 배부른 동안이면 sgiFull."""
        if p.bot or self.season != "봄":
            return None
        y = self._sgi_year()
        return [self.sgi_left(p)] + [rid for rid, yy in self._sgi_trees().items() if yy == y][-60:]
