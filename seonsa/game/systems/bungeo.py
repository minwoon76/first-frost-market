"""붕어 기르기 (삼백열일곱째 장 "붕어").

- 연못(yeonmot.py)에 산 물고기를 풀어 기른다 (명령 bung_put{id}, 가방의 물고기 1 → 연못 inv "붕어", 많아야 B["bung.cap"]).
  남의 연못에도 풀어 줄 수 있다.
- 겨울만 빼고 하루에 한 번, 붕어가 둘 넘게 있으면 B["bung.breed"] 확률로 새끼를 쳐서 한 마리 는다.
- 주인은 붕어를 건져 먹는다 (명령 bung_take{id}, 물고기 1). 씨는 남게 둘은 못 건진다.
- 붕어가 둘 넘게 사는 연못 둘레(B["bung.r"]m)에선 장구벌레를 붕어가 먹어 여름밤 모기가 B["bung.mosq"]배로 준다.
- 기록: bung_put (풀어 준 번), bung_born (내 연못에 난 새끼), bung_took (건진 붕어).
"""
from ..config import B
from ..terrain import dist

POND = "연못"
FISH = "붕어"


class BungeoSystem:
    COMMANDS = {"bung_put": ("_cmd_bung_put", True), "bung_take": ("_cmd_bung_take", True)}

    def _cmd_bung_put(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != POND:
            return p.say("연못 곁에서 물고기를 풀어 준다.")
        if not p.has("물고기"):
            return p.say("풀어 줄 산 물고기가 없다. 강에서 낚아 오자.")
        if s.inv.get(FISH, 0) >= int(B["bung.cap"]):
            return p.say("연못이 붕어로 북적인다. 더 풀면 숨이 막힌다.")
        p.take("물고기")
        s.inv[FISH] = s.inv.get(FISH, 0) + 1
        s.inv.setdefault("붕어날", self.day_no)
        self.structs_changed = True
        p.bung_put = getattr(p, "bung_put", 0) + 1
        o = self.people.get(s.owner)
        if o is not None and o is not p:
            if o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            o.say(f"{self.label_for(o, p)}이(가) 내 연못에 붕어를 풀어 주었다.", "good")
        n = s.inv[FISH]
        p.say(f"연못에 붕어를 풀었다. 꼬리를 살랑이며 연잎 밑으로 숨는다 ({n}마리)." + (" 둘이 넘으니 새끼를 칠 것이다." if n == 2 else ""), "good")
        return True

    def _cmd_bung_take(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != POND or s.owner != p.id:
            return p.say("내 연못에서만 붕어를 건진다.")
        if s.inv.get(FISH, 0) <= 2:
            return p.say("씨붕어 둘은 남겨 두자. 새끼를 쳐야 한다.")
        if not p.add("물고기", 1):
            return p.say("가방이 꽉 찼다.", "warn")
        s.inv[FISH] -= 1
        self.structs_changed = True
        p.bung_took = getattr(p, "bung_took", 0) + 1
        p.say(f"손으로 떠서 통통한 붕어 한 마리를 건졌다 (남은 붕어 {s.inv[FISH]}).", "good")
        return True

    def bung_mosq(self, p):
        """mosquito: 붕어 사는 연못 둘레는 모기가 준다."""
        for s in self.structs.values():
            if s.kind == POND and s.inv.get(FISH, 0) >= 2 and dist(s.x, s.y, p.x, p.y) <= B["bung.r"]:
                return B["bung.mosq"]
        return 1.0

    def _step_bungeo(self, dt):
        self._bung_acc = getattr(self, "_bung_acc", 0.0) + dt
        if self._bung_acc < 5.0:
            return
        self._bung_acc = 0.0
        for s in self.structs.values():
            if s.kind != POND or s.inv.get(FISH, 0) < 1 or s.inv.get("붕어날") == self.day_no:
                continue
            s.inv["붕어날"] = self.day_no
            self.structs_changed = True
            if self.season == "겨울" or s.inv.get(FISH, 0) < 2 or s.inv[FISH] >= int(B["bung.cap"]):
                continue
            if self.rng.random() < B["bung.breed"]:
                s.inv[FISH] += 1
                o = self.people.get(s.owner)
                if o:
                    o.bung_born = getattr(o, "bung_born", 0) + 1
                    if o.active:
                        o.out.append({"k": "good", "m": f"연못에 손가락만 한 붕어 새끼가 헤엄친다. 붕어가 {s.inv[FISH]}마리가 됐다.", "x": s.x, "y": s.y})
