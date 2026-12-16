"""올챙이 (오백서른째 장 "올챙이").

- 봄, 강가(물가에서 B["ol.bank"]m 안)에서 빈 토기로 올챙이를 떠 온다 (ol_scoop): B["ol.min"]~B["ol.max"]마리.
  토기는 올챙이 토기가 된다 (가방의 "토기" 하나가 줄고, p.olc 에 날·마리 수). 한 번에 한 토기만.
- 하루 한 번 들여다본다 (ol_look): 날이 갈수록 자란다. 0 올챙이 → 1 뒷다리 → 2 앞다리 → 3 꼬리 짧아진 새끼 개구리.
  단계는 B["ol.days"]일에 걸쳐 고르게 (뜬 날부터 센다). 들여다보면 기쁨 B["ol.joy"]초.
  B["ol.neglect"]일 넘게 안 들여다보면 물이 탁해져 반이 죽는다.
- 다 자라면 놓아준다 (ol_free): 곁(B["ol.r"]m)에 논이 있으면 그 논에 개구리로 (frog.max 까지, 모기 막이), 아니면 강가에.
  토기는 돌려받는다. 처음 놓아주면 기쁨 B["ol.joy"]×2초.
- 기록: olc, ol_scooped, ol_freed, ol_paddy.
"""
from ..config import B
from ..terrain import dist, river_x, river_w

STAGES = ("까만 올챙이", "뒷다리 난 올챙이", "앞다리까지 난 올챙이", "꼬리가 짧아진 새끼 개구리")


class OlchaengiSystem:
    COMMANDS = {"ol_scoop": ("_cmd_ol_scoop", True), "ol_look": ("_cmd_ol_look", True), "ol_free": ("_cmd_ol_free", True)}

    def ol_river_d(self, p):
        return max(0.0, abs(p.x - river_x(p.y)) - river_w(p.y) / 2)

    def ol_bank(self, p):
        """강가 가장 가까운 자리 [x, y, 거리] (뜨러 갈 수 있을 때만)."""
        if p.bot or getattr(p, "olc", None) or self.season != "봄" or p.inv.get("토기", 0) < 1:
            return None
        if getattr(self, "river_frozen", False):
            return None
        return self.ol_bank_pt(p)

    def ol_bank_pt(self, p):
        rx, half = river_x(p.y), river_w(p.y) / 2
        x = rx - half - 1.0 if p.x < rx else rx + half + 1.0
        return [round(x, 1), round(p.y, 1), round(self.ol_river_d(p), 1)]

    def ol_stage(self, p):
        c = getattr(p, "olc", None)
        if not c:
            return -1
        days = max(0.0, B["ol.days"])
        if days <= 0:
            return 3
        return min(3, int((self.day_no - c["day"]) * 3 / days))

    def _cmd_ol_scoop(self, p, msg):
        if getattr(p, "olc", None):
            return p.say("올챙이 토기는 하나면 된다. 이 녀석들부터 키우자.", "info") or True
        if self.season != "봄":
            return p.say("올챙이는 봄 물가에서만 뜰 수 있다.", "info") or True
        if p.inv.get("토기", 0) < 1:
            return p.say("올챙이를 담을 빈 토기가 있어야 한다.", "warn") or True
        if self.ol_river_d(p) > B["ol.bank"] or getattr(self, "river_frozen", False):
            return p.say("물가로 가자. 얕은 물에 까만 올챙이들이 꼬물거린다.", "info") or True
        p.inv["토기"] -= 1
        if p.inv["토기"] <= 0:
            del p.inv["토기"]
        n = self.rng.randint(int(B["ol.min"]), max(int(B["ol.min"]), int(B["ol.max"])))
        p.olc = {"day": self.day_no, "n": n, "look": self.day_no, "seen": 0}
        p.ol_scooped = getattr(p, "ol_scooped", 0) + 1
        p.say(f"토기로 물을 살살 뜨니 까만 올챙이 {n}마리가 꼬리를 흔들며 들어왔다. 하루 한 번 들여다보자.", "good")
        return True

    def ol_can_look(self, p):
        c = getattr(p, "olc", None)
        return bool(c) and c.get("look") != self.day_no

    def _cmd_ol_look(self, p, msg):
        c = getattr(p, "olc", None)
        if not c:
            return p.say("들여다볼 올챙이 토기가 없다.", "info") or True
        if c.get("look") == self.day_no:
            return p.say("오늘은 벌써 들여다봤다. 내일 또 보자.", "info") or True
        lines = []
        if self.day_no - c.get("look", c["day"]) > B["ol.neglect"] and c["n"] > 1:
            dead = c["n"] // 2
            c["n"] -= dead
            lines.append(f"물이 탁해져 {dead}마리가 배를 뒤집고 떠 있다… 물을 갈아 주었다.")
        c["look"] = self.day_no
        st = self.ol_stage(p)
        if st > c.get("seen", 0):
            c["seen"] = st
            lines.append(f"어? {STAGES[st]}! {c['n']}마리가 하루가 다르게 자란다.")
        else:
            lines.append(f"{STAGES[st]} {c['n']}마리가 꼬물꼬물 헤엄친다.")
        if st >= 3:
            lines.append("이제 논이나 물가에 놓아주자.")
        p.joy = max(getattr(p, "joy", 0.0), B["ol.joy"])
        p.say(" ".join(lines), "good")
        return True

    def ol_paddy(self, p):
        best, bd = None, B["ol.r"]
        for s in self.structs.values():
            if s.kind == "논":
                d = dist(s.x, s.y, p.x, p.y)
                if d <= bd:
                    best, bd = s, d
        return best

    def ol_free_where(self, p):
        """0 못 놓음, 1 강가, 2 논."""
        if self.ol_stage(p) < 3:
            return 0
        if self.ol_paddy(p):
            return 2
        return 1 if self.ol_river_d(p) <= B["ol.bank"] else 0

    def _cmd_ol_free(self, p, msg):
        c = getattr(p, "olc", None)
        if not c:
            return p.say("놓아줄 올챙이가 없다.", "info") or True
        if self.ol_stage(p) < 3:
            return p.say("아직 꼬리가 길다. 다리가 다 나면 놓아주자.", "info") or True
        where = self.ol_free_where(p)
        if not where:
            return p.say("논이나 물가로 가서 놓아주자.", "info") or True
        n = c["n"]
        first = not getattr(p, "ol_freed", 0)
        if where == 2:
            s = self.ol_paddy(p)
            s.inv["개구리"] = min(int(B["frog.max"]), s.inv.get("개구리", 0) + n)
            self.structs_changed = True
            p.ol_paddy = getattr(p, "ol_paddy", 0) + n
            line = f"논물에 토기를 기울이자 새끼 개구리 {n}마리가 폴짝폴짝 흩어진다. 올여름 모기는 덜하겠다."
        else:
            line = f"물가에 토기를 기울이자 새끼 개구리 {n}마리가 풀숲으로 폴짝 뛰어든다. 잘 살아라!"
        p.olc = None
        p.inv["토기"] = p.inv.get("토기", 0) + 1
        p.ol_freed = getattr(p, "ol_freed", 0) + n
        p.joy = max(getattr(p, "joy", 0.0), B["ol.joy"] * (2 if first else 1))
        p.say(line, "good")
        return True

    def ol_view(self, p):
        c = getattr(p, "olc", None)
        if not c:
            return None
        st, fw = self.ol_stage(p), self.ol_free_where(p)
        return [st, c["n"], 1 if self.ol_can_look(p) else 0, fw, self.ol_bank_pt(p) if st >= 3 and not fw else None]
