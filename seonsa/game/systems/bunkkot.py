"""분꽃 (칠백예순넷째 장 "분꽃").

- 마을 둘레 풀밭 한 곳(bkt_spot)에 분꽃 무리가 있다. 해 질 녘(B["bkt.open"]시 무렵)에 피고 아침이면 오므린다 — 시계 없던 시절 "저녁 지을 때" 꽃.
- 씨 받기 (bkt_seed): 여름·가을 낮, 무리 곁(B["bkt.reach"]m)에서 까만 분꽃 씨 B["bkt.n"]알. 한 사람 하루 한 번.
- 심기 (bkt_plant): 여름·가을, 내 집 B["bkt.home"]m 안 맨땅에 씨 한 알 (세계 키 "bkt_beds": [x, y, 임자, 심은 날]). 한 사람 한 포기.
  B["bkt.grow"]일 지나면 꽃이 달린다.
- 여름·가을, 날마다 B["bkt.open"]시가 되면 내 분꽃이 활짝 핀다: 임자가 B["bkt.hear"]m 안 어디 있든 "분꽃이 피었다, 저녁 지을 때" 알림 (bkt_calls).
  핀 뒤 B["bkt.window"]초 안에 집 곁(B["bkt.home"]m)에서 불에 익힌 먹을 것을 지으면 (crafting → bkt_made) "분꽃 핀 저녁밥": 기쁨 B["bkt.joy"]초 (bkt_suppers).
- 기록: bkt_seeds, bkt_calls, bkt_suppers.
"""
import math
import zlib

from ..config import B, RECIPES, ITEMS
from ..terrain import dist, river_x, river_w, in_wreck, CAMP, MEADOW, GRAVEL
from .village import struct_role

SEED = "분꽃 씨"
SEASONS = ("여름", "가을")
HOUR = 150.0   # 게임 한 시간 (06시 = tod 0)


