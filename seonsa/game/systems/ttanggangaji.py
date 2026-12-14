"""땅강아지 (육백쉰여섯째 장 "땅강아지").

- 봄·여름 비 온 뒤(비 오는 동안이나 그친 지 B["tgj.after"]일 안), 작물이 자라는 밭에 땅강아지가 든다:
  밭 inv "땅강아지길" — 흙이 실처럼 들뜬 굴 자국. 1분마다 B["tgj.chance"] (주인이 자거나 자리를 비우면 안 든다).
- 땅강아지는 뿌리를 갉는다: 밭 자람 ×B["tgj.grow"] (farming tgj_grow).
  두더지는 땅강아지를 먹으러 온다: 두더지 들 확률 ×B["tgj.mole"] (dudeoji mole_roll, tgj_mole).
- 잡기 (tgj_catch{id}): 밭 곁 B["tgj.reach"]m, 맨손으로 들뜬 흙을 헤친다. B["tgj.catch"] 확률로 "땅강아지" 하나,
  굴 자국이 사라진다. 놓치면 다시 헤친다.
- 놀이 (tgj_ask): 땅강아지를 손에 쥐고 "너희 논 몇 마지기냐?" 하고 물으면 앞다리를 쫙 벌린다. 웃고 놓아 준다.
  기쁨 B["tgj.joy"]초, 곁(B["tgj.pair"]m) 아는 봇도 웃으며 정이 든다.
- 기록: tgj_caught, tgj_asks, tgj_most.
"""
import zlib

from ..config import B
from ..terrain import CYCLE, dist

MARK = "땅강아지길"
ITEM = "땅강아지"


def _planted(s):
    from .farming import planted
    return planted(s)


