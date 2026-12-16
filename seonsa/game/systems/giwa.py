"""기와집 (백일곱째 장 "기와집").

- 진흙 3·숯 1을 불에 구우면 **기와** 4장 (recipes "기와", yield 4).
- 나무집을 **기와집**(집 5단계: 가장 따뜻하고 잠이 깊다)으로 고쳐 지으면(upgrade_need 기와 12, 돌 6, 진흙 4) 지붕이 삭지 않는다
  (thatch.TILED). 세상에 처음 선 기와집이면 온 세상에 소문이 난다 (broadcast legend).
- 기록: giwa_made(구운 기와 장 수), giwa_house(기와집을 지은 날).
"""


class GiwaSystem:
    def giwa_built(self, p, name, rec):
        if name == "기와":
            p.giwa_made = getattr(p, "giwa_made", 0) + int(rec.get("yield", 1))
            return
        if name != "기와집":
            return
        first = not any(s.kind == "기와집" and s.owner != p.id for s in self.structs.values())
        p.giwa_house = self.day_no
        if first and not getattr(self, "_giwa_told", False):
            self._giwa_told = True
            self.broadcast(f"{p.name}이(가) 흰 회벽에 기와를 얹은 집을 지었다! 처음 보는 집에 사람들이 모여든다.", "legend")
