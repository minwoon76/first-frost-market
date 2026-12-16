"""매화 (육백스물두째 장 "매화").

- 마을에서 B["mae.near"]~B["mae.far"]m 떨어진 숲에 늙은 매화나무가 한 그루 있다 (mae_tree, 캐시: 그 둘레 활엽수 가운데 crc32 가장 작은 것).
- 겨울 끝 B["mae.from"]일째부터 봄 첫 B["mae.until"]일까지 꽃이 핀다 (mae_bloom). 눈 속에 피는 설중매.
  늦겨울 찬바람 속에 꽃을 찾아 나서는 것이 탐매(探梅).
- 매화 구경(mae_look): 꽃 필 때 나무 B["mae.r"]m 안, 해마다 한 번. 고향 생각이 B["mae.ease"] 덜하고 외로움도 던다.
  겨울(눈 속)이면 설중매: 더 깊이 마음에 남는다 (×B["mae.snow"]). 마을에서 올해 처음 찾으면 연대기에 남는다.
- 매화 가지 꺾기(mae_branch): 꽃 필 때 날붙이로 해마다 한 번 → "매화 가지".
- 매화 가지 건네기(mae_give{id}): 곁 아는 이웃에게 → 정 +B["mae.bond"]. "봄을 한 가지 보낸다."
- 기록: mae_looks, mae_snow, mae_year, mae_branch_year, mae_gives.
"""
import zlib

from ..config import B
from ..terrain import CAMP, dist, river_x
from .boksunga import is_peach
from .solbang import is_pine
from .chik import is_chik
from .daenamu import is_daesup
from .darae import is_darae
from .otchil import is_ot
from .daechu import is_daechu

BRANCH = "매화 가지"
BLADES = ("돌날", "돌도끼", "구리 도끼", "쇠도끼")


