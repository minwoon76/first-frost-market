"""개나리 (칠백예순둘째 장 "개나리").

- 마을 둘레 풀밭 한 곳(gnr_spot)에 늘어진 개나리 덤불이 있다. 봄이면 온통 노랗다.
- 가지 꺾기 (gnr_cut): 겨울 끝(겨울 B["gnr.cut_from"]일째부터)·봄 낮, 덤불 곁(B["gnr.reach"]m)에서 → 개나리 가지 B["gnr.n"]개. 한 사람 하루 한 번.
- 꺾꽂이 (gnr_plant): 겨울 끝·봄, 내 집 B["gnr.home"]m 안 맨땅에 가지 하나를 꽂는다 (세계 키 "gnr_hedges": [x, y, 임자, 꽂은 날]).
  꽂고 B["gnr.root"]일 지나면 뿌리가 내려 덤불이 된다. 덤불끼리 B["gnr.gap"]m 넘게 떨어져야 한다. 한 사람 B["gnr.max"]그루까지.
- 봄, 내 집 곁에 뿌리 내린 개나리가 B["gnr.need"]그루 넘게 노랗게 피면: 하루 한 번 집 곁(B["gnr.home"]m)에서 봄기운 —
  기쁨 B["gnr.joy"]초 (gnr_springs). 봄 첫날 "집 둘레가 노랗다" 알림.
- 기록: gnr_cuts, gnr_planted, gnr_springs.
"""
import math
import zlib

from ..config import B
from ..terrain import dist, river_x, river_w, in_wreck, CAMP, MEADOW, GRAVEL
from .village import struct_role

TWIG = "개나리 가지"


