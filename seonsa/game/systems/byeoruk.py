"""개벼룩 (오백예순아홉째 장 "개벼룩").

- 여름·가을엔 내 개가 하루 한 번 B["fle.base"] 확률로 벼룩이 꾄다 (p.fle = 꾄 날, 개 주인에게 둔다).
  쑥으로 문질러 준 개는 B["fle.guard"]일 동안 벼룩이 꾀지 않는다. 겨울이 오면 벼룩은 얼어 죽는다.
- 벼룩 꾄 개는 긁느라 정신이 없다: 토끼 쫓기·호랑이에게 달려들기가 B["fle.weak"]배로 준다 (dogs.py fle_k).
  밤에 곁(B["fle.r"]m)에서 함께 자면 B["fle.jump"] 확률로 벼룩이 옮아 온몸이 근질근질하다 (등 긁기 dgk_until).
- 털어 내기:
  · fle_wash: 강가(물가 B["fle.water"]m)에서 개를 씻긴다. 개가 부르르 물을 턴다.
  · fle_ssuk: 쑥(또는 쑥 다발) 하나로 털을 문지른다. 벼룩도 털고 한동안 막아 준다.
- 기록: fle_n(꾄 번), fle_washed, fle_ssuked, fle_bitten.
"""
from ..config import B
from ..terrain import dist, river_x, river_w

HERBS = ("쑥", "쑥 다발")


class ByeorukSystem:
    COMMANDS = {"fle_wash": ("_cmd_fle_wash", True), "fle_ssuk": ("_cmd_fle_ssuk", True)}

    def fle_owner(self, g):
        o = self.people.get(g.owner) if g.owner is not None else None
        return o if o is not None and getattr(o, "fle", None) is not None else None

    def fle_k(self, g):
        """dogs.py: 벼룩 꾄 개는 제구실을 덜 한다."""
        return B["fle.weak"] if self.fle_owner(g) else 1.0

    def _fle_dog(self, p, msg=None):
        g = self.dog_of(p)
        if not g or dist(g.x, g.y, p.x, p.y) > B["fle.r"]:
            p.say("내 개가 곁에 없다.")
            return None
        return g

    def fle_at_water(self, p):
        return abs(p.x - river_x(p.y)) <= river_w(p.y) / 2 + B["fle.water"]

    def _fle_clear(self, p, g, how):
        had = getattr(p, "fle", None) is not None
        p.fle = None
        name = self.dog_label(g)
        return had, name

    def _cmd_fle_wash(self, p, msg):
        g = self._fle_dog(p)
        if not g:
            return True
        if not self.fle_at_water(p):
            return p.say("물가로 가야 개를 씻긴다.") or True
        had, name = self._fle_clear(p, g, "wash")
        if had:
            p.fle_washed = getattr(p, "fle_washed", 0) + 1
            p.say(f"{name}을(를) 강물에 담그고 털을 박박 문질렀다. 벼룩이 둥둥 떠내려간다. {name}이(가) 부르르 몸을 털어 물벼락을 맞았다!", "good")
        else:
            p.say(f"{name}을(를) 시원하게 씻겼다. 부르르 털어 물벼락을 맞았다.", "info")
        p.joy = max(getattr(p, "joy", 0.0), B["fle.joy"])
        return True

    def _cmd_fle_ssuk(self, p, msg):
        g = self._fle_dog(p)
        if not g:
            return True
        herb = next((h for h in HERBS if p.inv.get(h)), None)
        if not herb:
            return p.say("쑥이 없다. 쑥 냄새를 벼룩이 싫어한다.") or True
        p.take(herb, 1)
        had, name = self._fle_clear(p, g, "ssuk")
        p.fle_guard = self.day_no + int(B["fle.guard"])
        p.fle_ssuked = getattr(p, "fle_ssuked", 0) + 1
        p.say(f"{herb}을(를) 비벼 {name}의 털을 구석구석 문질렀다." + (" 벼룩이 후드득 떨어진다." if had else "")
              + f" 쌉싸름한 냄새 덕에 {int(B['fle.guard'])}일은 벼룩이 얼씬 못 한다.", "good")
        return True

    def _step_byeoruk(self, dt):
        self._fle_acc = getattr(self, "_fle_acc", 0.0) + dt
        if self._fle_acc < 20.0:
            return
        self._fle_acc = 0.0
        warm = self.season in ("여름", "가을")
        for g in self.dogs.values():
            if g.owner is None:
                continue
            p = self.people.get(g.owner)
            if p is None or p.bot or not p.alive:
                continue
            if getattr(p, "fle", None) is not None:
                if not warm:
                    p.fle = None
                    if p.active:
                        p.say(f"찬바람에 {self.dog_label(g)}의 벼룩이 다 얼어 죽었다. 이제 안 긁는다.", "info")
                    continue
                if self.is_night and getattr(p, "fle_bite_day", None) != self.day_no and dist(g.x, g.y, p.x, p.y) <= B["fle.r"]:
                    a = p.action
                    if a and a.get("kind") == "sleep":
                        p.fle_bite_day = self.day_no
                        if self.rng.random() < B["fle.jump"]:
                            p.dgk_until = max(getattr(p, "dgk_until", 0.0), self.t + B["fle.itch"])
                            p.fle_bitten = getattr(p, "fle_bitten", 0) + 1
                continue
            if not warm or getattr(p, "fle_roll", None) == self.day_no:
                continue
            p.fle_roll = self.day_no
            if self.day_no < getattr(p, "fle_guard", -1):
                continue
            if self.rng.random() < B["fle.base"]:
                p.fle = self.day_no
                p.fle_n = getattr(p, "fle_n", 0) + 1
                if p.active:
                    name = self.dog_label(g)
                    p.say(f"{name}이(가) 뒷발로 목덜미를 벅벅 긁는다. 털 속에 까만 벼룩이 톡톡 뛴다! "
                          f"긁느라 정신이 없어 제구실을 못 한다. 강가에서 씻기거나 쑥으로 문질러 주자.", "warn")

    def fle_view(self, p):
        if p.bot or getattr(p, "fle", None) is None:
            return None
        g = self.dog_of(p)
        if not g:
            return None
        near = dist(g.x, g.y, p.x, p.y) <= B["fle.r"]
        herb = 1 if any(p.inv.get(h) for h in HERBS) else 0
        return [g.id, self.dog_label(g), round(g.x, 1), round(g.y, 1), 1 if near and self.fle_at_water(p) else 0,
                1 if near and herb else 0, herb, self.day_no - int(p.fle)]
