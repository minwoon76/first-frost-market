"""달맞이꽃과 박각시 (칠백마흔셋째 장 "달맞이꽃").

- 마을에서 B["dmj.near"]m 남짓 떨어진 풀밭 한 곳(dmj_spot)에 달맞이꽃 무리가 있다. 낮엔 꽃잎을 꼭 오므리고 있다.
- 여름·가을 해 질 녘(해 지기 B["dmj.before"]초 전 ~ 진 뒤 B["dmj.after"]초)에 꽃 곁 B["dmj.r"]m 안에서
  B["dmj.wait"]초 꼼짝 않고 지켜보면, 노란 꽃잎이 톡, 톡 눈앞에서 벌어진다 (하루 한 번, 사람마다).
  움직이면 처음부터 다시 센다. 기쁨 B["dmj.joy"]초.
- 꽃이 벌어지면 B["dmj.moth"] 확률로 박각시가 날아와 벌새처럼 제자리에서 날개를 떨며 긴 대롱으로 꿀을 빤다 (dmj_moths).
  박각시를 본 날엔 마음이 넉넉해 — 그날 혼자 있어도 외로움이 B["dmj.lonely"]배로만 쌓인다 (oeroum → dmj_lonely).
- 곁에 함께 지켜본 사람(B["dmj.r"]m 안)이 있으면 둘 다 기쁨이 두 배.
- 기록: dmj_seen, dmj_moths, dmj_with.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, CYCLE, DAY_LEN, GRAVEL, MEADOW, dist, in_wreck, river_w, river_x


class DalmajiSystem:
    def dmj_spot(self):
        c = getattr(self, "_dmj_cache", None)
        if c is not None:
            return c
        side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
        avoid = [self.ipb_tree()] + list(self.mru_trees())   # 이팝나무·미루나무 그늘에 가리지 않게
        out = None
        for k in range(400):
            h = zlib.crc32(f"dmj:{k}".encode())
            a = math.radians(h % 360)
            r = B["dmj.near"] + (h >> 9) % 15
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if (all(self.cell(x + dx, y + dy) in (MEADOW, GRAVEL) for dx in (-2, 0, 2) for dy in (-2, 0, 2))
                    and not in_wreck(x, y) and not self.in_shelter(x, y)
                    and all(dist(x, y, a[0], a[1]) >= 15 for a in avoid)
                    and not any(dist(x, y, r.x, r.y) < 4 for r in self.res.values() if getattr(r, "kind", "") in ("tree", "bush"))
                    and (x - river_x(y)) * side > river_w(y) / 2 + 6):
                out = (round(x, 1), round(y, 1))
                break
        if out is None:
            out = (round(CAMP[0] - B["dmj.near"], 1), round(CAMP[1] + 10, 1))
        self._dmj_cache = out
        return out

    def dmj_dusk(self):
        if self.season not in ("여름", "가을"):
            return False
        tod = self.t % CYCLE
        return DAY_LEN - B["dmj.before"] <= tod <= DAY_LEN + B["dmj.after"]

    def _step_dalmaji(self, dt):
        self._dmj_acc = getattr(self, "_dmj_acc", 0.0) + dt
        if self._dmj_acc < 1.0:
            return
        step, self._dmj_acc = self._dmj_acc, 0.0
        pos = getattr(self, "_dmj_pos", None)
        if pos is None:
            pos = self._dmj_pos = {}
        if not self.dmj_dusk():
            pos.clear()
            return
        sx, sy = self.dmj_spot()
        for p in self.people.values():
            if p.bot or not p.alive or not p.present or getattr(p, "dmj_day", None) == self.day_no:
                pos.pop(p.id, None)
                continue
            if dist(p.x, p.y, sx, sy) > B["dmj.r"]:
                pos.pop(p.id, None)
                continue
            last = pos.get(p.id)
            moved = last is None or dist(p.x, p.y, last[0], last[1]) > 0.25 * step
            since = self.t if moved else last[2]
            pos[p.id] = (p.x, p.y, since)
            if self.t - since >= B["dmj.wait"]:
                pos.pop(p.id, None)
                self._dmj_open(p, sx, sy)

    def _dmj_open(self, p, sx, sy):
        p.dmj_day = self.day_no
        p.dmj_seen = getattr(p, "dmj_seen", 0) + 1
        mates = [o for o in self.people.values() if o is not p and o.alive and o.present and not o.bot
                 and dist(o.x, o.y, sx, sy) <= B["dmj.r"]]
        joy = B["dmj.joy"] * (2.0 if mates else 1.0)
        p.joy = max(getattr(p, "joy", 0.0), joy)
        if mates:
            p.dmj_with = getattr(p, "dmj_with", 0) + 1
        msg = "해가 넘어가자 오므린 꽃봉오리가 파르르 떨더니, 톡— 노란 꽃잎이 눈앞에서 활짝 벌어진다. 톡, 톡, 여기저기서 달맞이꽃이 핀다."
        if self.rng.random() < B["dmj.moth"]:
            p.dmj_moths = getattr(p, "dmj_moths", 0) + 1
            p.dmj_moth_day = self.day_no
            msg += " 그때 웅— 하고 큼직한 박각시가 날아와 벌새처럼 제자리에 떠서, 긴 대롱을 꽃 속에 꽂고 꿀을 빤다. 오늘은 혼자 있어도 마음이 넉넉하겠다."
            if p.dmj_moths == 1:
                self.chr_add(f"{p.name}이(가) 해 질 녘 달맞이꽃에 날아든 박각시를 보았다")
        else:
            msg += " 달콤한 냄새가 저녁 바람에 번진다."
        if mates:
            msg += " 곁에서 함께 지켜본 이와 눈이 마주쳐 둘이 같이 웃었다."
            for o in mates:
                o.joy = max(getattr(o, "joy", 0.0), joy)
        p.say(msg, "good")

    def dmj_lonely(self, p):
        """oeroum: 박각시를 본 날엔 외로움이 덜 쌓인다."""
        return B["dmj.lonely"] if getattr(p, "dmj_moth_day", None) == self.day_no else 1.0

    def dmj_view(self, p):
        """[x, y, 핀 상태(0 오므림·1 피는 때·2 오늘 봤다), 꼼짝 않은 초, 박각시 본 날이면 1] — 꽃 60m 안일 때만."""
        if p.bot or self.season not in ("여름", "가을"):
            return None
        sx, sy = self.dmj_spot()
        if dist(p.x, p.y, sx, sy) > 60:
            return None
        seen = getattr(p, "dmj_day", None) == self.day_no
        st = 2 if seen else 1 if self.dmj_dusk() else 0
        last = (getattr(self, "_dmj_pos", None) or {}).get(p.id)
        still = round(self.t - last[2], 1) if last else 0
        return [sx, sy, st, still, 1 if getattr(p, "dmj_moth_day", None) == self.day_no else 0]
