"""휴대폰 사진 (삼백서른두째 장 "사진첩").

- 휴대폰에 배터리가 B["photo.batt"]초 넘게 남았으면 사진을 찍는다 (photo_take). 배터리 B["photo.batt"]초를 쓴다.
  전지(325장)로 채운 배터리로 이 땅의 순간을 남긴다.
- 찍히는 것(SUBJECTS): 그 순간 곁에 있는 가장 귀한 것 하나. 처음 찍은 것이면 사진첩(p.photos)에 들고 기쁨 B["photo.joy"]초.
  호랑이·곰처럼 위험한 것일수록 귀하다. 아무것도 없으면 "들판 풍경".
- 밤에 B["photo.flash_r"]m 안 호랑이를 찍으면 플래시에 눈이 부셔 B["photo.flash_secs"]초 달아난다 (하룻밤 한 번).
- 기록: photos(찍은 것 이름들), photo_shots, photo_flashes.
"""
from ..config import B
from ..terrain import dist

PHONE = "휴대폰"


class SajinSystem:
    COMMANDS = {"photo_take": ("_cmd_photo_take", True)}

    def _photo_subject(self, p):
        """(이름, 말) 곁에 있는 가장 귀한 것."""
        x, y = p.x, p.y
        for tg in self.tigers.values():
            if dist(tg.x, tg.y, x, y) < 25:
                return "호랑이", "덜덜 떨리는 손으로 호랑이를 찍었다. 이 사진 한 장 남기고 죽을 뻔했다."
        near = lambda kind, r: any(a.kind == kind and dist(a.x, a.y, x, y) < r for a in self.animals.values())
        if near("bear", 25):
            return "반달곰", "반달곰 가슴의 하얀 반달이 또렷하게 찍혔다."
        if getattr(self, "rainbow", None):
            return "무지개", "비 갠 하늘에 걸린 무지개를 찍었다. 지하철 창밖으로 본 것보다 크다."
        if self.byeol_on():
            return "별똥별", "운 좋게 별똥별 꼬리가 찍혔다! 흐릿하지만 분명하다."
        if self.halo_view():
            return "달무리", "달 둘레의 뽀얀 고리를 찍었다. 내일은 비가 오려나."
        if self.dark > 0.6 and self.weather == "clear" and self.full_moon():
            return "보름달", "쟁반 같은 보름달을 찍었다. 도시에선 이렇게 큰 달을 본 적이 없다."
        if self.fly_night() and self.dark > 0.6:
            return "반딧불이", "어둠 속 반딧불이 불빛이 점점이 찍혔다."
        if near("horse", 25):
            return "들말", "갈기를 날리며 달리는 들말을 찍었다."
        if near("deer", 20):
            return "사슴", "귀를 쫑긋 세운 사슴과 눈이 마주쳤다. 찰칵."
        if any(o is not p and o.alive and o.present and dist(o.x, o.y, x, y) < 4 for o in self.people.values()):
            return "이웃과 함께", "이웃과 어깨를 붙이고 함께 찍었다. 선사시대 첫 단체 사진."
        if self.river_frozen:
            return "언 강", "하얗게 얼어붙은 강을 찍었다."
        return "들판 풍경", "끝없는 들판을 한 장 찍었다. 빌딩 하나 없는 지평선."

    def _cmd_photo_take(self, p, msg):
        if not p.has(PHONE):
            return p.say("휴대폰이 없다.")
        cost = B["photo.batt"]
        if p.phone_batt < cost:
            return p.say("배터리가 모자라 사진기가 안 켜진다. 전지로 채우자.")
        p.phone_batt -= cost
        name, line = self._photo_subject(p)
        p.photo_shots = getattr(p, "photo_shots", 0) + 1
        photos = list(getattr(p, "photos", None) or [])
        if name == "호랑이" and self.dark > 0.6 and getattr(p, "_photo_flash", None) != self.night_index:
            tg = min(self.tigers.values(), key=lambda t: dist(t.x, t.y, p.x, p.y))
            if dist(tg.x, tg.y, p.x, p.y) < B["photo.flash_r"]:
                p._photo_flash = self.night_index
                self._tiger_flee(tg, p, B["photo.flash_secs"])
                p.photo_flashes = getattr(p, "photo_flashes", 0) + 1
                line += " 번쩍! 플래시에 눈이 부신 호랑이가 움찔 물러난다."
        if name not in photos:
            photos.append(name)
            p.photos = photos
            p.joy = max(getattr(p, "joy", 0.0), B["photo.joy"])
            p.say(f"찰칵! {line} (사진첩 {len(photos)}장째: {name})", "good")
        else:
            p.say(f"찰칵. {name}은(는) 이미 사진첩에 있다. 다른 것을 찍어 보자.", "info")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 반짝이는 네모난 돌(휴대폰)을 들고 무언가를 찍는다.", p.x, p.y)
        return True
