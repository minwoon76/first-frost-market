"""새집 (사백여든째 장 "새집").

- **새집**(Struct, place "birdhouse": 나뭇가지 3 + 끈 1, 돌날): 장대 끝에 동그란 구멍을 낸 작은 나무 상자. 집 곁에 세운다.
- 봄·여름 아침마다 빈 새집엔 B["bh.move"] 확률로 **박새 한 쌍**이 든다.
  - 봄엔 이튿날 알을 B["bh.eggs"]개 낳고, B["bh.hatch"]일 뒤 깨어 새끼가 짹짹, B["bh.fledge"]일 뒤 둥지를 떠난다.
  - 새끼 먹이 주기(bh_feed{id}, 지렁이·조·열매 1): 하루 한 번. 먹인 날이 있으면 떠나는 새끼가 B["bh.fed_bonus"]마리 더 산다.
- 새가 사는 새집 곁(B["bh.r"]m):
  - 모기가 덜 문다 (B["bh.mosq"]배, mosquito → bh_mosq).
  - 주인은 아침(해 뜨고 B["bh.morn"] 안)에 하루 한 번 새소리에 깬다: 기쁨 B["bh.joy"]초.
- 겨울이 오면 새는 떠난다 (봄이면 다시 든다).
- 알람 소리 대신, 박새 소리에 깨는 아침.
- 기록: bh_built, bh_moved, bh_fledged, bh_feeds, bh_songs.
"""
from ..config import B
from ..terrain import DAY_LEN, dist

HOUSE = "새집"
FOODS = ("지렁이", "조", "열매")


