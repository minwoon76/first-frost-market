"""배추와 김장 (백열두째 장 "김장").

- 봄·가을 풀숲에서 마른풀을 뜯다 보면 B["kimchi.seed_chance"] 확률로 들배추 **배추씨** 2를 얻는다 (gathering → baechu_seed).
- 배추씨를 밭에 심으면(farming crop "배추씨") 자라서 **배추**를 거둔다 (포기당 B["kimchi.yield"], 땅심 따라). 씨도 반쯤 남는다.
- 배추 2·소금 1·토기로 **김치** 3을 담근다 (레시피). 김치는 상하지 않고, 먹으면 B["kimchi.days"]일 동안
  추위로 고뿔 걸릴 확률이 B["kimchi.guard"]배가 된다 (sickness → kimchi_guard).
- 가을·겨울에 집 곁(B["kimchi.home"]m)에서 김장(gimjang): 배추 B["kimchi.batch"]·소금 B["kimchi.salt"]·토기로 김치 B["kimchi.batch"]포기를 담그고,
  곁(B["kimchi.range"]m)에서 거든 이웃마다 B["kimchi.helper"]포기 더 담가 한 포기씩 나눠 준다. 해마다 철마다 한 번.
- 기록: baechu_seeds, baechu_harvests, gimjang_count, gimjang_kimchi, gimjang_helpers, gimjang_season, kimchi_until.
"""
from ..config import B, RECIPES
from ..terrain import dist, CYCLE


class KimchiSystem:
    COMMANDS = {
        "gimjang": ("_cmd_gimjang", True),
    }

    def baechu_seed(self, p, r):
        if r.kind != "grass" or self.season not in ("봄", "가을") or self.rng.random() >= B["kimchi.seed_chance"]:
            return
        if p.add("배추씨", 2) > 0:
            p.baechu_seeds = getattr(p, "baechu_seeds", 0) + 1
            p.out.append({"k": "got", "m": "+배추씨", "item": "배추씨"})
            if not p.bot and p.baechu_seeds <= 2:
                p.say("풀숲에 꽃대가 선 들배추가 있다. 씨를 털었다! 밭에 심으면 배추가 된다.", "good")

    def kimchi_guard(self, p):
        return B["kimchi.guard"] if getattr(p, "kimchi_until", 0) > self.t else 1.0

    def kimchi_eat(self, p):
        p.kimchi_until = max(getattr(p, "kimchi_until", 0), self.t) + B["kimchi.days"] * CYCLE
        p.say("아삭하고 시원한 김치. 몸에 겨울 날 힘이 돈다.", "good")

    def _cmd_gimjang(self, p, msg):
        if self.season not in ("가을", "겨울"):
            return p.say("김장은 찬바람 부는 가을·겨울에 한다.")
        if getattr(p, "gimjang_season", -1) == self.season_index():
            return p.say("이번 철 김장은 했다.")
        home = next((s for s in self.structs.values() if s.owner == p.id and (RECIPES.get(s.kind) or {}).get("home")
                     and dist(s.x, s.y, p.x, p.y) <= B["kimchi.home"]), None)
        if home is None:
            return p.say("김장은 내 집 곁에서 한다.")
        batch, salt = int(B["kimchi.batch"]), int(B["kimchi.salt"])
        if p.inv.get("배추", 0) < batch or p.inv.get("소금", 0) < salt or not p.has("토기"):
            return p.say(f"김장하려면 배추 {batch}포기, 소금 {salt}, 토기가 있어야 한다.")
        helpers = [o for o in self.people.values() if o is not p and o.active and not o.downed and o.alive
                   and dist(o.x, o.y, p.x, p.y) <= B["kimchi.range"] and not (o.bot and o.bot.role == "thief")]
        p.take("배추", batch)
        p.take("소금", salt)
        made = batch + int(B["kimchi.helper"]) * len(helpers) + self.jeot_kimchi(p) + self.gcu_kimchi(p)   # 고추 (gochu.py). 젓갈 넣은 김장 (jeotgal.py)
        given = 0
        for o in helpers:
            if o.add("김치", 1) > 0:
                given += 1
            if o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 2
                o.bot.chat_maybe("gimjang", 30)
        kept = made - given
        got = max(0, p.add("김치", kept))
        if got < kept:
            from ..entities import Grave
            g = Grave.bundle(self.nid(), p.x, p.y + 1.2, {"김치": kept - got})
            self.graves[g.id] = g
            self.graves_changed = True
        p.gimjang_season = self.season_index()
        p.gimjang_count = getattr(p, "gimjang_count", 0) + 1
        p.gimjang_kimchi = getattr(p, "gimjang_kimchi", 0) + made
        p.gimjang_helpers = getattr(p, "gimjang_helpers", 0) + len(helpers)
        self.witness(p, lambda o: f"{self.label_for(o, p)}네 집에서 김장을 한다. 빨간 손들이 바쁘다.", p.x, p.y)
        if helpers:
            return p.say(f"이웃 {len(helpers)}명이 거들어 김치 {made}포기를 담갔다! 한 포기씩 나눠 주니 다들 싱글벙글. 남은 {kept}포기는 겨우내 먹자.", "good")
        return p.say(f"혼자 배추를 절이고 버무려 김치 {made}포기를 담갔다. 이웃이 거들면 더 담그고 나눌 수 있다.", "good")
