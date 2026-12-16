"""사람 사이: 말하기, 인사(이름 알리기), 건네기, 훔치기, 쓰러진 사람 일으키기."""
import math

from ..config import B, ITEMS
from ..terrain import dist


class SocialSystem:
    COMMANDS = {
        "chat": ("_cmd_chat", False),
        "greet": ("_cmd_greet", True),
        "give": ("_cmd_give", True),
        "steal": ("_cmd_steal", True),
        "revive": ("_cmd_revive", True),
        "ask_teach": ("_cmd_ask_teach", True),
    }

    def _cmd_chat(self, p, msg):
        r = self._chat(p, str(msg.get("m", ""))[:120])
        if any(o is not p and o.present and dist(o.x, o.y, p.x, p.y) <= B["lonely.r"] for o in self.people.values()):
            self.lonely_ease(p, B["lonely.talk"] * 0.5)   # 외로움 (oeroum.py): 곁에 듣는 이가 있으면
        return r

    def _cmd_ask_teach(self, p, msg):
        """아는 사람에게 만드는 법을 물어본다. 가르쳐 줄지는 그 사람이 정한다."""
        from ..config import RECIPES
        o, name = self._person_near(p, msg.get("id"), 4.0), str(msg.get("r", ""))
        if not o or not (RECIPES.get(name) or {}).get("invent"):
            return p.say("가까이 가서 물어야 한다.")
        if name in p.knows:
            return p.say("이미 아는 것이다.")
        if self.t < getattr(p, "ask_teach_at", -1e9):
            return p.say("방금 물었다. 대답을 기다리자.")
        p.ask_teach_at = self.t + 15
        p.dream_want = name
        p.say(f"{self.label_for(p, o)}에게 {name} 만드는 법을 물었다.")
        o.out.append({"k": "good", "who": p.id, "m": f"{self.label_for(o, p)}이(가) {name} 만드는 법을 묻는다. 손에 익혔다면 가르쳐 줄 수 있다."})
        if o.bot:
            o.bot.on_ask_teach(p, name)
        return True

    def learn_from(self, teacher, p, name):
        """말로 배운다: 만드는 법만 알고, 손에 익히는 건 직접 해 봐야 한다."""
        p.knows.add(name)
        p.out.append({"k": "good", "item": name, "m": f"{self.label_for(p, teacher)}에게 {name} 만드는 법을 배웠다. 처음엔 자주 실패할 것이다."})
        self.witness(teacher, lambda o: f"{self.label_for(o, teacher)}이(가) {self.label_for(o, p)}에게 {name} 만드는 법을 알려 주었다.",
                     teacher.x, teacher.y, exclude=(p.id,))

    def _cmd_greet(self, p, msg):
        r = self._greet(p, msg.get("id"))
        o = self.people.get(msg.get("id"))
        if o and o is not p and o.present and dist(o.x, o.y, p.x, p.y) <= 6:
            self.lonely_ease(p, B["lonely.talk"])   # 외로움 (oeroum.py)
            self.lonely_ease(o, B["lonely.talk"])
        return r

    def _cmd_give(self, p, msg):
        return self._give(p, msg.get("id"), msg.get("item"))

    def _cmd_steal(self, p, msg):
        return self._start_steal(p, msg.get("id"))

    def _cmd_revive(self, p, msg):
        return self._start_revive(p, msg.get("id"))

    def _person_near(self, p, pid, rng=3.0, alive=True):
        o = self.people.get(pid)
        if not o or o is p or not o.present or dist(p.x, p.y, o.x, o.y) > rng:
            return None
        return o

    def _chat(self, p, text):
        text = text.strip()
        if not text or not p.alive or p.waiting_train:
            return
        for o in self.people.values():
            if o.alive and not o.waiting_train and dist(o.x, o.y, p.x, p.y) <= 40:
                o.out.append({"k": "chat", "who": p.id, "name": self.label_for(o, p), "m": text})
                if o.bot and o is not p:
                    o.bot.on_chat(p, text)
        self.radio_chat(p, text)   # 무전기 (mujeon.py)

    def _greet(self, p, pid):
        o = self._person_near(p, pid, 5.0)
        if not o:
            return
        first = p.id not in o.known
        o.known.add(p.id)
        o.out.append({"k": "greet", "who": p.id, "m": f"{p.name}: \"안녕하세요, {p.name}입니다. 전에 {p.job}였어요.\""})
        p.out.append({"k": "info", "m": f"{self.label_for(p, o)}에게 인사했다."})
        if o.bot:
            o.bot.on_greet(p, first)

    def introduce(self, p, o, line):
        """p가 o에게 자기 이름을 알린다 (AI 주민 응답용)"""
        o.known.add(p.id)
        o.out.append({"k": "greet", "who": p.id, "m": f"{p.name}: \"{line}\""})

    @staticmethod
    def _hand_over_state(src, dst, item):
        """라이터 가스·호루라기 횟수처럼 물건에 딸린 상태를 함께 넘긴다."""
        if item == "라이터":
            dst.lighter, src.lighter = src.lighter, 0
        if item == "호루라기":
            dst.whistle, src.whistle = src.whistle, 0

    def _give(self, p, pid, item):
        o = self._person_near(p, pid, 3.5)
        if not o or not p.has(item):
            return
        if o.add(item) <= 0:
            food = (ITEMS.get(item) or {}).get("food")
            if not food or o.hunger >= 85:
                if not o.bot:
                    return p.say("상대가 더 들 수 없다.")
                # 재미 시험: r34 320일째 짐 꽉 찬 주민에게 삼베옷을 건네다 "상대가 더 들 수 없다" 81번 →
                # 주민은 고맙게 받아 들고(가방이 넘쳐도) 나중에 남는 짐을 내려놓는다 (bots.gather_food)
                o.inv[item] = o.inv.get(item, 0) + 1
                return self._give_done(p, o, item)
            p.take(item)   # 재미 시험 31: 짐이 꽉 찬 배고픈 이웃에게 육포를 70번 내밀다 반나절 → 그 자리에서 받아 먹는다
            o.inv[item] = o.inv.get(item, 0) + 1
            self._eat(o, item, food)
            p.food_gifts = getattr(p, "food_gifts", 0) + 1
            o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 건넨 {item}을(를) 그 자리에서 받아 먹었다."})
            p.say(f"짐이 꽉 찬 이웃이 {item}을(를) 그 자리에서 받아 먹었다. 고맙다며 웃는다.", "good")
            return self._gift_hooks(p, o, item)   # 재미 시험: r34 열여섯째 된장을 받아 먹은 이웃은 나눔으로 안 쳐서(jang_gifts) 장을 다시 담그러 감
        return self._give_done(p, o, item)

    def _give_done(self, p, o, item):
        p.take(item)
        if item == "휴대폰":
            p.phone_on = False
            o.phone_batt = max(o.phone_batt, p.phone_batt)
        self._hand_over_state(p, o, item)
        if (ITEMS.get(item) or {}).get("food"):
            p.food_gifts = getattr(p, "food_gifts", 0) + 1
        o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) {item}을(를) 건넸다."})
        p.out.append({"k": "info", "m": f"{item}을(를) 건넸다."})
        self._gift_hooks(p, o, item)

    def _gift_hooks(self, p, o, item):
        """건넨 뒤 각 장의 나눔 기록·답례 (받아 먹었어도 나눔이다)"""
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) {self.label_for(w, o)}에게 {item}을(를) 나눠 줬다.",
                     p.x, p.y, exclude=(o.id,))
        self.cloth_gift(p, o, item)
        self.jang_gift(p, o, item)
        self.honey_gift(p, o, item)
        self.dried_gift(p, o, item)
        self.dye_gift(p, o, item)
        self.jade_gift(p, o, item)
        self.yg_gift(p, o, item)   # 약과 (yakgwa.py)
        self.buchae_gift(p, o, item)   # 단오 부채 (buchae.py)
        self.ogok_gift(p, o, item)   # 대보름 오곡밥 (ogok.py)
        self.majung_gift(p, o, item)   # 갓 온 사람 마중 (majung.py)
        self.hs_gift(p, o, item)   # 밥 한 술·은혜 갚기 (bapsul.py)
        self.bs_gift(p, o, item)   # 동지헌말 버선 (beoseon.py)
        self.gang_gift(p, o, item)   # 설날 강정 (gangjeong.py)
        self.sc_gift(p, o, item)   # 새참 (saecham.py)
        self.bq_gift(p, o, item)   # 꽃다발 (kkotdabal.py)
        self.bmj_gift(p, o, item)   # 방물장수 노리개 (bangmul.py)
        self.crane_gift(p, o, item)   # 종이학 (jongihak.py)
        self.teddy_gift(p, o, item)   # 곰인형 (gomin.py)
        self.silk_gift(p, o, item)
        self.ice_gift(p, o, item)
        self.cwi_gift(p, o, item)   # 취향 (chwihyang.py)
        self.sul_gift(p, o, item)
        self.ddj_gift(p, o, item)   # 동동주 (dongdongju.py)
        self.pot_gift(p, o, item)
        self.pumasi_repay(p, o, item)
        self.sot_share(p, o, item)
        self.smith_deliver(p, o, item)
        self.gotgam_gift(p, o, item)
        self.ginseng_gift(p, o, item)
        self.mtr_gift(p, o, item)   # 미투리 (mituri.py)
        self.ayk_gift(p, o, item)   # 아욱국 (auk.py)
        self.dg_gift(p, o, item)   # 댕기 (daenggi.py)
        self.dbk_gift(p, o, item)   # 동백꽃 (dongbaek.py)
        self.bjm_gift(p, o, item)   # 복주머니 (bokjumeoni.py)
        if item == "짚신":
            p.shoe_gifts = getattr(p, "shoe_gifts", 0) + 1
            if o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 2
        if item == "도토리묵":
            p.muk_gifts = getattr(p, "muk_gifts", 0) + 1
        if item == "두부":   # 여든일곱째 장 "맷돌과 두부"
            p.dubu_gifts = getattr(p, "dubu_gifts", 0) + 1
            if o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 2
        if item in ("생고기", "구운 고기") and getattr(p, "boar_kills", 0) > 0 and self.t - getattr(p, "boar_kill_t", -1e9) < B["boar.share_window"]:   # 잡은 멧돼지 고기를 나눈다
            p.boar_shares = getattr(p, "boar_shares", 0) + 1
        if item == "떡":
            p.tteok_gifts = getattr(p, "tteok_gifts", 0) + 1
        if item == "소금":   # 귀한 소금: 받은 이웃이 무척 고마워한다
            p.salt_gifts = getattr(p, "salt_gifts", 0) + 1
            if o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 3
        if (ITEMS.get(item) or {}).get("food", {}).get("cure") and getattr(o, "ill", "") and o.bot:   # 아픈 이웃은 받은 약탕을 바로 마신다
            o.take(item)
            self.cure(o, by=p)
        if o.bot:
            o.bot.on_gift(p, item)

    def _start_steal(self, p, pid):
        if self.bound(p):
            return p.say("꽁꽁 묶여 손을 못 쓴다.")
        o = self._person_near(p, pid, 2.2)
        if not o or o.downed:
            return
        if not o.inv:
            return p.say("빈 주머니다.")
        self._set_action(p, "steal", B["combat.steal_time"], {"id": pid})

    def _finish_steal(self, p, a):
        o = self._person_near(p, a["id"], 2.6)
        if not o or not o.inv:
            return p.say("눈치를 챘는지 멀어졌다.")
        if self.lock_blocks(p, o):   # 자물쇠 (jamulsoe.py)
            return
        if self.pol_blocks(p, o):   # 파출소 (pachulso.py)
            return
        choices = self.bjm_guard(o, [i for i in o.inv if not (i == "휴대폰" and o.phone_on) and i not in o.WEIGHTLESS[1:]])   # 말·소·매 같은 짐승과 달구지는 주머니에서 못 훔친다 (재미 시험: 새 사람이 말을 잃음)   # 복주머니 (bokjumeoni.py)
        if not choices:
            return
        item = self.rng.choice(choices)
        if p.add(item) == 0:
            return
        o.take(item)
        self._hand_over_state(o, p, item)
        p.say(f"몰래 {item}을(를) 챙겼다.", "warn")
        caught = self.rng.random() < B["combat.steal_caught"] or not o.bot and o.action is None and \
            math.hypot(o.mx, o.my) == 0 and self.rng.random() < B["combat.steal_caught_idle"]
        seen = caught or any(q is not p and q is not o and q.present and q.alive and not q.downed and not (q.bot and q.bot.role == "thief")
                             and dist(q.x, q.y, p.x, p.y) < B["rope.see"] for q in self.people.values())
        self.rope_mark(p, item, seen)   # 들키면 수배 (rope.py)
        if caught:
            o.out.append({"k": "alarm", "m": f"{self.label_for(o, p)}이(가) 당신 주머니에서 {item}을(를) 빼 가는 걸 느꼈다!", "who": p.id})
            if o.bot:
                o.bot.on_stolen(p, item, True)
        else:
            o.out.append({"k": "warn", "m": f"주머니가 가벼워진 것 같다... {item}이(가) 없어졌다."})
            if o.bot:
                o.bot.on_stolen(p, item, False)
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) {self.label_for(w, o)}의 주머니에서 {item}을(를) 훔쳤다!",
                     p.x, p.y, exclude=(o.id,))

    def _start_revive(self, p, pid):
        o = self.people.get(pid)
        if not o or not o.downed or dist(p.x, p.y, o.x, o.y) > 2.8:
            return
        self._set_action(p, "revive", p.perk("person.revive_time") * self.wed_revive(p, o) * self.band_revive_k(p) * self.aed_k(p), {"id": pid})   # 붕대 (bungdae.py), 제세동기 (jesedong.py)

    def _finish_revive(self, p, a):
        o = self.people.get(a["id"])
        if not o or not o.downed or dist(p.x, p.y, o.x, o.y) > 3.2:
            return
        o.downed = False
        o.hp = B["person.revive_hp"]
        self.aed_revived(p, o)   # 제세동기 (jesedong.py)
        self.band_revived(p, o)   # 붕대 (bungdae.py)
        o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 당신을 일으켜 세웠다. 살았다."})
        p.say(f"{self.label_for(p, o)}을(를) 일으켜 세웠다.", "good")
        o.known.add(p.id)  # 생명의 은인 이름은 기억한다
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) 쓰러진 {self.label_for(w, o)}을(를) 구했다.", p.x, p.y,
                     exclude=(o.id,))
        if o.bot:
            o.bot.on_revived(p)
