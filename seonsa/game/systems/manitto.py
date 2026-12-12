"""마니또 (사백아흔다섯째 장 "마니또").

- 아는 주민이 있으면 낮에 마니또가 정해진다: 내가 몰래 챙겨 줄 주민 하나 (p.mnt). B["mnt.days"]일 동안.
  - 주민마다 좋아하는 것이 있다 (LIKES 가운데 하나, 사람마다 고정). 마니또 쪽지에 적혀 있다.
- 그 주민 곁(B["mnt.reach"]m)에서 몰래 선물을 놓는다 (mnt_gift{item}). 하루 한 번.
  - 들킬 수도 있다 (B["mnt.seen"]). 둘레에 다른 사람이 있으면 더 잘 들킨다 (사람마다 +B["mnt.crowd"]).
  - 좋아하는 것이면 더 기뻐한다.
- 나에게도 누군가의 마니또가 있다: 기간 가운데 하루, 가방에 몰래 선물이 들어 있다 (누군지는 마지막 날에).
- 마지막 날(기간이 끝나면) 밝힌다: 들키지 않고 하나라도 줬으면 주민이 깜짝 놀라 크게 기뻐한다
  (조가비 B["mnt.prize"], 주민과 가까워짐 helped +B["mnt.bond"]). 들켰으면 웃고 넘어간다 (+1). 안 줬으면 서운해한다.
- 기록: mnt(지금 판), mnt_rounds, mnt_secret(들키지 않고 끝낸 판), mnt_gifts, mnt_got.
"""
import zlib

from ..config import B
from ..core import CYCLE
from ..terrain import dist

LIKES = ("열매", "조가비", "나물", "물고기", "도토리", "솔방울", "꿀", "버섯", "군밤")
BACK = (("열매", 3), ("도토리", 4), ("조가비", 2), ("군밤", 1), ("솔방울", 3))


def like_of(bot_id):
    return LIKES[zlib.crc32(f"like:{bot_id}".encode()) % len(LIKES)]


