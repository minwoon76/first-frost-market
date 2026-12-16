"""방아깨비 (오백예순여덟째 장 "방아깨비").

- 여름·가을 낮, 풀숲(B["bng.grass"]m 안) 에서 방아깨비를 잡는다 (bng_catch). B["bng.cool"]초마다 한 번,
  B["bng.find"] 확률로 잡고, 놓치면 "펄쩍!" 뛰어 달아난다. 잡을수록 손이 빨라진다 (bng.learn).
- 뒷다리를 잡고 들면 방아를 찧듯 꾸벅꾸벅 절한다 (bng_play): B["bng.lo"]~B["bng.hi"]번.
  곁 B["bng.r"]m 아는 이웃은 하루 한 번 함께 웃고 (helped+1), 이웃과 놀면 외로움이 덜하다 (lonely_ease bng.ease).
  놀다 보면 B["bng.flee"] 확률로 손을 빠져나가 풀숲으로 달아난다.
- 닭장 모이로도 준다 (coop.FEEDS): 방아깨비 하나가 모이 B["bng.feed"] 줌 몫.
- 기록: bng_caught, bng_plays, bng_best, bng_laughs.
"""
from ..config import B
from ..terrain import dist

BUG = "방아깨비"


class BangaSystem:
    COMMANDS = {"bng_catch": ("_cmd_bng_catch", True), "bng_play": ("_cmd_bng_play", True)}

    def bng_field(self, p):
        return (not p.bot and self.season in ("여름", "가을") and self.dark < 0.5
                and bool(self.res_near(p.x, p.y, B["bng.grass"], "grass", False)))

    def bng_can(self, p):
        return self.bng_field(p) and self.t - getattr(p, "bng_t", -1e9) >= B["bng.cool"]

    def bng_odds(self, p):
        s = getattr(p, "bng_skill", 0.0)
        return B["bng.find"] + s * (1 - B["bng.find"])

    def _cmd_bng_catch(self, p, msg):
        if self.season not in ("여름", "가을"):
            return p.say("방아깨비는 여름·가을 풀숲에 산다.") or True
        if self.dark >= 0.5:
            return p.say("어두워서 풀빛 방아깨비가 안 보인다. 낮에 찾자.") or True
        if not self.bng_field(p):
            return p.say("방아깨비가 뛰노는 풀숲이 곁에 없다.") or True
        if self.t - getattr(p, "bng_t", -1e9) < B["bng.cool"]:
            return p.say("방아깨비가 놀라 숨었다. 잠깐 기다렸다 살금살금.") or True
        p.bng_t = self.t
        ok = self.rng.random() < self.bng_odds(p)
        s = getattr(p, "bng_skill", 0.0)
        p.bng_skill = s + B["bng.learn"] * (1 - s)
        if not ok:
            return p.say("두 손을 오므려 덮쳤는데… 펄쩍! 방아깨비가 저만치 날아갔다.", "info") or True
        if p.add(BUG, 1) <= 0:
            return p.say("가방이 꽉 찼다.") or True
        p.bng_caught = getattr(p, "bng_caught", 0) + 1
        p.out.append({"k": "got", "m": f"+{BUG}", "item": BUG})
        line = "풀잎 끝에 매달린 길쭉한 방아깨비를 손에 쥐었다."
        if p.bng_caught <= 2:
            line += " 뒷다리를 잡고 들면 방아를 찧듯 꾸벅꾸벅 절한다. 이웃 곁에서 해 보자."
        p.say(line, "good")
        return True

    def bng_mates(self, p):
        day = getattr(p, "bng_day", None)
        if not isinstance(day, dict):
            day = {}
        return [o for o in self.people.values()
                if o.bot and o.alive and o.active and not o.downed and o.id != p.id and o.id in p.known
                and dist(o.x, o.y, p.x, p.y) <= B["bng.r"] and day.get(o.id) != self.day_no]

    def _cmd_bng_play(self, p, msg):
        if not p.inv.get(BUG):
            return p.say("방아깨비가 없다. 여름·가을 낮 풀숲에서 잡자.") or True
        lo, hi = int(B["bng.lo"]), max(int(B["bng.lo"]), int(B["bng.hi"]))
        n = self.rng.randint(lo, hi)
        p.bng_plays = getattr(p, "bng_plays", 0) + 1
        p.bng_best = max(getattr(p, "bng_best", 0), n)
        lines = [f"뒷다리를 쥐고 들었더니 방아깨비가 \"쿵덕, 쿵덕\" {n}번 절을 했다."]
        mates = self.bng_mates(p)
        day = getattr(p, "bng_day", None)
        if not isinstance(day, dict):
            day = {}
        for o in mates:
            day[o.id] = self.day_no
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        p.bng_day = day
        if mates:
            p.bng_laughs = getattr(p, "bng_laughs", 0) + len(mates)
            names = ", ".join(o.name for o in mates[:3])
            lines.append(f"{names}이(가) 배를 잡고 웃는다. \"방아 찧어라, 방아 찧어라!\"")
            self.lonely_ease(p, B["bng.ease"])
        p.joy = max(getattr(p, "joy", 0.0), B["bng.joy"])
        if self.rng.random() < B["bng.flee"]:
            p.take(BUG, 1)
            lines.append("그러다 손가락 틈으로 쏙 빠져 풀숲으로 날아가 버렸다.")
        p.say(" ".join(lines), "good")
        return True

    def bng_feed_k(self, item):
        """닭장 모이 (coop.py): 방아깨비 하나 = 모이 몇 줌."""
        return int(B["bng.feed"]) if item == BUG else 1

    def bng_view(self, p):
        if p.bot:
            return None
        have = int(p.inv.get(BUG, 0))
        field = self.bng_field(p)
        if not have and not field:
            return None
        mates = [[o.id, o.name, round(o.x, 1), round(o.y, 1)] for o in self.bng_mates(p)[:3]] if have else []
        return [1 if field and self.t - getattr(p, "bng_t", -1e9) >= B["bng.cool"] else 0, have, mates]
