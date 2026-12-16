"""딱새 (칠백마흔일곱째 장 "딱새").

- 딱새는 사람 사는 집 틈을 좋아한다. 내 집 벽에 헌 바가지나 짚신을 걸어 두면(tks_hang{id}) 둥지 터가 된다
  (집 짐 "딱새터" = 건 날). 봄이 오면 날이 바뀔 때마다 B["tks.come"] 확률로 딱새 한 쌍이 들어와 둥지를 튼다 (집 짐 "딱새" = 든 날).
- 딱새가 사는 동안(봄·여름) 집 B["tks.r"]m 안에 호랑이·곰·멧돼지·뱀이 다가오면, 딱새가 꽁지를 까딱이며
  "딱, 딱, 딱—" 다급하게 운다: 집주인이 B["tks.hear"]m 안에 있으면 어느 쪽에서 오는지 알린다 (집마다 B["tks.cool"]초에 한 번).
- 가을이 되면 새끼를 데리고 떠나고(집 짐 "딱새" 지움), 터는 남아 이듬해 봄 또 온다.
- 기록: tks_hung, tks_came, tks_warns.
"""
from ..config import B
from ..terrain import dist
from .pulpiri import dir_name
from .village import struct_role

SITE, BIRD = "딱새터", "딱새"
GEAR = ("바가지", "짚신")


class TtaksaeSystem:
    COMMANDS = {"tks_hang": ("_cmd_tks_hang", True)}

    def _tks_home(self, p, sid=None):
        best = None
        for s in self.structs.values():
            if struct_role(s.kind) != "shelter" or s.owner != p.id or (sid is not None and s.id != sid):
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if d <= B["tks.reach"] and (best is None or d < best[0]):
                best = (d, s)
        return best[1] if best else None

    def _cmd_tks_hang(self, p, msg):
        s = self._tks_home(p, msg.get("id"))
        if s is None:
            return p.say("내 집 벽 곁에서 걸자.") or True
        if s.inv.get(SITE) is not None:
            return p.say("벌써 딱새 둥지 터를 걸어 두었다.") or True
        g = next((k for k in GEAR if p.has(k)), None)
        if g is None:
            return p.say("헌 바가지나 짚신을 벽에 걸면 딱새가 그 안에 둥지를 튼다.") or True
        p.take(g)
        s.inv[SITE] = self.day_no
        self.structs_changed = True
        p.tks_hung = getattr(p, "tks_hung", 0) + 1
        when = "머잖아" if self.season == "봄" else "봄이 오면"
        p.say(f"처마 밑 벽에 {g}을(를) 비스듬히 걸어 두었다. {when} 딱새가 들어와 살면 집 둘레에 사나운 것이 오는 걸 먼저 알려 준다.", "good")
        return True

    def _step_ttaksae(self, dt):
        self._tks_acc = getattr(self, "_tks_acc", 0.0) + dt
        if self._tks_acc < 2.0:
            return
        self._tks_acc = 0.0
        homes = [s for s in self.structs.values() if s.inv.get(SITE) is not None]
        if not homes:
            return
        day = getattr(self, "_tks_day", None)
        if day != self.day_no:
            self._tks_day = self.day_no
            for s in homes:
                if self.season in ("가을", "겨울"):
                    if s.inv.pop(BIRD, None) is not None:
                        self.structs_changed = True
                elif self.season == "봄" and s.inv.get(BIRD) is None and self.rng.random() < B["tks.come"]:
                    s.inv[BIRD] = self.day_no
                    self.structs_changed = True
                    o = self.people.get(s.owner)
                    if o:
                        o.tks_came = getattr(o, "tks_came", 0) + 1
                        if o.active and not o.bot:
                            o.out.append({"k": "good", "m": "주황 배에 날개에 흰 점 하나, 딱새 한 쌍이 벽에 건 둥지 터를 들락거린다. 꽁지를 까딱까딱. 이제 집에 식구가 늘었다."})
        if self.season not in ("봄", "여름"):
            return
        last = getattr(self, "_tks_last", None)
        if last is None:
            last = self._tks_last = {}
        for s in homes:
            if s.inv.get(BIRD) is None or self.t - last.get(s.id, -1e9) < B["tks.cool"]:
                continue
            what = self._tks_danger(s)
            if what is None:
                continue
            last[s.id] = self.t
            name, x, y = what
            o = self.people.get(s.owner)
            if not o or not o.alive or not o.active or o.bot or dist(o.x, o.y, s.x, s.y) > B["tks.hear"]:
                continue
            o.tks_warns = getattr(o, "tks_warns", 0) + 1
            o.out.append({"k": "danger", "m": f"딱, 딱, 딱—! 집 딱새가 꽁지를 까딱이며 다급하게 운다. {dir_name(x - s.x, y - s.y)}쪽에서 {name}이(가) 집으로 다가온다!"})

    def _tks_danger(self, s):
        r = B["tks.r"]
        best = None
        for tg in getattr(self, "tigers", {}).values():
            d = dist(tg.x, tg.y, s.x, s.y)
            if d <= r and (best is None or d < best[0]):
                best = (d, "호랑이", tg.x, tg.y)
        for a in self.animals.values():
            if a.kind not in ("bear", "boar"):
                continue
            d = dist(a.x, a.y, s.x, s.y)
            if d <= r and (best is None or d < best[0]):
                best = (d, "곰" if a.kind == "bear" else "멧돼지", a.x, a.y)
        for sn in getattr(self, "snakes", {}).values():
            d = dist(sn[0], sn[1], s.x, s.y)
            if d <= r * 0.5 and (best is None or d < best[0]):
                best = (d, "뱀", sn[0], sn[1])
        return best[1:] if best else None

    def tks_view(self, p):
        """[곁 내 집 id(터를 걸 수 있으면), [[딱새 사는 집 x, y]…(60m 안)]] 또는 None."""
        if p.bot:
            return None
        live = [[round(s.x, 1), round(s.y, 1)] for s in self.structs.values()
                if s.inv.get(BIRD) is not None and self.season in ("봄", "여름") and dist(s.x, s.y, p.x, p.y) <= 60]
        can = 0
        if any(p.has(k) for k in GEAR):
            s = self._tks_home(p)
            if s is not None and s.inv.get(SITE) is None:
                can = s.id
        if not can and not live:
            return None
        return [can, live]
