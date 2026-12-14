"""쇠뜨기 (육백쉰넷째 장 "쇠뜨기").

- 마을 앞 강 동쪽 둑 축축한 풀밭(sdu_spot)에 쇠뜨기가 무리 지어 난다.
  - 이른 봄(봄 B["sdu.green"]일째 전): 붓 같은 갈색 "뱀밥"이 먼저 올라온다. 뜯으면 "뱀밥" 3개 (데쳐 먹는 봄나물, items food).
  - 그 뒤 봄·여름: 마디마디 푸른 쇠뜨기 줄기가 빽빽하다. 뜯으면 "쇠뜨기" B["sdu.n"]줄기.
  하루 한 번 (sdu_pick).
- 쇠뜨기 줄기는 속이 까끌까끌해 그릇을 닦는 수세미가 된다 (items._use → sdu_scrub):
  토기가 있으면 한 줄기로 박박 문질러 닦는다. 그날(B["sdu.secs"]초) 먹은 것으로 배탈 날 몫이 B["sdu.sick"]배 (items._eat, sdu_sick).
  그 덕에 배탈을 넘기면 sdu_saves.
- 기록: sdu_picks, sdu_scrubs, sdu_saves.
"""
from ..config import B
from ..terrain import CAMP, CYCLE, DAY_LEN, MEADOW, dist, river_x, river_w

SHOOT = "뱀밥"
STEM = "쇠뜨기"


class SoetteugiSystem:
    COMMANDS = {"sdu_pick": ("_cmd_sdu_pick", True)}

    def sdu_spot(self):
        c = getattr(self, "_sdu_cache", None)
        if c is not None:
            return c
        best = None
        for k in range(0, 160, 4):
            for sgn in (1, -1):
                y = CAMP[1] + B["sdu.y"] + sgn * k
                x = river_x(y) + river_w(y) / 2 + 5.0
                if self.cell(x, y) == MEADOW and self.cell(x + 3, y) == MEADOW:
                    best = (round(x, 1), round(float(y), 1))
                    break
            if best:
                break
        self._sdu_cache = best or (round(CAMP[0] - 20, 1), round(CAMP[1] + B["sdu.y"], 1))
        return self._sdu_cache

    def sdu_stage(self):
        """0 없음, 1 뱀밥(이른 봄), 2 푸른 줄기(봄 뒤·여름)."""
        if self.season == "봄":
            return 1 if self.season_day()[0] < B["sdu.green"] else 2
        return 2 if self.season == "여름" else 0

    def _cmd_sdu_pick(self, p, msg):
        st = self.sdu_stage()
        if not st:
            return p.say("쇠뜨기는 봄·여름에 난다. 지금은 누렇게 시들었다.") or True
        x, y = self.sdu_spot()
        if dist(x, y, p.x, p.y) > B["sdu.r"]:
            return p.say("강둑 축축한 풀밭 쇠뜨기 무리로 가자.") or True
        if (self.t % CYCLE) >= DAY_LEN:
            return p.say("어두워서 안 보인다.") or True
        if getattr(p, "sdu_day", None) == self.day_no:
            return p.say("오늘은 뜯을 만큼 뜯었다.") or True
        p.sdu_day = self.day_no
        p.sdu_picks = getattr(p, "sdu_picks", 0) + 1
        if st == 1:
            p.add(SHOOT, 3)
            p.say("붓처럼 생긴 갈색 뱀밥을 톡톡 뜯었다. 마디 껍질을 벗겨 데쳐 먹는 봄나물이다.", "good")
        else:
            n = int(B["sdu.n"])
            p.add(STEM, n)
            p.say(f"마디마디 푸른 쇠뜨기 줄기를 {n}줄기 뜯었다. 만져 보니 까끌까끌하다. 그릇 닦기에 딱이겠다.", "good")
        if p.sdu_picks == 1:
            self.chr_add(f"{p.name}이(가) 강둑에서 쇠뜨기를 뜯었다")
        return True

    def sdu_scrub(self, p):
        if not p.inv.get("토기"):
            return p.say("닦을 토기가 없다.")
        if self.t < getattr(p, "sdu_until", 0.0) - B["sdu.secs"] * 0.5:
            return p.say("토기가 이미 반들반들하다.")
        p.take(STEM, 1)
        p.sdu_until = self.t + B["sdu.secs"]
        p.sdu_scrubs = getattr(p, "sdu_scrubs", 0) + 1
        p.say("쇠뜨기 줄기를 한 줌 쥐고 토기를 박박 문질렀다. 눌어붙은 기름때가 싹 벗겨진다. 깨끗한 그릇에 먹으면 탈이 덜 나겠다.", "good")
        if p.sdu_scrubs == 1:
            self.chr_add(f"{p.name}이(가) 쇠뜨기로 그릇을 닦기 시작했다")

    def sdu_sick(self, p):
        return B["sdu.sick"] if self.t < getattr(p, "sdu_until", 0.0) else 1.0

    def sdu_saved(self, p):
        p.sdu_saves = getattr(p, "sdu_saves", 0) + 1
        p.say("쇠뜨기로 깨끗이 닦은 그릇에 먹은 덕일까, 배가 멀쩡하다.", "info")

    def sdu_view(self, p):
        """[x, y, 철(1 뱀밥·2 줄기), 곁, 오늘 뜯었나, 그릇 닦아 둔 남은 초] — B["sdu.show"]m 안 (닦은 초는 늘)."""
        if p.bot:
            return None
        left = max(0, int(getattr(p, "sdu_until", 0.0) - self.t))
        st = self.sdu_stage()
        x, y = self.sdu_spot()
        d = dist(x, y, p.x, p.y)
        if not st or d > B["sdu.show"]:
            return [None, None, 0, 0, 0, left] if left else None
        return [x, y, st, 1 if d <= B["sdu.r"] else 0, 1 if getattr(p, "sdu_day", None) == self.day_no else 0, left]
