"""개암 (이백서른한째 장 "개암").

- 개암나무 덤불(is_gaeam: 덤불 js_hash(id,67)*5==2, 산딸기·들국화 빼고): 가을에 열매를 따다 보면 B["gaeam.find"] 확률로
  **개암** B["gaeam.n"]알을 딴다. 고소한 작은 열매. 상하지 않는다 (food "gaeam").
- 옛이야기: 도깨비 소굴에서 개암을 "딱!" 깨물자 집이 무너지는 줄 알고 도깨비들이 달아났다.
  개암을 지니고 있으면 도깨비불이 홀리려 할 때 개암 하나를 깨물어 쫓아낸다 (dokkaebi dk_spawn, gaeam_ward).
- 정월 대보름 부럼(bureom.py)에도 밤·도토리처럼 쓴다.
- 기록: gaeam_found, gaeam_wards, gaeam_eaten.
"""
from ..config import B
from .solbang import js_hash
from .ddalgi import is_ddalgi
from .gukhwa import is_gukhwa

NUT = "개암"


def is_gaeam(r):
    return r.kind == "bush" and int(js_hash(r.id, 67) * 5) == 2 and not is_ddalgi(r) and not is_gukhwa(r)


class GaeamSystem:
    COMMANDS = {}

    def gaeam_find(self, p, r):
        """gathering 이 덤불을 딴 뒤 부른다."""
        if p.bot or not is_gaeam(r) or self.season != "가을" or self.rng.random() >= B["gaeam.find"]:
            return False
        n = p.add(NUT, int(B["gaeam.n"]))
        if n <= 0:
            return False
        p.gaeam_found = getattr(p, "gaeam_found", 0) + 1
        p.out.append({"k": "got", "m": f"+개암 {n}", "item": NUT})
        if p.gaeam_found <= 2:
            p.say("덤불 가지 끝 잎자루 속에 동그란 개암이 숨어 있다. 고소하다. 도깨비가 개암 깨무는 소리에 놀라 달아났다는 옛이야기가 있다.", "good")
        return True

    def gaeam_ward(self, p):
        """dokkaebi dk_spawn 에서: 개암을 딱 깨물면 홀리지 못한다."""
        if not p.has(NUT):
            return False
        p.take(NUT)
        p.gaeam_wards = getattr(p, "gaeam_wards", 0) + 1
        if not p.bot:
            p.say("도깨비불이 어른거리자 품속 개암을 \"딱!\" 깨물었다. 깜짝 놀란 불빛이 흩어져 달아난다.", "good")
        return True

    def gaeam_eat(self, p):
        p.gaeam_eaten = getattr(p, "gaeam_eaten", 0) + 1
