"""콩서리 (이백여든둘째 장 "콩서리").

- 늦여름·가을, 꼬투리가 통통하게 찬(자람 B["ks.ripe"] 넘은) 남의 콩밭에서 콩대를 몰래 뽑는다 (명령 kongseori{밭 id}).
  하루 한 번, 한 번에 B["ks.take"]포기 (밭에 한 포기는 남긴다). 뽑힌 밭 임자가 사람이면 나중에 안다.
- 밭 임자가 깨어 B["ks.watch"]m 안에 있으면 들킨다: "에끼, 이놈!" 얼굴이 화끈하지만,
  인심 좋은 임자는 "옛다, 구워 먹어라" 콩대 B["ks.gift"]포기를 쥐여 준다 (ks_caught).
- 콩대를 모닥불에 그슬리면(레시피 "구운 콩") 콩깍지가 까맣게 타고 속은 고소하다.
  먹으면(food "kongseori") 입가가 B["ks.soot"]초 동안 숯검정이 된다 (gear "soot").
  곁(B["ks.share_r"]m)에 똑같이 시커먼 입이 있으면 서로 보고 깔깔 웃는다: 둘 다 기쁘다 (ks_laughs).
- 기록: ks_done(서리한 날), ks_caught, ks_ate, ks_laughs, ks_lost(내 밭이 털린 수).
"""
from ..config import B
from ..terrain import dist

STALK = "콩대"


class KongseoriSystem:
    COMMANDS = {"kongseori": ("_cmd_kongseori", True)}

    def soot_face(self, p):
        return self.t < getattr(p, "soot_until", 0.0)

    def ks_open(self, p):
        return self.season in ("여름", "가을") and getattr(p, "ks_day", -1) != self.day_no

    def _ks_awake_owner(self, s, p):
        o = self.people.get(s.owner) if s.owner else None
        if not o or o is p or not o.alive or not o.present or o.downed:
            return None
        if o.action and o.action.get("kind") == "sleep":
            return None
        return o if dist(o.x, o.y, s.x, s.y) <= B["ks.watch"] else None

    def _cmd_kongseori(self, p, msg):
        s = self._struct_near(p, msg.get("id"), B["ks.reach"])
        if not s or s.kind != "밭":
            return p.say("콩밭 곁에서 한다.")
        if s.owner == p.id or (s.owner is not None and getattr(p, "spouse", None) == s.owner):
            return p.say("내 밭 콩을 서리할 순 없다. 서리는 남의 밭에서 몰래 하는 장난이다.")
        if self.season not in ("여름", "가을"):
            return p.say("콩서리는 꼬투리가 차는 늦여름·가을에 한다.")
        n = int(s.inv.get("콩", 0))
        if n <= 0:
            return p.say("콩을 심은 밭이 아니다.")
        if s.inv.get("자람", 0) < B["ks.ripe"]:
            return p.say("콩꼬투리가 아직 납작하다. 더 차면 오자.")
        if getattr(p, "ks_day", -1) == self.day_no:
            return p.say("오늘은 벌써 서리했다. 욕심내면 들킨다.")
        if n <= 1:
            return p.say("남은 포기가 하나뿐이다. 이건 차마 못 뽑겠다.")
        p.ks_day = self.day_no
        o = self._ks_awake_owner(s, p)
        if o:
            p.ks_caught = getattr(p, "ks_caught", 0) + 1
            gift = int(B["ks.gift"])
            got = p.add(STALK, gift) if gift > 0 else 0
            p.known.add(o.id)
            o.known.add(p.id)
            tail = f" 그래도 \"옛다, 구워 먹어라\" 하며 콩대 {got}포기를 쥐여 준다." if got else " 빈손으로 줄행랑을 쳤다."
            p.say(f"콩대를 잡자마자 \"에끼, 이놈!\" {self.label_for(p, o)}에게 들켰다. 얼굴이 화끈하다.{tail}", "info")
            if not o.bot:
                o.out.append({"k": "info", "m": f"{self.label_for(o, p)}이(가) 내 콩밭에서 콩대를 잡다가 나와 눈이 마주쳤다. \"에끼, 이놈!\"" + (" 콩대 몇 포기는 쥐여 보냈다." if got else "")})
            return True
        take = min(int(B["ks.take"]), n - 1)
        got = p.add(STALK, take)
        if got <= 0:
            p.ks_day = -1
            return p.say("가방이 찼다. 콩대 넣을 자리가 없다.")
        s.inv["콩"] = n - got
        p.ks_done = getattr(p, "ks_done", 0) + 1
        if s.owner and s.owner in self.people:
            w = self.people[s.owner]
            w.ks_lost = getattr(w, "ks_lost", 0) + 1
            if not w.bot and w.present:
                w.out.append({"k": "info", "m": "누가 콩밭에서 콩대를 몇 포기 뽑아 갔다. 콩서리 철이다. 허허."})
        p.say(f"고개를 숙이고 살금살금, 꼬투리 통통한 콩대 {got}포기를 쑥쑥 뽑았다! 가슴이 콩닥콩닥. 모닥불에 그슬리면 구운 콩.", "good")
        return True

    def kongseori_eat(self, p):
        """items._eat food "kongseori" (구운 콩): 입가 숯검정, 곁의 검은 입과 깔깔."""
        p.ks_ate = getattr(p, "ks_ate", 0) + 1
        p.soot_until = self.t + B["ks.soot"]
        mates = [o for o in self.people.values() if o is not p and o.alive and o.present and not o.downed
                 and self.soot_face(o) and dist(o.x, o.y, p.x, p.y) <= B["ks.share_r"]]
        if not mates:
            p.say("까맣게 그슬린 깍지를 까서 콩알을 입에 털어 넣었다. 고소하다! 손도 입가도 숯검정이다.", "good")
            return
        p.ks_laughs = getattr(p, "ks_laughs", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["ks.joy"])
        for o in mates:
            o.ks_laughs = getattr(o, "ks_laughs", 0) + 1
            o.joy = max(getattr(o, "joy", 0.0), B["ks.joy"])
            o.known.add(p.id)
            p.known.add(o.id)
            if not o.bot:
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}의 입가도 숯검정이다. 서로 얼굴을 보고 배를 잡고 깔깔 웃었다."})
        p.say(f"구운 콩을 까먹다 곁의 {len(mates)}명과 눈이 마주쳤다. 다들 입가가 시커멓다! 배를 잡고 깔깔 웃었다.", "good")
