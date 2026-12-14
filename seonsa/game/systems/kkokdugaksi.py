"""꼭두각시 (육백아흔넷째 장 "꼭두각시").

- 나뭇가지·삼베·끈으로 꼭두각시 인형을 만든다 (recipes "꼭두각시").
- 해 질 녘·밤(어둠 B["kdg.dark"] 넘게) 지핀 불 곁(B["kdg.fire"]m)에서 꼭두각시 놀음판을 벌인다 (kdg_start, 하룻밤 한 판).
  B["kdg.call"]m 안 이웃(봇)이 불가로 모여든다 (bot.listen_to·gather_until). B["kdg.wait"]초 뒤부터 마당이 열린다.
- 마당 다섯 (kdg_act{k}): 0 익살(웃김)·1 서러움(눈물)·2 도깨비(무서움) 중 하나를 골라 논다.
  구경꾼마다 좋아하는 마당이 있다 (봇 id 로 정해짐): 좋아하는 걸 보면 크게 반응하고, 아니면 시큰둥하다.
  같은 마당을 잇달아 하면 지루해한다. 반응을 보고 다음 마당을 골라야 한다.
  흥(0~10, 처음 B["kdg.start"]) += (좋아한 몫 + 나머지×0.3)/구경꾼 − 0.45, 잇단 같은 마당은 −B["kdg.bore"], × B["kdg.k"].
- 다섯 마당 뒤 흥이 B["kdg.good"] 넘으면 박수갈채: 기쁨·외로움 덜기·구경꾼과 정, 구경꾼이 B["kdg.gift"] 확률로 먹을 것을 던져 준다.
- p.kdg 는 저장하지 않는다. 기록: kdg_plays, kdg_good, kdg_best(가장 높은 흥), kdg_day.
"""
import zlib

from ..config import B, ITEMS
from ..terrain import dist

PUPPET = "꼭두각시"
ACTS = (("익살", "배꼽을 잡고 데굴데굴 웃는다", "😆"), ("서러움", "눈물을 훔치며 코를 훌쩍인다", "😢"), ("도깨비", "꺅! 소리 지르며 옆 사람 팔을 붙든다", "😱"))


