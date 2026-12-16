"""춘분 (팔백쉰한째 장 "춘분").

- 봄 B["cbn.day"]일째는 춘분: 낮과 밤의 길이가 같은 날. 아침에 알린다 (접속한 사람만, 날마다 한 번).
  "춘분엔 달걀이 선다더라."
- 달걀 세우기(cbn_stand): 알(달걀·오리알·꿩 알·물떼새 알 가운데 하나)을 평평한 땅에 살살 세운다. 춘분 낮에만.
  · 서두르면(앞 시도에서 B["cbn.gap"]초 안) 안 선다.
  · 설 확률 B["cbn.p"] + 그날 시도마다 +B["cbn.patience"] (참을성), 많아야 B["cbn.max"].
  · 안 서면 데굴 굴러가다 B["cbn.crack"] 확률로 깨진다 (알 하나 잃음).
  · 서면 기쁨 B["cbn.joy"], 알은 도로 가방에. 곁(B["cbn.r"]m) 주민들이 몰려와 "어머, 섰네!" — 주민마다 정 +1 (helped).
  · 한 해(24일)에 한 번 세우면 그해는 끝 (p.cbn_year).
- 기록: cbn_tries, cbn_stood, cbn_cracked, cbn_seen.
"""
import random

from ..config import B
from ..terrain import dist

EGGS = ("알", "오리알", "꿩 알", "물떼새 알")


class ChunbunSystem:
    COMMANDS = {"cbn_stand": ("_cmd_cbn_stand", True)}

    def _cbn_rng(self):
        r = getattr(self, "_cbn_r", None)
        if r is None:
            r = self._cbn_r = random.Random(851)
        return r

    def cbn_today(self):
        return self.season == "봄" and self.season_day()[0] == int(B["cbn.day"])

    def _cbn_egg(self, p):
        for e in EGGS:
            if p.inv.get(e):
                return e
        return None

    def _cmd_cbn_stand(self, p, msg):
        if not self.cbn_today() or self.dark >= 0.4:
            return p.say("달걀은 춘분 낮에 선다더라.") or True
        if getattr(p, "cbn_year", -999) > self.day_no - 24:
            return p.say("올해는 벌써 달걀을 세웠다. 내년 춘분에 또.") or True
        egg = self._cbn_egg(p)
        if not egg:
            return p.say("세울 알이 없다. 닭장이나 둥지에서 알을 구하자.") or True
        rng = self._cbn_rng()
        p.cbn_tries = getattr(p, "cbn_tries", 0) + 1
        t0 = getattr(p, "_cbn_t", -1e9)
        p._cbn_t = self.t
        key = self.day_no
        if getattr(p, "_cbn_day", None) != key:
            p._cbn_day, p._cbn_n = key, 0
        if self.t - t0 < B["cbn.gap"]:
            p.say(f"{egg}을(를) 세우려다 손이 떨려 툭 쓰러졌다. 서두르면 안 선다. 숨을 고르고 천천히.", "info")
            return True
        chance = min(B["cbn.max"], B["cbn.p"] + B["cbn.patience"] * p._cbn_n)
        p._cbn_n += 1
        if rng.random() >= chance:
            if rng.random() < B["cbn.crack"]:
                p.take(egg, 1)
                p.cbn_cracked = getattr(p, "cbn_cracked", 0) + 1
                p.say(f"{egg}이(가) 데굴데굴 굴러가 돌에 톡— 깨져 버렸다. 아이고 아까워라.", "warn")
            else:
                p.say(f"{egg}을(를) 살살 세웠다가 손을 떼니… 기우뚱 데굴. 다시 한 번. 조금씩 감이 온다.", "info")
            return True
        p.cbn_year = self.day_no
        p.cbn_stood = getattr(p, "cbn_stood", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["cbn.joy"])
        seen = []
        for o in self.people.values():
            if o is p or not o.alive or o.downed or getattr(o, "waiting_train", False):
                continue
            if dist(o.x, o.y, p.x, p.y) <= B["cbn.r"]:
                seen.append(o)
                o.joy = max(getattr(o, "joy", 0.0), B["cbn.joy"] * 0.5)
                if o.bot:
                    o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                else:
                    o.say(f"{self.label_for(o, p)}이(가) 달걀을 세웠다! 정말 춘분엔 달걀이 서는구나.", "good")
        p.cbn_seen = getattr(p, "cbn_seen", 0) + len(seen)
        if seen:
            names = ", ".join(self.label_for(p, o) for o in seen[:3])
            p.say(f"손을 살며시 떼니… 섰다! {egg}이(가) 꼿꼿이 섰다! {names}이(가) 몰려와 \"어머, 섰네! 올해 운수 대통이겠어!\" 하고 손뼉을 친다.", "good")
        else:
            p.say(f"손을 살며시 떼니… 섰다! {egg}이(가) 꼿꼿이 섰다! 아무도 못 봤다. 이웃 곁에서 세웠으면 자랑할걸.", "good")
        return True

    def _step_chunbun(self, dt):
        self._cbn_acc = getattr(self, "_cbn_acc", 0.0) + dt
        if self._cbn_acc < 5.0:
            return
        self._cbn_acc = 0.0
        if not self.cbn_today() or self.dark >= 0.3:
            return
        for p in self.people.values():
            if p.bot or not p.alive or not p.active:
                continue
            if getattr(p, "_cbn_heard", None) == self.day_no:
                continue
            p._cbn_heard = self.day_no
            egg = self._cbn_egg(p)
            p.say("오늘은 춘분. 낮과 밤의 길이가 같다. '춘분엔 달걀이 선다'더라. " + (f"가방의 {egg}을(를) 이웃 곁에서 세워 보자." if egg else "알을 하나 구해 세워 보자."), "info")

    def cbn_view(self, p):
        """[춘분인가, 세울 알 이름, 올해 세웠나, 오늘 시도 수, 곁 이웃 수, 숨 골랐나]"""
        if p is None or p.bot or not self.cbn_today() or self.dark >= 0.4:
            return None
        egg = self._cbn_egg(p)
        done = 1 if getattr(p, "cbn_year", -999) > self.day_no - 24 else 0
        n = getattr(p, "_cbn_n", 0) if getattr(p, "_cbn_day", None) == self.day_no else 0
        near = sum(1 for o in self.people.values() if o is not p and o.alive and not getattr(o, "waiting_train", False) and dist(o.x, o.y, p.x, p.y) <= B["cbn.r"])
        ready = 1 if self.t - getattr(p, "_cbn_t", -1e9) >= B["cbn.gap"] else 0
        return [1, egg, done, n, near, ready]
