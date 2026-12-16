"""까치 (백마흔다섯째 장 "까치밥").

- 나무 곁(B["kkachi.reach"]m)에서 감 1이나 열매 2를 가지 끝에 남겨 두면(kkachi_feed) 까치가 날아와 단골이 된다:
  B["kkachi.days"]일 동안 까치가 곁을 따라다닌다 (kkachi_until, 저장). 다시 먹이면 날이 늘어난다.
- 은혜 갚는 까치:
  - 봄·여름 풀숲에서 독사가 나오려 하면 B["kkachi.snake"] 확률로 까치가 먼저 쪼아 쫓는다 (snake_rustle, kkachi_snakes).
  - 낮에 호랑이가 B["kkachi.tiger"]m 안에 오면 깍깍 요란하게 울어 알린다 (분에 한 번, kkachi_warns).
- 기록: kkachi_feeds, kkachi_snakes, kkachi_warns.
"""
import math

from ..config import B
from ..terrain import CYCLE, dist


class KkachiSystem:
    COMMANDS = {
        "kkachi_feed": ("_cmd_kkachi_feed", True),
    }

    def init_kkachi(self):
        self._kk_acc = 0.0

    def kkachi_friend(self, p):
        return self.t < getattr(p, "kkachi_until", 0.0)

    def _cmd_kkachi_feed(self, p, msg):
        if not self.res_near(p.x, p.y, B["kkachi.reach"], kind="tree", need_amt=False):
            return p.say("까치밥은 나무 가지 끝에 남겨 둔다. 나무 곁으로 가자.")
        if p.inv.get("감", 0) >= 1:
            p.take("감", 1)
            what = "감 하나"
        elif p.inv.get("열매", 0) >= 2:
            p.take("열매", 2)
            what = "열매 두 알"
        else:
            return p.say("까치밥으로 남길 감 하나나 열매 두 알이 없다.")
        p.kkachi_until = max(self.t, getattr(p, "kkachi_until", 0.0)) + B["kkachi.days"] * CYCLE
        p.kkachi_feeds = getattr(p, "kkachi_feeds", 0) + 1
        p.say(f"가지 끝에 {what}을(를) 까치밥으로 남겼다. 깍깍! 까치 한 마리가 내려앉아 쪼더니 곁을 맴돈다.", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 나무에 까치밥을 남겼다.", p.x, p.y)

    def kkachi_snake(self, p):
        """독사가 나오려 할 때 까치가 먼저 쫓으면 True"""
        if not self.kkachi_friend(p) or self.rng.random() >= B["kkachi.snake"]:
            return False
        p.kkachi_snakes = getattr(p, "kkachi_snakes", 0) + 1
        p.out.append({"k": "good", "m": "깍깍깍! 까치가 풀숲에 내리꽂혀 무언가를 쪼아 댔다. 독사가 꼬리를 감추고 달아난다. 까치가 은혜를 갚았다."})
        return True

    def kkachi_view(self, vx, vy):
        return [p.id for p in self.people.values() if p.active and p.alive and self.kkachi_friend(p)
                and (vx is None or (abs(p.x - vx) < 90 and abs(p.y - vy) < 90))]

    def _step_kkachi(self, dt):
        self._kk_acc += dt
        if self._kk_acc < 3.0:
            return
        self._kk_acc = 0.0
        if self.dark > 0.5:
            return
        for p in self.people.values():
            if not p.alive or not p.present or p.bot or not self.kkachi_friend(p) or self.t - getattr(p, "_kk_warn_t", -1e9) < 60:
                continue
            for tg in self.tigers.values():
                if tg.state in ("home", "trapped") or dist(tg.x, tg.y, p.x, p.y) > B["kkachi.tiger"]:
                    continue
                p._kk_warn_t = self.t
                p.kkachi_warns = getattr(p, "kkachi_warns", 0) + 1
                a = math.degrees(math.atan2(tg.y - p.y, tg.x - p.x))
                side = "동" if -45 <= a < 45 else "남" if 45 <= a < 135 else "북" if -135 <= a < -45 else "서"
                p.out.append({"k": "danger", "m": f"까치가 머리 위에서 깍깍깍 요란하게 운다! {side}쪽 숲에 맹수가 있다. 불가나 집 쪽으로 물러서자."})
                break
