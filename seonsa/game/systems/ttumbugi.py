"""뜸부기 (육백일흔다섯째 장 "뜸부기").

- 여름, 물이 찬(물 ≥ B["farm.paddy_wet"]) 논에 벼가 자라 있으면(자람 ≥ B["tbg.grow"]) 뜸부기가 날아와 벼 포기 사이에 숨어 산다
  (논 Struct inv "뜸부기" = 1, 10초마다 B["tbg.rate"] 확률). 여름이 지나면 떠난다.
- 해 뜰 녘·해 질 녘(낮의 앞뒤 B["tbg.edge"] 몫)에만 "뜸북 뜸북" 운다. 낮엔 숨어 조용하다.
- 소리 듣기 (tbg_listen{id}): 우는 논 B["tbg.reach"]m 안에서 B["tbg.time"]초 동안 가만히 서 있으면 끝까지 듣는다.
  움직이면 뚝 그친다. 하루 한 번: 기쁨, 고향 그리움 −B["tbg.hyang"]. 세 번째로 들은 날엔 벼 사이로 붉은 이마가 언뜻 보인다.
- 뜸부기는 벼 벌레를 잡아먹는다: 뜸부기 사는 논엔 메뚜기 떼가 B["tbg.locust"]배로만 갉아먹는다 (locust.py → tbg_locust).
- 그런데 그 논에서 개구리를 잡으면(첨벙첨벙) 뜸부기가 놀라 날아가 그해엔 돌아오지 않는다 (gaeguri.py → tbg_scare).
  논 inv "뜸부기놀람" = 해. 배를 채울지, 뜸부기를 지킬지.
- 기록: tbg_heard(들은 날), tbg_seen(붉은 이마를 봤나), tbg_scared(놀라게 한 번).
"""
from ..config import B
from ..terrain import CYCLE, DAY_LEN, dist

TBG = "뜸부기"