class TtanggangajiSystem:
    COMMANDS = {
        "tgj_catch": ("_cmd_tgj_catch", True),
        "tgj_ask": ("_cmd_tgj_ask", True),
    }

    def tgj_wet(self):
        return self.weather in ("rain", "storm") or self.t - getattr(self, "last_rain", -1e9) < B["tgj.after"] * CYCLE

    def tgj_grow(self, s):
        return B["tgj.grow"] if s.inv.get(MARK) else 1.0

    def tgj_mole(self, s):
        return B["tgj.mole"] if s.inv.get(MARK) else 1.0

    def tgj_roll(self, s, step):
        """_step_farming 에서 작물이 자라는 밭마다 부른다."""
        if s.kind != "밭" or s.inv.get(MARK) or s.inv.get("온실") or self.season not in ("봄", "여름"):
            return
        crop, n = _planted(s)
        if not crop or n <= 0 or not self.tgj_wet():
            return
        o = self.people.get(s.owner)
        if o and not o.bot and (not o.active or (o.action or {}).get("kind") == "sleep"):
            return   # 자는 사이·자리 비운 사이엔 들지 않는다 (두더지와 같다)
        if self.rng.random() < B["tgj.chance"] * step / 60.0:
            s.inv[MARK] = 1
            self.structs_changed = True
            if o and o.active and not o.bot:
                o.out.append({"k": "warn", "m": "비 그친 밭 두둑에 흙이 실처럼 들떠 구불구불 길이 났다. 땅강아지다! 뿌리를 갉고, 두더지까지 꼬인다. 손으로 헤쳐 잡자."})

    def _tgj_field(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != "밭" or dist(p.x, p.y, s.x, s.y) > B["tgj.reach"]:
            return None
        return s

    def _cmd_tgj_catch(self, p, msg):
        s = self._tgj_field(p, msg)
        if not s:
            return p.say("땅강아지 길이 난 밭 곁에 서야 한다.") or True
        if not s.inv.get(MARK):
            return p.say("이 밭엔 땅강아지 길이 없다.") or True
        if self.rng.random() >= B["tgj.catch"]:
            p.tgj_miss = getattr(p, "tgj_miss", 0) + 1
            return p.say("들뜬 흙을 헤치자 땅강아지가 앞다리로 흙을 파고 쏙 숨었다. 빠르다! 다시 헤쳐 보자.", "warn") or True
        if p.add(ITEM, 1) <= 0:
            return p.say("가방이 꽉 찼다.") or True
        s.inv.pop(MARK, None)
        self.structs_changed = True
        p.tgj_caught = getattr(p, "tgj_caught", 0) + 1
        msg_ = "손끝에 꿈틀, 잡았다! 삽 같은 앞다리로 손가락 사이를 파고드는 갈색 땅강아지. 간질간질하다. 이제 밭 뿌리는 괜찮겠다."
        o = self.people.get(s.owner)
        if o and o is not p and o.active:
            o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 우리 밭 땅강아지를 잡아 줬다."})
            msg_ += " 이웃 밭을 지켜 주었다."
        p.say(msg_, "good")
        if p.tgj_caught == 1:
            p.say("어릴 때 시골 할머니 댁에서 하던 놀이가 생각난다. 땅강아지를 쥐고 '너희 논 몇 마지기냐?' 물으면 앞다리를 쫙 벌렸지.")
            self.chr_add(f"{p.name}이(가) 밭에서 땅강아지를 잡았다")
        return True

    def _tgj_mate(self, p):
        best = None
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d <= B["tgj.pair"] and (best is None or d < best[0]):
                best = (d, o)
        return best[1] if best else None

    def _cmd_tgj_ask(self, p, msg):
        if p.inv.get(ITEM, 0) <= 0:
            return p.say("손에 쥔 땅강아지가 없다. 비 온 뒤 밭에서 잡자.") or True
        p.inv[ITEM] -= 1
        if p.inv[ITEM] <= 0:
            p.inv.pop(ITEM, None)
        p.tgj_asks = getattr(p, "tgj_asks", 0) + 1
        n = 1 + zlib.crc32(f"tgj:{p.id}:{p.tgj_asks}".encode()) % 5
        p.tgj_most = max(getattr(p, "tgj_most", 0), n)
        p.joy = max(getattr(p, "joy", 0.0), B["tgj.joy"])
        say = {1: "앞다리를 쪼끔 벌린다. 한 마지기! 가난한 집이네, 하하.",
               2: "앞다리를 벌린다. 두 마지기쯤? 그럭저럭 먹고사는 집이구나.",
               3: "앞다리를 꽤 벌린다. 세 마지기! 제법이다.",
               4: "앞다리를 쫙 벌린다. 네 마지기! 부잣집 땅강아지였구나.",
               5: "앞다리를 있는 힘껏 쫙! 열 마지기는 되겠다. 천석꾼 땅강아지다!"}[n]
        p.say(f"\"땅강아지야, 너희 논 몇 마지기냐?\" … {say} 웃으며 밭둑 흙에 놓아 주었다.", "good")
        o = self._tgj_mate(p)
        if o and getattr(o, "tgj_with", None) != (p.id, self.day_no):
            o.tgj_with = (p.id, self.day_no)
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            if hasattr(self, "lonely_ease"):
                self.lonely_ease(o, B["tgj.ease"])
            o.say("하하, 나도 어릴 때 그거 했는데! 우리 동네 땅강아지는 다 부자였지.")
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["tgj.ease"])
        return True

    def tgj_view(self, p):
        """[밭 id, x, y, 곁인가] — B["tgj.show"]m 안 땅강아지 길 난 가장 가까운 밭. 없으면 None."""
        if p.bot:
            return None
        best = None
        for s in self.structs.values():
            if s.kind != "밭" or not s.inv.get(MARK):
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if d <= B["tgj.show"] and (best is None or d < best[0]):
                best = (d, s)
        if not best:
            return None
        s = best[1]
        return [s.id, s.x, s.y, 1 if best[0] <= B["tgj.reach"] else 0]