class SaejipSystem:
    COMMANDS = {"bh_feed": ("_cmd_bh_feed", True)}

    def bh_built(self, p, name):
        if name != HOUSE:
            return
        p.bh_built = getattr(p, "bh_built", 0) + 1
        if p.bh_built <= 1 and not p.bot:
            p.say("새집을 세웠다. 봄·여름 아침이면 박새가 들지도 모른다. 새가 살면 모기가 덜 꼬인다.", "good")

    def _bh_owner_say(self, s, msg, kind="info", far=60):
        o = self.people.get(s.owner)
        if o and o.active and not o.bot and dist(o.x, o.y, s.x, s.y) <= far:
            o.say(msg, kind)
        return o

    def _cmd_bh_feed(self, p, msg):
        sid = msg.get("id")
        s = self.structs.get(sid) if sid is not None else None
        if s is None:
            c = [s for s in self.structs.values() if s.kind == HOUSE and dist(s.x, s.y, p.x, p.y) <= B["bh.reach"]]
            s = min(c, key=lambda s: dist(s.x, s.y, p.x, p.y)) if c else None
        if not s or s.kind != HOUSE or dist(s.x, s.y, p.x, p.y) > B["bh.reach"]:
            return p.say("새집 곁에서 하자.")
        if not s.inv.get("새끼"):
            return p.say("먹이를 받아먹을 새끼가 없다.")
        if s.inv.get("먹인날") == self.day_no:
            return p.say("오늘은 벌써 먹였다. 어미가 나머지는 물어 온다.")
        f = next((f for f in FOODS if p.inv.get(f)), None)
        if not f:
            return p.say("먹이(지렁이·조·열매)가 없다.")
        p.take(f)
        s.inv["먹인날"], s.inv["먹임"] = self.day_no, 1
        self.structs_changed = True
        p.bh_feeds = getattr(p, "bh_feeds", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["bh.joy"] * 0.5)
        p.say(f"{f}을(를) 잘게 찢어 구멍 앞에 내밀었다. 노란 부리들이 쩍쩍 벌어진다. 짹짹짹!", "good")
        return True

    def bh_mosq(self, p):
        """mosquito: 새가 사는 새집 곁은 모기가 덜 문다."""
        for s in self.structs.values():
            if s.kind == HOUSE and s.inv.get("새") and dist(s.x, s.y, p.x, p.y) <= B["bh.r"]:
                return B["bh.mosq"]
        return 1.0

    def bh_view(self):
        """새집마다 [id, 새 사나, 알, 새끼, 오늘 먹였나] (그림)."""
        return [[s.id, int(s.inv.get("새", 0)), int(s.inv.get("알", 0)), int(s.inv.get("새끼", 0)), 1 if s.inv.get("먹인날") == self.day_no else 0]
                for s in self.structs.values() if s.kind == HOUSE]

    def _bh_day(self, s, day):
        """하루 한 번 (아침): 들기·알·깨기·떠나기."""
        changed = False
        if self.season == "겨울":
            if s.inv.get("새"):
                for k in ("새", "알", "새끼", "알날", "깬날"):
                    s.inv.pop(k, None)
                self._bh_owner_say(s, "찬 바람이 불자 새집의 박새가 따뜻한 데로 떠났다. 봄이면 돌아올 것이다.")
                return True
            return False
        if not s.inv.get("새"):
            if self.rng.random() < B["bh.move"]:
                s.inv["새"] = 1
                o = self._bh_owner_say(s, "박새 한 쌍이 새집을 들락날락한다. 이끼를 물어 나른다. 새 식구가 생겼다!", "good")
                if o:
                    o.bh_moved = getattr(o, "bh_moved", 0) + 1
                return True
            return False
        if self.season == "봄" and not s.inv.get("알") and not s.inv.get("새끼") and s.inv.get("알날") is None:
            s.inv["알"], s.inv["알날"] = int(B["bh.eggs"]), day
            self._bh_owner_say(s, "새집 안에 작은 알이 소복이. 어미가 꼼짝 않고 품고 있다.", "info", 20)
            return True
        if s.inv.get("알") and day - s.inv.get("알날", day) >= B["bh.hatch"]:
            s.inv["새끼"], s.inv["알"], s.inv["깬날"] = s.inv["알"], 0, day
            self._bh_owner_say(s, "새집에서 짹짹짹 소리가 난다. 알이 깼다! 먹이를 물어 주면 튼튼하게 자란다.", "good")
            return True
        if s.inv.get("새끼") and day - s.inv.get("깬날", day) >= B["bh.fledge"]:
            n = int(s.inv["새끼"]) + (int(B["bh.fed_bonus"]) if s.inv.get("먹임") else 0)
            s.inv["새끼"], s.inv["먹임"] = 0, 0
            o = self._bh_owner_say(s, f"새끼 박새 {n}마리가 새집 구멍에서 폴짝 뛰어 날아올랐다. 잘 가, 꼬마들아!", "good")
            if o:
                o.bh_fledged = getattr(o, "bh_fledged", 0) + n
                o.joy = max(getattr(o, "joy", 0.0), B["bh.joy"])
            return True
        return changed

    def _step_saejip(self, dt):
        self._bh_acc = getattr(self, "_bh_acc", 0.0) + dt
        if self._bh_acc < 2.0:
            return
        self._bh_acc = 0.0
        houses = [s for s in self.structs.values() if s.kind == HOUSE]
        if not houses:
            return
        day = self.day_no
        morning = self.tod <= DAY_LEN * B["bh.morn"]
        for s in houses:
            if s.inv.get("본날") != day and (morning or "본날" not in s.inv):
                first = "본날" not in s.inv
                s.inv["본날"] = day
                if not first:
                    self._bh_day(s, day)
                self.structs_changed = True
            if not s.inv.get("새") or not morning:
                continue
            o = self.people.get(s.owner)
            if o and not o.bot and o.alive and o.present and dist(o.x, o.y, s.x, s.y) <= B["bh.r"] and getattr(o, "_bh_song_day", None) != day:
                o._bh_song_day = day
                o.bh_songs = getattr(o, "bh_songs", 0) + 1
                o.joy = max(getattr(o, "joy", 0.0), B["bh.joy"])
                o.say("쯔쯔삐 쯔쯔삐— 새집 박새 소리에 아침이 맑다. 출근 알람보다 백 배 낫다.", "good")