class MaehwaSystem:
    COMMANDS = {"mae_look": ("_cmd_mae_look", True), "mae_branch": ("_cmd_mae_branch", True),
                "mae_give": ("_cmd_mae_give", True)}

    def mae_tree(self):
        t = getattr(self, "_mae_tree", None)
        if t is None:
            best = None
            for r in self.res.values():
                if r.kind != "tree" or is_pine(r) or is_peach(r) or is_chik(r) or is_daesup(r) or is_darae(r) or is_ot(r) or is_daechu(r):
                    continue
                d = dist(r.x, r.y, CAMP[0], CAMP[1])
                if not (B["mae.near"] <= d <= B["mae.far"]):
                    continue
                if (r.x - river_x(r.y)) * (CAMP[0] - river_x(CAMP[1])) <= 0 or abs(r.x - river_x(r.y)) < 60:   # 강 건너지 않는 마을 쪽 숲 (물가 버드나무는 빼고)
                    continue
                h = zlib.crc32(f"mae:{r.id}".encode())
                if best is None or h < best[0]:
                    best = (h, r)
            r = best[1] if best else None
            t = self._mae_tree = (r.id, round(r.x, 1), round(r.y, 1)) if r else (0, CAMP[0] + B["mae.near"], CAMP[1])
        return t

    def _mae_year(self):
        return ((self.day_no - 1) // 6 + 1) // 4

    def mae_bloom(self):
        k = self.season_day()[0]
        return (self.season == "겨울" and k >= B["mae.from"]) or (self.season == "봄" and k <= B["mae.until"])

    def _mae_near(self, p):
        _, x, y = self.mae_tree()
        return dist(x, y, p.x, p.y) <= B["mae.r"]

    def _cmd_mae_look(self, p, msg):
        if not self._mae_near(p):
            return p.say("매화나무 곁으로 가자.") or True
        if not self.mae_bloom():
            return p.say("매화는 늦겨울 눈 속에 핀다. 지금은 꽃이 없다.") or True
        yr = self._mae_year()
        if getattr(p, "mae_year", None) == yr:
            return p.say("올해 매화는 실컷 봤다. 은은한 향이 아직 코끝에 남았다.") or True
        p.mae_year = yr
        p.mae_looks = getattr(p, "mae_looks", 0) + 1
        snow = self.season == "겨울"
        k = B["mae.snow"] if snow else 1.0
        self._hyang_add(p, -B["mae.ease"] * k)
        self.lonely_ease(p, B["mae.ease"] * k)
        if snow:
            p.mae_snow = getattr(p, "mae_snow", 0) + 1
            p.say("눈 덮인 가지에 하얀 매화가 몇 송이 피었다. 이 추위에도 꽃이 핀다. 봄이 오긴 오는구나. 은은한 향이 찬 공기를 가른다.", "good")
        else:
            p.say("늙은 매화나무에 꽃이 가득하다. 꽃잎이 바람에 눈처럼 날린다. 겨울을 견뎌 냈다.", "good")
        first = getattr(self, "mae_chr_year", None) != yr
        if first:
            self.mae_chr_year = yr
            self.chr_add(f"{p.name}이(가) {'눈 속에 핀 ' if snow else ''}매화를 찾았다. 봄이 온다")
        return True

    def _cmd_mae_branch(self, p, msg):
        if not self._mae_near(p):
            return p.say("매화나무 곁으로 가자.") or True
        if not self.mae_bloom():
            return p.say("꽃이 없을 땐 가지를 꺾어도 소용없다.") or True
        yr = self._mae_year()
        if getattr(p, "mae_branch_year", None) == yr:
            return p.say("올해 가지는 하나만. 늙은 나무를 아끼자.") or True
        if not any(p.has(b) for b in BLADES):
            return p.say("날붙이(돌날·돌도끼)로 가지를 잘라야 나무가 덜 상한다.") or True
        if p.add(BRANCH, 1) <= 0:
            return p.say("가방이 꽉 찼다.") or True
        p.mae_branch_year = yr
        p.out.append({"k": "got", "m": f"+{BRANCH}", "item": BRANCH})
        p.say("꽃망울 많은 잔가지 하나를 조심스레 잘랐다. 누구에게 봄을 보내 볼까.", "good")
        return True

    def _cmd_mae_give(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not p.has(BRANCH):
            return p.say("매화 가지가 없다.") or True
        if not o or o is p or not o.alive or dist(o.x, o.y, p.x, p.y) > B["mae.give_r"]:
            return p.say("건넬 사람 곁으로 가자.") or True
        p.take(BRANCH, 1)
        p.mae_gives = getattr(p, "mae_gives", 0) + 1
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + B["mae.bond"]
            p.say(f"{o.name}에게 매화 가지를 건넸다. \"어머나... 벌써 매화가? 방에 꽂아 둘게요. 봄을 받았네요.\"", "good")
        else:
            o.add(BRANCH, 1)
            self.lonely_ease(o, B["mae.ease"])
            o.say(f"{p.name}이(가) 매화 가지를 건넸다. 봄 냄새가 난다.", "good")
            p.say(f"{o.name}에게 매화 가지를 건넸다.", "good")
        self.lonely_ease(p, B["mae.ease"] / 2)
        return True

    def mae_view(self, p):
        """[나무 id, x, y, 꽃, 곁, 올해 봄, 가지 꺾을 수 있음, 겨울, 건넬 이웃 [[id, 이름]]] — 꽃 필 때 B["mae.show"]m 안."""
        if p.bot or not self.mae_bloom():
            return None
        tid, x, y = self.mae_tree()
        if dist(x, y, p.x, p.y) > B["mae.show"]:
            return None
        yr = self._mae_year()
        near = self._mae_near(p)
        give = []
        if p.has(BRANCH):
            for o in self.people.values():
                if o is not p and o.alive and o.id in p.known and dist(o.x, o.y, p.x, p.y) <= B["mae.give_r"]:
                    give.append([o.id, o.name])
        return [tid, x, y, 1, 1 if near else 0, 1 if getattr(p, "mae_year", None) == yr else 0,
                1 if near and getattr(p, "mae_branch_year", None) != yr and any(p.has(b) for b in BLADES) else 0,
                1 if self.season == "겨울" else 0, give]
