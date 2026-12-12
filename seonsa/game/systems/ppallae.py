"""빨래터 (이백여든넷째 장 "빨래터").

- 강물이 얼지 않은 철, 해 있고 비 안 올 때 강가(B["pr.water"]m 안 물)에서 빨래한다 (명령 ppallae, 행동 B["pr.time"]초).
  **빨래방망이**(나뭇가지 2)가 있으면 탕탕 두들겨 ×B["pr.bat"]배 빨리 끝난다. 잿물이 있으면 1 써서 때가 쏙 빠진다 (뽀송한 동안 ×B["pr.lye"]배).
- 다 빨면 B["pr.fresh"]초 동안 옷이 뽀송하다 (p.fresh_until): 진드기가 ×B["pr.tick"]배로만 붙고(jindeugi), 기분이 좋다.
- **빨래터 수다**: 곁(B["pr.r"]m)의 깨어 있는 이웃과 방망이질하며 이야기를 나눈다.
  서로 모르는 만드는 법(knows) 하나씩을 귀동냥으로 배운다 (pr_learned). 배울 게 없어도 웃음꽃 (pr_gossip).
- 기록: pr_washes, pr_gossip, pr_learned.
"""
from ..config import B, RECIPES
from ..terrain import WATER, dist

BAT = "빨래방망이"
LYE = "잿물"


class PpallaeSystem:
    COMMANDS = {"ppallae": ("_cmd_ppallae", True)}

    def fresh(self, p):
        return self.t < getattr(p, "fresh_until", 0.0)

    def pr_tick(self, p):
        return B["pr.tick"] if self.fresh(p) else 1.0

    def pr_at_water(self, x, y):
        r = B["pr.water"]
        return any(self.cell(x + dx, y + dy) == WATER for dx, dy in ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r), (r * 0.7, r * 0.7), (-r * 0.7, r * 0.7), (r * 0.7, -r * 0.7), (-r * 0.7, -r * 0.7)))

    def _cmd_ppallae(self, p, msg):
        if not self.pr_at_water(p.x, p.y):
            return p.say("빨래는 강가에서 한다. 물가로 가자.")
        if self.river_frozen:
            return p.say("강이 꽁꽁 얼었다. 날이 풀리면 빨자.")
        if self.dark > 0.6:
            return p.say("어두워서 때가 안 보인다. 해 뜨면 빨자.")
        if self.weather in ("rain", "storm"):
            return p.say("비가 와서 빨아도 안 마른다. 그치면 빨자.")
        dur = B["pr.time"] * (B["pr.bat"] if p.inv.get(BAT) else 1.0)
        self._set_action(p, "ppallae", dur, {})
        return True

    def _pr_learn(self, a, b):
        """b가 아는 만드는 법 하나를 a가 귀동냥으로 배운다."""
        pool = sorted(k for k in getattr(b, "knows", ()) if k in RECIPES and k not in a.knows)
        if not pool:
            return None
        k = self.rng.choice(pool)
        a.knows.add(k)
        a.pr_learned = getattr(a, "pr_learned", 0) + 1
        return k

    def _finish_ppallae(self, p, a):
        lye = bool(p.inv.get(LYE)) and p.take(LYE)
        p.fresh_until = self.t + B["pr.fresh"] * (B["pr.lye"] if lye else 1.0)
        p.pr_washes = getattr(p, "pr_washes", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["pr.joy"])
        bat = " 방망이로 탕탕 두들기니 금세다." if p.inv.get(BAT) else ""
        msg = f"강물에 옷을 헹구고 돌 위에서 주물러 짜서 덤불에 널었다.{bat}" + (" 잿물에 담갔더니 땟국이 쏙 빠졌다." if lye else "") + " 옷이 뽀송하다!"
        mates = [o for o in self.people.values() if o is not p and o.alive and o.present and not o.downed
                 and not (o.action and o.action.get("kind") == "sleep") and dist(o.x, o.y, p.x, p.y) <= B["pr.r"]]
        if mates:
            p.pr_gossip = getattr(p, "pr_gossip", 0) + 1
            heard = []
            for o in mates:
                o.joy = max(getattr(o, "joy", 0.0), B["pr.joy"])
                o.known.add(p.id)
                p.known.add(o.id)
                k = self._pr_learn(p, o)
                if k:
                    heard.append(f"{self.label_for(p, o)}에게서 {k} 만드는 법")
                k2 = self._pr_learn(o, p)
                if not o.bot:
                    o.out.append({"k": "good", "m": f"빨래터에서 {self.label_for(o, p)}과(와) 방망이질하며 수다를 떨었다." + (f" {k2} 만드는 법을 귀동냥했다!" if k2 else "")})
            msg += " 곁의 이웃과 방망이질하며 수다꽃이 피었다." + (" " + ", ".join(heard) + "을(를) 귀동냥했다!" if heard else "")
        p.say(msg, "good")
