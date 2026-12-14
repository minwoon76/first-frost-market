"""개구리밥 (칠백마흔두째 장 "개구리밥").

- 봄·여름·가을, 벼를 심어 물 찬 논(물기 ≥ B["farm.paddy_wet"])엔 개구리밥이 뜬다. 논 짐 "개구리밥" = 물낯을 덮은 몫 0~100.
  아직 없으면 분마다 B["gkb.come"] 확률로 개구리 발에 묻어 와 B["gkb.seed"] 만큼 뜨고,
  뜬 뒤엔 분마다 B["gkb.rate"] × 덮인 몫 비례로 불어난다 (여름엔 B["gkb.summer"]배) — farming → gkb_roll.
- 알맞게 덮이면(≥ B["gkb.lo"]) 물 밑에 볕이 덜 들어 김이 B["gkb.kim"]배로 덜 돋는다 (kimmae → gkb_kim).
  빽빽이 덮이면(≥ B["gkb.thick"]) 논물이 식고 숨이 막혀 벼도 B["gkb.choke"]배로 더디 자란다 (farming → gkb_grow).
- 건지기 (gkb_scoop{id}): 논 곁(B["gkb.reach"]m)에서 개구리밥을 걷어 낸다. 소쿠리면 B["gkb.take"], 맨손이면 그 반.
  걷은 몫 B["gkb.per"]마다 가방 "개구리밥" 1. 다 걷어 내진 않는다 (B["gkb.keep"] 남김) — 다시 불어나 김을 막는다.
- 거름 주기 (gkb_spread{id}): 밭 곁에서 개구리밥 B["gkb.need"]개를 흙에 묻으면 그 밭 땅심 +B["gkb.soil"] (하루 한 번, 밭마다).
- 기록: gkb_scoops, gkb_got, gkb_spreads.
"""
from ..config import B
from ..terrain import dist

ITEM = KEY = "개구리밥"
DAYK = "개구리밥거름날"


