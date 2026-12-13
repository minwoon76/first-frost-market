"""미나리꽝 (육백스무째 장 "미나리꽝").

- 마을 쪽 강둑 얕은 물가(불에서 남쪽 B["mnr.down"]m 아래, 마을 쪽 둑 물 안 1m)에 미나리가 무성하다 (mnr_spot, 캐시).
- 미나리 베기(mnr_cut): 봄·여름, 미나리꽝 B["mnr.r"]m 안, 날붙이(돌날·돌도끼·낫·구리 도끼)로 하루 한 번.
  봄 미나리는 연해서 B["mnr.spring"]단, 여름은 억세서 B["mnr.summer"]단.
  물에 발을 담그니 crc32 로 B["mnr.leech"] 확률 거머리가 붙는다 (체력 −B["mnr.bite"]). 털신·장화 신으면 안 붙는다.
  곁에 아는 이웃이 있으면 같이 베며 이야기한다 (하루 한 번 helped+1, 외로움 덜기).
- 미나리(items)를 먹으면(mnr_ate) 속이 개운하다: B["mnr.secs"]초 동안 황사 기침이 ×B["mnr.dust"] (hwangsa 에서 mnr_dust).
  "미나리는 먼지 낀 목을 씻는다"는 옛말.
- 기록: mnr_cuts, mnr_day(저장), mnr_leech, mnr_until, mnr_eaten.
"""
import zlib

from ..config import B
from ..terrain import CAMP, dist, river_x, river_w

BLADES = ("돌날", "돌도끼", "낫", "구리 도끼", "쇠도끼")
BOOTS = ("털신", "장화")
ITEM = "미나리"


class MinariSystem:
    COMMANDS = {"mnr_cut": ("_cmd_mnr_cut", True)}

    def mnr_spot(self):
        sp = getattr(self, "_mnr_spot", None)
        if sp is None:
            y = CAMP[1] + B["mnr.down"]
            rx = river_x(y)
            side = 1 if CAMP[0] > rx else -1
            sp = self._mnr_spot = (round(rx + side * (river_w(y) / 2 - 1), 1), round(float(y), 1), side)
        return sp

    def mnr_season(self):
        return 2 if self.season == "봄" else 1 if self.season == "여름" else 0

    def _mnr_blade(self, p):
        return next((b for b in BLADES if p.has(b)), None)

    def mnr_can(self, p):
        x, y, _ = self.mnr_spot()
        return (self.mnr_season() > 0 and self.dark < 0.6 and dist(x, y, p.x, p.y) <= B["mnr.r"]
                and getattr(p, "mnr_day", None) != self.day_no and self._mnr_blade(p) is not None)

    def _cmd_mnr_cut(self, p, msg):
        x, y, _ = self.mnr_spot()
        if dist(x, y, p.x, p.y) > B["mnr.r"]:
            return p.say("미나리꽝 물가로 가야 한다.") or True
        if not self.mnr_season():
            return p.say("미나리는 봄·여름에 벤다. 지금은 밑동만 물에 잠겨 있다.") or True
        if self.dark >= 0.6:
            return p.say("어두워서 물속이 안 보인다.") or True
        if getattr(p, "mnr_day", None) == self.day_no:
            return p.say("오늘 벨 만큼은 벴다. 밑동을 남겨야 또 자란다.") or True
        blade = self._mnr_blade(p)
        if not blade:
            return p.say("날붙이(돌날·돌도끼)가 있어야 미나리를 벤다.") or True
        n = int(B["mnr.spring"] if self.mnr_season() == 2 else B["mnr.summer"])
        got = p.add(ITEM, n)
        if got <= 0:
            return p.say("가방이 꽉 찼다.") or True
        p.mnr_day = self.day_no
        p.mnr_cuts = getattr(p, "mnr_cuts", 0) + 1
        p.out.append({"k": "got", "m": f"+{ITEM} {got}", "item": ITEM})
        if self.mnr_season() == 2:
            p.say(f"바짓가랑이를 걷고 물에 들어가 {blade}로 미나리를 쓱쓱 벴다. 연하고 향이 짙다. {got}단.", "good")
        else:
            p.say(f"여름 미나리는 줄기가 억세다. 그래도 향은 그대로다. {got}단을 벴다.", "good")
        if p.mnr_cuts == 1:
            self.chr_add(f"{p.name}이(가) 강가 미나리꽝을 찾았다")
        h = zlib.crc32(f"mnr:{p.id}:{self.day_no}".encode()) % 1000 / 1000.0
        if h < B["mnr.leech"]:
            boot = next((b for b in BOOTS if p.has(b)), None)
            if boot:
                p.say(f"{boot} 위로 거머리가 기어오르다 미끄러졌다. 신 덕을 봤다.")
            else:
                p.hp = max(1.0, p.hp - B["mnr.bite"])
                p.mnr_leech = getattr(p, "mnr_leech", 0) + 1
                p.say("앗, 종아리에 거머리가 붙었다! 떼어 내니 피가 찔끔 난다.", "warn")
        for o in self.people.values():
            if o.id == p.id or not o.bot or not o.alive or o.id not in getattr(p, "known", ()):
                continue
            if dist(o.x, o.y, p.x, p.y) <= B["mnr.r"] * 2:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                self.lonely_ease(p, B["mnr.chat"])
                p.say(f"{o.name}도 옆에서 미나리를 벤다. \"봄 미나리는 보약이래요.\" 물 첨벙이며 이야기꽃이 핀다.", "good")
                break
        return True

    def mnr_ate(self, p, item):
        """items: 미나리를 먹었다."""
        if item != ITEM:
            return
        p.mnr_eaten = getattr(p, "mnr_eaten", 0) + 1
        p.mnr_until = self.t + B["mnr.secs"]
        p.say("아삭, 향긋한 미나리 향이 코끝까지 올라온다. 목이 개운해졌다. 먼지 바람에도 덜 칼칼하겠다.", "good")

    def mnr_dust(self, p):
        """hwangsa: 미나리를 먹은 뒤면 황사 기침이 덜하다."""
        return B["mnr.dust"] if getattr(p, "mnr_until", 0) > self.t else 1.0

    def mnr_view(self, p):
        """[x, y, 곁, 벨 수 있음, 철(2 봄·1 여름·0), 오늘 벴음] — B["mnr.show"]m 안이거나 벤 적 있을 때."""
        if p.bot:
            return None
        x, y, _ = self.mnr_spot()
        d = dist(x, y, p.x, p.y)
        if d > B["mnr.show"] and not getattr(p, "mnr_cuts", 0):
            return None
        return [x, y, 1 if d <= B["mnr.r"] else 0, 1 if self.mnr_can(p) else 0, self.mnr_season(),
                1 if getattr(p, "mnr_day", None) == self.day_no else 0]
