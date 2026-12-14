"""솔개 (육백쉰여덟째 장 "솔개").

- 봄·여름 낮, 닭(닭장 짐 "닭")을 치는 사람의 닭장마다 하루 한 번 crc32("slg:닭장:날") % 100 < B["slg.chance"] 이면
  그날 낮 어느 때(해 길이의 B["slg.from"]~B["slg.to"] 사이, crc32 로 정함)에 솔개가 닭장 위를 빙빙 돈다.
  주인이 깨어 마을에 있을 때만 온다(자는 사이·자리 비운 사이엔 안 온다).
- B["slg.circle"]초 동안 빙빙 돌다가 내리꽂혀 닭 한 마리를 채 간다.
  그 사이 닭장 B["slg.reach"]m 안에서 "훠이!" (slg_shoo{id}) 하면 솔개가 놀라 달아난다. 이웃 닭장도 지켜 줄 수 있다.
  길든 개가 닭장 B["slg.dog"]m 안에 있으면 개가 짖어 쫓는다.
- 쫓으면 기쁨 B["slg.joy"]초. 기록: slg_saves, slg_losses.
"""
import zlib

from ..config import B
from ..terrain import CYCLE, DAY_LEN, dist

COOP, HEN = "닭장", "닭"


class SolgaeSystem:
    COMMANDS = {"slg_shoo": ("_cmd_slg_shoo", True)}

    def _slg_raids(self):
        r = getattr(self, "slg_raids", None)
        if r is None:
            r = self.slg_raids = {}   # 닭장 id → {"end", "x", "y", "owner", "res"(0 도는 중, 1 쫓음, 2 채 감), "until"}
        return r

    def slg_start(self, sid):
        """오늘 이 닭장에 솔개가 오면 오는 때(tod 초), 안 오면 None."""
        if self.season not in ("봄", "여름"):
            return None
        h = zlib.crc32(f"slg:{sid}:{self.day_no}".encode())
        if h % 100 >= B["slg.chance"]:
            return None
        lo, hi = B["slg.from"], max(B["slg.from"], B["slg.to"])
        return DAY_LEN * (lo + ((h >> 8) % 1000) / 1000.0 * (hi - lo))

    def _slg_dog(self, s):
        for d in getattr(self, "dogs", {}).values():
            if d.owner is not None and dist(d.x, d.y, s.x, s.y) <= B["slg.dog"]:
                return True
        return False

    def _step_solgae(self, dt):
        self._slg_acc = getattr(self, "_slg_acc", 0.0) + dt
        if self._slg_acc < 1.0:
            return
        self._slg_acc = 0.0
        raids = self._slg_raids()
        for sid, r in list(raids.items()):
            if r["res"] and self.t > r["until"]:
                raids.pop(sid, None)
                continue
            if r["res"]:
                continue
            s = self.structs.get(sid)
            if not s or s.inv.get(HEN, 0) <= 0:
                raids.pop(sid, None)
                continue
            if self._slg_dog(s):
                self._slg_end(s, r, 1, None)
                continue
            if self.t >= r["end"]:
                self._slg_end(s, r, 2, None)
        tod = self.t % CYCLE
        if tod >= DAY_LEN or self.season not in ("봄", "여름") or self.weather in ("rain", "storm"):
            return
        seen = getattr(self, "_slg_seen", None)
        if seen is None or seen[0] != self.day_no:
            seen = self._slg_seen = (self.day_no, set())
        for s in list(self.structs.values()):
            if s.kind != COOP or s.id in seen[1] or s.inv.get(HEN, 0) <= 0 or s.id in raids:
                continue
            st = self.slg_start(s.id)
            if st is None:
                seen[1].add(s.id)
                continue
            if tod < st:
                continue
            o = self.people.get(s.owner)
            if not o or o.bot or not o.alive or not o.active or (o.action or {}).get("kind") == "sleep":
                continue   # 주인이 깨어 있을 때 온다 (나중에 깨면 그때)
            seen[1].add(s.id)
            raids[s.id] = {"end": self.t + B["slg.circle"], "x": s.x, "y": s.y, "owner": s.owner, "res": 0, "until": 0.0}
            o.out.append({"k": "warn", "m": "삐이— 하늘 높이 솔개가 닭장 위를 빙빙 돈다! 병아리를 노린다. 닭장 곁에서 훠이 쫓자!"})

    def _slg_end(self, s, r, res, by):
        r["res"], r["until"] = res, self.t + 6.0
        o = self.people.get(r["owner"])
        if res == 2:
            s.inv[HEN] = max(0, s.inv.get(HEN, 0) - 1)
            if s.inv[HEN] <= 0:
                s.inv.pop(HEN, None)
            self.structs_changed = True
            if o:
                o.slg_losses = getattr(o, "slg_losses", 0) + 1
                if o.active and not o.bot:
                    o.out.append({"k": "warn", "m": "솔개가 쏜살같이 내리꽂혀 닭 한 마리를 채 갔다... 하늘에 그림자가 돌면 닭장으로 달려가자."})
        elif by is None and o and o.active and not o.bot:
            o.out.append({"k": "good", "m": "멍멍! 개가 짖어 대자 솔개가 닭장 위에서 물러갔다."})

    def _cmd_slg_shoo(self, p, msg):
        raids = self._slg_raids()
        sid = msg.get("id")
        r = raids.get(sid)
        if not r:
            best = None
            for k, v in raids.items():
                d = dist(v["x"], v["y"], p.x, p.y)
                if not v["res"] and (best is None or d < best[0]):
                    best = (d, k, v)
            if best:
                sid, r = best[1], best[2]
        if not r or r["res"]:
            return p.say("하늘에 솔개가 없다.") or True
        s = self.structs.get(sid)
        if not s or dist(s.x, s.y, p.x, p.y) > B["slg.reach"]:
            return p.say("닭장 곁으로 달려가 훠이 쫓자!") or True
        self._slg_end(s, r, 1, p)
        p.slg_saves = getattr(p, "slg_saves", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["slg.joy"])
        p.say("팔을 휘저으며 \"훠이! 훠이!\" 솔개가 깜짝 놀라 날개를 비틀며 멀리 달아났다. 닭들이 꼬꼬댁 날개 밑에 병아리를 품는다.", "good")
        o = self.people.get(r["owner"])
        if o and o is not p and o.active:
            o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 우리 닭장에 온 솔개를 쫓아 줬다."})
        if p.slg_saves == 1:
            self.chr_add(f"{p.name}이(가) 닭장을 노리던 솔개를 쫓았다")
        return True

    def slg_view(self, p):
        """[닭장 id, x, y, 남은 초, 곁인가, 결과(0 도는 중·1 쫓음·2 채 감)] — 내 닭장이거나 B["slg.show"]m 안."""
        if p.bot:
            return None
        best = None
        for sid, r in self._slg_raids().items():
            d = dist(r["x"], r["y"], p.x, p.y)
            if r["owner"] != p.id and d > B["slg.show"]:
                continue
            if best is None or d < best[0]:
                best = (d, sid, r)
        if not best:
            return None
        d, sid, r = best
        return [sid, r["x"], r["y"], max(0, int(r["end"] - self.t)), 1 if d <= B["slg.reach"] else 0, r["res"]]
