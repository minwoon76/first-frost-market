"""타임캡슐 (사백서른여섯째 장 "타임캡슐").

- **타임캡슐**(Struct, place "capsule": 토기 2 + 한지 1 + 끈 1, 돌괭이): 땅에 묻는 항아리. 초등학교 운동장 구석에 묻었던 그 상자.
- 넣기(cap_put{id, item}): 가방의 물건 하나를 넣는다 (B["cap.max"]개까지). 묻은 사람만.
- 봉하기(cap_seal{id}): 그날의 나를 적어 함께 묻는다 (산 날, 아는 이 수). B["cap.days"]일 뒤에야 열 수 있다.
  묻힌 물건은 도둑·스라소니·죽음에도 안전하다.
- 열기(cap_open{id}): 날이 차면 묻은 사람이 연다 → 물건이 돌아오고, "그때의 나"를 읽으며 기쁨(B["cap.joy"]초)과
  체력 B["cap.heal"]. 묻은 사람이 세상을 떠났으면 누구든 열 수 있다 (물건을 물려받고 이름을 기억한다, cap_others).
- 기록: cap_built, cap_puts, cap_sealed, cap_opened, cap_others.
"""
from ..config import B
from ..entities import Grave
from ..terrain import CYCLE, dist

CAP = "타임캡슐"
PFX = "물건:"
NOPE = ("불씨", "말", "달구지", "매", "가마우지", "송아지", "소", "당나귀", "타임캡슐")


class TaimkaepsulSystem:
    COMMANDS = {"cap_put": ("_cmd_cap_put", True), "cap_seal": ("_cmd_cap_seal", True), "cap_open": ("_cmd_cap_open", True)}

    def cap_built(self, p, name):
        if name != CAP:
            return
        p.cap_built = getattr(p, "cap_built", 0) + 1
        if p.cap_built <= 1 and not p.bot:
            p.say("항아리를 묻을 구덩이를 팠다. 운동장 구석에 묻었던 타임캡슐이 떠오른다. 소중한 것을 넣고 봉하자.", "good")

    def _cap(self, p, msg, reach=True):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != CAP or (reach and dist(s.x, s.y, p.x, p.y) > B["cap.reach"]):
            return None
        return s

    def cap_items(self, s):
        return {k[len(PFX):]: int(n) for k, n in s.inv.items() if k.startswith(PFX)}

    def _cmd_cap_put(self, p, msg):
        s = self._cap(p, msg)
        if not s:
            return p.say("타임캡슐 곁에서 넣는다.")
        if s.owner != p.id:
            return p.say("남이 묻는 타임캡슐이다.")
        if s.inv.get("봉"):
            return p.say("벌써 봉했다. 날이 차야 연다.")
        item = msg.get("item")
        if not item or item in NOPE or not p.inv.get(item):
            return p.say("넣을 물건을 골라야 한다.")
        if sum(self.cap_items(s).values()) >= B["cap.max"]:
            return p.say(f"항아리가 꽉 찼다 ({int(B['cap.max'])}개). 이제 봉하자.")
        p.take(item)
        s.inv[PFX + item] = s.inv.get(PFX + item, 0) + 1
        p.cap_puts = getattr(p, "cap_puts", 0) + 1
        self.structs_changed = True
        p.say(f"{item}을(를) 타임캡슐에 넣었다.", "good")
        return True

    def _cmd_cap_seal(self, p, msg):
        s = self._cap(p, msg)
        if not s or s.owner != p.id:
            return p.say("내 타임캡슐 곁에서 봉한다.")
        if s.inv.get("봉"):
            return p.say("벌써 봉했다.")
        if not self.cap_items(s):
            return p.say("빈 항아리다. 먼저 소중한 것을 넣자.")
        s.inv["봉"] = float(self.day_no + int(B["cap.days"]))
        s.inv["날"] = float(self.day_no)
        s.inv["산 날"] = float(int((self.t - getattr(p, "born", self.t)) // CYCLE) + 1)
        s.inv["아는 이"] = float(len(getattr(p, "known", ())))
        p.cap_sealed = getattr(p, "cap_sealed", 0) + 1
        self.structs_changed = True
        p.say(f"흙을 덮고 꾹꾹 밟았다. {int(B['cap.days'])}일 뒤({int(s.inv['봉'])}일째)의 나에게. 그때까지 살아남자.", "good")
        return True

    def cap_openable(self, p, s):
        if not s.inv.get("봉") or self.day_no < s.inv["봉"]:
            return False
        ow = self.people.get(s.owner)
        return s.owner == p.id or ow is None or not ow.alive

    def _cmd_cap_open(self, p, msg):
        s = self._cap(p, msg)
        if not s:
            return p.say("타임캡슐 곁에서 연다.")
        if not s.inv.get("봉"):
            return p.say("아직 봉하지 않았다.")
        if self.day_no < s.inv["봉"]:
            return p.say(f"아직 이르다. {int(s.inv['봉'])}일째에 열기로 했다 ({int(s.inv['봉'] - self.day_no)}일 남음).")
        if not self.cap_openable(p, s):
            return p.say("남이 묻은 타임캡슐이다. 묻은 사람이 열어야 한다.")
        items = self.cap_items(s)
        got = []
        for k, n in items.items():
            k_in = p.add(k, n)
            if k_in < n:   # 가방이 차면 그 자리에 둔다
                g = Grave.bundle(self.nid(), s.x, s.y, {k: n - k_in})
                self.graves[g.id] = g
                self.graves_changed = True
            got.append(f"{k} {n}")
        day, lived, known = int(s.inv.get("날", 0)), int(s.inv.get("산 날", 1)), int(s.inv.get("아는 이", 0))
        ow = self.people.get(s.owner)
        own = s.owner == p.id
        p.joy = max(getattr(p, "joy", 0.0), B["cap.joy"])
        p.hp = min(100.0, p.hp + B["cap.heal"])
        if own:
            p.cap_opened = getattr(p, "cap_opened", 0) + 1
            now_known = len(getattr(p, "known", ()))
            p.say(f"흙을 걷고 항아리를 열었다. \"{day}일째의 나에게서 — 여기 온 지 {lived}일, 아는 이 {known}명.\" "
                  f"지금은 {now_known}명을 안다. 꺼낸 것: {', '.join(got)}. 코끝이 찡하다.", "good")
        else:
            p.cap_others = getattr(p, "cap_others", 0) + 1
            name = ow.name if ow else "이름 모를 이"
            p.say(f"{name}이(가) {day}일째에 묻은 타임캡슐을 열었다. \"여기 온 지 {lived}일, 아는 이 {known}명.\" "
                  f"먼저 간 이의 소중한 것을 물려받았다: {', '.join(got)}.", "good")
            if ow is not None:
                p.known.add(ow.id)
        self.structs.pop(s.id, None)
        self.structs_changed = True
        return True
