"""경보기 (삼백서른여섯째 장 "경보기").

- 발명(invent): 경보기(구리 1 + 쇠 1 + 끈 2 + 장작 1, 돌도끼; Struct "경보기", place "alarm"):
  기둥 위 쇠 종에 구리 줄 망치, 둘레에 발목 높이 끈을 늘여 건드리면 전기가 통해 따르릉 운다. 출근길 아파트 방범 벨.
- 켜기(alarm_on{id}): 전지 하나로 B["alarm.charge"]초 동안 밤을 지킨다 (짐 inv "전기", 밤(어둠 > 0.5)에만 닳는다, 많아야 두 배).
- 켜진 경보기 B["alarm.range"]m 안에 밤에
  - 호랑이·멧돼지·반달곰이 들어오면 따르릉! B["alarm.wake"]m 안 자는 사람이 모두 깬다 (어느 쪽 몇 m인지 알림). 짐승 하나에 B["alarm.gap"]초 한 번.
  - 늑대 떼가 우리로 내려오면 울어 쫓는다 (wolf.wolf_guarded → "경보기").
  - 밤도둑은 끈을 건드릴까 봐 곁 장작더미와 사람 주머니에 손대지 못한다 (bots.think_thief → alarm_near / alarm_deter).
- 울리면 짐 inv "울림" = 울린 때 (화면에서 종이 흔들린다).
- 기록: alarm_built, alarm_ons, alarm_rings, alarm_thieves.
"""
from ..config import B
from ..terrain import dist
from .tower import direction

ALARM, CELL = "경보기", "전지"
BEASTS = {"boar": "멧돼지", "bear": "반달곰"}


class GyeongboSystem:
    COMMANDS = {"alarm_on": ("_cmd_alarm_on", True)}

    def alarm_built(self, p, name):
        if name != ALARM:
            return
        p.alarm_built = getattr(p, "alarm_built", 0) + 1
        if p.alarm_built <= 1 and not p.bot:
            p.say("기둥 위에 쇠 종을 달고 둘레에 끈을 늘였다. 전지를 이으면 밤새 집을 지킨다. 아파트 방범 벨이 생각난다.", "good")

    def _cmd_alarm_on(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != ALARM or dist(s.x, s.y, p.x, p.y) > 3.5:
            return p.say("경보기 곁에서 전지를 잇는다.")
        if not p.has(CELL):
            return p.say("전지가 있어야 종이 운다.")
        p.take(CELL)
        was = s.inv.get("전기", 0)
        s.inv["전기"] = min(B["alarm.charge"] * 2, was + B["alarm.charge"])
        self.structs_changed = True
        p.alarm_ons = getattr(p, "alarm_ons", 0) + 1
        mins = round(s.inv["전기"] / 60)
        if was > 0:
            p.say(f"전지를 하나 더 이었다. 밤 {mins}분은 더 지킨다.", "good")
        else:
            p.say(f"구리 줄을 잇자 종이 딸깍 한 번 떤다. 이제 밤마다 {B['alarm.range']:.0f}m 안에 뭐가 들면 따르릉 운다. 밤 {mins}분쯤 간다.", "good")
        return True

    def alarm_live(self, s):
        return s.kind == ALARM and (s.inv.get("전기", 0) > 0 or self.grid_near(s.x, s.y))   # 전기 길이면 전지 없이 (jeonbong.py)

    def alarm_near(self, x, y):
        """밤에 켜진 경보기가 지키는 곳이면 그 경보기"""
        if self.dark <= 0.5:
            return None
        r = B["alarm.range"]
        return next((s for s in self.structs.values() if self.alarm_live(s) and dist(s.x, s.y, x, y) <= r), None)

    def alarm_ring(self, x, y, what, wake=True):
        """(x, y)를 지키는 켜진 경보기가 있으면 울리고 그 경보기를 돌려준다"""
        s = self.alarm_near(x, y)
        if not s:
            return None
        s.inv["울림"] = round(self.t, 1)
        self.structs_changed = True
        o = self.people.get(s.owner)
        if o:
            o.alarm_rings = getattr(o, "alarm_rings", 0) + 1
        for p in self.people.values():
            if not p.active or p.bot:
                continue
            d = dist(p.x, p.y, s.x, s.y)
            if d > B["alarm.wake"]:
                continue
            woke = wake and p.action and p.action.get("kind") == "sleep"
            if woke:
                p.action = None
            far = dist(p.x, p.y, x, y)
            where = f"{direction(x - p.x, y - p.y)}쪽 {int(far)}m" if far > 2 else "바로 곁"
            p.out.append({"k": "danger" if what not in ("밤도둑",) else "warn", "snd": "bell", "x": s.x, "y": s.y,
                          "m": f"따르르릉! 경보기가 울린다{' (잠이 확 깼다)' if woke else ''}. {what}! {where}."})
        return s

    def alarm_deter(self, thief, s):
        """밤도둑이 경보기 끈 앞에서 물러선다 (도둑 하나에 하룻밤 한 번 울린다)"""
        night = self.day_no
        seen = getattr(s, "deterred", None)
        if seen is None:
            seen = s.deterred = {}
        if seen.get(thief.id) == night:
            return False
        seen[thief.id] = night
        self.alarm_ring(thief.x, thief.y, "밤도둑", wake=False)
        o = self.people.get(s.owner)
        if o:
            o.alarm_thieves = getattr(o, "alarm_thieves", 0) + 1
        if thief.bot:
            thief.bot.chat_maybe("alarm", 30)
        return True

    def _step_gyeongbo(self, dt):
        self._alarm_acc = getattr(self, "_alarm_acc", 0.0) + dt
        if self._alarm_acc < 1.0:
            return
        step, self._alarm_acc = self._alarm_acc, 0.0
        if self.dark <= 0.5:
            return
        rang = getattr(self, "_alarm_rang", None)
        if rang is None:
            rang = self._alarm_rang = {}
        if len(rang) > 300:
            self._alarm_rang = rang = {k: t for k, t in rang.items() if self.t - t < B["alarm.gap"]}
        beasts = [(tg.id, tg.x, tg.y, "호랑이") for tg in self.tigers.values() if getattr(tg, "state", "") != "trapped"]
        beasts += [(a.id, a.x, a.y, BEASTS[a.kind]) for a in self.animals.values()
                   if a.kind in BEASTS and getattr(a, "hp", 1) > 0 and not getattr(a, "asleep", False)]
        for s in list(self.structs.values()):
            if not self.alarm_live(s):
                continue
            if not self.grid_near(s.x, s.y):
                s.inv["전기"] = max(0.0, s.inv["전기"] - step)
                if s.inv["전기"] <= 0:
                    s.inv.pop("전기", None)
                    self.structs_changed = True
                    continue
            for bid, bx, by, name in beasts:
                if dist(bx, by, s.x, s.y) > B["alarm.range"]:
                    continue
                key = (s.id, bid)
                if self.t - rang.get(key, -1e9) < B["alarm.gap"]:
                    continue
                rang[key] = self.t
                self.alarm_ring(bx, by, name)
