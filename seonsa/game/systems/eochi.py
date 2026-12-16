"""어치 (팔백아홉째 장 "어치").

- 낮에 숲(곁 B["ech.forest"]m 안 나무 B["ech.trees"]그루 넘게)을 걷다 보면 어치가 운다. 어치는 숲의 파수꾼이자 흉내쟁이다.
  · 진짜 경보: 범(호랑이)·반달곰·멧돼지가 B["ech.alarm"]m 안(B["ech.close"]m 넘게)에 있으면 "깍깍— 깍!" 날카롭게 운다.
  · 흉내: 짐승이 없는데도 가끔(분마다 B["ech.mimic"] 확률) 범 울음·고양이·매 소리를 흉내 낸다.
  한 사람에게 B["ech.gap"]초에 한 번만 운다 (_step_eochi, 5초마다).
- 소리가 나면 B["ech.window"]초 안에 어치 소리 쪽 살피기(ech_look): 나뭇가지에 앉은 어치를 올려다본다.
  · 진짜 경보였으면 어치가 소리치는 쪽 덤불에 숨은 짐승이 보인다 (danger 경보에 자리) — ech_saved.
  · 흉내였으면 "네 녀석이었구나!" 피식 웃음 (기쁨 B["ech.joy"]) — ech_fooled.
  살핀 횟수(ech_seen)가 B["ech.learn"]번이 되면 귀가 트여, 그 뒤로는 소리만 듣고도 진짜인지 흉내인지 안다 (말에 덧붙음).
- 기록: ech_calls, ech_seen, ech_saved, ech_fooled. 대기 중 소리: p.ech_call = [진짜?, 짐승 이름, 짐승 x, y, 어치 x, y, 때, 소리].
"""
from ..config import B
from ..terrain import dist

MIMIC = (("어흥—", "범 울음"), ("야옹—", "고양이 울음"), ("삐이이—", "매 소리"))
BEASTS = {"bear": "반달곰", "boar": "멧돼지"}


class EochiSystem:
    COMMANDS = {"ech_look": ("_cmd_ech_look", True)}

    def ech_knows(self, p):
        return getattr(p, "ech_seen", 0) >= int(B["ech.learn"])

    def _ech_beast(self, p):
        """B["ech.alarm"]m 안, B["ech.close"]m 넘게 떨어진 가장 가까운 범·곰·멧돼지."""
        best, bd = None, B["ech.alarm"]
        for tg in self.tigers.values():
            d = dist(tg.x, tg.y, p.x, p.y)
            if B["ech.close"] < d < bd:
                best, bd = ("범", tg.x, tg.y), d
        for a in self.animals.values():
            name = BEASTS.get(a.kind)
            if not name or getattr(a, "hp", 1) <= 0:
                continue
            d = dist(a.x, a.y, p.x, p.y)
            if B["ech.close"] < d < bd:
                best, bd = (name, a.x, a.y), d
        return best

    def _ech_call(self, p, real, beast, jay):
        t = self.t
        p.ech_t = t
        p.ech_calls = getattr(p, "ech_calls", 0) + 1
        if real:
            name, bx, by = beast
            sound = "깍깍— 깍! 깍!"
            p.ech_call = [1, name, round(bx, 1), round(by, 1), round(jay.x, 1), round(jay.y, 1), t, sound]
            m = f"숲에서 어치가 \"{sound}\" 날카롭게 운다. 뭔가 있는 걸까?"
            if self.ech_knows(p):
                m = f"어치가 \"{sound}\" 날카롭게 운다. 이건 흉내가 아니다 — 숲에 {name}이(가) 있다는 소리다!"
            p.out.append({"k": "danger", "m": m, "x": round(jay.x, 1), "y": round(jay.y, 1)})
        else:
            sound, what = MIMIC[self.rng.randrange(len(MIMIC))]
            p.ech_call = [0, what, 0, 0, round(jay.x, 1), round(jay.y, 1), t, sound]
            if self.ech_knows(p):
                p.out.append({"k": "info", "m": f"나무 위에서 \"{sound}\" …하지만 끝이 깍깍 갈라진다. 어치가 또 {what}을(를) 흉내 내는구나."})
            else:
                p.out.append({"k": "growl" if what == "범 울음" else "info", "m": f"숲 어딘가에서 \"{sound}\" 소리가 들린다!?",
                              "snd": "growl_far" if what == "범 울음" else None, "x": round(jay.x, 1), "y": round(jay.y, 1)})

    def _step_eochi(self, dt):
        acc = getattr(self, "_ech_acc", 0.0) + dt
        if acc < 5.0:
            self._ech_acc = acc
            return
        self._ech_acc = 0.0
        if self.dark > 0.3:
            return
        t = self.t
        for p in self.people.values():
            if p.bot or not p.alive or not p.active:
                continue
            c = getattr(p, "ech_call", None)
            if c and t - c[6] > B["ech.window"]:
                p.ech_call = None
            if t - getattr(p, "ech_t", -1e9) < B["ech.gap"]:
                continue
            trees = self.res_near(p.x, p.y, B["ech.forest"], "tree")
            if len(trees) < int(B["ech.trees"]):
                continue
            jay = trees[0] if not isinstance(trees[0], tuple) else trees[0][-1]
            beast = self._ech_beast(p)
            if beast:
                self._ech_call(p, True, beast, jay)
            elif self.rng.random() < B["ech.mimic"] * 5.0 / 60.0:
                self._ech_call(p, False, None, jay)

    def _cmd_ech_look(self, p, msg):
        c = getattr(p, "ech_call", None)
        if not c or self.t - c[6] > B["ech.window"]:
            p.ech_call = None
            return p.say("나무 위는 조용하다. 어치 소리가 나면 그쪽을 살피자.") or True
        p.ech_call = None
        p.ech_seen = getattr(p, "ech_seen", 0) + 1
        learned = p.ech_seen == int(B["ech.learn"])
        if c[0]:
            p.ech_saved = getattr(p, "ech_saved", 0) + 1
            p.out.append({"k": "danger", "m": f"나뭇가지의 어치가 덤불 쪽을 보며 깍깍댄다. 저기, {c[1]}이(가) 숨어 있다! 어치가 알려 줬다. 멀찍이 돌아가자.",
                          "x": c[2], "y": c[3]})
        else:
            p.ech_fooled = getattr(p, "ech_fooled", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["ech.joy"])
            p.say(f"나뭇가지에 파란 날개깃 어치가 앉아 고개를 갸웃한다. \"{c[7]}\" …네 녀석이 {c[1]}을(를) 흉내 낸 거였구나! 피식 웃음이 난다.", "good")
        if learned:
            p.say("어치 소리를 몇 번 살피다 보니 귀가 트였다. 이제 소리만 들어도 진짜 경보인지 흉내인지 안다.", "good")
        return True

    def ech_view(self, p):
        c = getattr(p, "ech_call", None)
        on = 1 if c and self.t - c[6] <= B["ech.window"] else 0
        return [on, getattr(p, "ech_seen", 0), getattr(p, "ech_saved", 0), getattr(p, "ech_fooled", 0),
                c[4] if on else 0, c[5] if on else 0, 1 if self.ech_knows(p) else 0]
