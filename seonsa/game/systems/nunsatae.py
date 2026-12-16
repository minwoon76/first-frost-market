"""눈사태 (사백서른다섯째 장 "눈사태").

- 겨울에 눈이 B["ava.snow"] 넘게 쌓이면 30초마다 B["ava.chance"] 확률로, 밖에 있는 사람 곁(B["ava.near"]m) 벼랑에서
  눈이 쏟아져 내리기 시작한다 (산사태 sansatae.slides를 함께 쓴다, "snow": True). 경고 B["ava.warn"]초 뒤 무너짐.
- 묻힐 자리(반지름 B["slide.r"]m) 안 사람은 B["ava.hurt"] 다치고 눈에 **파묻힌다**(ava_until, B["ava.bury"]초):
  꼼짝 못 하고(ava_speed 0) 추위 × B["ava.cold"].
  · 스스로 눈 헤치기(ava_dig, 자기): 한 번에 B["ava.self"]초 줄어든다.
  · 이웃이 파내기(ava_dig{pid}, B["ava.reach"]m): 넉가래가 있으면 단번에, 맨손이면 B["ava.hand"]초씩.
  · 곁(B["ava.bot_r"]m) 주민은 B["ava.bot_secs"]초 뒤 달려와 파내 준다.
- 집 지붕은 B["ava.roof"] 깎인다 (축대·나무 뿌리 곁은 멀쩡). 흙더미와 달리 돌은 남지 않는다.
- 기록: ava_seen, ava_dodged, ava_buried, ava_freed(묻혔다 살아 나옴), ava_dug(남을 파냄).
"""
from ..config import B
from ..terrain import dist, in_wreck
from .village import struct_role


class NunsataeSystem:
    COMMANDS = {"ava_dig": ("_cmd_ava_dig", True)}

    def ava_buried(self, p):
        return getattr(p, "ava_until", 0.0) > self.t

    def ava_speed(self, p):
        return 0.0 if self.ava_buried(p) else 1.0

    def ava_cold(self, p):
        return B["ava.cold"] if self.ava_buried(p) else 1.0

    def ava_fall(self, sl):
        sl["done"] = self.t
        r = B["slide.r"]
        for o in self.people.values():
            if not o.alive or not o.present or o.downed:
                continue
            if dist(o.x, o.y, sl["x"], sl["y"]) <= r and not in_wreck(o.x, o.y):
                o.hp -= B["ava.hurt"] * self.helm_hit(o, "눈덩이")   # 안전모 (anjeonmo.py)
                o.cause = "눈사태"
                o.ava_until = self.t + B["ava.bury"]
                o.ava_since = self.t
                o.mx = o.my = 0
                if not o.bot:
                    o.ava_buried = getattr(o, "ava_buried", 0) + 1
                    o.out.append({"k": "danger", "m": "쏴아아—! 눈더미가 덮쳤다. 온몸이 눈에 파묻혀 꼼짝할 수 없다! 눈을 헤치거나 누가 파내 줘야 한다."})
                if o.hp <= 0:
                    self._down(o, "눈사태")
            elif o.id in sl["warned"] and not o.bot:
                o.ava_dodged = getattr(o, "ava_dodged", 0) + 1
                o.out.append({"k": "good", "m": "쿠르릉! 뒤에서 하얀 눈더미가 쏟아져 내렸다. 피하길 잘했다."})
        for s in list(self.structs.values()):
            if dist(s.x, s.y, sl["x"], sl["y"]) > r + 1.0 or self._slide_walled(s):
                continue
            if struct_role(s.kind) == "shelter":
                s.inv["지붕"] = round(max(0.0, s.inv.get("지붕", 100.0) - B["ava.roof"]), 1)
                self.structs_changed = True

    def _ava_free(self, o, by=None):
        o.ava_until = 0.0
        if not o.bot:
            o.ava_freed = getattr(o, "ava_freed", 0) + 1
            if by is None:
                o.out.append({"k": "good", "m": "푸하! 눈을 헤치고 겨우 빠져나왔다. 온몸이 얼얼하다."})
            else:
                o.out.append({"k": "good", "m": f"{by.name}이(가) 눈을 파헤쳐 꺼내 주었다! 살았다."})
        if by is not None:
            by.ava_dug = getattr(by, "ava_dug", 0) + 1
            by.known.add(o.id)
            o.known.add(by.id)

    def _cmd_ava_dig(self, p, msg):
        pid = msg.get("pid")
        if pid is None or pid == p.id:
            if not self.ava_buried(p):
                return p.say("파묻히지 않았다.")
            p.ava_until -= B["ava.self"]
            if not self.ava_buried(p):
                self._ava_free(p)
            else:
                p.say(f"눈을 헤친다… (아직 {int(p.ava_until - self.t)}초)", "warn")
            return True
        if self.ava_buried(p):
            return p.say("나부터 빠져나가야 한다.")
        o = self.people.get(pid)
        if not o or not o.alive or not self.ava_buried(o) or dist(o.x, o.y, p.x, p.y) > B["ava.reach"]:
            return p.say("눈에 묻힌 사람 곁에서 파낸다.")
        if p.has("넉가래"):
            self._ava_free(o, p)
            p.say(f"넉가래로 눈을 퍼내 {o.name}을(를) 꺼냈다!", "good")
        else:
            o.ava_until -= B["ava.hand"]
            if not self.ava_buried(o):
                self._ava_free(o, p)
                p.say(f"맨손으로 눈을 파헤쳐 {o.name}을(를) 꺼냈다!", "good")
            else:
                p.say("맨손으로 눈을 판다… 넉가래가 있으면 단번인데.", "warn")
        return True

    def ava_near(self, viewer):
        """곁 20m 안에 묻힌 다른 사람 [pid, 이름, x, y, 남은 초]"""
        return [[o.id, o.name, round(o.x, 1), round(o.y, 1), int(o.ava_until - self.t)] for o in self.people.values()
                if o is not viewer and o.alive and o.present and self.ava_buried(o) and dist(o.x, o.y, viewer.x, viewer.y) < 20]

    def _step_nunsatae(self, dt):
        for o in self.people.values():
            if not o.alive or not self.ava_buried(o):
                if getattr(o, "ava_until", 0.0) and o.ava_until <= self.t and o.alive and getattr(o, "ava_since", None) is not None:
                    o.ava_since = None
                    o.ava_until = 0.0
                    if not o.bot:
                        o.ava_freed = getattr(o, "ava_freed", 0) + 1
                        o.out.append({"k": "good", "m": "눈이 조금씩 녹아 내려앉았다. 겨우 기어 나왔다."})
                continue
            if self.t - (getattr(o, "ava_since", None) or self.t) >= B["ava.bot_secs"]:
                b = next((q for q in self.people.values() if q.bot and q.alive and q.present and not q.downed and q is not o and not self.ava_buried(q)
                          and dist(q.x, q.y, o.x, o.y) < B["ava.bot_r"]), None)
                if b is not None:
                    b.x, b.y = o.x + 0.8, o.y
                    self._ava_free(o, b)
                    o.ava_since = None
        self._ava_try = getattr(self, "_ava_try", 0.0) + dt
        if self._ava_try < 30.0:
            return
        self._ava_try = 0.0
        if self.season != "겨울" or self.snow_depth() < B["ava.snow"] or any(s["done"] is None for s in self.slides):
            return
        for p in self.people.values():
            if p.bot or not p.alive or not p.present or self.in_shelter(p.x, p.y) or in_wreck(p.x, p.y):
                continue
            if self.rng.random() < B["ava.chance"] and self.slide_start(p, B["ava.warn"], snow=True):
                break
