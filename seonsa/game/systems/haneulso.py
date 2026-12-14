"""하늘소 (칠백열여덟째 장 "하늘소").

- 여름·첫가을(가을 B["hns.autumn"]일째까지) 밤(어둠 ≥ B["hns.dark"]), 지핀 불 곁(B["hns.fire"]m)에 B["hns.wait"]초쯤 앉아 있으면
  불빛을 보고 기다란 더듬이의 하늘소가 날아와 불 둘레 땅에 내려앉는다 (밤마다 한 번, p.hns_bug = [x, y, 떠날 t], 저장 안 함).
- 잡기 (hns_catch, B["hns.reach"]m): 하늘소가 B["hns.stay"]초 머무는 동안 다가가 잡는다. 놓치면 붕 날아간다.
- 하늘소(use): 손에 쥐고 귀에 대면 목을 비벼 "끽끽" 운다 — 기분이 좋아진다.
- 하늘소 줄(레시피: 하늘소·실): 다리에 실을 매어 빙빙 날린다(use). B["hns.kids"]m 안 이웃(봇)이 모여 구경하고 즐거워한다
  (하루 한 번 이웃마다 고마움, 외로움 가심).
- 기록: hns_caught, hns_missed, hns_squeaks, hns_flies.
"""
import math
import zlib

from ..config import B
from ..terrain import dist

BUG, TOY = "하늘소", "하늘소 줄"


class HaneulsoSystem:
    COMMANDS = {"hns_catch": ("_cmd_hns_catch", True)}

    def hns_season(self):
        return self.season == "여름" or (self.season == "가을" and self.season_day()[0] <= int(B["hns.autumn"]))

    def _hns_fire(self, p):
        for f in self.fires.values():
            if f.lit and f.fuel > 0 and dist(f.x, f.y, p.x, p.y) <= B["hns.fire"]:
                return f
        return None

    def _step_haneulso(self, dt):
        if not self.hns_season() or self.dark < B["hns.dark"]:
            return
        for p in self.people.values():
            if p.bot or not p.alive:
                continue
            bug = getattr(p, "hns_bug", None)
            if bug:
                if self.t >= bug[2]:
                    p.hns_bug = None
                    p.hns_missed = getattr(p, "hns_missed", 0) + 1
                    p.say("붕— 하늘소가 긴 더듬이를 흔들며 어둠 속으로 날아가 버렸다.", "info")
                continue
            if getattr(p, "hns_night", None) == self.day_no:
                continue
            f = self._hns_fire(p)
            if f is None:
                continue
            p._hns_wait = getattr(p, "_hns_wait", 0.0) + dt
            if p._hns_wait < B["hns.wait"]:
                continue
            p._hns_wait = 0.0
            p.hns_night = self.day_no
            h = zlib.crc32(f"hns:{p.id}:{self.day_no}".encode())
            a = math.radians(h % 360)
            r = 2.4 + (h >> 9) % 18 / 10.0
            p.hns_bug = [round(f.x + math.cos(a) * r, 1), round(f.y + math.sin(a) * r * 0.7, 1), self.t + B["hns.stay"]]
            p.say("부우웅— 불빛을 보고 커다란 벌레가 날아와 불 곁에 툭 내려앉았다. 더듬이가 제 몸보다 길다. 하늘소다! 날아가기 전에 살금 다가가 잡자.", "info")

    def _cmd_hns_catch(self, p, msg):
        bug = getattr(p, "hns_bug", None)
        if not bug:
            return p.say("잡을 하늘소가 없다.") or True
        if dist(bug[0], bug[1], p.x, p.y) > B["hns.reach"]:
            return p.say("조금 더 다가가자.") or True
        p.hns_bug = None
        got = p.add(BUG, 1)
        if not got:
            return p.say("가방이 꽉 찼다. 하늘소가 손을 빠져나가 날아갔다.") or True
        p.hns_caught = getattr(p, "hns_caught", 0) + 1
        p.say("등을 덥석 잡았다! 하늘소가 다리를 버둥거리며 끽끽 운다. 실을 매어 날리면 아이들이 좋아하겠다.", "good")
        return True

    def hns_use(self, p, item):
        if item == BUG:
            p.hns_squeaks = getattr(p, "hns_squeaks", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["hns.joy"] * 0.5)
            p.say("하늘소를 귀에 대 보았다. 끽, 끽— 목을 비비며 우는 소리가 간지럽다.", "good")
            return True
        if item != TOY:
            return False
        p.hns_flies = getattr(p, "hns_flies", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["hns.joy"])
        kids = 0
        for o in self.people.values():
            if not o.bot or not o.alive or o is p or dist(o.x, o.y, p.x, p.y) > B["hns.kids"]:
                continue
            kids += 1
            o.joy = max(getattr(o, "joy", 0.0), B["hns.joy"])
            key = f"_hns_thanked_{p.id}"
            if getattr(o, key, None) != self.day_no:
                setattr(o, key, self.day_no)
                o.bot.on_helped_fire(p)
        if hasattr(p, "lonely"):
            p.lonely = max(0.0, getattr(p, "lonely", 0.0) - B["hns.lonely"] * (1 + kids))
        tail = f" 이웃 {kids}명이 빙 둘러서서 고개를 빙빙 돌리며 깔깔 웃는다." if kids else " 혼자 보기 아깝다. 이웃 곁에서 날리면 좋겠다."
        p.say("실 끝에 매단 하늘소가 부웅 날개를 펴고 머리 위를 빙빙 돈다." + tail, "good")
        return True

    def hns_view(self, p):
        """[벌레 x, y, 남은 초] 내려앉았으면, 아니면 밤에 불 곁 기다리는 중이면 [None, None, 기다린 몫 0~1]."""
        if p.bot:
            return None
        bug = getattr(p, "hns_bug", None)
        if bug:
            return [bug[0], bug[1], round(max(0.0, bug[2] - self.t), 1)]
        if self.hns_season() and self.dark >= B["hns.dark"] and getattr(p, "hns_night", None) != self.day_no and self._hns_fire(p) is not None:
            return [None, None, round(min(1.0, getattr(p, "_hns_wait", 0.0) / max(1.0, B["hns.wait"])), 2)]
        return None
