"""메기 (삼백셋째 장 "메기").

- "메기가 날뛰면 땅이 흔들린다." 얼지 않은 강에서 물고기를 낚으면 B["megi.chance"] 꼴로 수염 난 메기다 (megi_fish).
- 메기 독(megi_jar{id}): 물이 찬 내 물독에 메기를 넣어 두면 (물독 하나에 한 마리) 땅울림이 오기 B["megi.warn"]초 전부터
  독 곁 B["megi.range"]m 안 사람에게 "메기가 퍼덕퍼덕 날뛴다!" 하고 먼저 알린다 (지동의보다 늦고 땅울림보다 이르다).
  물독이 마르면 메기는 죽는다.
- 강가(둑에서 B["megi.bank"]m 안)에 서 있으면 들메기가 물 위로 펄떡 뛰는 것을 B["megi.warn"]·0.6초 전에 본다.
- 메기탕(레시피, 메기 1 + 불): 든든하고 몸이 데워진다.
- 기록: megi_caught, megi_jars, megi_warned.
"""
from ..config import B
from ..terrain import dist, river_x, river_w

MEGI = "메기"


class MegiSystem:
    COMMANDS = {"megi_jar": ("_cmd_megi_jar", True)}

    def megi_fish(self, p):
        """fishing._finish_fish: 낚은 물고기가 메기인가 (물고기 하나를 메기로 바꾼다)."""
        if self.river_frozen or self.rng.random() <= 1.0 - B["megi.chance"]:   # 높은 쪽 끝으로 뽑는다 (rng 0 = 늘 붕어)
            return False
        if not p.take("물고기", 1):
            return False
        if p.add(MEGI, 1) <= 0:
            p.add("물고기", 1)
            return False
        p.megi_caught = getattr(p, "megi_caught", 0) + 1
        p.out.append({"k": "got", "m": f"+{MEGI}", "item": MEGI})
        p.say("묵직하다! 넓적한 머리에 긴 수염, 메기다. 메기는 땅이 흔들리기 전에 먼저 날뛴다고 한다. 물독에 넣어 길러 볼까, 메기탕을 끓일까.", "good")
        return True

    def _cmd_megi_jar(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != "물독" or dist(s.x, s.y, p.x, p.y) > 3.5:
            return p.say("물독 곁에 서야 한다.")
        if s.owner != p.id:
            return p.say("내 물독이어야 한다.")
        if s.inv.get(MEGI):
            return p.say("이 물독엔 벌써 메기가 산다.")
        if s.inv.get("물", 0) < B["megi.water"]:
            return p.say("물독에 물이 넉넉해야 메기가 산다. 강물을 길어 채우자.")
        if not p.take(MEGI, 1):
            return p.say("메기가 없다.")
        s.inv[MEGI] = 1
        self.structs_changed = True
        p.megi_jars = getattr(p, "megi_jars", 0) + 1
        p.say("메기를 물독에 넣었다. 바닥에 가라앉아 수염만 살랑인다. 이 녀석이 날뛰면 땅이 흔들린다는 뜻이다.", "good")
        return True

    def _step_megi(self, dt):
        acc = getattr(self, "_megi_acc", 0.0) + dt
        if acc < 1.0:
            self._megi_acc = acc
            return
        self._megi_acc = 0.0
        if self.t - getattr(self, "_megi_dry_t", -1e9) > 20.0:   # 마른 물독의 메기는 죽는다
            self._megi_dry_t = self.t
            for s in self.structs.values():
                if s.kind == "물독" and s.inv.get(MEGI) and s.inv.get("물", 0) <= 0:
                    del s.inv[MEGI]
                    self.structs_changed = True
                    o = self.people.get(s.owner)
                    if o and not o.bot:
                        o.out.append({"k": "warn", "m": "물독이 바싹 말라 메기가 죽었다. 물을 채워 두었어야 했는데."})
        qa = getattr(self, "quake_at", None)
        if qa is None:
            self._megi_warned = set()
            return
        left = qa - self.t
        if left <= 0 or left > B["megi.warn"]:
            return
        warned = self.__dict__.setdefault("_megi_warned", set())
        jars = [s for s in self.structs.values() if s.kind == "물독" and s.inv.get(MEGI)]
        for p in self.people.values():
            if p.bot or not p.alive or not p.present or p.id in warned:
                continue
            if any(dist(s.x, s.y, p.x, p.y) <= B["megi.range"] for s in jars):
                warned.add(p.id)
                p.megi_warned = getattr(p, "megi_warned", 0) + 1
                p.say("물독 속 메기가 퍼덕퍼덕 날뛰며 물을 튀긴다! 메기가 날뛰면 땅이 흔들린다. 집에서 나와 너른 데로!", "danger")
            elif left <= B["megi.warn"] * 0.6 and abs(p.x - river_x(p.y)) <= river_w(p.y) / 2 + B["megi.bank"] and not self.river_frozen:
                warned.add(p.id)
                p.megi_warned = getattr(p, "megi_warned", 0) + 1
                p.say("강물에서 메기들이 펄떡펄떡 물 위로 뛰어오른다! 메기가 날뛰면 땅이 흔들린다. 강둑에서 떨어져 너른 데로!", "danger")
