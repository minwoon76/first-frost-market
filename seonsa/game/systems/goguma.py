"""고구마 (이백일흔여섯째 장 "고구마").

- 바다 건너 왔다는 붉은 덩이뿌리. 장날 보부상이 판다 (bobusang SELL "고구마").
  봄·여름 풀숲 땅을 헤집다 보면 드물게(B["gg.find"]) 누가 흘린 고구마 B["gg.n"]개를 줍기도 한다.
- 고구마는 알이 그대로 씨다 (farming CROPS "고구마"): 봄·여름에만 밭에 묻는다 (덩굴이 뻗어야 한다).
  자라는 데 B["gg.time_mult"]배 걸리고, 캐면 묻은 알의 B["gg.yield"]배. 메마른 땅에서도 잘 든다 (땅심 덜 따짐, B["gg.soil"]만 깎임).
- 날고구마(food "goguma" 1): 달큰하니 그냥도 먹는다.
- 군고구마(레시피, 고구마 2, 불, 2개, food "goguma" 2): 겨울에 먹으면 체온 B["gg.winter_warm"]이 더 오르고,
  곁(B["gg.share_r"]m)에 이웃이 있으면 호호 불며 나눠 먹은 셈으로 둘 다 기쁘다 (gg_shared).
- 기록: gg_found, gg_harvests, gg_raw, gg_roasted, gg_shared.
"""
from ..config import B
from ..terrain import dist

TUBER = "고구마"


class GogumaSystem:
    COMMANDS = {}

    def goguma_find(self, p, r):
        if p.bot or r.kind != "grass" or self.season not in ("봄", "여름") or self.rng.random() >= B["gg.find"]:
            return False
        n = int(B["gg.n"])
        if p.add(TUBER, n) <= 0:
            return False
        p.gg_found = getattr(p, "gg_found", 0) + 1
        p.out.append({"k": "got", "m": f"+고구마 {n}", "item": TUBER})
        if p.gg_found <= 2:
            p.say("풀숲 흙 속에서 껍질이 붉은 덩이가 나왔다. 고구마다! 누가 장에서 사 오다 흘렸나 보다. 봄·여름 밭에 묻으면 덩굴이 뻗으며 불어난다.", "good")
        return True

    def goguma_eat(self, p, roasted):
        """items._eat food "goguma" (1 날것, 2 군고구마)."""
        if not roasted:
            p.gg_raw = getattr(p, "gg_raw", 0) + 1
            return
        p.gg_roasted = getattr(p, "gg_roasted", 0) + 1
        if self.season == "겨울":
            p.warmth = min(100.0, p.warmth + B["gg.winter_warm"])
        mates = [o for o in self.people.values() if o is not p and o.alive and o.present and not o.downed
                 and dist(o.x, o.y, p.x, p.y) <= B["gg.share_r"]]
        if not mates:
            return
        p.gg_shared = getattr(p, "gg_shared", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["gg.joy"])
        for o in mates:
            o.joy = max(getattr(o, "joy", 0.0), B["gg.joy"])
            o.known.add(p.id)
            p.known.add(o.id)
            if not o.bot:
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 군고구마 껍질을 벗겨 반을 뚝 떼어 준다. 노오란 속에서 김이 모락모락. \"앗 뜨거!\""})
        p.say(f"군고구마를 반 갈라 곁의 {len(mates)}명과 호호 불며 나눠 먹었다. 손도 입도 따뜻하다.", "good")

    def goguma_harvest_note(self, p, k):
        p.gg_harvests = getattr(p, "gg_harvests", 0) + 1
        return " 덩굴을 걷고 호미로 흙을 헤치니 붉은 고구마가 줄줄이 딸려 나온다! 몇 개는 다음 봄 씨고구마로 남기자. 모닥불 재에 묻으면 군고구마."
