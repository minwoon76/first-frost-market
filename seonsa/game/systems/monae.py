"""모내기 (백아흔다섯째 장 "모내기").

- **모판**(Struct, place "mopan", 진흙 2·마른풀 1): 볍씨를 촘촘히 뿌려 모를 길러 내는 작은 판.
  mo_seed{id}: 봄·여름에 볍씨 B["mo.seeds"]줌을 뿌린다 (판 inv "볍씨", "모자람" 0).
  B["mo.grow"]초에 다 자란다 (비 오면 B["mo.rain"]배 빨리, 겨울엔 멈춤). 다 자라면 판 inv "모" = 볍씨 × B["mo.per_seed"].
- mo_pull{id}: 다 자란 모를 쪄서 가방에 담는다 (item "모"). 내 모판이 아니어도 된다 (이웃 돕기).
- mo_plant{id}: 물 찬 빈 논 곁에서 모를 낸다 (B["mo.time"]초, FINISH "mo"). 모를 B["mo.max"]포기까지 꽂는다:
  논 inv "볍씨" = 꽂은 모 수, "자람" = B["mo.head"] (모판에서 자란 만큼 앞서 간다), "모내기" = 1.
  - 줄 맞춰 꽂은 논은 김이 덜 난다 (kim_roll × B["mo.kim"]) 그리고 더 거둔다 (mo_yield × B["mo.yield"]).
  - B["mo.song_r"]m 안에서 함께 모를 내는 이웃이 있으면 모내기 노래: 기운 B["mo.song_stamina"] 돌려받고 기분.
- 기록: mo_seeded, mo_pulled, mo_planted(꽂은 모), mo_songs, mo_harvests(모 낸 논에서 거둔 번).
"""
from ..config import B
from ..terrain import dist

BED = "모판"
SEED = "볍씨"
SPROUT = "모"


