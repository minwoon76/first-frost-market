"""찜질방 (사백열셋째 장 "찜질방").

- 발명(invent): 찜질방(돌 12 + 진흙 6 + 장작 6, 돌도끼; Struct "찜질방", place "sauna"):
  돌을 둥글게 쌓고 진흙을 두껍게 발라 숯가마처럼 만든 방. 동네 찜질방의 그 황토방.
- 불 지피기(sauna_fire{id}): 곁(B["sauna.reach"]m)에서 장작 B["sauna.wood"]개 → 열(inv "열", 초)이 B["sauna.heat"] 오른다 (B["sauna.max"]까지).
  열은 초마다 1씩 식는다. 열이 있는 동안 굴뚝에서 김이 오른다.
- 열이 있는 찜질방 안(B["sauna.r"]m)에 있으면:
  · 몸이 불 곁처럼 데워지고 (survival 불 다음 elif, sauna_warm_at),
  · 배가 너무 고프지 않으면(배 > 20) 체력이 초마다 B["sauna.heal"]씩 더 돈다,
  · 동상이 B["sauna.dong"]배 빨리 풀린다 (dongsang._dong_ease),
  · 둘 넘게 함께 있으면 기쁘다 (양머리 수건 쓰고 수다).
- 기록: sauna_built, sauna_fires, sauna_secs(찜질한 초), sauna_mates(함께 찜질한 수).
"""
from ..config import B
from ..terrain import dist

SAUNA = "찜질방"


class JjimjilSystem:
    COMMANDS = {"sauna_fire": ("_cmd_sauna_fire", True)}

    def sauna_built(self, p, name):
        if name != SAUNA:
            return
        p.sauna_built = getattr(p, "sauna_built", 0) + 1
        if p.sauna_built <= 1 and not p.bot:
            p.say("돌을 둥글게 쌓고 진흙을 두껍게 발랐다. 동네 찜질방 황토방이다! 장작을 때 데우면 몸이 풀리고 상처도 빨리 아문다.", "good")

    def _cmd_sauna_fire(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != SAUNA or dist(s.x, s.y, p.x, p.y) > B["sauna.reach"]:
            return p.say("찜질방 곁에서 불을 지핀다.")
        n = int(B["sauna.wood"])
        if p.inv.get("장작", 0) < n:
            return p.say(f"찜질방을 데우려면 장작 {n}개가 있어야 한다.")
        if s.inv.get("열", 0) >= B["sauna.max"] - 1:
            return p.say("찜질방이 벌써 후끈하다.")
        p.take("장작", n)
        s.inv["열"] = round(min(B["sauna.max"], s.inv.get("열", 0) + B["sauna.heat"]), 1)
        self.structs_changed = True
        p.sauna_fires = getattr(p, "sauna_fires", 0) + 1
        p.say(f"아궁이에 장작 {n}개를 넣었다. 진흙 벽이 후끈 달아오른다 (열 {int(s.inv['열'] // 60)}분).", "good")
        return True

    def sauna_warm_at(self, x, y):
        for s in self.structs.values():
            if s.kind == SAUNA and s.inv.get("열", 0) > 0 and dist(x, y, s.x, s.y) <= B["sauna.r"]:
                return s
        return None

    def sauna_dong(self, p):
        """dongsang: 동상 풀리는 배율."""
        return B["sauna.dong"] if self.sauna_warm_at(p.x, p.y) else 1.0

    def _step_jjimjil(self, dt):
        saunas = [s for s in self.structs.values() if s.kind == SAUNA and s.inv.get("열", 0) > 0]
        if not saunas:
            return
        for s in saunas:
            left = s.inv["열"] - dt
            if left <= 0:
                del s.inv["열"]
                self.structs_changed = True
            else:
                s.inv["열"] = left
            inside = [p for p in self.people.values() if p.alive and p.present and not p.downed and dist(p.x, p.y, s.x, s.y) <= B["sauna.r"]]
            for p in inside:
                p.sauna_secs = getattr(p, "sauna_secs", 0.0) + dt
                if p.hunger > 20 and p.hp < 100:
                    p.hp = min(100.0, p.hp + B["sauna.heal"] * dt)
                if len(inside) >= 2:
                    p.joy = max(getattr(p, "joy", 0.0), B["sauna.joy"])
                    if not getattr(p, "_sauna_mate_t", None) or self.t - p._sauna_mate_t > 300:
                        p._sauna_mate_t = self.t
                        p.sauna_mates = getattr(p, "sauna_mates", 0) + 1
                        if not p.bot:
                            p.say("수건을 양머리로 말아 쓰고 이웃과 나란히 앉아 땀을 뺐다. 세상 걱정이 다 녹는다.", "good")
