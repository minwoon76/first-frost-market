"""그동안 (재미 시험 5회차 "다시 접속한 사람").

- 나갈 때(away_leave) 그때의 시계·내 가판 조가비·마지막 무덤·사람·물건 번호를 적어 둔다 (저장된다).
- 다시 들어오면(away_back) 그 사이 일을 한 번에 알려 준다: 흐른 시간, 가판에서 팔린 조가비, 새로 온 사람,
  세상을 떠난 사람, 집 곁에 새로 선 것, 내 불이 꺼졌는지. B["away.min_secs"] 게임 초보다 짧게 비웠으면 말하지 않는다.
- 클라이언트에는 {"k": "away", "m": 제목, "lines": [...]} 하나로 간다 (hud.js 가 큰 글씨와 기록 줄로 보인다).
"""
from ..config import B, RECIPES
from ..terrain import dist


class AwaySystem:
    def _my_stall_shells(self, p):
        return sum(int(s.inv.get("조가비", 0)) for s in self.structs.values() if s.owner == p.id and s.kind == "가판")

    def away_leave(self, p):
        if p.bot is not None:
            return
        p.away_t = self.t
        p.away_shell = self._my_stall_shells(p)
        p.away_grave = max(self.graves, default=0) if isinstance(self.graves, dict) else 0
        p.away_pid = max(self.people, default=0)
        p.away_sid = max(self.structs, default=0)

    def away_back(self, p):
        t0 = getattr(p, "away_t", None)
        p.away_t = None
        if t0 is None or p.bot is not None or not p.alive or self.t - t0 < B["away.min_secs"]:
            return None
        lines = []
        cyc = B["time.day_len"] + B["time.night_len"]
        gone = self.t - t0
        nights = int(self.t // cyc) - int(t0 // cyc)
        title = f"{nights}밤이 지났다" if nights >= 2 else ("하룻밤이 지났다" if nights == 1 else f"{max(1, round(gone / 60))}분이 흘렀다")
        sold = self._my_stall_shells(p) - getattr(p, "away_shell", 0)
        if sold > 0:
            lines.append(f"가판에서 물건이 팔려 조가비 {sold}개가 쌓였다.")
        newp = [q for pid, q in self.people.items() if pid > getattr(p, "away_pid", 1e18) and q.bot is None and q is not p]
        if newp:
            lines.append(f"새 사람 {len(newp)}명이 열차로 왔다.")
        if isinstance(self.graves, dict):
            dead = [g for gid, g in self.graves.items() if gid > getattr(p, "away_grave", 1e18) and g.cause != "drop"]
            if dead:
                lines.append(f"{dead[0].name}" + (f" 등 {len(dead)}명이" if len(dead) > 1 else "이(가)") + " 세상을 떠났다.")
        home = next((s for s in self.structs.values() if s.owner == p.id and (RECIPES.get(s.kind) or {}).get("home")), None)
        cx, cy = (home.x, home.y) if home else (p.x, p.y)
        built = [s for sid, s in self.structs.items() if sid > getattr(p, "away_sid", 1e18) and s.owner != p.id and dist(s.x, s.y, cx, cy) < B["away.near"]]
        if built:
            names = []
            for s in built:
                if s.kind not in names:
                    names.append(s.kind)
            lines.append("곁에 " + "·".join(names[:3]) + (" 들이" if len(names) > 1 else "이(가)") + " 새로 섰다.")
        fire = min(self.fires.values(), key=lambda f: dist(f.x, f.y, cx, cy), default=None) if isinstance(self.fires, dict) else None
        if fire is not None and dist(fire.x, fire.y, cx, cy) < B["away.near"] and not getattr(fire, "lit", True):
            lines.append("집 곁 불이 꺼져 있다. 해 지기 전에 다시 붙이자.")
        if self.dark > 0.3 and not self.is_safe(p):   # 어두울 때 돌아왔다: 비운 사이 집·불가로 들어가 있었던 셈 (재미 시험: 밤에 들어오자 15초 만에 호랑이)
            lit = [f for f in self.fires.values() if f.lit and dist(f.x, f.y, p.x, p.y) < B["away.refuge"]]
            if home is not None and dist(home.x, home.y, p.x, p.y) < B["away.refuge"]:
                p.x, p.y = home.x, home.y
                lines.insert(0, "어두워져 집 안에 들어와 있었다.")
            elif lit:
                f = min(lit, key=lambda f: dist(f.x, f.y, p.x, p.y))
                p.x, p.y = f.x + 1.5, f.y + 1.0
                lines.insert(0, "어두워져 불가로 와 있었다.")
            p.grace_until = self.t + B["away.grace"]
        if not lines:
            lines.append("모두 그럭저럭 지냈다.")
        p.out.append({"k": "away", "m": title, "lines": lines})
        return title, lines