class MonaeSystem:
    COMMANDS = {
        "mo_seed": ("_cmd_mo_seed", True),
        "mo_pull": ("_cmd_mo_pull", True),
        "mo_plant": ("_cmd_mo_plant", True),
    }

    def _mo_struct(self, p, msg, kind):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != kind or dist(p.x, p.y, s.x, s.y) > B["mo.reach"]:
            return None
        return s

    def mo_kim(self, s):
        return B["mo.kim"] if s.inv.get("모내기") else 1.0

    def mo_yield(self, p, s, n):
        """harvest 가 부른다 (_clear_field 앞)."""
        if not s.inv.get("모내기"):
            return n, ""
        p.mo_harvests = getattr(p, "mo_harvests", 0) + 1
        return max(n + 1, round(n * B["mo.yield"])), " 줄 맞춰 모를 낸 논이라 포기마다 이삭이 실하다."

    def _cmd_mo_seed(self, p, msg):
        s = self._mo_struct(p, msg, BED)
        if not s:
            return p.say("모판 곁에 서야 한다.")
        if self.season not in ("봄", "여름"):
            return p.say("모는 봄·여름에 길러 낸다. 날이 풀리면 뿌리자.")
        if s.inv.get(SEED) or s.inv.get(SPROUT):
            return p.say("모판에 이미 모가 자란다.")
        if self.gwu_seed(p, s):   # 싹 튼 볍씨 (gogu.py)
            return True
        n = min(p.inv.get(SEED, 0), int(B["mo.seeds"]))
        if n <= 0:
            return p.say("볍씨가 없다. 강 하류 습지 들벼에서 훑거나 지난 가을 거둔 볍씨를 꺼내 오자.")
        p.take(SEED, n)
        s.inv[SEED] = n
        s.inv["모자람"] = 0
        self.structs_changed = True
        p.mo_seeded = getattr(p, "mo_seeded", 0) + 1
        p.say(f"모판에 볍씨 {n}줌을 촘촘히 뿌렸다. 파릇파릇 모가 올라오면 쪄서 논에 옮겨 심자. 한 줌이 모 {int(B['mo.per_seed'])}포기가 된다.", "good")
        return True

    def _cmd_mo_pull(self, p, msg):
        s = self._mo_struct(p, msg, BED)
        if not s:
            return p.say("모판 곁에 서야 한다.")
        n = int(s.inv.get(SPROUT, 0))
        if n <= 0:
            return p.say("아직 모가 덜 자랐다." if s.inv.get(SEED) else "모판이 비었다. 볍씨를 뿌리자.")
        got = p.add(SPROUT, n)
        if got <= 0:
            return p.say("가방이 꽉 찼다.")
        left = n - got
        if left > 0:
            s.inv[SPROUT] = left
        else:
            s.inv.pop(SPROUT, None)
        self.structs_changed = True
        p.out.append({"k": "got", "m": f"+모 {got}", "item": SPROUT})
        p.mo_pulled = getattr(p, "mo_pulled", 0) + got
        p.say(f"모 {got}포기를 쪘다. 뿌리 흙을 털어 짚으로 묶었다. 물 찬 논에 줄 맞춰 꽂자.", "good")
        return True

    def _cmd_mo_plant(self, p, msg):
        s = self._mo_struct(p, msg, "논")
        if not s:
            return p.say("논 곁에 서야 한다.")
        if not self.may_use(p, s):
            return p.say("남의 논이다. 품앗이로 부르면 함께 내자.")
        crop = next((c for c in ("씨앗", "콩", "볍씨", "배추씨", "목화씨", "참외씨", "호박씨", "메밀", "보리", "옥수수씨", "감자", "들깨", "무씨", "고구마") if s.inv.get(c)), None)
        if crop:
            return p.say("이미 무언가 자라는 논이다.")
        if not s.inv.get("물꼬") and s.inv.get("물", 0) < B["farm.paddy_wet"]:
            return p.say("마른 논엔 모가 서지 않는다. 물꼬를 터서 물부터 대자.")
        if not p.has(SPROUT):
            return p.say("모가 없다. 모판에 볍씨를 뿌려 길러 내자.")
        if self.season == "겨울":
            return p.say("논이 얼었다. 봄에 모를 내자.")
        self._set_action(p, "mo", B["mo.time"], {"sid": s.id})

    def _finish_mo(self, p, a):
        s = self.structs.get(a.get("sid"))
        if not s or s.kind != "논" or s.inv.get(SEED):
            return p.say("논에 벌써 무언가 꽂혀 있다.")
        n = min(p.inv.get(SPROUT, 0), int(B["mo.max"]))
        if n <= 0:
            return p.say("모가 떨어졌다.")
        p.take(SPROUT, n)
        s.inv[SEED] = n
        s.inv["자람"] = B["mo.head"]
        s.inv["마름"] = 0
        s.inv["모내기"] = 1
        s.inv.setdefault("물", B["farm.start_water"])
        self.structs_changed = True
        p.mo_planted = getattr(p, "mo_planted", 0) + n
        msg = f"논에 들어가 허리를 숙이고 모 {n}포기를 줄 맞춰 꽂았다. 김매기가 수월하고 이삭이 실해진다."
        mates = [q for q in self.people.values() if q is not p and q.alive and not getattr(q, "downed", False)
                 and q.action and q.action.get("kind") in ("mo", "kim") and dist(q.x, q.y, p.x, p.y) <= B["mo.song_r"]]
        if mates:
            p.mo_songs = getattr(p, "mo_songs", 0) + 1
            p.stamina = min(100.0, p.stamina + B["mo.song_stamina"])
            p.joy = max(getattr(p, "joy", 0.0), B["mo.joy"])
            msg += " \"여기도 꽂고 저기도 꽂고~\" 이웃과 모내기 노래를 주고받으니 허리 아픈 줄 모른다."
        p.say(msg, "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 논에 모를 냈다.", p.x, p.y)

    def _step_mo(self, dt):
        self._mo_acc = getattr(self, "_mo_acc", 0.0) + dt
        if self._mo_acc < 2.0:
            return
        step, self._mo_acc = self._mo_acc, 0.0
        if self.season == "겨울":
            return
        k = B["mo.rain"] if self.weather in ("rain", "storm") else 1.0
        for s in self.structs.values():
            if s.kind != BED or not s.inv.get(SEED):
                continue
            gr = s.inv.get("모자람", 0) + 100.0 * step * k * self.gwu_grow(s) / max(1.0, B["mo.grow"])
            if gr >= 100:
                n = int(s.inv.pop(SEED)) * int(B["mo.per_seed"])
                n = self.gwu_more(s, n)   # 싹 튼 볍씨 (gogu.py)
                s.inv.pop("모자람", None)
                s.inv[SPROUT] = n
                o = self.people.get(s.owner)
                if o and o.active and not o.bot:
                    o.out.append({"k": "good", "m": f"모판의 모 {n}포기가 한 뼘 넘게 자랐다. 쪄서 논에 내자."})
            else:
                s.inv["모자람"] = round(gr, 1)
                if int(gr) // 10 != int(gr - 100.0 * step * k * self.gwu_grow(s) / max(1.0, B["mo.grow"])) // 10:
                    self.structs_changed = True
                continue
            self.structs_changed = True
