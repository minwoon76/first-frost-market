"""기록: 오래 산 사람, 먼저 간 사람들, 발명, 마을."""


class RecordSystem:
    COMMANDS = {
        "records": ("_cmd_records", False),
    }

    def init_records(self):
        self.inventions = []       # 이 땅의 발명 기록
        self.lives = []            # 죽은 사람들의 기록

    def _cmd_records(self, p, msg):
        p.out.append({"k": "records", "data": self.records()})

    def record_life(self, p, cause):
        self.lives.append({"name": p.name, "job": p.job, "lived": round(self.t - p.born), "cause": cause,
                           "nights": p.nights, "day": self.day_no, "bot": p.bot is not None})
        self.lives.sort(key=lambda e: -e["lived"])
        del self.lives[30:]

    def records(self):
        alive = sorted(([p.name, p.job, round(self.t - p.born), p.nights, p.bot is not None]
                        for p in self.people.values() if p.alive and not p.waiting_train),
                       key=lambda e: -e[2])
        return {"alive": alive[:10], "dead": self.lives[:10], "inventions": self.inventions,
                "villages": [[v["name"], v["founder_name"], len(v["members"]), v["day"]] for v in self.villages.values()]}
