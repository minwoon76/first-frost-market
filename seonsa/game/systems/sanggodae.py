"""상고대 (오백아흔여덟째 장 "상고대").

- 겨울, 바람 없이 맑고 몹시 추운 날 아침(해 뜬 뒤 DAY_LEN×B["rim.until"] 전까지), 물안개가 나뭇가지에 얼어붙어
  온 숲이 하얀 얼음꽃으로 뒤덮인다 — 상고대. 겨울날 B["rim.every"]일에 하루쯤 (crc32(날), 눈보라·비 오는 날은 없음).
  wx "rime" → 모든 나무에 얼음꽃 (render drawRime).
- 상고대 구경 (rim_look, 나무 B["rim.tree"]m 안, 상고대 아침마다 한 번): 숨이 멎게 아름답다. 고향 생각 -B["rim.ease"],
  곁(B["rim.with"]m)의 아는 이웃마다 외로움 덜고 정 +1. 처음 보면 마을 연대기에.
  가지를 툭 치면(rim_shake) 얼음꽃이 반짝이며 우수수 쏟아진다 — 곁의 이웃이 웃는다(하루 한 번, 정 +1), 혼자면 목덜미로 들어가 체온 -B["rim.cold"].
- 기록: rim_seen, rim_day(구경한 날), rim_looks, rim_shakes, rim_shake_day.
"""
import zlib

from ..config import B
from ..terrain import DAY_LEN, CYCLE, dist


class SanggodaeSystem:
    COMMANDS = {"rim_look": ("_cmd_rim_look", True), "rim_shake": ("_cmd_rim_shake", True)}

    def rim_on(self):
        if self.season != "겨울" or self.weather in ("rain", "storm", "snow"):
            return False
        tod = self.t % CYCLE
        if tod >= DAY_LEN * B["rim.until"]:
            return False
        return zlib.crc32(f"rim:{self.day_no}".encode()) % max(1, int(B["rim.every"])) == 0

    def _rim_tree(self, p):
        return bool(self.res_near(p.x, p.y, B["rim.tree"], "tree"))

    def _rim_mates(self, p):
        return [o for o in self.people.values()
                if o is not p and o.bot and o.alive and o.active and o.id in p.known and dist(o.x, o.y, p.x, p.y) <= B["rim.with"]]

    def _cmd_rim_look(self, p, msg):
        if not self.rim_on():
            return p.say("오늘은 상고대가 피지 않았다.") or True
        if not self._rim_tree(p):
            return p.say("나무 곁으로 가야 얼음꽃이 잘 보인다.") or True
        if getattr(p, "rim_day", None) == self.day_no:
            return p.say("눈에 담을 만큼 담았다. 해가 오르면 금세 녹을 것이다.") or True
        p.rim_day = self.day_no
        p.rim_looks = getattr(p, "rim_looks", 0) + 1
        self._hyang_add(p, -B["rim.ease"])
        mates = self._rim_mates(p)
        for o in mates:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            self.lonely_ease(p, B["rim.lonely"])
        line = "가지마다 하얀 얼음꽃이 피었다. 아침 해가 비치자 온 숲이 유리처럼 반짝인다. 입김마저 멈춘 듯 고요하다."
        if mates:
            names = ", ".join(self.label_for(p, o) for o in mates)
            p.say(f"{line} {names}와(과) 말없이 한참을 올려다보았다.", "good")
        else:
            p.say(f"{line} 지하철 창밖으로만 보던 겨울 산이, 지금 내 머리 위에 있다.", "good")
        if p.rim_looks == 1:
            self.chr_add(f"{p.name}이(가) 상고대 핀 겨울 숲을 보았다")
        return True

    def _cmd_rim_shake(self, p, msg):
        if not self.rim_on() or not self._rim_tree(p):
            return p.say("얼음꽃 핀 나무 곁에서 한다.") or True
        if getattr(p, "rim_shake_day", None) == self.day_no:
            return p.say("이미 실컷 털었다.") or True
        p.rim_shake_day = self.day_no
        p.rim_shakes = getattr(p, "rim_shakes", 0) + 1
        p.out.append({"k": "fx", "fx": "spark", "x": p.x, "y": p.y - 1})
        mates = self._rim_mates(p)
        if mates:
            for o in mates:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            o = mates[0]
            p.say(f"가지를 툭 치자 얼음꽃이 반짝반짝 우수수! {self.label_for(p, o)}의 머리에 하얗게 쏟아졌다. 둘이 깔깔 웃었다.", "good")
            o.say("에잇, 차가워! 하하하!")
        else:
            p.warmth = max(0.0, p.warmth - B["rim.cold"])
            p.say("가지를 툭 치자 얼음꽃이 반짝이며 우수수... 목덜미로 쏙 들어갔다. 으으, 차가워!", "warn")
        return True

    def rim_view(self, p):
        """[나무 곁, 구경 가능, 털기 가능] — 상고대 아침에만."""
        if p.bot or not self.rim_on():
            return None
        near = self._rim_tree(p)
        return [1 if near else 0, 1 if (near and getattr(p, "rim_day", None) != self.day_no) else 0,
                1 if (near and getattr(p, "rim_shake_day", None) != self.day_no) else 0]
