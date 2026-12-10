"""공기놀이 (이백쉰다섯째 장 "공기놀이").

- 공깃돌(레시피, 돌 1 → 5): 강가 차돌을 동글동글 갈아 다섯 알.
- 공기놀이(명령 gonggi_play, B["gonggi.time"]초): 앉은자리에서 한다. 지붕 밑에서도, 비 오는 날에도 된다 (비 오는 날 놀거리).
  한 단부터 다섯 단까지, 단마다 B["gonggi.base"] + 솜씨×B["gonggi.per_skill"] (많아야 0.95) 확률로 넘긴다.
  다섯 단을 다 넘기면 꺾기: 손등에 올린 알을 낚아채 잡은 만큼 "년"을 센다.
- 솜씨가 1씩 오른다 (많아야 B["gonggi.skill_cap"]). 넘긴 단만큼 기쁨, 비 오는 날엔 B["gonggi.rain"]배.
  곁(B["gonggi.reach"]m)에 같이 노는 이웃이 있으면 둘 다 기쁨이 더 크다.
- 기록: gonggi_plays, gonggi_best(가장 높은 단), gonggi_years(꺾기로 센 년), gonggi_skill, gonggi_rain.
"""
from ..config import B
from ..terrain import dist

STONES = "공깃돌"


class GonggiSystem:
    COMMANDS = {"gonggi_play": ("_cmd_gonggi_play", True)}

    def _cmd_gonggi_play(self, p, msg):
        if p.inv.get(STONES, 0) < 5:
            return p.say("공깃돌 다섯 알이 있어야 한다. 차돌을 동글게 갈자.")
        if self.dark > 0.75 and not self.fire_at(p.x, p.y, 2.0):
            return p.say("어두워서 공깃돌이 안 보인다. 불 곁에서 하자.")
        self._set_action(p, "gonggi", B["gonggi.time"], {})

    def gonggi_chance(self, p):
        skill = min(int(B["gonggi.skill_cap"]), getattr(p, "gonggi_skill", 0))
        return min(0.95, B["gonggi.base"] + skill * B["gonggi.per_skill"])

    def _finish_gonggi(self, p, a):
        if p.inv.get(STONES, 0) < 5:
            return
        c = self.gonggi_chance(p)
        stage = 0
        while stage < 5 and self.rng.random() < c:
            stage += 1
        years = 0
        if stage == 5:
            years = sum(1 for _ in range(5) if self.rng.random() < c)
        p.gonggi_plays = getattr(p, "gonggi_plays", 0) + 1
        p.gonggi_skill = min(int(B["gonggi.skill_cap"]), getattr(p, "gonggi_skill", 0) + 1)
        best = getattr(p, "gonggi_best", 0)
        if stage > best:
            p.gonggi_best = stage
        p.gonggi_years = getattr(p, "gonggi_years", 0) + years
        rain = self.weather in ("rain", "storm")
        if rain:
            p.gonggi_rain = getattr(p, "gonggi_rain", 0) + 1
        mates = [o for o in self.people.values() if o is not p and o.alive and o.present and not o.downed
                 and dist(o.x, o.y, p.x, p.y) <= B["gonggi.reach"]]
        k = (B["gonggi.rain"] if rain else 1.0) * (1.3 if mates else 1.0)
        joy = B["gonggi.joy"] * (0.3 + 0.7 * stage / 5) * k
        p.joy = max(getattr(p, "joy", 0.0), joy)
        for o in mates:
            o.joy = max(getattr(o, "joy", 0.0), B["gonggi.joy"] * 0.5)
        if stage == 0:
            msg = "한 알 던져 올리다 바닥 알을 못 집었다. 한 단도 못 넘겼다."
        elif stage < 5:
            msg = f"{stage}단까지 넘기다 알을 떨어뜨렸다." + (" 손이 제법 익었다." if stage > best and best else "")
        else:
            msg = f"다섯 단을 다 넘기고 꺾기! 손등에 올린 알을 낚아채 {years}년을 셌다."
        if rain:
            msg += " 비 오는 날 처마 밑 공기놀이가 제일이다."
        if mates:
            msg += " 곁 이웃과 번갈아 하며 깔깔 웃었다."
        p.say(msg, "good" if stage >= 3 else "info")