class GaeguribapSystem:
    COMMANDS = {"gkb_scoop": ("_cmd_gkb_scoop", True), "gkb_spread": ("_cmd_gkb_spread", True)}

    def _gkb_ok(self, s):
        if s.kind != "논" or self.season == "겨울":
            return False
        from .farming import planted
        crop, n = planted(s)
        return crop == "볍씨" and n > 0 and s.inv.get("물", 0) >= B["farm.paddy_wet"]

    def gkb_roll(self, s, step):
        """farming: 자라는 논마다."""
        if not self._gkb_ok(s):
            return
        mins = step / 60.0
        c = float(s.inv.get(KEY, 0) or 0)
        o = self.people.get(s.owner)
        if c <= 0:
            if self.rng.random() < B["gkb.come"] * mins:
                s.inv[KEY] = round(B["gkb.seed"], 1)
                self.structs_changed = True
                if o and o.active and not o.bot:
                    o.out.append({"k": "info", "m": "논물에 동글동글한 잎이 몇 장 떴다. 개구리 발에 묻어 온 개구리밥이다. 곧 물낯을 덮을 것이다."})
            return
        k = B["gkb.summer"] if self.season == "여름" else 1.0
        nc = min(100.0, c + B["gkb.rate"] * mins * k * max(c, 5.0) / 10.0)
        s.inv[KEY] = round(nc, 2)
        if int(nc) // 10 != int(c) // 10:
            self.structs_changed = True
        if o and o.active and not o.bot:
            if c < B["gkb.lo"] <= nc:
                o.out.append({"k": "good", "m": "논물이 개구리밥으로 알맞게 덮였다. 물 밑에 볕이 덜 들어 김이 덜 돋는다."})
            elif c < B["gkb.thick"] <= nc:
                o.out.append({"k": "warn", "m": "논물이 개구리밥으로 빽빽이 덮였다. 물이 식고 숨이 막혀 벼가 더디 자란다. 좀 건져 내자."})

    def gkb_cover(self, s):
        return float(s.inv.get(KEY, 0) or 0) if s.kind == "논" else 0.0

    def gkb_kim(self, s):
        """kimmae: 개구리밥이 덮인 논엔 김이 덜 돋는다."""
        return B["gkb.kim"] if self.gkb_cover(s) >= B["gkb.lo"] else 1.0

    def gkb_grow(self, s):
        """farming: 빽빽이 덮인 논의 벼는 더디 자란다."""
        if self.gkb_cover(s) >= B["gkb.thick"]:
            return B["gkb.choke"]
        return 1.0

    def _gkb_near(self, p, kinds, sid=None):
        best = None
        for s in self.structs.values():
            if s.kind not in kinds or (sid is not None and s.id != sid):
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if d <= B["gkb.reach"] and (best is None or d < best[0]):
                best = (d, s)
        return best[1] if best else None

    def _cmd_gkb_scoop(self, p, msg):
        s = self._gkb_near(p, ("논",), msg.get("id"))
        if s is None:
            return p.say("논 곁으로 가야 개구리밥을 건진다.") or True
        c = self.gkb_cover(s)
        if c <= B["gkb.keep"] + 1:
            return p.say("개구리밥이 조금밖에 없다. 이만큼은 두어야 김을 막아 준다.") or True
        take = B["gkb.take"] * (1.0 if p.has("소쿠리") else 0.5)
        take = min(take, c - B["gkb.keep"])
        n = max(1, int(take // B["gkb.per"]))
        got = p.add(ITEM, n)
        if got <= 0:
            return p.say("가방이 꽉 찼다.") or True
        s.inv[KEY] = round(c - take, 2)
        self.structs_changed = True
        p.gkb_scoops = getattr(p, "gkb_scoops", 0) + 1
        p.gkb_got = getattr(p, "gkb_got", 0) + got
        if s.owner != p.id:
            o = self.people.get(s.owner)
            if o and o.active:
                o.out.append({"k": "info", "m": f"{p.name}이(가) 내 논의 개구리밥을 걷어 주었다."})
        how = "소쿠리로 물낯을 쓱 훑으니" if p.has("소쿠리") else "두 손으로 물낯을 훑으니"
        left = "논물 한쪽이 훤히 드러났다" if c - take < B["gkb.lo"] else "아직 알맞게 덮여 있다"
        p.say(f"{how} 개구리밥이 초록 떡처럼 엉겨 올라온다 ({got}줌). {left}. 밭에 묻으면 거름이 된다.", "good")
        return True

    def _cmd_gkb_spread(self, p, msg):
        need = int(B["gkb.need"])
        if p.inv.get(ITEM, 0) < need:
            return p.say(f"개구리밥이 {need}줌은 있어야 밭 한 뙈기에 묻는다.") or True
        s = self._gkb_near(p, ("밭",), msg.get("id"))
        if s is None:
            return p.say("밭 곁으로 가서 흙에 묻자.") or True
        if s.inv.get(DAYK) == self.day_no:
            return p.say("이 밭엔 오늘 벌써 개구리밥을 묻었다. 삭을 틈을 주자.") or True
        p.take(ITEM, need)
        sl = s.inv.get("땅심", 100.0)
        s.inv["땅심"] = round(min(100.0, sl + B["gkb.soil"]), 1)
        s.inv[DAYK] = self.day_no
        self.structs_changed = True
        p.gkb_spreads = getattr(p, "gkb_spreads", 0) + 1
        p.say(f"개구리밥을 흙에 섞어 묻었다. 금세 삭아 밭 기운이 된다 (땅심 {int(sl)} → {int(s.inv['땅심'])}).", "good")
        if p.gkb_spreads == 1:
            self.chr_add(f"{p.name}이(가) 논에서 건진 개구리밥을 밭에 거름으로 묻었다")
        return True

    def gkb_view(self, p):
        """[[논 id, x, y, 덮인 몫]…(40m 안, 뜬 것만), 곁 논 id, 곁 밭 id(오늘 아직 안 묻은)] 또는 None."""
        if p.bot:
            return None
        out = [[s.id, round(s.x, 1), round(s.y, 1), int(self.gkb_cover(s))] for s in self.structs.values()
               if s.kind == "논" and self.gkb_cover(s) > 0 and dist(s.x, s.y, p.x, p.y) <= 40]
        if not out and not p.has(ITEM):
            return None
        pd = self._gkb_near(p, ("논",))
        fd = self._gkb_near(p, ("밭",)) if p.inv.get(ITEM, 0) >= B["gkb.need"] else None
        if fd is not None and fd.inv.get(DAYK) == self.day_no:
            fd = None
        return [out, pd.id if pd else 0, fd.id if fd else 0]
