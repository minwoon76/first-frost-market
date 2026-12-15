"""남사당 놀이 (팔백두째 장 "남사당패").

- B["nsd.every"]일마다(보부상·약장수·엿장수와 엇갈려) 낮에 떠돌이 남사당패가 사람 사는 집 곁에 판을 벌인다
  (Struct "남사당패", 주인 없음). 꽹과리·장구 소리가 B["nsd.hear"]m 밖까지 울린다. 해 질 녘이나 날이 바뀌면 떠난다.
- 판은 마당놀이 여섯 마당을 B["nsd.act"]초마다 돌아가며 논다: 풍물·버나·살판·어름·덧뵈기·덜미.
- 구경 (_step_namsadang, 10초마다): 판 곁(B["nsd.crowd"]m)에 있으면 웃고 박수 친다 — 기쁨이 B["nsd.joy"]씩 오르고
  외로움이 가신다 (lonely_ease). 곁 주민 수만큼 판이 흥겨워 기쁨이 더 오른다 (B["nsd.crowd_k"]).
  B["nsd.watch"]초 넘게 구경하면 "남사당 놀이를 봤다" (nsd_seen).
- 행하 (nsd_tip): 조가비 B["nsd.tip"]를 판에 던지면 꼭두쇠가 "어이 손님, 버나 한번 돌려 보시오!" 하고 접시와 막대를 건넨다.
- 버나 돌리기 (nsd_spin): 행하를 낸 날, 막대 끝에 접시를 올려 돌린다. 될 확률 B["nsd.spin"] + 해 본 번 × B["nsd.spin_up"].
  돌리면 구경꾼이 와— 하고 환호한다 (기쁨 가득, 연대기 첫 번만, 별명 "버나 돌린"). 떨어뜨리면 와르르 웃음.
- 기록: nsd_seen(본 날 수), nsd_watch(오늘 본 초), nsd_tips, nsd_tries, nsd_spun, nsd_tip_day.
"""
import math

from ..config import B
from ..terrain import CLIFF, WATER, dist, in_wreck
from .village import struct_role

TROUPE = "남사당패"
ACTS = (
    ("풍물", "꽹과리가 깨갱깨갱, 장구가 덩덕쿵! 상모 끝 긴 끈이 허공에 동그라미를 그린다."),
    ("버나", "막대 끝 접시가 팽팽 돈다. 휙 던져 올렸다 받아도 그대로 돈다!"),
    ("살판", "땅재주꾼이 공중제비를 넘는다. 잘하면 살판, 못하면 죽을판!"),
    ("어름", "줄 위의 어름사니가 부채를 펴 들고 걷다가 털썩 앉았다 튀어 오른다. 아슬아슬하다."),
    ("덧뵈기", "탈을 쓴 말뚝이가 양반을 놀려 먹는다. 구경꾼들이 배꼽을 잡는다."),
    ("덜미", "꼭두각시 박첨지가 고개를 까딱까딱. 목소리를 바꿔 가며 우스갯소리를 한다."),
)


