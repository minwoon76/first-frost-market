"""이앓이 (팔백열여덟째 장 "이앓이").

- 단것(SWEETS: 엿·꿀·약과·곶감·식혜·초코바…)을 먹을 때마다 이에 때(p.chi_plaque)가 1 낀다 (items → chi_ate).
  하루를 닦지 않고 넘기면(아침, _step_chitong) 또 1.
- 이 닦기(chi_brush, 하루 한 번): 소금 1(손가락에 묻혀) 또는 버들가지 1(씹어 솔처럼) → 때가 B["chi.brush"] 준다.
- 때가 B["chi.ache"]에 닿으면 **이앓이**(p.chi_ache): 볼이 퉁퉁, 욱신욱신. B["chi.throb"]초마다 쑤셔 고단함 +B["chi.tire"],
  딱딱하거나 단 것을 먹으면 "아야!" (체력 -B["chi.bite"]). 이를 닦아도 가라앉지 않는다.
- 이 뽑기(chi_pull): 실 1을 이에 묶어 문고리(내 집 곁 B["chi.reach"]m)에 걸고 문을 쾅! — 체력 -B["chi.pull"],
  이앓이가 끝나고 때도 사라진다. 뽑은 이는 지붕 위로 던진다 ("까치야 까치야, 헌 이 줄게 새 이 다오"). 기록 chi_lost.
- 기록: chi_brushes, chi_aches, chi_lost.
"""
from ..config import B, RECIPES
from ..terrain import dist

SWEETS = ("엿", "꿀", "약과", "꿀떡", "곶감", "홍시", "식혜", "수정과", "강정", "다식", "매실청", "초코바", "송편", "조청", "약식", "오디청")
HARD = ("호두", "밤", "도토리", "잣", "개암", "엿", "강정")
BRUSH = ("소금", "버들가지")
THREAD = "실"


class ChitongSystem:
    COMMANDS = {"chi_brush": ("_cmd_chi_brush", True), "chi_pull": ("_cmd_chi_pull", True)}

    def chi_ate(self, p, item):
        """items: 먹은 뒤."""
        if p.bot:
            return
        if getattr(p, "chi_ache", False) and (item in HARD or item in SWEETS):
            p.hp -= B["chi.bite"]
            p.say(f"{item}을(를) 깨무는 순간 아야! 썩은 어금니가 찌릿하다. 눈물이 찔끔.", "warn")
        if item in SWEETS:
            self._chi_add(p, 1)

    def _chi_add(self, p, n):
        p.chi_plaque = getattr(p, "chi_plaque", 0) + n
        if not getattr(p, "chi_ache", False) and p.chi_plaque >= int(B["chi.ache"]):
            p.chi_ache = True
            p.chi_aches = getattr(p, "chi_aches", 0) + 1
            p.chi_throb_t = self.t
            p.say("어금니가 욱신욱신… 볼이 퉁퉁 부었다. 이가 썩었다! 실을 문고리에 묶어 뽑는 수밖에.", "warn")

    def _cmd_chi_brush(self, p, msg):
        if getattr(p, "chi_day", None) == self.day_no:
            return p.say("오늘은 이를 닦았다. 반짝반짝.") or True
        tool = next((k for k in BRUSH if p.has(k)), None)
        if not tool:
            return p.say("소금이나 버들가지가 있어야 이를 닦는다.") or True
        p.take(tool, 1)
        p.chi_day = self.day_no
        p.chi_brushes = getattr(p, "chi_brushes", 0) + 1
        p.chi_plaque = max(0, getattr(p, "chi_plaque", 0) - int(B["chi.brush"]))
        if getattr(p, "chi_ache", False):
            p.say("살살 닦았지만 썩은 어금니는 여전히 욱신댄다. 이미 늦었다.", "info")
        elif tool == "소금":
            p.say("손가락에 소금을 묻혀 이를 박박 문질렀다. 짭짤하고 개운하다.", "good")
        else:
            p.say("버들가지 끝을 잘근잘근 씹어 솔처럼 만들어 이를 닦았다. 쌉쌀하고 개운하다.", "good")
        return True

    def _cmd_chi_pull(self, p, msg):
        if not getattr(p, "chi_ache", False):
            return p.say("멀쩡한 이를 뽑을 순 없다.") or True
        home = next((h for h in self.structs.values() if h.owner == p.id and (RECIPES.get(h.kind) or {}).get("home")
                     and dist(h.x, h.y, p.x, p.y) <= B["chi.reach"]), None)
        if home is None:
            return p.say("문고리가 있어야 한다. 내 집 문 앞으로 가자.") or True
        if not p.take(THREAD, 1):
            return p.say("이에 묶을 실이 없다.") or True
        p.hp -= B["chi.pull"]
        p.cause = "이 뽑기"
        p.chi_ache = False
        p.chi_plaque = 0
        p.chi_lost = getattr(p, "chi_lost", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["chi.relief"])
        p.say("실을 어금니에 묶고 문고리에 걸었다. 하나, 둘… 문을 쾅! 이가 툭 빠졌다. 눈물이 쏙 나지만 속이 시원하다. "
              "빠진 이를 지붕 위로 휙— \"까치야 까치야, 헌 이 줄게 새 이 다오.\"", "good")
        if p.hp <= 0:
            self._down(p, "이 뽑기")
        return True

    def _step_chitong(self, dt):
        acc = getattr(self, "_chi_acc", 0.0) + dt
        if acc < 10.0:
            self._chi_acc = acc
            return
        self._chi_acc = 0.0
        new_day = getattr(self, "_chi_daymark", None) != self.day_no
        self._chi_daymark = self.day_no
        for p in self.people.values():
            if p.bot or not p.alive:
                continue
            if new_day and getattr(p, "chi_day", None) != self.day_no - 1 and getattr(p, "chi_plaque", 0) > 0:
                self._chi_add(p, 1)
            if getattr(p, "chi_ache", False) and p.active and self.t - getattr(p, "chi_throb_t", 0) >= B["chi.throb"]:
                p.chi_throb_t = self.t
                self._mom_set(p, self.fatigue_of(p) + B["chi.tire"])   # 몸살 (gwaro.py)
                p.say("어금니가 욱신욱신 쑤신다… 볼을 감싸 쥐었다.", "info")

    def chi_view(self, p):
        return [1 if getattr(p, "chi_ache", False) else 0, getattr(p, "chi_plaque", 0),
                1 if getattr(p, "chi_day", None) == self.day_no else 0, getattr(p, "chi_lost", 0)]
