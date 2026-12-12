"""자치기 (이백여든셋째 장 "자치기").

- **자치기 채**(나뭇가지 2): 긴 어미자와 짧은 새끼자(알). 땅에 판 홈에 알을 걸쳐 놓고 어미자로 튕겨 올려 멀리 쳐낸다.
- 집 밖, 해 있고 비 아닐 때 자치기(명령 jachigi, 행동 B["jc.time"]초, 기운 B["jc.stamina"]).
- 친 거리는 '자'로 잰다: (B["jc.base"] + 솜씨×B["jc.per_skill"]) × 0.4~1.0. 솜씨(jc_skill)는 칠 때마다 1씩, 많아야 B["jc.skill_cap"].
- 곁(B["jc.r"]m)에 이웃이 있으면 맞수가 된다: 맞수는 날아오는 알을 받으려 한다 (B["jc.catch"] 확률이면 잡혀서 0자).
  안 잡히면 맞수도 한 번 친다. 더 멀리 친 쪽이 이긴다: 이긴 쪽 기쁨 B["jc.joy"], 진 쪽은 반 (jc_wins).
- 혼자면 제 기록(jc_best)을 넘을 때 기뻐한다.
- 기록: jc_plays, jc_best, jc_skill, jc_wins, jc_caught(알이 잡힌 번).
"""
from ..config import B
from ..terrain import dist

CHAE = "자치기 채"


class JachigiSystem:
    COMMANDS = {"jachigi": ("_cmd_jachigi", True)}

    def _jc_roll(self, skill):
        return int(round((B["jc.base"] + skill * B["jc.per_skill"]) * self.rng.uniform(0.4, 1.0)))

    def _jc_mate(self, p):
        best, bd = None, B["jc.r"]
        for o in self.people.values():
            if o is p or not o.alive or not o.present or o.downed or (o.action and o.action.get("kind") == "sleep"):
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d <= bd:
                best, bd = o, d
        return best

    def _cmd_jachigi(self, p, msg):
        if not p.inv.get(CHAE):
            return p.say("자치기 채가 없다. 나뭇가지 둘로 긴 자와 짧은 알을 깎자.")
        if self.in_shelter(p.x, p.y):
            return p.say("지붕 밑에선 못 친다. 마당으로 나가자.")
        if self.dark > 0.6:
            return p.say("어두워서 알이 안 보인다. 해 뜨면 치자.")
        if self.weather in ("rain", "storm"):
            return p.say("비에 땅이 질어 홈이 무너진다. 그치면 치자.")
        if p.stamina < B["jc.stamina"]:
            return p.say("숨이 차다. 좀 쉬었다 치자.")
        self._set_action(p, "jachi", B["jc.time"], {})
        return True

    def _finish_jachi(self, p, a):
        if not p.inv.get(CHAE):
            return
        cap = int(B["jc.skill_cap"])
        skill = min(cap, getattr(p, "jc_skill", 0))
        p.jc_skill = min(cap, skill + 1)
        p.jc_plays = getattr(p, "jc_plays", 0) + 1
        p.stamina = max(0.0, p.stamina - B["jc.stamina"])
        n = max(1, self._jc_roll(skill))
        best = getattr(p, "jc_best", 0)
        o = self._jc_mate(p)
        if o and self.rng.random() < B["jc.catch"]:
            p.jc_caught = getattr(p, "jc_caught", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["jc.joy"] * 0.3)
            o.joy = max(getattr(o, "joy", 0.0), B["jc.joy"])
            o.jc_wins = getattr(o, "jc_wins", 0) + 1
            if not o.bot:
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 쳐낸 알을 두 손으로 덥석 받았다! 이번 판은 내 차지."})
            p.say(f"딱! 알이 높이 떴는데… {self.label_for(p, o)}이(가) 덥석 받아 버렸다. 잡혔다! 다음엔 낮고 멀리 깔아 치자.", "info")
            return
        if n > best:
            p.jc_best = n
        if not o:
            p.joy = max(getattr(p, "joy", 0.0), B["jc.joy"] * (1.0 if n > best else 0.5))
            tail = f" 내 기록({best}자)을 넘었다!" if n > best and best > 0 else (" 손목이 아직 서툴다." if n < B["jc.base"] * 0.6 else " 알이 휘익 바람을 가른다.")
            p.say(f"홈에 알을 걸쳐 톡 튕겨 올리고 딱! 어미자로 재 보니 {n}자.{tail} 이웃과 치면 더 재밌다.", "good")
            return
        on = max(1, self._jc_roll(min(cap, getattr(o, "jc_skill", cap // 2 if o.bot else 0))))
        win = n >= on
        p.known.add(o.id)
        o.known.add(p.id)
        if win:
            p.jc_wins = getattr(p, "jc_wins", 0) + 1
        else:
            o.jc_wins = getattr(o, "jc_wins", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["jc.joy"] * (1.0 if win else 0.5))
        o.joy = max(getattr(o, "joy", 0.0), B["jc.joy"] * (0.5 if win else 1.0))
        if not o.bot:
            o.out.append({"k": "good", "m": f"{self.label_for(o, p)}과(와) 자치기: 저쪽 {n}자, 나 {on}자. " + ("졌다! 다음 판에 갚자." if win else "내가 이겼다!")})
        p.say(f"딱! {n}자. 이어서 {self.label_for(p, o)}이(가) 쳐서 {on}자. " + ("내가 이겼다! 어미자를 번쩍 들었다." if win else "졌다. 다음 판엔 꼭 이기자."), "good")
