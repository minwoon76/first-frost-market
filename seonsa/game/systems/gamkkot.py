"""감꽃 (칠백여섯째 장 "감꽃").

- 초여름(여름 1일째~B["gkt.days"]일째), 감나무(gamnamu.is_gamtree) 아래에 밤새 떨어진 연노란 별 모양 **감꽃**이 깔린다.
  줍기 (gkt_gather{id}, 나무 곁 B["gkt.reach"]m, 나무마다 하루 한 번) → "감꽃" B["gkt.n"]송이.
  감꽃 주운 나무는 기억된다 (p.gkt_trees): 가을에 그 나무 감을 따면 B["gkt.bonus"]개 더 (gamnamu → gkt_bonus).
- **감꽃 목걸이** (레시피: 감꽃 10, 끈 1): 목에 건다 (그림). 쓰면(use) 한 송이씩 빼 먹는다 —
  배가 조금 차고 기쁘다. 하루 넘게 걸어 두면 마르면서 더 달다 (B["gkt.dry"]일). 목걸이 하나에 B["gkt.beads"]송이.
- 건네기 (gkt_give{id}, 3m 안 이웃): 목걸이를 걸어 준다. 주민이면 마음(helped)이 오르고, 사람이면 짐에 들어간다.
- 기록: gkt_gathers, gkt_necks, gkt_bites, gkt_gifts.
"""
from ..config import B
from ..terrain import CAMP, dist
from .gamnamu import is_gamtree

FLOWER, NECK = "감꽃", "감꽃 목걸이"


