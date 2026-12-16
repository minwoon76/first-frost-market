"""축음기 (삼백아흔둘째 장 "축음기").

- 발명(invent): 축음기(구리 2 + 쇠 1 + 장작 2 + 토기 1, 돌도끼; Struct "축음기", place "gramophone"):
  나무 상자 속 태엽, 위에 도는 판, 구리를 두드려 편 나팔. 토기 판에 바늘로 소리 골을 새겼다.
  출근길 이어폰으로 듣던 노래를 이 땅에서 다시 듣는다.
- 태엽 감기(gram_wind{id}): 곁(B["gram.reach"]m)에서 감으면 B["gram.secs"]초 동안 노래가 흐른다 (짐 inv "돎" = 남은 초).
- 노래가 흐르는 동안:
  · B["gram.listen"]m 안 사람은 기쁘다 (joy). 처음 듣는 주민마다 주인 gram_listeners.
  · 밤에는 B["gram.scare"]m 안에 다가온 호랑이가 사람 소리에 놀라 달아난다 (B["gram.again"]초에 한 번, gram_scares).
- 기록: gram_built, gram_winds, gram_listeners, gram_scares.
"""
from ..config import B
from ..terrain import dist

GRAM = "축음기"


class ChugeumSystem:
    COMMANDS = {"gram_wind": ("_cmd_gram_wind", True)}

    def gram_built(self, p, name):
        if name != GRAM:
            return
        p.gram_built = getattr(p, "gram_built", 0) + 1
        if p.gram_built <= 1 and not p.bot:
            p.say("나무 상자에 태엽을 넣고 구리 나팔을 달았다. 토기 판에 바늘로 골을 새겼다. 출근길 이어폰 속 노래가 다시 들릴까?", "good")

    def _cmd_gram_wind(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != GRAM or dist(s.x, s.y, p.x, p.y) > B["gram.reach"]:
            return p.say("축음기 곁에서 태엽을 감는다.")
        if s.inv.get("돎", 0) > B["gram.secs"] * 0.5:
            return p.say("아직 노래가 한창이다.")
        s.inv["돎"] = float(B["gram.secs"])
        self.structs_changed = True
        p.gram_winds = getattr(p, "gram_winds", 0) + 1
        self.broadcast("", "sound", s.x, s.y, B["gram.listen"] * 2, snd="gram")
        if p.gram_winds == 1 and not p.bot:
            p.say("태엽을 끼릭끼릭 감고 바늘을 내렸다. 지직- 하더니 나팔에서 노래가 흘러나온다! 이 땅에서 처음 듣는 음악이다.", "good")
        else:
            p.say("태엽을 감자 나팔에서 노래가 흐른다.", "good")
        return True

    def _step_chugeum(self, dt):
        self._gram_acc = getattr(self, "_gram_acc", 0.0) + dt
        if self._gram_acc < 1.0:
            return
        step, self._gram_acc = self._gram_acc, 0.0
        night = self.dark > 0.5
        for s in self.structs.values():
            if s.kind != GRAM or s.inv.get("돎", 0) <= 0:
                continue
            s.inv["돎"] = max(0.0, s.inv["돎"] - step)
            o = self.people.get(s.owner)
            heard = s.__dict__.setdefault("gram_heard_", set())
            for q in self.people.values():
                if not q.alive or not q.present or dist(q.x, q.y, s.x, s.y) > B["gram.listen"]:
                    continue
                q.joy = max(getattr(q, "joy", 0.0), B["gram.joy"])
                if q.bot and q.id not in heard:
                    heard.add(q.id)
                    if o is not None:
                        o.gram_listeners = getattr(o, "gram_listeners", 0) + 1
            if night:
                seen = s.__dict__.setdefault("gram_seen_", {})
                for tg in list(self.tigers.values()):
                    if tg.state in ("trapped", "flee") or dist(tg.x, tg.y, s.x, s.y) > B["gram.scare"] or seen.get(tg.id, -1e9) > self.t - B["gram.again"]:
                        continue
                    seen[tg.id] = self.t
                    self._tiger_flee(tg, s, B["gram.flee"])
                    if o is not None:
                        o.gram_scares = getattr(o, "gram_scares", 0) + 1
                    for q in self.people.values():
                        if q.alive and q.present and not q.bot and dist(q.x, q.y, s.x, s.y) < B["gram.scare"] + 20:
                            q.out.append({"k": "good", "m": "축음기 노래에 어둠 속 호랑이가 귀를 쫑긋 세우더니 사람 소리에 놀라 달아난다!", "x": tg.x, "y": tg.y})
            if s.inv["돎"] <= 0:
                s.inv.pop("돎", None)
                heard.clear()
                self.structs_changed = True
