"""질경이 (육백마흔다섯째 장 "질경이").

- 질경이는 사람 발길이 잦은 길에만 돋는다. 사람·이웃이 걸어 다닌 4m 칸마다 발길을 센다 (_step_jilgyeong 5초, w.jlg_walk 저장).
  B["jlg.need"]번 넘게 밟힌 칸엔 (겨울 빼고) 질경이 포기가 돋고, 더 밟힐수록 무성해진다 (최대 3).
  그래서 질경이를 따라가면 마을 사람들이 늘 다니는 길이 보인다 — 땅에 새겨진 우리 마을의 지도.
- 처음 돋은 걸 보면 한마디 (jlg_seen).
- 뜯기 (jlg_pick): 봄·여름·가을, 질경이 칸 B["jlg.r"]m 안, 하루 한 번 "질경이" B["jlg.n"]포기 (나물, 먹을거리).
- 기록: jlg_picks, jlg_seen.
"""
from ..config import B
from ..terrain import WATER, dist

CELL = 4.0


class JilgyeongSystem:
    COMMANDS = {"jlg_pick": ("_cmd_jlg_pick", True)}

    def _jlg(self):
        w = getattr(self, "jlg_walk", None)
        if w is None:
            w = self.jlg_walk = {}
        return w

    def jlg_level(self, n):
        need = max(1, int(B["jlg.need"]))
        return 0 if n < need else min(3, n // need)

    def _step_jilgyeong(self, dt):
        self._jlg_acc = getattr(self, "_jlg_acc", 0.0) + dt
        if self._jlg_acc < 5.0:
            return
        self._jlg_acc = 0.0
        walk = self._jlg()
        for p in self.people.values():
            if not p.alive or not getattr(p, "present", True):
                continue
            last = getattr(p, "_jlg_last", None)
            p._jlg_last = (p.x, p.y)
            if last is None or dist(last[0], last[1], p.x, p.y) < 1.0:
                continue
            if self.cell(p.x, p.y) == WATER:
                continue
            k = (int(p.x // CELL), int(p.y // CELL))
            before = walk.get(k, 0)
            walk[k] = before + 1
            if not p.bot and self.season != "겨울" and self.jlg_level(before) == 0 and self.jlg_level(before + 1) > 0 and not getattr(p, "jlg_seen", 0):
                p.jlg_seen = 1
                p.say("늘 다니던 길가에 질경이가 돋았다. 밟혀도 밟혀도 사는 풀. 사람 다니는 길에만 난다더니.", "good")
        if len(walk) > int(B["jlg.cap"]):
            for k, _ in sorted(walk.items(), key=lambda kv: kv[1])[: len(walk) - int(B["jlg.cap"])]:
                walk.pop(k, None)

    def jlg_near(self, x, y, r):
        out = []
        cr = int(r // CELL) + 1
        cx, cy = int(x // CELL), int(y // CELL)
        walk = self._jlg()
        for i in range(cx - cr, cx + cr + 1):
            for j in range(cy - cr, cy + cr + 1):
                lv = self.jlg_level(walk.get((i, j), 0))
                if lv:
                    px, py = (i + 0.5) * CELL, (j + 0.5) * CELL
                    d = dist(px, py, x, y)
                    if d <= r:
                        out.append((d, px, py, lv))
        out.sort()
        return out

    def _cmd_jlg_pick(self, p, msg):
        if self.season == "겨울":
            return p.say("겨울엔 질경이가 땅에 납작 엎드려 잔다.") or True
        if getattr(p, "jlg_day", None) == self.day_no:
            return p.say("오늘은 질경이를 넉넉히 뜯었다.") or True
        near = self.jlg_near(p.x, p.y, B["jlg.r"])
        if not near:
            return p.say("질경이는 사람 발길 잦은 길가에 난다.") or True
        p.jlg_day = self.day_no
        n = int(B["jlg.n"]) + (1 if near[0][3] >= 3 else 0)
        p.add("질경이", n)
        p.jlg_picks = getattr(p, "jlg_picks", 0) + 1
        p.say(f"길가 질경이를 {n}포기 뜯었다. 데쳐 무치면 쌉싸름한 나물. 밟혀서 질긴 만큼 살도 질기다.", "good")
        if p.jlg_picks == 1:
            self.chr_add(f"{p.name}이(가) 마을 길가에 돋은 질경이를 뜯었다")
        return True

    def jlg_view(self, p):
        """[[x, y, 무성함 1~3] …] — 겨울 빼고, B["jlg.show"]m 안 질경이 칸 (가까운 것부터 B["jlg.max"]개)."""
        if p.bot or self.season == "겨울":
            return None
        near = self.jlg_near(p.x, p.y, B["jlg.show"])[: int(B["jlg.max"])]
        if not near:
            return None
        return [[round(x, 1), round(y, 1), lv] for d, x, y, lv in near]
