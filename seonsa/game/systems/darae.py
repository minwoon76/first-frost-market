"""머루와 다래 (이백열여덟째 장 "머루와 다래").

- 활엽수 여덟 그루 중 하나엔 다래·머루 덩굴이 감겨 있다 (그림과 같은 해시: is_darae). 가을에만 열매가 달린다.
  그 나무에서 나무를 하면 B["darae.find"] 확률로 **풋다래** B["darae.n"]알과 **머루** B["meoru.n"]송이를 함께 딴다.
- 풋다래(food "darae_raw")는 딴 날엔 딱딱하고 떫다. 날이 한 번 바뀌면 가방·창고 어디에 있든 말랑한 **다래**로 익는다 (후숙).
  다래(food "darae"): 달고 말랑해 배 B["darae.hunger"]에 기운 B["darae.stamina"], 기쁘다.
- 머루(food "meoru"): 새콤달콤 검붉은 송이. 먹으면 입술이 보랏빛.
- 머루주(레시피, 머루 B["meoru.need"] + 토기): 머루를 으깨 토기에 담가 둔다. 한 사발 들이키면 몸이 후끈해
  B["meoru.warm"]초 동안 추위를 B["meoru.cold"]배로 덜 탄다 (weather_cold → meoru_cold). 석 잔부터는 취한다(tipsy).
- 기록: darae_found, darae_ripened, darae_eaten, darae_sour, meoru_eaten, meoru_made, meoru_drunk.
"""
from ..config import B
from .solbang import js_hash, is_pine
from .chik import is_chik
from .daenamu import is_daesup

RAW = "풋다래"
RIPE = "다래"
GRAPE = "머루"
WINE = "머루주"


def is_darae(r):
    return r.kind == "tree" and int(js_hash(r.id, 53) * 8) == 3 and not is_pine(r) and not is_chik(r) and not is_daesup(r)


class DaraeSystem:
    COMMANDS = {}

    def darae_find(self, p, r):
        """gathering 이 나무를 한 뒤 부른다."""
        if p.bot or not is_darae(r) or self.season != "가을" or self.rng.random() >= B["darae.find"]:
            return False
        n = p.add(RAW, int(B["darae.n"]))
        m = p.add(GRAPE, int(B["meoru.n"]))
        if n <= 0 and m <= 0:
            return False
        p.darae_found = getattr(p, "darae_found", 0) + 1
        if n > 0:
            p.out.append({"k": "got", "m": f"+풋다래 {n}", "item": RAW})
        if m > 0:
            p.out.append({"k": "got", "m": f"+머루 {m}", "item": GRAPE})
        if p.darae_found <= 2:
            p.say("나무를 휘감은 덩굴에 다래와 머루가 주렁주렁하다. 다래는 아직 딱딱하다. 하루 묵히면 말랑하게 익는다.", "good")
        return True

    def darae_raw_eat(self, p):
        p.darae_sour = getattr(p, "darae_sour", 0) + 1
        p.say("풋다래를 깨물었다. 딱딱하고 떫다! 하루만 두면 말랑하고 달게 익는데.", "warn")

    def darae_eat(self, p):
        p.stamina = min(100.0, getattr(p, "stamina", 100.0) + B["darae.stamina"])
        p.joy = max(getattr(p, "joy", 0.0), B["darae.joy"])
        p.darae_eaten = getattr(p, "darae_eaten", 0) + 1

    def meoru_eat(self, p):
        p.joy = max(getattr(p, "joy", 0.0), B["darae.joy"] / 2)
        p.meoru_eaten = getattr(p, "meoru_eaten", 0) + 1

    def meoru_drink(self, p):
        p.meoru_warm_until = self.t + B["meoru.warm"]
        p.meoru_drunk = getattr(p, "meoru_drunk", 0) + 1
        p.say("검붉은 머루주를 한 사발 들이켰다. 새콤하고 달큰한데 속이 후끈하다. 한동안 추위를 덜 탄다.", "good")

    def meoru_cold(self, p):
        return B["meoru.cold"] if self.t < getattr(p, "meoru_warm_until", 0.0) else 1.0

    def meoru_made(self, p, name):
        """_finish_craft 에서 만든 뒤 부른다."""
        if name != WINE:
            return
        p.meoru_made = getattr(p, "meoru_made", 0) + 1
        if p.meoru_made <= 2:
            p.say("머루를 으깨 토기에 담갔다. 검붉은 머루주가 괴었다. 추운 밤 한 사발이면 속이 후끈하다.", "good")

    def _step_darae(self, dt):
        if getattr(self, "_darae_day", None) == self.day_no:
            return
        first = getattr(self, "_darae_day", None) is None
        self._darae_day = self.day_no
        if first:
            return
        for p in self.people.values():
            n = p.inv.get(RAW, 0)
            if not n or not p.alive:
                continue
            p.take(RAW, n)
            p.inv[RIPE] = p.inv.get(RIPE, 0) + n
            p.darae_ripened = getattr(p, "darae_ripened", 0) + n
            if p.present and not p.bot:
                p.say(f"가방 속 풋다래 {n}알이 하룻밤 새 말랑말랑 익었다. 달큰한 냄새가 난다.", "good")
        for s in self.structs.values():
            n = s.inv.get(RAW, 0) if isinstance(s.inv, dict) else 0
            if n:
                del s.inv[RAW]
                s.inv[RIPE] = s.inv.get(RIPE, 0) + n
                self.structs_changed = True
