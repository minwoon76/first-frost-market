"""강강술래 (백열셋째 장 "강강술래").

- 밤(어둠 0.5 넘게), 비바람 없는 하늘 아래 곁(B["gang.range"]m)에 B["gang.min"]명 넘게 모이면 손을 잡고 강강술래를 연다(ganggang).
  B["gang.time"]초 동안 모인 사람들이 둥글게 돌며(원 반지름 B["gang.radius"]m) 노래한다. 서버가 자리를 돌려 준다.
- 도는 동안 원 가운데 B["gang.ward"]m 안으로 다가오던 호랑이·늑대 떼는 노랫소리와 발 구름에 놀라 물러난다.
  도는 사람은 몸이 데워지고(체온 +B["gang.warm"]/초) 기쁨이 오래 간다.
- 추석(98장 chuseok) 보름달 밤이면 한 번 더 신이 나서 기쁨이 두 배, 기록 gang_chuseok.
- 하룻밤 한 번(여는 사람 기준). 기록: gang_count, gang_best(가장 많이 돈 사람 수), gang_wards, gang_chuseok.
- 원은 저장하지 않는다 (짧은 놀이). 스냅샷 "gg": [x, y, 사람 수, 남은 초, 반지름].
"""
import math

from ..config import B
from ..terrain import dist


class GanggangSystem:
    COMMANDS = {
        "ganggang": ("_cmd_ganggang", True),
    }

    def init_ganggang(self):
        self.gang_rings = {}
        self._gang_id = 0

    def gang_view(self):
        return [[round(r["x"], 1), round(r["y"], 1), len(r["members"]), round(r["until"] - self.t), B["gang.radius"]]
                for r in self.gang_rings.values()]

    def ganging(self, p):
        return any(p.id in r["members"] for r in self.gang_rings.values())

    def _cmd_ganggang(self, p, msg):
        if self.dark < 0.5:
            return p.say("강강술래는 달 뜬 밤에 돈다.")
        if self.weather in ("rain", "storm"):
            return p.say("비가 와서 달이 안 보인다. 갠 밤에 돌자.")
        if getattr(p, "gang_night", None) == self.night_index:
            return p.say("오늘 밤은 이미 한바탕 돌았다.")
        if self.ganging(p):
            return False
        crowd = [o for o in self.people.values() if o.active and o.alive and not o.downed and not self.ganging(o)
                 and dist(o.x, o.y, p.x, p.y) <= B["gang.range"]]
        if p not in crowd:
            crowd.append(p)
        if len(crowd) < B["gang.min"]:
            return p.say(f"손잡을 사람이 모자란다 ({len(crowd)}/{int(B['gang.min'])}명). 이웃 곁에서 열자.")
        cx = sum(o.x for o in crowd) / len(crowd)
        cy = sum(o.y for o in crowd) / len(crowd)
        self._gang_id += 1
        moon = self.chuseok()
        self.gang_rings[self._gang_id] = {"x": cx, "y": cy, "until": self.t + B["gang.time"], "members": [o.id for o in crowd],
                                          "owner": p.id, "a": 0.0, "moon": moon}
        p.gang_night = self.night_index
        p.gang_count = getattr(p, "gang_count", 0) + 1
        p.gang_best = max(getattr(p, "gang_best", 0), len(crowd))
        if moon:
            p.gang_chuseok = getattr(p, "gang_chuseok", 0) + 1
        for o in crowd:
            o.action = None
            o.mx = o.my = 0
            o.joy = max(getattr(o, "joy", 0.0), B["yut.joy"] * (2 if moon else 1))
            if o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                o.bot.chat_maybe("ganggang", 20)
        self.broadcast(("둥근 보름달 아래 " if moon else "") + f"{len(crowd)}명이 손을 잡고 강강술래를 돈다. 강강술래~", "info", cx, cy, 90)
        return p.say("앞소리를 메기니 다들 받는다. 강강~ 술래~ 손에 손을 잡고 돈다!" + (" 추석 보름달이 휘영청 밝다!" if moon else ""), "good")

    def _step_ganggang(self, dt):
        if not self.gang_rings:
            return
        for rid in list(self.gang_rings):
            r = self.gang_rings[rid]
            members = [self.people.get(i) for i in r["members"]]
            members = [o for o in members if o and o.alive and o.present and not o.downed]
            if self.t >= r["until"] or len(members) < 2 or self.weather in ("rain", "storm"):
                del self.gang_rings[rid]
                for o in members:
                    if not o.bot:
                        o.say("노래가 끝났다. 다리는 후들거려도 마음은 환하다.", "good")
                continue
            r["a"] += dt * B["gang.spin"]
            n = len(members)
            for i, o in enumerate(members):
                ang = r["a"] + i * 2 * math.pi / n
                o.x = r["x"] + math.cos(ang) * B["gang.radius"]
                o.y = r["y"] + math.sin(ang) * B["gang.radius"]
                o.facing = ang + math.pi / 2
                o.warmth = min(100.0, o.warmth + B["gang.warm"] * dt)
            for tg in self.tigers.values():
                if tg.state in ("prowl", "approach", "stalk") and dist(tg.x, tg.y, r["x"], r["y"]) < B["gang.ward"]:
                    self._tiger_flee(tg, members[0], 10)
                    own = self.people.get(r["owner"])
                    if own:
                        own.gang_wards = getattr(own, "gang_wards", 0) + 1
                    self.broadcast("강강술래 노랫소리에 어둠 속 호랑이가 멈칫하더니 돌아선다.", "info", r["x"], r["y"], 80)
            for w in getattr(self, "wolf_raids", {}).values():   # 늑대 떼(88장): 우리로 오던 떼가 물러간다
                if w["res"] == 0 and dist(w["x"], w["y"], r["x"], r["y"]) < B["gang.ward"]:
                    w["res"] = 1
