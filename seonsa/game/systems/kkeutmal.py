"""끝말잇기 (사백아흔셋째 장 "끝말잇기").

- 아는 주민 곁(B["ggm.reach"]m)에서 끝말잇기를 한다 (ggm_open{id}). 한 주민과 하루 B["ggm.daily"]판. 어두우면 못 한다.
- 주민이 먼저 낱말을 하나 던진다. 나는 그 끝 글자로 시작하는 낱말을 고른다 (ggm_say{w}).
  - 떠오르는 낱말은 B["ggm.opts"]개까지 (머리를 굴려도 다 떠오르지는 않는다). 하나도 없으면 진다.
  - 두음법칙을 쓴다 (리→이, 라→나, 녀→여 …). 한 판에 쓴 낱말은 다시 못 쓴다.
- 주민은 아는 낱말(사람마다 B["ggm.know"]만큼)에서 고른다. 이을 낱말이 없으면 "어… 어…" 하다 진다.
  - 주민도 꾀가 있어 B["ggm.sly"] 확률로 '한방 낱말'(잇기 어려운 끝)을 던진다.
- B["ggm.max"]번 오가면 비긴다. 이기면 조가비 B["ggm.prize"]와 기쁨, 이기든 지든 주민과 가까워진다 (helped).
- 기록: ggm(지금 판), ggm_day{봇: [날, 판 수]}, ggm_plays, ggm_wins, ggm_best(가장 긴 줄).
"""
import zlib

from ..config import B
from ..terrain import dist

WORDS = tuple(dict.fromkeys("""
가방 방석 석탄 탄광 광주리 가지 지도 도끼 도토리 토끼 끼니 기차 차표 표범 범인 인형 형님 나무 무지개 개구리 구리
리본 나비 비누 누룽지 지게 게장 장독 독수리 수박 박쥐 쥐덫 다리 리어카 카메라 라면 면도 도마 마늘 늘보 보리
리코더 더위 위장 장갑 갑옷 옷걸이 이불 불씨 씨앗 마당 당나귀 귀신 신발 발톱 톱니 은행 행주 주먹 먹구름 구름 바다
다람쥐 쥐불 불꽃 꽃게 게임 임금 금붕어 어부 부엌 부채 채소 소금 금강 강물 물감 감자 자두 두부 부싯돌 돌멩이 이빨
빨래 퍼즐 사과 과자 자루 루비 비둘기 기와 와플 플루트 트럭 럭비 비옷 옷장 장작 작살 살구 구슬 슬리퍼 아기 기름
오리 리듬 듬뿍 우물 물레 레몬 몬스터 터널 널뛰기 기린 스님 자석 석류 차돌 돌다리 사슴 하늘 호랑이 이삭 삭발 발자국
국수 수레 화살 살쾡이 이끼 파도 도라지 지붕 붕어 어깨 깨소금 금덩이 이야기 기러기 기둥 둥지 지렁이 이슬 슬픔
고구마 마차 차례 예물 물고기 기적 적군 군고구마 마을 소나무 무덤 덤불 불곰 곰팡이 이웃 웃음 음악 악어 어항 항아리
본드 드럼 조개 개울 울타리 콩나물 물개 개미 미역 역사 사냥 냉이 이마 마루 비석 석양 양말 말벌 벌꿀 꿀단지 지팡이
이름 고래 거미 미꾸라지 지게차 연어 어묵 망치 치마 마녀 여우 우산 산딸기 기와집 집게 뗏목 목도리 활쏘기 기억 억새
새우 우유 유리 솥뚜껑 껑충 닭장 장미 미소 소라 라디오 오이 이슬비 비빔밥 밥상 상추 추석 석기 기침 침대 대나무 무릎
""".split()))
BY_HEAD = {}
for _w in WORDS:
    BY_HEAD.setdefault(_w[0], []).append(_w)


def _du(s):
    """두음법칙: 리→이, 라→나, 녀→여 …"""
    c = ord(s) - 0xAC00
    if c < 0 or c > 11171:
        return s
    cho, jung, jong = c // 588, (c % 588) // 28, c % 28
    if cho == 5:
        cho = 11 if jung in (2, 6, 7, 12, 17, 20) else 2
    elif cho == 2 and jung in (2, 6, 7, 12, 17, 20):
        cho = 11
    return chr(0xAC00 + cho * 588 + jung * 28 + jong)


def _next(word, used):
    """word 끝 글자로 이을 수 있는 낱말들."""
    t = word[-1]
    heads = {t, _du(t)}
    return [w for h in heads for w in BY_HEAD.get(h, ()) if w not in used]


def _dead(word):
    return not _next(word, ())