class BunkkotSystem:
    COMMANDS = {"bkt_seed": ("_cmd_bkt_seed", True), "bkt_plant": ("_cmd_bkt_plant", True)}

    def bkt_spot(self):
        c = getattr(self, "_bkt_cache", None)
        if c is not None:
            return c
        side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
        avoid = [self.ipb_tree(), self.dmj_spot(), self.uey_spot(), self.ayk_spot(), self.gnr_spot(), self.dbk_spot()] + list(self.mru_trees())
        out = None
        for k in range(400):
            h = zlib.crc32(f"bkt:{k}".encode())
            a = math.radians(h % 360)
            r = B["bkt.near"] + (h >> 9) % 15
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if (all(self.cell(x + dx, y + dy) in (MEADOW, GRAVEL) for dx in (-2, 0, 2) for dy in (-2, 0, 2))
                    and not in_wreck(x, y) and not self.in_shelter(x, y)
                    and all(dist(x, y, q[0], q[1]) >= 12 for q in avoid)
                    and not any(dist(x, y, s.x, s.y) < 8 for s in self.structs.values())
                    and not any(dist(x, y, r.x, r.y) < 4 for r in self.res.values() if getattr(r, "kind", "") in ("tree", "bush"))
                    and (x - river_x(y)) * side > river_w(y) / 2 + 6):
                out = (round(x, 1), round(y, 1))
                break
        if out is None:
            out = (round(CAMP[0] + B["bkt.near"], 1), round(CAMP[1] - 14, 1))
        self._bkt_cache = out
        return out

    def bkt_beds(self):
        b = getattr(self, "bkt_beds_list", None)
        if b is None:
            b = self.bkt_beds_list = []
        return b

    def _bkt_open_tod(self):
        return (B["bkt.open"] - 6.0) * HOUR

    def bkt_is_open(self):
        """분꽃이 피어 있는 때 (여름·가을, 피는 시각부터 밤까지)."""
        return self.season in SEASONS and self.tod >= self._bkt_open_tod()

    def _bkt_home(self, p):
        best = None
        for s in self.structs.values():
            if s.owner == p.id and struct_role(s.kind) == "shelter":
                d = dist(s.x, s.y, p.x, p.y)
                if best is None or d < best[0]:
                    best = (d, s)
        return best[1] if best else None

    def bkt_mine(self, p):
        for b in self.bkt_beds():
            if b[2] == p.id:
                return b
        return None

    def _bkt_grown(self, b):
        return self.day_no - b[3] >= int(B["bkt.grow"])

    def bkt_can_seed(self, p):
        x, y = self.bkt_spot()
        return (self.season in SEASONS and not self.is_night and getattr(p, "bkt_seed_day", None) != self.day_no
                and dist(x, y, p.x, p.y) <= B["bkt.reach"])

    def _cmd_bkt_seed(self, p, msg):
        x, y = self.bkt_spot()
        if dist(x, y, p.x, p.y) > B["bkt.reach"]:
            return p.say("분꽃 무리 곁으로 가자.") or True
        if self.season not in SEASONS:
            return p.say("분꽃은 여름·가을에 피고 씨를 맺는다.") or True
        if getattr(p, "bkt_seed_day", None) == self.day_no:
            return p.say("오늘은 씨를 받았다. 내일 또 여문다.") or True
        got = max(0, p.add(SEED, int(B["bkt.n"])))
        if got <= 0:
            return p.say("가방이 꽉 찼다.") or True
        p.bkt_seed_day = self.day_no
        p.bkt_seeds = getattr(p, "bkt_seeds", 0) + 1
        p.out.append({"k": "got", "m": f"+분꽃 씨 {got}", "item": SEED})
        p.say(f"꽃 진 자리에 까맣고 쭈글쭈글한 분꽃 씨 {got}알. 깨 보니 속에 하얀 분가루가 들었다. 집 곁에 심으면 해 질 녘마다 피어 저녁 때를 알려 준다.", "good")
        return True

    def bkt_plant_why(self, p, at=None):
        px, py = at if at else (p.x, p.y)
        if not at and not p.has(SEED):
            return "분꽃 씨가 없다."
        if self.season not in SEASONS:
            return "여름·가을에 심자."
        if self.bkt_mine(p):
            return "집 곁에 분꽃이 이미 있다. 한 포기면 충분하다."
        s = self._bkt_home(p)
        if s is None or dist(s.x, s.y, px, py) > B["bkt.home"]:
            return "내 집 곁에 심자."
        if self.cell(px, py) not in (MEADOW, GRAVEL):
            return "풀밭 맨땅에 심자."
        if any(o is not s and dist(o.x, o.y, px, py) < 2.0 for o in self.structs.values()) or dist(s.x, s.y, px, py) < 2.0:
            return "다른 것이 놓인 자리다. 빈 맨땅에 심자."
        if any(dist(f.x, f.y, px, py) < 2.5 for f in self.fires.values()) or any(dist(h[0], h[1], px, py) < 1.5 for h in self.gnr_hedges()):
            return "곁이 비좁다. 빈 맨땅에 심자."
        return None

    def bkt_free_spot(self, p):
        s = self._bkt_home(p)
        if s is None:
            return None
        for r in (3.5, 5.0, 6.5):
            for k in range(12):
                a = 1.0 + k * (math.pi / 6)   # 집 앞(화면 아래)부터
                x, y = s.x + math.cos(a) * r, s.y + math.sin(a) * r
                if self.bkt_plant_why(p, (x, y)) is None:
                    return [round(x, 1), round(y, 1)]
        return None

    def _cmd_bkt_plant(self, p, msg):
        at = None
        try:
            if msg.get("x") is not None:
                at = (float(msg["x"]), float(msg["y"]))
        except (TypeError, ValueError, KeyError):
            at = None
        if at and dist(at[0], at[1], p.x, p.y) > 3.0:
            at = None
        if not p.has(SEED):
            return p.say("분꽃 씨가 없다.") or True
        why = self.bkt_plant_why(p, at)
        if why:
            return p.say(why) or True
        x, y = at if at else (p.x, p.y)
        p.take(SEED)
        self.bkt_beds().append([round(x, 1), round(y, 1), p.id, self.day_no])
        self.structs_changed = True
        p.say(f"집 곁 맨땅에 분꽃 씨를 꾹 묻었다. {int(B['bkt.grow'])}일이면 꽃이 달린다. 해 질 녘 {int(B['bkt.open'])}시 무렵이면 피어 저녁 때를 알려 줄 거다.", "good")
        return True

    def _step_bunkkot(self, dt):
        if self.season not in SEASONS or self.tod < self._bkt_open_tod():
            return
        for b in self.bkt_beds():
            if not self._bkt_grown(b) or (len(b) > 4 and b[4] == self.day_no):
                continue
            while len(b) < 5:
                b.append(None)
            b[4] = self.day_no
            o = self.people.get(b[2])
            if o is None or o.bot or not o.alive or not getattr(o, "connected", False):
                continue
            o.bkt_open_t = self.t
            if dist(o.x, o.y, b[0], b[1]) <= B["bkt.hear"]:
                o.bkt_calls = getattr(o, "bkt_calls", 0) + 1
                o.say("집 곁 분꽃이 활짝 피었다. 해 질 녘이다 — 저녁 지을 때다!", "good")

    def bkt_made(self, p, name):
        rec = RECIPES.get(name) or {}
        if p.bot or not rec.get("fire") or not (ITEMS.get(name) or {}).get("food"):
            return
        t0 = getattr(p, "bkt_open_t", None)
        if t0 is None or self.t - t0 > B["bkt.window"] or getattr(p, "bkt_supper_day", None) == self.day_no:
            return
        s = self._bkt_home(p)
        if s is None or dist(s.x, s.y, p.x, p.y) > B["bkt.home"] + 6:
            return
        p.bkt_supper_day = self.day_no
        p.bkt_suppers = getattr(p, "bkt_suppers", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["bkt.joy"])
        p.say(f"분꽃 필 때 맞춰 지은 저녁 {name}. 굴뚝 연기가 오르고 분꽃 향이 은은하다. 하루가 잘 저문다.", "good")

    def bkt_view(self, p):
        """{"s": [무리 x, y, 씨 받을 수 있나] 또는 None, "b": [[x, y, 꽃 달림 1/0, 피었나 1/0, 내 것]…] (60m 안), "pl": 심을 수 있나, "mine": 심었나}."""
        if p.bot:
            return None
        x, y = self.bkt_spot()
        out = {"s": None, "b": [], "pl": 0 if self.bkt_plant_why(p) else 1, "mine": 1 if self.bkt_mine(p) else 0, "hm": None}
        op = self.bkt_is_open()
        if self.season in SEASONS and (dist(x, y, p.x, p.y) <= 80 or not out["mine"]):
            out["s"] = [x, y, 1 if self.bkt_can_seed(p) else 0, 1 if op else 0]
        for b in self.bkt_beds():
            if dist(b[0], b[1], p.x, p.y) <= 60:
                g = self._bkt_grown(b)
                out["b"].append([b[0], b[1], 1 if g else 0, 1 if g and op else 0, 1 if b[2] == p.id else 0])
        hm = self._bkt_home(p)
        if hm is not None:
            out["hm"] = [round(hm.x, 1), round(hm.y, 1)]
            if p.has(SEED) and not out["mine"] and self.season in SEASONS:
                out["sp"] = self.bkt_free_spot(p)
                if out["sp"] and dist(out["sp"][0], out["sp"][1], p.x, p.y) <= 3.0:
                    out["pl"] = 1
        if out["s"] is None and not out["b"]:
            return None
        return out