class TtumbugiSystem:
    COMMANDS = {"tbg_listen": ("_cmd_tbg_listen", True)}

    def tbg_year(self):
        return ((self.day_no - 1) // 6 + 1) // 4

    def tbg_calling(self):
        """해 뜰 녘·해 질 녘인가."""
        k = (self.t % CYCLE) / DAY_LEN
        e = B["tbg.edge"]
        return k < e or 1.0 - e < k <= 1.0

    def _tbg_paddies(self):
        return [s for s in self.structs.values() if s.kind == "논" and s.inv.get(TBG)]

    def _step_ttumbugi(self, dt):
        self._tbg_acc = getattr(self, "_tbg_acc", 0.0) + dt
        if self._tbg_acc < 1.0:
            return
        step, self._tbg_acc = self._tbg_acc, 0.0
        self._tbg_listens()
        self._tbg_arr = getattr(self, "_tbg_arr", 0.0) + step
        if self._tbg_arr < 10.0:
            return
        self._tbg_arr = 0.0
        summer = self.season == "여름"
        yr = self.tbg_year()
        for s in self.structs.values():
            if s.kind != "논":
                continue
            if s.inv.get(TBG):
                if not summer or s.inv.get("물", 0) < B["farm.paddy_wet"] or not s.inv.get("볍씨"):
                    s.inv.pop(TBG, None)
                    self.structs_changed = True
                continue
            if not summer or s.inv.get("뜸부기놀람") == yr or not s.inv.get("볍씨"):
                continue
            if s.inv.get("물", 0) < B["farm.paddy_wet"] or s.inv.get("자람", 0) < B["tbg.grow"]:
                continue
            if self.rng.random() < B["tbg.rate"]:
                s.inv[TBG] = 1
                self.structs_changed = True
                o = self.people.get(s.owner)
                if o and o.active and not o.bot:
                    o.say("논 쪽에서 낯선 새 울음이 난다. 뜸북, 뜸북... 뜸부기가 벼 포기 사이에 깃들었다. 아침저녁으로 운다.", "good")

    def _tbg_listens(self):
        for p in self.people.values():
            L = getattr(p, "tbg_listen", None)
            if not L:
                continue
            sid, t0, x, y = L
            s = self.structs.get(sid)
            if not p.alive or not s or not s.inv.get(TBG) or not self.tbg_calling():
                p.tbg_listen = None
                p.say("울음이 그쳤다. 뜸부기는 아침저녁으로만 운다.")
                continue
            if dist(p.x, p.y, x, y) > 0.5:
                p.tbg_listen = None
                p.say("발소리에 뜸북 소리가 뚝 그쳤다. 가만히 서서 들어야 한다.")
                continue
            if self.t - t0 >= B["tbg.time"]:
                p.tbg_listen = None
                self._tbg_done(p, s)

    def _cmd_tbg_listen(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != "논" or not s.inv.get(TBG):
            near = [x for x in self._tbg_paddies() if dist(x.x, x.y, p.x, p.y) <= B["tbg.reach"]]
            s = near[0] if near else None
        if not s:
            return p.say("뜸부기 사는 논 곁에 서야 한다. 여름, 벼가 자란 물 찬 논에 깃든다.") or True
        if dist(s.x, s.y, p.x, p.y) > B["tbg.reach"]:
            return p.say("뜸부기 우는 논 곁으로 가자.") or True
        if getattr(p, "tbg_day", None) == self.day_no:
            return p.say("오늘은 뜸북 소리를 실컷 들었다. 내일 아침에 또 울겠지.") or True
        if not self.tbg_calling():
            return p.say("낮엔 벼 포기 사이에 숨어 조용하다. 해 뜰 녘이나 해 질 녘에 운다.") or True
        p.tbg_listen = (s.id, self.t, p.x, p.y)
        p.mx = p.my = 0.0
        p.say("논둑에 가만히 서서 귀를 기울인다...", "info")
        return True

    def _tbg_done(self, p, s):
        p.tbg_day = self.day_no
        p.tbg_heard = getattr(p, "tbg_heard", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["tbg.joy"])
        if hasattr(self, "_hyang_add"):
            self._hyang_add(p, -B["tbg.hyang"])
        n = 3 + (s.id * 7 + self.day_no) % 4
        call = ", ".join(["뜸북"] * n)
        if p.tbg_heard == 3 and not getattr(p, "tbg_seen", False):
            p.tbg_seen = True
            p.say(f"{call}... 벼 포기가 살랑 갈라지더니 붉은 이마를 한 잿빛 새가 고개를 쏙 내밀었다 숨는다. 뜸부기를 봤다!", "good")
            self.chr_add(f"{p.name}이(가) 논에서 숨어 우는 뜸부기의 붉은 이마를 보았다")
        else:
            p.say(f"{call}... 물 찬 논 한가운데서 뜸부기가 운다. 어디 숨었는지는 안 보인다." + (" 어릴 때 부르던 노래가 생각난다." if p.tbg_heard == 1 else ""), "good")

    def tbg_locust(self, f):
        """locust.py: 뜸부기 사는 논은 벌레가 덜 꼬인다."""
        return B["tbg.locust"] if f.kind == "논" and f.inv.get(TBG) else 1.0

    def tbg_scare(self, s, p):
        """gaeguri.py: 뜸부기 사는 논에서 개구리를 잡으면 뜸부기가 놀라 떠난다."""
        if not s.inv.get(TBG):
            return
        s.inv.pop(TBG, None)
        s.inv["뜸부기놀람"] = self.tbg_year()
        self.structs_changed = True
        p.tbg_scared = getattr(p, "tbg_scared", 0) + 1
        p.say("푸드덕! 벼 포기 사이에서 뜸부기가 놀라 날아갔다. 올여름엔 이 논에 안 돌아오겠다...", "warn")

    def tbg_view(self, p):
        """[논 id, x, y, 우는 때인가, 오늘 들었나, 듣는 중인가] — 가장 가까운 뜸부기 논, B["tbg.show"]m 안."""
        if p.bot:
            return None
        best, bd = None, B["tbg.show"]
        for s in self._tbg_paddies():
            d = dist(s.x, s.y, p.x, p.y)
            if d <= bd:
                best, bd = s, d
        if not best:
            return None
        return [best.id, best.x, best.y, 1 if self.tbg_calling() else 0,
                1 if getattr(p, "tbg_day", None) == self.day_no else 0, 1 if getattr(p, "tbg_listen", None) else 0]
