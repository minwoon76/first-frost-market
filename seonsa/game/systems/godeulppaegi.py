"""고들빼기 (칠백마흔여덟째 장 "고들빼기").

- 봄·가을, 풀숲을 뒤지면(gathering → gdb_find) B["gdb.find"] 확률로 뿌리째 "고들빼기"를 캔다 (하루 B["gdb.day"]포기까지).
  그냥 먹으면 소태처럼 써서 얼굴이 찡그려진다 (기쁨이 깎인다, items → gdb_ate).
- 우리기 (gdb_soak): 물 찬 물독 곁(B["gdb.r"]m)에서 고들빼기를 몽땅 담근다 → 물독 짐 "우리는 고들빼기" = 포기, "고들빼기 담근 날" = 그날.
  B["gdb.days"]일 지나면 쓴맛이 빠진다. 건지기 (gdb_take) → "우린 고들빼기". B["gdb.rot"]일 넘기면 물러서 반만 건진다.
- "우린 고들빼기" 4·소금 1·토기 → 고들빼기 김치 (레시피). 쌉싸름한 맛이 입맛을 돋워, 먹으면 그날 배가 B["gdb.hunger"]배로 천천히 꺼진다
  (survival → gdb_hunger).
- 기록: gdb_found, gdb_soaks, gdb_taken, gdb_bitter, gdb_ate.
"""
from ..config import B
from ..terrain import dist

RAW, DONE = "고들빼기", "우린 고들빼기"
SOAK, SOAKDAY, JAR = "우리는 고들빼기", "고들빼기 담근 날", "물독"


class GodeulppaegiSystem:
    COMMANDS = {"gdb_soak": ("_cmd_gdb_soak", True), "gdb_take": ("_cmd_gdb_take", True)}

    def gdb_find(self, p, r):
        """gathering 이 풀숲을 뒤진 뒤 부른다."""
        if p.bot or r.kind != "grass" or self.season not in ("봄", "가을"):
            return False
        if getattr(p, "gdb_day", None) != self.day_no:
            p.gdb_day, p.gdb_n = self.day_no, 0
        if p.gdb_n >= int(B["gdb.day"]) or self.rng.random() >= B["gdb.find"]:
            return False
        if p.add(RAW, 1) <= 0:
            return False
        p.gdb_n += 1
        p.gdb_found = getattr(p, "gdb_found", 0) + 1
        p.out.append({"k": "got", "m": f"+{RAW}", "item": RAW})
        if p.gdb_found <= 2:
            p.say("톱니 같은 잎 밑에 자줏빛 뿌리가 달린 풀이다. 꺾으니 하얀 진이 배어 나온다. 고들빼기다! "
                  "날로는 무척 쓰다. 물독에 며칠 담가 쓴맛을 우려내면 김치를 담근다.", "good")
        return True

    def gdb_ate(self, p, item):
        """items: 날 고들빼기는 쓰다 / 고들빼기 김치는 입맛을 돋운다."""
        if item == RAW:
            p.joy = 0.0
            p.gdb_bitter = getattr(p, "gdb_bitter", 0) + 1
            p.say("으, 써! 혀가 오그라든다. 물독에 우려서 먹을걸.", "warn")
            return
        if item == "고들빼기 김치":
            p.gdb_ate = getattr(p, "gdb_ate", 0) + 1
            p.gdb_meal_day = self.day_no
            p.say("쌉싸름한 맛 끝에 단맛이 돈다. 입맛이 확 살아나 오늘은 든든하겠다.", "good")

    def gdb_hunger(self, p):
        """survival: 고들빼기 김치 먹은 날은 배가 천천히 꺼진다."""
        return B["gdb.hunger"] if getattr(p, "gdb_meal_day", None) == self.day_no else 1.0

    def _gdb_jar(self, p):
        best = None
        for s in self.structs.values():
            if s.kind != JAR:
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if d <= B["gdb.r"] and (best is None or d < best[0]):
                best = (d, s)
        return best[1] if best else None

    def gdb_state(self, s):
        """0 없음, 1 우리는 중, 2 다 우렀다, 3 물렀다."""
        if not s.inv.get(SOAK):
            return 0
        age = self.day_no - int(s.inv.get(SOAKDAY, self.day_no))
        if age > int(B["gdb.rot"]):
            return 3
        return 2 if age >= int(B["gdb.days"]) else 1

    def _cmd_gdb_soak(self, p, msg):
        s = self._gdb_jar(p)
        if s is None:
            return p.say("물독 곁으로 가자.") or True
        if s.inv.get(SOAK):
            return p.say("물독에 벌써 고들빼기를 우리고 있다.") or True
        if s.inv.get("물", 0) < 1:
            return p.say("물독이 비었다. 물부터 길어 채우자.") or True
        n = int(p.inv.get(RAW, 0))
        if n <= 0:
            return p.say("담글 고들빼기가 없다.") or True
        p.take(RAW, n)
        s.inv[SOAK], s.inv[SOAKDAY] = n, self.day_no
        self.structs_changed = True
        p.gdb_soaks = getattr(p, "gdb_soaks", 0) + 1
        p.say(f"고들빼기 {n}포기를 물독에 꾹꾹 눌러 담갔다. {int(B['gdb.days'])}일쯤 우리면 쓴맛이 빠진다. 너무 오래 두면 무른다.", "good")
        return True

    def _cmd_gdb_take(self, p, msg):
        s = self._gdb_jar(p)
        if s is None or not s.inv.get(SOAK):
            return p.say("고들빼기를 우리는 물독 곁으로 가자.") or True
        st = self.gdb_state(s)
        if st == 1:
            return p.say("하나 씹어 보니 아직 쓰다. 조금 더 우리자.") or True
        n = int(s.inv.get(SOAK))
        if st == 3:
            n = max(1, n // 2)
        got = p.add(DONE, n)
        if got <= 0:
            return p.say("가방이 꽉 찼다.") or True
        s.inv.pop(SOAK, None)
        s.inv.pop(SOAKDAY, None)
        self.structs_changed = True
        p.gdb_taken = getattr(p, "gdb_taken", 0) + got
        p.out.append({"k": "got", "m": f"+{DONE} {got}", "item": DONE})
        if st == 3:
            p.say(f"너무 오래 두어 반은 물러 버렸다. 성한 것만 {got}포기 건졌다.", "warn")
        else:
            p.say(f"쓴맛이 쏙 빠진 고들빼기 {got}포기를 건졌다. 소금에 버무리면 김치가 된다.", "good")
        return True

    def gdb_view(self, p):
        """[곁 물독 id, 상태(0~3), 남은 날] — 고들빼기나 우리는 물독이 있을 때."""
        if p.bot:
            return None
        s = self._gdb_jar(p)
        mine = [t for t in self.structs.values() if t.kind == JAR and t.owner == p.id and t.inv.get(SOAK)]
        if not p.has(RAW) and s is None and not mine:
            return None
        if s is None and mine:
            s0 = mine[0]
            return [0, self.gdb_state(s0), max(0, int(B["gdb.days"]) - (self.day_no - int(s0.inv.get(SOAKDAY, self.day_no))))]
        if s is None:
            return [0, 0, 0]
        st = self.gdb_state(s)
        left = max(0, int(B["gdb.days"]) - (self.day_no - int(s.inv.get(SOAKDAY, self.day_no)))) if st else 0
        return [s.id, st, left]
