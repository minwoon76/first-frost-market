"""봉숭아 물들이기 (이백다섯째 장 "봉숭아").

- 여름·가을 풀숲을 베다 보면 B["bongsua.find"] 확률로 붉은 **봉숭아꽃** B["bongsua.n"]송이를 딴다.
- 봉숭아물(레시피, 봉숭아꽃 3, 돌): 꽃과 잎을 돌로 콩콩 찧는다.
- 물들이기(bongsua_dye): 봉숭아물 1을 손톱에 얹고 잎으로 싸 끈 1로 동여맨다 (B["bongsua.time"]초, FINISH "bongsua").
  손톱이 B["bongsua.days"]일 동안 붉다 (bongsua_until, 몸 그림 "nails"). 곁(B["bongsua.pair"]m)에 사람이 있으면 서로 들여 주어 둘 다 기쁘다.
  붉은 손톱이 남아 있으면 도깨비가 홀리지 못한다 (dokkaebi trick).
- 첫눈: 해마다 겨울에 처음 눈이 내리면, 손톱에 봉숭아물이 남은 사람은 "첫사랑이 이루어진다" — 기쁨·기운 B["bongsua.wish_stamina"]·체력 B["bongsua.wish_hp"].
  그래서 너무 일찍(여름 첫날) 들이면 첫눈 전에 빠진다. 늦여름·초가을에 들여야 한다.
- 기록: bongsua_found, bongsua_dyed, bongsua_pairs, bongsua_wishes, bongsua_wards.
"""
from ..config import B
from ..terrain import dist

FLOWER = "봉숭아꽃"
DYE = "봉숭아물"


class BongsuaSystem:
    COMMANDS = {
        "bongsua_dye": ("_cmd_bongsua_dye", True),
    }

    def bongsua_on(self, p):
        return self.day_no <= getattr(p, "bongsua_until", -1)

    def bongsua_find(self, p, r):
        if p.bot or r.kind != "grass" or self.season not in ("여름", "가을") or self.rng.random() >= B["bongsua.find"]:
            return False
        n = int(B["bongsua.n"])
        if p.add(FLOWER, n) <= 0:
            return False
        p.bongsua_found = getattr(p, "bongsua_found", 0) + 1
        p.out.append({"k": "got", "m": f"+봉숭아꽃 {n}", "item": FLOWER})
        if p.bongsua_found <= 2:
            p.say("풀숲 가에 붉은 봉숭아꽃이 피었다. 꽃잎을 따 모았다. 셋이면 돌로 찧어 손톱에 물들이자.", "good")
        return True

    def _cmd_bongsua_dye(self, p, msg):
        if p.inv.get(DYE, 0) < 1:
            return p.say("봉숭아물이 없다. 봉숭아꽃 셋을 돌로 찧자.")
        if p.inv.get("끈", 0) < 1:
            return p.say("손톱을 싸맬 끈이 없다. 풀을 꼬아 끈을 만들자.")
        if self.bongsua_on(p) and getattr(p, "bongsua_until", 0) - self.day_no >= B["bongsua.days"] - 2:
            return p.say("손톱이 벌써 새빨갛다. 빠지기 시작하면 다시 들이자.")
        self._set_action(p, "bongsua", B["bongsua.time"], {})

    def _finish_bongsua(self, p, a):
        if p.inv.get(DYE, 0) < 1 or p.inv.get("끈", 0) < 1:
            return p.say("봉숭아물이나 끈이 모자라다.")
        p.take(DYE, 1)
        p.take("끈", 1)
        p.bongsua_until = self.day_no + int(B["bongsua.days"])
        p.bongsua_dyed = getattr(p, "bongsua_dyed", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["bongsua.joy"])
        mate = next((q for q in self.people.values() if q is not p and q.alive and q.present
                     and dist(q.x, q.y, p.x, p.y) <= B["bongsua.pair"]), None)
        if mate:
            p.bongsua_pairs = getattr(p, "bongsua_pairs", 0) + 1
            mate.joy = max(getattr(mate, "joy", 0.0), B["bongsua.joy"])
            if not mate.bot:
                mate.say(f"{p.name}와(과) 마주 앉아 손톱에 봉숭아물을 얹어 주었다. 깔깔 웃음이 난다.", "good")
        p.say("손톱마다 봉숭아물을 얹고 잎으로 싸 끈으로 동여맸다. 하룻밤 자고 나니 손톱이 붉게 물들었다!"
              + (f" {mate.name}와(과) 서로 들여 주니 더 즐겁다." if mate else "")
              + " 첫눈 올 때까지 남아 있으면 첫사랑이 이루어진다고 한다.", "good")

    def bongsua_ward(self, p):
        """dokkaebi dk_spawn 에서: 붉은 손톱이면 홀리지 못한다."""
        if not self.bongsua_on(p):
            return False
        p.bongsua_wards = getattr(p, "bongsua_wards", 0) + 1
        return True

    def _step_bongsua(self, dt):
        if self.season != "겨울" or self.weather not in ("rain", "storm"):
            return
        y = self.seol_year()
        if getattr(self, "_bongsua_snow", None) == y:
            return
        self._bongsua_snow = y
        for p in self.people.values():
            if not p.alive:
                continue
            if self.bongsua_on(p):
                p.bongsua_wishes = getattr(p, "bongsua_wishes", 0) + 1
                p.joy = max(getattr(p, "joy", 0.0), B["bongsua.wish_joy"])
                p.stamina = min(100.0, getattr(p, "stamina", 100.0) + B["bongsua.wish_stamina"])
                p.hp = min(100.0, p.hp + B["bongsua.wish_hp"])
                if p.present and not p.bot:
                    p.say("첫눈이 내린다! 손톱 끝에 봉숭아물이 아직 남았다. 첫사랑이 이루어진다더니, 마음이 설렌다.", "good")
            elif getattr(p, "bongsua_dyed", 0) and p.present and not p.bot:
                p.say("첫눈이 내린다. 봉숭아물은 벌써 다 빠졌다. 내년엔 늦여름에 들이자.", "info")
