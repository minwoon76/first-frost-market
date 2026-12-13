"""얼음골 (육백열셋째 장 "얼음골").

- 마을에서 가장 가까운 너덜(바위 비탈, 불에서 B["eol.near"]~B["eol.far"]m, ROCK 칸 가장 빽빽한 곳)의 들머리가 얼음골이다 (eol_spot, 캐시).
  돌 틈에서 사철 바람이 나온다: **여름엔 찬 바람, 겨울엔 훈훈한 바람.**
- 처음 B["eol.see"]m 안에 들면 알아본다 (eol_found, 마을 처음이면 마을 이야기).
- 여름: 얼음골 B["eol.r"]m 안은 땡볕 더위가 ×B["eol.cool"] 로만 쌓인다 (heat_k, eol_heat). 불볕더위 날 피서 자리.
  한낮 돌 틈 얼음 떼기(eol_ice): 여름 하루 한 번 "얼음덩이" 하나 (돌도끼·돌괭이·돌날 중 하나). 이웃에게 주면 반긴다.
- 겨울: 얼음골 B["eol.r"]m 안은 추위가 ×B["eol.warm"] (weather_cold, eol_cold). 눈보라 날 숨 돌릴 자리.
- 쉬기(eol_rest): 여름·겨울 하루 한 번, 피로 −B["eol.rest"], 여름이면 더위 0.
- 기록: eol_found, eol_ices, eol_rests, eol_day, eol_rest_day.
"""
from ..config import B
from ..terrain import CAMP, ROCK, dist

TOOLS = ("돌도끼", "돌괭이", "돌날")
ICE = "얼음덩이"


