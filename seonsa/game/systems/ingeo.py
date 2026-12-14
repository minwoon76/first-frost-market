"""잉어 (칠백스물아홉째 장 "잉어").

- 동틀 녘·해 질 녘(낮의 처음·끝 B["iny.edge"])에 얼지 않은 강에서 물고기를 낚으면
  B["iny.chance"] 꼴로 팔뚝만 한 황금빛 **잉어**가 올라온다 (fishing → iny_fish).
- 잉어를 어떻게 할까:
  · 고아 먹기: 잉어곰 (레시피: 잉어 1 + 토기 + 불) — 푹 곤 국물. 배탈·고뿔이 낫고 몸이 크게 돈다 (items.json).
  · 놓아주기 (iny_free): 강가(물가 B["iny.bank"]m 안)에서 살려 보내면 잉어가 꼬리로 물을 세 번 치고 사라진다.
    "잉어를 살려 주면 은혜를 갚는다" — 한동안(B["iny.luck"]초) 운이 좋다 (tkp_luck_until: 거둘 때 하나 더).
- 기록: iny_caught, iny_freed.
"""
from ..config import B
from ..terrain import CYCLE, DAY_LEN, river_x, river_w

CARP = "잉어"


class IngeoSystem:
    COMMANDS = {"iny_free": ("_cmd_iny_free", True)}

    def iny_hour(self):
        f = (self.t % CYCLE) / DAY_LEN
        e = B["iny.edge"]
        return f < e or 1.0 - e < f <= 1.0 + e

    def iny_fish(self, p):
        """fishing._finish_fish: 낚은 물고기가 잉어인가 (물고기 하나를 잉어로 바꾼다)."""
        if self.river_frozen or not self.iny_hour() or self.rng.random() <= 1.0 - B["iny.chance"]:
            return False
        if not p.take("물고기", 1):
            return False
        if p.add(CARP) == 0:
            p.add("물고기")
            return False
        p.iny_caught = getattr(p, "iny_caught", 0) + 1
        p.out.append({"k": "got", "m": "+잉어", "item": CARP})
        p.say("낚싯대가 활처럼 휜다! 한참 씨름 끝에 끌어올리니 팔뚝만 한 황금빛 잉어다! "
              "푹 고아 잉어곰을 끓일까, 강에 도로 놓아줄까? 잉어를 살려 주면 은혜를 갚는다던데.", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 커다란 잉어를 낚았다!", p.x, p.y)
        return True

    def _iny_bank(self, p):
        return abs(p.x - river_x(p.y)) <= river_w(p.y) / 2 + B["iny.bank"]

    def _cmd_iny_free(self, p, msg):
        if not p.inv.get(CARP):
            return p.say("놓아줄 잉어가 없다.") or True
        if not self._iny_bank(p):
            return p.say("강가로 가서 놓아주자.") or True
        if self.river_frozen:
            return p.say("강이 꽁꽁 얼었다.") or True
        p.take(CARP)
        sd = 1 if p.x > river_x(p.y) else -1
        p._iny_splash = (self.t, round(river_x(p.y) + sd * max(0.5, river_w(p.y) / 2 - 1.5), 1), round(p.y, 1))
        p.iny_freed = getattr(p, "iny_freed", 0) + 1
        p.tkp_luck_until = max(getattr(p, "tkp_luck_until", 0.0), self.t) + B["iny.luck"]
        p.joy = max(getattr(p, "joy", 0.0), B["iny.joy"])
        p.say("잉어를 두 손으로 받쳐 물에 담갔다. 잉어가 잠시 머뭇거리더니 꼬리로 물을 탁, 탁, 탁 세 번 치고 깊은 물로 사라졌다. "
              "어쩐지 좋은 일이 생길 것 같다.", "good")
        return True

    def iny_splash(self, p):
        """놓아준 잉어가 물을 치는 자리 [x, y, 지난 초] (B["iny.splash"]초 동안)."""
        s = getattr(p, "_iny_splash", None)
        if not s or self.t - s[0] > B["iny.splash"]:
            return None
        return [s[1], s[2], round(self.t - s[0], 1)]

    def iny_view(self, p):
        """잉어를 들고 있으면 [잉어 수, 강가인가]."""
        if p.bot or not p.inv.get(CARP):
            return None
        return [int(p.inv.get(CARP, 0)), 1 if self._iny_bank(p) else 0]
