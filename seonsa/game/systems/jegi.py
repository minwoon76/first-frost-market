"""제기차기 (백쉰넷째 장 "제기차기").

- **제기**(한지 1, 조가비 1): 조가비를 한지로 싸고 술을 오려 낸다. 가방에 있으면 어디서든 찰 수 있다.
- 집 밖, 비·눈보라가 아니고 해가 떠 있을 때 제기차기(jegi_kick, B["jegi.time"]초). 기운 B["jegi.stamina"]을 쓴다.
- 찬 횟수는 솜씨(jegi_skill, 찰 때마다 1씩, 많아야 B["jegi.skill_cap"])에 달렸다:
  평균 B["jegi.base"] + 솜씨×B["jegi.per_skill"], 흔들림 B["jegi.spread"].
- 몸이 달아오른다: 찬 횟수×B["jegi.warm"] 체온 (많아야 B["jegi.warm_max"], 겨울엔 B["jegi.winter"]배). 기쁨 B["jegi.joy"]초.
- 제 기록(jegi_best)을 넘으면 기쁨이 더 크다. B["jegi.cheer"]번 넘게 차면 곁(B["jegi.reach"]m) 이웃이 손뼉을 치며 같이 기뻐한다.
- 찰 때마다 B["jegi.wear"] 확률로 술이 다 빠져 제기가 망가진다.
- 기록: jegi_kicks, jegi_best, jegi_skill, jegi_cheers(이웃이 손뼉 친 번), jegi_total(찬 횟수 합).
"""
from ..config import B
from ..terrain import dist

JEGI = "제기"


class JegiSystem:
    COMMANDS = {
        "jegi_kick": ("_cmd_jegi_kick", True),
    }

    def _cmd_jegi_kick(self, p, msg):
        if not p.inv.get(JEGI):
            return p.say("찰 제기가 없다. 한지로 조가비를 싸서 제기를 만들자.")
        if self.in_shelter(p.x, p.y):
            return p.say("지붕 밑에선 제기가 천장에 걸린다. 마당으로 나가자.")
        if self.dark > 0.6:
            return p.say("어두워서 제기가 안 보인다. 해 뜨면 차자.")
        if self.weather in ("rain", "storm"):
            return p.say("비가 와서 한지 제기가 젖겠다. 그치면 차자.")
        if p.stamina < B["jegi.stamina"]:
            return p.say("숨이 차서 발이 안 올라간다. 좀 쉬었다 차자.")
        self._set_action(p, "jegi", B["jegi.time"], {})

    def _finish_jegi(self, p, a):
        if not p.inv.get(JEGI):
            return
        skill = min(int(B["jegi.skill_cap"]), getattr(p, "jegi_skill", 0))
        mean = B["jegi.base"] + skill * B["jegi.per_skill"]
        n = max(0, int(round(self.rng.gauss(mean, B["jegi.spread"] + skill * 0.1))))
        best = getattr(p, "jegi_best", 0)
        p.jegi_skill = min(int(B["jegi.skill_cap"]), skill + 1)
        p.jegi_kicks = getattr(p, "jegi_kicks", 0) + 1
        p.jegi_total = getattr(p, "jegi_total", 0) + n
        p.stamina = max(0.0, p.stamina - B["jegi.stamina"])
        warm = min(B["jegi.warm_max"], n * B["jegi.warm"]) * (B["jegi.winter"] if self.season == "겨울" else 1.0)
        p.warmth = min(100.0, p.warmth + warm)
        joy = B["jegi.joy"] * (1.5 if n > best else 1.0) * (0.5 if n < 3 else 1.0)
        p.joy = max(getattr(p, "joy", 0.0), joy)
        if n > best:
            p.jegi_best = n
        if n == 0:
            msg = "헛발질! 제기가 발등에 맞고 데굴데굴 굴러갔다. 다시 해 보자."
        elif n > best and best > 0:
            msg = f"제기를 {n}번 찼다! 내 기록({best}번)을 넘었다. 발끝이 제법 익었다."
        else:
            msg = f"제기를 {n}번 찼다." + (" 발목이 아직 서툴다." if n < 5 else " 술이 팔랑팔랑 춤을 춘다.")
        if warm >= 3 and self.season == "겨울":
            msg += " 몸이 후끈 달아올라 추위가 가신다."
        cheer = []
        if n >= B["jegi.cheer"]:
            cheer = [o for o in self.people.values() if o is not p and o.alive and o.present and not o.downed
                     and dist(o.x, o.y, p.x, p.y) <= B["jegi.reach"]]
            for o in cheer:
                o.joy = max(getattr(o, "joy", 0.0), B["jegi.joy"])
                if o.active:
                    o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 제기를 {n}번이나 찼다! 저도 모르게 손뼉을 쳤다."})
            if cheer:
                p.jegi_cheers = getattr(p, "jegi_cheers", 0) + 1
                p.joy = max(p.joy, B["jegi.joy"] * 1.5)
                msg += " 이웃들이 손뼉을 치며 하나, 둘 같이 세어 줬다!"
        if self.rng.random() < B["jegi.wear"]:
            p.inv[JEGI] -= 1
            if p.inv[JEGI] <= 0:
                del p.inv[JEGI]
            p.jegi_broken = getattr(p, "jegi_broken", 0) + 1
            msg += " 아차, 술이 다 빠져 제기가 망가졌다."
        p.say(msg, "good" if n >= 3 else "info")
        if n >= 5:
            self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 제기를 찬다. 하나, 둘, 셋…", p.x, p.y, exclude={o.id for o in cheer})

    def jegi_view(self, vx, vy):
        """지금 제기를 차고 있는 사람 id (그림: 발 위로 오르내리는 제기)."""
        return [p.id for p in self.people.values() if p.action and p.action.get("kind") == "jegi" and p.alive
                and (vx is None or (abs(p.x - vx) < 90 and abs(p.y - vy) < 90))]
