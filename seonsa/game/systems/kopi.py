"""코피 (칠백아흔째 장 "코피").

- 한여름 몸에 더위가 B["kpi.heat"] 넘게 쌓였거나, 몸이 B["kpi.tired"] 넘게 고단하면(몸살 기운) 초마다
  B["kpi.chance"]/60 확률로 코피가 터진다 (하루 한 번까지). 터지면 B["kpi.time"]초 동안:
  · 초마다 체력이 B["kpi.drip"]씩 빠진다 (B["kpi.floor"] 아래로는 안 빠짐). 곁 사람이 보고 놀란다.
- 멎게 하는 법:
  · 고개 숙이고 콧등 꽉 누르기 (kpi_press): 피가 덜 흐르고(빠짐 반) B["kpi.press"]초 안에 멎는다. 걸으면 다시 흐른다.
  · 쑥 잎 비벼 막기 (kpi_plug): 쑥 1을 비벼 콧구멍을 막으면 곧 멎는다.
  · 고개 젖히기 (kpi_tilt): 흔히 하는 잘못. 피가 목으로 넘어가 메슥거리고(배 B["kpi.tilt_hunger"]) 오래 간다(+B["kpi.tilt"]초).
- 기록: kpi_n, kpi_pressed, kpi_plugged, kpi_tilted.
"""
from ..config import B
from ..terrain import dist

PLUG = "쑥"


class KopiSystem:
    COMMANDS = {"kpi_press": ("_cmd_kpi_press", True), "kpi_plug": ("_cmd_kpi_plug", True), "kpi_tilt": ("_cmd_kpi_tilt", True)}

    def kpi_on(self, p):
        return self.t < getattr(p, "kpi_until", 0.0)

    def _kpi_end(self, p, line):
        p.kpi_until = 0.0
        p.kpi_press_xy = None
        p.say(line, "good")

    def kpi_start(self, p):
        p.kpi_until = self.t + B["kpi.time"]
        p.kpi_day = self.day_no
        p.kpi_press_xy = None
        p.kpi_n = getattr(p, "kpi_n", 0) + 1
        p.say("앗, 코에서 뜨뜻한 게 주르륵… 코피다! 고개를 숙이고 콧등을 꽉 누르자. (쑥 잎이 있으면 비벼 막자)", "warn")
        self.witness(p, lambda o: f"{self.label_for(o, p)} 코에서 코피가 주르륵 흐른다! \"고개 숙이고 콧등 눌러!\"", p.x, p.y)

    def _step_kopi(self, dt):
        self._kpi_t = getattr(self, "_kpi_t", 0.0) + dt
        if self._kpi_t < 1.0:
            return
        span, self._kpi_t = self._kpi_t, 0.0
        for p in self.people.values():
            if p.bot or not p.alive or not p.present or p.downed:
                continue
            if not self.kpi_on(p):
                if getattr(p, "kpi_day", None) == self.day_no:
                    continue
                hot = self.season == "여름" and getattr(p, "heat", 0.0) >= B["kpi.heat"]
                if (hot or self.fatigue_of(p) >= B["kpi.tired"]) and self.rng.random() < B["kpi.chance"] / 60.0 * span:
                    self.kpi_start(p)
                continue
            xy = getattr(p, "kpi_press_xy", None)
            if xy and dist(xy[0], xy[1], p.x, p.y) > 1.0:
                p.kpi_press_xy = None
                p.say("걷느라 손을 뗐더니 코피가 다시 흐른다. 멈춰 서서 콧등을 누르자.", "warn")
                xy = None
            drip = B["kpi.drip"] * (0.5 if xy else 1.0) * span
            p.hp = max(min(p.hp, B["kpi.floor"]), p.hp - drip)
            if xy and self.t >= getattr(p, "kpi_press_end", 0.0):
                self._kpi_end(p, "고개 숙이고 꾹 누르고 있었더니 코피가 멎었다. 휴.")
            elif not self.kpi_on(p):
                self._kpi_end(p, "한참 만에 코피가 저절로 멎었다. 어질어질하다.")

    def _cmd_kpi_press(self, p, msg):
        if not self.kpi_on(p):
            return p.say("코피가 나지 않는다.")
        p.kpi_press_xy = (p.x, p.y)
        p.kpi_press_end = self.t + B["kpi.press"]
        p.kpi_pressed = getattr(p, "kpi_pressed", 0) + 1
        p.say("고개를 앞으로 숙이고 엄지·검지로 콧등 말랑한 데를 꽉 쥐었다. 가만히 서 있자.", "info")
        return True

    def _cmd_kpi_plug(self, p, msg):
        if not self.kpi_on(p):
            return p.say("코피가 나지 않는다.")
        if not p.take(PLUG, 1):
            return p.say("막을 쑥 잎이 없다.")
        p.kpi_plugged = getattr(p, "kpi_plugged", 0) + 1
        self._kpi_end(p, "쑥 잎을 손바닥에 비벼 동그랗게 말아 콧구멍을 막았다. 쌉싸름한 쑥 내… 코피가 멎었다.")
        return True

    def _cmd_kpi_tilt(self, p, msg):
        if not self.kpi_on(p):
            return p.say("코피가 나지 않는다.")
        p.kpi_tilted = getattr(p, "kpi_tilted", 0) + 1
        p.kpi_until += B["kpi.tilt"]
        p.kpi_press_xy = None
        p.hunger = max(0.0, p.hunger - B["kpi.tilt_hunger"])
        p.say("고개를 뒤로 젖혔더니 피가 목으로 꿀꺽 넘어간다. 비릿하고 속이 메슥거린다… 고개는 숙여야 한다.", "warn")
        return True

    def kpi_view(self, p):
        if not self.kpi_on(p):
            return None
        return [int(p.kpi_until - self.t), 1 if getattr(p, "kpi_press_xy", None) else 0, 1 if p.inv.get(PLUG) else 0]