class KkokdugaksiSystem:
    COMMANDS = {"kdg_start": ("_cmd_kdg_start", True), "kdg_act": ("_cmd_kdg_act", True)}

    def _kdg_fire(self, p):
        best = None
        for f in self.fires.values():
            if f.lit:
                d = dist(f.x, f.y, p.x, p.y)
                if d <= B["kdg.fire"] and (best is None or d < best[0]):
                    best = (d, f)
        return best[1] if best else None

    def _kdg_aud(self, p, g):
        return [o for o in self.people.values() if o is not p and o.bot and o.alive and o.active
                and dist(o.x, o.y, g["fx"], g["fy"]) <= B["kdg.watch"]]

    def kdg_fav(self, o):
        return zlib.crc32(f"kdg:{o.id}".encode()) % 3

    def _cmd_kdg_start(self, p, msg):
        if getattr(p, "kdg", None):
            return True
        if not p.has(PUPPET):
            return p.say("꼭두각시가 있어야 놀음판을 벌인다. 나뭇가지·삼베·끈으로 만들자.") or True
        if self.dark < B["kdg.dark"]:
            return p.say("꼭두각시 놀음은 해 질 녘 불빛에 해야 제맛이다.") or True
        if getattr(p, "kdg_day", None) == self.day_no:
            return p.say("오늘 밤은 벌써 한 판 놀았다. 내일 또 하자.") or True
        f = self._kdg_fire(p)
        if not f:
            return p.say("지핀 불 곁에서 해야 인형 그림자가 춤춘다.") or True
        p.kdg_day = self.day_no
        p.kdg_plays = getattr(p, "kdg_plays", 0) + 1
        p.kdg = {"fx": f.x, "fy": f.y, "go": self.t + B["kdg.wait"], "acts": [], "mood": float(B["kdg.start"]),
                 "tally": [0, 0, 0], "next": 0.0, "say": None, "end": self.t + B["kdg.len"]}
        p.gather_until, p.gather_at = self.t + B["kdg.len"], (f.x, f.y + 1.6)
        for o in self.people.values():
            if o is not p and o.bot and o.alive and o.active and dist(o.x, o.y, f.x, f.y) <= B["kdg.call"]:
                o.bot.listen_to = p.id
        p.say("\"자아~ 꼭두각시 놀음 한 판 벌어집니다!\" 불가에 인형을 세우니 이웃들이 하나둘 모여든다.", "good")
        return True

    def _cmd_kdg_act(self, p, msg):
        g = getattr(p, "kdg", None)
        if not g:
            return True
        if self.t < g["go"]:
            return p.say("아직 구경꾼이 모이는 중이다. 조금만 기다리자.") or True
        if self.t < g["next"]:
            return True
        try:
            k = int(msg.get("k", 0))
        except (TypeError, ValueError):
            return True
        if k not in (0, 1, 2):
            return True
        aud = self._kdg_aud(p, g)
        if not aud:
            return p.say("불가에 구경꾼이 없다. 누가 와야 놀지.") or True
        hit = [o for o in aud if self.kdg_fav(o) == k]
        score = (len(hit) + (len(aud) - len(hit)) * 0.3) / len(aud) - 0.45
        bored = bool(g["acts"]) and g["acts"][-1] == k
        if bored:
            score -= B["kdg.bore"]
        g["mood"] = max(0.0, min(10.0, g["mood"] + score * B["kdg.k"]))
        g["acts"].append(k)
        g["tally"][k] += len(hit)
        g["next"] = self.t + B["kdg.gap"]
        name, react, emo = ACTS[k]
        if bored:
            line = f"\"또 {name}이야?\" 구경꾼들이 하품을 한다."
        elif hit:
            who = ", ".join(o.name for o in hit[:3])
            rest = " 나머지는 시큰둥하다." if len(hit) < len(aud) else ""
            line = f"{name} 마당! {who}이(가) {react}.{rest}"
        else:
            line = f"{name} 마당… 구경꾼들이 시큰둥하다. 다른 걸 좋아하나 보다."
        g["say"] = [k, len(hit), len(aud), 1 if bored else 0, self.t]
        p.say(f"{emo} {line} (흥 {g['mood']:.0f}/10)", "info")
        if len(g["acts"]) >= int(B["kdg.acts"]):
            self._kdg_end(p, aud)
        return True

    def _kdg_end(self, p, aud):
        g = p.kdg
        p.kdg = None
        p.gather_until = self.t
        good = g["mood"] >= B["kdg.good"]
        p.kdg_best = max(getattr(p, "kdg_best", 0), int(round(g["mood"])))
        p.kdg_result = (1 if good else 0, self.t, round(g["fx"], 1), round(g["fy"], 1))
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["kdg.ease"] if good else B["kdg.ease"] * 0.3)
        gifts = 0
        if good:
            p.kdg_good = getattr(p, "kdg_good", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["kdg.joy"])
            if hasattr(self, "_hyang_add"):
                self._hyang_add(p, -B["kdg.hyang"])
            for o in aud:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                if self.rng.random() < B["kdg.gift"]:
                    food = next((n for n in o.inv if (ITEMS.get(n) or {}).get("food") and o.inv.get(n, 0) > 0), None)
                    if food and o.take(food, 1) and p.add(food, 1) > 0:
                        gifts += 1
            if p.kdg_good == 1:
                self.chr_add(f"{p.name}이(가) 불가에서 꼭두각시 놀음판을 벌여 이웃들의 박수를 받았다")
            more = f" 구경꾼들이 먹을 것을 {gifts}개 던져 주었다." if gifts else ""
            p.say(f"\"얼씨구!\" 다섯 마당이 끝나자 박수갈채가 쏟아진다. 회사 장기자랑보다 백 배 신난다.{more}", "good")
        else:
            p.say("다섯 마당이 끝났다. 박수가 듬성듬성… 다음엔 구경꾼 얼굴을 잘 보고 마당을 골라야겠다.", "")

    def _step_kkokdu(self, dt):
        for p in self.people.values():
            g = getattr(p, "kdg", None)
            if not g:
                continue
            if not p.alive or not p.active or not p.has(PUPPET) or dist(p.x, p.y, g["fx"], g["fy"]) > B["kdg.fire"] + 4 or self.t >= g["end"]:
                p.kdg = None
                p.gather_until = self.t
                p.say("꼭두각시 놀음판이 흐지부지 끝났다.", "")
                continue
            if g["go"] and self.t >= g["go"]:
                g["go"] = 0.0
                n = len(self._kdg_aud(p, g))
                p.say(f"구경꾼 {n}명이 불가에 둘러앉았다. 첫 마당을 골라 보자 — 익살·서러움·도깨비!" if n else "아직 아무도 안 왔다… 조금 더 기다려 보자.", "info")

    def kdg_view(self, p):
        """[단계(-2 할 수 있음, 1 하는 중, 3 끝), 한 마당 수, 흥, 마지막 [마당, 좋아한 수, 구경꾼 수, 지루, 지난 초] 또는 None,
        마당별 좋아한 수 [3], 모이는 남은 초, 구경꾼 수, 결과, 불 [x, y] 또는 None, 다음 마당까지 남은 초]."""
        if p.bot:
            return None
        g = getattr(p, "kdg", None)
        if g:
            last = g["say"][:4] + [round(self.t - g["say"][4], 1)] if g["say"] else None
            return [1, len(g["acts"]), round(g["mood"], 1), last, list(g["tally"]), round(max(0.0, g["go"] - self.t), 1) if g["go"] else 0,
                    len(self._kdg_aud(p, g)), None, [round(g["fx"], 2), round(g["fy"], 2)], round(max(0.0, g["next"] - self.t), 1)]
        res = getattr(p, "kdg_result", None)
        if res and self.t - res[1] < 5.0:
            return [3, 0, 0, None, [0, 0, 0], 0, 0, res[0], [res[2], res[3]], 0]
        if not p.has(PUPPET) or self.dark < B["kdg.dark"] or getattr(p, "kdg_day", None) == self.day_no:
            return None
        f = self._kdg_fire(p)
        return [-2, 0, 0, None, [0, 0, 0], 0, 0, None, [round(f.x, 2), round(f.y, 2)] if f else None, 0]
