"""두루미 (오백여든여섯째 장 "두루미").

- 겨울 낮이면 마을 남쪽 강가 너른 풀밭(DRU)에 두루미 떼가 내려와 겨울을 난다. 처음 B["dru.see"]m 안에 오면 알아본다.
  두루미는 몹시 겁이 많다: 숨지 않은 사람이 B["dru.flee"]m 안으로 오면 떼가 한꺼번에 날아올라 그날은 돌아오지 않는다 (모두에게).
- 엎드려 기다리기 (dru_hide, 떼에서 B["dru.flee"]~B["dru.far"]m, 그날 아직 못 봤을 때):
  꼼짝 않고 B["dru.wait"]초를 버티면 (B["dru.still"]m 넘게 움직이면 풀린다) 두루미가 경계를 풀고
  가까이서 날개를 펴고 춤을 춘다. 기쁨 B["dru.joy"]초, 향수 -B["dru.hyang"]. 처음 보면 마을 이야기에 남는다.
- B["dru.learn"]번 보면 학춤을 익힌다. 학춤 추기 (dru_dance, 불가에서 곁(B["dru.r"]m)의 아는 주민 앞, 하루 한 번):
  두 팔을 날개처럼 펴고 겅중겅중 — 주민마다 정 +1, 외로움 -B["dru.chat"].
- 기록: dru_seen, dru_day, dru_watches, dru_dance, dru_dance_day, dru_dances. 마을: dru_fled_day.
"""
from ..config import B
from ..terrain import dist, river_w, river_x

DRU_Y = 900.0


