"""나이테 (오백여섯째 장 "나이테").

- 도끼로 장작을 패다 나무가 다 넘어가면 그루터기가 남는다 (naite_felled, gathering). B["nyt.secs"]초 안에 곁에서
  나이테를 세면(nyt_read) 그 나무의 나이를 안다. 처음 세면 "테 사이가 넓은 쪽이 해 드는 남쪽"이라는 걸 깨친다 (nyt_known).
  - 바깥 테가 좁으면 요 몇 해 겨울이 혹독했다는 뜻. 오래된 나무(B["nyt.old"]해 넘게)면 마음이 숙연해진다 (기쁨).
- 깨친 사람은 황사·안개·눈보라로 앞이 안 보일 때, 곁(B["nyt.r"]m)의 나무 둥치를 보고 방향을 잡는다 (nyt_orient):
  B["nyt.dir_secs"]초 동안 지남철 없이도 헤매지 않는다 (compass_speed 에서 nyt_dir).
- 기록: nyt_count(센 나이테), nyt_oldest, nyt_known, nyt_orients, nyt_stump(지금 그루터기, 저장 안 함), nyt_dir_until.
"""
import zlib

from ..config import B
from ..terrain import dist


class NaiteSystem:
    COMMANDS = {"nyt_read": ("_cmd_nyt_read", True), "nyt_orient": ("_cmd_nyt_orient", True)}

    def naite_felled(self, p, r, item):
        if p.bot or r.kind != "tree" or item != "장작" or r.amt >= 2:
            return
        age = 20 + zlib.crc32(f"nyt:{r.id}".encode()) % 230
        p.nyt_stump = [round(r.x, 1), round(r.y, 1), age, self.t, r.id]
        # 재미 시험: 장작 패는 동안 나무마다 같은 긴 글이 떠 알림이 이것으로 도배됐다 (r34 308일째 300줄에 21번).
        # 나이테를 몇 번 세어 본 뒤엔 짧게, 그것도 B["nyt.say_gap"]초에 한 번만
        if getattr(p, "nyt_count", 0) >= 3:
            if self.t - getattr(p, "_nyt_said", -1e9) < B["nyt.say_gap"]:
                return
            p._nyt_said = self.t
            p.say("우지끈… 나무가 넘어갔다.", "info")
            return
        # 재미 시험: 나이테를 안 세는 사람은 장작 팰 때마다 긴 글 (r34 스물한째 한 시간에 29번) → 긴 글도 say_gap 에 한 번
        if self.t - getattr(p, "_nyt_said", -1e9) < B["nyt.say_gap"]:
            return
        p._nyt_said = self.t
        p.say("우지끈… 나무가 넘어갔다. 그루터기에 동그란 나이테가 촘촘하다.", "info")

    def nyt_stump_view(self, p):
        s = getattr(p, "nyt_stump", None)
        if not s or self.t - s[3] > B["nyt.secs"] or dist(s[0], s[1], p.x, p.y) > B["nyt.reach"]:
            return None
        return [s[0], s[1]]

    def nyt_dir(self, p):
        return getattr(p, "nyt_dir_until", 0.0) > self.t

    def nyt_can_orient(self, p):
        if p.bot or not getattr(p, "nyt_known", False) or self.nyt_dir(p) or not self.whiteout() or self.in_shelter(p.x, p.y):
            return False
        if p.has("지남철"):
            return False
        return bool(self.res_near(p.x, p.y, B["nyt.r"], "tree", need_amt=False))

    def _cmd_nyt_read(self, p, msg):
        s = getattr(p, "nyt_stump", None)
        if not self.nyt_stump_view(p):
            return p.say("곁에 갓 벤 그루터기가 없다.")
        p.nyt_stump = None
        age = s[2]
        p.nyt_count = getattr(p, "nyt_count", 0) + 1
        p.nyt_oldest = max(getattr(p, "nyt_oldest", 0), age)
        harsh = zlib.crc32(f"nytw:{s[4]}:{self.day_no // 6}".encode()) % 3 == 0
        msg_ = f"하나, 둘, 셋… 나이테가 {age}개. 이 나무는 {age}살이었다."
        if harsh:
            msg_ += " 바깥 테 몇 줄이 유난히 좁다. 요 몇 해 겨울이 혹독했던 모양이다."
        if age >= B["nyt.old"]:
            p.joy = max(getattr(p, "joy", 0.0), B["nyt.joy"])
            msg_ += " 내가 오기 훨씬 전, 아니 열차가 생기기도 전부터 여기 서 있던 나무다. 괜히 숙연해진다."
        if not getattr(p, "nyt_known", False):
            p.nyt_known = True
            msg_ += " 가만 보니 테 사이가 한쪽만 넓다. 해가 잘 드는 남쪽으로 더 자란 것이다. 눈보라 속에서도 나무를 보면 방향을 알겠다!"
        p.say(msg_, "good")
        return True

    def _cmd_nyt_orient(self, p, msg):
        if not self.nyt_can_orient(p):
            return p.say("지금은 나무를 보고 방향을 잡을 수 없다.")
        p.nyt_dir_until = self.t + B["nyt.dir_secs"]
        p.nyt_orients = getattr(p, "nyt_orients", 0) + 1
        p.say("곁 나무 둥치를 쓸어 보니 이끼 낀 쪽이 북쪽, 가지가 무성한 쪽이 남쪽이다. 이제 어디로 가야 할지 알겠다.", "good")
        return True
