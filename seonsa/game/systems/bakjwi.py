"""박쥐 (육백셋째 장 "박쥐").

- 동굴(132장) 굴마다 박쥐 떼가 산다. 봄·여름·가을 해 질 녘(해 지기 B["bat.before"]초 전부터 진 뒤 B["bat.after"]초까지)
  굴 어귀에서 박쥐 떼가 까맣게 쏟아져 나와 강 위로 날아간다.
- 박쥐 구경(bat_watch, 박쥐가 사는 굴에서 B["bat.zone"]m 안 — 박쥐 떼가 마을 하늘까지 날아온다, 해 질 녘, 하루 한 번): 기쁨 B["bat.joy"]초. 처음이면 마을 이야기에 남는다.
  곁(B["bat.with"]m)에 아는 이웃이 있으면 "머리카락에 붙는대!" 하고 움찔하다 같이 본다 (하루 한 번 정 +1).
- 박쥐는 밤마다 모기를 잡아먹는다: 박쥐가 사는 굴에서 B["bat.zone"]m 안이면 모기가 B["bat.mosq"]배로만 문다 (mosquito, bat_mosq).
- 그런데 봄·여름·가을에 횃불 들고 굴 속을 살피면(cave_explore, 박쥐똥을 긁어 온다) 박쥐 떼가 놀라 달아나
  B["bat.days"]일 동안 그 굴이 빈다 (w.bat_gone[굴] = 돌아오는 날, 저장 안 함) — 거름이냐, 모기 없는 밤이냐.
  겨울엔 겨울잠이라 날아가지 않는다.
- 기록: bat_day, bat_watches, bat_scared(놀래킨 번), bat_cheer_day.
"""
from ..config import B
from ..terrain import DAY_LEN, dist


class BakjwiSystem:
    COMMANDS = {"bat_watch": ("_cmd_bat_watch", True)}

    def bat_home(self, i):
        return getattr(self, "bat_gone", {}).get(i, 0) <= self.day_no

    def bat_dusk(self):
        tod = self.tod
        return self.season != "겨울" and DAY_LEN - B["bat.before"] <= tod <= DAY_LEN + B["bat.after"]

    def bat_mosq(self, p):
        """mosquito: 박쥐가 사는 굴 곁은 모기가 덜 문다."""
        if self.season == "겨울":
            return 1.0
        for i, (x, y) in enumerate(getattr(self, "caves", ())):
            if self.bat_home(i) and dist(x, y, p.x, p.y) <= B["bat.zone"]:
                return B["bat.mosq"]
        return 1.0

    def bat_disturb(self, p, i):
        """cave._finish_cave: 봄·여름·가을에 굴 속을 뒤지면 박쥐가 달아난다."""
        if self.season == "겨울" or not self.bat_home(i):
            return
        if not hasattr(self, "bat_gone"):
            self.bat_gone = {}
        self.bat_gone[i] = self.day_no + int(B["bat.days"])
        p.bat_scared = getattr(p, "bat_scared", 0) + 1
        p.say(f"푸드드득! 횃불에 놀란 박쥐 떼가 한꺼번에 굴 밖으로 쏟아져 나갔다. {int(B['bat.days'])}일은 안 돌아오겠다... 그동안 이 근처 모기가 들끓겠다.", "warn")

    def _cmd_bat_watch(self, p, msg):
        i = self.cave_near(p.x, p.y, B["bat.zone"])
        if i is None:
            return p.say("이 근처엔 박쥐 굴이 없다.") or True
        if self.season == "겨울":
            return p.say("박쥐는 굴 천장에 거꾸로 매달려 겨울잠을 잔다. 조용히 두자.") or True
        if not self.bat_dusk():
            return p.say("박쥐는 해 질 녘에 나온다. 그때 다시 오자.") or True
        if not self.bat_home(i):
            return p.say("굴이 조용하다. 횃불에 놀란 박쥐 떼가 아직 안 돌아왔다.", "warn") or True
        if getattr(p, "bat_day", None) == self.day_no:
            return p.say("오늘은 이미 박쥐 떼가 나가는 걸 봤다.") or True
        p.bat_day = self.day_no
        p.bat_watches = getattr(p, "bat_watches", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["bat.joy"])
        self._bat_cheer(p)
        p.say("노을 진 하늘에 박쥐 떼가 까맣게 몰려온다! 찍찍, 파닥파닥 머리 위를 휙휙 가른다. 굴에서 나와 모기 잡으러 가는 길이다.", "good")
        if p.bat_watches == 1:
            self.chr_add(f"{p.name}이(가) 해 질 녘 굴에서 쏟아져 나오는 박쥐 떼를 봤다")
        return True

    def _bat_cheer(self, p):
        if getattr(p, "bat_cheer_day", None) == self.day_no:
            return
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            if dist(o.x, o.y, p.x, p.y) <= B["bat.with"]:
                p.bat_cheer_day = self.day_no
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                o.say("으악, 머리카락에 붙는대! ...어, 그냥 지나가네. 모기 잡으러 가는구나.")
                return

    def bat_view(self, p):
        """[[x, y, 사나, 박쥐 하늘 안]], 해 질 녘(1/0), 오늘 봄 — 봄·여름·가을 굴 B["bat.show"]m 안."""
        if p.bot or self.season == "겨울":
            return None
        cs = []
        for i, (x, y) in enumerate(getattr(self, "caves", ())):
            d = dist(x, y, p.x, p.y)
            if d <= B["bat.show"]:
                cs.append([x, y, 1 if self.bat_home(i) else 0, 1 if d <= B["bat.zone"] else 0])
        if not cs:
            return None
        return [cs, 1 if self.bat_dusk() else 0, 1 if getattr(p, "bat_day", None) == self.day_no else 0]
