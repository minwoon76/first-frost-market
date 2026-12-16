"""둠벙 (육백스물넷째 장 "둠벙").

- 둠벙(Struct "둠벙", 레시피 돌 3 + 돌괭이, place "pond"): 밭 곁에 판 작은 웅덩이. 처음엔 물이 B["dbg.start"].
  비가 오면 빗물이 고이고(분마다 B["dbg.rain"]), 맑은 날에도 땅에서 물이 조금씩 스민다(B["dbg.seep"]). 가득 B["dbg.cap"].
  겨울엔 얼어서 그대로.
- 가뭄에 밭을 살린다: B["dbg.r"]m 안 밭 물기가 B["farm.jar_give_below"] 아래면 둠벙이 물을 대 준다 (farming dbg_topup, 물독 다음).
- 물이 B["dbg.life"] 넘게 B["dbg.days"]일 고여 있으면 개구리·물방개·미꾸라지가 깃든다 (inv "산 지" = 날 수).
  개구리가 벌레를 잡아 먹어 곁 밭 작물이 ×B["dbg.grow"] 빨리 자란다 (farming dbg_grow).
- 둠벙 건지기(dbg_scoop{id}): 깃든 둠벙에서 하루 한 번 미꾸라지 B["dbg.fish"]마리 (내 것만).
- 기록: dbg_built, dbg_scoops, dbg_saved(가뭄에 댄 물).
"""
from ..config import B
from ..terrain import dist

POND = "둠벙"


class DumbeongSystem:
    COMMANDS = {"dbg_scoop": ("_cmd_dbg_scoop", True)}

    def ponds(self):
        return [s for s in self.structs.values() if s.kind == POND]

    def dbg_built_note(self, p, name):
        """crafting: 둠벙을 팠다."""
        if name != POND:
            return
        p.dbg_built = getattr(p, "dbg_built", 0) + 1
        for s in self.ponds():
            if s.owner == p.id and "물" not in s.inv:
                s.inv["물"] = float(B["dbg.start"])
                s.inv["산 지"] = 0
                s.inv["날"] = self.day_no
        self.structs_changed = True
        if p.dbg_built == 1 and not p.bot:
            p.say("돌괭이로 밭 곁에 웅덩이를 팠다. 바닥을 다지고 가장자리에 돌을 둘렀다. 비가 오면 물이 고이고, 가물면 밭에 물을 대 준다. 물이 고여 있으면 개구리가 찾아온다.", "good")

    def _step_dumbeong(self, dt):
        self._dbg_acc = getattr(self, "_dbg_acc", 0.0) + dt
        if self._dbg_acc < 30.0:
            return
        mins = self._dbg_acc / 60.0
        self._dbg_acc = 0.0
        if self.season == "겨울":
            return
        wet = self.weather in ("rain", "storm")
        cap = float(B["dbg.cap"])
        for s in self.ponds():
            w0 = s.inv.get("물", 0.0)
            w = min(cap, w0 + (B["dbg.rain"] if wet else B["dbg.seep"]) * mins)
            s.inv["물"] = round(w, 1)
            if int(w) // 25 != int(w0) // 25:
                self.structs_changed = True
            d = s.inv.get("날", self.day_no)
            if d != self.day_no:   # 하루 지날 때마다 산 지 세기
                s.inv["날"] = self.day_no
                if w >= B["dbg.life"]:
                    s.inv["산 지"] = s.inv.get("산 지", 0) + (self.day_no - d)
                    if s.inv["산 지"] >= B["dbg.days"] and s.inv["산 지"] - (self.day_no - d) < B["dbg.days"]:
                        o = self.people.get(s.owner)
                        if o and o.active and not o.bot:
                            o.say("둠벙에서 개구리 우는 소리가 난다. 물방개가 헤엄치고 미꾸라지가 진흙을 들쑤신다. 둠벙이 살아났다!", "good")
                        self.structs_changed = True
                else:
                    s.inv["산 지"] = 0

    def dbg_alive(self, s):
        return s.inv.get("산 지", 0) >= B["dbg.days"] and s.inv.get("물", 0) >= B["dbg.life"]

    def dbg_topup(self, s, w, winter):
        """farming: 마른 밭 곁 둠벙이 물을 댄다."""
        if winter or w >= B["farm.jar_give_below"]:
            return w
        for pd in self.ponds():
            if pd.inv.get("물", 0) >= 1 and dist(pd.x, pd.y, s.x, s.y) <= B["dbg.r"]:
                give = min(pd.inv["물"], 100.0 - w)
                pd.inv["물"] = round(pd.inv["물"] - give, 1)
                o = self.people.get(pd.owner)
                if o:
                    o.dbg_saved = round(getattr(o, "dbg_saved", 0.0) + give, 1)
                self.structs_changed = True
                return w + give
        return w

    def dbg_grow(self, s):
        """farming: 살아난 둠벙 곁 밭은 개구리가 벌레를 잡아 잘 자란다."""
        for pd in self.ponds():
            if dist(pd.x, pd.y, s.x, s.y) <= B["dbg.r"] and self.dbg_alive(pd):
                return B["dbg.grow"]
        return 1.0

    def _cmd_dbg_scoop(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind not in (POND, "연못") or dist(s.x, s.y, p.x, p.y) > B["dbg.reach"]:
            return p.say("둠벙 곁으로 가자.") or True
        if s.owner != p.id:
            return p.say("남의 둠벙이다. 함부로 건지면 안 된다.") or True
        eel = s.inv.get("장어", 0) > 0   # 뱀장어 (baemjangeo.py)
        if not self.dbg_alive(s) and not eel:
            return p.say("아직 둠벙에 아무것도 안 산다. 물이 고여 며칠 지나야 한다.") or True
        if s.inv.get("건진 날") == self.day_no and not eel:
            return p.say("오늘은 건졌다. 둠벙 식구를 다 건지면 개구리도 떠난다.") or True
        if eel:
            self.bje_scoop(p, s)
        if not self.dbg_alive(s) or s.inv.get("건진 날") == self.day_no:
            return True
        if self.gmc_block(p, s):   # 가물치 (gamulchi.py)
            return True
        n = int(B["dbg.fish"])
        got = p.add("미꾸라지", n)
        if got <= 0:
            return p.say("가방이 꽉 찼다.") or True
        s.inv["건진 날"] = self.day_no
        p.dbg_scoops = getattr(p, "dbg_scoops", 0) + 1
        p.out.append({"k": "got", "m": f"+미꾸라지 {got}", "item": "미꾸라지"})
        p.say(f"소쿠리로 둠벙 바닥을 훑었다. 미끌미끌한 미꾸라지가 {got}마리! 개구리가 폴짝 뛰어 달아난다.", "good")
        return True
