"""대동제 (백째 장 "대동제").

- 마을 사람이 마을 한가운데(깃발 B["daedong.reach"]m 안)에서 먹을거리 B["daedong.food"]개를 내놓고(가방 먼저, 모자라면 곁의 내 창고)
  **대동제**(daedong)를 연다. 철마다 한 번 (p.daedong_season).
- 곁(B["daedong.range"]m)의 마을 사람이 모두 모여 기분이 좋아지고, B["daedong.days"]일 동안 일손이 가볍다
  (채집 시간 × B["daedong.speed"], gathering → daedong_speed). 막걸리가 있으면 하나 더 내놓아 그 날 수가 1.5배.
- 소문이 나서 B["daedong.fame"]m 안 마을 없는 주민은 B["daedong.join"] 확률로 마을에 들어온다.
- 기록: daedong_count(연 수), daedong_best(가장 많이 모인 사람 수), daedong_joins(들어온 주민), daedong_until.
"""
from ..config import B
from ..terrain import dist, CYCLE
from .jade import FOODS

SEASON_KEY = ("여름", "가을", "겨울", "봄")


class DaedongSystem:
    COMMANDS = {
        "daedong": ("_cmd_daedong", True),
    }

    def daedong_speed(self, p):
        return B["daedong.speed"] if getattr(p, "daedong_until", 0) > self.t else 1.0

    def season_index(self):
        return (self.day_no - 1) // int(B["time.season_days"])

    def _daedong_food(self, p):
        """가방과 곁의 내 창고에서 먹을거리를 센다: [(곳, 이름, 수)]"""
        out = [(None, f, p.inv[f]) for f in FOODS if p.inv.get(f)]
        for s in self.structs.values():
            if s.kind == "창고" and s.owner == p.id and dist(s.x, s.y, p.x, p.y) < 15:
                out += [(s, f, s.inv[f]) for f in FOODS if s.inv.get(f)]
        return out

    def _cmd_daedong(self, p, msg):
        v = self.villages.get(getattr(p, "village", None))
        if not v:
            return p.say("대동제는 마을 사람이 연다. 마을에 들거나 깃발을 세우자.")
        if dist(p.x, p.y, v["x"], v["y"]) > B["daedong.reach"]:
            return p.say(f"마을 한가운데(깃발 {int(B['daedong.reach'])}m 안)에서 연다.")
        if getattr(p, "daedong_season", -1) == self.season_index():
            return p.say("이번 철 대동제는 이미 열었다. 다음 철에 또 열자.")
        if self.dark > 0.5:
            return p.say("잔치는 해 있을 때 열자.")
        need = int(B["daedong.food"])
        have = self._daedong_food(p)
        if sum(n for _, _, n in have) < need:
            return p.say(f"먹을거리 {need}개가 있어야 마을 잔치를 연다 (가방·곁의 창고).")
        left = need
        for src, f, n in have:
            k = min(n, left)
            if src is None:
                p.take(f, k)
            else:
                src.inv[f] -= k
                if src.inv[f] <= 0:
                    del src.inv[f]
                self.structs_changed = True
            left -= k
            if left <= 0:
                break
        days = B["daedong.days"]
        sul = ""
        if p.inv.get("막걸리"):
            p.take("막걸리", 1)
            days *= 1.5
            sul = " 막걸리 독도 열었다."
        p.daedong_season = self.season_index()
        crowd = [o for o in self.people.values() if o.active and not o.downed and getattr(o, "village", None) == v["id"] and dist(o.x, o.y, p.x, p.y) < B["daedong.range"]]
        if p not in crowd:
            crowd.append(p)
        for o in crowd:
            o.joy = max(getattr(o, "joy", 0.0), B["yut.joy"])
            o.daedong_until = max(getattr(o, "daedong_until", 0.0), self.t) + days * CYCLE
            if o.bot and o is not p:
                o.bot.chat_maybe("daedong", 20)
        joins = 0
        for o in self.people.values():
            if o.bot and o.active and not getattr(o, "village", None) and o.bot.role != "thief" and dist(o.x, o.y, v["x"], v["y"]) < B["daedong.fame"]:
                if self.rng.random() < B["daedong.join"]:
                    v["members"].add(o.id)
                    o.village = v["id"]
                    joins += 1
        p.daedong_count = getattr(p, "daedong_count", 0) + 1
        p.daedong_best = max(getattr(p, "daedong_best", 0), len(crowd))
        p.daedong_joins = getattr(p, "daedong_joins", 0) + joins
        jn = f" 소문을 듣고 {joins}명이 마을에 들어왔다!" if joins else ""
        p.say(f"'{v['name']}' 대동제! 먹을거리 {need}개를 펼치자 {len(crowd)}명이 모여 먹고 춤춘다.{sul} 며칠 동안 다들 일손이 가볍다.{jn}", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) '{v['name']}' 대동제를 열었다.", p.x, p.y)
        return True
