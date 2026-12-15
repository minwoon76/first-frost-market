"""까마귀 (이백스물한째 장 "까마귀").

- 까마귀 떼는 주검과 고기 냄새를 맡는다: 갓 생긴 무덤(이름 있는 무덤, 벌초한 지 B["crow.fresh"]초 안, 짐이 남은 것)과
  생고기가 든 내려놓은 짐 위를 맴돈다 (wx.crows). 멀리서도 보여, 잃어버린 짐이나 사냥감을 찾는 길잡이가 된다.
  그 곁 B["crow.tiger"]m 안에 깬 호랑이가 있으면 까마귀가 유난히 시끄럽다 (wx.crows 넷째 값): 함부로 가지 말 것.
  맴도는 곳 B["crow.near"]m 안에 가면 떼가 깍깍 날아오르고 crow_found 가 는다.
- 까마귀는 갓 뿌린 씨도 쪼아 먹는다: 날이 바뀔 때 뿌린 지 얼마 안 된(자람 < B["crow.young"]) 밭·논마다
  B["crow.peck"] 확률로 씨(포기) 하나를 잃는다. 허수아비(scarecrow_near)가 지키면 까마귀가 못 앉는다 (crow_saved).
- 기록: crow_found, crow_lost, crow_saved.
"""
from ..config import B
from ..terrain import dist
from .farming import planted


class KkamagwiSystem:
    COMMANDS = {}

    def crow_sites(self):
        out = []
        for g in self.graves.values():
            if not g.inv:
                continue
            if g.name and getattr(g, "funeral", 0):   # 꽃상여로 보낸 무덤엔 까마귀가 꼬이지 않는다 (sangyeo.py)
                continue
            if g.name and self.t - getattr(g, "tended", -1e9) < B["crow.fresh"]:
                out.append(g)
            elif not g.name and g.inv.get("생고기"):
                out.append(g)
        return out

    def _crow_tiger(self, g):
        r = B["crow.tiger"]
        return any(dist(tg.x, tg.y, g.x, g.y) < r and (getattr(tg, "state", "") in ("stalk", "charge", "approach") or (getattr(tg, "state", "") == "prowl" and self.dark > 0.3)) for tg in self.tigers.values())

    def crow_view(self):
        return [[g.id, round(g.x, 1), round(g.y, 1), 1 if self._crow_tiger(g) else 0] for g in self.crow_sites()[:12]]

    def _step_kkamagwi(self, dt):
        self._crow_acc = getattr(self, "_crow_acc", 0.0) + dt
        if self._crow_acc >= 3.0:
            self._crow_acc = 0.0
            sites = self.crow_sites()
            if sites:
                for p in self.people.values():
                    if not p.alive or not p.present or p.bot:
                        continue
                    seen = getattr(p, "_crow_seen", None)
                    if seen is None:
                        seen = p._crow_seen = set()
                    for g in sites:
                        if g.id in seen or dist(g.x, g.y, p.x, p.y) > B["crow.near"]:
                            continue
                        seen.add(g.id)
                        p.crow_found = getattr(p, "crow_found", 0) + 1
                        what = "무덤" if g.name else "고기 냄새 나는 짐"
                        p.say(f"까악 까악! 맴돌던 까마귀 떼가 날아오른다. 여기 {what}이(가) 있다.", "good")
        if getattr(self, "_crow_day", None) == self.day_no:
            return
        first = getattr(self, "_crow_day", None) is None
        self._crow_day = self.day_no
        if first or self.season == "겨울":
            return
        for s in self.structs.values():
            if s.kind not in ("밭", "논"):
                continue
            crop, n = planted(s)
            if not crop or n < 2 or s.inv.get("자람", 0) >= B["crow.young"]:
                continue
            o = self.people.get(s.owner)
            if self.scarecrow_near(s.x, s.y):
                if o:
                    o.crow_saved = getattr(o, "crow_saved", 0) + 1
                continue
            if self.gosure_fed(s):   # 고수레 (gosure.py)
                self.gosure_saved(s, o)
                continue
            if self.yks_guard(s):   # 대보름 약식 (yaksik.py)
                self.yks_saved(s, o)
                continue
            if self.rng.random() >= B["crow.peck"]:
                continue
            s.inv[crop] = n - 1
            self.structs_changed = True
            if o:
                o.crow_lost = getattr(o, "crow_lost", 0) + 1
                if o.alive and o.present and not o.bot:
                    o.say(f"새벽에 까마귀가 내려앉아 갓 뿌린 {crop}을(를) 쪼아 먹었다. 밭 곁에 허수아비를 세우면 못 앉는다.", "warn")