class NamsadangSystem:
    COMMANDS = {"nsd_tip": ("_cmd_nsd_tip", True), "nsd_spin": ("_cmd_nsd_spin", True)}

    def nsd_here(self):
        return next((s for s in self.structs.values() if s.kind == TROUPE), None)

    def nsd_day(self):
        every = max(3, int(B["nsd.every"]))
        return self.day_no % every == every - 1 and self.dark < 0.4

    def nsd_act(self):
        return ACTS[int(self.t // max(10.0, B["nsd.act"])) % len(ACTS)]

    def _nsd_near(self, p, s, r=None):
        return s is not None and dist(s.x, s.y, p.x, p.y) <= (r or B["nsd.crowd"])

    def _nsd_leave(self, s):
        del self.structs[s.id]
        self.structs_changed = True
        for p in self.people.values():
            if p.active and not p.bot and dist(p.x, p.y, s.x, s.y) <= B["nsd.hear"]:
                p.out.append({"k": "info", "m": "깨갱깨갱… 남사당패가 짐을 지고 다음 마을로 떠난다. 꽹과리 소리가 멀어진다."})

    def _step_namsadang(self, dt):
        acc = getattr(self, "_nsd_acc", 0.0) + dt
        if acc < 10.0:
            self._nsd_acc = acc
            return
        self._nsd_acc = 0.0
        s = self.nsd_here()
        if s and (s.inv.get("날") != self.day_no or self.dark >= 0.5):
            self._nsd_leave(s)
            return
        if s:
            self._nsd_show(s, acc)
            return
        if getattr(self, "_nsd_day", None) == self.day_no or not self.nsd_day():
            return
        if not any(q.active and not q.bot for q in self.people.values()):
            return
        homes = [h for h in self.structs.values() if struct_role(h.kind) == "shelter" and h.owner is not None
                 and (o := self.people.get(h.owner)) and o.alive and not o.bot]
        if not homes:
            return
        self._nsd_day = self.day_no
        h = max(homes, key=lambda h: (sum(1 for q in self.people.values() if q.active and dist(q.x, q.y, h.x, h.y) <= 40), h.id))
        for k in range(8):
            a = k * math.pi / 4 + 0.3
            x, y = h.x + math.cos(a) * 9.0, h.y + math.sin(a) * 9.0
            if self.cell(x, y) not in (WATER, CLIFF) and not in_wreck(x, y) and not any(dist(o.x, o.y, x, y) < 3.0 for o in self.structs.values()):
                break
        else:
            return
        s = self._new_struct(TROUPE, x, y)
        s.inv["날"] = self.day_no
        self.structs_changed = True
        for p in self.people.values():
            if p.active and not p.bot and dist(p.x, p.y, s.x, s.y) <= B["nsd.hear"]:
                p.say("깨갱깨갱 덩덕쿵! 남사당패가 왔다. 꽹과리·장구 소리에 온 마을이 들썩인다. 구경 가자!", "info")

    def _nsd_show(self, s, secs):
        crowd = [o for o in self.people.values() if o.alive and o.active and self._nsd_near(o, s)]
        if not crowd:
            return
        name, line = self.nsd_act()
        fresh = s.inv.get("마당") != name
        if fresh:
            s.inv["마당"] = name
            self.structs_changed = True
        lift = B["nsd.joy"] + B["nsd.crowd_k"] * (len(crowd) - 1)
        for p in crowd:
            if p.bot:
                continue
            if getattr(p, "nsd_watch_day", None) != self.day_no:
                p.nsd_watch_day, p.nsd_watch = self.day_no, 0.0
            before = p.nsd_watch
            p.nsd_watch += secs
            p.joy = min(100.0, getattr(p, "joy", 0.0) + lift)
            self.lonely_ease(p, 1)   # 외로움 (oeroum.py)
            if before < B["nsd.watch"] <= p.nsd_watch:
                p.nsd_seen = getattr(p, "nsd_seen", 0) + 1
            if fresh or before == 0:
                p.out.append({"k": "good", "m": f"[{name}] {line}" + (f" (구경꾼 {len(crowd)})" if len(crowd) > 1 else "")})

    def _cmd_nsd_tip(self, p, msg):
        s = self.nsd_here()
        if not self._nsd_near(p, s):
            return p.say("남사당 판 곁에서 행하를 던진다.") or True
        if getattr(p, "nsd_tip_day", None) == self.day_no:
            return p.say("오늘 행하는 벌써 냈다. 꼭두쇠가 고개를 숙인다.") or True
        n = int(B["nsd.tip"])
        if p.inv.get("조가비", 0) < n:
            return p.say(f"행하로 던질 조가비 {n}개가 없다.") or True
        p.take("조가비", n)
        p.nsd_tip_day = self.day_no
        p.nsd_tips = getattr(p, "nsd_tips", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["nsd.tip_joy"])
        p.say(f"조가비 {n}개를 판에 던졌다. 꼭두쇠가 \"얼씨구, 고맙소!\" 하더니 접시와 막대를 내민다. \"손님, 버나 한번 돌려 보시오!\"", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 남사당 판에 행하를 던졌다. 얼씨구!", p.x, p.y)
        return True

    def nsd_spin_chance(self, p):
        return min(0.95, B["nsd.spin"] + getattr(p, "nsd_tries", 0) * B["nsd.spin_up"])

    def _cmd_nsd_spin(self, p, msg):
        s = self.nsd_here()
        if not self._nsd_near(p, s):
            return p.say("남사당 판에서 버나를 돌린다.") or True
        if getattr(p, "nsd_tip_day", None) != self.day_no:
            return p.say("꼭두쇠가 접시를 안 내준다. 행하부터 던지자.") or True
        ok = self.rng.random() < self.nsd_spin_chance(p)
        p.nsd_tries = getattr(p, "nsd_tries", 0) + 1
        if not ok:
            p.say("막대 끝에 접시를 올려 휙 돌렸는데… 비틀비틀 와장창! 구경꾼들이 와르르 웃는다. 다시 해 보자.", "info")
            return True
        p.nsd_spun = getattr(p, "nsd_spun", 0) + 1
        p.joy = 100.0
        p.say("막대 끝에서 접시가 팽팽 돈다! 휙 던져 올렸다 받아도 그대로 돈다. 구경꾼들이 와— 환호한다. 버나재비가 엄지를 척.", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 남사당 판에서 버나를 멋지게 돌린다! 와—", p.x, p.y)
        if p.nsd_spun == 1:
            self.chr_add(f"{p.name}이(가) 떠돌이 남사당 판에서 버나를 돌려 박수를 받았다")
        return True

    def nsd_view(self, p):
        s = self.nsd_here()
        if not s or not p or p.bot or dist(s.x, s.y, p.x, p.y) > B["nsd.hear"]:
            return None
        return {"id": s.id, "act": self.nsd_act()[0], "tip": int(B["nsd.tip"]), "tipped": 1 if getattr(p, "nsd_tip_day", None) == self.day_no else 0,
                "watch": int(getattr(p, "nsd_watch", 0)) if getattr(p, "nsd_watch_day", None) == self.day_no else 0,
                "spun": getattr(p, "nsd_spun", 0)}
