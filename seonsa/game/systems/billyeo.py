"""빌려주기 (오백스물한째 장 "빌려주기").

- 연장을 아는 주민(B["brw.r"]m 곁)에게 빌려줄 수 있다 (brw_lend{id, item}). 주민 하나에 한 번에 하나.
  이튿날이 되면 주민이 연장을 돌려주러 오고, 그걸로 일한 몫 일부를 답례로 얹어 준다 (LEND 표). 정 B["brw.bond"].
  …그런데 손버릇 나쁜 주민(thief)은 B["brw.keep"] 확률로 '잃어버렸다'며 안 돌려준다. 곁에 가서 따지면 (brw_back{id})
  B["brw.back"] 확률로 머쓱하게 내놓는다.
- 아는 주민에게 연장을 빌릴 수도 있다 (brw_ask{id, item}). 고마움(helped)이 있거나 B["brw.trust"] 확률이면 빌려준다.
  이튿날 해 지기 전까지 곁에 가서 돌려줘야 한다 (brw_return). 늦으면 그 주민이 서운해한다 (memory_bad +1 → 소문, 520장).
- 기록: brw_out [[봇, 물건, 날]], brw_owe {bot, bname, item, day, late}, brw_lent, brw_back_n, brw_lost, brw_borrowed, brw_returned.
"""
from ..config import B
from ..terrain import dist

LEND = {"돌도끼": ("장작", 3), "구리 도끼": ("장작", 4), "쇠도끼": ("장작", 5), "돌날": ("열매", 3), "낚싯대": ("물고기", 2),
        "족대": ("물고기", 2), "통발": ("물고기", 2), "바구니": ("열매", 4), "소쿠리": ("열매", 4), "망태기": ("열매", 4),
        "돌괭이": ("감자", 2), "쟁기": ("감자", 3), "활": ("생고기", 1), "지게": ("나뭇가지", 4), "물지게": ("나뭇가지", 3),
        "수레": ("나뭇가지", 5), "사다리": ("열매", 3), "청동 낫": ("마른풀", 4)}
ASKABLE = ("돌도끼", "낚싯대", "바구니", "돌괭이", "지게", "족대")


