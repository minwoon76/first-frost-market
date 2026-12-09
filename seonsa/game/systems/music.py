"""흙피리 (서른째 장 "흙피리 소리").

- 진흙을 빚어 구멍을 뚫고 구운 **흙피리**(뼈바늘로 구멍, 불 곁)를 분다 (명령 flute_play).
  B["flute.time"] 초 동안 가락이 울리고(소리 "flute"), B["flute.range"] 안 사람들은 기분이 좋아진다 (joy B["flute.joy"]).
- 부는 동안 B["flute.come"] 안 주민은 하던 일을 멈추고 다가와 듣는다 (bot.listen_to, 밤 깊으면 안 온다).
  B["flute.listen"] 안에 와서 들은 사람마다 부는 사람의 flute_listeners 가 늘고(한 곡에 한 번),
  한 곡에 모인 가장 많은 사람 수가 flute_best 로 남는다.
- 기록: flute_plays, flute_listeners, flute_best.
"""
from ..config import B
from ..terrain import dist


class MusicSystem:
    COMMANDS = {
        "flute_play": ("_cmd_flute_play", True),
    }

    def init_music(self):
        self._music_acc = 0.0

    def _cmd_flute_play(self, p, msg):
        if not p.has("흙피리"):
            return p.say("흙피리가 없다. 진흙을 빚어 구워 만들자.")
        if self.t < getattr(p, "flute_until", 0):
            return p.say("지금 불고 있다.")
        p.flute_until = self.t + B["flute.time"]
        p.flute_heard = set()
        p.flute_plays = getattr(p, "flute_plays", 0) + 1
        p.say("흙피리를 입에 대고 불었다. 뽀오~ 하고 맑은 가락이 퍼진다.", "good")
        self.broadcast("", "sound", p.x, p.y, B["flute.range"] * 2, snd="flute", seed=int(self.t) % 9973)
        deep = self.dark > 0.8
        for o in self.people.values():
            if o is p or not o.active:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < B["flute.range"]:
                o.joy = max(getattr(o, "joy", 0.0), B["flute.joy"])
                if not o.bot:
                    o.out.append({"k": "info", "m": f"{self.label_for(o, p)}이(가) 흙피리를 분다. 가락이 마음을 어루만진다.", "who": p.id})
            if o.bot and not deep and d < B["flute.come"] and o.bot.role != "thief" and not o.action:
                o.bot.listen_to = p.id
        return True

    def _step_music(self, dt):
        self._music_acc += dt
        if self._music_acc < 1.0:
            return
        self._music_acc = 0.0
        for p in self.people.values():
            if self.t >= getattr(p, "flute_until", 0) or not p.active:
                continue
            heard = getattr(p, "flute_heard", None)
            if heard is None:
                heard = p.flute_heard = set()
            for o in self.people.values():
                if o is p or not o.active or o.id in heard:
                    continue
                if dist(o.x, o.y, p.x, p.y) < B["flute.listen"]:
                    heard.add(o.id)
                    o.joy = max(getattr(o, "joy", 0.0), B["flute.joy"])
                    p.flute_listeners = getattr(p, "flute_listeners", 0) + 1
                    if len(heard) > getattr(p, "flute_best", 0):
                        p.flute_best = len(heard)
                        if len(heard) >= 2:
                            p.say(f"{len(heard)}명이 둘러앉아 가락에 귀를 기울인다.", "good")
