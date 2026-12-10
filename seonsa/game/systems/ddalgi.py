"""산딸기 (백아흔아홉째 장 "산딸기").

- 덤불 넷 중 하나는 산딸기 덤불이다 (그림과 같은 해시: is_ddalgi). 여름 첫 B["ddalgi.days"]일 동안만 빨갛게 익는다.
  그 덤불에서 열매를 따면 B["ddalgi.find"] 확률로 산딸기 B["ddalgi.n"]을 함께 딴다.
  가시덤불이라 털장갑이 없으면 체력 B["ddalgi.prick"]을 잃는다.
- 산딸기(food "ddalgi"): 새콤달콤해 기운 B["ddalgi.stamina"], 기쁘다.
- 산딸기는 금방 무른다: 날이 바뀔 때마다 가방에 든 산딸기의 B["ddalgi.rot"]만큼이 물러 버려진다 (창고·얼음 굴은 그대로).
- 산딸기청(레시피, 산딸기 4 + 꿀 1, 토기): 꿀에 재워 오래 둔다. 물에 타 마시면 더위가 B["ddalgi.cool"] 식고 기운 B["ddalgi.cheong_stamina"].
- 기록: ddalgi_found, ddalgi_pricks, ddalgi_rotted, ddalgi_eaten, ddalgi_cheong.
"""
import math

from ..config import B
from .solbang import js_hash

BERRY = "산딸기"
CHEONG = "산딸기청"


def is_ddalgi(r):
    return r.kind == "bush" and int(js_hash(r.id, 31) * 4) == 3


class DdalgiSystem:
    COMMANDS = {}

    def ddalgi_ripe(self):
        return self.season == "여름" and self.season_day()[0] <= int(B["ddalgi.days"])

    def ddalgi_find(self, p, r):
        if p.bot or not is_ddalgi(r) or not self.ddalgi_ripe() or self.rng.random() >= B["ddalgi.find"]:
            return False
        if p.add(BERRY, int(B["ddalgi.n"])) <= 0:
            return False
        p.ddalgi_found = getattr(p, "ddalgi_found", 0) + 1
        p.out.append({"k": "got", "m": f"+산딸기 {int(B['ddalgi.n'])}", "item": BERRY})
        if p.has("털장갑"):
            msg = "가시덤불 속 빨간 산딸기를 땄다. 털장갑 낀 손이라 가시가 안 박힌다."
        else:
            p.hp -= B["ddalgi.prick"]
            p.ddalgi_pricks = getattr(p, "ddalgi_pricks", 0) + 1
            p.cause = "가시덤불"
            msg = "빨간 산딸기를 땄다. 가시에 손등이 긁혔다. 아야! 털장갑을 끼면 덜 따갑겠다."
            if p.hp <= 0:
                self._down(p, "가시덤불")
        if p.ddalgi_found <= 2:
            p.say(msg + " 금방 무르니 얼른 먹거나 꿀에 재워 두자.", "good")
        return True

    def ddalgi_eat(self, p):
        p.stamina = min(100.0, getattr(p, "stamina", 100.0) + B["ddalgi.stamina"])
        p.joy = max(getattr(p, "joy", 0.0), B["ddalgi.joy"])
        p.ddalgi_eaten = getattr(p, "ddalgi_eaten", 0) + 1

    def ddalgi_drink(self, p):
        before = getattr(p, "heat", 0.0)
        p.heat = max(0.0, before - B["ddalgi.cool"])
        p.stamina = min(100.0, getattr(p, "stamina", 100.0) + B["ddalgi.cheong_stamina"])
        p.ddalgi_drunk = getattr(p, "ddalgi_drunk", 0) + 1
        if before > 0:
            p.say("산딸기청을 찬물에 타 마셨다. 새콤하고 시원해 더위가 가신다.", "good")

    def ddalgi_made(self, p, name):
        """_finish_craft 에서 만든 뒤 부른다."""
        if name != CHEONG:
            return
        p.ddalgi_cheong = getattr(p, "ddalgi_cheong", 0) + 1
        if p.ddalgi_cheong <= 2:
            p.say("산딸기를 꿀에 켜켜이 재워 토기에 담았다. 이제 무르지 않는다. 더운 날 물에 타 마시자.", "good")

    def _step_ddalgi(self, dt):
        if getattr(self, "_ddalgi_day", None) == self.day_no:
            return
        first = getattr(self, "_ddalgi_day", None) is None
        self._ddalgi_day = self.day_no
        if first:
            return
        for p in self.people.values():
            n = p.inv.get(BERRY, 0)
            if not n or not p.alive:
                continue
            lost = min(n, max(1, math.ceil(n * B["ddalgi.rot"])))
            p.take(BERRY, lost)
            p.ddalgi_rotted = getattr(p, "ddalgi_rotted", 0) + lost
            if p.present and not p.bot:
                p.say(f"가방 속 산딸기 {lost}알이 물러 터졌다. 산딸기는 그날 먹거나 꿀에 재워 산딸기청을 담그자.", "warn")
