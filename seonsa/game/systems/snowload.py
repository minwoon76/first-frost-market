"""폭설 (백열여덟째 장 "폭설").

- 겨울에 눈이 내리면(weather "rain" in 겨울) 사람이 사는 집 지붕에 눈이 쌓인다 (Struct inv "눈", 0~100).
  초당 B["snow.rate"]. 기와집은 미끄러져 B["snow.tiled"]배만 쌓인다. 주민(봇) 집은 주민이 알아서 쓴다.
- 눈이 그치면 녹는다 (겨울 B["snow.melt"], 다른 철은 4배).
- 눈이 B["snow.warn"]을 넘으면 집주인에게 알리고, 100이 되면 무게에 서까래가 내려앉는다:
  지붕(이엉) B["snow.crush"] 깎이고, 집 안(쉼터 반경)에 있던 사람은 체력 B["snow.hurt"]을 잃는다. 눈은 B["snow.after"]만 남는다.
- **넉가래**(장작 2, 돌도끼)를 들고 집 곁(B["snow.reach"]m)에서 눈 쓸기(snow_sweep{id}): B["snow.time"]초에 눈 B["snow.sweep"].
  넉가래가 없으면 맨손이라 B["snow.hand"]배만 쓴다. 남의 집 눈을 쓸어 주면 고마워한다 (집주인에게 알림, 기록).
- 기록: snow_sweeps, snow_swept(쓴 눈 양), snow_helps(남의 집), snow_crushes(내 집이 내려앉은 횟수).
"""
from ..config import B
from ..terrain import dist
from .village import struct_role, home_of

SNOW = "눈"
TILED = ("기와집",)


class SnowloadSystem:
    COMMANDS = {
        "snow_sweep": ("_cmd_snow_sweep", True),
    }

    def init_snowload(self):
        self._snow_acc = 0.0

    def _snow_houses(self):
        for s in self.structs.values():
            if struct_role(s.kind) != "shelter" or s.owner is None:
                continue
            o = self.people.get(s.owner)
            if not o or o.bot:
                continue
            yield s, o

    def _step_snowload(self, dt):
        self._snow_acc += dt
        if self._snow_acc < 2.0:
            return
        step, self._snow_acc = self._snow_acc, 0.0
        snowing = self.season == "겨울" and getattr(self, "weather", None) in ("rain", "storm")
        owned = {s.id for s, _ in self._snow_houses()}
        for s in list(self.structs.values()):
            before = s.inv.get(SNOW, 0.0) if s.inv else 0.0
            if struct_role(s.kind) != "shelter":
                continue
            if s.id not in owned:   # 임자 없는 집(죽은 사람 집)에도 쌓인 눈은 녹는다 (재미 시험: 여름에도 '이웃 지붕 눈 쓸기 (눈 62)')
                if before > 0 and not snowing:
                    s.inv[SNOW] = round(max(0.0, before - B["snow.melt"] * step * (1.0 if self.season == "겨울" else 4.0)), 2)
                    if s.inv[SNOW] <= 0:
                        s.inv.pop(SNOW, None)
                        self.structs_changed = True
                continue
            o = self.people[s.owner]
            if snowing:
                now = before + B["snow.rate"] * step * (B["snow.tiled"] if s.kind in TILED else 1.0) * self.tkc_snow()   # 올해 눈 (ttaekkachi.py)
            elif before > 0:
                now = max(0.0, before - B["snow.melt"] * step * (1.0 if self.season == "겨울" else 4.0))
            else:
                continue
            if now >= 100.0:
                self._snow_crush(s, o)
                continue
            s.inv[SNOW] = round(now, 2)
            if s.inv[SNOW] <= 0:
                s.inv.pop(SNOW, None)
            if before < B["snow.warn"] <= now and o.active:
                o.out.append({"k": "warn", "m": f"{s.kind} 지붕에 눈이 무겁게 쌓였다! 서까래가 삐걱인다. 넉가래로 쓸어 내리자."})
            if int(before) // 10 != int(now) // 10:
                self.structs_changed = True

    def _snow_crush(self, s, o):
        s.inv[SNOW] = B["snow.after"]
        if s.kind not in TILED:
            s.inv["지붕"] = round(max(0.0, s.inv.get("지붕", 100.0) - B["snow.crush"] * self.neowa_hit(s)), 1)
        self.structs_changed = True
        o.snow_crushes = getattr(o, "snow_crushes", 0) + 1
        r = home_of(s.kind)["radius"]
        for p in self.people.values():
            if p.alive and p.present and dist(p.x, p.y, s.x, s.y) < r:
                p.hp -= B["snow.hurt"]
                p.cause = "무너진 지붕"
                p.say("우지끈! 눈 무게에 서까래가 내려앉았다! 흙과 눈이 쏟아진다.", "danger")
                if p.hp <= 0:
                    self._down(p, "무너진 지붕")
        if o.active:
            o.out.append({"k": "warn", "m": f"{s.kind} 지붕이 눈 무게에 내려앉았다... 이엉을 다시 얹고, 눈이 오면 미리 쓸어 내리자."})

    def _cmd_snow_sweep(self, p, msg):
        s = self._struct_near(p, msg.get("id"), B["snow.reach"])
        if not s or struct_role(s.kind) != "shelter":
            return p.say("눈을 쓸 집 곁에 서야 한다.")
        if s.inv.get(SNOW, 0) < 1:
            return p.say("지붕에 쓸 눈이 없다.")
        self._set_action(p, "snowsweep", B["snow.time"] * self.ldr_sweep(p), {"sid": s.id})   # 사다리 (sadari.py)

    def _finish_snowsweep(self, p, a):
        s = self.structs.get(a.get("sid"))
        if not s or s.inv.get(SNOW, 0) < 1:
            return p.say("쓸 눈이 없다.")
        tool = p.has("넉가래")
        amt = min(s.inv[SNOW], B["snow.sweep"] * (1.0 if tool else B["snow.hand"]))
        s.inv[SNOW] = round(s.inv[SNOW] - amt, 1)
        if s.inv[SNOW] <= 0:
            s.inv.pop(SNOW, None)
        self.structs_changed = True
        p.snow_sweeps = getattr(p, "snow_sweeps", 0) + 1
        p.snow_swept = getattr(p, "snow_swept", 0) + int(amt)
        left = int(s.inv.get(SNOW, 0))
        if s.owner != p.id:
            p.snow_helps = getattr(p, "snow_helps", 0) + 1
            o = self.people.get(s.owner)
            if o and o.active:
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 우리 집 지붕 눈을 쓸어 주었다. 고마운 이웃이다."})
        msg = ("넉가래로 지붕 눈을 쓱쓱 밀어 내렸다." if tool else "맨손으로 눈을 긁어 내렸다. 넉가래(장작 2)가 있으면 훨씬 빠르다.")
        return p.say(msg + (f" 아직 {left} 남았다." if left else " 지붕이 가벼워졌다."), "good")
