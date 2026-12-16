"""곰인형과 악몽 (사백예순셋째 장 "곰인형").

- 무서운 일을 겪은 날(체력이 B["teddy.fright_hp"] 밑으로 떨어지면) 그날 밤 잠자리에서 **악몽**을 꿀 수 있다 (p.fright_night).
  · 잠든 지 B["teddy.after"]초가 지나면 B["teddy.nightmare"] 확률로 소스라쳐 깬다: 기력 -B["teddy.stamina"], 기쁨이 사라진다 (nightmares).
  · 악몽을 안 꾸었거나 꾸고 나면 그 밤은 끝 (하룻밤 한 번).
- **곰인형**(레시피: 가죽 1, 마른풀 3, 끈 1): 가죽을 오려 마른풀로 속을 채우고 끈으로 꿰맨 투박한 곰인형.
  지니고 자면 악몽을 꾸지 않는다 (teddy_hugs). 무서운 날이 아니어도 곰인형을 안고 잔 아침엔 포근하다 (기쁨 B["teddy.joy"]초).
  · 곁(B["teddy.r"]m)에서 무서운 밤을 맞은 사람에게 건네면(social._give) 그 사람도 악몽을 피하고, 서로 이름을 안다 (teddy_given).
- 회사 책상 모니터 옆에 앉혀 두던 그 곰인형.
- 기록: teddy_made, teddy_hugs, nightmares, teddy_given.
"""
from ..config import B

TEDDY = "곰인형"


class GominSystem:
    def teddy_made(self, p, name):
        if name != TEDDY:
            return
        p.teddy_made = getattr(p, "teddy_made", 0) + 1
        if p.teddy_made <= 1 and not p.bot:
            p.say("가죽을 오려 마른풀로 속을 채우고 끈으로 꿰맸다. 눈이 짝짝이인 투박한 곰인형. 회사 모니터 옆에 앉혀 두던 그 녀석 같다.", "good")

    def teddy_frightened(self, p):
        return getattr(p, "fright_night", -99) == self.night_index + (0 if self.is_night else 1)

    def teddy_gift(self, p, o, item):
        """social._give 끝에서."""
        if item != TEDDY:
            return
        p.teddy_given = getattr(p, "teddy_given", 0) + 1
        o.known.add(p.id)
        p.known.add(o.id)
        if self.teddy_frightened(o) and not o.bot:
            o.say(f"{p.name}이(가) 곰인형을 건넸다. '오늘 밤엔 이거 안고 자요.' 무섭던 마음이 조금 놓인다.", "good")

    def _step_gomin(self, dt):
        self._teddy_acc = getattr(self, "_teddy_acc", 0.0) + dt
        if self._teddy_acc < 2.0:
            return
        self._teddy_acc = 0.0
        for p in self.people.values():
            if p.bot or not p.alive or not p.present:
                continue
            tonight = self.night_index + (0 if self.is_night else 1)
            if p.hp < B["teddy.fright_hp"] and getattr(p, "fright_night", -99) != tonight:
                p.fright_night = tonight
            a = p.action
            sleeping = a and a.get("kind") == "sleep"
            if not sleeping or not self.is_night:
                continue
            if getattr(p, "_teddy_done", None) == self.night_index:
                continue
            if self.t - a.get("end", self.t) + a.get("dur", 0) < B["teddy.after"]:   # 잠든 지 얼마 안 됐다
                continue
            p._teddy_done = self.night_index
            hug = p.has(TEDDY)
            if hug:
                p.teddy_hugs = getattr(p, "teddy_hugs", 0) + 1
                p.joy = max(getattr(p, "joy", 0.0), B["teddy.joy"])
                if self.teddy_frightened(p):
                    p.out.append({"k": "good", "m": "곰인형을 꼭 끌어안았다. 낮의 무서운 일이 꿈에 나오지 않는다."})
                continue
            if not self.teddy_frightened(p) or self.rng.random() >= B["teddy.nightmare"]:
                continue
            p.nightmares = getattr(p, "nightmares", 0) + 1
            p.action = None
            p.stamina = max(0.0, p.stamina - B["teddy.stamina"])
            p.joy = 0.0
            p.say("악몽에 소스라쳐 깼다! 낮의 일이 꿈에 또 나왔다... 식은땀이 흐른다. (곰인형이라도 안고 잤으면)", "warn")
