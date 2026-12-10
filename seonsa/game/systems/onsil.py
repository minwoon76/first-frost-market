"""유리 온실 (백스물여덟째 장 "온실").

- 내 밭 곁(B["onsil.reach"]m)에서 온실 씌우기(onsil{id}): 유리 B["onsil.glass"]장과 장작 B["onsil.wood"]개로 밭 위에 유리 지붕을 얹는다 (밭 inv "온실").
- 온실 밭은 겨울에도 자란다 (B["onsil.winter_grow"]배 빠르기, 물도 얼지 않는다). 첫서리에 얼어 죽지 않는다.
- 우박은 유리가 막아 주지만, 매마다 B["onsil.crack"] 확률로 유리가 깨져 온실이 사라진다.
- 기록: onsil_built, onsil_winter (겨울에 온실 밭에서 거둔 횟수).
"""
from ..config import B

GREEN = "온실"


class OnsilSystem:
    COMMANDS = {
        "onsil": ("_cmd_onsil", True),
    }

    def onsil(self, s):
        return bool(s.inv.get(GREEN))

    def _cmd_onsil(self, p, msg):
        s = self._struct_near(p, msg.get("id"), B["onsil.reach"])
        if not s or s.kind not in ("밭", "논"):
            return p.say("온실을 씌울 밭 곁에 서야 한다.")
        if s.owner != p.id:
            return p.say("남의 밭이다.")
        if s.inv.get(GREEN):
            return p.say("이미 유리 지붕이 덮여 있다.")
        g, wd = int(B["onsil.glass"]), int(B["onsil.wood"])
        if p.inv.get("유리", 0) < g or p.inv.get("장작", 0) < wd:
            return p.say(f"유리 {g}장과 장작 {wd}개가 있어야 한다.")
        p.take("유리", g)
        p.take("장작", wd)
        s.inv[GREEN] = 1
        self.structs_changed = True
        p.onsil_built = getattr(p, "onsil_built", 0) + 1
        p.say("나무틀을 세우고 유리를 끼워 밭을 덮었다. 볕이 고여 안이 훈훈하다. 겨울에도 푸성귀가 자라겠다!", "good")

    def onsil_harvest(self, p, s):
        if s.inv.get(GREEN) and self.season == "겨울":
            p.onsil_winter = getattr(p, "onsil_winter", 0) + 1
            return " 눈 덮인 들판 한가운데서 거둔 푸른 수확이다!"
        return ""

    def onsil_hail(self, s):
        """우박: 유리가 막는다. 가끔 깨진다. 막았으면 True."""
        if not s.inv.get(GREEN):
            return False
        if self.rng.random() < B["onsil.crack"]:
            del s.inv[GREEN]
            self.structs_changed = True
            o = self.people.get(s.owner)
            if o and o.active:
                o.out.append({"k": "warn", "m": "쨍그랑! 우박에 온실 유리가 깨져 내려앉았다. 유리를 다시 구해 씌우자."})
        return True
