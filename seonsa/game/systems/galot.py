"""갈옷 (육백여든여섯째 장 "갈옷").

- 여름, 감나무(625장) 곁에서 땡감(풋감) 따기 (gml_pick{id}): 하루 한 번 B["gml.pick"]개.
- 레시피 "감물": 땡감 3 + 토기 — 땡감을 짓찧어 떫은 물을 짜낸다.
- 감물 들이기 (gml_dye): 감물 1 + 삼베옷 1 → 풀밭에 "갈옷 널기"(Struct)를 펼친다. 처음엔 연한 살구빛.
  (비에 걷어 둔 "감물 든 옷"이 있으면 감물 없이 그대로 다시 펼친다.)
- 볕 쬐기: 날마다 한낮에 한 번 볕을 셈한다 (inv "볕"). 맑으면 +1 (그날 아침 뒤집어 줬으면, 안 뒤집었으면 +B["gml.half"]),
  흐리면 +B["gml.cloudy"], 비·폭풍이면 얼룩이 져 −B["gml.rain"]. 볕이 B["gml.need"] 차면 짙은 갈색 — 걷으면 "갈옷".
- 뒤집기 (gml_flip): 한낮 전에 하루 한 번. 걷기 (gml_take): 다 들었으면 갈옷, 덜 들었으면 "감물 든 옷"(볕은 사람이 기억, gml_saved).
- 갈옷: 지니면 땀이 배지 않아 등 가려움이 덜하다 (deunggeuk k × B["gml.itch"]), 빨래 걸러도 덜 더러워진다 (말 뿐).
- 기록: gml_picks, gml_made, gml_rained(비 맞힌 번).
"""
from ..config import B
from ..entities import Struct
from ..terrain import CYCLE, DAY_LEN, dist

KIND = "갈옷 널기"
GREEN, DYE, CLOTH, WET, DONE = "땡감", "감물", "삼베옷", "감물 든 옷", "갈옷"


