"""시루떡과 고사 (이백마흔여덟째 장 "시루떡").

- 시루(레시피, 진흙 3 + 불): 바닥에 구멍을 숭숭 뚫어 구운 질그릇. 토기 물 위에 얹어 김으로 찐다.
- 팥시루떡(레시피, 가루 2 + 팥 2, 시루·토기·불 → 4): 가루와 팥고물을 켜켜이 안쳐 찐 붉은 떡. 붉은 팥이 잡귀를 쫓는다.
- 고사(명령 gosa{집·창고 id}): 내 집이나 창고 앞에 시루떡 한 시루를 놓고 고사를 지낸다 (시루떡 1 씀, B["gosa.days"]일 동안).
  - 고사 지낸 창고엔 쥐가 B["gosa.mice"]배로만 든다 (grainjar, gosa_mice).
  - 고사떡은 이웃과 나눠 먹는 법: 곁(B["gosa.r"]m) 이웃마다 떡 한 쪽씩 돌아가 배가 B["gosa.feed"] 차고 기뻐한다.
- 기록: siru_made, siru_tteok, gosa_count, gosa_shared, gosa_saves.
"""
from ..config import B
from ..terrain import dist
from .village import struct_role

STEAMER = "시루"
CAKE = "시루떡"


class SirutteokSystem:
    COMMANDS = {"gosa": ("_cmd_gosa", True)}

    def siru_made(self, p, name):
        """crafting 이 만든 뒤 부른다."""
        if name == STEAMER:
            p.siru_made = getattr(p, "siru_made", 0) + 1
            if p.siru_made <= 1:
                p.say("바닥에 구멍을 숭숭 뚫은 시루를 구웠다. 물 끓는 토기 위에 얹으면 김이 올라와 떡이 쪄진다.", "good")
        elif name == CAKE:
            p.siru_tteok = getattr(p, "siru_tteok", 0) + 1
            if p.siru_tteok <= 1:
                p.say("시루 뚜껑을 여니 김이 훅. 팥고물 켜켜이 붉은 시루떡이다. 집이나 창고 앞에 놓고 고사를 지내 볼까.", "good")

    def gosa_active(self, s):
        return s.inv.get("고사", -1) >= self.day_no

    def gosa_mice(self, s):
        """grainjar 쥐 확률 배율."""
        if not self.gosa_active(s):
            return 1.0
        o = self.people.get(s.owner)
        if o:
            o.gosa_saves = getattr(o, "gosa_saves", 0) + 1
        return B["gosa.mice"]

    def _cmd_gosa(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or struct_role(s.kind) not in ("shelter", "store") or dist(s.x, s.y, p.x, p.y) > B["gosa.reach"]:
            return p.say("내 집이나 창고 앞에서 고사를 지낸다.")
        if not self.may_use(p, s):
            return p.say("남의 집이다.")
        if not p.has(CAKE):
            return p.say("시루떡이 없다. 가루와 팥을 시루에 쪄 오자.")
        if self.gosa_active(s):
            return p.say("이 집엔 벌써 고사를 지냈다.")
        p.take(CAKE)
        s.inv["고사"] = self.day_no + int(B["gosa.days"])
        self.structs_changed = True
        p.gosa_count = getattr(p, "gosa_count", 0) + 1
        n = 0
        for o in self.people.values():
            if o is p or not o.alive or not o.present or dist(o.x, o.y, s.x, s.y) > B["gosa.r"]:
                continue
            n += 1
            o.hunger = min(100.0, o.hunger + B["gosa.feed"])
            o.joy = max(getattr(o, "joy", 0.0), B["gosa.joy"])
            o.say(f"{self.label_for(o, p)}네 고사떡이 돌았다. 김이 모락모락, 팥고물이 고소하다.", "good")
        p.gosa_shared = getattr(p, "gosa_shared", 0) + n
        p.joy = max(getattr(p, "joy", 0.0), B["gosa.joy"])
        what = "창고" if struct_role(s.kind) == "store" else "집"
        tail = f" 이웃 {n}명과 고사떡을 나눠 먹었다." if n else " 다음엔 이웃이 곁에 있을 때 지내 떡을 나누자."
        p.say(f"{what} 앞에 시루떡을 시루째 놓고 두 손 모아 고사를 지냈다. {int(B['gosa.days'])}일 동안 쥐도 잡귀도 덜 든다.{tail}", "good")
