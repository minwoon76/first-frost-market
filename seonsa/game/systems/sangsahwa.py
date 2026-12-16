"""상사화 (칠백예순여섯째 장 "상사화").

- 마을 둘레 풀밭 한 곳(ssh_spot)에 상사화 무리가 있다. 봄엔 잎만 무성하다가 여름이 오기 전에 잎이 다 지고,
  늦여름(여름 B["ssh.bloom_from"]일째~)에 잎 하나 없이 꽃대만 쑥 올라와 연분홍 꽃이 핀다 — 잎과 꽃이 끝내 서로 못 만난다.
- 알뿌리 캐기 (ssh_dig): 봄 낮, 무리 곁(B["ssh.reach"]m)에서 → 상사화 알뿌리 1. 한 사람 하루 한 번.
- 심기 (ssh_plant): 봄·여름, 내 집 B["ssh.home"]m 안이나 무덤 B["ssh.grave"]m 안 맨땅 (세계 키 "ssh_beds": [x, y, 임자, 심은 날]).
  심은 그해 늦여름부터 꽃이 핀다 (B["ssh.root"]일은 지나야).
- 늦여름, 핀 상사화 곁(B["ssh.near"]m)에 서면 두고 온 식구 생각: 하루 한 번 외로움이 B["ssh.ease"] 풀리고 (oeroum.lonely_ease)
  기쁨 B["ssh.joy"]초 (ssh_visits). 무덤 곁에 심었으면 그 사람 이름을 부르며 그리워한다.
- 기록: ssh_digs, ssh_planted, ssh_visits.
"""
import math
import zlib

from ..config import B
from ..terrain import dist, river_x, river_w, in_wreck, CAMP, MEADOW, GRAVEL
from .village import struct_role

BULB = "상사화 알뿌리"


