"""손그림자 놀이 (사백아흔여덟째 장 "그림자").

- 어두울 때(어둠 ≥ B["sw.dark"]) 타는 불 곁에서 손으로 그림자를 만든다 (sw_play{i}). 불빛 곁(B["sw.r"]m)에 구경꾼이 있어야 재미있다.
- 그림자 다섯: 토끼·개·새·여우·호랑이. 뒤로 갈수록 어렵다 (SHAPES 의 난이도). 솜씨(sw_skill)가 오를수록 잘 된다.
  - 잘 되면 구경꾼이 맞히며 웃는다: 나는 기쁨, 구경꾼(사람)은 외로움이 덜고, 주민과 조금 가까워진다 (하루 주민마다 한 번).
  - 안 되면 "그게 뭐야? 문어?" 하고 웃는다. 솜씨가 조금 오른다.
- 커다란 호랑이 그림자가 잘 되면, 어둠 속을 맴돌던 진짜 호랑이가 B["sw.scare"] 확률로 움찔해 물러난다 (B["sw.scare_r"]m 안).
- 한 판 뒤 B["sw.rest"]초 쉰다.
- 기록: sw_plays, sw_hits, sw_skill, sw_tiger(호랑이 그림자로 쫓은 수), sw_day{봇: 날}.
"""
from ..config import B
from ..terrain import dist

SHAPES = (("토끼", 0.0, "두 귀가 쫑긋! \"토끼다!\""), ("개", 0.15, "입을 벌렸다 닫으니 \"멍멍이네!\""),
          ("새", 0.3, "엄지를 걸고 손가락을 퍼덕이니 \"새가 날아간다!\""), ("여우", 0.45, "뾰족한 주둥이에 \"여우다, 여우!\""),
          ("호랑이", 0.6, "두 손을 겹쳐 커다란 아가리를 벌리니 \"으악, 호랑이다!\" 다들 깔깔 웃는다"))


class GeurimjaSystem:
    COMMANDS = {"sw_play": ("_cmd_sw_play", True)}

    def _sw_fire(self, p):
        return self.fire_at(p.x, p.y, 0.0)

    def _sw_watchers(self, p, f):
        return [o for o in self.people.values() if o is not p and o.alive and o.present and not o.downed
                and dist(o.x, o.y, f.x, f.y) <= B["sw.r"]]

    def sw_ready(self, p):
        """그림자 놀이를 할 수 있으면 구경꾼 수, 아니면 0."""
        if self.dark < B["sw.dark"] or getattr(p, "sw_rest_until", 0.0) > self.t or p.downed:
            return 0
        f = self._sw_fire(p)
        if not f:
            return 0
        return len(self._sw_watchers(p, f))

    def sw_odds(self, p, i):
        sk = getattr(p, "sw_skill", 0.0)
        return max(0.05, min(0.95, B["sw.base"] - SHAPES[i][1] + sk * B["sw.learn_k"]))

    def _cmd_sw_play(self, p, msg):
        try:
            i = int(msg.get("i"))
        except (TypeError, ValueError):
            return p.say("무슨 그림자를 만들까?")
        if i < 0 or i >= len(SHAPES):
            return p.say("무슨 그림자를 만들까?")
        if self.dark < B["sw.dark"]:
            return p.say("아직 밝아서 그림자가 흐리다. 해가 지면 하자.")
        if getattr(p, "sw_rest_until", 0.0) > self.t:
            return p.say("손이 저리다. 조금 쉬었다 하자.")
        f = self._sw_fire(p)
        if not f:
            return p.say("불빛이 있어야 그림자가 생긴다.")
        ws = self._sw_watchers(p, f)
        if not ws:
            return p.say("보는 사람이 없으니 심심하다.")
        p.sw_rest_until = self.t + B["sw.rest"]
        p.sw_plays = getattr(p, "sw_plays", 0) + 1
        name, _, line = SHAPES[i]
        if self.rng.random() >= self.sw_odds(p, i):
            p.sw_skill = min(1.0, getattr(p, "sw_skill", 0.0) + B["sw.learn"])
            p.say(f"{name} 그림자를 만들려는데 손가락이 꼬였다. \"그게 뭐야? 문어?\" 다들 웃는다.", "info")
            return True
        p.sw_hits = getattr(p, "sw_hits", 0) + 1
        p.sw_skill = min(1.0, getattr(p, "sw_skill", 0.0) + B["sw.learn"] * 0.5)
        p.joy = max(getattr(p, "joy", 0.0), B["sw.joy"])
        days = dict(getattr(p, "sw_day", None) or {})
        for o in ws:
            if o.bot and isinstance(getattr(o.bot, "helped", None), dict) and days.get(str(o.id)) != self.day_no:
                days[str(o.id)] = self.day_no
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            elif not o.bot:
                o.joy = max(getattr(o, "joy", 0.0), B["sw.joy"] * 0.5)
                if hasattr(self, "lonely_ease"):
                    self.lonely_ease(o, B["sw.lonely"])
        p.sw_day = days
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["sw.lonely"])
        p.say(f"불빛에 {name} 그림자가 일렁인다. {line} (구경 {len(ws)}명)", "good")
        if name == "호랑이":
            for tg in list(getattr(self, "tigers", {}).values()):
                if tg.state in ("trapped", "flee", "sleep", "waking"):
                    continue
                if dist(tg.x, tg.y, f.x, f.y) <= B["sw.scare_r"] and self.rng.random() < B["sw.scare"]:
                    self._tiger_flee(tg, p, 40.0)
                    p.sw_tiger = getattr(p, "sw_tiger", 0) + 1
                    self.broadcast("어둠 속에서 무언가 움찔하더니 덤불을 헤치고 물러났다. 커다란 호랑이 그림자에 진짜 호랑이가 놀랐나 보다!", "good", f.x, f.y, 30)
        return True
