"""김매기 (백여든여덟째 장 "김매기").

- 봄·여름·가을, 싹이 난 밭과 논엔 김(잡초)이 돋는다. 밭 Struct inv "김" = 0~B["kim.max"] 단계.
  5초마다 B["kim.chance"] × 분 확률로 한 단계씩 자라고, 여름엔 B["kim.summer"]배, 비 오면 B["kim.rain"]배 빨리 돋는다.
  유리 온실 밭은 김이 덜 돋는다(B["kim.onsil"]배).
- 김이 덮인 밭은 단계마다 B["kim.grow_cut"]씩 더디 자란다 (작물 자람 × kim_grow). 김이 꽉 차면(최고 단계)
  분마다 B["kim.choke"] 확률로 포기 하나가 숨이 막혀 시든다.
- 김매기(kim_weed{id}): 밭 곁(B["kim.reach"]m)에 쪼그려 앉아 김을 맨다 (B["kim.time"]초, 기운 B["kim.stamina"]).
  돌괭이가 있으면 B["kim.hoe"]단계, 맨손은 B["kim.hand"]단계가 뽑힌다. 뽑은 김은 단계마다 마른풀 1 (두엄 거리).
  남의 밭도 매 줄 수 있다 (주인에게 알림).
- 김매기 노래: B["kim.song_r"]m 안에서 다른 사람도 김을 매고 있으면 함께 노래를 부른다.
  둘 다 기운을 B["kim.song_stamina"] 돌려받고 기분이 좋아진다 (joy B["kim.joy"]초).
- 기록: kim_pulled(뽑은 단계), kim_songs, kim_lost(김에 숨 막혀 시든 포기).
"""
from ..config import B
from ..terrain import dist

KIM = "김"


def _planted(s):
    from .farming import planted
    return planted(s)


class KimmaeSystem:
    COMMANDS = {
        "kim_weed": ("_cmd_kim_weed", True),
    }

    def kim_grow(self, s):
        lv = s.inv.get(KIM, 0)
        return max(0.05, 1.0 - B["kim.grow_cut"] * lv) if lv else 1.0

    def kim_roll(self, s, step):
        """_step_farming 에서 자라는 밭·논마다 부른다."""
        if self.season == "겨울" and not s.inv.get("온실"):
            return
        crop, n = _planted(s)
        if not crop or n <= 0:
            return
        mins = step / 60.0
        lv = int(s.inv.get(KIM, 0))
        top = int(B["kim.max"])
        o = self.people.get(s.owner)
        if lv < top:
            k = B["kim.summer"] if self.season == "여름" else 1.0
            if self.weather in ("rain", "storm"):
                k *= B["kim.rain"]
            if s.inv.get("온실"):
                k *= B["kim.onsil"]
            k *= self.urung_kim(s)   # 우렁이 논 (urung.py)
            k *= self.duck_kim(s)   # 오리 논 (ori.py)
            k *= self.mo_kim(s)   # 줄 맞춰 모 낸 논 (monae.py)
            k *= self.gkb_kim(s)   # 개구리밥 (gaeguribap.py)
            k *= self.srr_kim(s)   # 써레질 (sseore.py)
            k *= self.hm_kim(o)   # 호미씻이 (homissi.py)
            if self.rng.random() < B["kim.chance"] * mins * k:
                s.inv[KIM] = lv + 1
                self.structs_changed = True
                if o and o.active and not o.bot and lv + 1 >= 2:
                    where = "논" if s.kind == "논" else "밭"
                    o.out.append({"k": "warn", "m": f"{where}에 김이 수북이 돋았다. 작물이 기를 못 편다. 곁에 앉아 김을 매자."})
            return
        if self.rng.random() < B["kim.choke"] * mins:
            s.inv[crop] = n - 1
            self.structs_changed = True
            if o:
                o.kim_lost = getattr(o, "kim_lost", 0) + 1
            if n - 1 <= 0:
                self._clear_field(s)
                if o and o.active:
                    o.out.append({"k": "warn", "m": "김이 밭을 뒤덮어 남은 포기마저 숨이 막혀 시들었다..."})
            elif o and o.active:
                o.out.append({"k": "warn", "m": f"김에 덮인 포기 하나가 볕을 못 봐 시들었다 (남은 포기 {n - 1}). 어서 김을 매자."})

    def _cmd_kim_weed(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind not in ("밭", "논") or dist(p.x, p.y, s.x, s.y) > B["kim.reach"]:
            return p.say("김을 맬 밭 곁에 서야 한다.")
        if not s.inv.get(KIM):
            return p.say("이 밭엔 맬 김이 없다. 깨끗하다.")
        if p.stamina < B["kim.stamina"]:
            return p.say("기운이 없어 쪼그려 앉기도 힘들다. 쉬었다 하자.")
        self._set_action(p, "kim", B["kim.time"], {"sid": s.id})

    def _kim_singers(self, p):
        r = B["kim.song_r"]
        return [q for q in self.people.values()
                if q is not p and q.alive and not q.downed and q.action and q.action.get("kind") == "kim"
                and dist(q.x, q.y, p.x, p.y) <= r]

    def _finish_kim(self, p, a):
        s = self.structs.get(a.get("sid"))
        if not s or not s.inv.get(KIM):
            return p.say("김이 벌써 다 뽑혀 있다.")
        lv = int(s.inv.get(KIM, 0))
        hoe = p.has("돌괭이")
        pull = min(lv, int(B["kim.hoe"] if hoe else B["kim.hand"]))
        left = lv - pull
        if left > 0:
            s.inv[KIM] = left
        else:
            s.inv.pop(KIM, None)
        self.structs_changed = True
        p.stamina = max(0.0, p.stamina - B["kim.stamina"])
        p.kim_pulled = getattr(p, "kim_pulled", 0) + pull
        got = p.add("마른풀", pull)
        msg = ("돌괭이로 고랑을 긁어 김을 뿌리째 뽑았다." if hoe else "손으로 김을 한 줌 한 줌 뽑았다.")
        msg += " 작물이 숨을 돌린다." if left <= 0 else f" 아직 김이 남았다 ({left}단계). 더 매자." + ("" if hoe else " 돌괭이가 있으면 빨리 맨다.")
        if got:
            msg += f" 뽑은 김을 말려 마른풀 {got}을(를) 챙겼다."
        msg += self.sbm_pulled(p, s, pull)   # 쇠비름 (soebireum.py)
        msg += self.mjn_bite(p, s)   # 물장군 (muljanggun.py)
        msg += self.mjr_find(p, s)   # 물자라 (muljara.py)
        singers = self._kim_singers(p)
        if singers:
            p.kim_songs = getattr(p, "kim_songs", 0) + 1
            p.stamina = min(100.0, p.stamina + B["kim.song_stamina"])
            p.joy = max(getattr(p, "joy", 0.0), B["kim.joy"])
            for q in singers:
                q.joy = max(getattr(q, "joy", 0.0), B["kim.joy"])
                q.stamina = min(100.0, q.stamina + B["kim.song_stamina"] * 0.5)
            msg += f" \"어럴럴 상사디야~\" {self.label_for(p, singers[0])}와(과) 김매기 노래를 주고받으니 허리 아픈 줄 모른다."
        o = self.people.get(s.owner)
        if o and o is not p and o.active:
            o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 우리 밭 김을 매 줬다."})
            msg += " 이웃 밭 김을 매 주었다."
        p.say(msg, "good")
