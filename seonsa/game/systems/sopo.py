"""소포 (삼백여든둘째 장 "소포").

- 발명(invent): 소포 보자기(삼베 1 + 끈 1): 물건을 싸서 끈으로 묶는 네모난 보자기. 회사 우편함에 쌓이던 택배 상자 대신.
- 부치기(parcel_post{id, to, item}, 우체통 곁): 이름을 아는 사람에게 가방 속 물건 하나를 B["pcl.max"]개까지 싸서 부친다.
  받는 사람이 멀리 있어도, 지금 없어도 소포는 기다린다 (p.parcels = [[보낸 이 id, 물건, 수, 날], ...], 저장).
  산 짐승(말·매·개)과 보자기·편지는 못 싼다.
- 찾기(parcel_take{id}): 어느 우체통에서든 내게 온 소포를 풀어 가방에 넣는다 (가방이 차면 남은 것은 다음에).
  받은 사람은 기쁨 B["pcl.joy"]초, 보낸 사람에게 "소포를 받았다" 소식과 기쁨.
- 주민(bot)은 받은 소포를 이튿날 아침에 풀고 고마움 B["pcl.helped"]을 쌓으며, 가진 먹을거리를 조금 싸서 답례 소포를 부친다.
- 기록: pcl_made, pcl_sent, pcl_got, pcl_thanks(답례 받은 수).
"""
from ..config import B

WRAP, BOX = "소포 보자기", "우체통"
NOPOST = {"말", "매", "개", "송아지", "소", "당나귀", WRAP, "편지"}
GIFTS = ("말린 고기", "곶감", "도토리묵", "떡", "주먹밥", "고구마", "감자", "열매", "도토리")


class SopoSystem:
    COMMANDS = {"parcel_post": ("_cmd_parcel_post", True), "parcel_take": ("_cmd_parcel_take", True)}

    def pcl_made(self, p, name):
        if name != WRAP:
            return
        p.pcl_made = getattr(p, "pcl_made", 0) + 1
        if p.pcl_made <= 1 and not p.bot:
            p.say("삼베를 네모나게 접어 귀퉁이를 끈으로 묶었다. 회사 우편함에 쌓이던 택배 상자가 떠오른다.", "good")

    def parcels_waiting(self, p):
        return sum(1 for _ in (getattr(p, "parcels", None) or []))

    def _cmd_parcel_post(self, p, msg):
        s = self._mail_box(p, msg.get("id"))
        if not s:
            return p.say("우체통 곁에서 소포를 부친다.")
        o = self.people.get(msg.get("to"))
        if not o or o is p or not o.alive or o.id not in p.known:
            return p.say("이름을 아는 사람에게만 부칠 수 있다.")
        if not p.has(WRAP):
            return p.say("물건을 쌀 소포 보자기가 없다. 삼베와 끈으로 만들자.")
        item = msg.get("item")
        if not item or item in NOPOST or not p.inv.get(item):
            return p.say("그건 소포로 부칠 수 없다.")
        n = min(int(p.inv.get(item, 0)), int(B["pcl.max"]))
        try:
            n = max(1, min(n, int(msg.get("n") or n)))
        except (TypeError, ValueError):
            pass
        p.take(WRAP)
        p.take(item, n)
        o.parcels = list(getattr(o, "parcels", None) or []) + [[p.id, item, n, self.day_no]]
        p.pcl_sent = getattr(p, "pcl_sent", 0) + 1
        s.inv["소포"] = s.inv.get("소포", 0) + 1
        self.structs_changed = True
        if o.active and not o.bot:
            o.out.append({"k": "good", "m": f"우체통에 {self.label_for(o, p)}이(가) 부친 소포가 왔다! 우체통에서 찾자."})
        p.say(f"{item} {n}개를 보자기에 싸서 {o.name}에게 부쳤다.{' 멀리 있어도 우체통에서 찾겠지.' if not o.active else ''}", "good")
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) 우체통에 소포를 부쳤다.", p.x, p.y)
        return True

    def _cmd_parcel_take(self, p, msg):
        s = self._mail_box(p, msg.get("id"))
        if not s:
            return p.say("우체통 곁에서 소포를 찾는다.")
        left = list(getattr(p, "parcels", None) or [])
        if not left:
            return p.say("내게 온 소포가 없다.")
        got, keep = [], []
        for pc in left:
            fid, item, n, day = pc
            room = p.inv_cap() - p.count()
            if room <= 0:
                keep.append(pc)
                continue
            k = min(int(n), room)
            p.add(item, k)
            got.append(f"{item} {k}")
            if k < n:
                keep.append([fid, item, n - k, day])
            o = self.people.get(fid)
            if day == "gift":
                p.pcl_thanks = getattr(p, "pcl_thanks", 0) + 1
            elif o and o.alive:
                o.joy = max(getattr(o, "joy", 0.0), B["pcl.joy"])
                if o.active and not o.bot:
                    o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 내가 부친 소포({item})를 받았다."})
            p.pcl_got = getattr(p, "pcl_got", 0) + 1
        p.parcels = keep
        if not got:
            return p.say("가방이 꽉 찼다. 짐을 덜고 소포를 풀자.")
        s.inv["소포"] = max(0, s.inv.get("소포", 0) - len(got))
        if s.inv["소포"] <= 0:
            s.inv.pop("소포", None)
        self.structs_changed = True
        p.joy = max(getattr(p, "joy", 0.0), B["pcl.joy"])
        p.say(f"우체통에서 소포를 풀었다: {', '.join(got)}.{' (가방이 차서 남은 것은 다음에)' if keep else ''}", "good")
        return True

    def _step_sopo(self, dt):
        """주민(bot)은 받은 소포를 아침에 풀고, 먹을거리를 조금 싸서 답례한다."""
        if getattr(self, "_pcl_day", None) == self.day_no or self.dark > 0.5:
            return
        self._pcl_day = self.day_no
        for o in self.people.values():
            if not o.bot or not o.alive or not getattr(o, "parcels", None):
                continue
            pcs, o.parcels = o.parcels, []
            for fid, item, n, day in pcs:
                p = self.people.get(fid)
                if day == "gift" or not p or not p.alive:
                    continue
                if o.count() + n <= o.inv_cap():
                    o.add(item, n)
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["pcl.helped"])
                p.joy = max(getattr(p, "joy", 0.0), B["pcl.joy"])
                g = next((k for k in GIFTS if k != item and o.inv.get(k, 0) >= 2), None)   # 받은 것을 도로 보내지는 않는다
                if g:
                    k = min(int(B["pcl.gift"]), o.inv[g])
                    o.take(g, k)
                else:
                    g, k = ("열매" if item != "열매" else "도토리"), int(B["pcl.gift"])   # 가진 게 없으면 산에서 따 모은 열매
                p.parcels = list(getattr(p, "parcels", None) or []) + [[o.id, g, k, "gift"]]
                if p.active and not p.bot:
                    p.out.append({"k": "good", "m": f"{self.label_for(p, o)}이(가) 소포를 받고 답례로 {g}을(를) 싸서 부쳤다. 우체통에 가 보자."})
