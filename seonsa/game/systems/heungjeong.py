"""흥정 (오백서른셋째 장 "흥정").

- 장날 보부상(256장) 물건을 제값에 사지 않고 깎아 달랄 수 있다 (hgl_offer{id, item, pct}: pct 는 PCTS 중 하나, 값의 몇 할).
- 보부상은 날마다 물건마다 마음속 밑값(hgl_floor: 값의 B["hgl.low"] ~ B["hgl.high"])이 있다. 이미 그날 사 간 단골이면 B["hgl.regular"] 덜.
  · 부른 값이 밑값 넘으면 그 값에 판다 (아낀 조가비 hgl_saved).
  · 모자라면 얼굴에 드러난다: 많이 모자라면 "펄쩍 뛴다", 조금이면 "고개를 젓는다", 아슬아슬하면 "망설인다".
    그리고 되부른다 (밑값과 제값 사이, counter) → hgl_accept{id, item} 로 그 값에 산다.
  · 같은 물건을 B["hgl.tries"]번 넘게 너무 깎으면 "에잇, 그 값엔 안 판다!" 오늘은 그 물건 흥정 끝 (제값엔 판다).
- 기록: hgl_wins(깎아 산 번), hgl_saved(아낀 조가비), hgl_angry(성낸 번). 오늘 흥정 상태 p.hgl 은 저장 안 함.
"""
import math
import zlib

from ..config import B
from .bobusang import SELL, MONEY

PCTS = (60, 70, 80, 90)


class HeungjeongSystem:
    COMMANDS = {"hgl_offer": ("_cmd_hgl_offer", True), "hgl_accept": ("_cmd_hgl_accept", True)}

    def hgl_floor(self, p, item):
        h = zlib.crc32(f"hgl:{self.day_no}:{item}".encode()) % 1000 / 1000.0
        f = B["hgl.low"] + (B["hgl.high"] - B["hgl.low"]) * h
        if getattr(p, "_hgl_reg", None) == self.day_no:
            f -= B["hgl.regular"]
        return f

    def _hgl_state(self, p):
        st = getattr(p, "hgl", None)
        if not st or st.get("day") != self.day_no:
            st = {"day": self.day_no, "items": {}}
            p.hgl = st
        return st

    def _hgl_buy(self, p, s, item, price, line):
        if s.inv.get(item, 0) <= 0:
            return p.say("보부상 짐에 그 물건이 다 떨어졌다.", "info") or True
        if p.inv.get(MONEY, 0) < price:
            return p.say(f"조가비 {price}개가 없다.", "warn") or True
        if p.add(item, 1) <= 0:
            return p.say("가방이 꽉 찼다.", "warn") or True
        p.take(MONEY, price)
        s.inv[item] -= 1
        s.inv["전대"] = s.inv.get("전대", 0) + price
        self.structs_changed = True
        full = self.bobu_price(item)
        p.bobu_bought = getattr(p, "bobu_bought", 0) + 1
        p.hgl_wins = getattr(p, "hgl_wins", 0) + 1
        p.hgl_saved = getattr(p, "hgl_saved", 0) + max(0, full - price)
        p._hgl_reg = self.day_no
        self._hgl_state(p)["items"].pop(item, None)
        p.say(f"{line} {item}을(를) 조가비 {price}개에 샀다. (제값 {full}개, {full - price}개 아낌)", "good")
        return True

    def _cmd_hgl_offer(self, p, msg):
        s = self._bobu_near(p, msg)
        if not s:
            return True
        item, pct = msg.get("item"), msg.get("pct")
        if item not in SELL or pct not in PCTS:
            return p.say("무얼 얼마에 달라는 건지 모르겠다.", "info") or True
        st = self._hgl_state(p)["items"].setdefault(item, {"tries": 0, "counter": None, "angry": 0})
        if st["angry"]:
            return p.say(f"보부상: \"{item}은(는) 제값 아니면 안 판다니까!\" 단단히 토라졌다.", "warn") or True
        full = self.bobu_price(item)
        offer = max(1, math.ceil(full * pct / 100))
        fl = self.hgl_floor(p, item)
        if pct / 100 >= fl:
            return self._hgl_buy(p, s, item, offer, f"\"{pct // 10}할이면… 에라, 가져가시오!\" 보부상이 껄껄 웃는다.")
        st["tries"] += 1
        if st["tries"] > B["hgl.tries"]:
            st["angry"], st["counter"] = 1, None
            p.hgl_angry = getattr(p, "hgl_angry", 0) + 1
            return p.say(f"보부상: \"에잇, 자꾸 그 값엔 못 팔지! {item}은(는) 오늘 제값만 받겠소.\" 등을 돌린다.", "warn") or True
        gap = fl - pct / 100
        face = "펄쩍 뛰며 손사래를 친다" if gap > 0.2 else "고개를 절레절레 젓는다" if gap > 0.08 else "입맛을 다시며 망설인다"
        counter = max(offer + 1, math.ceil(full * (fl + 1.0) / 2))
        counter = min(counter, full)
        st["counter"] = counter
        p.say(f"조가비 {offer}개를 불렀다. 보부상이 {face}. \"{counter}개는 주셔야지.\"" + self.jpn_hint(p, full, fl), "info")
        return True

    def _cmd_hgl_accept(self, p, msg):
        s = self._bobu_near(p, msg)
        if not s:
            return True
        item = msg.get("item")
        st = self._hgl_state(p)["items"].get(item)
        if not st or not st.get("counter"):
            return p.say("보부상이 되부른 값이 없다.", "info") or True
        return self._hgl_buy(p, s, item, st["counter"], "\"좋소, 그 값에 합시다!\" 손뼉을 마주친다.")

    def hgl_view(self, p):
        """보부상 곁일 때 오늘 흥정 상태 {물건: [되부른 값|0, 토라짐]}."""
        if p.bot or not self.bobu_here():
            return None
        st = getattr(p, "hgl", None)
        if not st or st.get("day") != self.day_no:
            return {}
        return {it: [v.get("counter") or 0, v.get("angry", 0)] for it, v in st["items"].items()}
