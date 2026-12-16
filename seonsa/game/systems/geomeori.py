"""거머리 (팔백서른일곱째 장 "거머리").

- 봄·여름·가을, 강물(얼지 않은)에 발을 담그거나 물 댄 논(B["gmr.paddy"]m 안)에 들어가 있으면
  초마다 B["gmr.attach"] 확률로 거머리가 종아리에 붙는다 (p.gmr, 많아야 B["gmr.max"]마리). 물속에선 모른다.
- 물 밖에 나오면 알아챈다: "종아리에 시커먼 거머리가 N마리!" 붙어 있는 동안 마리마다 분에 체력 B["gmr.drain"]씩 빨린다.
- 떼어 내기:
  · 잡아떼기(gmr_pull): 한 마리씩. 쭉 늘어나다 툭— 피가 줄줄, 체력 B["gmr.pull_hp"].
  · 소금 뿌리기(gmr_salt, 소금 1): 몽땅 오그라들어 툭툭 떨어진다. 다치지 않고 산 거머리를 챙긴다 (보부상이 사 간다).
  · 불 곁(B["gmr.fire_r"]m)에 다리를 쬐면 B["gmr.fire"] 확률로 초마다 한 마리씩 떨어진다 (산 채로).
- 기록: gmr_bitten(붙은 수), gmr_pulled, gmr_salted, gmr_caught(챙긴 산 거머리).
"""
import random

from ..config import B
from ..terrain import dist, WATER

LEECH = "거머리"
SALT = "소금"


class GeomeoriSystem:
    COMMANDS = {"gmr_pull": ("_cmd_gmr_pull", True), "gmr_salt": ("_cmd_gmr_salt", True)}

    def _gmr_rng(self):
        r = getattr(self, "_gmr_r", None)
        if r is None:
            r = self._gmr_r = random.Random(43)
        return r

    def gmr_wet(self, p):
        """거머리 붙을 물속인가."""
        if self.season == "겨울":
            return False
        if self.cell(p.x, p.y) == WATER:
            return not self.river_frozen and not self.on_bridge(p.x, p.y) and not p.has("통나무배") and not p.has("떼배")   # 다리 위·배 위는 안 붙는다
        r = B["gmr.paddy"]
        return any(s.kind == "논" and dist(s.x, s.y, p.x, p.y) <= r for s in self.structs.values())

    def _gmr_catch(self, p, n, how):
        got = p.add(LEECH, n) if n > 0 else 0
        if got > 0:
            p.gmr_caught = getattr(p, "gmr_caught", 0) + got
            p.out.append({"k": "got", "m": f"+{LEECH} {got}", "item": LEECH})
        return got

    def _cmd_gmr_pull(self, p, msg):
        n = getattr(p, "gmr", 0)
        if n <= 0:
            return p.say("붙은 거머리가 없다.") or True
        p.gmr = n - 1
        p.gmr_pulled = getattr(p, "gmr_pulled", 0) + 1
        p.hp = max(1.0, p.hp - B["gmr.pull_hp"])
        p.say("거머리를 잡아 쭉— 늘어나다 툭! 떨어졌다. 물린 자리에서 피가 줄줄 흐른다. 따끔하다." + (f" 아직 {p.gmr}마리 남았다." if p.gmr else ""), "warn")
        return True

    def _cmd_gmr_salt(self, p, msg):
        n = getattr(p, "gmr", 0)
        if n <= 0:
            return p.say("붙은 거머리가 없다.") or True
        if not p.inv.get(SALT):
            return p.say("소금이 없다. 소금을 뿌리면 저절로 떨어진다.") or True
        p.take(SALT)
        p.gmr = 0
        p.gmr_salted = getattr(p, "gmr_salted", 0) + 1
        got = self._gmr_catch(p, n, "salt")
        p.say(f"종아리에 소금을 한 줌 뿌렸다. 거머리 {n}마리가 오그라들며 툭툭 떨어진다. 하나도 안 아프다!" + (f" 산 거머리 {got}마리를 챙겼다. 보부상이 약에 쓴다고 사 간다." if got else ""), "good")
        return True

    def _step_geomeori(self, dt):
        self._gmr_acc = getattr(self, "_gmr_acc", 0.0) + dt
        if self._gmr_acc < 1.0:
            return
        t = self._gmr_acc
        self._gmr_acc = 0.0
        rng = self._gmr_rng()
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or p.downed:
                continue
            n = getattr(p, "gmr", 0)
            wet = self.gmr_wet(p)
            if wet:
                if n < B["gmr.max"] and rng.random() < B["gmr.attach"] * t:
                    p.gmr = n + 1
                    p.gmr_seen = 0
                    p.gmr_bitten = getattr(p, "gmr_bitten", 0) + 1
                continue
            if n <= 0:
                continue
            if not getattr(p, "gmr_seen", 0):
                p.gmr_seen = 1
                p.say(f"어? 종아리가 근질거려 보니 시커먼 거머리가 {n}마리 찰싹 붙어 피를 빨고 있다! 소금을 뿌리거나 잡아떼자.", "warn")
            p.hp = max(1.0, p.hp - B["gmr.drain"] * n * t / 60.0)
            if any(f.lit and f.fuel > 0 and dist(f.x, f.y, p.x, p.y) <= B["gmr.fire_r"] for f in self.fires.values()) and rng.random() < B["gmr.fire"] * t:
                p.gmr = n - 1
                got = self._gmr_catch(p, 1, "fire")
                p.say("불가에 다리를 쬐자 뜨거웠는지 거머리 한 마리가 툭 떨어졌다." + (" 산 채로 챙겼다." if got else ""), "info")

    def gmr_view(self, p):
        """[붙은 수, 알아챘나, 물속인가]"""
        if p is None or p.bot:
            return None
        n = getattr(p, "gmr", 0)
        if n <= 0:
            return None
        return [n, 1 if getattr(p, "gmr_seen", 0) else 0, 1 if self.gmr_wet(p) else 0]
