"""간판과 호객 (팔백서른다섯째 장 "간판").

- 간판(레시피: 장작 1 + 숯 1, 돌날): 널빤지에 숯으로 가게 이름을 쓴다. 내 가판 곁(B["gnp.reach"]m)에서
  이름 넷 가운데 하나를 골라 건다 (gnp_hang{id, i}). 걸린 이름은 마을 모두에게 보인다 (w.gnp_signs, 저장).
  · 이름은 내 이름·직업·가판에 든 물건에서 지어진다 ("○○네 국밥", "원조 ○○", "싸고 좋은 집", "할매 손맛 …").
- 간판 단 가판은 주민이 B["gnp.range"]배 멀리서도 찾아온다 (bots.shop_maybe → gnp_range).
- 호객(gnp_call{id}): 내 가판 곁, 팔 물건이 있을 때 B["gnp.cd"]초마다 "골라 골라!" 외친다.
  B["gnp.call"]m 안 조가비 가진 주민이 B["gnp.come"] 확률로 하나씩 장 보러 온다 (bot.shopping). 장날엔 더 잘 온다.
- 간판 단 가판에서 팔리면 gnp_sold 가 는다 (market 이 부른다).
- 기록: gnp_hung, gnp_calls, gnp_came, gnp_sold.
"""
import random

from ..config import B, JOBS
from ..terrain import dist

SIGN = "간판"
STALL = "가판"


