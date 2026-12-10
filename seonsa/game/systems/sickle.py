"""청동 낫 (예순아홉째 장 "청동 낫").

- 청동 날을 휘게 두드려 자루에 박은 **청동 낫**(recipes "청동 낫", after 청동)을 들면
  풀·삼·들벼·약초(SOFT)를 B["sickle.speed"] 배 시간에 벤다.
- 벨 때마다 B["sickle.extra"] 확률로 한 움큼 더 나온다 (sickle_extra).
- 밭·논을 거둘 때도 B["sickle.harvest"] 배 거둔다 (farming 이 sickle_harvest 를 부른다).
- 기록: sickle_reaps(낫으로 벤 수), sickle_extra(더 나온 수), sickle_harvests.
"""
from ..config import B

SICKLE = "청동 낫"
SOFT = ("grass", "hemp", "wildrice", "herb")


class SickleSystem:
    def sickle_speed(self, p, kind):
        return B["sickle.speed"] if kind in SOFT and p.has(SICKLE) else 1.0

    def sickle_reaped(self, p, r, item):
        """채집을 마친 뒤 (gathering 이 부른다)."""
        if r.kind not in SOFT or not p.has(SICKLE):
            return 0
        p.sickle_reaps = getattr(p, "sickle_reaps", 0) + 1
        if self.rng.random() >= B["sickle.extra"]:
            return 0
        got = max(0, p.add(item, 1))
        if got:
            p.sickle_extra = getattr(p, "sickle_extra", 0) + got
            p.out.append({"k": "got", "m": f"+{item} (낫질)", "item": item})
        return got

    def sickle_harvest(self, p, n):
        if not p.has(SICKLE):
            return n, ""
        p.sickle_harvests = getattr(p, "sickle_harvests", 0) + 1
        return max(n + 1, round(n * B["sickle.harvest"])), " 청동 낫으로 밑동까지 싹 베었다."
