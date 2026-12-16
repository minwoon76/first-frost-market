"""분봉 (백일흔아홉째 장 "분봉").

- 봄, 벌이 든 벌통에 꿀이 B["bunbong.full"] 덩이 넘게 고이면 B["bunbong.every"]초마다 B["bunbong.chance"] 확률로
  여왕벌이 벌 떼 절반을 데리고 나와 곁의 나무에 주렁주렁 매달린다 (**분봉**, 벌통마다 한 해 한 번, inv "분봉"=해).
  벌 떼(self._swarms, 저장 안 함, 스냅샷 "sw")는 B["bunbong.secs"]초 동안 매달려 있다가 멀리 날아가 버린다.
- 벌 떼 받기(swarm_catch{i}): B["bunbong.reach"]m 안에서. 40m 안에 **빈 벌통**(벌 없는 내 벌통)이 있어야 한다.
  연기(횃불·타는 불, honey.hive_smoked)가 없으면 쏘인다 (B["hive.sting"]의 절반). 받으면 빈 벌통에 벌이 바로 깃든다.
- 분봉한 벌통은 꿀이 절반으로 준다.
- 기록: swarm_seen, swarm_caught, swarm_lost.
"""
from ..config import B
from ..terrain import dist

BOX = "벌통"


class BunbongSystem:
    COMMANDS = {
        "swarm_catch": ("_cmd_swarm_catch", True),
    }

    def init_bunbong(self):
        self._swarms = []
        self._bb_acc = 0.0

    def _step_bunbong(self, dt):
        if not hasattr(self, "_swarms"):
            self.init_bunbong()
        for sw in list(self._swarms):
            if self.t >= sw["until"]:
                self._swarms.remove(sw)
                o = self.people.get(sw["owner"])
                if o:
                    o.swarm_lost = getattr(o, "swarm_lost", 0) + 1
                    if o.active and not o.bot:
                        o.say("윙— 나무에 매달렸던 벌 떼가 하늘 높이 날아가 버렸다. 빈 벌통을 놓아 두었더라면…", "warn")
        self._bb_acc += dt
        if self._bb_acc < B["bunbong.every"]:
            return
        self._bb_acc = 0.0
        if self.season != "봄":
            return
        year = self.seol_year()
        for s in list(self.structs.values()):
            if s.kind != BOX or not s.inv.get("벌") or s.inv.get("꿀", 0) < B["bunbong.full"] or s.inv.get("분봉") == year:
                continue
            if self.rng.random() >= B["bunbong.chance"]:
                continue
            s.inv["분봉"] = year
            s.inv["꿀"] = s.inv.get("꿀", 0) // 2
            self.structs_changed = True
            tree = None
            bd = 15.0
            for r in self.res.values():
                if r.kind == "tree":
                    d = dist(r.x, r.y, s.x, s.y)
                    if d < bd:
                        bd, tree = d, r
            x, y = (tree.x + 0.6, tree.y - 0.2) if tree else (s.x + 3, s.y - 1)
            self._swarms.append({"id": self.nid(), "x": x, "y": y, "owner": s.owner, "until": self.t + B["bunbong.secs"]})
            o = self.people.get(s.owner)
            if o:
                o.swarm_seen = getattr(o, "swarm_seen", 0) + 1
                if o.active and not o.bot:
                    o.say("윙윙윙! 벌통에서 벌 떼가 한꺼번에 쏟아져 나와 곁의 나뭇가지에 주렁주렁 매달렸다. 분봉이다! 빈 벌통을 놓고 받아 오자.", "good")

    def swarm_view(self, vx, vy):
        return [[sw["id"], round(sw["x"], 1), round(sw["y"], 1), round(sw["until"] - self.t)] for sw in getattr(self, "_swarms", [])
                if vx is None or (abs(sw["x"] - vx) < 90 and abs(sw["y"] - vy) < 90)]

    def empty_box(self, p, rng=40.0):
        best, bd = None, rng
        for s in self.structs.values():
            if s.kind == BOX and s.owner == p.id and not s.inv.get("벌"):
                d = dist(s.x, s.y, p.x, p.y)
                if d < bd:
                    bd, best = d, s
        return best

    def _cmd_swarm_catch(self, p, msg):
        sw = next((x for x in getattr(self, "_swarms", []) if x["id"] == msg.get("i")), None)
        if not sw or dist(sw["x"], sw["y"], p.x, p.y) > B["bunbong.reach"]:
            return p.say("벌 떼가 너무 멀다.")
        box = self.empty_box(p)
        if not box:
            return p.say("받아 둘 빈 벌통이 곁에 없다. 벌통을 하나 더 만들어 놓자 (40m 안).")
        self._swarms.remove(sw)
        box.inv.pop("벌집듦", None)
        box.inv["벌"] = 1
        box.inv["고임"] = 0
        self.structs_changed = True
        p.swarm_caught = getattr(p, "swarm_caught", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), 120.0)
        if self.hive_smoked(p):
            p.say("연기로 벌을 달래며 매달린 벌 떼를 통째로 털어 빈 벌통에 옮겼다. 벌통이 하나 늘었다!", "good")
        else:
            p.hp = max(1.0, p.hp - B["hive.sting"] * 0.5)
            p.hive_stings = getattr(p, "hive_stings", 0) + 1
            p.say("따끔따끔! 연기 없이 벌 떼를 털다 여러 방 쏘였다. 그래도 빈 벌통에 옮겼다. 벌통이 하나 늘었다.", "warn")
        if sw["owner"] != p.id:
            o = self.people.get(sw["owner"])
            if o and o.active and not o.bot:
                o.say(f"{self.label_for(o, p)}이(가) 우리 벌통에서 나간 벌 떼를 받아 갔다.", "info")
