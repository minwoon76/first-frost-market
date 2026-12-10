"""널뛰기 (백열여섯째 장 "널뛰기").

- **널**(장작 4, 마른풀 2, 돌도끼): 짚단 받침 위에 긴 널빤지를 걸친 놀이판. 땅에 놓는다 (place "neol").
- 널 곁(B["neol.reach"]m)에서 B["neol.call"]m 안 사람과 (이웃이면 맞은편에 올라선다) 널뛰기(neol_jump{id}): B["neol.time"]초 동안 번갈아 구른다.
  - 둘 다 몸이 B["neol.warm"]만큼 따뜻해진다 (겨울엔 B["neol.winter"]배). 기쁨 B["neol.joy"].
  - 높이 솟을 때 담 너머 B["neol.sight"]m를 본다: 가장 가까운 사나운 짐승(호랑이·곰·멧돼지·늑대)과 쪽을 알려 준다.
  - 높이(m)는 rng + 손맛(neol_skill, 최대 5). 겨울(설)엔 마을 사람이 구경하면 더 신난다.
- 한 사람과 B["neol.rest"]초에 한 판.
- 기록: neol_plays, neol_best(가장 높이 솟은 m, 소수 한 자리), neol_spots(널 위에서 짐승을 본 횟수), neol_winter.
"""
from ..config import B
from ..terrain import dist
from .tower import direction

NEOL = "널"


class NeolSystem:
    COMMANDS = {
        "neol_jump": ("_cmd_neol_jump", True),
    }

    def neol_board(self, p):
        best, bd = None, B["neol.reach"]
        for s in self.structs.values():
            if s.kind == NEOL:
                d = dist(p.x, p.y, s.x, s.y)
                if d <= bd:
                    best, bd = s, d
        return best

    def _cmd_neol_jump(self, p, msg):
        s = self.neol_board(p)
        if not s:
            return p.say("널 곁에 서야 한다.")
        o = self._person_near(p, msg.get("id"), B["neol.call"])
        if not o or o is p or o.downed or not o.alive:
            return p.say("널 맞은편에 올라설 사람이 있어야 한다.")
        if o.bot and o.bot.role == "thief":
            return p.say("저 사람은 널 대신 내 보따리를 노린다.")
        rest = getattr(p, "neol_rest", None) or {}
        if self.t < rest.get(str(o.id), 0):
            return p.say("숨이 차다. 조금 쉬었다 또 뛰자.")
        if o.bot:   # 이웃이 널 맞은편 끝으로 올라선다
            side = 1 if p.x <= s.x else -1
            o.x, o.y = s.x + side * B["neol.reach"] * 0.6, s.y
        elif dist(o.x, o.y, s.x, s.y) > B["neol.reach"] * 2:
            return p.say("맞은편 사람이 널 곁으로 와야 한다.")
        self._set_action(p, "neol", B["neol.time"], {"sid": s.id, "oid": o.id})

    def neol_lookout(self, s):
        """널 위에서 본 가장 가까운 사나운 짐승: (이름, 거리, 쪽) 또는 None"""
        best = None
        for tg in getattr(self, "tigers", {}).values():
            if getattr(tg, "state", "") == "waking":
                continue
            d = dist(tg.x, tg.y, s.x, s.y)
            if d < B["neol.sight"] and (not best or d < best[1]):
                best = ("호랑이", d, direction(tg.x - s.x, tg.y - s.y))
        names = {"bear": "곰", "boar": "멧돼지", "wolf": "늑대"}
        for a in self.animals.values():
            k = names.get(a.kind)
            if not k:
                continue
            d = dist(a.x, a.y, s.x, s.y)
            if d < B["neol.sight"] and (not best or d < best[1]):
                best = (k, d, direction(a.x - s.x, a.y - s.y))
        return best

    def _finish_neol(self, p, a):
        s, o = self.structs.get(a.get("sid")), self.people.get(a.get("oid"))
        if not s or not o or not o.alive or o.downed or dist(o.x, o.y, s.x, s.y) > B["neol.reach"] * 3:
            return p.say("맞은편 사람이 내려가 버렸다.")
        winter = self.season == "겨울"
        skill = min(5, getattr(p, "neol_skill", 0))
        h = round(0.6 + self.rng.random() * 1.2 + skill * B["neol.skill"], 1)
        warm = B["neol.warm"] * (B["neol.winter"] if winter else 1.0)
        for q in (p, o):
            q.warmth = min(100.0, q.warmth + warm)
            q.joy = max(getattr(q, "joy", 0.0), B["neol.joy"])
        rest = {k: v for k, v in (getattr(p, "neol_rest", None) or {}).items() if v > self.t}
        rest[str(o.id)] = self.t + B["neol.rest"]
        p.neol_rest = rest
        p.neol_plays = getattr(p, "neol_plays", 0) + 1
        p.neol_skill = min(5, skill + 1)
        p.neol_best = max(getattr(p, "neol_best", 0.0), h)
        if winter:
            p.neol_winter = getattr(p, "neol_winter", 0) + 1
        who = self.label_for(p, o)
        seen = self.neol_lookout(s)
        if seen:
            p.neol_spots = getattr(p, "neol_spots", 0) + 1
            look = f" 솟구친 순간 담 너머로 {seen[0]}이(가) 보였다! ({seen[2]}쪽 {int(seen[1])}m)"
        else:
            look = " 솟구친 순간 멀리까지 내다봤다. 사나운 짐승은 안 보인다."
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            o.bot.line("neol")
        else:
            o.out.append({"k": "good", "m": f"{self.label_for(o, p)}과(와) 널을 뛰었다. 몸이 후끈하다!"})
        self.broadcast("", "fx", s.x, s.y, 60, fx="neol", x=s.x, y=s.y, h=h)
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) {self.label_for(w, o)}과(와) 널을 뛴다. 쿵덕 쿵덕!", p.x, p.y)
        return p.say(f"쿵! 덕! {who}과(와) 번갈아 널을 굴렀다. {h}m 솟았다." + (" 찬 몸이 후끈 달아오른다." if winter else " 땀이 송송 난다.") + look, "good")
