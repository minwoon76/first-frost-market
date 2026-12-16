"""들깨와 기름틀 (이백열다섯째 장 "들기름").

- 봄·여름 풀숲을 베다 보면 B["deul.find"] 확률로 들깨 송이를 털어 **들깨** B["deul.n"]줌을 얻는다 (낟알이 그대로 씨).
- 밭에 들깨 심기(farming CROPS "들깨"): 봄·여름에만. B["deul.time_mult"]배 빠르기로 자라 B["deul.yield"]배로 거둔다.
- 기름틀(레시피, place "oilpress", 장작 3 + 돌 2, 돌도끼): 통나무 사이에 들깨를 넣고 돌로 눌러 짠다.
- 기름 짜기(oil_press{id}, FINISH "oil"): 들깨 B["deul.need"]줌을 볶아(곁에 타는 불이 있으면 B["deul.roast"]배 더 나온다) 눌러 **들기름** 1~.
- 등잔에 들기름 붓기: 등잔과 들기름이 있으면 불을 옮길 때 등잔은 남고 들기름만 닳는다 (fire._light_torch → deul_lamp),
  B["tools.lamp_time"] × B["deul.lamp"]초 탄다. 들기름 나물무침(레시피)은 기운이 오래 간다.
- 기록: deul_found, deul_harvests, deul_pressed, deul_oil, deul_lamps.
"""
from ..config import B
from ..terrain import dist

SEED = "들깨"
OIL = "들기름"
PRESS = "기름틀"


class DeulkkaeSystem:
    COMMANDS = {
        "oil_press": ("_cmd_oil_press", True),
    }

    def deul_find(self, p, r):
        if p.bot or r.kind != "grass" or self.season not in ("봄", "여름") or self.rng.random() >= B["deul.find"]:
            return False
        got = p.add(SEED, int(B["deul.n"]))
        if got <= 0:
            return False
        p.deul_found = getattr(p, "deul_found", 0) + 1
        p.out.append({"k": "got", "m": f"+들깨 {got}", "item": SEED})
        if p.deul_found <= 2:
            p.say("풀숲에 깻잎 냄새가 확 난다. 들깨 송이를 털어 자잘한 씨를 받았다. 밭에 뿌리거나 눌러 기름을 짜자.", "good")
        return True

    def deul_built(self, p, name):
        if name == PRESS:
            p.say("통나무 두 짝 사이에 판을 끼우고 누름돌을 얹었다. 들깨를 넣고 꾹 누르면 고소한 기름이 흐른다.", "good")

    def _cmd_oil_press(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != PRESS or dist(p.x, p.y, s.x, s.y) > B["deul.reach"]:
            return p.say("기름틀 곁에 서야 한다.")
        need = int(B["deul.need"])
        if p.inv.get(SEED, 0) < need:
            return p.say(f"들깨가 {need}줌은 있어야 짤 수 있다.")
        self._set_action(p, "oil", B["deul.time"], {"id": s.id})

    def _finish_oil(self, p, a):
        need = int(B["deul.need"])
        if p.inv.get(SEED, 0) < need:
            return
        roasted = bool(self.fire_at(p.x, p.y, 3.0))
        n = max(1, round(B["deul.oil"] * (B["deul.roast"] if roasted else 1.0)))
        got = p.add(OIL, n)
        if got <= 0:
            return p.say("가방이 꽉 찼다.")
        for _ in range(need):
            p.take(SEED)
        p.deul_pressed = getattr(p, "deul_pressed", 0) + 1
        p.deul_oil = getattr(p, "deul_oil", 0) + got
        p.out.append({"k": "got", "m": f"+들기름 {got}", "item": OIL})
        p.say(("곁불에 들깨를 노릇하게 볶아 " if roasted else "") + f"기름틀에 넣고 누름돌을 눌렀다. 고소한 들기름 {got}병이 졸졸 흘렀다."
              + ("" if roasted else " 불 곁에서 볶아 짜면 더 많이 나온다.") + " 등잔에 부으면 오래 탄다.", "good")

    def deul_lamp(self, p):
        """등잔에 들기름을 부어 켠다: 등잔은 남고 기름만 닳는다. 켰으면 True."""
        if not (p.has("등잔") and p.has(OIL)) or p.has("횃불"):
            return False
        p.take(OIL)
        p.torch = B["tools.lamp_time"] * B["deul.lamp"]
        p.deul_lamps = getattr(p, "deul_lamps", 0) + 1
        p.say(f"등잔에 들기름을 붓고 심지에 불을 붙였다. 그을음 없이 맑게 {round(p.torch / 60)}분은 탈 것 같다. 등잔은 다시 쓴다.", "good")
        return True
