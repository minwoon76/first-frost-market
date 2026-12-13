"""나무 타기 (오백아흔아홉째 장 "나무 타기").

- 가지가 넉넉한 큰 나무(가지 B["ntr.big"]개 넘게 남은 나무, 소나무 빼고)에 기어오른다 (ntr_climb{id}, 나무 곁, 낮, 하루 한 번).
  오를 확률 B["ntr.base"] + 오른 번마다 B["ntr.skill"] (많아야 0.95), 비 오면 ×B["ntr.rain"], 가방이 무거우면(B["ntr.heavy"]개 넘게) ×B["ntr.heavy_k"].
  - 성공: 우듬지에서 둘레 B["ntr.see"]m 가 지도에 그려지고(out {"k": "treetop"} → map.js mapReveal),
    그 안의 호랑이·멧돼지·곰이 어느 쪽에 있는지 보인다. 봄엔 B["ntr.nest"] 확률로 새 둥지에서 새알 하나.
  - 실패: 미끄러져 엉덩방아 (체력 -B["ntr.fall"]).
- 기록: ntr_day, ntr_climbs, ntr_falls, ntr_eggs, ntr_warned(본 맹수 수).
"""
import math
import zlib

from ..config import B
from ..terrain import dist
from .solbang import is_pine

DIRS = ["동쪽", "남동쪽", "남쪽", "남서쪽", "서쪽", "북서쪽", "북쪽", "북동쪽"]


class NamutagiSystem:
    COMMANDS = {"ntr_climb": ("_cmd_ntr_climb", True)}

    def ntr_tree_ok(self, r):
        return r is not None and r.kind == "tree" and r.amt >= B["ntr.big"] and not is_pine(r)

    def ntr_chance(self, p):
        k = B["ntr.base"] + B["ntr.skill"] * getattr(p, "ntr_climbs", 0)
        if self.weather in ("rain", "storm"):
            k *= B["ntr.rain"]
        if sum(p.inv.values()) > B["ntr.heavy"]:
            k *= B["ntr.heavy_k"]
        return max(0.0, min(0.95, k))

    def _cmd_ntr_climb(self, p, msg):
        r = self.res.get(msg.get("id"))
        if not r or dist(p.x, p.y, r.x, r.y) > 2.8:
            return p.say("나무 곁에서 오른다.") or True
        if not self.ntr_tree_ok(r):
            return p.say("이 나무는 가지가 성기거나 미끄러워 못 오르겠다. 가지 많은 큰 활엽수를 찾자.") or True
        if self.dark >= 0.5:
            return p.say("어두워서 가지가 안 보인다.") or True
        if getattr(p, "ntr_day", None) == self.day_no:
            return p.say("팔다리가 후들거린다. 나무는 내일 또 타자.") or True
        p.ntr_day = self.day_no
        h = zlib.crc32(f"ntr:{p.id}:{self.day_no}".encode())
        if (h % 1000) / 1000.0 >= self.ntr_chance(p):
            p.hp = max(1.0, p.hp - B["ntr.fall"])
            p.ntr_falls = getattr(p, "ntr_falls", 0) + 1
            return p.say("두 번째 가지에서 발이 쭉 미끄러졌다! 쿵, 엉덩방아. 어릴 땐 잘만 탔는데..." + (" 비에 젖은 줄기가 미끈거린다." if self.weather in ("rain", "storm") else ""), "warn") or True
        p.ntr_climbs = getattr(p, "ntr_climbs", 0) + 1
        lines = ["가지를 딛고 줄기를 끌어안으며 우듬지까지 올랐다. 바람이 솔솔, 숲 지붕 너머가 훤히 보인다."]
        see = B["ntr.see"]
        beasts = [(t.x, t.y, "호랑이") for t in self.tigers.values()]
        for a in (getattr(self, "animals", None) or {}).values():
            if a.kind in ("boar", "bear") and getattr(a, "hp", 1) > 0:
                beasts.append((a.x, a.y, "멧돼지" if a.kind == "boar" else "곰"))
        near = [(bx, by, nm) for bx, by, nm in beasts if dist(bx, by, r.x, r.y) <= see]
        if near:
            parts = []
            for nm in ("호랑이", "곰", "멧돼지"):
                ds = sorted({DIRS[int(((math.degrees(math.atan2(by - r.y, bx - r.x)) % 360) + 22.5) % 360 // 45)] for bx, by, n in near if n == nm})
                if ds:
                    parts.append(f"{', '.join(ds)}에 {nm}")
            lines.append("저기... " + " / ".join(parts) + ". 그쪽은 피해 다니자.")
            p.ntr_warned = getattr(p, "ntr_warned", 0) + len(near)
        else:
            lines.append("둘레에 맹수 그림자는 없다.")
        if self.season == "봄" and ((h >> 12) % 1000) / 1000.0 < B["ntr.nest"]:
            if p.add("새알"):
                p.ntr_eggs = getattr(p, "ntr_eggs", 0) + 1
                p.out.append({"k": "got", "m": "+새알", "item": "새알"})
                lines.append("가지 틈 둥지에 얼룩 새알이 다섯! 하나만 가져가자.")
        p.out.append({"k": "treetop", "x": r.x, "y": r.y, "r": see})
        self.lonely_ease(p, B["ntr.ease"])
        p.say(" ".join(lines), "good")
        if p.ntr_climbs == 1:
            self.chr_add(f"{p.name}이(가) 큰 나무 우듬지에 올라 숲을 내려다보았다")
        return True

    def ntr_view(self, p):
        """[오늘 오를 수 있나, 확률 %]."""
        if p.bot:
            return None
        return [1 if (getattr(p, "ntr_day", None) != self.day_no and self.dark < 0.5) else 0, int(round(self.ntr_chance(p) * 100))]
