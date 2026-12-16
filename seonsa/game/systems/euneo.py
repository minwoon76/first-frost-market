"""은어 (육백스물셋째 장 "은어").

- 마을 위쪽(불에서 북쪽 B["eun.up"]m) 강에 자갈 여울이 있다 (eun_spot, 캐시: 마을 쪽 둑에서 1.5m 뭍).
  여름 낮이면 맑은 여울에 은어 떼가 반짝인다. 은어는 수박 향이 난다.
- 은어 낚기(eun_fish): 여름 낮, 여울 B["eun.r"]m 안, 하루 B["eun.tries"]번.
  · 씨은어가 없으면 맨손·맨 낚시: crc32 로 B["eun.bare"] 확률로 산 은어 한 마리 → "씨은어".
  · 씨은어가 있으면 놀림낚시: 씨은어를 줄에 매어 여울에 풀면, 제 자리를 지키는 은어가 들이받다 바늘에 걸린다.
    B["eun.hit"] 확률로 은어 +1, 지친 씨은어는 갓 잡은 싱싱한 놈과 갈아 끼운다 (eun_swaps).
  · 산 씨은어는 하루를 못 넘긴다: 날이 바뀌면 "은어"가 된다.
- 은어(food): 수박 향이 나는 맑은 물고기. 은어 구이(레시피: 은어 2, 불).
- 기록: eun_caught, eun_seed, eun_swaps, eun_day, eun_n, eun_seed_day.
"""
import zlib

from ..config import B
from ..terrain import CAMP, dist, river_x, river_w

FISH = "은어"
SEED = "씨은어"


class EuneoSystem:
    COMMANDS = {"eun_fish": ("_cmd_eun_fish", True)}

    def eun_spot(self):
        sp = getattr(self, "_eun_spot", None)
        if sp is None:
            y = CAMP[1] - B["eun.up"]
            rx = river_x(y)
            side = 1 if CAMP[0] > rx else -1
            sp = self._eun_spot = (round(rx + side * (river_w(y) / 2 + 1.5), 1), round(float(y), 1), side)
        return sp

    def eun_on(self):
        return self.season == "여름" and self.dark < 0.5

    def _eun_left(self, p):
        return int(B["eun.tries"]) - (getattr(p, "eun_n", 0) if getattr(p, "eun_day", None) == self.day_no else 0)

    def _eun_stale(self, p):
        """산 씨은어는 하루를 못 넘긴다."""
        n = p.inv.get(SEED, 0)
        if n and getattr(p, "eun_seed_day", None) != self.day_no:
            p.take(SEED, n)
            p.add(FISH, n)
            p.say("어제 잡아 둔 씨은어가 힘이 빠져 죽었다. 구워 먹자. 놀림낚시엔 산 놈이 있어야 한다.", "info")

    def _cmd_eun_fish(self, p, msg):
        x, y, _ = self.eun_spot()
        if dist(x, y, p.x, p.y) > B["eun.r"]:
            return p.say("여울로 가야 은어가 있다.") or True
        if not self.eun_on():
            return p.say("은어는 여름 낮에 여울로 올라온다.") or True
        self._eun_stale(p)
        if self._eun_left(p) <= 0:
            return p.say("오늘은 은어가 바위 밑으로 숨었다. 내일 또 오자.") or True
        if getattr(p, "eun_day", None) != self.day_no:
            p.eun_day, p.eun_n = self.day_no, 0
        p.eun_n += 1
        roll = zlib.crc32(f"eun:{p.id}:{self.day_no}:{p.eun_n}".encode()) % 1000 / 1000.0
        if not p.has(SEED):
            if roll < B["eun.bare"]:
                if p.add(SEED, 1) <= 0:
                    return p.say("가방이 꽉 찼다.") or True
                p.eun_seed_day = self.day_no
                p.eun_seed = getattr(p, "eun_seed", 0) + 1
                p.say("돌 틈에 몰린 은어 한 마리를 두 손으로 덥석! 살아서 파닥인다. 이놈을 씨은어 삼아 놀림낚시를 하자.", "good")
            else:
                p.say("은어 떼가 은빛으로 번쩍하더니 쏜살같이 흩어진다. 맨손으론 어림없다.")
            return True
        if roll < B["eun.hit"]:
            if p.add(FISH, 1) <= 0:
                return p.say("가방이 꽉 찼다.") or True
            p.eun_caught = getattr(p, "eun_caught", 0) + 1
            p.eun_swaps = getattr(p, "eun_swaps", 0) + 1
            p.eun_seed_day = self.day_no
            p.out.append({"k": "got", "m": f"+{FISH}", "item": FISH})
            p.say("씨은어를 여울에 풀자 제 자리를 지키던 은어가 쏜살같이 들이받는다. 걸렸다! 지친 씨은어 대신 갓 잡은 싱싱한 놈을 줄에 맨다. 수박 향이 확 난다.", "good")
            if p.eun_caught == 1:
                self.chr_add(f"{p.name}이(가) 여울에서 놀림낚시로 은어를 낚았다")
        else:
            p.say("은어가 씨은어 둘레를 맴돌다 그냥 간다. 다시 풀어 보자.")
        return True

    def eun_view(self, p):
        """[x, y, 곁, 지금 낚을 수 있음, 씨은어 있음, 오늘 남은 번] — 여름, B["eun.show"]m 안."""
        if p.bot or self.season != "여름":
            return None
        x, y, _ = self.eun_spot()
        d = dist(x, y, p.x, p.y)
        if d > B["eun.show"]:
            return None
        near = d <= B["eun.r"]
        left = self._eun_left(p)
        return [x, y, 1 if near else 0, 1 if near and self.eun_on() and left > 0 else 0, 1 if p.has(SEED) else 0, max(0, left)]
