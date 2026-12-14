"""곡우 (칠백스물한째 장 "곡우").

- "곡우에 볍씨 담근다": 봄에 물 찬 물독 곁(B["gwu.r"]m)에서 볍씨를 B["mo.seeds"]줌까지 물에 담근다 (gwu_soak) →
  물독 짐 inv "불린볍씨" = 줌, "불린날" = 담근 날. 봄 B["gwu.day"]일째(곡우)엔 아침에 알려 준다.
- B["gwu.days"]일 지나면 하얀 싹눈이 튼다: 건지면(gwu_take) "싹 튼 볍씨". 너무 오래(B["gwu.rot"]일 넘게) 두면 물이 썩어 버린다.
- 모판에 싹 튼 볍씨를 뿌리면 (monae mo_seed → gwu_seed) 모가 B["gwu.grow"]배 빨리, 고르게 자라
  모가 B["gwu.more"]배 난다 (monae _step_mo → gwu_grow·gwu_more).
- 기록: gwu_soaks, gwu_sprouts(건진 줌), gwu_rotten, gwu_beds.
"""
from ..config import B
from ..terrain import dist

SEED, SPROUTED, JAR = "볍씨", "싹 튼 볍씨", "물독"
SOAK, SOAKDAY, MARK = "불린볍씨", "불린날", "싹틈"


class GoguSystem:
    COMMANDS = {"gwu_soak": ("_cmd_gwu_soak", True), "gwu_take": ("_cmd_gwu_take", True)}

    def _gwu_jar(self, p):
        best = None
        for s in self.structs.values():
            if s.kind != JAR:
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if d <= B["gwu.r"] and (best is None or d < best[0]):
                best = (d, s)
        return best[1] if best else None

    def _step_gogu(self, dt):
        if self.season != "봄" or self.season_day()[0] != int(B["gwu.day"]) or self.dark >= 0.15:
            return
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "_gwu_told", None) == self.day_no:
                continue
            p._gwu_told = self.day_no
            if p.inv.get(SEED):
                p.say("곡우다. 봄비가 촉촉이 곡식을 깨운다. 볍씨를 물독에 담가 싹을 틔워 모판에 뿌리면 모가 빨리, 고르게 자란다.", "info")

    def _cmd_gwu_soak(self, p, msg):
        s = self._gwu_jar(p)
        if s is None:
            return p.say("물독 곁으로 가자.") or True
        if self.season != "봄":
            return p.say("볍씨는 봄에 담근다.") or True
        if s.inv.get(SOAK):
            return p.say("물독에 벌써 볍씨가 불고 있다.") or True
        if s.inv.get("물", 0) < 1:
            return p.say("물독이 비었다. 물부터 길어 채우자.") or True
        n = min(int(p.inv.get(SEED, 0)), int(B["mo.seeds"]))
        if n <= 0:
            return p.say("담글 볍씨가 없다.") or True
        p.take(SEED, n)
        s.inv[SOAK], s.inv[SOAKDAY] = n, self.day_no
        self.structs_changed = True
        p.gwu_soaks = getattr(p, "gwu_soaks", 0) + 1
        p.say(f"볍씨 {n}줌을 물독에 담갔다. 뜨는 쭉정이는 건져 냈다. {int(B['gwu.days'])}일쯤 지나면 하얀 싹눈이 튼다. 너무 오래 두면 썩는다.", "good")
        return True

    def gwu_state(self, s):
        """0 없음, 1 불는 중, 2 싹 틈(건질 때), 3 썩음."""
        if not s.inv.get(SOAK):
            return 0
        age = self.day_no - int(s.inv.get(SOAKDAY, self.day_no))
        if age > int(B["gwu.rot"]):
            return 3
        return 2 if age >= int(B["gwu.days"]) else 1

    def _cmd_gwu_take(self, p, msg):
        s = self._gwu_jar(p)
        if s is None or not s.inv.get(SOAK):
            return p.say("불린 볍씨가 든 물독 곁으로 가자.") or True
        st = self.gwu_state(s)
        if st == 1:
            return p.say("아직 싹눈이 안 텄다. 조금 더 기다리자.") or True
        n = int(s.inv.pop(SOAK))
        s.inv.pop(SOAKDAY, None)
        self.structs_changed = True
        if st == 3:
            p.gwu_rotten = getattr(p, "gwu_rotten", 0) + n
            return p.say("물에서 시큼한 냄새가 난다. 너무 오래 둔 볍씨가 물러 썩었다... 싹이 트면 바로 건져야 했다.", "warn") or True
        got = p.add(SPROUTED, n)
        p.gwu_sprouts = getattr(p, "gwu_sprouts", 0) + got
        p.say(f"볍씨마다 하얀 싹눈이 톡 텄다! 싹 튼 볍씨 {got}줌을 건졌다. 모판에 뿌리자.", "good")
        return True

    def gwu_seed(self, p, s):
        """monae mo_seed: 싹 튼 볍씨가 있으면 먼저 뿌린다. 뿌렸으면 True."""
        n = min(int(p.inv.get(SPROUTED, 0)), int(B["mo.seeds"]))
        if n <= 0:
            return False
        p.take(SPROUTED, n)
        s.inv[SEED] = n
        s.inv["모자람"] = 0
        s.inv[MARK] = 1
        self.structs_changed = True
        p.mo_seeded = getattr(p, "mo_seeded", 0) + 1
        p.gwu_beds = getattr(p, "gwu_beds", 0) + 1
        p.say(f"모판에 싹 튼 볍씨 {n}줌을 고루 뿌렸다. 싹이 먼저 텄으니 모가 빨리, 고르게 올라오겠다.", "good")
        return True

    def gwu_grow(self, s):
        return B["gwu.grow"] if s.inv.get(MARK) else 1.0

    def gwu_more(self, s, n):
        if s.inv.pop(MARK, None):
            return int(round(n * B["gwu.more"]))
        return n

    def gwu_view(self, p):
        """봄에 물독 B["gwu.show"]m 안이면 [물독 x, y, 상태 0~3, 볍씨 있나, 물 있나]."""
        if p.bot or self.season != "봄":
            return None
        best = None
        for s in self.structs.values():
            if s.kind == JAR:
                d = dist(s.x, s.y, p.x, p.y)
                if d <= B["gwu.show"] and (best is None or (self.gwu_state(s) > self.gwu_state(best[1])) or (self.gwu_state(s) == self.gwu_state(best[1]) and d < best[0])):
                    best = (d, s)
        if best is None:
            return None
        s = best[1]
        return [round(s.x, 1), round(s.y, 1), self.gwu_state(s), 1 if p.inv.get(SEED) else 0, 1 if s.inv.get("물", 0) >= 1 else 0]