class SangsahwaSystem:
    COMMANDS = {"ssh_dig": ("_cmd_ssh_dig", True), "ssh_plant": ("_cmd_ssh_plant", True)}

    def ssh_spot(self):
        c = getattr(self, "_ssh_cache", None)
        if c is not None:
            return c
        side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
        avoid = [self.ipb_tree(), self.dmj_spot(), self.uey_spot(), self.ayk_spot(), self.gnr_spot(), self.dbk_spot(), self.bkt_spot(), self.ggj_spot()] + list(self.mru_trees())
        out = None
        for k in range(400):
            h = zlib.crc32(f"ssh:{k}".encode())
            a = math.radians(h % 360)
            r = B["ssh.far"] + (h >> 9) % 15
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
            out = (round(CAMP[0] - B["ssh.far"], 1), round(CAMP[1] - 16, 1))
        self._ssh_cache = out
        return out

    def ssh_beds(self):
        b = getattr(self, "ssh_beds_list", None)
        if b is None:
            b = self.ssh_beds_list = []
        return b

    def ssh_state(self):
        """0 맨땅, 1 잎 (봄), 2 꽃 (늦여름)."""
        if self.season == "봄":
            return 1
        if self.season == "여름" and self.season_day()[0] >= int(B["ssh.bloom_from"]):
            return 2
        return 0

    def _ssh_home(self, p):
        best = None
        for s in self.structs.values():
            if s.owner == p.id and struct_role(s.kind) == "shelter":
                d = dist(s.x, s.y, p.x, p.y)
                if best is None or d < best[0]:
                    best = (d, s)
        return best[1] if best else None

    def _ssh_grave_near(self, x, y, r):
        for g in self.graves.values():
            if getattr(g, "cause", "") != "drop" and g.name and dist(g.x, g.y, x, y) <= r:
                return g
        return None

    def ssh_can_dig(self, p):
        x, y = self.ssh_spot()
        return (self.season == "봄" and not self.is_night and getattr(p, "ssh_day", None) != self.day_no
                and dist(x, y, p.x, p.y) <= B["ssh.reach"])

    def _cmd_ssh_dig(self, p, msg):
        x, y = self.ssh_spot()
        if dist(x, y, p.x, p.y) > B["ssh.reach"]:
            return p.say("상사화 무리 곁으로 가자.") or True
        if self.season != "봄":
            return p.say("알뿌리는 잎이 무성한 봄에 캐야 찾을 수 있다.") or True
        if self.is_night:
            return p.say("어두워서 안 보인다.") or True
        if getattr(p, "ssh_day", None) == self.day_no:
            return p.say("오늘은 한 뿌리 캤다. 무리가 상하지 않게 내일 또 오자.") or True
        if p.add(BULB, 1) <= 0:
            return p.say("가방이 꽉 찼다.") or True
        p.ssh_day = self.day_no
        p.ssh_digs = getattr(p, "ssh_digs", 0) + 1
        p.out.append({"k": "got", "m": "+상사화 알뿌리", "item": BULB})
        p.say("무성한 잎 밑을 파니 동그란 알뿌리가 나왔다. 잎은 여름 전에 다 지고, 늦여름에야 잎 없이 꽃만 핀다더라. 잎과 꽃이 서로 못 만나 '상사화'. 집 곁에 심자.", "good")
        return True

    def ssh_plant_why(self, p, at=None):
        px, py = at if at else (p.x, p.y)
        if not at and not p.has(BULB):
            return "상사화 알뿌리가 없다."
        if self.season not in ("봄", "여름"):
            return "봄·여름에 심자."
        s = self._ssh_home(p)
        home_ok = s is not None and 2.0 <= dist(s.x, s.y, px, py) <= B["ssh.home"]
        grave = self._ssh_grave_near(px, py, B["ssh.grave"])
        if not home_ok and grave is None:
            return "내 집 곁이나, 그리운 사람 무덤 곁에 심자."
        if self.cell(px, py) not in (MEADOW, GRAVEL):
            return "풀밭 맨땅에 심자."
        if any(o is not s and dist(o.x, o.y, px, py) < 2.0 for o in self.structs.values()):
            return "다른 것이 놓인 자리다. 빈 맨땅에 심자."
        if any(dist(f.x, f.y, px, py) < 2.5 for f in self.fires.values()):
            return "불 곁이다. 빈 맨땅에 심자."
        if any(dist(b[0], b[1], px, py) < 1.5 for b in self.ssh_beds() + self.gnr_hedges() + self.bkt_beds()):
            return "곁이 비좁다. 빈 맨땅에 심자."
        if sum(1 for b in self.ssh_beds() if b[2] == p.id) >= int(B["ssh.max"]):
            return "상사화는 이만하면 넉넉하다."
        return None

    def ssh_free_spot(self, p):
        s = self._ssh_home(p)
        if s is None:
            return None
        for r in (4.0, 5.5, 3.0):
            for k in range(12):
                a = 2.2 + k * (math.pi / 6)
                x, y = s.x + math.cos(a) * r, s.y + math.sin(a) * r
                if self.ssh_plant_why(p, (x, y)) is None:
                    return [round(x, 1), round(y, 1)]
        return None

    def _cmd_ssh_plant(self, p, msg):
        at = None
        try:
            if msg.get("x") is not None:
                at = (float(msg["x"]), float(msg["y"]))
        except (TypeError, ValueError, KeyError):
            at = None
        if at and dist(at[0], at[1], p.x, p.y) > 3.0:
            at = None
        if not p.has(BULB):
            return p.say("상사화 알뿌리가 없다.") or True
        why = self.ssh_plant_why(p, at)
        if why:
            return p.say(why) or True
        x, y = at if at else (p.x, p.y)
        p.take(BULB)
        self.ssh_beds().append([round(x, 1), round(y, 1), p.id, self.day_no])
        p.ssh_planted = getattr(p, "ssh_planted", 0) + 1
        self.structs_changed = True
        g = self._ssh_grave_near(x, y, B["ssh.grave"])
        if g is not None:
            p.say(f"{g.name}의 무덤 곁에 상사화 알뿌리를 묻었다. 늦여름이면 잎 없이 꽃만 올라와 그리움을 전하겠지.", "good")
        else:
            p.say("집 곁 맨땅에 상사화 알뿌리를 묻었다. 늦여름이면 잎 하나 없이 연분홍 꽃이 핀다. 두고 온 식구들 얼굴이 떠오른다.", "good")
        return True

    def _ssh_bloomed(self, b):
        return self.ssh_state() == 2 and self.day_no - b[3] >= int(B["ssh.root"])

    def _step_sangsahwa(self, dt):
        self._ssh_acc = getattr(self, "_ssh_acc", 0.0) + dt
        if self._ssh_acc < 3.0:
            return
        self._ssh_acc = 0.0
        if self.ssh_state() != 2 or self.is_night:
            return
        for p in self.people.values():
            if p.bot or not p.alive or not getattr(p, "connected", False) or getattr(p, "ssh_visit_day", None) == self.day_no:
                continue
            bed = next((b for b in self.ssh_beds() if self._ssh_bloomed(b) and dist(b[0], b[1], p.x, p.y) <= B["ssh.near"]), None)
            if bed is None:
                x, y = self.ssh_spot()
                if dist(x, y, p.x, p.y) > B["ssh.near"]:
                    continue
                bed = [x, y, None, -999]
            p.ssh_visit_day = self.day_no
            p.ssh_visits = getattr(p, "ssh_visits", 0) + 1
            self.lonely_ease(p, B["ssh.ease"])
            p.joy = max(getattr(p, "joy", 0.0), B["ssh.joy"])
            g = self._ssh_grave_near(bed[0], bed[1], B["ssh.grave"] + 1)
            if g is not None:
                p.say(f"{g.name}의 무덤 곁 상사화가 잎 없이 피었다. \"보고 싶다.\" 한참을 앉아 있다 일어섰다. 마음이 조금 가볍다.", "good")
            else:
                p.say("잎 하나 없이 피어난 연분홍 상사화. 잎과 꽃이 끝내 못 만난다더니… 두고 온 식구 얼굴이 아른거린다. 그래도 여기서 꿋꿋이 살아야지. 마음이 조금 풀렸다.", "good")

    def ssh_view(self, p):
        """{"s": [무리 x, y, 캘 수 있나] 또는 None, "st": 0/1/2, "b": [[x, y, 핌 1/0, 내 것]…] (60m), "pl", "sp", "mine": 심은 수}."""
        if p.bot:
            return None
        x, y = self.ssh_spot()
        st = self.ssh_state()
        out = {"s": None, "st": st, "b": [], "pl": 0, "mine": sum(1 for b in self.ssh_beds() if b[2] == p.id)}
        if st and (dist(x, y, p.x, p.y) <= 80 or self.season == "봄"):
            out["s"] = [x, y, 1 if self.ssh_can_dig(p) else 0]
        for b in self.ssh_beds():
            if dist(b[0], b[1], p.x, p.y) <= 60:
                out["b"].append([b[0], b[1], 1 if self._ssh_bloomed(b) else 0, 1 if b[2] == p.id else 0])
        if p.has(BULB) and self.season in ("봄", "여름"):
            out["sp"] = self.ssh_free_spot(p)
            if out["sp"] and dist(out["sp"][0], out["sp"][1], p.x, p.y) <= 3.0:
                out["pl"] = 1
            elif self.ssh_plant_why(p) is None:
                out["pl"] = 1
        if out["s"] is None and not out["b"] and not p.has(BULB):
            return None
        return out
