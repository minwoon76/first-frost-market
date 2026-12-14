"""땅벌 (육백아흔다섯째 장 "땅벌").

- 해마다 가을이면 마을 둘레 풀밭 B["ttb.n"]군데 땅속에 땅벌집이 생긴다 (w.ttb_nests, 저장: {"year", "n": [[x, y, 살아 있나, 표시]]}).
  풀숲 구멍이라 눈에 잘 안 띈다. B["ttb.hear"]m 안에 들면 윙윙 소리가 들리고 (가까울수록 크게), B["ttb.see"]m 안이면 구멍이 보인다.
- 낮에 구멍 B["ttb.sting"]m 안을 밟으면 벌 떼가 솟구친다: 한 번에 B["ttb.dmg"], 그 뒤 쫓기는 동안 B["ttb.chase_dmg"]씩.
  B["ttb.escape"]m 넘게 달아나야 떨어진다 (p.ttb_chase).
- 표시 (ttb_mark): 구멍 B["ttb.see"]m 안에서 나뭇가지 하나를 꽂아 둔다 → 누구에게나 보인다 ("여기 땅벌!"). 이웃에게 알리는 셈 (정).
- 캐기 (ttb_dig): 해 질 녘·밤(어둠 B["ttb.dusk"] 넘게) 벌이 다 들어갔을 때, 불 붙인 횃불 연기를 구멍에 불어 넣고 판다
  → "벌 애벌레" B["ttb.larva"] + "땅벌집" (약재). 횃불 없으면 쏘인다. 낮에 파면 벌 떼.
- 기록: ttb_heard, ttb_stung, ttb_marked, ttb_dug.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, MEADOW, dist

LARVA, COMB = "벌 애벌레", "땅벌집"


class TtangbeolSystem:
    COMMANDS = {"ttb_mark": ("_cmd_ttb_mark", True), "ttb_dig": ("_cmd_ttb_dig", True)}

    def _ttb_nests(self):
        if self.season != "가을":
            return []
        y = self.seol_year()
        d = getattr(self, "ttb_nests", None)
        if not d or d.get("year") != y:
            out = []
            for k in range(60):
                if len(out) >= int(B["ttb.n"]):
                    break
                h = zlib.crc32(f"ttb:{y}:{k}".encode())
                a = (h % 6283) / 1000.0
                r = B["ttb.r0"] + ((h >> 13) % 1000) / 1000.0 * (B["ttb.r1"] - B["ttb.r0"])
                x, yy = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
                if self.cell(x, yy) != MEADOW:
                    continue
                if any(dist(s.x, s.y, x, yy) < 8 for s in self.structs.values()) or any(dist(n[0], n[1], x, yy) < 20 for n in out):
                    continue
                out.append([round(x, 2), round(yy, 2), 1, 0])
            d = self.ttb_nests = {"year": y, "n": out}
        return d["n"]

    def _ttb_near(self, p, r):
        best = None
        for n in self._ttb_nests():
            if n[2]:
                dd = dist(n[0], n[1], p.x, p.y)
                if dd <= r and (best is None or dd < best[0]):
                    best = (dd, n)
        return best

    def _ttb_hurt(self, p, dmg, msg):
        p.hp -= dmg
        p.ttb_stung = getattr(p, "ttb_stung", 0) + 1
        p.cause = "땅벌"
        p.say(msg, "danger")
        if p.hp <= 0:
            self._down(p, "땅벌")

    def _step_ttangbeol(self, dt):
        self._ttb_acc = getattr(self, "_ttb_acc", 0.0) + dt
        if self._ttb_acc < 0.5:
            return
        step, self._ttb_acc = self._ttb_acc, 0.0
        nests = self._ttb_nests()
        if not nests:
            return
        day = self.dark < B["ttb.dusk"]
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "downed", False):
                continue
            ch = getattr(p, "ttb_chase", None)
            if ch:
                if dist(ch[0], ch[1], p.x, p.y) > B["ttb.escape"] or not day:
                    p.ttb_chase = None
                    p.say("헉헉… 벌 떼가 떨어졌다. 땅벌집 자리를 기억해 두자. 나뭇가지로 표시해 두면 다른 사람도 피한다.", "info")
                elif self.t >= ch[2]:
                    ch[2] = self.t + B["ttb.chase_gap"]
                    self._ttb_hurt(p, B["ttb.chase_dmg"], "윙윙윙! 벌 떼가 뒤통수를 쫓아오며 쏜다. 더 멀리 뛰어!")
                continue
            near = self._ttb_near(p, B["ttb.hear"])
            if not near:
                continue
            dd, n = near
            if not getattr(p, "_ttb_heard_t", None) or self.t - p._ttb_heard_t > 300:
                p.ttb_heard = getattr(p, "ttb_heard", 0) + 1
                if not n[3]:
                    p.say("윙윙… 어디선가 벌 소리가 난다. 발밑 풀숲 어딘가 땅벌집이 있다. 조심조심 살피자.", "warn")
            p._ttb_heard_t = self.t
            if day and dd <= B["ttb.sting"]:
                p.ttb_chase = [n[0], n[1], self.t + B["ttb.chase_gap"]]
                self._ttb_hurt(p, B["ttb.dmg"], "앗! 풀숲 구멍을 밟자 땅벌 떼가 새까맣게 솟구쳤다! 쏘였다 — 뛰어!")

    def _cmd_ttb_mark(self, p, msg):
        near = self._ttb_near(p, B["ttb.see"])
        if not near:
            return p.say("땅벌 구멍이 안 보인다.") or True
        n = near[1]
        if n[3]:
            return p.say("벌써 표시해 둔 구멍이다.") or True
        if not p.take("나뭇가지", 1):
            return p.say("꽂아 둘 나뭇가지가 없다.") or True
        n[3] = 1
        p.ttb_marked = getattr(p, "ttb_marked", 0) + 1
        for o in self.people.values():
            if o.bot and o.alive and o.id in p.known and dist(o.x, o.y, p.x, p.y) <= 30:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        p.say("구멍 곁에 나뭇가지를 꽂고 마른풀을 묶어 두었다. \"여기 땅벌!\" 지나는 사람이 피해 가겠다.", "good")
        if p.ttb_marked == 1:
            self.chr_add(f"{p.name}이(가) 풀밭 땅벌집에 나뭇가지를 꽂아 표시해 두었다")
        return True

    def _cmd_ttb_dig(self, p, msg):
        near = self._ttb_near(p, B["ttb.see"])
        if not near:
            return p.say("땅벌 구멍이 안 보인다.") or True
        n = near[1]
        if self.dark < B["ttb.dusk"]:
            p.ttb_chase = [n[0], n[1], self.t + B["ttb.chase_gap"]]
            self._ttb_hurt(p, B["ttb.dmg"], "낮에 땅벌집을 건드리다니! 벌 떼가 솟구쳤다 — 뛰어! 벌이 다 들어간 해 질 녘에 하자.")
            return True
        if p.torch <= 0 or self.flash_lit(p):
            self._ttb_hurt(p, B["ttb.dmg"] * 0.5, "어둠 속에 손을 넣자 굼뜬 벌이 손등을 쏘았다. 불 붙인 횃불 연기로 먼저 재워야 한다.")
            return True
        n[2] = 0
        got = p.add(LARVA, int(B["ttb.larva"]))
        p.add(COMB, 1)
        p.ttb_dug = getattr(p, "ttb_dug", 0) + 1
        p.say(f"횃불 연기를 구멍에 불어 넣으니 벌들이 잠잠하다. 흙을 헤치자 켜켜이 쌓인 땅벌집! 애벌레 {got}마리와 집을 얻었다. 볶으면 고소하다.", "good")
        if p.ttb_dug == 1:
            self.chr_add(f"{p.name}이(가) 해 질 녘 횃불 연기로 땅벌집을 캤다")
        return True

    def ttb_view(self, p):
        """[윙윙 크기 0~1, 보이는 구멍 [x, y, 표시] 또는 None, 쫓기는 중 0/1, 표시된 구멍들 [[x, y]] (B["ttb.show"]m 안), 캘 때(어둠) 0/1, 쫓는 벌집 [x, y] 또는 None]."""
        if p.bot:
            return None
        nests = self._ttb_nests()
        if not nests:
            return None
        near = self._ttb_near(p, B["ttb.hear"])
        marks = [[n[0], n[1]] for n in nests if n[2] and n[3] and dist(n[0], n[1], p.x, p.y) <= B["ttb.show"]]
        chase = 1 if getattr(p, "ttb_chase", None) else 0
        if not near and not marks and not chase:
            return None
        loud = round(1.0 - near[0] / B["ttb.hear"], 2) if near else 0
        seen = [near[1][0], near[1][1], near[1][3]] if near and near[0] <= B["ttb.see"] else None
        ch = getattr(p, "ttb_chase", None)
        return [loud, seen, chase, marks, 1 if self.dark >= B["ttb.dusk"] else 0, [round(ch[0], 2), round(ch[1], 2)] if ch else None]
