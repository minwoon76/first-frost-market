"""수달 (이백쉰일곱째 장 "수달").

- 강이 얼지 않은 날, 사람 사는 강가 언저리 여울 한 곳에 수달 한 쌍이 논다 (otter_view → wx.otter [x, y, 둑 쪽]).
  날이 바뀌면 자리를 옮긴다. 곁(B["otter.see"]m)에 처음 온 날 알린다 (otter_seen).
- 수달이 노는 여울은 물고기가 모인 곳: 수달 곁(B["otter.r"]m)에서 낚으면 입질 ×B["otter.bite"] (otter_bite, otter_fish).
- 봄엔 수달이 잡은 물고기를 강둑에 죽 늘어놓는다 (달제어, 獺祭魚). 둑에서 하루 한 번 한 마리 주울 수 있다 (otter_pick).
- 밤이 들면 B["otter.steal"] 확률로 수달 곁(B["otter.r"]×2 m) 통발 하나에서 물고기 한 마리를 훔쳐 먹는다 (struct inv "수달" = 그날).
- 기록: otter_seen, otter_fish, otter_picks, otter_pick_day, otter_lost, otter_day.
"""
from ..config import B
from ..terrain import dist, river_x, river_w

FISH = "물고기"


class SudalSystem:
    COMMANDS = {"otter_pick": ("_cmd_otter_pick", True)}

    def otter_spot(self):
        """오늘 수달 자리 {x, y, side} 또는 None. 강이 얼면 없다."""
        if self.river_frozen:
            return None
        o = getattr(self, "_otter", None)
        if o and o["day"] == self.day_no:
            return o
        hs = [q for q in self.people.values() if q.active and q.alive and not q.bot]
        if not hs:
            return o if o and o["day"] == self.day_no else None
        q = min(hs, key=lambda q: (abs(q.x - river_x(q.y)), q.id))
        h = (self.day_no * 2654435761 + 97) & 0xffff
        y = q.y + (h % 41) - 20
        rx, rw = river_x(y), river_w(y)
        side = 1 if q.x >= rx else -1
        o = {"day": self.day_no, "x": rx + side * (rw / 2 - 2.0), "y": float(y), "side": side}
        self._otter = o
        return o

    def otter_bank(self, o):
        return o["x"] + o["side"] * 3.0, o["y"]

    def otter_view(self):
        o = self.otter_spot() if not self.river_frozen else None
        return [round(o["x"], 1), round(o["y"], 1), o["side"]] if o else None

    def otter_near(self, p, r=None):
        o = self.otter_spot() if not self.river_frozen else None
        return bool(o) and dist(p.x, p.y, o["x"], o["y"]) <= (B["otter.r"] if r is None else r)

    def otter_bite(self, p):
        return B["otter.bite"] if self.otter_near(p) else 1.0

    def otter_fish(self, p, k):
        if k > 1.0:
            p.otter_fish = getattr(p, "otter_fish", 0) + 1
            if p.otter_fish == 1:
                p.say("수달이 노는 여울이라 물고기가 많다. 수달은 물고기 있는 곳을 안다.", "good")

    def _step_sudal(self, dt):
        acc = getattr(self, "_otter_acc", 0.0) + dt
        if acc < 3.0:
            self._otter_acc = acc
            return
        self._otter_acc = 0.0
        o = self.otter_spot()
        if not o:
            return
        for p in self.people.values():
            if p.bot or not p.active or not p.alive or getattr(p, "otter_day", None) == self.day_no:
                continue
            if dist(p.x, p.y, o["x"], o["y"]) <= B["otter.see"]:
                p.otter_day = self.day_no
                p.otter_seen = getattr(p, "otter_seen", 0) + 1
                spring = self.season == "봄"
                p.say("여울에서 수달 한 쌍이 미끄러지듯 헤엄친다. 수달 노는 곳엔 물고기가 많다." + (" 둑엔 수달이 잡아 늘어놓은 물고기가 줄지어 있다 (달제어)." if spring else ""), "good")
        if self.dark >= 0.5 and getattr(self, "_otter_night", None) != self.day_no:
            self._otter_night = self.day_no
            if self.rng.random() >= B["otter.steal"]:
                return
            traps = [s for s in self.structs.values() if s.kind == "통발" and s.inv.get(FISH, 0) > 0
                     and dist(s.x, s.y, o["x"], o["y"]) <= B["otter.r"] * 2]
            if not traps:
                return
            s = min(traps, key=lambda s: (dist(s.x, s.y, o["x"], o["y"]), s.id))
            s.inv[FISH] -= 1
            if s.inv[FISH] <= 0:
                del s.inv[FISH]
            s.inv["수달"] = self.day_no
            self.structs_changed = True
            ow = self.people.get(s.owner)
            if ow:
                ow.otter_lost = getattr(ow, "otter_lost", 0) + 1
                if ow.active:
                    ow.out.append({"k": "info", "m": "밤새 통발 쪽에서 첨벙 소리가 났다. 수달이 통발 물고기를 하나 훔쳐 먹은 모양이다."})

    def otter_pick_open(self, p):
        o = self.otter_spot()
        return bool(o) and self.season == "봄" and getattr(p, "otter_pick_day", None) != self.day_no

    def _cmd_otter_pick(self, p, msg):
        o = self.otter_spot()
        if not o:
            return p.say("수달이 보이지 않는다.")
        if self.season != "봄":
            return p.say("수달이 물고기를 둑에 늘어놓는 건 봄 한철이다.")
        if getattr(p, "otter_pick_day", None) == self.day_no:
            return p.say("오늘은 이미 하나 얻었다. 나머지는 수달 몫으로 두자.")
        bx, by = self.otter_bank(o)
        if dist(p.x, p.y, bx, by) > B["otter.reach"]:
            return p.say("수달이 물고기를 늘어놓은 강둑으로 가야 한다.")
        if p.add(FISH) == 0:
            return p.say("가방이 꽉 찼다.", "warn")
        p.otter_pick_day = self.day_no
        p.otter_picks = getattr(p, "otter_picks", 0) + 1
        p.out.append({"k": "got", "m": "+물고기", "item": FISH})
        p.say("수달이 제사 지내듯 늘어놓은 물고기 하나를 얻었다. 나머지는 수달 몫으로 두자.", "good")
        return True
