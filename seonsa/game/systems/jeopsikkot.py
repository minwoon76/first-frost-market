"""접시꽃 (칠백예순여덟째 장 "접시꽃").

- 마을 둘레 풀밭 한 곳(jpk_spot)에 접시꽃 무리가 있다. 봄엔 둥근 잎만, 여름엔 사람 키보다 높이 꽃대가 서고
  접시 같은 꽃이 **아래서부터 위로** 피어 올라간다. "접시꽃이 꼭대기까지 피면 장마가 끝난다."
  - 장마 동안 꽃이 핀 높이 = 장마가 지나간 만큼 (jpk_level). 장마 전엔 밑동 몇 송이, 장마가 걷히면 꼭대기까지.
- 씨 받기 (jpk_take): 가을 낮, 무리 곁(B["jpk.reach"]m) → 접시꽃 씨 B["jpk.seeds"]. 한 사람 하루 한 번.
- 심기 (jpk_plant): 봄·여름·가을, 내 집 B["jpk.home"]m 안 맨땅 (세계 키 "jpk_beds": [x, y, 임자, 심은 날]).
  B["jpk.root"]일 지나면 여름에 꽃대가 선다. 한 사람 B["jpk.max"]포기.
- 장마 동안 핀 접시꽃 곁(B["jpk.near"]m)에 서면 하루 한 번 꽃 높이를 읽는다:
  "장마가 얼마 남았다"를 알려 주고 (몇 할·몇 시진), 기쁨 B["jpk.joy"]초 (jpk_reads). 장마가 걷히는 날을 미리 안다.
- 기록: jpk_takes, jpk_planted, jpk_reads.
"""
import math
import zlib

from ..config import B
from ..terrain import dist, river_x, river_w, in_wreck, CAMP, MEADOW, GRAVEL, CYCLE
from .village import struct_role

SEED = "접시꽃 씨"
PLANT_SEASONS = ("봄", "여름", "가을")


