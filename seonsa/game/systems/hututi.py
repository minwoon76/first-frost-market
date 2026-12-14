"""후투티 (육백여든둘째 장 "후투티").

- 봄·여름 낮, 땅강아지 굴 자국(밭 inv "땅강아지길", 656장)이 있는 밭엔 후투티가 날아든다 (10초마다 B["htt.rate"]).
  오렌지빛 머리깃을 부채처럼 접었다 폈다 하며 긴 부리로 흙을 쿡쿡 쑤셔 땅강아지를 잡아먹는다 (밭 inv "후투티" = 내려앉은 때).
- 겁이 많다: 누가 B["htt.shy"]m 안으로 다가오면 머리깃을 쫙 펴고 "훗훗훗" 날아가 버린다 (그날은 그 밭에 안 온다).
  B["htt.stay"]초를 방해받지 않으면 땅강아지를 다 잡아 굴 자국이 사라진다 (htt_cleared).
- 멀찍이 지켜보기 (htt_look): B["htt.shy"]~B["htt.far"]m 사이에서, 하루 한 번. 기쁨, 고향 그리움 −B["htt.hyang"].
- 기록: htt_looks, htt_cleared(내 밭 굴을 치워 준 번), htt_scared(가까이 가서 쫓은 번).
"""
from ..config import B
from ..terrain import CYCLE, DAY_LEN, dist

KEY, MARK, OFF = "후투티", "땅강아지길", "후투티놀람"


class HututiSystem:
    COMMANDS = {"htt_look": ("_cmd_htt_look", True)}

    def _htt_season(self):
        return self.season in ("봄", "여름") and self.t % CYCLE < DAY_LEN

    def _step_hututi(self, dt):
        self._htt_acc = getattr(self, "_htt_acc", 0.0) + dt
        if self._htt_acc < 1.0:
            return
        step, self._htt_acc = self._htt_acc, 0.0
        self._htt_arr = getattr(self, "_htt_arr", 0.0) + step
        arrive = self._htt_arr >= 10.0
        if arrive:
            self._htt_arr = 0.0
        on = self._htt_season()
        for s in self.structs.values():
            if s.kind != "밭":
                continue
            t0 = s.inv.get(KEY)
            if t0 is None:
                if on and arrive and s.inv.get(MARK) and s.inv.get(OFF) != self.day_no and self.rng.random() < B["htt.rate"]:
                    s.inv[KEY] = self.t
                    self.structs_changed = True
                continue
            if not on or not s.inv.get(MARK):
                s.inv.pop(KEY, None)
                self.structs_changed = True
                continue
            near = next((p for p in self.people.values() if p.alive and p.active and dist(p.x, p.y, s.x, s.y) <= B["htt.shy"]), None)
            if near:
                s.inv.pop(KEY, None)
                s.inv[OFF] = self.day_no
                self.structs_changed = True
                if not near.bot:
                    near.htt_scared = getattr(near, "htt_scared", 0) + 1
                    near.say("밭에서 머리깃을 부채처럼 쫙 편 새가 \"훗훗훗\" 하고 날아가 버렸다. 후투티였다. 땅강아지 잡던 참이었는데…", "warn")
                continue
            if self.t - t0 >= B["htt.stay"]:
                s.inv.pop(KEY, None)
                s.inv.pop(MARK, None)
                self.structs_changed = True
                o = self.people.get(s.owner)
                if o:
                    o.htt_cleared = getattr(o, "htt_cleared", 0) + 1
                    if o.active and not o.bot:
                        o.out.append({"k": "good", "m": "후투티가 밭 흙을 쿡쿡 쑤셔 땅강아지를 다 잡아먹고 날아갔다. 굴 자국이 사라졌다!", "x": s.x, "y": s.y})

    def _htt_fields(self, p, lo, hi):
        return [s for s in self.structs.values() if s.kind == "밭" and s.inv.get(KEY) is not None and lo < dist(s.x, s.y, p.x, p.y) <= hi]

    def _cmd_htt_look(self, p, msg):
        f = self._htt_fields(p, B["htt.shy"], B["htt.far"])
        if not f:
            return p.say("후투티 내려앉은 밭을 멀찍이서 보자. 너무 다가가면 날아간다.") or True
        if getattr(p, "htt_look_day", None) == self.day_no:
            return p.say("오늘은 실컷 봤다.") or True
        p.htt_look_day = self.day_no
        p.htt_looks = getattr(p, "htt_looks", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["htt.joy"])
        if hasattr(self, "_hyang_add"):
            self._hyang_add(p, -B["htt.hyang"])
        p.say("오렌지빛 머리깃을 접었다 폈다, 긴 부리로 흙을 쿡 — 땅강아지를 물고 고개를 젖혀 꿀꺽. 얼룩 날개 후투티다. 저 녀석, 밭일 거드는구나.", "good")
        if p.htt_looks == 1:
            self.chr_add(f"{p.name}이(가) 밭에서 땅강아지 잡는 후투티를 지켜보았다")
        return True

    def htt_view(self, p):
        """[[밭 x, y, 내려앉은 지 초]...], 지켜볼 수 있나 — B["htt.show"]m 안."""
        if p.bot:
            return None
        out = [[s.x, s.y, round(self.t - s.inv[KEY], 1)] for s in self.structs.values()
               if s.kind == "밭" and s.inv.get(KEY) is not None and dist(s.x, s.y, p.x, p.y) <= B["htt.show"]]
        if not out:
            return None
        can = 1 if getattr(p, "htt_look_day", None) != self.day_no and self._htt_fields(p, B["htt.shy"], B["htt.far"]) else 0
        return [out, can]
