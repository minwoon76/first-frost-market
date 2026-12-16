"""옻나무 (이백스물다섯째 장 "옻").

- 옻나무(is_ot: 나무 js_hash(id,61)*7==4, 솔·칡·대숲 빼고): 여름에 나무를 하다 보면 B["ot.find"] 확률로 줄기에 칼금을 내어
  **옻**(진) B["ot.n"]방울을 받는다. 털장갑이 없으면 **옻이 오른다**: B["ot.rash"]초 동안 가려워 기운이 초마다 B["ot.itch"]씩 빠진다
  (기운 B["ot.floor"] 밑으로는 안 깎인다).
- 옻칠 그릇(레시피, 옻 2 + 토기 1): 검붉게 윤이 나는 그릇. 썩지 않고 값이 높아 장터에서 귀하게 친다.
- 옻닭(레시피, 닭 1 + 옻 1, 토기·불; food "otdak"): 속을 덥히고 체력 B["ot.heal"]이 돌며, 고뿔·배탈이면 B["ot.cure"] 확률로 낫는다.
  그러나 옻이 오른 몸으로 먹으면 가려움이 B["ot.worse"]초 더 간다.
- 기록: ot_found, ot_rash, ot_bowls, ot_dak, ot_worse. view me.otItch(남은 초).
"""
from ..config import B
from .solbang import js_hash, is_pine
from .chik import is_chik
from .daenamu import is_daesup

LAC = "옻"
BOWL = "옻칠 그릇"


def is_ot(r):
    return r.kind == "tree" and int(js_hash(r.id, 61) * 7) == 4 and not is_pine(r) and not is_chik(r) and not is_daesup(r)


class OtchilSystem:
    COMMANDS = {}

    def ot_itch(self, p):
        return max(0.0, getattr(p, "ot_rash_until", 0.0) - self.t)

    def ot_find(self, p, r):
        """gathering 이 나무를 한 뒤 부른다."""
        if p.bot or not is_ot(r) or self.season != "여름" or self.rng.random() >= B["ot.find"]:
            return False
        n = p.add(LAC, int(B["ot.n"]))
        if n <= 0:
            return False
        p.ot_found = getattr(p, "ot_found", 0) + 1
        p.out.append({"k": "got", "m": f"+옻 {n}", "item": LAC})
        if p.has("털장갑"):
            msg = "옻나무 줄기에 칼금을 내니 우윳빛 진이 맺힌다. 장갑 낀 손으로 조심조심 받았다."
        else:
            p.ot_rash = getattr(p, "ot_rash", 0) + 1
            p.ot_rash_until = max(getattr(p, "ot_rash_until", 0.0), self.t) + B["ot.rash"]
            msg = "옻나무 진이 맨손에 묻었다. 금세 손등이 벌겋게 부어오르고 가렵다. 옻이 올랐다! 털장갑을 끼고 받자."
        if p.ot_found <= 2:
            p.say(msg + " 토기에 바르면 옻칠 그릇, 닭과 고면 옻닭이다.", "good" if p.has("털장갑") else "warn")
        return True

    def _step_otchil(self, dt):
        self._ot_acc = getattr(self, "_ot_acc", 0.0) + dt
        if self._ot_acc < 2.0:
            return
        step, self._ot_acc = self._ot_acc, 0.0
        for p in self.people.values():
            if not p.alive or not p.present or p.bot or self.ot_itch(p) <= 0:
                continue
            st = getattr(p, "stamina", 100.0)
            if st > B["ot.floor"]:
                p.stamina = max(B["ot.floor"], st - B["ot.itch"] * step)
            if self.rng.random() < step / 90.0:
                p.say("벅벅… 옻 오른 데가 근질근질하다. 긁으면 더 번진다.", "")

    def ot_made(self, p, name):
        """_finish_craft 에서 만든 뒤 부른다."""
        if name == BOWL:
            p.ot_bowls = getattr(p, "ot_bowls", 0) + 1
            if p.ot_bowls <= 1:
                p.say("토기에 옻을 얇게 여러 번 발라 말렸다. 검붉게 윤이 나는 옻칠 그릇! 물이 배지 않고 썩지도 않는다. 장터에서 귀히 친다.", "good")

    def ot_dak(self, p):
        p.ot_dak = getattr(p, "ot_dak", 0) + 1
        if self.ot_itch(p) > 0:
            p.ot_worse = getattr(p, "ot_worse", 0) + 1
            p.ot_rash_until += B["ot.worse"]
            return p.say("옻이 오른 몸으로 옻닭을 먹었더니 온몸이 더 화끈거리고 가렵다… 옻이 가라앉은 뒤에 먹을걸.", "warn")
        p.hp = min(100.0, p.hp + B["ot.heal"])
        ill = getattr(p, "ill", None)
        if ill in ("고뿔", "배탈") and self.rng.random() < B["ot.cure"]:
            self.cure(p)
            return p.say(f"뜨끈한 옻닭 국물을 들이켰다. 속이 확 풀리며 {ill}이(가) 가라앉았다.", "good")
        p.say("옻닭을 푹 고아 먹었다. 국물이 진하고 속이 뜨끈하다. 몸에 힘이 돈다.", "good")