class JeopsikkotSystem:
    COMMANDS = {"jpk_take": ("_cmd_jpk_take", True), "jpk_plant": ("_cmd_jpk_plant", True)}

    def jpk_spot(self):
        c = getattr(self, "_jpk_cache", None)
        if c is not None:
            return c
        side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
        avoid = [self.ipb_tree(), self.dmj_spot(), self.uey_spot(), self.ayk_spot(), self.gnr_spot(), self.dbk_spot(),
                 self.bkt_spot(), self.ggj_spot(), self.ssh_spot()] + list(self.mru_trees())
        out = None
        for k in range(400):
            h = zlib.crc32(f"jpk:{k}".encode())
            a = math.radians(h % 360)
            r = B["jpk.far"] + (h >> 9) % 15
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
            out = (round(CAMP[0] + B["jpk.far"], 1), round(CAMP[1] + 14, 1))
        self._jpk_cache = out
        return out

    def jpk_beds(self):
        b = getattr(self, "jpk_beds_list", None)
        if b is None:
            b = self.jpk_beds_list = []
        return b

    def jpk_jangma_frac(self):
        """장마 중이면 지나간 몫 0~1, 아니면 None."""
        if not self.jangma_on():
            return None
        total = max(1.0, B["jangma.days"] * CYCLE)
        left = max(0.0, self.jangma_until - self.t)
        return max(0.0, min(1.0, 1.0 - left / total))

    def jpk_level(self):
        """꽃 높이: -1 아무것도 없음(겨울), 0 잎만(봄), 0.15~1 여름 꽃 높이, 2 가을 씨꼬투리."""
        if self.season == "겨울":
            return -1.0
        if self.season == "봄":
            return 0.0
        if self.season == "가을":
            return 2.0
        f = self.jpk_jangma_frac()
        if f is not None:
            return round(0.15 + 0.85 * f, 2)
        if self.season_day()[0] < int(B["jangma.start"]):
            return 0.15
        return 1.0

    def _jpk_home(self, p):
        best = None
        for s in self.structs.values():
            if s.owner == p.id and struct_role(s.kind) == "shelter":
                d = dist(s.x, s.y, p.x, p.y)
                if best is None or d < best[0]:
                    best = (d, s)
        return best[1] if best else None

    def jpk_can_take(self, p):
        x, y = self.jpk_spot()
        return (self.season == "가을" and not self.is_night and getattr(p, "jpk_day", None) != self.day_no
                and dist(x, y, p.x, p.y) <= B["jpk.reach"])

    def _cmd_jpk_take(self, p, msg):
        x, y = self.jpk_spot()
        if dist(x, y, p.x, p.y) > B["jpk.reach"]:
            return p.say("접시꽃 무리 곁으로 가자.") or True
        if self.season != "가을":
            return p.say("씨는 꽃이 다 지고 꼬투리가 여무는 가을에 받는다.") or True
        if self.is_night:
            return p.say("어두워서 안 보인다.") or True
        if getattr(p, "jpk_day", None) == self.day_no:
            return p.say("오늘은 씨를 받았다. 내일 또 오자.") or True
        n = int(B["jpk.seeds"])
        if p.add(SEED, n) <= 0:
            return p.say("가방이 꽉 찼다.") or True
        p.jpk_day = self.day_no
        p.jpk_takes = getattr(p, "jpk_takes", 0) + 1
        p.out.append({"k": "got", "m": f"+접시꽃 씨 {n}", "item": SEED})
        p.say("마른 꽃대의 동그란 꼬투리를 비틀자 납작한 씨가 동전처럼 겹겹이 쏟아졌다. 집 곁에 심으면 내년 여름 장마를 알려 줄 거다.", "good")
        return True

    def jpk_plant_why(self, p, at=None):
        px, py = at if at else (p.x, p.y)
        if not at and not p.has(SEED):
            return "접시꽃 씨가 없다."
        if self.season not in PLANT_SEASONS:
            return "언 땅엔 못 심는다. 봄이 오면 심자."
        s = self._jpk_home(p)
        if s is None or not (2.0 <= dist(s.x, s.y, px, py) <= B["jpk.home"]):
            return "내 집 곁 담 밑에 심자."
        if self.cell(px, py) not in (MEADOW, GRAVEL):
            return "풀밭 맨땅에 심자."
        if any(o is not s and dist(o.x, o.y, px, py) < 2.0 for o in self.structs.values()):
            return "다른 것이 놓인 자리다. 빈 맨땅에 심자."
        if any(dist(f.x, f.y, px, py) < 2.5 for f in self.fires.values()):
            return "불 곁이다. 빈 맨땅에 심자."
        if any(dist(b[0], b[1], px, py) < 1.5 for b in self.jpk_beds() + self.ssh_beds() + self.gnr_hedges() + self.bkt_beds()):
            return "곁이 비좁다. 빈 맨땅에 심자."
        if sum(1 for b in self.jpk_beds() if b[2] == p.id) >= int(B["jpk.max"]):
            return "접시꽃은 이만하면 넉넉하다."
        return None

    def jpk_free_spot(self, p):
        s = self._jpk_home(p)
        if s is None:
            return None
        for r in (3.5, 5.0, 2.5):
            for k in range(12):
                a = 0.6 + k * (math.pi / 6)
                x, y = s.x + math.cos(a) * r, s.y + math.sin(a) * r
                if self.jpk_plant_why(p, (x, y)) is None:
                    return [round(x, 1), round(y, 1)]
        return None

    def _cmd_jpk_plant(self, p, msg):
        at = None
        try:
            if msg.get("x") is not None:
                at = (float(msg["x"]), float(msg["y"]))
        except (TypeError, ValueError, KeyError):
            at = None
        if at and dist(at[0], at[1], p.x, p.y) > 3.0:
            at = None
        if not p.has(SEED):
            return p.say("접시꽃 씨가 없다.") or True
        why = self.jpk_plant_why(p, at)
        if why:
            return p.say(why) or True
        x, y = at if at else (p.x, p.y)
        p.take(SEED)
        self.jpk_beds().append([round(x, 1), round(y, 1), p.id, self.day_no])
        p.jpk_planted = getattr(p, "jpk_planted", 0) + 1
        self.structs_changed = True
        p.say("집 담 밑 맨땅에 접시꽃 씨를 묻었다. 여름이면 내 키보다 높이 꽃대가 서고, 장마가 지나는 만큼 꽃이 아래서부터 피어 오른다.", "good")
        return True

    def _jpk_grown(self, b):
        return self.day_no - b[3] >= int(B["jpk.root"])

    def _step_jeopsikkot(self, dt):
        self._jpk_acc = getattr(self, "_jpk_acc", 0.0) + dt
        if self._jpk_acc < 3.0:
            return
        self._jpk_acc = 0.0
        f = self.jpk_jangma_frac()
        if f is None or self.season != "여름":
            return
        for p in self.people.values():
            if p.bot or not p.alive or not getattr(p, "connected", False) or getattr(p, "jpk_read_day", None) == self.day_no:
                continue
            near = any(self._jpk_grown(b) and dist(b[0], b[1], p.x, p.y) <= B["jpk.near"] for b in self.jpk_beds())
            if not near:
                x, y = self.jpk_spot()
                near = dist(x, y, p.x, p.y) <= B["jpk.near"]
            if not near:
                continue
            p.jpk_read_day = self.day_no
            p.jpk_reads = getattr(p, "jpk_reads", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["jpk.joy"])
            lv = 0.15 + 0.85 * f
            hours = max(1, round((self.jangma_until - self.t) / 150.0))
            tenth = max(1, min(9, int(lv * 10)))
            p.say(f"빗속에 접시꽃이 아래서부터 {tenth}할쯤 피어 올라갔다. 꼭대기까지 피면 장마가 걷힌다 — 앞으로 {hours}시진 남짓. 그때까지 창고를 잘 말려 두자.", "info")

    def jpk_view(self, p):
        """{"s": [무리 x, y, 씨 받을 수 있나] 또는 None, "lv": 꽃 높이, "b": [[x, y, 자랐나, 내 것]…] (60m), "pl", "sp", "mine"}."""
        if p.bot:
            return None
        x, y = self.jpk_spot()
        lv = self.jpk_level()
        out = {"s": None, "lv": lv, "b": [], "pl": 0, "mine": sum(1 for b in self.jpk_beds() if b[2] == p.id)}
        if lv >= 0 and (dist(x, y, p.x, p.y) <= 80 or self.season == "가을"):
            out["s"] = [x, y, 1 if self.jpk_can_take(p) else 0]
        for b in self.jpk_beds():
            if dist(b[0], b[1], p.x, p.y) <= 60:
                out["b"].append([b[0], b[1], 1 if self._jpk_grown(b) else 0, 1 if b[2] == p.id else 0])
        if p.has(SEED) and self.season in PLANT_SEASONS:
            out["sp"] = self.jpk_free_spot(p)
            if out["sp"] and dist(out["sp"][0], out["sp"][1], p.x, p.y) <= 3.0:
                out["pl"] = 1
            elif self.jpk_plant_why(p) is None:
                out["pl"] = 1
        if out["s"] is None and not out["b"] and not p.has(SEED):
            return None
        return out
