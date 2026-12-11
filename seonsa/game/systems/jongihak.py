"""종이학 (사백예순한째 장 "종이학").

- **종이학**(레시피: 한지 1 → 셋): 한지를 네모로 잘라 접은 작은 학. 천 마리를 접으면 소원이 이루어진다던 그 종이학.
- 쓰면(items._use) 내 집 곁(B["crane.reach"]m)에서 가방의 종이학을 모두 처마 밑 유리병에 넣는다 (집 inv "학병").
  · 학병이 B["crane.goal"]마리가 차면 **소원**: 집 곁(B["crane.r"]m) 사람 모두 병이 낫고 체력이 차고 동상이 풀리며
    오래 기쁘다 (B["crane.joy"]초). 학들은 처마 끝에 줄줄이 매달아 날린다 (학병은 비고 crane_wishes 하나).
  · 집 처마에 학병 실이 매달려 보인다 (그림 drawCraneString).
- 앓는 사람에게 건네면(social._give) "빨리 나아" 하고 접은 학: 앓는 시간이 B["crane.heal"]초 줄고 둘 다 기쁘다 (crane_gifts).
- 기록: crane_made, crane_put, crane_wishes, crane_gifts.
"""
from ..config import B
from ..terrain import dist
from .village import struct_role

CRANE, JAR = "종이학", "학병"


class JongihakSystem:
    def crane_made(self, p, name):
        if name != CRANE:
            return
        p.crane_made = getattr(p, "crane_made", 0) + 3
        if p.crane_made <= 3 and not p.bot:
            p.say("한지를 네모로 잘라 접고 또 접어 날개를 폈다. 천 마리를 접으면 소원이 이루어진다던 그 종이학.", "good")

    def _crane_home(self, p):
        best, bd = None, B["crane.reach"]
        for s in self.structs.values():
            if s.owner == p.id and struct_role(s.kind) == "shelter":
                d = dist(s.x, s.y, p.x, p.y)
                if d <= bd:
                    best, bd = s, d
        return best

    def crane_jar(self, p):
        """view: 내 집 학병에 든 학 수 (집이 여럿이면 가장 많은 것)."""
        n = 0
        for s in self.structs.values():
            if s.owner == p.id and struct_role(s.kind) == "shelter":
                n = max(n, int(s.inv.get(JAR, 0)))
        return n

    def crane_use(self, p):
        """items._use: 가방 속 종이학을 집 학병에 모두 넣는다."""
        if not p.has(CRANE):
            return
        home = self._crane_home(p)
        if home is None:
            return p.say("내 집 곁에서 처마 밑 학병에 넣는다.")
        n = p.inv.get(CRANE, 0)
        p.take(CRANE, n)
        home.inv[JAR] = home.inv.get(JAR, 0) + n
        self.structs_changed = True
        p.crane_put = getattr(p, "crane_put", 0) + n
        goal = int(B["crane.goal"])
        if home.inv[JAR] >= goal:
            return self._crane_wish(p, home)
        return p.say(f"종이학 {n}마리를 학병에 넣었다. ({home.inv[JAR]}/{goal}마리) 다 차면 소원이 이루어진다.", "good")

    def _crane_wish(self, p, home):
        home.inv[JAR] = 0
        self.structs_changed = True
        p.crane_wishes = getattr(p, "crane_wishes", 0) + 1
        near = [o for o in self.people.values() if o.alive and o.present and dist(o.x, o.y, home.x, home.y) <= B["crane.r"]]
        for o in near:
            if getattr(o, "ill", ""):
                self.cure(o)
            if getattr(o, "dong", False):
                o.dong, o.dong_heal = False, 0.0
            o.hp = max(o.hp, 100.0)
            o.joy = max(getattr(o, "joy", 0.0), B["crane.joy"])
            if o is not p and not o.bot:
                o.say(f"{p.name}네 처마 끝에서 천 마리 종이학이 바람에 날린다. 아픈 데가 씻은 듯 낫는다.", "good")
            elif o.bot:
                o.bot.chat_maybe("crane", 30)
        self.broadcast(f"{p.name}네 처마 끝에 종이학이 줄줄이 매달려 바람에 날린다. 소원이 이루어졌다!", "good", home.x, home.y, 60)
        return p.say(f"학병이 가득 찼다! {int(B['crane.goal'])}마리 종이학을 실에 꿰어 처마 끝에 날렸다. 소원이 이루어졌다. 아픈 데가 씻은 듯 낫고 마음이 환하다.", "good")

    def crane_gift(self, p, o, item):
        """social._give 끝에서: 앓는 사람에게 건넨 종이학."""
        if item != CRANE:
            return
        if not getattr(o, "ill", ""):
            return
        o.ill_t = max(1.0, getattr(o, "ill_t", 0.0) - B["crane.heal"])
        p.crane_gifts = getattr(p, "crane_gifts", 0) + 1
        for a in (p, o):
            a.joy = max(getattr(a, "joy", 0.0), B["crane.gift_joy"])
        if not o.bot:
            o.say(f"{p.name}이(가) '빨리 나아' 하며 접은 종이학을 건넸다. 앓던 몸이 한결 가볍다.", "good")
        p.say(f"앓는 {o.name}에게 종이학을 건넸다. 빨리 나으라고.", "good")
