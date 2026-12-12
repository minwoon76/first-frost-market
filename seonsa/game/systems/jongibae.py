"""종이배 (사백예순여섯째 장 "종이배").

- **종이배**(레시피: 한지 1 → 2척): 한지를 접어 만든 작은 배. 어릴 적 비 온 뒤 도랑에 띄우던 그 배.
- 강가(muk_water)에서 쓰면(_use) 소원 한 줄을 적어 강물에 띄운다 (언 강에선 못 띄운다).
  배는 강을 따라 남쪽(하류)으로 초마다 B["pb.speed"]m씩 흘러가고 B["pb.life"]초가 지나면 젖어 가라앉는다.
- 띄운 사람 말고 누구든 B["pb.reach"]m 곁에서 건지면(pb_catch{id}) 적힌 소원을 읽는다:
  건진 사람과 띄운 사람 둘 다 기쁘고(joy B["pb.joy"]초) 서로 이름을 안다. 멀리 떨어진 사람끼리 이어 주는 배다.
  강가 주민도 곁을 지나는 배를 초마다 B["pb.bot_catch"] 확률로 건진다.
- 세계에 남는다: w.pboats {id: {x, y, by, name, wish, t}}.
- 기록: pb_made, pb_launched, pb_caught, pb_read_by.
"""
from ..config import B
from ..terrain import dist, river_x, H

BOAT = "종이배"
WISHES = (
    "집에 가고 싶다. 그래도 여기도 나쁘지 않다.",
    "올겨울 아무도 얼어 죽지 않기를.",
    "호랑이 안 만나게 해 주세요.",
    "누군가 이걸 읽는다면, 당신도 잘 버티고 있기를.",
    "내일은 고기 굽는 날이었으면.",
    "엄마, 나 잘 지내요.",
    "다음 봄엔 밭이 두 배로.",
    "이 강 끝에 바다가 있을까?",
    "월요일 출근 안 해도 되는 세상, 여기 있었네.",
    "우리 마을 사람들 다 건강하게.",
)


class JongibaeSystem:
    COMMANDS = {"pb_catch": ("_cmd_pb_catch", True)}

    def _pboats(self):
        if not hasattr(self, "pboats") or self.pboats is None:
            self.pboats = {}
        return self.pboats

    def pb_made(self, p, name, n=1):
        if name != BOAT:
            return
        p.pb_made = getattr(p, "pb_made", 0) + 1

    def pb_launch(self, p):
        if not self.muk_water(p):
            return p.say("강가에 서야 종이배를 띄울 수 있다.")
        if self.river_frozen:
            return p.say("강이 꽁꽁 얼었다. 종이배는 봄에 띄우자.")
        if not p.take(BOAT, 1):
            return
        wish = WISHES[int(self.rng.random() * len(WISHES)) % len(WISHES)]
        bid = self.nid()
        self._pboats()[str(bid)] = {"x": river_x(p.y), "y": p.y, "by": p.id, "name": p.name, "wish": wish, "t": self.t}
        p.pb_launched = getattr(p, "pb_launched", 0) + 1
        p.say(f"한지에 \"{wish}\" 라고 적어 종이배를 강물에 띄웠다. 하류로 둥실 흘러간다.", "good")
        return True

    def pb_view(self):
        return [[int(k), round(v["x"], 1), round(v["y"], 1)] for k, v in self._pboats().items()]

    def _pb_read(self, o, k, v):
        self._pboats().pop(k, None)
        by = self.people.get(v["by"])
        o.joy = max(getattr(o, "joy", 0.0), B["pb.joy"])
        if not o.bot:
            o.pb_caught = getattr(o, "pb_caught", 0) + 1
            self.lonely_ease(o, B["lonely.letter"] * 0.5)   # 외로움 (oeroum.py)
            o.say(f"떠내려온 종이배를 건졌다. {v['name']}의 글씨: \"{v['wish']}\"", "good")
        else:
            o.bot.chat_maybe("pboat", 30)
        if by and by is not o:
            o.known.add(by.id)
            by.known.add(o.id)
            by.joy = max(getattr(by, "joy", 0.0), B["pb.joy"])
            if not by.bot:
                by.pb_read_by = getattr(by, "pb_read_by", 0) + 1
                by.say(f"내가 띄운 종이배를 하류에서 {o.name}이(가) 건져 읽었다고 한다.", "good")

    def _cmd_pb_catch(self, p, msg):
        k = str(msg.get("id"))
        v = self._pboats().get(k)
        if not v or dist(v["x"], v["y"], p.x, p.y) > B["pb.reach"]:
            return p.say("건질 종이배가 곁에 없다.")
        if v["by"] == p.id:
            return p.say("내가 띄운 배다. 멀리 보내 주자.")
        self._pb_read(p, k, v)
        return True

    def _step_jongibae(self, dt):
        boats = self._pboats()
        if not boats:
            return
        self._pb_acc = getattr(self, "_pb_acc", 0.0) + dt
        if self._pb_acc < 0.5:
            return
        step, self._pb_acc = self._pb_acc, 0.0
        for k, v in list(boats.items()):
            v["y"] += B["pb.speed"] * step
            v["x"] = river_x(v["y"])
            if v["y"] > H - 5 or self.t - v["t"] > B["pb.life"] or self.river_frozen:
                boats.pop(k, None)
                continue
            for o in self.people.values():
                if o.bot and o.alive and o.present and not o.downed and o.id != v["by"] \
                        and dist(o.x, o.y, v["x"], v["y"]) <= B["pb.reach"] and self.rng.random() < B["pb.bot_catch"] * step:
                    self._pb_read(o, k, v)
                    break
