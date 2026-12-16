"""그네 (일흔셋째 장 "단오 그네").

- 굵은 끈을 큰 나무 가지에 매고 널빤지를 단 **그네**(Struct "그네", place "swing")는 나무(B["swing.tree"] m 안) 곁에만 맨다.
- 그네 곁에서 구르면(swing) B["swing.time"] 초 동안 탄다. 높이 = B["swing.base"] × (0.6~1.0) × (1 + 솜씨×B["swing.skill"]).
  탈수록 솜씨(swing_skill, 최대 10)가 늘어 더 높이 오른다. 가장 높이 오른 것이 swing_best (m).
- 타고 나면 기분이 좋아진다. 여름에 곁(B["swing.crowd"] m)에 구경꾼이 둘 넘으면 **단오놀이**: 모두 기분이 좋아지고 swing_dano 가 는다.
- 기록: swings, swing_best, swing_skill, swing_dano.
"""
from ..config import B
from ..terrain import dist

SWING = "그네"


class SwingSystem:
    COMMANDS = {
        "swing": ("_cmd_swing", True),
    }

    def swing_check_place(self, p):
        if not self.res_near(p.x, p.y, B["swing.tree"], kind="tree"):
            return f"그네는 큰 나무 가지에 맨다. 나무 곁({int(B['swing.tree'])}m 안)으로 가자."
        return None

    def _cmd_swing(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != SWING:
            return p.say("그네 곁에서 탈 수 있다.")
        self._set_action(p, "geune", B["swing.time"], {"id": s.id})
        return True

    def _finish_swing(self, p, a):
        skill = min(10, getattr(p, "swing_skill", 0))
        h = round(B["swing.base"] * (0.6 + 0.4 * self.rng.random()) * (1 + skill * B["swing.skill"]), 1)
        p.swing_skill = min(10, skill + 1)
        p.swings = getattr(p, "swings", 0) + 1
        best = getattr(p, "swing_best", 0)
        p.joy = max(getattr(p, "joy", 0.0), B["yut.joy"])
        crowd = [o for o in self.people.values() if o is not p and o.active and not o.downed and dist(o.x, o.y, p.x, p.y) < B["swing.crowd"]]
        if h > best:
            p.swing_best = h
            p.say(f"발을 힘껏 굴러 하늘 높이 {h}m까지 올랐다! 내 최고 기록이다. 치마폭처럼 바람이 인다.", "good")
        else:
            p.say(f"그네를 굴러 {h}m까지 올랐다. (최고 {best}m) 탈수록 다리에 힘이 붙는다.", "info")
        if self.season == "여름" and len(crowd) >= 2:
            p.swing_dano = getattr(p, "swing_dano", 0) + 1
            for o in crowd:
                o.joy = max(getattr(o, "joy", 0.0), B["yut.joy"])
                if o.bot:
                    o.bot.chat_maybe("swing_watch", 20)
            p.say(f"구경꾼 {len(crowd)}명이 '높다! 더 높이!' 하고 손뼉을 친다. 단오놀이 같다.", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 그네를 높이 탄다.", p.x, p.y)