class GalotSystem:
    COMMANDS = {"gml_pick": ("_cmd_gml_pick", True), "gml_dye": ("_cmd_gml_dye", True),
                "gml_flip": ("_cmd_gml_flip", True), "gml_take": ("_cmd_gml_take", True)}

    def _gml_tree(self, p, reach):
        from .gamnamu import is_gamtree
        best = None
        for d, r in self.res_near(p.x, p.y, reach, "tree", need_amt=False):
            if is_gamtree(r) and (best is None or d < best[0]):
                best = (d, r)
        return best[1] if best else None

    def _gml_mine(self, p):
        return [s for s in self.structs.values() if s.kind == KIND and s.owner == p.id]

    def _cmd_gml_pick(self, p, msg):
        if self.season != "여름":
            return p.say("땡감은 여름에 딴다. 가을엔 익어 버려 떫은 물이 안 나온다.") or True
        r = self._gml_tree(p, B["gml.reach"])
        if not r:
            return p.say("감나무 곁으로 가자. 여름엔 퍼런 땡감이 달려 있다.") or True
        if getattr(p, "gml_pick_day", None) == self.day_no:
            return p.say("오늘은 땄다. 나무도 쉬어야지.") or True
        p.gml_pick_day = self.day_no
        p.gml_picks = getattr(p, "gml_picks", 0) + 1
        got = p.add(GREEN, int(B["gml.pick"]))
        p.say(f"퍼렇고 단단한 땡감 {got}개를 땄다. 한 입 깨물었다가 혀가 오그라들었다. 떫다! 이걸 짓찧으면 감물이 나온다.", "good")
        return True

    def _cmd_gml_dye(self, p, msg):
        if self._gml_mine(p):
            return p.say("벌써 널어 둔 옷이 있다. 그것부터 볕에 잘 들이자.") or True
        if self.t % CYCLE >= DAY_LEN:
            return p.say("볕 날 때 널자.") or True
        if self.weather in ("rain", "storm"):
            return p.say("비 오는데 널면 얼룩만 진다. 날이 들면 널자.") or True
        if any(dist(s.x, s.y, p.x, p.y) < B["gml.clear"] for s in self.structs.values()):
            return p.say("널 자리가 비좁다. 탁 트인 풀밭으로 가자.") or True
        again = p.has(WET)
        if not again and not (p.has(DYE) and p.has(CLOTH)):
            return p.say("감물과 삼베옷이 있어야 감물을 들인다.") or True
        if again:
            p.take(WET, 1)
            sun = getattr(p, "gml_saved", 0.0)
        else:
            p.take(DYE, 1)
            p.take(CLOTH, 1)
            sun = 0.0
        s = Struct(self.nid(), KIND, round(p.x, 1), round(p.y, 1), p.id)
        self.structs[s.id] = s
        noon = (self.t % CYCLE) >= DAY_LEN * 0.5
        s.inv.update({"볕": sun, "확인": self.day_no if noon else self.day_no - 1, "뒤집": -1})
        self.structs_changed = True
        if again:
            p.say("감물 든 옷을 다시 풀밭에 활짝 폈다. 볕을 마저 들이자.", "good")
        else:
            p.say("삼베옷을 감물에 주물러 흠뻑 적셔 풀밭에 활짝 폈다. 연한 살구빛이다. 날마다 아침에 뒤집어 주고, 볕을 쬐면 갈색이 짙어진다. 비 오면 걷자!", "good")
        return True

    def _gml_near(self, p):
        return next((s for s in self._gml_mine(p) if dist(s.x, s.y, p.x, p.y) <= B["gml.reach"]), None)

    def _cmd_gml_flip(self, p, msg):
        s = self._gml_near(p)
        if not s:
            return p.say("널어 둔 옷 곁으로 가자.") or True
        if s.inv.get("확인") == self.day_no:
            return p.say("오늘 볕은 다 받았다. 내일 아침에 뒤집자.") or True
        if s.inv.get("뒤집") == self.day_no:
            return p.say("오늘은 벌써 뒤집었다.") or True
        s.inv["뒤집"] = self.day_no
        self.structs_changed = True
        p.say("옷을 훌렁 뒤집어 폈다. 이쪽도 고루 볕을 먹겠다.", "info")
        return True

    def _cmd_gml_take(self, p, msg):
        s = self._gml_near(p)
        if not s:
            return p.say("널어 둔 옷 곁으로 가자.") or True
        sun = s.inv.get("볕", 0.0)
        del self.structs[s.id]
        self.structs_changed = True
        if sun >= B["gml.need"]:
            p.add(DONE, 1)
            p.gml_made = getattr(p, "gml_made", 0) + 1
            p.gml_saved = 0.0
            p.joy = max(getattr(p, "joy", 0.0), B["gml.joy"])
            p.say("짙은 흙빛으로 빳빳하게 든 갈옷! 입어 보니 몸에 달라붙지 않고 서걱서걱 시원하다. 땀 냄새도 안 밴단다.", "good")
            if p.gml_made == 1:
                self.chr_add(f"{p.name}이(가) 땡감 물을 들여 갈옷을 지었다")
        else:
            p.add(WET, 1)
            p.gml_saved = sun
            p.say(f"덜 든 옷을 걷었다 (볕 {sun:g}/{B['gml.need']:g}). 날이 들면 다시 널자.", "info")
        return True

    def _step_galot(self, dt):
        self._gml_acc = getattr(self, "_gml_acc", 0.0) + dt
        if self._gml_acc < 5.0:
            return
        self._gml_acc = 0.0
        tod = self.t % CYCLE
        if tod < DAY_LEN * 0.5 or tod >= DAY_LEN:
            return
        for s in list(self.structs.values()):
            if s.kind != KIND or s.inv.get("확인") == self.day_no:
                continue
            s.inv["확인"] = self.day_no
            sun = s.inv.get("볕", 0.0)
            o = self.people.get(s.owner)
            if self.weather in ("rain", "storm"):
                s.inv["볕"] = max(0.0, sun - B["gml.rain"])
                if o:
                    o.gml_rained = getattr(o, "gml_rained", 0) + 1
                    if o.active and not o.bot:
                        o.out.append({"k": "warn", "m": "널어 둔 감물 옷이 비를 맞아 얼룩덜룩 빛이 빠졌다! 비 오면 걷어야 했는데.", "x": s.x, "y": s.y})
            elif self.weather == "cloudy":
                s.inv["볕"] = sun + B["gml.cloudy"]
            else:
                s.inv["볕"] = sun + (1.0 if s.inv.get("뒤집") == self.day_no else B["gml.half"])
                if o and o.active and not o.bot and s.inv["볕"] >= B["gml.need"] > sun:
                    o.out.append({"k": "good", "m": "널어 둔 옷이 짙은 갈색으로 다 들었다! 걷으러 가자.", "x": s.x, "y": s.y})
            self.structs_changed = True

    def gml_itch(self, p):
        """deunggeuk 가 부른다."""
        return B["gml.itch"] if p.has(DONE) else 1.0

    def gml_view(self, p):
        """[여름에 딸 감나무 [id, x, y] 또는 None, 오늘 땄나, 내 널기 [x, y, 볕, 다 들었나, 오늘 뒤집었나, 오늘 볕 받았나] 또는 None, 들일 수 있나]."""
        if p.bot:
            return None
        mine = self._gml_mine(p)
        s = mine[0] if mine else None
        tree = None
        if self.season == "여름" and getattr(p, "gml_pick_day", None) != self.day_no:
            r = self._gml_tree(p, B["gml.show"])
            if r:
                tree = [r.id, round(r.x, 1), round(r.y, 1)]
        can = 1 if not s and (p.has(WET) or (p.has(DYE) and p.has(CLOTH))) else 0
        if not s and not can and not tree and not p.has(GREEN):
            return None
        sv = None
        if s:
            sun = s.inv.get("볕", 0.0)
            sv = [round(s.x, 1), round(s.y, 1), round(sun, 2), 1 if sun >= B["gml.need"] else 0,
                  1 if s.inv.get("뒤집") == self.day_no else 0, 1 if s.inv.get("확인") == self.day_no else 0]
        return [tree, 1 if getattr(p, "gml_pick_day", None) == self.day_no else 0, sv, can]
