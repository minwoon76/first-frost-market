"""줄넘기 (사백마흔넷째 장 "줄넘기").

- **줄넘기**(레시피: 끈 2, 양 끝에 나무 손잡이): 혼자 넘으면 쉬지 않고 넘은 수가 나온다.
  넘을 때마다 솜씨(jr_skill)가 늘어 더 오래 넘는다. 기력 B["jr.stamina"]을 쓴다 (기력이 모자라면 못 한다).
  · 겨울엔 몸이 후끈해져 체온 +B["jr.warm"]. 넘은 수가 내 최고를 넘으면 기쁘다 (jr_best).
- 곁(B["jr.r"]m)에 둘 이상이 있으면 긴 줄로 **꼬마야 꼬마야** 단체 줄넘기: 다 같이 넘은 수가 나오고
  모두 기쁘고(B["jr.joy"]초) 서로 이름을 안다 (jr_group). 함께 넘은 최고는 jr_group_best (모두 중 최고면 마을 새 기록).
- 기록: jr_made, jr_plays, jr_best, jr_skill, jr_group, jr_group_best.
"""
from ..config import B
from ..terrain import dist

ROPE = "줄넘기"


class JulneomgiSystem:
    COMMANDS = {}

    def jr_made(self, p, name):
        if name != ROPE:
            return
        p.jr_made = getattr(p, "jr_made", 0) + 1
        if p.jr_made <= 1 and not p.bot:
            p.say("끈 두 가닥을 꼬아 길이를 맞추고 양 끝에 나무 손잡이를 달았다. 체력장 줄넘기 생각이 난다.", "good")

    def jr_jump(self, p):
        """items._use: 줄넘기."""
        if not p.has(ROPE) or p.action or p.downed:
            return
        cost = B["jr.stamina"]
        if p.stamina < cost:
            return p.say("숨이 차서 못 넘겠다. 좀 쉬었다 하자.")
        p.stamina -= cost
        p.jr_plays = getattr(p, "jr_plays", 0) + 1
        skill = getattr(p, "jr_skill", 0.0)
        crew = [o for o in self.people.values() if o is not p and o.active and not o.downed and dist(o.x, o.y, p.x, p.y) <= B["jr.r"]]
        if self.season == "겨울":
            p.warmth = min(100.0, p.warmth + B["jr.warm"])
        if len(crew) >= 2:
            n = max(1, int(self.rng.uniform(3, 10) + skill * 0.5 + len(crew) * 2))
            p.jr_group = getattr(p, "jr_group", 0) + 1
            for o in crew + [p]:
                o.joy = max(getattr(o, "joy", 0.0), B["jr.joy"])
                for q in crew + [p]:
                    if q is not o:
                        o.known.add(q.id)
                if o is not p and not o.bot:
                    o.say(f"꼬마야 꼬마야 뒤를 돌아라~ {p.name}이(가) 돌리는 긴 줄을 다 같이 {n}번 넘었다!", "good")
            best = max([getattr(o, "jr_group_best", 0) for o in self.people.values()] + [0])
            rec = n > best
            for o in crew + [p]:
                o.jr_group_best = max(getattr(o, "jr_group_best", 0), n)
            p.jr_skill = min(B["jr.skill_max"], skill + 1.0)
            return p.say(f"♪ 꼬마야 꼬마야 땅을 짚어라~ {len(crew) + 1}명이 긴 줄을 함께 {n}번 넘었다!" + (" 마을 새 기록이다!" if rec else ""), "good")
        n = max(1, int(self.rng.uniform(5, 20) + skill * 3))
        p.jr_skill = min(B["jr.skill_max"], skill + 1.0)
        best = getattr(p, "jr_best", 0)
        if n > best:
            p.jr_best = n
            p.joy = max(getattr(p, "joy", 0.0), B["jr.joy"] * 0.5)
            return p.say(f"휙휙휙- 쉬지 않고 {n}번 넘었다! 내 최고 기록이다." + (" 몸이 후끈하다." if self.season == "겨울" else ""), "good")
        return p.say(f"휙휙- {n}번 넘고 줄에 걸렸다. (내 최고 {best}번)" + (" 몸이 후끈하다." if self.season == "겨울" else ""), "info")
