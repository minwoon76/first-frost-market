"""당나귀 (팔백한째 장 "당나귀").

- 장날 보부상이 당나귀 한 마리를 끌고 온다 (bobusang SELL "당나귀", 한 번에 한 마리). 사면 가방에 "당나귀"(무게 없음).
- 당나귀는 짐꾼: 기꺼이 짐을 지는 날엔 가방이 B["dnk.cap"]칸 넓어진다 (p.dnk_load, entities.inv_cap).
  말보다 싸고 덜 먹는다: 하루 한 번 마른풀 B["dnk.feed"]개면 된다 (dnk_feed).
- 그런데 고집이 세다 ("당나귀 고집"):
  · 아침마다 B["dnk.stubborn"] 확률로 네 발로 버티고 서서 짐을 안 진다. 열매·마른풀 한 줌으로 달래면(dnk_coax)
    B["dnk.coax"] 확률로 마음을 돌린다. 안 되면 한 줌 더.
  · 여물을 B["dnk.hungry"]일 넘게 못 먹으면 히이잉 끼익끼익 울며 짐을 안 진다 (먹이면 다시 진다).
- 기록: dnk_bought, dnk_feeds, dnk_fed_day, dnk_stub_day, dnk_coaxed, dnk_load.
"""
from ..config import B

DONKEY, HAY = "당나귀", "마른풀"
TREATS = ("열매", "마른풀")


class DangnagwiSystem:
    COMMANDS = {"dnk_feed": ("_cmd_dnk_feed", True), "dnk_coax": ("_cmd_dnk_coax", True)}

    def dnk_bought(self, p):
        """bobusang: 당나귀를 샀다."""
        p.dnk_bought = getattr(p, "dnk_bought", 0) + 1
        p.dnk_fed_day = self.day_no
        p.dnk_stub_day = None
        p.dnk_load = True
        p.say("당나귀 고삐를 받았다. 귀가 길쭉하고 눈이 순하다. 짐을 실으면 가방이 넉넉해진다. 고집은 세다니 조심.", "good")

    def dnk_stubborn(self, p):
        return getattr(p, "dnk_stub_day", None) == self.day_no

    def dnk_hungry(self, p):
        return self.day_no - getattr(p, "dnk_fed_day", self.day_no) > int(B["dnk.hungry"])

    def _dnk_set(self, p):
        p.dnk_load = bool(p.inv.get(DONKEY)) and not self.dnk_stubborn(p) and not self.dnk_hungry(p)

    def _cmd_dnk_feed(self, p, msg):
        if not p.inv.get(DONKEY):
            return p.say("먹일 당나귀가 없다.") or True
        if getattr(p, "dnk_fed_day", None) == self.day_no:
            return p.say("오늘은 벌써 먹였다. 당나귀가 귀를 쫑긋거린다.") or True
        need = int(B["dnk.feed"])
        if p.inv.get(HAY, 0) < need:
            return p.say(f"당나귀 먹일 마른풀 {need}개가 있어야 한다.") or True
        p.take(HAY, need)
        was = self.dnk_hungry(p)
        p.dnk_fed_day = self.day_no
        p.dnk_feeds = getattr(p, "dnk_feeds", 0) + 1
        self._dnk_set(p)
        if was:
            p.say("주린 당나귀가 마른풀을 허겁지겁 먹는다. 히힝, 이제야 짐을 지겠단다.", "good")
        elif self.dnk_stubborn(p):
            p.say("당나귀가 마른풀은 잘도 받아먹는다. 그래도 고집은 그대로다. 한 줌 더 달래 보자.", "info")
        else:
            p.say("당나귀에게 마른풀을 한 아름 줬다. 오물오물 씹으며 꼬리를 살랑인다.", "good")
        return True

    def _cmd_dnk_coax(self, p, msg):
        if not p.inv.get(DONKEY):
            return p.say("달랠 당나귀가 없다.") or True
        if not self.dnk_stubborn(p):
            return p.say("당나귀가 오늘은 고분고분하다.") or True
        treat = next((t for t in TREATS if p.inv.get(t, 0) > 0), None)
        if not treat:
            return p.say("달랠 열매나 마른풀 한 줌이 없다.") or True
        p.take(treat, 1)
        if self.rng.random() < B["dnk.coax"]:
            p.dnk_stub_day = None
            p.dnk_coaxed = getattr(p, "dnk_coaxed", 0) + 1
            self._dnk_set(p)
            if p.dnk_load:
                p.say(f"{treat} 한 줌을 내밀며 목덜미를 쓸어 주니 당나귀가 못 이기는 척 짐을 진다. 휴.", "good")
            else:
                p.say(f"{treat}로 고집은 풀었는데, 배가 고파 짐을 못 지겠단다. 여물부터 먹이자.", "info")
        else:
            p.say(f"{treat} 한 줌을 받아먹고도 꿈쩍도 않는다. 당나귀 고집이란… 한 줌 더 내밀어 보자.", "info")
        return True

    def _step_dangnagwi(self, dt):
        if getattr(self, "_dnk_day", None) == self.day_no or self.tod < 60:
            return
        self._dnk_day = self.day_no
        for p in self.people.values():
            if p.bot or not p.alive or not p.inv.get(DONKEY):
                if getattr(p, "dnk_load", False) and not p.inv.get(DONKEY):
                    p.dnk_load = False
                continue
            if self.dnk_hungry(p):
                p.dnk_load = False
                if p.active:
                    p.say("히이잉— 끼익끼익! 굶은 당나귀가 울어 대며 짐을 안 진다. 마른풀을 먹이자.", "warn")
                continue
            if self.rng.random() < B["dnk.stubborn"]:
                p.dnk_stub_day = self.day_no
                p.dnk_load = False
                if p.active:
                    p.say("당나귀가 아침부터 네 발로 버티고 서서 짐을 안 진다. 당나귀 고집이다. 열매나 마른풀 한 줌으로 달래 보자.", "info")
                continue
            p.dnk_load = True

    def dnk_view(self, p):
        if not p.inv.get(DONKEY):
            return None
        return [1 if getattr(p, "dnk_load", False) else 0, 1 if getattr(p, "dnk_fed_day", None) == self.day_no else 0,
                1 if self.dnk_stubborn(p) else 0, int(B["dnk.feed"])]
