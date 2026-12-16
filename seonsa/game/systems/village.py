"""건물과 마을: 움막(지붕), 창고(마을 사람만), 마을 깃발, 받아들이기·쫓아내기.

어떤 레시피가 어떤 건물이 되는지는 data/recipes.json 의 place 값(shelter/store/flag).
"""
import math

from ..config import B, RECIPES, JOBS
from ..entities import Struct
from ..terrain import WATER, CLIFF, in_wreck, dist, river_x


def struct_role(kind):
    return (RECIPES.get(kind) or {}).get("place")


def home_of(kind):
    """집 성능 (recipes.json 의 home). 없으면 기본 움막 값."""
    h = (RECIPES.get(kind) or {}).get("home") or {}
    return {"tier": h.get("tier", 1), "radius": h.get("radius", B["village.shelter_radius"]),
            "cold": h.get("cold", B["cold.shelter"]), "sleep": h.get("sleep", 1.0), "storm_break": h.get("storm_break", 0.0)}


class VillageSystem:
    COMMANDS = {
        "store_put": ("_cmd_store_put", True),
        "store_take": ("_cmd_store_take", True),
        "invite": ("_cmd_invite", True),
        "kick": ("_cmd_kick", True),
        "ask_join": ("_cmd_ask_join", True),
    }

    def init_village(self):
        self.structs = {}
        self.villages = {}
        self.structs_changed = True

    def _cmd_store_put(self, p, msg):
        return self._store_put(p, msg.get("id"), msg.get("item"), int(msg.get("n", 1) or 1))

    def _cmd_store_take(self, p, msg):
        return self._store_take(p, msg.get("id"), msg.get("item"), int(msg.get("n", 1) or 1))

    def _cmd_invite(self, p, msg):
        return self._village_invite(p, msg.get("id"))

    def _cmd_ask_join(self, p, msg):
        """마을 사람에게 '들어가고 싶다'고 말한다. 받아들이는 건 그 사람이 정한다."""
        o = self._person_near(p, msg.get("id"), 4.0)
        v = self.villages.get(getattr(o, "village", None)) if o else None
        if not v:
            return p.say("마을 사람에게 가까이 가서 말해야 한다.")
        if getattr(p, "village", None) == v["id"]:
            return p.say("이미 이 마을 사람이다.")
        if p.id in v["banned"]:
            return p.say(f"'{v['name']}'에서 쫓겨났다. 세운 사람만 다시 받아 줄 수 있다.")
        if self.t < getattr(p, "ask_join_at", -1e9):
            return p.say("방금 말했다. 대답을 기다리자.")
        p.ask_join_at = self.t + 20
        p.say(f"{self.label_for(p, o)}에게 '{v['name']}'에 들어가고 싶다고 말했다.")
        o.out.append({"k": "good", "who": p.id,
                      "m": f"{self.label_for(o, p)}이(가) '{v['name']}'에 들어오고 싶어 한다. 다가가서 받아들일 수 있다."})
        if o.bot:
            o.bot.on_ask_join(p, v)
        return True

    def village_alive(self, v):
        """마을에 아직 산 사람이 있나 (접속을 끊은 사람도 산 사람)."""
        return any((o := self.people.get(m)) is not None and o.alive for m in v["members"])

    def _village_adopt(self, p, s, x, y):
        """재미 시험 18: 앞서 살다 죽은 사람(옛 나)의 빈 마을 곁에서 깃발을 꽂으면 그 마을을 물려받는다.
        (전엔 빈 마을이 가로막아 들어갈 수도, 새로 세울 수도 없어 하루를 두 곳 사이에서 오갔다)"""
        v = next((v for v in self.villages.values() if dist(v["x"], v["y"], x, y) < B["village.min_gap"] and not self.village_alive(v)), None)
        if v is None or p.id in v["banned"]:
            return False
        v["members"] = {p.id}
        v["founder"], v["founder_name"] = p.id, p.name
        v["chief"] = v["chief_name"] = None
        s.village = v["id"]
        s.name = v["name"]
        p.village = v["id"]
        self.broadcast(f"{p.name}이(가) 비어 있던 '{v['name']}'에 새 깃발을 꽂았다. 마을이 다시 살아난다.", "legend")
        return True

    def _cmd_kick(self, p, msg):
        return self._village_kick(p, msg.get("id"))

    def _place_struct(self, p, kind, name=None):
        old = self.upgrade_target(p, kind)
        if old:   # 고쳐 짓기: 같은 자리, 같은 주인, 종류만 올라간다
            old.kind = kind
            self.structs_changed = True
            return old
        ang = p.facing
        x, y = p.x + math.cos(ang) * 2.0, p.y + math.sin(ang) * 2.0
        if struct_role(kind) in ("fence", "road"):   # 울타리는 내가 선 자리를 가운데로 친다. 돌길은 발밑에 깐다
            x, y = p.x, p.y
        if struct_role(kind) == "bridge":   # 다리는 선 자리의 강 한가운데에 놓인다
            x, y = river_x(p.y), p.y
        s = Struct(self.nid(), kind, x, y, p.id)
        s.village = self.village_at(x, y)
        if struct_role(kind) == "levee":
            s.inv["튼튼"] = 100
            p.levees = getattr(p, "levees", 0) + 1
        if struct_role(kind) == "cairn":   # 밑단에 놓은 돌도 센다
            s.inv["돌"] = int(RECIPES[kind]["need"].get("돌", 0))
        if struct_role(kind) == "stall":
            st = (JOBS.get(p.job) or {}).get("stall", {})
            s.name = f"{p.name}네 {st.get('name', '가판')}"
            s.job = p.job
        if struct_role(kind) == "flag" and self._village_adopt(p, s, x, y):
            pass
        elif struct_role(kind) == "flag":
            v = {"id": s.id, "name": (name or f"{p.name}네 마을")[:12], "founder": p.id, "founder_name": p.name,
                 "members": {p.id}, "banned": set(), "x": x, "y": y, "day": self.day_no}
            self.villages[s.id] = v
            s.village = s.id
            s.name = v["name"]
            p.village = s.id
            self.broadcast(f"{p.name}이(가) 깃발을 꽂고 '{v['name']}'을(를) 세웠다.", "legend")
        self.structs[s.id] = s
        self.structs_changed = True
        return s

    def village_at(self, x, y):
        for v in self.villages.values():
            if dist(x, y, v["x"], v["y"]) < B["village.radius"]:
                return v["id"]
        return None

    def check_place(self, p, name):
        if self.upgrade_target(p, name):   # 제자리 고쳐 짓기는 선 자리가 아니라 있던 집 자리에 짓는다 (재미 시험: 열차 칸 곁 풀 천막을 칸 안에 서서 고치려다 하루 넘게 "열차 칸 안에는 지을 수 없다")
            return None
        c = self.cell(p.x, p.y)
        if c in (WATER, CLIFF) or self.flooded(p.x, p.y):
            return "물가나 절벽에는 지을 수 없다."
        if in_wreck(p.x, p.y):
            return "열차 칸 안에는 지을 수 없다."
        if struct_role(name) == "fence":   # 울타리는 움막·불 둘레에 친다. 울타리끼리만 겹치지 않게.
            if self.in_fence(p.x, p.y, B["village.fence_radius"]):
                return "가까이에 이미 울타리가 있다."
            return None
        if struct_role(name) == "road":   # 돌길은 4m 규칙 없이 이어 깐다 (road.py)
            return self.road_check_place(p)
        if struct_role(name) == "ondol":   # 구들은 집에 붙여 놓는다 (집과 4m 규칙 없이)
            return self.ondol_check_place(p)
        for s in self.structs.values():
            if dist(s.x, s.y, p.x, p.y) < 4 and struct_role(s.kind) != "road":
                return "가까이에 이미 지은 것이 있다."
        if struct_role(name) == "trap":
            return self.trap_check_place(p)
        if struct_role(name) == "sot":
            return self.sot_check_place(p)
        if struct_role(name) == "swing":
            return self.swing_check_place(p)
        if struct_role(name) == "torchpost":
            return self.torchpost_check_place(p)
        if struct_role(name) == "herbbed" and self.cell(p.x, p.y) == WATER:
            return "물속엔 심을 수 없다."
        if struct_role(name) == "net":
            return self.net_check_place(p)
        if struct_role(name) == "tongbal":
            return self.tongbal_check_place(p)
        if struct_role(name) == "naru":
            return self.naru_check_place(p)
        if struct_role(name) == "ditch":
            return self.ditch_check_place(p)
        if struct_role(name) == "paddy":
            return self.paddy_check_place(p)
        if struct_role(name) == "mill":
            return self.mill_check_place(p)
        if struct_role(name) == "tap":   # 수도 (sudo.py)
            return self.tap_check_place(p)
        if struct_role(name) == "pump":   # 양수기 (yangsu.py)
            return self.pump_check_place(p)
        if struct_role(name) == "dynamo":   # 물레 발전기 (baljeon.py)
            return self.dyn_check_place(p)
        if struct_role(name) == "bridge":
            return self.bridge_check_place(p, name)
        if struct_role(name) == "beacon":
            return self.beacon_check_place(p)
        if struct_role(name) == "carving":
            return self.carving_check_place(p)
        if struct_role(name) == "well":
            return self.well_check_place(p)
        if struct_role(name) == "levee":
            return self.levee_check_place(p)
        if struct_role(name) == "snare":
            return self.snare_check_place(p)
        if struct_role(name) == "flag":
            for v in self.villages.values():
                if dist(v["x"], v["y"], p.x, p.y) < B["village.min_gap"] and self.village_alive(v):   # 산 사람이 없는 마을 곁엔 새로 세운다 (그 마을을 물려받는다)
                    return f"가까이에 이미 '{v['name']}'이(가) 있다. 그 마을에 들어가거나 더 멀리 가자."
            if getattr(p, "village", None):
                return "이미 마을 사람이다."
        return None

    def in_fence(self, x, y, pad=0.0):
        r = B["village.fence_radius"] + pad
        for s in self.structs.values():
            if struct_role(s.kind) == "fence" and dist(x, y, s.x, s.y) < r:
                return s
        return None

    def in_shelter(self, x, y):
        best = None
        for s in self.structs.values():
            if struct_role(s.kind) == "shelter" and dist(x, y, s.x, s.y) < home_of(s.kind)["radius"]:
                if not best or home_of(s.kind)["tier"] > home_of(best.kind)["tier"]:
                    best = s
        return best

    def upgrade_target(self, p, name):
        """가까이에 고쳐 지을 수 있는 건물이 있으면 돌려준다 (내 것이거나 우리 마을 것)."""
        base = (RECIPES.get(name) or {}).get("upgrade_from")
        if not base:
            return None
        best, bk = None, None
        for s in self.structs.values():
            if s.kind == base and self.may_use(p, s) and (s.owner == p.id or s.village):
                d = dist(p.x, p.y, s.x, s.y)
                k = (s.owner != p.id, d)   # 내 집이 먼저 (이웃 집을 대신 고쳐 짓지 않게)
                if d < 4.0 and (bk is None or k < bk):
                    best, bk = s, k
        return best

    def recipe_need(self, p, name):
        rec = RECIPES.get(name) or {}
        if rec.get("upgrade_need") and self.upgrade_target(p, name):
            return rec["upgrade_need"]
        return rec.get("need", {})

    def may_use(self, p, s):
        if s.owner == p.id:
            return True
        if s.owner is not None and getattr(p, "spouse", None) == s.owner and self.spouse_of(p):   # 짝의 집·창고는 내 것처럼
            return True
        v = self.villages.get(s.village) if s.village else None
        if v:
            if p.id in v["banned"]:
                return False
            return p.id in v["members"]
        return struct_role(s.kind) != "store"

    def _struct_near(self, p, sid, rng=3.2):
        s = self.structs.get(sid)
        if not s or dist(p.x, p.y, s.x, s.y) > rng:
            return None
        return s

    def _store_put(self, p, sid, item, n):
        s = self._struct_near(p, sid)
        if not s or struct_role(s.kind) != "store" or not p.has(item) or item in ("말", "매", "송아지", "소", "당나귀"):
            return
        if not self.may_use(p, s):
            return p.say("잠겨 있다. 이 마을 사람만 열 수 있다.", "warn")
        n = min(max(1, n), p.inv.get(item, 0), self.store_free(s))
        if n <= 0:
            return p.say("창고가 가득 찼다.")
        self.cart_note(p)
        p.take(item, n)
        s.inv[item] = s.inv.get(item, 0) + n
        self.structs_changed = True
        self.cart_note(p, n)
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 창고에 {item} {n}개를 넣었다.", s.x, s.y)

    def _store_take(self, p, sid, item, n):
        s = self._struct_near(p, sid)
        if not s or struct_role(s.kind) != "store" or s.inv.get(item, 0) <= 0:
            return
        if item == "가마니" and s.kind == "창고":
            return p.say("가마니는 창고 바닥에 깔아 두었다. 꺼내지 않는다.")
        if not self.may_use(p, s):
            self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 잠긴 창고를 열려고 했다.", s.x, s.y)
            if p.bot:
                p.bot.on_locked()
            return p.say("잠겨 있다. 이 마을 사람만 열 수 있다.", "warn")
        n = min(max(1, n), s.inv[item], p.inv_cap() - p.count())
        if n <= 0:
            return p.say("더 들 수 없다.")
        s.inv[item] -= n
        if s.inv[item] <= 0:
            del s.inv[item]
        p.add(item, n)
        self.structs_changed = True
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 창고에서 {item} {n}개를 꺼냈다.", s.x, s.y)

    def _village_invite(self, p, pid):
        v = self.villages.get(getattr(p, "village", None))
        o = self._person_near(p, pid, 4.0)
        if not v or not o:
            return p.say("마을 사람만 다른 사람을 받아들일 수 있다.")
        if o.id in v["banned"] and p.id != v["founder"]:
            return p.say("쫓겨난 사람은 마을을 세운 사람만 다시 받아들일 수 있다.")
        if getattr(o, "village", None) == v["id"]:
            return p.say("이미 우리 마을 사람이다.")
        v["banned"].discard(o.id)
        v["members"].add(o.id)
        o.village = v["id"]
        o.known.add(p.id)
        o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 당신을 '{v['name']}' 사람으로 받아들였다. 마을 창고를 쓸 수 있다."})
        p.say(f"{self.label_for(p, o)}을(를) 마을 사람으로 받아들였다.", "good")
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) {self.label_for(w, o)}을(를) '{v['name']}'에 받아들였다.",
                     p.x, p.y, exclude=(o.id,))
        self.structs_changed = True
        if o.bot:
            o.bot.on_gift(p, "마을")

    def _village_kick(self, p, pid):
        v = self.villages.get(getattr(p, "village", None))
        o = self.people.get(pid)
        if not v or not o or (p.id != v["founder"] and not self.is_chief(p)):   # 이장도 (seongeo.py)
            return p.say("마을을 세운 사람이나 이장만 쫓아낼 수 있다.")
        if o.id == p.id:
            return
        v["members"].discard(o.id)
        v["banned"].add(o.id)
        if getattr(o, "village", None) == v["id"]:
            o.village = None
        o.out.append({"k": "alarm", "m": f"'{v['name']}'에서 쫓겨났다. 마을 창고와 움막을 쓸 수 없다."})
        self.broadcast(f"{o.name}이(가) '{v['name']}'에서 쫓겨났다.", "world", v["x"], v["y"], 150)
        self.structs_changed = True
        if o.bot:
            o.bot.on_kicked(p)

    def _remove_struct(self, s):
        """홍수 등으로 건물이 사라질 때. 깃발이면 마을도 사라진다."""
        del self.structs[s.id]
        if struct_role(s.kind) == "flag":
            v = self.villages.pop(s.id, None)
            if v:
                for p in self.people.values():
                    if getattr(p, "village", None) == v["id"]:
                        p.village = None
        self.structs_changed = True