class GanpanSystem:
    COMMANDS = {"gnp_hang": ("_cmd_gnp_hang", True), "gnp_call": ("_cmd_gnp_call", True)}

    def _gnp_rng(self):
        r = getattr(self, "_gnp_r", None)
        if r is None:
            r = self._gnp_r = random.Random(37)
        return r

    def _gnp_signs(self):
        d = getattr(self, "gnp_signs", None)
        if d is None:
            d = self.gnp_signs = {}
        return d

    def gnp_name(self, s):
        return self._gnp_signs().get(str(s.id))

    def gnp_range(self, s):
        """bots.shop_maybe: 간판 단 가판은 더 멀리서도 찾아온다."""
        return B["gnp.range"] if s.kind == STALL and self.gnp_name(s) else 1.0

    def _gnp_my_stall(self, p, r=None):
        best = None
        r = B["gnp.reach"] if r is None else r
        for s in self.structs.values():
            if s.kind == STALL and s.owner == p.id:
                d = dist(s.x, s.y, p.x, p.y)
                if d <= r and (best is None or d < best[0]):
                    best = (d, s)
        return best[1] if best else None

    def gnp_suggest(self, p, s):
        nm = (p.name or "우리").split()[0]
        if len(nm) > 4:
            nm = nm[:4]
        job = ((JOBS.get(p.job) or {}).get("stall") or {}).get("name") or "가게"
        wares = [k for k, n in s.inv.items() if k != "조가비" and n > 0]
        ware = max(wares, key=lambda k: s.inv[k]) if wares else None
        out = [f"{nm}네 {ware or job}", f"원조 {ware or nm + '네'}", "싸고 좋은 집", f"{'할매' if p.id % 2 else '할배'} 손맛 {ware or job}"]
        return out

    def _cmd_gnp_hang(self, p, msg):
        s = self._gnp_my_stall(p)
        if not s:
            return p.say("내 가판 곁에서 간판을 건다.") or True
        if not p.inv.get(SIGN):
            return p.say("간판이 없다. 장작 널빤지에 숯으로 이름을 쓰자.") or True
        names = self.gnp_suggest(p, s)
        try:
            i = int(msg.get("i", 0))
        except (TypeError, ValueError):
            i = 0
        name = names[max(0, min(len(names) - 1, i))]
        p.take(SIGN)
        old = self.gnp_name(s)
        self._gnp_signs()[str(s.id)] = name
        p.gnp_hung = getattr(p, "gnp_hung", 0) + 1
        p.say(f"가판 위에 '{name}' 간판을 턱 걸었다." + (f" ('{old}' 간판은 내렸다.)" if old else "") + " 멀리서도 눈에 띈다. 손님이 더 찾아오겠다.", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}의 가판에 '{name}' 간판이 걸렸다.", s.x, s.y)
        return True

    def _cmd_gnp_call(self, p, msg):
        s = self._gnp_my_stall(p)
        if not s:
            return p.say("내 가판 곁에서 손님을 부른다.") or True
        wares = [k for k, n in s.inv.items() if k != "조가비" and n > 0]
        if not wares:
            return p.say("가판이 비었다. 팔 물건부터 올리자.") or True
        if self.dark > 0.4:
            return p.say("어두워서 장 보러 나오는 사람이 없다.") or True
        if self.t - getattr(p, "gnp_last", -1e9) < B["gnp.cd"]:
            return p.say("목이 쉬었다. 조금 있다 다시 외치자.") or True
        p.gnp_last = self.t
        p.gnp_calls = getattr(p, "gnp_calls", 0) + 1
        rng = self._gnp_rng()
        chance = B["gnp.come"] * (1.5 if self.jangnal_day() else 1.0)
        came = []
        for o in self.people.values():
            if not o.bot or not o.alive or o.downed or getattr(o, "waiting_train", False) or o.inv.get("조가비", 0) <= 0:
                continue
            if dist(o.x, o.y, s.x, s.y) > B["gnp.call"] or getattr(o.bot, "shopping", None) is not None:
                continue
            if rng.random() < chance:
                o.bot.shopping = s.id
                came.append(o)
        name = self.gnp_name(s)
        ware = rng.choice(wares)
        shout = f"\"골라 골라! {ware} 싸다 싸!{(' ' + name + '이오!') if name else ''}\""
        if came:
            p.gnp_came = getattr(p, "gnp_came", 0) + len(came)
            who = ", ".join(self.label_for(p, o) for o in came[:3])
            p.say(f"{shout} 목청껏 외치자 {who}이(가) 무슨 일인가 하고 가판으로 온다.", "good")
        else:
            p.say(f"{shout} 외쳐 봤지만 둘레에 장 볼 사람이 없다.", "info")
        for o in self.people.values():
            if not o.bot and o is not p and o.active and dist(o.x, o.y, s.x, s.y) <= B["gnp.call"]:
                o.out.append({"k": "info", "m": f"{p.name}: {shout}"})
        return True

    def gnp_sold(self, s):
        """market._cmd_stall_buy: 팔린 뒤."""
        if not self.gnp_name(s):
            return
        o = self.people.get(s.owner)
        if o:
            o.gnp_sold = getattr(o, "gnp_sold", 0) + 1

    def _step_ganpan(self, dt):
        self._gnp_acc = getattr(self, "_gnp_acc", 0.0) + dt
        if self._gnp_acc < 30.0:
            return
        self._gnp_acc = 0.0
        d = getattr(self, "gnp_signs", None)
        if d:
            for k in list(d):
                s = self.structs.get(int(k)) if str(k).isdigit() else None
                if not s or s.kind != STALL:
                    del d[k]

    def gnp_view(self, p):
        """[내 가판 id, 걸린 이름, 간판 있으면 이름 넷, 외칠 수 있나, 남은 초, x, y, 곁인가] (B["gnp.see"]m 안 내 가판). 둘레 간판들은 gnp_all."""
        if p is None or p.bot:
            return None
        s = self._gnp_my_stall(p, B["gnp.see"])
        if not s:
            return None
        wares = any(k != "조가비" and n > 0 for k, n in s.inv.items())
        left = max(0, int(B["gnp.cd"] - (self.t - getattr(p, "gnp_last", -1e9))))
        near = 1 if dist(s.x, s.y, p.x, p.y) <= B["gnp.reach"] else 0
        return [s.id, self.gnp_name(s), self.gnp_suggest(p, s) if p.inv.get(SIGN) else None, 1 if wares and left == 0 and self.dark <= 0.4 else 0, left,
                round(s.x, 1), round(s.y, 1), near]

    def gnp_all(self, p):
        """둘레 B["gnp.see"]m 간판들 [[가판 id, x, y, 이름]]."""
        if p is None:
            return []
        d = getattr(self, "gnp_signs", None)
        if not d:
            return []
        out = []
        for k, name in d.items():
            s = self.structs.get(int(k)) if str(k).isdigit() else None
            if s and dist(s.x, s.y, p.x, p.y) <= B["gnp.see"]:
                out.append([s.id, round(s.x, 1), round(s.y, 1), name])
        return out
