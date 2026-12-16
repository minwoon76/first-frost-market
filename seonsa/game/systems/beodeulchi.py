"""버들치 (칠백쉰한째 장 "버들치").

- 버들치는 차고 맑은 물에만 사는 작은 물고기. 옛사람은 우물에 버들치를 넣어 두었다:
  장구벌레와 이끼를 먹어 물을 맑게 하고, 물이 상하면 먼저 배를 뒤집어 알려 준다.
- 뜨기 (bdc_catch): 봄·여름·가을 낮, 강물 곁에서 소쿠리 + 토기(빈 토기든 물 토기든)로 버들치를 산 채 뜬다.
  B["bdc.gap"]초에 한 번, B["bdc.hit"] 확률. 하루 B["bdc.max"]번까지. 잡으면 "버들치 토기" (토기 하나를 쓴다).
- 넣기 (bdc_put{id}): 우물 곁(B["bdc.reach"]m)에서 버들치를 놓아준다 → 우물 짐 "버들치" = 넣은 날. 토기는 돌려받는다.
  버들치가 사는 우물은 B["bdc.slow"]배 늦게 흐려진다 (uchigi.uchi_dirty → bdc_slow).
- 그래도 오래 안 치면 물이 상해 버들치가 배를 뒤집고 떠오른다 (_step_beodeulchi): 우물 짐에서 빠지고, 곁(B["bdc.tell"]m)
  사람과 우물 임자에게 "우물을 칠 때"라고 알린다. 우물을 치고 새로 넣어 주자.
- 기록: bdc_caught, bdc_puts, bdc_warned.
"""
from ..config import B
from ..terrain import dist

FISH = "버들치"
JAR = "버들치 토기"
WELL = "우물"


class BeodeulchiSystem:
    COMMANDS = {"bdc_catch": ("_cmd_bdc_catch", True), "bdc_put": ("_cmd_bdc_put", True)}

    def bdc_slow(self, s):
        return B["bdc.slow"] if s.inv.get(FISH) is not None else 1.0

    def _bdc_season_ok(self):
        return self.season != "겨울" and not self.river_frozen and self.dark < B["bdc.dark"]

    def _bdc_tries(self, p):
        return getattr(p, "_bdc_n", 0) if getattr(p, "_bdc_day", None) == self.day_no else 0

    def _cmd_bdc_catch(self, p, msg):
        if self.season == "겨울" or self.river_frozen:
            return p.say("겨울엔 버들치가 깊은 소에 숨어 꼼짝 않는다. 봄에 뜨자.") or True
        if self.dark >= B["bdc.dark"]:
            return p.say("어두워서 물속이 안 보인다. 버들치는 해 있을 때 뜨자.") or True
        if not self.muk_water(p):
            return p.say("맑은 강물 곁으로 가자.") or True
        if not p.has("소쿠리"):
            return p.say("버들치가 쏜살같다. 손으로는 못 잡는다. 소쿠리가 있어야 한다.") or True
        if not (p.has("토기") or p.has("물 토기")):
            return p.say("산 채로 담아 갈 토기가 없다.") or True
        if self.t - getattr(p, "_bdc_t", -99.0) < B["bdc.gap"]:
            return True
        if self._bdc_tries(p) >= int(B["bdc.max"]):
            return p.say("오늘은 버들치가 놀라서 바위 밑에 숨었다. 내일 다시 오자.", "info") or True
        p._bdc_t = self.t
        p._bdc_day, p._bdc_n = self.day_no, self._bdc_tries(p) + 1
        if self.rng.random() >= B["bdc.hit"]:
            return p.say("소쿠리를 살며시 갖다 댔는데 버들치 떼가 휙 흩어졌다. 숨죽이고 다시 해 보자.") or True
        p.take("토기") if p.has("토기") else p.take("물 토기")
        if p.add(JAR, 1) <= 0:
            p.add("토기", 1)
            return p.say("가방이 꽉 찼다.") or True
        p.bdc_caught = getattr(p, "bdc_caught", 0) + 1
        p.say("소쿠리에 손가락만 한 버들치가 파닥! 맑은 물을 떠 토기에 담았다. 버들치는 맑은 물에만 산다 — 우물에 넣어 주면 장구벌레를 먹고 물을 지켜 준다.", "good")
        return True

    def _bdc_well(self, p, sid=None):
        best = None
        for s in self.structs.values():
            if s.kind != WELL or (sid is not None and s.id != sid):
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if d <= B["bdc.reach"] and (best is None or d < best[0]):
                best = (d, s)
        return best[1] if best else None

    def _cmd_bdc_put(self, p, msg):
        s = self._bdc_well(p, msg.get("id"))
        if s is None:
            return p.say("우물 곁으로 가자.") or True
        if not p.has(JAR):
            return p.say("넣을 버들치가 없다. 강에서 소쿠리로 떠 오자.") or True
        if s.inv.get(FISH) is not None:
            return p.say("이 우물엔 벌써 버들치가 산다. 물이 맑다.") or True
        p.take(JAR)
        p.add("토기", 1)
        s.inv[FISH] = self.day_no
        self.structs_changed = True
        p.bdc_puts = getattr(p, "bdc_puts", 0) + 1
        msg = "토기를 기울이자 버들치가 우물물 속으로 쏙 들어가 꼬리를 친다. 이제 장구벌레를 먹고 물을 맑게 지켜 줄 것이다."
        if self.uchi_dirty(s):
            msg += " 그런데 물이 벌써 흐리다... 우물을 먼저 쳐야 버들치가 산다."
        p.say(msg, "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 우물에 버들치를 넣었다.", p.x, p.y)
        return True

    def _step_beodeulchi(self, dt):
        acc = getattr(self, "_bdc_acc", 0.0) + dt
        if acc < 5.0:
            self._bdc_acc = acc
            return
        self._bdc_acc = 0.0
        for s in self.structs.values():
            if s.kind != WELL or s.inv.get(FISH) is None or not self.uchi_dirty(s):
                continue
            s.inv.pop(FISH, None)
            self.structs_changed = True
            told = set()
            for o in self.people.values():
                if o.alive and not o.bot and o.active and (o.id == s.owner or dist(o.x, o.y, s.x, s.y) <= B["bdc.tell"]):
                    told.add(o.id)
                    o.bdc_warned = getattr(o, "bdc_warned", 0) + 1
                    o.say("우물 속 버들치가 배를 하얗게 뒤집고 떠올랐다... 물이 상했다는 뜻이다. 이 물을 마시면 탈이 난다. 우물을 칠 때다.", "warn")

    def bdc_view(self, p):
        """[곁 우물 id(넣을 수 있으면) 또는 0, 오늘 남은 뜨기, [[우물 x, y, 버들치 1/0]…(40m 안)], 뜰 수 있는 물가 1/0] 또는 None."""
        if p.bot:
            return None
        wells = [s for s in self.structs.values() if s.kind == WELL and dist(s.x, s.y, p.x, p.y) <= 40]
        if not wells and not p.has(JAR) and not any(s.kind == WELL and s.owner == p.id for s in self.structs.values()):
            return None
        near = 0
        if p.has(JAR):
            s = self._bdc_well(p)
            if s is not None and s.inv.get(FISH) is None:
                near = s.id
        left = max(0, int(B["bdc.max"]) - self._bdc_tries(p))
        water = 1 if (self._bdc_season_ok() and self.muk_water(p)) else 0
        return [near, left, [[s.x, s.y, 1 if s.inv.get(FISH) is not None else 0] for s in wells], water]
