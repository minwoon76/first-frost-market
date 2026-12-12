"""연어 (백여든일곱째 장 "연어").

- 가을 B["yeoneo.start"]째 날부터 B["yeoneo.days"]일 동안 바다에서 연어 떼가 강을 거슬러 오른다 (yeoneo_run, wx.yeoneo).
  강물 위로 연어가 펄떡 뛰어오른다 (스냅샷 "yo": 보는 사람 곁 강 위 점들 → drawSalmon).
- 그동안 낚시 입질이 B["yeoneo.bite"]배, 낚으면 B["yeoneo.share"] 확률로 물고기 대신 **연어** (yeoneo_fish).
- 돌창을 들고 강가(B["yeoneo.reach"]m)에서 연어 찌르기(yeoneo_spear, B["yeoneo.time"]초): B["yeoneo.chance"] 확률로 연어.
  낚싯대 없이도 잡지만 물에 손발이 젖어 체온이 B["yeoneo.chill"] 내려간다.
- 연어 떼를 쫓아 곰도 강가에 내려온다: 찌르기 할 때 B["yeoneo.bear"] 확률로 곰이 나타났다는 경고와 함께 할퀸다
  (갑옷이 막는다, beast_hit).
- **훈제 연어**(연어 1 + 장작 1, 불): 오래 두고 먹는 겨울 양식. **구운 연어**(연어 1, 불)는 바로 먹는다.
- 기록: salmon_caught, salmon_speared, salmon_bear.
"""
from ..config import B
from ..terrain import dist, river_x, river_w

SALMON = "연어"


class YeoneoSystem:
    COMMANDS = {
        "yeoneo_spear": ("_cmd_yeoneo_spear", True),
    }

    def yeoneo_run(self):
        if self.season != "가을":
            return False
        d = self.season_day()[0]
        return int(B["yeoneo.start"]) <= d < int(B["yeoneo.start"]) + int(B["yeoneo.days"])

    def yeoneo_bite(self):
        return B["yeoneo.bite"] if self.yeoneo_run() and not self.river_frozen else 1.0

    def yeoneo_fish(self, p):
        """낚시로 물고기를 낚았을 때: 연어 철이면 연어로 바꾼다. 바꿨으면 True."""
        if not self.yeoneo_run() or self.rng.random() >= B["yeoneo.share"]:
            return False
        if p.take("물고기", 1) and p.add(SALMON) > 0:
            p.salmon_caught = getattr(p, "salmon_caught", 0) + 1
            p.out.append({"k": "got", "m": "+연어", "item": SALMON})
            p.say("묵직하다! 낚싯대가 활처럼 휜다. 은빛 비늘에 붉은 살, 바다에서 올라온 연어다!", "good")
            return True
        return False

    def yeoneo_view(self, vx, vy):
        if not self.yeoneo_run() or self.river_frozen or vx is None:
            return []
        out = []
        base = int(vy // 4) * 4
        for k in range(-6, 7):
            y = base + k * 4
            if abs(y - vy) > 26:
                continue
            h = (int(y) * 2654435761) & 0xffff
            x = river_x(y) + ((h / 0xffff) - 0.5) * river_w(y) * 0.7
            out.append([round(x, 1), y, h % 97])
        return out

    def _cmd_yeoneo_spear(self, p, msg):
        if not self.yeoneo_run():
            return p.say("지금은 연어 철이 아니다. 가을에 연어 떼가 강을 거슬러 오른다.")
        if self.river_frozen:
            return p.say("강이 얼었다.")
        if not p.has("돌창"):
            return p.say("돌창이 있어야 물속 연어를 찌른다.")
        if not self.near_river(p.x, p.y, B["yeoneo.reach"]):
            return p.say("강가 얕은 여울로 가자.")
        self._set_action(p, "yeoneo", B["yeoneo.time"], {})

    def _finish_yeoneo(self, p, a):
        p.warmth = max(0.0, p.warmth - B["yeoneo.chill"])
        if self.rng.random() < B["yeoneo.bear"]:
            p.salmon_bear = getattr(p, "salmon_bear", 0) + 1
            self.beast_hit(p, B["yeoneo.bear_dmg"])
            p.hp = max(1.0, p.hp)
            return p.say("커다란 곰이 연어를 쫓아 여울로 내려왔다! 앞발에 할퀴었다. 연어 철 강가엔 곰이 있다.", "danger")
        if self.rng.random() >= B["yeoneo.chance"]:
            return p.say("첨벙! 돌창 끝을 스치고 연어가 튀어 올라 달아났다. 다시!")
        if p.add(SALMON) <= 0:
            return p.say("연어를 찔렀지만 가방이 꽉 찼다. 놓아주었다.", "warn")
        p.salmon_speared = getattr(p, "salmon_speared", 0) + 1
        p.salmon_caught = getattr(p, "salmon_caught", 0) + 1
        p.out.append({"k": "got", "m": "+연어", "item": SALMON})
        p.say("푹! 거슬러 오르던 연어를 돌창으로 꿰었다. 팔뚝만 하다. 훈제하면 겨우내 먹는다.", "good")
