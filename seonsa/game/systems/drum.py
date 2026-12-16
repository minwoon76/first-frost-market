"""가죽 북 (쉰여섯째 장 "가죽 북").

- 가죽을 통나무 테에 메워 **북**을 만든다. 가방에 있으면 둥둥 칠 수 있다 (drum_beat, 소리 "drum").
- 북소리가 닿는 곳(B["drum.range"] m) 사람들은 **흥**이 난다: B["drum.time"] 초 동안 채집이 빨라진다
  (gathering 이 drum_speed 를 곱한다, B["drum.speed"]). 기분도 좋아진다.
- 한 번 치면 팔이 아파 B["drum.rest"] 초 쉬어야 다시 친다.
- 기록: drum_beats(친 수), drum_listeners(흥이 난 이웃 수 합), heung_gathers(흥 난 채로 거둔 수).
"""
from ..config import B
from ..terrain import dist

DRUM = "북"


class DrumSystem:
    COMMANDS = {
        "drum_beat": ("_cmd_drum_beat", True),
    }

    def heung(self, p):
        return getattr(p, "heung_until", 0) > self.t

    def drum_speed(self, p):
        return B["drum.speed"] if self.heung(p) else 1.0

    def drum_gathered(self, p):
        if self.heung(p):
            p.heung_gathers = getattr(p, "heung_gathers", 0) + 1

    def _cmd_drum_beat(self, p, msg):
        if not p.has(DRUM):
            return p.say("북이 있어야 친다.")
        if self.t < getattr(p, "drum_next", 0):
            return p.say("팔이 얼얼하다. 조금 쉬었다 치자.")
        p.drum_next = self.t + B["drum.rest"]
        p.drum_beats = getattr(p, "drum_beats", 0) + 1
        n = 0
        for o in self.people.values():
            if not o.alive or not o.present or o.downed or dist(o.x, o.y, p.x, p.y) > B["drum.range"]:
                continue
            if o.bot and o.bot.role == "thief":
                continue
            o.heung_until = self.t + B["drum.time"]
            o.joy = max(getattr(o, "joy", 0.0), B["drum.time"])
            if o is not p:
                n += 1
                if o.bot:
                    o.bot.chat_maybe("drum", 25)
                elif o.active:
                    o.out.append({"k": "good", "m": f"{self.label_for(o, p)}의 북소리에 흥이 난다! 손이 절로 빨라진다."})
        p.drum_listeners = getattr(p, "drum_listeners", 0) + n
        self.broadcast("", "sound", p.x, p.y, B["drum.range"] * 2, snd="drum", seed=int(self.t) % 9973)
        if not p.bot:
            p.say(f"둥 둥 둥 따닥! 북을 울렸다. 흥이 난다{f' (이웃 {n}명도 들썩인다)' if n else ''}. 한동안 일이 손에 착착 붙는다.", "good")
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) 북을 둥둥 울린다.", p.x, p.y)
        return True
