"""별똥별 (이백일흔아홉째 장 "별똥별").

- 여름·가을 맑은 밤, 밤마다 B["byeol.chance"] 확률로 별똥별이 쏟아지는 밤이 된다 (_byeol_night = night_index).
  하늘에 금빛 줄이 죽죽 긋는다 (wx.byeol).
- 지붕 밖(열차 칸은 깨진 창 너머로 보인다)에서 하늘을 보며 소원을 빈다 (명령 byeol_wish, 하룻밤 한 번): 기쁘다. 곁(B["byeol.with"]m)에 함께 빈
  이웃이 있으면 서로 이름을 알고 더 기쁘다. 불빛 밖 어둠에서 빌면 호랑이가 무섭다: 불가에서 빌자.
- 소원을 빌 때 그 밤에 아직 안 떨어졌으면 B["byeol.fall"] 확률로 큰 불덩이 하나가 땅에 떨어진다:
  빈 사람에게서 B["byeol.fall_min"]~B["byeol.fall_r"]m 떨어진 뭍에 **별똥돌**(Struct, 주인 없음)이 박힌다. 방향을 알려 준다.
  날이 밝으면 찾아가 줍는다 (명령 byeol_pick{id}, 곁 B["byeol.reach"]m): 아이템 별똥돌 (속에 쇠가 박힌 무거운 돌).
  별똥돌은 보부상이 비싸게 사고, 쇠부리 가마에 사철 대신 넣고 숯으로 지피면 쇠가 B["byeol.iron"]덩이 나온다 (iron.py).
- 기록: byeol_seen, byeol_wishes, byeol_with, byeol_found.
"""
import math

from ..config import B
from ..terrain import CLIFF, WATER, dist, in_wreck

STONE = "별똥돌"
DIRS = ("동", "남동", "남", "남서", "서", "북서", "북", "북동")


class ByeolSystem:
    COMMANDS = {"byeol_wish": ("_cmd_byeol_wish", True), "byeol_pick": ("_cmd_byeol_pick", True)}

    def byeol_on(self):
        return (getattr(self, "_byeol_night", None) == self.night_index and self.dark > 0.6
                and self.weather == "clear" and self.season in ("여름", "가을"))

    def _step_byeol(self, dt):
        if self.dark <= 0.6 or self.weather != "clear" or self.season not in ("여름", "가을"):
            return
        if getattr(self, "_byeol_rolled", None) == self.night_index:
            return
        self._byeol_rolled = self.night_index
        if self.rng.random() >= B["byeol.chance"]:
            return
        self._byeol_night = self.night_index
        for p in self.people.values():
            if p.active and not p.bot:
                p.byeol_seen = getattr(p, "byeol_seen", 0) + 1
                p.say("밤하늘에 금빛 줄이 죽 그어졌다. 또 하나, 또 하나! 별똥별이 쏟아지는 밤이다. 불가에서 하늘을 보며 소원을 빌자.", "good")

    def _cmd_byeol_wish(self, p, msg):
        if not self.byeol_on():
            return p.say("별똥별은 맑은 여름·가을 밤에 쏟아진다.")
        if self.in_shelter(p.x, p.y) and not in_wreck(p.x, p.y):   # 열차 칸은 깨진 창 너머로 하늘이 보인다
            return p.say("지붕 밑에선 하늘이 안 보인다. 밖으로 나가 올려다보자.")
        if getattr(p, "byeol_night", None) == self.night_index:
            return p.say("오늘 밤 소원은 벌써 빌었다.")
        p.byeol_night = self.night_index
        p.byeol_wishes = getattr(p, "byeol_wishes", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["byeol.joy"])
        mates = [o for o in self.people.values() if o is not p and o.alive and o.present and not o.downed
                 and dist(o.x, o.y, p.x, p.y) <= B["byeol.with"] and getattr(o, "byeol_night", None) == self.night_index]
        if mates:
            p.byeol_with = getattr(p, "byeol_with", 0) + 1
            p.joy = max(p.joy, B["byeol.joy"] * 1.5)
            for o in mates:
                o.known.add(p.id)
                p.known.add(o.id)
                o.joy = max(getattr(o, "joy", 0.0), B["byeol.joy"] * 1.5)
                if not o.bot:
                    o.out.append({"k": "good", "m": f"{self.label_for(o, p)}도 곁에서 두 손을 모은다. 같은 별똥별을 보며 빌었다."})
        p.say("별똥별이 꼬리를 그으며 사라지기 전에 두 손을 모아 소원을 빌었다." + (f" 곁의 {len(mates)}명과 함께 빌었다." if mates else ""), "good")
        if getattr(self, "_byeol_fell", None) != self.night_index and self.rng.random() < B["byeol.fall"]:
            self._byeol_fall(p)
        return True

    def _byeol_fall(self, p):
        for _ in range(30):
            ang = self.rng.random() * math.tau
            r = B["byeol.fall_min"] + self.rng.random() * max(0.0, B["byeol.fall_r"] - B["byeol.fall_min"])
            x, y = p.x + math.cos(ang) * r, p.y + math.sin(ang) * r
            if self.cell(x, y) in (WATER, CLIFF) or self.in_shelter(x, y):
                continue
            break
        else:
            return None
        self._byeol_fell = self.night_index
        from ..entities import Struct
        s = Struct(self.nid(), STONE, x, y, None)
        self.structs[s.id] = s
        self.structs_changed = True
        for o in self.people.values():
            if o.active and not o.bot and dist(o.x, o.y, x, y) <= B["byeol.fall_r"] * 2:
                a = math.degrees(math.atan2(y - o.y, x - o.x))
                side = DIRS[int(((a + 22.5) % 360) // 45)]
                o.out.append({"k": "good", "m": f"번쩍! 커다란 불덩이가 하늘을 가르더니 {side}쪽 {round(dist(o.x, o.y, x, y), -1):.0f}m쯤 땅에 쿵 떨어졌다. 날이 밝으면 가 보자.",
                              "snd": "bolt", "x": x, "y": y})
        return s

    def _cmd_byeol_pick(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != STONE or dist(s.x, s.y, p.x, p.y) > B["byeol.reach"]:
            return p.say("별똥돌 곁으로 가자.")
        if p.add(STONE) <= 0:
            return p.say("가방이 꽉 찼다.")
        del self.structs[s.id]
        self.structs_changed = True
        p.byeol_found = getattr(p, "byeol_found", 0) + 1
        return p.say("움푹 팬 구덩이 한가운데 까맣게 그을린 돌. 들어 보니 보기보다 묵직하다. 속에 쇠가 박혀 있다! 별똥돌이다.", "good")

    def byeol_stones(self):
        return [[s.id, round(s.x, 1), round(s.y, 1)] for s in self.structs.values() if s.kind == STONE]
