"""더덕 (칠백쉰여덟째 장 "더덕").

- 숲(FOREST) 그늘 곳곳(마을에서 B["ddk.min"]~B["ddk.max"]m, 해마다 B["ddk.n"]군데, crc32)에 더덕이 숨어 있다.
  덩굴은 덤불에 섞여 눈에 안 띄지만, 뿌리의 쌉싸름한 향은 멀리 퍼진다.
- 냄새 따라가기 (봄·가을): 아직 안 캔 더덕 B["ddk.smell"]m 안에 들면 향이 난다 — 멀면 "은은", 가까우면 "진하다",
  B["ddk.near"]m 안이면 "코를 찌른다" (ddk_view 1~3). 향이 진해지는 쪽으로 걸으면 찾는다 (뜨겁다·차갑다 놀이).
  향의 세기가 바뀔 때 한 번 알린다 (_step_deodeok).
- 캐기 (ddk_dig): B["ddk.reach"]m 안, B["ddk.time"]초. 돌괭이로 캐면 더덕 B["ddk.roots"]개, 맨손이면 뿌리가 끊겨 1개.
  한 사람이 한 자리를 한 해 한 번 (p.ddk_dug ["해:번호"…]).
- 더덕구이 (레시피: 더덕 2 + 소금 1, 불): 방망이로 두들겨 펴 구운 향긋한 반찬.
- 기록: ddk_digs, ddk_roots.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, FOREST, dist, in_wreck

ROOT = "더덕"
LEVELS = ("", "어디선가 쌉싸름한 더덕 향이 은은하게 난다. 향이 진해지는 쪽으로 걸어 보자.",
          "더덕 향이 진해졌다! 이 근처다. 코를 킁킁, 조금만 더.",
          "더덕 향이 코를 찌른다 — 바로 발밑 덤불 속이다! 덩굴을 헤치고 캐 보자.")


class DeodeokSystem:
    COMMANDS = {"ddk_dig": ("_cmd_ddk_dig", True)}

    def ddk_spots(self):
        y = self._ddk_year()
        c = getattr(self, "_ddk_cache", None)
        if c is not None and c[0] == y:
            return c[1]
        out = []
        for k in range(600):
            if len(out) >= int(B["ddk.n"]):
                break
            h = zlib.crc32(f"ddk:{y}:{k}".encode())
            a = math.radians(h % 360)
            r = B["ddk.min"] + ((h >> 9) % 1000) / 1000.0 * (B["ddk.max"] - B["ddk.min"])
            x, yy = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, yy) == FOREST and not in_wreck(x, yy) and not self.res_near(x, yy, 4.0, "tree", False) and all(dist(x, yy, q[1], q[2]) > 30 for q in out):
                out.append((k, round(x, 1), round(yy, 1)))
        self._ddk_cache = (y, out)
        return out

    def _ddk_year(self):
        return (self.day_no - 1) // (int(B["time.season_days"]) * 4)

    def _ddk_season(self):
        return self.season in ("봄", "가을")

    def _ddk_key(self, k):
        return f"{self._ddk_year()}:{k}"

    def _ddk_nearest(self, p):
        """(거리, (번호, x, y)) — 이 사람이 아직 안 캔 가장 가까운 더덕, 없으면 (None, None)."""
        dug = set(getattr(p, "ddk_dug", None) or ())
        best = (None, None)
        for s in self.ddk_spots():
            if self._ddk_key(s[0]) in dug:
                continue
            d = dist(s[1], s[2], p.x, p.y)
            if best[0] is None or d < best[0]:
                best = (d, s)
        return best

    def ddk_level(self, p):
        if p.bot or not self._ddk_season():
            return 0
        d, _ = self._ddk_nearest(p)
        if d is None or d > B["ddk.smell"]:
            return 0
        if d <= B["ddk.near"]:
            return 3
        return 2 if d <= (B["ddk.smell"] + B["ddk.near"]) / 2 else 1

    def _step_deodeok(self, dt):
        acc = getattr(self, "_ddk_acc", 0.0) + dt
        if acc < 2.0:
            self._ddk_acc = acc
            return
        self._ddk_acc = 0.0
        if not self._ddk_season():
            return
        for p in self.people.values():
            if p.bot or not p.alive or not p.active:
                continue
            lv = self.ddk_level(p)
            was = getattr(p, "_ddk_lv", 0)
            if lv != was:
                p._ddk_lv = lv
                if lv > was and lv > 0 and self.t - getattr(p, "_ddk_said", -1e9) >= 20:
                    p._ddk_said = self.t
                    p.say(LEVELS[lv], "info")

    def _cmd_ddk_dig(self, p, msg):
        if not self._ddk_season():
            return p.say("더덕은 봄이나 가을에 캔다. 지금은 향이 안 난다.") or True
        d, s = self._ddk_nearest(p)
        if d is None or d > B["ddk.reach"]:
            return p.say("여긴 더덕이 없다. 향이 진해지는 쪽으로 가 보자.") or True
        self._set_action(p, "ddk", B["ddk.time"], {"k": s[0]})
        return True

    def _finish_ddk(self, p, a):
        d, s = self._ddk_nearest(p)
        if s is None or s[0] != a.get("k") or d > B["ddk.reach"] + 1.0:
            return
        dug = list(getattr(p, "ddk_dug", None) or [])
        dug.append(self._ddk_key(s[0]))
        p.ddk_dug = dug[-40:]
        n = int(B["ddk.roots"]) if p.has("돌괭이") else 1
        got = max(0, p.add(ROOT, n))
        p.ddk_digs = getattr(p, "ddk_digs", 0) + 1
        p.ddk_roots = getattr(p, "ddk_roots", 0) + got
        p._ddk_lv = 0
        if p.has("돌괭이"):
            p.say(f"덤불 속 가는 덩굴을 따라 돌괭이로 살살 파 내려가니, 울퉁불퉁한 더덕 {got}뿌리! 하얀 진이 배어 나며 향이 확 퍼진다.", "good")
        else:
            p.say("맨손으로 파다 뿌리가 뚝 끊겼다. 더덕 한 토막만 건졌다. 돌괭이가 있으면 통째로 캔다.", "info")
        if p.ddk_digs == 1:
            self.chr_add(f"{p.name}이(가) 향을 따라가 숲에서 더덕을 캤다")

    def ddk_view(self, p):
        """[향 세기 1~3, 캘 수 있나 1/0, (세기 3일 때) x, y] 또는 None."""
        lv = self.ddk_level(p)
        if lv <= 0:
            return None
        d, s = self._ddk_nearest(p)
        out = [lv, 1 if d <= B["ddk.reach"] else 0]
        if lv >= 3:
            out += [s[1], s[2]]
        return out