class GamkkotSystem:
    COMMANDS = {"gkt_gather": ("_cmd_gkt_gather", True), "gkt_give": ("_cmd_gkt_give", True)}

    def gkt_season(self):
        return self.season == "여름" and self.season_day()[0] <= int(B["gkt.days"])

    def _gkt_trees(self):
        c = getattr(self, "_gkt_cache", None)
        if c is None:
            c = [(r.id, round(r.x, 1), round(r.y, 1)) for r in self.res.values()
                 if dist(r.x, r.y, CAMP[0], CAMP[1]) <= B["gkt.range"] and is_gamtree(r)]
            self._gkt_cache = c
        return c

    def _gkt_got(self, p, rid):
        return (getattr(p, "gkt_got", None) or {}).get(str(rid)) == self.day_no

    def _cmd_gkt_gather(self, p, msg):
        r = self.res.get(msg.get("id"))
        if not r or not is_gamtree(r):
            return p.say("감나무 아래에서 줍자.") or True
        if dist(p.x, p.y, r.x, r.y) > B["gkt.reach"]:
            return p.say("감나무 곁으로 가자.") or True
        if not self.gkt_season():
            return p.say("감꽃은 초여름 며칠만 떨어진다.") or True
        if self._gkt_got(p, r.id):
            return p.say("이 나무 아래 감꽃은 오늘 다 주웠다. 내일 아침이면 또 떨어져 있겠지.") or True
        got = p.add(FLOWER, int(B["gkt.n"]))
        if not got:
            return p.say("짐이 꽉 찼다.") or True
        g = dict(getattr(p, "gkt_got", None) or {})
        g = {k: v for k, v in g.items() if v == self.day_no}
        g[str(r.id)] = self.day_no
        p.gkt_got = g
        trees = list(getattr(p, "gkt_trees", None) or [])
        if r.id not in trees:
            trees.append(r.id)
            p.gkt_trees = trees[-40:]
        p.gkt_gathers = getattr(p, "gkt_gathers", 0) + 1
        if p.gkt_gathers == 1:
            p.say(f"감나무 아래 밤새 떨어진 감꽃을 주웠다. 연노란 별 같은 꽃 {got}송이. 하나 씹으니 떫으면서 달큰하다. "
                  "열 송이쯤 모아 끈에 꿰면 감꽃 목걸이다.", "good")
            self.chr_add(f"{p.name}이(가) 감나무 아래에서 감꽃을 주웠다")
        else:
            p.say(f"감꽃 {got}송이를 주웠다.", "good")
        return True

    def gkt_bonus(self, p, rid):
        """gamnamu 감 따기: 초여름 감꽃 줍던 나무면 덤."""
        return int(B["gkt.bonus"]) if rid in (getattr(p, "gkt_trees", None) or []) else 0

    def gkt_made(self, p, name):
        """crafting: 감꽃 목걸이를 꿰면 목걸이 송이를 센다."""
        if name != NECK:
            return
        p.gkt_necks = getattr(p, "gkt_necks", 0) + 1
        if getattr(p, "gkt_left", 0) <= 0:
            p.gkt_left = int(B["gkt.beads"])
            p.gkt_day = self.day_no
        p.say("감꽃을 끈에 하나하나 꿰어 목걸이를 만들어 목에 걸었다. 출출하면 하나씩 빼 먹자.", "good")

    def gkt_bite(self, p):
        """items.use: 감꽃 목걸이에서 한 송이."""
        if not p.has(NECK):
            return True
        if getattr(p, "gkt_left", 0) <= 0:
            p.gkt_left = int(B["gkt.beads"])
            p.gkt_day = self.day_no
        dry = self.day_no - getattr(p, "gkt_day", self.day_no) >= int(B["gkt.dry"])
        p.gkt_left -= 1
        p.gkt_bites = getattr(p, "gkt_bites", 0) + 1
        p.hunger = min(100.0, p.hunger + B["gkt.hunger"])
        p.joy = max(getattr(p, "joy", 0.0), B["gkt.joy"] * (2 if dry else 1))
        if p.gkt_left <= 0:
            p.take(NECK)
            p.say("목걸이 마지막 감꽃을 빼 먹었다. 빈 끈만 남았다." if not p.has(NECK) else "목걸이 하나를 다 먹었다.", "info")
            if p.has(NECK):
                p.gkt_left = int(B["gkt.beads"])
                p.gkt_day = self.day_no
            return True
        p.say(("말라서 꼬들꼬들한 감꽃을 하나 빼 먹었다. 곶감처럼 달다!" if dry else "목걸이에서 감꽃 하나를 빼 먹었다. 떫은 듯 달큰하다.")
              + f" ({p.gkt_left}송이 남음)", "good")
        return True

    def _cmd_gkt_give(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not p.has(NECK):
            return p.say("건넬 감꽃 목걸이가 없다.") or True
        if not o or o is p or not o.alive or dist(o.x, o.y, p.x, p.y) > 3.0:
            return p.say("곁에 있는 이웃에게 걸어 주자.") or True
        p.take(NECK)
        if not p.has(NECK):
            p.gkt_left = 0
        p.gkt_gifts = getattr(p, "gkt_gifts", 0) + 1
        nm = self.label_for(p, o) if hasattr(self, "label_for") else o.name
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            o.joy = max(getattr(o, "joy", 0.0), B["gkt.joy"] * 3)
            p.say(f"{nm}의 목에 감꽃 목걸이를 걸어 주었다. 쑥스러운 듯 웃으며 하나 빼 먹는다.", "good")
        else:
            o.add(NECK, 1)
            if getattr(o, "gkt_left", 0) <= 0:
                o.gkt_left = int(B["gkt.beads"])
                o.gkt_day = self.day_no
            if o.active:
                o.out.append({"k": "good", "m": f"{self.label_for(o, p) if hasattr(self, 'label_for') else p.name}이(가) 감꽃 목걸이를 걸어 주었다."})
            p.say(f"{nm}의 목에 감꽃 목걸이를 걸어 주었다.", "good")
        if p.gkt_gifts == 1:
            self.chr_add(f"{p.name}이(가) {o.name}에게 감꽃 목걸이를 걸어 주었다")
        return True

    def gkt_view(self, p):
        """[[id, x, y, 오늘 주웠나]] — 초여름, B["gkt.show"]m 안 감나무 가까운 셋. 길잡이용."""
        if p.bot or not self.gkt_season():
            return None
        near = sorted(((dist(x, y, p.x, p.y), rid, x, y) for rid, x, y in self._gkt_trees()), key=lambda q: q[0])
        out = [[rid, x, y, 1 if self._gkt_got(p, rid) else 0] for d, rid, x, y in near[:3] if d <= B["gkt.show"]]
        return out or None

    def gkt_near(self, p):
        """HUD: 감꽃 목걸이를 걸어 줄 곁 사람 id."""
        if p.bot or not p.inv.get(NECK):
            return None
        best = None
        for o in self.people.values():
            if o is p or not o.alive or not getattr(o, "active", True):
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d <= 2.9 and (best is None or d < best[0]):
                best = (d, o)
        return best[1].id if best else None
