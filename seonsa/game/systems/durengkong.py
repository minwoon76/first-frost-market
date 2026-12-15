"""논두렁 콩 (칠백쉰넷째 장 "두렁콩").

- 늦봄~초여름(봄 B["drk.spring"]일째부터, 여름 B["drk.summer"]일째까지), 내 논 곁(B["drk.reach"]m)에서 논두렁에 콩을 심는다
  (drk_plant{id}): 막대로 구멍을 내고 한 구멍에 콩 세 알 — "하나는 새, 하나는 벌레, 하나는 사람 몫".
  콩 B["drk.seeds"]알을 쓴다 → 논 짐 "두렁콩" = 심은 날. 논 자리를 안 쓰고 두렁에서 따로 자란다.
- 심은 지 B["drk.root"]일이 넘으면 콩 뿌리가 두렁 흙을 꽉 붙든다: 큰물에 트인 물꼬로 벼가 쓸려 갈 때
  B["drk.hold"] 확률로 두렁이 버텨 벼가 산다 (farming.paddy_flood → drk_hold).
- 거두기 (drk_take{id}): 가을, 심은 지 B["drk.days"]일 넘으면 콩 B["drk.yield"]알. 두렁은 비워진다.
- 기록: drk_plants, drk_takes, drk_saved(두렁이 버틴 번).
"""
from ..config import B
from ..terrain import dist

KEY = "두렁콩"
PADDY = "논"


class DurengkongSystem:
    COMMANDS = {"drk_plant": ("_cmd_drk_plant", True), "drk_take": ("_cmd_drk_take", True)}

    def drk_age(self, s):
        d = s.inv.get(KEY)
        return None if d is None else self.day_no - int(d)

    def drk_season_ok(self):
        sd = self.season_day()[0]
        return (self.season == "봄" and sd >= int(B["drk.spring"])) or (self.season == "여름" and sd <= int(B["drk.summer"]))

    def drk_ripe(self, s):
        a = self.drk_age(s)
        return a is not None and self.season == "가을" and a >= int(B["drk.days"])

    def drk_hold(self, s):
        """큰물: 뿌리 내린 두렁콩이 두렁을 붙들면 True (벼가 산다)."""
        a = self.drk_age(s)
        if a is None or a < int(B["drk.root"]) or self.rng.random() >= B["drk.hold"]:
            return False
        o = self.people.get(s.owner)
        if o:
            o.drk_saved = getattr(o, "drk_saved", 0) + 1
            if o.active:
                o.out.append({"k": "good", "m": "큰물이 논으로 밀려들었지만, 두렁콩 뿌리가 논두렁 흙을 꽉 붙들어 두렁이 버텼다. 벼가 살았다!"})
        return True

    def _drk_paddy(self, p, sid=None):
        best = None
        for s in self.structs.values():
            if s.kind != PADDY or (sid is not None and s.id != sid) or not self.may_use(p, s):
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if d <= B["drk.reach"] and (best is None or d < best[0]):
                best = (d, s)
        return best[1] if best else None

    def _cmd_drk_plant(self, p, msg):
        s = self._drk_paddy(p, msg.get("id"))
        if s is None:
            return p.say("내 논 곁으로 가자. 논두렁에 콩을 심는다.") or True
        if s.inv.get(KEY) is not None:
            return p.say("이 논 두렁엔 벌써 콩을 심었다.") or True
        if not self.drk_season_ok():
            return p.say("두렁콩은 늦봄에서 초여름 사이, 모낼 무렵에 심는다.") or True
        need = int(B["drk.seeds"])
        if p.inv.get("콩", 0) < need:
            return p.say(f"콩이 {need}알은 있어야 두렁을 따라 심는다.") or True
        p.take("콩", need)
        s.inv[KEY] = self.day_no
        self.structs_changed = True
        p.drk_plants = getattr(p, "drk_plants", 0) + 1
        p.say("막대로 논두렁을 콕콕 찔러 구멍마다 콩 세 알씩 넣었다. 하나는 새, 하나는 벌레, 하나는 사람 몫. 뿌리가 내리면 두렁 흙도 붙들어 준다.", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 논두렁에 콩을 심는다.", p.x, p.y)
        return True

    def _cmd_drk_take(self, p, msg):
        s = self._drk_paddy(p, msg.get("id"))
        if s is None or s.inv.get(KEY) is None:
            return p.say("거둘 두렁콩이 없다.") or True
        if not self.drk_ripe(s):
            return p.say("두렁콩이 아직 덜 여물었다. 가을에 꼬투리가 누렇게 마르면 거두자.") or True
        s.inv.pop(KEY, None)
        self.structs_changed = True
        got = p.add("콩", int(B["drk.yield"]))
        p.drk_takes = getattr(p, "drk_takes", 0) + 1
        p.say(f"논두렁을 따라 누렇게 마른 콩대를 뽑아 털었다. 콩 {got}알! 논 자리 하나 안 쓰고 얻은 덤이다.", "good")
        return True

    def drk_view(self, p):
        """[곁 내 논 id 또는 0, 할 일 0없음/1심기/2거두기, [[논 x, y, 자란 날(없으면 -1), 여묾 1/0]…(40m 안 내 논)]] 또는 None."""
        if p.bot:
            return None
        mine = [s for s in self.structs.values() if s.kind == PADDY and s.owner == p.id and dist(s.x, s.y, p.x, p.y) <= 40]
        if not mine:
            return None
        s = self._drk_paddy(p)
        near, act = 0, 0
        if s is not None:
            if s.inv.get(KEY) is None and self.drk_season_ok() and p.inv.get("콩", 0) >= int(B["drk.seeds"]):
                near, act = s.id, 1
            elif self.drk_ripe(s):
                near, act = s.id, 2
        return [near, act, [[q.x, q.y, -1 if self.drk_age(q) is None else self.drk_age(q), 1 if self.drk_ripe(q) else 0] for q in mine]]
