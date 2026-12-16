"""족대 천렵 (이백일흔셋째 장 "천렵").

- 족대(레시피: 나뭇가지 2 + 끈 3, 가방에 드는 연장): 여름·가을 낮, 강물 곁(muk_water)에서 물풀 밑을 훑어 뜬다
  (명령 jokdae, B["jok.time"]초). 물고기 B["jok.min"]~B["jok.max"]마리, B["jok.gajae"] 확률로 가재, B["jok.loach"] 확률로 미꾸라지.
- 천렵: 곁(B["jok.pair"]m) 이웃이 B["jok.drive"]초 안에 물을 밟아 고기를 몰아 줬으면 (그 사람도 족대질) 둘 다 B["jok.pair_bonus"]마리 더, 서로 기쁘다 (jok_pairs).
- 물이 불었으면(muk.flood) 못 뜬다. 족대는 B["jok.life"]번 뜨면 해진다.
- 기록: jok_scoops, jok_fish, jok_pairs, jok_made, jok_left.
"""
from ..config import B
from ..terrain import dist

NET = "족대"


class JokdaeSystem:
    COMMANDS = {"jokdae": ("_cmd_jokdae", True)}

    def jok_made(self, p, name):
        if name == NET:
            p.jok_made = getattr(p, "jok_made", 0) + 1

    def jok_open(self):
        return self.season in ("여름", "가을") and self.dark < 0.5 and self.flood < B["muk.flood"]

    def _cmd_jokdae(self, p, msg):
        if not p.has(NET):
            return p.say("족대가 없다. 나뭇가지 둘에 끈을 엮어 만들자.")
        if not self.muk_water(p):
            return p.say("족대는 얕은 강물 곁에서 물풀 밑을 훑어 뜬다. 강가로 가자.")
        if self.season not in ("여름", "가을"):
            return p.say("물이 차다. 천렵은 여름·가을에 하자.")
        if self.flood >= B["muk.flood"]:
            return p.say("물이 불어 족대가 휩쓸린다. 물이 빠지면 뜨자.")
        if self.dark >= 0.5:
            return p.say("어두워 물속이 안 보인다. 낮에 뜨자.")
        p.jok_t = self.t   # 물에 들어가 고기를 모는 중 (곁 사람 몫)
        self._set_action(p, "jokdae", B["jok.time"], {})

    def _finish_jokdae(self, p, a):
        if not self.muk_water(p):
            return
        n = self.rng.randint(int(B["jok.min"]), int(B["jok.max"]))
        pals = [o for o in self.people.values() if o is not p and o.active and dist(o.x, o.y, p.x, p.y) <= B["jok.pair"]
                and self.t - getattr(o, "jok_t", -1e9) <= B["jok.drive"]]
        extra = []
        if pals:
            n += int(B["jok.pair_bonus"])
            p.jok_pairs = getattr(p, "jok_pairs", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["jok.joy"])
            for o in pals:
                o.known.add(p.id)
                p.known.add(o.id)
                o.joy = max(getattr(o, "joy", 0.0), B["jok.joy"])
                if not o.bot:
                    o.out.append({"k": "good", "m": f"{self.label_for(o, p)}의 족대로 고기가 우르르 몰려 들어간다! 천렵이 신난다."})
        got = p.add("물고기", n)
        if self.rng.random() < B["jok.gajae"] and p.add("가재", 1):
            extra.append("가재")
        if self.rng.random() < B["jok.loach"] and p.add("미꾸라지", 1):
            extra.append("미꾸라지")
        p.jok_scoops = getattr(p, "jok_scoops", 0) + 1
        p.jok_fish = getattr(p, "jok_fish", 0) + got
        left = getattr(p, "jok_left", 0) or int(B["jok.life"])
        left -= 1
        worn = left <= 0
        if worn:
            p.take(NET)
            left = 0
        p.jok_left = left
        msg = f"족대를 쭉 밀어 들어 올리니 물고기 {got}마리가 팔딱인다." + (" " + "·".join(extra) + "도 딸려 왔다." if extra else "")
        if pals:
            msg += f" {len(pals)}명이 물을 밟아 몰아 준 덕이다!"
        if worn:
            msg += " 족대 그물이 해져 버렸다."
        p.say(msg, "good")
