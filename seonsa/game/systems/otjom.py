"""옷좀 (팔백열째 장 "옷좀").

- 여름이면 창고에 넣어 둔 옷(CLOTH)에 **옷좀**(좀나방)이 꾄다. 아침마다(_step_otjom, 하루 한 번)
  옷이 든 창고가 쑥·창포(GUARD)로 지켜지지 않으면 B["ojm.chance"] 확률로 좀나방이 꾄다 (창고 inv "좀나방" = 꾄 날).
  주인이 접속해 있으면 "창고 옷 사이로 작은 나방이 팔랑인다" 알림.
- 꾄 뒤 B["ojm.days"]일이 지나도록 그대로 두면 옷 하나(값 싼 것부터)를 갉아 버린다 — 구멍이 숭숭 나 못 입는다 (ojm_lost).
- 창고 곁(B["ojm.reach"]m)에서 옷좀 털기(ojm_guard{id}): 옷을 털어 좀나방을 쫓고(ojm_shoo),
  쑥이나 창포를 들고 있으면 하나를 옷 사이에 넣어 둔다 — 그 창고엔 다시 좀이 꾀지 않는다 (ojm_guards). 남의 창고도 털어 줄 수 있다.
- view "ojm": 내 창고 가운데 옷이 든 것 [[id, x, y, 좀나방, 쑥 넣음, 옷 수]].
"""
from ..config import B, ITEMS
from ..terrain import dist

STORE = "창고"
MOTH = "좀나방"
CLOTH = ("가죽옷", "삼베옷", "명주옷", "솜옷", "모시옷", "갈옷", "감물 든 옷", "곰가죽 옷")
GUARD = ("쑥", "창포")


class OtjomSystem:
    COMMANDS = {"ojm_guard": ("_cmd_ojm_guard", True)}

    @staticmethod
    def _ojm_cloth(s):
        return sum(int(s.inv.get(k, 0)) for k in CLOTH)

    @staticmethod
    def _ojm_guarded(s):
        return any(s.inv.get(k, 0) > 0 for k in GUARD)

    def _ojm_tell(self, s, text, kind="info"):
        o = self.people.get(s.owner)
        if o and o.active and not o.bot:
            o.out.append({"k": kind, "m": text, "x": round(s.x, 1), "y": round(s.y, 1)})

    def _step_otjom(self, dt):
        if getattr(self, "_ojm_day", None) == self.day_no:
            return
        self._ojm_day = self.day_no
        summer = self.season == "여름"
        for s in self.structs.values():
            if s.kind != STORE:
                continue
            m = int(s.inv.get(MOTH, 0) or 0)
            if self._ojm_guarded(s) or self._ojm_cloth(s) <= 0:
                if m:
                    s.inv.pop(MOTH, None)
                    self.structs_changed = True
                continue
            if m:
                if self.day_no - m >= int(B["ojm.days"]):
                    k = min((k for k in CLOTH if s.inv.get(k, 0) > 0), key=lambda k: (ITEMS.get(k) or {}).get("value", 1))
                    s.inv[k] -= 1
                    if s.inv[k] <= 0:
                        del s.inv[k]
                    s.inv.pop(MOTH, None)
                    self.structs_changed = True
                    o = self.people.get(s.owner)
                    if o:
                        o.ojm_lost = getattr(o, "ojm_lost", 0) + 1
                    self._ojm_tell(s, f"창고에서 꺼낸 {k}에 구멍이 숭숭… 옷좀이 다 갉아 먹었다. 쑥이나 창포를 넣어 둘걸.", "danger")
                continue
            if summer and self.rng.random() < B["ojm.chance"]:
                s.inv[MOTH] = self.day_no
                self.structs_changed = True
                self._ojm_tell(s, "창고 옷 사이로 손톱만 한 나방이 팔랑인다. 옷좀이다! 털어 내고 쑥이나 창포를 넣어 두자.")

    def _cmd_ojm_guard(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != STORE or dist(p.x, p.y, s.x, s.y) > B["ojm.reach"]:
            return p.say("창고 곁에서 옷을 털 수 있다.") or True
        did = []
        if s.inv.get(MOTH):
            s.inv.pop(MOTH, None)
            p.ojm_shoo = getattr(p, "ojm_shoo", 0) + 1
            did.append("옷을 하나하나 털어 좀나방을 쫓았다")
        herb = next((k for k in GUARD if p.has(k)), None)
        if herb and not self._ojm_guarded(s) and self._ojm_cloth(s) > 0:
            p.take(herb, 1)
            s.inv[herb] = s.inv.get(herb, 0) + 1
            p.ojm_guards = getattr(p, "ojm_guards", 0) + 1
            did.append(f"{herb}을(를) 옷 사이에 끼워 두었다. 알싸한 냄새에 좀이 얼씬 못 한다")
        if not did:
            if self._ojm_guarded(s):
                return p.say("창고 옷 사이엔 벌써 향긋한 풀이 들어 있다. 좀 걱정 없다.") or True
            return p.say("털 좀나방은 없다. 쑥이나 창포가 있으면 옷 사이에 넣어 좀을 막자.") or True
        self.structs_changed = True
        if s.owner != p.id:
            o = self.people.get(s.owner)
            if o and o.active and not o.bot:
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 내 창고 옷을 털어 좀을 쫓아 주었다."})
        p.say(" · ".join(did) + ".", "good")
        return True

    def ojm_view(self, p):
        out = []
        for s in self.structs.values():
            if s.kind == STORE and s.owner == p.id:
                n = self._ojm_cloth(s)
                if n > 0:
                    out.append([s.id, round(s.x, 1), round(s.y, 1), 1 if s.inv.get(MOTH) else 0, 1 if self._ojm_guarded(s) else 0, n])
        return out[:6]

    def ojm_counts(self, p):
        return [getattr(p, "ojm_shoo", 0), getattr(p, "ojm_guards", 0), getattr(p, "ojm_lost", 0)]