class EolgolSystem:
    COMMANDS = {"eol_ice": ("_cmd_eol_ice", True), "eol_rest": ("_cmd_eol_rest", True)}

    def eol_spot(self):
        s = getattr(self, "_eol_cache", None)
        if s:
            return s
        near, far = B["eol.near"], B["eol.far"]
        best = None
        for gx in range(int(CAMP[0] - far), int(CAMP[0] + far), 8):
            for gy in range(int(CAMP[1] - far), int(CAMP[1] + far), 8):
                d = dist(gx, gy, CAMP[0], CAMP[1])
                if d < near or d > far:
                    continue
                n = sum(1 for dx in range(-4, 5) for dy in range(-4, 5) if self.cell(gx + dx * 2, gy + dy * 2) == ROCK)
                if n >= 70 and (best is None or d < best[0]):
                    best = (d, gx, gy)
        if best is None:
            self._eol_cache = (CAMP[0], CAMP[1] + near)
            return self._eol_cache
        _, x, y = best
        ux, uy = (CAMP[0] - x) / best[0], (CAMP[1] - y) / best[0]
        for _ in range(40):   # 너덜 들머리: 마을 쪽으로 바위가 끝나는 곳
            if self.cell(x + ux, y + uy) != ROCK:
                break
            x, y = x + ux, y + uy
        self._eol_cache = (round(x, 1), round(y, 1))
        return self._eol_cache

    def _eol_d(self, p):
        x, y = self.eol_spot()
        return dist(x, y, p.x, p.y)

    def eol_mode(self):
        """1 여름(찬 바람), 2 겨울(훈훈한 바람), 0 봄·가을."""
        return 1 if self.season == "여름" else 2 if self.season == "겨울" else 0

    def eol_heat(self, p):
        return B["eol.cool"] if self.season == "여름" and self._eol_d(p) <= B["eol.r"] else 1.0

    def eol_cold(self, p):
        return B["eol.warm"] if self.season == "겨울" and self._eol_d(p) <= B["eol.r"] else 1.0

    def _step_eolgol(self, dt):
        self._eol_acc = getattr(self, "_eol_acc", 0.0) + dt
        if self._eol_acc < 3.0:
            return
        self._eol_acc = 0.0
        for p in self.people.values():
            if p.bot or not p.alive or not p.present or getattr(p, "eol_found", 0):
                continue
            if self._eol_d(p) > B["eol.see"]:
                continue
            p.eol_found = 1
            m = self.eol_mode()
            feel = ("돌 틈에서 서늘한 바람이 훅 끼친다. 한여름인데 소름이 돋는다!" if m == 1
                    else "돌 틈에서 훈훈한 바람이 나온다. 한겨울인데 바위에 서리가 안 앉았다!" if m == 2
                    else "돌 틈에서 바람이 솔솔 새어 나온다.")
            p.say(f"너덜 들머리에 얼음골이 있다. {feel} 여름엔 차고 겨울엔 따뜻하다던 그 골짜기다.", "good")
            if not getattr(self, "_eol_told", False) and not any(
                    getattr(o, "eol_found", 0) for o in self.people.values() if o is not p and not o.bot):
                self.chr_add(f"{p.name}이(가) 여름엔 차고 겨울엔 따뜻한 얼음골을 찾았다")
            self._eol_told = True

    def _cmd_eol_ice(self, p, msg):
        if self._eol_d(p) > B["eol.r"]:
            return p.say("얼음골 돌 틈으로 가자.") or True
        if self.season != "여름":
            return p.say("돌 틈 얼음은 한여름에만 언다. (얼음골은 거꾸로다)") or True
        if getattr(p, "eol_day", None) == self.day_no:
            return p.say("오늘 얼음은 이미 떼었다. 돌 틈이 다시 얼기를 기다리자.") or True
        if not any(p.has(t) for t in TOOLS):
            return p.say("얼음을 떼려면 돌도끼나 돌괭이, 돌날이 있어야 한다.") or True
        if p.add(ICE) <= 0:
            return p.say("가방이 꽉 찼다.") or True
        p.eol_day = self.day_no
        p.eol_ices = getattr(p, "eol_ices", 0) + 1
        p.heat = 0.0
        p.out.append({"k": "got", "m": "+" + ICE, "item": ICE})
        p.say("돌 틈에 손을 넣으니 얼음이 붙어 있다! 톡톡 쪼아 한 덩이를 떼었다. 한여름 얼음이다.", "good")
        return True

    def _cmd_eol_rest(self, p, msg):
        if self._eol_d(p) > B["eol.r"]:
            return p.say("얼음골 돌 틈으로 가자.") or True
        m = self.eol_mode()
        if m == 0:
            return p.say("봄·가을엔 그냥 바위 비탈이다. 한여름이나 한겨울에 오자.") or True
        if getattr(p, "eol_rest_day", None) == self.day_no:
            return p.say("오늘은 여기서 충분히 쉬었다.") or True
        p.eol_rest_day = self.day_no
        p.eol_rests = getattr(p, "eol_rests", 0) + 1
        p.fatigue = max(0.0, getattr(p, "fatigue", 0.0) - B["eol.rest"])
        if m == 1:
            p.heat = 0.0
            p.say("돌 틈 바람에 등을 대고 앉았다. 땀이 싹 식는다. 바깥 땡볕이 거짓말 같다.", "good")
        else:
            p.warmth = min(100.0, getattr(p, "warmth", 100.0) + B["eol.warmth"])
            p.say("돌 틈 훈김에 언 손을 녹였다. 칼바람 속에서 여기만 봄 같다.", "good")
        return True

    def eol_view(self, p):
        """[x, y, 찾음, 곁(eol.r 안), 얼음 뗄 수 있음, 철(1 여름·2 겨울·0), 쉴 수 있음] — eol.show 안이거나 찾았을 때."""
        if p.bot:
            return None
        x, y = self.eol_spot()
        d = dist(x, y, p.x, p.y)
        found = getattr(p, "eol_found", 0)
        if d > B["eol.show"] and not found:
            return None
        if found and d > B["eol.show"]:
            return [x, y, 1, 0, 0, self.eol_mode(), 0]
        near = d <= B["eol.r"]
        m = self.eol_mode()
        can_ice = 1 if near and m == 1 and getattr(p, "eol_day", None) != self.day_no and any(p.has(t) for t in TOOLS) else 0
        can_rest = 1 if near and m and getattr(p, "eol_rest_day", None) != self.day_no else 0
        return [x, y, 1 if found else 0, 1 if near else 0, can_ice, m, can_rest]
