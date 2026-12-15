"""소 (칠백여든넷째 장 "소").

- 장날 보부상이 송아지 한 마리를 몰고 온다 (bobusang SELL "송아지", 한 번에 한 마리). 사면 가방에 "송아지"(무게 없음).
- 여물 주기 (cow_feed): 하루 한 번 마른풀 B["cow.feed"]개를 여물로 쑤어 준다. 송아지는 B["cow.grow"]번 먹고 나면
  어엿한 "소"가 된다. 소가 있으면 집안 기둥 같은 일꾼:
  · 쟁기질 (plow.py): 말 대신 소가 쟁기를 끈다. 소는 깊이 갈아 땅심이 B["cow.soil"] 더 오른다.
  · 소똥 (cow_dung, 아침): 어제 여물을 먹었으면 아침에 소똥을 치워 거름 B["cow.dung"]개.
- 여물을 B["cow.hungry"]일 넘게 못 먹으면 음매— 하고 서럽게 울어 기쁨이 가신다 (아침).
- 기록: cow_bought, cow_feeds, cow_fed_day, cow_grown, cow_dung_n, cow_plows.
"""
from ..config import B

CALF, OX, HAY, DUNG = "송아지", "소", "마른풀", "거름"


class CowSystem:
    COMMANDS = {"cow_feed": ("_cmd_cow_feed", True)}

    def cow_of(self, p):
        """0 없음, 1 송아지, 2 소."""
        if p.inv.get(OX):
            return 2
        if p.inv.get(CALF):
            return 1
        return 0

    def _cmd_cow_feed(self, p, msg):
        k = self.cow_of(p)
        if not k:
            return p.say("먹일 소가 없다.") or True
        if getattr(p, "cow_fed_day", None) == self.day_no:
            return p.say("오늘은 여물을 줬다. 배가 불러 되새김질을 한다.") or True
        need = self.jdu_save(p, self.barn_feed_need(p))   # 외양간 구유 (oeyanggan.py), 작두 (jakdu.py)
        mash = self.sjk_feed(p)   # 쇠죽 (soejuk.py): 마른풀 대신
        if not mash and p.inv.get(HAY, 0) < need:
            return p.say(f"여물 쑬 마른풀 {need}개가 있어야 한다. (쇠죽이 있으면 그걸로)") or True
        if mash:
            extra, chop = int(B["sjk.grow"]), " 김이 무럭무럭 나는 쇠죽을 구유에 부었다. 콩이 동동 뜬다."
        else:
            p.take(HAY, need)
            extra, chop = self.jdu_chop(p)   # 작두 (jakdu.py)
        p.cow_fed_day = self.day_no
        p.cow_feeds = getattr(p, "cow_feeds", 0) + 1
        if k == 1 and self.season == "겨울" and self.barn_of(p) is None and not mash:
            p.say("송아지가 여물을 먹긴 했는데 찬바람에 덜덜 떤다. 외양간이 없으면 겨울엔 자라지 않는다.", "warn")
            return True
        if self.cil_on(p):   # 소 앓이 (soalli.py)
            p.say("앓는 소가 여물을 몇 입 깨작거리다 만다. 약초를 달여 먹여야겠다.", "warn")
            return True
        if k == 1:
            p.cow_calf_meals = getattr(p, "cow_calf_meals", 0) + 1 + extra
            if p.cow_calf_meals >= int(B["cow.grow"]):
                p.take(CALF)
                p.add(OX, 1)
                p.cow_grown = getattr(p, "cow_grown", 0) + 1
                self.barn_mark(p)
                p.say("송아지가 여물을 싹 비우더니 어느새 어엿한 소가 됐다! 듬직한 어깨, 순한 눈. 쟁기도 끌고 소똥은 거름이 된다.", "good")
                self.chr_add(f"{p.name}의 송아지가 자라 어엿한 소가 됐다")
                return True
            left = int(B["cow.grow"]) - p.cow_calf_meals
            p.say(f"마른풀을 잘게 썰어 여물을 쑤어 주었다.{chop} 송아지가 코를 박고 먹는다. (어른 소까지 여물 {left}번 더)", "good")
            return True
        self.usj_fed(p, mash)   # 우시장: 살이 오른다 (usijang.py)
        p.say(f"구수한 여물을 쑤어 주니 소가 음매— 하고 먹는다.{chop} 커다란 눈이 순하다.{self.wnn_work(p)}", "good")
        return True

    def cow_dung(self, p):
        """아침: 어제 먹었으면 소똥 → 거름. 오래 굶었으면 운다."""
        k = self.cow_of(p)
        if not k or getattr(p, "cow_dung_day", None) == self.day_no:
            return
        p.cow_dung_day = self.day_no
        self.barn_mark(p)
        if self.cil_morning(p):   # 소 앓이 (soalli.py)
            return
        fed = getattr(p, "cow_fed_day", None)
        warm = self.sjk_warm(p, self.day_no - 1)   # 어제 쇠죽 (soejuk.py)
        if warm and k == 2 and fed == self.day_no - 1:
            n = int(B["cow.dung"]) + int(B["sjk.dung"])
            if self.barn_dung(p, n):
                p.cow_dung_n = getattr(p, "cow_dung_n", 0) + n
            else:
                n = p.add(DUNG, n)
                if n > 0:
                    p.cow_dung_n = getattr(p, "cow_dung_n", 0) + n
                    p.out.append({"k": "got", "m": f"+{DUNG} {n}", "item": DUNG})
        elif k == 2 and fed == self.day_no - 1 and self.barn_cold(p):   # 외양간 (oeyanggan.py)
            p.say("찬 바깥에서 밤을 난 소가 덜덜 떤다. 소똥도 시원찮다. 외양간을 지어 주자.", "warn")
        elif k == 2 and fed == self.day_no - 1 and self.barn_dung(p, int(B["cow.dung"])):
            p.cow_dung_n = getattr(p, "cow_dung_n", 0) + int(B["cow.dung"])
        elif k == 2 and fed == self.day_no - 1:
            n = p.add(DUNG, int(B["cow.dung"]))
            if n > 0:
                p.cow_dung_n = getattr(p, "cow_dung_n", 0) + n
                p.out.append({"k": "got", "m": f"+{DUNG} {n}", "item": DUNG})
                if p.cow_dung_n <= n * 2:
                    p.say("아침에 외양간을 치우니 소똥이 소복하다. 잘 삭히면 밭에 좋은 거름이다.", "info")
        if fed is None or self.day_no - fed > int(B["cow.hungry"]):
            p.joy = 0.0
            p.say(("송아지가" if k == 1 else "소가") + " 음매— 음매— 서럽게 운다. 며칠째 여물을 못 먹었다. 마른풀로 여물을 쑤어 주자.", "warn")

    def _step_cow(self, dt):
        if self.is_night or self.tod > B["cow.morning"]:
            return
        for p in self.people.values():
            if not p.bot and p.alive and p.active and (p.inv.get(OX) or p.inv.get(CALF)):
                self.cow_dung(p)

    def cow_plow(self, p, s):
        """plow: 소가 끌면 땅심이 더 오른다. 덧붙일 말."""
        if p.inv.get("말") or not p.inv.get(OX):
            return ""
        if self.cil_on(p):   # 소 앓이 (soalli.py)
            return " 앓는 소는 쟁기를 못 끈다. 혼자 겨우 얕게 갈았다."
        if self.ssm_tired(p):   # 소싸움 (sossaum.py)
            return " 싸움판에서 기운을 다 쓴 소가 드러누워 일어나질 않는다. 혼자 겨우 얕게 갈았다."
        balk, extra = self.ktr_plow(p, s)   # 코뚜레 (kotture.py)
        if balk:
            return " 이랴! 이랴! …소가 네 발로 버티고 서서 꿈쩍도 않는다. 혼자 겨우 얕게 갈았다. (코뚜레를 꿰면 말을 듣는다)"
        s.inv["땅심"] = round(min(100.0, s.inv.get("땅심", 0) + B["cow.soil"] + extra), 1)
        p.cow_plows = getattr(p, "cow_plows", 0) + 1
        if extra:
            return " 고삐를 살짝 당기니 코뚜레 꿴 소가 척척 쟁기를 끈다. 깊이깊이, 반듯하게 갈았다." + self.wnn_work(p)   # 워낭 (wonangbell.py)
        return " 이랴, 이랴! 소가 묵묵히 쟁기를 끌어 깊이깊이 갈았다." + self.wnn_work(p)

    def cow_view(self, p):
        """[0/1/2, 오늘 먹였나, 송아지 먹은 번] 또는 None."""
        if p.bot:
            return None
        k = self.cow_of(p)
        if not k:
            return None
        return [k, 1 if getattr(p, "cow_fed_day", None) == self.day_no else 0, getattr(p, "cow_calf_meals", 0), self.jdu_save(p, self.barn_feed_need(p))]