class BillyeoSystem:
    COMMANDS = {"brw_lend": ("_cmd_brw_lend", True), "brw_back": ("_cmd_brw_back", True),
                "brw_ask": ("_cmd_brw_ask", True), "brw_return": ("_cmd_brw_return", True)}

    def _brw_bot(self, p, bid):
        o = self.people.get(bid)
        if not o or not o.bot or not o.alive or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["brw.r"]:
            return None
        return o

    def brw_near(self, p):
        """곁의 아는 주민 id (빌려주기·빌리기 대상)."""
        if p.bot:
            return None
        best, bd = None, 30.0
        for o in self.people.values():
            if o.bot and o.alive and o.active and not o.downed and o.id in p.known:
                d = dist(o.x, o.y, p.x, p.y)
                if d < bd:
                    best, bd = o.id, d
        return best

    def brw_lendable(self, p):
        """여벌 있는 것 먼저, 도끼·낚싯대처럼 살림에 꼭 쓰는 건 뒤로."""
        ks = [k for k in LEND if p.inv.get(k)]
        return sorted(ks, key=lambda k: (p.inv.get(k, 0) < 2, k in ("돌도끼", "구리 도끼", "쇠도끼", "낚싯대", "활")))

    def brw_view(self, p):
        owe = getattr(p, "brw_owe", None)
        return {"out": [[x[0], x[1], 1 if x[2] < self.day_no - 50 else 0] for x in (getattr(p, "brw_out", None) or [])],
                "owe": [owe["bot"], owe["item"], owe["day"], 1 if owe.get("late") else 0, owe["bname"]] if owe else None}

    def _cmd_brw_lend(self, p, msg):
        o = self._brw_bot(p, msg.get("id"))
        if not o:
            return p.say("빌려줄 이웃이 곁에 없다.")
        item = msg.get("item")
        if item not in LEND or not p.inv.get(item):
            return p.say("빌려줄 만한 연장이 아니다.")
        out = list(getattr(p, "brw_out", None) or [])
        if any(x[0] == o.id for x in out):
            return p.say(f"{o.name}은(는) 아직 빌려 간 걸 안 돌려줬다.")
        if not p.take(item):
            return p.say("가방에 없다.")
        out.append([o.id, item, self.day_no])
        p.brw_out = out
        p.brw_lent = getattr(p, "brw_lent", 0) + 1
        if self.djn_stamp(p, o.id):   # 도장 (dojang.py)
            p.say(f"{o.name}에게 {item}을(를) 빌려주고 한지에 차용증을 써서 도장을 꾹 찍어 받았다. {o.name}: \"아이고, 이렇게까지… 내일 꼭 돌려줄게요.\"", "info")
            return True
        p.say(f"{o.name}에게 {item}을(를) 빌려주었다. {o.name}: \"고마워요! 내일 꼭 돌려줄게요.\"", "info")
        return True

    def _step_billyeo(self, dt):
        self._brw_t = getattr(self, "_brw_t", 0.0) + dt
        if self._brw_t < 5.0:
            return
        self._brw_t = 0.0
        for p in self.people.values():
            if p.bot or not p.alive:
                continue
            if getattr(p, "brw_out", None) and p.active and not self.is_night:
                self._brw_returns(p)
            owe = getattr(p, "brw_owe", None)
            if owe and not owe.get("late") and (self.day_no > owe["day"] + 1 or (self.day_no == owe["day"] + 1 and self.is_night)):
                owe["late"] = 1
                o = self.people.get(owe["bot"])
                if o and o.bot:
                    o.bot.memory_bad[p.id] = o.bot.memory_bad.get(p.id, 0) + 1
                p.say(f"{owe['bname']}에게 빌린 {owe['item']}… 오늘까지 돌려준다고 했는데! {owe['bname']}이(가) 서운해할 것이다.", "warn")

    def _brw_returns(self, p):
        keep = []
        for bid, item, day in p.brw_out:
            if day >= self.day_no:
                keep.append([bid, item, day])
                continue
            o = self.people.get(bid)
            if not o or not o.alive or not o.bot:
                p.brw_lost = getattr(p, "brw_lost", 0) + 1
                p.say(f"빌려준 {item}은(는) 끝내 돌아오지 않았다.", "warn")
                continue
            if day == self.day_no - 1 and o.bot.role == "thief" and self.djn_sealed(p, bid):   # 도장 찍은 차용증 (dojang.py)
                self.djn_clear(p, bid, saved=True)
                p.add(item)
                p.brw_back_n = getattr(p, "brw_back_n", 0) + 1
                p.say(f"{o.name}이(가) 쭈뼛쭈뼛 {item}을(를) 돌려준다. 도장 찍힌 차용증 앞에선 잡아뗄 수가 없나 보다.", "good")
                continue
            if day == self.day_no - 1 and o.bot.role == "thief" and self.rng.random() < B["brw.keep"]:
                keep.append([bid, item, day - 100])   # '잃어버렸다' (따지면 돌려받을 수도)
                p.say(f"{o.name}: \"그 {item}… 어디 뒀더라? 잃어버렸나 봐요, 헤헤.\" (곁에 가서 따져 볼까?)", "warn")
                continue
            if day < self.day_no - 50:   # 잃어버렸다던 것
                keep.append([bid, item, day])
                continue
            self.djn_clear(p, bid)
            p.add(item)
            gift, n = LEND[item]
            got = p.add(gift, n)
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["brw.bond"])
            p.brw_back_n = getattr(p, "brw_back_n", 0) + 1
            p.say(f"{o.name}이(가) {item}을(를) 돌려주러 왔다. \"덕분에 일이 술술 풀렸어요!\" 답례로 {gift} {got}개도 얹어 준다.", "good")
        p.brw_out = keep

    def _cmd_brw_back(self, p, msg):
        o = self._brw_bot(p, msg.get("id"))
        out = list(getattr(p, "brw_out", None) or [])
        lost = [x for x in out if o and x[0] == o.id and x[2] < self.day_no - 50]
        if not o or not lost:
            return p.say("따질 일이 없다.")
        x = lost[0]
        if self.djn_sealed(p, o.id):   # 도장 찍은 차용증 (dojang.py)
            self.djn_clear(p, o.id, saved=True)
            out.remove(x)
            p.brw_out = out
            p.add(x[1])
            p.say(f"도장 찍힌 차용증을 내밀었다. {o.name}: \"…여, 여기 있어요.\" 얼굴이 빨개져서 {x[1]}을(를) 내놓는다.", "good")
            return True
        if self.rng.random() < B["brw.back"]:
            out.remove(x)
            p.brw_out = out
            p.add(x[1])
            p.say(f"{o.name}: \"아, 아… 여기 있었네요! 깜빡했어요.\" 머쓱하게 {x[1]}을(를) 내놓는다.", "good")
        else:
            out.remove(x)
            p.brw_out = out
            p.brw_lost = getattr(p, "brw_lost", 0) + 1
            p.say(f"{o.name}: \"정말 없어요! 사람을 도둑 취급하네.\" …{x[1]}은(는) 영영 못 찾을 것 같다.", "warn")
        return True

    def brw_askable(self, p):
        if getattr(p, "brw_owe", None):
            return []
        return [k for k in ASKABLE if not p.inv.get(k)]

    def _cmd_brw_ask(self, p, msg):
        o = self._brw_bot(p, msg.get("id"))
        if not o:
            return p.say("빌려 달랄 이웃이 곁에 없다.")
        if getattr(p, "brw_owe", None):
            return p.say("빌린 것부터 돌려주자.")
        item = msg.get("item")
        if item not in ASKABLE:
            return p.say("그건 빌려 달라기 어렵다.")
        days = dict(getattr(p, "brw_ask_day", None) or {})
        if days.get(str(o.id)) == self.day_no:
            return p.say(f"{o.name}: \"오늘은 저도 써야 해서요.\"")
        days[str(o.id)] = self.day_no
        p.brw_ask_day = days
        sealed = o.bot.memory_bad.get(p.id, 0) < 1 and o.bot.helped.get(p.id, 0) < 1 and self.djn_ready(p)   # 도장 (dojang.py)
        if o.bot.memory_bad.get(p.id, 0) >= 1 or not (o.bot.helped.get(p.id, 0) >= 1 or sealed or self.rng.random() < B["brw.trust"]):
            return p.say(f"{o.name}: \"음… 미안해요, 그건 좀.\" 아직 믿음이 덜 쌓였나 보다.", "info") or True
        if p.add(item) <= 0:
            return p.say("가방이 꽉 찼다.")
        p.brw_owe = {"bot": o.id, "bname": o.name, "item": item, "day": self.day_no, "late": 0}
        p.brw_borrowed = getattr(p, "brw_borrowed", 0) + 1
        if sealed and self.djn_stamp(p):
            p.say(f"한지에 차용증을 써서 도장을 꾹 찍어 건넸다. {o.name}이(가) 고개를 끄덕이며 {item}을(를) 빌려주었다. \"내일 해 지기 전엔 돌려줘요!\"", "info")
            return True
        p.say(f"{o.name}이(가) {item}을(를) 빌려주었다. \"내일 해 지기 전엔 돌려줘요!\"", "info")
        return True

    def _cmd_brw_return(self, p, msg):
        owe = getattr(p, "brw_owe", None)
        if not owe:
            return p.say("빌린 게 없다.")
        o = self.people.get(owe["bot"])
        if not o or not o.alive:
            p.brw_owe = None
            return p.say(f"{owe['bname']}은(는) 이제 없다. {owe['item']}은(는) 내 것이 되었다.")
        if dist(o.x, o.y, p.x, p.y) > B["brw.r"]:
            return p.say(f"{o.name} 곁으로 가서 돌려주자.")
        if not p.take(owe["item"]):
            return p.say(f"{owe['item']}이(가) 가방에 없다! 어디 뒀더라…")
        p.brw_owe = None
        p.brw_returned = getattr(p, "brw_returned", 0) + 1
        if owe.get("late"):
            p.say(f"늦었지만 {owe['item']}을(를) 돌려주었다. {o.name}: \"…다음엔 제때 줘요.\"", "info")
        else:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            p.say(f"{owe['item']}을(를) 깨끗이 닦아 돌려주었다. {o.name}: \"딱 맞춰 왔네요. 또 필요하면 말해요!\"", "good")
        return True