class KkeutmalSystem:
    COMMANDS = {"ggm_open": ("_cmd_ggm_open", True), "ggm_say": ("_cmd_ggm_say", True)}

    def _ggm_knows(self, bot_id, word):
        h = zlib.crc32(f"{bot_id}:{word}".encode()) % 1000
        return h < B["ggm.know"] * 1000

    def ggm_opts(self, p):
        g = getattr(p, "ggm", None)
        if not g:
            return []
        return list(g.get("opts") or [])

    def _ggm_think(self, p, g):
        cand = _next(g["last"], set(g["used"]))
        self.rng.shuffle(cand)
        g["opts"] = cand[: int(B["ggm.opts"])]

    def ggm_view(self, p):
        g = getattr(p, "ggm", None)
        if not g:
            return None
        return [g["bot"], g["bname"], g["last"], list(g["opts"]), len(g["used"])]

    def ggm_can(self, p):
        if getattr(p, "ggm", None) or self.dark > 0.5:
            return None
        days = getattr(p, "ggm_day", None) or {}
        best, bd = None, 30.0
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.downed or o.id not in p.known:
                continue
            d0 = days.get(str(o.id))
            if d0 and d0[0] == self.day_no and d0[1] >= B["ggm.daily"]:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o.id, d
        return best

    def _cmd_ggm_open(self, p, msg):
        if getattr(p, "ggm", None):
            return p.say("벌써 끝말잇기 중이다.")
        if self.dark > 0.5:
            return p.say("깜깜해서 서로 얼굴도 안 보인다. 내일 하자.")
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or dist(o.x, o.y, p.x, p.y) > B["ggm.reach"]:
            return p.say("끝말잇기 할 이웃이 곁에 없다.")
        days = dict(getattr(p, "ggm_day", None) or {})
        d0 = days.get(str(o.id))
        n = d0[1] if d0 and d0[0] == self.day_no else 0
        if n >= B["ggm.daily"]:
            return p.say(f"{o.name}: \"오늘은 말이 다 떨어졌어. 내일 또 하자.\"")
        days[str(o.id)] = [self.day_no, n + 1]
        p.ggm_day = days
        first = [w for w in WORDS if not _dead(w) and self._ggm_knows(o.id, w)] or [w for w in WORDS if not _dead(w)]
        w0 = first[int(self.rng.random() * len(first)) % len(first)]
        g = {"bot": o.id, "bname": o.name, "last": w0, "used": [w0], "opts": [], "n": 0}
        p.ggm = g
        self._ggm_think(p, g)
        p.ggm_plays = getattr(p, "ggm_plays", 0) + 1
        p.say(f"{o.name}: \"끝말잇기! 내가 먼저. '{w0}'!\"", "info")
        if not g["opts"]:
            return self._ggm_end(p, 2)
        return True

    def _cmd_ggm_say(self, p, msg):
        g = getattr(p, "ggm", None)
        if not g:
            return p.say("끝말잇기를 하고 있지 않다.")
        w = str(msg.get("w") or "")
        if w not in g["opts"]:
            return p.say("그 말은 이어지지 않는다.")
        g["used"].append(w)
        g["last"] = w
        g["n"] += 1
        p.ggm_best = max(getattr(p, "ggm_best", 0), len(g["used"]))
        # 주민 차례
        cand = [x for x in _next(w, set(g["used"])) if self._ggm_knows(g["bot"], x)]
        if not cand:
            p.say(f"'{w}'! {g['bname']}: \"{w[-1]}… {w[-1]}… 어, 어…\"", "info")
            return self._ggm_end(p, 1)
        sly = [x for x in cand if not _next(x, set(g["used"]) | {x})]
        if sly and self.rng.random() < B["ggm.sly"]:
            bw = sly[int(self.rng.random() * len(sly)) % len(sly)]
        else:
            bw = cand[int(self.rng.random() * len(cand)) % len(cand)]
        g["used"].append(bw)
        g["last"] = bw
        self._ggm_think(p, g)
        p.say(f"'{w}'! {g['bname']}: \"'{bw}'!\"", "info")
        if not g["opts"]:
            p.say(f"'{bw[-1]}'(으)로 시작하는 말이 떠오르지 않는다…", "info")
            return self._ggm_end(p, 2)
        if g["n"] >= B["ggm.max"]:
            return self._ggm_end(p, 0)
        return True

    def _ggm_end(self, p, who):
        g = p.ggm
        p.ggm = None
        o = self.people.get(g["bot"])
        if o and o.bot and isinstance(getattr(o.bot, "helped", None), dict):
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        chain = len(g["used"])
        if who == 1:
            p.ggm_wins = getattr(p, "ggm_wins", 0) + 1
            n = int(B["ggm.prize"])
            if n > 0:
                p.inv["조가비"] = p.inv.get("조가비", 0) + n
            p.joy = max(getattr(p, "joy", 0.0), B["ggm.joy"])
            p.say(f"{g['bname']}이(가) 말문이 막혔다. 이겼다! ({chain}개 이음, 조가비 {n}) {g['bname']}: \"한 판 더 해!\"", "good")
            self.broadcast(f"{p.name}이(가) 끝말잇기에서 {g['bname']}을(를) 이겼다.", "info", p.x, p.y, 15)
        elif who == 2:
            p.say(f"졌다. ({chain}개 이음) {g['bname']}: \"하하, '{g['last']}'는 어렵지?\"", "info")
        else:
            p.say(f"말이 끝없이 이어진다. ({chain}개 이음) 비겼다. 둘 다 입이 아프다.", "good")
        return True

    def _step_kkeutmal(self, dt):
        self._ggm_acc = getattr(self, "_ggm_acc", 0.0) + dt
        if self._ggm_acc < 2.0:
            return
        self._ggm_acc = 0.0
        for p in self.people.values():
            g = getattr(p, "ggm", None)
            if not g:
                continue
            o = self.people.get(g["bot"])
            if not p.alive or not o or not o.alive or dist(o.x, o.y, p.x, p.y) > B["ggm.reach"] + 3:
                p.ggm = None
                if p.alive:
                    p.say("끝말잇기 상대가 자리를 떴다.", "info")
