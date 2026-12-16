"""솟대 (쉰넷째 장 "솟대").

- **솟대**(Struct, place "sotdae"): 긴 장대 끝에 나무로 깎은 새를 얹어 마을 어귀에 세운다.
- 솟대 아래에서 빌면(sotdae_pray, 하루 한 번) 마음이 놓인다 (기분 B["sotdae.joy"] 초, 기록 sotdae_prays).
- 마을을 지킨다: 밤에 호랑이가 솟대 B["sotdae.ward"] m 안으로 다가오면 B["sotdae.ward_rate"]/초 확률로 멈칫 물러난다
  (기록 sotdae_wards 는 솟대 주인에게).
- 낮에 마을 없는 주민이 솟대 곁 B["sotdae.near"] m 을 지나면 하루 한 번 B["sotdae.join"] 확률로 솟대 주인 마을에 든다
  (기록 sotdae_joins).
"""
from ..config import B
from ..terrain import dist

POLE = "솟대"


class SotdaeSystem:
    COMMANDS = {
        "sotdae_pray": ("_cmd_sotdae_pray", True),
    }

    def init_sotdae(self):
        self._sotdae_acc = 0.0

    def _cmd_sotdae_pray(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != POLE:
            return p.say("솟대 아래에서 빌 수 있다.")
        if getattr(p, "sotdae_day", -1) == self.day_no:
            return p.say("오늘은 이미 빌었다. 내일 또 빌자.")
        p.sotdae_day = self.day_no
        p.sotdae_prays = getattr(p, "sotdae_prays", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["sotdae.joy"])
        p.say("솟대 끝 나무새를 올려다보며 빌었다. 하늘과 마을을 잇는 새가 우리를 지켜 주기를.", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 솟대 아래에서 두 손을 모은다.", p.x, p.y)
        return True

    def _step_sotdae(self, dt):
        self._sotdae_acc += dt
        if self._sotdae_acc < 1.0:
            return
        step, self._sotdae_acc = self._sotdae_acc, 0.0
        poles = [s for s in self.structs.values() if s.kind == POLE]
        if not poles:
            return
        for tg in self.tigers.values():
            if tg.state not in ("prowl", "approach", "stalk"):
                continue
            for s in poles:
                if dist(tg.x, tg.y, s.x, s.y) < B["sotdae.ward"] and self.rng.random() < step * B["sotdae.ward_rate"]:
                    self._tiger_flee(tg, s, 8)
                    o = self.people.get(s.owner)
                    if o:
                        o.sotdae_wards = getattr(o, "sotdae_wards", 0) + 1
                    self.broadcast("솟대 쪽에서 바람이 휘익 분다. 호랑이가 멈칫하더니 돌아선다.", "info", s.x, s.y, 60)
                    break
        if self.dark > 0.5:
            return
        for o in self.people.values():
            if not o.bot or not o.alive or not o.present or getattr(o, "village", None) or getattr(o, "sotdae_seen_day", -1) == self.day_no:
                continue
            for s in poles:
                owner = self.people.get(s.owner)
                v = self.villages.get(getattr(owner, "village", None)) if owner else None
                if not v or o.id in v["banned"] or dist(o.x, o.y, s.x, s.y) > B["sotdae.near"]:
                    continue
                o.sotdae_seen_day = self.day_no
                if self.rng.random() < B["sotdae.join"]:
                    v["members"].add(o.id)
                    o.village = v["id"]
                    o.known.add(owner.id)
                    owner.sotdae_joins = getattr(owner, "sotdae_joins", 0) + 1
                    self.structs_changed = True
                    if owner.active:
                        owner.out.append({"k": "good", "m": f"{self.label_for(owner, o)}이(가) 솟대를 올려다보더니 '{v['name']}'에 살기로 했다!"})
                    o.bot.line("sotdae")
                break