class DurumiSystem:
    COMMANDS = {"dru_hide": ("_cmd_dru_hide", True), "dru_dance": ("_cmd_dru_dance", True)}

    def dru_spot(self):
        return round(river_x(DRU_Y) + river_w(DRU_Y) / 2 + 14, 1), DRU_Y

    def dru_here(self):
        return self.season == "겨울" and self.dark < 0.4 and getattr(self, "dru_fled_day", None) != self.day_no

    def _dru_band(self, p):
        x, y = self.dru_spot()
        d = dist(x, y, p.x, p.y)
        return B["dru.flee"] <= d <= B["dru.far"]

    def _cmd_dru_hide(self, p, msg):
        if not self.dru_here():
            return p.say("두루미 떼가 보이지 않는다. 겨울 낮에 남쪽 강가 풀밭으로 내려온다.") or True
        if getattr(p, "dru_day", None) == self.day_no:
            return p.say("오늘은 벌써 실컷 봤다. 두루미도 쉬어야지.") or True
        if not self._dru_band(p):
            return p.say(f"너무 가까우면 날아가고 너무 멀면 안 보인다. {int(B['dru.flee'])}~{int(B['dru.far'])}걸음쯤에서 엎드리자.") or True
        p.dru_hide = {"t": self.t, "x": p.x, "y": p.y}
        p.say("마른 풀숲에 납작 엎드렸다. 숨소리도 죽이고 꼼짝 말자...", "info")
        return True

    def _cmd_dru_dance(self, p, msg):
        if not getattr(p, "dru_dance", None):
            return p.say("학춤을 아직 모른다. 두루미가 춤추는 걸 몇 번 더 보자.") or True
        if getattr(p, "dru_dance_day", None) == self.day_no:
            return p.say("오늘은 벌써 한바탕 췄다. 다리가 뻐근하다.") or True
        mates = [o for o in self.people.values() if o is not p and o.alive and o.active and o.bot and o.id in p.known
                 and dist(o.x, o.y, p.x, p.y) <= B["dru.r"]]
        if not self.fire_at(p.x, p.y) or not mates:
            return p.say("불가에 이웃이 모였을 때 추자.") or True
        p.dru_dance_day = self.day_no
        p.dru_dances = getattr(p, "dru_dances", 0) + 1
        for o in mates:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        self.lonely_ease(p, B["dru.chat"])
        p.joy = max(getattr(p, "joy", 0.0), B["dru.joy"])
        names = ", ".join(o.name for o in mates[:3])
        p.say(f"두 팔을 날개처럼 펴고 한 발을 들고 겅중겅중, 고개를 까딱까딱. {names}이(가) 손뼉을 치며 깔깔 웃더니 따라 춘다. 불가가 들썩인다.", "good")
        return True

    def _step_durumi(self, dt):
        self._dru_acc = getattr(self, "_dru_acc", 0.0) + dt
        if self._dru_acc < 1.0:
            return
        self._dru_acc = 0.0
        if not self.dru_here():
            for p in self.people.values():
                if getattr(p, "dru_hide", None):
                    p.dru_hide = None
            return
        x, y = self.dru_spot()
        for p in self.people.values():
            if p.bot or not p.alive or not p.active:
                continue
            d = dist(x, y, p.x, p.y)
            if not getattr(p, "dru_seen", None) and d <= B["dru.see"]:
                p.dru_seen = self.day_no
                p.say("강가 풀밭에 하얀 새 떼가 내려앉아 있다. 머리 꼭대기가 빨간 두루미다! 겁이 많다니 살금살금 다가가 엎드려 보자.", "info")
            h = getattr(p, "dru_hide", None)
            if h:
                if dist(h["x"], h["y"], p.x, p.y) > B["dru.still"]:
                    p.dru_hide = None
                    p.say("들썩이는 바람에 숨기가 풀렸다. 두루미들이 고개를 쳐들고 이쪽을 본다.")
                elif self.t - h["t"] >= B["dru.wait"]:
                    p.dru_hide = None
                    self._dru_seen_dance(p)
                continue
            if d < B["dru.flee"]:
                self.dru_fled_day = self.day_no
                for q in self.people.values():
                    if not q.bot and q.active and dist(x, y, q.x, q.y) <= B["dru.see"]:
                        q.dru_hide = None
                        q.say("끼룩끼룩! 두루미 떼가 놀라 한꺼번에 날아올랐다. 오늘은 돌아오지 않겠다.", "warn")
                return

    def _dru_seen_dance(self, p):
        p.dru_day = self.day_no
        p.dru_watches = getattr(p, "dru_watches", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["dru.joy"])
        if hasattr(self, "_hyang_add"):
            self._hyang_add(p, -B["dru.hyang"])
        if p.dru_watches == 1:
            self.chr_add(f"{p.name}이(가) 겨울 강가에서 두루미 춤을 보았다")
        line = "두루미 두 마리가 마주 보고 날개를 활짝 펴더니, 겅중겅중 뛰며 고개를 숙였다 젖혔다 춤을 춘다. 끼루룩- 맑은 소리가 겨울 하늘에 퍼진다."
        if p.dru_watches >= int(B["dru.learn"]) and not getattr(p, "dru_dance", None):
            p.dru_dance = 1
            line += " 몇 번을 보니 몸이 저절로 따라 한다. 학춤을 익혔다! 불가에서 이웃들 앞에 춰 보자."
        p.say(line, "good")

    def dru_view(self, p):
        """[x, y, 떼가 있나, 숨을 수 있나, 숨은 지 몫(0~1, 안 숨었으면 -1), 오늘 봤나]."""
        x, y = self.dru_spot()
        if p.bot or self.season != "겨울" or dist(x, y, p.x, p.y) > 140:
            return None
        h = getattr(p, "dru_hide", None)
        here = self.dru_here()
        seen = getattr(p, "dru_day", None) == self.day_no
        can = here and not seen and not h and self._dru_band(p)
        prog = round(min(1.0, (self.t - h["t"]) / max(1.0, B["dru.wait"])), 2) if h else -1
        return [x, y, 1 if here else 0, 1 if can else 0, prog, 1 if seen else 0]

    def dru_can_dance(self, p):
        return (not p.bot and getattr(p, "dru_dance", None) and getattr(p, "dru_dance_day", None) != self.day_no
                and self.fire_at(p.x, p.y)
                and any(o is not p and o.alive and o.active and o.bot and o.id in p.known and dist(o.x, o.y, p.x, p.y) <= B["dru.r"]
                        for o in self.people.values()))
