"""팽이치기 (백일흔다섯째 장 "팽이").

- **팽이**(장작 1, 돌날로 깎음)와 **팽이채**(나뭇가지 1, 끈 1)가 있으면 겨울 얼음 위에서 팽이를 친다
  (얼어붙은 강 곁 muk_water, 또는 빙판 icy). 해가 떠 있어야 한다. 기운 B["paengi.stamina"].
- 팽이치기(paengi_spin, B["paengi.time"]초): 돈 시간 = 평균 B["paengi.base"] + 솜씨×B["paengi.per_skill"]초 (흔들림 B["paengi.spread"]).
  솜씨는 칠 때마다 1씩, 많아야 B["paengi.skill_cap"]. 채를 휘두르니 몸이 달아오른다: 돈 초×B["paengi.warm"] 체온 (많아야 B["paengi.warm_max"]).
- 곁(B["paengi.reach"]m)에 팽이를 가진 이웃(주민)이 있으면 **팽이 싸움**: 이웃도 돌려 오래 도는 쪽이 이긴다. 이기면 기쁨이 크다 (paengi_wins).
- 다 친 뒤에도 팽이는 얼음 위에서 남은 시간만큼 돈다 (self._spins, 저장 안 함, 스냅샷 "pg").
- 칠 때마다 B["paengi.wear"] 확률로 팽이채 끈이 끊어진다.
- 기록: paengi_spins, paengi_best(가장 오래 돈 초), paengi_skill, paengi_wins, paengi_fights.
"""
from ..config import B
from ..terrain import dist

TOP = "팽이"
WHIP = "팽이채"


class PaengiSystem:
    COMMANDS = {
        "paengi_spin": ("_cmd_paengi_spin", True),
    }

    def paengi_ice(self, p):
        return self.season == "겨울" and (self.muk_water(p) or self.icy())

    def _cmd_paengi_spin(self, p, msg):
        if not p.has(TOP) or not p.has(WHIP):
            return p.say("팽이와 팽이채가 있어야 친다. 장작을 깎아 팽이를, 가지에 끈을 매 채를 만들자.")
        if not self.paengi_ice(p):
            return p.say("팽이는 매끈한 얼음 위에서 잘 돈다. 겨울에 언 강가나 빙판으로 가자.")
        if self.dark > 0.6:
            return p.say("어두워서 팽이가 안 보인다. 해 뜨면 치자.")
        if p.stamina < B["paengi.stamina"]:
            return p.say("팔이 무거워 채가 안 올라간다. 좀 쉬었다 치자.")
        self._set_action(p, "paengi", B["paengi.time"], {})

    def _paengi_roll(self, skill):
        mean = B["paengi.base"] + skill * B["paengi.per_skill"]
        return max(0.0, self.rng.gauss(mean, B["paengi.spread"]))

    def _finish_paengi(self, p, a):
        if not p.has(TOP) or not p.has(WHIP):
            return
        skill = min(int(B["paengi.skill_cap"]), getattr(p, "paengi_skill", 0))
        secs = self._paengi_roll(skill)
        best = getattr(p, "paengi_best", 0)
        p.paengi_skill = min(int(B["paengi.skill_cap"]), skill + 1)
        p.paengi_spins = getattr(p, "paengi_spins", 0) + 1
        p.stamina = max(0.0, p.stamina - B["paengi.stamina"])
        p.warmth = min(100.0, p.warmth + min(B["paengi.warm_max"], secs * B["paengi.warm"]))
        p.joy = max(getattr(p, "joy", 0.0), B["paengi.joy"] * (1.5 if secs > best else 1.0))
        if secs > best:
            p.paengi_best = int(secs)
        if not hasattr(self, "_spins"):
            self._spins = {}
        self._spins[p.id] = [p.x + 0.8, p.y + 0.6, self.t + secs]
        if secs < 3:
            msg = "채를 휘둘렀는데 팽이가 비틀비틀 쓰러졌다. 다시 감아 치자."
        elif secs > best and best > 0:
            msg = f"팽이가 {int(secs)}초나 돌았다! 내 기록({best}초)을 넘었다. 얼음 위에서 윙윙 운다."
        else:
            msg = f"찰싹찰싹! 팽이가 {int(secs)}초 돌았다." + (" 채질이 아직 서툴다." if secs < 10 else " 얼음 위에서 꼿꼿이 선다.")
        if self.season == "겨울" and secs >= 6:
            msg += " 채를 휘두르니 몸이 후끈하다."
        rival = None
        for o in self.people.values():
            if o is not p and o.alive and o.present and not o.downed and o.has(TOP) and dist(o.x, o.y, p.x, p.y) <= B["paengi.reach"]:
                rival = o
                break
        if rival and secs >= 3:
            rs = self._paengi_roll(min(int(B["paengi.skill_cap"]), getattr(rival, "paengi_skill", 3)))
            self._spins[rival.id] = [rival.x + 0.8, rival.y + 0.6, self.t + rs]
            p.paengi_fights = getattr(p, "paengi_fights", 0) + 1
            name = self.label_for(p, rival)
            if secs > rs:
                p.paengi_wins = getattr(p, "paengi_wins", 0) + 1
                p.joy = max(p.joy, B["paengi.joy"] * 2)
                msg += f" {name}의 팽이와 부딪쳐 싸움! {name}의 팽이가 먼저 쓰러졌다. 이겼다!"
            else:
                msg += f" {name}의 팽이와 부딪쳐 싸움! 내 팽이가 먼저 쓰러졌다. 아깝다."
            rival.joy = max(getattr(rival, "joy", 0.0), B["paengi.joy"])
            if rival.bot:
                rival.bot.later(0.8, lambda: self.command(rival, {"t": "chat", "m": self.rng.choice(["한 판 더 해요!", "내 팽이가 더 꼿꼿한데!", "찰싹찰싹, 윙윙~"])}))
        if self.rng.random() < B["paengi.wear"]:
            p.take(WHIP, 1)
            p.paengi_broken = getattr(p, "paengi_broken", 0) + 1
            msg += " 아차, 팽이채 끈이 끊어졌다."
        p.say(msg, "good" if secs >= 3 else "info")
        if secs >= 8:
            self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 얼음 위에서 팽이를 친다. 찰싹, 윙윙.", p.x, p.y)

    def paengi_view(self, vx, vy):
        sp = getattr(self, "_spins", {})
        for k in [k for k, v in sp.items() if v[2] < self.t]:
            del sp[k]
        out = [[round(v[0], 1), round(v[1], 1), round(v[2] - self.t, 1)] for v in sp.values()
               if vx is None or (abs(v[0] - vx) < 90 and abs(v[1] - vy) < 90)]
        out += [[round(p.x + 0.8, 1), round(p.y + 0.6, 1), 30.0] for p in self.people.values()
                if p.action and p.action.get("kind") == "paengi" and p.alive and (vx is None or (abs(p.x - vx) < 90 and abs(p.y - vy) < 90))]
        return out
