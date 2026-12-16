"""연등 (이백열일곱째 장 "연등").

- 연등(레시피, place "lantern", 한지 1 + 대나무 2 + 끈 1, 돌칼 없이 손으로): 대나무 장대 끝에 한지 등을 매단다.
- 기름 붓기(deung_fill{id}): 들기름 1이면 B["deung.oil"]초, 밀초 1이면 B["deung.candle"]초만큼 등잔 기름이 찬다 (inv "기름", 최대 B["deung.max"]초).
- 해가 지면(어둠 > B["deung.dark"]) 기름이 있는 연등은 저절로 켜져 기름이 닳는다. 켜진 연등 B["deung.r"]m 안은 불빛이라
  맹수가 덮치지 못한다 (core.is_safe → deung_at, "fire"). 집 둘레 밤길을 밝혀 준다.
- 연등회: 봄 B["deung.day"]째 날 밤, 켜진 연등 곁에 서면 해마다 한 번 소원을 빈다 (기쁨 B["deung.joy"], 다음 날까지 마음이 든든).
  온 마을 켜진 연등이 B["deung.many"]개 넘으면 모두 함께 기쁘고 덜 지치는 몸(B["deung.stamina"]%)을 얻는다.
- 기록: deung_built, deung_fills, deung_wishes, deung_year, deung_nights.
"""
from ..config import B
from ..terrain import dist

LANTERN = "연등"


class YeondeungSystem:
    COMMANDS = {
        "deung_fill": ("_cmd_deung_fill", True),
    }

    def deung_lit(self, s):
        return s.kind == LANTERN and s.inv.get("기름", 0) > 0 and self.dark > B["deung.dark"]

    def deung_at(self, x, y):
        if self.dark <= B["deung.dark"]:
            return None
        r = B["deung.r"]
        for s in self.structs.values():
            if s.kind == LANTERN and s.inv.get("기름", 0) > 0 and dist(s.x, s.y, x, y) < r:
                return s
        return None

    def is_deung_day(self):
        return self.season == "봄" and self.season_day()[0] == int(B["deung.day"])

    def deung_built(self, p, name):
        if name == LANTERN:
            p.deung_built = getattr(p, "deung_built", 0) + 1
            p.say("대나무 장대 끝에 한지 연등을 매달았다. 들기름이나 밀초를 넣어 두면 해가 질 때 은은하게 밝힌다.", "good")

    def _cmd_deung_fill(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != LANTERN or dist(p.x, p.y, s.x, s.y) > B["deung.reach"]:
            return p.say("연등 곁에 서야 한다.")
        cur = s.inv.get("기름", 0)
        if cur >= B["deung.max"] - 1:
            return p.say("연등에 기름이 넉넉하다.")
        k = self.dbk_lamp(p)   # 동백기름은 더 오래 탄다 (dongbaek.py)
        if k:
            add, what = B["deung.oil"] * k, "동백기름"
        elif p.has("들기름"):
            p.take("들기름")
            add, what = B["deung.oil"], "들기름"
        elif p.has("밀초"):
            p.take("밀초")
            add, what = B["deung.candle"], "밀초"
        else:
            return p.say("연등에 넣을 들기름·동백기름이나 밀초가 없다.")
        s.inv["기름"] = round(min(B["deung.max"], cur + add), 1)
        self.structs_changed = True
        p.deung_fills = getattr(p, "deung_fills", 0) + 1
        p.say(f"연등 속 종지에 {what}을(를) 넣었다. 해가 지면 저절로 은은히 밝는다 (밤 {s.inv['기름'] / 60:.0f}분어치).", "good")

    def _step_yeondeung(self, dt):
        self._deung_acc = getattr(self, "_deung_acc", 0.0) + dt
        if self._deung_acc < 2.0:
            return
        step, self._deung_acc = self._deung_acc, 0.0
        if self.dark <= B["deung.dark"]:
            return
        lit = []
        for s in self.structs.values():
            if s.kind != LANTERN or s.inv.get("기름", 0) <= 0:
                continue
            before = s.inv["기름"]
            s.inv["기름"] = round(max(0.0, before - step), 1)
            if s.inv["기름"] <= 0 or int(before) // 60 != int(s.inv["기름"]) // 60:
                self.structs_changed = True
            lit.append(s)
        if not lit or not self.is_deung_day():
            return
        year = self.seol_year()
        many = len(lit) >= int(B["deung.many"])
        for p in self.people.values():
            if not p.alive or not p.present or p.bot or getattr(p, "deung_year", None) == year:
                continue
            if not any(dist(s.x, s.y, p.x, p.y) <= B["deung.r"] for s in lit):
                continue
            p.deung_year = year
            p.deung_wishes = getattr(p, "deung_wishes", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["deung.joy"])
            if many:
                p.stamina_bonus = min(B["ginseng.max"], getattr(p, "stamina_bonus", 0.0) + B["deung.stamina"])
            p.say("연등회 밤이다. 은은한 등불 아래 두 손을 모아 소원을 빌었다."
                  + (f" 온 마을에 연등 {len(lit)}개가 밝다. 마음이 환해지고 몸이 가뿐하다 (뛰어도 {int(p.stamina_bonus)}% 덜 지친다)." if many else " 연등이 더 많으면 마을이 함께 환해질 텐데."), "good")