class ManittoSystem:
    COMMANDS = {"mnt_gift": ("_cmd_mnt_gift", True)}

    def mnt_view(self, p):
        m = getattr(p, "mnt", None)
        if not m:
            return None
        left = max(0, int((m["end"] - self.t) / CYCLE * 24))   # 남은 시간(시)
        return [m["bot"], m["bname"], m["like"], m["gifts"], 1 if m["caught"] else 0,
                1 if m.get("gday") == self.day_no else 0, left]

    def mnt_can_gift(self, p):
        m = getattr(p, "mnt", None)
        if not m or m.get("gday") == self.day_no:
            return []
        return [k for k in dict.fromkeys((m["like"],) + LIKES) if p.inv.get(k)][:3]

    def _mnt_known_bots(self, p):
        return [o for o in self.people.values() if o.bot and o.alive and o.id in p.known]

    def _cmd_mnt_gift(self, p, msg):
        m = getattr(p, "mnt", None)
        if not m:
            return p.say("마니또 쪽지가 없다.")
        if m.get("gday") == self.day_no:
            return p.say("오늘은 벌써 몰래 놓고 왔다. 너무 자주 가면 들킨다.")
        item = str(msg.get("item") or "")
        if item not in LIKES or not p.inv.get(item):
            return p.say("놓을 선물이 없다.")
        o = self.people.get(m["bot"])
        if not o or not o.alive or dist(o.x, o.y, p.x, p.y) > B["mnt.reach"]:
            return p.say(f"{m['bname']} 곁에 가야 몰래 놓을 수 있다.")
        p.inv[item] -= 1
        if p.inv[item] <= 0:
            del p.inv[item]
        m["gday"] = self.day_no
        m["gifts"] += 1
        m["liked"] = m.get("liked", 0) + (1 if item == m["like"] else 0)
        p.mnt_gifts = getattr(p, "mnt_gifts", 0) + 1
        crowd = sum(1 for q in self.people.values() if q is not p and q is not o and q.alive and q.present
                    and dist(q.x, q.y, p.x, p.y) <= 8)
        if self.rng.random() < B["mnt.seen"] + crowd * B["mnt.crowd"]:
            m["caught"] = True
            p.say(f"{item}을(를) 슬쩍 놓다가 {m['bname']}과(와) 눈이 마주쳤다! \"어? 너였어?\" 들켰다…", "info")
        elif item == m["like"]:
            p.say(f"{m['bname']}이(가) 고개 돌린 틈에 좋아하는 {item}을(를) 놓았다. {m['bname']}: \"어? 누가 두고 갔지? 내가 이거 좋아하는 걸 어떻게…\"", "good")
        else:
            p.say(f"{m['bname']}이(가) 모르게 {item}을(를) 놓았다. {m['bname']}: \"누구지? 고마워라.\"", "good")
        return True

    def _mnt_start(self, p, bots):
        o = bots[int(self.rng.random() * len(bots)) % len(bots)]
        back = bots[int(self.rng.random() * len(bots)) % len(bots)]
        days = max(1, int(B["mnt.days"]))
        p.mnt = {"bot": o.id, "bname": o.name, "like": like_of(o.id), "gifts": 0, "caught": False,
                 "end": self.t + days * CYCLE, "back": back.id, "bkname": back.name,
                 "bday": self.day_no + int(self.rng.random() * days) % days, "bdone": False}
        p.mnt_rounds = getattr(p, "mnt_rounds", 0) + 1
        p.say(f"마니또 쪽지를 뽑았다: '{o.name}'. {days}일 동안 몰래 챙겨 주자. ({o.name}은(는) {like_of(o.id)}을(를) 좋아한다)", "info")

    def _mnt_end(self, p):
        m = p.mnt
        p.mnt = None
        o = self.people.get(m["bot"])
        bond = 0
        if m["gifts"] and not m["caught"]:
            bond = int(B["mnt.bond"])
            n = int(B["mnt.prize"])
            if n > 0:
                p.inv["조가비"] = p.inv.get("조가비", 0) + n
            p.mnt_secret = getattr(p, "mnt_secret", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["mnt.joy"])
            p.say(f"마니또를 밝혔다! {m['bname']}: \"선물 놓고 간 게 너였어?! 몰랐어, 정말 고마워!\" (조가비 {n})", "good")
            self.broadcast(f"{m['bname']}이(가) 자기 마니또가 {p.name}였다며 깜짝 놀랐다.", "info", p.x, p.y, 20)
        elif m["gifts"]:
            bond = 1
            p.say(f"마니또를 밝혔다. {m['bname']}: \"진작 알았지! 그래도 고마워.\"", "info")
        else:
            p.say(f"마니또 날이 끝났다. {m['bname']}은(는) 자기 마니또가 누군지 끝내 몰랐다. 조금 서운한 눈치다.", "info")
        if o and o.bot and isinstance(getattr(o.bot, "helped", None), dict) and bond:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + bond
        if m.get("bdone"):
            p.say(f"그리고 내 마니또는… {m['bkname']}였다! \"눈치챘어?\"", "good")

    def _step_manitto(self, dt):
        self._mnt_acc = getattr(self, "_mnt_acc", 0.0) + dt
        if self._mnt_acc < 5.0:
            return
        self._mnt_acc = 0.0
        if self.dark > 0.5:
            return
        for p in self.people.values():
            if p.bot or not p.alive or not p.present or not p.active:
                continue
            m = getattr(p, "mnt", None)
            if not m:
                if getattr(p, "mnt_next", 0.0) > self.t:
                    continue
                bots = self._mnt_known_bots(p)
                if bots:
                    self._mnt_start(p, bots)
                continue
            if self.t >= m["end"]:
                self._mnt_end(p)
                p.mnt_next = self.t + B["mnt.rest"] * CYCLE
                continue
            if not m["bdone"] and self.day_no >= m["bday"]:
                m["bdone"] = True
                item, n = BACK[int(self.rng.random() * len(BACK)) % len(BACK)]
                p.inv[item] = p.inv.get(item, 0) + n
                p.mnt_got = getattr(p, "mnt_got", 0) + 1
                p.say(f"가방을 열어 보니 누군가 몰래 {item} {n}개를 넣어 두었다. 내 마니또일까?", "good")
