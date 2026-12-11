"""전기난로 (삼백쉰셋째 장 "전기난로").

- 발명(invent): 전기난로(쇠 2 + 구리 3 + 진흙 3 + 돌 2, 돌도끼; Struct "전기난로", place "heater"):
  구워 낸 진흙 판에 구리 줄을 꼬불꼬불 감고 쇠 갓을 씌운 난로. 사무실 책상 밑 그 빨간 난로.
- 잇기(heater_on{id}): 전지 하나로 B["heater.charge"]초 달아오른다 (짐 inv "전기" = 남은 초, 많아야 두 배).
  발전기·전기 든 전봇대 곁(grid_near)이면 전지 없이 돈다.
- 여름 아닌 철 밤, 그리고 겨울 낮에만 켜진다 (그때만 닳는다). 켜지면 짐 inv "달음" = 1.
- 켜진 난로 B["heater.range"]m 안에서는 불 곁처럼 몸이 데워진다 (B["heater.warm"]배, survival).
  연기도 불티도 없어 움막 안에서도 숨 막히거나 불날 걱정이 없다. 몸 녹인 초는 heater_secs, 난로 곁 밤은 heater_nights.
- 기록: heater_built, heater_ons, heater_secs, heater_nights.
"""
from ..config import B
from ..terrain import dist

HEATER, CELL = "전기난로", "전지"


class NanroSystem:
    COMMANDS = {"heater_on": ("_cmd_heater_on", True)}

    def heater_built(self, p, name):
        if name != HEATER:
            return
        p.heater_built = getattr(p, "heater_built", 0) + 1
        if p.heater_built <= 1 and not p.bot:
            p.say("진흙 판에 구리 줄을 꼬불꼬불 감고 쇠 갓을 씌웠다. 전기만 이으면 빨갛게 달아오를 것이다. 사무실 책상 밑 그 난로처럼.", "good")

    def _cmd_heater_on(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != HEATER or dist(s.x, s.y, p.x, p.y) > 3.5:
            return p.say("전기난로 곁에서 전지를 잇는다.")
        if not p.has(CELL):
            return p.say("전지가 있어야 난로가 달아오른다.")
        p.take(CELL)
        was = s.inv.get("전기", 0)
        s.inv["전기"] = min(B["heater.charge"] * 2, was + B["heater.charge"])
        self.structs_changed = True
        p.heater_ons = getattr(p, "heater_ons", 0) + 1
        mins = round(s.inv["전기"] / 60)
        if was > 0:
            p.say(f"전지를 하나 더 이었다. {mins}분은 더 따뜻하겠다.", "good")
        elif self.heater_season():
            p.say(f"구리 줄이 빨갛게 달아오른다. 손을 쬐니 사르르 녹는다! {mins}분쯤 간다.", "good")
        else:
            p.say(f"전지를 이었다. 추운 밤이나 겨울이면 {mins}분쯤 달아오를 것이다.", "good")
        return True

    def heater_season(self):
        """난로가 켜지는 때: 여름이 아닌 밤, 또는 겨울 낮"""
        if self.season == "여름":
            return False
        return self.season == "겨울" or self.dark > 0.5

    def heater_wired(self, s):
        return self.grid_near(s.x, s.y)   # 발전기·전봇대 전기 길 (jeonbong.py)

    def heater_near(self, x, y):
        for s in self.structs.values():
            if s.kind == HEATER and s.inv.get("달음") and dist(s.x, s.y, x, y) <= B["heater.range"]:
                return s
        return None

    def heater_warm(self, p, dt=1.0 / 30):
        """survival: 켜진 난로 곁이면 불 곁처럼 데워진다"""
        if not self.heater_near(p.x, p.y):
            return False
        p.heater_secs = getattr(p, "heater_secs", 0.0) + dt
        if self.dark > 0.5 and getattr(p, "heater_night", None) != self.day_no:
            p.heater_night = self.day_no
            p.heater_nights = getattr(p, "heater_nights", 0) + 1
        return True

    def _step_nanro(self, dt):
        self._heater_acc = getattr(self, "_heater_acc", 0.0) + dt
        if self._heater_acc < 1.0:
            return
        step, self._heater_acc = self._heater_acc, 0.0
        season = self.heater_season()
        for s in self.structs.values():
            if s.kind != HEATER:
                continue
            wired = self.heater_wired(s)
            on = season and (s.inv.get("전기", 0) > 0 or wired)
            if on and not wired:
                s.inv["전기"] = max(0.0, s.inv["전기"] - step)
                if s.inv["전기"] <= 0:
                    s.inv.pop("전기", None)
                    on = False
                    o = self.people.get(s.owner)
                    if o and o.active and not o.bot and dist(o.x, o.y, s.x, s.y) < 60:
                        o.out.append({"k": "warn", "m": "빨갛던 난로 줄이 거뭇하게 식었다. 전지가 다 됐다.", "x": s.x, "y": s.y})
            if bool(s.inv.get("달음")) != on:
                if on:
                    s.inv["달음"] = 1
                else:
                    s.inv.pop("달음", None)
                self.structs_changed = True
