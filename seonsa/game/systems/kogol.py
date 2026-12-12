"""코골이 (오백마흔두째 장 "코골이").

- 잠든 밤마다 한 번 코를 골지 정한다 (kgl_rest 가 그 밤 처음 불릴 때).
  확률 = B["kgl.base"] + 고단함(몸살, gwaro.py)/100 × B["kgl.tired"] + (배가 B["kgl.full_at"] 넘게 부르면 B["kgl.full"]) + (취했으면 B["kgl.drunk"]).
  옆으로 누워 자면(kgl_side) 그 확률이 B["kgl.side"]배.
- 코를 골면 내 잠도 B["kgl.self"]배로 얕고, 곁(B["kgl.r"]m)에서 자는 다른 사람은 B["kgl.other"]배로 잠을 설친다.
- 곁에서 밤을 지킨 주민은 소리를 다 들었다: 아침에 깨면 그중 하나가 놀린다 (kgl_teased). 짝(혼례)이면 베개를 받쳐 준다
  (다음 밤 확률 반, kgl_pillow).
- 옆으로 누운 밤에 조용히 자면 kgl_quiet 가 쌓인다.
- 기록: kgl_n(곤 밤), kgl_teased, kgl_side, kgl_quiet.
"""
from ..config import B
from ..core import CYCLE
from ..terrain import dist


class KogolSystem:
    COMMANDS = {"kgl_side": ("_cmd_kgl_side", True)}

    def _kgl_key(self):
        return int(round(self.t / CYCLE))   # 한낮에 바뀐다 → 한 밤에 하나

    def _kgl_asleep(self, o):
        return o.alive and o.active and o.action and o.action["kind"] == "sleep"

    def kgl_odds(self, p):
        k = B["kgl.base"] + getattr(p, "fatigue", 0.0) / 100.0 * B["kgl.tired"]
        if p.hunger > B["kgl.full_at"]:
            k += B["kgl.full"]
        if hasattr(self, "drunk") and self.drunk(p):
            k += B["kgl.drunk"]   # 술 마신 밤 (sul.py)
        if getattr(p, "kgl_side", 0):
            k *= B["kgl.side"]
        if getattr(p, "kgl_pillow", None) == self._kgl_key():
            k *= 0.5
        return max(0.0, min(1.0, k))

    def _kgl_roll(self, p):
        key = self._kgl_key()
        if getattr(p, "kgl_key", None) != key:
            p.kgl_key = key
            p.kgl_on = 1 if self.rng.random() < self.kgl_odds(p) else 0
            p.kgl_heard = set()
        return p.kgl_on

    def kgl_rest(self, p):
        """sleep: 코를 골면 얕은 잠, 곁에서 누가 골아도 얕은 잠."""
        if p.bot:
            return 1.0
        k = 1.0
        if self._kgl_roll(p):
            k *= B["kgl.self"]
            for o in self.people.values():
                if o.bot and o.alive and o.active and not o.downed and dist(o.x, o.y, p.x, p.y) <= B["kgl.r"]:
                    p.kgl_heard.add(o.id)
        key = self._kgl_key()
        for o in self.people.values():
            if (o is not p and not o.bot and self._kgl_asleep(o) and getattr(o, "kgl_on", 0)
                    and getattr(o, "kgl_key", None) == key and dist(o.x, o.y, p.x, p.y) <= B["kgl.r"]):
                k *= B["kgl.other"]
                if getattr(p, "kgl_woke_key", None) != key:
                    p.kgl_woke_key = key
                    p.say(f"드르렁… 푸우… {o.name}의 코 고는 소리에 자꾸 잠이 깬다.", "info")
                break
        return k

    def kgl_wake(self, p):
        """sleep: 아침에 깼을 때"""
        if p.bot or getattr(p, "kgl_key", None) != self._kgl_key():
            return
        if not getattr(p, "kgl_on", 0):
            if getattr(p, "kgl_side", 0):
                p.kgl_quiet = getattr(p, "kgl_quiet", 0) + 1
            return
        p.kgl_on = 0
        p.kgl_n = getattr(p, "kgl_n", 0) + 1
        heard = [self.people[i] for i in getattr(p, "kgl_heard", ()) if i in self.people]
        p.kgl_heard = set()
        heard = [o for o in heard if o.alive and dist(o.x, o.y, p.x, p.y) <= B["kgl.r"] * 3]
        if not heard:
            if p.kgl_n <= 2:
                p.say("목이 칼칼하다. 밤새 입을 벌리고 잔 것 같다…", "info")
            return
        o = self.rng.choice(heard)
        p.kgl_teased = getattr(p, "kgl_teased", 0) + 1
        spouse = getattr(p, "spouse", None) == o.id or getattr(o, "spouse", None) == p.id
        if spouse:
            p.kgl_pillow = self._kgl_key() + 1
            p.say(f"{o.name}: \"밤새 드르렁드르렁… 오늘 밤엔 베개 좀 높여 줄게.\" (다음 밤 덜 곤다)", "info")
        else:
            lines = ("어젯밤 코 고는 소리에 호랑이가 온 줄 알았잖아!", "드르렁 푸우~ 밤새 장단 맞추느라 혼났네.",
                     "천둥 치는 줄 알았어. 옆으로 누워 자 봐, 우리 할머니가 그러면 덜 곤다더라.")
            p.say(f"{o.name}: \"{lines[(p.kgl_teased - 1) % len(lines)]}\" 얼굴이 화끈하다.", "info")
        if not getattr(p, "kgl_side", 0) and p.kgl_teased <= 2:
            p.say("(옆으로 누워 자면 코를 덜 곤다)", "info")

    def _cmd_kgl_side(self, p, msg):
        p.kgl_side = 0 if getattr(p, "kgl_side", 0) else 1
        p.say("이제부터 옆으로 돌아누워 자자. 무릎 사이에 팔 하나 끼고…" if p.kgl_side
              else "편하게 바로 누워 자자. (코를 골지도 모른다)", "info")
        return True

    def kgl_view(self, p):
        if p.bot:
            return None
        return [getattr(p, "kgl_n", 0), getattr(p, "kgl_side", 0), getattr(p, "kgl_teased", 0), getattr(p, "kgl_quiet", 0)]
