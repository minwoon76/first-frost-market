"""입춘첩 (이백쉰둘째 장 "입춘").

- 입춘 무렵(겨울 마지막 날부터 봄 B["ipchun.days"]일째까지) 내 집 대문 기둥에 입춘첩을 붙인다
  (명령 ipchun_post{집 id}): 한지 1을 쓰고, 먹과 붓(황모붓도 된다)이 있어야 한다. "입춘대길 건양다경".
- 집 inv "입춘" = 그해 번호 (봄에 시작하는 한 해: 겨울 끝날에 붙이면 다가올 해).
- 입춘첩 붙인 해, 그 집에서 자면 기운이 B["ipchun.sleep"]배로 차오른다 (sleep, ipchun_rest).
- 기록: ipchun_posts, ipchun_year, ipchun_nights(입춘첩 집에서 잔 밤 몫).
"""
from ..config import B
from ..terrain import dist
from .village import struct_role

MARK = "입춘"


class IpchunSystem:
    COMMANDS = {"ipchun_post": ("_cmd_ipchun_post", True)}

    def ipchun_open(self):
        sd = int(B["time.season_days"])
        if self.season == "겨울":
            return self.season_day()[0] >= sd
        return self.season == "봄" and self.season_day()[0] <= int(B["ipchun.days"])

    def ipchun_year(self):
        """붙이는 해: 겨울 끝날엔 다가올 해."""
        return self.daechu_year() + (1 if self.season == "겨울" else 0)

    def ipchun_rest(self, p, sh):
        """sleep 이 부른다."""
        if not sh or sh.inv.get(MARK, -1) != self.daechu_year():
            return 1.0
        p.ipchun_nights = getattr(p, "ipchun_nights", 0.0) + 0.001
        return B["ipchun.sleep"]

    def _cmd_ipchun_post(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or struct_role(s.kind) != "shelter" or dist(s.x, s.y, p.x, p.y) > B["ipchun.reach"]:
            return p.say("내 집 대문 곁에서 붙인다.")
        if not self.may_use(p, s):
            return p.say("남의 집이다.")
        if not self.ipchun_open():
            return p.say(f"입춘첩은 입춘 무렵(겨울 끝날부터 봄 {int(B['ipchun.days'])}일째까지) 붙인다.")
        if not p.has("한지") or not p.has("먹") or not (p.has("붓") or p.has("황모붓")):
            return p.say("한지 한 장과 먹, 붓이 있어야 입춘첩을 쓴다.")
        y = self.ipchun_year()
        if s.inv.get(MARK, -1) == y:
            return p.say("올해 입춘첩은 벌써 붙였다.")
        p.take("한지")
        s.inv[MARK] = y
        self.structs_changed = True
        p.ipchun_posts = getattr(p, "ipchun_posts", 0) + 1
        p.ipchun_year = y
        p.joy = max(getattr(p, "joy", 0.0), B["ipchun.joy"])
        brush = "황모붓" if p.has("황모붓") else "붓"
        p.say(f"{brush}에 먹을 듬뿍 찍어 '입춘대길 건양다경'을 써서 대문 기둥에 붙였다. 올 한 해 이 집에서 자면 기운이 {B['ipchun.sleep']:.2g}배로 차오른다.", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}네 대문에 입춘첩이 붙었다. 입춘대길!", s.x, s.y)