class GaenariSystem:
    COMMANDS = {"gnr_cut": ("_cmd_gnr_cut", True), "gnr_plant": ("_cmd_gnr_plant", True)}

    def gnr_spot(self):
        c = getattr(self, "_gnr_cache", None)
        if c is not None:
            return c
        side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
        avoid = [self.ipb_tree(), self.dmj_spot(), self.uey_spot(), self.ayk_spot()] + list(self.mru_trees())
        out = None
        for k in range(400):
            h = zlib.crc32(f"gnr:{k}".encode())
            a = math.radians(h % 360)
            r = B["gnr.near"] + (h >> 9) % 15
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
            out = (round(CAMP[0] + B["gnr.near"], 1), round(CAMP[1] + 12, 1))
        self._gnr_cache = out
        return out

    def _gnr_twig_season(self):
        if self.season == "봄":
            return True
        return self.season == "겨울" and self.season_day()[0] >= int(B["gnr.cut_from"])

    def _gnr_home(self, p):
        best = None
        for s in self.structs.values():
            if s.owner == p.id and struct_role(s.kind) == "shelter":
                d = dist(s.x, s.y, p.x, p.y)
                if best is None or d < best[0]:
                    best = (d, s)
        return best[1] if best else None

    def gnr_hedges(self):
        h = getattr(self, "gnr_hedges_list", None)
        if h is None:
            h = self.gnr_hedges_list = []
        return h

    def _gnr_rooted(self, h):
        return self.day_no - h[3] >= int(B["gnr.root"])

    def gnr_mine_blooming(self, p, s):
        return [h for h in self.gnr_hedges() if h[2] == p.id and self._gnr_rooted(h) and dist(h[0], h[1], s.x, s.y) <= B["gnr.home"] + 2]

    def gnr_can_cut(self, p):
        x, y = self.gnr_spot()
        return (self._gnr_twig_season() and not self.is_night and getattr(p, "gnr_cut_day", None) != self.day_no
                and dist(x, y, p.x, p.y) <= B["gnr.reach"])

    def _cmd_gnr_cut(self, p, msg):
        x, y = self.gnr_spot()
        if dist(x, y, p.x, p.y) > B["gnr.reach"]:
            return p.say("개나리 덤불 곁으로 가자.") or True
        if not self._gnr_twig_season():
            return p.say("가지는 겨울 끝에서 봄 사이에 꺾어 꽂아야 뿌리가 잘 내린다.") or True
        if getattr(p, "gnr_cut_day", None) == self.day_no:
            return p.say("오늘은 꺾을 만큼 꺾었다. 덤불이 상하지 않게 내일 또 오자.") or True
        got = max(0, p.add(TWIG, int(B["gnr.n"])))
        if got <= 0:
            return p.say("가방이 꽉 찼다.") or True
        p.gnr_cut_day = self.day_no
        p.gnr_cuts = getattr(p, "gnr_cuts", 0) + 1
        p.out.append({"k": "got", "m": f"+개나리 가지 {got}", "item": TWIG})
        p.say(f"늘어진 개나리 가지를 한 뼘 반씩 똑똑 꺾었다 ({got}개). 집 둘레 맨땅에 꽂아 두면 뿌리가 내린다.", "good")
        return True

    def gnr_plant_why(self, p, at=None):
        """꽂을 수 없는 까닭, 꽂을 수 있으면 None. at=(x, y) 면 그 자리를 따진다 (안내 빈자리 찾기)."""
        px, py = at if at else (p.x, p.y)
        if not at and not p.has(TWIG):
            return "개나리 가지가 없다. 개나리 덤불에서 꺾어 오자."
        if not self._gnr_twig_season():
            return "가지는 겨울 끝에서 봄 사이에 꽂아야 뿌리가 내린다."
        s = home = self._gnr_home(p)
        if s is None or dist(s.x, s.y, px, py) > B["gnr.home"]:
            return "내 집 둘레에 꽂자."
        if dist(s.x, s.y, px, py) < 2.5:
            return "집에 너무 붙었다. 몇 걸음 떨어진 맨땅에 꽂자."
        if self.cell(px, py) not in (MEADOW, GRAVEL):
            return "풀밭 맨땅에 꽂자."
        if any(s is not home and dist(s.x, s.y, px, py) < 2.5 for s in self.structs.values()):
            return "다른 것이 놓인 자리다. 빈 맨땅에 꽂자."
        if any(f.x is not None and dist(f.x, f.y, px, py) < 2.5 for f in self.fires.values()):
            return "불 곁이다. 빈 맨땅에 꽂자."
        if any(dist(h[0], h[1], px, py) < B["gnr.gap"] for h in self.gnr_hedges()):
            return "바로 곁에 개나리가 있다. 조금 떨어져 꽂자."
        if sum(1 for h in self.gnr_hedges() if h[2] == p.id) >= int(B["gnr.max"]):
            return "집 둘레 개나리는 이만하면 넉넉하다."
        return None

    def gnr_free_spot(self, p):
        """집 둘레에 꽂을 만한 빈자리 [x, y] 또는 None."""
        s = self._gnr_home(p)
        if s is None:
            return None
        for r in (5.5, 7.0, 4.0, 8.5):
            for k in range(16):
                a = 0.6 + k * (math.pi / 8)
                x, y = s.x + math.cos(a) * r, s.y + math.sin(a) * r
                if self.gnr_plant_why(p, (x, y)) is None:
                    return [round(x, 1), round(y, 1)]
        return None

    def _cmd_gnr_plant(self, p, msg):
        at = None
        try:
            if msg.get("x") is not None:
                at = (float(msg["x"]), float(msg["y"]))
        except (TypeError, ValueError, KeyError):
            at = None
        if at and dist(at[0], at[1], p.x, p.y) > 3.0:
            at = None
        if not p.has(TWIG):
            return p.say("개나리 가지가 없다. 개나리 덤불에서 꺾어 오자.") or True
        why = self.gnr_plant_why(p, at)
        if why:
            return p.say(why) or True
        x, y = at if at else (p.x, p.y)
        p.take(TWIG)
        self.gnr_hedges().append([round(x, 1), round(y, 1), p.id, self.day_no])
        p.gnr_planted = getattr(p, "gnr_planted", 0) + 1
        self.structs_changed = True
        if p.gnr_planted == 1:
            p.say(f"개나리 가지를 비스듬히 꾹 꽂고 흙을 다졌다. {int(B['gnr.root'])}일이면 뿌리가 내린다. 몇 그루 더 꽂아 집 둘레를 두르자.", "good")
            self.chr_add(f"{p.name}이(가) 집 둘레에 개나리를 꺾꽂이했다")
        else:
            p.say("개나리 가지를 하나 더 꽂았다.", "info")
        return True

    def _step_gaenari(self, dt):
        self._gnr_acc = getattr(self, "_gnr_acc", 0.0) + dt
        if self._gnr_acc < 3.0:
            return
        self._gnr_acc = 0.0
        if self.season != "봄" or self.is_night:
            return
        for p in self.people.values():
            if p.bot or not p.alive or not getattr(p, "connected", False) or getattr(p, "gnr_day", None) == self.day_no:
                continue
            s = self._gnr_home(p)
            if s is None or dist(s.x, s.y, p.x, p.y) > B["gnr.home"]:
                continue
            n = len(self.gnr_mine_blooming(p, s))
            if n < int(B["gnr.need"]):
                continue
            p.gnr_day = self.day_no
            p.gnr_springs = getattr(p, "gnr_springs", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["gnr.joy"])
            if p.gnr_springs == 1:
                p.say(f"집 둘레 개나리 {n}그루가 노랗게 터졌다! 담장마다 봄이 왔다. 보기만 해도 기운이 난다.", "good")
                self.chr_add(f"{p.name}의 집 둘레에 개나리가 노랗게 피었다")
            else:
                p.say("집 둘레 개나리가 노랗다. 오늘도 봄볕이 곱다.", "info")

    def gnr_view(self, p):
        """{"s": [덤불 x, y, 꺾을 수 있나] 또는 None, "h": [[x, y, 상태 0 꽂음/1 뿌리, 내 것 1/0], …] (80m 안), "pl": 꽂을 수 있나, "hm": 내 집 [x, y], "n": 내가 꽂은 그루}."""
        if p.bot:
            return None
        x, y = self.gnr_spot()
        out = {"s": None, "h": [], "pl": 0, "hm": None, "n": sum(1 for h in self.gnr_hedges() if h[2] == p.id)}
        if dist(x, y, p.x, p.y) <= 80 or self._gnr_twig_season():
            out["s"] = [x, y, 1 if self.gnr_can_cut(p) else 0]
        s = self._gnr_home(p)
        if s is not None:
            out["hm"] = [round(s.x, 1), round(s.y, 1)]
            if p.has(TWIG) and self._gnr_twig_season():
                out["sp"] = self.gnr_free_spot(p)
                if out["sp"] and dist(out["sp"][0], out["sp"][1], p.x, p.y) <= 3.0:
                    out["pl"] = 1
        for h in self.gnr_hedges():
            if dist(h[0], h[1], p.x, p.y) <= 80:
                out["h"].append([h[0], h[1], 1 if self._gnr_rooted(h) else 0, 1 if h[2] == p.id else 0])
        if not out["pl"]:
            out["pl"] = 0 if self.gnr_plant_why(p) else 1
        if out["s"] is None and not out["h"] and not p.has(TWIG):
            return None
        return out
