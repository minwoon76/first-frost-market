"""숨바꼭질 (이백아흔한째 장 "숨바꼭질").

- 낮에 곁(B["sb.r"]m) 이웃에게 숨바꼭질을 청한다 (명령 sumba{id}). 이웃이 술래가 되어 그 자리에서 눈을 감고
  B["sb.count"]초 동안 열을 센다. 그새 멀리, 덤불·나무·지붕 밑에 숨는다.
- 다 세면 술래가 B["sb.search"]초 동안 찾는다.
  - 사람 술래는 숨은 이 곁 B["sb.spot"]m 안에 다가가면 찾는다.
  - 주민 술래는 찾을 확률을 굴린다: B["sb.find"]에서 술래 자리로부터 B["sb.min_d"]m 넘게 떨어진 만큼 m마다 B["sb.per_m"]씩,
    덤불 B["sb.bush"]·나무 B["sb.tree"]·지붕 밑 B["sb.roof"]만큼 덜 찾는다. B["sb.min_d"]m 안이면 바로 들킨다.
- 못 찾으면 "못 찾겠다 꾀꼬리!" 숨은 이가 이긴다 (기쁨 B["sb.joy"], 주민은 정이 든다 helped +1). 찾으면 둘 다 웃는다 (반 기쁨).
- 한 판 뒤 B["sb.rest"]초는 쉰다. 날이 어두워지거나 술래가 떠나면 판이 깨진다.
- 기록: sb_plays, sb_wins(못 찾음), sb_found(들킴), sb_seeks(술래 서 준 수).
"""
from ..config import B
from ..terrain import dist


class SumbaSystem:
    COMMANDS = {"sumba": ("_cmd_sumba", True)}

    def sb_game(self, p):
        g = getattr(p, "sb", None)
        return g if g and g.get("o") in self.people else None

    def sb_view(self, p):
        g = self.sb_game(p)
        if not g:
            return None
        el = self.t - g["t"]
        phase = "hide" if el < B["sb.count"] else "seek"
        left = (B["sb.count"] - el) if phase == "hide" else (B["sb.count"] + B["sb.search"] - el)
        return [round(g["x"], 1), round(g["y"], 1), phase, max(0, int(left)), g["o"]]

    def sb_cover(self, p):
        if self.res_near(p.x, p.y, B["sb.cover_r"], "bush", need_amt=False):
            return "덤불", B["sb.bush"]
        if self.res_near(p.x, p.y, B["sb.cover_r"], "tree", need_amt=False):
            return "나무", B["sb.tree"]
        if self.in_shelter(p.x, p.y):
            return "지붕", B["sb.roof"]
        return None, 0.0

    def _cmd_sumba(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not o or o is p or not o.alive or not o.present or o.downed or (o.action and o.action.get("kind") == "sleep"):
            return p.say("같이 놀 사람이 없다.")
        if dist(o.x, o.y, p.x, p.y) > B["sb.r"]:
            return p.say("더 가까이 가서 청하자.")
        if self.dark > 0.6:
            return p.say("어두울 땐 숨바꼭질 말자. 호랑이가 같이 숨는다.")
        if self.sb_game(p) or getattr(o, "_sb_seeking", None):
            return p.say("벌써 숨바꼭질 중이다.")
        if self.t < getattr(p, "sb_until", 0.0):
            return p.say(f"숨이 차다. 조금 쉬었다 하자 ({int(getattr(p, 'sb_until', 0.0) - self.t)}초).")
        p.sb = {"o": o.id, "x": o.x, "y": o.y, "t": self.t}
        o._sb_seeking = p.id
        p.known.add(o.id)
        o.known.add(p.id)
        n = int(B["sb.count"])
        p.say(f"{self.label_for(p, o)}이(가) 술래! 눈 감고 \"하나, 둘…\" {n}까지 센다. 멀리 덤불이나 나무 뒤에 꼭꼭 숨자!", "good")
        if not o.bot:
            o.out.append({"k": "info", "m": f"{self.label_for(o, p)}과(와) 숨바꼭질: 내가 술래다. {n}까지 센 뒤 {int(B['sb.search'])}초 안에 찾아내자 ({B['sb.spot']:.0f}m 안으로 다가가면 찾는다)."})
        return True

    def _sb_end(self, p, o, found, cover=None):
        p.sb = None
        p.sb_until = self.t + B["sb.rest"]
        p.sb_plays = getattr(p, "sb_plays", 0) + 1
        if o is not None:
            o._sb_seeking = None
        if o is None:
            return
        j = B["sb.joy"]
        if found:
            p.sb_found = getattr(p, "sb_found", 0) + 1
            o.sb_seeks = getattr(o, "sb_seeks", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), j * 0.5)
            o.joy = max(getattr(o, "joy", 0.0), j)
            where = f"{cover} 뒤에서 " if cover else ""
            p.say(f"\"꼭꼭 숨어라 머리카락 보일라…\" {where}\"찾았다!\" {self.label_for(p, o)}이(가) 옷자락을 잡았다. 둘이 깔깔 웃었다. 더 멀리, 더 깊이 숨자.", "good")
            if not o.bot:
                o.out.append({"k": "good", "m": f"찾았다! {self.label_for(o, p)}을(를) 잡았다."})
        else:
            p.sb_wins = getattr(p, "sb_wins", 0) + 1
            o.sb_seeks = getattr(o, "sb_seeks", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), j)
            o.joy = max(getattr(o, "joy", 0.0), j * 0.5)
            if o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            p.say(f"\"못 찾겠다 꾀꼬리!\" {self.label_for(p, o)}이(가) 두 손 들었다. 숨은 데서 나오니 둘 다 웃음이 터졌다. 내가 이겼다!", "good")
            if not o.bot:
                o.out.append({"k": "info", "m": f"못 찾았다. {self.label_for(o, p)}이(가) 이겼다."})

    def _step_sumba(self, dt):
        acc = getattr(self, "_sb_acc", 0.0) + dt
        if acc < 1.0:
            self._sb_acc = acc
            return
        self._sb_acc = 0.0
        for p in list(self.people.values()):
            g = getattr(p, "sb", None)
            if not g:
                continue
            o = self.people.get(g.get("o"))
            if not p.alive or not p.present or not o or not o.alive or not o.present or o.downed:
                p.sb = None
                if o is not None:
                    o._sb_seeking = None
                if p.alive and p.present:
                    p.say("술래가 가 버렸다. 숨바꼭질은 다음에.")
                continue
            if self.dark > 0.6:
                p.sb = None
                o._sb_seeking = None
                p.say("어두워졌다. 숨바꼭질은 그만, 불가로 가자.", "info")
                continue
            el = self.t - g["t"]
            if el < B["sb.count"]:
                continue
            if not o.bot:   # 사람 술래: 곁에 다가가면 찾는다, 시간이 다하면 진다
                if dist(o.x, o.y, p.x, p.y) <= B["sb.spot"]:
                    self._sb_end(p, o, True, self.sb_cover(p)[0])
                elif el >= B["sb.count"] + B["sb.search"]:
                    self._sb_end(p, o, False)
                continue
            if el < B["sb.count"] + B["sb.search"]:
                continue
            d = dist(g["x"], g["y"], p.x, p.y)
            cover, cv = self.sb_cover(p)
            if d < B["sb.min_d"]:
                chance = 1.0
            else:
                chance = min(0.95, max(0.05, B["sb.find"] - (d - B["sb.min_d"]) * B["sb.per_m"] - cv))
            self._sb_end(p, o, self._sb_roll() < chance, cover)

    def _sb_roll(self):
        return self.rng.random()
