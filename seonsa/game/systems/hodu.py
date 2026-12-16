"""호두 (팔백열여섯째 장 "호두").

- 숲 활엽수 가운데 몇 그루는 호두나무다 (is_hodu, js_hash(id, 151), 감나무·소나무 등 특별한 나무와 물가는 빼고).
  가을이면 가지마다 푸른 겉껍질에 싸인 호두가 달린다 (view "hodu", 곁 B["hodu.show"]m 나무만).
- 호두 털기(hodu_shake{id}): 가을, 나무 곁(B["hodu.reach"]m), 나무마다 해마다 한 번.
  장대가 있으면 풋호두 B["hodu.n"]개, 맨손이면 낮은 가지 B["hodu.low"]개.
- 풋호두는 겉껍질을 까야 먹는다 (레시피 "호두": 풋호두 2 → 호두 2, 돌로 문질러 까기).
  까다 보면 손이 시커멓게 물든다 (hodu_made → p.hodu_stain_until, B["hodu.stain"]초. 씻을 때까지 말이 붙는다).
- 호두는 고소하다 (items food). 정월 대보름 부럼으로도 깨문다 (bureom.NUTS).
- 호두 두 알 굴리기(hodu_roll 토글, 가방에 호두 2): 손바닥에서 딸깍딸깍. 굴리는 동안 B["hodu.every"]초마다
  고단함이 B["hodu.rest"] 풀린다 (몸살 _mom_set). 일을 시작하면(p.action) 저절로 멈춘다.
- 기록: hodu_shakes, hodu_cracked, hodu_rolls, hodu_roll_secs.
"""
from ..config import B
from ..terrain import dist, river_x, river_w
from .solbang import js_hash, is_pine
from .gamnamu import is_gamtree

FRESH = "풋호두"
NUT = "호두"
POLE = "장대"


def is_hodu(r):
    return (r.kind == "tree" and int(js_hash(r.id, 151) * 15) == 4 and not is_pine(r) and not is_gamtree(r)
            and abs(r.x - river_x(r.y)) - river_w(r.y) / 2 > 12)


class HoduSystem:
    COMMANDS = {"hodu_shake": ("_cmd_hodu_shake", True), "hodu_roll": ("_cmd_hodu_roll", True)}

    def _hodu_year(self):
        return (self.day_no - 1) // 24

    def _hodu_done(self):
        s = getattr(self, "hodu_shaken", None)
        if not isinstance(s, set):
            s = self.hodu_shaken = set()
        return s

    def _cmd_hodu_shake(self, p, msg):
        r = self.res.get(msg.get("id"))
        if not r or not is_hodu(r) or dist(p.x, p.y, r.x, r.y) > B["hodu.reach"]:
            return p.say("호두나무 곁에서 털 수 있다.") or True
        if self.season != "가을":
            return p.say("호두는 가을에 여문다.") or True
        key = (r.id, self._hodu_year())
        done = self._hodu_done()
        if key in done:
            return p.say("이 나무는 올해 털었다. 남은 건 다람쥐 몫이다.") or True
        pole = p.has(POLE)
        n = int(B["hodu.n"] if pole else B["hodu.low"])
        got = p.add(FRESH, n)
        if got <= 0:
            return p.say("가방이 꽉 찼다.") or True
        done.add(key)
        p.hodu_shakes = getattr(p, "hodu_shakes", 0) + 1
        if pole:
            p.say(f"장대로 가지를 툭툭 치자 후두둑! 푸른 풋호두 {got}개가 떨어졌다. 겉껍질을 까야 호두가 나온다.", "good")
        else:
            p.say(f"낮은 가지를 흔들어 풋호두 {got}개를 땄다. 장대가 있으면 우듬지 것까지 털 텐데.", "good")
        return True

    def hodu_made(self, p, name):
        """crafting: 풋호두 겉껍질을 까면 손이 시커멓게 물든다."""
        if name != NUT:
            return
        p.hodu_cracked = getattr(p, "hodu_cracked", 0) + 1
        first = getattr(p, "hodu_stain_until", 0) <= self.t
        p.hodu_stain_until = self.t + B["hodu.stain"]
        if first:
            p.say("돌로 겉껍질을 문질러 까니 단단한 호두가 나왔다. 그런데 손바닥이 시커멓게 물들었다! 며칠은 안 지워지겠다.", "info")

    def _cmd_hodu_roll(self, p, msg):
        if getattr(p, "hodu_rolling", False):
            p.hodu_rolling = False
            return p.say("호두를 주머니에 넣었다.") or True
        if not p.has(NUT, 2):
            return p.say("호두 두 알이 있어야 손바닥에서 굴린다.") or True
        p.hodu_rolling = True
        p.hodu_rolls = getattr(p, "hodu_rolls", 0) + 1
        p.say("호두 두 알을 손바닥에 올려 굴린다. 딸깍딸깍… 손끝이 시원하고 마음이 차분해진다.", "good")
        return True

    def _step_hodu(self, dt):
        acc = getattr(self, "_hodu_acc", 0.0) + dt
        if acc < B["hodu.every"]:
            self._hodu_acc = acc
            return
        self._hodu_acc = 0.0
        for p in self.people.values():
            if not getattr(p, "hodu_rolling", False):
                continue
            if not p.alive or not p.has(NUT, 2) or p.action:
                p.hodu_rolling = False
                continue
            p.hodu_roll_secs = getattr(p, "hodu_roll_secs", 0.0) + acc
            self._mom_set(p, self.fatigue_of(p) - B["hodu.rest"])   # 몸살 (gwaro.py)

    def hodu_view(self, p):
        """[[나무 id, x, y, 올해 털었나]] (가을, B["hodu.show"]m 안), 굴리는 중, 손 물듦."""
        trees = []
        if self.season == "가을" and not p.bot:
            done = self._hodu_done()
            yr = self._hodu_year()
            for _, r in self.res_near(p.x, p.y, B["hodu.show"], "tree", need_amt=False):
                if is_hodu(r):
                    trees.append([r.id, round(r.x, 1), round(r.y, 1), 1 if (r.id, yr) in done else 0])
                    if len(trees) >= 6:
                        break
        return [trees, 1 if getattr(p, "hodu_rolling", False) else 0, 1 if getattr(p, "hodu_stain_until", 0) > self.t else 0, getattr(p, "hodu_rolls", 0)]
