"use strict";
// ── 첫날 할 일 ───────────────────────────────────
// 처음 온 사람이 무엇을 할지 헤매지 않도록, 위쪽 안내판에 할 일 한 줄과 진행을 보여 주고
// 땅 위에서 다음에 갈 곳(풀, 나무, 돌, 불)을 화살표로 가리킨다.
// 단계는 아래 표만 고치면 된다. 한 번 끝낸 단계는 다시 돌아가지 않는다.
//   item/n: 가방에 이만큼 있으면 끝 · res: 가리킬 자원 종류 · craft: 만들기 창에서 만들 것
//   done(me): 따로 끝을 판정하는 식 · fire: "pit"(불 자리) "unlit"(꺼진 불) "lit"(타는 불)을 가리킨다
const GUIDE_STEPS = [
  { id: "grass", text: "마른풀 뜯기", item: "마른풀", n: 2, res: "grass", how: "노란 풀 다발을 누르거나 옆에서 E" },
  { id: "stick", text: "나뭇가지 꺾기", item: "나뭇가지", n: 4, res: "tree", how: "나무를 누르거나 옆에서 E" },
  { id: "stone", text: "돌 줍기", item: "돌", n: 3, res: "stone", how: "회색 돌을 누르거나 옆에서 E" },
  { id: "pit", text: "모닥불 자리 만들기", craft: "모닥불 자리", how: "만들기(C)에서 모닥불 자리", done: () => !!nearFire(40) },
  { id: "light", text: "불 붙이기", fire: "unlit", how: "불 자리 옆에서 E", done: () => !!nearFire(40, true) },
  { id: "wood", text: "밤새 탈 땔감 모으기", res: "tree", fire: "lit", how: "가지를 모아 불 옆에서 E. 불이 약하면 불에, 넉넉하면 장작더미에 쌓인다", done: () => { const f = nearFire(40, true); return f && (pileCount(f) >= 4 || f[3] >= 360); } },
  { id: "torch", text: "횃불 만들기", item: "횃불", n: 1, craft: "횃불", how: "만들기(C)에서 횃불 (가지 1 + 풀 1)", done: (me) => me.torch > 0 },
  // 둘째 장: 사람과 도구와 발명
  { ch: 2, id: "greet", icon: "__chat", text: "누군가와 인사해 이름 알기", how: "사람 옆에서 G 또는 사람을 누르기", done: () => curPeople().some((p) => S.me && p[0] !== S.me.id && !/^낯선 /.test(p[5])) },
  { ch: 2, id: "rope", text: "끈 꼬기", item: "끈", n: 1, craft: "끈", how: "마른풀 3개로 끈 (넥타이도 끈 대신 된다)", done: (me) => (me.inv["넥타이"] || 0) > 0 && (me.inv["끈"] || 0) > 0 },
  { ch: 2, id: "blade", text: "돌날 깨기", item: "돌날", n: 1, craft: "돌날", how: "돌 2개를 부딪쳐 돌날" },
  { ch: 2, id: "spear", text: "돌창 만들기", item: "돌창", n: 1, craft: "돌창", how: "호랑이와 맞설 수 있는 첫 무기" },
  { ch: 2, id: "invent", icon: "__bulb", text: "기억 조각으로 발명하기", how: "만들기 창 위 초록 칸의 발명. 처음엔 실패해도 계속 해 본다", done: (me) => (me.mastered || []).length > 0 },
  { ch: 2, id: "dream", icon: "__moon", text: "밤에 불 곁에서 잠들어 꿈꾸기", how: "밤에 불 곁에서 E (눈 붙이기). 꿈에서 새 발명이 떠오른다", done: () => GUIDE.dreamt, night: true },
  // 셋째 장: 내 자리 잡기와 이웃 (집, 함께 짓기, 장사)
  { ch: 3, id: "home", icon: "풀 천막", text: "내 집 짓기 (풀 천막)", craft: "풀 천막", how: "만들기에서 풀 천막. 재료가 모자라면 터부터 잡아도 된다", done: () => myStructs().some((st) => recipes[st[1]] && recipes[st[1]].home) },
  { ch: 3, id: "help", icon: "__give", text: "이웃의 터에 재료 보태기", how: "남이 잡은 터 곁에서 E", done: () => GUIDE.helped || !S.structs.some((st) => st[1] === "터" && S.me && st[4] !== S.me.id), site: true },
  { ch: 3, id: "stall", icon: "가판", text: "가판 세우기", craft: "가판", how: "만들기에서 가판. 내 직업에 맞는 물건을 팔 수 있다", done: () => myStructs().some((st) => st[1] === "가판") },
  { ch: 3, id: "earn", icon: "조가비", text: "조가비 벌기", item: "조가비", n: 5, how: "가판에 물건을 올려 두면 지나가는 사람이 사 간다. 기다리는 동안 강가에서 조가비를 주워도 된다", stallTarget: true },
  { ch: 3, id: "hunt", icon: "가죽", text: "짐승 사냥해 가죽 얻기", item: "가죽", n: 1, how: "돌창을 들고 짐승을 누르면 살금살금 다가가 찌른다. 뛰어가면 달아난다 (PC: Ctrl 누른 채 걷기, 휴대폰: 조이스틱 살짝)", animal: ["deer", "rabbit"] },
  { ch: 3, id: "flag", icon: "마을 깃발", text: "마을에 들어가기 (또는 세우기)", craft: "마을 깃발", how: "마을 사람에게 다가가 '들어가고 싶다'고 말하자. 먼저 장작이나 먹을 것을 나눠 주면 잘 받아 준다", done: (me) => !!me.village || !!GUIDE.flagSkip },
  { ch: 3, id: "upgrade", icon: "움막", upgrade: 2, text: "집 고쳐 짓기", how: "집 곁에서 만들기. 한 단계 위 집 카드가 ▲로 보인다", done: () => myStructs().some((st) => recipes[st[1]] && recipes[st[1]].home && recipes[st[1]].home.tier >= 2) },
  // 넷째 장: 겨울 채비 (토기, 창고와 먹을거리, 가죽옷, 흙집, 가르치기)
  { ch: 4, id: "clay", icon: "진흙", text: "강가에서 진흙 캐기", item: "진흙", n: 3, res: "clay", how: "강가의 진흙을 누르거나 옆에서 E" },
  { ch: 4, id: "pot", icon: "토기", text: "토기 빚기", item: "토기", n: 1, craft: "토기", how: "진흙 3개로 토기. 만드는 법을 모르면 아는 사람에게 묻거나 불가 이야기를 듣자" },
  { ch: 4, id: "store", icon: "창고", text: "창고 짓기", craft: "창고", how: "만들기에서 창고. 겨울엔 먹을 것이 귀하다", done: () => myStructs().some((st) => st[1] === "창고") },
  { ch: 4, id: "stock", icon: "열매", text: "창고에 겨울 먹을거리 쌓기", how: "열매를 따거나 고기를 구해 창고 곁에서 E", stock: 6, done: () => stockCount() >= 6 },
  { ch: 4, id: "coat", icon: "가죽옷", text: "가죽옷 짓기", item: "가죽옷", n: 1, craft: "가죽옷", how: "가죽 3장과 끈 1개. 추위를 훨씬 덜 탄다" },
  { ch: 4, id: "mud", icon: "흙집", upgrade: 3, text: "흙집으로 고쳐 짓기", how: "진흙, 장작, 돌로 집을 단단하게. 폭풍에도 버틴다", done: () => myStructs().some((st) => recipes[st[1]] && recipes[st[1]].home && recipes[st[1]].home.tier >= 3) },
  { ch: 4, id: "teach", icon: "__bulb", text: "이웃에게 만드는 법 가르치기", how: "손에 익힌 것을 사람 곁에서 \"가르치기\"", done: () => GUIDE.taught },
  // 다섯째 장: 봄을 기다리며 (마을 지키기, 오래 타는 불빛, 나무집, 겨울 나기)
  { ch: 5, id: "fence", icon: "가시 울타리", text: "가시 울타리 두르기", craft: "가시 울타리", how: "집이나 불 곁에 울타리를 두르면 호랑이가 넘어오지 못한다", done: () => myStructs().some((st) => st[1] === "가시 울타리") || homeFenced() },
  { ch: 5, id: "lamp", icon: "등잔", text: "등잔 만들기", item: "등잔", n: 1, craft: "등잔", how: "토기에 기름(생고기)과 심지(마른풀). 겨울밤을 밝힌다" },
  { ch: 5, id: "wood4", icon: "나무집", upgrade: 4, text: "나무집으로 고쳐 짓기", how: "장작, 돌, 끈, 토기 2개와 돌도끼. 가장 따뜻하고 푹 잔다", done: () => myStructs().some((st) => recipes[st[1]] && recipes[st[1]].home && recipes[st[1]].home.tier >= 4) },
  { ch: 5, id: "prep", icon: "창고", text: "겨울 먹을거리와 땔감 채우기", how: "창고엔 먹을거리, 집 곁 장작더미엔 땔감. 겨울엔 열매가 거의 안 열린다", done: () => springPrep(S.me).ready },
  // 여섯째 장: 겨울을 넘어 (멀리서 잡는 활, 짐을 더 나르는 수레, 그리고 봄)
  { ch: 6, id: "bow", icon: "활", text: "활 만들기", item: "활", n: 1, craft: "활", how: "휜 나뭇가지에 끈을 맨다. 겨울 짐승은 겁이 많아 멀리서 쏴야 한다" },
  { ch: 6, id: "arrow", icon: "화살", text: "화살 다섯 대 깎기", item: "화살", n: 5, craft: "화살", how: "나뭇가지에 돌날을 묶는다. 쏜 화살은 주워 다시 쓸 수 있다" },
  { ch: 6, id: "whunt", icon: "활", text: "활로 겨울 짐승 잡기", how: "짐승을 누르면 열 걸음쯤에서 멈춰 쏜다. 빗나간 화살은 땅에 꽂히니 주워 오자", animal: ["deer", "rabbit"], done: (me) => (me.bowKills || 0) > 0 && !groundItem("화살", 40) },
  { ch: 6, id: "cart", icon: "수레", text: "수레 만들기", item: "수레", n: 1, craft: "수레", how: "바퀴를 굴리면 한 번에 훨씬 많이 나른다. 마트 카트처럼" },
  { ch: 6, id: "seed", icon: "씨앗", text: "강아지풀 씨앗 모으기", item: "씨앗", n: 6, craft: "씨앗", how: "마른풀 이삭을 비비면 낟알이 떨어진다. 봄에 뿌릴 씨앗이다" },
  { ch: 6, id: "spring", icon: "__fire", text: "겨울을 나고 봄 맞이하기", how: "불을 지키고 창고의 먹을거리로 버티자. 이웃이 쓰러지면 일으켜 주자", done: () => S.wx && (S.wx.season === "봄" || (S.wx.season !== "겨울" && springPrep(S.me).ready)) },
  // 일곱째 장: 첫 농사 (돌괭이, 밭, 씨 뿌리기, 싹 지키기, 거두기, 조 죽)
  { ch: 7, id: "hoe", icon: "돌괭이", text: "돌괭이 만들기", item: "돌괭이", n: 1, craft: "돌괭이", how: "돌날을 자루에 가로로 묶는다. 땅을 가는 도구" },
  { ch: 7, id: "field", icon: "밭", text: "집 곁에 밭 갈기", craft: "밭", how: "집 곁 울타리 안에 밭을 갈면 토끼가 못 들어온다", done: () => myStructs().some((st) => st[1] === "밭") },
  { ch: 7, id: "sow", icon: "씨앗", text: "밭에 씨 뿌리기", how: "씨앗을 들고 밭 곁에서 E", done: () => myStructs().some((st) => st[1] === "밭" && ((st[5] || {})["씨앗"] || (st[5] || {})["자람"] >= 100)) || (S.me && S.me.inv["조"] > 0) },
  { ch: 7, id: "sprout", grow: true, icon: "__sprout", text: "싹 지키기", how: "울타리 밖 밭엔 토끼가 꼬인다. 곁을 지키거나 활로 쫓자. 비가 오면 쑥쑥 자란다", done: () => myStructs().some((st) => st[1] === "밭" && (st[5] || {})["자람"] >= 100) || (S.me && S.me.inv["조"] > 0) },
  { ch: 7, id: "harvest", grow: true, icon: "조", text: "조 거두기", item: "조", n: 3, how: "누렇게 여문 밭 곁에서 E. 씨앗 하나가 조 세 개로 돌아온다" },
  { ch: 7, id: "porridge", crop: true, icon: "조 죽", text: "조 죽 쑤기", item: "조 죽", n: 1, craft: "조 죽", how: "불 곁에서 토기에 조 3개를 끓인다. 고기 없이도 든든하다" },
  // 여덟째 장: 한여름 밭 (물 긷기, 물 주기, 물독, 콩과 땅심, 콩조밥)
  { ch: 8, id: "draw", icon: "물 토기", text: "토기에 강물 긷기", how: "빈 토기를 들고 강가에서 E. 한여름 땡볕엔 밭이 금방 마른다", done: (me) => (me.inv["물 토기"] || 0) > 0 || (me.waterings || 0) > 0 },
  { ch: 8, id: "water", icon: "__water", text: "밭에 물 주기", how: "물 토기를 들고 밭 곁에서 E. 마른 밭은 더디 자라고, 바싹 마르면 포기가 시든다", done: (me) => (me.waterings || 0) > 0 },
  { ch: 8, id: "jar", icon: "물독", craft: "물독", text: "밭 곁에 물독 놓기", how: "진흙 8과 마른풀 2. 밭 곁에 놓으면 빗물을 받아 두었다가 곁의 밭이 마르면 스스로 물을 댄다", done: () => myStructs().some((st) => st[1] === "물독") },
  { ch: 8, id: "bean", icon: "콩", text: "덤불에서 콩 꼬투리 찾기", item: "콩", n: 4, res: "bush", how: "덤불에서 열매를 따면 덩굴의 콩 꼬투리가 함께 딸려 온다 (한여름에 가장 많다)", done: (me) => (me.beanHarv || 0) > 0 || myStructs().some((st) => st[1] === "밭" && (st[5] || {})["콩"]) },
  { ch: 8, id: "beansow", icon: "__beansprout", text: "지친 밭에 콩 심기", how: "조를 거둔 밭은 땅심이 준다. 콩을 심으면 땅이 되살아난다", done: (me) => (me.beanHarv || 0) > 0 || myStructs().some((st) => st[1] === "밭" && (st[5] || {})["콩"]) },
  { ch: 8, id: "beanharv", grow: true, icon: "콩", text: "콩 거두기", how: "물기를 살피며 기다리자. 콩은 조보다 빨리 여문다", done: (me) => (me.beanHarv || 0) > 0 },
  { ch: 8, id: "bap", crop: true, icon: "콩조밥", text: "콩조밥 짓기", item: "콩조밥", n: 1, craft: "콩조밥", how: "불 곁에서 토기에 조 2와 콩 2. 가장 든든한 밥이다" },
  // 아홉째 장: 가을걷이 (육포, 곡식 창고, 씨앗 갈무리, 첫서리 전에 거두기, 두 번째 겨울 채비)
  { ch: 9, id: "jerky", icon: "육포", text: "육포 말리기", item: "육포", n: 2, craft: "육포", how: "불 곁에서 생고기 2와 마른풀 1. 생고기는 금방 상하지만 육포는 겨우내 간다" },
  { ch: 9, id: "grain", grow: true, season: ["봄", "여름", "가을"], icon: "__grain", text: "창고에 곡식 쌓기", how: "조와 콩은 상하지 않는다. 밭에서 거둬 창고에 모으자", done: () => storeCount(["조", "콩"]) >= 10 },
  { ch: 9, id: "seedkeep", icon: "씨앗", text: "내년 씨앗 갈무리", how: "씨앗 6과 콩 3은 먹지 말고 창고에. 다 먹으면 봄에 뿌릴 게 없다", done: () => storeCount(["씨앗"]) >= 6 && storeCount(["콩"]) >= 3 },
  { ch: 9, id: "frost", grow: true, icon: "__frost", text: "첫서리 전에 가을걷이", how: "겨울이 오면 덜 여문 밭은 얼어 죽는다. 가을에 여문 밭을 거두자", done: (me) => (me.fallHarv || 0) > 0 || (S.wx && S.wx.season === "겨울") },
  { ch: 9, id: "prep9", icon: "창고", text: "두 번째 겨울 채비", how: "창고엔 먹을거리, 집 곁 장작더미엔 땔감. 곡식과 육포는 상하지 않는다", done: () => springPrep(S.me).ready },
  // 열째 장: 얼어붙은 강 (뼈 → 뼈바늘·털신, 낚싯대와 물고기, 굶주린 이웃과 나누기, 언 강 얼음 구멍 낚시, 첫 겨울 넘기기)
  { ch: 10, id: "bone", icon: "뼈", text: "짐승을 잡아 뼈 얻기", item: "뼈", n: 2, animal: ["deer", "rabbit"], how: "잡은 짐승에게서 고기·가죽과 함께 뼈가 나온다. 뼈를 깎으면 바늘과 낚싯바늘이 된다", done: (me) => (me.inv["뼈"] || 0) >= 2 || !!me.inv["뼈바늘"] || !!me.inv["낚싯대"] || (me.fish || 0) > 0 },
  { ch: 10, id: "needle", icon: "뼈바늘", text: "뼈바늘 깎기", item: "뼈바늘", n: 1, craft: "뼈바늘", how: "돌날로 뼈를 갈아 바늘을 만든다. 가죽을 촘촘히 꿰맬 수 있다" },
  { ch: 10, id: "boots", icon: "털신", text: "털신 짓기", item: "털신", n: 1, craft: "털신", how: "가죽 1과 끈 1을 뼈바늘로 꿰맨다. 발이 따뜻하면 겨울이 덜 춥다" },
  { ch: 10, id: "rod", icon: "낚싯대", text: "낚싯대 만들기", item: "낚싯대", n: 1, craft: "낚싯대", how: "나뭇가지 2와 끈 1에 뼈를 깎은 낚싯바늘. 처음엔 바늘이 쪼개지기도 한다", done: (me) => !!me.inv["낚싯대"] || (me.fish || 0) > 0 },
  { ch: 10, id: "fish", icon: "물고기", text: "물고기 세 마리 낚기", how: "낚싯대를 들고 강가에서 낚싯줄을 드리운다. 한곳에서 너무 많이 낚으면 입질이 끊기니 자리를 옮기자", done: (me) => (me.fish || 0) >= 3 },
  { ch: 10, id: "grill", icon: "구운 물고기", text: "물고기 굽기", item: "구운 물고기", n: 1, craft: "구운 물고기", how: "불 곁에서 꼬챙이에 꿰어 굽는다. 날로 먹으면 탈이 난다" },
  { ch: 10, id: "share", icon: "__share", text: "굶주린 이웃에게 먹을 것 나누기", how: "배고파 보이는 사람에게 다가가 먹을 것을 건네자. 겨울은 혼자서는 못 넘는다", done: (me) => (me.fed || 0) > 0 },
  { ch: 10, id: "icefish", season: ["겨울"], icon: "얼음 구멍", text: "언 강에 구멍 뚫고 낚기", how: "겨울엔 강이 꽁꽁 언다. 얼음 위를 걸어가 돌도끼로 구멍을 뚫고 낚싯줄을 드리우자. 구멍은 시간이 지나면 다시 언다", done: (me) => (me.iceFish || 0) > 0 },
  { ch: 10, id: "thaw", season: ["겨울", "봄"], wait: true, icon: "__sprout", text: "첫 겨울을 넘기고 봄 맞이하기", how: "얼음 구멍 낚시와 창고 먹을거리로 버티자. 이웃이 쓰러지면 일으켜 주자", done: () => S.wx && S.wx.season === "봄" },
  // 열한째 장: 곁을 지키는 개 (늑대 강아지 길들이기, 개와 사냥, 개 밥, 밤 지키기)
  { ch: 11, id: "pup", icon: "__dog", text: "숲에서 늑대 강아지 찾기", how: "어미 잃은 강아지가 숲을 헤맨다. 뛰어가면 달아나니 뼈나 고기를 들고 천천히 다가가자", done: () => !!myDog() || (S.pos && (S.dogs || []).some((d) => !d[4] && dist(d[1], d[2], S.pos.x, S.pos.y) < 10)) },
  { ch: 11, id: "tame", icon: "__dog", text: "강아지 길들이기", how: "먹이를 건넬 때마다 믿음이 쌓인다. 한 번 먹으면 한동안 배불러 하니, 틈틈이 다시 주자", done: () => !!myDog() },
  { ch: 11, id: "dfeed", icon: "뼈", text: "개 밥 챙기기", how: "개도 하루 한 번은 먹어야 한다. 굶기면 낑낑대다 숲으로 떠난다. 잡은 짐승의 뼈를 주자", done: (me) => (me.dogFeeds || 0) > 0 },
  { ch: 11, id: "dhunt", icon: "가죽", text: "개와 함께 토끼 사냥", how: "낮에 개와 함께 토끼가 있는 풀밭을 걸으면 개가 쫓아가 물어 온다", done: (me) => (me.dogCatch || 0) > 0 },
  { ch: 11, id: "dguard", night: true, icon: "__moon", text: "개와 함께 밤 지키기", how: "배부른 개는 밤에 호랑이를 맡으면 짖어 알리고, 나를 노리는 호랑이에게 달려든다. 집 곁에서 \"기다려\" 하면 집을 지킨다", done: (me) => (me.dogNights || 0) > 0 || (me.dogBarks || 0) > 0 },
  // 열두째 장: 여름 잔치 (잔칫상, 음식 올리기, 잔치 알리기, 손님 대접, 잔치로 마을 키우기)
  { ch: 12, id: "table", icon: "잔칫상", text: "잔칫상 차리기", craft: "잔칫상", how: "장작 4, 나뭇가지 4, 돌 2. 집 곁 넓은 곳에 놓자", done: () => !!myTable() },
  { ch: 12, id: "dishes", icon: "콩조밥", text: "잔칫상에 음식 올리기", how: "익힌 음식 네 개, 두 가지 넘게. 창고의 곡식과 고기로 지어 오자", done: (me) => (me.feastCalls || 0) > 0 || feastReady() },
  { ch: 12, id: "call", icon: "__feast", text: "잔치 알리기", how: "낮에 잔칫상 곁에서. 주민들이 하던 일을 멈추고 모여든다", done: (me) => (me.feastCalls || 0) > 0 },
  { ch: 12, id: "guests", icon: "__share", text: "손님 셋 대접하기", how: "잔치에서 함께 먹은 사람들은 서로 이름을 알고 나를 오래 기억한다", done: (me) => (me.feastGuests || 0) >= 3 },
  { ch: 13, id: "trappit", icon: "함정", text: "호랑이 함정 파기", craft: "함정", how: "돌괭이를 들고 나뭇가지 6, 마른풀 4. 불에서 12m 넘게 떨어진, 호랑이 굴 쪽 길목에 판다", done: (me) => myStructs().some((st) => st[1] === "함정") || (me.trapCatch || 0) > 0 || (me.baits || 0) > 0 },   // id 가 1장 "pit"(모닥불 자리)과 겹쳐 늘 끝난 것으로 건너뛰었다 (재미 시험 27)
  { ch: 13, id: "bait", icon: "생고기", text: "함정에 미끼 얹기", how: "생고기를 얹어 두면 밤에 호랑이가 사람보다 미끼 냄새를 먼저 쫓는다", done: (me) => (me.baits || 0) >= 1 },
  { ch: 13, id: "caught", icon: "__tiger", text: "호랑이가 빠지기를 기다리기", how: "밤엔 불가에서 기다리자. 구덩이에 빠지면 울부짖는 소리가 난다. 돌창이나 활을 챙겨 두자", done: (me) => (me.trapCatch || 0) >= 1 },
  { ch: 13, id: "slay", icon: "호랑이 가죽", text: "구덩이에 빠진 호랑이 잡기", how: "구덩이는 오래 못 버틴다. 돌창은 앞발이 안 닿는 거리에서 닿는다. 이웃과 함께 찌르자", done: (me) => (me.tigerKills || 0) >= 1 || (me.trapKills || 0) >= 1 },
  { ch: 13, id: "tale", icon: "__chat", text: "불가에서 호랑이 이야기 들려주기", how: "밤에 사람들이 모인 불가에서 호랑이 잡은 이야기를 하자. 마을 없는 이웃이 들어와 살고 싶어 한다", done: (me) => (me.tigerTales || 0) >= 1 },
  { ch: 14, id: "ore", icon: "구리돌", text: "구리돌 캐기", how: "바위 지대에 푸른 줄무늬가 든 돌이 있다. 두 개 캐 오자 (멀다. 아침 일찍 나서자)", done: (me) => (me.inv["구리돌"] || 0) >= 2 || (me.kilnFires || 0) > 0 },
  { ch: 14, id: "kiln", icon: "가마", text: "가마 짓기", craft: "가마", how: "진흙 10, 돌 6, 장작 2. 집 곁에 둥근 가마를 쌓자", done: () => myStructs().some((st) => st[1] === "가마") },
  { ch: 14, id: "smelt", icon: "구리", text: "가마에서 구리 녹이기", how: "구리돌 2와 장작 3을 넣고 지피면 한참 뒤 구리가 녹아 나온다. 굽는 동안 가마 곁은 따뜻하다", done: (me) => (me.smelts || 0) >= 1 },
  { ch: 14, id: "axe", icon: "구리 도끼", text: "구리 도끼 만들기", craft: "구리 도끼", how: "구리 1, 나뭇가지 1, 끈 1. 불 곁에서 두들겨 날을 세운다. 나무·돌을 훨씬 빨리 캔다", done: (me) => !!me.inv["구리 도끼"] },
  { ch: 14, id: "bell", icon: "마을 종", text: "마을 종 달기", craft: "마을 종", how: "구리 2, 장작 2, 끈 2. 불가 곁에 단다. 밤에 호랑이가 다가오면 쳐서 쫓는다", done: () => S.structs.some((st) => st[1] === "마을 종" && S.me && st[4] === S.me.id) },
  { ch: 14, id: "ring", night: true, icon: "__moon", text: "밤에 종을 쳐 마을 지키기", how: "밤에 종 곁에 있다가 호랑이 숨소리가 들리면 종을 치자. 잠든 이웃도 깬다", done: (me) => (me.bellRings || 0) >= 1 },
  { ch: 15, id: "hemp", icon: "삼 줄기", text: "강가에서 삼 베기", item: "삼 줄기", n: 6, how: "강가 둔치에 손바닥 잎을 단 키 큰 풀이 무리 지어 있다. 줄기 6개를 베어 오자", done: (me) => (me.inv["삼 줄기"] || 0) >= 6 || (me.spins || 0) >= 2 || (me.threads || 0) >= 4 || myStructs().some((st) => st[1] === "그물") },
  { ch: 15, id: "wheel", icon: "물레", text: "물레 짓기", craft: "물레", how: "나뭇가지 4, 돌 2, 끈 2. 집 곁에 바퀴 달린 물레를 세우자", done: () => myStructs().some((st) => st[1] === "물레") || myStructs().some((st) => st[1] === "그물") },
  { ch: 15, id: "spin", icon: "실", text: "삼실 4타래 잣기", how: "물레에 삼 줄기 3개를 걸면 한참 돌아 실 2타래가 감긴다. 두 번 돌리자", done: (me) => (me.threads || 0) >= 4 || myStructs().some((st) => st[1] === "그물") },
  { ch: 15, id: "net", icon: "그물", season: ["봄", "여름", "가을"], text: "강가에 그물 치기", craft: "그물", how: "실 4, 끈 2, 뼈바늘로 엮는다. 강물 가장자리에서 떠서 그 자리에 친다", done: () => myStructs().some((st) => st[1] === "그물") },
  { ch: 15, id: "haul", icon: "물고기", season: ["봄", "여름", "가을"], text: "그물에 걸린 물고기 건지기", how: "그물은 내가 없을 때도 물고기를 잡는다 (밤에 더 잘 걸린다). 물고기 4마리를 건지자", done: (me) => (me.netFish || 0) >= 4 },
  { ch: 16, id: "hawser", icon: "밧줄", text: "밧줄 꼬기", craft: "밧줄", how: "실 3, 끈 2를 세 가닥으로 꼰다. 실은 물레에서 잣자", done: (me) => !!me.inv["밧줄"] || (me.stonesHauled || 0) > 0 || (me.dolmens || 0) > 0 },
  { ch: 16, id: "rollers", icon: "굴림목", text: "굴림목 4개 다듬기", craft: "굴림목", item: "굴림목", n: 4, how: "나뭇가지 3을 구리 도끼로 다듬으면 굴림목 2개. 큰 돌 밑에 깔면 굴러간다", done: (me) => (me.inv["굴림목"] || 0) >= 4 || (me.stonesHauled || 0) > 0 || (me.dolmens || 0) > 0 },
  { ch: 16, id: "drag", icon: "큰 돌", text: "큰 돌을 집까지 끌기", how: "밧줄을 걸고 영차! 혼자면 아주 느리다. 이웃이 거들면 몇 배나 빨라진다", done: (me) => (me.stonesHauled || 0) > 0 || (me.dolmens || 0) > 0 },
  { ch: 16, id: "raise", icon: "고인돌", text: "고인돌 세우기", how: "돌 6개로 받침을 괴고 진흙 4개로 틈을 메워 덮개돌을 올린다", done: (me) => (me.dolmens || 0) > 0 },
  { ch: 16, id: "rite", icon: "__moon", text: "고인돌 앞에서 제사 지내기", how: "익힌 음식이나 열매를 올리고 절하자. 그날 밤 둘레엔 호랑이가 들지 못한다", done: (me) => (me.rites || 0) > 0 },
  { ch: 17, id: "riceseed", icon: "볍씨", text: "들벼에서 볍씨 훑기", item: "볍씨", n: 6, how: "강 하류의 물가 습지에 누런 이삭이 고개 숙인 들벼가 있다. 멀다. 아침 일찍 나서자", done: (me) => (me.inv["볍씨"] || 0) >= 6 || (me.riceHarv || 0) > 0 || myStructs().some((st) => st[1] === "논" && (st[5] || {})["볍씨"]) },
  { ch: 17, id: "paddy", icon: "논", text: "강가에 논 일구기", craft: "논", how: "진흙 6, 돌 4, 돌괭이. 강물을 끌어 댈 수 있는 강가에 흙둑을 두른다", done: () => myStructs().some((st) => st[1] === "논") },
  { ch: 17, id: "sluice", icon: "__drop", text: "물꼬 트기", how: "논둑 한쪽을 터서 강물을 들이자. 물이 찰랑이면 모를 낼 수 있다", done: (me) => (me.sluices || 0) > 0 },
  { ch: 17, id: "ricesow", icon: "볍씨", text: "논에 볍씨 뿌리기", how: "물이 찬 논에 볍씨를 뿌리자", done: (me) => (me.riceHarv || 0) > 0 || myStructs().some((st) => st[1] === "논" && (st[5] || {})["볍씨"]) },
  { ch: 17, id: "riceharv", icon: "쌀", text: "벼 거두기", how: "벼는 물에 잠겨 자란다. 폭우가 오면 물꼬를 막아야 벼가 안 쓸려 간다", done: (me) => (me.riceHarv || 0) > 0 },
  { ch: 17, id: "ricebap", icon: "쌀밥", text: "쌀밥 짓기", craft: "쌀밥", how: "쌀 3을 토기에 안쳐 불 곁에서 뜸을 들인다. 이 땅에서 가장 귀한 밥", done: (me) => !!me.inv["쌀밥"] },
  { ch: 18, id: "loom", icon: "베틀", text: "베틀 짓기", craft: "베틀", how: "나뭇가지 6, 끈 3, 돌 2. 집 곁에 기둥 둘을 세우고 날실을 걸 가로대를 얹자", done: () => myStructs().some((st) => st[1] === "베틀") },
  { ch: 18, id: "weave", icon: "삼베", text: "삼베 2필 짜기", how: "베틀에 실 2타래를 걸면 북이 오가며 삼베 한 필이 짜인다. 실은 물레로 잣자", done: (me) => (me.cloths || 0) >= 2 },
  { ch: 18, id: "sack", icon: "삼베 자루", text: "삼베 자루 짓기", craft: "삼베 자루", how: "삼베 1, 끈 2, 뼈바늘. 등에 메면 짐을 훨씬 많이 든다", done: (me) => !!me.inv["삼베 자루"] },
  { ch: 18, id: "shirt", icon: "삼베옷", text: "삼베옷 짓기", craft: "삼베옷", how: "삼베 2, 뼈바늘. 비에 젖어도 덜 춥다", done: (me) => !!me.inv["삼베옷"] || (me.clothGifts || 0) > 0 },
  { ch: 18, id: "clothgift", icon: "삼베옷", text: "이웃에게 삼베옷 지어 주기", how: "한 벌 더 지어 이웃에게 건네자. 마을 없는 이웃은 고마워하며 내 마을로 온다", done: (me) => (me.clothGifts || 0) > 0 },
  { ch: 19, id: "herb", icon: "약초", text: "약초 4포기 캐기", item: "약초", n: 4, how: "큰 나무 그늘에 톱니 잎, 자잘한 흰 꽃이 핀 풀이 있다. 쌉싸름한 냄새가 난다", done: (me) => (me.inv["약초"] || 0) >= 4 || !!me.inv["약탕"] || (me.illCures || 0) > 0 },
  { ch: 19, id: "brew", icon: "약탕", text: "약탕 달이기", craft: "약탕", how: "약초 2를 토기에 넣고 불 곁에서 오래 달인다. 배탈·고뿔이 낫는다", done: (me) => !!me.inv["약탕"] || (me.illCures || 0) > 0 },
  { ch: 19, id: "tend", icon: "__share", text: "아픈 이웃에게 약탕 건네기", how: "얼굴이 파리하고 식은땀을 흘리는 이웃이 있다. 약탕을 건네자", done: (me) => (me.illCures || 0) > 0 },
  { ch: 19, id: "medkit", icon: "약탕", text: "약탕 2그릇 챙겨 두기", how: "고뿔은 겨울에 찾아온다. 미리 달여 가방에 넣어 두자", done: (me) => (me.inv["약탕"] || 0) >= 2 },
  { ch: 20, id: "millbuild", icon: "물레방아", text: "강가에 물레방아 세우기", craft: "물레방아", how: "굴림목 2, 밧줄 1, 나뭇가지 8, 돌 6, 진흙 4, 구리 도끼. 강물이 바퀴를 돌리는 물가에 세운다", done: () => S.structs.some((st) => st[1] === "물레방아" && st[4] === S.me.id) },
  { ch: 20, id: "grind", icon: "가루", text: "곡식 4되 찧어 가루 내기", how: "확에 조나 쌀을 부으면 강물이 대신 찧어 준다. 다 되면 가루를 퍼 담자", done: (me) => (me.flour || 0) >= 4 },
  { ch: 20, id: "tteok", icon: "떡", text: "떡 찌기", craft: "떡", how: "가루 3을 토기 시루에 앉혀 불 곁에서 찐다. 쫀득하고 기분이 좋아진다", done: (me) => !!me.inv["떡"] || (me.tteokGifts || 0) > 0 },
  { ch: 20, id: "tteokshare", icon: "떡", text: "이웃에게 떡 돌리기", how: "새로 들인 물레방아 떡을 이웃에게 나누자. 곡식 있는 이웃이 찧으러 오면 삯을 받는다", done: (me) => (me.tteokGifts || 0) > 0 },
  { ch: 21, id: "beams", icon: "굴림목", text: "다리 놓을 굴림목 6개 다듬기", craft: "굴림목", item: "굴림목", n: 6, how: "나뭇가지 3을 구리 도끼로 다듬으면 굴림목 2개. 강을 가로지를 만큼 길게", done: (me) => (me.inv["굴림목"] || 0) >= 6 || S.structs.some((st) => st[1] === "다리" && st[4] === S.me.id) },
  { ch: 21, id: "lashing", icon: "밧줄", text: "밧줄 2개 꼬기", craft: "밧줄", item: "밧줄", n: 2, how: "실 3, 끈 2를 꼬아 밧줄 하나. 굴림목을 단단히 묶는다", done: (me) => (me.inv["밧줄"] || 0) >= 2 || S.structs.some((st) => st[1] === "다리" && st[4] === S.me.id) },
  { ch: 21, id: "bridgebuild", icon: "다리", text: "강에 다리 놓기", craft: "다리", how: "굴림목 6, 밧줄 2, 돌 8, 구리 도끼. 강폭이 좁은 물가에서 놓는다", done: () => S.structs.some((st) => st[1] === "다리" && st[4] === S.me.id) },
  { ch: 21, id: "cross", icon: "__walk", text: "다리로 강을 건너 오가기", how: "젖지 않고, 떠내려가지 않고 강을 건넌다. 건너편에 다녀오자", done: (me) => (me.crossings || 0) >= 2 },
  { ch: 22, id: "tin", icon: "주석돌", text: "강 건너편에서 주석돌 2개 캐기", item: "주석돌", n: 2, how: "희끗하고 무거운 돌은 이쪽 기슭엔 없다. 다리로 강을 건너 둔덕을 살피자", done: (me) => (me.inv["주석돌"] || 0) >= 2 || (me.bronzeCasts || 0) >= 2 },
  { ch: 22, id: "mold", icon: "거푸집", text: "진흙 거푸집 굽기", craft: "거푸집", how: "진흙 3, 돌 1. 칼과 둥근 거울 모양을 파서 불에 굽는다. 닳지 않는다", done: (me) => !!me.inv["거푸집"] },
  { ch: 22, id: "cast", icon: "청동", text: "가마에서 청동 2덩이 붓기", how: "구리 1과 주석돌 1, 장작 3을 넣고 거푸집을 대면 한참 뒤 청동이 굳는다. 두 번 붓자", done: (me) => (me.bronzes || 0) >= 2 || (me.inv["청동 검"] && me.inv["청동 거울"]) },
  { ch: 22, id: "sword", icon: "청동 검", text: "청동 검 만들기", craft: "청동 검", how: "청동 1, 나뭇가지 1, 끈 1. 날을 갈아 자루에 박는다. 창이 닿는 거리에서 호랑이를 세게 벤다", done: (me) => !!me.inv["청동 검"] },
  { ch: 22, id: "mirror", icon: "청동 거울", text: "청동 거울 만들기", craft: "청동 거울", how: "청동 1, 돌 1. 둥근 판을 돌로 오래 문질러 반들반들하게", done: (me) => !!me.inv["청동 거울"] },
  { ch: 22, id: "shine", icon: "청동 거울", text: "해 있는 낮에 이웃 앞에서 거울 비추기", how: "번쩍이는 빛에 이웃이 기뻐한다. 호랑이도 눈이 부셔 달아난다", done: (me) => (me.mirrorSeen || 0) >= 1 },
  { ch: 23, id: "jangbean", icon: "콩", text: "메주 쑬 콩 8알 모으기", item: "콩", n: 8, how: "덤불 열매를 따면 콩이 섞여 나오고, 밭에 콩을 심어 거둘 수도 있다. 창고에 있으면 꺼내자", done: (me) => (me.inv["콩"] || 0) >= 8 || (me.inv["메주"] || 0) >= 2 || (me.jangPuts || 0) >= 2 },
  { ch: 23, id: "meju", icon: "메주", text: "메주 2덩이 쑤기", craft: "메주", item: "메주", n: 2, how: "콩 4를 토기에 푹 삶아 찧고 네모나게 빚는다. 불 곁에서", done: (me) => (me.inv["메주"] || 0) >= 2 || (me.jangPuts || 0) >= 2 },
  { ch: 23, id: "crock", icon: "장독", text: "집 곁에 장독 앉히기", craft: "장독", how: "진흙 6, 돌 2. 볕 잘 드는 집 곁에 배부른 독을 앉히자", done: () => myStructs().some((st) => st[1] === "장독") },
  { ch: 23, id: "steep", icon: "메주", text: "장독에 메주 담그기", how: "메주 2덩이를 넣고 물 토기로 물을 붓는다. 물은 강이나 물독에서 길어 오자", done: (me) => (me.jangPuts || 0) >= 2 },
  { ch: 23, id: "ripen", icon: "된장", text: "된장이 익으면 푸기", how: "한낮엔 빨리, 밤과 겨울엔 천천히 익는다. 기다리는 동안 다른 일을 하자", done: (me) => (me.jangMade || 0) >= 1 },
  { ch: 23, id: "soup", icon: "된장국", text: "된장국 끓이기", craft: "된장국", how: "된장 1, 조 1을 토기에 넣고 불 곁에서 끓인다. 배가 오래 든든하고 속이 따뜻하다", done: (me) => !!me.inv["된장국"] || (me.jangGifts || 0) > 0 },
  { ch: 23, id: "jangshare", icon: "된장", text: "이웃에게 된장 나누기", how: "장맛은 집집마다 다르다. 이웃에게 한 덩이 건네자", done: (me) => (me.jangGifts || 0) > 0 },
  { ch: 24, id: "beaconbuild", icon: "봉화대", text: "바위 언덕에 봉화대 쌓기", craft: "봉화대", how: "돌 10, 진흙 4, 나뭇가지 6. 멀리서 보이는 바위 언덕(회색 땅)에 돌 굴뚝을 쌓자", done: () => myStructs().some((st) => st[1] === "봉화대") },
  { ch: 24, id: "beaconfuel", icon: "장작", text: "봉화에 넣을 장작 4·마른풀 챙기기", item: "장작", n: 4, how: "장작 4와 마른풀 1, 불씨(부싯돌이나 라이터)를 챙기자", done: (me) => ((me.inv["장작"] || 0) >= ((S.balance || {})["beacon.wood"] ?? 4) && me.inv["마른풀"]) || (me.beaconLights || 0) > 0 },
  { ch: 24, id: "beaconlight", icon: "봉화대", text: "낮에 봉화 올리기", how: "낮엔 흰 연기, 밤엔 불꽃이 멀리서 보인다. 이웃은 낮에만 달려온다", done: (me) => (me.beaconLights || 0) > 0 },
  { ch: 24, id: "beaconcall", icon: "__share", text: "봉화를 보고 이웃이 모이기", how: "봉화대 곁에서 기다리자. 마을 사람과 도와준 이웃은 꼭 온다. 꺼지면 다시 올리자", done: (me) => (me.beaconAnswers || 0) > 0 },
  { ch: 25, id: "carvestone", icon: "새김 바위", text: "바위 언덕에 새김 바위 다듬기", craft: "새김 바위", how: "돌 4, 진흙 2, 돌날. 바위 언덕(회색 땅)의 너른 바위 면을 갈아 고르고 붉은 흙을 바르자", done: () => myStructs().some((st) => st[1] === "새김 바위") },
  { ch: 25, id: "carve", icon: "돌날", text: "아는 발명 두 가지를 그림으로 새기기", how: "토기 굽는 법, 활 만드는 법... 내가 죽어도 바위는 남아 다음 사람이 보고 배운다", done: (me) => (me.carvings || 0) >= 2 },
  { ch: 25, id: "rockread", icon: "__bulb", text: "이웃이 새김을 보고 배우기", how: "이웃이 낮에 바위를 찾아와 그림을 읽는다. 그동안 다른 일을 하자", done: (me) => (me.carveTaught || 0) > 0 },
  { ch: 26, id: "saltgo", icon: "소금 흙", text: "먼 소금밭에서 소금 흙 6 긁어 오기", item: "소금 흙", n: 6, how: "450m 넘게 떨어진 너른 땅에 하얗게 소금이 앉은 곳이 있다. 아침 일찍 먹을 것을 챙겨 떠나자", done: (me) => (me.inv["소금 흙"] || 0) + 3 * (me.inv["소금"] || 0) >= 6 || !!me.inv["절인 고기"] || !!me.inv["자반"] || (me.saltGifts || 0) > 0 },
  { ch: 26, id: "saltboil", icon: "소금", text: "토기에 소금 2줌 졸이기", craft: "소금", item: "소금", n: 2, how: "소금 흙 3을 물에 풀어 거르고 토기에 졸인다. 불 곁에서", done: (me) => (me.inv["소금"] || 0) >= 2 || ((me.inv["소금"] || 0) >= 1 && (me.inv["절인 고기"] || me.inv["자반"])) || (me.saltGifts || 0) > 0 },
  { ch: 26, id: "saltmeat", icon: "절인 고기", text: "고기나 물고기를 소금에 절이기", how: "생고기 2나 물고기 2에 소금 1. 절이면 여름에도 상하지 않는다", done: (me) => !!me.inv["절인 고기"] || !!me.inv["자반"] || (me.saltGifts || 0) > 0 },
  { ch: 26, id: "saltshare", icon: "소금", text: "이웃에게 소금 나누기", how: "귀한 소금 한 줌이면 이웃은 오래 고마워한다", done: (me) => (me.saltGifts || 0) > 0 },
  { ch: 27, id: "welldig", icon: "우물", text: "강에서 먼 곳에 우물 파기", craft: "우물", how: "돌 10, 진흙 4, 밧줄 1, 나뭇가지 4, 돌괭이. 강에서 30m 넘게 떨어진 집 곁을 깊이 파고 돌을 둘러 쌓자", done: () => myStructs().some((st) => st[1] === "우물") },
  { ch: 27, id: "welldraw", icon: "물 토기", text: "우물에서 물 긷기", how: "빈 토기를 들고 우물 곁에서 E. 강까지 가지 않아도 마르지 않는 물이 나온다", done: (me) => (me.wellDraws || 0) > 0 },
  { ch: 27, id: "welldrink", icon: "우물", text: "시원한 우물물 마시기", how: "두레박으로 떠 마시면 기운이 돈다. 한여름엔 더 시원하다", done: (me) => (me.wellDrinks || 0) > 0 },
  { ch: 27, id: "wellshare", icon: "__share", text: "이웃이 내 우물을 쓰기", how: "가까운 이웃이 낮에 물을 마시러 온다. 그동안 다른 일을 하자", done: (me) => (me.wellUsers || 0) > 0 },
  { ch: 28, id: "ondolbuild", icon: "구들", text: "집 곁에 구들 놓기", craft: "구들", how: "돌 12, 진흙 6, 나뭇가지 4, 돌괭이. 방바닥 밑으로 불길이 지나가게 고래를 내고 넓적한 돌을 덮자", done: () => myStructs().some((st) => st[1] === "구들") },
  { ch: 28, id: "ondolfire", icon: "장작", text: "아궁이에 장작 때기", item: "장작", n: 3, how: "장작 3과 불씨. 아궁이에 불을 때면 방바닥이 따끈해진다", done: (me) => (me.ondolFires || 0) > 0 },
  { ch: 28, id: "ondolnight", icon: "__moon", text: "뜨끈한 구들방에서 하룻밤 자기", how: "해가 지기 전에 아궁이에 불을 때고 집 안에서 E (눈 붙이기). 밖에 불을 지키지 않아도 밤새 따뜻하다", done: (me) => (me.ondolNights || 0) > 0, night: true },
  { ch: 29, id: "smoke", icon: "횃불", text: "횃불에 불 붙여 들기", how: "벌은 연기를 맡으면 얌전해진다. 타는 불 곁에서 횃불에 불을 옮기자 (횃불: 나뭇가지와 마른풀)", done: (me) => (me.torch || 0) > 0 || (me.honeyTakes || 0) > 0 },
  { ch: 29, id: "honey", icon: "꿀", text: "연기를 쐬며 벌집에서 꿀 따기", how: "숲 큰 나무에 매달린 벌집. 횃불을 든 채로 따면 쏘이지 않는다", done: (me) => (me.honeyTakes || 0) > 0 },
  { ch: 29, id: "candle", icon: "밀초", text: "밀랍으로 밀초 빚기", craft: "밀초", item: "밀초", n: 1, how: "밀랍 2와 끈 1. 불 곁에서 녹여 심지에 입힌다. 횃불보다 훨씬 오래 탄다", done: (me) => !!me.inv["밀초"] || (me.candlesLit || 0) > 0 },
  { ch: 29, id: "honeyshare", icon: "꿀", text: "이웃에게 꿀 나누기", how: "달콤한 꿀 한 덩이면 이웃이 오래 고마워한다", done: (me) => (me.honeyGifts || 0) > 0 },
  { ch: 30, id: "flutemake", icon: "흙피리", text: "흙피리 빚어 굽기", craft: "흙피리", item: "흙피리", n: 1, how: "진흙 2를 새알처럼 빚고 뼈바늘로 구멍을 뚫어 불 곁에서 굽는다", done: (me) => !!me.inv["흙피리"] || (me.flutePlays || 0) > 0 },
  { ch: 30, id: "fluteplay", icon: "흙피리", text: "흙피리 불어 보기", how: "가락이 퍼지면 곁의 사람들 기분이 좋아진다", done: (me) => (me.flutePlays || 0) > 0 },
  { ch: 30, id: "flutecrowd", icon: "__share", text: "이웃 둘이 모여 가락을 듣기", how: "이웃이 많은 곳(마을)에서 불면 하던 일을 멈추고 모여든다. 곡이 끝날 때까지 자리를 지키자", done: (me) => (me.fluteBest || 0) >= 2 },
  { ch: 31, id: "snareset", icon: "올가미", text: "풀밭에 올가미 놓기", craft: "올가미", how: "끈 2, 나뭇가지 1. 불에서 멀리 떨어진 풀밭(연두색 땅)에 놓자", done: (me) => myStructs().some((st) => st[1] === "올가미") || (me.rabbitsCaught || 0) > 0 },
  { ch: 31, id: "snarebait", icon: "열매", text: "올가미에 열매 미끼 걸기", how: "열매 냄새를 맡고 토끼가 온다. 걸고 나면 멀찍이 물러나 기다리자", done: (me) => (me.snareBaits || 0) > 0 },
  { ch: 31, id: "rabbitcatch", icon: "산 토끼", text: "산 토끼 두 마리 잡기", how: "걸린 토끼를 꺼내고 미끼를 다시 걸자. 두 마리가 있어야 새끼를 친다", done: (me) => (me.rabbitsCaught || 0) >= 2 || (me.rabbitsBorn || 0) > 0 },
  { ch: 31, id: "hutchbuild", icon: "토끼 우리", text: "집 곁에 토끼 우리 짓기", craft: "토끼 우리", how: "나뭇가지 10, 끈 2, 마른풀 4. 촘촘히 엮어 울을 치자", done: () => myStructs().some((st) => st[1] === "토끼 우리") },
  { ch: 31, id: "hutchput", icon: "산 토끼", text: "우리에 토끼 두 마리 넣기", how: "산 토끼를 우리에 넣자", done: (me) => myStructs().some((st) => st[1] === "토끼 우리" && ((st[5] || {})["토끼"] || 0) >= 2) || (me.rabbitsBorn || 0) > 0 },
  { ch: 31, id: "hutchfeed", icon: "마른풀", text: "우리에 풀 넣어 주기", how: "마른풀이나 열매를 넣어 주자. 먹이가 떨어지면 토끼가 달아난다", done: (me) => myStructs().some((st) => st[1] === "토끼 우리" && ((st[5] || {})["먹이"] || 0) > 0) || (me.rabbitsBorn || 0) > 0 },
  { ch: 31, id: "breed", icon: "산 토끼", text: "토끼가 새끼 치기", how: "먹이가 떨어지지 않게 돌보며 기다리자. 그동안 다른 일을 하자", done: (me) => (me.rabbitsBorn || 0) > 0 },
  { ch: 32, id: "mapmake", icon: "지도", text: "가죽에 지도 그리기", craft: "지도", item: "지도", n: 1, how: "가죽 1, 진흙 1, 나뭇가지 1. 다녀온 강과 숲, 집을 진흙 물감으로 그린다", done: (me) => !!me.inv["지도"] || (typeof MAPV !== "undefined" && MAPV.opened > 0) },
  { ch: 32, id: "mapopen", icon: "지도", text: "지도 펼쳐 보기 (N)", how: "다닌 곳만 그려진다. 소금밭·벌집·구리돌도 본 곳이면 표시된다", done: () => typeof MAPV !== "undefined" && MAPV.opened > 0 },
  { ch: 32, id: "mapwalk", icon: "지도", text: "지도에서 가 볼 곳을 눌러 걸어가기", how: "지도를 펼쳐 가고 싶은 곳을 누르면 그리로 걸어간다", done: () => typeof MAPV !== "undefined" && MAPV.walks > 0 },
  { ch: 33, id: "boararm", icon: "돌창", text: "멧돼지 잡을 창이나 활 챙기기", how: "멧돼지는 달아나지 않고 들이받는다. 창(청동 검)이나 활과 화살을 들자", done: (me) => !!(me.inv["돌창"] || me.inv["청동 검"] || (me.inv["활"] && me.inv["화살"])) || (me.boarKills || 0) > 0 },
  { ch: 33, id: "boarhunt", icon: "생고기", text: "숲에서 멧돼지 잡기", how: "숲 속 멧돼지. 다치게 하면 성나서 들이받는다. 체력이 떨어지면 불가로 물러서자 (불빛 안엔 오지 않는다)", done: (me) => (me.boarKills || 0) > 0 },
  { ch: 33, id: "tusk", icon: "엄니 목걸이", text: "엄니 목걸이 꿰기", craft: "엄니 목걸이", item: "엄니 목걸이", n: 1, how: "잡은 멧돼지의 엄니를 챙겨 끈에 꿰자", done: (me) => !!me.inv["엄니 목걸이"] },
  { ch: 33, id: "boarshare", icon: "생고기", text: "멧돼지 고기를 이웃과 나누기", how: "큰 짐승을 잡으면 혼자 다 못 먹는다. 이웃에게 고기를 나누자", done: (me) => (me.boarShares || 0) > 0 },
  { ch: 107, id: "giwabake", icon: "기와", text: "기와 열두 장 굽기", item: "기와", n: 12, craft: "기와", how: "진흙 3과 숯 1을 불에 구우면 네 장. 숯은 숯가마에서", done: (me) => (me.inv["기와"] || 0) >= 12 || (me.giwaHouse || 0) > 0 },
  { ch: 107, id: "giwahouse", icon: "기와집", upgrade: 5, text: "나무집을 기와집으로 고쳐 짓기", how: "기와 12, 돌 6, 진흙 4. 지붕이 삭지 않고 가장 따뜻하다", done: () => myStructs().some((st) => recipes[st[1]] && recipes[st[1]].home && recipes[st[1]].home.tier >= 5) },
  { ch: 108, id: "hawkglove", icon: "매 장갑", text: "매 장갑 만들기", item: "매 장갑", n: 1, craft: "매 장갑", how: "가죽 2, 끈 1. 매 발톱을 받아 낼 두꺼운 장갑", done: (me) => !!me.inv["매 장갑"] || (me.hawkTamed || 0) > 0 },
  { ch: 108, id: "hawkcall", icon: "매", text: "큰 나무 곁에서 고기를 흔들어 매 부르기", how: "고기 한 점을 쥐고 나무 곁에서 부른다. 안 오면 다시. 오면 고기를 받아먹고 팔에 앉는다", done: (me) => (me.hawkTamed || 0) > 0 },
  { ch: 108, id: "hawkhunt", icon: "매", text: "매를 날려 토끼나 꿩 잡기", how: "45m 안 토끼·꿩을 노린다. 배고프면 날지 않으니 고기를 먹이자. 굶기면 떠난다", done: (me) => (me.hawkKills || 0) > 0 },
  { ch: 109, id: "yeotmalt", icon: "엿기름", text: "볍씨를 싹 틔워 엿기름 만들기", item: "엿기름", n: 1, craft: "엿기름", how: "볍씨 2. 불려 싹을 틔워 말려 빻는다", done: (me) => !!me.inv["엿기름"] || !!me.inv["조청"] || !!me.inv["엿"] || (me.yeotMade || 0) > 0 },
  { ch: 109, id: "jocheong", icon: "조청", text: "쌀을 고아 조청 만들기", item: "조청", n: 1, craft: "조청", how: "쌀 2, 엿기름 1, 토기. 불 곁에서 오래 곤다", done: (me) => !!me.inv["조청"] || !!me.inv["엿"] || (me.yeotMade || 0) > 0 },
  { ch: 109, id: "yeotmake", icon: "엿", text: "조청을 늘여 엿가락 만들기", item: "엿", n: 2, craft: "엿", how: "조청 1로 엿 세 가락. 상하지 않는다", done: (me) => (me.inv["엿"] || 0) >= 2 || (me.yeotPlays || 0) > 0 },
  { ch: 109, id: "yeotchigi", icon: "엿", text: "이웃과 엿치기 한 판", how: "엿 두 가락을 들고 이웃 곁에서. 뚝 부러뜨려 구멍이 큰 쪽이 둘 다 먹는다", done: (me) => (me.yeotPlays || 0) > 0 },
  { ch: 110, late: true, id: "boltsafe", icon: "벼락부적", text: "천둥 칠 때 큰 나무를 피해 집 안에서 버티기", how: "폭우가 오면 큰 나무 곁에 벼락이 떨어진다. 집 안이나 빈 들에서 비를 긋자", done: (me) => (me.boltSafe || 0) > 0 || (me.boltCharms || 0) > 0 },
  { ch: 110, late: true, id: "boltcarve", icon: "벼락부적", text: "벼락 맞은 나무에서 벼락부적 깎기", how: "시커멓게 갈라진 나무 곁에서 돌날로 깎는다. 지니면 발명이 잘 된다", done: (me) => (me.boltCharms || 0) > 0 },
  { ch: 111, id: "julmake", icon: "동아줄", text: "밧줄 셋을 꼬아 동아줄 만들기", item: "동아줄", n: 1, craft: "동아줄", how: "밧줄 3. 팔뚝만 한 굵은 줄", done: (me) => !!me.inv["동아줄"] || (me.julPlays || 0) > 0 },
  { ch: 111, id: "julplay", icon: "동아줄", text: "마을 깃발 앞에서 줄다리기", how: "깃발 곁에 이웃이 셋 넘게 모이면 줄을 펼친다. 두 편으로 나뉘어 세 판 두 번. 이긴 편은 그 해 풍년", done: (me) => (me.julPlays || 0) > 0 },
  { ch: 112, id: "baechuseed", season: ["봄", "가을"], icon: "배추씨", text: "풀숲에서 들배추 씨 털기", item: "배추씨", n: 2, res: "grass", how: "봄·가을 마른풀을 뜯다 보면 꽃대 선 들배추가 있다", done: (me) => !!me.inv["배추씨"] || !!me.inv["배추"] || (me.baechuHarvests || 0) > 0 || myStructs().some((st) => st[1] === "밭" && (st[5] || {})["배추씨"]) },
  { ch: 112, id: "baechusow", icon: "배추씨", text: "밭에 배추씨 뿌리기", how: "빈 밭 곁에서 배추씨를 뿌린다. 물을 대며 기른다", done: (me) => !!me.inv["배추"] || (me.baechuHarvests || 0) > 0 || myStructs().some((st) => st[1] === "밭" && (st[5] || {})["배추씨"]) },
  { ch: 112, id: "baechuharvest", icon: "배추", text: "다 자란 배추 거두기", how: "속이 노랗게 차면 거둔다. 씨도 반쯤 받아 둔다", done: (me) => (me.baechuHarvests || 0) > 0 || (me.inv["배추"] || 0) > 0 },
  { ch: 112, id: "gimjang", season: ["가을", "겨울"], icon: "김치", text: "집 곁에서 이웃과 김장하기", how: "배추 6, 소금 2, 토기. 이웃이 거들면 더 담가 나눈다. 김치를 먹으면 고뿔을 막는다", done: (me) => (me.gimjangCount || 0) > 0 },
  { ch: 113, id: "ganggang", night: true, icon: "__fire", text: "밤에 이웃과 강강술래 돌기", how: "갠 밤, 곁에 넷 넘게 모이면 손잡고 돈다. 도는 동안 호랑이·늑대가 물러나고 몸이 데워진다", done: (me) => (me.gangCount || 0) > 0 },
  { ch: 114, id: "narumake", icon: "나루터", text: "집 앞 강가에 나루터 짓기", craft: "나루터", how: "장작 6, 밧줄 1, 돌 4, 돌도끼. 물가 5m 안 둑 위에", done: (me) => myStructs().some((st) => st[1] === "나루터" && (st[2] > riverX(st[3]) ? 1 : -1) === ((homeStruct() ? homeStruct()[2] : S.pos.x) > riverX(st[3]) ? 1 : -1)) || (me.naruCrossings || 0) > 0 },
  { ch: 114, id: "narumake2", icon: "나루터", text: "맞은편 강가에도 나루터 짓기", craft: "나루터", how: "강을 건너가 맞은편 둑에 하나 더. 둘이 짝이 되면 나룻배가 오간다", done: (me) => myStructs().some((st) => st[1] === "나루터" && (st[2] > riverX(st[3]) ? 1 : -1) !== ((homeStruct() ? homeStruct()[2] : S.pos.x) > riverX(st[3]) ? 1 : -1)) || (me.naruCrossings || 0) > 0 },
  { ch: 114, id: "narucross", icon: "나루터", text: "나룻배로 강 건너기", how: "나루터 곁에서 배를 탄다. 젖지 않고 건넌다. 남이 타면 뱃삯이 들어온다", done: (me) => (me.naruCrossings || 0) > 0 },
  { ch: 115, id: "geojeok", icon: "거적", text: "마른풀로 거적 엮기", craft: "거적", how: "마른풀 4, 밧줄 1. 폭우에 우박이 섞여 오면 밭이 꺾인다", done: (me) => !!me.inv["거적"] || (me.hailCovers || 0) > 0 },
  { ch: 116, id: "neolmake", icon: "널", text: "마을 마당에 널 놓기", craft: "널", how: "장작 4, 마른풀 2, 돌도끼. 사람들이 모이는 깃발 곁에", done: (me) => myStructs().some((st) => st[1] === "널") },
  { ch: 116, id: "neoljump", icon: "널", text: "이웃과 널뛰기", how: "널 곁에서 이웃을 불러 번갈아 구른다. 몸이 후끈하고, 높이 솟으면 담 너머 짐승이 보인다", done: (me) => (me.neolPlays || 0) > 0 },
  { ch: 117, id: "sugeon", icon: "수건", text: "삼베로 수건 만들기", craft: "수건", how: "삼베 1. 봄에 누런 황사가 오면 코와 입을 가린다", done: (me) => !!me.inv["수건"] || (me.hwangsaMasked || 0) > 0 },
  { ch: 117, id: "hwangsamask", late: true, icon: "수건", text: "황사 속에서 수건 쓰고 일하기", how: "봄날 누런 먼지가 오면 수건을 쓴다. 맨얼굴이면 콜록이며 체력이 깎인다. 집 안은 괜찮다", done: (me) => (me.hwangsaMasked || 0) >= 20 },
  { ch: 118, id: "neokgarae", icon: "넉가래", text: "넉가래 만들기", craft: "넉가래", how: "장작 2, 돌도끼. 겨울 큰눈이 지붕에 쌓이면 서까래가 내려앉는다", done: (me) => !!me.inv["넉가래"] || (me.snowSweeps || 0) > 0 },
  { ch: 118, id: "snowsweep", icon: "넉가래", text: "지붕 눈 쓸어 내리기", how: "눈이 오면 집 곁에서 넉가래로 지붕 눈을 민다. 이웃 집도 쓸어 주면 고마워한다", done: (me) => (me.snowSweeps || 0) > 0 },
  { ch: 119, id: "onsenfind", icon: "__water", text: "골짜기 깊은 곳의 온천 찾기", how: "바위골에서 하얀 김이 피어오르는 곳. 날이 좋을 때 길을 나서자", done: (me) => (me.onsenFound || 0) > 0 },
  { ch: 119, id: "onsenbath", icon: "__water", text: "온천에 몸 담그기", how: "샘 곁에서 몸을 담근다. 언 몸이 녹고 병이 낫는다. 겨울엔 더 좋다", done: (me) => (me.onsenBaths || 0) > 0 },
  { ch: 120, id: "jachul", icon: "자철석", text: "자철석 찾기", item: "자철석", n: 1, res: "stone", how: "돌을 줍다 보면 라이터가 달라붙는 검은 돌이 있다", done: (me) => !!me.inv["자철석"] || !!me.inv["지남철"] || (me.jachulFound || 0) > 0 },
  { ch: 120, id: "compass", icon: "지남철", text: "지남철 만들기", craft: "지남철", how: "자철석 1, 나뭇가지 1, 토기 1. 황사·눈보라에도 집 쪽을 안다", done: (me) => !!me.inv["지남철"] },
  { ch: 121, id: "cattame", icon: "물고기", text: "들고양이 길들이기", how: "쥐가 꾀면 창고 곁에 들고양이가 온다. 물고기를 세 번 건네면 우리 고양이가 되어 쥐를 잡는다", done: (me) => (me.catsTamed || 0) > 0 },
  { ch: 122, id: "ropemake", icon: "밧줄", text: "포승줄 꼬기", craft: "포승줄", how: "밧줄 2. 남의 것을 훔치다 들킨 사람은 '도둑!' 표시가 붙는다", done: (me) => !!me.inv["포승줄"] || (me.ropeBinds || 0) > 0 },
  { ch: 122, id: "ropebind", icon: "밧줄", text: "수배된 도둑 묶기", how: "'도둑!' 표시가 붙은 사람 곁에서 포승줄로 묶으면 훔친 물건을 되찾는다. 이웃들이 고마워한다", done: (me) => (me.ropeBinds || 0) > 0 },
  { ch: 123, id: "jumakmake", icon: "주막", text: "길가에 주막 짓기", craft: "주막", how: "장작 8, 마른풀 6, 토기 2, 돌도끼. 돌길·나루터·다리 곁이면 길손이 더 든다", done: (me) => myStructs().some((st) => st[1] === "주막") },
  { ch: 123, id: "jumakstock", icon: "구운 고기", text: "주막에 차림 올리기", how: "익힌 음식이나 막걸리를 상에 올린다. 낮에 길손이 들러 사 먹는다", done: (me) => myStructs().some((st) => st[1] === "주막" && Object.keys(st[5] || {}).some((k) => k !== "조가비" && k !== "손님")) || (me.jumakGuests || 0) > 0 },
  { ch: 123, id: "jumaktake", icon: "조가비", text: "주막 돈궤 챙기기", how: "길손이 놓고 간 조가비를 챙긴다", done: (me) => (me.jumakTaken || 0) > 0 },
  { ch: 124, id: "bark", icon: "닥 껍질", text: "뽕나무에서 닥 껍질 벗기기", item: "닥 껍질", n: 2, res: "mulberry", how: "숲 가장자리 뽕나무. 잎을 따다 보면 질긴 속껍질이 벗겨진다", done: (me) => (me.inv["닥 껍질"] || 0) >= 2 || !!me.inv["한지"] || (me.changhoDone || 0) > 0 },
  { ch: 124, id: "hanji", icon: "한지", text: "한지 뜨기", craft: "한지", how: "닥 껍질 2, 물 토기. 불 곁에서", done: (me) => (me.inv["한지"] || 0) >= 2 || (me.changhoDone || 0) > 0 },
  { ch: 124, id: "changho", icon: "한지", text: "집에 창호지 바르기", how: "내 집 곁에서 한지 2장. 바람을 막아 집이 따뜻해진다. 대화창에 '편지 이름 할 말'로 멀리 편지도 띄운다", done: (me) => (me.changhoDone || 0) > 0 },
  { ch: 125, id: "dokkaebi", night: true, icon: "돌괭이", text: "도깨비불 따라가 보물 파내기", how: "깊은 밤 불가에서 멀리 홀로 나가면 푸른 도깨비불이 깜빡인다. 따라가면 숨긴 자리를 알려 주기도, 홀려 헛걸음시키기도 한다. 돌괭이를 챙기자", done: (me) => (me.dkTreasures || 0) > 0 },
  { ch: 126, id: "sand", icon: "모래", text: "강가 진흙에서 고운 모래 모으기", item: "모래", n: 3, res: "clay", how: "진흙을 파다 보면 반짝이는 모래가 섞여 나온다", done: (me) => (me.inv["모래"] || 0) >= 3 || !!me.inv["유리"] || !!me.inv["돋보기"] || (me.glassMade || 0) > 0 },
  { ch: 126, id: "glass", icon: "유리", text: "가마에서 모래를 녹여 유리 만들기", craft: "유리", how: "모래 3, 숯 1. 모닥불로는 안 되고 가마 곁에서 녹인다", done: (me) => !!me.inv["유리"] || !!me.inv["돋보기"] || (me.glassMade || 0) > 0 },
  { ch: 126, id: "lens", icon: "돋보기", text: "유리를 갈아 돋보기 만들기", craft: "돋보기", how: "유리 1, 나뭇가지 1, 끈 1", done: (me) => !!me.inv["돋보기"] || (me.sunFires || 0) > 0 },
  { ch: 126, id: "sunfire", late: true, icon: "돋보기", text: "돋보기로 볕을 모아 불 붙이기", how: "맑은 날 해가 높을 때, 꺼진 불 자리에서 마른풀에 볕을 모은다. 라이터 가스를 아낀다", done: (me) => (me.sunFires || 0) > 0 },
  { ch: 127, id: "jidongmake", icon: "지동의", text: "마을에 지동의 세우기", craft: "지동의", how: "청동 2, 토기 1, 돌 2. 땅이 흔들리기 전에 구슬이 떨어져 먼저 알린다", done: (me) => S.structs.some((st) => st[1] === "지동의" && dist(st[2], st[3], S.pos ? S.pos.x : st[2], S.pos ? S.pos.y : st[3]) < ((S.balance || {})["jijin.scope_range"] ?? 80)) },
  { ch: 127, id: "jijinsafe", late: true, icon: "지동의", text: "지진 때 집 밖으로 피하기", how: "땅이 우르르 울리면 곧 흔들린다. 집 안에 있으면 흙벽에 다친다. 너른 마당으로 나가자", done: (me) => (me.jijinSafe || 0) > 0 },
  { ch: 128, id: "glass3", icon: "유리", text: "유리 세 장 녹이기", item: "유리", n: 3, craft: "유리", how: "모래 3, 숯 1씩. 가마 곁에서", done: (me) => (me.inv["유리"] || 0) >= ((S.balance || {})["onsil.glass"] ?? 3) || (me.onsilBuilt || 0) > 0 },
  { ch: 128, id: "onsil", icon: "유리", text: "밭에 유리 온실 씌우기", how: "내 밭 곁에서 유리 3, 장작 4. 겨울에도 자라고 서리에 안 죽는다. 우박은 막지만 가끔 깨진다", done: (me) => (me.onsilBuilt || 0) > 0 },
  { ch: 128, id: "onsilwinter", late: true, icon: "조", text: "겨울 온실 밭에서 거두기", how: "눈 내린 겨울, 온실 밭에 씨를 뿌려 물을 대고 기른다", done: (me) => (me.onsilWinter || 0) > 0 },
  { ch: 129, id: "scopemake", icon: "망원경", text: "망원경 만들기", craft: "망원경", how: "유리 2, 한지 1, 끈 1. 유리알 둘을 한지 통에 끼운다", done: (me) => !!me.inv["망원경"] || (me.scopeLooks || 0) > 0 },
  { ch: 129, id: "scopelook", icon: "망원경", text: "망원경으로 멀리 살피기", how: "선 자리에서 들여다보면 먼 데 짐승이 보인다. 망루 위면 더 멀리. 호랑이를 먼저 보면 피할 수 있다", done: (me) => (me.scopeLooks || 0) > 0 },
  { ch: 130, id: "meok", icon: "먹", text: "숯으로 먹 만들기", item: "먹", n: 1, craft: "먹", how: "숯 1, 물 토기. 불 곁에서 개어 굳힌다", done: (me) => !!me.inv["먹"] || (me.booksWritten || 0) > 0 },
  { ch: 130, id: "but", icon: "붓", text: "붓 매기", craft: "붓", how: "나뭇가지 1, 마른풀 1", done: (me) => !!me.inv["붓"] || !!me.inv["황모붓"] },
  { ch: 130, id: "shelf", icon: "책꽂이", text: "마을에 책꽂이 놓기", craft: "책꽂이", how: "장작 4, 한지 2, 돌도끼. 집 곁 빈 마당에", done: () => S.structs.some((st) => st[1] === "책꽂이" && S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 80) },
  { ch: 130, id: "bookwrite", icon: "한지", text: "손에 익힌 것을 책으로 쓰기", how: "책꽂이 곁에서 한지 2, 먹, 붓. 내가 없어도 이웃이 읽고 배운다", done: (me) => (me.booksWritten || 0) > 0 },
  { ch: 131, id: "taepungtie", icon: "밧줄", text: "태풍 앞서 지붕 동여매기", how: "여름·가을 하늘이 붉고 바람이 눅눅하면 태풍이 온다. 밧줄 2로 지붕을 엇갈려 묶는다. 이웃 집도 매 주자", done: (me) => (me.taepungTies || 0) > 0 },
  { ch: 131, id: "taepungsafe", late: true, icon: "밧줄", text: "태풍을 지붕째 넘기기", how: "태풍이 오면 집 안에 머문다. 지나가면 떨어진 열매를 줍자", done: (me) => (me.taepungSaved || 0) > 0 },
  { ch: 132, id: "cavefind", icon: "__fire", text: "벼랑 밑 굴 어귀 찾기", how: "바위 벼랑 밑에 찬 바람이 새는 시커먼 구멍이 있다", done: (me) => (me.caveFound || 0) > 0 },
  { ch: 132, id: "caveexplore", icon: "횃불", text: "횃불 들고 굴 속 살피기", how: "불 곁에서 횃불에 불을 옮겨 들고 간다. 박쥐똥은 진한 거름, 수정은 귀한 돌. 겨울엔 곰이 잔다", done: (me) => (me.caveTrips || 0) > 0 },
  { ch: 133, id: "limestone", icon: "석회석", text: "굴에서 석회석 캐 오기", how: "횃불 들고 굴을 살피면 하얀 석회석이 나온다. 굴마다 하루 한 번", done: (me) => (me.hoeDone || 0) > 0 || (me.inv["석회석"] || 0) >= 2 * Math.max(0, hoeCrafts(me) - (me.inv["석회"] || 0)) },
  { ch: 133, id: "hoesand", icon: "모래", text: "회반죽에 섞을 모래 모으기", item: "모래", n: 2, res: "clay", how: "강가 진흙을 파면 모래가 섞여 나온다", done: (me) => (me.hoeDone || 0) > 0 || (me.inv["모래"] || 0) >= hoeCrafts(me) },
  { ch: 133, id: "lime", icon: "석회석", text: "가마에서 석회석 굽기", craft: "석회", how: "석회석 2, 장작 1. 모닥불로는 안 되고 가마 곁에서", done: (me) => (me.hoeDone || 0) > 0 || (me.inv["석회"] || 0) >= hoeCrafts(me) },
  { ch: 133, id: "plaster", icon: "회반죽", text: "회반죽 개기", craft: "회반죽", how: "석회 1, 모래 1, 물 토기. 한 번에 두 덩이", done: (me) => (me.hoeDone || 0) > 0 || (me.inv["회반죽"] || 0) >= ((S.balance || {})["hoe.need"] ?? 3) },
  { ch: 133, id: "hoebyeok", icon: "회반죽", text: "집 벽에 하얗게 회칠하기", how: "내 집 곁에서 회반죽 3. 틈이 메워져 겨울밤이 덜 춥고, 돌림병도 집 안엔 덜 든다", done: (me) => (me.hoeDone || 0) > 0 },
  { ch: 134, id: "jipangi", icon: "지팡이", text: "끝이 갈라진 지팡이 깎기", craft: "지팡이", how: "나뭇가지 2, 돌날. 풀을 두드리며 다니면 독사가 덜 나온다", done: (me) => !!me.inv["지팡이"] || (me.snakesCaught || 0) > 0 },
  { ch: 134, id: "snakecatch", late: true, icon: "지팡이", text: "지팡이로 독사 잡기", how: "봄·여름 풀숲에서 독사가 나오면 갈래로 머리를 눌러 잡는다. 물리면 약탕이나 침으로 독을 푼다. 뱀은 구워 먹는다", done: (me) => (me.snakesCaught || 0) > 0 },
  { ch: 135, id: "buchae", icon: "부채", text: "풀을 엮어 부채 만들기", craft: "부채", how: "마른풀 3, 나뭇가지 1. 땡볕 더위가 덜 쌓인다. 삿갓도 쓰면 더 낫다", done: (me) => !!me.inv["부채"] || (me.heatSafe || 0) > 0 },
  { ch: 135, id: "heatsafe", late: true, icon: "부채", text: "불볕더위를 더위먹지 않고 넘기기", how: "여름 불볕더위엔 한낮에 나무 그늘이나 집에서 쉬고, 물 토기를 마셔 몸을 식힌다", done: (me) => (me.heatSafe || 0) > 0 },
  { ch: 136, id: "cheomstone", icon: "석회석", text: "첨성대에 쓸 석회석 캐 오기", how: "회반죽 2덩이 몫. 횃불 들고 굴을 살피자", done: (me) => myStructs().some((st) => st[1] === "첨성대") || (me.inv["석회석"] || 0) >= 2 * Math.max(0, hoeCrafts(me, 2) - (me.inv["석회"] || 0)) },
  { ch: 136, id: "cheomlime", icon: "석회석", text: "가마에서 석회 굽기", craft: "석회", how: "석회석 2, 장작 1. 가마 곁에서", done: (me) => myStructs().some((st) => st[1] === "첨성대") || (me.inv["석회"] || 0) >= hoeCrafts(me, 2) },
  { ch: 136, id: "cheomplaster", icon: "회반죽", text: "회반죽 두 덩이 개기", craft: "회반죽", how: "석회 1, 모래 1, 물 토기", done: (me) => myStructs().some((st) => st[1] === "첨성대") || (me.inv["회반죽"] || 0) >= 2 },
  { ch: 136, id: "cheommake", icon: "첨성대", text: "돌을 쌓아 첨성대 세우기", craft: "첨성대", how: "돌 12, 회반죽 2, 돌괭이. 마을 곁 너른 데에", done: (me) => myStructs().some((st) => st[1] === "첨성대") || (me.starGazes || 0) > 0 },
  { ch: 136, id: "stargaze", night: true, icon: "첨성대", text: "맑은 밤 첨성대에서 별 읽기", how: "내일 올 태풍·지진·불볕더위·황사를 미리 읽어 곁 사람에게 알린다", done: (me) => (me.starGazes || 0) > 0 },
  { ch: 137, id: "ash", icon: "재", text: "모닥불 바닥의 재 긁어 담기", item: "재", n: 2, how: "타는 불엔 재가 쌓인다. 불 곁에서 긁어 담자", done: (me) => (me.inv["재"] || 0) >= 2 || !!me.inv["잿물"] || !!me.inv["비누"] || (me.soapMade || 0) > 0 },
  { ch: 137, id: "lye", icon: "잿물", text: "재를 물에 우려 잿물 만들기", craft: "잿물", how: "재 2, 물 토기", done: (me) => !!me.inv["잿물"] || !!me.inv["비누"] || (me.soapMade || 0) > 0 },
  { ch: 137, id: "fat", icon: "기름", text: "고기를 졸여 기름 받기", craft: "기름", how: "생고기 1, 토기. 불 곁에서", done: (me) => !!me.inv["기름"] || !!me.inv["비누"] || (me.soapMade || 0) > 0 },
  { ch: 137, id: "soap", icon: "비누", text: "잿물과 기름을 끓여 비누 만들기", craft: "비누", how: "잿물 1, 기름 1. 불 곁에서 저으며 끓인다", done: (me) => !!me.inv["비누"] || (me.soapMade || 0) > 0 },
  { ch: 137, id: "wash", icon: "비누", text: "물가에서 비누로 씻기", how: "강가나 우물 곁, 아니면 물 토기를 들고. 한동안 배탈·돌림병이 덜 든다", done: (me) => (me.soapWashes || 0) > 0 },
  { ch: 138, id: "ibulfeather", icon: "깃털", text: "이불 채울 꿩 깃털 여섯 모으기", item: "깃털", n: 6, how: "꿩 한 마리에 깃털 셋. 활로 쏘자", done: (me) => (me.inv["깃털"] || 0) >= 6 || !!me.inv["깃털 이불"] || (me.ibulLaid || 0) > 0 },
  { ch: 138, id: "ibulmake", icon: "깃털 이불", text: "가죽에 깃털을 채워 이불 짓기", craft: "깃털 이불", how: "가죽 2, 깃털 6, 돌날", done: (me) => !!me.inv["깃털 이불"] || (me.ibulLaid || 0) > 0 },
  { ch: 138, id: "ibullay", icon: "깃털 이불", text: "집에 이불 펴기", how: "내 집 곁에서 편다. 밤 추위가 줄고 푹 자며 꿈도 자주 꾼다. 이웃 집에 펴 주면 크게 고마워한다", done: (me) => (me.ibulLaid || 0) > 0 },
  { ch: 139, id: "chukdae", icon: "돌", text: "집 곁에 돌로 축대 쌓기", craft: "축대", how: "돌 10, 나뭇가지 4, 돌괭이. 곁 12m 안 집·밭을 산사태에서 지킨다", done: (me) => myStructs().some((st) => st[1] === "축대") },
  { ch: 139, id: "slidesafe", late: true, icon: "돌", text: "산사태를 피하거나 축대로 막기", how: "큰비가 오래 오면 벼랑에서 흙이 굴러 내린다. 붉은 점선 밖으로 얼른 물러서자", done: (me) => (me.slideDodged || 0) > 0 || (me.chukdaeSaves || 0) > 0 },
  { ch: 140, id: "flypouch", icon: "반딧불 주머니", text: "한지로 반딧불 주머니 접기", craft: "반딧불 주머니", how: "한지 1, 끈 1. 여름밤 강가의 반딧불이를 담는다", done: (me) => !!me.inv["반딧불 주머니"] || (me.flyCaught || 0) > 0 },
  { ch: 140, id: "flycatch", season: ["여름"], night: true, icon: "반딧불 주머니", text: "여름밤 강가에서 반딧불이 여섯 마리 담기", how: "맑은 여름밤 강가 풀숲에 반딧불이가 난다. 여섯 마리면 주머니가 초롱처럼 밝아 밤에도 책을 빨리 읽는다 (형설지공). 불이 아니니 호랑이는 조심", done: (me) => (me.flyCaught || 0) >= ((S.balance || {})["fly.glow"] ?? 6) },
  { ch: 141, id: "gamanimake", icon: "가마니", text: "마른풀을 엮어 가마니 치기", craft: "가마니", how: "마른풀 6, 끈 2. 창고에 깔면 칸이 늘고 쥐가 덜 탄다", done: (me) => !!me.inv["가마니"] || (me.gamaniLaid || 0) > 0 },
  { ch: 141, id: "gamanilay", icon: "가마니", text: "내 창고에 가마니 깔기", how: "창고 곁에서 깐다. 한 장에 곡식 25개를 더 쟁이고, 창고 하나에 세 장까지. 이웃 창고에 깔아 줘도 고마워한다", done: (me) => (me.gamaniLaid || 0) > 0 },
  { ch: 142, id: "foxsnare", icon: "끈", text: "닭장 앞에 끈으로 올무 놓기", how: "끈 2. 여우는 꾀가 많아 불빛으론 못 막는다. 올무나 곁에 둔 개가 지킨다", done: (me) => (me.foxSnares || 0) > 0 || (me.foxCaught || 0) > 0 || !myStructs().some((st) => st[1] === "닭장") },
  { ch: 142, id: "foxcatch", late: true, icon: "여우 가죽", text: "올무에 걸린 여우 거두기", how: "봄·여름·가을 밤, 닭장 곁에 여우 발자국이 보이면 그날 밤 온다. 아침에 걸린 여우를 거두자", done: (me) => (me.foxPelts || 0) > 0 || !myStructs().some((st) => st[1] === "닭장") },
  { ch: 142, id: "foxscarf", late: true, icon: "여우 목도리", text: "여우 가죽으로 목도리 두르기", craft: "여우 목도리", how: "여우 가죽 1, 뼈바늘. 목이 따뜻하면 추위가 덜하다", done: (me) => !!me.inv["여우 목도리"] || !myStructs().some((st) => st[1] === "닭장") },
  { ch: 143, id: "fogbell", late: true, icon: "마을 종", text: "안개 낀 아침, 마을 종을 쳐 길잡이 하기", how: "봄·가을 새벽 짙은 안개가 끼면 집·불에서 먼 이웃은 길을 잃는다. 종을 치면 소리를 따라 돌아온다", done: (me) => (me.fogBells || 0) > 0 || !S.structs.some((st) => st[1] === "마을 종") },
  { ch: 143, id: "fogfish", late: true, icon: "낚싯대", text: "안개 낀 물가에서 물고기 낚기", how: "안개 낀 아침엔 물고기가 잘 문다. 집에서 가까운 강가로", done: (me) => (me.fogFish || 0) > 0 || !me.inv["낚싯대"] },
  { ch: 144, id: "janggap", icon: "털장갑", text: "가죽과 깃털로 털장갑 짓기", craft: "털장갑", how: "가죽 1, 깃털 2, 뼈바늘. 겨울에 손이 곱지 않아 채집·장작·만들기가 빠르고 덜 춥다", done: (me) => !!me.inv["털장갑"] },
  { ch: 145, id: "kkachifeed", icon: "감", text: "나무에 까치밥 남기기", how: "감 1이나 열매 2를 가지 끝에 남겨 두면 까치가 단골이 되어 사흘 곁을 따른다. 독사를 먼저 쫓고, 맹수가 오면 깍깍 알린다", done: (me) => (me.kkachiFeeds || 0) > 0 },
  { ch: 145, id: "kkachisave", late: true, icon: "감", text: "까치가 은혜 갚기 (독사·맹수 알림)", how: "단골 까치와 함께 봄·여름 풀숲을 다니거나 낮에 숲 가까이 가면 까치가 먼저 알아챈다. 까치가 떠나면 다시 까치밥을", done: (me) => (me.kkachiSnakes || 0) + (me.kkachiWarns || 0) > 0 },
  { ch: 146, id: "jingmake", icon: "징검다리", text: "얕은 여울에 징검다리 놓기", craft: "징검다리", how: "돌 8. 강폭이 좁은 여울에 디딤돌을 띄운다. 젖지 않고 건너지만 큰물엔 잠기고 쓸려 가기도 한다", done: (me) => (me.jingBuilt || 0) > 0 || S.structs.some((st) => st[1] === "징검다리" && st[4] === me.id) },
  { ch: 146, id: "jingcross", icon: "징검다리", text: "징검다리로 강 건너 보기", how: "둑에서 돌을 디디며 건너편 둑까지", done: (me) => (me.crossings || 0) > 0 },
  { ch: 147, id: "namuldig", season: ["봄"], icon: "나물", text: "봄 풀숲에서 나물 캐기", how: "봄볕엔 몸이 나른해 일이 더디다 (춘곤). 풀을 뜯다 보면 냉이·달래·쑥이 나온다. 돌괭이가 있으면 더 잘 캔다", done: (me) => (me.namulFound || 0) > 0 },
  { ch: 147, id: "namuleat", season: ["봄"], icon: "나물", text: "봄나물 먹고 기운 차리기", how: "나물을 먹으면 이틀, 나물 2·소금 1로 무친 나물무침은 나흘 동안 춘곤이 가시고 일이 오히려 빨라진다", done: (me) => (me.namulEaten || 0) > 0 },
  { ch: 149, id: "jangmadry", icon: "숯", text: "장마 앞서 창고에 숯이나 재 넣기", how: "여름 초입에 장마가 들면 며칠이고 비가 와 창고 곡식·열매에 곰팡이가 핀다. 숯 1이나 재 2를 창고에 넣어 두면 눅눅함을 빨아들인다. 재는 타는 불 곁에서 긁어 담는다", done: (me) => (me.jangmaSaved || 0) > 0 || myStructs().some((st) => st[1] === "창고" && ((st[5] || {})["숯"] >= 1 || (st[5] || {})["재"] >= ((S.balance || {})["jangma.ash"] ?? 2))) },
  { ch: 150, id: "daramwatch", season: ["가을"], icon: "도토리", text: "다람쥐가 도토리 묻는 자리 봐 두기", how: "가을 참나무 밑에서 다람쥐를 지켜보면 도토리를 묻는 자리가 보인다. 겨울에 파면 한 줌 나온다", done: (me) => (me.daramCaches || []).length + (me.daramDug || 0) > 0 },
  { ch: 150, id: "daramdig", season: ["겨울"], icon: "도토리", text: "겨울에 다람쥐 굴 파서 도토리 얻기", how: "봐 둔 자리를 파면 도토리 3알. 돌괭이가 있으면 언 땅도 잘 판다", done: (me) => (me.daramDug || 0) > 0 || !(me.daramCaches || []).length },
  { ch: 151, id: "dalwish", night: true, icon: "__moon", text: "보름달에 소원 빌기 (달맞이)", how: "달은 여드레마다 둥글게 찬다. 보름 밤 맑은 하늘 아래 집 밖에서 소원을 빌면 이튿날 일이 술술 풀린다. 이웃과 함께 빌면 더 기쁘다", done: (me) => (me.dalWishes || 0) > 0 },
  { ch: 152, id: "saekkisin", icon: "새끼 신", text: "짚신에 새끼줄 감아 새끼 신 만들기", craft: "새끼 신", how: "짚신 1, 끈 2. 겨울 눈이 그치면 땅이 빙판이 된다. 맨 짚신으론 꽈당 미끄러져 다치지만 새끼 신은 언 땅을 꽉 움켜쥔다", done: (me) => !!me.inv["새끼 신"] || (me.binpanSafe || 0) > 0 },
  { ch: 148, id: "jebimend", late: true, season: ["봄", "여름"], icon: "끈", text: "떨어진 제비 새끼 다리 묶어 주기", how: "봄에 처마 밑에 제비가 둥지를 튼다. 새끼가 떨어지면 하루 안에 끈 1로 다리를 묶어 둥지에 올려 주자", done: (me) => (me.jebiMended || 0) > 0 },
  { ch: 148, id: "bakplant", late: true, icon: "박씨", text: "제비가 물어 온 박씨 심기", how: "다리를 고쳐 준 제비가 이튿날 박씨를 물어 온다. 집 곁에 심으면 넝쿨이 지붕을 탄다", done: (me) => (me.bakPlanted || 0) > 0 },
  { ch: 148, id: "baktake", late: true, icon: "박", text: "지붕에 열린 박 따기", how: "박씨를 심고 사흘쯤이면 지붕에 하얀 박이 열린다", done: (me) => (me.bakTaken || 0) > 0 },
  { ch: 148, id: "bagaji", late: true, icon: "바가지", text: "박을 타서 바가지 만들기", craft: "바가지", how: "박 1, 돌날. 바가지로 밭에 물을 주면 물기가 더 오른다", done: (me) => !!me.inv["바가지"] || (me.bagajiWaters || 0) > 0 },
  { ch: 153, id: "rainbow", late: true, icon: "수정", text: "무지개 끝에서 보물 찾기", how: "낮에 비가 그치면 무지개가 뜬다. 한쪽 끝이 닿은 땅을 사라지기 전에 먼저 파면 보물이 나온다", done: (me) => (me.bowFound || 0) > 0 },
  { ch: 154, id: "jegimake", late: true, icon: "제기", text: "한지로 조가비 싸서 제기 만들기", craft: "제기", how: "한지 1, 조가비 1. 납작한 조가비를 한지로 싸고 끝을 오려 술을 낸다", done: (me) => !!me.inv["제기"] || (me.jegiBest || 0) >= 5 },
  { ch: 154, id: "jegikick", late: true, icon: "제기", text: "마당에서 제기 5번 넘게 차기", how: "해 있을 때 집 밖에서 찬다. 찰수록 발이 익어 횟수가 는다. 겨울엔 몸이 후끈 달아오르고, 10번 넘게 차면 곁 이웃이 손뼉을 친다", done: (me) => (me.jegiBest || 0) >= 5 },
  { ch: 155, id: "godrumknock", late: true, season: ["겨울"], icon: "얼음덩이", text: "처마 고드름 따기", how: "눈 덮인 지붕이 볕에 녹으면 처마 끝에 고드름이 달린다. 낮에 뚝 떨어져 처마 밑 사람을 친다. 나뭇가지로 쳐서 미리 따 내리면 얼음덩이도 얻는다", done: (me) => (me.godrumKnocks || 0) > 0 },
  { ch: 156, id: "solbang", late: true, season: ["가을", "겨울"], icon: "솔방울", text: "소나무 밑에서 솔방울 3개 줍기", how: "가을·겨울 소나무에서 가지를 주우면 솔방울이 떨어진다. 송진이 배어 부싯돌 불똥도 잘 받는 불쏘시개다. 마른풀이 없어도 불을 붙인다", done: (me) => (me.pineFound || 0) >= 3 },
  { ch: 157, id: "baljaread", late: true, season: ["겨울"], icon: "__paw", text: "눈 위 발자국 살피기", how: "겨울 눈밭엔 짐승도 사람도 발자국을 남긴다. 곁에 가서 살피면 무엇이 어느 쪽으로 얼마나 전에 갔는지 안다. 큰 발바닥에 발가락 넷이면 호랑이다. 새 발자국이면 불가로", done: (me) => (me.baljaReads || 0) > 0 },
  { ch: 158, id: "sebae", late: true, when: () => !!(S.wx && S.wx.seol), icon: "떡국", text: "설날 이웃에게 세배하기", how: "봄 첫날은 설날. 이웃 곁에서 큰절을 올리면 덕담을 듣고, 주민은 세뱃돈(조가비)도 준다. 떡국(떡 1, 고기 국 1)을 먹으면 한 살 더 먹고 하루 동안 추위를 덜 탄다", done: (me) => (me.seolBows || 0) > 0 },
  { ch: 159, id: "dokarrow", late: true, season: ["가을"], icon: "독화살", text: "투구꽃 독화살 만들기", craft: "독화살", how: "가을 약초 자리에서 약초를 캐다 보면 보랏빛 투구꽃이 나온다. 투구꽃 2를 토기에 달여 바꽃 독, 화살 3에 발라 독화살 3. 호랑이·곰·멧돼지를 쏘면 독이 돌아 점점 쇠약해지고 호랑이는 느려진다", done: (me) => !!me.inv["독화살"] || (me.dokHits || 0) > 0 },
  { ch: 160, id: "mukgam", late: true, season: ["여름"], icon: "__wave", text: "여름 강에서 멱 감기", how: "땡볕 더위엔 강물에 풍덩! 더위가 싹 가시고 몸도 깨끗해진다. 이웃과 함께면 물장구. 큰물 진 날은 휩쓸리니 들지 말자", done: (me) => (me.mukCount || 0) > 0 },
  { ch: 161, id: "cottonseed", late: true, season: ["여름", "가을"], icon: "목화씨", text: "열매 덤불에서 들목화 씨 얻기", item: "목화씨", n: 2, res: "bush", how: "여름·가을 열매 덤불을 뒤지다 보면 하얀 솜뭉치 달린 들목화가 있다. 씨를 받자", done: (me) => (me.cottonSeeds || 0) > 0 || (me.cottonHarvests || 0) > 0 || !!me.inv["목화"] || !!me.inv["솜옷"] },
  { ch: 161, id: "cottonsow", late: true, icon: "목화씨", text: "밭에 목화씨 심기", how: "빈 밭 곁에서 목화씨를 심는다. 물을 대며 기른다", done: (me) => (me.cottonHarvests || 0) > 0 || !!me.inv["목화"] || !!me.inv["솜옷"] || myStructs().some((st) => st[1] === "밭" && (st[5] || {})["목화씨"]) },
  { ch: 161, id: "cottonharvest", late: true, icon: "목화", text: "하얀 목화 거두기", how: "다래가 터져 솜이 하얗게 나오면 거둔다. 씨도 반쯤 받는다", done: (me) => (me.cottonHarvests || 0) > 0 || !!me.inv["솜옷"] },
  { ch: 161, id: "cottoncloth", late: true, icon: "솜옷", text: "솜을 틀어 솜옷 짓기", craft: "솜옷", how: "목화 2를 씨아에 돌려 솜 1. 솜 3과 삼베 2로 누비면 솜옷. 가볍고 겨울바람을 막는다", done: (me) => !!me.inv["솜옷"] },
  { ch: 162, id: "molecatch", late: true, when: () => myStructs().some((st) => st[1] === "밭" && (st[5] || {})["두더지"]), icon: "돌괭이", text: "밭의 두더지 잡기", how: "밭 두둑에 흙더미가 솟으면 두더지가 뿌리를 헤집는 것. 밭 곁에서 돌괭이로 굴을 파 잡자. 맨손은 잘 놓친다", done: (me) => (me.moleCatches || 0) > 0 },
  { ch: 162, id: "pinwheel", late: true, when: () => myStructs().some((st) => st[1] === "밭"), icon: "바람개비", text: "밭에 바람개비 꽂기", craft: "바람개비", how: "한지 1, 나뭇가지 1로 바람개비를 접어 밭에 꽂는다. 바람에 돌며 땅을 울려 두더지가 덜 온다", done: (me) => (me.molePinwheels || 0) > 0 },
  { ch: 163, id: "bamfind", late: true, season: ["가을"], icon: "밤송이", text: "밤나무에서 밤송이 줍기", how: "가을 밤나무 가지를 흔들면 밤송이가 툭 떨어진다. 가시가 따가우니 털장갑이 있으면 좋다. 발로 비벼 까면 알밤 셋", done: (me) => (me.bamFound || 0) > 0 || (me.bamRoasts || 0) > 0 },
  { ch: 163, id: "bamroast", late: true, season: ["가을"], icon: "군밤", text: "모닥불에 군밤 굽기", craft: "군밤", how: "밤 3을 불 곁 잿불에 묻어 굽는다. 돌날로 칼집을 안 내면 펑 터진다. 따끈한 군밤은 몸을 녹인다", done: (me) => (me.bamRoasts || 0) > 0 },
  { ch: 164, id: "mulsu", late: true, season: ["봄", "여름", "가을"], icon: "돌", text: "강가에서 물수제비 뜨기 (세 번)", how: "납작한 돌을 몸을 낮춰 물낯에 옆으로 던지면 통통 튄다. 던질수록 손목이 익어 더 멀리 튄다. 여섯 번 넘게 튀면 이웃이 감탄한다", done: (me) => (me.mulsuThrows || 0) >= 3 },
  { ch: 165, id: "ggotcover", when: () => !!(S.wx && S.wx.ggot) && myStructs().some((st) => (st[1] === "밭" || st[1] === "논") && !(st[5] || {})["덮개"] && !(st[5] || {})["온실"] && fieldCrop(st[5] || {}) && ((st[5] || {})["자람"] || 0) < ((S.balance || {})["ggot.young"] ?? 40)), icon: "거적", text: "꽃샘추위! 여린 싹에 거적 덮기", how: "봄 초입 매서운 꽃샘바람에 갓 난 싹이 얼어 죽는다. 거적(마른풀 4, 밧줄 1)을 밭에 덮자. 옷도 껴입자", done: (me) => (me.ggotCovers || 0) > 0 },
  { ch: 166, id: "daseulpick", late: true, season: ["여름", "가을"], icon: "다슬기", text: "강가에서 다슬기 4개 줍기", how: "얕은 강가 돌을 들추면 다슬기가 붙어 있다. 밤엔 돌 위로 기어 나와 횃불만 비추면 한가득", done: (me) => (me.inv["다슬기"] || 0) >= 4 || !!me.inv["다슬기국"] || (me.daseulEaten || 0) > 0 },
  { ch: 166, id: "daseulsoup", late: true, season: ["여름", "가을"], icon: "다슬기국", text: "다슬기국 끓여 먹기", craft: "다슬기국", how: "다슬기 4를 토기에 넣어 불에 끓이면 파르스름한 국 2그릇. 지친 몸에 기운이 확 돈다", done: (me) => (me.daseulEaten || 0) > 0 },
  { ch: 167, id: "chikdig", late: true, season: ["봄", "가을", "겨울"], icon: "칡뿌리", text: "칡넝쿨 감긴 나무 밑에서 칡뿌리 캐기", how: "굵은 넝쿨이 감긴 나무 밑엔 칡뿌리가 묻혀 있다. 잎 진 철에 돌괭이로 판다. 씹으면 한동안 덜 배고프다", done: (me) => (me.chikFound || 0) > 0 },
  { ch: 168, id: "bureom", late: true, when: () => !!(S.wx && S.wx.daebo), icon: "밤", text: "정월 대보름 부럼 깨물기", how: "봄 보름날은 정월 대보름. 밤이나 도토리 두 알을 어금니로 딱 깨물면 한 해 부스럼(병)을 덜 앓는다. 이웃도 따라 웃는다", done: (me) => (me.bureomCount || 0) > 0 },
  { ch: 169, id: "frogcatch", late: true, season: ["봄", "여름"], when: () => myStructs().some((st) => st[1] === "논" && ((st[5] || {})["개구리"] || 0) > 0), icon: "개구리", text: "논에서 개구리 잡기", how: "물 찬 논엔 개구리가 모여 밤마다 운다. 울음을 따라가면 잘 잡힌다. 구우면 담백한 먹을거리. 다만 개구리가 많아야 논가 모기가 준다", done: (me) => (me.frogCaught || 0) > 0 },
  { ch: 170, id: "sikhye", late: true, season: ["여름"], icon: "식혜", text: "식혜 삭혀 마시기", craft: "식혜", how: "쌀밥 1에 엿기름 1을 우린 물을 부어 불 곁에 삭히면 식혜 세 사발. 땡볕 더위를 식히고 술도 깨운다. 얼음 굴 곁이면 살얼음 식혜", done: (me) => (me.sikhyeDrunk || 0) > 0 },
  { ch: 171, id: "melonseed", late: true, season: ["여름"], icon: "참외씨", text: "풀숲에서 개똥참외 씨 얻기", item: "참외씨", n: 2, res: "grass", how: "여름 풀을 뜯다 보면 노란 개똥참외가 굴러다닌다. 씨를 받아 밭에 심자", done: (me) => (me.melonSeeds || 0) > 0 || (me.melonHarvests || 0) > 0 || !!me.inv["참외"] },
  { ch: 171, id: "melonsow", late: true, icon: "참외씨", text: "밭에 참외씨 심기", how: "빈 밭 곁에서 참외씨를 심는다. 넝쿨이 뻗고 참외가 열린다", done: (me) => (me.melonHarvests || 0) > 0 || !!me.inv["참외"] || myStructs().some((st) => st[1] === "밭" && (st[5] || {})["참외씨"]) },
  { ch: 171, id: "wondu", late: true, icon: "원두막", text: "참외밭 곁에 원두막 짓기", craft: "원두막", how: "장작 6, 마른풀 4, 끈 2. 익은 참외는 밤마다 너구리가 서리한다. 원두막이 곁에 있으면 오지 않고, 낮엔 시원한 그늘이 된다", done: (me) => { const ms = myStructs(); return ms.some((h) => h[1] === "원두막" && ms.some((f) => f[1] === "밭" && dist(f[2], f[3], h[2], h[3]) <= 10)); } },
  { ch: 171, id: "melonharvest", late: true, icon: "참외", text: "노란 참외 거두기", how: "참외가 노랗게 익으면 거둔다. 씨도 반쯤 받는다. 먹으면 아삭하고 더위가 식는다", done: (me) => (me.melonHarvests || 0) > 0 },
  { ch: 172, id: "daecut", late: true, icon: "대나무", text: "대숲에서 대나무 베기", item: "대나무", n: 1, res: "tree", how: "나무 곁에 대숲이 있다. 돌도끼를 들고 가지를 줍다 보면 곧은 대나무를 벤다", done: (me) => (me.daenamuCut || 0) > 0 },
  { ch: 172, id: "daetong", late: true, icon: "대통밥", text: "대통밥 쪄 먹기", craft: "대통밥", how: "대나무 1, 쌀 1. 대나무 마디에 쌀을 넣고 불 곁에서 찐다. 먹으면 든든하고 기운이 솟는다", done: (me) => (me.daetongEaten || 0) > 0 },
  { ch: 172, id: "juksun", late: true, season: ["봄"], icon: "죽순", text: "봄비 뒤 대숲에서 죽순 캐기", how: "봄에 돌괭이로 대숲 발치를 판다. 비가 와 땅이 젖은 뒤엔 죽순이 쑥쑥 (우후죽순). 데쳐서 죽순나물로", done: (me) => (me.juksunDug || 0) > 0 },
  { ch: 173, id: "songleaf", late: true, icon: "솔잎", text: "소나무에서 솔잎 따기", item: "솔잎", n: 1, res: "tree", how: "소나무에서 가지를 줍다 보면 솔잎을 한 줌 훑는다. 떡을 찔 때 깐다", done: (me) => (me.songLeaves || 0) > 0 || (me.songMade || 0) > 0 },
  { ch: 173, id: "songpyeon", late: true, icon: "송편", text: "솔잎 깔고 송편 찌기", craft: "송편", how: "쌀 1, 콩 1, 솔잎 1. 반달로 빚어 솔잎을 깔고 불에 찐다 (4개)", done: (me) => (me.songMade || 0) > 0 },
  { ch: 173, id: "songshare", late: true, when: () => !!(S.me && S.me.chuseok), icon: "송편", text: "추석에 이웃 곁에서 송편 빚어 나누기", craft: "송편", how: "가을 첫날은 추석. 이웃이 모인 불가에서 송편을 찌면 곁의 이웃에게 하나씩 나눠 준다", done: (me) => (me.songShared || 0) > 0 },
  { ch: 174, id: "gireogiwatch", late: true, season: ["가을"], icon: "목기러기", text: "가을 하늘의 기러기 떼 올려다보기", how: "가을 낮, 기러기가 ㅅ자로 남쪽으로 간다. 올려다보면 겨울이 며칠 남았는지 알고, 한동안 땔감 하는 손이 빨라진다", done: (me) => (me.gireogiSeen || 0) > 0 },
  { ch: 174, id: "mokgireogi", late: true, icon: "목기러기", text: "목기러기 깎기", craft: "목기러기", item: "목기러기", n: 1, how: "장작 1, 돌날. 혼례 때 지니거나 짝에게 건네면, 짝이 곁에 있을 때 더 따뜻하다 (기러기는 평생 한 짝)", done: (me) => !!me.inv["목기러기"] || !!me.gireogiWed },
  { ch: 175, id: "paengimake", late: true, icon: "팽이", text: "팽이와 팽이채 만들기", craft: "팽이", how: "장작 1을 돌날로 깎아 팽이를, 나뭇가지 1에 끈 1을 매 팽이채를 만든다", done: (me) => (!!me.inv["팽이"] && !!me.inv["팽이채"]) || (me.paengiSpins || 0) > 0 },
  { ch: 175, id: "paengispin", late: true, season: ["겨울"], icon: "팽이", text: "언 강 위에서 팽이 치기", how: "겨울 언 강가나 빙판에서 채로 찰싹찰싹 친다. 칠수록 오래 돌고, 몸이 후끈해진다. 곁에 팽이 가진 이웃이 있으면 팽이 싸움", done: (me) => (me.paengiSpins || 0) > 0 },
  { ch: 176, id: "patfind", late: true, season: ["가을", "겨울"], icon: "팥", text: "덤불에서 붉은 팥 따기", item: "팥", n: 2, res: "bush", how: "가을·겨울 덤불 넝쿨에 팥 꼬투리가 달린다. 가지를 줍다 보면 딴다", done: (me) => (me.patFound || 0) > 0 || (me.patjukEaten || 0) > 0 },
  { ch: 176, id: "patjuk", late: true, when: () => !!(S.wx && S.wx.dongji), icon: "팥죽", text: "동짓날 팥죽 쑤어 먹기", craft: "팥죽", how: "팥 2, 쌀 1, 토기, 불. 밤이 가장 긴 동지에 팥죽을 먹으면 엿새 동안 도깨비가 홀리지 못하고 병도 잘 털어 낸다. 집 곁에서 먹으면 대문에도 뿌린다", done: (me) => (me.patjukDongji || 0) > 0 },
  { ch: 177, id: "jindal", late: true, season: ["봄"], icon: "진달래", text: "봄 진달래 따기", item: "진달래", n: 2, res: "bush", how: "분홍 꽃이 핀 덤불에서 딴다. 닮은 철쭉(개꽃)이 섞이니 조심. 철쭉은 먹으면 탈이 난다", done: (me) => (me.jindalFound || 0) > 0 || (me.hwajeonMade || 0) > 0 },
  { ch: 177, id: "hwajeon", late: true, icon: "화전", text: "진달래 화전 부치기", craft: "화전", how: "진달래 2, 쌀 1, 기름 1. 기름 두른 돌판에 쌀 반죽을 얹고 꽃잎을 붙여 지진다 (4장)", done: (me) => (me.hwajeonMade || 0) > 0 },
  { ch: 177, id: "hwajeonparty", late: true, when: () => !!(S.wx && S.wx.samjit), icon: "화전", text: "삼짇날 이웃과 화전놀이", craft: "화전", how: "봄 셋째 날은 삼짇날. 이웃이 모인 불가에서 화전을 부치면 다 같이 봄기운이 돈다", done: (me) => (me.hwajeonParties || 0) > 0 },
  { ch: 178, id: "changpo", late: true, season: ["여름"], icon: "창포", text: "여름 강가에서 창포 베기", item: "창포", n: 1, how: "칼처럼 곧은 잎이 물가에 무성하다. 강가 풀숲에서 풀을 뜯다 보면 벤다", done: (me) => (me.changpoFound || 0) > 0 || (me.changpoWashes || 0) > 0 },
  { ch: 178, id: "changpowash", late: true, season: ["봄", "여름", "가을"], icon: "창포", text: "창포물에 머리 감기", how: "강가에서 창포 삶은 물에 머리를 감으면 이틀 동안 더위와 모기를 덜 탄다. 단오(여름 닷새째)에 감으면 두 배", done: (me) => (me.changpoWashes || 0) > 0 },
  { ch: 179, id: "bunbox", late: true, icon: "벌통", text: "빈 벌통 하나 더 놓기", craft: "벌통", how: "봄에 꿀이 가득 찬 벌통은 벌 떼가 갈라져 나간다(분봉). 받아 둘 빈 벌통을 곁에 놓자", done: (me) => myStructs().filter((st) => st[1] === "벌통").length >= 2 || (me.swarmCaught || 0) > 0 },
  { ch: 179, id: "bunbong", late: true, season: ["봄"], icon: "벌통", text: "분봉한 벌 떼 받기", how: "봄, 벌 떼가 나뭇가지에 매달리면 날아가기 전에 곁으로 가서 받는다. 연기(횃불·불)가 있으면 덜 쏘인다. 벌통이 하나 는다", done: (me) => (me.swarmCaught || 0) > 0 },
  { ch: 180, id: "maemishell", late: true, season: ["여름"], icon: "매미 허물", text: "매미 나무에서 허물 줍기", item: "매미 허물", n: 1, res: "tree", how: "여름 낮 맴맴 우는 나무 껍질에 매미가 벗은 허물이 붙어 있다. 가지를 줍다 보면 함께 줍는다. 달여 먹으면 열이 내린다", done: (me) => (me.maemiShells || 0) > 0 },
  { ch: 180, id: "maeminet", late: true, icon: "매미채", text: "매미채 만들기", item: "매미채", n: 1, craft: "매미채", how: "나뭇가지 끝을 휘어 끈으로 동그란 고리를 맨다", done: (me) => !!me.inv["매미채"] || (me.maemiCaught || 0) > 0 },
  { ch: 180, id: "maemicatch", late: true, season: ["여름"], icon: "매미", text: "매미 잡기", how: "여름 낮, 매미 우는 나무 곁에서 매미채를 휘두른다. 놓치면 오줌 세례. 잡은 매미는 물고기 미끼가 된다", done: (me) => (me.maemiCaught || 0) > 0 },
  { ch: 180, id: "maemibait", late: true, season: ["여름", "가을"], icon: "물고기", text: "매미 미끼로 물고기 낚기", how: "가방에 매미가 있으면 물고기가 덥석 문다. 강가에서 낚싯줄을 드리우자", done: (me) => (me.maemiBaits || 0) > 0 || !me.inv["낚싯대"] },
  { ch: 181, id: "dak", late: true, season: ["여름"], icon: "닭", text: "닭장에서 닭 한 마리 잡기", item: "닭", n: 1, how: "닭장에 닭이 셋 넘게 늘었으면 한 마리를 잡는다. 알 낳을 닭은 남겨 두자", done: (me) => (me.dakTaken || 0) > 0 || (me.boknalEaten || 0) > 0 || !myStructs().some((st) => st[1] === "닭장" && ((st[5] || {})["닭"] || 0) >= 2) },
  { ch: 181, id: "samgye", late: true, season: ["여름"], icon: "삼계탕", text: "삼계탕 끓이기", craft: "삼계탕", how: "닭 1, 쌀 1, 약초 1을 토기에 넣고 불에 푹 곤다", done: (me) => (me.boknalEaten || 0) > 0 || !!me.inv["삼계탕"] || (me.dakTaken || 0) === 0 },
  { ch: 181, id: "boknal", late: true, when: () => !!(S.wx && S.wx.bok), icon: "삼계탕", text: "복날 삼계탕 먹기", how: "초복·중복·말복(여름 첫째·넷째·여섯째 날)에 뜨끈한 삼계탕을 먹으면 이틀 동안 더위를 덜 탄다. 이열치열", done: (me) => (me.boknalBok || 0) > 0 || (me.boknalEaten || 0) > 0 && !me.inv["삼계탕"] },
  { ch: 182, id: "hobakseed", late: true, season: ["여름", "가을"], icon: "호박씨", text: "덤불 넝쿨에서 호박씨 얻기", item: "호박씨", n: 2, res: "bush", how: "여름·가을 열매 덤불을 타고 오른 넝쿨에 누런 호박이 달려 있다. 열매를 따다 보면 씨를 받는다", done: (me) => (me.hobakSeeds || 0) > 0 || (me.hobakHarvests || 0) > 0 },
  { ch: 182, id: "hobaksow", late: true, season: ["여름", "가을", "봄"], icon: "호박씨", text: "밭에 호박씨 심기", how: "빈 밭 곁에서 호박씨를 심는다. 넝쿨이 밭을 덮는다", done: (me) => (me.hobakHarvests || 0) > 0 || myStructs().some((st) => st[1] === "밭" && (st[5] || {})["호박씨"]) },
  { ch: 182, id: "hobakharvest", late: true, icon: "호박", text: "누런 호박 거두기", how: "호박이 누렇게 익으면 거둔다. 호박은 겨우내 썩지 않는다", done: (me) => (me.hobakHarvests || 0) > 0 },
  { ch: 182, id: "hobakjuk", late: true, icon: "호박죽", text: "호박죽 쑤어 먹기", craft: "호박죽", how: "호박 1, 쌀 1, 토기, 불. 겨울에 먹으면 몸이 더 데워지고 기운이 돈다", done: (me) => (me.hobakjukEaten || 0) > 0 },
  { ch: 183, id: "chilneedle", late: true, icon: "뼈바늘", text: "칠석 걸교에 쓸 뼈바늘 챙기기", item: "뼈바늘", n: 1, craft: "뼈바늘", how: "칠석(가을 첫날) 밤엔 바늘을 들고 직녀성에 솜씨를 빈다. 뼈를 깎아 바늘을 만들어 두자", done: (me) => !!me.inv["뼈바늘"] || (me.geolgyoCount || 0) > 0 },
  { ch: 183, id: "geolgyo", late: true, night: true, when: () => !!(S.wx && S.wx.chilseok), icon: "뼈바늘", text: "칠석 밤 걸교 빌기", how: "칠석 밤, 맑으면 은하수에 까막까치가 오작교를 놓는다. 마당에 나가 바늘을 들고 직녀성에 솜씨를 빌면 사흘 동안 무엇을 만들든 손이 빠르다", done: (me) => (me.geolgyoCount || 0) > 0 || !!me.geolgyoDone },
  { ch: 184, id: "jjwatch", late: true, season: ["가을"], icon: "잠자리", text: "고추잠자리 나는 높이로 날씨 읽기", how: "가을 낮 풀밭에 고추잠자리 떼가 맴돈다. 높이 날면 맑고, 낮게 날면 곧 비가 온다. 떼 곁에서 살펴보자", done: (me) => (me.jjReads || 0) > 0 },
  { ch: 184, id: "jjcatch", late: true, season: ["가을"], icon: "잠자리", text: "매미채로 고추잠자리 잡기", how: "매미채를 들고 잠자리 떼 곁에서 휘두른다. 잡은 잠자리는 물고기 미끼가 된다", done: (me) => (me.jjCaught || 0) > 0 },
  { ch: 185, id: "nakyeop", late: true, season: ["가을"], icon: "낙엽", text: "물든 나무 밑에서 낙엽 긁어모으기", item: "낙엽", n: 2, res: "tree", how: "가을 활엽수에서 가지를 줍다 보면 낙엽도 긁어모은다. 마른풀 대신 불쏘시개가 되고, 두엄에 넣으면 거름이 된다", done: (me) => (me.leavesFound || 0) > 0 },
  { ch: 185, id: "danpung", late: true, season: ["가을"], icon: "낙엽", text: "단풍 구경 가기", how: "붉게 물든 나무가 셋 넘게 모인 숲 곁에서 단풍을 보면 크게 기쁘다. 이웃과 함께 보면 더 좋다", done: (me) => (me.danpungViews || 0) > 0 },
  { ch: 186, id: "snowroll", late: true, season: ["겨울"], icon: "눈뭉치", text: "마당에서 눈 굴리기", item: "눈뭉치", n: 3, how: "겨울 마당에서 눈을 꼭꼭 뭉쳐 굴린다. 셋이면 눈사람, 하나면 눈싸움", done: (me) => (me.snowRolled || 0) >= 3 || (me.snowmen || 0) > 0 },
  { ch: 186, id: "snowman", late: true, season: ["겨울"], icon: "눈사람", text: "우리 곁에 눈사람 세우기", craft: "눈사람", how: "눈뭉치 3, 나뭇가지 2, 돌 2. 닭장·토끼 우리 곁에 세우면 늑대가 사람인 줄 알고 머뭇거린다", done: (me) => (me.snowmen || 0) > 0 },
  { ch: 186, id: "snowfight", late: true, season: ["겨울"], icon: "눈뭉치", text: "이웃과 눈싸움", how: "눈뭉치를 들고 이웃에게 던지자. 맞으면 차갑지만 둘 다 깔깔 웃는다", done: (me) => (me.snowThrows || 0) > 0 },
  { ch: 187, id: "salmon", late: true, when: () => !!(S.wx && S.wx.yeoneo), icon: "연어", text: "강을 거슬러 오르는 연어 잡기", how: "가을 사흘째부터 이틀, 연어 떼가 강을 거슬러 오른다. 낚시가 잘 되고, 돌창으로 여울에서 찔러도 잡는다. 연어를 쫓아 곰이 내려오니 조심", done: (me) => (me.salmonCaught || 0) > 0 },
  { ch: 187, id: "salmonsmoke", late: true, icon: "훈제 연어", text: "연어를 훈제해 겨울 양식 만들기", craft: "훈제 연어", how: "연어 1, 장작 1, 불. 연기에 오래 그을리면 상하지 않는다", done: (me) => !!me.inv["훈제 연어"] || (!me.inv["연어"] && !(S.wx && S.wx.yeoneo)) },
  { ch: 188, id: "kimmae", late: true, when: () => myStructs().some((st) => (st[1] === "밭" || st[1] === "논") && ((st[5] || {})["김"] || 0) >= 2), icon: "돌괭이", text: "밭에 돋은 김 매기", how: "여름엔 밭고랑에 김(잡초)이 금세 수북해져 작물이 더디 자라고, 놔두면 포기가 숨이 막혀 시든다. 밭 곁에 앉아 김을 매자. 돌괭이면 빨리, 이웃과 함께 매면 김매기 노래가 절로 나온다", done: (me) => (me.kimPulled || 0) > 0 },
  { ch: 189, id: "urungpick", late: true, season: ["봄", "여름", "가을"], icon: "우렁이", text: "논·강가 진흙에서 우렁이 줍기", how: "물 찬 논바닥이나 얕은 강가 진흙을 더듬으면 동글동글한 우렁이가 나온다", done: (me) => (me.urungGot || 0) > 0 || !!me.inv["우렁이"] },
  { ch: 189, id: "urungset", late: true, when: () => myStructs().some((st) => st[1] === "논"), icon: "우렁이", text: "내 논에 우렁이 풀기", how: "논물에 우렁이를 풀어 두면 바닥을 기며 어린 김 싹을 갉아 먹는다. 김매기가 한결 줄어든다", done: (me) => (me.urungPaddies || 0) > 0 || myStructs().some((st) => st[1] === "논" && (st[5] || {})["우렁이"]) },
  { ch: 189, id: "urungjar", late: true, when: () => myStructs().some((st) => st[1] === "물독"), icon: "우렁이", text: "물독에 우렁이 넣어 두기", how: "옛날 가난한 총각이 물독에 우렁이를 길렀더니, 아침마다 누가 밥상을 차려 놓았다지. 집 곁 물독에 넣어 두고 집에서 자 보자", done: (me) => (me.urungJars || 0) > 0 || myStructs().some((st) => st[1] === "물독" && (st[5] || {})["우렁이"]) },
  { ch: 190, id: "memilseed", late: true, season: ["여름", "가을"], icon: "메밀", text: "풀숲에서 들메밀 훑기", item: "메밀", n: 3, res: "grass", how: "여름·가을 풀숲에 붉은 줄기, 세모난 까만 낟알이 달린 들메밀이 섞여 있다. 풀을 뜯다 보면 훑는다", done: (me) => (me.memilFound || 0) > 0 || (me.memilHarvests || 0) > 0 },
  { ch: 190, id: "memilsow", late: true, season: ["여름", "가을", "봄"], icon: "메밀", text: "밭에 메밀 흩뿌리기", how: "빈 밭에 메밀을 흩뿌린다. 빨리 자라 늦여름에 뿌려도 첫서리 전에 거두고, 척박한 땅에서도 잘 된다", done: (me) => (me.memilHarvests || 0) > 0 || myStructs().some((st) => st[1] === "밭" && (st[5] || {})["메밀"]) },
  { ch: 190, id: "memilview", late: true, when: () => myStructs().some((st) => st[1] === "밭" && (st[5] || {})["메밀"] && ((st[5] || {})["자람"] || 0) >= 30 && ((st[5] || {})["자람"] || 0) < 95), icon: "메밀", text: "하얀 메밀꽃밭 바라보기", how: "메밀꽃이 피면 밭이 소금을 뿌린 듯 하얗다. 곁에 서서 바라보면 마음이 놓인다. 벌통이 가까우면 꿀도 빨리 고인다", done: (me) => (me.memilViews || 0) > 0 },
  { ch: 190, id: "memilharvest", late: true, icon: "메밀", text: "까맣게 여문 메밀 거두기", how: "꽃이 지고 낟알이 까맣게 여물면 거둔다. 낟알이 그대로 다음 씨가 된다", done: (me) => (me.memilHarvests || 0) > 0 },
  { ch: 190, id: "memilmuk", late: true, icon: "메밀묵", text: "메밀묵 쑤기", craft: "메밀묵", how: "메밀을 맷돌에 갈아 메밀가루를 내고, 토기에 쑤어 식히면 탱글탱글한 메밀묵", done: (me) => !!me.inv["메밀묵"] },
  { ch: 191, id: "sonagi", late: true, when: () => !!(S.wx && S.wx.sonagi), icon: "토란잎", text: "소나기 긋기", how: "마른하늘에 소나기! 토란잎을 머리에 쓰거나 큰 나무 밑에 서서 그치길 기다리자. 그치면 무지개가 잘 뜬다", done: (me) => (me.sonagiDry || 0) > 0 },
  { ch: 191, id: "toranleaf", late: true, season: ["여름"], icon: "토란잎", text: "물가에서 토란잎 꺾기", how: "여름 강가 풀숲엔 우산만 한 토란잎이 펼쳐져 있다. 물가 풀을 뜯다 보면 꺾는다. 소나기 올 때 머리에 쓰자", done: (me) => (me.toranLeaves || 0) > 0 || !!me.inv["토란잎"] },
  { ch: 191, id: "toranroot", late: true, season: ["가을"], icon: "토란", text: "물가에서 알토란 캐기", how: "가을이면 물가 토란 줄기 밑에 털북숭이 알토란이 달린다. 날로 먹으면 입이 아리니 끓이자", done: (me) => (me.toranRoots || 0) > 0 },
  { ch: 191, id: "torankuk", late: true, icon: "토란국", text: "토란국 끓이기", craft: "토란국", how: "알토란 2를 토기에 맑게 끓이면 미끈하고 포근한 토란국", done: (me) => !!me.inv["토란국"] },
  { ch: 192, id: "daljipbuild", late: true, season: ["봄"], icon: "달집", text: "대보름 달집 세우기", craft: "달집", how: "장작 4, 나뭇가지 6, 마른풀 4를 원뿔로 쌓아 새끼로 동인다. 봄에만 세운다. 정월 대보름 밤에 태우자", done: (me) => (me.daljipBuilt || 0) > 0 || (me.daljipCount || 0) > 0 || myStructs().some((st) => st[1] === "달집") },
  { ch: 192, id: "daljiplight", night: true, late: true, when: () => !!(S.wx && S.wx.daebo) && S.structs.some((st) => st[1] === "달집"), icon: "달집", text: "대보름 밤 달집 태우기", how: "보름달이 떠오르면 횃불로 달집에 불을 놓고 둘러서서 한 해 액운을 태운다. 다 탈 때까지 곁에 있으면 한 해 동안 호랑이가 덜 노린다", done: (me) => (me.daljipCount || 0) > 0 },
  { ch: 193, id: "hwaromake", late: true, season: ["가을", "겨울"], when: () => !!homeStruct(), icon: "화로", text: "흙 화로 굽기", craft: "화로", how: "진흙 3, 돌 1을 빚어 불에 굽는다. 집 안에 들여 숯을 묻으면 모닥불 없이도 겨울밤을 난다", done: (me) => (me.hwaroSet || 0) > 0 || !!me.inv["화로"] || myStructs().some((st) => (st[5] || {})["화로"]) },
  { ch: 193, id: "hwaroset", late: true, when: () => !!homeStruct(), icon: "화로", text: "집 안에 화로 들이기", how: "내 집 곁에서 화로를 들인다", done: (me) => (me.hwaroSet || 0) > 0 || myStructs().some((st) => (st[5] || {})["화로"]) },
  { ch: 193, id: "hwarofill", late: true, season: ["가을", "겨울"], when: () => myStructs().some((st) => (st[5] || {})["화로"]), icon: "숯", text: "화로에 숯 묻기", how: "화로에 숯(오래 간다)이나 장작을 넣는다. 숯불이 남은 화로는 집을 데우고, 아침엔 부싯돌 없이 불씨를 옮겨 모닥불을 붙인다", done: (me) => (me.hwaroFills || 0) > 0 },
  { ch: 194, id: "ttokme", late: true, when: () => !!homeStruct(), icon: "떡메", text: "떡메 깎기", craft: "떡메", how: "장작 2를 돌도끼로 깎아 큰 나무 메를 만든다", done: (me) => !!me.inv["떡메"] || (me.ttokHits || 0) > 0 },
  { ch: 194, id: "ttokpan", late: true, when: () => !!homeStruct(), icon: "떡판", text: "집 앞에 떡판 놓기", craft: "떡판", how: "장작 3, 돌 1. 넓적한 통나무 판을 돌로 괸다. 이웃 누구나 와서 떡을 친다", done: (me) => (me.ttokHits || 0) > 0 || S.structs.some((st) => st[1] === "떡판" && S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) <= 60) },
  { ch: 194, id: "ttokpound", late: true, when: () => (S.me.inv["쌀밥"] || 0) >= 2 || (S.me.inv["쌀"] || 0) >= 6 || S.structs.some((st) => st[1] === "떡판" && (st[5] || {})["밥"]), icon: "인절미", text: "떡메 쳐서 인절미 만들기", how: "쌀밥 2그릇을 떡판에 올려 떡메로 쿵! 덕! 이웃과 번갈아 치면 곱절 빠르고 노래가 절로 난다. 콩이 있으면 고물을 묻힌다", done: (me) => (me.ttokMade || 0) > 0 },
  { ch: 195, id: "mopan", late: true, season: ["봄", "여름"], when: () => myStructs().some((st) => st[1] === "논"), icon: "모판", text: "논 곁에 모판 만들기", craft: "모판", how: "진흙 2, 마른풀 1. 볍씨를 논에 바로 흩뿌리는 대신 모판에서 길러 옮겨 심으면, 한 줌이 모 세 포기가 되고 김도 덜 난다", done: (me) => (me.moSeeded || 0) > 0 || myStructs().some((st) => st[1] === "모판") },
  { ch: 195, id: "moseed", late: true, season: ["봄", "여름"], when: () => myStructs().some((st) => st[1] === "모판") && ((S.me.inv["볍씨"] || 0) > 0 || myStructs().some((st) => st[1] === "모판" && ((st[5] || {})["볍씨"] || (st[5] || {})["모"]))), icon: "볍씨", text: "모판에 볍씨 뿌리기", how: "볍씨를 촘촘히 뿌린다. 비가 오면 모가 더 빨리 자란다", done: (me) => (me.moSeeded || 0) > 0 },
  { ch: 195, id: "mopull", late: true, season: ["봄", "여름"], when: () => myStructs().some((st) => st[1] === "모판" && ((st[5] || {})["볍씨"] || (st[5] || {})["모"])), icon: "모", text: "다 자란 모 찌기", how: "모가 한 뼘 넘게 자라면 뿌리째 쪄서 짚으로 묶는다", done: (me) => (me.moPulled || 0) > 0 },
  { ch: 195, id: "moplant", late: true, season: ["봄", "여름"], when: () => !!S.me.inv["모"], icon: "모", text: "물 찬 논에 모내기", how: "빈 논에 물을 대고 들어가 모를 줄 맞춰 꽂는다. 김이 절반만 나고 쌀을 더 거둔다. 이웃과 함께 내면 모내기 노래", done: (me) => (me.moPlanted || 0) > 0 },
  { ch: 196, id: "seoricover", when: () => !!(S.wx && S.wx.seori === 1) && myStructs().some((st) => (st[1] === "밭" || st[1] === "논") && !(st[5] || {})["덮개"] && !(st[5] || {})["온실"] && fieldCrop(st[5] || {}) && !(st[5] || {})["배추씨"] && ((st[5] || {})["자람"] || 0) < 100), icon: "거적", text: "첫서리 예보! 덜 여문 밭에 거적 덮기", how: "맑고 바람 없는 가을 저녁엔 밤새 서리가 내린다. 덜 여문 작물은 얼어 반이 죽는다. 거적(마른풀 4, 밧줄 1)을 덮거나 서둘러 거두자. 배추는 서리를 맞으면 오히려 달다", done: (me) => (me.seoriCovers || 0) > 0 || (me.seoriSaved || 0) > 0 },
  { ch: 197, id: "boriseed", late: true, season: ["가을", "봄"], icon: "보리", text: "풀숲에서 들보리 훑기", item: "보리", n: 3, res: "grass", how: "가을·봄 풀숲에 까끄라기 긴 들보리가 섞여 있다. 풀을 베다 보면 훑어 담는다", done: (me) => (me.boriFound || 0) > 0 || (me.boriHarvests || 0) > 0 || myStructs().some((st) => (st[5] || {})["보리"]) },
  { ch: 197, id: "borisow", late: true, season: ["가을", "겨울"], when: () => !!S.me.inv["보리"] || myStructs().some((st) => (st[5] || {})["보리"]), icon: "보리", text: "가을 밭에 보리 뿌리기", how: "빈 밭에 보리를 뿌린다. 다른 곡식은 된서리에 얼어 죽지만 보리는 눈 속에서도 파랗게 자란다", done: (me) => (me.boriHarvests || 0) > 0 || myStructs().some((st) => (st[5] || {})["보리"]) },
  { ch: 197, id: "boritread", late: true, season: ["겨울"], when: () => myStructs().some((st) => (st[5] || {})["보리"]), icon: "보리", text: "겨울 보리밟기", how: "언 땅이 밤새 부풀면 보리 뿌리가 떠서 말라 죽는다. 들뜬 보리밭을 꾹꾹 밟아 주자. 이웃과 나란히 밟으면 즐겁다", done: (me) => (me.boriTreads || 0) > 0 || (me.boriHarvests || 0) > 0 },
  { ch: 197, id: "boriharvest", late: true, when: () => myStructs().some((st) => (st[5] || {})["보리"]), icon: "보리", text: "누렇게 여문 보리 거두기", how: "이삭이 고개를 숙이면 거둔다. 낟알이 그대로 씨가 된다", done: (me) => (me.boriHarvests || 0) > 0 },
  { ch: 197, id: "boribap", late: true, icon: "보리밥", text: "보리밥 짓기", craft: "보리밥", how: "보리 3을 토기에 안쳐 불에 짓는다. 봄 보릿고개를 넘게 해 준다", done: (me) => (me.boriEaten || 0) > 0 || !!me.inv["보리밥"] },
  { ch: 198, id: "sapmake", late: true, season: ["겨울", "봄"], icon: "수액 받이", text: "고로쇠나무에 수액 받이 꽂기", craft: "수액 받이", how: "대나무 1, 토기 1, 돌도끼. 잎이 손바닥처럼 갈라진 고로쇠나무 밑동에 대롱을 꽂는다. 밤엔 얼고 낮엔 녹는 늦겨울·이른 봄 낮에 수액이 똑똑 고인다", done: (me) => (me.sapSet || 0) > 0 || myStructs().some((st) => st[1] === "수액 받이") },
  { ch: 198, id: "saptake", late: true, season: ["겨울", "봄"], when: () => myStructs().some((st) => st[1] === "수액 받이"), icon: "고로쇠물", text: "고로쇠물 받아 마시기", how: "받이에 고인 수액을 따라 마신다. 뼈마디가 시원하고 다친 데가 빨리 아문다", done: (me) => (me.sapCups || 0) > 0 },
  { ch: 199, id: "ddalgipick", late: true, season: ["여름"], icon: "산딸기", text: "여름 첫머리 산딸기 따기", item: "산딸기", n: 3, res: "bush", how: "여름 첫 사흘, 가시덤불에 빨간 산딸기가 익는다. 털장갑을 끼면 가시에 안 긁힌다", done: (me) => (me.ddalgiFound || 0) > 0 },
  { ch: 199, id: "ddalgieat", late: true, season: ["여름"], when: () => !!(S.me && S.me.inv["산딸기"]), icon: "산딸기", text: "산딸기 먹기", how: "산딸기는 하루만 지나도 무른다. 딴 날 먹자. 새콤달콤해 기운이 난다", done: (me) => (me.ddalgiEaten || 0) > 0 },
  { ch: 199, id: "ddalgicheong", late: true, season: ["여름"], when: () => !!(S.me && (S.me.inv["산딸기"] || 0) >= 4 && S.me.inv["꿀"]), icon: "산딸기청", text: "산딸기청 담그기", craft: "산딸기청", how: "산딸기 4, 꿀 1, 토기. 꿀에 재우면 무르지 않는다. 더운 날 물에 타 마시면 더위가 가신다", done: (me) => (me.ddalgiCheong || 0) > 0 },
  { ch: 200, id: "pyogomake", late: true, icon: "표고목", text: "표고목 세우기", craft: "표고목", how: "장작 3, 버섯 1, 돌도끼. 참나무 토막에 버섯을 으깨 박아 나무 그늘에 세운다. 겨울 빼고 균사가 퍼진다", done: (me) => (me.pyogoSet || 0) > 0 || myStructs().some((st) => st[1] === "표고목") },
  { ch: 200, id: "pyogotake", late: true, when: () => myStructs().some((st) => st[1] === "표고목"), icon: "표고", text: "비 온 뒤 표고 따기", how: "균사가 다 퍼진 표고목은 비가 오고 나면 표고가 돋는다. 기른 표고는 탈이 없다", done: (me) => (me.pyogoPicked || 0) > 0 },
  { ch: 200, id: "pyogoguk", late: true, when: () => !!(S.me && (S.me.inv["표고"] || 0) >= 2), icon: "표고국", text: "표고국 끓이기", craft: "표고국", how: "표고 2, 토기, 불. 진한 향에 속이 뜨끈해진다", done: (me) => (me.pyogoGuk || 0) > 0 },
  { ch: 201, id: "oksuseed", late: true, season: ["봄", "여름"], icon: "옥수수씨", text: "들옥수수에서 씨 얻기", item: "옥수수씨", n: 3, res: "grass", how: "봄·여름 풀숲에 키 큰 들옥수수가 섞여 있다. 풀을 베다 보면 마른 이삭에서 씨를 턴다", done: (me) => (me.oksusuSeeds || 0) > 0 || (me.oksusuHarvests || 0) > 0 || myStructs().some((st) => st[1] === "밭" && (st[5] || {})["옥수수씨"]) },
  { ch: 201, id: "oksusow", late: true, season: ["봄", "여름"], icon: "옥수수씨", text: "밭에 옥수수 심기", how: "빈 밭에 옥수수씨를 심는다. 봄·여름에 심어야 가을 전에 여문다", done: (me) => (me.oksusuHarvests || 0) > 0 || myStructs().some((st) => st[1] === "밭" && (st[5] || {})["옥수수씨"]) },
  { ch: 201, id: "oksuguard", late: true, when: () => myStructs().some((st) => st[1] === "밭" && (st[5] || {})["옥수수씨"] && ((st[5] || {})["자람"] || 0) >= ((S.balance || {})["oksusu.ripe"] ?? 70)), icon: "모닥불", text: "여문 옥수수밭 곁에 불 켜 두기", how: "여물 무렵 밤엔 멧돼지가 내려와 대를 쓰러뜨린다. 밭 곁에 모닥불·횃대를 켜 두거나 원두막을 지으면 못 온다", done: (me) => (me.oksusuSaved || 0) > 0 || (me.oksusuHarvests || 0) > 0 },
  { ch: 201, id: "oksuharvest", late: true, icon: "옥수수", text: "옥수수 거두기", how: "수염이 갈색으로 마르면 거둔다. 씨는 반쯤 돌려받는다", done: (me) => (me.oksusuHarvests || 0) > 0 },
  { ch: 201, id: "oksueat", late: true, icon: "구운 옥수수", text: "옥수수 구워 먹기", craft: "구운 옥수수", how: "옥수수 1, 불. 알이 톡톡 터지며 고소하다", done: (me) => (me.oksusuEaten || 0) > 0 },
  { ch: 202, id: "nurung", late: true, when: () => !!(S.me && ((S.me.inv["쌀"] || 0) >= 3 || S.me.inv["누룽지"])), icon: "누룽지", text: "밥 짓다 누룽지 얻기", craft: "쌀밥", how: "쌀밥·보리밥을 지으면 솥 바닥이 눌어 누룽지가 생긴다. 가마솥 곁에서 지으면 늘 눋는다", done: (me) => (me.nurungGot || 0) > 0 },
  { ch: 202, id: "sungnyung", late: true, when: () => !!(S.me && (S.me.inv["누룽지"] || S.me.inv["숭늉"])), icon: "숭늉", text: "누룽지로 숭늉 끓여 마시기", craft: "숭늉", how: "누룽지 1, 토기, 불. 구수한 숭늉은 속을 데우고 배탈을 가라앉힌다", done: (me) => (me.sungnyungDrunk || 0) > 0 },
  { ch: 203, id: "mikudig", late: true, season: ["가을"], when: () => myStructs().some((st) => st[1] === "논" && ((st[5] || {})["미꾸라지"] || 0) > 0), icon: "미꾸라지", text: "가을 빈 논에서 미꾸라지 잡기", how: "물 찬 논엔 여름내 미꾸라지가 깃든다. 가을걷이 끝난 빈 논 진흙을 뒤지면 잡힌다. 돌괭이면 더 많이", done: (me) => (me.mikuCaught || 0) > 0 },
  { ch: 203, id: "chueotang", late: true, when: () => !!(S.me && ((S.me.inv["미꾸라지"] || 0) >= 3 || S.me.inv["추어탕"])), icon: "추어탕", text: "추어탕 끓여 먹기", craft: "추어탕", how: "미꾸라지 3, 토기, 불. 가을 보양식이라 기운이 펄펄 난다", done: (me) => (me.chueoEaten || 0) > 0 },
  { ch: 204, id: "waspburn", late: true, season: ["가을"], when: () => { if (!S.pos) return false; for (const [, rs] of S.buckets) for (const r of rs) if (waspActive(r) && dist(r.x, r.y, S.pos.x, S.pos.y) < 60) return true; return false; }, icon: "말벌집", text: "횃불 연기로 말벌집 떼기", how: "가을엔 나무에 회색 말벌집이 달린다. 낮에 곁에 가면 쏘인다. 불 붙인 횃불 연기로 그슬려 떼어 낸다. 해 질 녘이면 벌이 굼떠 안 쏘인다", done: (me) => (me.waspBurned || 0) > 0 },
  { ch: 205, id: "bongsuafind", late: true, season: ["여름", "가을"], icon: "봉숭아꽃", text: "봉숭아꽃 따기", item: "봉숭아꽃", n: 3, res: "grass", how: "여름·가을 풀숲 가에 붉은 봉숭아꽃이 핀다. 풀을 베다 보면 꽃잎을 딴다", done: (me) => (me.bongsuaFound || 0) > 0 && ((me.inv["봉숭아꽃"] || 0) >= 3 || me.inv["봉숭아물"] || (me.bongsuaDyed || 0) > 0) },
  { ch: 205, id: "bongsuamake", late: true, season: ["여름", "가을"], when: () => !!(S.me && (S.me.inv["봉숭아꽃"] || 0) >= 3), icon: "봉숭아물", text: "봉숭아물 찧기", craft: "봉숭아물", how: "봉숭아꽃 3을 돌로 콩콩 찧는다", done: (me) => !!me.inv["봉숭아물"] || (me.bongsuaDyed || 0) > 0 },
  { ch: 205, id: "bongsuadye", late: true, season: ["가을"], when: () => !!(S.me && S.me.inv["봉숭아물"]), icon: "봉숭아물", text: "손톱에 봉숭아물 들이기", how: "봉숭아물을 손톱에 얹고 잎으로 싸 끈으로 동여맨다. 첫눈 올 때까지 남으면 첫사랑이 이루어진다니 너무 일찍 들이지 말고 가을에", done: (me) => (me.bongsuaDyed || 0) > 0 },
  { ch: 206, id: "owlbox", late: true, when: () => myStructs().some((st) => st[1] === "창고"), icon: "부엉이 집", text: "창고 곁에 부엉이 집 달기", craft: "부엉이 집", how: "장작 2, 끈 1, 돌도끼. 속이 빈 상자를 기둥에 올린다. 밤에 부엉이가 깃들면 창고 쥐를 잡는다", done: (me) => (me.owlSet || 0) > 0 || myStructs().some((st) => st[1] === "부엉이 집") },
  { ch: 206, id: "owlwait", late: true, when: () => myStructs().some((st) => st[1] === "부엉이 집"), icon: "부엉이 집", text: "부엉이가 깃들기 기다리기", how: "부엉이는 밤에 찾아온다. 밤이 지나면 상자에서 부엉 부엉 소리가 난다", done: (me) => (me.owlIn || 0) > 0 || myStructs().some((st) => st[1] === "부엉이 집" && (st[5] || {})["부엉이"]) },
  { ch: 206, id: "owltake", late: true, when: () => myStructs().some((st) => st[1] === "부엉이 집" && (st[5] || {})["부엉이"]), icon: "뼈", text: "부엉이 집 밑에서 뼈 줍기", how: "부엉이는 쥐를 통째 삼키고 털과 뼈를 뭉쳐 토한다. 상자 밑 덩이를 풀면 작은 뼈가 나온다", done: (me) => (me.owlBones || 0) > 0 },
  { ch: 207, id: "ehpick", late: true, season: ["가을"], icon: "은행 열매", text: "은행나무 밑에서 열매 줍기", how: "가을 샛노란 은행나무에서 나무를 하면 떨어진 열매를 줍는다. 맨손이면 살이 짓무르고 구린내가 나니 털장갑을 끼자", done: (me) => (me.ehFound || 0) > 0 },
  { ch: 207, id: "ehwash", late: true, when: () => !!(S.me && S.me.inv["은행 열매"]), season: ["봄", "여름", "가을"], icon: "은행", text: "물가에서 은행 씻기", how: "강가에서 고린 겉껍질을 문질러 벗기면 하얀 은행 알이 나온다", done: (me) => (me.ehWashed || 0) > 0 },
  { ch: 207, id: "ehroast", late: true, when: () => !!(S.me && ((S.me.inv["은행"] || 0) >= 5 || S.me.inv["구운 은행"])), icon: "구운 은행", text: "은행 구워 먹기", craft: "구운 은행", how: "은행 5, 불. 기침에 좋지만 하루에 두 번 넘게 먹으면 은행 독에 어지럽다", done: (me) => (me.ehEaten || 0) > 0 },
  { ch: 208, id: "ghpick", late: true, season: ["가을"], icon: "국화", text: "가을 들국화 따기", how: "가을이면 노란 들국화가 핀 덤불이 있다. 그 덤불에서 열매를 따면 국화도 딴다", done: (me) => (me.ghFound || 0) > 0 },
  { ch: 208, id: "ghtea", late: true, when: () => !!(S.me && ((S.me.inv["국화"] || 0) >= 2 || S.me.inv["국화차"])), icon: "국화차", text: "국화차 달여 마시기", craft: "국화차", how: "국화 2, 토기, 불. 향긋해 마음이 가라앉고 술기운도 가신다", done: (me) => (me.ghTea || 0) > 0 },
  { ch: 208, id: "ghjungyang", late: true, season: ["가을"], when: () => !!(S.wx && S.wx.jungyang && S.me && !S.me.ghDone), icon: "국화전", text: "중양절에 국화 나누기", how: "가을 셋째 날은 중양절. 국화차를 마시거나 국화전을 먹으면 오래 산다고 한다. 이웃과 함께면 국화 놀이", done: (me) => (me.ghJungyang || 0) > 0 },
  { ch: 209, id: "toadsand", late: true, season: ["여름", "가을"], icon: "모래", text: "강가 모래밭에서 두껍아 두껍아", how: "손등에 젖은 모래를 덮고 토닥토닥, 헌 집 줄게 새 집 다오. 손을 빼면 모래집이 선다", done: (me) => (me.toadSand || 0) > 0 },
  { ch: 209, id: "toadkeep", late: true, when: () => myStructs().some((st) => (st[5] || {})["두꺼비"]), icon: "열매", text: "문턱의 두꺼비를 업두꺼비로 들이기", how: "비 오는 저녁 집 문턱에 두꺼비가 찾아온다. 열매 하나 놓아 주면 눌러앉아 복을 주고 모기를 잡는다. 아침이면 떠난다", done: (me) => (me.toadKept || 0) > 0 },
  { ch: 210, id: "gamjafind", late: true, season: ["봄", "가을"], icon: "감자", text: "들감자 캐기", item: "감자", n: 3, res: "grass", how: "봄·가을 풀을 베다 보면 뿌리에 동글동글한 들감자가 딸려 나온다", done: (me) => (me.gamjaFound || 0) > 0 || (me.gamjaHarvests || 0) > 0 || myStructs().some((st) => st[1] === "밭" && (st[5] || {})["감자"]) },
  { ch: 210, id: "gamjasow", late: true, season: ["봄", "가을"], icon: "감자", text: "밭에 감자 묻기", how: "감자는 알이 그대로 씨. 봄·가을에 빈 밭에 묻으면 빨리 자라 주렁주렁 불어난다", done: (me) => (me.gamjaHarvests || 0) > 0 || myStructs().some((st) => st[1] === "밭" && (st[5] || {})["감자"]) },
  { ch: 210, id: "gamjaharvest", late: true, icon: "감자", text: "감자 캐기", how: "잎이 누렇게 시들면 다 여문 것. 줄기를 당기면 감자가 주렁주렁", done: (me) => (me.gamjaHarvests || 0) > 0 },
  { ch: 210, id: "gamjaroast", late: true, when: () => !!(S.me && ((S.me.inv["감자"] || 0) >= 2 || S.me.inv["구운 감자"])), icon: "구운 감자", text: "모닥불 재에 감자 구워 먹기", craft: "구운 감자", how: "감자 2, 불. 날로 먹으면 아리고 배탈이 난다. 재에 묻어 구우면 포슬포슬", done: (me) => (me.gamjaRoasted || 0) > 0 },
  { ch: 211, id: "dorajidig", late: true, season: ["여름", "가을"], icon: "도라지", text: "보랏빛 도라지 캐기", how: "여름·가을 풀숲에 보랏빛·흰 별꽃이 핀 곳이 도라지다. 곁에서 흙을 헤쳐 뿌리를 캔다. 돌괭이면 더 많이", done: (me) => (me.dorajiDug || 0) > 0 },
  { ch: 211, id: "dorajicheong", late: true, when: () => !!(S.me && ((S.me.inv["도라지"] || 0) >= 2 && S.me.inv["꿀"] || S.me.inv["도라지청"])), icon: "도라지청", text: "도라지청 담그기", craft: "도라지청", how: "도라지 2, 꿀 1, 토기. 고뿔이 들면 마시자. 한동안 고뿔이 덜 붙는다", done: (me) => !!me.inv["도라지청"] || (me.dorajiCured || 0) > 0 || (me.doraji || 0) > 0 },
  { ch: 212, id: "yeonfind", late: true, season: ["여름", "가을"], icon: "연근", text: "물가 진흙에서 연근 캐기", item: "연근", n: 1, how: "여름·가을 강가 풀숲을 베다 보면 진흙 속 연근 마디가 딸려 나온다", done: (me) => (me.yeonFound || 0) > 0 || (me.yeonPlanted || 0) > 0 },
  { ch: 212, id: "pondmake", late: true, when: () => !!(S.me && S.me.inv["연근"]), icon: "연못", text: "돌 둘러 연못 파기", craft: "연못", how: "돌 4, 돌괭이. 땅을 우묵하게 파고 돌을 두르면 빗물이 고인다", done: (me) => (me.yeonPlanted || 0) > 0 || myStructs().some((st) => st[1] === "연못") },
  { ch: 212, id: "yeonplant", late: true, season: ["봄", "여름", "가을"], icon: "연근", text: "연못에 연근 묻기", how: "연못 바닥 진흙에 연근 마디를 꾹 눌러 묻는다. 겨울엔 얼어서 못 묻는다", done: (me) => (me.yeonPlanted || 0) > 0 },
  { ch: 212, id: "yeontake", late: true, season: ["여름", "가을"], icon: "연잎", text: "연잎·연근 거두기", how: "다 자란 연못에서 여름엔 연잎을 하루 한 장, 가을엔 진흙 속 연근을 캔다. 여름 낮 연꽃 곁에 서면 마음이 맑아진다", done: (me) => (me.yeonLeaves || 0) > 0 || (me.yeonRoots || 0) > 0 },
  { ch: 213, id: "crabcatch", night: true, late: true, season: ["가을"], icon: "참게", text: "가을밤 횃불 비추며 참게 잡기", how: "가을밤 참게가 바다로 내려간다. 해가 지면 횃불을 들고 강가에서 비추면 불빛을 보고 기어 나온다. 집게를 조심", done: (me) => (me.crabCaught || 0) > 0 },
  { ch: 213, id: "crabdish", night: true, late: true, when: () => !!(S.me && ((S.me.inv["참게"] || 0) >= 2 || S.me.inv["구운 참게"] || S.me.inv["게장"])), icon: "게장", text: "참게 굽거나 게장 담그기", craft: "구운 참게", how: "참게 2와 불이면 구운 참게. 참게 3, 소금 1, 토기면 오래 두고 먹는 게장", done: (me) => (me.crabRoasted || 0) > 0 || (me.crabGejang || 0) > 0 },
  { ch: 214, id: "duckfind", late: true, season: ["봄", "여름"], icon: "오리알", text: "물가 둥지에서 오리알 줍기", item: "오리알", n: 1, how: "봄·여름 강가 풀숲을 베다 보면 물오리 둥지에서 푸르스름한 알을 줍는다", done: (me) => (me.duckFound || 0) > 0 || (me.duckHatched || 0) > 0 || !!me.inv["품은 알"] || !!me.inv["새끼오리"] },
  { ch: 214, id: "duckbrood", late: true, when: () => !!(S.me && S.me.inv["오리알"]), icon: "품은 알", text: "마른풀로 오리알 싸기", craft: "품은 알", how: "오리알 1, 마른풀 1. 둥지처럼 폭 싸서 따뜻하게 품는다", done: (me) => !!me.inv["품은 알"] || (me.duckHatched || 0) > 0 },
  { ch: 214, id: "duckhatch", late: true, when: () => !!(S.me && S.me.inv["품은 알"]), icon: "품은 알", text: "불 곁에서 알 품어 깨우기", how: "품은 알을 들고 타는 불 곁이나 지붕 밑에 있으면 따뜻한 시간이 쌓여 새끼오리가 나온다", done: (me) => (me.duckHatched || 0) > 0 },
  { ch: 214, id: "duckset", late: true, when: () => !!(S.me && S.me.inv["새끼오리"]), icon: "새끼오리", text: "물 댄 논에 새끼오리 풀기", how: "오리가 김과 벌레를 쪼아 먹어 김이 덜 돋는다. 논을 거둬도 오리는 남는다", done: (me) => (me.duckSet || 0) > 0 },
  { ch: 214, id: "duckegg", late: true, season: ["봄", "여름", "가을"], when: () => myStructs().some((st) => st[1] === "논" && (st[5] || {})["오리"]), icon: "오리알", text: "논에서 오리알 줍기", how: "아침마다 오리가 논둑 풀숲에 알을 낳는다. 삶아 먹거나 다시 품어 오리를 늘리자", done: (me) => (me.duckEggs || 0) > 0 },
  { ch: 215, id: "deulfind", late: true, season: ["봄", "여름"], icon: "들깨", text: "풀숲에서 들깨 털기", item: "들깨", n: 4, res: "grass", how: "봄·여름 풀을 베다 보면 깻잎 냄새 나는 들깨 송이가 있다. 털면 자잘한 씨가 나온다", done: (me) => (me.deulFound || 0) > 0 && ((me.inv["들깨"] || 0) >= 4 || (me.deulPressed || 0) > 0 || (me.deulHarvests || 0) > 0) },
  { ch: 215, id: "oilpress", late: true, when: () => !!(S.me && (S.me.inv["들깨"] || 0) >= 4), icon: "기름틀", text: "기름틀 짜기", craft: "기름틀", how: "장작 3, 돌 2, 돌도끼. 통나무 사이에 들깨를 넣고 누름돌로 누른다", done: (me) => (me.deulPressed || 0) > 0 || myStructs().some((st) => st[1] === "기름틀") },
  { ch: 215, id: "oilmake", late: true, when: () => myStructs().some((st) => st[1] === "기름틀"), icon: "들기름", text: "들깨 볶아 들기름 짜기", how: "들깨 4줌을 기름틀에 넣고 누른다. 곁에 불을 피워 볶아 짜면 갑절이 나온다", done: (me) => (me.deulPressed || 0) > 0 },
  { ch: 215, id: "deullamp", late: true, when: () => !!(S.me && S.me.inv["들기름"]), icon: "등잔", text: "등잔에 들기름 붓기", craft: "등잔", how: "등잔이 있으면 불을 옮길 때 등잔은 남고 들기름만 닳는다. 횃불보다 훨씬 오래 탄다", done: (me) => (me.deulLamps || 0) > 0 },
  { ch: 427, id: "stiltride", late: true, when: () => !!(S.me && (S.me.inv["죽마"] || (S.me.inv["대나무"] || 0) >= 2)), icon: "죽마", text: "죽마 타고 걸어 보기", craft: "죽마", how: "대나무 2, 끈 2로 만든다. 타면 진창·깊은 눈에 빠지지 않고 홍수 물살도 버틴다. 처음엔 휘청 잘 넘어진다 (빙판은 더). 탈수록 익숙해진다", done: (me) => (me.stiltM || 0) >= 20 },
  { ch: 428, id: "skiride", late: true, when: () => !!(S.me && S.wx && (S.wx.snowDeep || 0) >= ((S.balance || {})["seolpi.deep_from"] ?? 30) && (S.me.inv["스키"] || (S.me.inv["장작"] || 0) >= 2)), icon: "스키", text: "스키 타고 눈밭 달리기", craft: "스키", how: "장작 2, 들기름 1, 끈 2로 만든다. 눈이 무릎께까지 쌓였을 때 신으면 미끄러져 빨리 간다. 나무 곁에선 쾅 넘어지기 쉽다", done: (me) => (me.skiM || 0) >= 30 },
  { ch: 429, id: "trialopen", late: true, when: () => !!(S.me && S.me.trialJudge && S.pos && curPeople().some((q) => q[0] !== S.me.id && (q[4] & 4096) && dist(q[1], q[2], S.pos.x, S.pos.y) < 40)), icon: "포승줄", text: "묶인 도둑 마을 재판 열기", how: "이장(이장이 없으면 마을을 세운 사람)이 포승줄에 묶인 사람 곁에서 재판을 연다. 곁의 마을 사람들이 유죄·무죄를 고른다. 유죄면 벌금, 여러 번 붙잡힌 사람은 마을에서 내쫓는다", done: (me) => (me.trialHeld || 0) > 0 && !(me.trials || []).length },
  { ch: 430, id: "diarywrite", late: true, when: () => !!(S.me && (S.me.inv["일기장"] || (S.me.inv["한지"] || 0) >= 3)), icon: "일기장", text: "해 진 뒤 일기 쓰기", craft: "일기장", how: "한지 3, 끈 1을 붓으로 꿰맨다. 해가 지면 하루 한 번 먹으로 쓴다. 마음이 가라앉아 기운이 오르고, 손에 익힌 만드는 법을 적어 두면 죽은 뒤 무덤을 찾은 사람이 배운다", done: (me) => (me.diaryDays || 0) > 0 },
  { ch: 431, id: "hanpa", late: true, when: () => !!(S.wx && S.wx.hanpa), icon: "장작", text: "한파 버티기", how: "겨울에 가끔 매서운 한파가 온다. 전날 해 질 녘 하늘을 보면 안다. 불이 빨리 타니 장작을 곱절로 쌓고, 한파 날엔 불 곁을 떠나지 말자", done: (me) => (me.hanpaSurvived || 0) > 0 },
  { ch: 432, id: "lynx", late: true, when: () => !!(S.me && ((S.me.lynxSeen || 0) > 0 || S.me.inv["스라소니 가죽"])), icon: "스라소니 가죽", text: "스라소니 물리치기", how: "겨울 어스름 숲에서 혼자 나무 곁을 지나면 스라소니가 가지 위에서 노린다. 노란 눈이 보이면 물러서거나 횃불을 들자. 창을 들고 있으면 맞서 잡을 수도 있다 (가죽으로 털모자)", done: (me) => (me.lynxEscaped || 0) > 0 || !!me.inv["스라소니 가죽"] || !!me.inv["스라소니 털모자"] },
  { ch: 433, id: "washbuild", late: true, when: () => !!(S.me && S.me.inv["쇠"] && S.me.inv["구리"] && (S.me.inv["전지"] || (S.me.inv["물 토기"] || 0) >= 2)), icon: "세탁기", text: "세탁기 발명하기", craft: "세탁기", how: "쇠 2, 구리 1, 장작 4, 토기 2, 돌도끼. 나무 통에 쇠 날개와 구리 축. 집 곁(전봇대 곁이면 전지 없이)에 두자", done: (me) => (me.washBuilt || 0) > 0 || myStructs().some((st) => st[1] === "세탁기") },
  { ch: 433, id: "washrun", late: true, when: () => myStructs().some((st) => st[1] === "세탁기"), icon: "세탁기", text: "세탁기로 빨래하기", how: "물 토기로 물을 두 번 붓고 돌린다 (전봇대 곁이 아니면 전지 하나). 다 돌 때까지 곁에 있으면 옷이 뽀송하다. 강이 언 겨울에도 된다", done: (me) => (me.washRuns || 0) > 0 },
  { ch: 668, id: "bcjpick", late: true, event: true, season: ["여름"], when: () => !!(S.me && S.me.bcj && S.me.bcj[2] === 2 && !S.me.bcj[5] && !((S.me.bcjN || 0) > 0)), icon: "__heart", text: "버찌", how: "마을 가 산벚나무에 까만 버찌가 익었다. 따서 입에 넣고, 숨을 크게 들이쉬었다가 딱 알맞을 때 퉤! 씨를 멀리 뱉어 보자. 곁에 이웃이 있으면 겨룬다. 늦봄엔 꽃비가 내린다", done: (me) => (me.bcjN || 0) > 0 },
  { ch: 667, id: "omjtaste", late: true, event: true, season: ["가을"], when: () => !!(S.me && S.me.omj && (S.me.omj[2] || (S.me.inv || {})["오미자"]) && (S.me.omjT || 0) < 5 && (!S.me.omj[4] || (S.me.inv || {})["오미자"])), icon: "__heart", text: "오미자", how: "숲 가장자리 덩굴에 빨간 오미자가 송이송이 달렸다. 한 알에 다섯 맛이 다 들었다는데, 씹을 때마다 새 맛을 찾아보자. 꿀과 함께 화채로 타 마시면 땡볕 더위를 덜 탄다", done: (me) => (me.omjT || 0) >= 5 },
  { ch: 666, id: "mgwpick", late: true, event: true, season: ["가을"], when: () => !!(S.me && S.me.mgw && S.me.mgw[2] && !S.me.mgw[4] && !((S.me.mgwN || 0) > 0)), icon: "__heart", text: "모과", how: "마을 가 모과나무 아래 노란 모과가 툭툭 떨어져 있다. 못생기고 딱딱해 못 먹지만 향이 기막히다. 주워서 내 집 머리맡에 두면 엿새 동안 방에 향이 배어 잠이 깊고 덜 외롭다", done: (me) => (me.mgwN || 0) > 0 },
  { ch: 665, id: "ssopick", late: true, event: true, season: ["가을", "겨울"], when: () => !!(S.me && S.me.sso && S.me.sso[2] >= 3 && !S.me.sso[5] && !((S.me.ssoN || 0) > 0)), icon: "__heart", text: "산수유", how: "마을 가 늙은 산수유나무에 빨간 열매가 조롱조롱 달렸다. 따서 앞니로 씨를 바르고(셋에 과육 하나) 토기에 달이면 산수유 차. 마시면 이틀 동안 고뿔에 잘 안 걸린다. 이른 봄엔 들에서 제일 먼저 노란 꽃이 핀다", done: (me) => (me.ssoN || 0) > 0 },
  { ch: 664, id: "gnifeed", late: true, event: true, season: ["가을", "겨울"], when: () => !!(S.me && S.me.gni && !S.me.gni[4] && !((S.me.gniN || 0) > 0) && ["조", "씨앗", "볍씨", "보리"].some((k) => (S.me.inv || {})[k])), icon: "__heart", text: "고니", how: "늦가을, 북쪽에서 하얀 고니 떼가 날아와 얼지 않는 여울목에서 겨울을 난다. 강가에서 곡식을 던져 주자. 날마다 주면 손에서 받아먹고, 봄에 떠날 때 인사하고 간다", done: (me) => (me.gniN || 0) > 0 },
  { ch: 663, id: "ycicatch", late: true, event: true, season: ["여름", "가을"], when: () => !!(S.me && S.me.yci && !((S.me.yciN || 0) > 0)), icon: "여치", text: "여치", how: "풀밭에서 찌르르 찌르르 여치가 운다. 쿵쿵 걸어가면 뚝 그치고 달아난다. 살금살금(Ctrl) 다가가 숨죽였다가 두 손으로 덮자. 여치집에 넣어 머리맡에 두면 잠이 달다", done: (me) => (me.yciN || 0) > 0 },
  { ch: 662, id: "csdpull", late: true, event: true, season: ["겨울"], when: () => !!(S.me && S.me.csd && !((S.me.csdN || 0) > 0) && (S.me.csd[0] != null || (["조", "씨앗", "볍씨", "보리"].some((k) => (S.me.inv || {})[k]) && (S.me.inv || {})["나뭇가지"]))), icon: "참새", text: "참새 덫", how: "겨울 낮, 소쿠리를 나뭇가지로 받치고 밑에 곡식을 뿌려 끈을 매자. 멀찍이 숨어 기다리다 참새가 많이 들었을 때 줄을 당긴다", done: (me) => (me.csdN || 0) > 0 },
  { ch: 661, id: "ckkpick", late: true, event: true, season: ["여름", "가을"], when: () => !!(S.me && S.me.ckk && S.me.ckk[2] && !S.me.ckk[4] && !((S.me.ckkN || 0) > 0)), icon: "칡꽃", text: "칡꽃", how: "숲 가장자리 칡넝쿨에 보랏빛 칡꽃이 피었다. 포도 같은 냄새가 난다. 따서 토기에 달이면 술기운을 가시게 하는 차가 되고, 곁 벌통엔 꿀이 빨리 고인다", done: (me) => (me.ckkN || 0) > 0 },
  { ch: 660, id: "kmjpick", late: true, event: true, season: ["여름", "가을"], when: () => !!(S.me && S.me.kmj && S.me.kmj[2] === 2 && S.me.kmj[5] >= 70 && !S.me.kmj[4] && !((S.me.kmjN || 0) > 0)), icon: "까마중", text: "까마중", how: "마을 가 까마중이 까맣게 익었다. 까만 것은 달지만 초록 풋것은 독이 있다. 까맣게 많이 익은 날 따자", done: (me) => (me.kmjN || 0) > 0 },
  { ch: 659, id: "gubdig", late: true, event: true, season: ["봄", "여름"], when: () => !!(S.me && S.me.gub && S.me.gub[5] && !S.me.gub[4] && !((S.me.gubN || 0) > 0)), icon: "굼벵이", text: "굼벵이", how: "푹 삭는 두엄 더미 속에 하얗고 통통한 굼벵이가 산다. 헤집어 찾자. 닭장에 넣으면 닭이 좋아하고, 낚시 미끼로도 그만이다", done: (me) => (me.gubN || 0) > 0 },
  { ch: 658, id: "slgshoo", late: true, event: true, season: ["봄", "여름"], when: () => !!(S.me && S.me.slg && S.me.slg[5] === 0 && !((S.me.slgN || 0) > 0)), icon: "__heart", text: "솔개", how: "하늘 높이 솔개가 닭장 위를 빙빙 돈다. 내리꽂혀 닭을 채 가기 전에 닭장 곁으로 달려가 훠이 쫓자. 길든 개가 곁에 있으면 짖어 쫓는다", done: (me) => (me.slgN || 0) > 0 },
  { ch: 657, id: "kwrmake", late: true, event: true, season: ["가을"], when: () => !!(S.me && S.me.kwr && !((S.me.kwrN || 0) > 0)), icon: "꽈리", text: "꽈리", how: "가을 마을 가 덤불에 빨간 등불 같은 꽈리가 익었다. 따서 살살 주무르다 말랑해지면 씨를 빼자. 너무 주무르면 터진다. 빈 꽈리를 물고 혀로 누르면 꽈르륵!", done: (me) => (me.kwrN || 0) > 0 },
  { ch: 656, id: "tgjcatch", late: true, event: true, season: ["봄", "여름"], when: () => !!(S.me && S.me.tgj && !((S.me.tgjN || 0) > 0)), icon: "땅강아지", text: "땅강아지", how: "비 그친 밭 두둑에 흙이 실처럼 들떠 구불구불 길이 났다. 땅강아지가 뿌리를 갉고 두더지까지 꼬인다. 손으로 헤쳐 잡고, 잡으면 '몇 마지기냐' 물어보자", done: (me) => (me.tgjN || 0) > 0 },
  { ch: 655, id: "hrswatch", late: true, event: true, season: ["여름"], when: () => !!(S.me && S.me.hrs && !S.me.hrs[2] && !((S.me.hrsN || 0) > 0)), icon: "__sun", text: "하루살이", how: "여름 해 질 녘, 강 위로 하루살이 떼가 춤을 춘다. 강가에서 바라보자. 그때는 물고기도 튀어 올라 잘 문다", done: (me) => (me.hrsN || 0) > 0 },
  { ch: 654, id: "sdupick", late: true, event: true, season: ["봄", "여름"], when: () => !!(S.me && S.me.sdu && S.me.sdu[2] && !S.me.sdu[4] && !((S.me.sduN || 0) > 0)), icon: "쇠뜨기", text: "쇠뜨기", how: "강둑 축축한 풀밭에 쇠뜨기가 난다. 이른 봄엔 뱀밥, 그 뒤엔 까끌한 줄기. 줄기로 토기를 박박 닦으면 배탈이 덜 난다", done: (me) => (me.sduN || 0) > 0 },
  { ch: 653, id: "mdbjump", late: true, event: true, when: () => !!(S.me && S.me.mdb && S.me.mdb[1] > 0 && !((S.me.mdbN || 0) > 0)), icon: "__heart", text: "말뚝박기", how: "이웃 둘이 모이면 허리를 숙여 말을 만든다. 달려가 훌쩍 올라타자. 버티든 무너지든 다 같이 웃는다", done: (me) => (me.mdbN || 0) > 0 },
  { ch: 652, id: "dgrdig", late: true, event: true, season: ["봄", "여름"], when: () => !!(S.me && S.me.dgr && !S.me.dgr[3] && !((S.me.dgrN || 0) > 0)), icon: "둥굴레 뿌리", text: "둥굴레", how: "숲 그늘에 하얀 종 꽃을 단 둥굴레 무리가 있다. 돌괭이로 뿌리를 캐 토기에 덖어 달이면 구수한 차가 된다", done: (me) => (me.dgrN || 0) > 0 },
  { ch: 651, id: "ppbpull", late: true, event: true, season: ["봄"], when: () => !!(S.me && S.me.ppb && S.me.ppb[2] === 1 && !S.me.ppb[4] && !((S.me.ppbN || 0) > 0)), icon: "삐비", text: "삐비", how: "이른 봄 띠밭엔 새순 속에 삐비가 밴다. 쏙 뽑아 까서 씹으면 달큰하다. 며칠 지나면 쇠어 못 먹는다", done: (me) => (me.ppbN || 0) > 0 },
  { ch: 650, id: "gjbhold", late: true, event: true, season: ["가을", "겨울"], when: () => !!(S.me && S.me.gjb && S.me.gjb[2] > 0 && !((S.me.gjbN || 0) > 0) && ["잣", "도토리", "열매"].some(k => (S.me.inv || {})[k] > 0)), icon: "열매", text: "곤줄박이", how: "나무 곁에서 손바닥에 잣·도토리·열매 한 알을 올려 내밀고 꼼짝 말고 기다리자. 곤줄박이가 내려앉는다", done: (me) => (me.gjbN || 0) > 0 },
  { ch: 649, id: "hmsbob", late: true, event: true, season: ["봄", "여름"], when: () => !!(S.me && S.me.hms && !S.me.hms[7] && !((S.me.hmsN || 0) > 0)), icon: "__heart", text: "할미새", how: "강가 돌 위 할미새가 꽁지를 까딱까딱 흔든다. 몇 번 흔들고 쉬나 세어 보고 그만큼 따라 까딱하자. 세 판 맞히면 동무가 된다", done: (me) => (me.hmsN || 0) > 0 },
  { ch: 648, id: "ekgpick", late: true, event: true, season: ["여름", "가을"], when: () => !!(S.me && S.me.ekg && !S.me.ekg[4] && !((S.me.ekgN || 0) > 0)), icon: "엉겅퀴 잎", text: "엉겅퀴", how: "풀밭 엉겅퀴는 가시가 억세다. 잎을 따 두었다가 다치면 찧어 붙이자. 피가 멎는다. 돌날로 베면 덜 찔린다", done: (me) => (me.ekgN || 0) > 0 },
  { ch: 647, id: "sgjtap", late: true, event: true, season: ["여름"], when: () => !!(S.me && S.me.sgj && S.me.sgj[4] && S.me.sgj[5] > 0 && !((S.me.sgjN || 0) > 0)), icon: "__drop", text: "소금쟁이", how: "여름 고인 물 위엔 소금쟁이가 미끄러진다. 강가 웅덩이에서 물낯을 톡톡 쳐 보자. 먹이인 줄 알고 몰려온다", done: (me) => (me.sgjN || 0) > 0 },
  { ch: 646, id: "gtsfeed", late: true, event: true, season: ["겨울"], when: () => !!(S.me && S.me.gts && !S.me.gts[3] && ((S.me.inv || {})["열매"] || 0) > 0 && !((S.me.gtsN || 0) > 0)), icon: "열매", text: "굴뚝새", how: "겨울엔 손가락만 한 굴뚝새가 따뜻한 처마 밑을 찾는다. 내 집 안에서 처마에 열매를 얹어 주자. 깃들면 아침마다 노래한다", done: (me) => (me.gtsN || 0) > 0 },
  { ch: 645, id: "jlgpick", late: true, event: true, season: ["봄", "여름", "가을"], when: () => !!(S.me && S.me.jlg && S.me.jlg.length && !S.me.jlgDay && !((S.me.jlgN || 0) > 0)), icon: "질경이", text: "질경이", how: "늘 다니는 길가에 질경이가 돋았다. 사람 발길이 잦은 곳에만 나는 풀. 뜯어서 나물로 먹자", done: (me) => (me.jlgN || 0) > 0 },
  { ch: 644, id: "sbslook", late: true, event: true, when: () => !!(S.me && S.me.sbs && S.me.sbs[0] && !S.me.sbs[1] && !((S.me.sbsN || 0) > 0)), icon: "__sun", text: "샛별", how: "해 뜨기 전 동쪽 하늘에 샛별이 떴다. 일어나 샛별을 보자. 일찍 일어난 아침엔 일이 술술 풀린다", done: (me) => (me.sbsN || 0) > 0 },
  { ch: 643, id: "gjcpick", late: true, event: true, season: ["가을"], when: () => !!(S.me && S.me.gjc && S.me.gjc[3] && !((S.me.gjcN || 0) > 0)), icon: "구절초", text: "구절초", how: "가을 풀밭에 구절초가 하얗게 피었다. 꺾어다 토기에 달여 차로 마시면 몸이 따뜻하고 잠이 깊다", done: (me) => (me.gjcN || 0) > 0 },
  { ch: 642, id: "tkclook", late: true, event: true, season: ["가을"], when: () => !!(S.me && S.me.tkc && !S.me.tkc[4] && !((S.me.tkcN || 0) > 0)), icon: "__frost", text: "때까치", how: "가을이면 때까치가 마을 곁 가시에 메뚜기를 꿰어 둔다. 꼬치가 높으면 그해 겨울 눈이 많다던데. 살펴보고 겨울 채비를 하자", done: (me) => (me.tkcN || 0) > 0 },
  { ch: 641, id: "wngwatch", late: true, event: true, season: ["봄", "가을", "겨울"], when: () => !!(S.me && S.me.wng && S.me.wng[4] && !((S.me.wngN || 0) > 0)), icon: "__heart", text: "원앙", how: "마을 아래 강가에 원앙 한 쌍이 떠 있다. 길동무나 아는 이웃과 함께 나란히 앉아 보면 더 가까워진다", done: (me) => (me.wngN || 0) > 0 },
  { ch: 640, id: "akhcarve", late: true, event: true, when: () => !!(S.me && S.me.akh && S.me.akh[2] && S.me.akh[3].length && !(S.me.akh[5] > 0)), icon: "돌날", text: "암각화", how: "마을 곁 바위 지대에 너른 바위 벽이 있다. 돌날로 쪼아 내가 겪은 것(사람·해·물고기·사냥·집)을 새기자. 천 년 뒤 누군가 보겠지", done: (me) => !!(me.akh && me.akh[5] > 0) },
  { ch: 639, id: "cgrlisten", late: true, event: true, season: ["봄", "여름"], when: () => !!(S.me && S.me.cgr && !S.me.cgr[2] && !((S.me.cgrHeard || 0) > 0)), icon: "__drop", text: "청개구리", how: "하늘이 낮게 깔렸다. 잎사귀에서 청개구리가 운다. 엄마 무덤 떠내려갈까 봐 비 오기 전에 운다던 그 개구리. 가까이 가 울음을 들어 보자", done: (me) => (me.cgrHeard || 0) > 0 },
  { ch: 638, id: "pgsplay", late: true, event: true, when: () => !!(S.me && !((S.me.pgsPlays || 0) > 0) && ((S.me.inv || {})["풀각시"] || (((S.me.inv || {})["마른풀"] || 0) >= 2 && ((S.me.inv || {})["나뭇가지"] || 0) >= 1)) && S.me.pgs !== undefined), craft: "풀각시", icon: "풀각시", text: "풀각시", how: "마른풀을 가지에 감아 풀각시를 만들자. 아는 이웃 곁에서 풀각시 소꿉놀이를 하면 둘 다 외로움이 풀린다. 꽃이 있으면 머리에 꽂아 주자", done: (me) => (me.pgsPlays || 0) > 0 },
  { ch: 637, id: "jdrfind", late: true, event: true, season: ["봄"], when: () => !!(S.me && S.me.jdr && !S.me.jdr[8] && !S.me.jdr[9] && !((S.me.jdrFinds || 0) > 0)), icon: "열매", text: "종다리", how: "봄 풀밭 하늘에서 종다리가 지저귄다. 내려앉으면 풀 속을 걸어 둥지로 간다. 멀찍이서 흔들리는 풀끝을 지켜보고, 멈춘 곳을 살피자", done: (me) => (me.jdrFinds || 0) > 0 },
  { ch: 636, id: "nsgsneak", late: true, event: true, season: ["봄", "여름"], when: () => !!(S.me && S.me.nsg && S.me.nsg[3] && !S.me.nsg[6] && !((S.me.nsgSeen || 0) > 0)), icon: "조가비", text: "남생이", how: "맑은 날 강가 바위에 남생이가 올라 볕을 쬔다. 뛰면 퐁당 도망간다. 살금살금 걸어서 가까이 가 가만히 보자", done: (me) => (me.nsgSeen || 0) > 0 },
  { ch: 635, id: "hdswait", late: true, event: true, when: () => !!(S.me && S.me.hds && !S.me.hds[5] && !((S.me.hdsSeen || 0) > 0)), icon: "도토리", text: "하늘다람쥐", how: "해 질 녘, 줄기에 동그란 구멍이 난 나무 곁에서 꼼짝 않고 기다리자. 하늘다람쥐가 빼꼼 나와 보자기처럼 펼치고 날아간다", done: (me) => (me.hdsSeen || 0) > 0 },
  { ch: 634, id: "nruleave", late: true, event: true, season: ["봄"], when: () => !!(S.me && S.me.nru && !((S.me.nruDone || 0) > 0)), icon: "가죽", text: "노루 새끼", how: "봄 풀숲에 노루 새끼가 웅크리고 있다. 버려진 게 아니다. 어미는 가까이서 지켜본다. 만지지 말고 살금살금 멀리 물러나자", done: (me) => (me.nruDone || 0) > 0 },
  { ch: 633, id: "mkgcall", late: true, event: true, when: () => !!(S.me && S.me.mkg && !S.me.mkg[4] && !((S.me.mkgDuets || 0) > 0)), icon: "물 토기", text: "맹꽁이", how: "비 오는 여름밤 물가에서 맹꽁이가 운다. 한 패가 맹 하면 다른 패가 꽁. 박자에 맞춰 맹!·꽁!을 번갈아 따라 하면 맹꽁이들이 대답한다", done: (me) => (me.mkgDuets || 0) > 0 },
  { ch: 632, id: "msomake", late: true, event: true, season: ["여름"], when: () => !!(S.me && !((S.me.msoDrinks || 0) > 0) && !((S.me.inv || {})["미숫가루"]) && ((S.me.inv || {})["보리"] || 0) >= 2 && ((S.me.inv || {})["콩"] || 0) >= 1 && (S.me.inv || {})["맷돌"]), craft: "미숫가루", icon: "미숫가루", text: "미숫가루", how: "보리와 콩을 볶아 맷돌에 갈면 미숫가루. 상하지 않아 먼 길에 품고 다니고, 물 토기에 타 마시면 더위가 싹 가신다. 땀 흘리는 이웃에게도 한 사발", done: (me) => (me.msoDrinks || 0) > 0 || ((me.inv || {})["미숫가루"] || 0) > 0 },
  { ch: 631, id: "wskwatch", late: true, event: true, when: () => !!(S.me && S.me.wsk && !((S.me.wskShows || 0) > 0)), icon: "열매", text: "월식", how: "보름달이 한쪽부터 먹혀 들어가 핏빛으로 물든다. 이웃들은 불개가 달을 문다며 떤다. 올려다보고, 불가에서 주먹과 열매로 그림자를 보여 주자", done: (me) => (me.wskShows || 0) > 0 },
  { ch: 630, id: "agwtease", late: true, event: true, season: ["여름"], when: () => !!(S.me && S.me.agw && S.me.agw.some((q) => q[3] === 0) && !((S.me.agwTeases || 0) > 0)), icon: "마른풀", text: "개미귀신", how: "마른 여름날 처마 밑 흙에 깔때기 구멍이 생겼다. 바닥에 개미귀신이 숨어 있다. 풀줄기로 살살 간질이면 덥석 물고 딸려 나온다", done: (me) => (me.agwTeases || 0) > 0 },
  { ch: 629, id: "dbnpick", late: true, event: true, season: ["가을"], when: () => !!(S.me && S.me.dbn && S.me.dbn[0] > 0 && !((S.me.dbnDone || 0) > 0)), icon: "도깨비바늘", text: "도깨비바늘", how: "가을 풀숲을 지나면 까만 바늘 씨앗이 옷에 덕지덕지 붙는다. 많으면 따끔거려 고단하다. 앞은 손으로 떼고, 등에 붙은 건 이웃에게 떼 달라자. 친한 이웃 등에 몰래 붙이면...", done: (me) => (me.dbnDone || 0) > 0 },
  { ch: 628, id: "hlmlook", late: true, event: true, season: ["봄"], when: () => !!(S.me && S.me.hlm && !((S.me.hlmLooks || 0) > 0)), icon: "할미꽃 뿌리", text: "할미꽃", how: "볕 드는 봄 풀밭에 솜털 보송한 할미꽃이 고개를 숙였다. 들여다보면 고향 할머니 생각이 난다. 뿌리를 달인 물은 진딧물을 쫓는다", done: (me) => (me.hlmLooks || 0) > 0 },
  { ch: 627, id: "eurpick", late: true, event: true, season: ["가을"], when: () => !!(S.me && S.me.eurOpen && S.me.eur && S.me.eur.some((t) => !t[3]) && !((S.me.eurPicks || 0) > 0)), icon: "으름", text: "으름", how: "가을 숲, 나무를 휘감은 덩굴에 보랏빛 으름이 쩍 벌어졌다. 새들이 파먹기 전에 얼른 따자. 곁의 이웃과 나눠 먹으면 정이 든다", done: (me) => (me.eurPicks || 0) > 0 },
  { ch: 626, id: "bjegrab", late: true, event: true, when: () => !!(S.me && !((S.me.bjeCaught || 0) > 0) && (S.me.bje || myStructs().some((st) => (st[1] === "둠벙" || st[1] === "연못") && (st[5] || {})["장어"]))), icon: "뱀장어", text: "뱀장어", how: "비 오는 여름밤엔 뱀장어가 강에서 나와 풀밭을 기어 웅덩이로 간다. 기어가는 장어를 잡거나(마른풀을 손에 감으면 안 미끄러진다), 아침에 둠벙을 건져 보자. 장어구이는 여름 보양식", done: (me) => (me.bjeCaught || 0) > 0 },
  { ch: 625, id: "gmtpick", late: true, event: true, season: ["가을"], when: () => !!(S.me && S.me.gmt && S.me.gmt.some((t) => !t[3]) && !((S.me.gmtPicks || 0) > 0)), icon: "감", text: "감나무", how: "가을 숲 감나무에 주황 감이 주렁주렁하다. 장대로 따고 꼭대기 하나는 까치밥으로 남기자. 늦가을엔 말랑한 홍시 — 장대 끝에 망태기를 달아야 안 터진다", done: (me) => (me.gmtPicks || 0) > 0 },
  { ch: 624, id: "dbgbuild", late: true, event: true, when: () => !!(S.me && S.me.inv["돌괭이"] && (S.me.inv["돌"] || 0) >= 3 && myStructs().some((st) => st[1] === "밭") && !((S.me.dbgBuilt || 0) > 0) && !myStructs().some((st) => st[1] === "둠벙")), icon: "둠벙", text: "둠벙", craft: "둠벙", how: "밭 곁에 돌괭이로 둠벙(작은 웅덩이)을 파자. 빗물이 고였다가 가물면 밭에 물을 대 준다. 물이 고여 며칠 지나면 개구리가 깃들어 벌레를 잡는다", done: (me) => (me.dbgBuilt || 0) > 0 || myStructs().some((st) => st[1] === "둠벙") },
  { ch: 623, id: "eunfish", late: true, event: true, season: ["여름"], when: () => !!(S.me && S.me.eun && S.me.eun[5] > 0 && !((S.me.eunCaught || 0) > 0)), icon: "은어", text: "은어", how: "마을 위쪽 자갈 여울에 수박 향 나는 은어 떼가 올라왔다. 맨손으로 한 마리 잡아 씨은어로 삼고, 그 놈을 줄에 매어 풀면 제 자리를 지키는 은어가 들이받다 걸린다 (놀림낚시)", done: (me) => (me.eunCaught || 0) > 0 },
  { ch: 622, id: "maelook", late: true, event: true, when: () => !!(S.me && S.me.mae && !S.me.mae[5] && !((S.me.maeLooks || 0) > 0)), icon: "매화 가지", text: "매화", how: "늦겨울 눈 속에 늙은 매화나무가 꽃을 피웠다. 찾아가 보자(탐매). 꽃을 보면 고향 생각이 가신다. 가지 하나를 꺾어 이웃에게 봄을 보내자", done: (me) => (me.maeLooks || 0) > 0 },
  { ch: 621, id: "drppick", late: true, event: true, season: ["봄"], when: () => !!(S.me && S.me.drp && S.me.drp.some((t) => !t[3]) && !((S.me.drpPicks || 0) > 0)), icon: "두릅", text: "두릅", how: "봄 덤불 가운데 가시 돋친 두릅나무 가지 끝에 새순이 솟았다. 첫순을 따서 데쳐 먹으면 봄 나른함이 가신다. 털장갑이 없으면 가시 조심", done: (me) => (me.drpPicks || 0) > 0 },
  { ch: 620, id: "mnrcut", late: true, event: true, when: () => !!(S.me && S.me.mnr && S.me.mnr[4] && !S.me.mnr[5] && !((S.me.mnrCuts || 0) > 0) && ["돌날", "돌도끼", "구리 도끼", "쇠도끼"].some((b) => S.me.inv[b])), icon: "미나리", text: "미나리꽝", how: "강가 얕은 물에 미나리가 무성하다. 날붙이로 베어 오자. 봄 미나리는 연하고, 먹으면 황사 먼지에 목이 덜 칼칼하다. 맨발이면 거머리 조심", done: (me) => (me.mnrCuts || 0) > 0 },
  { ch: 619, id: "knmstart", late: true, event: true, when: () => !!(S.me && (S.me.inv["시루"] || 0) > 0 && ((S.me.inv["콩"] || 0) >= 3 || S.me.knm) && !((S.me.knmGrown || 0) > 0)), icon: "콩나물", text: "콩나물", how: "시루에 콩을 앉히고 하루 두 번 물을 주자. 사흘이면 노란 콩나물이 시루 가득 큰다. 물을 이틀 못 주면 말라 버린다. 콩나물국은 해장국이고 고뿔에도 좋다", done: (me) => (me.knmGrown || 0) > 0 },
  { ch: 618, id: "dambuild", late: true, event: true, when: () => !!(S.me && (S.me.inv["돌"] || 0) >= 6 && !((S.me.damBuilt || 0) > 0) && !myStructs().some((st) => st[1] === "돌담")), icon: "돌담", text: "돌담", craft: "돌담", how: "돌 6개로 집 곁에 돌담을 쌓자. 돌이 생길 때마다 얹으면 높아지고, 이웃도 지나가다 하나씩 얹어 준다. 다 쌓으면 겨울바람이 덜 든다", done: (me) => (me.damBuilt || 0) > 0 || myStructs().some((st) => st[1] === "돌담") },
  { ch: 617, id: "gootake", late: true, event: true, season: ["봄"], when: () => !!(S.me && S.me.goo && S.me.goo.nest && S.me.goo.nest[2] && !((S.me.gooHatched || 0) > 0) && !(S.me.goo.egg)), icon: "개리 알", text: "거위", how: "봄 강가 갈대 둑에 개리(들거위)가 둥지를 틀었다. 알을 하나 꺼내 닭장 암탉에게 품게 하면 거위가 깬다. 거위가 사는 닭장엔 여우도 족제비도 못 든다", done: (me) => !!(me.goo && me.goo.egg) || (me.gooHatched || 0) > 0 },
  { ch: 616, id: "pilmake", late: true, event: true, when: () => !!(S.me && !S.me.pil && !((S.me.pilMade || 0) > 0) && ((S.me.inv || {})["메밀"] || 0) >= 4 && ((S.me.inv || {})["삼베"] || 0) >= 1), craft: "메밀 베개", icon: "메밀 베개", text: "메밀 베개", how: "메밀 껍질을 삼베 자루에 채워 베개를 만들자. 베고 자면 잠이 깊고 여름밤엔 시원하다. 납작해지면 메밀로 속을 간다", done: (me) => (me.pilMade || 0) > 0 },
  { ch: 615, id: "pchlook", late: true, event: true, season: ["봄"], when: () => !!(S.me && S.me.pch && S.me.pch.some((t) => t[3] & 1) && !((S.me.pchLooks || 0) > 0)), icon: "복숭아", text: "복숭아나무", how: "봄 숲에 연분홍 복사꽃이 핀 나무가 있다. 꽃구경하고, 여름엔 복숭아를 따자. 복숭아 가지를 지니면 도깨비불에 홀리지 않는다", done: (me) => (me.pchLooks || 0) > 0 },
  { ch: 614, id: "slkput", late: true, event: true, when: () => !!(S.me && S.me.slk && S.me.slk.can && !((S.me.slkPuts || 0) > 0)), icon: "소금", text: "소금 바위", how: "사슴은 짠 것을 좋아한다. 바깥 너럭바위에 소금을 놓아 두면 해 질 녘 사슴이 핥으러 온다. 멀찍이 숨죽이고 구경하거나, 활을 겨누자", done: (me) => (me.slkPuts || 0) > 0 },
  { ch: 613, id: "eolfind", late: true, event: true, when: () => !!(S.me && S.me.eol && (!S.me.eol[2] || S.me.eol[6]) && !((S.me.eolRests || 0) > 0) && S.me.eol[5]), icon: "얼음덩이", text: "얼음골", how: "마을 곁 너덜 들머리 돌 틈에서 바람이 나온다. 여름엔 얼음이 얼 만큼 차고, 겨울엔 훈훈하다. 불볕더위·칼바람 날 피할 자리", done: (me) => (me.eolRests || 0) > 0 },
  { ch: 612, id: "chgplay", late: true, event: true, when: () => !!(S.me && S.me.chg && S.me.chg[0] && S.me.chg[3] > 0 && !((S.me.chgN || 0) > 0)), icon: "칠교판", text: "칠교", how: "칠교판 일곱 조각으로 집·배·고양이… 열두 가지 그림을 맞춰 보자. 비 오는 날 지붕 밑에서 하면 차분해서 잘 되고, 이웃이 곁에 있으면 같이 머리를 맞댄다", done: (me) => (me.chgN || 0) > 0 },
  { ch: 611, id: "nabsee", late: true, event: true, when: () => !!(S.me && S.me.nab && S.me.nab.c < 0 && S.me.nab.near && !((S.me.nabSeen || 0) > 0)), icon: "꽃", text: "나비", how: "봄 풀밭에 나비가 팔랑인다. 올봄 처음 본 나비로 한 해를 점친다: 노랑나비면 운이 좋고, 흰나비면 근심, 호랑나비면 기운. 꽃밭을 밭 곁에 가꾸면 나비가 꽃가루를 옮겨 준다", done: (me) => (me.nabSeen || 0) > 0 },
  { ch: 610, id: "dewgather", late: true, event: true, when: () => !!(S.me && S.me.dew && !S.me.dew[2] && S.me.dew[4] != null && (S.me.inv || {})["토기"] && !((S.me.dewGathers || 0) > 0)), icon: "토기", text: "이슬", how: "맑게 갠 날 동틀 녘, 풀밭마다 이슬이 반짝인다. 빈 토기에 털어 모으면 맑은 이슬물. 풀밭을 오래 헤치면 바짓가랑이가 젖으니 조심", done: (me) => (me.dewGathers || 0) > 0 },
  { ch: 609, id: "jatknock", late: true, event: true, when: () => !!(S.me && S.me.jat && (S.me.inv || {})["장대"] && !((S.me.jatCones || 0) > 0)), icon: "솔방울", text: "잣", how: "가을 잣나무 우듬지에 잣송이가 달렸다. 청설모가 날마다 따 가니 서두르자. 장대로 털어 송이를 까면 고소한 잣", done: (me) => (me.jatCones || 0) > 0 },
  { ch: 608, id: "ngrwait", late: true, event: true, when: () => !!(S.me && S.me.ngr && !((S.me.ngrFooled || 0) > 0)), icon: "가죽", text: "너구리", how: "밤에 너구리가 나왔다. 다가가면 벌렁 뒤집혀 죽은 척한다. 꼼짝 말고 기다려 보자. 집어 들면 문다", done: (me) => (me.ngrFooled || 0) > 0 },
  { ch: 607, id: "dmbhang", late: true, event: true, when: () => !!(S.me && (S.me.dmbRaids || 0) > 0 && !((S.me.dmbHung || 0) > 0) && (S.me.inv || {})["밧줄"] && myStructs().some((st) => st[1] === "벌통" && (st[5] || {})["벌"] && !(st[5] || {})["매달림"])), icon: "꿀", text: "담비", how: "밤마다 담비가 벌통 꿀을 핥아 간다. 밧줄로 벌통을 나무에 높이 매달자. 개를 곁에 두거나 가시 울타리를 쳐도 안 온다", done: (me) => (me.dmbHung || 0) > 0 },
  { ch: 606, id: "kkofind", late: true, event: true, when: () => !!(S.me && S.me.kko && !S.me.kko[2] && !((S.me.kkoFinds || 0) > 0)), icon: "깃털", text: "꾀꼬리", how: "여름 아침 숲에서 꾀꼬리가 운다. 소리는 들리는데 잎에 숨어 안 보인다. 소리 나는 쪽으로 따라가 찾아보자. 가끔 옆 나무로 옮겨 앉는다", done: (me) => (me.kkoFinds || 0) > 0 },
  { ch: 605, id: "sygwatch", late: true, event: true, when: () => !!(S.me && S.me.syg && S.me.syg[2] && !S.me.syg[4] && !((S.me.sygWatches || 0) > 0)), icon: "가죽", text: "산양", how: "산마루 벼랑 바위턱에 산양이 나왔다. 너무 다가가면 벼랑을 타고 달아나니 멀찍이서 지켜보자. 봄엔 벼랑 밑 덤불에 산양 털이 걸린다 (넷이면 털목도리)", done: (me) => (me.sygWatches || 0) > 0 },
  { ch: 604, id: "herwatch", late: true, event: true, when: () => !!(S.me && S.me.her && S.me.her[2] && !S.me.her[5] && (S.clock || {}).dark !== true && !((S.me.herWatches || 0) > 0)), icon: "물고기", text: "왜가리", how: "마을 숲 우듬지에 왜가리가 둥지를 틀었다. 왜가리가 깃들면 풍년이 든다. 그 숲 나무는 베지 말자", done: (me) => (me.herWatches || 0) > 0 },
  { ch: 603, id: "batwatch", late: true, event: true, when: () => !!(S.me && S.me.bat && S.me.bat[1] && !S.me.bat[2] && S.me.bat[0].some((c) => c[2]) && !((S.me.batWatches || 0) > 0)), icon: "횃불", text: "박쥐", how: "해 질 녘 굴 어귀에서 박쥐 떼가 쏟아져 나온다. 박쥐가 밤마다 모기를 잡아 준다. 여름에 횃불 들고 굴을 뒤지면 박쥐가 놀라 떠난다", done: (me) => (me.batWatches || 0) > 0 },
  { ch: 602, id: "drnlook", late: true, event: true, when: () => !!(S.me && S.me.drn && S.me.drn[2] === 0 && S.me.drn[3] > 0 && !S.me.drn[5] && !((S.me.drnLooks || 0) > 0)), icon: "물고기", text: "도롱뇽", how: "강 둑 위쪽 샘물 웅덩이. 도롱뇽은 아주 맑은 물에만 알을 낳는다. 돌을 살그머니 들춰 보자. 알을 두면 여름에 새끼가 깬다", done: (me) => (me.drnLooks || 0) > 0 },
  { ch: 601, id: "sskread", late: true, event: true, when: () => !!(S.me && (S.me.inv || {})["쪽지"] && !((S.me.sskRead || 0) > 0)), icon: "쪽지", text: "쪽지", how: "글을 깨친 이웃이 머리맡에 쪽지를 남겼다. 읽어 보자", done: (me) => (me.sskRead || 0) > 0 },
  { ch: 600, id: "seoteach", late: true, event: true, when: () => !!(S.me && S.me.seo && S.me.seo.can.length && !((S.me.seoTaught || 0) > 0)), icon: "__hand", text: "글방", how: "모닥불 가에 친한 이웃이 앉았다. 꼬챙이로 땅바닥에 한글을 써 가르쳐 주자. 다섯 번 배우면 제 이름을 쓴다. 자작나무 껍질에 적어 주면 두 배로 빨리 배운다", done: (me) => (me.seoTaught || 0) > 0 },
  { ch: 599, id: "ntrclimb", late: true, event: true, when: () => !!(S.me && S.me.ntr && S.me.ntr[0] && !((S.me.ntrClimbs || 0) > 0) && S.me.ntr[1] >= 50 && (S.me.hp || 100) > 40), icon: "__tree", text: "나무 타기", how: "가지 많은 큰 나무에 올라 보자. 우듬지에서 숲 너머가 지도에 그려지고 맹수가 어디 있는지 보인다. 미끄러지면 엉덩방아", done: (me) => (me.ntrClimbs || 0) > 0 },
  { ch: 598, id: "rimlook", late: true, event: true, when: () => !!(S.me && S.me.rim && !((S.me.rimLooks || 0) > 0)), icon: "__tree", text: "상고대", how: "몹시 추운 겨울 아침, 가지마다 하얀 얼음꽃이 피었다. 해가 오르면 녹는다. 나무 곁에서 올려다보자", done: (me) => (me.rimLooks || 0) > 0 },
  { ch: 597, id: "gjjlift", late: true, event: true, when: () => !!(S.me && S.me.gjj && S.me.gjj[0] > 0 && !((S.me.gjjCaught || 0) > 0)), icon: "가재", text: "가재잡기", how: "여름 강가 얕은 물이다. 돌을 살그머니 들추면 밑에 가재가 숨어 있다. 집게에 물리지 않게 등딱지를 잡자. 불에 구우면 가재 구이", done: (me) => (me.gjjCaught || 0) > 0 },
  { ch: 596, id: "schtake", late: true, event: true, when: () => !!(S.me && S.me.sch && S.me.sch[2] && !((S.me.schTakes || 0) > 0) && S.me.inv["밧줄"] && (S.me.hp || 100) > 50 && (!S.me.sch[3] || S.me.sch[4])), icon: "석청", text: "석청", how: "남쪽 벼랑 바위틈에 석청 벌집이 매달려 있다. 밧줄을 걸고 매달려 따자. 횃불 연기를 피우면 벌이 얌전하다. 실패하면 쏘이거나 미끄러진다", done: (me) => (me.schTakes || 0) > 0 },
  { ch: 595, id: "bchpeel", late: true, event: true, when: () => !!(S.me && S.me.bch && !((S.me.bchPeels || 0) > 0) && S.me.inv["돌날"]), icon: "자작나무 껍질", text: "자작나무 숲", how: "하얀 자작나무 숲이다. 돌날로 겉껍질을 벗기면 젖어도 타는 불쏘시개가 된다. 비 오는 날 불씨를 살린다", done: (me) => (me.bchPeels || 0) > 0 },
  { ch: 594, id: "sgipeel", late: true, event: true, when: () => !!(S.me && S.me.sgi && S.me.sgi[0] > 0 && !((S.me.sgiPeels || 0) > 0) && (S.me.inv["돌날"] || S.me.inv["돌도끼"])), icon: "송기", text: "송기떡", how: "봄 소나무에 물이 올랐다. 겉껍질을 벗기면 하얀 속껍질 송기가 나온다. 가루와 쪄서 송기떡을 빚으면 배고픈 봄을 든든히 넘긴다. 한 그루는 한 해에 한 번만", done: (me) => (me.sgiPeels || 0) > 0 },
  { ch: 593, id: "eokwalk", late: true, event: true, when: () => !!(S.me && S.me.eok && S.me.eok[2] === 2 && !((S.me.eokWalks || 0) > 0)), icon: "억새", text: "억새밭", how: "가을이다. 들판 언덕 억새밭이 은빛으로 피었다. 거닐며 바람 소리를 듣자. 돌날이나 낫으로 억새를 베어 엮으면 오래가는 억새 지붕이 된다", done: (me) => (me.eokWalks || 0) > 0 },
  { ch: 592, id: "ksfwatch", late: true, event: true, when: () => !!(S.me && S.me.ksf && S.me.ksf[6] && !S.me.ksf[4] && !((S.me.ksfWatches || 0) > 0)), icon: "물고기", text: "물총새", how: "강가 가지 끝에 물총새가 앉아 있다. 너무 다가가면 날아가니 몇 걸음 떨어져 지켜보자. 물총새가 물에 꽂히는 여울에 물고기가 몰려 있다", done: (me) => (me.ksfWatches || 0) > 0 },
  { ch: 591, id: "osrsmoke", late: true, event: true, when: () => !!(S.me && S.me.osr && !((S.me.osrCatches || 0) > 0) && (S.me.osr.out != null || S.me.osr.can || ((S.me.inv || {})["마른풀"] || 0) >= 2 && S.me.osr.dens.some((d) => d[2] && d[3] !== S.me.osr.near))), icon: "오소리 기름", text: "오소리", how: "숲 비탈에 오소리 굴이 있다. 봄·가을에 굴 어귀에 마른풀로 연기를 피우면 오소리가 뛰쳐나온다. 돌창이나 활로 잡자. 기름은 덴 데 약이다", done: (me) => (me.osrCatches || 0) > 0 },
  { ch: 590, id: "brncare", late: true, event: true, when: () => !!(S.me && S.me.brn && !(S.me.brnCare > 0) && (S.me.brn[1] || S.me.brn[2] || S.me.brn[0] > 60)), icon: "꿀", text: "화상", how: "불에 데었다. 덴 데는 바로 찬물에 식혀야 빨리 낫고 흉이 안 진다. 꿀을 바르면 바로 아문다", done: (me) => (me.brnCare || 0) > 0 },
  { ch: 589, id: "hmndo", late: true, event: true, when: () => !!(S.me && S.me.hmn && !(S.me.hmnN > 0) && S.me.hmn.who.some((h) => h[2] >= 50 && !h[3])), icon: "__fire", text: "흉내", how: "불가에서 이웃 흉내를 내 보자. 잘 아는 사람일수록 똑같이 흉내 낸다. 당사자가 곁에 있으면 조심 — 아직 친하지 않으면 기분 상한다", done: (me) => (me.hmnN || 0) > 0 },
  { ch: 588, id: "plmread", late: true, event: true, when: () => !!(S.me && S.me.plm && !(S.me.plmReads > 0)), icon: "__fire", text: "손금", how: "불가에서 이웃 손금을 봐 주자. 사실은 그 사람을 얼마나 아느냐다 — 좋아하는 것·생일을 알아 두면 '용하다!' 소리를 듣는다", done: (me) => (me.plmReads || 0) > 0 },
  { ch: 587, id: "mchtake", late: true, event: true, when: () => !!(S.me && S.me.mch), icon: "메추리알", text: "메추라기", how: "풀숲에서 메추라기 둥지를 찾았다. 알을 다 주울까, 어미 몫으로 둘은 남길까? 남겨 두면 이 들에 메추라기가 더 깃든다", done: (me) => (me.mchTakes || 0) > 0 },
  { ch: 586, id: "druhide", late: true, event: true, when: () => !!(S.me && S.me.dru && S.me.dru[2] && !S.me.dru[5] && (S.me.dru[3] || S.me.dru[4] >= 0 || !(S.me.druWatches > 0)) && !(S.world && S.world.dark > 0.4)), icon: "마른풀", text: "두루미", how: "겨울 강가에 두루미 떼가 내려왔다. 너무 다가가면 날아가 버린다. 조금 떨어져 엎드려 꼼짝 말고 기다리면 춤을 춘다", done: (me) => (me.druWatches || 0) > 0 },
  { ch: 585, id: "sdgfollow", late: true, event: true, when: () => !!(S.me && S.me.sdg && !(S.me.sdgDigs > 0)), icon: "거름", text: "쇠똥구리", how: "쇠똥구리가 똥 경단을 굴려 간다. 멀어지지 않게 졸졸 따라가 굴을 찾고, 굴을 파면 밭에 줄 거름이 나온다", done: (me) => (me.sdgDigs || 0) > 0 },
  { ch: 584, id: "onbcross", late: true, event: true, when: () => !!(S.me && S.me.onb && !S.me.onb[5] && !(S.world && S.world.dark > 0.45)), icon: "나뭇가지", text: "외나무다리", how: "폭포 아래 좁은 목에 통나무가 걸쳐 있다. 두 팔 벌리고 건너 보자. 짐이 무겁거나 비가 오면 미끄러지기 쉽다", done: (me) => (me.onb && me.onb[5] > 0) },
  { ch: 583, id: "bjrlook", late: true, event: true, when: () => !!(S.me && S.me.bjr && (S.me.bjr.look || S.me.bjr.name) && (S.me.bjrN || 0) < 2), icon: "__fire", text: "별자리", how: "맑은 밤엔 지붕 밖에서 하늘을 올려다보자. 밤마다 별자리를 하나씩 찾는다. 셋을 알면 이웃 이름을 별에 붙여 줄 수 있다", done: (me) => (me.bjrN || 0) >= 2 },
  { ch: 582, id: "ybwatch", late: true, event: true, when: () => !!(S.me && S.me.yb && S.me.yb[2]), icon: "열매", text: "여우비", how: "해가 쨍한데 비가 온다. 여우가 시집가는 날이다! 줄지어 가는 여우 행렬을 살금살금 다가가 구경하자", done: (me) => (me.ybWatches || 0) > 0 },
  { ch: 581, id: "cldlook", late: true, event: true, when: () => !!(S.me && S.me.cld && !(S.me.cldLooks > 0)), icon: "마른풀", text: "구름 구경", how: "하늘에 뭉게구름이 떴다. 무엇처럼 보이는지 골라 보자. 이웃과 나란히 보면 같은 걸 봤는지 맞춰 볼 수 있다", done: (me) => (me.cldLooks || 0) > 0 },
  { ch: 580, id: "hdbpush", late: true, event: true, when: () => !!(S.me && S.me.hdb && (S.me.hdb[2] || !S.me.hdb[3]) && !(S.world && S.world.dark > 0.45)), icon: "돌", text: "흔들바위", how: "너럭바위 위 둥근 바위를 밀어 보자. 이웃과 다 같이 밀어도 똑같이 흔들린다. 일곱 날 밀면 소원이 이루어진다", done: (me) => (me.hdb && me.hdb[3] > 0) },
  { ch: 579, id: "mrscross", late: true, event: true, when: () => !!(S.me && S.me.mrs && S.me.mrs[4] && (S.me.mrs[5] || !S.me.mrs[7]) && !(S.world && S.world.dark > 0.45)), icon: "조가비", text: "모래섬", how: "비가 그치고 물이 빠지면 강 한가운데 모래섬이 드러난다. 건너가 보자. 여름엔 모래 속에 자라알이 있다", done: (me) => (me.mrsCrosses || 0) > 0 },
  { ch: 578, id: "cmtwatch", late: true, event: true, when: () => !!(S.me && S.me.cmt && (S.me.cmt.watch || (S.me.cmt.calm && S.me.cmt.calm[4]))), icon: "__fire", text: "살별", how: "밤하늘에 꼬리 긴 살별이 떴다. 올려다보자. 겁먹은 이웃이 있으면 곁에 가서 다독여 주자", done: (me) => (me.cmtWatches || 0) > 0 },
  { ch: 577, id: "hwsdig", late: true, event: true, when: () => !!(S.me && S.me.hws && ((S.me.hws.tool && S.me.hws.left > 0 && !(S.me.hwsFound > 0) && !(S.world && S.world.dark > 0.45)) || (S.me.hws.show && S.me.hws.show[4]))), icon: "돌괭이", text: "화석", how: "바위 언덕을 돌괭이로 쪼개면 돌 속에 옛 생물이 새겨진 화석이 나온다. 비 온 뒤가 잘 나온다. 여섯 갈래를 다 모아 보자", done: (me) => (me.hwsFound || 0) > 0 },
  { ch: 576, id: "smrclimb", late: true, event: true, when: () => !!(S.me && S.me.smr && (S.me.smr[2] || !(S.me.smrClimbs > 0))), icon: "__fire", text: "산마루", how: "골짜기 동쪽 끝 바윗길로 산마루에 오르자. 골짜기가 한눈에 보이고 지도가 그려진다. 동틀 녘이면 해돋이를 본다", done: (me) => (me.smrClimbs || 0) > 0 },
  { ch: 575, id: "dsnrest", late: true, event: true, when: () => !!(S.me && S.me.dsn && (S.me.dsn[4] || (S.me.dsn[5] && S.me.dsn[6]) || (!S.me.dsn[3] && !((S.me.dsnRests || 0) + (S.me.dsnOffers || 0))))), icon: "__fire", text: "당산나무", how: "마을 들머리 느티나무 그늘에서 쉬자. 이웃과 앉으면 수다가 늘어진다. 봄엔 떡 하나 올리고 당산제를 지내자", done: (me) => (me.dsnRests || 0) > 0 || (me.dsnOffers || 0) > 0 },
  { ch: 574, id: "pftrain", late: true, event: true, when: () => !!(S.me && S.me.pf && (S.me.pf[3] || S.me.pf[4] || !((S.me.pfN || 0) + (S.me.pfCaves || 0)))), icon: "__fire", text: "폭포", how: "강 위쪽 폭포 밑에서 찬 물줄기를 맞으면 몸이 단련되어 밤 추위를 덜 탄다. 물줄기 뒤엔 굴이 숨어 있다", done: (me) => (me.pfN || 0) > 0 || (me.pfCaves || 0) > 0 },
  { ch: 573, id: "jkdlisten", late: true, event: true, when: () => !!(S.me && S.me.jkd && S.me.jkd.length), icon: "__fire", text: "잠꼬대", how: "깊은 밤 불가에서 꾸벅이는 이웃 곁에 살금살금 가서 귀를 기울여 보자. 좋아하는 것이나 생일을 중얼거린다", done: (me) => (me.jkdHeard || 0) > 0 },
  { ch: 572, id: "nbdwish", late: true, event: true, when: () => !!(S.me && S.me.nbd && (S.me.nbd.today.length || (S.me.nbd.ask && !(S.me.nbdAsked > 0)))), icon: "__feast", text: "이웃 생일", how: "이웃에게 생일을 물어 두자. 생일날 곁에 가서 축하하고 먹을 걸 하나 쥐여 주면 무척 기뻐한다", done: (me) => (me.nbdWished || 0) > 0 },
  { ch: 571, id: "kjgmark", late: true, event: true, when: () => !!(S.me && S.me.kjg && S.me.kjg[3]), icon: "흙집", text: "키 재기", how: "아이를 집 기둥에 세우고 머리 위에 금을 긋자. 철마다 재면 얼마나 컸는지 보인다", done: (me) => !!(me.kjg && me.kjg[5] > 0 && !me.kjg[3]) },
  { ch: 570, id: "cmwteach", late: true, event: true, when: () => !!(S.me && S.me.cmw && !S.me.cmw[2] && S.me.cmw[1]), icon: "__chat", text: "첫말", how: "걸음마를 뗀 아이에게 하루 한 번 말을 가르치자. 많이 가르친 말일수록 첫말이 될 가능성이 크다", done: (me) => !!(me.cmw && me.cmw[2]) },
  { ch: 569, id: "flewash", late: true, event: true, when: () => !!(S.me && S.me.fle), icon: "__dog", text: "개벼룩", how: "개가 벼룩 때문에 벅벅 긁느라 제구실을 못 한다. 강가에서 씻기거나 쑥으로 털을 문질러 주자", done: (me) => !me.fle && (me.fleDone || 0) > 0 },
  { ch: 568, id: "bngplay", late: true, event: true, when: () => !!(S.me && S.me.bng && !(S.me.bngPlays > 0)), icon: "방아깨비", text: "방아깨비", how: "여름·가을 낮 풀숲에서 방아깨비를 잡아 뒷다리를 쥐고 들어 보자. 꾸벅꾸벅 방아를 찧는다. 이웃 곁에서 하면 같이 웃는다", done: (me) => (me.bngPlays || 0) > 0 },
  { ch: 567, id: "bucplant", late: true, event: true, when: () => !!(S.me && S.me.buc && S.me.buc.some((b) => b[4] || b[5]) && !(S.me.bucCuts > 0)), icon: "부추", text: "부추", how: "부추 뿌리를 밭 가장자리에 심자. 베어도 며칠이면 또 자란다", done: (me) => (me.bucCuts || 0) > 0 },
  { ch: 566, id: "jtusoothe", late: true, event: true, when: () => !!(S.me && S.me.jtu), icon: "__heart", text: "질투", how: "가까운 이웃이 샘이 나 토라졌다. 곁에 가서 달래 주자. 좋아하는 먹을거리가 제일 잘 통한다", done: (me) => !me.jtu },
  { ch: 565, id: "gsdfree", late: true, event: true, when: () => !!(S.me && S.me.gsd && (S.me.gsd.free || (S.me.gsd.find && S.me.gsd.own)) && !(S.me.gsdFreed > 0)), icon: "고슴도치", text: "고슴도치", how: "밤 덤불 밑에서 바스락거리는 고슴도치를 찾아 내 밭에 놓아주자. 밤마다 메뚜기를 잡아먹는다", done: (me) => (me.gsdFreed || 0) > 0 },
  { ch: 564, id: "pulblow", late: true, event: true, when: () => !!(S.me && S.me.pul && !(S.me.pulGood > 0)), icon: "__music", text: "풀피리", how: "풀잎 하나 뜯어 입술에 대고 불어 보자. 처음엔 바람 소리뿐이지만 자꾸 불면 소리가 난다. 멀리 있는 이웃이 답하면 어디 있는지 안다", done: (me) => (me.pulGood || 0) > 0 },
  { ch: 563, id: "gwdtell", late: true, event: true, when: () => !!(S.me && S.me.gwd && !(S.me.gwdTold > 0)), icon: "__fire", text: "무서운 이야기", how: "밤 불가에 둘러앉았다. 무서운 이야기를 하자. 겁 많은 이웃이 있으면 살살, 담 센 이웃만 있으면 세게", done: (me) => (me.gwdTold || 0) > 0 },
  { ch: 562, id: "mwieat", late: true, event: true, when: () => !!(S.me && S.me.inv && S.me.inv["머위"] && !(S.me.mwiAte > 0)), icon: "머위", text: "머위", how: "쌉싸름한 머위를 먹으면 입맛이 돌아 다음 끼니가 더 든든하고, 체한 속도 뚫린다", done: (me) => (me.mwiAte || 0) > 0 },
  { ch: 561, id: "anmask", late: true, event: true, when: () => !!(S.me && S.me.anm && S.me.anm.ask && !(S.me.anmN > 0)), icon: "__hand", text: "어깨 주무르기", how: "어깨가 뻐근하다. 정든 이웃에게 주물러 달라고 하자. 받았으면 며칠 안에 꼭 갚자", done: (me) => (me.anmN || 0) > 0 },
  { ch: 560, id: "iskglean", late: true, event: true, when: () => !!(S.me && S.me.isk && !(S.me.iskN > 0)), icon: "__hand", text: "이삭줍기", how: "이웃이 거두고 난 밭에 흘린 이삭이 있다. 주워도 된다. 배고파 보이면 주인이 한 줌 더 얹어 준다", done: (me) => (me.iskN || 0) > 0 },
  { ch: 559, id: "hcutcut", late: true, event: true, when: () => !!(S.me && S.me.hcut && S.me.hcut[1] > 0 && (S.me.hcut[2] || S.me.hcut[3]) && !(S.me.hcutN > 0)), icon: "__hand", text: "머리 깎기", how: "머리가 덥수룩하다. 여름엔 더 덥다. 정든 이웃에게 맡기거나 돌날로 혼자 깎자", done: (me) => (me.hcutN || 0) > 0 },
  { ch: 558, id: "nmscarve", late: true, event: true, when: () => !!(S.me && S.me.nms && S.me.nms.mate && !(S.me.nmsN > 0)), icon: "__hand", text: "나무에 새긴 이름", how: "정든 이웃과 나무에 나란히 이름을 새기자 (돌날). 지나다 쓰다듬으면 마음이 따뜻해진다", done: (me) => (me.nmsN || 0) > 0 },
  { ch: 557, id: "mslvisit", late: true, event: true, when: () => !!(S.me && S.me.msl && !(S.me.mslN > 0)), icon: "__fire", text: "밤마실", how: "해 질 녘엔 이웃에게 마실 가서 오늘 있었던 일을 나누자. 불가에 둘러앉으면 더 좋다", done: (me) => (me.mslN || 0) > 0 },
  { ch: 556, id: "snlrace", late: true, event: true, when: () => !!(S.me && S.me.snl && (S.me.snl.race || S.me.snl.find || (S.me.snl.have && S.me.snl.rival)) && !(S.me.snlRaces > 0 && !S.me.snl.race)), icon: "__hand", text: "달팽이 경주", how: "비 온 뒤 풀숲에서 달팽이를 찾아 이웃 달팽이와 넓적돌 위에서 겨루자. 멈추면 이슬을 털어 깨운다", done: (me) => (me.snlRaces || 0) > 0 && !(me.snl && me.snl.race) },
  { ch: 555, id: "eavlisten", late: true, event: true, when: () => !!(S.me && S.me.eav && !(S.me.eavHeard > 0)), icon: "__hand", text: "엿듣기", how: "이웃 둘이 수다를 떤다. 나무 뒤나 집 안에 숨어 귀를 기울이면 나를 어떻게 보는지, 무엇을 갖고 싶은지 들린다", done: (me) => (me.eavHeard || 0) > 0 },
  { ch: 554, id: "gtrcatch", late: true, event: true, when: () => !!(S.me && S.me.gtr && (S.me.gtr[0] || S.me.gtr[2]) && !((S.me.gtrFound || 0) > 0 && (S.me.gtrCounts || 0) > 0)), icon: "__moon", text: "귀뚜라미", how: "가을밤 풀숲에서 귀뚜라미를 잡아 머리맡에 두자. 15초 울음 수에 8을 더하면 밤 기온이다", done: (me) => (me.gtrFound || 0) > 0 && (me.gtrCounts || 0) > 0 },
  { ch: 553, id: "btlfight", late: true, event: true, when: () => !!(S.me && S.me.btl && (S.me.btl.search || (S.me.btl.bugs.length && S.me.btl.rival)) && !(S.me.btlFights > 0)), icon: "__hand", text: "사슴벌레", how: "여름밤 나무 틈에서 사슴벌레를 잡자. 열매를 먹여 기르고 이웃 벌레와 씨름을 붙인다", done: (me) => (me.btlFights || 0) > 0 },
  { ch: 552, id: "lstreturn", late: true, event: true, when: () => !!(S.me && S.me.lst && !(S.me.lstReturned > 0)), icon: "__hand", text: "분실물", how: "풀숲에 뭔가 반짝인다. 주워서 이름 수놓인 주인을 찾아 돌려주자", done: (me) => (me.lstReturned || 0) > 0 },
  { ch: 551, id: "dgkscratch", late: true, event: true, when: () => !!(S.me && S.me.dgk && !(S.me.dgkDone > 0)), icon: "효자손", text: "등 긁기", how: "등 한가운데가 근질근질. 손이 안 닿으면 이웃에게 부탁하거나 나무에 비비자. 대나무로 효자손을 만들면 언제든 시원하다", done: (me) => (me.dgkDone || 0) > 0 },
  { ch: 550, id: "liftell", late: true, event: true, when: () => !!(S.me && S.me.lif && S.me.lif[0] && !(S.me.lif[2] > 0)), icon: "__hand", text: "살아온 이야기", how: "불가에 앉아 지금까지 살아온 날들을 돌아보자. 곁의 이웃도 귀를 기울인다", done: (me) => !!(me.lif && me.lif[2] > 0) },
  { ch: 549, id: "srgout", late: true, event: true, when: () => !!(S.me && S.me.srg && S.me.srg.d > 0), icon: "__hand", text: "수렁", how: "진흙 수렁에 빠졌다. 허우적대면 더 빠진다. 몸을 눕혀 천천히 기어 나가자. 한 번 빠진 수렁은 말뚝으로 기억해 둔다", done: (me) => (me.srgOut || 0) > 0 },
  { ch: 548, id: "bgwlet", late: true, event: true, when: () => !!(S.me && S.me.bgw && S.me.bgw[0] >= ((S.balance || {})["bgw.hold"] ?? 60) && !(S.me.bgwSecret > 0)), icon: "__hand", text: "방귀", how: "뱃속이 부글부글. 사람 없는 데로 가서 몰래 뀌자. 참다 터지면 다들 웃는다", done: (me) => (me.bgwSecret || 0) > 0 },
  { ch: 547, id: "ykjexpose", late: true, event: true, when: () => !!(S.me && S.me.ykj && (S.me.ykj.knows || S.me.ykj.nose)), icon: "__hand", text: "약장수", how: "만병통치약이라니 수상하다. 냄새를 맡아 보고, 가짜면 사람들 앞에서 밝히자. 속아 산 이웃이 배탈 나기 전에", done: (me) => (me.ykjExposed || 0) > 0 },
  { ch: 546, id: "drlcure", late: true, event: true, when: () => !!(S.me && S.me.drl && !(S.me.drlTried > 0)), icon: "__hand", text: "다래끼 고치기", how: "눈에 다래끼가 났다. 불 곁에서 따뜻하게 찜질하거나, 옛날처럼 속눈썹을 돌에 얹어 길가에 두자. 손은 자주 씻자", done: (me) => (me.drlTried || 0) > 0 },
  { ch: 545, id: "giltell", late: true, event: true, when: () => !!(S.me && S.me.gil), icon: "__hand", text: "길 안내", how: "이웃이 길을 묻는다. 지도를 보고 어느 쪽인지 일러 주자. 엉뚱하게 일러 주면 헤매다 돌아와 서운해한다", done: (me) => (me.gilRight || 0) > 0 },
  { ch: 544, id: "sggplay", late: true, event: true, when: () => !!(S.me && (S.me.sgg || (S.me.sggCan && !(S.me.sggWins > 0)))), icon: "__hand", text: "스무고개", how: "이웃이 속으로 하나를 정한다. 예/아니오로 물어 좁혀 가자. 반씩 가르는 물음이 좋은 물음이다", done: (me) => (me.sggWins || 0) > 0 },
  { ch: 543, id: "hpgbrag", late: true, event: true, when: () => !!(S.me && S.me.hpg && !(S.me.hpgN > 0)), icon: "__sun", text: "자랑 한마디", how: "이웃에게 내가 해낸 일을 자랑해 보자. 있는 그대로면 믿어 주고, 부풀리면 넘어갈 수도 들킬 수도 있다", done: (me) => (me.hpgN || 0) > 0 },
  { ch: 542, id: "kglside", late: true, event: true, when: () => !!(S.me && S.me.kgl && S.me.kgl[0] > 0 && !S.me.kgl[1]), icon: "__sun", text: "코골이 고치기", how: "밤새 코를 골았나 보다. 옆으로 돌아누워 자면 덜 곤다. 고단하거나 배부르거나 술 마신 밤엔 더 곤다", done: (me) => !!(me.kgl && me.kgl[1]) },
  { ch: 541, id: "chjdo", late: true, event: true, when: () => !!(S.me && S.me.chj && S.me.chj[0] && !(S.me.chjN > 0)), icon: "__sun", text: "아침 체조", how: "동틀 녘에 체조로 몸을 풀자. 고단함이 가시고 곁의 이웃도 따라 한다. 날마다 이으면 몸이 가벼워진다", done: (me) => (me.chjN || 0) > 0 },
  { ch: 540, id: "jwrfix", late: true, event: true, when: () => !!(S.me && S.me.jwr && S.me.jwr[0]), icon: "__warn", text: "다리에 쥐!", how: "헤엄치다 다리에 쥐가 났다. 엄지발가락을 몸 쪽으로 당기자. 곁에 이웃이 있으면 건져 준다. 다음엔 물에 들기 전에 준비 운동을 하자", done: (me) => (me.jwrFixed || 0) > 0 },
  { ch: 539, id: "cnsmeet", late: true, event: true, when: () => !!(S.me && S.me.cns && (S.me.cns[0] === 0 || S.me.cns[3]) && !(S.me.cnsMet > 0)), icon: "__chat", text: "첫눈 약속", how: "가을에 가까운 이웃과 첫눈 오는 날 만나자고 약속하자. 겨울 첫눈이 내리면 그날 안에 꼭 만나야 한다", done: (me) => (me.cnsMet || 0) > 0 },
  { ch: 538, id: "hjnmend", late: true, event: true, when: () => !!(S.me && S.me.hjn && S.me.hjn[0] >= ((S.balance || {})["hjn.torn"] ?? 60) && (S.me.hjn[1] || ((S.me.inv["가죽"] || S.me.inv["실"]) && canCraft("뼈바늘"))) && !(S.me.hjnMends > 0)), icon: "뼈바늘", text: "해진 옷 기우기", how: "일을 하다 보니 가죽옷이 해져 찬바람이 든다. 뼈바늘로 가죽 조각을 덧대거나 실로 꿰매 입자", done: (me) => (me.hjnMends || 0) > 0 },
  { ch: 537, id: "prtdraw", late: true, event: true, when: () => !!(S.me && S.me.prt && !(S.me.prtN > 0)), icon: "한지", text: "얼굴 그려 주기", how: "한지와 숯(먹)으로 이웃 얼굴을 그려 주자. 처음엔 서툴러 웃음거리지만 그릴수록 늘어, 꼭 닮게 그리면 집에 걸어 둔다", done: (me) => (me.prtN || 0) > 0 },
  { ch: 536, id: "snmshare", late: true, event: true, when: () => !!(S.me && S.me.snm && !(S.me.snmGot > 0)), icon: "씨앗", text: "씨앗 나눔", how: "봄·여름에 이웃에게 씨앗을 나눠 주면 제 집 앞에 심어 가꾼다. 며칠 뒤 찾아가면 거둔 것을 몇 곱절로 나눠 준다. 겨울 전에 거두자", done: (me) => (me.snmGot || 0) > 0 },
  { ch: 535, id: "sbrrun", late: true, event: true, when: () => !!(S.me && S.me.sbr && !(S.me.sbrDone > 0)), icon: "__share", text: "심부름하기", how: "이웃에게 심부름 거리를 묻고, 맡긴 보따리를 받을 이에게 전하자. 그날 전하면 삯을 더 받는다. 몰래 풀어 보면 들킨다", done: (me) => (me.sbrDone || 0) > 0 },
  { ch: 534, id: "oesbuy", late: true, event: true, when: () => !!(S.me && S.me.bobu && S.me.oes && !(S.me.oesTrust > 0) && oesPick(S.me)), icon: "조가비", text: "외상 달기와 갚기", how: "조가비가 모자라면 보부상에게 외상으로 살 수 있다. 갚을 날 안에 꼭 갚아야 다음엔 더 믿어 주고, 떼먹으면 이웃이 수군댄다", done: (me) => (me.oesTrust || 0) > 0 },
  { ch: 533, id: "hglbuy", late: true, event: true, when: () => !!(S.me && S.me.bobu && S.me.hgl && hglPick(S.me) && !(S.me.hglWins > 0)), icon: "조가비", text: "보부상과 흥정하기", how: "장날 보부상 물건을 깎아 달라고 해 보자. 너무 깎으면 펄쩍 뛰고, 아슬아슬하면 망설인다. 얼굴을 읽고 값을 올려 부르거나, 되부른 값에 손뼉을 치자. 자꾸 후려치면 토라진다", done: (me) => (me.hglWins || 0) > 0 },
  { ch: 532, id: "sgwsay", late: true, event: true, when: () => !!(S.me && S.me.sgw && !(S.me.sgwForgiven > 0)), icon: "__chat", text: "사과하기", how: "서운해하는 이웃이 있다. 얼굴 보고 사과하자. 좋아하는 걸 함께 건네면 마음이 더 잘 풀리고, 한 번에 안 풀리면 날마다 찾아가자", done: (me) => (me.sgwForgiven || 0) > 0 },
  { ch: 531, id: "jjreat", late: true, event: true, when: () => !!(S.me && S.me.jjr && (S.me.inv["찔레순"] || S.me.inv["찔레 열매"]) && !S.me.jjrAte), icon: "찔레순", text: "찔레 맛보기", how: "덤불에서 찾은 찔레를 먹어 보자. 봄 찔레순은 달큰하고, 가을 열매는 고단한 몸을 풀어 준다. 가시 조심!", done: (me) => !!me.jjrAte },
  { ch: 530, id: "olgrow", late: true, event: true, when: () => !!(S.me && (S.me.olBank || S.me.ol) && !(S.me.olFreed > 0)), icon: "토기", text: "올챙이 키우기", how: "봄 물가에서 빈 토기로 올챙이를 떠 와 하루 한 번 들여다보고, 새끼 개구리가 되면 논이나 물가에 놓아주자", done: (me) => (me.olFreed || 0) > 0 },
  { ch: 529, id: "jeonfry", late: true, event: true, when: () => !!(S.me && S.me.jeon && (S.me.jeon[0] === 2 || (S.me.jeon[1] && S.me.jeon[2] > 0)) && !(S.me.jeon[3] > 0)), icon: "부침개", text: "비 오는 날 부침개", how: "비가 온다. 불가에서 가루와 소로 부침개를 부치고, 냄새 맡고 온 이웃과 나눠 먹자", done: (me) => (me.jeon && me.jeon[3] > 0) },
  { ch: 528, id: "dtmfix", late: true, event: true, when: () => !!(S.me && S.me.dtm && S.me.dtm[4] && !(S.me.dtmMade > 0)), icon: "__chat", text: "말다툼 말리기", how: "이웃 둘이 다퉜다. 둘 다 하소연을 들어 주고, 서로의 속마음을 전해 화해시키자", done: (me) => (me.dtmMade || 0) > 0 },
  { ch: 527, id: "chefix", late: true, event: true, when: () => !!(S.me && S.me.che), icon: "__walk", text: "체한 것 내리기", how: "허겁지겁 먹다 체했다. 걷거나, 바늘로 손을 따거나, 이웃에게 등을 두드려 달라고 하자", done: (me) => (me.cheCured || 0) > 0 && !me.che },
  { ch: 526, id: "stltalk", late: true, event: true, when: () => !!(S.me && S.me.stlCan && !(S.me.stlTalks > 0)), icon: "__chat", text: "고향 말 배우기", how: "이웃마다 고향 말씨가 다르다. 이야기를 나누며 그 고장 말을 배우고, 배운 말로 인사해 보자", done: (me) => (me.stlTalks || 0) > 0 },
  { ch: 525, id: "nolwatch", late: true, event: true, when: () => !!(S.me && S.me.nolReady > 0 && !(S.me.nolCount > 0)), icon: "__sun", text: "노을 보기", how: "해 질 녘 지붕 밖에서 서쪽 하늘을 보자. 마음 가는 이웃과 함께 보면 더 좋다", done: (me) => (me.nolCount || 0) > 0 },
  { ch: 524, id: "agjdig", late: true, event: true, when: () => !!(S.me && S.me.agj && !(S.me.agjFound > 0)), icon: "__walk", text: "아지랑이 너머", how: "아지랑이가 일렁이던 자리에 뭔가 반짝였다. 해 지기 전에 가서 뒤져 보자", done: (me) => (me.agjFound || 0) > 0 },
  { ch: 523, id: "hyangease", late: true, event: true, when: () => !!(S.me && S.me.hyangBlue && !S.me.hyangHome && ((S.me.hyangKeeps || []).length || S.me.hyangTalk)), icon: "__heart", text: "고향 생각 달래기", how: "고향 생각에 손이 굼뜨다. 옛 물건을 꺼내 보거나 이웃과 옛날 이야기를 나누자", done: (me) => !!me.hyangHome },
  { ch: 522, id: "cwiask", late: true, event: true, when: () => !!(S.me && S.me.cwiCan && !(S.me.cwiAsks > 0)), icon: "__heart", text: "이웃 취향 알아보기", how: "이웃마다 좋아하는 것과 싫어하는 것이 있다. 물어보고, 좋아하는 걸 건네 보자", done: (me) => (me.cwiAsks || 0) > 0 },
  { ch: 521, id: "brwlend", late: true, event: true, when: () => !!(S.me && S.me.brwNear && (S.me.brwLend || []).length && !(S.me.brwLent > 0)), icon: "__share", text: "연장 빌려주기", how: "곁의 이웃에게 연장을 빌려주자. 내일 돌려줄 때 일한 몫을 답례로 얹어 준다 (손버릇 나쁜 이는 조심)", done: (me) => (me.brwLent || 0) > 0 },
  { ch: 520, id: "smnask", late: true, event: true, when: () => !!(S.me && S.me.smnCan && !(S.me.smnAsks > 0)), icon: "__chat", text: "요즘 소문 듣기", how: "아는 이웃에게 마을 소문을 물어보자. 내가 한 일도 소문이 난다", done: (me) => (me.smnAsks || 0) > 0 },
  { ch: 519, id: "hdiwatch", late: true, event: true, when: () => !!(S.me && S.me.hdiReady > 0 && !(S.me.hdiCount > 0)), icon: "__sun", text: "해돋이 보기", how: "동이 트면 지붕 밖으로 나가 동쪽 하늘을 보자. 강가 자갈밭이면 물 위로 해가 솟는다", done: (me) => (me.hdiCount || 0) > 0 },
  { ch: 518, id: "angspit", late: true, event: true, when: () => !!(S.me && (S.me.angPit || S.me.inv["앵두"]) && !(S.me.angSpits > 0)), icon: "앵두", text: "앵두씨 멀리 뱉기", how: "앵두를 먹고 이웃 곁에서 씨를 퉤! 힘껏 뱉으면 멀리 가지만 사레가 들릴 수 있다", done: (me) => (me.angSpits || 0) > 0 },
  { ch: 517, id: "akcplay", late: true, event: true, when: () => !!(S.me && (S.me.akc || (S.me.akcCan && !(S.me.akcPlays > 0)))), icon: "__hand", text: "아카시아 잎 떼기", how: "나무 곁에서 이웃과 잎줄기 하나씩. 가위바위보 이긴 쪽이 잎을 뗀다. 상대 버릇을 읽자", done: (me) => (me.akcPlays || 0) > 0 && !me.akc },
  { ch: 516, id: "mdlblow", late: true, event: true, when: () => !!(S.me && S.me.inv["민들레 홀씨"] && !(S.me.mdlWishes > 0)), icon: "__hand", text: "민들레 홀씨 불기", how: "소원을 빌며 민들레 홀씨를 후— 불어 날리자", done: (me) => (me.mdlWishes || 0) > 0 },
  { ch: 515, id: "tkpring", late: true, when: () => !!(S.me && (S.me.inv["토끼풀"] || 0) >= 2 && !S.me.inv["꽃반지"] && !(S.me.tkpGiven > 0)), icon: "꽃반지", text: "꽃반지 엮기", craft: "꽃반지", how: "토끼풀 둘을 엮어 꽃반지를 만들자", done: (me) => !!me.inv["꽃반지"] || (me.tkpGiven || 0) > 0 },
  { ch: 515, id: "tkpgive", late: true, event: true, when: () => !!(S.me && S.me.tkpGive && !(S.me.tkpGiven > 0)), icon: "꽃반지", text: "꽃반지 끼워 주기", how: "아는 이웃 손가락에 꽃반지를 끼워 주자", done: (me) => (me.tkpGiven || 0) > 0 },
  { ch: 514, id: "napnap", late: true, event: true, when: () => !!(S.me && (S.me.napCan || S.me.napOn) && !(S.me.napCount > 0)), icon: "__moon", text: "낮잠", how: "기운이 없을 땐 그늘(집 안·나무 곁·평상)에서 낮잠 한숨. 움직이면 깬다", done: (me) => (me.napCount || 0) > 0 },
  { ch: 513, id: "hwpblow", late: true, event: true, when: () => !!(S.me && S.me.hwpReady && !(S.me.hwpOk > 0) && !(((S.snaps || []).slice(-1)[0] || {}).dark > 0.5)), icon: "__hand", text: "휘파람", how: "입술을 오므려 휘파람을 불어 보자. 자꾸 불면 는다. 멀리 있는 이웃과 개가 듣고 온다 (밤엔 뱀이 나온다니 낮에)", done: (me) => (me.hwpOk || 0) > 0 },
  { ch: 512, id: "ddmplay", late: true, event: true, when: () => !!(S.me && (S.me.ddm || (S.me.ddmCan && !(S.me.ddmPlays > 0)))), icon: "__hand", text: "땅따먹기", how: "이웃과 땅에 판을 그리고 납작돌을 튕겨 땅을 넓히자. 두 칸 건너 튕기면 가운데도 먹는다", done: (me) => (me.ddmPlays || 0) > 0 && !me.ddm },
  { ch: 511, id: "sbgplay", late: true, event: true, when: () => !!(S.me && (S.me.sbg || (S.me.sbgCan && !(S.me.sbgPlays > 0) && curPeople().some((q) => q[0] !== S.me.id && S.pos && dist(q[1], q[2], S.pos.x, S.pos.y) < 8)))), icon: "__run", text: "사방치기", how: "땅에 여덟 칸을 그리고 납작돌을 던져 깨금발로 다녀오자", done: (me) => (me.sbgPlays || 0) > 0 && !me.sbg },
  { ch: 510, id: "gsbplay", late: true, event: true, when: () => !!(S.me && ((S.me.gsbCan && !(S.me.gsbPlays > 0)) || (S.wx && S.wx.tag && S.wx.tag[4] && S.wx.tag[3].includes(S.me.id)))), icon: "__run", text: "그림자밟기", how: "맑은 낮, 이웃들과 그림자밟기. 몸 말고 해 반대쪽으로 누운 그림자를 밟자", done: (me) => (me.gsbPlays || 0) > 0 && !(S.wx && S.wx.tag) },
  { ch: 509, id: "dksplay", late: true, event: true, when: () => !!(S.me && (S.me.dks || (S.me.dksCan && !(S.me.dksPlays > 0)))), icon: "__hand", text: "닭싸움", how: "한 발 들고 이웃과 무릎 싸움! 상대 몸짓을 보고 이기는 수를 내자", done: (me) => (me.dksPlays || 0) > 0 && !me.dks },
  { ch: 508, id: "hicstop", late: true, event: true, when: () => !!(S.me && S.me.hic && !(S.me.hicCured > 0)), icon: "__hand", text: "딸꾹질 멎게 하기", how: "숨을 참거나, 물을 마시거나, 이웃에게 놀래 달라고 하자", done: (me) => (me.hicCured || 0) > 0 },
  { ch: 508, id: "hicscare", late: true, event: true, when: () => !!(S.me && S.me.hicScare && !(S.me.hicScares > 0)), icon: "__hand", text: "왁! 놀래 주기", how: "딸꾹질하는 이웃이 있다. 몰래 다가가 놀래 주자", done: (me) => (me.hicScares || 0) > 0 },
  { ch: 507, id: "yksgive", late: true, event: true, when: () => !!(S.me && S.me.yksTo && !(S.me.yksGives > 0)), icon: "__hand", text: "약손", how: "배탈 난 이웃이 있다. \"엄마 손은 약손\" 하며 배를 문질러 주자", done: (me) => (me.yksGives || 0) > 0 },
  { ch: 506, id: "nytread", late: true, event: true, when: () => !!(S.me && S.me.nytStump && !(S.me.nytCount > 0)), icon: "장작", text: "나이테 세기", how: "갓 벤 그루터기의 나이테를 세 보자. 나무 나이도, 방향도 알 수 있다", done: (me) => (me.nytCount || 0) > 0 },
  { ch: 506, id: "nytorient", late: true, event: true, when: () => !!(S.me && S.me.nytCan), icon: "__hand", text: "나무 보고 방향 잡기", how: "앞이 안 보인다. 곁 나무 둥치를 보고 남쪽을 찾자", done: (me) => !!me.nytDir },
  { ch: 505, id: "soksay", late: true, event: true, when: () => !!(S.me && S.me.sokReady && !(S.me.sokSays > 0)), icon: "__hand", text: "속담 한마디", how: "이웃에게 배운 옛 속담이 꼭 맞는 때다. 한마디 건네 보자", done: (me) => (me.sokSays || 0) > 0 },
  { ch: 504, id: "mblmake", late: true, event: true, when: () => !!(S.me && S.me.inv["진흙"] && !S.me.inv["구슬"] && !(S.me.mblPlays > 0) && S.me.mblCan), icon: "구슬", text: "구슬 빚기", craft: "구슬", how: "진흙 1을 불가에서 빚어 구우면 구슬 여섯 알. 이웃과 구슬 홀짝을 하자", done: (me) => !!me.inv["구슬"] || (me.mblPlays || 0) > 0 },
  { ch: 504, id: "mblplay", late: true, event: true, when: () => !!(S.me && (S.me.mbl || (S.me.mblCan && S.me.inv["구슬"] && !(S.me.mblPlays > 0)))), icon: "구슬", text: "구슬 홀짝", how: "이웃이 쥔 구슬이 홀인지 짝인지 맞히자. 사람마다 쥐는 버릇이 있다", done: (me) => (me.mblPlays || 0) > 0 && !me.mbl },
  { ch: 503, id: "bliswrap", event: true, when: () => !!(S.me && S.me.blisOn && S.me.inv["쑥"] && !(S.me.blisWraps > 0)), icon: "쑥", text: "물집 감싸기", how: "일을 많이 해 손에 물집이 잡혔다. 쑥을 찧어 감싸면 빨리 낫고, 나으면 굳은살이 박인다", done: (me) => (me.blisWraps || 0) > 0 },
  { ch: 502, id: "mghplay", late: true, event: true, when: () => !!(S.me && (S.me.mgh || (S.me.mghCan && !(S.me.mghPlays > 0)))), icon: "__hand", text: "무궁화 꽃이 피었습니다", how: "술래가 외치는 동안 살금살금 다가가고, 돌아볼 땐 꼼짝 말자. 등을 치면 이긴다", done: (me) => (me.mghPlays || 0) > 0 && !me.mgh },
  { ch: 501, id: "sgdplay", late: true, event: true, when: () => !!(S.me && (S.me.sgd || (S.me.sgdCan && !(S.me.sgdPlays > 0)))), icon: "__hand", text: "수건돌리기", how: "이웃 둘 넘게 모였으면 동그랗게 앉아 수건돌리기를 하자. 발소리가 등 뒤에 오면 돌아보자", done: (me) => (me.sgdPlays || 0) > 0 && !me.sgd },
  { ch: 500, id: "chrread", late: true, event: true, when: () => !!(S.me && S.me.chrN > 0 && !(S.me.chrReads > 0) && myStructs().concat(S.structs || []).some((st) => st[1] === "마을 깃발")), icon: "마을 깃발", text: "마을 연대기 읽기", how: "마을 깃발 아래 연대기에는 처음 세운 것, 떠난 사람, 혼례가 저절로 적힌다. 펼쳐 읽어 보자", done: (me) => (me.chrReads || 0) > 0 },
  { ch: 499, id: "yetask", late: true, event: true, when: () => !!(S.me && S.me.yetCan && S.me.yetCan[2] && !(S.me.yetTotal > 0)), icon: "__hand", text: "지난 이야기 듣기", how: "이웃도 그날 아침 같은 지하철에 있던 사람이다. 가까워질수록 지난 삶과 그날 본 것을 털어놓는다", done: (me) => (me.yetTotal || 0) > 0 },
  { ch: 498, id: "swplay", late: true, event: true, when: () => !!(S.me && S.me.swReady > 0 && !(S.me.swHits > 0)), icon: "__hand", text: "손그림자 놀이", how: "불빛 곁에서 손으로 토끼·개·새·여우·호랑이 그림자를 만들어 이웃을 웃기자. 호랑이 그림자에 진짜 호랑이가 놀라기도 한다", done: (me) => (me.swHits || 0) > 0 },
  { ch: 497, id: "wrtalk", late: true, event: true, when: () => !!(S.me && (S.me.wr || ((S.me.wrNear || []).length && !(S.me.wrSolved > 0)))), icon: "__hand", text: "고민 들어 주기", how: "한숨 쉬는 이웃의 고민을 들어 주자. 위로·조언·웃음 가운데 바라는 대답이 있다", done: (me) => (me.wrSolved || 0) > 0 && !me.wr },
  { ch: 496, id: "usmake", late: true, when: () => !!(S.me && S.me.inv["한지"] && S.me.inv["들기름"] && S.me.inv["대나무"]), icon: "지우산", text: "지우산 만들기", craft: "지우산", how: "대나무 1, 한지 1, 들기름 1 (돌날). 지니면 비에 덜 젖고, 이웃과 같이 쓸 수 있다", done: (me) => (me.usMade || 0) > 0 || !!me.inv["지우산"] },
  { ch: 496, id: "usshare", event: true, when: () => !!(S.me && S.me.usWith && !S.me.usOn), icon: "지우산", text: "우산 같이 쓰기", how: "비가 온다. 우산 없는 이웃에게 같이 쓰자고 하자", done: (me) => (me.usShares || 0) > 0 },
  { ch: 495, id: "mntgift", late: true, event: true, when: () => !!(S.me && S.me.mnt && !S.me.mnt[5] && (S.me.mntGive || []).length && !(S.me.mntGifts > 0)), icon: "__hand", text: "마니또", how: "마니또 쪽지에 적힌 이웃에게 들키지 않게 몰래 선물을 놓자. 좋아하는 것이면 더 기뻐한다", done: (me) => (me.mntGifts || 0) > 0 },
  { ch: 494, id: "silplay", late: true, event: true, when: () => !!(S.me && (S.me.sil || (S.me.silCan && !(S.me.silDone > 0)))), icon: "__hand", text: "실뜨기", how: "끈 하나로 이웃과 실뜨기를 하자. 모양마다 맞는 손이 있다. 떠 본 모양은 손이 기억한다", done: (me) => (me.silDone || 0) > 0 && !me.sil },
  { ch: 493, id: "ggmplay", late: true, event: true, when: () => !!(S.me && (S.me.ggm || (S.me.ggmCan && !(S.me.ggmPlays > 0)))), icon: "__hand", text: "끝말잇기", how: "이웃과 끝말잇기를 하자. 상대가 이을 말이 없게 만들면 이긴다", done: (me) => (me.ggmPlays || 0) > 0 && !me.ggm },
  { ch: 492, id: "gonuplay", late: true, event: true, when: () => !!(S.me && (S.me.gonu || (S.me.gonuCan && !(S.me.gonuPlays > 0)))), icon: "__hand", text: "우물고누", how: "땅바닥에 판을 그리고 이웃과 고누를 두자. 상대 말이 꼼짝 못 하게 가두면 이긴다", done: (me) => (me.gonuPlays || 0) > 0 && !me.gonu },
  { ch: 491, id: "armplay", late: true, event: true, when: () => !!(S.me && (S.me.arm || (S.me.armCan && !(S.me.armPlays > 0)))), icon: "__hand", text: "팔씨름", how: "이웃과 손을 맞잡고 힘 주기를 마구 누르자. 기력이 바닥나면 힘이 안 들어간다", done: (me) => (me.armPlays || 0) > 0 && !me.arm },
  { ch: 490, id: "tagplay", late: true, event: true, when: () => !!(S.me && ((S.me.tagCan && !(S.me.tagPlays > 0)) || (S.wx && S.wx.tag && S.wx.tag[3].includes(S.me.id)))), icon: "__run", text: "술래잡기", how: "이웃들과 술래잡기를 하자. 술래면 뛰어서 잡고, 아니면 술래를 피해 달아나자", done: (me) => (me.tagPlays || 0) > 0 && !(S.wx && S.wx.tag) },
  { ch: 489, id: "kkumask", late: true, event: true, when: () => !!(S.me && S.me.kkumCan && !(S.me.kkumAsked > 0)), icon: "__moon", text: "꿈 해몽 듣기", how: "간밤에 꾼 꿈을 이웃에게 이야기하자. 꿈을 풀어 주면 오늘 하루가 달라진다", done: (me) => (me.kkumAsked || 0) > 0 },
  { ch: 488, id: "lullsing", late: true, event: true, when: () => !!(S.me && S.me.lullN > 0 && !(S.me.lullSung > 0)), icon: "__music", text: "자장가 불러 주기", how: "잠든 이웃 곁에서 나직이 자장가를 부르자. 더 깊이 자고 아침에 가뿐하다", done: (me) => (me.lullSung || 0) > 0 },
  { ch: 487, id: "gdask", late: true, event: true, when: () => !!(S.me && S.me.gdCan && homeStruct() && !(S.me.gdTrips > 0)), icon: "__walk", text: "길동무와 함께 걷기", how: "먼 길은 이웃과 함께 가자. 둘이면 호랑이도 덤비지 못하고 길이 짧게 느껴진다", done: (me) => (me.gdTrips || 0) > 0 || !!me.gd },
  { ch: 486, id: "yakok", event: true, when: () => !!(S.me && S.me.yak && !S.me.yak[6]), icon: "__hand", text: "주민과 약속하기", how: "주민이 내일 한낮에 만나자고 한다. 약속하고 꼭 지키자", done: (me) => (me.yakMade || 0) > 0 },
  { ch: 486, id: "yakkeep", event: true, when: () => !!(S.me && S.me.yak && S.me.yak[7]), icon: "__hand", text: "약속 지키기", how: "약속한 자리로 가서 기다리자. 때를 넘기면 주민이 서운해한다", done: (me) => (me.yakKept || 0) > 0 },
  { ch: 485, id: "nickget", late: true, event: true, when: () => !!(S.me && S.me.nickReady && homeStruct() && curPeople().some((pp) => pp[0] !== S.me.id && !/^낯선 /.test(pp[5] || ""))), icon: "명함", text: "주민에게 별명 얻기", how: "이름난 일을 해내고 주민 곁에 가면 별명을 붙여 준다. 이레를 버티거나, 월척을 낚거나, 인심을 쓰거나", done: (me) => (me.nickN || 0) > 0 },
  { ch: 484, id: "plcname", late: true, when: () => !!(S.me && S.me.plcSug && homeStruct()), icon: "지도", text: "이 땅에 이름 짓기", how: "아무도 이름 붙이지 않은 땅에 이름을 지어 부르자. 모두의 지도와 땅 위 팻말에 남는다", done: (me) => (me.plcNamed || 0) > 0 },
  { ch: 483, id: "wcopen", late: true, when: () => !!(S.me && S.me.inv["낚싯대"] && (S.me.wcBest || 0) > 0 && !S.me.wcToday && !(S.wx && S.wx.season === "겨울")), icon: "물고기", text: "낚시 대회 열기", how: "낚은 물고기는 길이를 잰다. 30cm 넘으면 월척! 주민 곁 강가에서 낚시 대회를 열면 다 함께 겨룬다", done: (me) => (me.wcHeld || 0) > 0 && !(S.wx && S.wx.wcc) },
  { ch: 482, id: "bkmake", late: true, when: () => !!(S.me && (S.me.inv["나뭇가지"] || 0) >= 2 && S.me.inv["끈"]), icon: "바구니", text: "바구니 엮기", craft: "바구니", how: "나뭇가지 3, 마른풀 3, 끈 1. 들고 열매·약초·버섯을 따면 하나씩 더 담긴다", done: (me) => !!me.inv["바구니"] || (me.bkShares || 0) > 0 },
  { ch: 482, id: "bkshare", event: true, when: () => !!(S.me && S.me.bkReady && S.pos && curPeople().some((pp) => pp[0] !== S.me.id && !/^낯선 /.test(pp[5] || "") && dist(pp[1], pp[2], S.pos.x, S.pos.y) < 25)), icon: "바구니", text: "바구니째 나누기", how: "먹을 것을 가득 담은 바구니를 이웃에게 통째로 건네자. 크게 고마워한다", done: (me) => (me.bkShares || 0) > 0 },
  { ch: 481, id: "dgmmake", late: true, when: () => !!(S.me && S.me.inv["가죽"] && S.me.inv["숯"]), icon: "도감", text: "도감 만들기", craft: "도감", how: "가죽 1, 숯 1, 끈 1. 지니고 다니면 처음 손에 넣은 풀·열매·물고기·짐승을 그려 넣는다", done: (me) => !!me.inv["도감"] || (me.dgmReads || 0) > 0 || ((me.dgm || [0])[0] || 0) > 0 },
  { ch: 481, id: "dgmread", late: true, when: () => !!(S.me && S.me.inv["도감"]), icon: "도감", text: "도감 펼쳐 보기", how: "도감을 펼치면(쓰기) 몇 쪽 채웠는지, 다음엔 어디서 무엇을 찾을지 알려 준다", done: (me) => (me.dgmReads || 0) > 0 },
  { ch: 480, id: "bhbuild", late: true, when: () => !!(S.me && S.wx && S.wx.season !== "겨울" && (S.me.inv["나뭇가지"] || 0) >= 2), icon: "새집", text: "새집 세우기", craft: "새집", how: "나뭇가지 3, 끈 1, 돌날. 집 곁 장대 끝에 세우면 봄·여름 아침 박새가 든다", done: (me) => myStructs().some((st) => st[1] === "새집") || (me.bhFeeds || 0) > 0 },
  { ch: 480, id: "bhfeed", event: true, when: () => !!(S.me && ((S.wx && S.wx.bhs) || []).some((b) => b[3] > 0 && !b[4] && myStructs().some((st) => st[0] === b[0])) && ["지렁이", "조", "열매"].some((f) => S.me.inv[f])), icon: "새집", text: "새끼 박새 먹이 주기", how: "새집에서 짹짹 소리가 나면 지렁이·조·열매를 조금 물려 주자. 먹인 새끼는 더 많이 살아 날아간다", done: (me) => (me.bhFeeds || 0) > 0 },
  { ch: 479, id: "aqbuild", late: true, when: () => !!(S.me && (S.me.inv["유리"] || 0) >= 1), icon: "어항", text: "어항 만들기", craft: "어항", how: "유리 2, 토기 1. 가마에서 녹인 유리로 둥근 어항을 빚어 집 곁에 둔다", done: (me) => myStructs().some((st) => st[1] === "어항") || (me.aqPut || 0) > 0 },
  { ch: 479, id: "aqput", late: true, when: () => !!(S.me && myStructs().some((st) => st[1] === "어항")), icon: "물고기", text: "어항에 물고기 넣기", how: "물 토기로 물을 붓고, 낚은 물고기를 살려 넣자", done: (me) => (me.aqPut || 0) > 0 },
  { ch: 479, id: "aqfeed", event: true, when: () => !!(S.me && ((S.wx && S.wx.aqs) || []).some((a) => a[1] > 0 && !a[3] && myStructs().some((st) => st[0] === a[0])) && ["지렁이", "조", "쌀", "보리", "열매"].some((f) => S.me.inv[f])), icon: "어항", text: "어항 물고기 먹이 주기", how: "하루 한 번 먹이(지렁이·조·쌀·보리·열매)를 조금. 물이 흐려지면 물 토기로 갈아 주자", done: (me) => (me.aqFeeds || 0) > 0 },
  { ch: 478, id: "sflseed", event: true, when: () => !!(S.me && S.wx && (S.wx.season === "봄" || S.wx.season === "여름") && !S.me.inv["해바라기씨"] && !(S.me.sflPlanted > 0)), icon: "해바라기씨", text: "해바라기씨 줍기", how: "봄·여름 풀을 뜯다 보면 풀숲에 떨어진 줄무늬 씨가 나온다", done: (me) => (me.sflFound || 0) > 0 || (me.sflPlanted || 0) > 0 },
  { ch: 478, id: "sflplant", event: true, when: () => !!(S.me && S.wx && (S.wx.season === "봄" || S.wx.season === "여름") && S.me.inv["해바라기씨"]), icon: "해바라기", text: "해바라기 심기", how: "해바라기씨를 마른 땅에 심자(쓰기). 며칠이면 내 키보다 크게 자라 해를 따라 고개를 돌린다", done: (me) => (me.sflPlanted || 0) > 0 },
  { ch: 478, id: "sfltake", event: true, when: () => !!(S.me && ((S.wx && S.wx.suns) || []).some((s) => s[4] === 2 && s[5] > 0)), icon: "해바라기", text: "해바라기 씨 거두기", how: "고개 숙인 해바라기는 씨가 여문 것이다. 참새가 쪼아 가기 전에 거두자", done: (me) => (me.sflSeeds || 0) > 0 },
  { ch: 477, id: "fbbuild", late: true, when: () => !!(S.me && (S.me.inv["돌"] || 0) >= 2 && ["진달래", "봉숭아꽃", "국화"].some((f) => S.me.inv[f])), icon: "꽃밭", text: "꽃밭 일구기", craft: "꽃밭", how: "돌 4, 진흙 2, 돌괭이. 집 앞에 돌을 둘러 흙을 고른다", done: (me) => myStructs().some((st) => st[1] === "꽃밭") || (me.fbPlanted || 0) > 0 },
  { ch: 477, id: "fbplant", late: true, when: () => !!(S.me && myStructs().some((st) => st[1] === "꽃밭") && ["진달래", "봉숭아꽃", "국화"].some((f) => S.me.inv[f])), icon: "꽃밭", text: "꽃 심기", how: "진달래(봄)·봉숭아꽃(여름)·국화(가을)를 꽃밭에 옮겨 심자. 꽃이 피면 날마다 꽃 보는 낙이 있고 벌통 꿀도 빨리 고인다", done: (me) => (me.fbPlanted || 0) > 0 },
  { ch: 476, id: "jtgbuild", late: true, when: () => !!(S.me && (S.me.inv["끈"] || 0) >= 2 && (S.me.inv["장작"] || 0) >= 2 && !(S.structs || []).some((st) => st[1] === "줄타기 줄")), icon: "줄타기 줄", text: "줄타기 줄 매기", craft: "줄타기 줄", how: "장작 4, 끈 4, 돌도끼. 동서로 기둥 둘을 세우고 줄을 팽팽히 맨다", done: (me) => (S.structs || []).some((st) => st[1] === "줄타기 줄") || (me.jtgCross || 0) > 0 },
  { ch: 476, id: "jtgcross", late: true, when: () => !!(S.me && ((S.structs || []).some((st) => st[1] === "줄타기 줄") || S.me.jtg)), icon: "줄타기 줄", text: "줄타기", how: "서쪽 기둥에서 줄에 올라 동쪽 끝까지 건너자. 몸이 왼쪽으로 기울면 부채를 오른쪽으로, 오른쪽으로 기울면 왼쪽으로 기울여 버틴다", done: (me) => (me.jtgCross || 0) > 0 },
  { ch: 475, id: "ballmake", late: true, when: () => !!(S.me && S.me.inv["가죽"]), icon: "가죽 공", text: "가죽 공 만들기", craft: "가죽 공", how: "가죽 1, 마른풀 2, 끈 1, 돌날. 가죽을 꿰매 속에 마른풀을 꽉 채운다", done: (me) => !!me.inv["가죽 공"] || (me.ballKicks || 0) > 0 },
  { ch: 475, id: "ballplay", late: true, when: () => !!(S.me && (S.me.inv["가죽 공"] || ((S.wx && S.wx.balls) || []).length)), icon: "가죽 공", text: "공차기", how: "공을 내려놓고 걸어 들어가 차 보자. 이웃이 달려와 되차 주면 주고받기가 된다", done: (me) => (me.ballPasses || 0) > 0 },
  { ch: 474, id: "momsal", late: true, event: true, when: () => !!(S.me && S.me.momSick), icon: "__hand", text: "몸살 다스리기", how: "쉬지 않고 일만 하면 고단함이 쌓여 몸살이 난다. 걸음도 손도 굼떠진다. 집이나 불가에서 쉬고, 밤엔 푹 자고, 따끈한 것이나 꿀을 먹자. 온천과 찜질방이면 더 빨리 풀린다", done: (me) => (me.momHealed || 0) > 0 },
  { ch: 473, id: "nagne", late: true, event: true, when: () => !!(S.me && S.me.nagne && S.me.nagne[3]), icon: "__hand", text: "나그네 재워 주기", how: "해 질 녘 봇짐 진 나그네가 하룻밤 묵어 가길 청한다. 맞아들여 집으로 모시자. 먹을 것을 나누면 아침에 더 큰 고마움을 남긴다", done: (me) => (me.ngHosted || 0) > 0 },
  { ch: 472, id: "btbuild", late: true, when: () => !!(S.me && (S.me.inv["장작"] || 0) >= 2 && !(S.structs || []).some((st) => st[1] === "부탁판")), icon: "부탁판", text: "부탁판 세우기", craft: "부탁판", how: "장작 3, 끈 1, 마른풀 2, 돌도끼. 마을 어귀에 세워 두면 아침마다 이웃들이 부탁 쪽지를 붙인다", done: (me) => (S.structs || []).some((st) => st[1] === "부탁판") || (me.btDone || 0) > 0 },
  { ch: 472, id: "btfill", late: true, event: true, when: () => !!(S.me && S.me.bt && S.me.bt[1].some((r) => !r[5])), icon: "부탁판", text: "부탁 들어주기", how: "부탁판에 붙은 쪽지의 물건을 갖다주면 사례 조가비를 받고 이웃이 고마워한다. 남는 물건이 있으면 내 부탁을 붙여 둘 수도 있다", done: (me) => (me.btDone || 0) > 0 },
  { ch: 471, id: "lonely", late: true, event: true, when: () => !!(S.me && (S.me.lonely || 0) >= ((S.balance || {})["lonely.sad"] ?? 60)), icon: "__hand", text: "외로움 달래기", how: "오래 혼자 지내면 외로움이 쌓여 잠이 얕고 기쁨이 금방 식는다. 이웃 곁에 머물며 인사를 나누자. 강아지·고양이, 편지와 비둘기 소식도 외로움을 덜어 준다", done: (me) => (me.lonelyCured || 0) > 0 },
  { ch: 469, id: "dovebuild", late: true, when: () => !!(S.me && (S.me.inv["장작"] || 0) >= 2 && (S.me.inv["마른풀"] || 0) >= 2), icon: "비둘기장", text: "비둘기장 짓기", craft: "비둘기장", how: "장작 3, 마른풀 4, 끈 1, 돌도끼. 집 곁 장대 위에 작은 나무 집을 얹는다", done: (me) => myStructs().some((st) => st[1] === "비둘기장") || (me.doveSent || 0) > 0 },
  { ch: 469, id: "dovefeed", late: true, when: () => myStructs().some((st) => st[1] === "비둘기장"), icon: "비둘기장", text: "비둘기 길들이기", how: "비둘기장 앞에 조·쌀·보리·메밀을 몇 번 뿌려 주면 들비둘기 두 마리가 깃든다", done: (me) => myStructs().some((st) => st[1] === "비둘기장" && ((st[5] || {})["비둘기"] || 0) > 0) || (me.doveSent || 0) > 0 },
  { ch: 469, id: "dovesend", late: true, when: () => myStructs().some((st) => st[1] === "비둘기장" && ((st[5] || {})["비둘기"] || 0) > 0), icon: "비둘기장", text: "비둘기 편지 보내기", how: "비둘기장 곁에서 아는 사람에게 쪽지를 매달아 비둘기를 날려 보내자. 주민은 답례를 매달아 돌려보낸다", done: (me) => (me.doveSent || 0) > 0 },
  { ch: 468, id: "mia", late: true, event: true, when: () => !!(S.me && S.me.mia), icon: "__hand", text: "길 잃은 아이 데려다주기", how: "어디선가 아이 울음소리가 들리면 소리 나는 쪽으로 가서 손을 잡아 주자. 부모 곁까지 데려다주면 온 마을이 고마워한다", done: (me) => (me.miaFound || 0) > 0 },
  { ch: 467, id: "chambit", late: true, when: () => !!(S.me && (S.me.inv["대나무"] || (S.me.lice || 0) > 0)), icon: "참빗", text: "참빗 만들기", craft: "참빗", how: "대나무 1, 돌날. 씻지 못하고 자면 머리에 이가 붙는다. 이가 들끓으면 가려워 잠을 설치니, 참빗으로 빗어 잡자. 곁 사람 머리도 빗겨 줄 수 있다", done: (me) => (me.liceCombs || 0) > 0 || (me.liceOthers || 0) > 0 || (!!me.inv["참빗"] && !((me.lice || 0) > 0)) },
  { ch: 466, id: "pbmake", late: true, when: () => !!(S.me && S.me.inv["한지"]), icon: "종이배", text: "종이배 접기", craft: "종이배", how: "한지 1장으로 종이배 둘을 접는다", done: (me) => !!me.inv["종이배"] || (me.pbLaunched || 0) > 0 },
  { ch: 466, id: "pblaunch", late: true, when: () => !!(S.me && S.me.inv["종이배"]), icon: "종이배", text: "강물에 종이배 띄우기", how: "강가에 서서 소원 한 줄을 적어 종이배를 띄우자. 하류로 흘러가다 누군가 건지면 둘 다 기쁘고 서로 이름을 안다. 떠내려오는 남의 종이배도 건져 보자", done: (me) => (me.pbLaunched || 0) > 0 || (me.pbCaught || 0) > 0 },
  { ch: 465, id: "ssbuild", late: true, when: () => !!(S.me && (S.me.inv["장작"] || 0) >= 3 && (S.me.inv["돌"] || 0) >= 1), icon: "시소", text: "마당에 시소 놓기", craft: "시소", how: "장작 4, 돌 2, 돌도끼. 둥근 돌 받침 위에 긴 널을 얹는다", done: (me) => myStructs().some((st) => st[1] === "시소") || (me.ssJoys || 0) > 0 },
  { ch: 465, id: "ssride", late: true, when: () => (S.structs || []).some((st) => st[1] === "시소"), icon: "시소", text: "시소 타기", how: "시소 한쪽에 앉으면 한가한 주민이 건너편에 앉으러 온다. 둘이 콩닥콩닥 오르내리면 기쁘고 서로 친해진다. 가방이 너무 무거우면 꿈쩍도 안 하니 짐을 내려놓고 타자", done: (me) => (me.ssJoys || 0) > 0 },
  { ch: 464, id: "riddle", late: true, when: () => !!(S.me && curPeople().some((q) => q[0] !== S.me.id)), icon: "__bulb", text: "주민에게 수수께끼 내 달라기", how: "곁 주민에게 수수께끼를 내 달라고 하자. 보기 셋 가운데 답을 고른다. 맞히면 주민이 좋아하고, 다섯 개를 맞히면 마을의 꾀돌이", done: (me) => (me.rdlAsked || 0) > 0 && !me.riddle },
  { ch: 463, id: "teddymake", late: true, when: () => !!(S.me && S.me.inv["가죽"] && (S.me.inv["마른풀"] || 0) >= 2), icon: "곰인형", text: "곰인형 만들어 두기", craft: "곰인형", how: "가죽 1, 마른풀 3, 끈 1. 다쳐서 무서운 일을 겪은 날 밤엔 악몽을 꾼다. 곰인형을 지니고 자면 악몽 없이 포근하다", done: (me) => (me.teddyMade || 0) > 0 || !!me.inv["곰인형"] },
  { ch: 462, id: "singshow", late: true, when: () => !!(S.me && (S.me.inv["마이크"] || (S.me.inv["구리"] && S.me.inv["끈"]) || S.me.sing)), icon: "마이크", text: "노래자랑 열기", craft: "마이크", how: "구리 1, 나뭇가지 1, 끈 1로 마이크. 이웃이 둘 넘게 모인 곳에서 마이크를 들면 노래자랑이 열린다. 노래를 부르고 1등을 하면 상을 받는다", done: (me) => (me.singSung || 0) > 0 },
  { ch: 461, id: "cranejar", late: true, when: () => !!(S.me && (S.me.inv["종이학"] || S.me.inv["한지"]) && homeStruct()), icon: "종이학", text: "종이학 접어 학병에 모으기", craft: "종이학", how: "한지 1로 종이학 셋. 내 집 처마 밑 학병에 모아 가득 차면 소원이 이루어져 곁 사람의 아픈 데가 낫는다. 앓는 이웃에게 건네도 좋다", done: (me) => (me.craneJar || 0) > 0 || (me.craneWishes || 0) > 0 },
  { ch: 460, id: "orgplay", late: true, when: () => !!(S.me && (S.me.inv["오르골"] || (S.me.inv["쇠"] && S.me.inv["구리"] && S.me.inv["장작"]))), icon: "오르골", text: "오르골 태엽 감기", craft: "오르골", how: "쇠 1, 구리 1, 장작 1, 불. 태엽을 감으면 한동안 가락이 흘러 곁 사람이 기뻐하고, 곁에서 자면 푹 잔다. 주민이 듣고 모여든다", done: (me) => (me.orgPlays || 0) > 0 },
  { ch: 459, id: "ttakplay", late: true, when: () => !!(S.me && (S.me.inv["딱지"] || S.me.inv["왕딱지"] || (S.me.inv["한지"] || 0) >= 2)), icon: "딱지", text: "이웃과 딱지치기", craft: "딱지", how: "한지 2로 딱지 둘. 곁 사람과 딱지치기를 해서 넘기면 그 딱지를 딴다. 칠수록 솜씨가 늘고, 주민 주머니엔 드물게 왕딱지도 있다", done: (me) => (me.ttakPlays || 0) > 0 },
  { ch: 458, id: "handwarm", late: true, when: () => !!(S.me && (S.me.inv["손난로"] || (S.me.inv["쇠"] && S.me.inv["소금"] && S.me.inv["숯"] && S.me.inv["삼베"]))), icon: "손난로", text: "손난로 흔들어 언 손 녹이기", craft: "손난로", how: "쇠 1, 소금 1, 숯 1, 삼베 1로 손난로 셋. 흔들면 한동안 따끈해 추위가 덜하고 손발이 덜 언다. 곁 사람 언 손도 감싸 쥐어 주자", done: (me) => (me.handUsed || 0) > 0 },
  { ch: 457, id: "coillight", late: true, when: () => !!(S.me && (S.me.inv["모기향"] || ((S.me.inv["쑥"] || 0) >= 2 && S.me.inv["송진"]))), icon: "모기향", text: "모기향 피우기", craft: "모기향", how: "쑥 2, 송진 1로 모기향 넷. 불씨(횃불·부싯돌·모닥불 곁)를 가지고 선 자리에 피우면 곁에선 여름밤 모기가 못 문다. 강가 낚시터에서도 된다", done: (me) => (me.coilLit || 0) > 0 },
  { ch: 456, id: "cardgive", late: true, when: () => !!(S.me && (S.me.inv["명함"] || (S.me.inv["한지"] && S.me.inv["먹"]))), icon: "명함", text: "이웃에게 명함 건네기", craft: "명함", how: "한지 1, 먹 1로 명함 다섯 장. 곁 사람에게 두 손으로 건네자. 명함을 주고받은 이는 지도에서 서로 찾을 수 있다", done: (me) => (me.cardGiven || 0) > 0 },
  { ch: 455, id: "cofdrink", late: true, when: () => !!(S.me && (S.me.inv["보리 커피"] || (S.me.inv["보리"] || 0) >= 2)), icon: "보리 커피", text: "보리 커피 한 잔", craft: "보리 커피", how: "보리 2를 불에 볶아 물 토기에 우린다. 기력이 차고 한동안 잠이 안 온다. 날마다 마시다 거르면 다음 날 머리가 지끈거린다", done: (me) => (me.cofCups || 0) > 0 },
  { ch: 454, id: "bqgive", late: true, when: () => !!(S.me && (S.me.inv["꽃다발"] || ((S.me.inv["진달래"] || 0) + (S.me.inv["봉숭아꽃"] || 0) + (S.me.inv["국화"] || 0) >= ((S.balance || {})["bq.flowers"] ?? 3) && (S.me.inv["끈"] || S.me.inv["넥타이"])))), icon: "꽃다발", text: "꽃다발 묶어 건네기", how: "진달래·봉숭아꽃·국화를 섞어 셋, 끈 하나로 묶는다. 짝이나 고마운 이웃에게 건네자. 주민은 나를 더 고마워한다", done: (me) => (me.bqGiven || 0) > 0 },
  { ch: 453, id: "matspread", late: true, when: () => !!(S.me && (S.me.inv["돗자리"] || ((S.me.inv["마른풀"] || 0) >= 4 && S.me.inv["끈"])) && S.wx && S.wx.season !== "겨울"), icon: "돗자리", text: "돗자리 펴고 소풍", craft: "돗자리", how: "마른풀 4, 끈 1로 엮는다. 맑은 낮 사람들 곁에 펴면 와서 앉는다. 앉아 있으면 기력이 차고, 돗자리 위에서 먹으면 배가 더 찬다", done: (me) => (me.matSpreads || 0) > 0 },
  { ch: 452, id: "ringgive", late: true, when: () => !!(S.me && S.me.spouse && S.me.spouse[2] && (S.me.inv["쌍가락지"] || S.me.inv["구리"])), icon: "쌍가락지", text: "짝과 쌍가락지 나눠 끼기", craft: "쌍가락지", how: "구리 1, 돌 1을 불에서 두드려 만든다. 짝 곁에서 쓰면 한 짝씩 나눠 낀다. 멀리 있어도 짝이 위험하면 가락지가 알려 준다", done: (me) => me.ringWith != null || (me.ringWarns || 0) > 0 },
  { ch: 451, id: "hwamake", late: true, when: () => !!(S.me && S.me.inv["토기"] && S.me.inv["씨앗"] && myStructs().some((st) => recipes[st[1]] && recipes[st[1]].home)), icon: "화분", text: "화분 만들어 문가에 놓기", craft: "화분", how: "토기 1, 진흙 1, 씨앗 1. 내 집 곁에서 쓰면 문가에 놓는다", done: (me) => !!me.hwa || (me.hwaWaters || 0) > 0 || (me.hwaBlooms || 0) > 0 },
  { ch: 451, id: "hwawater", late: true, when: () => !!(S.me && S.me.hwa && S.me.hwa[1] >= 1), icon: "물 토기", text: "화분에 물 주기", how: "강가에서 토기에 물을 길어 와 화분에 준다. 날마다 주면 나흘 만에 꽃이 핀다. 사흘 넘게 굶기면 말라 죽는다", done: (me) => (me.hwaWaters || 0) > 0 && !(me.hwa && me.hwa[1] >= 2) },
  { ch: 450, id: "bubmake", late: true, when: () => !!(S.me && S.me.inv["비누"]), icon: "비눗물", text: "비눗물 만들기", craft: "비눗물", how: "비누 1, 마른풀 1. 비누를 물에 풀고 밀짚 대롱을 꽂는다", done: (me) => !!me.inv["비눗물"] || (me.bubBlows || 0) > 0 },
  { ch: 450, id: "bubblow", late: true, when: () => !!(S.me && S.me.inv["비눗물"]), icon: "비눗물", text: "이웃 곁에서 비눗방울 불기", how: "사람들 곁에서 불면 모두 고개를 들고 웃는다. 맑은 낮엔 무지갯빛, 겨울 맑은 날엔 공중에서 얼어붙는다", done: (me) => (me.bubBlows || 0) > 0 },
  { ch: 449, id: "pgmake", late: true, when: () => !!(S.me && S.me.inv["청동"] && myStructs().some((st) => recipes[st[1]] && recipes[st[1]].home)), icon: "풍경", text: "풍경 만들기", craft: "풍경", how: "청동 1, 끈 1, 나뭇가지 1을 불에서 부어 작은 종을 뜨고 물고기 바람판을 단다", done: (me) => !!me.inv["풍경"] || !!me.pgHung },
  { ch: 449, id: "pghang", late: true, when: () => !!(S.me && S.me.inv["풍경"]), icon: "풍경", text: "처마 끝에 풍경 달기", how: "내 집 곁에서 풍경을 단다. 흐린 날 소리로 폭우인지 그냥 비인지 알려 주고, 집 곁에선 도깨비불이 홀리지 못한다", done: (me) => !!me.pgHung },
  { ch: 448, id: "xmasdeco", late: true, when: () => !!(S.wx && S.wx.season === "겨울" && S.me && S.me.inv["한지"]), icon: "한지", text: "소나무 성탄 트리 꾸미기", how: "겨울엔 집 곁 소나무에 한지를 오려 고리 사슬과 별을 달자 (밀초가 있으면 촛불도). 성탄절 아침 트리 곁에서 깨면 선물 꾸러미가 놓여 있다", done: (me) => (me.xmasDecos || 0) > 0 || (me.xmasGifts || 0) > 0 },
  { ch: 448, id: "xmasgift", late: true, when: () => !!(S.me && S.me.inv["선물 꾸러미"]), icon: "선물 꾸러미", text: "성탄 선물 꾸러미 풀기", how: "성탄절 아침 트리 밑에 놓인 꾸러미. 풀어 보자. 성탄 전날 밤과 성탄절 밤엔 촛불 트리 곁에 모여 캐럴도 부른다", done: (me) => (me.xmasGifts || 0) > 0 && !me.inv["선물 꾸러미"] },
  { ch: 447, id: "babyfeed", late: true, when: () => !!(S.me && S.me.baby && S.me.baby[0]), icon: "우유", text: "아기 먹이기", how: "아기는 집에 있다. 배가 꺼지면 운다. 우유·조 죽·호박죽·쌀밥을 떠먹이자", done: (me) => (me.babyFeeds || 0) > 0 },
  { ch: 446, id: "planemake", late: true, when: () => !!(S.me && S.me.inv["행글라이더"] && S.me.inv["전동기"]), icon: "경비행기", text: "경비행기 발명하기", craft: "경비행기", how: "행글라이더 1, 전동기 1, 쇠 2, 전지 2, 돌도끼. 출근길 창밖으로 보던 비행기를 이번엔 내가 몬다", done: (me) => !!me.inv["경비행기"] || (me.planeFlights || 0) > 0 },
  { ch: 446, id: "planefly", late: true, when: () => !!(S.me && S.me.inv["경비행기"] && S.me.inv["전지"]), icon: "경비행기", text: "경비행기로 날아 보기", how: "둘레가 트인 너른 풀밭에서 전지 하나로 뜬다. 곁 사람 하나를 태울 수 있다. 내릴 곳도 들판이어야 안전하다", done: (me) => (me.planeFlights || 0) > 0 },
  { ch: 445, id: "bmulfind", late: true, when: () => !!(S.me && (S.me.bmulHints || []).length), icon: "보물쪽지", text: "보물찾기", how: "보물쪽지를 읽고 그 자리로 가서 판다. 'OO에서 어느 쪽으로 몇 걸음'. 찾으면 조가비가 나오고, 숨긴 사람과 이름을 안다", done: (me) => (me.bmulFound || 0) > 0 },
  { ch: 445, id: "bmulhide", late: true, when: () => !!(S.me && ((S.me.inv["한지"] && S.me.inv["숯"]) || S.me.inv["보물쪽지"]) && (S.me.inv["조가비"] || 0) >= ((S.balance || {})["bmul.shells"] ?? 5)), icon: "보물쪽지", text: "보물 숨기기", craft: "보물쪽지", how: "한지 1, 숯 1로 보물쪽지를 쓰고, 조가비 5개를 묻는다. 이웃이 찾으면 함께 기쁘다", done: (me) => (me.bmulHid || 0) > 0 },
  { ch: 444, id: "jrmake", late: true, when: () => !!(S.me && (S.me.inv["끈"] || 0) >= 2 && S.me.inv["나뭇가지"]), icon: "줄넘기", text: "줄넘기 만들기", craft: "줄넘기", how: "끈 2, 나뭇가지 1. 넘을수록 솜씨가 늘고, 겨울엔 몸이 후끈해진다", done: (me) => !!me.inv["줄넘기"] || (me.jrPlays || 0) > 0 },
  { ch: 444, id: "jrjump", late: true, when: () => !!(S.me && S.me.inv["줄넘기"]), icon: "줄넘기", text: "줄넘기 넘기", how: "기력이 넉넉할 때 줄넘기를 넘자. 곁에 둘 이상 모이면 긴 줄로 '꼬마야 꼬마야' 단체 줄넘기가 된다", done: (me) => (me.jrPlays || 0) > 0 },
  { ch: 443, id: "dosimake", late: true, when: () => !!(S.me && S.me.inv["대나무"] && S.me.inv["쌀밥"]), icon: "도시락", text: "도시락 싸기", craft: "도시락", how: "대나무 1, 쌀밥 1. 상하지 않아 가방에 넣고 다닌다", done: (me) => !!me.inv["도시락"] || (me.dosiEaten || 0) > 0 },
  { ch: 443, id: "dosieat", late: true, when: () => !!(S.me && S.me.inv["도시락"]), icon: "도시락", text: "들에서 도시락 먹기", how: "집·불에서 멀리 나가 일하다 낮에 도시락을 열면 들밥이다. 기력이 다 차고 기쁘다. 김치가 있으면 곁들이고, 곁 사람과 나눈다", done: (me) => (me.dosiOutN || 0) > 0 },
  { ch: 442, id: "gunmake", late: true, when: () => !!(S.me && (S.me.inv["쇠"] || 0) >= 2 && S.me.inv["화약"]), icon: "엽총", text: "엽총 만들기", craft: "엽총", how: "쇠 2, 장작 1, 끈 1, 불 곁에서. 화약을 알면 만들 수 있다. 호랑이도 두 방이면 쓰러진다", done: (me) => !!me.inv["엽총"] || (me.gunShots || 0) > 0 },
  { ch: 442, id: "gunammo", late: true, when: () => !!(S.me && S.me.inv["엽총"] && S.me.inv["화약"] && S.me.inv["쇠"]), icon: "탄약", text: "탄약 재기", craft: "탄약", how: "화약 1, 쇠 1 → 4알. 한 번 쏘면 다시 재는 데 8초. 비 오는 날엔 불발하기 쉽다", done: (me) => !!me.inv["탄약"] || (me.gunShots || 0) > 0 },
  { ch: 442, id: "gunshoot", late: true, when: () => !!(S.me && S.me.inv["엽총"] && S.me.inv["탄약"]), icon: "엽총", text: "엽총으로 사냥하기", animal: ["deer", "rabbit", "boar", "pheasant"], how: "짐승에게 25m 안으로 살금살금 다가가 쏜다. 총소리에 둘레 짐승이 다 흩어지니 한 방에 맞히자. 밤에 호랑이가 다가오면 쏘아 쫓는다", done: (me) => (me.gunShots || 0) > 0 },
  { ch: 441, id: "pysbuild", late: true, when: () => !!(S.me && (S.me.inv["장작"] || 0) >= 4 && S.me.inv["끈"]), icon: "평상", text: "마당에 평상 놓기", craft: "평상", how: "장작 6, 끈 2, 돌도끼. 집 곁에 널찍한 나무 마루를 놓는다. 여름엔 앉아만 있어도 더위가 식는다", done: (me) => myStructs().some((st) => st[1] === "평상") || (me.pysChats || 0) > 0 },
  { ch: 441, id: "pyschat", late: true, when: () => myStructs().some((st) => st[1] === "평상"), icon: "평상", text: "평상에서 이야기꽃 피우기", how: "해 질 녘 평상에 앉아 있으면 이웃이 모여든다 (여름밤엔 주민도 온다). 둘러앉아 이야기꽃을 피우면 모두 기쁘고 서로 이름을 안다. 여름밤엔 평상에서 자도 시원하다", done: (me) => (me.pysChats || 0) > 0 },
  { ch: 440, id: "bucketmake", late: true, when: () => !!(S.me && S.me.inv["한지"] && S.me.inv["숯"]), icon: "버킷리스트", text: "버킷리스트 적기", craft: "버킷리스트", how: "한지 1, 숯 1. 회사 다닐 땐 '언젠가'라고만 했던 것들을 적는다", done: (me) => !!me.inv["버킷리스트"] || (me.bucket || []).length > 0 },
  { ch: 440, id: "bucketread", late: true, when: () => !!(S.me && S.me.inv["버킷리스트"]), icon: "버킷리스트", text: "꿈 다섯 개 적기", how: "버킷리스트를 펼치면 아직 못 해 본 꿈 다섯이 적힌다", done: (me) => (me.bucket || []).length > 0 },
  { ch: 440, id: "bucketone", late: true, when: () => !!(S.me && (S.me.bucket || []).length), icon: "버킷리스트", text: "버킷리스트 한 줄 지우기", how: "적어 둔 꿈 하나를 이루자. 이룰 때마다 가슴이 벅차고 기력이 찬다", done: (me) => (me.bucketGot || 0) > 0 },
  { ch: 439, id: "bandit", late: true, when: () => !!(S.me && (S.me.bdtSeen || 0) > 0), icon: "조가비", text: "산적에게서 살아 돌아오기", how: "조가비를 잔뜩 지니고 외딴 들판을 혼자 걸으면 복면 산적이 길을 막는다. 조금 내주거나, 뛰어서 따돌리거나, 창과 방패로 맞서자. 파출소 둘레엔 얼씬도 않는다", done: (me) => (me.bdtPaid || 0) + (me.bdtFled || 0) + (me.bdtBeaten || 0) > 0 && !me.bdtWarn },
  { ch: 438, id: "bdaymake", late: true, when: () => !!(S.me && S.me.inv["가루"] && S.me.inv["알"] && S.me.inv["밀초"]), icon: "생일 케이크", text: "생일 케이크 굽기", craft: "생일 케이크", item: "생일 케이크", n: 1, how: "가루 2, 알 2, 꿀 1, 밀초 1. 불 곁에서 굽는다. 이 땅에 깨어난 날이 해마다 생일이다", done: (me) => (me.bdayMade || 0) > 0 || (me.bdayWishes || 0) > 0 },
  { ch: 438, id: "bdayblow", late: true, when: () => !!(S.me && S.me.inv["생일 케이크"]), icon: "생일 케이크", text: "생일날 촛불 불기", how: "생일날 케이크를 먹으며 촛불을 불면 소원을 빈다. 곁 사람과 한 조각씩 나눈다. 생일엔 아는 이웃이 축하하러 온다", done: (me) => (me.bdayWishes || 0) > 0 },
  { ch: 437, id: "hwmopen", late: true, when: () => !!(S.me && homeStruct() && recipes[homeStruct()[1]].place === "shelter" && !(homeStruct()[5] || {})["집들이"]), icon: "열매", text: "집들이 열기", how: "집 안에서 먹을 것 셋으로 상을 차리면 이웃이 모여든다. 손님은 끈 한 타래(술술 풀리라고)를 들고 온다. 사람 온기가 밴 집은 한동안 덜 춥다", done: (me) => (me.hwmHeld || 0) > 0 && !(me.hwm || []).length },
  { ch: 436, id: "capbuild", late: true, when: () => !!(S.me && (S.me.inv["토기"] || 0) >= 2 && S.me.inv["한지"]), icon: "타임캡슐", text: "타임캡슐 묻기", craft: "타임캡슐", how: "토기 2, 한지 1, 끈 1, 돌괭이. 집 곁에 구덩이를 파고 항아리를 놓는다", done: (me) => myStructs().some((st) => st[1] === "타임캡슐") || (me.capSealed || 0) > 0 },
  { ch: 436, id: "capseal", late: true, when: () => myStructs().some((st) => st[1] === "타임캡슐"), icon: "타임캡슐", text: "소중한 것 넣고 봉하기", how: "사진·편지·진주 같은 소중한 것을 넣고 봉한다 (물건을 골라 넣을 수도 있다). 열두 날 뒤에야 연다. 묻힌 것은 도둑도 못 건드린다", done: (me) => (me.capSealed || 0) > 0 },
  { ch: 436, id: "capopen", late: true, when: () => !!(S.me && (S.me.capSealed || 0) > 0), icon: "타임캡슐", text: "타임캡슐 열기", how: "날이 차면 말뚝 곁이 반짝인다. 그때의 나를 만나러 가자", done: (me) => (me.capOpened || 0) > 0 || (me.capOthers || 0) > 0 },
  { ch: 435, id: "avasafe", late: true, when: () => !!(S.me && ((S.me.avaSeen || 0) > 0 || (S.wx && (S.wx.snowDeep || 0) >= ((S.balance || {})["ava.snow"] ?? 60)))), icon: "넉가래", text: "눈사태에서 살아남기", how: "눈이 깊이 쌓인 겨울, 벼랑 밑에서 쩌억 소리가 나면 푸른 점선 밖으로 얼른 물러서자. 묻히면 눈을 헤치고, 묻힌 이웃은 넉가래로 파낸다", done: (me) => (me.avaDodged || 0) > 0 || (me.avaFreed || 0) > 0 || (me.avaDug || 0) > 0 },
  { ch: 434, id: "racebuild", late: true, when: () => !!(S.me && S.me.inv["삼베"] && S.me.inv["쪽물"]), icon: "청백기", text: "청백기 꽂기", craft: "청백기", how: "나뭇가지 4, 삼베 1, 쪽물 1. 파랑·하양 깃발을 출발선에 꽂는다. 동쪽이 탁 트인 곳이 좋다", done: (me) => myStructs().some((st) => st[1] === "청백기") },
  { ch: 434, id: "racerun", late: true, when: () => myStructs().some((st) => st[1] === "청백기"), icon: "청백기", text: "운동회 달리기 한 판", how: "청백기 곁에 이웃이 모이면 시합을 연다. 땅! 동쪽 결승선까지 달린다 (뛰기). 1등은 상, 뛸수록 덜 지친다", done: (me) => (me.raceRuns || 0) > 0 && !(me.races || []).length },
  { ch: 426, id: "splint", late: true, when: () => !!(S.me && ((S.me.inv["나뭇가지"] || 0) >= 2 && S.me.inv["끈"] || (S.me.bone || 0) > 0)), icon: "부목", text: "부목 만들어 두기", craft: "부목", done: (me) => (me.boneSplints || 0) > 0 || (!((me.bone || 0) > 0) && (me.inv["부목"] || 0) >= 1), how: "나뭇가지 2, 끈 1. 빙판에 넘어지거나 짐승에게 크게 받히면 뼈가 부러져 다리를 전다. 부목을 대면 덜 절고 뼈가 빨리 붙는다. 다친 이웃에게도 대 줄 수 있다" },
  { ch: 425, id: "goatpen", late: true, when: () => !!(S.me && (S.me.inv["새끼 염소"] || S.structs.find((x) => x[1] === "염소 우리" && x[4] === S.me.id))), icon: "염소 우리", text: "염소 우리 치기", craft: "염소 우리", how: "봄·여름 바위에서 돌을 줍다 보면 어미 잃은 새끼 염소가 따라온다. 나뭇가지 6, 끈 2, 돌 2로 집 곁에 우리를 친다", done: () => !!S.structs.find((x) => x[1] === "염소 우리" && x[4] === S.me.id) },
  { ch: 425, id: "goatput", late: true, when: () => !!(S.me && S.me.inv["새끼 염소"] && S.structs.find((x) => x[1] === "염소 우리" && x[4] === S.me.id)), icon: "새끼 염소", text: "새끼 염소를 우리에 넣기", how: "우리 곁에서 넣는다", done: (me) => (me.goatPut || 0) > 0 },
  { ch: 425, id: "goatmilk", late: true, when: () => !!(S.me && S.structs.find((x) => x[1] === "염소 우리" && x[4] === S.me.id) && ((S.structs.find((x) => x[1] === "염소 우리" && x[4] === S.me.id)[5] || {})["염소"] || 0) > 0), icon: "우유", text: "꼴 먹이고 젖 짜기", how: "구유에 마른풀·솔잎·나물·열매·고사리를 넣어 두면 날이 밝을 때마다 꼴을 먹은 염소 한 마리에 우유 하나. 우유 2, 소금 1로 오래 가는 치즈를 만든다", done: (me) => (me.goatMilked || 0) > 0 },
  { ch: 424, id: "votebox", late: true, when: () => !!(S.me && S.me.village), icon: "투표함", text: "투표함 놓기", craft: "투표함", how: "장작 2, 한지 2, 먹 1로 마을 깃발 둘레에 놓는다. 한 철에 한 번 이장 선거를 연다", done: () => S.structs.some((x) => x[1] === "투표함" && x[4] === S.me.id) },
  { ch: 424, id: "votecast", late: true, when: () => !!(S.me && S.me.village) && S.structs.some((x) => x[1] === "투표함" && x[4] === S.me.id), icon: "투표함", text: "이장 선거 열고 한 표", how: "투표함 곁에서 선거를 열고 한 표를 던진다. 주민은 저마다 가장 믿는 마을 사람을 뽑는다. 이장이 되면 날마다 수고비를 받고, 마을에서 사람을 쫓아낼 수도 있다", done: (me) => (me.voteCast || 0) > 0 },
  { ch: 423, id: "brush", late: true, when: () => !!(S.me && (S.me.inv["칫솔"] || S.me.inv["대나무"]) && ((S.me.teeth || 0) >= 20 || (S.me.ache || 0) > 0)), icon: "칫솔", text: "칫솔로 이 닦기", craft: "칫솔", how: "대나무 1, 마른풀 1로 만든다. 엿·꿀·약과 같은 단것이 이에 끼면 아침에 치통이 온다 (아프면 먹어도 배가 덜 찬다). 소금을 찍어 닦으면 말끔하다", done: (me) => (me.teethBrushes || 0) > 0 },
  { ch: 422, id: "gobuild", late: true, when: () => !!(S.me && ((S.me.inv["조가비"] || 0) >= 10 || S.structs.some((x) => x[1] === "바둑판" && x[4] === S.me.id))), icon: "바둑판", text: "바둑판 놓기", craft: "바둑판", how: "장작 2, 돌 5, 조가비 10, 숯 1로 이웃 곁에 놓는다. 숯으로 열아홉 줄, 흑돌은 숯 먹인 조약돌, 백돌은 조가비", done: () => S.structs.some((x) => x[1] === "바둑판" && x[4] === S.me.id) },
  { ch: 422, id: "goplay", late: true, when: () => S.structs.some((x) => x[1] === "바둑판" && x[4] === S.me.id), icon: "바둑판", text: "이웃과 바둑 한 판", how: "바둑판 곁에서 한 판 두자고 하면 곁 사람과 마주 앉는다. 아무도 없으면 가까운 이웃을 불러온다. 자리를 뜨면 판이 깨진다", done: (me) => (me.goGames || 0) > 0 },
  { ch: 421, id: "irnpress", late: true, when: () => !!(S.me && (S.me.inv["다리미"] || S.me.inv["쇠"]) && ["가죽옷", "삼베옷", "명주옷", "곰가죽 옷", "솜옷"].some((k) => S.me.inv[k])), icon: "다리미", text: "다리미로 옷 다리기", craft: "다리미", how: "쇠 1, 장작 1, 돌 1로 만든다. 타는 불 곁에서 숯불을 담아 입은 옷을 다리면 한동안 몸이 덜 식고, 반듯한 차림에 이웃이 믿음을 준다. 숯을 담으면 더 오래 간다", done: (me) => (me.irnUses || 0) > 0 },
  { ch: 420, id: "polbuild", late: true, when: () => !!(S.me && (S.me.inv["포승줄"] || S.structs.some((x) => x[1] === "파출소" && x[4] === S.me.id))), icon: "파출소", text: "파출소 짓기", craft: "파출소", how: "돌 8, 장작 4, 진흙 4, 포승줄 1로 마을 어귀에 짓는다. 곁에선 도둑이 손을 빼고, 수배된 사람은 앞을 지나다 붙잡힌다", done: () => S.structs.some((x) => x[1] === "파출소" && x[4] === S.me.id) },
  { ch: 419, id: "shdmake", late: true, when: () => !!(S.me && (S.me.inv["방패"] || S.me.inv["가죽"] && S.me.inv["장작"] >= 2)), icon: "방패", text: "방패 엮기", craft: "방패", item: "방패", n: 1, how: "장작 2, 가죽 1, 끈 2로 엮는다. 지니고 다니면 짐승이 칠 때 반쯤은 막아 내고, 호랑이도 움찔해 물러난다. 세 번 막으면 쪼개진다" },
  { ch: 418, id: "pdfly", late: true, night: true, when: () => !!(S.me && (S.me.inv["풍등"] || S.me.inv["한지"] >= 2 && S.me.inv["밀랍"])), icon: "풍등", text: "풍등 띄우기", craft: "풍등", how: "한지 2, 대나무 1, 밀랍 1로 만든다. 어두울 때 쓰면 소원을 빌며 밤하늘로 띄운다. 마른 날엔 떨어진 불씨가 산불이 될 수 있다", done: (me) => (me.pdFlown || 0) > 0 },
  { ch: 417, id: "popbuild", late: true, when: () => !!(S.me && (S.me.inv["쇠"] >= 2 || S.structs.some((x) => x[1] === "뻥튀기 기계" && x[4] === S.me.id))), icon: "뻥튀기 기계", text: "뻥튀기 기계 짓기", craft: "뻥튀기 기계", how: "쇠 2, 장작 2, 돌 4로 집 곁에 짓는다", done: () => S.structs.some((x) => x[1] === "뻥튀기 기계" && x[4] === S.me.id) },
  { ch: 417, id: "popbang", late: true, when: () => !!(S.me && S.structs.some((x) => x[1] === "뻥튀기 기계" && x[4] === S.me.id)), icon: "뻥튀기", text: "뻥튀기 튀기기", how: "기계 곁에서 낟알 1과 장작 1을 넣고 돌린다. 펑! 소리에 호랑이는 달아나고 이웃은 몰려와 한 줌씩 얻어먹는다", done: (me) => (me.popBangs || 0) > 0 },
  { ch: 416, id: "scaleweigh", late: true, when: () => !!(S.me && (S.me.inv["저울"] || S.me.inv["토기"] >= 2 && S.me.inv["끈"] >= 2)), icon: "저울", text: "저울 만들어 몸 달아 보기", craft: "저울", how: "장작 1, 끈 2, 토기 2, 돌 1로 접시저울을 만든다. 가판 주인이 지니면 제값을 받고 손님이 멀리서도 온다. 쓰면 제 몸을 단다", done: (me) => (me.scaleWeighs || 0) > 0 },
  { ch: 415, id: "ytnburn", late: true, when: () => !!(S.me && (S.me.inv["연탄"] || S.me.inv["석탄"] && S.me.inv["진흙"])), icon: "연탄", text: "연탄 찍어 불에 넣기", craft: "연탄", how: "석탄 1, 진흙 1로 연탄 세 장을 찍는다. 타는 불에 넣으면 연기 없이 오래 탄다. 지붕 아래선 연탄가스 조심", done: (me) => (me.ytnBurned || 0) > 0 },
  { ch: 415, id: "ytngrit", late: true, when: () => !!(S.me && S.me.inv["연탄재"] && S.wx && S.wx.ice), icon: "연탄재", text: "빙판에 연탄재 뿌리기", how: "다 탄 연탄은 새 연탄을 넣을 때 꺼내진다. 언 길에 부숴 뿌리면 그 둘레는 미끄러지지 않는다", done: (me) => (me.ytnGrits || 0) > 0 },
  { ch: 414, id: "kjjeat", late: true, when: () => !!(S.me && (S.me.inv["김치"] && S.me.inv["두부"] && S.me.inv["생고기"] && S.me.inv["토기"] || S.me.inv["김치찌개"])), icon: "김치찌개", text: "김치찌개 끓여 나눠 먹기", craft: "김치찌개", how: "김치 1, 두부 1, 생고기 1을 토기에 넣고 불 곁에서 끓인다. 곁 사람들과 한 냄비를 나눠 떠먹으면 모두 배가 차고 서로 이름을 안다", done: (me) => (me.kjjEaten || 0) > 0 },
  { ch: 413, id: "saunabuild", late: true, when: () => !!(S.me && (S.me.inv["돌"] || 0) >= 6 && (S.me.inv["진흙"] || 0) >= 3), icon: "찜질방", text: "마을에 찜질방 짓기", craft: "찜질방", how: "돌 12, 진흙 6, 장작 6, 돌도끼. 장작을 때면 안에서 몸이 데워지고 체력이 빨리 돌고 동상도 빨리 풀린다", done: (me) => (me.saunaBuilt || 0) > 0 || (me.saunaFires || 0) > 0 },
  { ch: 413, id: "saunafire", late: true, when: () => S.structs.some((st) => st[1] === "찜질방") && !!(S.me && (S.me.inv["장작"] || 0) >= ((S.balance || {})["sauna.wood"] ?? 3)), icon: "찜질방", text: "찜질방 데워 땀 빼기", how: "아궁이에 장작 3개를 때고 안에 들어가 앉는다. 여럿이 함께면 더 즐겁다", done: (me) => (me.saunaFires || 0) > 0 && (me.saunaSecs || 0) > 30 },
  { ch: 412, id: "ldrmake", late: true, when: () => !!(S.me && (S.me.inv["장작"] || 0) >= 2 && S.me.inv["끈"]), icon: "사다리", text: "사다리 만들기", craft: "사다리", how: "장작 4, 끈 2, 돌도끼. 곁 나무에 걸고 오르면 맹수가 못 닿는다. 감도 더 잘 따고 지붕 눈도 빨리 쓴다", done: (me) => (me.ldrMade || 0) > 0 || (me.ldrClimbs || 0) > 0 },
  { ch: 412, id: "ldrclimb", late: true, when: () => !!(S.me && S.me.inv["사다리"]), icon: "사다리", text: "사다리 걸고 나무에 올라 보기", how: "나무 곁에서 사다리를 걸고 오른다. 호랑이를 만나면 이렇게 피하자. 걸음을 옮기면 내려온다", done: (me) => (me.ldrClimbs || 0) > 0 },
  { ch: 411, id: "htkeat", late: true, when: () => !!(S.me && ((S.me.inv["가루"] || 0) >= 2 && S.me.inv["꿀"] && S.me.inv["들기름"] || S.me.inv["호떡"])), icon: "호떡", text: "호떡 구워 먹기", craft: "호떡", how: "가루 2, 꿀 1, 들기름 1을 불 곁에서 굽는다 (4개). 겨울이나 밤 바깥에서 먹으면 몸이 확 녹는다. 갓 구운 건 꿀이 뜨겁다", done: (me) => (me.htkEaten || 0) > 0 },
  { ch: 410, id: "divemake", late: true, when: () => !!(S.me && S.me.inv["유리"] && S.me.inv["가죽"]), icon: "물안경", text: "물안경 만들기", craft: "물안경", how: "유리 1, 가죽 1, 끈 1. 강물 곁에서 잠수해 조가비를 건지고 가끔 진주를 찾는다", done: (me) => (me.diveMade || 0) > 0 || (me.diveCount || 0) > 0 },
  { ch: 410, id: "divego", late: true, season: ["봄", "여름", "가을"], when: () => !!(S.me && S.me.inv["물안경"]), icon: "진주", text: "강바닥 잠수해 진주 찾기", how: "물안경을 지니고 강물 곁에서 잠수한다. 겨울·흙탕물·밤엔 못 들어간다. 진주는 비싸게 팔리고 선물하면 크게 고마워한다", done: (me) => (me.diveCount || 0) > 0 },
  { ch: 409, id: "tpfill", late: true, when: () => !!(S.me && (S.me.inv["탕파"] || S.me.inv["토기"] && S.me.inv["가죽"])), icon: "탕파", text: "탕파에 뜨거운 물 채우기", craft: "탕파", how: "토기 1, 가죽 1, 끈 1로 만든다. 타는 불 곁에서 끓는 물을 채우면 한동안 안고 있는 동안 몸이 덜 식는다", done: (me) => (me.tpFills || 0) > 0 },
  { ch: 408, id: "gpbake", late: true, when: () => !!(S.me && (S.me.inv["가루"] || 0) >= 2 && S.me.inv["소금"]), icon: "건빵", text: "건빵 구워 두기", craft: "건빵", how: "가루 2, 소금 1을 불 곁에서 굽는다 (6개). 썩지 않고, 배가 거의 비면 잠든 사이에도 저절로 꺼내 씹는다", done: (me) => (me.gpMade || 0) > 0 },
  { ch: 407, id: "vaultbuild", late: true, when: () => !!(S.me && S.me.inv["자물쇠"] && (S.me.inv["쇠"] || 0) >= 2 && (S.me.inv["조가비"] || 0) >= 10), icon: "금고", text: "마을에 금고 세우기", craft: "금고", how: "돌 8, 쇠 2, 장작 4, 자물쇠 1, 돌도끼. 조가비를 맡기면 도둑도 못 털고, 어느 금고에서든 찾고, 날마다 이자가 붙는다", done: (me) => (me.vaultBuilt || 0) > 0 || (me.vaultPuts || 0) > 0 },
  { ch: 407, id: "vaultput", late: true, when: () => !!(S.me && (S.me.inv["조가비"] || 0) > ((S.balance || {})["vault.keep"] ?? 5) && S.structs.some((st) => st[1] === "금고")), icon: "조가비", text: "금고에 조가비 맡기기", how: "금고 곁에서 맡긴다. 가방엔 다섯 개만 남긴다. 유언장으로 이을 사람을 정해 두면 죽어도 그 사람 몫이 된다", done: (me) => (me.vaultPuts || 0) > 0 },
  { ch: 406, id: "maskmake", late: true, when: () => !!(S.me && S.me.inv["유리"] && (S.me.inv["숯"] || 0) >= 2 && S.me.inv["가죽"]), icon: "방독면", text: "방독면 만들기", craft: "방독면", how: "가죽 1, 유리 1, 숯 2, 끈 1. 지니면 황사를 막고 산불 연기·연탄가스를 덜 먹고 돌림병도 덜 옮는다. 숯 통이 다 닳으면 숯을 넣는다", done: (me) => (me.maskMade || 0) > 0 },
  { ch: 405, id: "flrfire", late: true, when: () => !!(S.me && (S.me.inv["화약"] && S.me.inv["대나무"] && S.me.inv["한지"] || S.me.inv["신호탄"])), icon: "신호탄", text: "신호탄 쏘아 올리기", craft: "신호탄", how: "화약 1, 한지 1, 대나무 1 (2개). 불 곁·횃불·라이터로 쏜다. 하늘에 붉은 불덩이가 90초 타며 아래 호랑이를 쫓고, 600m 안 사람이 보고, 250m 안 주민이 밤에도 달려온다", done: (me) => (me.flrFired || 0) > 0 },
  { ch: 404, id: "mdueat", late: true, when: () => !!(S.me && ((S.me.inv["가루"] || 0) >= 2 && S.me.inv["생고기"] && S.me.inv["김치"] && S.me.inv["시루"] || S.me.inv["만두"])), icon: "만두", text: "만두 빚어 쪄 먹기", craft: "만두", how: "가루 2, 생고기 1, 김치 1을 시루에 불 곁에서 찐다 (4개). 먹으면 속이 데워지고 곁 사람과 나눠 먹는다", done: (me) => (me.mduEaten || 0) > 0 },
  { ch: 404, id: "nmeat", late: true, when: () => !!(S.me && ((S.me.inv["메밀가루"] || 0) >= 2 && S.me.inv["동치미"] && S.me.inv["얼음덩이"] || S.me.inv["냉면"])), icon: "냉면", text: "냉면 말아 먹기", craft: "냉면", how: "메밀가루 2, 동치미 1, 얼음덩이 1. 먹으면 더위가 쑥 내려간다", done: (me) => (me.nmEaten || 0) > 0 },
  { ch: 403, id: "ctwbuild", late: true, when: () => !!(S.me && (S.me.inv["돌"] || 0) >= 4 && S.me.inv["쇠"] && S.me.inv["유리"]), icon: "시계탑", text: "마을에 시계탑 세우기", craft: "시계탑", how: "돌 8, 장작 6, 쇠 3, 구리 2, 유리 1, 돌도끼. 해 지기 전과 동틀 때 종이 울려 200m 안 사람에게 알린다", done: (me) => (me.ctwBuilt || 0) > 0 },
  { ch: 402, id: "cargosend", late: true, when: () => !!(S.me && S.me.railAt && (S.me.inv["석탄"] || S.me.inv["장작"])), icon: "정거장", text: "화물칸으로 짐 부치기", how: "정거장 곁에서 가방에 가장 많은 짐을 이어진 정거장 승강장으로 부친다. 땔감은 타는 값의 절반. 누구든 그 승강장에서 찾아갈 수 있다", done: (me) => (me.cargoSent || 0) > 0 || (me.cargoGot || 0) > 0 },
  { ch: 401, id: "bsueat", late: true, when: () => !!(S.me && S.me.inv["얼음덩이"] && S.me.inv["팥"] && S.me.inv["꿀"]) || !!(S.me && S.me.inv["팥빙수"]), icon: "팥빙수", text: "팥빙수 만들어 먹기", craft: "팥빙수", how: "얼음덩이 1, 팥 1, 꿀 1, 돌도끼. 더위가 쑥 내려간다. 곁 사람과 숟가락을 나누면 그들도 시원하다", done: (me) => (me.bsuEaten || 0) > 0 },
  { ch: 400, id: "railbuild", late: true, when: () => !!(S.me && (S.me.inv["쇠"] || 0) >= 4 && (S.me.inv["돌"] || 0) >= 3), icon: "정거장", text: "정거장 짓기", craft: "정거장", how: "쇠 6, 장작 6, 돌 6, 구리 2, 돌도끼. 2km 안에 정거장이 둘이면 철길로 이어진다", done: (me) => (me.railBuilt || 0) > 0 },
  { ch: 400, id: "railride", late: true, when: () => !!(S.me && S.me.railAt && (S.me.inv["석탄"] || S.me.inv["장작"])), icon: "정거장", text: "기차 타고 다른 정거장으로", how: "정거장 곁에서 석탄(800m에 하나)이나 장작(250m에 하나)을 넣고 탄다. 곁에 선 사람도 함께 탄다", done: (me) => (me.railRides || 0) > 0 },
  { ch: 399, id: "bootmake", late: true, when: () => !!(S.me && (S.me.inv["가죽"] || 0) >= 2 && S.me.inv["들기름"]), icon: "가죽 장화", text: "가죽 장화 만들기", craft: "가죽 장화", item: "가죽 장화", n: 1, how: "가죽 3, 들기름 1, 끈 2, 돌도끼. 독사·진드기가 덜 물고 빙판에 덜 미끄러지며 진창에서도 안 느려진다", done: (me) => (me.bootMade || 0) > 0 || !!me.inv["가죽 장화"] },
  { ch: 398, id: "thermomake", late: true, when: () => !!(S.me && S.me.inv["유리"] && S.me.inv["소주"]), icon: "온도계", text: "온도계 만들기", craft: "온도계", item: "온도계", n: 1, how: "유리 1, 소주 1, 대나무 1, 돌도끼. 지니면 몸이 식을 때 몇 분 뒤 얼어 쓰러지는지 보인다", done: (me) => (me.thermoMade || 0) > 0 || !!me.inv["온도계"] },
  { ch: 397, id: "dgbuild", late: true, when: () => !!(S.me && (S.me.inv["돌"] || 0) >= 3 && S.me.inv["장작"]), icon: "뒷간", text: "집 곁에 뒷간 짓기", craft: "뒷간", how: "장작 3, 돌 4, 마른풀 3, 돌도끼. 곁 60m에 사는 사람은 돌림병이 덜 옮고 덜 앓는다", done: (me) => (me.dgBuilt || 0) > 0 || myStructs().some((st) => st[1] === "뒷간") },
  { ch: 397, id: "dgscoop", late: true, when: () => S.structs.some((st) => st[1] === "뒷간" && ((st[5] || {})["똥"] || 0) >= ((S.balance || {})["dg.per"] ?? 2)), icon: "거름", text: "뒷간 퍼내 거름 얻기", how: "날마다 새벽이면 곁 사람 수만큼 똥이 찬다. 두 통마다 거름 하나. 밭에 뿌리면 땅심이 오른다", done: (me) => (me.dgScoops || 0) > 0 },
  { ch: 396, id: "gmjmake", late: true, when: () => !!(S.me && (S.me.inv["박"] || 0) >= 2 && S.me.inv["삼베"]), icon: "박 구명조끼", text: "박 구명조끼 만들기", craft: "박 구명조끼", item: "박 구명조끼", n: 1, how: "박 3, 삼베 2, 끈 2, 돌도끼. 지니면 물에 뜬다. 홍수 물살·살얼음에 빠져도 크게 다치지 않는다", done: (me) => (me.gmjMade || 0) > 0 || !!me.inv["박 구명조끼"] },
  { ch: 395, id: "ajmmake", late: true, when: () => !!(S.me && (S.me.inv["쇠"] || 0) >= 2 && S.me.inv["가죽"]), icon: "안전모", text: "안전모 만들어 쓰기", craft: "안전모", item: "안전모", n: 1, how: "쇠 2, 가죽 1, 끈 1, 돌도끼. 우박·고드름·산사태 돌·지진 서까래에 훨씬 덜 다친다", done: (me) => (me.helmMade || 0) > 0 || !!me.inv["안전모"] },
  { ch: 394, id: "glmake", late: true, when: () => !!(S.me && (S.me.inv["대나무"] || 0) >= 2 && S.me.inv["삼베"]), icon: "행글라이더", text: "행글라이더 만들기", craft: "행글라이더", item: "행글라이더", n: 1, how: "대나무 4, 삼베 3, 끈 3, 돌도끼. 망루 위나 바위 끝에서 뛰어내리면 90m를 날아 내려간다", done: (me) => (me.glMade || 0) > 0 || !!me.inv["행글라이더"] },
  { ch: 394, id: "glfly", late: true, when: () => !!(S.me && S.me.inv["행글라이더"]) && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.5 && !(S.wx && (S.wx.w === "rain" || S.wx.w === "storm")), icon: "행글라이더", text: "높은 데서 뛰어내려 날기", how: "망루 위나 바위·벼랑 끝으로 가서 집 쪽이나 강 건너로 난다. 나는 동안엔 호랑이도 못 닿는다", done: (me) => (me.glFlights || 0) > 0 },
  { ch: 393, id: "carmake", late: true, when: () => !!(S.me && (S.me.inv["쇠"] || 0) >= 5 && (S.me.inv["구리"] || 0) >= 2), icon: "증기 자동차", text: "증기 자동차 만들기", craft: "증기 자동차", item: "증기 자동차", n: 1, how: "쇠 5, 구리 2, 장작 4, 가죽 1, 토기 1, 돌도끼. 들판에서 두 배, 돌길에서 세 배 가깝게 빠르고 짐도 열 개 더 싣는다", done: (me) => (me.carMade || 0) > 0 || !!me.inv["증기 자동차"] },
  { ch: 393, id: "cardrive", late: true, when: () => !!(S.me && S.me.inv["증기 자동차"] && (S.me.carFuel > 0 || S.me.inv["석탄"] || S.me.inv["장작"])), icon: "증기 자동차", text: "증기 자동차로 50m 달리기", how: "석탄 하나면 600m, 장작은 180m. 숲·물·바위에선 내린다", done: (me) => (me.carDist || 0) >= 50 },
  { ch: 392, id: "grambuild", late: true, when: () => !!(S.me && (S.me.inv["구리"] || 0) >= 2 && S.me.inv["쇠"]), icon: "축음기", text: "집 곁에 축음기 놓기", craft: "축음기", how: "구리 2, 쇠 1, 장작 2, 토기 1, 돌도끼. 태엽을 감으면 노래가 흐른다", done: (me) => (me.gramBuilt || 0) > 0 || myStructs().some((st) => st[1] === "축음기") },
  { ch: 392, id: "gramwind", late: true, when: () => myStructs().some((st) => st[1] === "축음기"), icon: "축음기", text: "태엽 감고 노래 듣기", how: "곁 사람이 기뻐하고, 밤엔 다가온 호랑이가 사람 소리에 놀라 달아난다", done: (me) => (me.gramWinds || 0) > 0 },
  { ch: 391, id: "radbuild", late: true, when: () => myStructs().some((st) => st[1] === "증기기관") && !!(S.me && (S.me.inv["쇠"] || 0) >= 3 && (S.me.inv["구리"] || 0) >= 2), icon: "라디에이터", text: "증기기관 김으로 라디에이터 달기", craft: "라디에이터", how: "쇠 3, 구리 2, 토기 1, 돌도끼. 증기기관 25m 안 집 곁에 세우면 불 없이도 곁이 따뜻하다", done: (me) => (me.radBuilt || 0) > 0 || myStructs().some((st) => st[1] === "라디에이터") },
  { ch: 391, id: "radwarm", late: true, when: () => myStructs().some((st) => st[1] === "라디에이터" && (st[5] || {})["따뜻"]), icon: "라디에이터", text: "뜨끈한 라디에이터 곁에서 몸 녹이기", how: "증기기관에 땔감이 있으면 쇠 관이 달아오른다. 곁에 서면 불 곁처럼 데워진다", done: (me) => (me.radSecs || 0) > 0 },
  { ch: 390, id: "lockmake", late: true, when: () => !!(S.me && S.me.inv["쇠"] && S.me.inv["구리"]), icon: "자물쇠", text: "자물쇠 만들어 가방 잠그기", craft: "자물쇠", item: "자물쇠", n: 1, how: "쇠 1, 구리 1, 끈 1, 돌도끼. 지니고 있으면 도둑이 주머니를 뒤져도 대개 걸쇠에 막힌다", done: (me) => (me.lockMade || 0) > 0 || !!me.inv["자물쇠"] },
  { ch: 389, id: "pressbuild", late: true, when: () => !!(S.me && (S.me.inv["쇠"] || 0) >= 2 && S.me.inv["구리"]), icon: "인쇄기", text: "인쇄기 세우기", craft: "인쇄기", how: "쇠 2, 구리 1, 장작 4, 돌 2, 돌도끼. 한지와 먹으로 신문을 찍는다", done: (me) => (me.pressBuilt || 0) > 0 || myStructs().some((st) => st[1] === "인쇄기") },
  { ch: 389, id: "newsprint", late: true, when: () => myStructs().some((st) => st[1] === "인쇄기") && !!(S.me && S.me.inv["한지"] && S.me.inv["먹"]), icon: "신문", text: "「선사 일보」 찍기", how: "인쇄기 곁에서 한지 1장, 먹 1개로 세 부를 찍는다. 한지는 닥 껍질, 먹은 숯으로 만든다", done: (me) => (me.newsPrinted || 0) > 0 },
  { ch: 389, id: "newsread", late: true, when: () => !!(S.me && S.me.inv["신문"]), icon: "신문", text: "신문 읽기", how: "가까운 호랑이가 어느 쪽에 있는지, 다음 철까지 며칠인지, 새 발명과 부고가 실린다. 곁 이웃도 함께 기뻐한다", done: (me) => (me.newsRead || 0) > 0 },
  { ch: 388, id: "lhsbuild", late: true, when: () => !!(S.me && (S.me.inv["돌"] || 0) >= 4 && (S.me.inv["유리"] || 0) >= 2), icon: "등대", text: "집 곁에 등대 세우기", craft: "등대", how: "돌 8, 유리 2, 구리 1, 장작 2, 돌도끼. 밤이나 안개·눈보라 속에 저절로 켜져, 불빛이 닿는 곳에선 길을 잃지 않는다", done: (me) => (me.lhsBuilt || 0) > 0 || myStructs().some((st) => st[1] === "등대") },
  { ch: 388, id: "lhscell", late: true, when: () => myStructs().some((st) => st[1] === "등대" && !((st[5] || {})["전지"]) && !gridNearC(st[2], st[3])) && !!(S.me && S.me.inv["전지"]), icon: "전지", text: "등대에 전지 넣기", how: "전기 길(전봇대) 곁이 아니면 전지로 불을 켠다. 어두워지거나 안개가 끼면 저절로 켜진다", done: (me) => (me.lhsCells || 0) > 0 || (me.lhsLits || 0) > 0 },
  { ch: 387, id: "stmbuild", late: true, when: () => !!(S.me && (S.me.inv["쇠"] || 0) >= 4 && (S.me.inv["구리"] || 0) >= 2), icon: "증기기관", text: "집 곁에 증기기관 세우기", craft: "증기기관", how: "쇠 4, 구리 2, 토기 2, 돌 4, 돌도끼. 강이 얼어도, 바람이 자도, 밤에도 땔감만 넣으면 돌며 전기를 만든다", done: (me) => (me.stmBuilt || 0) > 0 || myStructs().some((st) => st[1] === "증기기관") },
  { ch: 387, id: "stmfeed", late: true, when: () => myStructs().some((st) => st[1] === "증기기관" && !(st[5] || {})["돈다"]) && !!(S.me && (S.me.inv["석탄"] || S.me.inv["장작"])), icon: "석탄", text: "증기기관 아궁이에 땔감 넣기", how: "석탄 하나면 오래, 장작은 짧게 돈다. 피스톤이 칙칙폭폭 굴대를 돌리면 전지가 찬다. 곁은 불 곁처럼 따뜻하다", done: (me) => (me.stmFeeds || 0) > 0 },
  { ch: 387, id: "stmtake", late: true, when: () => myStructs().some((st) => st[1] === "증기기관" && ((st[5] || {})["전지"] || 0) > 0), icon: "전지", text: "증기기관에서 전지 꺼내기", how: "물레 발전기보다 두 배 빨리 찬다. 전봇대를 이으면 전기 길의 뿌리도 된다", done: (me) => (me.stmCells || 0) > 0 },
  { ch: 386, id: "solbuild", late: true, when: () => !!(S.me && (S.me.inv["구리"] || 0) >= 4 && (S.me.inv["유리"] || 0) >= 2), icon: "태양열 조리기", text: "집 곁에 태양열 조리기 세우기", craft: "태양열 조리기", how: "구리 4, 유리 2, 장작 2, 토기 1, 돌도끼. 맑은 낮이면 곁에서 밥·국·구이를 불도 땔감도 없이 짓는다", done: (me) => (me.solBuilt || 0) > 0 || myStructs().some((st) => st[1] === "태양열 조리기") },
  { ch: 386, id: "solcook", late: true, when: () => myStructs().some((st) => st[1] === "태양열 조리기") && !!(S.me && S.me.solLive) && !!cookPick(), icon: "태양열 조리기", text: "햇빛으로 밥 짓기", how: "맑은 낮에 조리기 곁에서 쌀밥·국·구운 고기처럼 불에 짓던 먹을 것을 만든다. 땔감이 들지 않는다", done: (me) => (me.solMeals || 0) > 0 },
  { ch: 385, id: "fbellbuild", late: true, when: () => !!(S.me && (S.me.inv["구리"] || 0) >= 3 && (S.me.inv["토기"] || 0) >= 3 && S.me.inv["밧줄"]), icon: "불종", text: "집 곁에 불종 세우기", craft: "불종", how: "구리 3, 장작 4, 밧줄 1, 토기 3, 돌도끼. 곁 숲에 산불이 붙으면 저절로 땡땡땡 울려 주민들이 물을 들고 불을 끄러 온다", done: (me) => (me.fbellBuilt || 0) > 0 || myStructs().some((st) => st[1] === "불종") },
  { ch: 385, id: "fbellfire", late: true, when: () => myStructs().some((st) => st[1] === "불종" && (st[5] || {})["울림"]), icon: "불종", text: "불종이 울리면 이웃과 산불 끄기", how: "물 토기를 들고 타는 나무에 끼얹자. 종소리를 들은 주민들도 물을 길어 와 함께 끈다", done: (me) => (me.fbellRings || 0) > 0 && ((me.fbellDouses || 0) > 0 || (me.douses || 0) > 0) },
  { ch: 384, id: "willmake", late: true, when: () => !!(S.me && S.me.inv["한지"] && S.me.inv["숯"] && S.me.inv["끈"] && (S.me.mailTo || []).length), icon: "유언장", text: "유언장 쓰기", craft: "유언장", how: "한지 1, 숯 1, 끈 1. 죽으면 끝인 땅이다. 이름 아는 사람을 적어 두면 내가 먼저 갈 때 무덤의 짐이 며칠 동안 그 사람 몫이 되고, 내가 발명한 것 하나도 물려준다", done: (me) => (me.willTo || 0) > 0 || !!me.inv["유언장"] },
  { ch: 384, id: "willwrite", late: true, when: () => !!(S.me && S.me.inv["유언장"] && (S.me.mailTo || []).length), icon: "유언장", text: "유언장에 남길 사람 적기", how: "가장 믿는 이웃의 이름을 적자. 유언장은 가방에 늘 지니고 다닌다", done: (me) => (me.willTo || 0) > 0 },
  { ch: 383, id: "clkmake", late: true, when: () => !!(S.me && S.me.inv["쇠"] && S.me.inv["구리"] && S.me.inv["유리"]), icon: "자명종", text: "자명종 만들기", craft: "자명종", how: "쇠 1, 구리 1, 유리 1, 돌도끼. 맞춰 두고 자면 곁 불이 사그라들 때 깨워 주고(가방에 땔감이 있으면), 동틀 녘 조금 일찍 깨워 아침 일이 빨라진다", done: (me) => (me.clkFires || 0) + (me.clkMornings || 0) > 0 || !!me.inv["자명종"] },
  { ch: 383, id: "clkwake", late: true, night: true, when: () => !!(S.me && S.me.inv["자명종"]), icon: "자명종", text: "자명종 맞추고 하룻밤 자기", how: "밤에 불 곁이나 집에서 E (눈 붙이기). 땔감을 가방에 챙겨 두면 불이 사그라들 때 따르릉 깨워 준다", done: (me) => (me.clkFires || 0) + (me.clkMornings || 0) > 0 },
  { ch: 382, id: "pclmake", late: true, when: () => !!(S.me && S.me.inv["삼베"] && S.me.inv["끈"] && (S.me.mailTo || []).length && mailboxNear(300)), icon: "소포 보자기", text: "소포 보자기 만들기", craft: "소포 보자기", how: "삼베 1, 끈 1. 우체통에서 이름을 아는 사람에게 물건을 싸서 부친다. 멀리 있어도, 지금 없어도 받는다", done: (me) => (me.pclSent || 0) > 0 || !!me.inv["소포 보자기"] },
  { ch: 382, id: "pclsend", late: true, when: () => !!(S.me && S.me.inv["소포 보자기"] && (S.me.mailTo || []).length && mailboxNear(300)), icon: "소포 보자기", text: "우체통에서 이웃에게 소포 부치기", how: "먹을거리를 싸서 부치면 주민은 이튿날 아침 풀어 보고 답례 소포를 부쳐 온다", done: (me) => (me.pclSent || 0) > 0 },
  { ch: 382, id: "pcltake", late: true, when: () => !!(S.me && (S.me.pclIn || 0) > 0 && mailboxNear(300)), icon: "소포 보자기", text: "우체통에서 답례 소포 찾기", how: "어느 우체통에서든 내게 온 소포를 풀 수 있다", done: (me) => (me.pclGot || 0) > 0 },
  { ch: 381, id: "balbuild", late: true, when: () => !!(S.me && (S.me.inv["삼베"] || 0) >= 8 && (S.me.inv["밧줄"] || 0) >= 2 && S.me.inv["소쿠리"] && S.me.inv["쇠"]), icon: "열기구", text: "집 곁에 열기구 짓기", craft: "열기구", how: "삼베 8, 밧줄 2, 소쿠리 1, 쇠 1, 돌도끼. 장작 4개(석탄 2개)를 때면 낮에 집·열차 칸·마을까지 하늘로 건너간다. 나는 동안은 호랑이도 못 닿는다", done: (me) => (me.balBuilt || 0) > 0 || myStructs().some((st) => st[1] === "열기구") },
  { ch: 381, id: "balfly", late: true, when: () => !!(S.me && myStructs().some((st) => st[1] === "열기구") && ((S.me.inv["장작"] || 0) >= ((S.balance || {})["bal.wood"] ?? 4) || (S.me.inv["석탄"] || 0) >= ((S.balance || {})["bal.coal"] ?? 2))) && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.5, icon: "열기구", text: "열기구 타고 하늘을 건너기", how: "열기구 곁에서 갈 곳을 골라 띄운다. 하늘에서 내려다보면 숲속 호랑이가 어디 있는지 보여 이웃에게 외쳐 줄 수 있다", done: (me) => (me.balFlights || 0) > 0 },
  { ch: 380, id: "bagmake", late: true, when: () => !!(S.me && (S.me.inv["솜"] || 0) >= 3 && (S.me.inv["삼베"] || 0) >= 2 && S.me.inv["가죽"]), icon: "침낭", text: "침낭 누비기", craft: "침낭", how: "솜 3, 가죽 1, 삼베 2, 돌도끼. 가방에 있으면 불도 지붕도 없는 바깥에서도 '눈 붙이기'를 할 수 있고, 자는 동안 몸이 훨씬 덜 식는다. 바깥잠은 호랑이가 가까이 오면 깬다", done: (me) => (me.bagMade || 0) > 0 || !!me.inv["침낭"] },
  { ch: 380, id: "bagsleep", late: true, night: true, when: () => !!(S.me && S.me.inv["침낭"]) && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) > 0.45, icon: "침낭", text: "침낭 속에서 하룻밤", how: "해가 지면 '눈 붙이기'. 불 곁이 아니어도, 집에서 멀리 나와 있어도 침낭이면 잘 수 있다", done: (me) => (me.bagNights || 0) > 0 },
  { ch: 379, id: "boardbuild", late: true, when: () => !!(S.me && (S.me.inv["숯"] || 0) >= 2 && (S.me.inv["진흙"] || 0) >= 2 && S.me.inv["조가비"]), icon: "칠판", text: "집 곁에 칠판 세우기", craft: "칠판", how: "장작 3, 숯 2, 진흙 2, 조가비 1, 돌도끼. 곁에 모인 이웃 모두에게 한꺼번에 가르친다", done: (me) => (me.boardBuilt || 0) > 0 || S.structs.some((st) => st[1] === "칠판" && st[4] === me.id) },
  { ch: 379, id: "boardteach", late: true, when: () => !!(S.me && (S.me.mastered || []).length && S.structs.some((st) => st[1] === "칠판" && st[4] === S.me.id)), icon: "칠판", text: "칠판 앞에서 수업하기", how: "칠판을 두드려 이웃을 부르고, 모이면 내가 발명한 것을 한꺼번에 가르친다", done: (me) => (me.classCount || 0) > 0 },
  { ch: 378, id: "rodbuild", late: true, when: () => !!(S.me && (S.me.inv["구리"] || 0) >= 3 && (S.me.inv["쇠"] || 0) >= 2), icon: "피뢰침", text: "집 곁에 피뢰침 세우기", craft: "피뢰침", how: "구리 3, 쇠 2, 장작 2, 돌도끼. 30m 안 벼락을 끌어와 땅으로 흘린다. 벼락 하나에 전지 하나", done: (me) => (me.rodBuilt || 0) > 0 || S.structs.some((st) => st[1] === "피뢰침" && st[4] === me.id) },
  { ch: 378, id: "rodtake", late: true, when: () => S.structs.some((st) => st[1] === "피뢰침" && st[4] === (S.me || {}).id && ((st[5] || {})["전지"] || 0) > 0), icon: "피뢰침", text: "벼락이 채운 전지 꺼내기", how: "폭우가 지나간 뒤 피뢰침 받침에서 전지를 꺼낸다", done: (me) => (me.rodCells || 0) > 0 },
  { ch: 377, id: "kitmake", late: true, when: () => !!(S.me && (S.me.inv["붕대"] || 0) >= 2 && (S.me.inv["약초"] || 0) >= 2 && S.me.inv["소주"]), icon: "구급상자", text: "구급상자 꾸리기", craft: "구급상자", how: "가죽 1, 붕대 2, 약초 2, 소주 1, 돌도끼. 다치면 싸매고 한동안 빨리 낫는다. 곁 다친 이웃을 먼저", done: (me) => (me.kitMade || 0) > 0 || !!me.inv["구급상자"] },
  { ch: 377, id: "kituse", late: true, when: () => !!(S.me && S.me.inv["구급상자"] && (S.me.hp < 100 || curPeople().some((q) => q[0] !== S.me.id && (q[4] & 131072) && dist(q[1], q[2], S.pos.x, S.pos.y) < 30))), icon: "구급상자", text: "상처 싸매기", how: "다친 데가 있거나 곁 이웃이 다쳤으면 구급상자를 열자", done: (me) => (me.kitUses || 0) > 0 },
  { ch: 376, id: "tapbuild", late: true, when: () => !!(S.me && S.me.inv["쇠"] && S.me.inv["대나무"] && S.structs.some((st) => st[1] === "양수기" && st[4] === S.me.id)), icon: "수도", text: "집 앞에 수도 놓기", craft: "수도", how: "쇠 2, 구리 1, 대나무 3, 진흙 2, 돌도끼. 양수기에서 관을 묻어 집 앞까지 끌어온다", done: (me) => (me.tapBuilt || 0) > 0 || S.structs.some((st) => st[1] === "수도" && st[4] === me.id) },
  { ch: 376, id: "tapdraw", late: true, when: () => !!(S.me && S.me.inv["토기"] && S.pos && S.structs.some((st) => st[1] === "수도" && dist(st[2], st[3], S.pos.x, S.pos.y) < 120)), icon: "수도", text: "수도꼭지 틀어 물 받기", how: "빈 토기를 들고 수도 곁에서. 강까지 가지 않아도 된다", done: (me) => (me.tapDraws || 0) > 0 },
  { ch: 375, id: "flashmake", late: true, when: () => !!(S.me && S.me.inv["유리"] && S.me.inv["구리"] && S.me.inv["쇠"] && S.me.inv["전지"]), icon: "손전등", text: "손전등 발명하기", craft: "손전등", how: "유리 1, 구리 1, 쇠 1, 전지 1, 돌도끼. 비에도 물에도 안 꺼지는 불빛. 몸은 못 데운다", done: (me) => (me.flashMade || 0) > 0 || !!me.inv["손전등"] },
  { ch: 375, id: "flashon", late: true, when: () => !!(S.me && S.me.inv["손전등"] && ((S.me.flashLeft || 0) > 0 || S.me.inv["전지"] || S.me.flashOn)), icon: "손전등", text: "손전등 켜 보기", how: "딸깍. 횃불처럼 호랑이가 불빛을 꺼린다. 밤길에 켜고, 날이 밝으면 끄자", done: (me) => (me.flashOns || 0) > 0 },
  { ch: 374, id: "tongmake", late: true, when: () => !!(S.me && S.me.inv["쇠"]), icon: "깡통", text: "깡통 발명하기", craft: "깡통", how: "쇠 1, 돌도끼. 얇게 펴서 둥글게 만다. 한 번에 셋", done: (me) => (me.canMade || 0) > 0 || !!me.inv["깡통"] || !!me.inv["통조림"] || !!me.inv["생선 통조림"] },
  { ch: 374, id: "tongcan", late: true, when: () => !!(S.me && S.me.inv["깡통"] && S.me.inv["소금"] && (S.me.inv["생고기"] || S.me.inv["물고기"])), icon: "통조림", text: "통조림 담그기", craft: "통조림", how: "깡통 1, 생고기(또는 물고기) 1, 소금 1, 불 곁. 한여름에도 상하지 않는다", done: (me) => (me.canMade || 0) > 0 },
  { ch: 374, id: "tongeat", late: true, when: () => !!(S.me && (S.me.inv["통조림"] || S.me.inv["생선 통조림"])), icon: "통조림", text: "통조림 따 먹기", how: "뚜껑을 비틀어 딴다. 빈 깡통은 돌아와 다시 쓴다", done: (me) => (me.canEaten || 0) > 0 },
  { ch: 373, id: "shkmake", late: true, when: () => !!(S.me && (S.me.inv["쇠"] || 0) >= 2 && (S.me.inv["소금"] || 0) >= 2 && S.me.inv["숯"]), icon: "소화기", text: "소화기 발명하기", craft: "소화기", how: "쇠 2, 소금 2, 숯 1, 가죽 1, 돌도끼. 산불을 멀찍이서 여러 그루 한꺼번에 끈다. 객차 문 곁의 빨간 통", done: (me) => (me.shkMade || 0) > 0 || !!me.inv["소화기"] },
  { ch: 373, id: "shkuse", late: true, when: () => !!(S.me && S.me.inv["소화기"] && S.pos && (S.wf || []).some((f) => dist(f[1], f[2], S.pos.x, S.pos.y) < 60)), icon: "소화기", text: "소화기로 산불 끄기", how: "불길 곁까지 가지 않아도 된다. 타는 나무 몇 걸음 밖에서 하얀 가루를 뿜자", done: (me) => (me.shkOut || 0) > 0 },
  { ch: 372, id: "ramake", late: true, when: () => !!(S.me && (S.me.inv["가루"] || 0) >= 2 && S.me.inv["소금"] && S.me.inv["기름"]), icon: "생라면", text: "생라면 만들기", craft: "생라면", how: "가루 2, 소금 1, 기름 1을 불 곁에서. 가늘게 뽑아 튀겨 말린 꼬불꼬불 면 셋. 가볍고 오래 간다", done: (me) => (me.raEaten || 0) > 0 || !!me.inv["생라면"] || !!me.inv["라면"] },
  { ch: 372, id: "racook", late: true, when: () => !!(S.me && ((S.me.inv["생라면"] && S.me.inv["물 토기"]) || S.me.inv["라면"])), icon: "라면", text: "라면 끓여 먹기", craft: "라면", how: "생라면 1, 물 토기 1을 불 곁에서 3분. 밤에 먹으면 야식이라 기운이 솟고, 김치가 있으면 곁들인다", done: (me) => (me.raEaten || 0) > 0 },
  { ch: 371, id: "deulmake", late: true, when: () => !!(S.me && (S.me.inv["삼베"] || 0) >= 2 && (S.me.inv["끈"] || 0) >= 2) && myStructs().some((st) => st[1] === "진료소"), icon: "들것", text: "들것 만들기", craft: "들것", how: "장작 2, 삼베 2, 끈 2, 돌도끼. 쓰러진 사람을 실으면 숨이 덜 가쁘고, 진료소까지 옮기면 깨어난다", done: (me) => !!me.inv["들것"] || (me.deulSaved || 0) > 0 },
  { ch: 370, id: "glassmake", late: true, when: () => !!(S.me && S.me.inv["유리"] && S.me.inv["쇠"]), icon: "안경", text: "안경 만들어 쓰기", craft: "안경", how: "유리 1, 쇠 1, 돌도끼. 가방에 있으면 얼굴에 쓴다. 세상이 또렷해 만들기가 빨라진다", done: (me) => !!me.inv["안경"] || (me.glassCrafts || 0) > 0 },
  { ch: 369, id: "vaxmake", late: true, when: () => !!(S.me && S.me.inv["현미경"] && S.me.inv["소주"] && S.me.inv["유리"] && S.me.inv["약초"]), icon: "백신", text: "백신 만들기", craft: "백신", how: "약초 1, 소주 1, 유리 1, 현미경으로 셋. 맞으면 평생 돌림병에 안 걸린다", done: (me) => !!me.vaxed || (me.vaxGiven || 0) > 0 || !!me.inv["백신"] },
  { ch: 369, id: "vaxme", late: true, when: () => !!(S.me && S.me.inv["백신"] && !S.me.vaxed), icon: "백신", text: "내 팔뚝에 백신 놓기", how: "곁에 아무도 없을 때 행동 단추. 따끔! 하루쯤 나른하다", done: (me) => !!me.vaxed },
  { ch: 369, id: "vaxgive", late: true, when: () => !!(S.me && S.me.inv["백신"] && S.me.vaxed) && curPeople().some((q) => q[0] !== S.me.id && dist(q[1], q[2], S.pos.x, S.pos.y) < 40), icon: "백신", text: "이웃에게 백신 놓아 주기", how: "곁에 가서 행동 단추. 마을 다섯이 맞으면 이 땅에 돌림병이 더는 붙지 못한다", done: (me) => (me.vaxGiven || 0) > 0 },
  { ch: 368, id: "clinicbuild", late: true, when: () => !!(S.me && (S.me.inv["삼베"] || 0) >= 2 && (S.me.inv["약초"] || 0) >= 2), icon: "진료소", text: "진료소 짓기", craft: "진료소", how: "장작 6, 진흙 4, 삼베 2, 약초 2, 돌도끼. 마을 가운데 두면 누구든 쉬어 간다", done: (me) => (me.clinicSecs || 0) > 0 || myStructs().some((st) => st[1] === "진료소") },
  { ch: 368, id: "clinicrest", late: true, when: () => myStructs().some((st) => st[1] === "진료소"), icon: "진료소", text: "진료소에서 쉬어 보기", how: "진료소 안에선 병이 두 배 빨리 낫고 체력이 오른다. 앓거나 다치면 여기로. 전기가 들면 더 잘 낫는다", done: (me) => (me.clinicSecs || 0) >= 6 },
  { ch: 367, id: "penmake", late: true, when: () => !!(S.me && S.me.inv["빵"] && S.me.inv["소주"] && S.me.inv["유리"]), icon: "페니실린", text: "빵 곰팡이로 페니실린 만들기", craft: "페니실린", how: "빵 1, 소주 1, 유리 1로 둘. 오래 둔 빵의 푸른곰팡이를 소주에 우려 거른다. 어떤 병이든 낫고 한동안 안 걸린다", done: (me) => (me.penUsed || 0) > 0 || !!me.inv["페니실린"] },
  { ch: 366, id: "germmake", late: true, when: () => !!(S.me && (S.me.inv["유리"] || 0) >= 2 && S.me.inv["쇠"]), icon: "현미경", text: "현미경 발명하기", craft: "현미경", how: "유리 2, 쇠 1, 구리 1, 장작 1, 돌도끼. 쇠 대롱 위아래 유리알 둘", done: (me) => !!me.germKnown || !!me.inv["현미경"] },
  { ch: 366, id: "germlook", late: true, when: () => !!(S.me && S.me.inv["현미경"]), icon: "현미경", text: "현미경으로 물 한 방울 들여다보기", how: "낮이나 불 곁에서. 작은 벌레(세균)를 알면 날것 배탈과 돌림병이 덜하다. 곁에 이웃이 있으면 함께 보여 주자", done: (me) => !!me.germKnown },
  { ch: 365, id: "ovenbuild", late: true, when: () => !!(S.me && (S.me.inv["쇠"] || 0) >= 3 && (S.me.inv["구리"] || 0) >= 2), icon: "전기 오븐", text: "전기 오븐 발명하기", craft: "전기 오븐", how: "쇠 3, 구리 2, 진흙 3, 돌 2, 돌도끼. 진흙 화덕 속 구리 열선. 집 곁에 두자", done: (me) => (me.ovenBakes || 0) > 0 || myStructs().some((st) => st[1] === "전기 오븐") },
  { ch: 365, id: "ovenon", late: true, when: () => myStructs().some((st) => st[1] === "전기 오븐" && ((st[5] || {})["전기"] || 0) < ((S.balance || {})["oven.cost"] ?? 300) && !gridNearC(st[2], st[3])) && !!(S.me && S.me.inv["전지"]), icon: "전기 오븐", text: "전기 오븐에 전지 잇기", how: "전지 하나로 빵 세 판. 발전기나 전기 든 전봇대 곁이면 전지 없이", done: (me) => (me.ovenOns || 0) > 0 || (me.ovenBakes || 0) > 0 },
  { ch: 365, id: "bake", late: true, when: () => !!(S.me && (S.me.inv["가루"] || 0) >= 2 && S.me.inv["알"]) && myStructs().some((st) => st[1] === "전기 오븐" && (((st[5] || {})["전기"] || 0) >= ((S.balance || {})["oven.cost"] ?? 300) || gridNearC(st[2], st[3]))), icon: "빵", text: "오븐에 빵 굽기", craft: "빵", how: "가루 2와 알 1로 빵 셋. 오븐 곁에서 만들기(C). 갓 구운 냄새에 이웃도 기분이 좋아진다. 가볍고 든든해 먼 길에 챙기자", done: (me) => (me.ovenBakes || 0) > 0 },
  { ch: 364, id: "aedmake", late: true, when: () => !!(S.me && (S.me.inv["구리"] || 0) >= 2 && S.me.inv["쇠"] && S.me.inv["전지"]), icon: "제세동기", text: "제세동기 발명하기", craft: "제세동기", how: "구리 2, 쇠 1, 가죽 1, 전지 1, 돌도끼. 가방에 넣고 다니면 쓰러진 사람을 훨씬 빨리, 튼튼하게 일으킨다. 그날 객차 안에 이게 있었다면", done: (me) => (me.aedMade || 0) > 0 || !!me.inv["제세동기"] },
  { ch: 363, id: "telbuild", late: true, when: () => !!(S.me && (S.me.inv["구리"] || 0) >= 3 && S.me.inv["쇠"]), icon: "전화기", text: "전화기 발명하기", craft: "전화기", how: "구리 3, 쇠 1, 장작 2, 진흙 1, 돌도끼. 나무 상자에 쇠 종 둘과 수화기", done: (me) => (me.telCalls || 0) > 0 || myStructs().some((st) => st[1] === "전화기") },
  { ch: 363, id: "tel2", late: true, when: () => myStructs().some((st) => st[1] === "전화기" && !telLinesC(st).length) && canCraft("전화기"), icon: "전화기", text: "전화기 한 대 더 놓아 잇기", craft: "전화기", how: "저쪽에도 전화기가 있어야 운다. 이웃 집 곁에 한 대 더. 300m 안이면 구리 줄로, 둘 다 전기 길 곁이면 멀어도 이어진다", done: (me) => (me.telCalls || 0) > 0 || myStructs().some((st) => st[1] === "전화기" && telLinesC(st).length > 0) },
  { ch: 363, id: "telon", late: true, when: () => myStructs().some((st) => st[1] === "전화기" && !gridNearC(st[2], st[3]) && !((st[5] || {})["전기"] || 0)) && !!(S.me && S.me.inv["전지"]), icon: "전화기", text: "전화기에 전지 잇기", how: "전지 하나로 다섯 번 건다. 전기 길 곁이면 전지 없이", done: (me) => (me.telOns || 0) > 0 || (me.telCalls || 0) > 0 },
  { ch: 363, id: "telcall", late: true, when: () => myStructs().some((st) => st[1] === "전화기" && telLinesC(st).length > 0 && (gridNearC(st[2], st[3]) || ((st[5] || {})["전기"] || 0) > 0)), icon: "전화기", text: "전화 걸어 이웃 부르기", how: "손잡이를 돌리면 저쪽 전화기가 따르릉 운다. 그 곁 이웃이 \"갈게요!\" 하고 달려온다. 멀리 떨어진 집과 집을 잇는 목소리", done: (me) => (me.telCalls || 0) > 0 },
  { ch: 362, id: "bathbuild", late: true, when: () => !!(S.me && (S.me.inv["쇠"] || 0) >= 1 && S.me.inv["구리"]) && !!homeStruct(), icon: "목욕통", text: "목욕통 발명하기", craft: "목욕통", how: "쇠 2, 구리 2, 장작 4, 진흙 2, 돌도끼. 통나무 통 바닥에 구리 열판. 집 곁에 두자", done: (me) => (me.bathBaths || 0) > 0 || myStructs().some((st) => st[1] === "목욕통") },
  { ch: 362, id: "bathfill", late: true, when: () => myStructs().some((st) => st[1] === "목욕통" && !((st[5] || {})["물"] || 0)), icon: "물 토기", text: "목욕통에 물 붓기", how: "강이나 우물에서 물 토기로 떠 와 붓는다. 두 토기면 가득", done: (me) => (me.bathFills || 0) > 0 || (me.bathBaths || 0) > 0 },
  { ch: 362, id: "bathon", late: true, when: () => myStructs().some((st) => st[1] === "목욕통" && ((st[5] || {})["전기"] || 0) < ((S.balance || {})["bath.cost"] ?? 300) && !gridNearC(st[2], st[3])) && !!(S.me && S.me.inv["전지"]), icon: "목욕통", text: "목욕통에 전지 잇기", how: "전지 하나로 세 번 데운다. 발전기나 전기 든 전봇대 곁이면 전지 없이", done: (me) => (me.bathOns || 0) > 0 || (me.bathBaths || 0) > 0 },
  { ch: 362, id: "bathgo", late: true, when: () => myStructs().some((st) => st[1] === "목욕통" && ((st[5] || {})["물"] || 0) > 0 && (((st[5] || {})["전기"] || 0) >= ((S.balance || {})["bath.cost"] ?? 300) || gridNearC(st[2], st[3]))), icon: "목욕통", text: "뜨거운 목욕통에 몸 담그기", how: "체온이 가득 차고 체력이 오르며 고뿔이 낫는다. 한동안 몸이 깨끗해 탈도 덜 난다", done: (me) => (me.bathBaths || 0) > 0 },
  { ch: 361, id: "sewbuild", late: true, when: () => !!(S.me && (S.me.inv["쇠"] || 0) >= 1 && S.me.inv["구리"] && sewPick()), icon: "재봉틀", text: "재봉틀 발명하기", craft: "재봉틀", how: "쇠 3, 구리 2, 장작 2, 뼈 1, 돌도끼. 뼈 바늘이 쇠 굴대 끝에서 오르내린다. 집 곁에 두자", done: (me) => (me.sewMade || 0) > 0 || myStructs().some((st) => st[1] === "재봉틀") },
  { ch: 361, id: "sewon", late: true, when: () => myStructs().some((st) => st[1] === "재봉틀" && ((st[5] || {})["전기"] || 0) < ((S.balance || {})["sew.cost"] ?? 300) && !gridNearC(st[2], st[3])) && !!(S.me && S.me.inv["전지"]), icon: "재봉틀", text: "재봉틀에 전지 잇기", how: "전지 하나로 옷 세 벌. 발전기나 전기 든 전봇대 곁이면 전지 없이 돈다", done: (me) => (me.sewOns || 0) > 0 || (me.sewMade || 0) > 0 },
  { ch: 361, id: "sewmake", late: true, when: () => !!sewPick() && myStructs().some((st) => st[1] === "재봉틀" && (((st[5] || {})["전기"] || 0) >= ((S.balance || {})["sew.cost"] ?? 300) || gridNearC(st[2], st[3]))), icon: "재봉틀", text: "재봉틀로 옷 한 벌 짓기", craft: "짚신", how: "재봉틀 곁에서 옷가지(짚신·수건·삼베옷·가죽옷 등)를 지으면 세 배 빨리 지어지고 자투리 천으로 끈이 덤", done: (me) => (me.sewMade || 0) > 0 },
  { ch: 360, id: "bmlamps", late: true, night: true, when: () => !!bmSrc() && (bmLamps().length < ((S.balance || {})["bm.lamps"] ?? 3) ? canCraft("전등") : true), icon: "전등", text: "전기 길 곁에 전등 모아 불 켜진 마을 만들기", craft: "전등", how: "발전기나 전기 든 전봇대 곁에 전등 셋을 모아 세우자. 밤이면 저절로 켜져 마을이 대낮 같고, 호랑이가 불빛에 놀라 물러난다", done: (me) => (me.bmNights || 0) > 0 },
  { ch: 359, id: "tillmake", late: true, when: () => myStructs().some((st) => st[1] === "밭" && !(st[5] || {})["갈이"]) && !!(S.me && (S.me.inv["쇠"] || 0) >= 1 && S.me.inv["구리"]), icon: "경운기", text: "경운기 발명하기", craft: "경운기", item: "경운기", n: 1, how: "쇠 3, 구리 2, 장작 2, 끈 1, 돌도끼. 구리 전동기가 쇠 갈퀴 날을 돌린다. 말이 없어도 밭을 간다", done: (me) => !!me.inv["경운기"] || (me.tillFields || 0) > 0 },
  { ch: 359, id: "tilldo", late: true, when: () => !!(S.me && S.me.inv["경운기"] && ((S.me.inv["전지"] || 0) > 0 || (S.me.tillLeft || 0) > 0)) && myStructs().some((st) => st[1] === "밭" && !(st[5] || {})["갈이"] && !fieldCrop(st[5] || {})), icon: "경운기", text: "경운기로 빈 밭 갈기", how: "빈 밭 곁에서 경운기로 간다. 곁 빈 밭까지 줄줄이. 땅심이 오르고 한 철 더 거둔다. 전지 하나로 세 뙈기", done: (me) => (me.tillFields || 0) > 0 },
  { ch: 358, id: "wgbuild", late: true, when: () => !!(S.me && (S.me.inv["구리"] || 0) >= 1 && S.me.inv["쇠"] && S.me.inv["대나무"]) && (S.wx && S.wx.season === "겨울" || !myStructs().some((st) => st[1] === "물레 발전기")), icon: "바람 발전기", text: "바람 발전기 세우기", craft: "바람 발전기", how: "구리 3, 쇠 2, 대나무 4, 장작 3, 끈 2, 돌도끼. 강가가 아니어도, 강이 얼어도 바람이 불면 돈다. 집 곁 트인 곳에", done: (me) => (me.wgBuilt || 0) > 0 || myStructs().some((st) => st[1] === "바람 발전기") },
  { ch: 358, id: "wgtake", late: true, when: () => myStructs().some((st) => st[1] === "바람 발전기" && ((st[5] || {})["전지"] || 0) > 0), icon: "전지", text: "바람 발전기에서 전지 꺼내기", how: "흐리거나 비바람 치는 날, 겨울 북서풍에 잘 돈다. 맑고 잔잔한 날엔 쉰다. 전봇대를 이으면 전기 길의 뿌리도 된다", done: (me) => (me.wgCells || 0) > 0 },
  { ch: 357, id: "jipmake", late: true, when: () => !!(S.me && S.me.inv["낚싯대"] && S.me.inv["유리"] && S.me.inv["구리"]), icon: "집어등", text: "집어등 발명하기", craft: "집어등", item: "집어등", n: 1, how: "유리 1, 구리 1, 쇠 1, 끈 1, 돌도끼. 유리 알 속 구리 실이 하얗게 빛난다", done: (me) => !!me.inv["집어등"] || (me.jipCasts || 0) > 0 },
  { ch: 357, id: "jipfish", late: true, night: true, when: () => !!(S.me && S.me.inv["집어등"] && S.me.inv["낚싯대"] && ((S.me.inv["전지"] || 0) > 0 || (S.me.jipLeft || 0) > 0)) && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) > 0.5, icon: "집어등", text: "밤에 집어등 켜고 물고기 낚기", how: "어두울 때 집어등을 들고 낚싯줄을 드리우면 불빛에 물고기가 몰려 입질이 두 배. 배 위라면 더. 전지 하나로 10분", done: (me) => (me.jipFish || 0) >= 1 },
  { ch: 356, id: "drymake", late: true, when: () => myStructs().some((st) => st[1] === "덕장" && !(st[5] || {})["건조기"]) && !!(S.me && (S.me.inv["구리"] || 0) >= 1 && S.me.inv["쇠"]), icon: "건조기", text: "건조기 발명하기", craft: "건조기", how: "구리 2, 쇠 1, 대나무 2, 진흙 1, 돌도끼. 구리 줄 감은 진흙 판 뒤에 대나무 날개. 덕장 아래에 단다", done: (me) => (me.dryFits || 0) > 0 || !!me.inv["건조기"] || myStructs().some((st) => (st[5] || {})["건조기"]) },
  { ch: 356, id: "dryfit", late: true, when: () => !!(S.me && S.me.inv["건조기"]) && myStructs().some((st) => st[1] === "덕장" && !(st[5] || {})["건조기"]), icon: "건조기", text: "덕장에 건조기 달기", how: "덕장 곁에서 건조기를 쓴다. 전기가 들면 세 배 빨리, 비 와도 겨울에도 마른다", done: (me) => (me.dryFits || 0) > 0 || myStructs().some((st) => (st[5] || {})["건조기"]) },
  { ch: 356, id: "dryon", late: true, when: () => myStructs().some((st) => (st[5] || {})["건조기"] && !(st[5] || {})["전기"] && !gridNearC(st[2], st[3])) && !!(S.me && S.me.inv["전지"]), icon: "건조기", text: "건조기에 전지 잇기", how: "전지 하나로 말리는 동안 10분. 발전기나 전기 든 전봇대 곁이면 전지 없이 돈다", done: (me) => (me.dryOns || 0) > 0 || (me.drySecs || 0) > 0 },
  { ch: 355, id: "boatmake", late: true, season: ["봄", "여름", "가을"], when: () => !!(S.me && S.me.inv["통나무배"] && (S.me.inv["구리"] || 0) >= 1 && S.me.inv["쇠"]), icon: "배 모터", text: "배 모터 발명하기", craft: "배 모터", item: "배 모터", n: 1, how: "쇠 2, 구리 2, 대나무 1, 끈 1, 돌도끼. 전동기에 대나무 프로펠러. 통나무배 꼬리에 묶는다", done: (me) => !!me.inv["배 모터"] || (me.boatWalk || 0) > 0 },
  { ch: 355, id: "boatgo", late: true, season: ["봄", "여름", "가을"], when: () => !!(S.me && S.me.inv["배 모터"] && S.me.inv["통나무배"] && ((S.me.inv["전지"] || 0) > 0 || (S.me.boatLeft || 0) > 0)), icon: "배 모터", text: "모터배로 강물 150m 달리기", how: "통나무배와 배 모터를 들고 강에 들어가면 가방 전지로 털털털 돈다. 노 젓는 배보다 훨씬 빠르다. 전지 하나로 5분", done: (me) => (me.boatWalk || 0) >= 150 },
  { ch: 354, id: "bfmake", late: true, when: () => myStructs().some((st) => ["가마", "쇠부리 가마"].includes(st[1]) && !(st[5] || {})["전기 풀무"]) && !!(S.me && (S.me.inv["구리"] || 0) >= 1 && S.me.inv["쇠"] && S.me.inv["가죽"]), icon: "전기 풀무", text: "전기 풀무 발명하기", craft: "전기 풀무", how: "구리 2, 쇠 1, 가죽 1, 대나무 1, 돌도끼. 전동기에 대나무 날개, 가죽 통. 가마 아궁이에 단다", done: (me) => (me.bfFits || 0) > 0 || !!me.inv["전기 풀무"] || myStructs().some((st) => (st[5] || {})["전기 풀무"]) },
  { ch: 354, id: "bffit", late: true, when: () => !!(S.me && S.me.inv["전기 풀무"]) && myStructs().some((st) => ["가마", "쇠부리 가마"].includes(st[1]) && !(st[5] || {})["전기 풀무"]), icon: "전기 풀무", text: "가마에 전기 풀무 달기", how: "가마나 쇠부리 가마 곁에서 전기 풀무를 쓴다. 전기가 들면 구리·쇠가 세 배 빨리 녹고, 곁에서 밟지 않아도 된다", done: (me) => (me.bfFits || 0) > 0 || myStructs().some((st) => (st[5] || {})["전기 풀무"]) },
  { ch: 354, id: "bfon", late: true, when: () => myStructs().some((st) => (st[5] || {})["전기 풀무"] && !(st[5] || {})["전기"] && !gridNearC(st[2], st[3])) && !!(S.me && S.me.inv["전지"]), icon: "전기 풀무", text: "전기 풀무에 전지 잇기", how: "전지 하나로 녹이는 동안 10분. 발전기나 전기 든 전봇대 곁이면 전지 없이 돈다", done: (me) => (me.bfOns || 0) > 0 || (me.bfSecs || 0) > 0 },
  { ch: 353, id: "heaterbuild", late: true, season: ["가을", "겨울"], when: () => !!(S.me && (S.me.inv["구리"] || 0) >= 1 && S.me.inv["쇠"] && ((S.me.inv["전지"] || 0) > 0 || (S.me.dynCells || 0) > 0 || (S.me.jj2Charged || 0) > 0)), icon: "전기난로", text: "전기난로 발명하기", craft: "전기난로", how: "쇠 2, 구리 3, 진흙 3, 돌 2, 돌도끼. 진흙 판에 구리 줄, 쇠 갓. 집 안이나 잠자리 곁에 두자", done: (me) => (me.heaterOns || 0) > 0 || myStructs().some((st) => st[1] === "전기난로") },
  { ch: 353, id: "heateron", late: true, when: () => myStructs().some((st) => st[1] === "전기난로" && !(st[5] || {})["전기"] && !gridNearC(st[2], st[3])) && !!(S.me && S.me.inv["전지"]), icon: "전기난로", text: "전기난로에 전지 잇기", how: "전지 하나로 30분. 추운 밤과 겨울에 빨갛게 달아올라 곁 4m를 불처럼 데운다. 연기도 불티도 없다. 발전기·전봇대 곁이면 전지 없이", done: (me) => (me.heaterOns || 0) > 0 || (me.heaterSecs || 0) > 0 },
  { ch: 352, id: "slmake", late: true, when: () => myStructs().some((st) => st[1] === "망루" && !(st[5] || {})["탐조등"]) && !!(S.me && (S.me.inv["유리"] || 0) >= 1 && S.me.inv["구리"]), icon: "탐조등", text: "탐조등 발명하기", craft: "탐조등", how: "유리 2, 구리 2, 쇠 1, 돌도끼. 큰 렌즈 뒤 전등 둘, 쇠 테 돌림축. 망루 꼭대기에 단다", done: (me) => !!me.inv["탐조등"] || (me.slFits || 0) > 0 || myStructs().some((st) => st[1] === "망루" && (st[5] || {})["탐조등"]) },
  { ch: 352, id: "slfit", late: true, when: () => !!(S.me && S.me.inv["탐조등"]) && myStructs().some((st) => st[1] === "망루" && !(st[5] || {})["탐조등"]), icon: "탐조등", text: "망루 꼭대기에 탐조등 달기", how: "망루 곁에서 탐조등을 쓴다. 밤마다 빙빙 돌며 35m 둘레 호랑이를 눈부시게 쫓는다", done: (me) => (me.slFits || 0) > 0 || myStructs().some((st) => st[1] === "망루" && (st[5] || {})["탐조등"]) },
  { ch: 352, id: "slon", late: true, when: () => myStructs().some((st) => st[1] === "망루" && (st[5] || {})["탐조등"] && !(st[5] || {})["전기"] && !gridNearC(st[2], st[3])) && !!(S.me && S.me.inv["전지"]), icon: "탐조등", text: "탐조등에 전지 잇기", how: "전지 하나로 밤 20분. 발전기나 전기 든 전봇대 곁이면 전지 없이 밤마다 켜진다", done: (me) => (me.slOns || 0) > 0 || myStructs().some((st) => st[1] === "망루" && (st[5] || {})["탐조등"] && ((st[5] || {})["전기"] || gridNearC(st[2], st[3]))) },
  { ch: 351, id: "clampbuild", late: true, when: () => myStructs().some((st) => st[1] === "닭장" && ((st[5] || {})["닭"] || 0) > 0) && !!(S.me && S.me.inv["유리"] && S.me.inv["구리"]), icon: "전등", text: "닭장 곁에 전등 세우기", craft: "전등", how: "유리 1, 대나무 1, 구리 1, 장작 2, 돌도끼. 닭장 7m 안에. 불빛 아래 닭이 알을 더 자주 낳고, 겨울에도 알이 끊기지 않는다", done: () => myStructs().some((c) => c[1] === "닭장" && S.structs.some((o) => o[1] === "전등" && dist(o[2], o[3], c[2], c[3]) <= ((S.balance || {})["clamp.range"] ?? 7))) || myStructs().some((c) => c[1] === "닭장" && coopLitC(c)) },
  { ch: 351, id: "clampon", late: true, when: () => myStructs().some((c) => c[1] === "닭장" && !coopLitC(c) && S.structs.some((o) => o[1] === "전등" && dist(o[2], o[3], c[2], c[3]) <= ((S.balance || {})["clamp.range"] ?? 7))) && !!(S.me && S.me.inv["전지"]), icon: "전등", text: "닭장 전등 켜기", how: "전등에 전지를 끼운다. 전봇대 곁이면 저절로 켜진다", done: () => myStructs().some((c) => c[1] === "닭장" && coopLitC(c)) },
  { ch: 350, id: "showmake", late: true, when: () => !!(S.me && S.me.inv["유리"] && S.me.inv["구리"] && S.me.inv["쇠"] && S.me.inv["삼베"]), icon: "영사기", text: "마을 극장: 영사기 발명하기", craft: "영사기", how: "유리 1, 구리 2, 쇠 1, 삼베 2, 돌도끼. 렌즈 뒤 전등, 그을음 그림 유리판, 앞에 삼베 막. 마을 한가운데 두자", done: (me) => (me.showBuilt || 0) > 0 || myStructs().some((st) => st[1] === "영사기") },
  { ch: 350, id: "showon", late: true, night: true, when: () => myStructs().some((st) => st[1] === "영사기") && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) > 0.5 && !!(S.me && (S.me.inv["전지"] || myStructs().some((st) => st[1] === "영사기" && gridNearC(st[2], st[3])))), icon: "영사기", text: "밤에 영사기 틀어 이웃과 보기", how: "해가 진 뒤 영사기 곁에서. 이웃들이 모여 앉아 떠나온 세상의 그림을 본다. 본 사람은 마음이 환해진다", done: (me) => (me.showCount || 0) > 0 },
  { ch: 349, id: "mmotormake", late: true, when: () => !!(S.me && S.me.inv["구리"] && S.me.inv["쇠"] && !S.me.inv["전동기"]) && myStructs().some((st) => ["물레방아", "연자방아", "풍차"].includes(st[1]) && !(st[5] || {})["전동기"]), icon: "전동기", text: "방아에 달 전동기 하나 더 만들기", craft: "전동기", how: "구리 3, 쇠 2, 끈 1, 돌도끼. 물레방아는 강이 얼면, 풍차는 바람이 자면, 연자방아는 말이 없으면 선다. 전동기를 달면 늘 돈다", done: (me) => !!me.inv["전동기"] || myStructs().some((st) => ["물레방아", "연자방아", "풍차"].includes(st[1]) && (st[5] || {})["전동기"]) },
  { ch: 349, id: "mmotorfit", late: true, when: () => !!(S.me && S.me.inv["전동기"]) && myStructs().some((st) => ["물레방아", "연자방아", "풍차"].includes(st[1]) && !(st[5] || {})["전동기"]), icon: "전동기", text: "방아에 전동기 달기", how: "방아 곁에서 전동기를 쓴다. 전지를 잇거나 전봇대 곁이면 강이 얼어도, 바람이 없어도 세 배 빨리 찧는다", done: (me) => myStructs().some((st) => ["물레방아", "연자방아", "풍차"].includes(st[1]) && (st[5] || {})["전동기"]) },
  { ch: 348, id: "motormake", late: true, when: () => !!(S.me && S.me.inv["구리"] && S.me.inv["쇠"] && myStructs().some((st) => st[1] === "베틀")), icon: "전동기", text: "전동기 발명하기", craft: "전동기", how: "구리 3, 쇠 2, 끈 1, 돌도끼. 쇠 굴대에 구리 줄을 감은 모터. 베틀에 달면 베를 세 배 빨리 짠다", done: (me) => (me.motorMade || 0) > 0 || !!me.inv["전동기"] || (me.motorFits || 0) > 0 },
  { ch: 348, id: "motorfit", late: true, when: () => !!(S.me && S.me.inv["전동기"]) && myStructs().some((st) => st[1] === "베틀" && !(st[5] || {})["전동기"]), icon: "전동기", text: "베틀에 전동기 달기", how: "베틀 곁에서 전동기를 쓴다. 전지를 잇거나 전봇대 곁이면 북이 저절로 휙휙 오간다", done: (me) => (me.motorFits || 0) > 0 },
  { ch: 347, id: "cookmake", late: true, when: () => !!(S.me && S.me.inv["쇠"] && S.me.inv["구리"] && S.me.inv["토기"] && ((S.me.inv["전지"] || 0) > 0 || (S.me.dynCells || 0) > 0)), icon: "전기밥솥", text: "전기밥솥 발명하기", craft: "전기밥솥", how: "쇠 2, 구리 1, 토기 1, 진흙 2, 돌도끼. 집 안이나 전봇대 곁에 두면 불 없이 밥을 짓는다", done: (me) => (me.cookBuilt || 0) > 0 || myStructs().some((st) => st[1] === "전기밥솥") },
  { ch: 347, id: "cookon", late: true, when: () => myStructs().some((st) => st[1] === "전기밥솥" && !cookerLiveC(st)) && !!(S.me && S.me.inv["전지"]), icon: "전기밥솥", text: "전기밥솥에 전지 잇기", how: "전지 하나로 다섯 번 짓는다. 발전기나 전기 든 전봇대 곁이면 전지 없이 짓는다", done: (me) => (me.cookOns || 0) > 0 || myStructs().some((st) => st[1] === "전기밥솥" && cookerLiveC(st)) },
  { ch: 347, id: "cookmeal", late: true, when: () => myStructs().some((st) => st[1] === "전기밥솥" && cookerLiveC(st)) && !!cookPick(), icon: "전기밥솥", text: "불 없이 전기밥솥으로 밥 짓기", how: "밥솥 곁에서 쌀밥·죽·구운 고기처럼 불에 짓던 먹을 것을 만든다. 빨리 되고 땔감이 안 든다", done: (me) => (me.cookMeals || 0) > 0 },
  { ch: 346, id: "sawmake", late: true, when: () => !!(S.me && S.me.inv["쇠"] && S.me.inv["구리"] && ((S.me.inv["전지"] || 0) > 0 || (S.me.dynCells || 0) > 0)), icon: "전기톱", text: "전기톱 발명하기", craft: "전기톱", how: "쇠 3, 구리 2, 장작 1, 돌도끼. 쇠 톱니 사슬을 구리 전동기에 건다. 가방에 전지가 있으면 돈다", done: (me) => (me.sawMade || 0) > 0 || !!me.inv["전기톱"] || (me.sawCuts || 0) > 0 },
  { ch: 346, id: "sawcut", late: true, when: () => !!(S.me && S.me.inv["전기톱"] && ((S.me.sawLeft || 0) > 0 || S.me.inv["전지"]) && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.5), icon: "전기톱", text: "전기톱으로 장작 패기", res: "tree", how: "나무 곁에서 장작 패기. 세 배 빨리, 한 번에 장작이 하나 더 나온다. 부우웅- 소리에 호랑이도 물러난다", done: (me) => (me.sawCuts || 0) > 0 },
  { ch: 345, id: "pumpbuild", late: true, season: ["봄", "여름", "가을"], when: () => !!(S.me && S.me.inv["쇠"] && S.me.inv["구리"] && ((S.me.inv["전지"] || 0) > 0 || (S.me.dynCells || 0) > 0) && myStructs().some((st) => st[1] === "밭")), icon: "양수기", text: "밭 곁에 양수기 발명하기", craft: "양수기", how: "쇠 2, 구리 2, 대나무 4, 장작 2, 돌도끼. 강가나 우물 곁에. 15m 안 밭 모두에 홈통으로 물을 댄다", done: (me) => (me.pumpBuilt || 0) > 0 || myStructs().some((st) => st[1] === "양수기") },
  { ch: 345, id: "pumpon", late: true, when: () => myStructs().some((st) => st[1] === "양수기" && !(st[5] || {})["돈다"] && !(st[5] || {})["전기"]) && !!(S.me && S.me.inv["전지"]), icon: "양수기", text: "양수기에 전지 잇기", how: "전지 하나로 30분. 발전기나 전기 든 전봇대 곁이면 전지 없이 돈다. 도는 동안 곁 밭 물기가 80 밑으로 안 떨어진다", done: (me) => (me.pumpOns || 0) > 0 || myStructs().some((st) => st[1] === "양수기" && (st[5] || {})["돈다"]) },
  { ch: 344, id: "frbuild", late: true, when: () => !!(S.me && S.me.inv["쇠"] && S.me.inv["구리"] && ((S.me.inv["전지"] || 0) > 0 || (S.me.dynCells || 0) > 0 || (S.me.jj2Charged || 0) > 0)), icon: "냉장고", text: "냉장고 발명하기", craft: "냉장고", how: "쇠 3, 구리 2, 진흙 4, 마른풀 3, 돌도끼. 진흙과 마른풀로 싼 쇠 궤짝에 구리 관 펌프. 집 곁이나 전봇대 곁에 두자", done: (me) => (me.frBuilt || 0) > 0 || myStructs().some((st) => st[1] === "냉장고") },
  { ch: 344, id: "fron", late: true, when: () => myStructs().some((st) => st[1] === "냉장고" && !(st[5] || {})["찬"]) && !!(S.me && S.me.inv["전지"]), icon: "냉장고", text: "냉장고에 전지 잇기", how: "전지 하나로 40분, 철 가리지 않고 늘 닳는다. 발전기나 전기 든 전봇대 곁이면 전지 없이 돈다", done: (me) => (me.frOns || 0) > 0 || myStructs().some((st) => st[1] === "냉장고" && (st[5] || {})["찬"]) },
  { ch: 344, id: "frput", late: true, when: () => myStructs().some((st) => st[1] === "냉장고" && (st[5] || {})["찬"]) && !!(S.me && (S.me.inv["생고기"] || S.me.inv["물고기"])), icon: "냉장고", text: "냉장고에 고기 넣기", how: "생고기·물고기 12개까지. 도는 동안엔 한여름에도 상하지 않는다. 10분마다 얼음덩이도 언다", done: (me) => (me.frPuts || 0) > 0 },
  { ch: 343, id: "polebuild", late: true, when: () => myStructs().some((st) => st[1] === "물레 발전기" || st[1] === "바람 발전기") && !!(S.me && S.me.inv["구리"]), icon: "전봇대", text: "발전기에서 집 쪽으로 전봇대 세우기", craft: "전봇대", how: "장작 3, 구리 2, 돌도끼. 발전기에서 20m 안에. 전기가 든 전봇대 곁 전등·선풍기·경보기·전기장판이 전지 없이 돈다", done: (me) => (me.poleBuilt || 0) > 0 || myStructs().some((st) => st[1] === "전봇대") },
  { ch: 342, id: "tentmake", late: true, when: () => !!(S.me && (S.me.inv["삼베"] || 0) >= 2 && S.me.inv["대나무"]), icon: "텐트", text: "텐트 발명하기", craft: "텐트", how: "삼베 3, 대나무 2, 끈 2, 돌도끼. 대나무 활대에 삼베 천. 만들면 그 자리에 펴진다", done: (me) => !!me.inv["텐트"] || (me.tentPacks || 0) > 0 || myStructs().some((st) => st[1] === "텐트") },
  { ch: 342, id: "tentpack", late: true, when: () => myStructs().some((st) => st[1] === "텐트"), icon: "텐트", text: "텐트 걷어 가방에 넣기", how: "텐트 곁에서 걷으면 가방에 든다. 먼 나들이에 들고 가 가방에서 쓰면 어디서든 다시 펴진다", done: (me) => (me.tentPacks || 0) > 0 },
  { ch: 341, id: "flaskmake", late: true, when: () => !!(S.me && S.me.inv["유리"] && S.me.inv["대나무"]), icon: "보온병", text: "보온병 발명하기", craft: "보온병", how: "유리 1, 대나무 1, 가죽 1, 돌도끼. 유리 병을 대나무 통에 넣고 가죽을 감는다", done: (me) => !!me.inv["보온병"] || (me.flaskFills || 0) > 0 },
  { ch: 341, id: "flaskfill", late: true, when: () => !!(S.me && S.me.inv["보온병"]), icon: "보온병", text: "불 곁에서 보온병에 끓인 물 채우기", how: "물 토기를 들고 타는 불 곁에서. 뜨거운 물 3잔이 든다", done: (me) => (me.flaskFills || 0) > 0 },
  { ch: 341, id: "flaskdrink", late: true, when: () => !!(S.me && (S.me.flask || 0) > 0), icon: "보온병", text: "보온병 한 잔 마셔 몸 녹이기", how: "밖에서 몸이 얼어 갈 때 한 잔이면 체온이 25 오른다. 겨울 나들이엔 꼭 챙기자", done: (me) => (me.flaskDrinks || 0) > 0 },
  { ch: 340, id: "fmmake", late: true, when: () => !!(S.me && S.me.inv["구리"] && S.me.inv["유리"] && ((S.me.inv["전지"] || 0) > 0 || (S.me.dynCells || 0) > 0 || (S.me.jj2Charged || 0) > 0)), icon: "라디오", text: "라디오 발명하기", craft: "라디오", how: "구리 1, 유리 1, 장작 1, 전지 1, 돌도끼. 나무 상자에 진공관과 코일. 해 질 녘마다 저녁 일기예보가 나온다", done: (me) => !!me.inv["라디오"] || (me.fmCasts || 0) > 0 },
  { ch: 340, id: "fmlisten", late: true, when: () => !!(S.me && S.me.inv["라디오"]), icon: "라디오", text: "해 질 녘 라디오 일기예보 듣기", how: "라디오를 지니고 있으면 해 질 녘에 저절로 나온다. 내일 불볕더위·꽃샘추위·황사·안개, 다가오는 태풍·지진을 미리 알려 준다", done: (me) => (me.fmCasts || 0) > 0 },
  { ch: 339, id: "padmake", late: true, when: () => !!(S.me && S.me.inv["구리"] && S.me.inv["삼베"] && ((S.me.inv["전지"] || 0) > 0 || (S.me.dynCells || 0) > 0 || (S.me.jj2Charged || 0) > 0)), icon: "전기장판", text: "전기장판 발명하기", craft: "전기장판", how: "구리 2, 삼베 2, 전지 1, 돌도끼. 삼베 사이에 구리 줄을 지그재그로 꿰맨다. 지니고 자면 겨울밤에도 등이 뜨끈하다", done: (me) => !!me.inv["전기장판"] || (me.padNights || 0) > 0 },
  { ch: 339, id: "padsleep", late: true, when: () => !!(S.me && S.me.inv["전기장판"]), icon: "전기장판", text: "전기장판 깔고 하룻밤 자기", how: "밤에 집이나 불 곁에서 E (눈 붙이기). 체온이 거의 안 식고 데워진다. 전지는 잘 때만 닳고, 물레 발전기 곁이면 안 닳는다", done: (me) => (me.padNights || 0) > 0, night: true },
  { ch: 338, id: "gulmake", late: true, when: () => !!(S.me && myStructs().some((st) => recipes[st[1]] && recipes[st[1]].home && !(st[5] || {})["굴뚝"]) && (S.me.inv["진흙"] || S.me.inv["석탄"] || (S.me.coalBurns || 0) > 0)), icon: "굴뚝", text: "굴뚝 쌓기", craft: "굴뚝", how: "돌 5, 진흙 3. 돌을 켜켜이 쌓고 진흙으로 틈을 메운다", done: (me) => !!me.inv["굴뚝"] || (me.gulBuilt || 0) > 0 },
  { ch: 338, id: "gulset", late: true, when: () => !!(S.me && S.me.inv["굴뚝"]), icon: "굴뚝", text: "집 지붕에 굴뚝 올리기", how: "내 집 안에서 굴뚝을 쓴다. 불 연기가 빠져 석탄을 때도 연탄가스를 먹지 않고, 장작이 덜 닳는다", done: (me) => (me.gulBuilt || 0) > 0 },
  { ch: 337, id: "megamake", late: true, when: () => !!(S.me && S.me.inv["구리"] && S.me.inv["가죽"] && ((S.me.inv["전지"] || 0) > 0 || (S.me.dynCells || 0) > 0 || (S.me.jj2Charged || 0) > 0)), icon: "확성기", text: "확성기 발명하기", craft: "확성기", how: "구리 1, 가죽 1, 끈 1, 전지 1, 돌도끼. 가죽 고깔에 구리 떨판. 외치면 온 마을이 듣는다", done: (me) => !!me.inv["확성기"] || (me.megaCalls || 0) > 0 },
  { ch: 337, id: "megacall", late: true, when: () => !!(S.me && S.me.inv["확성기"]), icon: "확성기", text: "확성기로 이웃 모으기", how: "\"다들 모여요!\" 250m 안 일 없는 이웃이 곁으로 모여든다. 품앗이·상여·놀이에 사람을 모으고, 곁의 호랑이는 놀라 달아난다", done: (me) => (me.megaCalls || 0) > 0 },
  { ch: 336, id: "alarmbuild", late: true, when: () => !!(S.me && S.me.inv["구리"] && S.me.inv["쇠"] && ((S.me.inv["전지"] || 0) > 0 || (S.me.dynCells || 0) > 0 || (S.me.jj2Charged || 0) > 0)), icon: "경보기", text: "집 곁에 경보기 발명하기", craft: "경보기", how: "구리 1, 쇠 1, 끈 2, 장작 1, 돌도끼. 기둥 위 쇠 종과 둘레의 끈. 밤에 짐승이나 도둑이 끈을 건드리면 따르릉 운다", done: (me) => (me.alarmOns || 0) > 0 || (me.alarmBuilt || 0) > 0 || myStructs().some((st) => st[1] === "경보기") },
  { ch: 336, id: "alarmon", late: true, when: () => myStructs().some((st) => st[1] === "경보기") && !!(S.me && S.me.inv["전지"]), icon: "경보기", text: "경보기에 전지 잇기", how: "전지 하나로 밤 30분. 10m 안에 호랑이·멧돼지·곰·늑대 떼가 들면 울어 자는 사람을 깨우고, 밤도둑은 곁에 손대지 못한다", done: (me) => (me.alarmOns || 0) > 0 },
  { ch: 335, id: "fanbuild", late: true, season: ["여름"], when: () => !!(S.me && S.me.inv["구리"] && S.me.inv["쇠"] && ((S.me.inv["전지"] || 0) > 0 || (S.me.dynCells || 0) > 0 || (S.me.jj2Charged || 0) > 0)), icon: "선풍기", text: "선풍기 발명하기", craft: "선풍기", how: "구리 2, 쇠 1, 대나무 1, 장작 2, 돌도끼. 구리 줄 감은 굴대에 대나무 날개 넷. 집이나 밭 곁에 두자", done: (me) => (me.fanOns || 0) > 0 || (me.fanBuilt || 0) > 0 || myStructs().some((st) => st[1] === "선풍기") },
  { ch: 335, id: "fanon", late: true, when: () => myStructs().some((st) => st[1] === "선풍기") && !!(S.me && S.me.inv["전지"]), icon: "선풍기", text: "선풍기에 전지 끼우기", how: "전지 하나로 30분. 여름 불볕더위 한낮과 밤에만 돈다. 바람 곁에선 더위가 덜 쌓이고 모기가 못 붙는다. 물레 발전기 곁이면 전지 없이도 돈다", done: (me) => (me.fanOns || 0) > 0 },
  { ch: 334, id: "radiomake", late: true, when: () => !!(S.me && S.me.inv["유리"] && S.me.inv["구리"] && ((S.me.inv["전지"] || 0) > 0 || (S.me.dynCells || 0) > 0)), icon: "무전기", text: "무전기 발명하기", craft: "무전기", how: "구리 2, 유리 1, 쇠 1, 전지 1, 돌도끼. 지니고 말하면 멀리 있는 무전기 임자들에게도 들리고, 쓰러지면 저절로 구조 신호를 보낸다", done: (me) => !!me.inv["무전기"] || (me.radioTalks || 0) > 0 },
  { ch: 333, id: "dynbuild", late: true, when: () => !!(S.me && S.me.inv["구리"] && S.me.inv["쇠"] && ((S.me.jj2Charged || 0) > 0 || (S.me.jdgOns || 0) > 0 || (S.me.efOns || 0) > 0 || S.me.inv["전지"])), icon: "물레 발전기", text: "강가에 물레 발전기 발명하기", craft: "물레 발전기", how: "구리 3, 쇠 2, 장작 4, 끈 1, 돌도끼. 강물 가장자리 둑에. 강물이 돌리는 물레가 전지를 저절로 채운다", done: (me) => (me.dynCells || 0) > 0 || myStructs().some((st) => st[1] === "물레 발전기") },
  { ch: 333, id: "dyntake", late: true, when: () => myStructs().some((st) => st[1] === "물레 발전기" && ((st[5] || {})["전지"] || 0) > 0), icon: "전지", text: "발전기에서 채워진 전지 꺼내기", how: "강이 얼지 않으면 15분마다 전지 하나. 구리 줄로 15m 안 전등은 밤마다 저절로 켜진다", done: (me) => (me.dynCells || 0) > 0 },
  { ch: 332, id: "photo", late: true, when: () => !!(S.me && S.me.inv["휴대폰"] && (S.me.phone || 0) >= ((S.balance || {})["photo.batt"] ?? 20)), icon: "휴대폰", text: "휴대폰으로 사진 찍기", how: "배터리를 조금 쓴다. 무지개·별똥별·보름달·들말·이웃과 함께… 처음 찍는 것마다 사진첩에 든다. 밤에 호랑이를 찍으면 플래시에 놀라 물러난다", done: (me) => (me.photos || []).length > 0 },
  { ch: 331, id: "bandmake", late: true, when: () => !!(S.me && S.me.inv["삼베"]), icon: "붕대", text: "붕대 만들어 지니기", craft: "붕대", how: "삼베 1, 약초 1로 붕대 2. 쓰러져도 곁에 맹수가 없으면 스스로 동여매고 일어난다. 남을 일으킬 땐 빨리, 튼튼히", done: (me) => !!me.inv["붕대"] || (me.bandSelf || 0) > 0 || (me.bandAid || 0) > 0 },
  { ch: 330, id: "mailwrite", late: true, when: () => !!(S.me && (S.me.inv["한지"] || S.me.inv["편지"]) && (S.me.mailTo || []).length), icon: "편지", text: "한지에 편지 쓰기", craft: "편지", how: "한지 1, 숯 1. 숯 끝을 갈아 꾹꾹 눌러 쓴다", done: (me) => !!me.inv["편지"] || (me.mailSent || 0) > 0 },
  { ch: 330, id: "mailbox", late: true, when: () => !!(S.me && S.me.inv["편지"]) && !mailboxNear(150), icon: "우체통", text: "마을 어귀에 우체통 세우기", craft: "우체통", how: "장작 3, 돌 2, 끈 1, 돌도끼. 빨간 통 하나면 없는 사람에게도 편지가 닿는다", done: (me) => (me.mailSent || 0) > 0 || !!mailboxNear(150) },
  { ch: 330, id: "mailsend", late: true, when: () => !!(S.me && S.me.inv["편지"] && (S.me.mailTo || []).length && mailboxNear(150)), icon: "편지", text: "우체통에서 편지 부치기", how: "이름을 아는 사람이면 지금 곁에 없어도 된다. 돌아오면 우체통에서 꺼내 읽는다. 주민은 다음 날 답장을 부친다", done: (me) => (me.mailSent || 0) > 0 },
  { ch: 329, id: "bikemake", late: true, when: () => !!(S.me && S.me.inv["쇠"] && S.me.inv["가죽"]), icon: "자전거", text: "자전거 발명하기", craft: "자전거", how: "쇠 2, 장작 3, 가죽 1, 끈 2, 돌도끼. 나무 바퀴에 쇠 테를 두르고 가죽 안장을 얹는다", done: (me) => !!me.inv["자전거"] || (me.bikeDist || 0) > 0 },
  { ch: 329, id: "bikeride", late: true, when: () => !!(S.me && S.me.inv["자전거"] && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.5), icon: "자전거", text: "자전거 타고 100m 달리기", how: "들판에선 1.5배, 돌길에선 더 빠르다. 숲·물·바위·깊은 눈·어둠에선 내려서 끈다", done: (me) => (me.bikeBest || 0) >= 100 },
  { ch: 328, id: "coalfind", late: true, when: () => !!(S.me && coalRockNear(150)), icon: "석탄", text: "검은 바위에서 석탄 캐기", how: "들에 까맣게 반짝이는 바위가 있다. 돌을 캐면 석탄이 함께 나온다", done: (me) => (me.coalFound || 0) > 0 },
  { ch: 328, id: "coalburn", late: true, when: () => !!(S.me && S.me.inv["석탄"]), icon: "석탄", text: "불에 석탄 넣기", how: "석탄 한 덩이가 장작 넷만큼 오래 탄다. 장작더미에 두면 밤새 알아서 들어간다. 연기가 매캐하니 지붕 아래 불엔 넣지 말자", done: (me) => (me.coalBurns || 0) > 0 },
  { ch: 327, id: "efbuild", late: true, when: () => !!(S.me && S.me.inv["쇠"] && S.me.inv["구리"] && myStructs().some((st) => st[1] === "밭" || st[1] === "논") && ((S.me.inv["전지"] || 0) > 0 || (S.me.jj2Charged || 0) > 0 || (S.me.jdgOns || 0) > 0)), icon: "전기 울타리", text: "밭가에 전기 울타리 발명하기", craft: "전기 울타리", how: "쇠 2, 구리 1, 장작 4, 끈 1, 돌도끼. 밭에서 8m 안에 세운다", done: (me) => (me.efOns || 0) > 0 || myStructs().some((st) => st[1] === "전기 울타리") },
  { ch: 327, id: "efon", late: true, when: () => myStructs().some((st) => st[1] === "전기 울타리") && !!(S.me && S.me.inv["전지"]), icon: "전기 울타리", text: "울타리에 전지 이어 전기 흘리기", how: "전지 하나로 한 시간. 토끼·고라니가 줄에 닿으면 파직! 달아난다. 비 오면 빨리 샌다", done: (me) => (me.efOns || 0) > 0 },
  { ch: 326, id: "jdgbuild", late: true, when: () => !!(S.me && S.me.inv["유리"] && S.me.inv["구리"] && ((S.me.inv["전지"] || 0) > 0 || (S.me.jj2Charged || 0) > 0)), icon: "전등", text: "전등 발명하기", craft: "전등", how: "유리 1, 대나무 1, 구리 1, 장작 2, 돌도끼. 대나무를 구운 필라멘트를 유리 알에 넣고 구리 줄로 잇는다", done: (me) => (me.jdgOns || 0) > 0 || myStructs().some((st) => st[1] === "전등") },
  { ch: 326, id: "jdgon", late: true, when: () => myStructs().some((st) => st[1] === "전등") && !!(S.me && S.me.inv["전지"]), icon: "전등", text: "전등에 전지 끼워 켜기", how: "전지 하나로 30분. 비·폭우에도 꺼지지 않고, 불빛 안엔 호랑이가 못 들어온다", done: (me) => (me.jdgOns || 0) > 0 },
  { ch: 325, id: "jj2make", late: true, when: () => !!(S.me && S.me.inv["휴대폰"] && S.me.inv["구리"] && S.me.inv["쇠"]), icon: "전지", text: "전지 발명하기", craft: "전지", how: "구리 1, 쇠 1, 소금 1, 삼베 1. 구리판·쇠판 사이에 소금물 적신 삼베를 끼운 볼타 전지. 꺼진 휴대폰을 다시 켤 수 있다", done: (me) => (me.jj2Charged || 0) > 0 || !!me.inv["전지"] },
  { ch: 325, id: "jj2charge", late: true, when: () => !!(S.me && S.me.inv["전지"] && S.me.inv["휴대폰"]), icon: "휴대폰", text: "전지로 휴대폰 켜기", how: "전지를 쓰면 배터리가 채워진다. 손전등이 다시 켜진다", done: (me) => (me.jj2Charged || 0) > 0 },
  { ch: 324, id: "sujebi", late: true, when: () => !!(S.me && (S.me.inv["가루"] || 0) >= 2), icon: "수제비", text: "수제비 끓여 먹기", craft: "수제비", how: "가루 2, 물 토기 1, 불 → 2그릇. 언 몸이 녹고, 비 오는 날 먹으면 더 맛있다", done: (me) => (me.sj2Eaten || 0) > 0 },
  { ch: 323, id: "djbuild", late: true, when: () => myStructs().some((st) => st[1] === "창고") && stockCount() >= 6, icon: "나눔 뒤주", text: "나눔 뒤주 짜기", craft: "나눔 뒤주", how: "장작 4, 끈 1, 돌도끼. 마개에 '누구든 열 수 있다'고 새긴다. 마을 사람이 아니어도, 갓 온 사람도 배고프면 한 끼 꺼내 먹는다", done: (me) => (me.djPut || 0) > 0 || myStructs().some((st) => st[1] === "나눔 뒤주") },
  { ch: 323, id: "djput", late: true, when: () => myStructs().some((st) => st[1] === "나눔 뒤주"), icon: "나눔 뒤주", text: "뒤주에 먹을 것 넣기", how: "남는 먹을 것을 넣어 두면 겨울에 갓 온 사람이 굶지 않는다. 누가 꺼내 먹으면 알려 준다", done: (me) => (me.djPut || 0) > 0 },
  { ch: 322, id: "jmmake", late: true, when: () => !!(S.me && S.me.inv["쌀밥"] && S.me.inv["소금"]), icon: "주먹밥", text: "주먹밥 뭉치기", craft: "주먹밥", how: "쌀밥 1, 소금 1 → 3덩이. 상하지 않는다. 가방에 두면 긴 밤 자다가 배가 꺼질 때 하나 꺼내 먹고 도로 잔다", done: (me) => (me.jmMade || 0) > 0 || !!me.inv["주먹밥"] },
  { ch: 321, id: "skmake", late: true, when: () => !!(S.wx && S.wx.season === "겨울" && S.me && (S.me.inv["뼈"] || 0) >= 2), icon: "뼈 스케이트", text: "뼈 스케이트 만들기", craft: "뼈 스케이트", how: "뼈 2, 끈 2. 정강이뼈를 납작하게 갈아 신 밑에 동여맨다. 겨울 언 강 위를 빨리 지친다", done: (me) => (me.skMade || 0) > 0 || !!me.inv["뼈 스케이트"] },
  { ch: 321, id: "skglide", late: true, when: () => !!(S.wx && S.wx.season === "겨울" && S.me && S.me.inv["뼈 스케이트"]), icon: "뼈 스케이트", text: "언 강 30m 지치기", how: "가방에 뼈 스케이트가 있으면 언 강 위에서 쓱쓱 빨라진다. 처음엔 자주 넘어지지만 지칠수록 는다", done: (me) => (me.skWalk || 0) >= 30 },
  { ch: 320, id: "sojustill", late: true, when: () => !!(S.me && (S.me.inv["막걸리"] || 0) >= 2), icon: "소줏고리", text: "소줏고리 발명하기", craft: "소줏고리", how: "토기 2, 진흙 2. 흙솥 위에 찬물 그릇을 맞물린 증류기. 막걸리를 끓여 맑은 소주를 받는다", done: (me) => (me.sojuMade || 0) > 0 || !!me.inv["소줏고리"] || !!me.inv["소주"] },
  { ch: 320, id: "sojumake", late: true, when: () => !!(S.me && S.me.inv["소줏고리"] && (S.me.inv["막걸리"] || 0) >= 2), icon: "소주", text: "막걸리로 소주 내리기", craft: "소주", how: "막걸리 2, 소줏고리, 불 곁 → 소주 1. 독해서 한 모금에 몸이 달아오르고, 상처를 씻어 낼 수도 있다", done: (me) => (me.sojuMade || 0) > 0 || !!me.inv["소주"] || (me.sojuDrunk || 0) > 0 },
  { ch: 320, id: "sojudrink", late: true, when: () => !!(S.me && S.me.inv["소주"]), icon: "소주", text: "추운 날 소주 한 잔", how: "마시면 10분 남짓 추위를 덜 탄다. 다친 몸이면 상처를 씻어 체력이 오른다. 금방 취하니 한 잔만", done: (me) => (me.sojuDrunk || 0) > 0 },
  { ch: 319, id: "somake", late: true, when: () => !!(S.me && (S.me.inv["대나무"] || 0) >= 2), icon: "소쿠리", text: "대오리로 소쿠리 엮기", craft: "소쿠리", how: "대나무 2, 끈 1. 허리춤에 끼고 열매·도토리·버섯·뽕잎을 따면 한 줌씩 더 담긴다. 많이 쓰면 터진다", done: (me) => (me.soMade || 0) > 0 || !!me.inv["소쿠리"] },
  { ch: 319, id: "sopick", late: true, when: () => !!(S.me && S.me.inv["소쿠리"]), icon: "소쿠리", text: "소쿠리 끼고 덤불 열매 따기", item: "열매", n: 99, res: "bush", how: "따다 보면 소쿠리에 한 줌씩 더 받는다. 손으로 쥘 때보다 넉넉하다", done: (me) => (me.soExtra || 0) > 0 },
  { ch: 318, id: "snmake", late: true, when: () => !!(S.me && S.me.inv["유황"] && (S.me.inv["송진"] || 0) > 0), icon: "성냥", text: "성냥 발명하기", craft: "성냥", how: "유황 1, 나뭇가지 1, 송진 1 → 6개비. 라이터 가스가 다 돼도 불·횃불을 한 번에 붙인다", done: (me) => (me.snMade || 0) > 0 || !!me.inv["성냥"] },
  { ch: 317, id: "bungput", late: true, when: () => myStructs().some((st) => st[1] === "연못") && !!(S.wx && S.wx.season !== "겨울"), icon: "물고기", text: "연못에 붕어 두 마리 풀기", how: "강에서 낚은 물고기를 내 연못에 풀어 기른다. 둘이 넘으면 날마다 새끼를 치고, 장구벌레를 먹어 모기가 준다", done: (me) => myStructs().some((st) => st[1] === "연못" && ((st[5] || {})["붕어"] || 0) >= 2) },
  { ch: 316, id: "hysulfur", late: true, when: () => !!(S.me && (S.me.onsenFound || 0) > 0 && (S.me.inv["숯"] || 0) >= 2), icon: "유황", text: "온천 바위에서 유황 긁기", how: "온천 곁 바위에 노란 유황이 핀다. 하루 한 번 긁는다. 화약 재료다", done: (me) => (me.hyMade || 0) > 0 || (me.inv["유황"] || 0) > 0 || (me.inv["화약"] || 0) > 0 || (me.inv["폭죽"] || 0) > 0 },
  { ch: 316, id: "hysalt", late: true, when: () => !!(S.me && (S.me.inv["박쥐똥"] || 0) >= 2 && S.me.inv["재"]), icon: "초석", text: "박쥐똥과 재로 초석 달이기", craft: "초석", how: "박쥐똥 2, 재 1, 토기, 불. 동굴 박쥐똥은 횃불 들고 굴 속에서 줍는다", done: (me) => (me.hyMade || 0) > 0 || (me.inv["초석"] || 0) > 0 || (me.inv["화약"] || 0) > 0 || (me.inv["폭죽"] || 0) > 0 },
  { ch: 316, id: "hymake", late: true, when: () => !!(S.me && S.me.inv["유황"] && S.me.inv["초석"]), icon: "화약", text: "화약 발명하기", craft: "화약", how: "숯 2, 유황 1, 초석 1 → 2. 곱게 빻아 섞은 까만 가루. 과학실에서 배운 흑색 화약", done: (me) => (me.hyMade || 0) > 0 || (me.inv["화약"] || 0) > 0 || (me.inv["폭죽"] || 0) > 0 },
  { ch: 316, id: "hycracker", late: true, when: () => !!(S.me && S.me.inv["화약"]), icon: "폭죽", text: "대통 폭죽 만들기", craft: "폭죽", how: "화약 1, 대나무 1 → 2. 어둠 속에서 호랑이가 다가오면 불 곁·횃불·라이터로 터뜨려 쫓는다. 명절 밤엔 잔치 불꽃", done: (me) => (me.hyBangs || 0) > 0 || (me.inv["폭죽"] || 0) > 0 },
  { ch: 315, id: "pcbuild", late: true, when: () => !!(S.me && (S.me.knows || []).includes("풍차")) || ["쌀", "조"].some((k) => ((S.me && S.me.inv[k]) || 0) >= 3), icon: "풍차", text: "풍차 발명하기", craft: "풍차", how: "장작 4, 돌 4, 삼베 2, 끈 2, 돌도끼. 강도 말도 없이 바람으로 곡식을 찧는다. 흐리거나 비·눈 오는 날 돈다", done: (me) => (me.pcBuilt || 0) > 0 || myStructs().some((st) => st[1] === "풍차") },
  { ch: 314, id: "ydmake", late: true, when: () => myStructs().some((st) => st[1] === "밭" && nearRiver(st[2], st[3], (S.balance || {})["yd.bank"] ?? 8)), icon: "용두레", text: "용두레 만들기", craft: "용두레", how: "장작 2, 끈 2, 돌도끼. 통나무를 파낸 큰 두레박을 장대에 매달아 강물을 밭으로 퍼 올린다", done: (me) => (me.ydScoops || 0) > 0 || !!me.inv["용두레"] },
  { ch: 314, id: "ydscoop", late: true, when: () => !!(S.me && S.me.inv["용두레"]) && myStructs().some((st) => st[1] === "밭" && nearRiver(st[2], st[3], (S.balance || {})["yd.bank"] ?? 8)), icon: "용두레", text: "강가 밭에 용두레로 물 대기", how: "토기 없이 그 밭과 곁 밭들이 한꺼번에 젖는다. 가뭄에 강가 밭을 살린다", done: (me) => (me.ydScoops || 0) > 0 },
  { ch: 313, id: "mcmake", late: true, when: () => !!(S.wx && S.wx.season === "여름" && S.me && S.me.inv["대나무"]), icon: "물총", text: "대나무 물총 만들기", craft: "물총", how: "대나무 1, 끈 1. 더운 여름날 강가에서 이웃에게 쏘면 둘 다 더위가 싹 가신다", done: (me) => (me.mcShots || 0) > 0 || !!me.inv["물총"] },
  { ch: 313, id: "mcshoot", late: true, when: () => !!(S.wx && S.wx.season === "여름" && S.me && S.me.inv["물총"]), icon: "물총", text: "이웃에게 물총 쏘기", how: "강가에선 물이 공짜, 아니면 물 토기 하나를 쓴다. 맞은 사람은 더위가 식고 둘 다 깔깔 웃는다. 주민은 도로 끼얹기도 한다", done: (me) => (me.mcShots || 0) > 0 },
  { ch: 312, id: "jtmake", late: true, when: () => myStructs().some((st) => st[1] === "창고"), icon: "쥐덫", text: "쥐덫 만들기", craft: "쥐덫", how: "나뭇가지 3, 돌 1, 끈 1. 납작한 돌을 가지로 버텨 세운 덫. 창고에 쥐가 꾀기 전에 놓아 두자", done: (me) => (me.jtSet || 0) > 0 || !!me.inv["쥐덫"] },
  { ch: 312, id: "jtset", late: true, when: () => !!(S.me && S.me.inv["쥐덫"]) && myStructs().some((st) => st[1] === "창고"), icon: "쥐덫", text: "창고에 쥐덫 놓기", how: "창고 곁에서 놓는다. 쥐가 곡식을 갉으려 하면 덫에 걸린다. 걸린 덫은 튕기니 다시 세워 두자", done: (me) => (me.jtSet || 0) > 0 },
  { ch: 311, id: "jbmake", late: true, when: () => !!(S.wx && (S.wx.season === "가을" || S.wx.season === "겨울")), icon: "짚방석", text: "짚방석 엮기", craft: "짚방석", how: "마른풀 5, 끈 1. 가방에 넣어 두면 불 없는 밤 열차 칸이나 움막에서 자는 동안 찬 바닥 냉기가 덜 올라온다", done: (me) => (me.jbNights || 0) > 0 || !!me.inv["짚방석"] },
  { ch: 310, id: "jeolgumake", late: true, when: () => !!(S.me && ["쌀", "조"].some((k) => (S.me.inv[k] || 0) >= 2)), icon: "절구", text: "절구 만들기", craft: "절구", how: "돌 3, 장작 1, 돌도끼. 물레방아가 멀어도 집에서 곡식을 찧어 가루를 낸다", done: (me) => (me.jeolguFlour || 0) > 0 || !!me.inv["절구"] },
  { ch: 310, id: "jeolgupound", late: true, when: () => !!(S.me && S.me.inv["절구"] && ["쌀", "조"].some((k) => (S.me.inv[k] || 0) >= 2)), icon: "가루", text: "절구에 곡식 찧기", how: "쌀이나 조 2되를 찧으면 가루 한 줌. 떡을 찔 수 있다. 곁에서 이웃도 절구질하면 맞방아로 빨리 찧는다", done: (me) => (me.jeolguFlour || 0) > 0 },
  { ch: 309, id: "dormake", late: true, when: () => !!(S.me && S.me.inv["밧줄"]), icon: "도르래", text: "도르래 발명하기", craft: "도르래", how: "장작 1, 밧줄 1, 돌도끼. 홈 판 바퀴에 밧줄을 걸면 무거운 걸 덜 힘들게 올린다. 가방에 있으면 오래 걸리는 것을 짓는 시간이 줄고, 무거운 짐 나르기도 빨라진다", done: (me) => (me.dorUses || 0) > 0 || !!me.inv["도르래"] },
  { ch: 308, id: "aphfix", late: true, when: () => myStructs().some((st) => st[1] === "밭" && (st[5] || {})["진딧물"]), icon: "무당벌레", text: "진딧물 낀 밭 살리기", how: "진딧물이 끼면 진을 빨려 더디 자란다. 재 2줌을 뿌리거나, 봄·여름 풀숲에서 잡은 무당벌레를 놓아 주자. 무당벌레는 며칠 밭을 지킨다", done: (me) => (me.aphAsh || 0) + (me.aphLady || 0) > 0 },
  { ch: 307, id: "nongmake", late: true, when: () => myStructs().some((st) => st[1] === "밭" || st[1] === "논"), icon: "꽹과리", text: "꽹과리 만들기", craft: "꽹과리", how: "청동 1, 끈 1. 치면 곁에서 김매고 모 내는 일손이 장단에 맞춰 빨라진다", done: (me) => (me.nongPlays || 0) > 0 || !!me.inv["꽹과리"] },
  { ch: 307, id: "nongplay", late: true, when: () => !!(S.me && S.me.inv["꽹과리"]), icon: "꽹과리", text: "꽹과리 장단에 들일하기", how: "밭이나 논 곁에서 꽹과리를 치면 곁 14m 안 김매기·모내기·보리밟기가 빨라지고 다들 흥이 난다", done: (me) => (me.nongPlays || 0) > 0 },
  { ch: 306, id: "kkwmake", late: true, icon: "꿩피리", text: "꿩피리 만들기", craft: "꿩피리", how: "뼈 1을 돌날로 갈아 만든다. 불면 장끼 소리가 나 꿩이 다가온다", done: (me) => (me.kkwCalls || 0) > 0 || !!me.inv["꿩피리"] },
  { ch: 306, id: "kkwcall", late: true, when: () => !!(S.me && S.me.inv["꿩피리"] && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.5), icon: "꿩피리", text: "풀밭에서 꿩피리로 꿩 꾀기", how: "낮에 풀밭에서 불면 꿩이 갸웃거리며 다가온다. 뛰지 말고 살금살금 기다렸다 활로 쏘자. 봄엔 더 멀리서 온다", done: (me) => (me.kkwLured || 0) > 0 },
  { ch: 305, id: "neowamake", late: true, when: () => myStructs().some((st) => recipes[st[1]] && recipes[st[1]].home && st[1] !== "기와집" && !(st[5] || {})["너와"]), icon: "너와", text: "너와 쪼개기", item: "너와", n: 8, craft: "너와", how: "장작 2를 돌도끼로 얇게 쪼개면 너와 3장. 8장과 누름돌 4개면 초가지붕을 너와로 바꾼다", done: (me) => (me.neowaRoofs || 0) > 0 || (me.inv["너와"] || 0) >= ((S.balance || {})["neowa.need"] ?? 8) },
  { ch: 305, id: "neowaroof", late: true, when: () => !!(S.me && (S.me.inv["너와"] || 0) >= ((S.balance || {})["neowa.need"] ?? 8)), icon: "너와", text: "지붕에 너와 얹기", how: "내 집 곁에서 너와를 비늘처럼 겹쳐 얹고 누름돌 4개로 누른다. 지붕이 덜 삭고 폭설·태풍·지진에도 덜 상한다", done: (me) => (me.neowaRoofs || 0) > 0 },
  { ch: 304, id: "sangyeo", late: true, when: () => !!(S.pos && S.graves && S.graves.some((g) => g[3] && g[6] !== "drop" && !g[10] && dist(g[1], g[2], S.pos.x, S.pos.y) < 60)), icon: "__grave", text: "이웃과 꽃상여로 떠난 이 보내기", how: "이름 있는 무덤 곁에 이웃 둘이 모이면 상엿소리를 메긴다. 꽃상여로 보낸 무덤엔 까마귀가 꼬이지 않고, 고인이 새긴 그림을 다 함께 되새긴다", done: (me) => (me.sangyeoLed || 0) + (me.sangyeoJoined || 0) > 0 },
  { ch: 303, id: "megicatch", late: true, when: () => !!(S.me && (S.me.inv["낚싯대"] || 0) > 0 && !(S.wx && S.wx.season === "겨울")), icon: "메기", text: "강에서 메기 낚기", how: "얼지 않은 강에서 낚다 보면 수염 난 메기가 걸린다. 메기는 땅이 흔들리기 전에 먼저 날뛴다", done: (me) => (me.megiCaught || 0) > 0 },
  { ch: 303, id: "megijar", late: true, when: () => !!(S.me && S.me.inv["메기"] && myStructs().some((st) => st[1] === "물독")), icon: "메기", text: "물독에 메기 기르기", how: "물이 찬 내 물독에 메기를 넣어 두면, 메기가 퍼덕이며 지진을 먼저 알린다. 물독이 마르면 죽는다", done: (me) => (me.megiJars || 0) > 0 },
  { ch: 302, id: "weblook", late: true, when: () => !!(S.me && S.me.web && !S.me.web[2]), icon: "거미줄", text: "아침 이슬 거미줄 살피기", how: "거미가 줄을 치면 날이 갠다. 맑은 아침 나무 사이 거미줄을 살피면 오늘 얼마나 맑을지 알고, 걷어 온 거미줄은 매미채에 감는다", done: (me) => (me.webLooks || 0) > 0 },
  { ch: 301, id: "antwatch", late: true, when: () => !!(S.me && S.me.ant && !S.me.ant[3]), icon: "__ant", text: "줄지은 개미 떼 들여다보기", how: "비가 오기 전엔 하늘보다 개미가 먼저 안다. 알을 물고 높은 데로 오르면 큰비, 구멍을 막으면 보통 비", done: (me) => (me.antWatches || 0) > 0 },
  { ch: 300, id: "kiimake", late: true, when: () => myStructs().some((st) => (st[1] === "밭" || st[1] === "논") && KII_CROPS.some((k) => ((st[5] || {})[k] || 0) > 0)), icon: "키", text: "곡식 까부를 키 결기", craft: "키", how: "나뭇가지 3, 끈 1, 마른풀 2. 쌀·조·보리·메밀·들깨를 거둘 때 가방에 있으면 쭉정이를 날려 더 거두고 검불도 챙긴다", done: (me) => (me.kiiMade || 0) > 0 || !!me.inv["키"] },
  { ch: 300, id: "kiiwinnow", late: true, when: () => !!(S.me && S.me.inv["키"]) && myStructs().some((st) => (st[1] === "밭" || st[1] === "논") && ((st[5] || {})["자람"] || 0) >= 100 && KII_CROPS.some((k) => ((st[5] || {})[k] || 0) > 0)), icon: "키", text: "키로 알곡 까부르기", how: "다 여문 쌀·조·보리·메밀·들깨를 거두면 키질로 쭉정이를 날린다. 비 오는 날은 안 된다", done: (me) => (me.kiiWinnows || 0) > 0 },
  { ch: 299, id: "ddlog", late: true, when: () => !!(S.me && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.5 && deadTreeNear(150)), icon: "장작", text: "고사목 장작 패기", how: "딱따구리가 쪼는 마른 나무는 서서 말라 죽은 고사목이다. 도끼로 패면 금세 쪼개지고 장작이 넉넉히 나온다", done: (me) => (me.ddLogs || 0) > 0 },
  { ch: 298, id: "biplay", late: true, when: () => !!(S.me && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.5), icon: "돌", text: "비석치기 세 단계 깨기", how: "납작한 돌 둘로 논다. 하나는 세우고 하나를 던지거나 발등·무릎·머리에 얹어 가서 쓰러뜨린다. 맞힐수록 눈대중이 늘어 돌팔매가 잘 맞는다", done: (me) => (me.biBest || 0) >= 3 },
  { ch: 297, id: "gangmake", late: true, when: () => !!(S.me && (S.me.inv["조청"] || S.me.inv["강정"])), icon: "강정", text: "강정 만들기", craft: "강정", how: "조청 1, 쌀 2, 불 곁. 쌀을 튀겨 조청에 버무려 굳힌다. 상하지 않는 길양식이고, 먹으면 기운이 난다", done: (me) => !!me.inv["강정"] || (me.gangMade || 0) > 0 },
  { ch: 297, id: "ganggift", late: true, when: () => !!(S.me && S.me.inv["강정"] && S.wx && S.wx.seol && curPeople().some((q) => q[0] !== S.me.id && !(q[4] & 2) && !(S.me.gangTo || []).includes(q[0]))), icon: "강정", text: "설날 강정 나누기", how: "설날 이웃에게 강정을 건네면 올 한 해 달콤하게 지내라는 덕담이 된다", done: (me) => (me.gangGifts || 0) > 0 },
  { ch: 296, id: "sgrake", late: true, when: () => !!(S.me && !S.me.inv["솔가리"] && sgPine(120)), icon: "솔가리", text: "소나무 밑 솔가리 긁기", how: "소나무 밑에 바싹 마른 솔잎이 수북하다. 긁어모으면 마른풀보다 잘 붙는 불쏘시개다. 겨울에도 늘 있다", done: (me) => (me.sgRaked || 0) > 0 },
  { ch: 295, id: "yjtrade", late: true, when: () => !!(S.me && S.me.yj && S.me.yj.left > 0 && Object.keys(S.me.yj.take).length), icon: "엿", text: "엿장수에게 고물 바꾸기", how: "철컥철컥 가위 소리가 나면 엿장수가 온 것이다. 이어폰·볼펜·교통카드 같은 쓸모없는 물건을 엿으로 바꿔 준다. 가방도 가벼워진다", done: (me) => (me.yjTraded || 0) > 0 },
  { ch: 294, id: "gmcall", late: true, season: ["봄", "여름", "가을"], when: () => !!(S.me && S.me.inv["물고기"] && !S.me.inv["가마우지"]), icon: "가마우지", text: "가마우지 부르기", how: "얼지 않은 강가에서 물고기를 흔들며 부르면 검은 가마우지가 받아먹고 어깨에 앉는다", done: (me) => !!me.inv["가마우지"] || (me.gmTamed || 0) > 0 },
  { ch: 294, id: "gmfish", late: true, season: ["봄", "여름", "가을"], when: () => !!(S.me && S.me.inv["가마우지"]), icon: "가마우지", text: "가마우지 고기잡이", how: "목에 끈을 매고(가방에 끈) 강에 풀면 자맥질해 삼키지 못한 물고기를 뱉어 놓는다. 끈이 없으면 몽땅 삼킨다", done: (me) => (me.gmFish || 0) > 0 },
  { ch: 293, id: "mtmake", late: true, when: () => !!(S.me && !S.me.inv["망태기"] && !S.me.inv["지게"]), icon: "망태기", text: "망태기 엮기", craft: "망태기", how: "끈 2, 마른풀 4. 새끼를 그물코로 엮어 멜빵을 단다. 어깨에 메면 가방에 물건이 더 든다", done: (me) => !!me.inv["망태기"] || !!me.inv["지게"] },
  { ch: 292, id: "grmake", late: true, when: () => !!S.me, icon: "굴렁쇠", text: "굴렁쇠 만들기", craft: "굴렁쇠", how: "나뭇가지 3, 끈 1. 싸리를 휘어 둥근 테를 묶고 끝이 갈라진 굴렁대를 깎는다", done: (me) => !!me.inv["굴렁쇠"] || (me.grDist || 0) > 0 },
  { ch: 292, id: "grroll", late: true, when: () => !!(S.me && S.me.inv["굴렁쇠"] && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.5), icon: "굴렁쇠", text: "굴렁쇠 굴리며 달리기", how: "들판에서 굴렁대로 테를 밀며 달린다. 걸음이 가볍고 신난다. 숲·바위·물에 들어서면 걸려 넘어진다. 넘어지지 않고 100m", done: (me) => (me.grBest || 0) >= 100 },
  { ch: 291, id: "sbask", late: true, when: () => !!(S.me && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.5 && curPeople().some((q) => q[0] !== S.me.id && !(q[4] & 2))), icon: "__chat", text: "이웃과 숨바꼭질", how: "곁의 이웃에게 숨바꼭질을 청하면 이웃이 술래가 되어 눈 감고 열을 센다. 그새 멀리 덤불·나무 뒤에 꼭꼭 숨자", done: (me) => !!me.sb || (me.sbPlays || 0) > 0 },
  { ch: 291, id: "sbhide", late: true, when: () => !!(S.me && (S.me.sb || ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.5)), icon: "__chat", text: "못 찾겠다 꾀꼬리", how: "술래 자리에서 멀리, 덤불 뒤에 숨을수록 못 찾는다. 술래가 두 손 들면 이긴다", done: (me) => (me.sbWins || 0) > 0 },
  { ch: 290, id: "hgfeast", late: true, when: () => !!(S.me && S.me.hgDue), icon: "__fire", text: "환갑잔치 열기", how: "이 땅에서 오래 살아 낸 사람은 환갑을 맞는다. 떡·술·먹을 것을 넉넉히 챙겨 불가에 이웃 셋 넘게 모이면 잔치를 연다. 모두 배불리 먹고 큰절을 올린다", done: (me) => !!me.hgDone },
  { ch: 289, id: "hwsorry", late: true, when: () => !!(S.me && (S.me.hwGrudge || []).length), icon: "__share", text: "언짢은 이웃에게 사과하고 화해하기", how: "훔치거나 다투어 이웃 마음에 앙금이 남았으면, 먹을 것이나 막걸리, 훔쳤던 물건을 들고 가서 고개 숙여 사과한다. 앙금이 다 풀리면 화해하고 수배도 풀린다", done: (me) => (me.hwMade || 0) > 0 },
  { ch: 288, id: "bsmake", late: true, season: ["가을", "겨울"], when: () => !!(S.me && (S.me.inv["솜"] || S.me.inv["버선"])), icon: "버선", text: "솜 두어 버선 짓기", craft: "버선", how: "삼베 1, 솜 1. 버선본대로 마름질해 솜을 두고 꿰맨다. 신으면 덜 춥고, 겨울 밖에서 동상이 훨씬 더디 온다", done: (me) => !!me.inv["버선"] || (me.bsDongji || 0) > 0 },
  { ch: 288, id: "bsgift", late: true, when: () => !!(S.me && S.me.dongji && S.me.inv["버선"]), icon: "버선", text: "동짓날 이웃에게 버선 지어 드리기", how: "동지부터 해가 길어진다. 새 버선을 지어 드리며 그 그림자를 밟고 오래 사시라 비는 것이 동지헌말이다", done: (me) => (me.bsDongji || 0) > 0 || !(S.me && S.me.dongji) },
  { ch: 287, id: "hsask", late: true, when: () => !!(S.me && S.me.hunger < ((S.balance || {})["hs.hungry"] ?? 40) && !shareFood(S.me.inv)), icon: "__share", text: "배고플 때 이웃에게 밥 한 술 청하기", how: "먹을 것이 떨어져 허기지면 곁 이웃에게 \"밥 한 술만…\" 청한다. 굶는 이를 모른 척하지 않는 게 이 땅의 인심이다. 받은 은혜는 잊지 말자", done: (me) => (me.hsAsked || 0) > 0 || (me.hsOwe || []).length > 0 || (me.hsRepaid || 0) > 0 },
  { ch: 287, id: "hsrepay", late: true, when: () => !!(S.me && (S.me.hsOwe || []).length && S.me.hunger >= 60 && shareFood(S.me.inv)), icon: "__share", text: "얻어먹은 은혜 갚기", how: "배고플 때 밥을 나눠 준 이웃에게, 먹을 것이 생기면 하나 건네 은혜를 갚는다. 서로 든든하다", done: (me) => (me.hsRepaid || 0) > 0 },
  { ch: 286, id: "jyfollow", late: true, night: true, when: () => !!(S.me && S.me.jySmoke), icon: "__fire", text: "저녁연기 따라 집 찾아오기", how: "해 질 녘엔 집 곁 불에서 밥 짓는 연기가 높이 오른다. 멀리 나와 길을 잃었으면 연기 기둥을 따라 걷자. 어두워지기 전에 닿아야 한다", done: (me) => (me.jyHome || 0) > 0 },
  { ch: 285, id: "jdsun", late: true, when: () => myStructs().some((st) => st[1] === "장독" && ((st[5] || {})["익음"] || 0) > 0), icon: "장독", text: "장독 뚜껑 열어 볕 쬐고 닫기", how: "장이 익는 동안 맑은 낮엔 뚜껑을 열어 볕을 쬐면 더 빨리 익는다. 비가 오거나 해가 지면 얼른 닫는다 (비설거지). 이웃 장독도 열려 있으면 대신 닫아 주자", done: (me) => (me.jdOpens || 0) > 0 || (me.jdHelped || 0) > 0 },
  { ch: 284, id: "prbat", late: true, season: ["봄", "여름", "가을"], icon: "빨래방망이", text: "빨래방망이 깎기", craft: "빨래방망이", how: "나뭇가지 2. 굵은 가지를 납작하게 깎는다. 빨랫돌 위 젖은 옷을 탕탕 두들기면 금세 때가 빠진다", done: (me) => !!me.inv["빨래방망이"] || (me.prWashes || 0) > 0 },
  { ch: 284, id: "prwash", late: true, season: ["봄", "여름", "가을"], icon: "빨래방망이", text: "강가 빨래터에서 빨래하기", how: "해 있고 비 안 올 때 강가에서 옷을 빤다. 뽀송한 옷엔 진드기가 덜 붙는다. 곁 이웃과 방망이질하며 수다를 떨면 서로 모르는 만드는 법을 귀동냥한다", done: (me) => (me.prWashes || 0) > 0 || !(S.wx && S.wx.season !== "겨울") },
  { ch: 283, id: "jachimake", late: true, icon: "자치기 채", text: "나뭇가지로 자치기 채 깎기", craft: "자치기 채", how: "나뭇가지 2. 팔뚝만 한 어미자와 손가락만 한 알을 깎는다. 알 양 끝은 비스듬히", done: (me) => !!me.inv["자치기 채"] || (me.jcPlays || 0) > 0 },
  { ch: 283, id: "jachiplay", late: true, when: () => !!(S.me && S.me.inv["자치기 채"]), icon: "자치기 채", text: "이웃과 자치기 겨루기", how: "해 있을 때 마당에 홈을 파고 알을 튕겨 올려 멀리 쳐낸다. 몇 자인지 어미자로 잰다. 곁 이웃이 맞수가 되어 알을 받아 내려 한다", done: (me) => (me.jcWins || 0) > 0 || (me.jcPlays || 0) >= 3 },
  { ch: 282, id: "kongseori", late: true, season: ["여름", "가을"], when: () => !!(S.me && S.me.ksOpen) && !!ksField(), icon: "콩대", text: "남의 콩밭에서 콩서리", how: "꼬투리가 통통하게 찬 늦여름·가을, 남의 콩밭에서 콩대 몇 포기를 몰래 뽑는다. 임자가 곁에 있으면 들키지만, 인심 좋은 임자는 구워 먹으라며 한 포기 쥐여 준다", done: (me) => (me.ksDone || 0) > 0 || (me.ksCaught || 0) > 0 || !(S.wx && ["여름", "가을"].includes(S.wx.season)) },
  { ch: 282, id: "kongroast", late: true, when: () => !!(S.me && ((S.me.inv["콩대"] || 0) >= 2 || S.me.inv["구운 콩"])), icon: "구운 콩", text: "콩대 그슬려 구운 콩 까먹기", craft: "구운 콩", how: "콩대를 모닥불에 통째로 얹어 그슬린다. 까맣게 탄 깍지를 까먹으면 입가가 숯검정. 같이 먹은 이웃과 서로 얼굴을 보고 깔깔 웃는다", done: (me) => (me.ksAte || 0) > 0 },
  { ch: 281, id: "yaho", late: true, icon: "__fire", text: "\"야호-!\" 외쳐 이웃 찾기", how: "넓은 땅에서 사람을 찾을 땐 두 손을 입에 모으고 야호를 외친다. 멀리서 대답이 오면 그쪽에 사람이 있다. 산 곁에선 메아리가 돌아온다. 남의 야호엔 대답해 주자", done: (me) => (me.yahoReplies || 0) > 0 || (me.yahoAnswers || 0) > 0 },
  { ch: 280, id: "suse", late: true, night: true, when: () => !!(S.wx && S.wx.suse), icon: "__fire", text: "섣달그믐 밤 새우기", how: "겨울 마지막 날 밤, 잠들지 않고 불가에서 묵은해를 지킨다. 자면 눈썹이 센다. 날이 밝으면 새해 복을 받는다. 잠든 이웃 눈썹에 가루를 바르는 장난도 한다", done: (me) => (me.suseAwake || 0) > 0 || !!me.suseLuck || !(S.wx && S.wx.season === "겨울") },
  { ch: 279, id: "byeolwish", late: true, night: true, when: () => !!(S.wx && S.wx.byeol), icon: "__moon", text: "별똥별에 소원 빌기", how: "맑은 여름·가을 밤, 별똥별이 쏟아지면 불가에서 하늘을 보며 소원을 빈다. 이웃과 함께 빌면 더 좋다. 큰 불덩이가 떨어지기도 한다", done: (me) => (me.byeolWishes || 0) > 0 },
  { ch: 279, id: "byeolpick", late: true, when: () => !!(S.wx && (S.wx.byeolStones || []).length), icon: "별똥돌", text: "떨어진 별똥돌 줍기", how: "불덩이가 떨어진 곳에 가면 그을린 구덩이 속에 묵직한 별똥돌이 있다. 날이 밝으면 가자. 쇠부리 가마에 넣으면 쇠가 나온다", done: (me) => (me.byeolFound || 0) > 0 },
  { ch: 278, id: "gyejoin", late: true, icon: "조가비", text: "이웃과 계 들기", how: "이웃 곁에서 계를 들자고 청한다. 장날마다 곗돈을 붓고 차례로 모인 곗돈을 몽땅 탄다. 목돈이 필요할 때 큰 힘이 된다", done: (me) => (me.gyeJoins || 0) > 0 },
  { ch: 278, id: "gyepay", late: true, when: () => !!(S.me && S.me.gyeDue), icon: "조가비", text: "장날 곗돈 붓기", how: "장날이면 곗돈을 붓는다. 모두 부으면 차례 계원이 곗돈을 탄다. 떼먹으면 계에서 쫓겨난다", done: (me) => (me.gyePaid || 0) > 0 },
  { ch: 277, id: "dongssuk", late: true, when: () => !!(S.me && (S.me.dong || ((S.me.inv["쑥"] || 0) >= 2 && S.me.inv["물 토기"]))), icon: "쑥물", text: "쑥물 달여 동상 채비", craft: "쑥물", how: "쑥 2, 물 토기 1을 불에 달인다. 겨울 밖에서 몸이 꽁꽁 얼면 손발에 동상이 든다. 쑥물에 담그면 풀린다. 이웃이 비벼 주어도 낫는다", done: (me) => (me.dongSoaks || 0) > 0 || (me.dongCured || 0) > 0 || !!me.inv["쑥물"] },
  { ch: 276, id: "ggsow", late: true, season: ["봄", "여름"], when: () => !!(S.me && S.me.inv["고구마"]), icon: "고구마", text: "밭에 고구마 묻기", how: "장날 보부상에게서 산 고구마를 봄·여름 빈 밭에 묻는다. 덩굴이 밭을 덮으며 뻗고 땅속에서 알이 든다", done: (me) => (me.ggHarvests || 0) > 0 || myStructs().some((st) => st[1] === "밭" && (st[5] || {})["고구마"]) },
  { ch: 276, id: "ggharvest", late: true, when: () => myStructs().some((st) => st[1] === "밭" && (st[5] || {})["고구마"]), icon: "고구마", text: "고구마 캐기", how: "덩굴 잎이 누렇게 들면 다 든 것. 덩굴을 걷고 흙을 헤쳐 캐자. 메마른 땅에서도 잘 든다", done: (me) => (me.ggHarvests || 0) > 0 },
  { ch: 276, id: "ggroast", late: true, when: () => !!(S.me && ((S.me.inv["고구마"] || 0) >= 2 || S.me.inv["군고구마"])), icon: "군고구마", text: "군고구마 나눠 먹기", craft: "군고구마", how: "고구마 2개를 모닥불 재에 묻어 굽는다. 이웃 곁에서 먹으면 반 갈라 나눠 먹는다. 겨울엔 몸이 더 데워진다", done: (me) => (me.ggRoasted || 0) > 0 },
  { ch: 275, id: "tokki", late: true, when: () => !!(S.me && S.me.tkOpen), icon: "가죽", text: "이웃과 토끼몰이", how: "눈이 푹푹 쌓인 겨울 낮, 이웃과 나란히 눈 덮인 덤불을 훑으며 소리쳐 몬다. 깊은 눈에 빠진 토끼는 멀리 못 뛴다. 혼자서는 못 한다", done: (me) => (me.tkCaught || 0) > 0 || !(S.wx && S.wx.season === "겨울") },
  { ch: 274, id: "sirhang", late: true, when: () => !!(S.me && (S.me.inv["무청"] || 0) > 0), icon: "시래기", text: "무청 덕장에 걸어 시래기 말리기", how: "무를 뽑을 때 딴 무청을 덕장 가로대에 엮어 걸면 바람에 꾸덕꾸덕 말라 시래기가 된다. 겨울 내내 썩지 않는 국거리", done: (me) => (me.inv["시래기"] || 0) > 0 || (me.sirEaten || 0) > 0 },
  { ch: 274, id: "sirsoup", late: true, when: () => !!(S.me && ((S.me.inv["시래기"] || 0) >= 2 || S.me.inv["시래깃국"])), icon: "시래깃국", text: "시래깃국 끓여 먹기", craft: "시래깃국", how: "시래기 2를 불려 토기에 푹 끓인다. 뜨끈한 국물에 몸이 데워지고, 겨울엔 한동안 든든하다", done: (me) => (me.sirEaten || 0) > 0 },
  { ch: 273, id: "jokmake", late: true, season: ["여름", "가을"], icon: "족대", text: "족대 엮기", craft: "족대", item: "족대", how: "나뭇가지 2에 끈 3으로 성긴 그물을 떠 붙인 뜰채. 강가 물풀 밑을 훑는다", done: (me) => !!me.inv["족대"] || (me.jokScoops || 0) > 0 },
  { ch: 273, id: "jokscoop", late: true, season: ["여름", "가을"], when: () => !!(S.me && S.me.inv["족대"]), icon: "물고기", text: "족대로 천렵하기", how: "얕은 강가 물풀 밑을 족대로 쭉 훑어 뜬다. 이웃이 곁에서 함께 뜨며 물을 밟아 고기를 몰면 훨씬 많이 든다", done: (me) => (me.jokScoops || 0) > 0 },
  { ch: 272, id: "halolook", night: true, late: true, when: () => !!(S.wx && S.wx.halo && S.me && !S.me.haloDone), icon: "__moon", text: "달무리 보고 날씨 읽기", how: "맑은 밤 달 둘레에 뿌연 무리가 지면 이튿날 비가 온다. 두 겹이면 큰비다. 지붕 밖에서 올려다보고 비 채비를 하자", done: (me) => (me.haloReads || 0) > 0 },
  { ch: 271, id: "majung", late: true, when: () => !!(S.me && !S.me.newcomer && shareFood(S.me.inv) && curPeople().some((q) => q[0] !== S.me.id && (q[4] & 8192) && !(S.me.majungTo || []).includes(q[0]))), icon: "__give", text: "갓 온 사람 마중하기", how: "열차 칸에서 막 눈뜬 사람은 아무것도 없다. 먹을 것 하나를 건네며 맞아 주면 서로 이름을 알고, 그 사람은 한동안 허기가 덜하다", done: (me) => (me.majungGiven || 0) > 0 },
  { ch: 270, id: "gorrattle", late: true, when: () => !!(S.wx && S.wx.season !== "겨울") && myStructs().some((st) => st[1] === "밭" && ((st[5] || {})["자람"] || 0) > 0), icon: "딸랑이 줄", text: "밭가에 딸랑이 줄 치기", craft: "딸랑이 줄", how: "밤마다 고라니가 내려와 밭 잎을 뜯는다. 끈 2에 조가비 6을 꿰어 나뭇가지 말뚝 사이에 매면, 건드릴 때 딸랑딸랑 울려 놀라 달아난다", done: (me) => (me.gorBuilt || 0) > 0 || S.structs.some((st) => st[1] === "딸랑이 줄" && st[4] === me.id) },
  { ch: 269, id: "dapgyo", night: true, late: true, when: () => !!(S.wx && S.wx.daebo && S.me && !S.me.dapDone) && S.structs.some((st) => st[1] === "다리" || st[1] === "징검다리"), icon: "다리", text: "대보름 밤 다리밟기", how: "정월 대보름 밤, 달빛 아래 다리를 세 번 건너면 한 해 다리 병이 없다. 걸음이 가볍고 뱀독에도 덜 붓는다. 이웃과 함께 건너면 더 좋다", done: (me) => (me.dapDones || 0) > 0 || !(S.wx && S.wx.season === "봄") },
  { ch: 268, id: "bingfish", late: true, when: () => !!(S.wx && S.wx.season === "겨울" && S.me && S.me.inv["낚싯대"]), icon: "빙어", text: "얼음 구멍에서 빙어 떼 낚기", how: "겨울 언 강 얼음 구멍에 낚싯줄을 드리우면 은빛 빙어가 줄줄이 문다. 곁에서 여럿이 함께 낚으면 떼가 더 몰려든다", done: (me) => (me.bingCaught || 0) > 0 || !(S.wx && S.wx.season === "겨울") },
  { ch: 268, id: "binggui", late: true, when: () => !!(S.me && ((S.me.inv["빙어"] || 0) >= 3 || S.me.inv["빙어구이"])), icon: "빙어구이", text: "빙어 꼬치 구워 먹기", craft: "빙어구이", how: "빙어 셋을 나뭇가지 꼬치에 꿰어 불에 구우면 든든하고 언 몸이 녹는다", done: (me) => (me.bingGui || 0) > 0 || (!(S.wx && S.wx.season === "겨울") && (me.inv["빙어"] || 0) < 3 && !me.inv["빙어구이"]) },
  { ch: 267, id: "gwidrink", late: true, when: () => !!(S.wx && S.wx.daebo && S.me && S.me.inv["막걸리"] && !S.me.gwiDone), icon: "막걸리", text: "대보름 아침 귀밝이술 마시기", how: "정월 대보름 아침, 데우지 않은 막걸리 한 모금. 그해엔 귀가 밝아 불빛 밖에서 호랑이 기척을 멀리서 먼저 듣는다. 곁의 이웃과 함께 마시면 더 좋다", done: (me) => (me.gwiDrinks || 0) > 0 || !(S.wx && S.wx.season === "봄") },
  { ch: 266, id: "ogokmake", late: true, when: () => !!(S.wx && S.wx.season === "봄" && S.me && ["쌀", "조", "콩", "팥", "보리"].every((k) => S.me.inv[k])), icon: "오곡밥", text: "다섯 곡식으로 오곡밥 짓기", craft: "오곡밥", how: "쌀·조·콩·팥·보리 하나씩, 토기, 불 → 세 그릇. 정월 대보름(봄 보름날)에 이웃과 나눠 먹는다", done: (me) => (me.ogokMade || 0) > 0 || !!me.inv["오곡밥"] },
  { ch: 266, id: "ogokshare", late: true, when: () => !!(S.wx && S.wx.daebo && S.me && S.me.inv["오곡밥"]), icon: "오곡밥", text: "대보름에 세 집과 오곡밥 나누기", how: "대보름날 서로 다른 세 사람에게 오곡밥을 건네면 그해 가을 곡식이 넉넉해진다", done: (me) => !!me.ogokLuck || !(S.wx && S.wx.season === "봄") },
  { ch: 265, id: "bdfind", late: true, when: () => !!(S.wx && S.wx.season === "봄"), icon: "버들가지", text: "봄 물가 버드나무에서 버들가지 꺾기", item: "버들가지", n: 1, how: "강가에 늘어진 버드나무. 봄에 물이 오르면 가지 껍질이 통째로 비틀려 빠진다", done: (me) => (me.bdFound || 0) > 0 || (me.bdMade || 0) > 0 || !!me.inv["버들피리"] || !(S.wx && S.wx.season === "봄") },
  { ch: 265, id: "bdmake", late: true, when: () => !!(S.me && S.me.inv["버들가지"]), icon: "버들피리", text: "버들가지 껍질을 빼 버들피리 깎기", craft: "버들피리", how: "버들가지 1, 돌날. 껍질을 통째로 비틀어 빼고 끝을 얇게 깎는다", done: (me) => (me.bdMade || 0) > 0 || !!me.inv["버들피리"] || (!(S.wx && S.wx.season === "봄") && !me.inv["버들가지"]) },
  { ch: 265, id: "bdplay", late: true, when: () => !!(S.me && S.me.inv["버들피리"]), icon: "버들피리", text: "물가에서 버들피리 불기", how: "삐리리- 봄 소리에 이웃이 귀를 기울이고, 봄 낮엔 먼 산 뻐꾸기가 화답한다. 마르면 갈라지니 봄 한철이다", done: (me) => (me.bdPlays || 0) > 0 || (!(S.wx && S.wx.season === "봄") && !me.inv["버들피리"]) },
  { ch: 264, id: "odipick", late: true, when: () => !!(S.wx && S.wx.season === "여름"), icon: "오디", text: "여름 뽕나무에서 까만 오디 따기", item: "오디", n: 5, res: "mulberry", how: "여름 뽕나무엔 까맣게 익은 오디가 달린다. 뽕잎을 따다 보면 오디가 한두 알씩 손에 든다", done: (me) => (me.odiFound || 0) >= 5 || (me.odiCheong || 0) > 0 || (me.inv["오디청"] || 0) > 0 || !(S.wx && S.wx.season === "여름") },
  { ch: 264, id: "odilaugh", late: true, when: () => !!(S.wx && S.wx.season === "여름" && S.me && (S.me.inv["오디"] || S.me.odiLips > 0)), icon: "오디", text: "오디 먹고 이웃과 마주 보고 웃기", how: "오디를 먹으면 입가가 보랏빛으로 물든다. 그 얼굴로 이웃 곁에 가면 서로 보고 웃음이 터진다", done: (me) => (me.odiLaughs || 0) > 0 || !(S.wx && S.wx.season === "여름") },
  { ch: 264, id: "odicheong", late: true, when: () => !!(S.me && ((S.me.inv["오디"] || 0) >= 4 || S.me.inv["오디청"])), icon: "오디청", text: "오디를 꿀에 재워 오디청 만들어 마시기", craft: "오디청", how: "오디 넷과 꿀 하나를 토기에 재우면 보랏빛 오디청 두 병. 마시면 더위를 덜 탄다", done: (me) => (me.odiCheong || 0) > 0 || (!(S.wx && S.wx.season === "여름") && !me.inv["오디청"] && (me.inv["오디"] || 0) < 4) },
  { ch: 263, id: "yaksu", late: true, when: () => !!(S.me && S.me.yaksu && S.me.yaksu.length && !S.me.yaksuDone), icon: "물 토기", text: "골짜기 약수터에서 약수 마시기", how: "바위틈에서 솟는 약수는 기운을 채우고 몸을 낫게 한다. 하루 한 번, 해 뜰 무렵 새벽 약수는 더 좋고 고뿔도 낫는다. 약수터에서 이웃을 만나면 인사를 나눈다", done: (me) => (me.yaksuDrinks || 0) > 0 || !(me.yaksu && me.yaksu.length) },
  { ch: 262, id: "tickcheck", late: true, when: () => !!(S.me && S.me.tickItch), icon: "쑥", text: "근질근질한 몸 살펴 진드기 떼기", how: "여름 풀숲 일 뒤엔 진드기가 옷 속으로 기어든다. 근질거리면 바로 몸을 살펴 떼자. 놔두면 진드기열을 앓는다. 긴 옷을 입거나 쑥을 지니면 덜 붙는다", done: (me) => (me.tickRemoved || 0) > 0 || !(S.wx && S.wx.season === "여름") },
  { ch: 261, id: "buchaegift", late: true, when: () => !!(S.me && S.me.dano && S.me.inv["부채"]), icon: "부채", text: "단오날 이웃에게 부채 건네기", how: "단오날 부채를 건네면 올여름 더위 먹지 말라는 마음이 전해진다. 둘 다 크게 기쁘다", done: (me) => (me.buchaeDano || 0) > 0 || !me.dano },
  { ch: 260, id: "seolpi", late: true, when: () => !!(S.wx && (S.wx.season === "겨울" || (S.wx.snowDeep || 0) > 0)), icon: "설피", text: "설피 엮어 깊은 눈 건너기", craft: "설피", how: "나뭇가지 4, 끈 2, 돌날. 겨울에 눈이 쌓이면 걸음마다 푹푹 빠진다. 둥근 눈신을 덧대면 눈 위를 걷는다", done: (me) => !!me.inv["설피"] || (me.seolpiMade || 0) > 0 },
  { ch: 259, id: "nokfind", late: true, season: ["봄"], icon: "녹각", text: "봄 풀숲에서 사슴이 떨군 뿔 줍기", item: "녹각", n: 1, how: "봄이면 사슴이 묵은 뿔을 떨군다. 풀을 뜯다 보면 녹각을 줍는다. 사슴이 노니는 곁이면 더 잘 보인다", done: (me) => !!me.inv["녹각"] || !!me.inv["녹각탕"] || (me.nokEaten || 0) > 0 || (me.nokFound || 0) > 0 },
  { ch: 259, id: "noktang", late: true, when: () => !!(S.me && (S.me.inv["녹각"] || S.me.inv["녹각탕"])), icon: "녹각탕", text: "녹각탕 달여 마시기", craft: "녹각탕", how: "녹각 1, 토기, 불 → 두 그릇. 마시면 기운이 가득 차고 한동안 추위를 덜 탄다. 남는 녹각은 장날 보부상이 좋은 값에 사 간다", done: (me) => (me.nokEaten || 0) > 0 },
  { ch: 258, id: "uchiclean", late: true, when: () => !!(S.structs && S.structs.some((st) => st[1] === "우물" && st[5] && st[5]["친날"] != null && (S.clockDay || 0) - st[5]["친날"] >= ((S.balance || {})["uchi.dirty"] ?? 6))), icon: "우물", text: "흐려진 우물 치기", how: "우물은 날이 가면 낙엽·이끼가 가라앉아 물이 흐려진다. 흐린 물을 마시면 배탈이 난다. 고인 물을 퍼내고 바닥을 걷어 내자. 이웃과 함께 치면 더 즐겁고, 칠석에 치면 우물고사다", done: (me) => (me.uchiCleans || 0) > 0 || !(S.structs && S.structs.some((st) => st[1] === "우물")) },
  { ch: 257, id: "otterfish", late: true, when: () => !!(S.wx && S.wx.otter && S.me && S.me.inv["낚싯대"]), icon: "물고기", text: "수달이 노는 여울에서 낚기", how: "수달은 물고기 많은 곳을 안다. 수달 한 쌍이 헤엄치는 여울 곁에서 낚싯줄을 드리우면 입질이 훨씬 잦다. 밤엔 곁 통발을 털어 가니 통발은 조금 떨어뜨려 두자", done: (me) => (me.otterFish || 0) > 0 || !me.inv["낚싯대"] },
  { ch: 257, id: "otterpick", late: true, season: ["봄"], when: () => !!(S.wx && S.wx.otter && S.me && S.me.otterPickOpen), icon: "물고기", text: "봄 강둑에 수달이 늘어놓은 물고기 얻기", how: "봄이면 수달이 잡은 물고기를 제사 지내듯 강둑에 죽 늘어놓는다(달제어). 하루 한 마리만 얻고 나머지는 수달 몫으로 두자", done: (me) => (me.otterPicks || 0) > 0 || !(S.wx && S.wx.season === "봄") },
  { ch: 256, id: "bobusell", late: true, when: () => !!(S.me && S.me.bobu && Object.keys(S.me.bobu.buy).length && S.me.bobu.purse > 0), icon: "조가비", text: "장날 보부상에게 특산물 팔기", how: "장날이면 보부상이 마을 어귀에 짐을 푼다. 곶감·꿀·모시·황모붓 같은 이 고장 물건을 조가비에 사 가고, 소금·쇠·씨앗을 판다", done: (me) => (me.bobuSold || 0) > 0 },
  { ch: 255, id: "gonggimake", late: true, when: () => !!(S.me && (S.me.inv["돌"] || (S.me.inv["공깃돌"] || 0) >= 5)), icon: "공깃돌", text: "공깃돌 다섯 알 갈기", craft: "공깃돌", how: "돌 1 → 공깃돌 5. 차돌을 깨 작은 알을 동글게 간다", done: (me) => (me.gonggiPlays || 0) > 0 || (me.inv["공깃돌"] || 0) >= 5 },
  { ch: 255, id: "gonggiplay", late: true, when: () => !!(S.me && (S.me.inv["공깃돌"] || 0) >= 5), icon: "공깃돌", text: "공기놀이 한 판", how: "앉은자리에서 한 단부터 다섯 단까지, 다 넘기면 꺾기로 년을 센다. 비 오는 날 집 안 놀거리, 이웃과 하면 더 즐겁다", done: (me) => (me.gonggiPlays || 0) > 0 },
  { ch: 254, id: "goyak", late: true, when: () => !!(S.me && S.me.inv["송진"] && S.me.inv["들기름"]), icon: "고약", text: "송진 고약 졸이기", craft: "고약", how: "송진 1, 들기름 1, 토기·불 → 3. 다쳤을 때 붙이면 체력이 오르고 한동안 상처가 빨리 아문다", done: (me) => (me.goyakMade || 0) > 0 || !!me.inv["고약"] },
  { ch: 253, id: "mosifind", late: true, season: ["여름"], icon: "모시풀", text: "여름 풀숲에서 모시풀 베기", item: "모시풀", n: 3, how: "여름 풀숲에서 풀을 뜯다 보면 잎 뒤가 하얀 모시풀을 벤다. 셋이면 모시 한 필", done: (me) => (me.inv["모시풀"] || 0) >= 3 || !!me.inv["모시"] || !!me.inv["모시옷"] },
  { ch: 253, id: "mosicloth", late: true, when: () => !!(S.me && ((S.me.inv["모시풀"] || 0) >= 3 || S.me.inv["모시"])), icon: "모시", text: "모시 째서 베 짜기", craft: "모시", how: "모시풀 3, 돌 → 모시 3. 껍질을 벗겨 이로 가늘게 째고 성글게 짠다", done: (me) => (me.inv["모시"] || 0) >= 3 || !!me.inv["모시옷"] },
  { ch: 253, id: "mosiot", late: true, when: () => !!(S.me && (S.me.inv["모시"] || 0) >= 3), icon: "모시옷", text: "모시 적삼 짓기", craft: "모시옷", how: "모시 3, 끈 1. 지니면 땡볕 더위가 훨씬 덜 쌓인다", done: (me) => !!me.inv["모시옷"] },
  { ch: 253, id: "jukbuin", late: true, season: ["여름"], when: () => !!(S.me && (S.me.inv["대나무"] || 0) >= 3), icon: "죽부인", text: "여름밤 끌어안을 죽부인 엮기", craft: "죽부인", how: "대나무 3, 끈 1. 여름밤 끼고 자면 시원해 기운이 더 찬다", done: (me) => !!me.inv["죽부인"] },
  { ch: 252, id: "ipchun", late: true, when: () => !!(S.me && S.me.ipchunOpen && S.me.inv["한지"] && S.me.inv["먹"] && (S.me.inv["붓"] || S.me.inv["황모붓"])) && !!homeStruct(), icon: "입춘첩", text: "대문에 입춘첩 붙이기", how: "입춘 무렵(겨울 끝날~봄 이틀째) 한지에 먹과 붓으로 '입춘대길'을 써 대문 기둥에 붙인다. 그해 이 집에서 자면 기운이 더 차오른다", done: (me) => !!me.ipchunDone },
  { ch: 251, id: "tuhopot", late: true, when: () => !!(S.me && S.me.inv["토기"] && ((S.me.inv["대나무"] || 0) >= 1 || (S.me.inv["투호 살"] || 0) >= 4)), icon: "투호 항아리", text: "마당에 투호 항아리 세우기", craft: "투호 항아리", how: "토기 1, 돌 2. 목 긴 항아리를 돌로 괴어 세운다", done: (me) => (me.tuhoPlays || 0) > 0 || myStructs().some((st) => st[1] === "투호 항아리") },
  { ch: 251, id: "tuhosal", late: true, when: () => myStructs().some((st) => st[1] === "투호 항아리"), icon: "투호 살", text: "투호 살 다듬기", craft: "투호 살", how: "대나무 1 → 살 4. 끝을 매끈하게 다듬은 가는 대살", done: (me) => (me.tuhoPlays || 0) > 0 || (me.inv["투호 살"] || 0) >= 4 },
  { ch: 251, id: "tuhothrow", late: true, when: () => (S.me && (S.me.inv["투호 살"] || 0) >= 4) && S.structs.some((st) => st[1] === "투호 항아리"), icon: "투호 항아리", text: "투호 한 판 던지기", how: "항아리에서 두어 걸음 물러나 살 넷을 던진다. 멀리 서서 넣으면 두 점. 다 넣으면 전호, 이웃이 환호한다", done: (me) => (me.tuhoPlays || 0) > 0 },
  { ch: 250, id: "sikfind", late: true, season: ["봄"], icon: "묘목", text: "봄 숲에서 묘목 뜨기", item: "묘목", n: 1, how: "봄에 나무를 하다 보면 그루터기 곁에 돋은 어린 나무를 뿌리째 뜬다", done: (me) => (me.sikFound || 0) > 0 || !!me.inv["묘목"] || (me.sikPlanted || 0) > 0 },
  { ch: 250, id: "sikplant", late: true, when: () => !!(S.me && S.me.inv["묘목"]), icon: "어린 나무", text: "집 곁에 나무 심기", craft: "어린 나무", how: "묘목 1. 한식(봄 사흘째)에 심으면 잘 산다. 엿새쯤 자라면 그늘이 지고, 뿌리가 산사태를 막고, 가지를 쳐 땔감을 얻는다", done: (me) => (me.sikPlanted || 0) > 0 || myStructs().some((st) => st[1] === "어린 나무") },
  { ch: 249, id: "jjoktrap", late: true, when: () => myStructs().some((st) => st[1] === "닭장" && (((st[5] || {})["닭"] || 0) > 0 || ((st[5] || {})["알"] || 0) > 0)), icon: "족제비 덫", text: "닭장 지킬 족제비 덫 엮기", craft: "족제비 덫", how: "나뭇가지 4, 끈 2, 돌 1. 밤마다 족제비가 닭장에 들어 알과 닭을 물어 간다. 덫을 놓거나 배부른 개를 곁에 두자", done: (me) => (me.jjokSets || 0) > 0 || !!me.inv["족제비 덫"] },
  { ch: 249, id: "jjokset", late: true, when: () => !!(S.me && S.me.inv["족제비 덫"]) && myStructs().some((st) => st[1] === "닭장"), icon: "족제비 덫", text: "닭장 앞에 족제비 덫 놓기", how: "닭장 쥐구멍 앞에 덫을 놓으면 밤에 든 족제비가 걸린다. 누런 꼬리털로 황모붓을 맨다", done: (me) => (me.jjokSets || 0) > 0 },
  { ch: 248, id: "sirumake", late: true, when: () => !!(S.me && ((S.me.inv["팥"] || 0) >= 2 || S.me.inv["시루"] || S.me.inv["시루떡"])), icon: "시루", text: "떡 찔 시루 굽기", craft: "시루", how: "진흙 3, 불. 바닥에 구멍을 숭숭 뚫은 질그릇. 물 끓는 토기 위에 얹어 김으로 찐다", done: (me) => (me.siruMade || 0) > 0 || !!me.inv["시루"] || (me.siruTteok || 0) > 0 },
  { ch: 248, id: "sirutteok", late: true, when: () => !!(S.me && S.me.inv["시루"]), icon: "시루떡", text: "팥시루떡 찌기", craft: "시루떡", how: "가루 2, 팥 2, 시루·토기·불. 가루 한 켜 팥고물 한 켜, 켜켜이 안쳐 찐다", done: (me) => (me.siruTteok || 0) > 0 || !!me.inv["시루떡"] },
  { ch: 248, id: "gosa", late: true, when: () => !!(S.me && S.me.inv["시루떡"]) && !!(homeStruct() || myStructs().some((st) => st[1] === "창고")), icon: "시루떡", text: "집 앞에서 고사 지내기", how: "집이나 창고 앞에 시루떡을 놓고 고사를 지내면 열이틀 동안 쥐가 덜 들고, 곁 이웃에게 고사떡이 돈다", done: (me) => (me.gosaCount || 0) > 0 },
  { ch: 247, id: "jorimake", late: true, when: () => !!(S.me && ((S.me.inv["대나무"] || 0) >= 2 || S.me.inv["조리"])), icon: "조리", text: "쌀 이는 조리 엮기", craft: "조리", how: "대나무 2, 끈 1. 지니고 쌀밥·보리밥을 지으면 돌과 뉘를 골라 한 그릇 더 나오곤 한다", done: (me) => (me.joriMade || 0) > 0 || !!me.inv["조리"] },
  { ch: 247, id: "jorihang", late: true, when: () => !!(S.me && S.me.joriOpen && S.me.inv["조리"]) && !!homeStruct(), icon: "복조리", text: "설날 대문에 복조리 걸기", how: "설날 무렵(봄 사흘째까지) 내 집에 조리를 걸면 복조리. 그해 거두는 곡식이 소복해진다", done: (me) => !!me.joriDone || (me.joriHung || 0) > 0 },
  { ch: 246, id: "mungmake", late: true, when: () => myStructs().some((st) => st[1] === "창고"), icon: "멍석", text: "창고 앞에 멍석 펴기", craft: "멍석", how: "마른풀 6, 끈 2. 짚을 엮은 큰 자리를 창고 앞마당에 편다", done: (me) => (me.mungBuilt || 0) > 0 || myStructs().some((st) => st[1] === "멍석") },
  { ch: 246, id: "mungspread", late: true, when: () => myStructs().some((st) => st[1] === "멍석"), icon: "멍석", text: "볕 좋은 날 곡식 널어 말리기", how: "맑은 낮 멍석에 창고 곡식을 널어 말리면 엿새 동안 장마 곰팡이가 덜 핀다", done: (me) => (me.mungSpreads || 0) > 0 },
  { ch: 245, id: "sutmake", late: true, when: () => !!(S.me && (S.me.inv["돌도끼"] || S.me.inv["숫돌"])), icon: "숫돌", text: "날 갈 숫돌 만들기", craft: "숫돌", how: "돌 2. 거친 돌 둘을 맞대어 물을 끼얹으며 문질러 숫돌을 만든다", done: (me) => (me.sutMade || 0) > 0 || !!me.inv["숫돌"] || (me.sutSharpens || 0) > 0 },
  { ch: 245, id: "sutsharpen", late: true, when: () => !!(S.me && S.me.inv["숫돌"]), icon: "숫돌", text: "숫돌에 도끼 날 갈기", how: "강가에서나 물 토기를 들고 숫돌에 물을 끼얹어 날을 간다. 한동안 나무·돌·풀이 쑥쑥 베어진다", done: (me) => (me.sutSharpens || 0) > 0 },
  { ch: 244, id: "mufind", late: true, season: ["여름", "가을"], icon: "무씨", text: "풀숲에서 들무 씨 털기", item: "무씨", n: 2, res: "grass", how: "여름·가을 풀숲에서 풀을 뜯다 보면 들무 꼬투리에서 무씨를 턴다", done: (me) => (me.muFound || 0) > 0 || (me.muHarvests || 0) > 0 },
  { ch: 244, id: "musow", late: true, season: ["여름", "가을"], when: () => !!(S.me && S.me.inv["무씨"]), icon: "무씨", text: "밭에 무씨 뿌리기", how: "늦여름·가을 빈 밭에 무씨를 뿌린다. 서리 전에 하얀 무가 굵어진다", done: (me) => (me.muHarvests || 0) > 0 || myStructs().some((st) => st[1] === "밭" && (st[5] || {})["무씨"]) },
  { ch: 244, id: "muharvest", late: true, when: () => myStructs().some((st) => st[1] === "밭" && (st[5] || {})["무씨"]), icon: "무", text: "무 뽑기", how: "무청이 무성하고 하얀 어깨가 흙 위로 솟으면 다 큰 것. 잡아당겨 뽑자", done: (me) => (me.muHarvests || 0) > 0 },
  { ch: 244, id: "dongchimi", late: true, when: () => !!(S.me && (((S.me.inv["무"] || 0) >= 2 && S.me.inv["소금"] && S.me.inv["물 토기"]) || S.me.inv["동치미"])), icon: "동치미", text: "동치미 담그기", craft: "동치미", how: "무 2, 소금 1, 물 토기 1. 무를 통째로 소금물에 담근다. 마시면 막힌 속이 뚫려 배탈이 가라앉는다", done: (me) => (me.dongchimiMade || 0) > 0 || !!me.inv["동치미"] },
  { ch: 243, id: "songhwa", late: true, season: ["봄"], icon: "송화가루", text: "늦봄 송화가루 털기", item: "송화가루", n: 2, how: "늦봄 소나무에서 나무를 하다 보면 노란 송홧가루가 피어오른다. 두 줌 모으자", done: (me) => (me.dasikFound || 0) > 0 && ((me.inv["송화가루"] || 0) >= 2 || (me.dasikMade || 0) > 0) },
  { ch: 243, id: "dasikmake", late: true, when: () => !!(S.me && (((S.me.inv["송화가루"] || 0) >= 2 && S.me.inv["꿀"]) || S.me.inv["다식"])), icon: "다식", text: "송화 다식 박기", craft: "다식", how: "송화가루 2, 꿀 1, 돌. 꿀에 갠 가루를 돌 틀에 박아 낸다. 상하지 않고, 성묘 때 올리면 정성이 크다", done: (me) => (me.dasikMade || 0) > 0 || !!me.inv["다식"] },
  { ch: 242, id: "hmwash", late: true, season: ["여름"], when: () => !!(S.me && S.me.hmOpen && S.me.inv["돌괭이"]), icon: "돌괭이", text: "여름 끝물 호미씻이", how: "김매기가 끝난 여름 끝물 낮, 강가에서 돌괭이를 씻어 건다. 이웃이 곁에 모이면 잔치가 된다. 그해엔 내 밭에 김이 덜 돋는다", done: (me) => (me.hmWashes || 0) > 0 },
  { ch: 241, id: "dmgive", late: true, season: ["여름"], when: () => !!(S.me && (S.me.inv["물 토기"] || S.me.inv["토기"])), icon: "물 토기", text: "이웃에게 등목해 주기", how: "여름에 물 토기를 들고 이웃 곁에서 엎드린 등에 찬물을 쫙 끼얹는다. 더위가 확 식고 한동안 덜 덥다. 서로 이름도 알게 된다", done: (me) => (me.dmGiven || 0) > 0 },
  { ch: 240, id: "jirenfind", late: true, when: () => !!(S.me && ((S.wx && S.wx.mud) || S.me.inv["지렁이"])), icon: "지렁이", text: "비 온 뒤 지렁이 줍기", item: "지렁이", n: 2, how: "비가 오거나 막 그친 진창에서 풀을 뜯다 보면 흙 위로 나온 지렁이를 줍는다", done: (me) => (me.jirenFound || 0) > 0 },
  { ch: 240, id: "jirenput", late: true, when: () => !!(S.me && (S.me.inv["지렁이"] || 0) >= 2) && myStructs().some((st) => (st[1] === "밭" || st[1] === "논") && ((st[5] || {})["땅심"] ?? 100) < 100), icon: "지렁이", text: "밭에 지렁이 놓아주기", how: "지렁이 2마리를 내 밭에 풀면 흙을 일궈 땅심이 오른다. 낚시 미끼로 지니면 입질도 잦다", done: (me) => (me.jirenPut || 0) > 0 || (me.jirenFish || 0) > 0 },
  { ch: 239, id: "chukmake", late: true, when: () => myStructs().some((st) => st[1] === "밭" || st[1] === "논"), icon: "측우기", text: "밭 곁에 측우기 세우기", craft: "측우기", how: "토기 2, 돌 2, 돌도끼. 돌 받침 위에 곧은 원통을 세워 빗물이 고인 깊이를 잰다", done: (me) => (me.chukBuilt || 0) > 0 || S.structs.some((st) => st[1] === "측우기" && S.pos && dist(st[2], st[3], S.pos.x, S.pos.y) < 60) },
  { ch: 239, id: "chukread", late: true, when: () => S.structs.some((st) => st[1] === "측우기"), icon: "측우기", text: "측우기 재기", how: "하루 한 번 측우기에 고인 빗물을 재면 둘레 밭·논에 물을 헤아려 대어 그날 곡식이 더 잘 자란다. 오래 비었으면 가뭄 기미", done: (me) => (me.chukReads || 0) > 0 },
  { ch: 238, id: "scmake", late: true, when: () => !!(S.me && ((S.me.inv["보리밥"] && (S.me.inv["열매"] || 0) >= 2) || S.me.inv["새참"])), icon: "새참", text: "들에 내갈 새참 싸기", craft: "새참", how: "보리밥 1, 열매 2. 주먹밥에 열매를 곁들여 광주리에 담는다. 한 번에 두 몫", done: (me) => (me.scMade || 0) > 0 || !!me.inv["새참"] || (me.scGiven || 0) > 0 },
  { ch: 238, id: "scgive", late: true, when: () => !!(S.me && S.me.inv["새참"]), icon: "새참", text: "밭일하는 이웃에게 새참 내가기", how: "밭·논 곁에서 일하는 이웃에게 새참을 건네면 밭둑에 앉아 먹고 힘을 낸다. 막걸리가 있으면 한 사발 곁들인다", done: (me) => (me.scGiven || 0) > 0 },
  { ch: 237, id: "daechuwed", late: true, season: ["봄"], icon: "돌", text: "대추나무 시집보내기", how: "봄에 대추나무 두 가지가 갈라진 틈에 돌을 하나 끼운다. 그해 가을 대추가 갑절로 열린다", done: (me) => (me.daechuWeds || 0) > 0 },
  { ch: 237, id: "daechupick", late: true, season: ["가을"], icon: "대추", text: "가을 대추 털기", item: "대추", n: 3, how: "가을 대추나무에서 나무를 하다 보면 가지를 흔들어 붉은 대추를 턴다. 시집보낸 나무면 더 많이", done: (me) => (me.daechuFound || 0) > 0 },
  { ch: 237, id: "daechucha", late: true, when: () => !!(S.me && (((S.me.inv["대추"] || 0) >= 3 && S.me.inv["꿀"]) || S.me.inv["대추차"])), icon: "대추차", text: "대추차 달여 마시기", craft: "대추차", how: "대추 3, 꿀 1, 토기, 불. 기운이 돌고, 겨울에 마시면 언 속이 녹는다", done: (me) => (me.daechuCha || 0) > 0 },
  { ch: 236, id: "gjmake", late: true, when: () => !!homeStruct() && !!(S.me && (S.me.inv["숯"] || S.me.inv["금줄"])), icon: "금줄", text: "숯 끼운 금줄 꼬기", craft: "금줄", how: "끈 2, 숯 1, 마른풀 1. 왼새끼를 꼬아 숯과 솔가지를 끼운다. 나쁜 기운이 들지 말라는 줄", done: (me) => (me.gjHung || 0) > 0 || !!me.inv["금줄"] },
  { ch: 236, id: "gjhang", late: true, when: () => !!(S.me && S.me.inv["금줄"]) && !!homeStruct(), icon: "금줄", text: "집 대문에 금줄 치기", how: "내 집 대문 곁에서 금줄을 두르면 이레 동안 집 둘레에서 돌림병이 덜 옮는다. 이웃도 조심해서 드나든다", done: (me) => (me.gjHung || 0) > 0 },
  { ch: 235, id: "songjin", late: true, season: ["봄", "여름"], icon: "송진", text: "소나무에서 송진 긁기", item: "송진", n: 1, how: "봄·여름 소나무에서 나무를 하다 보면 껍질 틈 송진을 긁는다. 지니고 횃불을 붙이면 관솔불이 되어 두 배 오래 탄다", done: (me) => (me.songjinFound || 0) > 0 },
  { ch: 234, id: "icepole", late: true, season: ["겨울"], icon: "장대", text: "살얼음 건널 장대 다듬기", craft: "장대", how: "장작 1, 돌도끼. 겨울 첫날·마지막 날 강 얼음은 얇아 꺼진다. 장대를 지니면 꺼질 때 가로 걸쳐 버틴다", done: (me) => !!me.inv["장대"] || (me.iceSaves || 0) > 0 },
  { ch: 233, id: "muljimake", late: true, when: () => myStructs().some((st) => st[1] === "밭"), icon: "물지게", text: "물 나를 물지게 매기", craft: "물지게", how: "장작 2, 끈 2, 돌도끼. 가방에 있으면 강가·우물에서 빈 토기를 한 번에 둘씩 채운다", done: (me) => (me.muljiMade || 0) > 0 || !!me.inv["물지게"] },
  { ch: 233, id: "muljidraw", late: true, when: () => !!(S.me && S.me.inv["물지게"] && (S.me.inv["토기"] || 0) >= 2), icon: "물 토기", text: "물지게로 강물 두 동이 긷기", how: "빈 토기 둘을 들고 강가로 가서 물을 길으면 한 번에 둘 다 찬다", done: (me) => (me.muljiDraws || 0) > 0 },
  { ch: 232, id: "gosure", late: true, when: () => !!(S.me && ["떡", "쌀밥", "보리밥", "콩조밥", "조 죽", "열매", "도토리묵", "쑥떡", "약과", "개암"].some((k) => S.me.inv[k])) && myStructs().some((st) => st[1] === "밭" && fieldCrop(st[5] || {})), icon: "열매", text: "밭에 고수레하기", how: "씨 뿌린 내 밭 곁에서 밥·떡·열매 한 술을 떼어 \"고수레!\" 던진다. 다음 새벽 까마귀가 씨를 쪼지 않는다 (하루 한 번)", done: (me) => (me.gosureCount || 0) > 0 },
  { ch: 231, id: "gaeampick", late: true, season: ["가을"], icon: "개암", text: "가을 개암 따기", item: "개암", n: 3, how: "가을 개암나무 덤불(잎자루 속 동그란 열매)에서 열매를 따면 개암이 나온다. 지니고 다니면 도깨비불이 홀리려 할 때 딱 깨물어 쫓는다", done: (me) => (me.gaeamFound || 0) > 0 },
  { ch: 230, id: "dorimake", late: true, when: () => myStructs().some((st) => st[1] === "밭" && ["콩", "보리", "들깨", "메밀"].some((k) => ((st[5] || {})[k] || 0) > 0)), icon: "도리깨", text: "타작할 도리깨 매기", craft: "도리깨", how: "장작 2, 끈 2, 돌도끼. 콩·보리·들깨·메밀을 거둘 때 가방에 있으면 낟알이 더 털린다. 이웃과 마주 치면 더", done: (me) => (me.doriMade || 0) > 0 || !!me.inv["도리깨"] },
  { ch: 230, id: "dorithresh", late: true, when: () => !!(S.me && S.me.inv["도리깨"]) && myStructs().some((st) => st[1] === "밭" && ((st[5] || {})["자람"] || 0) >= 100 && ["콩", "보리", "들깨", "메밀"].some((k) => ((st[5] || {})[k] || 0) > 0)), icon: "도리깨", text: "도리깨로 콩·보리 털기", how: "다 여문 콩·보리·들깨·메밀 밭을 거두면 도리깨로 휘휘 털어 더 거둔다", done: (me) => (me.doriThreshes || 0) > 0 },
  { ch: 229, id: "dwsell", late: true, when: () => !!(S.me && S.me.dwOpen), icon: "부채", text: "대보름 아침 더위팔기", how: "정월 대보름 아침, 이웃 이름을 불러 대답하면 \"내 더위 사 가라!\" 그해 여름 더위가 덜하다. 이미 판 사람에게 팔면 되받아쳐 도리어 산다", done: (me) => (me.dwSoldN || 0) > 0 },
  { ch: 228, id: "galfind", late: true, season: ["가을"], icon: "갈대", text: "가을 강가에서 갈대 베기", item: "갈대", n: 6, how: "가을 강가 풀숲을 베다 보면 하얀 꽃 핀 갈대가 섞여 나온다", done: (me) => (me.galFound || 0) > 0 && ((me.inv["갈대"] || 0) >= 6 || (me.galBuilt || 0) > 0) },
  { ch: 228, id: "galblind", late: true, when: () => !!(S.me && ((S.me.inv["갈대"] || 0) >= 6 || (S.me.galBuilt || 0) > 0)), icon: "갈대발", text: "집 앞에 갈대발 걸기", craft: "갈대발", how: "갈대 6, 끈 2. 발 그늘 밑은 여름 땡볕에도 더위가 덜 쌓인다", done: (me) => (me.galBuilt || 0) > 0 },
  { ch: 228, id: "galsweep", late: true, when: () => !!(S.me && ((S.me.inv["갈대"] || 0) >= 3 || S.me.inv["갈대 빗자루"])), icon: "갈대 빗자루", text: "갈대 빗자루로 마당 쓸기", craft: "갈대 빗자루", how: "갈대 3, 끈 1. 집·창고 곁 마당을 쓸면 개운하다. 곁 이웃도 웃는다 (하루 한 번)", done: (me) => (me.galSweeps || 0) > 0 },
  { ch: 227, id: "ygmake", late: true, when: () => !!(S.me && (((S.me.inv["가루"] || 0) >= 2 && S.me.inv["꿀"] && S.me.inv["들기름"]) || S.me.inv["약과"])), icon: "약과", text: "꿀 반죽 지져 약과 만들기", craft: "약과", how: "가루 2, 꿀 1, 들기름 1, 토기, 불. 들기름에 지져 꿀에 재운다. 상하지 않는다", done: (me) => (me.ygMade || 0) > 0 || !!me.inv["약과"] },
  { ch: 227, id: "yggift", late: true, when: () => !!(S.me && S.me.inv["약과"]), icon: "약과", text: "이웃에게 약과 건네기", how: "약과를 건네면 마음이 통해 서로 이름을 알게 된다. 처음 보는 사람에게 건네 보자", done: (me) => (me.ygGifts || 0) > 0 },
  { ch: 226, id: "jinclog", late: true, when: () => !!(S.me && ((S.wx && S.wx.mud) || (S.me.jinWalk || 0) > 0 || S.me.inv["나막신"])), icon: "나막신", text: "진창에 신을 나막신 깎기", craft: "나막신", how: "장작 1, 끈 1, 돌도끼. 비 온 뒤 진창에선 발이 빠져 걸음이 느리고 짚신이 금방 해진다. 굽 높은 나막신을 가방에 두면 진창에서 신는다", done: (me) => (me.jinMade || 0) > 0 || !!me.inv["나막신"] },
  { ch: 225, id: "otfind", late: true, season: ["여름"], icon: "옻", text: "여름 옻나무에서 옻 받기", item: "옻", n: 1, how: "줄기에 칼금 그은 자국이 있는 옻나무에서 여름에 나무를 하면 옻진을 받는다. 맨손이면 옻이 올라 한참 가렵다. 털장갑을 끼자", done: (me) => (me.otFound || 0) > 0 },
  { ch: 225, id: "otbowl", late: true, when: () => !!(S.me && ((S.me.inv["옻"] || 0) >= 2 || S.me.inv["옻칠 그릇"])), icon: "옻칠 그릇", text: "토기에 옻칠하기", craft: "옻칠 그릇", how: "옻 2, 토기 1. 검붉게 윤이 나는 옻칠 그릇은 썩지 않고 장터에서 비싸게 팔린다", done: (me) => (me.otBowls || 0) > 0 || !!me.inv["옻칠 그릇"] },
  { ch: 225, id: "otdak", late: true, when: () => !!(S.me && ((S.me.inv["옻"] && S.me.inv["닭"]) || S.me.inv["옻닭"])), icon: "옻닭", text: "옻닭 고아 먹기", craft: "옻닭", how: "닭 1, 옻 1, 토기, 불. 속이 뜨끈하고 힘이 돈다. 옻이 오른 동안엔 먹지 말 것", done: (me) => (me.otDak || 0) > 0 },
  { ch: 224, id: "sjlisten", night: true, late: true, season: ["봄"], when: () => !!(S.me && S.me.sjTree), icon: "소쩍새", text: "봄밤 소쩍새 울음 듣기", how: "봄밤 숲에서 소쩍새가 운다. \"솥적다\" 울면 풍년, \"소탱\" 울면 흉년. 미리 들어 두면 풍년엔 더 거두고 흉년은 비켜 간다", done: (me) => (me.sjHeard || 0) > 0 },
  { ch: 223, id: "cgmake", late: true, when: () => !!(S.me && ((S.me.inv["콩"] || 0) >= 3 || S.me.inv["띄울 콩"] || S.me.inv["청국장"])), icon: "띄울 콩", text: "콩 삶아 짚 깐 토기에 담기", craft: "띄울 콩", how: "콩 3, 마른풀 1, 토기, 불. 푹 삶은 콩을 마른풀(짚)을 깐 토기에 담는다", done: (me) => (me.cgMade || 0) > 0 || !!me.inv["띄울 콩"] || (me.cgDone || 0) > 0 },
  { ch: 223, id: "cgwait", late: true, when: () => !!(S.me && S.me.inv["띄울 콩"]), icon: "청국장", text: "불 곁·지붕 밑에서 청국장 띄우기", how: "띄울 콩을 들고 타는 불 곁이나 지붕 밑에 있으면 콩이 뜬다. 다 뜨면 고린내가 훅 퍼진다", done: (me) => (me.cgDone || 0) > 0 },
  { ch: 223, id: "cgstew", late: true, when: () => !!(S.me && (S.me.inv["청국장"] || S.me.inv["청국장찌개"])), icon: "청국장찌개", text: "청국장찌개 끓여 먹기", craft: "청국장찌개", how: "청국장 1, 토기, 불. 김치나 두부가 있으면 하나 넣어 끓인다. 겨울에 먹으면 속까지 뜨끈하다", done: (me) => (me.cgEaten || 0) > 0 },
  { ch: 222, id: "ssukpick", late: true, season: ["봄"], icon: "쑥", text: "봄 풀숲에서 쑥 뜯기", how: "봄 풀숲에서 풀을 뜯다 보면 향긋한 쑥이 섞여 나온다", done: (me) => (me.ssukFound || 0) > 0 },
  { ch: 222, id: "ssuktteum", late: true, when: () => !!(S.me && ((S.me.inv["쑥"] || 0) >= 3 || S.me.inv["뜸쑥"])), icon: "뜸쑥", text: "뜸쑥 만들어 뜸 뜨기", craft: "뜸쑥", how: "쑥 3, 돌. 말려 비벼 뭉친 뜸쑥을 배 위에 올려 불을 붙이면 속이 뜨끈하다. 배탈·고뿔이 가라앉는다", done: (me) => (me.ssukTteum || 0) > 0 },
  { ch: 222, id: "ssuktteok", late: true, when: () => !!(S.me && ((S.me.inv["쑥"] || 0) >= 2 || S.me.inv["쑥떡"])), icon: "쑥떡", text: "쑥떡 빚기", craft: "쑥떡", how: "쑥 2, 쌀밥 1, 돌. 밥에 쑥을 넣고 쳐서 빚는다. 오래 둬도 괜찮고 든든하다", done: (me) => (me.ssukTteok || 0) > 0 || !!me.inv["쑥떡"] },
  { ch: 221, id: "crowfind", late: true, when: () => !!(S.wx && (S.wx.crows || []).some((c) => !c[3])), icon: "생고기", text: "까마귀 떼 맴도는 곳 찾아가기", how: "까마귀는 주검과 고기 냄새를 맡고 그 위를 맴돈다. 멀리서도 보이니 잃어버린 짐이나 사냥감을 찾는 길잡이. 유난히 시끄러우면 호랑이가 곁에 있다", done: (me) => (me.crowFound || 0) > 0 },
  { ch: 221, id: "crowfield", late: true, when: () => myStructs().some((st) => (st[1] === "밭" || st[1] === "논") && ((st[5] || {})["자람"] || 0) < ((S.balance || {})["crow.young"] ?? 10) && ["씨앗", "콩", "볍씨", "배추씨", "목화씨", "참외씨", "호박씨", "메밀", "보리", "옥수수씨", "감자", "들깨"].some((k) => ((st[5] || {})[k] || 0) >= 2)), icon: "허수아비", text: "갓 뿌린 밭 곁에 허수아비 세우기", craft: "허수아비", how: "새벽마다 까마귀가 갓 뿌린 씨를 쪼아 먹는다. 밭 곁에 허수아비가 서 있으면 못 앉는다", done: (me) => (me.crowSaved || 0) > 0 || myStructs().some((st) => st[1] === "허수아비" && myStructs().some((f) => (f[1] === "밭" || f[1] === "논") && dist(f[2], f[3], st[2], st[3]) < ((S.balance || {})["scare.range"] ?? 8))) },
  { ch: 220, id: "gosaripick", late: true, season: ["봄"], icon: "고사리", text: "봄 숲 그늘에서 고사리 꺾기", how: "봄 풀숲, 특히 숲 그늘에서 풀을 뜯다 보면 돌돌 말린 고사리 순이 보인다. 날로는 독이 있다", done: (me) => (me.gosariFound || 0) > 0 },
  { ch: 220, id: "gosariboil", late: true, when: () => !!(S.me && (S.me.inv["고사리"] || 0) >= 4), icon: "삶은 고사리", text: "고사리 삶아 독 빼기", craft: "삶은 고사리", how: "고사리 4, 토기, 불. 데쳐서 찬물에 우리면 독이 빠진다", done: (me) => (me.gosariBoiled || 0) > 0 },
  { ch: 220, id: "gosaridry", late: true, when: () => !!(S.me && ((S.me.inv["삶은 고사리"] || 0) > 0 || (S.me.gosariBoiled || 0) > 0)), icon: "말린 고사리", text: "덕장에 걸어 고사리 말리기", how: "삶은 고사리를 덕장에 걸면 바람에 바싹 마른다. 말린 고사리는 겨울까지 상하지 않는다", done: (me) => (me.gosariDried || 0) > 0 },
  { ch: 220, id: "gosarinamul", late: true, when: () => !!(S.me && (S.me.inv["말린 고사리"] || S.me.inv["고사리나물"])), icon: "고사리나물", text: "고사리나물 볶아 먹기", craft: "고사리나물", how: "말린 고사리 1, 토기, 불. 겨울·봄에 먹으면 기운이 솟는다. 들기름이 있으면 둘러 먹는다", done: (me) => (me.gosariEaten || 0) > 0 },
  { ch: 219, id: "jeotdok", late: true, when: () => !!(S.me && S.me.inv["소금"] && ((S.me.inv["물고기"] || 0) >= 2 || (S.me.inv["다슬기"] || 0) >= 6 || (S.me.inv["참게"] || 0) >= 3)), icon: "젓독", text: "집 곁 그늘에 젓독 묻기", craft: "젓독", how: "토기 2, 돌 2. 소금에 절인 물고기를 넣어 두면 곰삭아 젓갈이 된다", done: (me) => (me.jeotBuilt || 0) > 0 || myStructs().some((st) => st[1] === "젓독") },
  { ch: 219, id: "jeotput", late: true, when: () => myStructs().some((st) => st[1] === "젓독"), icon: "소금", text: "소금에 물고기 절여 젓 담그기", how: "소금 1에 물고기 2 (다슬기 6, 참게 3도 된다). 이틀쯤 삭히면 젓갈. 여름엔 빨리, 겨울엔 더디 삭는다", done: (me) => (me.jeotPuts || 0) > 0 },
  { ch: 219, id: "jeottake", late: true, when: () => !!(S.me && (S.me.jeotPuts || 0) > 0), icon: "젓갈", text: "곰삭은 젓갈 뜨기", how: "다 삭으면 젓독에서 젓갈을 떠 온다. 상하지 않는다", done: (me) => (me.jeotTakes || 0) > 0 },
  { ch: 219, id: "jeotrice", late: true, when: () => !!(S.me && S.me.inv["젓갈"]), icon: "젓갈", text: "밥에 젓갈 곁들여 먹기", how: "쌀밥·보리밥·콩조밥·조 죽을 먹을 때 젓갈이 있으면 한 숟갈 곁들여 배가 훨씬 든든하다. 김장에 넣으면 김치가 넉넉해진다", done: (me) => (me.jeotRice || 0) > 0 },
  { ch: 218, id: "daraepick", late: true, season: ["가을"], icon: "머루", text: "덩굴 감긴 나무에서 다래·머루 따기", how: "가을, 덩굴이 휘감은 나무에서 나무를 하면 다래와 머루가 함께 딸려 온다. 다래는 아직 딱딱하다", done: (me) => (me.daraeFound || 0) > 0 },
  { ch: 218, id: "daraeeat", late: true, when: () => !!(S.me && (S.me.inv["다래"] || S.me.inv["풋다래"])), icon: "다래", text: "하루 묵힌 다래 먹기", how: "풋다래는 떫다. 하룻밤 묵히면 가방 속에서 말랑하고 달게 익는다. 그때 먹자", done: (me) => (me.daraeEaten || 0) > 0 },
  { ch: 218, id: "meoruju", late: true, when: () => !!(S.me && ((S.me.inv["머루"] || 0) >= 5 || S.me.inv["머루주"])), icon: "머루주", text: "머루주 담가 한 사발", craft: "머루주", how: "머루 5, 토기. 으깨 담가 두었다가 추운 날 한 사발 들이키면 한동안 추위를 덜 탄다", done: (me) => (me.meoruDrunk || 0) > 0 },
  { ch: 217, id: "deungmake", late: true, when: () => !!(S.me && ((S.me.deulPressed || 0) > 0 || S.me.inv["들기름"] || S.me.inv["밀초"])), icon: "연등", text: "집 앞에 연등 달기", craft: "연등", how: "한지 1, 대나무 2, 끈 1. 대나무 장대 끝에 한지 등을 매단다. 밤이면 은은히 밝아 맹수가 다가오지 못한다", done: (me) => (me.deungBuilt || 0) > 0 || myStructs().some((st) => st[1] === "연등") },
  { ch: 217, id: "deungfill", late: true, when: () => myStructs().some((st) => st[1] === "연등"), icon: "들기름", text: "연등에 들기름 넣기", how: "들기름이나 밀초를 연등 종지에 넣어 두면 해가 질 때 저절로 켜진다. 들기름 하나면 하룻밤 넘게 탄다", done: (me) => (me.deungFills || 0) > 0 },
  { ch: 217, id: "deungwish", night: true, late: true, when: () => !!(S.wx && S.wx.deungDay) && myStructs().some((st) => st[1] === "연등"), icon: "연등", text: "연등회 밤에 등불 아래 소원 빌기", how: "봄 넷째 날 밤은 연등회. 켜진 연등 곁에 서면 소원을 빈다. 마을에 연등이 셋 넘게 밝으면 모두 몸이 가뿐해진다", done: (me) => !!me.deungDone },
  { ch: 216, id: "ilsikbang", night: true, late: true, when: () => !!(S.wx && S.wx.ilsik > 0), icon: "토기", text: "일식에 토기·북 두드려 불개 쫓기", how: "한낮에 해가 이지러지면 하늘의 불개가 해를 문 것. 어둑해 호랑이도 깬다. 토기나 북을 두드리면 호랑이가 달아나고, 여럿이 두드리면 기운이 솟는다", done: (me) => (me.ilsikBangs || 0) > 0 },
  { ch: 115, id: "hailcover", icon: "거적", text: "내 밭에 거적 덮기", how: "밭 곁에서 거적을 씌운다. 우박이 와도 싹이 산다. 우박 땐 지붕 밑이나 삿갓을", done: (me) => (me.hailCovers || 0) > 0 },
  { ch: 106, id: "chimmake", icon: "침", text: "뼈를 갈아 침 만들기", item: "침", n: 1, craft: "침", how: "뼈 2, 돌날로 간다. 앓거나 다친 이웃을 놓아 준다", done: (me) => !!me.inv["침"] || (me.chimCount || 0) > 0 },
  { ch: 106, id: "chimgive", icon: "침", text: "앓거나 다친 이웃에게 침 놓기", how: "곁에서 혈자리에 놓으면 앓는 시간이 확 줄고 체력이 돌아온다. 놓을수록 손이 익는다", done: (me) => (me.chimCount || 0) > 0 },
  { ch: 105, id: "slingmake", icon: "돌팔매", text: "돌팔매 만들기", item: "돌팔매", n: 1, craft: "돌팔매", how: "끈 2, 가죽 1. 흔한 돌을 던진다", done: (me) => !!me.inv["돌팔매"] || (me.slingThrows || 0) > 0 },
  { ch: 105, id: "slinghit", icon: "돌팔매", text: "돌팔매로 토끼·꿩 맞히거나 날짐승 쫓기", how: "12m 안을 노린다. 작은 짐승은 한 방, 참새 떼·메뚜기 떼는 흩어진다. 던진 돌은 반쯤 다시 줍는다", done: (me) => (me.slingHits || 0) + (me.slingScares || 0) > 0 },
  { ch: 104, id: "pigpenmake", icon: "돼지우리", text: "집 곁에 돼지우리 치기", craft: "돼지우리", how: "나뭇가지 8, 끈 3, 돌도끼. 봄·여름 멧돼지를 잡으면 덤불 속 새끼를 데려올 수 있다", done: () => myStructs().some((st) => st[1] === "돼지우리") },
  { ch: 104, id: "pigput", icon: "멧돼지 새끼", text: "멧돼지 새끼를 우리에 넣기", how: "봄·여름에 멧돼지를 잡으면 새끼가 숨어 있곤 하다", done: (me) => myStructs().some((st) => st[1] === "돼지우리" && ((st[5] || {})["새끼"] || (st[5] || {})["돼지"])) || (me.pork || 0) > 0 },
  { ch: 104, id: "pigfeed", icon: "돼지우리", text: "구유에 먹이 붓기", how: "비지·도토리·열매·조·콩·버섯. 먹고 남는 것이 고기가 된다", done: (me) => (me.pigFeeds || 0) > 0 },
  { ch: 104, id: "pigtake", icon: "생고기", text: "다 자란 돼지 잡기", how: "새끼는 먹이가 있으면 이틀 남짓에 자란다. 한 쌍은 남기면 새끼를 친다", done: (me) => (me.pork || 0) > 0 },
  { ch: 103, id: "ginsengdig", icon: "산삼", text: "깊은 숲에서 산삼 캐기", item: "산삼", n: 1, res: "ginseng", how: "사방이 숲인 깊은 곳에 다섯 갈래 잎이 난다. 여름엔 빨간 열매가 달린다. 아침 일찍 떠나자", done: (me) => (me.ginsengFound || 0) > 0 },
  { ch: 103, id: "ginsengeat", icon: "산삼", text: "산삼 먹거나 귀한 이웃에게 주기", how: "먹으면 몸이 다 낫고 평생 뛰어도 덜 지친다. 주민에게 주면 크게 고마워한다", done: (me) => (me.ginsengEaten || 0) + (me.ginsengGifts || 0) > 0 },
  { ch: 102, id: "signmake", icon: "표지 장대", text: "길목에 표지 장대 세우기", craft: "표지 장대", how: "나뭇가지 3, 끈 2. 매듭으로 뜻을 남기면 지나는 사람 누구나 알아본다", done: () => myStructs().some((st) => st[1] === "표지 장대") },
  { ch: 102, id: "signset", icon: "표지 장대", text: "표지에 매듭 뜻 걸기", how: "'호랑이 조심'·'물 있음'·'먹을 것 나눠요' 같은 뜻을 건다. 말이 달라도 매듭은 통한다", done: (me) => (me.signSets || 0) > 0 },
  { ch: 101, id: "mosqnet", icon: "모기장", text: "모기장 짓기", item: "모기장", n: 1, craft: "모기장", how: "삼베 2, 끈 1. 여름밤 강가엔 모기가 떼로 물고, 물리면 학질에 걸린다", done: (me) => (me.inv["모기장"] || 0) > 0 || (me.mosqSafeNights || 0) > 0 },
  { ch: 101, id: "mosqnight", night: true, season: ["여름"], icon: "모기장", text: "모기장 치고 여름밤 자기", how: "모기장을 가지고 집에서 자면 모기가 못 문다. 불에 쑥 다발을 얹어도 연기가 막는다", done: (me) => (me.mosqSafeNights || 0) > 0 },
  { ch: 100, id: "daedong", icon: "마을 깃발", text: "마을 대동제 열기", how: "마을 한가운데서 먹을거리 6개(가방·창고)를 내놓으면 마을 사람이 다 모여 먹고 논다. 며칠 일손이 가볍고, 소문 듣고 주민이 마을에 든다. 철마다 한 번", done: (me) => (me.daedongCount || 0) > 0 },
  { ch: 99, id: "locustcatch", season: ["여름", "가을"], icon: "메뚜기", text: "밭에 온 메뚜기 떼 잡기", how: "메뚜기 떼가 오면 곁에서 덮쳐 잡는다. 밭 곁에 불을 피우면 연기가 막고, 닭장의 닭도 쪼아 먹는다", done: (me) => (me.locustCatches || 0) > 0 },
  { ch: 99, id: "locustroast", icon: "메뚜기 볶음", text: "메뚜기 볶아 먹기", item: "메뚜기 볶음", n: 1, craft: "메뚜기 볶음", how: "메뚜기 4마리를 불에 볶는다. 고소하다", done: (me) => (me.inv["메뚜기 볶음"] || 0) > 0 || (me.locustCatches || 0) >= 4 && !me.inv["메뚜기"] },
  { ch: 98, id: "seongmyo", icon: "__grave", text: "먼저 간 사람의 무덤 벌초하기", how: "돌날·낫으로 풀을 베고 먹을거리 하나를 올린다. 며칠 동안 새 발명이 잘 된다. 가을 첫 이틀은 추석", done: (me) => (me.seongmyo || 0) > 0 || !S.graves.some((g) => g[3] && g[6] !== "drop") },
  { ch: 97, id: "ditchdig", icon: "도랑", text: "강에서 밭까지 도랑 내기", craft: "도랑", how: "돌 4, 나뭇가지 2, 돌괭이. 강가에서 파면 가까운 내 밭까지 물길이 이어진다", done: () => myStructs().some((st) => st[1] === "도랑" && (st[5] || {})["밭"]) },
  { ch: 97, id: "ditchflow", icon: "도랑", text: "도랑물이 밭을 적시는 것 보기", how: "물길이 닿은 밭은 마르지 않는다. 물 긷는 품이 준다 (겨울·언 강은 빼고)", done: (me) => (me.ditchWater || 0) > 0 },
  { ch: 96, id: "tongbalmake", icon: "통발", text: "강가에 통발 담그기", craft: "통발", how: "나뭇가지 4, 끈 2, 돌날. 들어온 물고기는 못 나가는 통", done: () => myStructs().some((st) => st[1] === "통발") },
  { ch: 96, id: "tongbalbait", icon: "통발", text: "통발에 미끼 넣기", how: "열매·비지·뼈·생고기 하나. 그물과 달리 겨울 얼음 밑에서도 걸린다", done: (me) => (me.tongbalBaits || 0) > 0 },
  { ch: 96, id: "tongbaltake", icon: "가재", text: "통발 건지기", how: "물고기와 가재가 든다. 가재는 불에 구워 먹자", done: (me) => (me.tongbalFish || 0) + (me.tongbalCrayfish || 0) > 0 },
  { ch: 95, id: "roadlay", icon: "돌길", text: "집에서 돌길 세 칸 깔기", craft: "돌길", how: "돌 2, 진흙 1, 돌괭이. 납작한 돌을 진흙에 박아 한 칸씩 잇는다", done: () => myStructs().filter((st) => st[1] === "돌길").length >= 3 },
  { ch: 95, id: "roadwalk", icon: "돌길", text: "돌길 위로 오가기", how: "돌길 위에선 걸음이 가볍고, 비가 와도 진창이 안 된다", done: (me) => (me.roadWalk || 0) >= 20 },
  { ch: 94, id: "sundialmake", icon: "해시계", text: "집 앞에 해시계 세우기", craft: "해시계", how: "돌 3, 나뭇가지 1, 돌도끼. 막대 그림자로 때와 날을 읽는다", done: () => myStructs().some((st) => st[1] === "해시계") },
  { ch: 94, id: "sundialread", icon: "해시계", text: "해시계 그림자 읽어 날 세기", how: "낮에 그림자를 읽으면 지금 철의 몇째 날인지, 다음 철까지 며칠인지 안다", done: (me) => !!me.calendar },
  { ch: 94, id: "timelysow", season: ["봄", "여름"], icon: "씨앗", text: "철 첫머리에 때맞춰 씨 뿌리기", how: "봄·여름 첫 이틀 안에 뿌리면 거둘 때 더 나온다. 해시계로 날을 세어 두자", done: (me) => (me.timelySows || 0) > 0 },
  { ch: 93, id: "compostmake", icon: "두엄 더미", text: "밭 곁에 두엄 더미 만들기", craft: "두엄 더미", how: "나뭇가지 4, 마른풀 4. 콩 없이도 지친 땅을 살리는 거름을 삭힌다", done: () => myStructs().some((st) => st[1] === "두엄 더미") },
  { ch: 93, id: "compostput", icon: "마른풀", text: "두엄 더미에 풀·비지·뼈 쌓기", how: "세 개마다 거름 하나. 비 오는 날엔 빨리 삭는다", done: (me) => (me.compostPuts || 0) >= 3 },
  { ch: 93, id: "composttake", icon: "거름", text: "삭은 거름 푸기", how: "김이 그치고 검게 삭으면 다 된 것. 그동안 다른 일을 하자", done: (me) => !!me.inv["거름"] || (me.manures || 0) > 0 },
  { ch: 93, id: "manure", icon: "거름", text: "밭에 거름 뿌리기", how: "땅심이 오른다. 조를 거듭 심어 지친 밭에 좋다", done: (me) => (me.manures || 0) > 0 },
  { ch: 92, id: "gampick", season: ["가을"], icon: "감", text: "가을 덤불에서 감 다섯 따기", item: "감", n: 5, res: "bush", how: "가을엔 열매를 따다 보면 가지 끝 주홍빛 감도 딴다", done: (me) => (me.inv["감"] || 0) >= 5 || !!me.inv["곶감"] || (me.gotgamGifts || 0) > 0 || myStructs().some((st) => st[1] === "덕장" && ((st[5] || {})["감"] || (st[5] || {})["곶감"])) },
  { ch: 92, id: "gamhang", icon: "덕장", text: "덕장에 감 걸기", how: "껍질을 깎아 줄줄이 꿰어 바람 잘 드는 덕장에 건다", done: (me) => !!me.inv["곶감"] || (me.gotgamGifts || 0) > 0 || myStructs().some((st) => st[1] === "덕장" && ((st[5] || {})["감"] || (st[5] || {})["곶감"])) },
  { ch: 92, id: "gotgam", icon: "곶감", text: "곶감 거두기", item: "곶감", n: 1, how: "하얀 분이 피면 다 된 것. 그동안 다른 일을 하자", done: (me) => !!me.inv["곶감"] || (me.gotgamGifts || 0) > 0 },
  { ch: 92, id: "gotgamshare", icon: "곶감", text: "이웃에게 곶감 나누기", how: "겨울 밤 달디단 곶감 한 개. 이웃이 무척 반긴다", done: (me) => (me.gotgamGifts || 0) > 0 },
  { ch: 91, id: "dadumstone", icon: "다듬잇돌", text: "집 곁에 다듬잇돌 놓기", craft: "다듬잇돌", how: "돌 4, 돌도끼. 매끈한 돌 윗면을 판판하게 간다", done: () => myStructs().some((st) => st[1] === "다듬잇돌") },
  { ch: 91, id: "bangmang", icon: "방망이", text: "다듬이 방망이 깎기", item: "방망이", n: 1, craft: "방망이", how: "나뭇가지 2, 돌도끼", done: (me) => !!me.inv["방망이"] },
  { ch: 91, id: "dadum", icon: "다듬은 삼베", text: "삼베 세 필 다듬기", item: "다듬은 삼베", n: 3, how: "다듬잇돌에 삼베를 올리고 방망이로 똑딱똑딱. 밤에 두드리면 소리가 마을에 퍼진다", done: (me) => (me.inv["다듬은 삼베"] || 0) >= 3 || !!me.inv["두루마기"] },
  { ch: 91, id: "durumagi", icon: "두루마기", text: "두루마기 짓기", item: "두루마기", n: 1, craft: "두루마기", how: "다듬은 삼베 3, 실 1, 뼈바늘. 바람이 스미지 않아 덜 춥다", done: (me) => !!me.inv["두루마기"] },
  { ch: 90, id: "smithorder", icon: "쇠도끼", text: "이웃의 쇠 연장 부탁 받기", how: "쇠를 부릴 줄 알면 이웃이 찾아와 쇠도끼를 부탁한다. 하루 한 번", done: (me) => !!me.smithOrder || (me.smithJobs || 0) > 0 },
  { ch: 90, id: "smithforge", icon: "쇠", text: "부탁받은 쇠도끼 벼리기", how: "쇠 1, 나뭇가지 1, 끈 1. 쇠가 없으면 사철과 숯으로 다시 부리자", done: (me) => (me.smithJobs || 0) > 0 || (!!me.smithOrder && !!me.inv[me.smithOrder[2]]) },
  { ch: 90, id: "smithgive", icon: "조가비", text: "쇠도끼를 건네고 삯 받기", how: "부탁한 이웃에게 건네면 조가비를 받는다. 쇠도끼를 든 이웃은 나무를 빨리 해 온다", done: (me) => (me.smithJobs || 0) > 0 },
  { ch: 89, id: "sachul", icon: "사철", text: "강가 모래에서 사철 넷 거르기", item: "사철", n: 4, how: "토기에 모래를 담아 물속에서 살살 흔들면 무거운 검은 사철만 남는다", done: (me) => (me.inv["사철"] || 0) >= 4 || (me.ironSmelts || 0) > 0 },
  { ch: 89, id: "bloomery", icon: "쇠부리 가마", text: "풀무 달린 쇠부리 가마 쌓기", craft: "쇠부리 가마", how: "돌 8, 진흙 4, 가죽 1(풀무), 돌도끼", done: () => myStructs().some((st) => st[1] === "쇠부리 가마") },
  { ch: 89, id: "ironsmelt", icon: "숯", text: "사철과 숯으로 쇠 부리기", how: "사철 4, 숯 3. 장작으론 쇠가 녹지 않는다. 숯가마에서 숯을 구워 오자", done: (me) => (me.ironSmelts || 0) > 0 },
  { ch: 89, id: "irontake", icon: "쇠", text: "풀무를 밟아 쇠 꺼내기", how: "가마 곁에 있으면 풀무질로 두 배 빨리 달아오른다", done: (me) => (me.ironMade || 0) > 0 || !!me.inv["쇠"] || !!me.inv["쇠도끼"] },
  { ch: 89, id: "ironaxe", icon: "쇠도끼", text: "쇠를 두들겨 쇠도끼 만들기", item: "쇠도끼", n: 1, craft: "쇠도끼", how: "쇠 1, 나뭇가지 1, 끈 1. 불가에서 달궈 두들기고 담금질한다", done: (me) => !!me.inv["쇠도끼"] },
  { ch: 88, id: "wolfpost", icon: "횃대", text: "가축 우리 곁에 횃대 세우기", craft: "횃대", how: "겨울밤엔 늑대 떼가 닭장·토끼 우리를 노린다. 우리 곁 불빛 안엔 들어오지 못한다", done: (me) => (me.wolfWards || 0) > 0 || !penOf() || myStructs().some((st) => st[1] === "횃대" && dist(st[2], st[3], penOf()[2], penOf()[3]) < ((S.balance || {})["torchpost.radius"] ?? 5) + 2) },
  { ch: 88, id: "wolfnight", season: ["겨울"], night: true, icon: "횃대", text: "늑대 울음 들리는 밤 가축 지켜 내기", how: "해 질 녘 늑대 울음이 들리면 우리 곁 횃대에 불을 붙여 두자. 울타리나 개도 지켜 준다", done: (me) => (me.wolfWards || 0) > 0 || !penOf() },
  { ch: 87, id: "maetdol", icon: "맷돌", text: "돌을 쪼아 맷돌 만들기", item: "맷돌", n: 1, craft: "맷돌", how: "돌 6, 나뭇가지 1, 돌도끼. 두 짝을 맞춰 돌리면 콩이 갈린다", done: (me) => !!me.inv["맷돌"] },
  { ch: 87, id: "kongmul", icon: "콩물", text: "맷돌에 콩 갈아 콩물 짜기", item: "콩물", n: 1, craft: "콩물", how: "콩 3, 물 토기 1. 짜고 남은 비지는 찌개로 끓인다", done: (me) => !!me.inv["콩물"] || !!me.inv["두부"] || (me.dubuGifts || 0) > 0 },
  { ch: 87, id: "dubu", icon: "두부", text: "소금물 쳐서 두부 굳히기", item: "두부", n: 1, craft: "두부", how: "콩물 1, 소금 1. 불가에서 끓이며 소금물을 치면 몽글몽글 엉긴다", done: (me) => !!me.inv["두부"] || (me.dubuGifts || 0) > 0 },
  { ch: 87, id: "dubushare", icon: "두부", text: "이웃에게 두부 나누기", how: "따끈한 두부 한 모. 이웃이 무척 반긴다", done: (me) => (me.dubuGifts || 0) > 0 },
  { ch: 86, id: "hsmake", icon: "허수아비", text: "밭가에 허수아비 세우기", craft: "허수아비", how: "마른풀 4, 나뭇가지 3, 끈 1. 여문 밭엔 참새 떼가 내려앉는다. 밭에서 몇 걸음 떨어진 곳에", done: () => myStructs().some((st) => st[1] === "허수아비") },
  { ch: 86, id: "hshat", icon: "삿갓", text: "허수아비에게 삿갓 씌우기", how: "삿갓(마른풀 4, 나뭇가지 3, 끈 1)을 씌우면 사람인 줄 알고 참새가 더 잘 속는다", done: (me) => (me.scarecrowsDressed || 0) > 0 },
  { ch: 86, id: "hssave", icon: "허수아비", text: "허수아비가 참새 떼 쫓기", how: "밭을 떠나 있어도 허수아비가 지킨다. 여문 밭 곁을 비우고 다른 일을 하자", done: (me) => (me.scareSaves || 0) > 0 },
  { ch: 85, id: "ieong", icon: "이엉", text: "마른풀로 이엉 엮기", item: "이엉", n: 1, craft: "이엉", how: "마른풀 6, 끈 1. 지붕은 날마다 삭는다. 비 오면 더 빨리", done: (me) => !!me.inv["이엉"] || (me.thatches || 0) > 0 },
  { ch: 85, id: "thatch", icon: "이엉", text: "삭은 지붕에 이엉 잇기", how: "지붕이 새면 집 안도 춥고 비가 든다. 집 곁에서 이엉을 얹자", done: (me) => (me.thatches || 0) > 0 },
  { ch: 85, id: "thatchhelp", icon: "마을 깃발", text: "이웃과 함께 지붕 잇기", how: "품앗이로 일손을 부르거나 이웃이 곁에 있을 때 이엉을 이으면 더 두텁게 인다", done: (me) => (me.thatchHelpers || 0) > 0 },
  { ch: 84, id: "jwtorch", icon: "횃불", text: "쥐불 놓을 횃불 챙기기", item: "횃불", n: 1, craft: "횃불", how: "나뭇가지 1, 마른풀 1. 깡통 대신 횃불을 휘두른다", done: (me) => !!me.inv["횃불"] || (me.torch || 0) > 0 || (me.jwibulFields || 0) > 0 },
  { ch: 84, id: "jwibul", season: ["겨울", "봄"], night: true, icon: "횃불", text: "해 진 뒤 빈 밭둑에 쥐불 놓기", how: "겨울 끝 밤, 횃불을 휘둘러 밭둑 마른풀을 태운다. 땅심이 오르고 쥐가 덜 꾄다. 밭가에 나무가 있으면 불똥을 조심", done: (me) => (me.jwibulFields || 0) > 0 },
  { ch: 83, id: "ssuk", icon: "쑥 다발", text: "쑥 다발 묶기", item: "쑥 다발", n: 1, craft: "쑥 다발", how: "약초 2, 마른풀 2. 태우면 돌림병을 막는 연기가 난다", done: (me) => !!me.inv["쑥 다발"] || (me.smudges || 0) > 0 },
  { ch: 83, id: "smudge", icon: "쑥 다발", text: "불가에 쑥 연기 피우기", how: "타는 불에 쑥 다발을 얹자. 연기 안에선 돌림병이 옮지 않고, 앓는 이는 빨리 낫는다", done: (me) => (me.smudges || 0) > 0 },
  { ch: 83, id: "plaguecure", icon: "약탕", text: "돌림병 앓는 이웃에게 약탕 건네기", how: "기침하는 이웃 곁엔 오래 있지 말고, 약탕을 건네고 물러서자", done: (me) => (me.plagueCures || 0) > 0 },
  { ch: 82, id: "wedcord", icon: "청실홍실", text: "청실홍실 꼬기", item: "청실홍실", n: 1, craft: "청실홍실", how: "실 2, 쪽물 1, 열매물 1. 쪽빛 실과 붉은 실을 꼬아 맺는다", done: (me) => !!me.inv["청실홍실"] || !!me.spouse },
  { ch: 82, id: "wedfriend", icon: "__share", text: "마음 맞는 이웃과 가까워지기", how: "먹을 것을 건네고 도우면 고마움이 쌓인다. 마음이 열리면 청혼을 받아 준다", done: (me) => !!me.spouse || (me.wedCands || []).some((c) => c[1] >= ((S.balance || {})["wed.trust"] ?? 4)) },
  { ch: 82, id: "wedding", icon: "청실홍실", text: "청실홍실 내밀며 혼례 올리기", how: "짝이 되면 집과 창고를 함께 쓰고, 곁에 있으면 밤이 덜 춥다. 하객이 많을수록 좋다", done: (me) => !!me.spouse },
  { ch: 81, id: "wfpot", icon: "물 토기", text: "물 토기에 물 길어 두기", item: "물 토기", n: 1, how: "가문 날엔 산불이 난다. 토기에 강물을 길어 곁에 두자", done: (me) => !!me.inv["물 토기"] || (me.douses || 0) > 0 },
  { ch: 81, id: "wfdouse", icon: "물 토기", text: "산불에 물 끼얹어 끄기", how: "지키는 이 없는 모닥불에서 불똥이 튄다. 타는 나무 곁(불길엔 데지 않게)에서 물을 끼얹자", done: (me) => (me.douses || 0) > 0 },
  { ch: 81, id: "wfthree", icon: "물 토기", text: "산불 세 그루 끄기", how: "번지기 전에 끄자. 물이 떨어지면 강에서 다시 길어 온다", done: (me) => (me.douses || 0) >= 3 },
  { ch: 80, id: "giujeoff", icon: "구운 고기", text: "기우제에 올릴 제물 마련하기", how: "떡, 막걸리, 구운 고기 가운데 하나", done: (me) => (me.giujeCount || 0) > 0 || ["떡", "막걸리", "구운 고기", "꿀떡", "쌀밥", "삶은 알", "구운 물고기"].some((k) => me.inv[k]) },
  { ch: 80, id: "giuje", icon: "솟대", text: "가문 여름날 기우제 지내기", how: "불가나 돌탑·솟대 곁에서 제물을 올리고 빈다. 마을 사람이 많이 모일수록 하늘이 잘 듣는다", done: (me) => (me.giujeCount || 0) > 0 },
  { ch: 80, id: "giujerain", icon: "물 토기", text: "기우제로 비를 부르기", how: "하늘이 답이 없으면 사람을 더 모으거나 북을 쳐 흥을 돋우고 다시 빌자", done: (me) => (me.giujeRain || 0) > 0 },
  { ch: 79, id: "jangstall", icon: "가판", text: "장에 낼 가판 세우기", craft: "가판", how: "장작 3, 나뭇가지 4, 끈 1. 집 앞 길가에", done: () => myStructs().some((st) => st[1] === "가판") },
  { ch: 79, id: "jangput", icon: "조가비", text: "가판에 팔 물건 올리기", how: "남는 먹을거리나 재료를 올리자. 직업마다 파는 것이 다르다", done: (me) => (me.jangnalSales || 0) > 0 || myStructs().some((st) => st[1] === "가판" && Object.keys(st[5] || {}).some((k) => k !== "조가비")) },
  { ch: 79, id: "jangcall", icon: "가판", text: "장날에 손님 부르기", how: "사흘마다 장이 선다. 장날 낮엔 멀리서도 손님이 조가비를 챙겨 온다", done: (me) => (me.jangnalCalls || 0) > 0 },
  { ch: 79, id: "jangsell", icon: "조가비", text: "장날 하루에 세 개 팔기", how: "손님이 오면 기다리자. 목이 풀리면 다시 부르자", done: (me) => (me.jangnalBest || 0) >= 3 },
  { ch: 78, id: "doroi", icon: "도롱이", text: "마른풀로 도롱이 엮기", item: "도롱이", n: 1, craft: "도롱이", how: "마른풀 8, 끈 2. 어깨에 두르면 비에 젖어도 덜 식는다", done: (me) => !!me.inv["도롱이"] },
  { ch: 78, id: "satgat", icon: "삿갓", text: "삿갓 엮어 쓰기", item: "삿갓", n: 1, craft: "삿갓", how: "마른풀 4, 나뭇가지 3, 끈 1. 비를 가리고 여름 땡볕에 덜 지친다", done: (me) => !!me.inv["삿갓"] },
  { ch: 78, id: "rainwork", icon: "도롱이", text: "비 오는 날 도롱이 두르고 일하기", how: "비가 와도 움막에 갇혀 있지 말자. 도롱이를 두르면 밖에서 풀도 뜯고 나무도 한다", done: (me) => (me.rainWork || 0) >= 3 },
  { ch: 77, id: "orderfill", icon: "조가비", text: "마을 깃발에 걸린 주문 채우기", how: "마을마다 모자란 물건을 깃발에 건다. 갖다주면 조가비를 준다", done: (me) => (me.orderFills || 0) > 0 },
  { ch: 77, id: "ordertwo", icon: "지게", text: "보부상처럼 주문 두 번 채우기", how: "채운 뒤 얼마 지나면 새 주문이 걸린다. 남의 마을 주문은 먼 길 값까지 더 쳐 준다", done: (me) => (me.orderFills || 0) >= 2 },
  { ch: 76, id: "tpmake", icon: "횃대", text: "집 앞 밤길에 횃대 세우기", craft: "횃대", how: "장작 2, 돌 3, 마른풀 1, 돌도끼. 돌무더기에 장대를 꽂고 끝에 관솔을 묶는다", done: (me) => (me.torchpostLights || 0) > 0 || myStructs().some((st) => st[1] === "횃대") },
  { ch: 76, id: "tplight", icon: "횃대", text: "횃대에 불 붙이기", how: "장작 1과 불씨(부싯돌·횃불, 모닥불 곁). 불빛 안엔 호랑이가 들어오지 못한다", done: (me) => (me.torchpostLights || 0) > 0 },
  { ch: 76, id: "tptwo", icon: "횃대", text: "횃대 둘에 불 밝혀 밤길 잇기", craft: "횃대", how: "조금 떨어진 곳에 하나 더 세우고 둘 다 불을 붙이자. 집에서 밭·우물로 가는 길이 환해진다", done: (me) => (me.torchpostBest || 0) >= 2 },
  { ch: 75, id: "herbdig", icon: "약초", text: "산에서 약초 세 포기 캐기", item: "약초", n: 3, res: "herb", how: "바위 곁 그늘에 잎이 갈라진 풀. 뿌리째 캐 오자", done: (me) => (me.inv["약초"] || 0) >= 3 || myStructs().some((st) => st[1] === "약초밭") },
  { ch: 75, id: "herbbedmake", icon: "약초밭", text: "집 곁에 약초밭 일구기", craft: "약초밭", how: "약초 3, 마른풀 2, 돌괭이. 옮겨 심으면 집 곁에서 약초가 자란다", done: () => myStructs().some((st) => st[1] === "약초밭") },
  { ch: 75, id: "herbbedtake", icon: "약초", text: "약초밭에서 약초 캐기", how: "얼마 지나면 한 포기씩 자란다. 비가 오면 더 빨리", done: (me) => (me.herbbedTakes || 0) > 0 },
  { ch: 74, id: "nest", icon: "꿩 알", text: "풀숲에서 꿩 알 줍기", item: "꿩 알", n: 2, res: "grass", how: "봄·여름에 풀을 뜯다 보면 꿩 둥지가 나온다", done: (me) => (me.inv["꿩 알"] || 0) >= 2 || (me.chicks || 0) > 0 || myStructs().some((st) => st[1] === "닭장" && (st[5] || {})["품는 알"]) },
  { ch: 74, id: "coopmake", icon: "닭장", text: "집 곁에 닭장 엮기", craft: "닭장", how: "나뭇가지 8, 끈 2, 마른풀 3, 돌도끼", done: () => myStructs().some((st) => st[1] === "닭장") },
  { ch: 74, id: "coopput", icon: "꿩 알", text: "닭장에 꿩 알 품히기", how: "닭장 마른풀 둥지에 꿩 알을 묻자", done: (me) => (me.chicks || 0) > 0 || myStructs().some((st) => st[1] === "닭장" && (st[5] || {})["품는 알"]) },
  { ch: 74, id: "hatch", icon: "닭장", text: "꺼병이 깨기 기다리기", how: "얼마 뒤 알이 깬다. 그동안 모이(조·씨앗)를 챙겨 두자", done: (me) => (me.chicks || 0) > 0 },
  { ch: 74, id: "coopfeed", icon: "씨앗", text: "닭에게 모이 주기", how: "조·씨앗·볍씨·콩. 모이를 먹어야 알을 낳는다", done: (me) => (me.coopFeeds || 0) > 0 },
  { ch: 74, id: "eggtake", icon: "알", text: "닭장에서 알 거두기", how: "닭이 모이를 먹고 알을 낳는다. 삶으면 든든하다", done: (me) => (me.coopEggs || 0) > 0 },
  { ch: 73, id: "swingmake", icon: "그네", text: "큰 나무에 그네 매기", craft: "그네", how: "끈 4, 장작 1. 큰 나무 곁(5m 안)에서 가지에 동아줄을 맨다", done: () => S.structs.some((st) => st[1] === "그네") },
  { ch: 73, id: "swingplay", icon: "그네", text: "그네 타 보기", how: "그네 곁에서 발을 굴러 오른다. 탈수록 다리에 힘이 붙어 더 높이", done: (me) => (me.swings || 0) > 0 },
  { ch: 73, id: "swinghigh", icon: "그네", text: "그네로 4m 넘게 오르기", how: "여러 번 타 솜씨를 기르자. 여름에 구경꾼이 모이면 단오놀이가 된다", done: (me) => (me.swingBest || 0) >= 4 },
  { ch: 72, id: "beeboxmake", icon: "벌통", text: "불가 곁에 벌통 놓기", craft: "벌통", how: "장작 2, 마른풀 3, 밀랍 1, 돌도끼. 밀랍 냄새에 벌 떼가 찾아온다. 불 연기로 달래며 뜨기 좋게 불가 곁에", done: () => myStructs().some((st) => st[1] === "벌통") },
  { ch: 72, id: "beesettle", icon: "벌통", text: "벌 떼가 깃들기 기다리기", how: "겨울이 아니면 얼마 뒤 벌이 든다. 그동안 할 일을 하자", done: (me) => myStructs().some((st) => st[1] === "벌통" && (st[5] || {})["벌"]) || (me.beeboxHoney || 0) > 0 },
  { ch: 72, id: "beetake", icon: "꿀", text: "벌통에서 꿀 뜨기", how: "꿀이 고이면 연기를 쐬며(불 곁·횃불) 뜬다. 연기 없이 열면 쏘인다", done: (me) => (me.beeboxHoney || 0) > 0 },
  { ch: 71, id: "vestmake", icon: "가죽 갑옷", text: "가죽 갑옷 꿰매기", craft: "가죽 갑옷", item: "가죽 갑옷", n: 1, how: "가죽 4, 끈 3, 뼈바늘. 짐승에게 맞을 때 30% 덜 다친다. 맞을수록 닳는다", done: (me) => !!me.inv["가죽 갑옷"] || (me.armorBlocked || 0) > 0 },
  { ch: 71, id: "helmmake", icon: "청동 투구", text: "청동 투구 뜨기", craft: "청동 투구", item: "청동 투구", n: 1, how: "청동 2, 가죽 1, 거푸집. 불 곁에서. 20% 더 막고 닳지 않는다", done: (me) => !!me.inv["청동 투구"] },
  { ch: 70, id: "sotmake", icon: "가마솥", text: "모닥불 곁에 가마솥 걸기", craft: "가마솥", how: "청동 2, 돌 4, 거푸집. 불에서 5m 안에 건다", done: () => myStructs().some((st) => st[1] === "가마솥") },
  { ch: 70, id: "sotcook", icon: "고기 국", text: "가마솥에 국 끓이기", how: "가마솥 곁에서 익히면 두 배 빠르고, 국·죽은 한 솥에 두 그릇 더 나온다", done: (me) => (me.sotExtra || 0) > 0 },
  { ch: 70, id: "sotshare", icon: "고기 국", text: "가마솥 국을 이웃과 나누기", how: "배고파 보이는 이웃에게 국 한 그릇. 한 솥 끓여 나눠 먹는 게 마을이다", done: (me) => (me.sotShared || 0) > 0 },
  { ch: 69, id: "sicklemake", icon: "청동 낫", text: "청동 낫 두드리기", craft: "청동 낫", item: "청동 낫", n: 1, how: "청동 1, 나뭇가지 1, 끈 1. 불 곁에서 돌로 두드려 휘게 한다", done: (me) => !!me.inv["청동 낫"] || (me.sickleReaps || 0) > 0 },
  { ch: 69, id: "sicklereap", icon: "마른풀", text: "낫으로 풀 열 번 베기", res: "grass", how: "낫을 들면 풀·삼·들벼·약초를 두 배 빨리 벤다. 한 움큼씩 더 나오기도 한다", done: (me) => (me.sickleReaps || 0) >= 10 },
  { ch: 68, id: "jangmake", icon: "장승", text: "집 어귀에 장승 세우기", craft: "장승", how: "장작 4, 숯 1, 돌도끼. 부릅뜬 눈의 천하대장군·지하여장군 한 쌍", done: () => myStructs().some((st) => st[1] === "장승") },
  { ch: 68, id: "jangguard", night: true, icon: "장승", text: "장승이 밤도둑을 쫓는 것 보기", how: "밤이 되면 도둑이 불가를 노린다. 장승 곁 장작더미와 사람은 건드리지 못한다", done: (me) => (me.jangseungSaves || 0) > 0 },
  { ch: 67, id: "talmake", icon: "탈", text: "웃는 얼굴 탈 깎기", craft: "탈", item: "탈", n: 1, how: "장작 1, 열매물 1, 끈 1, 돌도끼. 붉게 칠한 웃는 얼굴", done: (me) => !!me.inv["탈"] || (me.talchumPlays || 0) > 0 },
  { ch: 67, id: "talplay", icon: "탈", text: "탈 쓰고 춤판 벌이기", how: "사람들 곁에서 탈을 쓰고 춤추면 주민들이 구경 온다", done: (me) => (me.talchumPlays || 0) > 0 },
  { ch: 67, id: "talcrowd", icon: "탈", text: "구경꾼 세 명 모으기", how: "춤추는 동안 곁에 온 사람을 센다. 마을 한가운데, 낮에 추면 많이 온다. 구경꾼이 먹을 것을 던져 주기도 한다", done: (me) => (me.talchumBest || 0) >= 3 },
  { ch: 66, id: "ssireumbuild", icon: "씨름판", text: "집 곁에 씨름판 깔기", craft: "씨름판", how: "마른풀 6, 돌 6. 마른풀을 두껍게 깔고 돌로 둘레를 두른다", done: () => S.structs.some((st) => st[1] === "씨름판") },
  { ch: 66, id: "ssireumplay", icon: "씨름판", text: "이웃과 씨름 한 판", how: "씨름판 곁에서 이웃과 샅바를 잡자. 배부르면 힘이 난다", done: (me) => (me.ssireumPlays || 0) > 0 },
  { ch: 66, id: "ssireumchamp", icon: "쌀", text: "하루에 내리 세 판 이겨 장사 되기", how: "지면 연승이 끊긴다. 같은 상대와는 숨 돌린 뒤에. 장사가 되면 쌀 다섯 되", done: (me) => (me.ssireumChamps || 0) > 0 },
  { ch: 65, id: "plowmake", icon: "쟁기", text: "청동 보습 쟁기 만들기", craft: "쟁기", how: "장작 3, 청동 1, 끈 2, 돌도끼. 말이 있어야 멜 수 있다", done: (me) => !!me.inv["쟁기"] || (me.plowed || 0) > 0 },
  { ch: 65, id: "plowfield", icon: "밭", text: "말 쟁기로 빈 밭 갈아엎기", how: "말을 데리고 빈 밭 곁에서 쟁기질. 땅심이 오르고 한 철 동안 더 거둔다", done: (me) => (me.plowed || 0) > 0 },
  { ch: 65, id: "plowsow", icon: "씨앗", text: "갈아 둔 밭에 씨 뿌리기", how: "깊이 간 밭에 조나 콩을 심자. 거둘 때 한 배 반을 거둔다", done: (me) => (me.plowSown || 0) > 0 },
  { ch: 64, id: "pumasicall", icon: "마을 깃발", text: "이웃에게 품앗이 청하기", how: "마을 이웃 곁에서 청하면 일손이 따라와 거들어 준다. 하루 한 번", done: (me) => (me.pumasiCalls || 0) > 0 },
  { ch: 64, id: "pumasiwork", icon: "장작", text: "일손과 함께 열 개 더 거두기", how: "일손이 곁에 있으면 거둘 때마다 한 사람에 하나씩 더 나온다", done: (me) => (me.pumasiExtra || 0) >= 10 },
  { ch: 64, id: "pumasirepay", icon: "구운 고기", text: "먹을 것으로 품 갚기", how: "도와준 이웃에게 먹을 것을 건네자. 품은 갚아야 다음에도 온다", done: (me) => (me.pumasiRepaid || 0) > 0 },
  { ch: 63, id: "yeonjabuild", icon: "연자방아", text: "집 곁에 연자방아 세우기", craft: "연자방아", how: "돌 8, 장작 4, 끈 2, 돌도끼. 강이 없어도 말이 돌린다", done: () => myStructs().some((st) => st[1] === "연자방아") },
  { ch: 63, id: "yeonjagrind", icon: "가루", text: "말을 곁에 두고 곡식 세 되 찧기", how: "돌확에 조나 쌀을 붓고 말과 함께 곁에 있으면 빙글빙글 돈다. 물레방아보다 두 배 빠르다", done: (me) => (me.yeonjaFlour || 0) >= 3 },
  { ch: 63, id: "yeonjatteok", icon: "떡", text: "찧은 가루로 떡 찌기", craft: "떡", item: "떡", n: 1, how: "가루 3, 토기, 불 곁에서", done: (me) => !!me.inv["떡"] },
  { ch: 62, id: "mountarm", icon: "활", text: "말 위에서 쏠 활과 화살 여섯 대", how: "말을 탄 채로 쏘면 더 멀리 맞힌다", done: (me) => !!(me.inv["활"] || me.inv["각궁"]) && ((me.inv["화살"] || 0) + (me.inv["깃 화살"] || 0)) >= 6 || (me.mountedKills || 0) > 0 },
  { ch: 62, id: "mounthit", icon: "말", text: "말을 달리며 짐승 맞히기", how: "풀밭의 사슴을 말 위에서 쏘자. 멀리서도 닿는다", done: (me) => (me.mountedHits || 0) > 0 },
  { ch: 62, id: "mountkill", icon: "생고기", text: "말 위에서 짐승 두 마리 잡기", how: "옛 무덤 벽화의 사냥꾼처럼", done: (me) => (me.mountedKills || 0) >= 2 },
  { ch: 61, id: "cartmake", icon: "달구지", text: "말에 멜 달구지 만들기", craft: "달구지", item: "달구지", n: 1, how: "장작 6, 나뭇가지 4, 끈 4, 돌도끼. 말이 끌면 짐을 서른 개 더 싣는다", done: (me) => !!me.inv["달구지"] },
  { ch: 61, id: "cartfill", icon: "장작", text: "달구지 가득 짐 싣기 (40개)", how: "말이 끄니 무겁지 않다. 장작·돌·풀을 한가득 거두자", done: (me) => (me.cartHaul || 0) >= 40 },
  { ch: 61, id: "cartstore", icon: "창고", text: "창고에 짐 40개 부리기", how: "한가득 실어 와 창고에 부리자. 겨울 채비가 한 번에 끝난다", done: (me) => (me.cartStored || 0) >= 40 },
  { ch: 60, id: "horsebean", icon: "콩", text: "들말에게 줄 콩 세 알 챙기기", item: "콩", n: 3, how: "덤불 열매를 따면 콩이 섞여 나온다. 창고에 있으면 꺼내자", done: (me) => (me.inv["콩"] || 0) >= 3 || !!me.inv["말"] },
  { ch: 60, id: "horsetame", icon: "말", text: "풀밭의 들말 길들이기", how: "콩을 쥐면 들말이 덜 놀란다. 살금살금 다가가 콩을 세 번 건네자", done: (me) => !!me.inv["말"] || (me.horsesTamed || 0) > 0 },
  { ch: 60, id: "horseride", icon: "말", text: "말 타고 300m 달리기", how: "뭍에선 말을 타고 다닌다. 풀밭에선 두 배 가까이 빠르고 짐도 더 싣는다", done: (me) => (me.horseWalk || 0) >= 300 },
  { ch: 59, id: "wheelbuild", icon: "돌림판", text: "불 곁에 돌림판 놓기", craft: "돌림판", how: "돌 3, 나뭇가지 2, 진흙 2. 토기는 불 곁에서 빚으니 돌림판도 불 곁에", done: () => myStructs().some((st) => st[1] === "돌림판") },
  { ch: 59, id: "wheelpot", icon: "토기", text: "돌림판으로 토기 네 개 빚기", how: "돌림판과 불 사이에 서서 토기를 빚으면 빠르고, 한 번에 둘씩 나온다", done: (me) => (me.wheelPots || 0) >= 4 },
  { ch: 59, id: "potgift", icon: "토기", text: "이웃에게 토기 나눠 주기", how: "그릇이 없는 이웃이 많다. 하나 건네자", done: (me) => (me.potGifts || 0) > 0 },
  { ch: 58, id: "beararm", icon: "활", text: "곰 잡을 활과 화살 열 대 챙기기", how: "반달곰은 크고 질기다. 가까이 가면 덮치니 활로 멀리서. 각궁이면 더 좋다", done: (me) => (me.inv["활"] || me.inv["각궁"]) && ((me.inv["화살"] || 0) + (me.inv["깃 화살"] || 0)) >= 10 || (me.bearKills || 0) > 0 },
  { ch: 58, id: "bearhunt", icon: "곰가죽", text: "깊은 숲에서 반달곰 잡기", how: "곰 발자국을 따라 깊은 숲으로. 꿀은 두고 가자 (냄새 맡고 덮친다). 다치면 불가로 물러서자. 겨울잠 자는 곰은 깨우지 말자", done: (me) => (me.bearKills || 0) > 0 },
  { ch: 58, id: "bearcoat", icon: "곰가죽 옷", text: "곰가죽 옷 짓기", craft: "곰가죽 옷", item: "곰가죽 옷", n: 1, how: "곰가죽 1, 끈 2, 뼈바늘. 한겨울 칼바람도 뚫지 못한다", done: (me) => !!me.inv["곰가죽 옷"] },
  { ch: 57, id: "nuruk", icon: "누룩", text: "조로 누룩 띄우기", craft: "누룩", item: "누룩", n: 1, how: "조 2, 물 토기 1. 곡식을 축여 밟아 띄운 술밑", done: (me) => !!me.inv["누룩"] || (me.brews || 0) > 0 },
  { ch: 57, id: "suldok", icon: "술독", text: "집 곁에 술독 앉히기", craft: "술독", how: "진흙 5, 토기 1, 마른풀 2. 그늘에 앉혀 짚으로 감싼다", done: () => myStructs().some((st) => st[1] === "술독") },
  { ch: 57, id: "brewput", icon: "쌀밥", text: "쌀밥과 누룩으로 술 빚기", how: "쌀밥 2, 누룩 1, 물 토기 1을 술독에 안친다", done: (me) => (me.brews || 0) > 0 },
  { ch: 57, id: "brewtake", icon: "막걸리", text: "다 익은 막걸리 뜨기", how: "한나절이면 뽀글뽀글 괸다. 기다리는 동안 다른 일을 하자", done: (me) => !!me.inv["막걸리"] || (me.sulCups || 0) + (me.sulGifts || 0) > 0 },
  { ch: 57, id: "sulshare", icon: "막걸리", text: "이웃과 막걸리 한 사발 나누기", how: "건네면 몹시 반가워한다. 나도 한 사발. 석 잔부터는 취하니 조심", done: (me) => (me.sulGifts || 0) > 0 },
  { ch: 56, id: "drummake", icon: "북", text: "가죽을 메워 북 만들기", craft: "북", item: "북", n: 1, how: "가죽 1, 장작 1, 끈 2, 돌날. 통나무 테에 가죽을 팽팽히", done: (me) => !!me.inv["북"] || (me.drumBeats || 0) > 0 },
  { ch: 56, id: "drumbeat", icon: "북", text: "이웃 곁에서 북 치기", how: "북소리가 닿는 사람마다 흥이 나 일이 빨라진다", done: (me) => (me.drumListeners || 0) > 0 },
  { ch: 56, id: "drumwork", icon: "장작", text: "흥 난 김에 열 가지 거두기", how: "흥이 이어지는 동안 나무·풀·열매를 거두자. 손이 착착 붙는다", done: (me) => (me.heungGathers || 0) >= 10 },
  { ch: 55, id: "yutmake", icon: "윷", text: "가지를 쪼개 윷 깎기", craft: "윷", item: "윷", n: 1, how: "나뭇가지 2, 돌날. 가락 넷이 한 벌이다", done: (me) => !!me.inv["윷"] || (me.yutPlays || 0) > 0 },
  { ch: 55, id: "yutplay", icon: "윷", text: "이웃과 윷놀이 한 판", how: "이웃 곁에서 윷을 던진다. 윷과 모가 나오면 한 번 더", done: (me) => (me.yutPlays || 0) > 0 },
  { ch: 55, id: "yutwin", icon: "윷", text: "윷놀이에서 이기기", how: "지면 숨 돌리고 다시 한 판. 구경꾼이 모이면 더 신난다", done: (me) => (me.yutWins || 0) > 0 },
  { ch: 54, id: "sotdaebuild", icon: "솟대", text: "마을 어귀에 솟대 세우기", craft: "솟대", how: "장작 2, 나뭇가지 3, 돌 3, 돌날. 장대 끝에 나무 오리를 얹는다", done: () => myStructs().some((st) => st[1] === "솟대") },
  { ch: 54, id: "sotdaepray", icon: "솟대", text: "솟대 아래에서 빌기", how: "하루에 한 번 빌면 마음이 놓인다", done: (me) => (me.sotdaePrays || 0) > 0 },
  { ch: 54, id: "sotdaeward", icon: "솟대", text: "솟대가 마을을 지키게 하기", how: "떠돌던 이웃이 솟대를 보고 마을에 들거나, 밤 호랑이가 솟대 앞에서 돌아선다", done: (me) => (me.sotdaeJoins || 0) + (me.sotdaeWards || 0) > 0 },
  { ch: 53, id: "pheasant", icon: "깃털", text: "들판에서 꿩 잡기", how: "풀밭에 숨은 꿩. 가까이 가면 푸드덕 날아간다. 활로 멀리서 쏘자", done: (me) => (me.pheasants || 0) > 0 },
  { ch: 53, id: "featherarrow", icon: "깃 화살", text: "깃털을 달아 깃 화살 만들기", craft: "깃 화살", item: "깃 화살", n: 3, how: "나뭇가지 1, 돌날 1, 깃털 1로 세 대. 곧게 날아 잘 맞는다", done: (me) => (me.inv["깃 화살"] || 0) >= 3 || (me.featherHits || 0) > 0 },
  { ch: 53, id: "featherhit", icon: "깃 화살", text: "깃 화살로 짐승 맞히기", how: "활을 쏘면 깃 화살부터 쓴다", done: (me) => (me.featherHits || 0) > 0 },
  { ch: 52, id: "jigemake", icon: "지게", text: "지게 만들기", craft: "지게", item: "지게", n: 1, how: "나뭇가지 6, 끈 3, 가죽 1, 돌도끼. 등에 지면 짐을 훨씬 많이 진다", done: (me) => !!me.inv["지게"] || (me.jigeLoads || 0) > 0 },
  { ch: 52, id: "jigeload", icon: "장작", text: "지게로 장작 한 짐 지기", how: "장작을 한가득 패서 지게에 얹자. 겨울 땔감을 한 번에 나른다", done: (me) => (me.jigeLoads || 0) > 0 },
  { ch: 52, id: "jigepile", icon: "장작", text: "한 짐을 장작더미에 부리기", how: "집 곁 불가 장작더미에 쌓아 두면 밤새 불이 이어 탄다", done: (me) => (me.jigeLoads || 0) > 0 && !(me.inv["장작"] >= 8) },
  { ch: 51, id: "glue", icon: "아교", text: "가죽을 고아 아교 만들기", craft: "아교", item: "아교", n: 1, how: "가죽 1과 물 토기 1. 불 곁에서 오래 곤다 (토기는 돌려받는다)", done: (me) => !!me.inv["아교"] || !!me.inv["각궁"] },
  { ch: 51, id: "gakgung", icon: "각궁", text: "활에 뼈를 덧대 각궁 만들기", craft: "각궁", item: "각궁", n: 1, how: "뼈 2, 아교 1, 끈 1, 그리고 활. 짧지만 멀리, 세게 나간다", done: (me) => !!me.inv["각궁"] },
  { ch: 51, id: "gakhunt", icon: "각궁", text: "각궁으로 짐승 잡기", how: "보통 활보다 멀리서 쏠 수 있다. 짐승이 알아채기 전에 쏘자", done: (me) => (me.gakKills || 0) > 0 },
  { ch: 50, id: "towerbuild", icon: "망루", text: "마을 곁에 망루 세우기", craft: "망루", how: "나뭇가지 10, 끈 4, 장작 4. 호랑이가 다가오면 망루가 딱딱이를 쳐 알린다", done: () => myStructs().some((st) => st[1] === "망루") },
  { ch: 50, id: "towerclimb", icon: "망루", text: "망루에 올라 멀리 살피기", how: "올라가면 숲 너머 사냥감까지 보인다. 다시 누르거나 걸어 나가면 내려온다", done: (me) => (me.towerLooks || 0) > 0 },
  { ch: 50, id: "towerhunt", icon: "생고기", text: "망루에서 본 짐승 사냥하기", how: "망루 위에서 본 쪽으로 가 사냥하자. 활이나 창을 들자", done: (me) => (me.towerHunt || 0) > 0 },
  { ch: 49, id: "icehouse", icon: "얼음 굴", text: "땅을 파고 얼음 굴 짓기", craft: "얼음 굴", how: "돌 8, 진흙 4, 마른풀 6. 돌로 쌓고 짚으로 두껍게 덮는다", done: () => myStructs().some((st) => st[1] === "얼음 굴") },
  { ch: 49, id: "icecut", season: ["겨울"], icon: "얼음덩이", text: "겨울 언 강에서 얼음덩이 넷 떠 오기", how: "도끼로 얼음을 깨면 구멍과 함께 얼음덩이가 떠진다. 겨울이 오면 하자", done: (me) => (me.iceBlocks || 0) >= 4 || (me.icePuts || 0) >= 4 },
  { ch: 49, id: "icestore", season: ["겨울"], icon: "얼음덩이", text: "얼음 굴에 얼음 넣기", how: "겨울이 아니면 가방 속 얼음은 녹는다. 굴에 넣으면 여름까지 간다", done: (me) => (me.icePuts || 0) >= 4 },
  { ch: 49, id: "icemeat", icon: "생고기", text: "얼음 굴에 생고기나 물고기 넣어 두기", how: "얼음이 있는 동안 굴 속 고기는 상하지 않는다", done: (me) => (me.iceFoodPuts || 0) > 0 },
  { ch: 49, id: "icesummer", season: ["여름"], icon: "얼음덩이", text: "한여름 이웃에게 얼음 나누기", how: "굴에서 얼음덩이를 꺼내 이웃에게 건네자. 더위에 무척 반긴다", done: (me) => (me.iceGifts || 0) > 0 },
  { ch: 48, id: "charkiln", icon: "숯가마", text: "돌과 진흙으로 숯가마 쌓기", craft: "숯가마", how: "돌 6, 진흙 4. 둥글게 쌓고 진흙을 두껍게 바른다", done: () => myStructs().some((st) => st[1] === "숯가마") },
  { ch: 48, id: "charload", icon: "장작", text: "숯가마에 장작 넣고 뜸 들이기", how: "장작을 세워 넣고 아가리를 막는다. 장작 둘이 숯 하나가 된다", done: (me) => (me.charLoads || 0) > 0 },
  { ch: 48, id: "chartake", icon: "숯", text: "다 구운 숯 꺼내기", how: "연기가 파랗게 맑아지면 다 된 것. 그동안 다른 일을 하자", done: (me) => (me.charTakes || 0) > 0 },
  { ch: 48, id: "charfire", icon: "숯", text: "불에 숯 넣어 보기", how: "숯은 장작보다 세 배 오래 탄다. 구리·청동 가마도 숯으로 지피면 더 빨리 녹는다", done: (me) => (me.coalBurns || 0) > 0 },
  { ch: 47, id: "mulberry", icon: "뽕잎", text: "뽕나무에서 뽕잎 따며 누에 두 마리 찾기", item: "뽕잎", n: 8, res: "mulberry", how: "숲 가장자리 둥근 잎에 까만 오디가 달린 나무. 잎 뒤에 누에가 붙어 있다", done: (me) => ((me.inv["누에"] || 0) >= 2 && (me.inv["뽕잎"] || 0) >= 6) || !!silkTray() || (me.silkCocoons || 0) > 0 },
  { ch: 47, id: "silktray", icon: "누에 채반", text: "그늘에 누에 채반 놓기", craft: "누에 채반", how: "나뭇가지 6, 끈 2. 가는 가지를 엮은 넓적한 채반", done: () => !!silkTray() || myStructs().some((st) => st[1] === "누에 채반") },
  { ch: 47, id: "silkput", icon: "누에", text: "채반에 누에와 뽕잎 넣기", how: "누에는 뽕잎만 먹는다. 잎이 떨어지면 굶어 죽는다", done: (me) => { const t = silkTray(); return !!(t && ((t[5] || {})["누에"] || (t[5] || {})["고치"])) || !!(me.inv["고치"] || me.inv["명주실"] || me.inv["명주옷"]); } },
  { ch: 47, id: "silkwait", icon: "고치", text: "잎을 대 주며 고치 거두기", how: "다 자란 누에는 실을 토해 하얀 고치를 짓는다. 그동안 다른 일을 하자", done: (me) => !!(me.inv["고치"] || me.inv["명주실"] || me.inv["명주옷"]) },
  { ch: 47, id: "silkthread", icon: "명주실", text: "고치를 삶아 명주실 뽑기", craft: "명주실", item: "명주실", n: 2, how: "고치 1과 물 토기 1. 불 곁에서 끓는 물에 실마리를 감아올린다", done: (me) => (me.inv["명주실"] || 0) >= 2 || !!me.inv["명주옷"] || (me.silkGifts || 0) > 0 },
  { ch: 47, id: "silkcloth", icon: "명주옷", text: "명주옷 짓기", craft: "명주옷", item: "명주옷", n: 1, how: "명주실 2, 끈 1, 뼈바늘. 가볍고 따뜻하다", done: (me) => !!me.inv["명주옷"] || (me.silkGifts || 0) > 0 },
  { ch: 46, id: "jadefind", icon: "옥돌", text: "강가 자갈밭에서 옥돌 줍기", item: "옥돌", n: 1, res: "jade", how: "자갈 사이 푸르스름하게 빛나는 매끈한 돌. 아주 드물다", done: (me) => !!me.inv["옥돌"] || !!me.inv["옥 귀걸이"] || (me.jadePledges || 0) > 0 },
  { ch: 46, id: "whetstone", icon: "숫돌", text: "돌 둘로 숫돌 만들기", craft: "숫돌", item: "숫돌", n: 1, how: "거친 돌 둘을 맞대어 문지른다", done: (me) => !!me.inv["숫돌"] || !!me.inv["옥 귀걸이"] || (me.jadePledges || 0) > 0 },
  { ch: 46, id: "earring", icon: "옥 귀걸이", text: "옥돌을 갈아 옥 귀걸이 한 쌍 만들기", craft: "옥 귀걸이", item: "옥 귀걸이", n: 2, how: "숫돌에 오래 갈아 고리를 만들고 한쪽을 틔운다. 한 쌍이 나온다", done: (me) => (me.inv["옥 귀걸이"] || 0) >= 2 || (me.jadePledges || 0) > 0 },
  { ch: 46, id: "jadepledge", icon: "옥 귀걸이", text: "이웃에게 한 짝 건네 벗 맺기", how: "벗은 내가 몹시 배고프거나 짐승에게 쫓길 때 달려온다", done: (me) => (me.jadePledges || 0) > 0 },
  { ch: 45, id: "canoemake", icon: "통나무배", text: "통나무 속을 태워 통나무배 파기", craft: "통나무배", item: "통나무배", n: 1, how: "장작 6, 끈 2, 돌도끼. 불 곁에서 태우고 긁어내기를 거듭한다", done: (me) => !!me.inv["통나무배"] || (me.canoeFish || 0) >= 2 },
  { ch: 45, id: "canoerow", season: ["봄", "여름", "가을"], icon: "통나무배", text: "통나무배로 강물 100m 저어 가기", how: "들고 물에 들어가면 배를 띄운다. 젖지 않고 떼배보다 훨씬 빠르다", done: (me) => (me.canoeWalk || 0) >= 100 || (me.canoeFish || 0) >= 2 },
  { ch: 45, id: "canoefish", season: ["봄", "여름", "가을"], icon: "물고기", text: "강 한가운데서 물고기 두 마리 낚기", how: "깊은 물엔 큰 놈이 많아 물가보다 잘 문다", done: (me) => (me.canoeFish || 0) >= 2 },
  { ch: 44, id: "leveebuild", icon: "둑", text: "밭 앞 물가에 둑 쌓기", craft: "둑", how: "돌 6, 진흙 4. 장마 큰물에 강가 밭·집이 쓸려 간다. 둑 뒤는 잠기지 않는다", done: () => myStructs().some((st) => st[1] === "둑") },
  { ch: 44, id: "leveefield", icon: "밭", text: "둑 뒤에 밭 두기", how: "둑이 강을 따라 위아래로 막아 준다. 그 뒤에 밭을 일구자", done: () => myStructs().some((st) => st[1] === "밭" && leveeShields(st[2], st[3])) },
  { ch: 43, id: "sledmake", icon: "썰매", text: "개가 끌 썰매 만들기", craft: "썰매", item: "썰매", n: 1, how: "나뭇가지 6, 끈 3, 가죽 1. 길든 개가 곁에 있으면 끌어 준다", done: (me) => !!me.inv["썰매"] || (me.sledWalk || 0) >= 200 },
  { ch: 43, id: "sledride", icon: "__dog", text: "개썰매로 200m 다녀오기", how: "개를 곁에 데리고 다니면 짐을 10개 더 싣는다. 겨울엔 눈밭을 쌩쌩 달린다", done: (me) => (me.sledWalk || 0) >= 200 },
  { ch: 42, id: "bonecomb", icon: "뼈빗", text: "뼈를 깎아 뼈빗 만들기", craft: "뼈빗", item: "뼈빗", n: 1, how: "뼈 1, 돌날. 창고 곡식이 많으면 쥐가 꼬인다. 쥐가 못 드는 독을 묻자", done: (me) => !!me.inv["뼈빗"] || myStructs().some((st) => st[1] === "곡식 독") },
  { ch: 42, id: "combpot", icon: "빗살무늬 토기", text: "빗살무늬 토기 두 개 굽기", craft: "빗살무늬 토기", item: "빗살무늬 토기", n: 2, how: "진흙 4씩. 뼈빗으로 빗금을 긋고 불에 굽는다", done: (me) => (me.inv["빗살무늬 토기"] || 0) >= 2 || myStructs().some((st) => st[1] === "곡식 독") },
  { ch: 42, id: "grainjar", icon: "곡식 독", text: "집 곁에 곡식 독 묻기", craft: "곡식 독", how: "빗살무늬 토기 2와 진흙 2. 뚜껑돌을 덮으면 쥐가 못 든다", done: () => myStructs().some((st) => st[1] === "곡식 독") },
  { ch: 42, id: "grainstore", icon: "조", text: "곡식 독에 곡식 10줌 붓기", how: "조·콩·도토리 같은 곡식을 독에 넣어 두자", done: (me) => (me.jarGrainPuts || 0) >= 10 },
  { ch: 41, id: "kitemake", icon: "연", text: "삼베로 연 만들기", craft: "연", item: "연", n: 1, how: "삼베 1, 나뭇가지 2, 끈 2. 열십자 살에 천을 팽팽하게", done: (me) => !!me.inv["연"] || (me.kiteBest || 0) >= 15 },
  { ch: 41, id: "kitefly", icon: "연", text: "연을 15m 높이로 띄우기", how: "비 안 오는 낮에 띄운다. 바람 부는 흐린 날이 가장 잘 난다. 뛰면 연이 흔들려 내려온다", done: (me) => (me.kiteBest || 0) >= 15 },
  { ch: 41, id: "kitecrowd", icon: "연", text: "이웃 둘이 연을 올려다보게 하기", how: "마을 가까이에서 띄우면 이웃들이 올려다보며 즐거워한다", done: (me) => (me.kiteWatchers || 0) >= 2 },
  { ch: 40, id: "targetbuild", icon: "과녁", text: "마른풀 짚단으로 과녁 세우기", craft: "과녁", how: "마른풀 8, 나뭇가지 4. 활이 있어야 쓸모가 있다", done: () => myStructs().some((st) => st[1] === "과녁") },
  { ch: 40, id: "targethit", icon: "활", text: "과녁을 다섯 번 맞히기", how: "6걸음 넘게 물러나 쏜다. 맞힐수록 활 솜씨가 늘어 사냥할 때도 잘 맞는다", done: (me) => (me.archeryHits || 0) >= 5 },
  { ch: 40, id: "targetmatch", icon: "과녁", text: "이웃과 활쏘기 겨뤄 이기기", how: "활 소리를 듣고 이웃이 구경 온다. 곁에 있으면 한 발씩 겨룬다", done: (me) => (me.archeryWins || 0) > 0 },
  { ch: 39, id: "indigo", icon: "쪽 잎", text: "들판에서 쪽 잎 4장 뜯기", item: "쪽 잎", n: 4, res: "indigo", how: "덤불 곁 길쭉한 잎에 붉은 꽃이삭이 달린 풀이 쪽이다", done: (me) => (me.inv["쪽 잎"] || 0) >= 4 || !!me.inv["쪽물"] || (me.dyes || 0) > 0 },
  { ch: 39, id: "indigodye", icon: "쪽물", text: "물 토기에 쪽물 우려내기", craft: "쪽물", item: "쪽물", n: 1, how: "쪽 잎 4와 물 토기 1. 불 곁에서 끓인다 (토기는 돌려받는다)", done: (me) => !!me.inv["쪽물"] || (me.dyes || 0) > 0 },
  { ch: 39, id: "dyeit", icon: "쪽물", text: "윗옷을 쪽빛으로 물들이기", how: "쪽물에 담갔다 말리면 옷이 곱게 물든다", done: (me) => (me.dyes || 0) > 0 },
  { ch: 39, id: "dyegift", icon: "열매물", text: "이웃에게 물감 건네기", how: "쪽물이나 열매물(열매 5)을 하나 더 우려 이웃 옷도 물들여 주자", done: (me) => (me.dyeGifts || 0) > 0 },
  { ch: 38, id: "shoemake", icon: "짚신", text: "마른풀로 짚신 삼기", craft: "짚신", item: "짚신", n: 1, how: "마른풀 6, 끈 1. 가방에 있으면 신은 것이다. 걸음이 가벼워진다", done: (me) => !!me.inv["짚신"] || (me.shoeWalk || 0) >= 300 || (me.shoeGifts || 0) > 0 },
  { ch: 38, id: "shoewalk", icon: "__walk", text: "짚신 신고 먼 길 300m 다녀오기", how: "맨발보다 훨씬 빠르다. 다만 걷는 만큼 닳는다", done: (me) => (me.shoeWalk || 0) >= 300 || (me.shoeGifts || 0) > 0 },
  { ch: 38, id: "shoegift", icon: "짚신", text: "이웃에게 짚신 한 켤레 삼아 주기", how: "하나 더 삼아 맨발로 다니는 이웃에게 건네자", done: (me) => (me.shoeGifts || 0) > 0 },
  { ch: 37, id: "cairnbuild", icon: "돌탑", text: "마을 어귀에 돌탑 밑단 놓기", craft: "돌탑", how: "돌 5. 넓적한 돌을 둥글게 놓는다", done: () => S.structs.some((st) => st[1] === "돌탑" && st[4] === S.me.id) },
  { ch: 37, id: "cairnwish", icon: "돌", text: "돌을 얹고 소원 빌기", how: "돌 하나를 얹고 두 손을 모은다. 하루에 한 번 빌면 마음이 놓인다", done: (me) => (me.cairnWishes || 0) > 0 },
  { ch: 37, id: "cairntall", icon: "돌탑", text: "돌탑을 사람 키보다 높이 쌓기", how: "돌을 주워 와 하나씩 얹자. 높아지면 지나는 사람마다 기분이 좋아진다", done: () => S.structs.some((st) => st[1] === "돌탑" && st[4] === S.me.id && ((st[5] || {})["돌"] || 0) >= ((S.balance || {})["cairn.tall"] ?? 20)) },
  { ch: 37, id: "cairnhelp", icon: "돌탑", text: "이웃이 내 돌탑에 돌 얹기", how: "지나던 이웃도 돌을 하나씩 얹고 간다. 마을의 탑이 되어 간다", done: (me) => (me.cairnHelpers || 0) >= 2 },
  { ch: 36, id: "rackbuild", icon: "덕장", text: "바람 드는 곳에 덕장 세우기", craft: "덕장", how: "나뭇가지 8, 끈 2. 기둥 둘에 가로대를 걸친다", done: () => myStructs().some((st) => st[1] === "덕장") },
  { ch: 36, id: "rackhang", icon: "물고기", text: "덕장에 물고기 3마리 걸기", how: "낚시로 잡은 물고기(생고기도 된다)를 줄줄이 꿰어 건다", done: (me) => (me.rackHangs || 0) >= 3 || (me.driedTakes || 0) > 0 },
  { ch: 36, id: "rackdry", icon: "말린 생선", text: "다 마르면 거두기", how: "비 오는 동안은 안 마른다. 그동안 다른 일을 하자", done: (me) => (me.driedTakes || 0) > 0 },
  { ch: 36, id: "dryshare", icon: "말린 생선", text: "이웃에게 말린 생선 나누기", how: "상하지 않는 말린 생선은 겨울 이웃에게 큰 선물이다", done: (me) => (me.driedGifts || 0) > 0 },
  { ch: 35, id: "mushpick", icon: "버섯", text: "숲 그늘에서 버섯 3개 따기", item: "버섯", n: 3, res: "mushroom", how: "갈색 갓 버섯만. 빨간 갓에 흰 점 박힌 건 독버섯이다! 비 온 뒤엔 금세 다시 돋는다", done: (me) => (me.inv["버섯"] || 0) >= 3 || !!me.inv["버섯국"] || (me.mushWarns || 0) > 0 },
  { ch: 35, id: "mushsoup", icon: "버섯국", text: "물 토기에 버섯국 끓이기", craft: "버섯국", item: "버섯국", n: 1, how: "버섯 3과 물 토기 1. 불 곁에서 끓인다 (토기는 돌려받는다)", done: (me) => !!me.inv["버섯국"] || (me.mushWarns || 0) > 0 },
  { ch: 35, id: "mushwarn", icon: "독버섯", text: "독버섯을 따 온 이웃에게 알려 주기", how: "이웃들은 버섯을 가리지 못한다. 빨간 버섯을 든 이웃을 보면 먹기 전에 알려 주자", done: (me) => (me.mushWarns || 0) > 0 },
  { ch: 34, id: "acorn", icon: "도토리", text: "참나무 밑에서 도토리 8개 줍기", item: "도토리", n: 8, res: "acorn", how: "숲 참나무 밑에 도토리가 떨어져 있다. 가을이면 금세 다시 떨어진다", done: (me) => (me.inv["도토리"] || 0) + 4 * (me.inv["도토리 가루"] || 0) + 4 * (me.inv["도토리묵"] || 0) >= 8 || (me.mukGifts || 0) > 0 },
  { ch: 34, id: "quern", icon: "갈돌", text: "갈돌 만들기", craft: "갈돌", item: "갈돌", n: 1, how: "돌 3. 넓적한 돌판과 손에 쥘 돌" },
  { ch: 34, id: "acornflour", icon: "도토리 가루", text: "도토리를 갈아 가루 2줌 내기", craft: "도토리 가루", item: "도토리 가루", n: 2, how: "도토리 4개를 갈돌에 갈아 떫은맛을 우려낸다", done: (me) => (me.inv["도토리 가루"] || 0) >= 2 || !!me.inv["도토리묵"] || (me.mukGifts || 0) > 0 },
  { ch: 34, id: "muk", icon: "도토리묵", text: "물을 붓고 쑤어 도토리묵 만들기", craft: "도토리묵", item: "도토리묵", n: 1, how: "도토리 가루 2와 물 토기 1. 불 곁에서 쑨다 (토기는 돌려받는다)", done: (me) => !!me.inv["도토리묵"] || (me.mukGifts || 0) > 0 },
  { ch: 34, id: "mukshare", icon: "도토리묵", text: "이웃에게 도토리묵 나누기", how: "탱글탱글한 묵 한 모면 이웃이 반긴다", done: (me) => (me.mukGifts || 0) > 0 },
  { ch: 12, late: true, id: "grow", icon: "마을 깃발", text: "잔치로 마을 키우기", how: "잔치를 즐긴 마을 없는 이웃은 내 마을에 들어오고 싶어 한다. 잔치를 두 번 열거나 마을 사람이 넷이 되면", done: (me) => (me.feasts || 0) >= 2 || villageSize(me) >= 4 },
];
GUIDE_STEPS.sort((a, b) => (a.late ? 1e9 : a.ch || 1) - (b.late ? 1e9 : b.ch || 1));   // 장 순서대로 (새 장 단계를 앞쪽에 끼워 넣어도 1장부터 차례로)
// 재봉틀 (361장): 지금 지을 수 있는 옷가지
const SEW_ITEMS = ["가죽옷", "털신", "삼베 자루", "삼베옷", "명주옷", "곰가죽 옷", "가죽 갑옷", "도롱이", "두루마기", "수건", "여우 목도리", "털장갑", "버선", "짚신", "모시옷", "솜옷", "설피"];
function sewPick() { return SEW_ITEMS.find((k) => recipes[k] && canCraft(k)) || null; }
// 불 켜진 마을 (360장): 집에 가장 가까운 전기 뿌리(돌아가는 발전기·전기 든 전봇대)와 그 곁 전등
function bmSrc() { const h = homeStruct(); return myStructs().filter((st) => st[1] === "물레 발전기" || ((st[1] === "바람 발전기" || st[1] === "증기기관") && (st[5] || {})["돈다"]) || (st[1] === "전봇대" && (st[5] || {})["전기"])).sort((a, b) => (h ? dist(a[2], a[3], h[2], h[3]) - dist(b[2], b[3], h[2], h[3]) : 0))[0] || null; }
function bmLamps() { const src = bmSrc(), r = (S.balance || {})["bm.r"] ?? 25; return src ? S.structs.filter((st) => st[1] === "전등" && gridNearC(st[2], st[3]) && dist(st[2], st[3], src[2], src[3]) <= r) : []; }
// 낚시 자리: 겨울엔 가까운 얼음 구멍(없으면 얼음 위에 구멍 뚫을 곳), 아니면 강가. 물고기가 바닥난 곳은 비켜 간다 (GUIDE.fishShift)
function fishSpot(me) {
  if (!S.pos) return null;
  if (me && bagFull(me)) { const u = unloadTarget(me); if (u) return u; }   // 재미 시험 84: r34 136일째 가방이 꽉 찬 채 낚시해 "낚았지만 가방이 꽉 찼다. 놓아주었다" → 낚기 전에 짐부터 덜자
  const h = homeStruct(), OFF = [0, 30, -30, 60, -60, 90, -90];   // 물고기가 바닥나면 집 앞 강에서 위아래로 번갈아 옮긴다 (내 자리 기준이면 걸을수록 끝없이 멀어진다)
  const y = (h ? h[3] : S.pos.y) + OFF[Math.round((GUIDE.fishShift || 0) / 30) % OFF.length];
  if (S.wx && S.wx.season === "겨울") {
    let hole = null, bd = 60; for (const st of S.structs) { if (st[1] !== "얼음 구멍" || Math.abs(st[3] - y) > 20) continue; const d = dist(st[2], st[3], S.pos.x, S.pos.y); if (d < bd) { bd = d; hole = st; } }
    if (hole) return { x: hole[2], y: hole[3], kind: "struct", want: "낚싯줄" };
    const rx = riverX(y), side = S.pos.x > rx ? 1 : -1;
    return { x: rx + side * (riverW(y) / 2 - 1.5), y, kind: "river", want: "얼음" };
  }
  return Object.assign(riverSpot(y), { want: "낚싯줄" });
}
// 호랑이 함정
const TIGER_DEN = [190, 230];   // 서버 terrain.DEN
function myTrap() { return myStructs().find((st) => st[1] === "함정"); }
function trappedTiger() { const tr = myTrap(); return tr ? (S.tigers || []).find((t) => t[4] === "trapped" && dist(t[1], t[2], tr[2], tr[3]) < 2) : null; }
function trapSpot() {   // 집(불)에서 굴 쪽으로 18m 넘게, 불에서 13m 넘게, 다른 지은 것과 5m 넘게
  const h = homeStruct() || (S.pos && { 2: S.pos.x, 3: S.pos.y }); if (!h) return null;
  const base = Math.atan2(TIGER_DEN[1] - h[3], TIGER_DEN[0] - h[2]), gap = ((S.balance || {})["trap.light_gap"] ?? 12) + 1.5;
  for (let r = 18; r <= 40; r += 4) for (const da of [0, 0.4, -0.4, 0.8, -0.8, 1.2, -1.2]) {
    const x = h[2] + Math.cos(base + da) * r, y = h[3] + Math.sin(base + da) * r, c = cellAt(x, y);
    if (c === TERRAIN.w || c === TERRAIN.c || inWreck(x, y) || (S.wreck && dist(S.wreck[0], S.wreck[1], x, y) < gap + 6)) continue;
    if (S.fires.some((f) => dist(f[1], f[2], x, y) < gap) || S.structs.some((st) => dist(st[2], st[3], x, y) < 5)) continue;
    return { x, y, kind: "spot", strict: true };
  }
  return null;
}
function nearVillage() { const v = S.me && S.villages && S.villages.find((v) => v[0] === S.me.village); return !!v; }
function bellFireSpot(b) {   // 불빛 밖 종 곁에 새로 피울 불 자리
  // 재미 시험: r34 180일째 정한 자리(종 +3.2,+1.5)가 집 불 8m 안이라 "이미 모닥불 자리가 있다"와 1초마다 오감 → 불 8m 밖·종 5m 안 빈 자리를 찾는다
  for (const r of [3.2, 4, 4.8, 2.6]) for (let k = 0; k < 16; k++) {
    const a = (k / 16) * TAU, x = b[2] + Math.cos(a) * r, y = b[3] + Math.sin(a) * r, c = cellAt(x, y);
    if (c === TERRAIN.w || c === TERRAIN.c || inWreck(x, y) || S.fires.some((f) => dist(f[1], f[2], x, y) < 8.3) || S.structs.some((st) => st[0] !== b[0] && dist(st[2], st[3], x, y) < 2.5)) continue;
    return { x, y, kind: "spot", strict: true };
  }
  return null;
}
function bellSpot() {   // 불가 곁 빈 자리 (불빛 안, 다른 지은 것과 4m 넘게)
  const h = homeStruct(), f = h ? S.fires.find((x) => dist(x[1], x[2], h[2], h[3]) < 15) : nearFire(60, false); if (!f) return null;
  for (const r of [4, 5, 6]) for (let k = 0; k < 12; k++) {
    const a = (k / 12) * TAU, x = f[1] + Math.cos(a) * r, y = f[2] + Math.sin(a) * r, c = cellAt(x, y);
    if (c === TERRAIN.w || c === TERRAIN.c || inWreck(x, y) || S.structs.some((st) => dist(st[2], st[3], x, y) < 4.4)) continue;
    return { x, y, kind: "spot", strict: true };
  }
  return null;
}
// 삼 베기·실 잣기 계획 ({target, how}): 15장과 16장(밧줄)이 함께 쓴다
function hempPlan(me, n) {
  const r = nearestRes("hemp", 1, 700);
  return r ? { target: r, how: `강가 둔치의 삼 (${Math.round(dist(r.x, r.y, S.pos.x, S.pos.y))}m) · 줄기 ${me.inv["삼 줄기"] || 0}/${n}` } : { target: null, how: (S.wx && (S.wx.w === "storm" || (S.wx.flood || 0) > 0.5)) ? "강물이 불어 둔치의 삼에 갈 수 없다. 물이 빠질 때까지 다른 일을 하자" : "삼이 보이지 않는다 (강가 둔치에 자란다). 그동안 다른 일을 하자" };   // 재미 시험 138: 폭우에 둔치 삼이 다 막혀 대상 없이 몇 시간 → "다른 일을 하자" 는 낮에 waitDefer 로 다음 일 먼저
}
function threadPlan(me, want) {   // 실이 want 타래가 될 때까지: 물레에서 감아 내기 → 돌면 기다리기 → 삼 줄기 걸기 → 삼 베기
  const sw = myStructs().find((st) => st[1] === "물레"), need = (S.balance || {})["spin.stalks"] ?? 3;
  GUIDE.threadKeep = { t: Date.now(), n: need, want };   // 재미 시험: r34 20장 밧줄 실을 잣다 가방이 차서 방금 벤 삼 줄기를 내려놓고 또 베기를 299번 → bagSurplus 가 삼 줄기·실을 남긴다
  if (!sw) return { target: null, craft: "물레", how: "실을 자을 물레부터 세우자" };
  const fi = sw[5] || {};
  if (fi["실"]) return { target: { x: sw[2], y: sw[3], kind: "struct", want: "실", strict: true }, how: "물레에 실이 감겼다. 감아 내자" };
  if ((fi["잣는"] || 0) > 0) return { target: dist(sw[2], sw[3], S.pos.x, S.pos.y) > 6 ? { x: sw[2], y: sw[3], kind: "struct", strict: true } : null, how: `물레가 돈다 (${Math.ceil(fi["잣는"])}초). 곁에서 기다리자` };
  if ((me.inv["삼 줄기"] || 0) >= need) return { target: { x: sw[2], y: sw[3], kind: "struct", want: "삼 줄기 걸기", strict: true }, how: `물레에 삼 줄기 ${need}개를 걸자 (실 ${me.inv["실"] || 0}/${want})` };
  return hempPlan(me, need);
}
function bigStonePick() {   // 끌 큰 돌: 내가 끌던 것, 아니면 집에서 가장 가까운 (남이 끌지 않는) 돌
  const h = homeStruct(), ref = h ? [h[2], h[3]] : [S.pos.x, S.pos.y];
  const mine = S.structs.find((st) => st[1] === "큰 돌" && ((st[5] || {})["앞잡이"] === S.me.id || ((st[5] || {})["닿음"] && st[4] === S.me.id)));
  if (mine) return mine;
  let best = null, bd = 260; for (const st of S.structs) { if (st[1] !== "큰 돌" || (st[5] || {})["앞잡이"] != null || (st[5] || {})["닿음"]) continue; const d = dist(st[2], st[3], ref[0], ref[1]); if (d < bd) { bd = d; best = st; } }
  return best;
}
function paddySpot() {   // 논 자리: 집에서 가까운 강가 (강물 가장자리 3m), 다른 지은 것과 6m 넘게
  const h = homeStruct(), y0 = h ? h[3] : S.pos.y;
  for (const dy of [0, 10, -10, 20, -20, 30, -30, 45, -45, 60, -60]) {
    const y = y0 + dy, ref = h ? h[2] : S.pos.x, side = ref > riverX(y) ? 1 : -1, x = riverX(y) + side * (riverW(y) / 2 + 3.0), c = cellAt(x, y);
    if (c === TERRAIN.w || c === TERRAIN.c || inWreck(x, y) || S.structs.some((st) => dist(st[2], st[3], x, y) < 6)) continue;
    return { x, y, kind: "spot", strict: true };
  }
  return null;
}
// 강 건너편 대상: 가까운 다리가 있으면 다리 머리로 가서 다리를 따라 건넌다 (강물로 걸어 들어가 젖지 않게)
function viaBridge(t) {
  if (!t || !S.pos) return t;
  const sideOf = (x, y) => Math.sign(x - riverX(y)), mine = sideOf(S.pos.x, S.pos.y), there = sideOf(t.x, t.y);
  const inRiver = Math.abs(S.pos.x - riverX(S.pos.y)) < riverW(S.pos.y) / 2;
  if (mine === there && !inRiver) return t;
  const br = S.structs.filter((st) => st[1] === "다리").sort((a, b) => Math.abs(a[3] - S.pos.y) + Math.abs(a[3] - t.y) - Math.abs(b[3] - S.pos.y) - Math.abs(b[3] - t.y))[0];
  if (!br || Math.abs(br[3] - S.pos.y) + Math.abs(br[3] - t.y) > 900) return t;
  const half = ((S.balance || {})["bridge.half"] ?? 1.6) - 0.3, rx = riverX(br[3]), rw = riverW(br[3]);
  const onLine = Math.abs(S.pos.y - br[3]) < half && Math.abs(S.pos.x - rx) < rw / 2 + 5;   // 다리 머리(+3m)에 닿으면 (멈추는 자리가 1m쯤 어긋난다)
  if (onLine || inRiver) return { x: rx + there * (rw / 2 + 3), y: br[3], kind: "spot", strict: true };   // 다리 위: 건너편 머리까지
  return { x: rx + mine * (rw / 2 + 3), y: br[3], kind: "spot", strict: true };   // 이쪽 다리 머리로
}
const _rockSpots = {};
function rockSpot(kind, gap) {   // 바위 언덕(회색 땅) 자리: 집에서 가까운 곳, 같은 것끼리 gap 넘게. 땅은 바뀌지 않으니 한 번 찾으면 쓴다
  const h = homeStruct(), x0 = h ? h[2] : S.pos.x, y0 = h ? h[3] : S.pos.y, key = `${Math.round(x0)},${Math.round(y0)}`;
  const ok = (x, y) => cellAt(x, y) === TERRAIN.r && !inWreck(x, y) && !S.structs.some((st) => (st[1] === kind && dist(st[2], st[3], x, y) < gap) || dist(st[2], st[3], x, y) < 4.5);
  const c = _rockSpots[kind]; if (c && c.key === key && ok(c.x, c.y)) return c;
  _rockSpots[kind] = null;
  for (let r = 8; r <= 300 && !_rockSpots[kind]; r += 4) for (let a = 0; a < 36; a++) {
    const x = x0 + Math.cos(a / 36 * TAU) * r, y = y0 + Math.sin(a / 36 * TAU) * r;
    if (ok(x, y) && ok(x + 1.5, y) && ok(x - 1.5, y) && ok(x, y + 1.5) && ok(x, y - 1.5)) { _rockSpots[kind] = { x, y, kind: "spot", strict: true, key }; break; }
  }
  return _rockSpots[kind];
}
function beaconSpot() { return rockSpot("봉화대", ((S.balance || {})["beacon.gap"] ?? 150) + 1); }   // 봉화대: 다른 봉화대와 떨어진 바위 언덕
function carveSpot() { return rockSpot("새김 바위", 6); }
function leveeSpot() {   // 둑 자리: 내 밭(없으면 집)과 같은 높이의 같은 쪽 물가
  const fl = myStructs().find((st) => st[1] === "밭") || homeStruct(), y0 = fl ? fl[3] : S.pos.y, gap = ((S.balance || {})["levee.gap"] ?? 16) + 1;
  for (const dy of [0, 6, -6, 12, -12, 18, -18, 24, -24]) {
    const y = y0 + dy, ref = fl ? fl[2] : S.pos.x, side = ref > riverX(y) ? 1 : -1, x = riverX(y) + side * (riverW(y) / 2 + 3.5), c = cellAt(x, y);
    if (c === TERRAIN.w || c === TERRAIN.c || inWreck(x, y) || S.structs.some((st) => st[1] === "둑" && Math.abs(st[3] - y) < gap && (st[2] > riverX(st[3])) === (side > 0))) continue;
    return { x, y, kind: "spot", strict: true };
  }
  return null;
}
function bridgeSpot(jing) {   // 다리(징검다리) 놓을 자리: 집에서 가까운, 강폭이 좁은 둑 (다른 다리와 떨어진 곳)
  const h = homeStruct(), y0 = h ? h[3] : S.pos.y, B_ = S.balance || {}, gap = (B_["bridge.gap"] ?? 60) + 1, maxW = jing ? (B_["jing.max_w"] ?? 16) - 0.5 : B_["bridge.max_width"] ?? 30, span = jing ? 1500 : 120;
  let best = null;
  for (let dy = -span; dy <= span; dy += 6) {
    const y = y0 + dy; if (riverW(y) > maxW || S.structs.some((st) => (st[1] === "다리" || st[1] === "징검다리") && Math.abs(st[3] - y) < gap)) continue;
    const ref = h ? h[2] : S.pos.x, side = ref > riverX(y) ? 1 : -1, x = riverX(y) + side * (riverW(y) / 2 + 1.0), c = cellAt(x, y);
    if (c === TERRAIN.w || c === TERRAIN.c || inWreck(x, y) || S.structs.some((st) => st[1] !== "돌길" && dist(st[2], st[3], x, y) < 4.2)) continue;   // 재미 시험: r34 열여섯째 물레방아 2m 곁 둑을 골라 "가까이 지은 것이 있어"로 반나절 서 있었다
    const score = Math.abs(dy) + riverW(y) * 2; if (!best || score < best.score) best = { x, y, kind: "spot", strict: true, score };
  }
  return best;
}
function snareSpot() {   // 올가미 자리: 집에서 20~80m 풀밭, 불에서 snare.fire_gap 넘게, 지은 것과 5m 넘게
  const h = homeStruct(), x0 = h ? h[2] : S.pos.x, y0 = h ? h[3] : S.pos.y, gap = ((S.balance || {})["snare.fire_gap"] ?? 12) + 2;
  for (let r = 20; r <= 120; r += 4) for (let a = 0; a < 24; a++) {
    const x = x0 + Math.cos(a / 24 * TAU) * r, y = y0 + Math.sin(a / 24 * TAU) * r;
    if (cellAt(x, y) !== TERRAIN.m || inWreck(x, y) || S.fires.some((f) => dist(f[1], f[2], x, y) < gap) || S.structs.some((st) => dist(st[2], st[3], x, y) < 5)) continue;
    if (cellAt(x + 1.5, y) !== TERRAIN.m || cellAt(x - 1.5, y) !== TERRAIN.m) continue;
    return { x, y, kind: "spot", strict: true };
  }
  return null;
}
function wellSpot() {   // 우물 자리: 집에서 가까운, 강에서 well.river_gap 넘게 떨어진 빈 땅 (다른 우물과 떨어진 곳)
  const h = homeStruct(), x0 = h ? h[2] : S.pos.x, y0 = h ? h[3] : S.pos.y, B_ = S.balance || {}, rg = (B_["well.river_gap"] ?? 30) + 2, gap = (B_["well.gap"] ?? 40) + 1;
  const ok = (x, y) => { const c = cellAt(x, y); return c !== TERRAIN.w && c !== TERRAIN.c && !inWreck(x, y) && Math.abs(x - riverX(y)) - riverW(y) / 2 > rg && !S.structs.some((st) => (st[1] === "우물" && dist(st[2], st[3], x, y) < gap) || dist(st[2], st[3], x, y) < 4.5); };
  for (let r = 6; r <= 200; r += 3) for (let a = 0; a < 24; a++) {
    const x = x0 + Math.cos(a / 24 * TAU) * r, y = y0 + Math.sin(a / 24 * TAU) * r;
    if (ok(x, y)) return { x, y, kind: "spot", strict: true };
  }
  return null;
}
function millSpot() {   // 물레방아 자리: 집에서 가까운 강가, 다른 물레방아와 떨어진 곳 (강물 가장자리 1m 안쪽 둑)
  const h = homeStruct(), y0 = h ? h[3] : S.pos.y, gap = ((S.balance || {})["mill.gap"] ?? 40) + 1;
  for (const dy of [0, 8, -8, 16, -16, 24, -24, 32, -32, 45, -45, 60, -60, 80, -80]) {
    const y = y0 + dy, ref = h ? h[2] : S.pos.x, side = ref > riverX(y) ? 1 : -1, x = riverX(y) + side * (riverW(y) / 2 + 1.0), c = cellAt(x, y);
    if (S.structs.some((st) => st[1] === "물레방아" && dist(st[2], st[3], x, y) < gap)) continue;
    if (c === TERRAIN.w || c === TERRAIN.c || inWreck(x, y) || S.structs.some((st) => dist(st[2], st[3], x, y) < 4.4)) continue;
    return { x, y, kind: "spot", strict: true };
  }
  return null;
}
function cookPick() { return ["쌀밥", "콩조밥", "조 죽", "고기 국", "구운 고기", "구운 물고기"].find((k) => recipes[k] && canCraft(k)) || null; }   // 전기밥솥 (347장)
function nearHomeSpot() {   // 집 곁 빈 자리 (378장 피뢰침 등): 집에서 6~9m
  const free = (x, y) => { const c = cellAt(x, y); return !(c === TERRAIN.w || c === TERRAIN.c || inWreck(x, y) || S.structs.some((st) => st[1] !== "돌길" && dist(st[2], st[3], x, y) < 4.3) || S.fires.some((f) => dist(f[1], f[2], x, y) < 5.5)); };   // 모닥불 위에 겹쳐 짓지 않게
  const home = myStructs().find((st) => recipes[st[1]] && recipes[st[1]].home); if (!home) return null;
  for (const r of [7.5, 9, 10.5]) for (let k = 0; k < 12; k++) { const a = (k / 12 + 0.25) * Math.PI * 2, x = home[2] + Math.cos(a) * r, y = home[3] + Math.sin(a) * r; if (free(x, y)) return { x, y, kind: "spot", strict: true }; }
  return null;
}
function tapSpot() {   // 수도 자리 (376장): 내 양수기에서 관이 닿는 집 앞, 집이 멀면 양수기 곁
  const pipe = ((S.balance || {})["tap.pipe"] ?? 60) - 3, pump = S.structs.find((st) => st[1] === "양수기" && st[4] === S.me.id); if (!pump) return null;
  const free = (x, y) => { const c = cellAt(x, y); return !(c === TERRAIN.w || c === TERRAIN.c || inWreck(x, y) || S.structs.some((st) => st[1] !== "돌길" && dist(st[2], st[3], x, y) < 4.3)); };
  const home = myStructs().find((st) => recipes[st[1]] && recipes[st[1]].home), c0 = home && dist(home[2], home[3], pump[2], pump[3]) < pipe ? home : pump;
  for (const r of [6.5, 8, 9.5]) for (let k = 0; k < 12; k++) { const a = (k / 12 + 0.25) * Math.PI * 2, x = c0[2] + Math.cos(a) * r, y = c0[3] + Math.sin(a) * r; if (dist(x, y, pump[2], pump[3]) < pipe && free(x, y)) return { x, y, kind: "spot", strict: true }; }
  return null;
}
function pumpSpot() {   // 양수기 자리 (345장): 내 밭 곁 우물 옆, 아니면 내 밭 높이 강가 둑 (밭에서 pump.range 안)
  const bl = S.balance || {}, rng = (bl["pump.range"] ?? 15) - 2, bank = Math.min(3, (bl["pump.bank"] ?? 6) - 1);
  const free = (x, y) => { const c = cellAt(x, y); return !(c === TERRAIN.w || c === TERRAIN.c || inWreck(x, y) || S.structs.some((st) => st[1] !== "돌길" && dist(st[2], st[3], x, y) < 4.3)); };
  for (const f of myStructs().filter((st) => st[1] === "밭")) {
    for (const wl of S.structs.filter((st) => st[1] === "우물" && dist(st[2], st[3], f[2], f[3]) < rng)) for (const [dx, dy] of [[4.8, 0], [-4.8, 0], [0, 4.8], [0, -4.8], [3.5, 3.5], [-3.5, 3.5], [3.5, -3.5], [-3.5, -3.5]]) if (free(wl[2] + dx, wl[3] + dy)) return { x: wl[2] + dx, y: wl[3] + dy, kind: "spot", strict: true };
    for (const dy of [0, 3, -3, 6, -6, 9, -9]) { const y = f[3] + dy, side = f[2] > riverX(y) ? 1 : -1, x = riverX(y) + side * (riverW(y) / 2 + bank); if (dist(x, y, f[2], f[3]) < rng && free(x, y)) return { x, y, kind: "spot", strict: true }; }
  }
  return null;
}
function dynSpot() {   // 물레 발전기 자리 (333장): 집에서 가까운 강가 둑 (강물 가장자리 1.5m)
  const h = homeStruct(), y0 = h ? h[3] : S.pos.y;
  for (const dy of [0, 8, -8, 16, -16, 24, -24, 32, -32, 45, -45, 60, -60]) {
    const y = y0 + dy, ref = h ? h[2] : S.pos.x, side = ref > riverX(y) ? 1 : -1, x = riverX(y) + side * (riverW(y) / 2 + 1.5), c = cellAt(x, y);
    if (c === TERRAIN.w || c === TERRAIN.c || inWreck(x, y) || S.structs.some((st) => dist(st[2], st[3], x, y) < 4.4)) continue;
    return { x, y, kind: "spot", strict: true };
  }
  return null;
}
function ditchSpot() {   // 도랑 팔 자리: 집 높이 강가 둑 (다른 건물과 4m 넘게)
  const h = homeStruct(), y0 = h ? h[3] : S.pos.y;
  for (const dy of [0, 6, -6, 12, -12, 20, -20, 30, -30]) {
    const y = y0 + dy, ref = h ? h[2] : S.pos.x, side = ref > riverX(y) ? 1 : -1, x = riverX(y) + side * (riverW(y) / 2 + 3.0), c = cellAt(x, y);
    if (c === TERRAIN.w || c === TERRAIN.c || inWreck(x, y) || S.structs.some((st) => st[1] !== "돌길" && dist(st[2], st[3], x, y) < 4.6)) continue;
    return { x, y, kind: "spot", strict: true };
  }
  return null;
}
// 재미 시험 61: r34 78일째 내 흙집이 앞사람이 쳐 둔 울타리 안(2.7m)이라 "가까이에 이미 울타리가 있다"만 하루 내내 → 집이 이미 울타리 안이면 둘렀다고 본다
function homeFenced() {
  const h = homeStruct(), r = ((S.balance || {})["village.fence_radius"] ?? 5.5) - 0.5;
  return !!(h && S.structs.some((st) => recipes[st[1]] && recipes[st[1]].place === "fence" && dist(st[2], st[3], h[2], h[3]) < r));
}
function fenceSpot() {   // 집(없으면 지금 자리) 곁에서 다른 울타리와 반지름 둘 넘게 떨어진 맨땅 (서버는 울타리에 4m 규칙을 안 쓴다)
  const h = homeStruct(), cx = h ? h[2] : S.pos.x, cy = h ? h[3] : S.pos.y, fr = (S.balance || {})["village.fence_radius"] ?? 5.5;
  for (const r of [0, 4.5, 6, 8, 10, 13, 16]) for (let k = 0; k < (r ? 12 : 1); k++) {
    const a = k / 12 * TAU, x = cx + Math.cos(a) * r, y = cy + Math.sin(a) * r, c = cellAt(x, y);
    if (c === TERRAIN.w || c === TERRAIN.c || inWreck(x, y)) continue;
    if (S.structs.some((st) => recipes[st[1]] && recipes[st[1]].place === "fence" && dist(st[2], st[3], x, y) < fr * 2 + 0.5)) continue;
    return { x, y, kind: "spot", strict: true };
  }
  return null;
}
function openSpot(cx, cy, ok) {   // 깃발 곁 빈 마당: 다른 것과 6m 넘게 떨어진 맨땅 (지을 때 2m 앞에 놓이므로 넉넉히)
  for (const r of [7, 10, 13, 17, 22]) for (let k = 0; k < 12; k++) {
    const a = k / 12 * TAU, x = cx + Math.cos(a) * r, y = cy + Math.sin(a) * r, c = cellAt(x, y);
    if (c === TERRAIN.w || c === TERRAIN.c || inWreck(x, y) || floodRisk(x, y)) continue;
    if (S.structs.some((st) => dist(st[2], st[3], x, y) < 6.5) || (ok && !ok(x, y))) continue;
    return { x, y, kind: "spot", strict: true };
  }
  return null;
}
function naruSpot(far) {   // 나루터 자리: 집 앞 강가(far면 맞은편). 같은 강가 다른 나루터와 떨어진 곳
  const h = homeStruct(), y0 = h ? h[3] : S.pos.y, ref = h ? h[2] : S.pos.x, gap = ((S.balance || {})["naru.gap"] ?? 40) + 1;
  for (const dy of [0, 5, -5, 10, -10, 16, -16, 24, -24]) {
    const y = y0 + dy, side = (ref > riverX(y) ? 1 : -1) * (far ? -1 : 1);
    const x = riverX(y) + side * (riverW(y) / 2 + 3.0), c = cellAt(x, y);
    if (c === TERRAIN.w || c === TERRAIN.c || inWreck(x, y)) continue;
    if (S.structs.some((st) => st[1] === "나루터" && (st[2] > riverX(st[3]) ? 1 : -1) === side && dist(st[2], st[3], x, y) < gap)) continue;
    if (S.structs.some((st) => dist(st[2], st[3], x, y) < 4.3)) continue;
    return { x, y, kind: "spot", strict: true };
  }
  return null;
}
function tongbalSpot() {   // 통발 담글 자리: 집 앞 강가 (다른 통발과 강을 따라 떨어진 곳)
  const h = homeStruct(), y0 = h ? h[3] : S.pos.y, gap = ((S.balance || {})["tongbal.gap"] ?? 12) + 1;
  for (const dy of [0, 6, -6, 12, -12, 20, -20, 30, -30]) {
    const y = y0 + dy; if (S.structs.some((st) => st[1] === "통발" && Math.abs(st[3] - y) < gap)) continue;
    const ref = h ? h[2] : S.pos.x, side = ref > riverX(y) ? 1 : -1, x = riverX(y) + side * (riverW(y) / 2 + 3.0), c = cellAt(x, y);   // 물에 발이 젖지 않는 둑 위 (통발은 바라보는 쪽 2m 앞, 물가에 놓인다)
    if (c === TERRAIN.w || c === TERRAIN.c || inWreck(x, y)) continue;
    return { x, y, kind: "spot", strict: true };
  }
  return null;
}
function netSpot() {   // 그물 칠 자리: 집에서 가까운 강가, 다른 그물과 강을 따라 떨어진 곳 (강물 가장자리 1m 안쪽 둑)
  const h = homeStruct(), y0 = h ? h[3] : S.pos.y, gap = ((S.balance || {})["net.gap"] ?? 20) + 1;
  for (const dy of [0, 8, -8, 16, -16, 24, -24, 32, -32, 45, -45, 60, -60]) {
    const y = y0 + dy; if (S.structs.some((st) => st[1] === "그물" && Math.abs(st[3] - y) < gap)) continue;
    const ref = h ? h[2] : S.pos.x, side = ref > riverX(y) ? 1 : -1, x = riverX(y) + side * (riverW(y) / 2 + 1.0), c = cellAt(x, y);
    if (c === TERRAIN.w || c === TERRAIN.c || inWreck(x, y) || S.structs.some((st) => dist(st[2], st[3], x, y) < 4.4)) continue;
    return { x, y, kind: "spot", strict: true };
  }
  return null;
}
function myTable() {   // 잔칫상이 여럿이면 집 곁 것. 집에서 잔치 소식 거리 절반 넘게 떨어진 상(앞사람에게 물려받은 먼 상)은 없는 셈 → 집 곁에 새로 차린다 (재미 시험 131: 400m 밖 상에서 잔치 넷에 손님 1명)
  const h = homeStruct(), ts = myStructs().filter((st) => st[1] === "잔칫상");
  if (!h) return ts[0];
  ts.sort((a, b) => dist(a[2], a[3], h[2], h[3]) - dist(b[2], b[3], h[2], h[3]));
  return ts.find((st) => dist(st[2], st[3], h[2], h[3]) <= ((S.balance || {})["feast.call_range"] ?? 160) / 2);
}
function tableDishes(t) { return t ? Object.entries(t[5] || {}).filter(([k, n]) => k !== "잔치" && n > 0) : []; }
function feastReady() { const t = myTable(), d = tableDishes(t); return !!t && d.length >= 2 && d.reduce((a, [, n]) => a + n, 0) >= ((S.balance || {})["feast.min_dishes"] || 4); }
function villageSize(me) { const v = (S.villages || []).find((v) => v[0] === me.village); return v ? v[5].length : 0; }
// 잔칫상에 올릴 음식을 하나 더 짓는다: 지을 수 있는 것부터, 상에 없는 종류부터, 창고 곡식으로 지을 수 있는 것
function feastDishPick(me) {
  const onTable = new Set(tableDishes(myTable()).map(([k]) => k)), sc = (it) => storeCount([it]) + (me.inv[it] || 0);
  const order = ["콩조밥", "조 죽", "구운 물고기", "구운 고기", "고기 국", "육포"].sort((a, b) => onTable.has(a) - onTable.has(b));
  const d = tableDishes(myTable()), need = (S.balance || {})["feast.min_dishes"] || 4, oneKind = d.length === 1 && d[0][1] >= need - 1;   // 한 가지만 그득하면 다른 종류를
  const ok = (r) => !(oneKind && onTable.has(r));
  return order.find((r) => ok(r) && canCraft(r) && knowsRecipe(r)) || order.find((r) => ok(r) && knowsRecipe(r) && (r === "콩조밥" ? sc("조") >= 2 && sc("콩") >= 2 : r === "조 죽" ? sc("조") >= 3 : r === "구운 물고기" ? me.inv["물고기"] || me.inv["낚싯대"] : r === "구운 고기" ? me.inv["생고기"] || sc("생고기") : r === "육포" ? sc("생고기") >= 2 : false))
    || ["구운 물고기", "육포", "구운 고기"].find((r) => ok(r) && (r !== "구운 물고기" || knowsRecipe("낚싯대") || me.inv["낚싯대"]) && (r !== "육포" || knowsRecipe("육포"))) || "구운 고기";   // 강에서 낚거나 사냥해서
}
function myDog() { return S.me ? (S.dogs || []).find((d) => d[4] === S.me.id) : null; }
function storeCount(items) { return myStructs().filter((x) => x[1] === "창고").reduce((a, st) => a + items.reduce((b, it) => b + ((st[5] || {})[it] || 0), 0), 0); }
// 밭을 거두기까지 다음 일: 여문 밭 거두기 → 자라는 밭 돌보기 → 빈 밭에 심기 → 밭 갈기 ({target, how, craft})
function farmNext(me) {
  const fls = myStructs().filter((st) => st[1] === "밭");
  if (!fls.length) return { craft: "밭", how: "밭이 없다. 집 곁에 밭부터 갈자" };
  const ripe = fls.find((st) => fieldCrop(st[5] || {}) && (st[5] || {})["자람"] >= 100);
  if (ripe) return { target: { x: ripe[2], y: ripe[3], kind: "struct", want: "거두" }, how: "여문 밭을 거두자" };
  const empty = fls.find((st) => !fieldCrop(st[5] || {}));
  if (empty) {
    const tired = fieldSoil(empty[5] || {}) < 60, at = { x: empty[2], y: empty[3], kind: "struct" };
    if (me.inv["콩"] && (tired || !me.inv["씨앗"])) return { target: Object.assign(at, { want: "콩 심" }), how: tired ? "지친 밭엔 콩을 심자" : "빈 밭에 콩을 심자" };
    if (me.inv["씨앗"]) return { target: Object.assign(at, { want: "조 씨" }), how: "빈 밭에 조 씨를 뿌리자" };
    if ((me.inv["마른풀"] || 0) >= 2) return { craft: "씨앗", how: "마른풀로 씨앗을 모아 빈 밭에 뿌리자" };
    return { target: nearestRes("grass", 1, 200), how: "빈 밭에 뿌릴 씨앗이 없다. 마른풀을 뜯어 씨앗을 모으자" };
  }
  const g = fls.find((st) => fieldCrop(st[5] || {}));
  return farmCare(g, me);
}
function hoeCrafts(me, want) { const need = want ?? ((S.balance || {})["hoe.need"] ?? 3), h = me.inv["회반죽"] || 0; return h >= need ? 0 : Math.ceil((need - h) / 2); }   // 회벽까지 남은 회반죽 개기 횟수
function oesPick(me) {   // 534장: 갚을 수 있으면 "pay", 아니면 외상으로 살 만한 물건 (제값이 가진 조가비보다 비싸고 한도 안)
  if (!me || !me.bobu || !me.oes) return null; const money = (me.inv || {})["조가비"] || 0, [owe, lim] = me.oes;
  if (owe > 0) return money > 0 ? "pay" : null;
  const c = Object.entries(me.bobu.sell).filter(([it, [pr, n]]) => n > 0 && pr > money && owe + pr <= lim).sort((a, b) => a[1][0] - b[1][0]);
  return c.length ? c[0][0] : null;
}
function hglPick(me) {   // 533장: 흥정해 볼 만한 물건 (8할 값을 낼 수 있고 아직 안 토라진 것, 싼 것부터)
  if (!me || !me.bobu) return null; const money = (me.inv || {})["조가비"] || 0, h = me.hgl || {};
  const c = Object.entries(me.bobu.sell).filter(([it, [pr, n]]) => n > 0 && !(h[it] && h[it][1]) && money >= Math.ceil(pr * 0.8) && Math.ceil(pr * 0.8) < pr).sort((a, b) => a[1][0] - b[1][0]);
  return c.length ? c[0][0] : null;
}
const GUIDE_TITLES = { 1: "첫날 할 일", 2: "둘째 날 할 일", 3: "셋째 날부터", 4: "겨울 채비", 5: "봄을 기다리며", 6: "겨울을 넘어", 7: "첫 농사", 8: "한여름 밭", 9: "가을걷이", 10: "얼어붙은 강", 11: "곁을 지키는 개", 12: "여름 잔치", 13: "호랑이 덫", 14: "구리를 녹이다", 15: "삼실과 그물", 16: "고인돌", 17: "물 대는 논", 18: "베틀과 삼베", 19: "약초와 아픔", 20: "물레방아", 21: "강을 건너는 다리", 22: "청동을 부어", 23: "장 담그는 날", 24: "봉화를 올리다", 25: "바위에 새긴 그림", 26: "소금을 찾아서", 27: "우물을 파다", 28: "구들을 놓다", 29: "벌꿀 따기", 30: "흙피리 소리", 31: "토끼를 기르다", 32: "지도를 그리다", 33: "멧돼지 사냥", 34: "도토리묵", 35: "버섯 따기", 36: "덕장에 말리다", 37: "돌탑에 비는 마음", 38: "짚신 삼기", 39: "쪽빛 물들이기", 40: "과녁을 쏘다", 41: "연을 날리다", 42: "빗살무늬 독", 43: "개썰매", 44: "둑을 쌓다", 45: "통나무배", 46: "옥 귀걸이", 47: "누에치기", 48: "숯 굽기", 49: "얼음 굴", 50: "망루", 51: "각궁", 52: "지게", 53: "꿩과 깃 화살", 54: "솟대", 55: "윷놀이", 56: "가죽 북", 57: "막걸리 빚기", 58: "반달곰", 59: "돌림판", 60: "들말 길들이기", 61: "달구지", 62: "말 위의 활", 63: "연자방아", 64: "품앗이", 65: "말 쟁기", 66: "씨름", 67: "탈춤", 68: "장승", 69: "청동 낫", 70: "가마솥", 71: "갑옷과 투구", 72: "벌통 치기", 73: "단오 그네", 74: "닭 치기", 75: "약초밭", 76: "횃대", 77: "보부상", 78: "도롱이와 삿갓", 79: "장날", 80: "기우제", 81: "산불", 82: "혼례", 83: "돌림병", 84: "쥐불놀이", 85: "이엉 잇기", 86: "허수아비", 87: "맷돌과 두부", 88: "늑대 울음", 89: "쇠부리", 90: "대장간", 91: "다듬이", 92: "곶감", 93: "두엄", 94: "해시계", 95: "길을 닦다", 96: "통발", 97: "도랑을 내다", 98: "성묘", 99: "메뚜기 떼", 100: "대동제", 101: "모기와 모깃불", 102: "매듭 표지", 103: "심마니", 104: "돼지 치기", 105: "돌팔매", 106: "침술", 107: "기와집", 108: "매사냥", 109: "엿과 엿치기", 110: "벼락", 111: "줄다리기", 112: "배추와 김장", 113: "강강술래", 114: "나루터", 115: "우박", 116: "널뛰기", 117: "황사", 118: "폭설", 119: "온천", 120: "지남철", 121: "고양이", 122: "포승줄", 123: "주막", 124: "한지", 125: "도깨비불", 126: "유리", 127: "지진", 128: "온실", 129: "망원경", 130: "책", 131: "태풍", 132: "동굴", 133: "회벽", 134: "독사", 135: "불볕더위", 136: "첨성대", 137: "비누", 138: "이불", 139: "산사태", 140: "반딧불이", 141: "가마니", 142: "여우와 올무", 143: "안개", 144: "털장갑", 145: "까치밥", 146: "징검다리", 147: "봄나물", 148: "제비와 박씨", 149: "장마", 150: "다람쥐", 151: "보름달", 152: "빙판", 153: "무지개", 154: "제기차기", 155: "고드름", 156: "솔방울", 157: "발자국", 158: "설날", 159: "독화살", 160: "멱감기", 161: "목화", 162: "두더지", 163: "군밤", 164: "물수제비", 165: "꽃샘추위", 166: "다슬기", 167: "칡", 168: "부럼", 169: "개구리", 170: "식혜", 171: "원두막", 172: "대숲", 173: "송편", 174: "기러기", 175: "팽이", 176: "동지", 177: "화전", 178: "단오", 179: "분봉", 180: "매미", 181: "복날", 182: "호박", 183: "칠석", 184: "고추잠자리", 185: "단풍", 186: "눈사람", 187: "연어", 188: "김매기", 189: "우렁이", 190: "메밀꽃", 191: "소나기", 192: "달집태우기", 193: "화로", 194: "떡메치기", 195: "모내기", 196: "첫서리", 197: "보리밟기", 198: "고로쇠", 199: "산딸기", 200: "표고 골목", 201: "옥수수", 202: "누룽지와 숭늉", 203: "미꾸라지", 204: "말벌집", 205: "봉숭아", 206: "부엉이", 207: "은행나무", 208: "국화", 209: "두꺼비", 210: "감자", 211: "도라지", 212: "연꽃", 213: "참게잡이", 214: "논오리", 215: "들기름", 216: "불개와 일식", 217: "연등", 218: "머루와 다래", 219: "젓갈", 220: "고사리", 221: "까마귀", 222: "쑥", 223: "청국장", 224: "소쩍새", 225: "옻", 226: "나막신", 227: "약과", 228: "갈대", 229: "더위팔기", 230: "도리깨", 231: "개암", 232: "고수레", 233: "물지게", 234: "살얼음", 235: "송진", 236: "금줄", 237: "대추", 238: "새참", 239: "측우기", 240: "지렁이", 241: "등목", 242: "호미씻이", 243: "송화 다식", 244: "무와 동치미", 245: "숫돌", 246: "멍석", 247: "복조리", 248: "시루떡", 249: "족제비", 250: "한식 나무 심기", 251: "투호", 252: "입춘첩", 253: "모시옷과 죽부인", 254: "고약", 255: "공기놀이", 256: "보부상", 257: "수달", 258: "우물 치기", 259: "녹각", 260: "설피", 261: "단오 부채", 262: "진드기", 263: "약수터", 264: "오디", 265: "버들피리", 266: "오곡밥", 267: "귀밝이술", 268: "빙어", 269: "다리밟기", 270: "고라니", 271: "마중", 272: "달무리", 273: "천렵", 274: "시래기", 275: "토끼몰이", 276: "고구마", 277: "동상", 278: "계", 279: "별똥별", 280: "섣달그믐", 281: "야호", 282: "콩서리", 283: "자치기", 284: "빨래터", 285: "비설거지", 286: "저녁연기", 287: "밥 한 술", 288: "버선", 289: "화해", 290: "환갑잔치", 291: "숨바꼭질", 292: "굴렁쇠", 293: "망태기", 294: "가마우지", 295: "엿장수", 296: "솔가리", 297: "강정", 298: "비석치기", 299: "딱따구리", 300: "키질", 301: "개미 떼", 302: "거미줄", 303: "메기", 304: "상여", 305: "너와집", 306: "꿩피리", 307: "농악", 308: "무당벌레", 309: "도르래", 310: "절구", 311: "짚방석", 312: "쥐덫", 313: "물총", 314: "용두레", 315: "풍차", 316: "화약과 폭죽", 317: "붕어 기르기", 318: "성냥", 319: "소쿠리", 320: "소주", 321: "얼음 지치기", 322: "주먹밥", 323: "나눔 뒤주", 324: "수제비", 325: "전지", 326: "전등", 327: "전기 울타리", 328: "석탄", 329: "자전거", 330: "우체통", 331: "붕대", 332: "사진첩", 333: "발전기", 334: "무전기", 335: "선풍기", 336: "경보기", 337: "확성기", 338: "굴뚝", 339: "전기장판", 340: "라디오", 341: "보온병", 342: "텐트", 343: "전봇대", 344: "냉장고", 345: "양수기", 346: "전기톱", 347: "전기밥솥", 348: "전동기", 349: "전기 방앗간", 350: "마을 극장", 351: "닭장 전등", 352: "탐조등", 353: "전기난로", 354: "전기 풀무", 355: "모터배", 356: "건조기", 357: "집어등", 358: "바람 발전기", 359: "경운기", 360: "불 켜진 마을", 361: "재봉틀", 362: "목욕통", 363: "전화기", 364: "제세동기", 365: "빵", 366: "현미경", 367: "페니실린", 368: "진료소", 369: "백신", 370: "안경", 371: "들것", 372: "라면", 373: "소화기", 374: "통조림", 375: "손전등", 376: "수도", 377: "구급상자", 378: "피뢰침", 379: "칠판", 380: "침낭", 381: "열기구", 382: "소포", 383: "자명종", 384: "유언장", 385: "불종", 386: "태양열 조리기", 387: "증기기관", 388: "등대", 389: "신문", 390: "자물쇠", 391: "라디에이터", 392: "축음기", 393: "증기 자동차", 394: "행글라이더", 395: "안전모", 396: "구명조끼", 397: "뒷간", 398: "온도계", 399: "장화", 400: "기차", 401: "팥빙수", 402: "화물칸", 403: "시계탑", 404: "만두와 냉면", 405: "신호탄", 406: "방독면", 407: "금고", 408: "건빵", 409: "탕파", 410: "물안경과 진주", 411: "호떡", 412: "사다리", 413: "찜질방", 414: "김치찌개", 415: "연탄", 416: "저울", 417: "뻥튀기", 418: "풍등", 419: "방패", 420: "파출소", 421: "다리미", 422: "바둑", 423: "칫솔", 424: "이장 선거", 425: "염소", 426: "부목", 427: "죽마", 428: "스키", 429: "마을 재판", 430: "일기장", 431: "한파", 432: "스라소니", 433: "세탁기", 434: "운동회", 435: "눈사태", 436: "타임캡슐", 437: "집들이", 438: "생일", 439: "산적", 440: "버킷리스트", 441: "평상", 442: "엽총", 443: "도시락", 444: "줄넘기", 445: "보물찾기", 446: "경비행기", 447: "아기", 448: "성탄절", 449: "풍경", 450: "비눗방울", 451: "화분", 452: "쌍가락지", 453: "돗자리", 454: "꽃다발", 455: "보리 커피", 456: "명함", 457: "모기향", 458: "손난로", 459: "딱지", 460: "오르골", 461: "종이학", 462: "노래자랑", 463: "곰인형", 464: "수수께끼", 465: "시소", 466: "종이배", 467: "참빗", 468: "길 잃은 아이", 469: "비둘기", 470: "회오리바람", 471: "외로움", 472: "부탁판", 473: "나그네", 474: "몸살", 475: "공차기", 476: "줄타기", 477: "꽃밭", 478: "해바라기", 479: "어항", 480: "새집", 481: "도감", 482: "바구니", 483: "월척", 484: "땅 이름", 485: "별명", 486: "약속", 487: "길동무", 488: "자장가", 489: "해몽", 490: "술래잡기", 491: "팔씨름", 492: "고누", 493: "끝말잇기", 494: "실뜨기", 495: "마니또", 496: "우산", 497: "고민", 498: "그림자", 499: "옛이야기", 500: "연대기", 501: "수건돌리기", 502: "무궁화", 503: "물집", 504: "구슬", 505: "속담", 506: "나이테", 507: "약손", 508: "딸꾹질", 509: "닭싸움", 510: "그림자밟기", 511: "사방치기", 512: "땅따먹기", 513: "휘파람", 514: "낮잠", 515: "토끼풀", 516: "민들레", 517: "아카시아", 518: "앵두", 519: "해돋이", 520: "소문", 521: "빌려주기", 522: "취향", 523: "고향 생각", 524: "아지랑이", 525: "노을", 526: "사투리", 527: "체했다", 528: "말다툼", 529: "부침개", 530: "올챙이", 531: "찔레", 532: "사과", 533: "흥정", 534: "외상", 535: "심부름", 536: "씨앗 나눔", 537: "초상화", 538: "해진 옷", 539: "첫눈 약속", 540: "다리에 쥐", 541: "아침 체조", 542: "코골이", 543: "허풍", 544: "스무고개", 545: "길 안내", 546: "다래끼", 547: "약장수", 548: "방귀", 549: "수렁", 550: "살아온 이야기", 551: "등 긁기", 552: "분실물", 553: "사슴벌레", 554: "귀뚜라미", 555: "엿듣기", 556: "달팽이", 557: "밤마실", 558: "나무에 새긴 이름", 559: "머리 깎기", 560: "이삭줍기", 561: "어깨 주무르기", 562: "머위", 563: "무서운 이야기", 564: "풀피리", 565: "고슴도치", 566: "질투", 567: "부추", 568: "방아깨비", 569: "개벼룩", 570: "첫말", 571: "키 재기", 572: "이웃 생일", 573: "잠꼬대", 574: "폭포", 575: "당산나무", 576: "산마루", 577: "화석", 578: "살별", 579: "모래섬", 580: "흔들바위", 581: "구름 구경", 582: "여우비", 583: "별자리", 584: "외나무다리", 585: "쇠똥구리", 586: "두루미", 587: "메추라기", 588: "손금", 589: "흉내", 590: "화상", 591: "오소리", 592: "물총새", 593: "억새밭", 594: "송기떡", 595: "자작나무 숲", 596: "석청", 597: "가재잡기", 598: "상고대", 599: "나무 타기", 600: "글방", 601: "쪽지", 602: "도롱뇽", 603: "박쥐", 604: "왜가리", 605: "산양", 606: "꾀꼬리", 607: "담비", 608: "너구리", 609: "잣", 610: "이슬", 611: "나비", 612: "칠교", 613: "얼음골", 614: "소금 바위", 615: "복숭아나무", 616: "메밀 베개", 617: "거위", 618: "돌담", 619: "콩나물", 620: "미나리꽝", 621: "두릅", 622: "매화", 623: "은어", 624: "둠벙", 625: "감나무", 626: "뱀장어", 627: "으름", 628: "할미꽃", 629: "도깨비바늘", 630: "개미귀신", 631: "월식", 632: "미숫가루", 633: "맹꽁이", 634: "노루 새끼", 635: "하늘다람쥐", 636: "남생이", 637: "종다리", 638: "풀각시", 639: "청개구리", 640: "암각화", 641: "원앙", 642: "때까치", 643: "구절초", 644: "샛별", 645: "질경이", 646: "굴뚝새", 647: "소금쟁이", 648: "엉겅퀴", 649: "할미새", 650: "곤줄박이", 651: "삐비", 652: "둥굴레", 653: "말뚝박기", 654: "쇠뜨기", 655: "하루살이", 656: "땅강아지", 657: "꽈리", 658: "솔개", 659: "굼벵이", 660: "까마중", 661: "칡꽃", 662: "참새 덫", 663: "여치", 664: "고니", 665: "산수유", 666: "모과", 667: "오미자", 668: "버찌" };
// 밭 돌보기: 자라는 동안 마르면 물을 대고, 토끼가 오면 쫓고, 아니면 곁에서 기다린다 ({target, how})
function riverSpot(y) { const rx = riverX(y), side = S.pos.x > rx ? 1 : -1; return { x: rx + side * (riverW(y) / 2 + 1.0), y, kind: "river", want: "강물 긷" }; }
function waterSource(me) {   // 물 토기를 채울 곳: 물이 든 내 물독, 아니면 강가
  if (!me.inv["토기"]) return null;
  let jar = null, bd = 120; for (const st of myStructs()) { if (st[1] !== "물독" || ((st[5] || {})["물"] || 0) < 40) continue; const d = dist(st[2], st[3], S.pos.x, S.pos.y); if (d < bd) { bd = d; jar = st; } }
  const rs = riverSpot(S.pos.y); bd = Math.min(bd, dist(rs.x, rs.y, S.pos.x, S.pos.y));
  for (const st of S.structs) { if (st[1] !== "우물") continue; const d = dist(st[2], st[3], S.pos.x, S.pos.y); if (d < bd) { bd = d; jar = st; } }   // 우물(누구 것이든)이 더 가까우면 우물에서
  return jar ? { x: jar[2], y: jar[3], kind: "struct", want: jar[1] === "우물" ? "우물물" : "물 긷" } : rs;
}
function farmCare(fl, me) {
  const fd = fl[5] || {}, at = { x: fl[2], y: fl[3], kind: "struct" };
  if (S.wx && S.wx.season === "겨울") return { target: dist(fl[2], fl[3], S.pos.x, S.pos.y) > 7 ? at : null, how: "땅이 얼어 자라지 않는다. 봄을 기다리자" };
  const raining = S.wx && ["rain", "storm"].includes(S.wx.w);
  if (fieldWater(fd) < 25 && !raining) {
    if (me.inv["물 토기"]) return { target: Object.assign(at, { want: "물 주" }), how: "밭이 말랐다! 물 토기를 붓자" };
    const src = waterSource(me);
    if (src) return { target: src, how: `밭이 말랐다 (물기 ${Math.round(fieldWater(fd))}). 토기에 물을 길어 오자` };
    const stP = myStructs().find((x) => x[1] === "창고" && (x[5] || {})["토기"]);
    if (stP) return { target: { x: stP[2], y: stP[3], kind: "struct", want: "토기 꺼내" }, how: "밭이 말랐다! 창고의 토기를 꺼내 물을 길어 오자" };
    return { target: null, craft: "토기", how: "밭이 말랐다! 물 길을 토기부터 빚자" };
  }
  const moleF = myStructs().find((st) => st[1] === "밭" && (st[5] || {})["두더지"] && fieldCrop(st[5] || {}));   // 재미 시험 24: 두더지 든 밭은 포기가 하나씩 쓰러진다 → 잡으러
  if (moleF) return { target: { x: moleF[2], y: moleF[3], kind: "struct", want: "두더지" }, how: me.inv["돌괭이"] ? "밭에 두더지가 들었다! 돌괭이로 굴을 파 잡자" : "밭에 두더지가 들었다! 맨손으로라도 굴을 파 잡자 (돌괭이면 더 잘 잡힌다)" };
  let rb = null, bd = 25; for (const a of S.animals) { if (a[1] !== "rabbit") continue; const d = dist(a[2], a[3], fl[2], fl[3]); if (d < bd) { bd = d; rb = a; } }
  if (rb && me.inv["활"] && me.inv["화살"]) return { target: { x: rb[2], y: rb[3], kind: "animal", aid: rb[0] }, how: "토끼가 밭에 다가온다! 활로 쫓자" };
  const c = fieldCrop(fd);
  return { target: dist(fl[2], fl[3], S.pos.x, S.pos.y) > 7 ? at : null, how: `${Math.floor(fd["자람"] || 0)}% 자람 · 물기 ${Math.round(fieldWater(fd))}${c && c[0] === "콩" ? " · 콩은 땅을 살린다" : ""} · 그동안 다른 일을 하며 기다리자` };   // 재미 시험 136: "곁에서 나무를 하거나…"는 할 일을 안 알려 줘 조 여물 동안 마른풀 뜯기·방아깨비만 33번 → "다른 일을 하며" 는 낮에 waitDefer 로 다음 일을 먼저
}
// 물독 놓을 자리: 밭에서 5m쯤, 다른 지은 것과 4m 넘게 (곁의 밭에 물이 닿게)
function penOf() { return myStructs().find((st) => (st[1] === "닭장" && ((st[5] || {})["닭"] || 0) > 0) || (st[1] === "토끼 우리" && ((st[5] || {})["토끼"] || 0) > 0)); }   // 늑대가 노리는 내 가축 우리
// 돌길 자리: 집에서 한 방향으로 3m 간격 세 칸 (물·절벽·열차 칸·다른 건물을 피한다. 이미 깐 돌길은 그대로 둔다)
function roadSpots(h) {
  for (let k = 0; k < 16; k++) {
    const a = (k / 16) * TAU, out = [];
    for (let i = 0; i < 3; i++) {
      const r = 4.5 + i * 3.0, x = h[2] + Math.cos(a) * r, y = h[3] + Math.sin(a) * r;
      const c = S.grid ? S.grid[(y / S.cell | 0) * S.GN + (x / S.cell | 0)] : 1;
      if (c === TERRAIN.w || c === TERRAIN.c || inWreck(x, y) || S.structs.some((st) => st[1] !== "돌길" && st[0] !== h[0] && dist(st[2], st[3], x, y) < 2.6)) break;
      out.push({ x, y });
    }
    if (out.length === 3) return out;
  }
  return null;
}
function tightSpot(cx, cy, lim) {   // 붐비는 집 곁: 서버 규칙(다른 지은 것과 4m)대로 lim 안 빈 자리
  for (let r = 4.5; r <= lim; r += 1) for (let k = 0; k < 24; k++) {
    const a = (k / 24) * TAU, x = cx + Math.cos(a) * r, y = cy + Math.sin(a) * r, c = cellAt(x, y);
    if (c !== TERRAIN.w && c !== TERRAIN.c && !S.structs.some((st) => st[1] !== "돌길" && dist(st[2], st[3], x, y) < 4.2) && !inWreck(x, y) && !floodRisk(x, y)) return { x, y, kind: "spot", strict: true };
  }
  return null;
}
function jarSpot(fl) {   // 재미 시험: r34 263일째 붐비는 마을 밭 둘레 16자리가 다 막혀(4.6m) 대상 없이 '열매 따기'만 176번 → 서버 규칙(4m)에 맞춰 더 촘촘히
  for (const r of [4.3, 4.8, 5.3, 5.8, 6.2]) for (let k = 0; k < 24; k++) {
    const a = (k / 24) * TAU, x = fl[2] + Math.cos(a) * r, y = fl[3] + Math.sin(a) * r;
    const c = S.grid ? S.grid[(y / S.cell | 0) * S.GN + (x / S.cell | 0)] : 1;
    if (c !== TERRAIN.w && c !== TERRAIN.c && !S.structs.some((st) => st[1] !== "돌길" && dist(st[2], st[3], x, y) < 4.2) && !inWreck(x, y) && !(typeof floodRisk === "function" && floodRisk(x, y))) return { x, y, kind: "spot", strict: true };
  }
  return null;
}
function stockCount() { return myStructs().filter((x) => x[1] === "창고").reduce((t, st) => t + Object.entries(st[5] || {}).reduce((a, [k, n]) => a + (foods.includes(k) ? n : 0), 0), 0); }   // run34 508~514일째: 첫 창고가 씨앗·화살로 꽉 차 먹을거리 0 → 다른 창고에 열매 62개가 있는데 stock 단계를 엿새 맴돎. 내 창고 모두 센다
// 창고의 먹을거리로 며칠을 버티나 (배부름 합 ÷ 하루에 꺼지는 배부름)
function stockDays() { let h = 0; for (const st of myStructs()) if (st[1] === "창고") for (const [k, n] of Object.entries(st[5] || {})) if (foods.includes(k) || k === "생고기") h += (foodVal[k] || 10) * n; return Math.floor(h / Math.max(1, dayHunger)); }   // 내 창고 모두
function silkTray() { return myStructs().find((st) => st[1] === "누에 채반"); }
function ksField() {   // 콩서리 (282장): 가까운 남의 콩밭 (꼬투리 찬 것)
  if (!S.me || !S.pos) return null; const ripe = (S.balance || {})["ks.ripe"] ?? 60;
  return S.structs.filter((st) => st[1] === "밭" && st[4] !== S.me.id && st[4] !== S.me.spouse && ((st[5] || {})["콩"] || 0) > 1 && ((st[5] || {})["자람"] || 0) >= ripe && dist(st[2], st[3], S.pos.x, S.pos.y) < 300).sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0] || null;
}
function nearShelter(range = 80) { if (!S.pos) return null; let best = null, bd = range; for (const st of S.structs) if (recipes[st[1]] && recipes[st[1]].home) { const d = dist(st[2], st[3], S.pos.x, S.pos.y); if (d < bd) { bd = d; best = st; } } return best; }   // 가장 가까운 집 (누구 것이든 들어가 있으면 호랑이가 못 덤빈다)
function myStructs() { return S.me ? S.structs.filter((st) => st[4] === S.me.id) : []; }
// 재료 → 그 재료가 나는 자원
const ITEM_RES = { "투구꽃": "herb", "마른풀": "grass", "나뭇가지": "tree", "돌": "stone", "부싯돌": "flint", "열매": "bush", "진흙": "clay", "조가비": "shell", "구리돌": "copper", "약초": "herb", "삼 줄기": "hemp", "주석돌": "tin", "소금 흙": "salt", "꿀": "hive", "도토리": "acorn", "버섯": "mushroom", "쪽 잎": "indigo", "산삼": "ginseng" };
function missingFor(name, upgrade) {
  const r = recipes[name]; if (!r || !S.me) return [];
  const sup = buildSupply(name, true);
  const need = Object.entries(upgrade && r.upgrade_need ? r.upgrade_need : r.need).map(([it, n]) => [it, n, (S.me.inv[it] || 0) + (sup[it] || 0) + (it === "끈" ? S.me.inv["넥타이"] || 0 : 0)]);
  for (const t of r.tools || []) need.push([t, 1, S.me.inv[t] ? 1 : 0]);   // 손에 쥘 도구 (예: 가죽옷엔 돌날)
  return need.filter(([, n, h]) => h < n);
}
// 불 붙이기에 모자란 것: 라이터·횃불이 없으면 부싯돌+돌(또는 활비비)과 불쏘시개(마른풀)가 있어야 한다
function lightMissing(me) {
  if (!me || me.torch > 0 || me.lighter > 0 || me.inv["성냥"]) return [];   // 성냥 (318장)
  const inv = me.inv, out = [];
  if (!inv["마른풀"] && !inv["솔방울"] && !inv["낙엽"] && !inv["솔가리"]) out.push(["마른풀", 1, 0]);   // 솔가리도 불쏘시개 (296장)   // 솔방울도 불쏘시개 (156장)
  if (inv["활비비"]) return out;
  if (me.job === "공대생" || (S.me && (me.knows || []).includes && (me.knows || []).includes("활비비"))) {
    if (missingFor("활비비").length === 0) return out.concat([["활비비", 1, 0]]);
  }
  if (!inv["부싯돌"]) out.push(["부싯돌", 1, 0]);
  if (!inv["돌"] && !inv["돌날"] && !inv["돌도끼"]) out.push(["돌", 1, 0]);
  return out;
}
// 발명 단계: 기억 조각 중 지금 가장 손쉬운 것을 고른다 (모자란 재료를 날것으로 따져 가장 적은 것)
const RAW_COST = { "끈": 3, "돌날": 2, "장작": 2, "가죽": 5, "생고기": 4, "토기": 6 };
const _reachMemo = new Map();
function reachableItem(it) {   // 얻을 길이 보이는 재료인가 (몇 초씩 기억: 발명 후보마다 다시 찾지 않게)
  const now = performance.now(), m = _reachMemo.get(it);
  if (m && now - m[0] < 5000) return m[1];
  const keep = GUIDE.fetch, ns = nextStepFor(it); GUIDE.fetch = keep;
  const ok = !!(ns.target || ns.craft); _reachMemo.set(it, [now, ok]); return ok;
}
function inventPick(me) {
  const cands = (S.memories || []).filter((n) => recipes[n] && !(me.mastered || []).includes(n) && (!recipes[n].job || recipes[n].job === me.job) && knowsRecipe(n));   // 지난 삶에서 꾼 꿈 기억은 빼고 (run34 74일째: 만들기 창에 없는 활만 붙잡고 멈춤)
  let best = null, bc = 1e9;
  for (const n of cands) {
    let c = 0;
    for (const [it, k, h] of missingFor(n)) {
      c += (k - h) * (RAW_COST[it] || 1) + (it === "장작" && !me.inv["돌도끼"] ? 8 : 0);
      if (!RAW_COST[it] && !reachableItem(it)) c += 500;   // run34 337~340일째: 어디서 얻을지 모르는 석탄이 든 발명을 골라 사흘을 "석탄 0/1"에 멈춰 섰다
    }
    for (const t of recipes[n].tools || []) if (!me.inv[t]) c += 6;
    if (c < bc) { bc = c; best = n; }
  }
  return best;
}
// 모자란 재료 하나를 얻는 다음 걸음: 자원으로 가거나(target) 먼저 만들 것(craft)
function nextStepFor(item, depth = 0) {
  const me = S.me; if (!me || depth > 3) return {};
  const lying = groundItem(item); if (lying) return { target: lying };   // 땅에 떨어진 것(잡은 짐승의 가죽 등)부터 줍자
  const keepPlace = depth === 0 && GUIDE.craftName && (recipes[GUIDE.craftName] || {}).place;   // 땅에 짓는 것은 창고 재료를 셈에 넣는다
  if (!keepPlace && !bagFull(me)) { const st = myStructs().find((x) => x[1] === "창고" && (x[5] || {})[item]); if (st) { GUIDE.fetch = [item, Math.max(1, Math.min(st[5][item], 4, (me.cap || 30) - Object.entries(me.inv).reduce((a, [k, b]) => a + (k === "조가비" ? 0 : b), 0)))]; return { target: { x: st[2], y: st[3], kind: "struct", want: "만들 재료" } }; } }   // 재료의 재료가 창고에 있으면 꺼내 온다
  if (ITEM_RES[item] && bagFull(me)) { const u = unloadTarget(me); if (u) return { target: u }; }   // 가방이 꽉 찼으면 따도 못 든다: 짐부터 덜자 (run34 301일째: 꽉 찬 가방으로 나무 앞에서 두 시간 반 가지를 꺾으려다 얼어 갔다)
  if (ITEM_RES[item]) return { target: nearestRes(ITEM_RES[item]) || nearestRes(ITEM_RES[item], 1, 300) || (item === "부싯돌" ? gravelSpot() : null) };   // run34 367일째: 라이터를 다 쓰고 300m 안에 부싯돌이 안 보여 하루 내내 멈췄다가 가을밤 천막에서 얼어 죽음 → 자갈밭(북쪽이 많다)으로 찾아 나선다   // 가까이 없으면 더 멀리 (진흙은 강가에만)
  if (item === "물고기") return me.inv["낚싯대"] ? { target: fishSpot(me) } : nextStepFor("낚싯대", depth + 1);
  if (item === "가죽" || item === "생고기" || item === "뼈") { // 짐승에게서: 창이 없으면 창부터
    if (!me.inv["돌창"] && !(me.inv["활"] && me.inv["화살"])) { if (canCraft("돌창")) return { craft: "돌창" }; const m = missingFor("돌창")[0]; return m ? nextStepFor(m[0], depth + 1) : {}; }
    return { target: animalTarget(["deer", "rabbit"]) };
  }
  if (item === "구리") {   // 가마에서: 다 됐으면 꺼내고, 굽는 중이면 곁에서 기다리고, 아니면 구리돌·장작을 넣어 지핀다
    const k = myStructs().find((st) => st[1] === "가마"); if (!k) return canCraft("가마") ? { craft: "가마" } : (() => { const m = missingFor("가마")[0]; return m ? nextStepFor(m[0], depth + 1) : {}; })();
    const fi = k[5] || {}, B_ = S.balance || {};
    if (fi["청동"]) return { target: { x: k[2], y: k[3], kind: "struct", want: "청동" } };
    if (fi["구리"]) return { target: { x: k[2], y: k[3], kind: "struct", want: "구리" } };
    if ((fi["굽는"] || 0) > 0) return { target: dist(k[2], k[3], S.pos.x, S.pos.y) > 3 ? { x: k[2], y: k[3], kind: "struct", strict: true } : null, wait: true };
    if ((me.inv["구리돌"] || 0) < (B_["kiln.ore"] ?? 2)) return nextStepFor("구리돌", depth + 1);
    if ((me.inv["장작"] || 0) < (B_["kiln.wood"] ?? 3)) return nextStepFor("장작", depth + 1);
    return { target: { x: k[2], y: k[3], kind: "struct", want: "가마 지피기" } };
  }
  if (item === "청동") {   // 가마에서 청동 붓기: 거푸집·구리·주석돌·장작을 챙겨 가마로
    const k = myStructs().find((st) => st[1] === "가마"); if (!k) return nextStepFor("구리", depth + 1);
    const fi = k[5] || {}, B_ = S.balance || {};
    if (fi["청동"]) return { target: { x: k[2], y: k[3], kind: "struct", want: "청동" } };
    if (fi["구리"]) return { target: { x: k[2], y: k[3], kind: "struct", want: "구리" } };
    if ((fi["굽는"] || 0) > 0) return { target: dist(k[2], k[3], S.pos.x, S.pos.y) > 3 ? { x: k[2], y: k[3], kind: "struct", strict: true } : null, wait: true };
    if (!me.inv["거푸집"]) { if (canCraft("거푸집")) return nextStepFor("거푸집", depth + 1); const m = missingFor("거푸집")[0]; return m ? nextStepFor(m[0], depth + 1) : {}; }
    if ((me.inv["구리"] || 0) < (B_["bronze.copper"] ?? 1)) return nextStepFor("구리", depth + 1);
    if ((me.inv["주석돌"] || 0) < (B_["bronze.tin"] ?? 1)) return { target: nearestRes("tin", 1, 600) };
    if ((me.inv["장작"] || 0) < (B_["kiln.wood"] ?? 3)) return nextStepFor("장작", depth + 1);
    return { target: { x: k[2], y: k[3], kind: "struct", want: "청동 붓기", strict: true } };
  }
  if (item === "장작") return (me.inv["돌도끼"] || me.inv["구리 도끼"]) ? { target: (() => { const t = nearestRes("tree", 2); return t && Object.assign(t, { want: "장작" }); })() } : canCraft("돌도끼") ? { craft: "돌도끼" } : nextStepFor(missingFor("돌도끼")[0][0], depth + 1);
  if (recipes[item] && !recipes[item].place && (!recipes[item].invent || knowsRecipe(item))) {
    if (canCraft(item) && recipes[item].fire && placeBlocked(item)) { const f = nearFire(400, true); if (f) return { target: { x: f[1], y: f[2], kind: "fire", strict: true } };
      const u = nearFire(400, false); if (u && !lightMissing(me).length) return { target: fireTarget(u, me) };   // 꺼진 불이면 다시 붙이자 (탈 것이 없으면 땔감부터)
      if (!u && canCraft("모닥불 자리")) return { craft: "모닥불 자리" };
      const lm = lightMissing(me)[0]; return lm && ITEM_RES[lm[0]] ? { target: nearestRes(ITEM_RES[lm[0]], 1, 300) } : {}; }   // 불에서 만드는 것 (토기)
    if (canCraft(item)) return { craft: item };
    for (const m of missingFor(item)) { const ns = nextStepFor(m[0], depth + 1); if (ns.target || ns.craft || ns.wait) return ns; }
  }
  return {};
}
// 만드는 법을 배울 곳: 거들어 달라던 사람 → 일러 준 사람 → 가까운 사람(모른다던 사람은 빼고) → 불가
function learnTarget(r, m, me) {
  const f = nearFire(150, true), ask = (pid) => S.ask && S.ask[pid + ":" + r];
  if ((m.dark || 0) > 0.45 && f) { // 밤: 불가 사람에게 묻고, 아무도 모르면 잠들어 꿈에서 떠올리자
    const asked = S.ask && Object.keys(S.ask).some((k) => k.endsWith(":" + r));
    if (asked && ["fire", "shelter"].includes(me.safe)) return { x: S.pos.x, y: S.pos.y, kind: "spot", want: sleepWant(), strict: true };   // 이미 물어봤다: 그 자리에서 잠든다 (불 곁 다른 단추, 예: 장작더미에서 가져오기를 누르지 않게)
    const q = curPeople().find((q) => q[0] !== me.id && !(q[4] & 2) && !ask(q[0]) && dist(q[1], q[2], f[1], f[2]) < (f[6] || 8));
    return q ? { x: q[1], y: q[2], kind: "person", pid: q[0], want: "물어보기" } : { x: f[1] + 1.5, y: f[2] + 1, kind: "spot", want: sleepWant(), strict: true };   // 물을 사람이 없으면 잠들어 꿈으로 (불가의 다른 단추는 누르지 않게)
  }
  const ps = curPeople();
  if (S.askHelp) { const q = ps.find((q) => q[0] === S.askHelp); if (q) return GIFTS.some((it) => me.inv[it]) ? { x: q[1], y: q[2], kind: "person", pid: q[0], want: "건네며" } : nearestRes("bush", 1, 200) || nearestRes("tree", 1, 200); }
  if (S.askHint && S.askHint.r === r && !ask(S.askHint.pid)) {
    const q = ps.find((q) => q[0] === S.askHint.pid);
    return q ? { x: q[1], y: q[2], kind: "person", pid: q[0], want: "물어보기" } : { x: S.askHint.x, y: S.askHint.y, kind: "person", pid: S.askHint.pid };
  }
  let bd = 1e9, t = null;   // 멀리 떠나는 사람을 끝없이 쫓지 않게 가까운 사람만
  for (const q of ps) { if (q[0] === me.id || (q[4] & 2) || ask(q[0]) === "no" || dist(q[1], q[2], S.pos.x, S.pos.y) > 60) continue; const d = dist(q[1], q[2], S.pos.x, S.pos.y) + (/^낯선 /.test(q[5]) ? 120 : 0); if (d < bd) { bd = d; t = { x: q[1], y: q[2], kind: "person", pid: q[0], want: "물어보기" }; } }
  return t;   // 물을 사람이 없으면 null: 부른 쪽이 그동안 할 일(재료 모으기)을 고른다
}
// 낮에 배울 길이 없을 때: 이 장의 뒤 단계에 쓸 재료를 미리 모은다 (예: 울타리를 기다리며 나무집 장작)
function prepAhead(cur) {
  const ch = cur.ch || 1;
  for (const s of GUIDE_STEPS) {
    if ((s.ch || 1) !== ch || s === cur || GUIDE.done.has(s.id)) continue;
    let name = s.craft, up = false;
    if (s.upgrade) { const home = myStructs().find((st) => recipes[st[1]] && recipes[st[1]].home); name = home && Object.keys(recipes).find((n) => recipes[n].upgrade_from === home[1]); up = true; }
    if (!name || !recipes[name]) continue;
    const lm = missingFor(name, up).filter(([it]) => !(recipes[it] && recipes[it].invent && !knowsRecipe(it)));
    for (const [it] of lm) { const ns = nextStepFor(it); if (ns.target || ns.craft) return Object.assign(ns, { name, miss: lm }); }
  }
  return null;
}
function groundItem(item, r = 40) {
  if (!S.pos || (GUIDE.dropped || {})[item] > Date.now()) return null; let bd = r, t = null;   // 재미 시험 32: 가방이 차서 내려놓은 돌을 곧바로 다시 줍고 또 내려놓기를 일곱 시간 → 내려놓은 것은 3분 동안 줍지 않는다
  for (const g of S.graves) { if (g[3] || !(g[7] || {})[item]) continue; const d = dist(g[1], g[2], S.pos.x, S.pos.y); if (d < bd) { bd = d; t = { x: g[1], y: g[2], kind: "grave", item }; } }
  return t;
}
function animalTarget(kinds) {
  if (!S.pos) return null; let bd = 200, t = null;
  const now = performance.now(), fl = (S.wx && S.wx.flood) || 0, mySide = S.pos.x < riverX(S.pos.y);
  const wet = (x, y) => (fl > 0.5 && (floodedAt(x, y, 3) || (x < riverX(y)) !== mySide)) || stormTreeAt(x, y);   // 재미 시험 78: 큰물엔 물가·강 건너 짐승은 빼고 고른다 (r34 122일째 물가 사슴 하나만 가리켜 "물 빠질 때까지 기다리자"로 세 시간)
  const boat = S.me && S.me.inv && (S.me.inv["뗏목"] || S.me.inv["통나무배"]), icy = S.wx && S.wx.season === "겨울" && !S.wx.thinIce;
  const far = (x, y) => (!boat && !icy && (x < riverX(y)) !== mySide) ? 1e9 : 0;   // 재미 시험: r34 166일째 봄 육포 생고기를 찾아 강 건너 짐승으로 헤엄쳐 체온 100→29, 되돌아 나왔다 또 건너기 → 언 강·배 없으면 강 건너 짐승은 노리지 않는다 (없으면 "구할 길이 없다"로 다른 일)
  for (const a of S.animals) { if (!kinds.includes(a[1]) || (S.wary && S.wary[a[0]] > now) || wet(a[2], a[3])) continue; const d = dist(a[2], a[3], S.pos.x, S.pos.y) * (a[1] === "rabbit" ? 0.7 : 1) + far(a[2], a[3]); if (d < bd) { bd = d; t = { x: a[2], y: a[3], kind: "animal", aid: a[0] }; } }   // 토끼가 잡기 쉽다
  if (!t) for (const a of S.animals) { if (!kinds.includes(a[1]) || wet(a[2], a[3])) continue; const d = dist(a[2], a[3], S.pos.x, S.pos.y) + far(a[2], a[3]); if (d < bd + 300) { bd = d - 300; t = { x: a[2], y: a[3], kind: "animal", aid: a[0] }; } }   // 가까이 없으면 놀란 짐승이라도, 더 멀리라도 찾아간다
  if (!t && kinds.includes("pheasant") && S.trailP) return { x: S.trailP[0], y: S.trailP[1], kind: "animal" };   // 꿩 우는 쪽으로
  if (!t && kinds.includes("horse")) return S.trailH ? { x: S.trailH[0], y: S.trailH[1], kind: "animal" } : null;   // 말발굽 자국을 따라
  if (!t && kinds.includes("bear")) return S.trailB ? { x: S.trailB[0], y: S.trailB[1], kind: "animal" } : null;   // 곰 발자국을 따라
  return t || (S.trail && !far(S.trail[0], S.trail[1]) ? { x: S.trail[0], y: S.trail[1], kind: "animal" } : null);   // 강 건너 발자국도 따라가지 않는다
}
function bagFull(me) { return Object.entries(me.inv).reduce((a, [k, b]) => a + (k === "조가비" ? 0 : b), 0) >= (me.cap || 30); }
// 가방이 꽉 찼을 때 내려놓을 것: 지금 만들려는 것에 드는 만큼은 남기고 가장 많이 남는 것
// 재미 시험 90: 지붕이 삭아 이엉 마른풀을 5/6까지 뜯다 가방이 차자 짐 풀기가 그 마른풀까지 창고에 넣어 다시 1/6부터 → 지붕 고칠 재료는 남긴다
function roofKeep(me) {
  const h = homeStruct(), roof = h ? ((h[5] || {})["지붕"] ?? 100) : 100;
  if (!h || me.inv["이엉"] || roof >= ((S.balance || {})["thatch.leak"] ?? 40)) return {};
  const inStore = (it) => myStructs().filter((x) => x[1] === "창고").reduce((a, x) => a + ((x[5] || {})[it] || 0), 0);   // 창고에 넉넉하면 거기서 꺼내면 된다
  const g = 6 + (me.inv["끈"] || inStore("끈") ? 0 : 3);
  return { "마른풀": roof < 20 ? g : Math.max(0, g - inStore("마른풀")), "끈": inStore("끈") ? 0 : 1 };   // run34 476~486일째: 다 삭은 지붕(2)에 창고 마른풀을 꺼냈다가 가방이 차면 그 마른풀을 도로 넣기를 열흘 → 다 삭았으면 꺼낸 것은 지닌다
}
// 안내 단계가 손에 모으는 것 (만들기 아닌 단계: 고인돌 받침돌·진흙) — 가방이 차도 내려놓거나 창고에 넣지 않는다
function stepKeep() {
  const B_ = S.balance || {};
  if (S.me && S.me.hunger < 35) return {};   // 배고플 땐 먹을 자리가 먼저 (재미 시험: r34 열여섯째 봉화대 돌 10을 지닌 채 가방이 차서 창고 먹을거리를 못 꺼내고 밤새 굶어 죽음)
  if (GUIDE.cur === "beaconbuild") return recipeNeed("봉화대");   // 바위 언덕까지 지고 갈 재료
  if (GUIDE.cur === "raise") return { "돌": B_["dolmen.stones"] ?? 6, "진흙": B_["dolmen.clay"] ?? 4 };   // 재미 시험: r34 열여섯째 돌 6개를 모으면 가방이 차서 진흙 길에 돌을 내려놓고 다시 줍기를 되풀이
  return {};
}
function bagSurplus(me) {
  const nm = GUIDE.craftName || GUIDE.learn, top = Object.assign({}, (nm && recipes[nm] && recipeNeed(nm)) || {});
  if (nm && recipes[nm] && recipes[nm].place && recipes[nm].place !== "fire") {   // 재미 시험: r34 311일째 가마(진흙10·돌6·장작2)를 짓다 창고도 가방도 꽉 차 장작을 못 들고 '더 들 수 없다' 158번 → 집 곁 창고·장작더미에 이미 있는 몫은 가방에 안 지녀도 된다
    const sup = buildSupply(nm, true); for (const k of Object.keys(top)) if (sup[k]) top[k] = Math.max(0, top[k] - sup[k]);
  }
  const need = Object.assign({}, top);   // 재미 시험 114: 배우는 중(GUIDE.learn)에도 모으는 재료는 남긴다 (끈 꼴 마른풀을 뜯자마자 내려놓기를 서쪽으로 300m)
  for (const [k, v] of Object.entries(Object.assign(roofKeep(me), stepKeep()))) need[k] = Math.max(need[k] || 0, v);
  { const tk = GUIDE.threadKeep; if (tk && Date.now() - tk.t < 15000) { need["삼 줄기"] = Math.max(need["삼 줄기"] || 0, tk.n); need["실"] = Math.max(need["실"] || 0, tk.want); } }
  for (const [it, n] of Object.entries(top)) {   // 모자란 중간 재료(예: 끈)를 만들 재료(마른풀)도 남긴다
    const r = recipes[it], short = n - (me.inv[it] || 0);
    if (r && short > 0) for (const [k, v] of Object.entries(r.need)) need[k] = (need[k] || 0) + v * short;
  }
  const used = new Set(Object.values(recipes).flatMap((r) => Object.keys(r.need || {})));   // 아무 데도 안 쓰는 것(교통카드 같은)부터 내려놓는다
  let best = null;
  for (const [it, n] of Object.entries(me.inv)) {
    if (["돌창", "돌도끼", "돌괭이", "활"].includes(it) && n > 1 && !need[it]) { const sc = n - 1 + 20; if (!best || sc > best[2]) best = [it, n - 1, sc]; continue; }   // 재미 시험 44: 돌도끼 둘·돌창 둘을 들고 가방이 차서 지을 재료를 버렸다 → 같은 연장 남는 것은 내려놓는다
    if (it === "씨앗" && !need[it] && n > 3) { const sc = n - 3; if (!best || sc > best[2]) best = [it, n - 3, sc]; continue; }   // 재미 시험 69: r34 98일째 새 사람이 씨앗 8을 지닌 채 가방이 차서(24칸) 창고 지을 가지를 둘씩 모아 남의 장작더미에 넣기를 하루 내내 → 씨앗은 셋만 남기고 내려놓는다 (마른풀로 다시 만든다)
    { const cap = { "화살": 5, "횃불": 2, "토기": 1 }[it]; if (cap && n > cap && !need[it]) { const sc = n - cap; if (!best || sc > best[2]) best = [it, n - cap, sc]; continue; } }   // 재미 시험 109: r34 열째 사람 창고 지을 돌을 주우러 가방이 꽉 찬 채(화살 8) 반나절 "더 들 수 없다" 181번 → 화살 다섯·횃불 둘·토기 하나 넘는 것은 내려놓는다
    if (["조가비", "휴대폰", "돌창", "돌도끼", "활", "횃불", "화살", "씨앗", "돌괭이", "토기", "가죽옷", "등잔", "수레", "호랑이 가죽", "곰가죽", "벼락부적", "매 장갑", "동아줄", "옥 귀걸이", "산삼"].includes(it)) continue;   // 이야깃거리·귀한 것은 버리지 않는다 (run22: 호랑이 가죽을 내려놓아 13장 이야기에서 막힘)
    const keep1 = it === "부싯돌" || it === "라이터" || it === "신호탄" || (it === "돌" && me.inv["부싯돌"] && !me.inv["돌날"] && !me.inv["돌도끼"]) || (it === "마른풀" && !me.inv["솔방울"] && !me.inv["낙엽"] && !me.inv["솔가리"]);   // 불쏘시개도 하나는 (run34 328일째: 마른풀을 다 내려놓고 "불쏘시개 챙기자"로 다시 줍기를 하루 내내 되풀이)   // 불씨는 하나는 꼭 남긴다 (run34 296일째: 하나뿐인 부싯돌을 내려놓고 굶다 쓰러짐). 빈 라이터 여럿은 버린다
    const tool = !!recipes[it] && !foods.includes(it) && !used.has(it);   // 재미 시험 32: 만들어 쓰는 도구·옷(낚싯대·새끼 신·털신)은 재료로 안 쓴다고 '쓸모없는 것'으로 먼저 버렸다 → 하나는 지닌다
    const extra = n - Math.max(need[it] || 0, keep1 || tool ? 1 : 0), score = extra + (used.has(it) || foods.includes(it) || tool ? 0 : 100) - (foods.includes(it) || it === "장작" || it === "나뭇가지" ? 50 : 0);   // 먹을 것·땔감은 맨 나중에
    if (extra > 0 && (!best || score > best[2])) best = [it, extra, score];
  }
  if (!best && me.inv["씨앗"] && !need["씨앗"]) best = ["씨앗", me.inv["씨앗"], 0];   // 그래도 없으면 씨앗(마른풀 둘로 다시 만든다)이라도
  return best;
}
// 창고에 더 넣을 칸: 기본 칸 + 깔아 둔 가마니 (가마니 자체는 칸을 안 먹는다, gamani.py)
function storeRoom(st) { const B_ = S.balance || {}, inv = st[5] || {}; return (B_["village.store_capacity"] || 100) + (B_["gamani.room"] ?? 25) * Math.min(B_["gamani.max"] ?? 3, inv["가마니"] || 0) - Object.entries(inv).reduce((a, [k, v]) => a + (k === "가마니" ? 0 : v), 0); }
// 가방이 꽉 찼을 때 짐을 둘 곳: 장작은 장작더미, 나머지는 내 창고 (지을 때 곁에서 꺼내 쓴다)
function unloadTarget(me) {
  const h = homeStruct(), sts = myStructs().filter((x) => x[1] === "창고" && storeRoom(x) > 0);   // 집에 가까운 창고가 먼저 (지을 때 꺼내 쓰게). 꽉 찬 창고 앞에서 서 있지 않게
  if (h) sts.sort((a, b) => dist(a[2], a[3], h[2], h[3]) - dist(b[2], b[3], h[2], h[3]));
  const rs = (S.balance || {})["craft.store_supply_range"] ?? 80, place = GUIDE.craftName && recipes[GUIDE.craftName] && recipes[GUIDE.craftName].place;
  const st = sts.find((x) => !(h && place && dist(x[2], x[3], h[2], h[3]) > rs)), f = nearFire(80);   // 지을 재료는 집 곁 창고에만 (먼 창고에 두면 셈에 안 들어 다시 모으게 된다)
  const wood = me.inv["장작"] ? "장작" : "나뭇가지", need = (GUIDE.craftName && recipes[GUIDE.craftName] && recipes[GUIDE.craftName].need) || {};
  const ws = GUIDE.wwShort && Date.now() - GUIDE.wwShort.t < 20000 && GUIDE.wwShort;   // 재미 시험 74: 겨울 저녁 밤새 땔 나무를 해서는 창고에 넣고 또 하러 갔다 (불 장작더미는 빈 채)
  if (ws && me.inv[wood] && (!need[wood] || wood === "장작" || (me.inv[wood] || 0) > (need[wood] || 0))) return { x: ws.x, y: ws.y, kind: "fire", want: "장작더미에 " + wood };
  if (st) return { x: st[2], y: st[3], kind: "struct", want: "넣기" };   // 창고가 먼저 (무엇이든 넣는다)
  if (f && me.inv[wood] && !need[wood]) {   // 가지 한둘 들고 장작더미를 오가기만 하면 (run34 299일째: 잡동사니 23개에 가지 하나씩, 밤새 땔감 모으다 굶음) 잡동사니부터 내려놓는다
    const junk = bagSurplus(me);
    if (junk && junk[2] > 0 && (me.inv[wood] || 0) <= 2 && S.pos) return { x: S.pos.x, y: S.pos.y, kind: "spot", want: "내려놓기" };
    return { x: f[1], y: f[2], kind: "fire", want: "장작더미에 " + wood };
  }
  // 창고가 없는데 짓는 데 쓸 가지를 장작더미에 두면 다시 모으기만 되풀이한다: 덜 쓰는 것을 내려놓자
  const sp = bagSurplus(me);
  if (sp && S.pos) return { x: S.pos.x, y: S.pos.y, kind: "spot", want: "내려놓기" };
  if (f && me.inv[wood] && !(need[wood] && place && !(h && dist(f[1], f[2], h[2], h[3]) <= ((S.balance || {})["craft.build_supply_range"] ?? 10)))) return { x: f[1], y: f[2], kind: "fire", want: "장작더미에 " + wood };   // 지을 가지를 집 곁(지을 자리)도 아닌 먼 장작더미에 두면 셈에 안 들어 또 모은다
  return null;
}
function isGorosoe(r) { return r.kind === "tree" && Math.floor(hash(r.id, 29) * 6) === 2 && Math.floor(hash(r.id, 3) * 4) !== 3 && Math.floor(hash(r.id, 7) * 5) !== 2 && Math.floor(hash(r.id, 13) * 7) !== 3; }   // 고로쇠나무 (198장, gorosoe.py is_gorosoe)
function isWasp(r) { return r.kind === "tree" && Math.floor(hash(r.id, 37) * 9) === 4 && Math.floor(hash(r.id, 3) * 4) !== 3 && Math.floor(hash(r.id, 7) * 5) !== 2 && Math.floor(hash(r.id, 13) * 7) !== 3; }   // 말벌집 나무 (204장, malbeol.py is_wasp)
function isOt(r) { return r.kind === "tree" && Math.floor(hash(r.id, 61) * 7) === 4 && Math.floor(hash(r.id, 3) * 4) !== 3 && Math.floor(hash(r.id, 7) * 5) !== 2 && Math.floor(hash(r.id, 13) * 7) !== 3; }   // 옻나무 (225장, otchil.py is_ot)
function isDarae(r) { return r.kind === "tree" && Math.floor(hash(r.id, 53) * 8) === 3 && Math.floor(hash(r.id, 3) * 4) !== 3 && Math.floor(hash(r.id, 7) * 5) !== 2 && Math.floor(hash(r.id, 13) * 7) !== 3; }   // 다래·머루 덩굴 나무 (218장, darae.py is_darae)
function waspActive(r) { return !!(S.wx && S.wx.season === "가을" && isWasp(r) && !(S.wx.waspGone || []).includes(r.id)); }
function isEunhaeng(r) { return r.kind === "tree" && Math.floor(hash(r.id, 41) * 7) === 5 && Math.floor(hash(r.id, 3) * 4) !== 3 && Math.floor(hash(r.id, 7) * 5) !== 2 && Math.floor(hash(r.id, 13) * 7) !== 3; }   // 은행나무 (207장, eunhaeng.py is_eunhaeng)
function isDoraji(r) { return r.kind === "grass" && Math.floor(hash(r.id, 47) * 6) === 2; }   // 도라지 풀숲 (211장, doraji.py is_doraji)
function dorajiOk(r) { return !!(S.wx && (S.wx.season === "여름" || S.wx.season === "가을") && isDoraji(r) && !(S.wx.dorajiGone || []).includes(r.id)); }
function isDaechu(r) { return r.kind === "tree" && Math.floor(hash(r.id, 71) * 9) === 5 && Math.floor(hash(r.id, 3) * 4) !== 3 && Math.floor(hash(r.id, 7) * 5) !== 2 && Math.floor(hash(r.id, 13) * 7) !== 3 && !isDarae(r) && !isOt(r); }   // 대추나무 (237장, daechu.py is_daechu)
function isPeach(r) { return r.kind === "tree" && Math.floor(hash(r.id, 89) * 11) === 4 && Math.floor(hash(r.id, 3) * 4) !== 3 && Math.floor(hash(r.id, 7) * 5) !== 2 && Math.floor(hash(r.id, 13) * 7) !== 3 && !isDarae(r) && !isOt(r) && !isDaechu(r); }   // 복숭아나무 (615장, boksunga.py is_peach)
function isPineTree(r) { return r.kind === "tree" && Math.floor(hash(r.id, 3) * 4) === 3; }   // 소나무 (solbang.py is_pine)
function isHds(r) { return r.kind === "tree" && Math.floor(hash(r.id, 107) * 11) === 4; }   // 하늘다람쥐 구멍 나무 (635장, haneul.py is_hds)
function isEureum(r) { return r.kind === "tree" && Math.floor(hash(r.id, 103) * 17) === 5 && Math.floor(hash(r.id, 3) * 4) !== 3 && Math.floor(hash(r.id, 7) * 5) !== 2 && Math.floor(hash(r.id, 13) * 7) !== 3 && !isDarae(r) && !isOt(r) && !isDaechu(r) && !isPeach(r) && !isGamTree(r) && !isWillow(r); }   // 으름 (627장, eureum.py is_eureum)
function isGamTree(r) { return r.kind === "tree" && Math.floor(hash(r.id, 101) * 13) === 7 && Math.floor(hash(r.id, 3) * 4) !== 3 && Math.floor(hash(r.id, 7) * 5) !== 2 && Math.floor(hash(r.id, 13) * 7) !== 3 && !isDarae(r) && !isOt(r) && !isDaechu(r) && !isPeach(r) && !isWillow(r); }   // 감나무 (625장, gamnamu.py is_gamtree)
function isDurup(r) { return r.kind === "bush" && Math.floor(hash(r.id, 97) * 7) === 5 && Math.floor(hash(r.id, 31) * 4) !== 3 && Math.floor(hash(r.id, 43) * 4) !== 1 && !isGaeam(r) && Math.floor(hash(r.id, 17) * 3) !== 1; }   // 두릅나무 (621장, durup.py is_durup)
function isGaeam(r) { return r.kind === "bush" && Math.floor(hash(r.id, 67) * 5) === 2 && Math.floor(hash(r.id, 31) * 4) !== 3 && Math.floor(hash(r.id, 43) * 4) !== 1; }   // 개암나무 덤불 (231장, gaeam.py is_gaeam)
function isGukhwa(r) { return r.kind === "bush" && Math.floor(hash(r.id, 43) * 4) === 1; }   // 들국화 덤불 (208장, gukhwa.py is_gukhwa)
function isDdalgi(r) { return r.kind === "bush" && Math.floor(hash(r.id, 31) * 4) === 3; }   // 산딸기 덤불 (199장, ddalgi.py is_ddalgi)
function isMaemiTree(r) { return r.kind === "tree" && Math.floor(hash(r.id, 19) * 3) === 0 && Math.floor(hash(r.id, 7) * 5) !== 2 && !(Math.floor(hash(r.id, 13) * 7) === 3); }   // 매미 우는 나무 (180장, maemi.py is_maemi)
// 살얼음(장대 없음)이라 건널 수 없는 강 건너편인가 (interact autoSteer 가 멈춰 세운다)
function iceSplit(x, y) { return !!(S.pos && S.wx && S.wx.thinIce && !(S.me && S.me.inv && S.me.inv["장대"]) && (x < riverX(y)) !== (S.pos.x < riverX(S.pos.y))); }
function nearFireSide(r, lit) {   // 살얼음 건너편 불은 빼고
  if (!S.pos) return null; let best = null, bd = r;
  for (const f of S.fires) { if ((lit !== undefined && !!f[4] !== lit) || iceSplit(f[1], f[2])) continue; const d = dist(f[1], f[2], S.pos.x, S.pos.y); if (d < bd) { bd = d; best = f; } }
  return best;
}
function nearFire(r, lit) {
  if (!S.pos) return null; let best = null, bd = r;
  for (const f of S.fires) { if (lit !== undefined && !!f[4] !== lit) continue; const d = dist(f[1], f[2], S.pos.x, S.pos.y); if (d < bd) { bd = d; best = f; } }
  return best;
}
// 꺼진 불을 다시 붙이러 갈 곳: 불 자리에 탈 것이 없고 가방에도 땔감이 없으면 장작더미·창고·나무에서 땔감부터
function canLight(me) { return me.torch > 0 || me.lighter > 0 || !!me.inv["성냥"] || ((!!me.inv["마른풀"] || !!me.inv["솔방울"] || !!me.inv["낙엽"] || !!me.inv["솔가리"] || !!me.inv["자작나무 껍질"]) && (!!me.inv["활비비"] || (!!me.inv["부싯돌"] && !!(me.inv["돌날"] || me.inv["돌"] || me.inv["돌도끼"])))); }
// 재미 시험 82: 해 질 녘 불가·집 안에서 고른 코앞 일(덤불 열매·나무)이 밖에 나서면 "불가로 돌아가자"에 밀려 둘 사이를 오갔다
// → 불빛 안에서 고른 30m 안 일은 20초 동안 밖에서도 이어 간다 (밤이 되면 그만)
function duskTripNote(m, html) {
  const me = S.me, t = GUIDE.target;
  if (!me || !S.pos || !html || !t || m.night || (m.dark || 0) >= 0.6) return;
  if (!["fire", "shelter", "wreck", "fence", "group"].includes(me.safe)) return;
  const d = dist(t.x, t.y, S.pos.x, S.pos.y);
  if (d > 3 && d < 30 && !t.strict && t.kind !== "fire" && t.kind !== "spot" && !/불가로|불빛|지붕 밑|집 안/.test(html)) GUIDE.duskTrip = { tg: Object.assign({}, t), html, t: Date.now() };
}
// 재미 시험 83: r34 144일째 가방이 꽉 찬 채 창고에서 호랑이 가죽을 꺼내려다 "더 들 수 없다"만 20번 → 창고 꺼내기 길에서 가방이 차 있으면 남는 것부터 넣는다
// 재미 시험 85: r34 146일째 밤, 종 단계가 "밤엔 못 간다"며 대상을 비우자 집 안에서 E 가 팔씨름·토끼 살금살금을 눌러 집 밖으로 나가 호랑이에게 → 밤에 지붕 밑·불가인데 할 일이 없으면 그 자리 잠
function nightIdle(m, html) {
  const me = S.me; if (!me || !S.pos || GUIDE.target || GUIDE.craft || (html && /행동 단추|만들기\(C\)|만들기 C/.test(html))) return;   // 재미 시험 87: "열매 먹기 (행동 단추)"를 잠 대상으로 덮어 열매 셋을 든 채 굶었다
  if (!(m.night || (m.dark || 0) > 0.6)) return;
  if (!["shelter", "wreck", "fire", "fence"].includes(me.safe)) {   // 재미 시험 123: r34 214일째 밤 "종이 불빛 밖이라 못 간다"에 대상이 없어 내 집 5m 앞 꺼진 불 곁(밖)에 두 시간 서 있다가 호랑이에 죽음 → 곁의 집·타는 불로 들어간다
    const h = homeStruct(), f = nearFire(25, true), dh = h ? dist(h[2], h[3], S.pos.x, S.pos.y) : 1e9, df = f ? dist(f[1], f[2], S.pos.x, S.pos.y) : 1e9;
    if (dh <= 25 && dh <= df) GUIDE.target = { x: h[2], y: h[3], kind: "struct", strict: true };
    else if (df <= 25) GUIDE.target = { x: f[1], y: f[2], kind: "fire", strict: true };
    return;
  }
  if (me.safe === "fence") { const h = homeStruct(); if (h && dist(h[2], h[3], S.pos.x, S.pos.y) <= 20) { GUIDE.target = { x: h[2], y: h[3], kind: "struct", want: sleepWant(), strict: true }; return; } }   // 재미 시험 131: 울타리 안 한데서 자다 체온 66→35 (나무집이 4m 곁) → 곁에 내 집이 있으면 집 안에서
  GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: sleepWant(), strict: true };
}
function grainPlan(me, why) {   // 곡식(조)이 없을 때: 밭을 돌보거나 씨앗부터 (재미 시험: r34 322일째 19장 "찧을 곡식이 없다. 밭과 논에서 거두자"로 대상 없이 반나절 — 꽉 찬 가방으로 열매 따기만 48번)
  const fs = myStructs().filter((st) => st[1] === "밭"), f = fs.find((st) => fieldCrop(st[5] || {})), ef = !f && fs.find((st) => !fieldCrop(st[5] || {}));
  if (f) { if (((f[5] || {})["자람"] || 0) >= 100) return { target: { x: f[2], y: f[3], kind: "struct" }, how: `${why} 곡식이 여물었다. 밭에서 거두자` }; const fc = farmCare(f, me); return { target: fc.target, how: `${why} 조가 자라는 중 · ${fc.how}` }; }
  if (ef && S.wx && S.wx.season === "겨울") return { target: null, how: `${why} 곡식이 없다. 봄에 밭에 씨앗을 뿌리자. 그동안 다른 일을 하자` };
  if (ef && me.inv["씨앗"]) return { target: { x: ef[2], y: ef[3], kind: "struct", want: "씨" }, how: `${why} 곡식이 없다. 빈 밭에 씨앗부터 뿌리자` };
  if (ef) { const c = canCraft("씨앗") ? "씨앗" : null, ns = c ? {} : nextStepFor("마른풀") || {}; return { target: ns.target || null, craft: c, how: `${why} 곡식이 없다. 빈 밭에 뿌릴 씨앗부터 (마른풀 둘)` }; }
  return { target: null, how: `${why} 곡식(조·쌀)이 없다. 밭을 일구거나 이웃에게 얻자. 그동안 다른 일을 하자` };
}
function fetchRoom() {
  const t = GUIDE.target;
  if (t && t.kind === "struct" && /꺼내|^삼베$|건지기|거두기/.test(t.want || "") && S.me && bagFull(S.me)) {   // 베틀 삼베 끊어 내기·그물 건지기·벼 거두기도 (재미 시험: r34 319일째 꽉 찬 가방으로 베틀 앞 "가방이 꽉 찼다" 428번, 8시간)   // 재미 시험 121: r34 213일째 종 곁 불 피울 "나뭇가지 꺼내"를 꽉 찬 가방으로 "가방이 꽉 찼다" 189번 — 창고에 넣으면 방금 꺼낸 불쏘시개까지 넣어 마른풀 꺼내기와 번갈아 돌았다 → 남는 짐을 내려놓고 꺼낸다
    const sp = bagSurplus(S.me);
    GUIDE.target = sp && S.pos ? { x: S.pos.x, y: S.pos.y, kind: "spot", want: "내려놓기" } : unloadTarget(S.me) || t;
  }
  else if (t && t.kind === "struct" && t.want === "만들 재료" && S.me && bagFull(S.me)) GUIDE.target = unloadTarget(S.me) || t;   // 창고도 꽉 찼으면 장작더미·내려놓기로
  else if (t && S.me && bagFull(S.me) && (t.kind === "grave" || (t.kind !== "shell" && t.kind !== "bush" && Object.values(ITEM_RES).includes(t.kind)))) GUIDE.target = unloadTarget(S.me) || t;   // 재미 시험: r34 180일째 꽉 찬 가방으로 떨어진 가지 줍기(종 곁 불 피울 감)에 "더 들 수 없다" 42번 → 어느 갈래든 줍기 대상이면 짐부터
}
function duskTripKeep(m) {
  const k = GUIDE.duskTrip; if (!k || !S.pos || m.night || (m.dark || 0) >= 0.6 || Date.now() - k.t > 20000) return null;
  const r = k.tg.id != null && S.res.get(k.tg.id);
  if ((k.tg.id != null && k.tg.kind !== "struct" && k.tg.kind !== "animal" && (!r || r.amt < 1)) || dist(k.tg.x, k.tg.y, S.pos.x, S.pos.y) > 32 || bagFull(S.me)) { GUIDE.duskTrip = null; return null; }
  GUIDE.target = Object.assign({}, k.tg); return k.html;
}
// 재미 시험 81: 어스름에 "꺼진 불 다시 붙이자"(30m 불)와 "코앞 열차 칸으로"가 번갈아 떠 둘 사이를 여덟 번 오갔다 → 열차 칸으로 나섰으면 20초는 곧장
function wreckKeep() { return !!(GUIDE.wreckT && Date.now() - GUIDE.wreckT < 20000 && S.wreck && S.pos && dist(S.wreck[0], S.wreck[1], S.pos.x, S.pos.y) < 40); }
function fireTarget(u, me) {
  const at = { x: u[1], y: u[2], kind: "fire" };
  if (!u[4] && (u[3] || 0) > 0 && !canLight(me)) {   // 땔감은 있는데 불붙일 것이 없다: 창고에서 부싯돌·마른풀·돌을 챙긴다
    const lack = !me.inv["부싯돌"] && !me.inv["활비비"] ? "부싯돌" : !me.inv["마른풀"] && !me.inv["솔방울"] && !me.inv["솔가리"] && !me.inv["낙엽"] ? "마른풀" : "돌";
    const st = myStructs().find((x) => x[1] === "창고" && (x[5] || {})[lack]);
    if (st) { GUIDE.fetch = [lack, lack === "마른풀" ? 2 : 1]; return { x: st[2], y: st[3], kind: "struct", want: "만들 재료" }; }
    const r = nearestRes(ITEM_RES[lack], 1, 200), pn = lack === "마른풀" && sgPine(200);   // 불쏘시개는 소나무 밑 솔가리가 더 가까우면 그것 (296장, 겨울엔 풀이 눈에 묻힌다)
    if (pn && (!r || dist(pn.x, pn.y, S.pos.x, S.pos.y) < dist(r.x, r.y, S.pos.x, S.pos.y) + (S.wx && S.wx.season === "겨울" ? 40 : 0))) return pn;
    if (r) return r;
  }
  if ((u[3] || 0) > 0 || ["나뭇가지", "장작", "솔방울", "숯", "석탄", "연탄"].some((k) => me.inv[k])) return at;   // 가방의 솔방울·숯도 땔감 (run34 304일째 새벽: 솔방울을 들고 꺼진 불가에서 두 시간 떨다 어둠 속 나무로 나서 호랑이)
  if (pileCount(u) > 0) return Object.assign(at, { want: "가져오기" });
  const st = myStructs().find((x) => x[1] === "창고" && ((x[5] || {})["장작"] || (x[5] || {})["나뭇가지"]));
  if (st) return { x: st[2], y: st[3], kind: "struct", want: bagFull(me) ? "넣기" : ((st[5] || {})["장작"] ? "장작" : "나뭇가지") + " 꺼내" };   // 가방이 꽉 찼으면 먼저 덜고 꺼낸다
  return nearestRes("tree", 1, 200) || at;
}
function pileCount(f) { return Object.values(f[5] || {}).reduce((a, b) => a + b, 0); }

const GUIDE = { done: new Set(), cur: null, key: "", target: null, dreamt: false, defer: new Set() };
function guideLoad() {
  if (!S.me) return;
  const k = "seonsa.guide." + S.me.id;
  if (GUIDE.key === k) return;
  GUIDE.key = k; GUIDE.done = new Set();
  try { (JSON.parse(localStorage.getItem(k) || "[]")).forEach((id) => GUIDE.done.add(id)); } catch (e) { /* 저장소를 못 쓰면 처음부터 */ }
}
function guideSave() { try { localStorage.setItem(GUIDE.key, JSON.stringify([...GUIDE.done])); } catch (e) { /* 무시 */ } }

// 매번 HUD 갱신 때 부른다. 진행 중이면 안내판 HTML 을, 끝났으면 null 을 돌려준다.
// 재미 시험 59: 배 0에 체력이 빠지는 밤, 호랑이 기척이 없으면 25m 안 덤불·내 창고 먹을거리·이웃까지는 나선다 (r34 72일째 여름밤 움막에서 굶어 죽음)
function hnTrip(me) {
  if (!(me.hunger < 1 && me.hp < 70) || !S.pos || tigerLurkDark(me)) return false;
  if (nearestRes("bush", 1, 25)) return true;
  if (myStructs().some((st) => st[1] === "창고" && dist(st[2], st[3], S.pos.x, S.pos.y) < 25 && Object.keys(st[5] || {}).some((k) => foods.includes(k)))) return true;
  return curPeople().some((q) => q[0] !== me.id && !(q[4] & 2) && !(me.hsToday || []).includes(q[0]) && dist(q[1], q[2], S.pos.x, S.pos.y) < 25);
}
function guideUpdate(m) {
  const me = m.me; guideLoad(); S.clockDay = m.dayNo; GUIDE.fetch = null; GUIDE.darkNow = m.night ? 1 : 0;   // 폭우 먹구름 어둠은 빼고 밤만 (interact 불어난 강 멈춤)
  if (me && me.inv) { const rn = foods.reduce((a, k) => a + (["콩", "조", "생고기", "씨앗"].includes(k) ? 0 : (me.inv[k] || 0)), 0); GUIDE.eveKeep = !!(((m.dark || 0) > 0.25 || (m.tod || 0) > 1650 || m.night) && !(me.hunger >= 75 && rn >= 2)); }   // 재미 시험 80: 아래 배고픔 대목까지 못 가고 끝나는 차례엔 eveKeep 이 낮 값 그대로라, 저녁 밤참을 창고에 도로 넣었다
  let changed = false;
  for (let i = 0; i < GUIDE_STEPS.length; i++) {
    const st = GUIDE_STEPS[i]; if (GUIDE.done.has(st.id)) continue;
    let ok = st.done ? st.done(me) : false;
    if (!ok && st.item) ok = (me.inv[st.item] || 0) >= st.n;
    // 뒤 단계가 이미 이뤄졌으면 앞 재료 모으기도 끝난 셈 (예: 누가 불을 피워 뒀다)
    if (!ok && st.item && !st.done && (st.ch || 1) < 4 && GUIDE_STEPS.slice(i + 1).some((s2) => (s2.ch || 1) < 4 && s2.done && !s2.item && s2.done(me))) ok = true;   // 넷째 장부터는 하나하나
    if (ok) { GUIDE.done.add(st.id); changed = true; if (S.playing && GUIDE.cur === st.id) guideCheer(st); }
  }
  if (changed) guideSave();
  // 만드는 법을 밤에 꿈으로 배워야 하는데 낮에 할 일이 없으면, 그 단계는 밤까지 미뤄 두고 다음 일을 먼저 한다 (한나절 멍하니 기다리지 않게)
  const daytime = (m.dark || 0) <= 0.45;
  if (!daytime) GUIDE.defer.clear();
  if ((m.dark || 0) > 0.15) GUIDE.defer.delete("tale");   // 해 질 녘엔 이야기할 불가로 미리
  // 철이 맞아야 하는 단계(언 강 낚시는 겨울, 배 띄우기는 강이 녹았을 때)는 철이 올 때까지 미뤄 두고 뒤 단계를 먼저 (몇 날을 멍하니 기다리지 않게)
  const inSeason = (s) => (!s.season || !S.wx || s.season.includes(S.wx.season)) && (!s.grow || !S.wx || S.wx.season !== "겨울") && (!s.when || s.when());   // 재미 시험 26: 언 밭 앞 "봄을 기다리자"는 겨울 동안 빼고 다른 일   // when: 그날만 (설날 등)
  // 기다리기만 하는 단계(봄 맞이)는 겨울 채비가 다 됐으면 낮엔 뒤 장 일을 먼저 한다 (밤엔 다시 불가로)
  let prepReady = null; const waitOk = (s) => !(s.wait && daytime && (prepReady ??= !!springPrep(me).ready));
  // 밤에만 되는 단계(꿈꾸기 등)는 해가 한참 남았으면 뒤 단계(집 짓기 등)를 먼저: 새로 온 사람이 한낮에 불가에서 해 지기만 기다리지 않게
  const lateDay = daytime && !m.night && m.dusk != null && m.dusk > ((S.balance || {})["guide.night_defer"] ?? 240);
  const nightLater = (s) => s.night && lateDay && GUIDE_STEPS.some((s2) => s2 !== s && !GUIDE.done.has(s2.id) && !s2.night && !s2.late && !s2.event && (s2.ch || 1) <= (s.ch || 1) + 1 && GUIDE_STEPS.indexOf(s2) > GUIDE_STEPS.indexOf(s) && inSeason(s2));
  // 재미 시험 12: 싹·콩이 자라기를 기다리는 동안 할 일이 없어 마른풀만 뜯고 잠자리 날씨 읽기를 29번 눌렀다 → 토끼가 밭 곁에 없으면 다음 일(물 긷기·콩 찾기·육포)을 먼저
  const rabbitNearField = () => myStructs().some((st) => st[1] === "밭" && ((st[5] || {})["두더지"] || (S.animals || []).some((a) => a[1] === "rabbit" && dist(a[2], a[3], st[2], st[3]) < 30)));   // 두더지 든 밭도 지키러
  const gw = GUIDE_STEPS.find((s) => s.grow && !GUIDE.done.has(s.id) && inSeason(s)), gwi = gw ? GUIDE_STEPS.indexOf(gw) : -1;
  const fieldsWaiting = () => { const fs = myStructs().filter((st) => st[1] === "밭" && fieldCrop(st[5] || {})); return fs.length > 0 && fs.every((st) => { const fd = st[5] || {}; return (fd["자람"] || 0) < 100 && fieldWater(fd) >= 25; }); };   // 심은 밭이 다 덜 자랐고 목마르지 않다: 정말 기다릴 때만 (빈 밭은 다음 장 콩 심기 몫)
  // 재미 시험 22: 조가 자라는 동안 콩도 자라고 콩조밥은 둘 다 거둬야 지을 수 있어 또 기다렸다 → 덜 자란 밭에 매인 일(거두기와 그 장의 뒷일)은 모두 미루고, 여덟 장 앞까지의 다른 일(육포·뼈·낚싯대·강아지·잔치)을 먼저
  const growTied = new Set(); { const seen = new Set(); for (const s of GUIDE_STEPS) { if (GUIDE.done.has(s.id)) continue; const c = s.ch || 1; if (s.grow) seen.add(c); if (s.grow || seen.has(c)) growTied.add(s.id); } }
  const gwDefer = gw && daytime && !rabbitNearField() && fieldsWaiting() && GUIDE_STEPS.some((s2) => !GUIDE.done.has(s2.id) && !growTied.has(s2.id) && !s2.night && !s2.late && !s2.event && !s2.wait && (s2.ch || 1) > (gw.ch || 1) && (s2.ch || 1) <= (gw.ch || 1) + 8 && inSeason(s2));
  const growLater = (s) => (gwDefer && (s.ch || 1) >= (gw.ch || 1) && growTied.has(s.id)) || (s.crop && S.wx && S.wx.season === "겨울" && (growTied.has(s.id) || (s.craft && recipes[s.craft] && Object.entries(recipeNeed(s.craft)).some(([k, n]) => (me.inv[k] || 0) + storeCount([k]) < n))));   // 거둔 곡식이 없으면 겨울엔 봄까지   // crop: 거둔 곡식으로 짓는 일. 겨울엔 밭이 얼어 봄까지 뒤로   // 그 장의 남은 일(거두기·죽 쑤기)도 함께 뒤로
  const trapNow = !GUIDE.done.has("slay") && trappedTiger() && (me.inv["돌창"] || (me.inv["활"] && me.inv["화살"])) ? GUIDE_STEPS.find((s) => s.id === "slay") : null;   // 재미 시험 28: 내 함정에 호랑이가 빠졌는데 안내는 봄 맞이(10장)라 그대로 잠들어 놓쳤다 → 무슨 단계든 잡으러
  const cur = trapNow || GUIDE_STEPS.find((s) => !GUIDE.done.has(s.id) && inSeason(s) && !(daytime && (GUIDE.defer.has(s.id) || (GUIDE.waitDefer || {})[s.id] > Date.now())) && waitOk(s) && !nightLater(s) && !growLater(s)) || GUIDE_STEPS.find((s) => !GUIDE.done.has(s.id) && !s.event && inSeason(s)) || GUIDE_STEPS.find((s) => !GUIDE.done.has(s.id) && !s.event);   // event: 일이 생겼을 때(when)만 (길 잃은 아이·외로움·나그네)
  GUIDE.cur = cur ? cur.id : null;
  if (GUIDE.target && !GUIDE.wading) GUIDE.lastGoal = GUIDE.target;   // 물에 들어가기 전 가던 곳 (젖으면 그쪽 물가로 나간다)
  GUIDE.wading = false;
  GUIDE.target = null; GUIDE.craft = null; GUIDE.craftName = null; GUIDE.learn = null;
  if (me.act && me.act[0] === "sleep") {
    if ((me.warmth < 15 || (me.warmth < 32 && me.safe === "shelter" && !(S.wx && S.wx.season === "여름") && lightMissing(me).length && !nearFire(40, true))) && me.safe !== "fire" && performance.now() - (GUIDE.wokeAt || 0) > 20000) { GUIDE.wokeAt = performance.now(); send({ t: "sleep", on: false }); }   // 자다가 얼어 죽지 않게 깨운다 (불을 찾아 녹이자)
    setCraftHint(null); return null;
  }
  const inRiver = S.pos && !(S.wx && S.wx.season === "겨울") && (me.inRiver || Math.abs(S.pos.x - riverX(S.pos.y)) < riverW(S.pos.y) / 2) && me.warmth < 50;   // 서버가 물속이라 하면 물속 (run34 116일째: 눈짐작 강폭이 좁아 물가와 부싯돌 사이를 오가다 얼어 죽음)   // 겨울엔 언 강 위라 젖지 않는다   // 물에 젖어 몸이 식는다
  const lg = GUIDE.lastGoal, quickWet = inRiver && me.warmth >= 25 && lg && lg.kind === "struct" && dist(lg.x, lg.y, S.pos.x, S.pos.y) <= 3.4 && !floodedAt(S.pos.x, S.pos.y, 2);   // 재미 시험: r34 314일째 강 속 그물 곁(2m)에 닿자마자 체온 49 → "물에서 나오자"(8m)↔"건지자"를 55번 오가 체온 30까지. 손닿는 곳의 짧은 일(건지기)은 마저 한다
  if (S.pos && (floodedAt(S.pos.x, S.pos.y, ["shelter", "fire", "wreck"].includes(me.safe) ? 0.3 : 2) || (inRiver && !quickWet))) {   // 지붕·불 밑이면 물이 정말 닿을 때만 (run34 81일째: 물이 안 닿는 흙집에서 뛰쳐나가 호랑이)   // 강물이 불었다: 무엇보다 먼저 물가에서 벗어난다
    const g = GUIDE.lastGoal, f = (S.wx && S.wx.flood) || 0;
    let side = S.pos.x < riverX(S.pos.y) ? -1 : 1;
    if (!f && g && Math.abs(g.x - riverX(g.y)) > riverW(g.y) / 2) side = g.x < riverX(g.y) ? -1 : 1;   // 건너던 길이면 가던 쪽 물가로 (되돌아 나오면 다시 건너다 얼어 죽는다)
    GUIDE.wading = true;
    GUIDE.target = { x: riverX(S.pos.y) + side * (riverW(S.pos.y) / 2 + f + 8), y: S.pos.y, kind: "spot", strict: true }; setCraftHint(null);
    if (f > 0.3 && (m.night || (m.dark || 0) > 0.5)) { const dry = dryRefuge(80); if (dry) GUIDE.target = dry; }   // 밤 큰물: 물 밖 어둠이 아니라 물 안 든 불가·집·열차로 (run34 81일째: 물 찬 집과 물가를 오가다 호랑이)
    return `<div class="gt" title="${inRiver && !floodedAt(S.pos.x, S.pos.y, 2) ? "몸이 젖어 식는다. 물에서 나오자" : "강물이 불었다! 물가에서 멀리 떨어지자"}">${iconImg("__walk", "gic")}</div>`;
  }
  // 해 지기 전에 돌아갈 길: 멀리 사냥·채집 나갔으면 걸어서 돌아갈 시간을 남기고 불가로 (해 진 뒤 길에서 호랑이를 만나지 않게)
  const backTo = S.pos && (myStructs().find((st) => recipes[st[1]] && recipes[st[1]].home) || null), backF = S.pos && nearFire(3000, true);
  const coldTent = backTo && backF && S.wx && S.wx.season === "겨울" && ((recipes[backTo[1]].home || {}).tier || 1) < 2 && dist(backF[1], backF[2], backTo[2], backTo[3]) >= 12 && (dist(backF[1], backF[2], backTo[2], backTo[3]) < 90 || (S.pos && dist(backF[1], backF[2], S.pos.x, S.pos.y) < 10));   // 이미 불가에 있으면 먼 천막으로 돌아가지 않는다 (run34 328일째: 불가에서 98m 천막으로 가 자다 체온 9, 밤길에 호랑이)   // 겨울 불 없는 풀 천막은 밤새 얼어붙는다: 해 지기 전에 불가로 (run34 65일째: 천막서 얼어 깨 밤길에 호랑이)
  const backD = S.pos ? Math.min(backTo ? dist(backTo[2], backTo[3], S.pos.x, S.pos.y) : 1e9, backF ? dist(backF[1], backF[2], S.pos.x, S.pos.y) : 1e9) : 0;
  let duskSoon = !m.night && m.dusk != null && backD < 1e8 && backD > 12 && backD / 2.5 + 150 > m.dusk;
  if (duskSoon) GUIDE.duskDay = m.dayNo; else if (!m.night && GUIDE.duskDay === m.dayNo && backD > 4) duskSoon = true;   // 한 번 돌아가기 시작하면 해 질 때까지 (가까워졌다고 다시 사냥하러 나가지 않게)
  const ilsikNow = !!(S.wx && S.wx.ilsik > 0.05);   // 일식: 어둠이 얕은 처음·끝에도 깬 호랑이가 돌아다닌다 (run34 28일째 한낮: 일식 끝물에 잔칫상 놓으러 나섰다 호랑이)
  if (ilsikNow) GUIDE.ilsikUntil = Date.now() + 60000;
  const ilsikTail = !ilsikNow && GUIDE.ilsikUntil > Date.now() && S.pos && (S.tigers || []).some((t) => t[4] !== "trapped" && t[4] !== "flee" && dist(t[1], t[2], S.pos.x, S.pos.y) < 60);
  const nightish = m.night || (m.dark || 0) > 0.6 || duskSoon || ilsikNow || ilsikTail;   // 해질녘 어스름부터는 불이 먼저
  const litFire = nightish && (nearFire(200, true) || nearFire(3000, true));   // 멀어도 타는 불이 있으면 그리로
  if (S.pos && me.inv["엽총"] && me.inv["탄약"] && !(me.gunWait > 0)) {   // 442장: 호랑이가 다가오면 엽총부터
    const gr = (S.balance || {})["gun.range"] ?? 25;
    const tg = (S.tigers || []).find((t) => t[4] !== "flee" && dist(t[1], t[2], S.pos.x, S.pos.y) < gr * 0.9);
    if (tg) { setCraftHint(null); GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "엽총", strict: true }; return `<div class="gt" title="호랑이가 다가온다! 엽총으로 쏘자">${iconImg("엽총", "gic")}</div>`; }
  }
  if (S.pos && me.inv["폭죽"]) {   // 316장: 호랑이가 다가오면 폭죽부터 (불·횃불·라이터가 있을 때)
    const hr = (S.balance || {})["hy.r"] ?? 45, lit = (me.torch || 0) > 0 || (me.lighter || 0) > 0 || S.fires.some((f) => f[4] && dist(f[1], f[2], S.pos.x, S.pos.y) < 3);
    const tg = lit && (S.tigers || []).find((t) => t[4] !== "trapped" && t[4] !== "flee" && dist(t[1], t[2], S.pos.x, S.pos.y) < Math.min(30, hr * 0.7));
    if (tg) { setCraftHint(null); GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "폭죽", strict: true }; return `<div class="gt" title="호랑이가 다가온다! 폭죽을 터뜨려 쫓자">${iconImg("폭죽", "gic")}</div>`; }
  }
  // 밤: 할 일보다 살아남기가 먼저. 타는 불이 있으면 그리로 (없으면 불 피우기 단계를 그대로 안내)
  const trapHunt = cur && (cur.ch || 1) === 13 && cur.id !== "trappit" && cur.id !== "tale" && trappedTiger() && (me.inv["돌창"] || (me.inv["활"] && me.inv["화살"]));   // 구덩이에 빠진 호랑이는 밤이라도 잡으러 간다
  const duskPantry = S.pos && !m.night && (m.dark || 0) < 0.8 && me.hunger < 60 && backTo && !foods.some((k) => !["콩", "조", "생고기", "씨앗"].includes(k) && me.inv[k]) && myStructs().some((st) => st[1] === "창고" && dist(st[2], st[3], backTo[2], backTo[3]) < 15 && dist(st[2], st[3], S.pos.x, S.pos.y) < 20 && foods.some((k) => !["콩", "조", "생고기", "씨앗"].includes(k) && (st[5] || {})[k]));   // 해 질 녘 집 곁 창고에서 밤 먹을 것 챙기기는 불가로 돌아가기보다 먼저 (run34: 둘 사이를 오가다 해가 졌다)
  if (S.pos && (me.bone || 0) > 0 && !me.boneSplinted && !(me.act && me.act[0] === "sleep")) {   // 426장: 뼈가 부러졌으면 그 자리에서 부목부터 (절뚝이며 오가면 호랑이를 못 피한다)
    if (me.inv["부목"]) { setCraftHint(null); GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "부목", strict: true }; return `<div class="gt" title="뼈가 부러졌다. 부목을 대자">${iconImg("부목", "gic")}</div>`; }
    if (canCraft("부목")) { GUIDE.craft = "부목"; setCraftHint("부목"); return `<div class="gt" title="뼈가 부러졌다. 곧은 가지 둘과 끈으로 부목을 만들어 대자">${iconImg("부목", "gic")}</div>`; }
  }
  if (S.pos && me.inv["칫솔"] && ((me.ache || 0) > 0 ? (me.teeth || 0) > 5 || (me.inv["소금"] && !GUIDE.acheSalted) : (me.teeth || 0) >= 50) && !(me.act && me.act[0] === "sleep")) {   // 423장: 이에 낀 단것은 그 자리에서 닦는다 (치통이면 먹어도 배가 덜 찬다)
    if ((me.ache || 0) > 0 && me.inv["소금"]) GUIDE.acheSalted = true; else if (!(me.ache > 0)) GUIDE.acheSalted = false;
    setCraftHint(null); GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "이 닦기", strict: true };
    return `<div class="gt" title="${(me.ache || 0) > 0 ? "이가 욱신거린다. 칫솔로 닦자" : "이에 단것이 끼었다. 치통이 오기 전에 칫솔로 닦자"}${me.inv["소금"] ? " (소금을 찍어)" : ""}">${iconImg("칫솔", "gic")}</div>`;
  }
  {   // 가방에 바로 먹을 것이 있으면 무엇보다 먼저 먹는다: 제자리에서 먹으니 밤에도 위험하지 않다 (run34 306일째: 배 13·체력 27로 열매 2개를 든 채 불가와 나무를 오갔다)
    const hlE = me.hp < 50 ? 45 : 30, bite = me.hunger < hlE && !(me.act && me.act[0] === "sleep") && foods.find((it) => !["생고기", "콩", "조", "씨앗"].includes(it) && !riskyBite(it, me) && me.inv[it]);
    if (bite) { setCraftHint(null); return `<div class="gt" title="${esc(`배가 고프다. ${bite} 먹기 (행동 단추)`)}">${iconImg("__eat", "gic")}${iconImg(bite, "gic")}</div>`; }
  }
  // 재미 시험 77: 밤 안내(불빛·울타리 안에서 자기)가 폭우 나무 피하기보다 먼저라, 울타리 안 나무 2m 곁에서 자다 벼락 두 번에 죽었다 → 밤 폭우엔 나무 곁 한데서 자지 않는다
  if (S.pos && S.wx && S.wx.w === "storm" && me.safe !== "shelter" && (m.night || (m.dark || 0) > 0.45)) {
    const R = ((S.balance || {})["bolt.splash"] ?? 3.5) + 1.5, bx = S.pos.x / 20 | 0, by = S.pos.y / 20 | 0; let tN = null;
    for (let i = bx - 1; i <= bx + 1; i++) for (let j = by - 1; j <= by + 1; j++) for (const r of S.buckets.get(i + "," + j) || []) if (r.kind === "tree" && dist(r.x, r.y, S.pos.x, S.pos.y) < R) tN = r;
    if (tN) {
      const h = homeStruct(); setCraftHint(null);
      if (h && dist(h[2], h[3], S.pos.x, S.pos.y) < 40) GUIDE.target = { x: h[2], y: h[3], kind: "struct", want: sleepWant(), strict: true };
      else { const d = Math.max(dist(tN.x, tN.y, S.pos.x, S.pos.y), 0.3); GUIDE.target = { x: tN.x + (S.pos.x - tN.x) / d * (R + 2), y: tN.y + (S.pos.y - tN.y) / d * (R + 2), kind: "spot", strict: true }; }
      return `<div class="gt" title="천둥이 운다! 큰 나무 곁에서 자면 벼락 맞는다. ${h && dist(h[2], h[3], S.pos.x, S.pos.y) < 40 ? "집 안으로" : "나무에서 떨어지자"}">${iconImg("__moon", "gic")}</div>`;
    }
  }
  // 재미 시험 74: r34 112일째 한파 저녁 "집 곁 불을 지피자"(꺼진 불로)와 "밤새 땔 나무부터"(30m 나무로)를 다섯 번 오갔다. 불을 붙이고 나무하러 가면 그새 꺼지고, 그러면 다시 불러들였다
  //   → 땔감이 모자라면 꺼진 불도 집 불로 쳐서 나무부터 다 하고(해 지기 200초 전까지), 그다음에 붙인다
  const winterWoodShort = (m, me, room = true) => {   // room=false: 가방이 꽉 찼어도 셈 (불 붙이기를 미루고 짐 풀기(장작더미로)에 맡긴다)
    const hh = homeStruct(); if (!hh || !S.pos || !S.wx || S.wx.season !== "겨울" || m.night || (m.dark || 0) > 0.2 || m.dusk == null || m.dusk >= 600 || (cur && cur.night) || (room && bagFull(me))) return null;
    const near = S.fires.filter((f) => dist(f[1], f[2], hh[2], hh[3]) < 30).sort((a, b) => (b[4] ? 1 : 0) - (a[4] ? 1 : 0) || dist(a[1], a[2], hh[2], hh[3]) - dist(b[1], b[2], hh[2], hh[3])), hf = near[0];
    if (!hf || (!hf[4] && m.dusk < 200)) return null;
    const hfp = hf[5] || {};
    const short = hf[3] + (hfp["장작"] || 0) * 240 + (hfp["나뭇가지"] || 0) * 60 + (me.inv["장작"] || 0) * 240 + (me.inv["나뭇가지"] || 0) * 60 < (S.wx.hanpa ? 3000 : 1500);
    if (short) GUIDE.wwShort = { x: hf[1], y: hf[2], t: Date.now() };   // 짐 풀기가 땔감을 창고 말고 이 불 장작더미로
    return short ? hf : null;
  };
  {   // 겨울밤 채비: 해 지기 전에 집 곁에 불을 마련한다 (run34 205일째: 부싯돌도 불 자리도 없이 움막 안에서 밤새 얼어 죽음)
    const wintry = S.wx && (S.wx.season === "겨울" || (S.wx.season === "가을" && m.dayNo % 24 === 12));   // 가을 마지막 날 밤은 겨울로 넘어간다
    const wh = wintry && S.pos && cur && !cur.night && !m.night && (m.dark || 0) < 0.6 && m.dusk != null && m.dusk < 500 && myStructs().find((st) => recipes[st[1]] && recipes[st[1]].home);
    if (wh && me.warmth >= 30 && dist(wh[2], wh[3], S.pos.x, S.pos.y) < 80 && !S.fires.some((f) => f[4] && f[3] > 0 && dist(f[1], f[2], wh[2], wh[3]) < 14) && (!nearFire(12, true) || GUIDE.eveFireOn > Date.now()) && !(me.hunger < 30)) {   // 재미 시험 53: 재료(마을 불가 무덤 가지)를 주우러 불가 12m 에 들면 이 안내가 꺼지고 다른 일로 떠나면 다시 켜져 저녁마다 오갔다 → 한 번 시작하면 이어 간다   // run34 372일째: 배 15에서 가방이 꽉 찬 채 나뭇가지를 모으라는 이 안내와 먹으라는 안내를 오가다 굶주려 한밤 덤불로 나섰다 호랑이 → 배 30 아래면 먹기 먼저
      const uf = S.fires.filter((f) => !f[4] && dist(f[1], f[2], wh[2], wh[3]) < 14).sort((a, b) => dist(a[1], a[2], wh[2], wh[3]) - dist(b[1], b[2], wh[2], wh[3]))[0];
      let ns = null, why = "";
      if (uf && winterWoodShort(m, me, false)) { /* 땔감부터: 아래 나무하기 안내에 맡긴다 */ }
      else if (uf) { const lm = lightMissing(me); if (lm.length) { ns = nextStepFor(lm[0][0]); why = `불붙일 ${lm[0][0]}부터`; } else { ns = { target: fireTarget(uf, me) }; why = "집 곁 불을 지피자"; } }
      else if (canCraft("모닥불 자리")) { if (dist(wh[2], wh[3], S.pos.x, S.pos.y) > 5) ns = { target: { x: wh[2], y: wh[3], kind: "struct", strict: true } }; else ns = { craft: "모닥불 자리" }; why = "집 곁에 모닥불 자리를 만들자"; }
      else { const mf = missingFor("모닥불 자리")[0]; if (mf) { ns = nextStepFor(mf[0]); why = `모닥불 자리 재료 ${mf[0]}부터`; } }
      if (ns && ns.target && !ns.craft && ns.target.kind !== "struct" && ns.target.kind !== "fire" && bagFull(me)) ns = null;   // 가방이 꽉 차면 주울 수 없다: 짐 풀기 안내에 맡긴다
      if (ns && (ns.target || ns.craft)) {
        GUIDE.eveFireOn = Date.now() + 30000;   // 이 안내가 뜨는 동안은 이어 간다 (불가에 들어도)
        GUIDE.target = ns.target || null; if (ns.craft) { GUIDE.craft = ns.craft; setCraftHint(ns.craft); } else setCraftHint(null);
        return `<div class="gt" title="겨울밤엔 불 없는 집도 얼어붙는다. 해 지기 전에 ${why}">${iconImg("__moon", "gic")}${iconImg("__fire", "gic")}</div>`;
      }
    }
  }
  if (S.wx && S.wx.hail && S.pos && !["shelter", "wreck"].includes(me.safe) && !me.inv["삿갓"]) {   // 우박: 가까운 지붕 밑으로 (run34 187·189일째: 우박 맞으며 일하다 체력 100→22)
    const roofs = S.structs.filter((st) => recipes[st[1]] && recipes[st[1]].home).map((st) => ({ x: st[2], y: st[3] }));
    if (S.wreck) roofs.push({ x: S.wreck[0], y: S.wreck[1] });
    const rf = roofs.sort((a, b) => dist(a.x, a.y, S.pos.x, S.pos.y) - dist(b.x, b.y, S.pos.x, S.pos.y))[0];
    if (rf && dist(rf.x, rf.y, S.pos.x, S.pos.y) < 60) { GUIDE.target = { x: rf.x, y: rf.y, kind: "spot", strict: true }; setCraftHint(null);
      return `<div class="gt" title="우박이다! 가까운 지붕 밑으로 피하자">${iconImg("__moon", "gic")}${iconImg("거적", "gic")}</div>`; }
  }
  if (litFire && !trapHunt && !duskPantry && (!cur || !cur.night) && !(me.hunger < 1 && me.hp < 22) && !hnTrip(me)) {   // 굶어 죽기 직전이면 밤이라도 먹을 것부터 (아래 배고픔 안내)
    setCraftHint(null);
    if (coldMatOn() && me.warmth < 50 && canLight(me) && !canCraft("모닥불 자리")) { const cm = coldFireMat(me, m); if (cm) return cm; }   // 모닥불 자리 재료 주우러 나선 길
    if (GUIDE.eveWood && Date.now() - GUIDE.eveWood.t < 25000 && !bagFull(me) && !m.night && (m.dark || 0) < 0.6 && !["fire", "shelter"].includes(me.safe)) {   // 재미 시험 80: 해 질 녘 "땔감 챙기자"(집 안) ↔ "불가로 돌아가자"(집 밖)를 오가다 21m 나무에 못 닿고 밤을 맞음 → 나선 나무까지는 곧장
      const ew = S.res.get(GUIDE.eveWood.id);
      if (ew && ew.amt >= 1 && dist(ew.x, ew.y, S.pos.x, S.pos.y) < 30) { GUIDE.target = { x: ew.x, y: ew.y, kind: ew.kind, id: ew.id }; return `<div class="gt" title="밤새 땔 것이 모자라다. 어두워지기 전에 땔감을 챙기자 (불이 꺼지면 호랑이가 온다)">${iconImg("__moon", "gic")}${iconImg("나뭇가지", "gic")}</div>`; }
      GUIDE.eveWood = null;
    }
    if (GUIDE.ufGo && Date.now() - GUIDE.ufGo.t < 20000 && me.safe !== "fire" && dist(GUIDE.ufGo.x, GUIDE.ufGo.y, S.pos.x, S.pos.y) <= 45) {   // 얼어 가다 꺼진 불로 나섰으면 집과 불 사이를 오가지 말고 곧장 (run34 307일째 밤: 움막과 28m 꺼진 불 사이를 오가다 호랑이)
      const uf2 = S.fires.find((f) => dist(f[1], f[2], GUIDE.ufGo.x, GUIDE.ufGo.y) < 1.5);
      if (uf2 && !uf2[4]) { GUIDE.ufGo.t = Date.now(); GUIDE.target = fireTarget(uf2, me); return `<div class="gt" title="몸이 얼어 간다. 꺼진 불까지 곧장 가서 다시 붙이자">${iconImg("__moon", "gic")}${iconImg("__fire", "gic")}</div>`; }
      GUIDE.ufGo = null;
    }
    if (GUIDE.coldFireT && Date.now() - GUIDE.coldFireT < 15000 && me.safe !== "fire" && dist(litFire[1], litFire[2], S.pos.x, S.pos.y) <= 40 && !(tigerLurkDark(me) && me.warmth > 8 && me.safe === "shelter")) { GUIDE.coldFireT = Date.now(); GUIDE.target = { x: litFire[1], y: litFire[2], kind: "fire" }; return `<div class="gt" title="집 안이 얼어 간다. 곁에 피울 수 없으니 가까운 불가로 가자">${iconImg("__moon", "gic")}${iconImg("__fire", "gic")}</div>`; }   // 불가로 가는 길에 집으로 되돌아가지 않게
    const fw = me.inv["장작"] ? "장작" : me.inv["나뭇가지"] ? "나뭇가지" : null, pl = litFire[5] || {};
    const nightFuel = litFire[3] + (pl["장작"] || 0) * 240 + (pl["나뭇가지"] || 0) * 60;
    if (fw && me.safe === "fire" && (m.night || (m.dark || 0) > 0.45) && nightFuel < 2600) {   // 밤새 불이 버티게 (잠든 사이 꺼지면 호랑이가 온다). 밤 1200초 × 밤바람 1.3 × 비 1.6 = 2500초쯤 (run34 196일째: 1500으로 잠들었다가 새벽에 꺼져 호랑이)
      GUIDE.target = { x: litFire[1], y: litFire[2], kind: "fire", want: "장작더미에 " + fw };
      return `<div class="gt" title="밤새 불이 꺼지지 않게 장작더미에 땔감을 쌓아 두자">${iconImg("__fire", "gic")}${iconImg(fw, "gic")}</div>`;
    }
    if (!fw && me.safe === "fire" && (m.night || (m.dark || 0) > 0.45) && nightFuel < 1500 && !bagFull(me)) {   // 가방에 땔감이 없고 불이 사위어 간다: 불빛 안 나무에서 가지를 꺾어 온다 (run34 225일째 새벽: 땔감 없이 잠들었다 불이 꺼지자마자 호랑이)
      const tr = nearestRes("tree", 1, (litFire[6] || 8) + 4);
      if (tr && dist(tr.x, tr.y, litFire[1], litFire[2]) < (litFire[6] || 8) - 2.5) { GUIDE.target = tr; return `<div class="gt" title="불이 사위어 간다. 불빛 안 나무에서 가지를 꺾어 불에 넣자">${iconImg("__fire", "gic")}${iconImg("나뭇가지", "gic")}</div>`; }
    }
    if (!fw && me.safe === "fire" && (m.night || (m.dark || 0) > 0.45) && nightFuel < 500 && !(pl["장작"] || pl["나뭇가지"])) {   // run34 356일째 새벽: 300이면 잠든 사이(밤바람) 놓쳐 꺼진 뒤에야 나섰다 → 500   // 땔감도 없이 불이 곧 꺼진다: 불빛이 남았을 때 코앞 지붕 밑으로 (run34 260·264일째 새벽: 꺼진 불가에 남았다가 맴돌던 호랑이)
      const h = homeStruct(), roofs = [];
      if (h) roofs.push({ x: h[2], y: h[3] });
      if (S.wreck && !(S.wx && S.wx.season === "겨울")) roofs.push({ x: S.wreck[0], y: S.wreck[1] });
      const rf = roofs.filter((r) => dist(r.x, r.y, S.pos.x, S.pos.y) < 35).sort((a, b) => dist(a.x, a.y, S.pos.x, S.pos.y) - dist(b.x, b.y, S.pos.x, S.pos.y))[0];
      if (rf && dist(rf.x, rf.y, S.pos.x, S.pos.y) > 12 && !((me.torch || 0) > 0)) {   // run34 376일째: 31m 어둠 속 천막으로 맨몸으로 가다 호랑이 → 불이 남았을 때 횃불부터 (불에서 옮겨 붙인다)
        if (me.inv["횃불"] && litFire) { GUIDE.target = { x: litFire[1], y: litFire[2], kind: "spot", want: "횃불에 불 옮기기", strict: true }; return `<div class="gt" title="천막이 어둠 건너편이다. 꺼지기 전에 횃불에 불을 옮겨 들고 가자">${iconImg("횃불", "gic")}</div>`; }
        const nt = nightTorch(me); if (nt) return nt;
        if (canCraft("횃불")) { GUIDE.craft = "횃불"; setCraftHint("횃불"); return `<div class="gt" title="천막이 어둠 건너편이다. 횃불부터 만들어 불을 옮겨 들고 가자">${iconImg("횃불", "gic")}</div>`; }
      }
      if (rf) { GUIDE.roofGo = { x: rf.x, y: rf.y, t: Date.now() }; GUIDE.target = { x: rf.x, y: rf.y, kind: "spot", want: sleepWant(), strict: true }; return `<div class="gt" title="땔감도 없이 불이 곧 꺼진다. 불빛이 남았을 때 코앞 지붕 밑으로 들어가자">${iconImg("__moon", "gic")}</div>`; }
    }
    if (me.safe === "fire" && (m.night || (m.dark || 0) > 0.45) && nightFuel < 400 && litFire[4] && !canLight(me) && me.inv["횃불"] && dist(litFire[1], litFire[2], S.pos.x, S.pos.y) < (litFire[6] || 8) * 0.55) {   // run34 354일째 새벽: 라이터를 다 써 버린 뒤 불이 다시 꺼지고, 불씨가 없어 횃불도 못 붙이다가 이웃이 떠나자 호랑이 → 꺼지기 전에 횃불에 불을 옮겨 둔다
      GUIDE.target = { x: litFire[1], y: litFire[2], kind: "spot", want: "횃불에 불 옮기기", strict: true };
      return `<div class="gt" title="불이 곧 꺼지는데 다시 붙일 불씨가 없다. 꺼지기 전에 횃불에 불을 옮겨 두자">${iconImg("__fire", "gic")}${iconImg("횃불", "gic")}</div>`;
    }
    if (coldTent && me.safe === "shelter" && !m.night && dist(backTo[2], backTo[3], S.pos.x, S.pos.y) < 6) { GUIDE.target = { x: litFire[1], y: litFire[2], kind: "fire" }; return `<div class="gt" title="겨울밤 풀 천막은 얼어붙는다. 어두워지기 전에 불가로 가자">${iconImg("__moon", "gic")}${iconImg("__fire", "gic")}</div>`; }
    if (me.safe === "shelter" && me.warmth < 50 && S.wx && S.wx.season !== "여름" && dist(litFire[1], litFire[2], S.pos.x, S.pos.y) > 14) {   // run34 248일째: 가을밤 불 없는 흙집에서 깨어나 체온 35→7까지 곡만 하다 얼어 죽었다   // 겨울밤 불 없는 집 안이 식어 간다: 먼 불 대신 곁에 불을 (run34 211일째: 풀 천막서 체온 14까지 자다 24m 꺼진 불로 어둠을 건너다 호랑이)
      if (dist(litFire[1], litFire[2], S.pos.x, S.pos.y) <= 25) { GUIDE.target = { x: litFire[1], y: litFire[2], kind: "fire" }; return `<div class="gt" title="집 안이 식어 간다. 곁의 불가로 가자">${iconImg("__moon", "gic")}${iconImg("__fire", "gic")}</div>`; }   // 코앞(25m)에 타는 불이 있으면 새 불 자리 재료를 찾아 나무로 가지 않는다 (run34 306일째 밤)
      const uf = nearFire(40, false), ut = uf && canLight(me) && fireTarget(uf, me);
      if (ut && ut.kind === "fire" && dist(ut.x, ut.y, S.pos.x, S.pos.y) <= 8) { GUIDE.target = ut; return `<div class="gt" title="집 안이 식어 간다. 코앞의 꺼진 불을 다시 붙이자">${iconImg("__moon", "gic")}${iconImg("__fire", "gic")}</div>`; }
      if (canLight(me) && canCraft("모닥불 자리")) { GUIDE.craft = "모닥불 자리"; setCraftHint("모닥불 자리"); return `<div class="gt" title="집 안이 식어 간다. 어둠을 건너지 말고 곁에 모닥불 자리를 만들어 불을 피우자">${iconImg("__moon", "gic")}${iconImg("__fire", "gic")}</div>`; }
      if (canLight(me)) { const cm = coldFireMat(me, m); if (cm) return cm; }   // run34 229일째: 돌 하나가 모자라 움막 안에서 체온 50→17
      // 재미 시험 56: 봄밤 풀 천막에서 체온 25에 호랑이 숨소리가 나는데 31m 불가로 나섰다 물림 → 맴돌면 체온 8까지는 안에서
      if (dist(litFire[1], litFire[2], S.pos.x, S.pos.y) <= 40 && (me.warmth < 25 || (me.torch || 0) > 0 || !(m.night || (m.dark || 0) > 0.6)) && !(tigerLurkDark(me) && me.warmth > 8 && !((me.torch || 0) > 0))) { GUIDE.target = { x: litFire[1], y: litFire[2], kind: "fire" }; GUIDE.coldFireT = Date.now(); return `<div class="gt" title="집 안이 얼어 간다. 곁에 피울 수 없으니 가까운 불가로 가자">${iconImg("__moon", "gic")}${iconImg("__fire", "gic")}</div>`; }   // run34 231일째: 가방이 차서 재료를 못 줍고 26m 타는 불을 두고 움막에서 체온 2
      if (dist(litFire[1], litFire[2], S.pos.x, S.pos.y) <= 40) { const nt = nightTorch(me); if (nt) return nt; }
      if (ut && ut.kind === "fire") { const nt = nightTorch(me); if (nt) return nt; if (me.warmth < 25) { GUIDE.target = ut; GUIDE.ufGo = { x: ut.x, y: ut.y, t: Date.now() }; return `<div class="gt" title="몸이 얼어 간다. 꺼진 불을 다시 붙이자">${iconImg("__moon", "gic")}${iconImg("__fire", "gic")}</div>`; } }
    }
    if (["fire", "shelter", "wreck", "fence"].includes(me.safe)) { if (!cur) return null; }   // 불 곁이면 불빛 안에서 할 수 있는 일은 계속 안내한다
    else if (!m.night && (m.dark || 0) < 0.45 && me.hunger < 60 && !bagFull(me) && me.hunger + foods.reduce((a, k) => a + (["콩", "조", "생고기", "씨앗"].includes(k) ? 0 : (me.inv[k] || 0)), 0) * 25 < 75 && nearestRes("bush", 1, 30)) {   // run34 314일째: 배 35에 열매 하나로 밤을 맞아 새벽에 굶어 죽음 → 돌아가는 길 코앞 덤불에서 저녁거리부터
      GUIDE.target = nearestRes("bush", 1, 30); setCraftHint(null);
      return `<div class="gt" title="곧 해가 진다. 밤에 먹을 것이 모자라다. 코앞 덤불에서 저녁거리를 따고 불가로 가자">${iconImg("__moon", "gic")}${iconImg("열매", "gic")}</div>`; }
    else { { const dk = duskTripKeep(m); if (dk) return dk; }
      const home = myStructs().find((st) => recipes[st[1]] && recipes[st[1]].home);   // 내 집이 더 가까우면 집으로
      const homeWarm = home && (S.fires.some((f) => f[4] && f[3] > 0 && dist(f[1], f[2], home[2], home[3]) < 12) || (recipes[home[1]].home || {}).tier >= 2 || (S.wx && S.wx.season !== "겨울" && me.warmth > 40 && (m.night || (m.dark || 0) > 0.6) && dist(home[2], home[3], S.pos.x, S.pos.y) < 25)) && !(me.warmth < 50 && !(S.wx && S.wx.season === "여름") && dist(litFire[1], litFire[2], home[2], home[3]) <= 25);   // 재미 시험 73: 집 안에선 "식어 간다, 곁(25m)의 불가로", 나오면 "불빛 안으로(집)" 를 밤새 오갔다 → 집 안 규칙과 같게   // 겨울이 아닌 한밤엔 곁의 내 풀 천막이 먼 불보다 낫다 (run34 129일째: 40m 어둠을 건너 불가로 가다 호랑이)   // 불 없는 풀 천막은 밤새 얼어붙는다: 불가가 낫다
      GUIDE.target = homeWarm && dist(home[2], home[3], S.pos.x, S.pos.y) < dist(litFire[1], litFire[2], S.pos.x, S.pos.y) ? { x: home[2], y: home[3], kind: "struct" } : { x: litFire[1], y: litFire[2], kind: "fire" };
      if (floodedAt(GUIDE.target.x, GUIDE.target.y, 0.5)) { const dry = dryRefuge(200); if (dry) GUIDE.target = dry; }   // 물 찬 집·불로 끌려가지 않게
      if (GUIDE.roofGo && Date.now() - GUIDE.roofGo.t < 40000 && dist(GUIDE.roofGo.x, GUIDE.roofGo.y, S.pos.x, S.pos.y) < 40) { GUIDE.target = { x: GUIDE.roofGo.x, y: GUIDE.roofGo.y, kind: "spot", want: sleepWant(), strict: true }; return `<div class="gt" title="불이 꺼져 간다. 정한 대로 지붕 밑으로 곧장 가자">${iconImg("__moon", "gic")}</div>`; }   // run34 268일째 새벽: 사위는 불과 20m 열차 칸 사이를 오가다 호랑이 (불빛 밖이면 불로, 불빛 안이면 지붕으로)
      if (S.wreck && !(S.wx && S.wx.season === "겨울") && !(cur && cur.id === "tale") && (!homeWarm || dist(GUIDE.target.x, GUIDE.target.y, S.pos.x, S.pos.y) > 60) && dist(S.wreck[0], S.wreck[1], S.pos.x, S.pos.y) < dist(GUIDE.target.x, GUIDE.target.y, S.pos.x, S.pos.y)) GUIDE.target = { x: S.wreck[0], y: S.wreck[1], kind: "spot", want: sleepWant(), strict: true };   // 열차 칸이 더 가까우면 그리로
    if ((m.night || (m.dark || 0) > 0.6) && GUIDE.target && dist(GUIDE.target.x, GUIDE.target.y, S.pos.x, S.pos.y) > 8) { const keep = GUIDE.target, nt = nightTorch(me); if (nt) return nt; GUIDE.target = keep; }   // 어둠을 건너기 전에 횃불 (run34 174·175일째)
    return `<div class="gt" title="${m.night || (m.dark || 0) > 0.6 ? "밤이다. 불빛 안으로 가자" : "곧 해가 진다. 어두워지기 전에 불가로 돌아가자"}">${iconImg("__moon", "gic")}${iconImg("__fire", "gic")}</div>`; }
  }
  const nearWreck = S.wreck && S.pos && dist(S.wreck[0], S.wreck[1], S.pos.x, S.pos.y) < 16;
  if (nightish && !litFire && (!cur || !cur.night) && cur && (cur.ch || 1) === 1 && (me.safe === "shelter" || me.safe === "wreck" || nearWreck)) {   // 첫날 밤: 불도 없으면 열차 칸 안에서 아침까지 (밖은 춥고 호랑이가 있다. 막 내렸으면 칸 안으로 되돌아간다)
    setCraftHint(null); GUIDE.target = !S.pos ? null : me.safe === "shelter" || me.safe === "wreck" ? { x: S.pos.x, y: S.pos.y, kind: "spot", want: sleepWant(), strict: true } : { x: S.wreck[0], y: S.wreck[1], kind: "spot", strict: true };
    return `<div class="gt" title="밤이다. 날이 밝을 때까지 안에서 버티자">${iconImg("__moon", "gic")}</div>`;
  }
  if (nightish && !litFire && (!cur || !cur.night || cur.id === "dream") && S.pos && me.safe === "group" && me.warmth > 15 && !(me.hunger < 1 && me.hp < 22)) {   // 체온 30이면 아직 버틴다 (run34 116일째: 30에 어둠 속 무덤으로 나섰다가 호랑이)
   // 불이 꺼진 밤: 이웃 곁에 붙어 있으면 어둠 속으로 나서지 않는다 (run34 83일째 새벽, 꺼진 불가에서 무덤 줍기로 나섰다가 호랑이)
    setCraftHint(null);
    const u0 = nearFire(30, false), ut0 = u0 && !lightMissing(me).length && fireTarget(u0, me);   // 곁의 꺼진 불은 바로 다시 붙인다 (run34 89일째 겨울밤: 기다리다 얼고 호랑이)
    const lurk = me.warmth > 20 && (S.tigers || []).some((t) => t[4] !== "trapped" && t[4] !== "flee" && dist(t[1], t[2], S.pos.x, S.pos.y) < 45);   // run34 260일째 새벽: 불이 꺼지자 맴돌던 호랑이 곁을 지나 21m 열차 칸으로 나서다 한 번에 쓰러짐
    const fuelHere = ut0 && dist(ut0.x, ut0.y, S.pos.x, S.pos.y) <= 7 && dist(u0[1], u0[2], S.pos.x, S.pos.y) <= 7;   // run34 323일째 새벽: 잠든 새 불이 꺼졌는데 코앞 장작더미(26)를 두고 이웃 곁에 서 있다가, 이웃이 떠나자 호랑이. 코앞 땔감이면 바로 다시 붙인다
    if (fuelHere) { GUIDE.target = ut0; return `<div class="gt" title="불이 꺼졌다! 코앞 땔감을 집어 바로 다시 붙이자">${iconImg("__moon", "gic")}${iconImg("나뭇가지", "gic")}</div>`; }
    if (lurk && !(ut0 && ut0.kind === "fire" && dist(ut0.x, ut0.y, S.pos.x, S.pos.y) <= 4)) {
      { const nt = nightTorch(me); if (nt) return nt; }
      if (me.warmth < 60) { const hm = nearShelter(25); if (hm && dist(hm[2], hm[3], S.pos.x, S.pos.y) < 25) { GUIDE.target = { x: hm[2], y: hm[3], kind: "struct", run: true }; return `<div class="gt" title="불 꺼진 밤에 몸이 식는다. 호랑이가 맴도니 이웃 곁에서 얼기 전에 코앞 집 안으로 뛰자">${iconImg("__moon", "gic")}${iconImg(hm[1], "gic")}</div>`; } }   // run34 397일째 새벽: 꺼진 불가 이웃 곁에서 체온 20까지 버티다 나무로 땔감 하러 나서 호랑이. 9m 풀 천막이 있었다
      // run34 323일째 새벽: 횃불·라이터를 든 채 꺼진 불가 이웃 곁에 서 있다가 이웃이 떠나자 호랑이. 횃불을 들면 혼자여도 덤비지 않는다
      const nb0 = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
      if (nb0 && dist(nb0[1], nb0[2], S.pos.x, S.pos.y) > 2.5) { GUIDE.target = { x: nb0[1], y: nb0[2], kind: "spot", strict: true }; return `<div class="gt" title="호랑이가 어둠 속을 맴돈다. 이웃이 움직이면 떨어지지 말고 바싹 따라붙자">${iconImg("__moon", "gic")}</div>`; }   // run34 293일째 새벽: 꺼진 불가에 붙박여 있다 이웃이 떠나자 홀로 남아 호랑이
      GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: sleepWant(), strict: true }; return `<div class="gt" title="호랑이가 어둠 속을 맴돈다. 이웃 곁에서 꼼짝 말고 날이 밝기를 기다리자">${iconImg("__moon", "gic")}</div>`; }
    if (ut0 && ut0.kind === "fire" && !wreckKeep()) { GUIDE.target = ut0; return `<div class="gt" title="불이 꺼졌다! 다시 붙이자">${iconImg("__moon", "gic")}${iconImg("__fire", "gic")}</div>`; }
    const darkOut = (m.night || (m.dark || 0) > 0.6) && ut0 && dist(ut0.x, ut0.y, S.pos.x, S.pos.y) > 3;   // 어둠 속 나무로 나서기 전에 횃불부터, 횃불도 못 들면 체온 30까지는 이웃 곁에서 버틴다 (run34 206일째 새벽: 체온 50에 13m 나무로 땔감 하러 갔다 호랑이)
    if (ut0 && me.warmth < 50 && darkOut) { const keep = ut0, nt = nightTorch(me); if (nt) return nt; GUIDE.target = null; if (me.warmth > 30) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: sleepWant(), strict: true }; return `<div class="gt" title="불이 꺼졌다. 어둠 속 나무는 위험하다. 이웃 곁에 붙어 날이 밝기를 기다리자">${iconImg("__moon", "gic")}</div>`; } GUIDE.target = keep; }
    if (ut0 && me.warmth < 50 && dist(ut0.x, ut0.y, S.pos.x, S.pos.y) < 22) { GUIDE.target = ut0; GUIDE.fuelTripT = Date.now(); return `<div class="gt" title="몸이 식어 간다. 얼기 전에 코앞에서 땔감을 챙겨 꺼진 불을 다시 붙이자">${iconImg("__moon", "gic")}${iconImg("나뭇가지", "gic")}</div>`; }   // run34 123일째: 라이터를 들고 체온 16까지 기다리다 굶주림·추위에 지쳐 호랑이
    if (S.wreck && !(S.wx && S.wx.season === "겨울") && dist(S.wreck[0], S.wreck[1], S.pos.x, S.pos.y) < 35) { GUIDE.target = { x: S.wreck[0], y: S.wreck[1], kind: "spot", want: sleepWant(), strict: true }; return `<div class="gt" title="불이 꺼졌다. 이웃이 곁에 있을 때 코앞 열차 칸으로 들어가자">${iconImg("__moon", "gic")}</div>`; }   // run34 198일째: 꺼진 불가에서 이웃과 다섯 시간 버티다 이웃이 흩어진 새벽에 21m 열차 칸으로 나서다 호랑이
    GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: sleepWant(), strict: true };
    return `<div class="gt" title="불이 꺼졌다. 이웃 곁에 붙어 날이 밝기를 기다리자">${iconImg("__moon", "gic")}</div>`;
  }
  const dawnLeft = m.night && S.world && S.world.day ? S.world.day + S.world.night - (m.tod || 0) : 1e9;   // 날 밝기까지 남은 초
  if (S.pos && dawnLeft < 400 && (me.safe === "shelter" || me.safe === "wreck") && me.warmth > dawnLeft * 0.05 + 5 && !(me.hunger < 1 && me.hp < 30) && !(me.act && me.act[0] !== "sleep") && !(me.hunger < 50 && foods.some((it) => !["생고기", "콩", "조", "씨앗"].includes(it) && me.inv[it]))) {   // 가방 것은 그 자리에서 먹는다   // run34 451·452일째 새벽: 날 밝기 직전(호랑이는 아직 돈다)에 배 5로 7m 창고에 열매 꺼내러, 체온 17로 21m 꺼진 불 붙이러 열차 칸을 나섰다가 둘 다 호랑이. 곧 밝으니 안에서 버틴다
    setCraftHint(null);
    GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: sleepWant(), strict: true };
    return `<div class="gt" title="곧 날이 밝는다. 호랑이가 굴로 돌아갈 때까지 지붕 밑에서 버티자">${iconImg("__moon", "gic")}</div>`;
  }
  const nearPantry = S.pos && me.hunger < 30 && !foods.some((k) => k !== "생고기" && me.inv[k]) && myStructs().some((st) => st[1] === "창고" && dist(st[2], st[3], S.pos.x, S.pos.y) < 15 && foods.some((k) => k !== "생고기" && (st[5] || {})[k]));   // 밤이라도 코앞 창고의 먹을 것은 꺼내 온다 (run31: 집에서 9m 창고를 두고 굶어 죽음)
  if (nightish && !litFire && (!cur || !cur.night) && cur && ((cur.ch || 1) > 1 || !(me.safe === "shelter" || me.safe === "wreck" || nearWreck)) && !nearPantry && !(me.hunger < 1 && me.hp < 22)) { // 밤인데 타는 불이 없다: 내 집 안이나 꺼진 불부터 (밖을 돌아다니지 않게). 첫째 장도 칸 밖이면 (run34 180일째: 새로 온 사람이 한밤 땔감 줍기로 20m 어둠 속 나무에 갔다 호랑이)
    setCraftHint(null);
    const uc = me.warmth < 55 && (me.safe === "shelter" || me.safe === "wreck") && !lightMissing(me).length && nearFire(40, false), uct = uc && fireTarget(uc, me);   // 집 안도 불 없이는 밤새 식는다: 곁의 꺼진 불을 다시 붙인다
    const nearUct = uct && uct.kind === "fire" && dist(uct.x, uct.y, S.pos.x, S.pos.y) <= 8, fireHere = me.warmth < 55 && me.safe === "shelter" && !nearUct && !lightMissing(me).length && canCraft("모닥불 자리");   // 코앞에 다시 붙일 불이 없으면 집 안 곁에 새로 피운다 (run34 222일째: 나뭇가지 6·돌 4를 들고 지붕 없는 움막에서 체온 0, 체력 8까지 버텼다)
    if (me.warmth < 55 && (me.safe === "shelter" || coldMatOn()) && !nearUct && !lightMissing(me).length && !canCraft("모닥불 자리")) { const cm = coldFireMat(me, m); if (cm) return cm; }
    if (fireHere) { GUIDE.craft = "모닥불 자리"; setCraftHint("모닥불 자리"); return `<div class="gt" title="집 안도 식어 간다. 곁에 모닥불 자리를 만들어 불을 피우자">${iconImg("__moon", "gic")}${iconImg("__fire", "gic")}</div>`; }
    if (uct && uct.kind === "fire" && dist(uct.x, uct.y, S.pos.x, S.pos.y) > 8 && (m.night || (m.dark || 0) > 0.6) && me.warmth >= 30 && !((me.torch || 0) > 0)) { const nt = nightTorch(me); if (nt) return nt; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: sleepWant(), strict: true }; return `<div class="gt" title="집 안이 식어 가지만 불 자리는 어둠 건너편이다. 횃불이 없으면 체온 30까지는 안에서 버티자">${iconImg("__moon", "gic")}</div>`; }   // run34 218일째 새벽: 체온 49에 열차 칸을 나서 23m 꺼진 불로 가다 호랑이
    if (uct && uct.kind === "fire") { GUIDE.target = uct; return `<div class="gt" title="집 안도 식어 간다. 곁의 꺼진 불을 다시 붙이자">${iconImg("__moon", "gic")}${iconImg("__fire", "gic")}</div>`; }
    if (me.warmth < 55 && me.safe === "shelter" && !uc && !lightMissing(me).length && canCraft("모닥불 자리")) { GUIDE.craft = "모닥불 자리"; setCraftHint("모닥불 자리"); return `<div class="gt" title="집 안도 식어 간다. 곁에 모닥불 자리를 만들어 불을 피우자 (run31: 불 없는 집에서 밤새 얼었다)">${iconImg("__moon", "gic")}${iconImg("__fire", "gic")}</div>`; }
    if (me.warmth < 50 && me.safe === "shelter" && !(S.wx && S.wx.season === "여름") && S.pos && !(tigerLurkDark(me) && me.warmth > 12)) {   // 호랑이가 맴돌면 7m 창고로 마른풀 꺼내러 나섰다 "집 안으로 뛰자"를 오가다 물림 (재미 시험 40). run34 271일째 가을밤: 불 피울 것 하나 없이 풀 천막에서 버티다 얼어 죽음 (체온 56→0). 코앞에서 불 피울 것을 챙긴다
      const lm = lightMissing(me), ns = lm.length ? nextStepFor(lm[0][0]) : null;
      // 재미 시험 73: 18m 곁에 타는 불이 있는데 어둠 속 25m 무덤으로 마른풀을 주우러 나섰다 → 곁(32m)의 타는 불이 먼저
      { const lf = S.fires.filter((f) => f[4] && f[3] > 0 && dist(f[1], f[2], S.pos.x, S.pos.y) <= 32).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0]; if (lf) { GUIDE.target = { x: lf[1], y: lf[2], kind: "fire" }; return `<div class="gt" title="집 안이 식어 간다. 곁의 불가로 가자">${iconImg("__moon", "gic")}${iconImg("__fire", "gic")}</div>`; } }
      if (ns && ns.target && dist(ns.target.x, ns.target.y, S.pos.x, S.pos.y) < (me.warmth < 35 ? 80 : 30)) { GUIDE.target = ns.target; return `<div class="gt" title="천막 안도 밤새 얼어붙는다. 불 피울 ${lm[0][0]}부터 챙기자">${iconImg("__moon", "gic")}${iconImg(lm[0][0], "gic")}</div>`; }
      if (ns && ns.craft) { GUIDE.craft = ns.craft; setCraftHint(ns.craft); return `<div class="gt" title="천막 안도 밤새 얼어붙는다. 불 피울 ${ns.craft}부터 만들자">${iconImg("__moon", "gic")}${iconImg(ns.craft, "gic")}</div>`; }
    }
    if (me.safe === "shelter" || me.safe === "wreck") { GUIDE.target = S.pos ? { x: S.pos.x, y: S.pos.y, kind: "spot", want: sleepWant(), strict: true } : null; return `<div class="gt" title="밤이다. 날이 밝을 때까지 안에서 버티자">${iconImg("__moon", "gic")}</div>`; }   // 가리킬 곳이 없으면 곁의 다른 일(강강술래 열기)로 칸 밖에 나섰다가 흩어진 뒤 호랑이 (run34 172일째)
    let home = myStructs().find((st) => recipes[st[1]] && recipes[st[1]].home); const u = nearFire(300, false);
    if (S.pos && (S.tigers || []).some((t) => t[4] !== "trapped" && t[4] !== "flee" && dist(t[1], t[2], S.pos.x, S.pos.y) < 45) && !(u && !lightMissing(me).length && dist(u[1], u[2], S.pos.x, S.pos.y) < 6 && (fireTarget(u, me) || {}).kind === "fire")) {   // run34 406일째 새벽: 땔감 없는 꺼진 불 곁이라 이 블록을 건너뛰고 23m 열차 칸으로 걸어가다 호랑이. 땔감이 있어 바로 붙일 수 있을 때만 건너뛴다. run34 385일째 새벽: 땔감 없이 꺼진 불가에서 이웃이 떠나자 8m 집으로 걸어가다 맴돌던 호랑이에게. 호랑이가 맴돌면 가까운 쪽(집·이웃)으로 뛴다
      const nt = nightTorch(me); if (nt) return nt;
      { const hs = nearShelter(60); if (hs && (!home || dist(hs[2], hs[3], S.pos.x, S.pos.y) < dist(home[2], home[3], S.pos.x, S.pos.y))) home = hs; }   // run34 401일째 새벽: 55m 내 천막으로 가다 이웃 천막 가장자리를 들락날락하다 호랑이 → 가까운 남의 집 한가운데로
      const nb = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0], nbd = nb ? dist(nb[1], nb[2], S.pos.x, S.pos.y) : 1e9, hd = home ? dist(home[2], home[3], S.pos.x, S.pos.y) : 1e9;
      const wd = S.wreck ? dist(S.wreck[0], S.wreck[1], S.pos.x, S.pos.y) : 1e9;   // run34 395일째 새벽: 23m 열차 칸으로 걸어가다 호랑이 → 열차 칸도 뛰어서
      if (S.wreck && wd < hd && wd <= nbd && wd < 60) { GUIDE.target = { x: S.wreck[0], y: S.wreck[1], kind: "spot", strict: true, run: true }; return `<div class="gt" title="호랑이가 맴돈다! 코앞 열차 칸으로 뛰자">${iconImg("__moon", "gic")}</div>`; }
      const nbGroup = nb ? curPeople().filter((q) => q[0] !== me.id && dist(q[1], q[2], nb[1], nb[2]) < 5.5).length : 0;   // 재미 시험 126: r34 열한째 218일째 새벽 — 불 꺼진 불가에 이웃 하나만 남아(무리는 둘 넘게) 그 곁에 섰다가 호랑이. 27m 나무집이 나았다
      if (home && (hd <= nbd || (nbGroup < ((S.balance || {})["tiger.group_size"] ?? 2) && hd < 60))) { GUIDE.target = { x: home[2], y: home[3], kind: "struct", run: true }; return `<div class="gt" title="호랑이가 맴돈다! 집 안으로 뛰자">${iconImg("__moon", "gic")}${iconImg(home[1], "gic")}</div>`; }
      if (nb && nbd < 60) { GUIDE.target = { x: nb[1], y: nb[2], kind: "spot", strict: true, run: nbd > 2.5 }; return `<div class="gt" title="호랑이가 맴돈다! 혼자 남지 말고 이웃 곁으로 뛰자">${iconImg("__moon", "gic")}</div>`; }
    }
    const ut = u && fireTarget(u, me);   // 밤엔 땔감 찾아 어둠 속 나무로 가지 않는다: 탈 것이 없으면 집으로
    if (u && !lightMissing(me).length && dist(u[1], u[2], S.pos.x, S.pos.y) > 80 && !((me.torch || 0) > 0)) { const ph = pitHere(me); if (ph) return ph; }   // 먼 꺼진 불까지 어둠을 건너기보다 곁에 새로 피운다 (run34 311일째 밤)
    if (u && !lightMissing(me).length && ut.kind === "fire" && !wreckKeep() && (!home || dist(u[1], u[2], S.pos.x, S.pos.y) < dist(home[2], home[3], S.pos.x, S.pos.y))) {
      GUIDE.target = ut;
      return `<div class="gt" title="불이 꺼졌다! 다시 붙이자">${iconImg("__moon", "gic")}${iconImg("__fire", "gic")}</div>`;
    }
    if (u && ut && dist(u[1], u[2], S.pos.x, S.pos.y) < 4 && dist(ut.x, ut.y, S.pos.x, S.pos.y) < 8 && !(S.wreck && dist(S.wreck[0], S.wreck[1], S.pos.x, S.pos.y) < 8) && !(home && dist(home[2], home[3], S.pos.x, S.pos.y) < 8)) { GUIDE.target = ut; return `<div class="gt" title="불이 꺼졌다. 어둠을 건너지 말고 코앞에서 다시 붙이자">${iconImg("__moon", "gic")}${iconImg("__fire", "gic")}</div>`; }   // run34 191일째 새벽: 이웃이 흩어진 꺼진 불가에서 22m 열차 칸으로 가다 호랑이
    if (home && S.wreck && !(S.wx && S.wx.season === "겨울") && dist(S.wreck[0], S.wreck[1], S.pos.x, S.pos.y) < Math.min(40, dist(home[2], home[3], S.pos.x, S.pos.y))) { GUIDE.wreckT = Date.now(); GUIDE.target = { x: S.wreck[0], y: S.wreck[1], kind: "spot", want: sleepWant(), strict: true }; return `<div class="gt" title="밤인데 불이 없다. 먼 집보다 코앞 열차 칸으로 들어가자">${iconImg("__moon", "gic")}</div>`; }   // run34 214일째 봄밤: 열차 칸 13m 앞에서 69m 집으로 어둠을 건너다 호랑이
    if (me.warmth < 50 && !(S.wx && S.wx.season === "여름")) {   // run34 271일째 가을밤: 불 피울 것 하나 없이 풀 천막에서 버티다 얼어 죽음 (체온 56→0). 코앞에서 불 피울 것을 챙긴다
      const lm = lightMissing(me), ns = lm.length ? nextStepFor(lm[0][0]) : null;
      // 재미 시험 73: 18m 곁에 타는 불이 있는데 어둠 속 25m 무덤으로 마른풀을 주우러 나섰다 → 곁(32m)의 타는 불이 먼저
      { const lf = S.fires.filter((f) => f[4] && f[3] > 0 && dist(f[1], f[2], S.pos.x, S.pos.y) <= 32).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0]; if (lf) { GUIDE.target = { x: lf[1], y: lf[2], kind: "fire" }; return `<div class="gt" title="집 안이 식어 간다. 곁의 불가로 가자">${iconImg("__moon", "gic")}${iconImg("__fire", "gic")}</div>`; } }
      if (ns && ns.target && dist(ns.target.x, ns.target.y, S.pos.x, S.pos.y) < (me.warmth < 35 ? 80 : 30)) { GUIDE.target = ns.target; return `<div class="gt" title="천막 안도 밤새 얼어붙는다. 불 피울 ${lm[0][0]}부터 챙기자">${iconImg("__moon", "gic")}${iconImg(lm[0][0], "gic")}</div>`; }
      if (ns && ns.craft) { GUIDE.craft = ns.craft; setCraftHint(ns.craft); return `<div class="gt" title="천막 안도 밤새 얼어붙는다. 불 피울 ${ns.craft}부터 만들자">${iconImg("__moon", "gic")}${iconImg(ns.craft, "gic")}</div>`; }
    }
    if (home) { GUIDE.target = { x: home[2], y: home[3], kind: "struct" }; return `<div class="gt" title="밤인데 불이 없다. 집 안으로 들어가자">${iconImg("__moon", "gic")}${iconImg(home[1], "gic")}</div>`; }
    { const u1 = nearFire(30, false), t1 = GUIDE.fuelTripT && Date.now() - GUIDE.fuelTripT < 30000 && u1 && !lightMissing(me).length && fireTarget(u1, me);   // run34 325일째 겨울밤: 체온 29에 13m 나무로 땔감 하러 나섰다가 이웃 곁으로 되돌아오기를 되풀이하며 얼어 죽었다. 나선 땔감 길은 마저 간다
      if (t1 && dist(t1.x, t1.y, S.pos.x, S.pos.y) < 25) { GUIDE.fuelTripT = Date.now(); GUIDE.target = t1; return `<div class="gt" title="얼기 전에 땔감을 챙겨 꺼진 불을 다시 붙이자">${iconImg("__moon", "gic")}${iconImg("나뭇가지", "gic")}</div>`; } }
    const nb = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0], nbd = nb ? dist(nb[1], nb[2], S.pos.x, S.pos.y) : 1e9;
    if (nb && nbd < 25 && !(S.wreck && dist(S.wreck[0], S.wreck[1], S.pos.x, S.pos.y) < Math.min(10, nbd))) { GUIDE.target = nbd > 3 ? { x: nb[1], y: nb[2], kind: "spot", strict: true } : { x: S.pos.x, y: S.pos.y, kind: "spot", want: sleepWant(), strict: true }; return `<div class="gt" title="밤인데 불도 집도 없다. 혼자 어둠을 건너지 말고 곁의 이웃에게 바싹 붙자">${iconImg("__moon", "gic")}</div>`; }   // run34 267일째 새벽: 꺼진 불가 무리가 흩어지자 홀로 24m 열차 칸으로 가다 호랑이 (흩어진 이웃은 6m 밖 가까이에 있었다)
    if (S.wreck && dist(S.wreck[0], S.wreck[1], S.pos.x, S.pos.y) < 80) { GUIDE.target = { x: S.wreck[0], y: S.wreck[1], kind: "spot", want: sleepWant(), strict: true }; return `<div class="gt" title="밤인데 불도 집도 없다. 열차 칸 안으로 숨자">${iconImg("__moon", "gic")}</div>`; }   // run34 130일째 새벽: 이웃이 떠난 꺼진 불가에 홀로 서 있다 호랑이
    if (ut && !lightMissing(me).length && dist(ut.x, ut.y, S.pos.x, S.pos.y) < 25) { GUIDE.target = ut; return `<div class="gt" title="불이 꺼졌다. 코앞에서 땔감을 챙겨 얼른 다시 붙이자">${iconImg("__moon", "gic")}${iconImg("나뭇가지", "gic")}</div>`; }
  }
  if (S.pos && !m.night && (m.dark || 0) > 0.2 && (m.dark || 0) < 0.6 && !(S.wx && S.wx.season === "여름") && !nearFire(60, true) && !bagFull(me)) {   // 해 질 녘: 곁에 타는 불도 없고 불 피울 것도 없으면 어두워지기 전에 챙긴다 (run34 271일째)
    const lm = lightMissing(me), ns = lm.length ? nextStepFor(lm[0][0]) : null;
    if (ns && ns.target && dist(ns.target.x, ns.target.y, S.pos.x, S.pos.y) < 60) { GUIDE.target = ns.target; return `<div class="gt" title="곧 해가 진다. 곁에 불이 없다. 어두워지기 전에 불 피울 ${lm[0][0]}부터 챙기자">${iconImg("__moon", "gic")}${iconImg(lm[0][0], "gic")}</div>`; }
    if (ns && ns.craft) { GUIDE.craft = ns.craft; setCraftHint(ns.craft); return `<div class="gt" title="곧 해가 진다. 불 피울 ${ns.craft}부터 만들자">${iconImg("__moon", "gic")}${iconImg(ns.craft, "gic")}</div>`; }
  }
  if (S.pos && S.wx && S.wx.ice && !me.inv["새끼 신"] && !m.night && (m.dark || 0) <= 0.3 && me.hunger > 25 && me.warmth > 40 && knowsRecipe("새끼 신") && !(cur && cur.night)) {   // 빙판인데 새끼 신이 없다: 낮에 미리 감아 둔다 (run34 303~304일째: 빙판에 열 번 넘어져 체력 100→44)
    GUIDE.craftName = "새끼 신";   // 짐을 덜 때 짚신 재료(마른풀)는 남긴다 (bagSurplus)
    if (canCraft("새끼 신")) { GUIDE.craft = "새끼 신"; setCraftHint("새끼 신"); return `<div class="gt" title="땅이 꽁꽁 얼었다. 짚신에 새끼줄을 감아 새끼 신부터 신자">${iconImg("새끼 신", "gic")}</div>`; }
    const mf = missingFor("새끼 신")[0], ns = mf ? (bagFull(me) ? { target: unloadTarget(me) } : nextStepFor(mf[0])) : null;   // 가방이 꽉 찼으면 짐부터 덜고
    if (ns && ns.craft) { GUIDE.craft = ns.craft; setCraftHint(ns.craft); return `<div class="gt" title="빙판에 미끄러지지 않게 새끼 신 재료 ${ns.craft}부터">${iconImg("새끼 신", "gic")}${iconImg(ns.craft, "gic")}</div>`; }
    if (ns && ns.target && dist(ns.target.x, ns.target.y, S.pos.x, S.pos.y) < 120) { GUIDE.target = ns.target; return `<div class="gt" title="빙판에 미끄러지지 않게 새끼 신 재료 ${mf[0]}부터">${iconImg("새끼 신", "gic")}${iconImg(mf[0], "gic")}</div>`; }
  }
  if (S.pos && !m.night && (m.dark || 0) <= 0.2 && !(S.wx && S.wx.season === "여름") && !bagFull(me) && me.hunger > 25 && me.warmth > 40) {   // 낮: 라이터 가스가 떨어졌는데 부싯돌·돌이 없으면 미리 챙긴다 (run34 283일째: 이웃 불에 기대 있다가 그 불마저 꺼진 밤, 빈 라이터만 들고 천막에서 체온 0)
    const lm = lightMissing(me), ns = lm.length ? nextStepFor(lm[0][0]) : null;
    if (ns && ns.target && dist(ns.target.x, ns.target.y, S.pos.x, S.pos.y) < 200) { GUIDE.target = ns.target; return `<div class="gt" title="${lm[0][0] === "마른풀" && me.inv["부싯돌"] ? "부싯돌은 있는데 불쏘시개가 없다" : "라이터도 부싯돌도 없다"}. 밤이 오기 전에 불 피울 ${lm[0][0]}부터 챙겨 두자">${iconImg("__fire", "gic")}${iconImg(lm[0][0], "gic")}</div>`; }
    if (ns && ns.craft) { GUIDE.craft = ns.craft; setCraftHint(ns.craft); return `<div class="gt" title="불 피울 것이 없다. ${ns.craft}부터 만들어 두자">${iconImg("__fire", "gic")}${iconImg(ns.craft, "gic")}</div>`; }
  }
  const nightSafe = !!(litFire && (!cur || !cur.night));
  {   // 재미 시험 33: 한파 날 오후 내내 180m 밖에서 사슴을 쫓다 해 질 녘에 돌아오니 땔감이 없어 밤새 불이 꺼지고 얼어 쓰러져 호랑이 → 겨울엔 해 지기 10분 전 집 불 땔감부터
    const hf = winterWoodShort(m, me);
    if (hf) {
      const axe = me.inv["돌도끼"] || me.inv["구리 도끼"] || me.inv["쇠도끼"], tr0 = nearestRes("tree", axe ? 2 : 1, 200), tr = tr0 && axe ? Object.assign(tr0, { want: "장작" }) : tr0;   // 도끼가 있으면 장작(가지 넷 몫)을 팬다: 가지만 주워서는 가방(24칸)이 차기만 했다
      if (tr && dist(tr.x, tr.y, hf[1], hf[2]) > 60 && m.dusk < 300) GUIDE.target = { x: hf[1], y: hf[2], kind: "fire" };   // 재미 시험 76: 불에서 60m 를 경계로 "먼 나무"↔"불로"를 1분 오갔다 (60m 안팎을 넘나듦) → 해 질 무렵에만 먼 나무를 그만둔다
      else if (tr) GUIDE.target = tr;
      if (GUIDE.target) { setCraftHint(null); return `<div class="gt" title="겨울 해가 짧다. 해 지기 전에 집 불가에 밤새 땔 나무부터 해 두자${S.wx.hanpa ? " (한파라 곱절로)" : ""}">${iconImg("__moon", "gic")}${iconImg("나뭇가지", "gic")}</div>`; }
    }
  }
  const eveFire = !m.night && (m.dark || 0) > 0.2 && (m.dark || 0) < 0.6 && (!cur || !cur.night) && nearFire(30, true), evePl = (eveFire && eveFire[5]) || {};
  if (eveFire) {   // 재미 시험 80: 해 질 녘 가지를 한 짐 해 놓고 가방이 차 나무 곁에 서 있다 불이 꺼졌다 → 든 땔감은 어두워지기 전에 장작더미로
    const pileF = eveFire[3] + (evePl["장작"] || 0) * 240 + (evePl["나뭇가지"] || 0) * 60, inF = (me.inv["장작"] || 0) * 240 + (me.inv["나뭇가지"] || 0) * 60, goal = S.wx && S.wx.hanpa ? 3000 : 1500;
    if (pileF < goal && inF > 0 && (bagFull(me) || pileF + inF >= goal)) {
      GUIDE.eveWood = null; GUIDE.target = { x: eveFire[1], y: eveFire[2], kind: "fire", want: "장작더미에 " + (me.inv["장작"] ? "장작" : "나뭇가지") };
      return `<div class="gt" title="해가 진다. 해 온 땔감을 장작더미에 쌓아 두자 (불이 꺼지면 호랑이가 온다)">${iconImg("__moon", "gic")}${iconImg("나뭇가지", "gic")}</div>`;
    }
  }
  if (eveFire && eveFire[3] + (evePl["장작"] || 0) * 240 + (evePl["나뭇가지"] || 0) * 60 + (me.inv["장작"] || 0) * 240 + (me.inv["나뭇가지"] || 0) * 60 < (S.wx && S.wx.hanpa ? 3000 : 1500) && !bagFull(me)) {   // 한파 전날·한파엔 곱절 (431장)   // 해 질 녘인데 밤새 땔 것이 모자라다: 어두워지기 전에 가까운 나무에서 땔감부터
    const stW = myStructs().find((st) => st[1] === "창고" && ((st[5] || {})["장작"] || (st[5] || {})["나뭇가지"]) && dist(st[2], st[3], eveFire[1], eveFire[2]) < 30);
    const tr = !stW && nearestRes("tree", 1, 30);
    if (stW || tr) {
      GUIDE.target = stW ? { x: stW[2], y: stW[3], kind: "struct", want: (stW[5]["장작"] ? "장작" : "나뭇가지") + " 꺼내" } : tr;
      if (tr && (!GUIDE.eveWood || GUIDE.eveWood.id !== tr.id)) GUIDE.eveWood = { id: tr.id, t: Date.now() };
      return `<div class="gt" title="밤새 땔 것이 모자라다. 어두워지기 전에 땔감을 챙기자 (불이 꺼지면 호랑이가 온다)">${iconImg("__moon", "gic")}${iconImg("나뭇가지", "gic")}</div>`;
    }
  }
  // 겨울 불가: 덜 녹은 채 나서면 오가다 다시 얼어 되돌아온다. 넉넉히 녹이고 간다 (run34 183일째: 체온 20 언저리로 불가와 먼 덤불을 오가다 굶어 죽음)
  const warmGoal = S.wx && S.wx.hanpa ? 75 : 55;   // 재미 시험 32: 한파 날 체온 61로 35m 밖 풀을 뜯다 18까지 식고 불은 꺼져 얼어 죽음 (마을 사람 아홉도)
  if (S.wx && S.wx.season === "겨울" && me.safe === "fire" && me.warmth < warmGoal && me.hunger >= 1 && !(cur && cur.night) && S.pos) {
    setCraftHint(null); GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true };
    return `<div class="gt" title="겨울엔 나서기 전에 불 곁에서 몸을 넉넉히 녹이자 (체온 ${Math.round(me.warmth)}/${warmGoal})${S.wx && S.wx.hanpa ? " · 한파다" : ""}">${iconImg("__fire", "gic")}</div>`;
  }
  // 추위: 몸이 많이 식으면 불 곁에서 녹이기가 먼저 (겨울엔 낮에도 식는다)
  if (me.warmth < (S.wx && S.wx.hanpa ? 45 : 30) && (!cur || (cur.ch || 1) > 1 || me.warmth < 20) && !(me.safe === "fire" || (me.safe === "shelter" && me.warmth >= (nightish ? 8 : 15) && (nightish || (!nearFire(40, true) && !(nearFire(20, false) && !lightMissing(me).length)))))   // 낮에 곁(40m)에 타는 불이 있으면 천막에 머물지 말고 불가로 (run34 303일째: 체온 19로 풀 천막에서 사냥을 나서다 빙판에 일곱 번 넘어짐)   // 첫 장이어도 얼어 가면, 지붕 삭은 집 안이어도 체온 15 밑이면 타는 불로 (run34 63일째 얼어 죽음 두 번)
      && !(nightish && me.safe === "wreck" && !nearFire(20, true))) {   // 밤에 열차 칸에 있으면 먼 불가로 어둠을 건너지 않는다 (오가다 호랑이를 만난다)
    const wf = nearFireSide(400, true);   // 재미 시험: r34 열일곱째 겨울 첫날 살얼음에 빠져 강 건너에 갇힌 채 건너편 불만 가리켜 "강 얼음이 얇다"로 서서 얼어 죽음 → 이쪽 불, 없으면 여기에 모닥불
    const uf = !wf && nearFireSide(400, false);
    const ufFar = uf && nightish && S.pos && dist(uf[1], uf[2], S.pos.x, S.pos.y) > 80;   // run34 311일째 밤: 폭우에 풀 천막이 무너져 체온 20, 354m 밖 꺼진 불로 어둠을 건너다 호랑이 → 곁에서 모닥불 자리를 새로 만든다
    if (!wf && (!uf || ufFar) && canCraft("모닥불 자리")) { GUIDE.craft = "모닥불 자리"; setCraftHint("모닥불 자리"); return `<div class="gt" title="몸이 덜덜 떨린다. 여기에 모닥불 자리를 만들어 불을 피우자">${iconImg("__fire", "gic")}</div>`; }
    if (!wf && ufFar && !lightMissing(me).length) { const ph = pitHere(me); if (ph) return ph; const ntf = nightTorch(me); if (ntf) return ntf; }
    if (uf && nightish && me.warmth > 15 && tigerLurkDark(me) && (me.safe === "shelter" || me.safe === "wreck") && S.pos) { const t0 = fireTarget(uf, me); if (t0 && dist(t0.x, t0.y, S.pos.x, S.pos.y) > 2.5) { const nt = nightTorch(me); if (nt) return nt; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: sleepWant(), strict: true }; return `<div class="gt" title="몸이 떨리지만 호랑이가 어둠 속을 맴돈다. 날이 밝을 때까지 안에서 버티자">${iconImg("__moon", "gic")}</div>`; } }   // run34 393일째 새벽: 체온 29에 땔감 하러 3m 나무로 나섰다 호랑이에게
    if (uf && !lightMissing(me).length) { setCraftHint(null); GUIDE.target = fireTarget(uf, me); GUIDE.fuelTripT = Date.now(); return `<div class="gt" title="몸이 덜덜 떨린다. 꺼진 불을 다시 붙이자">${iconImg("__fire", "gic")}</div>`; }
    if (nightish && me.safe !== "shelter" && S.pos) {   // 재미 시험 55: 집 5m 곁 울타리 안에서 자다 식어 36m 밖 불가로 어둠을 건너다 호랑이 → 코앞 집이 더 가까우면 집 안으로
      const hn = myStructs().filter((st) => recipes[st[1]] && recipes[st[1]].home && dist(st[2], st[3], S.pos.x, S.pos.y) < 20).sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0];
      if (hn && (!wf || dist(wf[1], wf[2], S.pos.x, S.pos.y) > dist(hn[2], hn[3], S.pos.x, S.pos.y) + 10)) { setCraftHint(null); GUIDE.target = { x: hn[2], y: hn[3], kind: "struct", want: sleepWant(), strict: true }; return `<div class="gt" title="몸이 식었다. 어두운 밤길은 위험하니 코앞 ${hn[1]} 안으로 들어가자">${iconImg("__moon", "gic")}</div>`; }
    }
    if (wf && nightish && me.safe !== "fire") { const nt = nightTorch(me); if (nt) return nt; }   // run34 174일째: 체온 15에 풀 천막을 나서 37m 불가로 가다 호랑이
    if (wf) { setCraftHint(null); GUIDE.target = { x: wf[1], y: wf[2], kind: "fire" }; return `<div class="gt" title="몸이 덜덜 떨린다. 불 곁에서 녹이자${me.inv["가죽옷"] ? "" : " (가죽옷이 있으면 덜 춥다)"}">${iconImg("__fire", "gic")}</div>`; }
    const hm = myStructs().find((st) => recipes[st[1]] && recipes[st[1]].home);   // 타는 불이 없고 불도 못 붙이면: 따뜻한 집 안으로, 아니면 불붙일 것부터 챙긴다
    if (hm && ((recipes[hm[1]].home || {}).tier || 1) >= 2) { setCraftHint(null); GUIDE.target = { x: hm[2], y: hm[3], kind: "struct" }; return `<div class="gt" title="몸이 덜덜 떨린다. 집 안으로 들어가 녹이자">${iconImg(hm[1], "gic")}</div>`; }
    const lmc = uf && lightMissing(me)[0], nsc = lmc && nextStepFor(lmc[0]);   // 불붙일 것이 없으면 그것부터 찾아 나선다 (run34 253일째: 라이터 가스가 떨어진 채 꺼진 불 곁에 서서 얼어 죽음)
    if (nsc && (nsc.target || nsc.craft)) { GUIDE.target = nsc.target || null; if (nsc.craft) { GUIDE.craft = nsc.craft; setCraftHint(nsc.craft); } else setCraftHint(null); return `<div class="gt" title="몸이 덜덜 떨린다. 불붙일 ${lmc[0]}부터 챙기자">${iconImg(lmc[0], "gic")}${iconImg("__fire", "gic")}</div>`; }
    if (uf) { setCraftHint(null); GUIDE.target = fireTarget(uf, me); return `<div class="gt" title="몸이 덜덜 떨린다. 불붙일 것을 챙겨 꺼진 불을 다시 붙이자">${iconImg("__fire", "gic")}</div>`; }
  }
  if (S.pos && me.bdtWarn) {   // 439장 산적: 무기에 방패·갑옷까지 있으면 맞서고, 조가비가 있으면 내주고, 없으면 뛰어 달아난다
    const bw = me.bdtWarn, wp = ["청동 검", "돌창", "쇠도끼", "구리 도끼", "돌도끼"].some((k) => me.inv[k]), strong = wp && me.hp > 60 && (me.inv["방패"] || me.inv["가죽 갑옷"]);
    setCraftHint(null);
    if (strong) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true, want: "산적과 맞서기" }; return `<div class="gt" title="산적이다! 창과 방패로 맞서자">${iconImg("방패", "gic")}</div>`; }
    if ((me.inv["조가비"] || 0) > 0) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true, want: "조가비 내주기" }; return `<div class="gt" title="산적이다! 다치느니 조가비를 내주자">${iconImg("조가비", "gic")}</div>`; }
    const ang = Math.atan2(S.pos.y - bw[1], S.pos.x - bw[0]); GUIDE.target = { x: S.pos.x + Math.cos(ang) * 45, y: S.pos.y + Math.sin(ang) * 45, kind: "spot", strict: true, run: true };
    return `<div class="gt" title="산적이다! 뛰어서 따돌리자">${iconImg("__hand", "gic")}</div>`;
  }
  if (S.pos && me.lynxWarn) {   // 432장 스라소니: 나뭇가지 위 노란 눈. 횃불을 들거나, 나무에서 등지고 물러선다
    const nt = nightTorch(me); if (nt) return nt;
    const lw = me.lynxWarn, ang = Math.atan2(S.pos.y - lw[1], S.pos.x - lw[0]), lf = nearFire(40, true), tx = lf && dist(lf[1], lf[2], S.pos.x, S.pos.y) < 30 ? lf[1] : S.pos.x + Math.cos(ang) * 16, ty = lf && dist(lf[1], lf[2], S.pos.x, S.pos.y) < 30 ? lf[2] : S.pos.y + Math.sin(ang) * 16;
    setCraftHint(null); GUIDE.target = { x: tx, y: ty, kind: "spot", strict: true };
    return `<div class="gt" title="나뭇가지 위에서 노란 눈이 번뜩인다! 스라소니다. 나무에서 물러서자">${iconImg("스라소니 가죽", "gic")}</div>`;
  }
  if (S.pos && S.animals && me.safe !== "fire" && !(cur && cur.id === "bearhunt" && ((me.inv["화살"] || 0) + (me.inv["깃 화살"] || 0)) > 0)) {   // 깨어 있는 반달곰이 코앞이면 하던 일을 두고 물러선다 (run34 217일째: 곰에 한 대 맞고도 그 자리에서 풀 천막 재료를 모으다 쓰러짐)
    const bw = S.animals.find((a) => a[1] === "bear" && !a[5] && dist(a[2], a[3], S.pos.x, S.pos.y) < ((S.balance || {})["bear.charge_range"] ?? 5) + (me.hp < 100 || GUIDE.bearT > Date.now() ? 20 : 7));   // 재미 시험 57: 맞고 물러선 곰이 12m 밖에 서면 그 자리에서 다시 풀을 뜯다 또 맞았다 → 다쳤으면 25m 까지 물러선다
    if (bw) GUIDE.bearT = Date.now() + 20000;
    if (bw) { const ang = Math.atan2(S.pos.y - bw[3], S.pos.x - bw[2]); setCraftHint(null); GUIDE.target = { x: S.pos.x + Math.cos(ang) * 30, y: S.pos.y + Math.sin(ang) * 30, kind: "spot", strict: true }; return `<div class="gt" title="반달곰이 코앞이다! 하던 일을 두고 천천히 물러서자">${iconImg("곰가죽", "gic")}</div>`; }
  }
  if (S.pos && S.wx && S.wx.season === "가을" && (m.dark || 0) < ((S.balance || {})["wasp.dusk"] ?? 0.35) && !(cur && cur.id === "waspburn" && me.torch > 0)) {   // 말벌집 곁(204장): 서성이지 말고 물러선다. 어두우면 벌이 굼떠 안 쏘인다 (run34 178일째: 말벌집 곁 풀 천막을 밤새 들락날락하다 호랑이)
    const nr = (S.balance || {})["wasp.near"] ?? 2.5; let wr = null;
    for (const [, rs] of S.buckets) { for (const r of rs) if (Math.abs(r.x - S.pos.x) < nr + 1 && Math.abs(r.y - S.pos.y) < nr + 1 && waspActive(r) && dist(r.x, r.y, S.pos.x, S.pos.y) < nr + 0.6) { wr = r; break; } if (wr) break; }
    if (wr) { const d = Math.max(0.3, dist(wr.x, wr.y, S.pos.x, S.pos.y)); setCraftHint(null); GUIDE.target = { x: wr.x + (S.pos.x - wr.x) / d * (nr + 3), y: wr.y + (S.pos.y - wr.y) / d * (nr + 3), kind: "spot", strict: true }; return `<div class="gt" title="윙윙- 말벌집 곁이다. 물러서자">${iconImg("말벌집", "gic")}</div>`; }
  }
  if (S.pos && S.wx && S.wx.whirl && me.safe !== "shelter") {   // 470장 회오리바람: 곁(12m)에 오면 바람 반대쪽으로 비켜선다
    const wh = S.wx.whirl, d = dist(wh[0], wh[1], S.pos.x, S.pos.y);
    if (d < 12) { const k = Math.max(d, 0.5); setCraftHint(null); GUIDE.target = { x: S.pos.x + (S.pos.x - wh[0]) / k * (17 - d), y: S.pos.y + (S.pos.y - wh[1]) / k * (17 - d), kind: "spot", strict: true }; return `<div class="gt" title="흙먼지 회오리바람이 다가온다! 휘말리지 않게 비켜서자">${iconImg("마른풀", "gic")}</div>`; }
  }
  if (S.pos && S.wx && S.wx.w === "storm" && me.safe !== "shelter") {   // 벼락이 먼저: run34 334일째 폭우에 배고픔·돌 줍기 안내가 나무 곁(0.4m) 무덤가에 세워 둬 벼락 두 번에 죽음 (아래 폭우 나무 피하기까지 닿지 못했다)
    const R = ((S.balance || {})["bolt.splash"] ?? 3.5) + 1.5; let vx = 0, vy = 0, close = false;
    const bx = S.pos.x / 20 | 0, by = S.pos.y / 20 | 0;
    for (let i = bx - 1; i <= bx + 1; i++) for (let j = by - 1; j <= by + 1; j++) for (const r of S.buckets.get(i + "," + j) || []) {
      if (r.kind !== "tree") continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d > R + 3) continue;
      if (d < R) close = true; const k = Math.max(d, 0.3); vx += (S.pos.x - r.x) / k / k; vy += (S.pos.y - r.y) / k / k;
    }
    if (close) {
      const n = Math.hypot(vx, vy) || 1; setCraftHint(null);
      GUIDE.target = { x: S.pos.x + vx / n * (R + 2), y: S.pos.y + vy / n * (R + 2), kind: "spot", strict: true };
      return `<div class="gt" title="천둥이 운다! 큰 나무 곁엔 벼락이 떨어진다. 나무에서 떨어지자">${iconImg("벼락부적", "gic")}</div>`;
    }
  }
  // 배고픔: 할 일보다 먹는 게 먼저 (먹을 게 있으면 먹으라고, 없으면 열매 덤불로)
  const hl = me.hp < 50 ? 45 : 30;   // 다쳐 있으면 배를 40 넘게 채워야 체력이 돈다 (run34 300일째: 배 25~35에 체력 6으로 반나절)
  const food = me.hunger < (nightish ? 50 : hl) && (foods.find((it) => !["생고기", "콩", "조"].includes(it) && !riskyBite(it, me) && me.inv[it]) || (me.hunger < 15 && foods.find((it) => it !== "생고기" && !riskyBite(it, me) && me.inv[it])) || (me.hunger < 1 && me.hp < 70 && me.inv["생고기"] && !nearFire(6, true) && "생고기"));   // 굶어 죽게 됐는데 구울 불이 없으면 날고기라도 (run34 171일째 밤)   // 씨로 쓸 콩·조는 정말 배고플 때만
  const starving = me.hunger < 1 && me.hp < 22;   // run34 215일째: 열차 칸에서 체력 40에 어둠 속 24m 덤불로 나섰다 호랑이 (새벽까지 버틸 만했다). 이대로면 굶어 죽는다: 밤이라도 먹을 것을 찾아 나선다 (60이면 아침까지 버틸 수 있는데 어둠 속 덤불로 나섰다 호랑이, run34 171일째)
  const outOfLight = (t) => nightish && !starving && t && ((tigerLurkDark(me) && S.pos && dist(t.x, t.y, S.pos.x, S.pos.y) > 2.5) || !(nearPantry && t.kind === "struct" && dist(t.x, t.y, S.pos.x, S.pos.y) < 15) && !(litFire && me.safe === "fire" && dist(t.x, t.y, litFire[1], litFire[2]) <= (litFire[6] || 8) - 2.5 - (t.kind === "struct" ? INTERACT.reach : 0)));   // 창고는 손 닿는 거리에 서니 그만큼 더 안쪽이어야   // 밤엔 불빛 안에 있을 때 불빛 안의 것만 (열차 칸·집에서 나서지 않는다)   // 불빛 가장자리는 위험하다 (손 닿는 거리만큼 안쪽)
  const full = me.hunger < hl && !food && bagFull(me);
  let unload = full && unloadTarget(me);   // 재미 시험 65: r34 88일째 겨울 저녁 가방이 꽉 찬 채 저녁거리 덤불("더 들 수 없다")과 짐 풀기를 1초마다 오감 → 덤불은 가방에 자리가 있을 때만
  if (outOfLight(unload)) unload = null;   // 밤엔 창고까지 짐 풀러 나가지 않는다 (먹을 것도 아침에)
  // 창고에 쌓아 둔 먹을거리가 있으면 그것부터 (덤불까지 헤매지 않게). 씨로 쓸 조·콩은 정말 배고플 때만
  const readyN = foods.reduce((a, k) => a + (["콩", "조", "생고기", "씨앗"].includes(k) ? 0 : (me.inv[k] || 0)), 0);   // run34 314일째 여름밤: 배 35에 열매 하나만 들고 밤을 맞아 새벽에 굶어 죽음 → 하나로는 모자라면 저녁거리를 더
  const supper = !food && !unload && me.hunger < 60 && ((m.dark || 0) > 0.25 || (m.tod || 0) > 1650) && !m.night && me.hunger + readyN * 25 < 75;   // run34 387일째 여름: 해가 길어 20시까지 90m 밖을 돌다 배 27로 밤을 맞아 굶주림 → 새벽 덤불길 호랑이. 17시부터 저녁거리를   // 해 질 녘: 밤에 먹을 것을 미리 가방에 (밤엔 불빛 밖 창고에 못 간다)
  GUIDE.eveKeep = !!(((m.dark || 0) > 0.25 || (m.tod || 0) > 1650 || m.night) && !(me.hunger >= 75 && readyN >= 2));   // 저녁엔 밤에 먹을 것 둘을 창고에 도로 넣지 않는다 (hud 넣기 단추)
  let pantry = (me.hunger < hl || (supper && !bagFull(me))) && !food && !unload && (() => { for (const st of myStructs()) { if (st[1] !== "창고" || dist(st[2], st[3], S.pos.x, S.pos.y) > 80) continue; const it = foods.find((k) => (st[5] || {})[k] && (!["콩", "조", "생고기"].includes(k) || me.hunger < 15) && !riskyBite(k, me)); if (it) return { x: st[2], y: st[3], kind: "struct", want: it + " 꺼내", item: it }; } return null; })();   // 재미 시험: 못 먹을 날고사리를 꺼냈다가 가방이 차 도로 넣기를 반나절
  const hungryNight = me.hunger < 1 && me.hp < 70 && S.pos && !tigerLurkDark(me), hnOk = (t) => hungryNight && t && dist(t.x, t.y, S.pos.x, S.pos.y) < 25;   // 재미 시험 59: 여름밤 움막에서 배 0으로 체력이 시간마다 25씩 빠져 굶어 죽었다 (r34 72일째, 이웃·덤불이 10~20m). 체력 70 아래면 호랑이 기척 없을 때 25m 안 창고·덤불·이웃까지는 나선다
  if (outOfLight(pantry) && !hnOk(pantry)) pantry = null;   // 밤엔 불빛 밖 창고로도 내보내지 않는다
  {   // 재미 시험 112: r34 열째 사람 여름 이틀 내내 배 25~60 으로 이웃에게 밥을 청하고 빈 덤불을 돌았다 (활·생고기를 든 채) → 날것은 불에 구워 먹고, 낮엔 활·창으로 짐승을 잡자
    const rawK = !food && !pantry && me.hunger < hl && !(me.act && me.act[0] === "sleep") && ["생고기", "물고기"].find((k) => me.inv[k]), cookR = rawK === "물고기" ? "구운 물고기" : "구운 고기";
    if (rawK && recipes[cookR] && knowsRecipe(cookR)) {
      if (canCraft(cookR) && !placeBlocked(cookR)) { GUIDE.craft = cookR; setCraftHint(cookR); return `<div class="gt" title="${esc(`배가 고프다. ${rawK}를 불에 구워 먹자 (만들기${isTouch ? "" : " C"}에서 ${cookR})`)}">${iconImg("__eat", "gic")}${iconImg(cookR, "gic")}</div>`; }
      const lf = nearFire(daytime ? 80 : 30, true), lt = lf && { x: lf[1], y: lf[2], kind: "fire" };
      if (lt && !outOfLight(lt)) { setCraftHint(null); GUIDE.target = lt; return `<div class="gt" title="${esc(`배가 고프다. 불가로 가서 ${rawK}를 구워 먹자`)}">${iconImg("__eat", "gic")}${iconImg(cookR, "gic")}</div>`; }
    }
    const weapon = me.inv["활"] && (me.inv["화살"] || 0) > 0 ? "활" : me.inv["돌창"] ? "돌창" : null;
    if (daytime && !rawK && !food && !pantry && me.hunger < hl && weapon && !bagFull(me) && !(me.act && me.act[0] === "sleep") && !nearestRes("bush", 1, 40)) {
      const gi = groundItem("생고기", 40);   // 잡아 둔 고기부터 줍는다
      if (gi) { setCraftHint(null); GUIDE.target = gi; return `<div class="gt" title="배고프다. 잡은 짐승의 생고기를 줍자">${iconImg("생고기", "gic")}</div>`; }
      const at = animalTarget(["deer", "rabbit"]);
      if (at && at.aid && S.pos && dist(at.x, at.y, S.pos.x, S.pos.y) < 120) { setCraftHint(null); GUIDE.target = at; return `<div class="gt" title="${esc(`배가 고프다. 곁에 열매가 없으니 ${weapon === "활" ? "활로" : "돌창으로"} 짐승을 잡아 구워 먹자`)}">${iconImg("__eat", "gic")}${iconImg(weapon, "gic")}</div>`; }
    }
  }
  let share = me.hunger < Math.min(30, (S.balance || {})["dj.hungry"] ?? 50) && !food && !pantry && (() => { let best = null, bd = 150; for (const st of S.structs) { if (st[1] !== "나눔 뒤주" || !foods.some((k) => (st[5] || {})[k])) continue; const d = dist(st[2], st[3], S.pos.x, S.pos.y); if (d < bd) { bd = d; best = { x: st[2], y: st[3], kind: "struct", want: "뒤주에서" }; } } return best; })();   // 나눔 뒤주 (323장): 가방이 차도 그 자리에서 먹는다
  if (outOfLight(share)) share = null;
  let beg = !share && me.hunger < 30 && !food && !pantry && (() => { const q = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2) && !(me.hsToday || []).includes(q[0])).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0]; return q && dist(q[1], q[2], S.pos.x, S.pos.y) < 40 ? { x: q[1], y: q[2], kind: "person", pid: q[0], want: "밥 한 술" } : null; })();   // run34 234일째: 겨울에 갓 온 사람이 이웃 곁에 붙어 있으면서 굶어 죽었다 → 밥 한 술 청하기 (287장)
  if (outOfLight(beg) && !(me.safe === "group" && dist(beg.x, beg.y, S.pos.x, S.pos.y) < 6) && !hnOk(beg)) beg = null;
  let bush = (me.hunger < hl || supper) && !food && !unload && !pantry && !bagFull(me) && !(nightish && !litFire && !starving && !hungryNight) && nearestRes("bush", 1, me.hunger < 15 ? 600 : me.hunger < 30 || (supper && me.hunger < 45) ? 160 : 60);   // 해 질 녘 배가 덜 찼으면 가까운 덤불에서 저녁거리를 (run34 100일째)   // 아주 배고프면 멀리까지
  if (outOfLight(bush) && !hnOk(bush)) bush = null;   // 밤엔 불빛 밖 덤불로 내보내지 않는다 (호랑이). 배고픔은 아침까지 버틴다
  let glean = !share && !food && !pantry && me.hunger < hl && !bagFull(me) && me.isk && me.isk[0] && dist(me.isk[0][1], me.isk[0][2], S.pos.x, S.pos.y) < 60 ? { x: me.isk[0][1], y: me.isk[0][2] + 2, kind: "spot", want: "이삭 줍기" } : null;   // 560장: 남의 밭 흘린 이삭이 가까우면 밥 청하기보다 먼저
  if (outOfLight(glean) && !hnOk(glean)) glean = null;
  if (glean) beg = null;
  if ((food || pantry || bush || unload || share || beg || glean) && !(me.act && me.act[0] === "sleep" && !(food && me.hunger < 12) && !(hungryNight && (pantry || beg || bush)))) {   // 자다가도 배가 아주 고프면 가방 것을 먹는다   // 근처에 먹을 게 없으면 하던 안내를 그대로 (멈추지 않게)
    setCraftHint(null);
    if (!food) GUIDE.target = share || glean || beg || unload || pantry || bush;
    if (!food && (m.night || (m.dark || 0) > 0.6) && GUIDE.target && dist(GUIDE.target.x, GUIDE.target.y, S.pos.x, S.pos.y) > 8) { const keep = GUIDE.target, nt = nightTorch(me); if (nt) return nt; GUIDE.target = keep; }   // run34 264일째: 굶주려 밤에 18m 덤불로 나서며 횃불 2개·라이터를 두고 맨손으로 가다 호랑이
    const tip = food ? `배가 고프다. ${food} 먹기 (행동 단추)` : share ? "배가 고프다. 누구든 열 수 있는 나눔 뒤주에서 한 끼 꺼내 먹자" : glean ? `배가 고프다. ${me.isk[0][5]}네 밭에 흘린 ${me.isk[0][4]} 이삭을 줍자` : beg ? "배가 고프다. 곁의 이웃에게 밥 한 술 청하자" : unload ? "배가 고픈데 가방이 꽉 찼다. 짐을 장작더미나 창고에 두고 열매를 따자" : pantry ? josa(me.hunger < 30 ? `배가 고프다. 창고에 둔 ${pantry.item}을(를) 꺼내 먹자` : `해가 진다. 밤에 먹을 ${pantry.item}을(를) 창고에서 챙겨 두자`) : "배가 고프다. 열매 덤불에서 열매를 따 먹자";
    return `<div class="gt" title="${esc(tip)}">${iconImg("__eat", "gic")}${iconImg(food || (pantry && pantry.item) || "열매", "gic")}</div>`;
  }
  {   // 재미 시험 81: 망태기(가방 +칸)를 창고에 넣어 둔 채 가방이 차기만 했다 → 낮에 곁(80m) 내 창고에 있으면 도로 멘다
    const mt = !me.inv["망태기"] && !bagFull(me) && !m.night && (m.dark || 0) < 0.45 && S.pos && myStructs().find((st) => st[1] === "창고" && (st[5] || {})["망태기"] && dist(st[2], st[3], S.pos.x, S.pos.y) < 80);
    if (mt) { setCraftHint(null); GUIDE.target = { x: mt[2], y: mt[3], kind: "struct", want: "망태기" }; return `<div class="gt" title="창고에 둔 망태기를 도로 메자. 가방에 더 들 수 있다">${iconImg("망태기", "gic")}</div>`; }
  }
  {   // 재미 시험: r34 172일째 길든 개가 굶어 "낑낑댄다"만 18번 뜨고 먹이 주라는 안내가 없었다 (굶은 개는 호랑이에 안 짖고 이틀 뒤 떠난다) → 뼈·고기를 들었으면 주러 가자
    const dg = myDog(), food = dg && (dg[6] & 2) && !(dg[6] & 8) && DOG_FOODS.find((it) => me.inv[it]), dd = dg && dist(dg[1], dg[2], S.pos.x, S.pos.y);
    if (food && dd < (nightish ? 12 : 60)) { setCraftHint(null); GUIDE.target = { x: dg[1], y: dg[2], kind: "dog", did: dg[0], want: "에게 " + food }; return `<div class="gt" title="${josa(`${dg[7] || "개"}이(가) 배고파 낑낑댄다. ${food}을(를) 주자 (굶기면 호랑이에게 안 짖고 떠난다)`)}">${iconImg("__dog", "gic")}</div>`; }
    const dWeapon = me.inv["활"] && (me.inv["화살"] || 0) > 0 ? "활" : me.inv["돌창"] ? "돌창" : null;
    if (dg && (dg[6] & 2) && !(dg[6] & 8) && !food && daytime && !m.night && (m.dark || 0) <= 0.1 && dWeapon && !bagFull(me) && !(me.act && me.act[0] === "sleep")) {   // 재미 시험 118: 줄 먹이가 없으면 "낑낑댄다"만 5분에 13번 → 낮엔 짐승을 잡아 고기를 주자. run34 544일째: 새벽 어스름(어둠 ≤0.45)에 개 먹이 사냥 나갔다 호랑이에게 → 환한 낮(≤0.1)에만
      const gi = groundItem("생고기", 40) || groundItem("뼈", 40);   // 잡아 둔 고기부터 줍는다
      if (gi) { setCraftHint(null); GUIDE.target = gi; return `<div class="gt" title="${esc(josa(`${dg[7] || "개"}이(가) 배고파 낑낑댄다. 잡은 짐승의 ${gi.item}를 줍자`))}">${iconImg(gi.item, "gic")}</div>`; }
      const now = Date.now(), dh = GUIDE.dogHunt || (GUIDE.dogHunt = { t0: 0, last: 0, off: 0, at: null });   // run34 532~537일째: 달아나는 사슴(120m 안팎)을 쫓는 안내와 "창고 하나 더 짓자"가 1초마다 뒤바뀌어 닷새를 맴돌았다 → 한번 쫓으면 15초는 그대로, 3분 쫓아 못 잡으면 10분 쉰다
      let at = now < dh.off ? null : animalTarget(["deer", "rabbit"]);
      if (at && at.aid && dist(at.x, at.y, S.pos.x, S.pos.y) < 120) { if (now - dh.last > 20000) dh.t0 = now; dh.last = now; dh.at = at; } else if (now >= dh.off && now - dh.last < 15000 && dh.at) at = dh.at;
      if (at && dh.t0 && now - dh.t0 > 180000) { dh.off = now + 600000; dh.t0 = 0; dh.at = null; at = null; }
      if (at && at.aid && dist(at.x, at.y, S.pos.x, S.pos.y) < 120) { setCraftHint(null); GUIDE.target = at; return `<div class="gt" title="${esc(josa(`${dg[7] || "개"}이(가) 배고파 낑낑댄다. ${dWeapon === "활" ? "활로" : "돌창으로"} 짐승을 잡아 고기를 주자`))}">${iconImg("생고기", "gic")}</div>`; }
    }
  }
  if (!cur) { setCraftHint(null); return null; }
  // 가리킬 곳
  if (cur.fire === "unlit") { const f = nearFire(60, false); if (f) GUIDE.target = fireTarget(f, me); }   // 탈 것이 없는 불 자리면 가지부터
  else if (cur.res && !(cur.fire === "lit" && (me.inv["나뭇가지"] || 0) >= 4)) GUIDE.target = nearestRes(cur.res) || (!m.night && (m.dark || 0) < 0.3 ? nearestRes(cur.res, 1, 400) : null);   // 재미 시험 9: 80m 밖 강가 진흙을 못 찾아 하루 내내 마른풀만 뜯었다
  else if (cur.fire === "lit") {   // 재미 시험 43: 가지 13개를 들고 60m 안에 타는 불이 없어 반나절을 "야호"만 외쳤다 → 낮엔 더 먼 타는 불, 없으면 꺼진 불을 다시 붙이러
    const f = nearFire(60, true) || (!m.night && (m.dark || 0) < 0.3 ? nearFire(400, true) : null);
    if (f) GUIDE.target = { x: f[1], y: f[2], kind: "fire" };
    else { const u = nearFire(200, false); if (u) GUIDE.target = fireTarget(u, me); }
  }
  const flimsy = cur.id === "dream" && (() => { const h = homeStruct(); return !!(h && recipes[h[1]] && recipes[h[1]].home && recipes[h[1]].home.storm_break > 0); })();   // 재미 시험 10: 첫날 밤 불 없는 풀 천막에서 자다 폭우에 무너져 호랑이에게 받혔다
  if (cur.id === "dream" && (!["fire", "shelter", "wreck", "fence"].includes(me.safe) || (flimsy && me.safe === "shelter" && !me.act && (m.dark || 0) < 0.6))) { const f = nearFire(3000, true), h = homeStruct(), dF = f ? dist(f[1], f[2], S.pos.x, S.pos.y) : 1e9, dH = h ? dist(h[2], h[3], S.pos.x, S.pos.y) : 1e9; if (f && (dF <= dH || (flimsy && dF < dH + 120))) GUIDE.target = { x: f[1], y: f[2], kind: "fire" }; else if (h) GUIDE.target = { x: h[2], y: h[3], kind: "spot", want: sleepWant(), strict: true }; }   // 낮에 집·가판 일로 멀리 나갔어도 해 질 녘엔 불가로 (재미 시험: 125m 밖에서 해가 져 첫날 밤 호랑이)
  else if (cur.id === "dream" && (m.dark || 0) > 0.45) GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: sleepWant() };   // 불 곁이면 바로 눈 붙이기 (E가 불 넣기로 가지 않게)
  if (cur.id === "greet" && S.pos) { // 가장 가까운 낯선 사람을 가리킨다
    let bd = 120; for (const q of curPeople()) { if (q[0] === me.id || !/^낯선 /.test(q[5]) || (q[4] & 2)) continue; const d = dist(q[1], q[2], S.pos.x, S.pos.y); if (d < bd) { bd = d; GUIDE.target = { x: q[1], y: q[2], kind: "person", pid: q[0], want: "에게 인사하기" }; } }   // want: 곁 사람의 다른 단추(밥 한 술·숨바꼭질)를 먼저 누르며 세 시간 서 있던 일 (run34 287일째)
  }
  if (cur.animal && S.pos) { // 가장 가까운 짐승
    const at = animalTarget(cur.animal);   // 재미 시험: r34 열일곱째 겨울 첫날 활 사냥이 살얼음 건너 토끼를 골라 빠짐 → 강·큰물·벼락을 따지는 animalTarget 으로
    if (at && (at.aid || !GUIDE.craft)) GUIDE.target = at; // 안 보이면 자취를 따라간다
  }
  if (cur.item && S.pos) { // 바라는 물건이 땅에 떨어져 있으면 (잡은 짐승의 가죽 등) 그것부터 줍자
    const lying = groundItem(cur.item); if (lying) GUIDE.target = lying;
  }
  if (cur.site && S.pos) { // 가장 가까운 남의 터
    let bd = 150; for (const st of S.structs) { if (st[1] !== "터" || st[4] === me.id) continue; const d = dist(st[2], st[3], S.pos.x, S.pos.y); if (d < bd) { bd = d; GUIDE.target = { x: st[2], y: st[3], kind: "struct" }; } }
  }
  if (cur.stallTarget) { const st = myStructs().find((x) => x[1] === "가판"), keep = ["돌창", "돌도끼", "돌괭이", "라이터", "횃불", "휴대폰", "사원증", "활", "화살", "재"], sellable = st && Object.keys(me.inv).some((k) => me.inv[k] > 0 && !keep.includes(k) && stallSells(st, k)); if (st && (st[5]["조가비"] || (sellable && !Object.keys(st[5]).some((k) => k !== "조가비")))) GUIDE.target = { x: st[2], y: st[3], kind: "struct" }; else GUIDE.target = nearestRes("shell", 1, 260); } // 올릴 것이 없으면 가판 앞에 서 있지 말고 강가 조가비부터 (재미 시험: 빈 가판 앞에서 반나절 멍하니). 팔리길 기다리는 동안 강가 조가비도 줍자
  let stockFullHow = null;
  if (cur.stock) { // 먹을 것이 있으면 창고로, 없으면 열매 덤불로
    let ek = GUIDE.eveKeep ? 2 : 0; const spare = {}; for (const it of [...foods, "생고기"]) { const n = me.inv[it] || 0, k = it === "생고기" ? 0 : Math.min(ek, n); ek -= k; spare[it] = n - k; }   // 재미 시험 80: 저녁 밤참 둘은 넣지 않는다
    const mine = myStructs().filter((x) => x[1] === "창고"), st = mine.find((x) => storeRoom(x) > 0) || mine[0], has = [...foods, "생고기"].some((it) => spare[it] > 0);
    GUIDE.target = has && st ? { x: st[2], y: st[3], kind: "struct", want: "먹을거리" } : nearestRes("bush", 1, 300) || animalTarget(["deer", "rabbit"]);
    if (has && st && storeRoom(st) <= 0) {   // 재미 시험 93: r34 156일째 창고 100칸이 차 "창고가 가득 찼다"만 185번 → 창고 땔감을 장작더미로 옮겨 자리를 낸다
      const ws = mine.find((x) => (x[5] || {})["장작"] || (x[5] || {})["나뭇가지"]), f = nearFire(80);
      if (ws && f && !bagFull(me)) { const it = ws[5]["장작"] ? "장작" : "나뭇가지"; GUIDE.fetch = [it, Math.min(ws[5][it], 8)]; GUIDE.target = { x: ws[2], y: ws[3], kind: "struct", want: "만들 재료" }; stockFullHow = `창고가 꽉 찼다. 창고의 ${it}을 꺼내 장작더미로 옮겨 자리를 내자`; }
      else if (f && (me.inv["장작"] || me.inv["나뭇가지"])) { GUIDE.target = { x: f[1], y: f[2], kind: "fire", want: "장작더미에 " + (me.inv["장작"] ? "장작" : "나뭇가지") }; stockFullHow = "창고가 꽉 찼다. 꺼낸 땔감은 장작더미에 쌓자"; }
    }
  }
  let springHow = null, springProg = "", springCraft = null, springKeep = null;
  if ((cur.id === "spring" || cur.id === "prep" || cur.id === "prep9" || cur.id === "thaw" || (cur.id === "icefish" && !(S.wx && S.wx.season === "겨울"))) && S.pos) { // 봄을 기다리며: 겨울 먹을거리와 땔감을 채운다 (다 채우면 불을 지키며 기다린다)
    const sp = springPrep(me); GUIDE.target = sp.target || null; springHow = sp.how; springProg = sp.prog || ""; springCraft = sp.craft || null; springKeep = sp.keep || null;
    if (cur.id === "spring" && sp.ready && me.inv["활"] && (m.dark || 0) < 0.45) {   // 채비가 끝나도 겨울은 길다: 낮엔 활 사냥 (화살 줍기 먼저)
      const lying = groundItem("화살", 60) || groundItem("생고기", 40) || groundItem("가죽", 40);
      if (lying) { GUIDE.target = lying; springHow = "잡은 짐승과 화살을 챙기자"; }
      else if (me.inv["화살"]) { GUIDE.target = animalTarget(["deer", "rabbit"]); springHow = "채비 끝! 봄까지 낮엔 활 사냥: 고기는 창고에, 가죽은 옷과 장사 밑천"; }
      else if (canCraft("화살")) { GUIDE.target = null; springHow = "화살을 다시 깎자 (나뭇가지 + 돌날)"; }
      if ((me.inv["생고기"] || 0) >= 3) { const st = myStructs().find((x) => x[1] === "창고"); if (st) { GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "먹을거리" }; springHow = "고기를 창고에 쌓아 두자"; } }
    }
  }
  if (cur.id === "teach" && S.pos) { // 가장 가까운 사람에게 (손에 익힌 것을 가르친다)
    const tg = S.taught || {}, left = (q) => (me.mastered || []).some((r) => !tg[q[0] + ":" + r]);   // 재미 시험 60: r34 77일째 이미 다 아는 이웃 곁에 여덟 시간 서 있었다 (가르칠 단추가 없어도 가장 가까운 사람만 골랐다) → 가르쳐 볼 것이 남은 사람에게
    let bd = 600; for (const q of curPeople()) { if (q[0] === me.id || (q[4] & 2) || !left(q)) continue; const d = dist(q[1], q[2], S.pos.x, S.pos.y); if (d < bd) { bd = d; GUIDE.target = { x: q[1], y: q[2], kind: "person", pid: q[0], want: "가르치기" }; } }
    if (bd === 600 && (me.mastered || []).length && curPeople().some((q) => q[0] !== me.id && !(q[4] & 2))) GUIDE.taught = true;   // 곁 사람들이 내가 손에 익힌 것을 이미 다 안다: 가르치기는 다음 발명 뒤로 (장이 막히지 않게)
  }
  let craftName = cur.id === "invent" ? inventPick(me) : (springCraft || cur.craft);
  if (cur.id === "flag" && GUIDE.flagDay == null) GUIDE.flagDay = m.dayNo;
  const gapV = (S.balance || {})["village.min_gap"] ?? 120, closeV = cur.id === "flag" && S.pos && (S.villages || []).find((v) => dist(v[2], v[3], S.pos.x, S.pos.y) < gapV);
  const flagOwn = cur.id === "flag" && m.dayNo > GUIDE.flagDay + (closeV ? 3 : 0) && !nearVillage();
  if (flagOwn && closeV) GUIDE.flagSkip = true;   // run34 362~364일째: 마을이 빽빽한 데서 내 깃발 자리를 찾아 130m 밖을 이틀 헤맸다 → 사흘 들어가 보다가 안 되면 마을은 나중에 (다음 할 일로)   // 받아 주는 마을이 없으면 내 마을을 세운다 (가까운 마을이 있으면 사흘 더 들어가 보기)
  if (cur.id === "flag" && S.pos && (S.villages || []).length && !flagOwn) { // 마을이 있으면 깃발 대신 마을 사람에게
    let bd = 150, who = null;
    for (const q of curPeople()) { if (q[0] === me.id || (q[4] & 2) || !S.villages.some((v) => v[5].includes(q[0]))) continue; const d = dist(q[1], q[2], S.pos.x, S.pos.y); if (d < bd) { bd = d; who = q; } }
    if (who) { craftName = null; GUIDE.target = { x: who[1], y: who[2], kind: "person", pid: who[0], want: S.askHelp === who[0] ? "거들기" : "들어가고 싶다" }; }
    else {   // 마을 사람이 안 보이면 가까운 마을 한가운데로 가 본다 (거기 모여 산다)
      const v = [...S.villages].sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0];
      if (v && dist(v[2], v[3], S.pos.x, S.pos.y) > 10) { craftName = null; GUIDE.target = { x: v[2], y: v[3], kind: "spot", strict: true }; }
      else if (v) GUIDE.flagDay = Math.min(GUIDE.flagDay, m.dayNo - 2);   // 마을 한가운데 와도 아무도 없다: 빈 마을이니 내 마을을 세운다 (run34 71일째: 마을 한가운데와 나무 사이를 오갔다)
    }
  }
  let flagAway = null;
  if (flagOwn && closeV && canCraft("마을 깃발")) {   // 가까운 마을 둘레에는 깃발을 못 꽂는다: 그 마을에서 멀찍이 떨어진 곳으로
    const a0 = Math.atan2(S.pos.y - closeV[3], S.pos.x - closeV[2]), r = gapV + 10;
    for (const da of [0, 0.5, -0.5, 1, -1, 1.6, -1.6, 2.2, -2.2, 3.1]) {
      const x = closeV[2] + Math.cos(a0 + da) * r, y = closeV[3] + Math.sin(a0 + da) * r, c = x > 20 && y > 20 && x < 1180 && y < 1180 ? cellAt(x, y) : TERRAIN.w;
      if (c === TERRAIN.w || c === TERRAIN.c || (S.villages || []).some((v) => dist(v[2], v[3], x, y) < gapV)) continue;
      flagAway = GUIDE.target = { x, y, kind: "spot", strict: true }; break;
    }
  }
  if (cur.id === "hunt" && !me.inv["돌창"] && !(me.inv["활"] && me.inv["화살"])) { craftName = "돌창"; GUIDE.target = null; } // 맨손으론 못 잡는다
  if (cur.id === "whunt") { // 활 사냥: 떨어진 화살부터 줍고, 화살이 없으면 깎는다
    const lying = groundItem("화살", 60);
    if (lying) GUIDE.target = lying;
    else if (!me.inv["활"]) { craftName = "활"; GUIDE.target = null; }
    else if (!me.inv["화살"]) { craftName = "화살"; GUIDE.target = null; }
  }
  if (GUIDE.target && GUIDE.target.kind === "grave" && !GUIDE.target.want && bagFull(me)) { const u = unloadTarget(me); if (u) GUIDE.target = u; }   // 가방이 꽉 차면 떨어진 것을 못 줍는다: 짐부터 창고에 (run34 60일째 화살 곁에서 이틀 멈춤)
  let farmHow = stockFullHow;
  if (cur.res === "clay" && !GUIDE.target && ((S.wx && S.wx.flood) || 0) > 0.5) farmHow = "강물이 불어 강가 진흙이 잠겼다. 물이 빠지면 캐고 다른 일을 하자";   // 재미 시험 110: r34 열째 사람 폭우에 진흙 단계가 대상 없이 "강가의 진흙을 누르거나" 만 띄워 꽉 찬 가방으로 마른풀 뜯기만 70번
  if (cur.site && S.pos && GUIDE.target && GUIDE.target.kind === "struct") {   // 재미 시험 17: 남의 터 곁에 섰지만 보탤 재료가 없어 하루 종일 서 있었다 → 모자란 것을 구해 오자
    const st = S.structs.find((x) => x[1] === "터" && x[2] === GUIDE.target.x && x[3] === GUIDE.target.y), r = st && recipes[st[7]];
    if (r) {
      const need = st[8] && r.upgrade_need ? r.upgrade_need : r.need, miss = Object.entries(need).filter(([it, n]) => (st[5][it] || 0) < n);
      if (miss.length && !miss.some(([it]) => (me.inv[it] || 0) + (it === "끈" ? me.inv["넥타이"] || 0 : 0) > 0)) {
        const [it] = miss.find(([x]) => !(recipes[x] && recipes[x].invent && !knowsRecipe(x))) || [];
        const ns = it ? nextStepFor(it) : {};
        if (ns.target || ns.craft) { GUIDE.target = ns.target || null; if (ns.craft) craftName = ns.craft; farmHow = josa(`${st[7]} 터에 모자란 ${it}을(를) 구해 오자`); }
        else GUIDE.helped = true;   // 구할 길이 없으면 넘어간다
      }
    }
  }
  if (S.pos && (cur.ch || 1) === 12 && cur.id !== "table") {   // 여름 잔치
    const t = myTable(), d = tableDishes(t), on = t && ((t[5] || {})["잔치"] || 0) > 0, total = d.reduce((a, [, n]) => a + n, 0), need = (S.balance || {})["feast.min_dishes"] || 4;
    const dish = FEAST_DISHES.find((it) => me.inv[it]);
    if (!t) { GUIDE.done.delete("table"); guideSave(); }
    else if (on) { GUIDE.target = dist(t[2], t[3], S.pos.x, S.pos.y) > 4 ? { x: t[2], y: t[3], kind: "struct", strict: true } : null; farmHow = `잔치가 한창이다! 손님을 맞자 (대접한 손님 ${me.feastGuests || 0}명)`; }
    else if (total >= need && d.length >= 2 && cur.id !== "dishes") {
      if ((m.dark || 0) > 0.4) farmHow = "잔치는 해가 있을 때 열자. 내일 아침에";
      else { GUIDE.target = { x: t[2], y: t[3], kind: "struct", want: "잔치를 알리기" }; farmHow = cur.id === "call" ? "잔칫상이 그득하다. 잔치를 알리자!" : "음식이 다시 그득하다. 한 번 더 잔치를 열자"; }
    } else if (dish && !(d.length === 1 && d[0][0] === dish && total >= need)) { GUIDE.target = { x: t[2], y: t[3], kind: "struct", want: "잔칫상에 " + dish }; farmHow = josa(`잔칫상에 ${dish}을(를) 올리자 (음식 ${total}/${need}개 · ${d.length}가지)`); }
    else { craftName = feastDishPick(me); farmHow = null; }
  }
  if (S.pos && (cur.ch || 1) === 17) {   // 물 대는 논
    const pd = myStructs().find((st) => st[1] === "논"), fd = pd ? pd[5] || {} : {}, at = pd && { x: pd[2], y: pd[3], kind: "struct", strict: true };
    if (cur.id === "riceseed") { const r = nearestRes("wildrice", 1, 900); if (r) { GUIDE.target = r; farmHow = `강가 습지의 들벼 (${Math.round(dist(r.x, r.y, S.pos.x, S.pos.y))}m) · 볍씨 ${me.inv["볍씨"] || 0}/6`; } else farmHow = "들벼가 보이지 않는다. 강을 따라 멀리 내려가 보자"; }
    else if (cur.id === "paddy" && canCraft("논")) { const sp = paddySpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.2) { GUIDE.target = sp; farmHow = "논은 강물을 끌어 댈 수 있는 강가에 일구자"; } }
    else if (pd && (["sluice", "ricesow", "riceharv"].includes(cur.id) || (cur.id === "ricebap" && (me.inv["쌀"] || 0) < 3 && !myStructs().some((x) => x[1] === "창고" && (x[5] || {})["쌀"])))) {   // 쌀밥 지을 쌀이 모자라면 논 돌보기 그대로 (재미 시험: r34 318일째 "논에서 더 거두자"로 자라는 논 곁에 4시간 넘게 서 있었다)
      const storm = S.wx && S.wx.w === "storm";
      if (storm && fd["물꼬"]) { GUIDE.target = Object.assign({}, at, { want: "물꼬 막기" }); farmHow = "폭우다! 논의 물꼬를 막자. 트여 있으면 벼가 쓸려 간다"; }
      else if (fd["볍씨"] && fd["자람"] >= 100) { GUIDE.target = Object.assign({}, at, { want: "벼 거두기" }); farmHow = "벼가 고개를 숙였다. 거두자!"; }
      else if (!fd["물꼬"] && !storm) { GUIDE.target = Object.assign({}, at, { want: "물꼬 트기" }); farmHow = "물꼬를 터서 강물을 대자"; }
      else if (!fd["볍씨"]) {
        if (me.inv["볍씨"]) { GUIDE.target = Object.assign({}, at, { want: "볍씨 뿌리기" }); farmHow = "물이 찬 논에 볍씨를 뿌리자"; }
        else { const r = nearestRes("wildrice", 1, 900); GUIDE.target = r; farmHow = "볍씨가 없다. 들벼에서 훑어 오자"; }
      } else { GUIDE.target = dist(pd[2], pd[3], S.pos.x, S.pos.y) > 25 ? at : null; farmHow = `벼가 자란다 (${Math.floor(fd["자람"] || 0)}%). 물꼬를 지키며 다른 일을 하자${storm ? "" : " · 폭우가 오면 물꼬를 막자"}`; }
    }
    else if (cur.id === "ricebap" && (me.inv["쌀"] || 0) < 3) { craftName = null; const s = myStructs().find((x) => x[1] === "창고" && (x[5] || {})["쌀"]); GUIDE.target = s ? { x: s[2], y: s[3], kind: "struct", want: "쌀 꺼내" } : at; farmHow = s ? "창고에 둔 쌀을 꺼내 오자" : "쌀이 모자라다. 논에서 더 거두자"; }
  }
  if (S.pos && (cur.ch || 1) === 16) {   // 고인돌
    const B_ = S.balance || {}, h = homeStruct();
    if (cur.id === "hawser" && (me.inv["실"] || 0) < 3) { craftName = null; const p = threadPlan(me, 3); GUIDE.target = p.target; farmHow = p.how; if (p.craft) { craftName = p.craft; farmHow = null; } }
    else if (cur.id === "drag") {
      const st = bigStonePick();
      if (!h) farmHow = "끌어 갈 집이 없다. 집부터 짓자";
      else if (!st) farmHow = "큰 돌이 보이지 않는다. 들판과 바위 지대를 둘러보자";
      else if ((st[5] || {})["앞잡이"] !== me.id && (!me.inv["밧줄"] || (me.inv["굴림목"] || 0) < (B_["dolmen.rollers"] ?? 4))) {   // run34 250일째: 밧줄 없이 큰 돌 곁에 사흘 서 있었다 → 모자란 것부터 챙긴다
        const rl = B_["dolmen.rollers"] ?? 4, rope = !me.inv["밧줄"]; craftName = null;
        if (rope && (me.inv["실"] || 0) < 3 && !canCraft("밧줄")) { const p = threadPlan(me, 3); GUIDE.target = p.target; farmHow = "큰 돌을 끌 밧줄이 없다. " + (p.how || "실부터 잣자"); if (p.craft) { craftName = p.craft; farmHow = null; } }
        else { const ns = nextStepFor(rope ? "밧줄" : "굴림목"); GUIDE.target = ns.target || null; if (ns.craft) craftName = ns.craft; else farmHow = rope ? "큰 돌을 끌 밧줄이 없다. 밧줄부터 꼬자" : `돌 밑에 깔 굴림목 ${me.inv["굴림목"] || 0}/${rl}. 나뭇가지를 구리 도끼로 다듬자`; }
      }
      else { const fi = st[5] || {}, d = Math.round(dist(st[2], st[3], h[2], h[3])); GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "끌", strict: true }; farmHow = fi["앞잡이"] === me.id ? `영차! 집까지 ${d}m 남았다. 이웃이 거들면 빨라진다` : `큰 돌 (집에서 ${d}m). 밧줄을 걸고 집으로 끌자`; }
    }
    else if (cur.id === "raise") {
      const st = S.structs.find((x) => x[1] === "큰 돌" && (x[5] || {})["닿음"] && x[4] === me.id), ns = B_["dolmen.stones"] ?? 6, nc = B_["dolmen.clay"] ?? 4;
      if (!st) { GUIDE.done.delete("drag"); guideSave(); }
      else if ((me.inv["돌"] || 0) < ns) { const r = nearestRes("stone", 1, 300); GUIDE.target = r; farmHow = `받침돌로 쓸 돌 ${me.inv["돌"] || 0}/${ns}`; }
      else if ((me.inv["진흙"] || 0) < nc) { const r = nearestRes("clay", 1, 400); GUIDE.target = r; farmHow = `틈을 메울 진흙 ${me.inv["진흙"] || 0}/${nc} (강가)`; }
      else { GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "고인돌 세우기", strict: true }; farmHow = "받침돌을 괴고 덮개돌을 올리자!"; }
    }
    else if (cur.id === "rite") {
      const dm = S.structs.find((x) => x[1] === "고인돌" && x[4] === me.id), food = ["구운 물고기", "구운 고기", "콩조밥", "조 죽", "고기 국", "육포", "열매"].find((f) => me.inv[f]);
      if (!dm) { GUIDE.done.delete("raise"); guideSave(); }
      else if (!food) { GUIDE.target = nearestRes("bush", 1, 300); farmHow = "고인돌 앞에 올릴 음식을 구하자 (열매라도)"; }
      else { GUIDE.target = { x: dm[2], y: dm[3], kind: "struct", want: "제사", strict: true }; farmHow = josa(`고인돌 앞에 ${food}을(를) 올리자`); }
    }
  }
  GUIDE.wantGinseng = false;
  if (S.pos && (cur.ch || 1) === 114) {   // 나루터: 이쪽·맞은편 강가에 짓고, 배로 건넌다
    if ((cur.id === "narumake" || cur.id === "narumake2") && canCraft("나루터")) { const sp = naruSpot(cur.id === "narumake2"); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.0) { GUIDE.target = sp; craftName = null; farmHow = cur.id === "narumake2" ? "강을 건너 맞은편 둑으로" : "나루터는 집 앞 강가에"; } }
    else if (cur.id === "narucross") { craftName = null; const nr = myStructs().filter((st) => st[1] === "나루터").sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0];
      if (nr) { GUIDE.target = { x: nr[2], y: nr[3], kind: "struct", want: "나룻배로" }; farmHow = "나루터에서 배를 타고 건너 보자"; } else { GUIDE.done.delete("narumake"); GUIDE.done.delete("narumake2"); } }
  }
  if (S.pos && (cur.ch || 1) === 116) {   // 널뛰기: 깃발 곁 마당에 널을 놓고, 모인 이웃과 뛴다
    const v = (S.villages || []).find((v) => v[0] === me.village);
    if (cur.id === "neolmake" && canCraft("널") && v) { const sp = openSpot(v[2], v[3]); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.2) { GUIDE.target = sp; craftName = null; farmHow = "깃발 곁 마당으로 가서 널을 놓자"; } }
    else if (cur.id === "neoljump") { craftName = null; const nb = myStructs().find((st) => st[1] === "널");
      if (nb) { GUIDE.target = { x: nb[2], y: nb[3], kind: "struct", want: "널뛰기", strict: true }; farmHow = "널 곁에서 이웃이 오면 같이 뛰자"; } else GUIDE.done.delete("neolmake"); }
  }
  if (S.pos && cur.id === "bungput" && me.inv["물고기"]) {   // 317장 붕어: 내 연못으로
    const pd = myStructs().filter((st) => st[1] === "연못").sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0];
    if (pd) { craftName = null; GUIDE.target = { x: pd[2], y: pd[3], kind: "struct", want: "붕어 풀어" }; farmHow = `연못에 산 물고기를 풀어 주자 (${(pd[5] || {})["붕어"] || 0}/2마리)`; }
  }
  if (S.pos && cur.id === "hysulfur") {   // 316장 유황: 가장 가까운 온천 바위로
    craftName = null; const sp = (me.onsenAll || []).slice().sort((a, b) => dist(a[0], a[1], S.pos.x, S.pos.y) - dist(b[0], b[1], S.pos.x, S.pos.y))[0];
    if (sp) { const d = dist(sp[0], sp[1], S.pos.x, S.pos.y); GUIDE.target = d < 6 ? { x: sp[0], y: sp[1], kind: "spot", want: "유황" } : { x: sp[0], y: sp[1] + 2.5, kind: "spot", strict: true }; farmHow = d > 30 ? `유황 피는 온천 바위골까지 ${Math.round(d)}m` : "김 나는 바위에 핀 노란 유황을 긁자"; }
  }
  if (S.pos && (cur.id === "onsenfind" || cur.id === "onsenbath")) {   // 온천: 가장 가까운 김 나는 샘으로
    craftName = null;
    const sp = (me.onsenAll || []).slice().sort((a, b) => dist(a[0], a[1], S.pos.x, S.pos.y) - dist(b[0], b[1], S.pos.x, S.pos.y))[0];
    if (sp) { const d = dist(sp[0], sp[1], S.pos.x, S.pos.y); GUIDE.target = cur.id === "onsenbath" && d < 6 ? { x: sp[0], y: sp[1], kind: "spot", want: "온천에 몸" } : { x: sp[0], y: sp[1] + 2.5, kind: "spot", strict: true }; farmHow = d > 30 ? `김 나는 바위골까지 ${Math.round(d)}m` : "뜨끈한 샘이다. 몸을 담그자"; }
  }
  if (S.pos && cur.id === "dokkaebi") {   // 도깨비불: 밤에 불가에서 멀리 나가 불을 따라가고, 남은 자리를 판다
    craftName = me.inv["돌괭이"] ? null : "돌괭이";
    const dk = (S.snaps[S.snaps.length - 1] || {}).dark || 0, B_ = S.balance || {}, h = homeStruct();
    const sp = ((S.dk || [])[1] || []).slice().sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
    const wp = ((S.dk || [])[0] || []).find((w) => w[0] === me.id);
    if (!craftName && sp && dist(sp[1], sp[2], S.pos.x, S.pos.y) < 40) { GUIDE.target = { x: sp[1], y: sp[2], kind: "spot", want: "도깨비 자리 파기" }; farmHow = "푸른 빛이 스민 흙을 돌괭이로 파자"; }
    else if (!craftName && wp) { GUIDE.target = { x: wp[1], y: wp[2], kind: "spot", strict: true }; farmHow = "도깨비불을 놓치지 말고 따라가자"; }
    else if (!craftName && dk > (B_["dk.dark"] ?? 0.6) && h) {
      const sgn = h[2] > riverX(h[3]) ? 1 : -1;
      GUIDE.target = { x: h[2] + sgn * ((B_["dk.far"] ?? 40) + 15), y: h[3], kind: "spot", strict: true }; farmHow = "불빛 없는 들판으로 홀로 나가 기다리자";
    } else if (!craftName) { GUIDE.target = h ? { x: h[2] + 2, y: h[3] + 2, kind: "spot", strict: true } : null; farmHow = "깊은 밤이 되면 들판으로 나가 보자"; }
  }
  if (S.pos && (cur.id === "glass" || cur.id === "glass3" || cur.id === "lime" || cur.id === "cheomlime")) {   // 유리·석회: 가마 곁에서만 (가마가 없으면 가마부터)
    const kr = cur.id === "lime" || cur.id === "cheomlime" ? "석회" : "유리";
    const kl = S.structs.filter((st) => st[1] === "가마").sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0];
    if (!kl) { if (canCraft("가마") || !canCraft(kr)) craftName = "가마"; }
    else if (canCraft(kr) && dist(kl[2], kl[3], S.pos.x, S.pos.y) > ((S.balance || {})["glass.kiln"] ?? 4) - 1) { GUIDE.target = { x: kl[2] + 1.5, y: kl[3] + 1.5, kind: "spot", strict: true }; craftName = null; farmHow = "가마 곁으로 가서 녹이자"; }
  }
  if (S.pos && cur.id === "sunfire") {   // 돋보기: 꺼진 불 자리에서 볕 모으기
    craftName = null;
    const dk = (S.snaps[S.snaps.length - 1] || {}).dark || 0, f = nearFire(80, false);
    if (!me.inv["마른풀"]) { GUIDE.target = nearestRes("grass"); farmHow = "불쏘시개 마른풀부터"; }
    else if (dk >= ((S.balance || {})["glass.sun_dark"] ?? 0.2) || (S.wx && ["rain", "storm", "snow"].includes(S.wx.w))) farmHow = "맑은 날 해가 높을 때 하자";
    else if (f) { GUIDE.target = fireTarget(f, me); farmHow = "꺼진 불 자리에 볕을 모으자"; }
    else farmHow = "불이 꺼지면 돋보기로 다시 붙이자";
  }
  if (S.pos && cur.id === "jijinsafe" && !(S.wx && S.wx.quake) && !me.quakeWarn) { const h = homeStruct(); if (h) { craftName = null; GUIDE.target = { x: h[2], y: h[3] + 1, kind: "spot", strict: true }; farmHow = "하던 일을 하다 땅이 울면 마당으로"; } }
  if (S.pos && cur.id === "jidongmake" && canCraft("지동의")) {   // 지동의 자리: 집 곁 빈 마당
    const h = homeStruct(), sp = h && openSpot(h[2], h[3]);
    if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.2) { GUIDE.target = sp; craftName = null; farmHow = "지동의 세울 빈터로"; }
  }
  if (S.pos && cur.id === "onsil") {   // 온실: 가까운 내 밭에 유리 지붕 (장작이 모자라면 장작부터)
    const fl = myStructs().filter((st) => (st[1] === "밭" || st[1] === "논") && !(st[5] || {})["온실"]).sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0];
    if ((me.inv["장작"] || 0) < ((S.balance || {})["onsil.wood"] ?? 4)) { craftName = null; const nx = nextStepFor("장작", 0); if (nx && nx.target) GUIDE.target = nx.target; else if (nx && nx.craft) craftName = nx.craft; farmHow = "장작부터 패자"; }
    else if (fl) { craftName = null; GUIDE.target = { x: fl[2], y: fl[3], kind: "struct", want: "유리 온실" }; farmHow = "밭으로 가서 유리 지붕을 얹자"; }
    else craftName = "밭";
  }
  if (S.pos && cur.id === "scopelook") {   // 망원경: 망루가 있으면 올라가서, 없으면 선 자리에서
    craftName = null;
    const tw = myStructs().find((st) => st[1] === "망루");
    if (tw && !me.onTower && dist(tw[2], tw[3], S.pos.x, S.pos.y) < 60) { GUIDE.target = { x: tw[2], y: tw[3], kind: "struct", want: "망루에 올라", strict: true }; farmHow = "망루에 올라가 보자"; }
    else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "망원경으로" }; farmHow = "망원경을 눈에 대 보자"; }
  }
  if (S.pos && cur.id === "shelf" && canCraft("책꽂이")) {   // 책꽂이 자리: 집 곁 빈 마당
    const h = homeStruct(), sp = h && openSpot(h[2], h[3]);
    if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.2) { GUIDE.target = sp; craftName = null; farmHow = "책꽂이 놓을 빈터로"; }
  }
  if (S.pos && cur.id === "bookwrite") {   // 책 쓰기: 한지가 모자라면 한지부터
    const sh = S.structs.filter((st) => st[1] === "책꽂이").sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0];
    if ((me.inv["한지"] || 0) < ((S.balance || {})["book.paper"] ?? 2)) craftName = "한지";
    else if (!me.inv["먹"]) craftName = "먹";
    else if (sh) { craftName = null; GUIDE.target = { x: sh[2], y: sh[3], kind: "struct", want: "책으로 쓰기" }; farmHow = "책꽂이 곁에서 아는 것을 적자"; }
  }
  if (S.pos && cur.id === "taepungtie") {   // 태풍: 밧줄 둘을 챙겨 내 집 지붕을 동여맨다
    const h = homeStruct(), need = (S.balance || {})["taepung.rope"] ?? 2;
    if ((me.inv["밧줄"] || 0) < need) craftName = "밧줄";
    else if (h) { craftName = null; GUIDE.target = { x: h[2], y: h[3], kind: "struct", want: "동여매기" }; farmHow = "집 지붕을 밧줄로 동여매자"; }
  }
  if (S.pos && (cur.id === "cavefind" || cur.id === "caveexplore" || cur.id === "limestone" || cur.id === "cheomstone")) {   // 동굴: 가장 가까운 굴로, 들어갈 땐 횃불부터
    craftName = null;
    const cv = (me.caveAll || []).map((c, i) => [i, c[0], c[1]]).filter((c) => !(me.caveToday || []).includes(c[0])).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
    const d = cv ? dist(cv[1], cv[2], S.pos.x, S.pos.y) : 0;
    if (cur.id !== "cavefind" && !(me.torch > 0)) {
      const f = nearFire(400, true);
      if (!me.inv["횃불"]) craftName = "횃불";
      else if (f) { GUIDE.target = { x: f[1], y: f[2], kind: "fire", want: "횃불에 불" }; farmHow = "불 곁에서 횃불에 불을 옮기자"; }
    } else if (cv) { GUIDE.target = cur.id !== "cavefind" && d < 5 ? { x: cv[1], y: cv[2], kind: "spot", want: "굴 속 살피기" } : { x: cv[1], y: cv[2] + 2, kind: "spot", strict: true }; farmHow = d > 30 ? `벼랑 밑 굴까지 ${Math.round(d)}m` : "굴 어귀다"; }
    else farmHow = "오늘은 굴을 다 뒤졌다. 내일 다시";
  }
  if (S.pos && cur.id === "snakecatch" && !(S.sn || []).length) { craftName = null; const day = (m.dark || 0) < 0.45 && S.wx && ["봄", "여름"].includes(S.wx.season); if (day && !bagFull(me)) { GUIDE.target = nearestRes("grass", 1, 200) || nearestRes("herb", 1, 200); farmHow = "봄·여름 풀숲에서 풀을 뜯다 보면 독사가 나온다"; } else farmHow = "독사는 봄·여름 낮 풀숲에 나온다"; }
  if (S.pos && cur.id === "ash") {   // 재: 타는 불 곁에서 (재가 쌓일 때까지 불을 지킨다)
    craftName = null; const f = nearFire(300, true);
    if (me.ashNear > 0) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "재 긁어" }; farmHow = "재를 긁어 담자"; }
    else if (f) { GUIDE.target = { x: f[1] + 1.0, y: f[2] + 0.8, kind: "spot", strict: true }; farmHow = "불이 타는 동안 재가 쌓인다. 곁에서 기다리자"; }
  }
  if (S.pos && cur.id === "wash") {   // 씻기: 물 토기가 없으면 강가로
    craftName = null;
    if (me.washWater) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "비누로 씻기" }; farmHow = "비누로 씻자"; }
    else { const side = S.pos.x > riverX(S.pos.y) ? 1 : -1; GUIDE.target = { x: riverX(S.pos.y) + side * (riverW(S.pos.y) / 2 + 1.5), y: S.pos.y, kind: "spot", strict: true }; farmHow = "강가로 가서 씻자"; }
  }
  if (S.pos && cur.id === "stargaze") {   // 첨성대: 밤엔 올라가 별 보기, 낮엔 곁에서 할 일
    const c = S.structs.filter((st) => st[1] === "첨성대").sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0];
    const dk = (S.snaps[S.snaps.length - 1] || {}).dark || 0;
    if (c) { craftName = null; if (dk >= ((S.balance || {})["cheom.dark"] ?? 0.6) && !(S.wx && ["rain", "storm", "snow", "cloudy"].includes(S.wx.w))) { GUIDE.target = { x: c[2], y: c[3], kind: "struct", want: "별 보기" }; farmHow = "첨성대에 올라 별을 읽자"; } else farmHow = dk < 0.5 ? "맑은 밤이 되면 첨성대에 오르자" : "구름이 걷히길 기다리자"; }
  }
  if (S.pos && cur.id === "heatsafe" && !(S.wx && S.wx.heat)) { craftName = null; farmHow = "여름에 불볕더위가 오면 한낮엔 그늘로. 그동안 하던 일을 하자"; }
  if (S.pos && (cur.id === "ibulfeather" || (cur.id === "janggap" && (me.inv["깃털"] || 0) < 2))) {   // 깃털: 떨어진 깃털부터, 없으면 활로 꿩
    craftName = null; const gt = groundItem("깃털", 150), armed = me.inv["활"] && (me.inv["화살"] || me.inv["깃 화살"]);
    if (gt) { GUIDE.target = gt; farmHow = "잡은 꿩의 깃털을 줍자"; }
    else if (!me.inv["활"]) craftName = "활";
    else if (!armed) craftName = "화살";
    else { GUIDE.target = animalTarget(["pheasant"]); farmHow = "풀밭의 꿩을 활로 쏘자"; }
  }
  if (S.pos && cur.id === "flycatch") {   // 반딧불이: 밤엔 가까운 떼로, 없으면 강가 풀숲으로. 낮엔 하던 일
    craftName = null; const dk = (S.snaps[S.snaps.length - 1] || {}).dark || 0;
    const sw = ((S.ff || [])[0] || []).slice().sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
    if (!me.inv["반딧불 주머니"]) craftName = "반딧불 주머니";
    else if (sw && dist(sw[1], sw[2], S.pos.x, S.pos.y) < 80) { GUIDE.target = { x: sw[1], y: sw[2], kind: "spot", want: "반딧불이", strict: true }; farmHow = `반딧불이 떼다. 다가가 주머니에 담자 (${me.flies || 0}마리)`; }
    else if (dk >= 0.6 && !(S.wx && ["rain", "storm"].includes(S.wx.w))) { const sp = netSpot(); if (sp) { const side = S.pos.x > sp.x ? 1 : -1; GUIDE.target = { x: sp.x + side * 8, y: sp.y, kind: "spot", strict: true }; } farmHow = "강가 풀숲으로 가 보자. 반딧불이가 깜박인다"; }
    else farmHow = dk < 0.5 ? "맑은 여름밤이 되면 강가 풀숲에 반딧불이가 난다. 그동안 하던 일을 하자" : "비가 그치길 기다리자. 비 오는 밤엔 반딧불이가 숨는다";
  }
  if (S.pos && cur.id === "ydscoop" && me.inv["용두레"]) {   // 314장 용두레: 강가의 가장 마른 내 밭으로
    const yb = (S.balance || {})["yd.bank"] ?? 8, fl = myStructs().filter((st) => st[1] === "밭" && nearRiver(st[2], st[3], yb)).sort((a, b) => fieldWater(a[5] || {}) - fieldWater(b[5] || {}))[0];
    if (fl) { craftName = null; GUIDE.target = { x: fl[2], y: fl[3], kind: "struct", want: "용두레" }; farmHow = `강가 밭에 용두레로 물을 퍼 대자 (물기 ${Math.round(fieldWater(fl[5] || {}))})`; }
  }
  if (S.pos && cur.id === "mcshoot" && me.inv["물총"]) {   // 313장 물총: 가장 가까운 이웃에게
    craftName = null; const q = curPeople().filter((q) => q[0] !== me.id).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
    if (q && dist(q[1], q[2], S.pos.x, S.pos.y) < 120) { GUIDE.target = { x: q[1], y: q[2], kind: "person", pid: q[0], want: "물총 쏘기" }; farmHow = `${q[5]}에게 물총을 쏘자 (찍!)`; }
    else farmHow = "물장난할 이웃이 곁에 없다. 사람 많은 곳으로 가 보자";
  }
  if (S.pos && cur.id === "jtset" && me.inv["쥐덫"]) { const st = myStructs().filter((x) => x[1] === "창고").sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0]; if (st) { craftName = null; GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "쥐덫 놓기" }; farmHow = "창고로 가서 쥐구멍 앞에 쥐덫을 놓자"; } }   // 312장
  if (S.pos && cur.id === "gamanilay" && me.inv["가마니"]) { const st = myStructs().filter((x) => x[1] === "창고").sort((a, b) => ((a[5] || {})["가마니"] || 0) - ((b[5] || {})["가마니"] || 0) || dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0]; if (st) { craftName = null; GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "가마니 깔기" }; farmHow = "창고로 가서 가마니를 깔자"; } }
  if (S.pos && ["foxsnare", "foxcatch"].includes(cur.id)) {   // 여우: 닭장에 올무, 걸리면 거두기
    const coops = myStructs().filter((x) => x[1] === "닭장"), caught = coops.find((x) => (x[5] || {})["여우"]), bare = coops.find((x) => !(x[5] || {})["올무"] && !(x[5] || {})["여우"]);
    craftName = null;
    if (caught) { GUIDE.target = { x: caught[2], y: caught[3], kind: "struct", want: "여우 거두기" }; farmHow = "올무에 여우가 걸렸다! 거두자"; }
    else if (bare && (me.inv["끈"] || 0) < ((S.balance || {})["fox.cord"] ?? 2)) { craftName = "끈"; farmHow = "올무를 꼴 끈이 모자라다. 마른풀로 끈을 꼬자"; }
    else if (bare) { GUIDE.target = { x: bare[2], y: bare[3], kind: "struct", want: "올무" }; farmHow = "닭장 개구멍 앞에 올무를 놓자"; }
    else farmHow = "올무를 놓았다. 여우가 오는 밤을 기다리며 하던 일을 하자";
  }
  if (S.pos && cur.id === "fogbell") {   // 안개: 끼면 가까운 마을 종으로
    const b = S.structs.filter((st) => st[1] === "마을 종").sort((a, c) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(c[2], c[3], S.pos.x, S.pos.y))[0];
    craftName = null; if (S.wx && S.wx.fog && b) { GUIDE.target = { x: b[2], y: b[3], kind: "struct", want: "종 치기", strict: true }; farmHow = "안개다. 마을 종을 쳐서 길 잃은 이웃을 부르자"; } else farmHow = "봄·가을 새벽에 안개가 끼면 종을 치자. 그동안 하던 일을 하자";
  }
  if (S.pos && cur.id === "fogfish") { craftName = null; if (S.wx && S.wx.fog && S.wx.season !== "겨울") { GUIDE.target = fishSpot(me); farmHow = "안개 낀 물가는 입질이 좋다. 낚싯줄을 드리우자"; } else farmHow = "안개 낀 아침을 기다리자. 그동안 하던 일을 하자"; }
  if (S.pos && cur.id === "rainbow") { craftName = null; if (S.rb) { const R = ((S.balance || {})["rain.bow_reach"] ?? 3) - 1; GUIDE.target = dist(S.rb[0], S.rb[1], S.pos.x, S.pos.y) > R ? { x: S.rb[0], y: S.rb[1], kind: "spot", strict: true } : { x: S.pos.x, y: S.pos.y, kind: "spot", want: "무지개 끝" }; farmHow = "무지개가 사라지기 전에 끝으로 가자!"; } else farmHow = "낮에 비가 그치면 무지개를 찾아보자. 그동안 하던 일을 하자"; }
  if (S.pos && (cur.id === "moseed" || cur.id === "mopull" || cur.id === "moplant")) {   // 모내기: 모판으로, 다 자라면 쪄서 빈 논으로
    const bed = myStructs().find((st) => st[1] === "모판"), bi = (bed && bed[5]) || {};
    craftName = null;
    if (cur.id === "moplant") {
      const pd = myStructs().filter((st) => st[1] === "논" && !["씨앗", "콩", "볍씨", "배추씨", "목화씨", "참외씨", "호박씨", "메밀", "보리", "옥수수씨", "감자", "들깨", "무씨", "고구마"].some((c) => (st[5] || {})[c])).sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0];
      if (pd) { GUIDE.target = { x: pd[2], y: pd[3], kind: "struct", want: ((pd[5] || {})["물꼬"] || ((pd[5] || {})["물"] || 0) >= ((S.balance || {})["farm.paddy_wet"] ?? 40)) ? "모내기" : "물꼬" }; farmHow = "빈 논에 모를 줄 맞춰 꽂자"; }
      else farmHow = "논이 다 차 있다. 거둔 뒤 빈 논에 모를 내자";
    } else if (bed && cur.id === "mopull" && !bi["모"]) { const h = homeStruct(); GUIDE.target = h ? { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true } : null; farmHow = `모가 자라는 중이다 (${Math.floor(bi["모자람"] || 0)}%). 그동안 다른 일을 하자`; }
    else if (bed) { GUIDE.target = { x: bed[2], y: bed[3], kind: "struct", want: cur.id === "moseed" ? "볍씨 뿌리기" : "모 찌기" }; farmHow = cur.id === "moseed" ? "모판에 볍씨를 뿌리자" : "다 자란 모를 찌자"; }
  }
  if (S.pos && cur.id === "ttokpound") {   // 떡메치기: 쌀밥이 모자라면 짓고, 떡판으로
    const b = S.structs.filter((st) => st[1] === "떡판").sort((a, c) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(c[2], c[3], S.pos.x, S.pos.y))[0];
    if (!(b && (b[5] || {})["밥"]) && (me.inv["쌀밥"] || 0) < 2) craftName = "쌀밥";
    else { craftName = null; if (b) { GUIDE.target = { x: b[2], y: b[3], kind: "struct", want: "떡메 치기" }; farmHow = "떡판에 쌀밥을 올려 떡메를 치자"; } }
  }
  if (S.pos && (cur.id === "hwaroset" || cur.id === "hwarofill")) {   // 화로: 내 집으로 (화로·땔감이 없으면 굽거나 꺼내 온다)
    const h = myStructs().find((st) => recipes[st[1]] && recipes[st[1]].home && (cur.id === "hwaroset" ? !(st[5] || {})["화로"] : (st[5] || {})["화로"]));
    if (cur.id === "hwaroset" && !me.inv["화로"]) { GUIDE.done.delete("hwaromake"); }
    else if (h) {
      craftName = null;
      if (cur.id === "hwarofill" && !me.inv["숯"] && !me.inv["장작"]) { const st = myStructs().find((x) => x[1] === "창고" && ((x[5] || {})["숯"] || (x[5] || {})["장작"])); if (st && !bagFull(me)) { const it = (st[5] || {})["숯"] ? "숯" : "장작"; GUIDE.fetch = [it, 2]; GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "만들 재료" }; farmHow = `창고에서 ${it}을 챙기자`; } else { const t = nearestRes("tree", 1, 120); if (t) { GUIDE.target = t; farmHow = "화로에 넣을 장작을 패자"; } } }
      else { GUIDE.target = { x: h[2], y: h[3], kind: "struct", want: cur.id === "hwaroset" ? "화로 들이기" : "화로에" }; farmHow = cur.id === "hwaroset" ? "집 안에 화로를 들이자" : "화로에 숯을 묻자"; }
    }
  }
  if (S.pos && cur.id === "daljiplight") {   // 달집: 내 달집(없으면 가까운 달집)으로, 어두워지면 불을 놓고 다 탈 때까지 곁에
    const now = (S.snaps[S.snaps.length - 1] || {}).time || 0, dk = ((S.snaps[S.snaps.length - 1] || {}).dark || 0);
    const dj = myStructs().find((st) => st[1] === "달집") || S.structs.filter((st) => st[1] === "달집").sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0];
    craftName = null;
    if (dj) { const burning = ((dj[5] || {})["탐"] || 0) > now; if (burning) { GUIDE.target = { x: dj[2] + 4, y: dj[3] + 3, kind: "spot", strict: true }; farmHow = "달집이 활활 탄다. 다 탈 때까지 곁에서 소원을 빌자"; } else if (dk < ((S.balance || {})["daljip.dark"] ?? 0.4)) { GUIDE.target = { x: dj[2] + 4, y: dj[3] + 3, kind: "spot", strict: true }; farmHow = "대보름 달이 떠오르길 달집 곁에서 기다리자"; } else if (!(me.torch > 0 || me.lighter > 0) && nearFire(40, true) && dist(nearFire(40, true)[1], nearFire(40, true)[2], dj[2], dj[3]) > 3) { craftName = "횃불"; farmHow = "횃불에 불을 붙여 달집으로 가자"; } else { GUIDE.target = { x: dj[2], y: dj[3], kind: "struct", want: "달집에 불" }; farmHow = "달집에 불을 놓자"; } }
  }
  if (S.pos && (cur.id === "toranleaf" || cur.id === "toranroot" || (cur.id === "torankuk" && (me.inv["토란"] || 0) < 2 && !me.inv["토란국"]))) {   // 토란: 물가 풀숲으로 (철 밖이면 집 곁에서 기다린다)
    craftName = null;
    if (cur.id === "torankuk") GUIDE.done.delete("toranroot");
    const want = cur.id === "toranleaf" ? "여름" : "가을";
    if (S.wx && S.wx.season !== want) { const h = homeStruct(); GUIDE.target = h ? { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true } : null; farmHow = `토란${cur.id === "toranleaf" ? "잎은 여름" : "은 가을"}에 난다. 철을 기다리자`; }
    else { let best = null, bd = 300; for (const [, rs] of S.buckets) for (const r of rs) { if ((r.kind !== "grass" && r.kind !== "hemp") || r.amt < 1 || Math.abs(r.x - riverX(r.y)) - riverW(r.y) / 2 > ((S.balance || {})["sonagi.bank"] ?? 10) - 0.5) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } } if (best) { GUIDE.target = { x: best.x, y: best.y, kind: best.kind, id: best.id }; farmHow = "물가 풀숲을 뜯으며 토란을 찾자"; } else farmHow = "물가에 풀숲이 안 보인다. 강을 따라 걸어 보자";  }
  }
  if (S.pos && cur.id === "sonagi") {   // 소나기: 토란잎이 있으면 그 자리에서, 없으면 가까운 나무 밑으로
    craftName = null;
    if (!(S.wx && S.wx.sonagi)) { const h = homeStruct(); GUIDE.target = h ? { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true } : null; farmHow = "소나기는 여름 오후 마른하늘에 쏟아진다. 그때를 기다리자"; }
    else if (me.inv["토란잎"]) { GUIDE.target = null; farmHow = "토란잎을 머리에 쓰고 소나기를 긋자"; }
    else { const t = nearestRes("tree", 1, 40); if (t) { GUIDE.target = Object.assign({}, t, { kind: "spot", strict: true, x: t.x + 1.0, y: t.y + 0.6 }); farmHow = "큰 나무 밑으로 뛰어가 소나기를 긋자"; } else farmHow = "비 피할 나무가 없다. 집으로 가자"; }
  }
  if (S.pos && cur.id === "waspburn") {   // 말벌집: 횃불 챙기고, 해 질 녘까지 집 곁에서 기다렸다가, 어스름에 불 옮겨 나무로
    let best = null, bd = 80; for (const [, rs] of S.buckets) for (const r of rs) { if (!waspActive(r)) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
    const dusk = (m.dark || 0) >= ((S.balance || {})["wasp.dusk"] ?? 0.35), lit = nearFire(60, true);
    craftName = null;
    if (!me.inv["횃불"] && !(me.torch > 0)) { if (canCraft("횃불")) craftName = "횃불"; farmHow = "말벌집을 그슬릴 횃불부터 만들자"; }
    else if (me.hp < 40) { const h = homeStruct(); if (h) GUIDE.target = { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true }; farmHow = "몸이 성할 때 하자 (한 방은 쏘일 수 있다). 말벌집 곁에서 물러나자"; }
    else if (!(me.torch > 0)) { if (lit) { GUIDE.target = { x: lit[1], y: lit[2], kind: "fire", want: "횃불", strict: true }; farmHow = "타는 불에서 횃불에 불을 옮기자"; } else farmHow = "불을 피워 횃불에 옮겨 붙이자"; }
    else if (best) { GUIDE.target = { x: best.x, y: best.y, kind: "tree", id: best.id, want: "말벌집 그슬리기", strict: true }; farmHow = dusk ? "벌이 굼뜰 때 횃불로 말벌집을 그슬리자" : "횃불 연기로 말벌을 쫓으며 집을 그슬리자"; }
  }
  if (S.pos && cur.id === "daechucha" && me.inv["대추차"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "대추차 마시기", strict: true }; farmHow = "달인 대추차를 호호 불어 마시자"; }
  if (S.pos && (cur.id === "daechuwed" || cur.id === "daechupick")) {   // 대추: 봄엔 돌을 끼우고, 가을엔 (시집보낸 나무 먼저) 턴다
    craftName = null; const wed = new Set(me.daechuWed || []), pick = cur.id === "daechupick";
    if (pick && bagFull(me)) { const u = unloadTarget(me); if (u) { GUIDE.target = u; farmHow = "가방이 찼다. 창고에 덜어 두자"; } }
    else if (!pick && !me.inv["돌"]) farmHow = "가지 틈에 끼울 돌을 하나 줍자";
    else { let best = null, bd = 1e9; for (const [, rs] of S.buckets) for (const r of rs) { if (!isDaechu(r) || waspActive(r) || (pick ? r.amt < 1 : wed.has(r.id))) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y) - (pick && wed.has(r.id) ? 200 : 0); if (d < bd && d < 500) { bd = d; best = r; } }
      if (best && pick) { GUIDE.target = { x: best.x, y: best.y, kind: "tree", id: best.id }; farmHow = wed.has(best.id) ? "시집보낸 대추나무를 털자" : "대추나무에서 나무를 하며 대추를 털자"; }
      else if (best) { GUIDE.target = { x: best.x, y: best.y, kind: "tree", id: best.id, want: "시집보내기" }; farmHow = "가시 돋은 대추나무 가지 틈에 돌을 끼우자"; }
      else farmHow = "가까이에 대추나무가 없다. 더 둘러보자"; }
  }
  if (S.pos && cur.id === "noktang" && me.inv["녹각탕"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "녹각탕 마시기", strict: true }; farmHow = "녹각탕을 마시자"; }   // 녹각탕
  if (S.pos && cur.id === "nokfind") {   // 녹각: 봄 풀숲, 사슴 곁이면 더 좋다
    craftName = null; if (bagFull(me)) { const u = unloadTarget(me); if (u) { GUIDE.target = u; farmHow = "가방이 찼다. 창고에 덜어 두자"; } }
    else { let best = null, bd = 500; for (const [, rs] of S.buckets) for (const r of rs) { if (r.kind !== "grass" || r.amt < 1) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
      if (best) { GUIDE.target = { x: best.x, y: best.y, kind: "grass", id: best.id }; farmHow = "풀숲에서 풀을 뜯으며 떨어진 사슴뿔을 찾자"; } else farmHow = "가까이에 풀숲이 없다. 더 둘러보자"; }
  }
  if (S.pos && cur.id === "uchiclean") {   // 우물 치기: 가장 흐린 우물로
    const dn = S.clockDay || 0; let best = null, bd = -1; craftName = null;
    for (const st of S.structs) { if (st[1] !== "우물" || !st[5] || st[5]["친날"] == null) continue; const d = dn - st[5]["친날"] - dist(st[2], st[3], S.pos.x, S.pos.y) / 1000; if (d > bd) { bd = d; best = st; } }
    if (best && bd >= 1) { GUIDE.target = { x: best[2], y: best[3], kind: "struct", want: "우물 치기" }; farmHow = "우물을 쳐서 물을 맑게 하자"; } else farmHow = "우물물이 맑다. 날이 가면 흐려지니 그때 치자";
  }
  if (S.pos && (cur.id === "otterfish" || cur.id === "otterpick") && S.wx && S.wx.otter) {   // 수달: 여울 둑으로
    const o = S.wx.otter, rx = riverX(o[1]); craftName = null;
    if (cur.id === "otterpick") { GUIDE.target = { x: o[0] + o[2] * 3.0, y: o[1], kind: "river", want: "수달이 늘어놓은" }; farmHow = "강둑에 수달이 늘어놓은 물고기 하나를 얻자"; }
    else { GUIDE.target = { x: rx + o[2] * (riverW(o[1]) / 2 + 1.0), y: o[1], kind: "river", want: "낚싯줄" }; farmHow = "수달 곁 여울에서 낚싯줄을 드리우자"; }
  }
  if (S.pos && cur.id === "bobusell" && me.bobu) {   // 보부상: 짐 푼 자리로
    const st = S.structs.find((s) => s[0] === me.bobu.id); craftName = null;
    if (st) { GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "팔기", strict: true }; farmHow = "보부상에게 이 고장 물건을 팔자"; }
  }
  if (S.pos && cur.id === "gonggiplay" && (me.inv["공깃돌"] || 0) >= 5) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "공기놀이" }; farmHow = "그 자리에 앉아 공기놀이를 하자"; }   // 공기놀이
  if (S.pos && cur.id === "mosifind") {   // 모시풀: 가까운 풀숲에서 풀 뜯기
    craftName = null; if (bagFull(me)) { const u = unloadTarget(me); if (u) { GUIDE.target = u; farmHow = "가방이 찼다. 창고에 덜어 두자"; } }
    else { let best = null, bd = 500; for (const [, rs] of S.buckets) for (const r of rs) { if (r.kind !== "grass" || r.amt < 1) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
      if (best) { GUIDE.target = { x: best.x, y: best.y, kind: "grass", id: best.id }; farmHow = "풀숲에서 풀을 뜯으며 모시풀을 찾자"; } else farmHow = "가까이에 풀숲이 없다. 더 둘러보자"; }
  }
  if (S.pos && cur.id === "ipchun" && me.inv["한지"]) {   // 입춘첩: 내 집 대문 곁에서
    const h = homeStruct(); craftName = null;
    if (h) { GUIDE.target = { x: h[2], y: h[3], kind: "struct", want: "입춘첩 붙이기", strict: true }; farmHow = "대문 기둥에 입춘첩을 붙이자"; } else farmHow = "입춘첩 붙일 집이 없다";
  }
  if (S.pos && cur.id === "tuhothrow" && (me.inv["투호 살"] || 0) >= 4) {   // 투호: 항아리로 가서 던진다 (곁이면 서버가 두어 걸음 물린다)
    const pot = S.structs.filter((st) => st[1] === "투호 항아리").sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0]; craftName = null;
    const dd = pot ? dist(pot[2], pot[3], S.pos.x, S.pos.y) : 0, mn = (S.balance || {})["tuho.min"] ?? 2.5, mx = (S.balance || {})["tuho.max"] ?? 6;
    if (pot && dd >= mn && dd <= mx) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "투호 던지기" }; farmHow = "그 자리에서 살을 던지자"; }
    else if (pot) { GUIDE.target = { x: pot[2], y: pot[3], kind: "struct", want: "투호 던지기" }; farmHow = "항아리에서 두어 걸음 물러나 살을 던지자"; } else farmHow = "가까이에 투호 항아리가 없다";
  }
  if (S.pos && cur.id === "sikfind") {   // 묘목: 가까운 나무에서 나무하기
    craftName = null; if (bagFull(me)) { const u = unloadTarget(me); if (u) { GUIDE.target = u; farmHow = "가방이 찼다. 창고에 덜어 두자"; } }
    else { let best = null, bd = 500; for (const [, rs] of S.buckets) for (const r of rs) { if (r.kind !== "tree" || r.amt < 1 || waspActive(r)) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
      if (best) { GUIDE.target = { x: best.x, y: best.y, kind: "tree", id: best.id }; farmHow = "나무를 하며 그루터기 곁 묘목을 찾자"; } else farmHow = "가까이에 나무가 없다. 더 둘러보자"; }
  }
  if (S.pos && (cur.id === "songjin" || cur.id === "songhwa")) {   // 송진·송화: 가까운 소나무에서 나무하기
    craftName = null; if (bagFull(me)) { const u = unloadTarget(me); if (u) { GUIDE.target = u; farmHow = "가방이 찼다. 창고에 덜어 두자"; } }
    else { let best = null, bd = 500; for (const [, rs] of S.buckets) for (const r of rs) { if (!isPineTree(r) || r.amt < 1 || waspActive(r)) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
      if (best) { GUIDE.target = { x: best.x, y: best.y, kind: "tree", id: best.id }; farmHow = cur.id === "songhwa" ? "소나무 가지를 흔들어 송홧가루를 털자" : "소나무에서 나무를 하며 송진을 긁자"; } else farmHow = "가까이에 소나무가 없다. 더 둘러보자"; }
  }
  if (S.pos && cur.id === "muljidraw" && me.inv["물지게"] && (me.inv["토기"] || 0) >= 2) { craftName = null; GUIDE.target = riverSpot(S.pos.y); GUIDE.target.want = "물지게로 강물 긷기"; farmHow = "강가에서 물지게로 두 동이를 길자"; }   // 물지게
  if (S.pos && cur.id === "gosure") {   // 고수레: 씨 뿌린 내 밭 곁에서
    const f = myStructs().filter((st) => st[1] === "밭" && fieldCrop(st[5] || {})).sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0];
    if (f) { craftName = null; GUIDE.target = { x: f[2], y: f[3], kind: "struct", want: "고수레" }; farmHow = me.gosureDone ? "오늘 고수레는 했다" : "밭 곁에서 한 술 떼어 고수레!"; }
  }
  if (S.pos && cur.id === "gaeampick") {   // 개암: 가을 개암나무 덤불에서 딴다
    craftName = null; if (bagFull(me)) { const u = unloadTarget(me); if (u) { GUIDE.target = u; farmHow = "가방이 찼다. 창고에 덜어 두자"; } }
    else { let best = null, bd = 500; for (const [, rs] of S.buckets) for (const r of rs) { if (!isGaeam(r) || r.amt < 1) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
      if (best) { GUIDE.target = { x: best.x, y: best.y, kind: "bush", id: best.id }; farmHow = "개암나무 덤불에서 열매를 따자"; } else farmHow = "가까이에 개암나무가 없다. 더 둘러보자"; }
  }
  if (S.pos && cur.id === "jjokset" && me.inv["족제비 덫"]) {   // 족제비 덫: 덫 없는 내 닭장으로
    const c = myStructs().filter((st) => st[1] === "닭장" && !(st[5] || {})["덫"]).sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0]; craftName = null;
    if (c) { GUIDE.target = { x: c[2], y: c[3], kind: "struct", want: "덫 놓기", strict: true }; farmHow = "닭장 앞에 족제비 덫을 놓자"; } else farmHow = "덫 놓을 닭장이 없다";
  }
  if (S.pos && cur.id === "gosa" && me.inv["시루떡"]) {   // 고사: 내 창고(없으면 집) 앞에서
    const dn = S.clockDay || 0, ok = (st) => ((st[5] || {})["고사"] ?? -1) < dn;
    const h = myStructs().filter((st) => st[1] === "창고" && ok(st)).sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0] || (homeStruct() && ok(homeStruct()) ? homeStruct() : null); craftName = null;
    if (h) { GUIDE.target = { x: h[2], y: h[3], kind: "struct", want: "고사 지내기", strict: true }; farmHow = "시루떡을 놓고 고사를 지내자"; } else farmHow = "고사 지낼 집이나 창고가 없다";
  }
  if (S.pos && cur.id === "jorihang" && me.inv["조리"]) {   // 복조리: 내 집 대문 곁에서 건다
    const h = homeStruct(); craftName = null;
    if (h) { GUIDE.target = { x: h[2], y: h[3], kind: "struct", want: "복조리 걸기", strict: true }; farmHow = "설날 아침, 집 대문에 복조리를 걸자"; } else farmHow = "복조리 걸 집이 없다. 집부터 짓자";
  }
  if (S.pos && cur.id === "gjhang" && me.inv["금줄"]) {   // 금줄: 내 집 대문 곁에서 건다
    const h = homeStruct(); craftName = null;
    if (h) { GUIDE.target = { x: h[2], y: h[3], kind: "struct", want: "금줄 걸기", strict: true }; farmHow = "집 대문에 금줄을 두르자"; } else farmHow = "금줄 걸 집이 없다. 집부터 짓자";
  }
  if (S.pos && cur.id === "aphfix") { const f = myStructs().filter((st) => st[1] === "밭" && (st[5] || {})["진딧물"]).sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0], ash = (S.balance || {})["aph.ash"] ?? 2; craftName = null;
    if (f && (me.inv["무당벌레"] || (me.inv["재"] || 0) >= ash)) { GUIDE.target = { x: f[2], y: f[3], kind: "struct", want: me.inv["무당벌레"] ? "무당벌레" : "재 뿌리기" }; farmHow = me.inv["무당벌레"] ? "진딧물 낀 밭에 무당벌레를 놓아 주자" : "진딧물 낀 잎에 재를 뿌리자"; }
    else { const fr = nearFire(200, false); if (fr) { GUIDE.target = { x: fr[1], y: fr[2], kind: "fire", want: "재" }; farmHow = `불 자리에서 재를 긁어 담자 (${me.inv["재"] || 0}/${ash}). 풀을 뜯다 무당벌레가 잡히기도 한다`; } else { const g2 = nearestRes("grass", 1, 200); if (g2) GUIDE.target = g2; farmHow = "풀을 뜯다 보면 무당벌레가 잡힌다"; } } }   // 308장 무당벌레
  if (S.pos && cur.id === "nongplay") { const f = myStructs().filter((st) => st[1] === "밭" || st[1] === "논").sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0]; craftName = null; if (f && dist(f[2], f[3], S.pos.x, S.pos.y) > 6) { GUIDE.target = { x: f[2] + 2, y: f[3] + 2, kind: "spot", want: "꽹과리" }; farmHow = "밭 곁으로 가서 꽹과리를 치자"; } else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "꽹과리" }; farmHow = "꽹과리를 쳐서 들일에 흥을 돋우자"; } }   // 307장 농악
  if (S.pos && cur.id === "kkwcall") { craftName = null; const ph = (S.animals || []).filter((a) => a[1] === "pheasant").sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0], r = ((S.balance || {})["kkw.r"] ?? 45) - 8;
    if (ph && dist(ph[2], ph[3], S.pos.x, S.pos.y) > r) { const d = dist(ph[2], ph[3], S.pos.x, S.pos.y), k = (d - r * 0.7) / d; GUIDE.target = { x: S.pos.x + (ph[2] - S.pos.x) * k, y: S.pos.y + (ph[3] - S.pos.y) * k, kind: "spot", want: "꿩피리" }; farmHow = "꿩이 노는 풀밭 쪽으로 가서 불자"; }
    else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "꿩피리" }; farmHow = "가만히 서서 꿩피리를 불자"; } }   // 306장 꿩피리
  if (S.pos && cur.id === "neowaroof") { const h = myStructs().find((st) => recipes[st[1]] && recipes[st[1]].home && st[1] !== "기와집" && !(st[5] || {})["너와"]); if (h) { craftName = null; const ns = (S.balance || {})["neowa.stones"] ?? 4; if ((me.inv["돌"] || 0) < ns) { const r = nearestRes("stone", 1, 300); if (r) GUIDE.target = r; farmHow = `누름돌을 모으자 (${me.inv["돌"] || 0}/${ns})`; } else { GUIDE.target = { x: h[2], y: h[3], kind: "struct", want: "너와" }; farmHow = josa(`${h[1]} 지붕에 너와를 얹자`); } } }   // 305장 너와집
  if (S.pos && cur.id === "sangyeo") { const gv = S.graves.filter((g) => g[3] && g[6] !== "drop" && !g[10]).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0]; if (gv) { craftName = null; const nn = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2) && dist(q[1], q[2], gv[1], gv[2]) <= ((S.balance || {})["sangyeo.r"] ?? 8) - 0.3).length, need = (S.balance || {})["sangyeo.need"] ?? 2; GUIDE.target = { x: gv[1], y: gv[2], kind: "grave", want: nn >= need ? "상엿소리" : "곡하기" }; farmHow = nn >= need ? josa(`${gv[3]}의 무덤에서 상엿소리를 메기자`) : `무덤 앞에서 곡을 하면 이웃이 모여든다 (${nn}/${need})`; } }   // 304장 상여
  if (S.pos && cur.id === "megicatch") { const fs = fishSpot(me); if (fs) { craftName = null; GUIDE.target = fs; farmHow = "강에 낚싯줄을 드리우자. 수염 난 메기가 걸릴 때까지"; } }   // 303장 메기
  if (S.pos && cur.id === "megijar" && me.inv["메기"]) { const j = myStructs().filter((st) => st[1] === "물독").sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0]; if (j) { craftName = null; const wet = ((j[5] || {})["물"] || 0) >= ((S.balance || {})["megi.water"] ?? 20); GUIDE.target = { x: j[2], y: j[3], kind: "struct", want: "메기" }; farmHow = wet ? "물독에 메기를 넣자" : "물독 물이 모자라다. 강물을 길어 채우고 넣자"; } }   // 303장 메기
  if (S.pos && cur.id === "weblook" && me.web) { craftName = null; GUIDE.target = { x: me.web[0], y: me.web[1], kind: "spot", want: "거미줄" }; farmHow = "나무 사이 이슬 맺힌 거미줄을 살피자"; }   // 302장 거미줄
  if (S.pos && cur.id === "antwatch" && me.ant) { craftName = null; GUIDE.target = { x: me.ant[0], y: me.ant[1], kind: "spot", want: "개미" }; farmHow = "발밑 개미 줄을 쪼그려 들여다보자"; }   // 301장 개미 떼
  if (S.pos && cur.id === "kiiwinnow") {   // 300장 키질: 여문 곡식 밭으로 가서 거둔다
    const f = myStructs().filter((st) => (st[1] === "밭" || st[1] === "논") && ((st[5] || {})["자람"] || 0) >= 100 && KII_CROPS.some((k) => ((st[5] || {})[k] || 0) > 0)).sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0];
    if (f) { craftName = null; GUIDE.target = { x: f[2], y: f[3], kind: "struct", want: "거두기" }; farmHow = (S.wx && ["rain", "storm"].includes(S.wx.w)) ? "비가 그치면 거두자. 젖은 검불은 안 날아간다" : "여문 밭을 거둬 키로 까부르자"; }
  }
  if (S.pos && cur.id === "dorithresh") {   // 도리깨: 여문 밭으로 가서 거둔다
    const f = myStructs().filter((st) => st[1] === "밭" && ((st[5] || {})["자람"] || 0) >= 100 && ["콩", "보리", "들깨", "메밀"].some((k) => ((st[5] || {})[k] || 0) > 0)).sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0];
    if (f) { craftName = null; GUIDE.target = { x: f[2], y: f[3], kind: "struct", want: "거두기" }; farmHow = "여문 밭을 도리깨로 털자"; }
  }
  if (S.pos && cur.id === "dwsell") {   // 더위팔기: 대보름 아침 가까운 이웃 이름을 부른다
    craftName = null; const v = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
    if (me.dwSold) farmHow = "올해 더위는 팔았다"; else if (v) { GUIDE.target = { x: v[1], y: v[2], kind: "person", pid: v[0], want: "더위 팔기" }; farmHow = josa(`${v[5]}의 이름을 불러 더위를 팔자`); } else { GUIDE.target = null; farmHow = "이웃이 보이지 않는다. 마을로 가 보자"; }
  }
  if (S.pos && (cur.id === "galfind" || cur.id === "galblind" || cur.id === "galsweep")) {   // 갈대: 가을 강가에서 베고, 집 앞에 발을 걸고, 빗자루로 마당 쓸기
    const B_ = S.balance || {}, h = homeStruct();
    const needReed = (cur.id === "galsweep" && !me.inv["갈대 빗자루"] && (me.inv["갈대"] || 0) < 3) || (cur.id === "galblind" && !(me.galBuilt > 0) && (me.inv["갈대"] || 0) < 6);
    if (cur.id === "galfind" || needReed) { craftName = null; if (bagFull(me)) { const u = unloadTarget(me); if (u) { GUIDE.target = u; farmHow = "가방이 찼다. 창고에 덜어 두자"; } }
      else { let best = null, bd = 400; for (const [, b] of S.buckets) for (const r of b) { if (r.kind !== "grass" || r.amt < 1) continue; const wd = Math.abs(r.x - riverX(r.y)) - riverW(r.y) / 2; if (wd > (B_["yeon.near"] ?? 12) - 3 || wd < -1) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
        if (best) { GUIDE.target = { x: best.x, y: best.y, kind: "grass", id: best.id }; farmHow = "강가 풀숲을 베며 갈대를 찾자"; } else farmHow = "강가로 가 보자"; } }
    else if (cur.id === "galblind" && h && canCraft("갈대발")) { const sp = openSpot(h[2], h[3]); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.2) { craftName = null; GUIDE.target = sp; farmHow = "집 앞 빈 마당에 갈대발을 걸자"; } }
    else if (cur.id === "galsweep" && me.inv["갈대 빗자루"]) { craftName = null; const yard = myStructs().find((st) => ["풀 천막", "움막", "흙집", "나무집", "기와집", "창고"].includes(st[1]));
      if (yard && dist(yard[2], yard[3], S.pos.x, S.pos.y) <= (B_["gal.sweep_r"] ?? 8) - 2) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "마당 쓸기", strict: true }; farmHow = "갈대 빗자루로 마당을 쓸자"; }
      else if (yard) { GUIDE.target = { x: yard[2] + 2, y: yard[3] + 2.5, kind: "spot", strict: true }; farmHow = "집 마당으로 가서 쓸자"; } else farmHow = "쓸 마당이 없다. 집부터 짓자"; }
  }
  if (S.pos && cur.id === "hmwash" && me.hmOpen && me.inv["돌괭이"] && !me.hmDone) { craftName = null; GUIDE.target = riverSpot(S.pos.y); GUIDE.target.want = "호미 씻어 걸기"; farmHow = "강가에서 흙 묻은 호미를 씻어 걸자"; }   // 호미씻이
  if (S.pos && cur.id === "dmgive") {   // 등목: 물 토기를 길어 가까운 이웃에게
    craftName = null;
    if (!me.inv["물 토기"]) { if (me.inv["토기"]) { GUIDE.target = riverSpot(S.pos.y); GUIDE.target.want = "강물 긷기"; farmHow = "끼얹을 물부터 토기에 길자"; } }
    else { const v = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
      if (v) { GUIDE.target = { x: v[1], y: v[2], kind: "person", pid: v[0], want: "등목해 주기" }; farmHow = josa(`${v[5]}의 등에 찬물을 끼얹어 주자`); } else { GUIDE.target = null; farmHow = "이웃이 보이지 않는다. 마을로 가 보자"; } }
  }
  if (S.pos && cur.id === "jirenfind") {   // 지렁이: 비 온 뒤 가까운 풀숲
    craftName = null; if (bagFull(me)) { const u = unloadTarget(me); if (u) { GUIDE.target = u; farmHow = "가방이 찼다. 창고에 덜어 두자"; } }
    else if (!(S.wx && S.wx.mud)) farmHow = "비가 오면 지렁이가 흙 위로 나온다. 비를 기다리자";
    else { let best = null, bd = 400; for (const [, rs] of S.buckets) for (const r of rs) { if (r.kind !== "grass" || r.amt < 1) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
      if (best) { GUIDE.target = { x: best.x, y: best.y, kind: "grass", id: best.id }; farmHow = "젖은 풀숲을 뜯으며 지렁이를 찾자"; } else farmHow = "풀숲으로 가 보자"; }
  }
  if (S.pos && cur.id === "jirenput") {   // 지렁이: 땅심 낮은 내 밭으로
    const f = myStructs().filter((st) => (st[1] === "밭" || st[1] === "논") && ((st[5] || {})["땅심"] ?? 100) < 100).sort((a, b) => ((a[5] || {})["땅심"] ?? 100) - ((b[5] || {})["땅심"] ?? 100))[0];
    if (f) { craftName = null; GUIDE.target = { x: f[2], y: f[3], kind: "struct", want: "지렁이 놓아주기", strict: true }; farmHow = "땅심이 낮은 밭에 지렁이를 풀자"; }
  }
  if (S.pos && (cur.id === "chukmake" || cur.id === "chukread")) {   // 측우기: 내 밭 곁 빈터에 세우고, 가까운 측우기를 잰다
    if (cur.id === "chukread") { const g = S.structs.filter((st) => st[1] === "측우기").sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0];
      if (g) { craftName = null; GUIDE.target = { x: g[2], y: g[3], kind: "struct", want: "측우기 재기", strict: true }; farmHow = "측우기에 고인 빗물을 재자"; } }
    else if (canCraft("측우기")) { const f = myStructs().find((st) => st[1] === "밭" || st[1] === "논"); const sp = f && openSpot(f[2], f[3]); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.2) { craftName = null; GUIDE.target = sp; farmHow = "밭 곁 빈터로 가서 측우기를 세우자"; } }
  }
  if (S.pos && cur.id === "scgive" && me.inv["새참"]) {   // 새참: 밭 곁 이웃 먼저, 없으면 가까운 이웃
    craftName = null; const fr = (S.balance || {})["sc.field"] ?? 10, atF = (q) => S.structs.some((st) => (st[1] === "밭" || st[1] === "논") && dist(st[2], st[3], q[1], q[2]) <= fr);
    const v = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => (dist(a[1], a[2], S.pos.x, S.pos.y) - (atF(a) ? 300 : 0)) - (dist(b[1], b[2], S.pos.x, S.pos.y) - (atF(b) ? 300 : 0)))[0];
    if (v) { GUIDE.target = { x: v[1], y: v[2], kind: "person", pid: v[0], want: "새참 건네기" }; farmHow = josa(atF(v) ? `밭일하는 ${v[5]}에게 새참을 내가자` : `${v[5]}에게 새참을 건네자 (밭에서 일할 때면 더 좋다)`); } else { GUIDE.target = null; farmHow = "이웃이 보이지 않는다. 마을로 가 보자"; }
  }
  if (S.pos && cur.id === "yaksu" && me.yaksu && me.yaksu.length) { craftName = null; const ys = me.yaksu.slice().sort((a, b) => dist(a[0], a[1], S.pos.x, S.pos.y) - dist(b[0], b[1], S.pos.x, S.pos.y))[0]; GUIDE.target = { x: ys[0], y: ys[1], kind: "struct", want: "약수 마시기" }; farmHow = "바위틈 약수터에서 약수를 떠 마시자"; }   // 약수터
  if (S.pos && cur.id === "tickcheck") { craftName = null; if (me.tickItch) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "몸 살피기", strict: true }; farmHow = "근질거리는 곳을 살펴 진드기를 떼자"; } else farmHow = "풀숲 일을 하고 나면 몸을 살피자"; }   // 진드기
  if (S.pos && cur.id === "bdfind") {   // 버들피리: 강가 25m 안 나무
    craftName = null; let best = null, bd = 1e9;
    for (const [, rs] of S.buckets) for (const r of rs) if (r.kind === "tree" && r.amt > 0 && isWillow(r) && !waspActive(r) && !floodedAt(r.x, r.y, 3)) { const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
    if (best) { GUIDE.target = { x: best.x, y: best.y, kind: "tree", id: best.id }; farmHow = "강가 버드나무에서 가지를 꺾자"; } else farmHow = "강가로 가 버드나무를 찾자";
  }
  if (S.pos && cur.id === "bdplay" && me.inv["버들피리"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "버들피리 불기", strict: true }; farmHow = "버들피리를 불어 보자"; }
  if (S.pos && cur.id === "odilaugh") {   // 오디: 먹고, 보랏빛 입가로 가까운 이웃에게
    craftName = null;
    if (!(me.odiLips > 0) && !me.inv["오디"]) { GUIDE.target = nearestRes("mulberry", 1, 400); farmHow = "뽕나무에서 오디부터 따자"; }
    else if (!(me.odiLips > 0)) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "오디 먹기", strict: true }; farmHow = "오디를 먹자"; }
    else { const v = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
      if (v) { GUIDE.target = { x: v[1], y: v[2], kind: "person", pid: v[0], want: "보랏빛 입가 보여 주기" }; farmHow = josa(`보랏빛 입으로 ${v[5]}에게 가 보자`); } else { GUIDE.target = null; farmHow = "이웃이 보이지 않는다. 마을로 가 보자"; } }
  }
  if (S.pos && cur.id === "odicheong" && !me.inv["오디청"] && (me.inv["오디"] || 0) < 4) { craftName = null; GUIDE.target = nearestRes("mulberry", 1, 400); farmHow = `오디청에 오디가 넷 든다 (${me.inv["오디"] || 0}/4). 뽕나무로`; }
  if (S.pos && cur.id === "odicheong" && me.inv["오디청"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "오디청 마시기", strict: true }; farmHow = "시원하게 오디청을 마시자"; }
  if (S.pos && cur.id === "bingfish" && me.inv["낚싯대"]) { craftName = null; GUIDE.target = fishSpot(me); farmHow = "언 강 얼음 구멍에 낚싯줄을 드리우자. 빙어 떼가 문다"; }   // 빙어
  if (S.pos && cur.id === "binggui" && !me.inv["빙어구이"] && (me.inv["빙어"] || 0) < 3 && me.inv["낚싯대"] && S.wx && S.wx.season === "겨울") { craftName = null; GUIDE.target = fishSpot(me); farmHow = `꼬치에 빙어 셋이 든다 (${me.inv["빙어"] || 0}/3). 얼음 구멍으로`; }
  if (S.pos && cur.id === "binggui" && me.inv["빙어구이"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "빙어구이 먹기", strict: true }; farmHow = "노릇한 빙어구이를 먹자"; }
  if (S.pos && cur.id === "tokki") {   // 토끼몰이: 가까운 이웃 곁으로 (멀면 해 있을 때만)
    craftName = null;
    if (!me.tkOpen) { GUIDE.target = null; farmHow = "눈이 푹푹 쌓인 겨울 낮을 기다리자"; }
    else { const q = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
      if (q && dist(q[1], q[2], S.pos.x, S.pos.y) < 120) { GUIDE.target = { x: q[1], y: q[2], kind: "person", pid: q[0], want: "토끼몰이" }; farmHow = me.tkRest > 0 ? `숨 돌리고 다시 몰자 (${me.tkRest}초)` : `${q[5]}와(과) 함께 눈밭을 몰자`; }
      else { GUIDE.target = null; farmHow = "함께 몰 이웃이 곁에 없다"; } }
  }
  if (S.pos && (cur.id === "sirhang" || (cur.id === "sirsoup" && !me.inv["시래깃국"] && (me.inv["시래기"] || 0) < 2))) {   // 시래기: 덕장에 걸고 마르면 거둔다
    const rk = myStructs().find((st) => st[1] === "덕장"), fi = (rk && rk[5]) || {}; craftName = null;
    if (!rk) { craftName = canCraft("덕장") ? "덕장" : null; farmHow = "무청 걸 덕장부터 세우자"; }
    else if (fi["말린 생선"] || fi["육포"] || fi["곶감"] || fi["말린 고사리"] || fi["시래기"]) { GUIDE.target = { x: rk[2], y: rk[3], kind: "struct", want: "거두기" }; farmHow = "다 마른 것을 거두자"; }
    else if (me.inv["무청"]) { GUIDE.target = { x: rk[2], y: rk[3], kind: "struct", want: "걸기" }; farmHow = "무청을 덕장에 엮어 걸자"; }
    else if (fi["무청"]) { GUIDE.target = { x: rk[2] + 1.8, y: rk[3] + 1.5, kind: "spot", strict: true }; farmHow = `무청이 마르는 중 (${Math.ceil((fi["말림"] || 0) / 60)}분)`; }
  }
  if (S.pos && cur.id === "sirsoup" && me.inv["시래깃국"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "시래깃국 먹기", strict: true }; farmHow = "뜨끈한 시래깃국을 먹자"; }
  if (S.pos && cur.id === "jokscoop" && me.inv["족대"]) {   // 천렵: 강가로 (이웃이 강가에 있으면 그 곁)
    craftName = null;
    if (S.wx && (S.wx.flood || 0) >= ((S.balance || {})["muk.flood"] ?? 0.5)) { GUIDE.target = null; farmHow = "강물이 불었다. 물이 빠지면 족대질하고 그동안 다른 일을 하자"; }
    else { GUIDE.target = Object.assign(riverSpot(S.pos.y), { kind: "spot", want: "족대" }); farmHow = "강가 물풀 밑을 족대로 훑어 뜨자"; }
  }
  if (S.pos && cur.id === "halolook") {   // 달무리: 지붕 밖 코앞에서 올려다본다 (불빛 안)
    craftName = null;
    if (!(S.wx && S.wx.halo)) { GUIDE.target = null; farmHow = "맑은 밤 달 둘레를 살피자. 무리가 지면 이튿날 비가 온다"; }
    else if (me.safe === "shelter") { const f = nearFire(25, true); GUIDE.target = f ? { x: f[1] + 1.2, y: f[2] + 1, kind: "spot", want: "달무리 보기", strict: true } : null; farmHow = "지붕 밑에선 하늘이 안 보인다. 불가로 나가 올려다보자"; }
    else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "달무리 보기", strict: true }; farmHow = "고개를 들어 달무리를 보자"; }
  }
  if (S.pos && cur.id === "majung") {   // 마중: 갓 온 사람에게로 (멀면 해 있을 때만)
    craftName = null;
    const nw = curPeople().filter((q) => q[0] !== me.id && (q[4] & 8192) && !(me.majungTo || []).includes(q[0])).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
    if (!shareFood(me.inv)) { GUIDE.target = null; farmHow = "건넬 먹을 것이 없다. 열매라도 따 두자"; }
    else if (nw) { GUIDE.target = { x: nw[1], y: nw[2], kind: "person", pid: nw[0], want: "마중" }; farmHow = `갓 온 ${nw[5]}에게 먹을 것을 건네자`; }
    else { GUIDE.target = null; farmHow = "열차 칸이 또 처박히면 새 사람이 온다. 그때 마중 가자"; }
  }
  if (S.pos && cur.id === "efbuild") {   // 전기 울타리 (327장): 밭 곁 ef.range 안 빈터에 세운다
    const f = myStructs().find((st) => (st[1] === "밭" || st[1] === "논") && ((st[5] || {})["자람"] || 0) > 0) || myStructs().find((st) => st[1] === "밭" || st[1] === "논");
    if (f && canCraft("전기 울타리")) { const R = ((S.balance || {})["ef.range"] ?? 8) - 1.0; let sp = null; for (let r = 4.3; r <= R && !sp; r += 0.7) for (let k = 0; k < 16; k++) { const a = (k / 16) * TAU, x = f[2] + Math.cos(a) * r, y = f[3] + Math.sin(a) * r; if (!S.structs.some((st) => st[1] !== "돌길" && dist(st[2], st[3], x, y) < 4.2) && cellAt(x, y) !== TERRAIN.w && !inWreck(x, y)) { sp = { x, y }; break; } }
      if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.2) { craftName = null; GUIDE.target = { x: sp.x, y: sp.y, kind: "spot", strict: true }; farmHow = "밭가 빈터로 가서 전기 울타리를 세우자"; } }
  }
  if (S.pos && cur.id === "gorrattle") {   // 고라니: 자라는 밭 곁 gor.range 안 빈터에 딸랑이 줄
    const f = myStructs().find((st) => st[1] === "밭" && ((st[5] || {})["자람"] || 0) > 0) || myStructs().find((st) => st[1] === "밭");
    if (f && canCraft("딸랑이 줄")) { const R = ((S.balance || {})["gor.range"] ?? 11) - 2.6; let sp = null; for (let r = 4.3; r <= R && !sp; r += 0.7) for (let k = 0; k < 16; k++) { const a = (k / 16) * TAU, x = f[2] + Math.cos(a) * r, y = f[3] + Math.sin(a) * r; if (!S.structs.some((st) => st[1] !== "돌길" && dist(st[2], st[3], x, y) < 4.2) && cellAt(x, y) !== TERRAIN.w && !inWreck(x, y)) { sp = { x, y }; break; } }
      if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.2) { craftName = null; GUIDE.target = { x: sp.x, y: sp.y, kind: "spot", strict: true }; farmHow = "밭가 빈터로 가서 딸랑이 줄을 치자"; } }
    else if (!canCraft("딸랑이 줄") && (me.inv["조가비"] || 0) < 6) { const r = nearestRes("shell", 1, 400); if (r) { craftName = null; GUIDE.target = r; farmHow = `강가에서 조가비 줍기 (${me.inv["조가비"] || 0}/6)`; } }
  }
  if (S.pos && cur.id === "dapgyo") {   // 다리밟기: 대보름 밤 다리 건너편 둑까지 오가기 (21장 cross 와 같은 길)
    craftName = null;
    const br = S.structs.filter((st) => st[1] === "다리" || st[1] === "징검다리").sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0];
    if (!br) { GUIDE.target = null; farmHow = "강에 다리나 징검다리가 있어야 밟는다"; }
    else if (!me.dapOpen) { GUIDE.target = null; farmHow = "다리밟기는 대보름 달이 뜬 밤에 한다"; }
    else if (!((me.torch || 0) > 0) && ((me.inv["라이터"] && (me.lighter || 0) > 0) || me.inv["성냥"]) && me.inv["횃불"]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "횃불 붙이기", strict: true }; farmHow = "어둠 속으로 나서기 전에 횃불부터 붙이자 (호랑이가 불빛을 꺼린다)"; }
    else if (!((me.torch || 0) > 0) && ((me.inv["라이터"] && (me.lighter || 0) > 0) || me.inv["성냥"]) && canCraft("횃불")) { GUIDE.target = null; craftName = "횃불"; farmHow = "어둠 속으로 나서기 전에 횃불부터 만들자"; }
    else {
      GUIDE.target = bridgeCrossTarget(br);
      farmHow = `달빛 아래 ${br[1]}를 건너자 (${me.dapNow || 0}/${Math.round((S.balance || {})["dap.need"] ?? 3)})`;
    }
  }
  if (S.pos && cur.id === "gwidrink") { craftName = null; if (me.gwiOpen && me.inv["막걸리"]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "귀밝이술 마시기", strict: true }; farmHow = "대보름 아침이다. 막걸리 한 모금으로 귀를 적시자"; } else { GUIDE.target = null; farmHow = me.inv["막걸리"] ? "귀밝이술은 정월 대보름 아침에 마신다" : "귀밝이술로 쓸 막걸리를 빚어 두자"; } }   // 귀밝이술
  if (S.pos && cur.id === "ogokshare" && !(S.wx && S.wx.daebo)) { craftName = null; GUIDE.target = null; farmHow = "정월 대보름(봄 보름날)에 나누자. 오곡밥을 챙겨 두자"; }
  else if (S.pos && cur.id === "ogokshare" && me.inv["오곡밥"]) {   // 오곡밥: 아직 안 준 가까운 이웃에게
    craftName = null; const given = me.ogokTo || [], v = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2) && !given.includes(q[0])).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
    if (v) { GUIDE.target = { x: v[1], y: v[2], kind: "person", pid: v[0], want: "오곡밥 나누기" }; farmHow = josa(`${v[5]}에게 오곡밥을 나누자 (${given.length}/3집)`); } else { GUIDE.target = null; farmHow = "오곡밥을 나눌 이웃이 보이지 않는다. 마을로 가 보자"; }
  }
  if (S.pos && cur.id === "buchaegift" && me.inv["부채"]) {   // 단오 부채: 가까운 이웃에게
    craftName = null; const v = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
    if (v) { GUIDE.target = { x: v[1], y: v[2], kind: "person", pid: v[0], want: "부채 건네기" }; farmHow = josa(`${v[5]}에게 단오 부채를 건네자`); } else { GUIDE.target = null; farmHow = "이웃이 보이지 않는다. 마을로 가 보자"; }
  }
  if (S.pos && cur.id === "yggift" && me.inv["약과"]) {   // 약과: 가까운 이웃(낯선 사람 먼저)에게 건넨다
    craftName = null; const v = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
    if (v) { GUIDE.target = { x: v[1], y: v[2], kind: "person", pid: v[0], want: "약과 건네기" }; farmHow = josa(`${v[5]}에게 약과를 건네자`); } else { GUIDE.target = null; farmHow = "이웃이 보이지 않는다. 마을로 가 보자"; }
  }
  if (S.pos && (cur.id === "otfind" || (cur.id === "otbowl" && (me.inv["옻"] || 0) < 2 && !me.inv["옻칠 그릇"]) || (cur.id === "otdak" && me.inv["옻닭"]))) {   // 옻: 장갑 끼고 옻나무로, 옻닭은 가려움이 가라앉은 뒤
    craftName = null;
    if (cur.id === "otdak") { if ((me.otItch || 0) > 0) { const h = homeStruct(); if (h) GUIDE.target = { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true }; farmHow = `옻이 가라앉으면 옻닭을 먹자 (${Math.ceil(me.otItch / 60)}분)`; } else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "옻닭 먹기", strict: true }; farmHow = "옻닭을 먹자"; } }
    else if (bagFull(me)) { const u = unloadTarget(me); if (u) { GUIDE.target = u; farmHow = "가방이 찼다. 창고에 덜어 두자"; } }
    else if (!me.inv["털장갑"] && canCraft("털장갑")) { craftName = "털장갑"; farmHow = "맨손에 옻이 오르지 않게 털장갑부터"; }
    else { let best = null, bd = 500; for (const [, rs] of S.buckets) for (const r of rs) { if (!isOt(r) || r.amt < 1 || waspActive(r)) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
      if (best) { GUIDE.target = { x: best.x, y: best.y, kind: "tree", id: best.id }; farmHow = "칼금 자국 난 옻나무에서 나무를 하며 옻을 받자"; } else farmHow = "가까이에 옻나무가 없다. 더 둘러보자"; }
  }
  if (S.pos && cur.id === "sjlisten") { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "소쩍새", strict: true }; farmHow = "숲 쪽 어둠에 귀를 기울이자"; }   // 소쩍새: 봄밤 그 자리에서 듣는다
  if (S.pos && (cur.id === "cgwait" || (cur.id === "cgstew" && me.inv["청국장찌개"]))) {   // 청국장: 불 곁·지붕 밑에서 띄우기, 다 끓였으면 먹기
    craftName = null;
    if (cur.id === "cgstew") { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "청국장찌개 먹기", strict: true }; farmHow = "끓인 청국장찌개를 먹자"; }
    else { const B_ = S.balance || {}, f = nearFire(80, true), h = homeStruct(); const pct = Math.min(99, Math.floor(100 * (me.cgWarm || 0) / (B_["cg.time"] ?? 900)));
      if (me.safe === "fire" || me.safe === "shelter") { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "콩 띄우기", strict: true }; farmHow = `따뜻한 데서 콩이 뜨는 중 (${pct}%)`; }
      else if (f) { GUIDE.target = { x: f[1] + 1.2, y: f[2] + 0.8, kind: "spot", strict: true }; farmHow = `타는 불 곁에서 콩을 띄우자 (${pct}%)`; }
      else if (h) { GUIDE.target = { x: h[2], y: h[3], kind: "struct" }; farmHow = `지붕 밑에서 콩을 띄우자 (${pct}%)`; } else farmHow = "불을 피워 곁에서 콩을 띄우자"; }
  }
  if (S.pos && (cur.id === "ssukpick" || cur.id === "ssuktteum" || cur.id === "ssuktteok")) {   // 쑥: 봄 풀숲, 뜸은 그 자리에서, 쑥떡은 밥부터
    if (cur.id === "ssuktteum" && me.inv["뜸쑥"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "뜸 뜨기", strict: true }; farmHow = "뜸쑥으로 뜸을 뜨자"; }
    else if (cur.id === "ssuktteok" && !me.inv["쌀밥"] && !me.inv["쑥떡"]) { craftName = canCraft("쌀밥") ? "쌀밥" : null; farmHow = craftName ? "쑥떡 칠 쌀밥부터 짓자" : "쑥떡엔 쌀밥이 있어야 한다. 벼를 거두어 밥을 짓자"; }
    else if (cur.id === "ssukpick" && !bagFull(me)) { craftName = null; const r = nearestRes("grass", 1, 300); if (r) { GUIDE.target = r; farmHow = "봄 풀숲에서 풀을 뜯으며 쑥을 찾자"; } }
  }
  if (S.pos && (cur.id === "crowfind" || cur.id === "crowfield")) {   // 까마귀: 조용히 맴도는 곳(호랑이 없음)으로 가 보고, 갓 뿌린 밭 곁엔 허수아비
    if (cur.id === "crowfind") { const c = (S.wx.crows || []).filter((x) => !x[3]).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0]; craftName = null; if (c) { GUIDE.target = { x: c[1] + 1.5, y: c[2] + 1, kind: "spot", strict: true }; farmHow = "까마귀 떼가 맴도는 곳으로 가 보자"; } else { const h = homeStruct(); if (h) GUIDE.target = { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true }; farmHow = (S.wx.crows || []).length ? "까마귀가 유난히 시끄럽다. 호랑이가 곁에 있으니 물러나 기다리자" : "맴도는 까마귀 떼가 없다. 하늘을 살피며 다른 일을 하자"; } }
    else { const CR = ["씨앗", "콩", "볍씨", "배추씨", "목화씨", "참외씨", "호박씨", "메밀", "보리", "옥수수씨", "감자", "들깨", "무씨", "고구마"], f = myStructs().find((st) => (st[1] === "밭" || st[1] === "논") && ((st[5] || {})["자람"] || 0) < ((S.balance || {})["crow.young"] ?? 10) && CR.some((k) => ((st[5] || {})[k] || 0) >= 2));
      if (f && canCraft("허수아비")) { const R = ((S.balance || {})["scare.range"] ?? 8) - 0.8; let sp = null; for (let r = 4.3; r <= R && !sp; r += 0.7) for (let k = 0; k < 16; k++) { const a = (k / 16) * TAU, x = f[2] + Math.cos(a) * r, y = f[3] + Math.sin(a) * r; if (!S.structs.some((st) => st[1] !== "돌길" && dist(st[2], st[3], x, y) < 4.2) && cellAt(x, y) !== TERRAIN.w && !inWreck(x, y)) { sp = { x, y }; break; } }
        if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.2) { craftName = null; GUIDE.target = { x: sp.x, y: sp.y, kind: "spot", strict: true }; farmHow = "갓 뿌린 밭 곁 빈터로 가서 허수아비를 세우자"; } } }
  }
  if (S.pos && (cur.id === "gosaripick" || cur.id === "gosaridry" || (cur.id === "gosarinamul" && me.inv["고사리나물"]))) {   // 고사리: 봄 숲 풀숲, 삶아 덕장에 말리고, 볶은 나물은 그 자리에서 먹기
    const rk = myStructs().find((st) => st[1] === "덕장"), fi = (rk && rk[5]) || {};
    if (cur.id === "gosarinamul") { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "고사리나물 먹기", strict: true }; farmHow = "고사리나물을 먹자"; }
    else if (cur.id === "gosaridry") { craftName = null;
      if (!rk) { craftName = canCraft("덕장") ? "덕장" : null; farmHow = "고사리 걸 덕장부터 세우자"; }
      else if (fi["말린 생선"] || fi["육포"] || fi["곶감"] || fi["말린 고사리"]) { GUIDE.target = { x: rk[2], y: rk[3], kind: "struct", want: "거두기" }; farmHow = "다 마른 것을 거두자"; }
      else if (me.inv["삶은 고사리"]) { GUIDE.target = { x: rk[2], y: rk[3], kind: "struct", want: "걸기" }; farmHow = "삶은 고사리를 덕장에 걸자"; }
      else if (fi["삶은 고사리"]) { GUIDE.target = { x: rk[2] + 1.8, y: rk[3] + 1.5, kind: "spot", strict: true }; farmHow = `고사리가 마르는 중 (${Math.ceil((fi["말림"] || 0) / 60)}분)`; } }
    else if (bagFull(me)) { craftName = null; const u = unloadTarget(me); if (u) { GUIDE.target = u; farmHow = "가방이 찼다. 창고에 덜어 두자"; } }
    else { craftName = null; let best = null, bd = 400; for (const [, rs] of S.buckets) for (const r of rs) { if (r.kind !== "grass" || r.amt < 1) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y) * (cellAt(r.x, r.y) === TERRAIN.f ? 0.6 : 1); if (d < bd) { bd = d; best = r; } }
      if (best) { GUIDE.target = { x: best.x, y: best.y, kind: "grass", id: best.id }; farmHow = "숲 그늘 풀숲에서 풀을 뜯으며 고사리를 찾자"; } else farmHow = "가까이에 풀숲이 없다. 더 둘러보자"; }
  }
  if (S.pos && (cur.id === "jeotdok" || cur.id === "jeotput" || cur.id === "jeottake" || cur.id === "jeotrice")) {   // 젓갈: 집 곁에 젓독, 소금에 절여 담그고, 삭으면 떠서 밥에 곁들인다
    const h = homeStruct(), jar = myStructs().find((st) => st[1] === "젓독"), ji = (jar && jar[5]) || {}, RICE = ["쌀밥", "보리밥", "콩조밥", "조 죽"];
    if (cur.id === "jeotdok") { if (h && canCraft("젓독") && dist(h[2], h[3], S.pos.x, S.pos.y) > 8) { craftName = null; GUIDE.target = { x: h[2] - 3, y: h[3] + 3, kind: "spot", strict: true }; farmHow = "집 곁 그늘에 젓독을 묻자"; } }
    else if (cur.id === "jeotput" && jar) { craftName = null; const ok = me.inv["소금"] && ((me.inv["물고기"] || 0) >= 2 || (me.inv["다슬기"] || 0) >= 6 || (me.inv["참게"] || 0) >= 3); if (ok) { GUIDE.target = { x: jar[2], y: jar[3], kind: "struct", want: "젓 담그기" }; farmHow = "소금에 절여 젓독에 담그자"; } else farmHow = !me.inv["소금"] ? "젓을 절일 소금이 있어야 한다" : "젓감이 모자라다. 물고기를 잡아 오자"; }
    else if (cur.id === "jeottake" && jar) { craftName = null; if ((ji["젓"] || 0) > 0) { GUIDE.target = { x: jar[2], y: jar[3], kind: "struct", want: "젓갈 뜨기" }; farmHow = "곰삭은 젓갈을 떠 오자"; } else { if (h) GUIDE.target = { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true }; farmHow = "젓이 삭기를 기다리자 (이틀쯤)"; } }
    else if (cur.id === "jeotrice") { const r = RICE.find((k) => me.inv[k]); if (r) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "젓갈 곁들여", strict: true }; farmHow = `${r}에 젓갈을 곁들여 먹자`; } else { const c = RICE.find((k) => canCraft(k)); if (c) craftName = c; farmHow = "젓갈에 곁들일 밥을 짓자"; } }
  }
  if (S.pos && cur.id === "efon") { const ef = myStructs().find((st) => st[1] === "전기 울타리"); if (ef) { craftName = null; GUIDE.target = { x: ef[2], y: ef[3], kind: "struct", want: "울타리에 전지" }; } }   // 전기 울타리 (327장)
  if (S.pos && cur.id === "polebuild" && canCraft("전봇대")) {   // 전봇대 (343장): 발전기(또는 전기 든 전봇대)에서 집 쪽으로 span-3m
    const span = (S.balance || {})["pole.span"] ?? 20, h = homeStruct(), src = myStructs().filter((st) => st[1] === "물레 발전기" || st[1] === "바람 발전기" || (st[1] === "전봇대" && (st[5] || {})["전기"])).sort((a, b) => (h ? dist(a[2], a[3], h[2], h[3]) - dist(b[2], b[3], h[2], h[3]) : 0))[0];
    if (src) { const tx = h ? h[2] : S.pos.x, ty = h ? h[3] : S.pos.y, dd = Math.max(1, dist(src[2], src[3], tx, ty)); let sp = null;
      for (const r of [span - 3, span - 6, span - 9, 8, 6]) for (const da of [0, 0.4, -0.4, 0.8, -0.8]) { if (sp) break; const a = Math.atan2(ty - src[3], tx - src[2]) + da, x = src[2] + Math.cos(a) * Math.min(r, dd), y = src[3] + Math.sin(a) * Math.min(r, dd), c = cellAt(x, y); if (c === TERRAIN.w || c === TERRAIN.c || inWreck(x, y) || S.structs.some((st) => st[1] !== "돌길" && dist(st[2], st[3], x, y) < 4.4)) continue; sp = { x: x - 2, y, kind: "spot", strict: true }; }
      if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.2) { craftName = null; GUIDE.target = sp; farmHow = "발전기에서 집 쪽으로 전봇대 세울 자리로 가자"; } } }
  if (S.pos && cur.id === "tentpack") { const tn = myStructs().find((st) => st[1] === "텐트"); if (tn) { craftName = null; GUIDE.target = { x: tn[2], y: tn[3], kind: "struct", want: "텐트 걷어" }; } }   // 텐트 (342장)
  if (S.pos && cur.id === "flaskfill" && me.inv["물 토기"]) { const lf = nearFire(200, true); if (lf) { craftName = null; GUIDE.target = { x: lf[1] + 1.5, y: lf[2] + 0.5, kind: "spot", want: "보온병" }; } }   // 보온병 (341장)
  if (S.pos && cur.id === "gulset") { const h = homeStruct(); if (h && me.safe !== "shelter") { craftName = null; GUIDE.target = { x: h[2], y: h[3], kind: "spot", want: "굴뚝" }; } }   // 굴뚝 (338장)
  if (S.pos && cur.id === "alarmon") { const al = myStructs().find((st) => st[1] === "경보기"); if (al) { craftName = null; GUIDE.target = { x: al[2], y: al[3], kind: "struct", want: "경보기에 전지" }; } }   // 경보기 (336장)
  if (S.pos && cur.id === "pumpbuild" && canCraft("양수기")) { const sp = pumpSpot(); if (!sp) { craftName = null; farmHow = "강가 밭이나 우물 곁 밭이 있어야 양수기를 댈 수 있다"; } else if (dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.2) { craftName = null; GUIDE.target = sp; farmHow = "밭 곁 강가나 우물 옆으로 가자"; } }   // 양수기 (345장)
  if (S.pos && cur.id === "tongcan" && !me.inv["생고기"] && me.inv["물고기"] && craftName === "통조림") craftName = "생선 통조림";   // 통조림 (374장): 물고기면 생선 통조림
  if (S.pos && cur.id === "glfly" && me.inv["행글라이더"]) { craftName = null; if (me.glOk) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "행글라이더로" }; farmHow = "힘껏 달려 뛰어내리자 (행동 단추)"; } else { const tw = myStructs().find((st) => st[1] === "망루"); let best = null, bd = 1e9; for (let r = 4; r <= 160 && !best; r += 4) for (let k = 0; k < Math.max(8, r); k++) { const a = k / Math.max(8, r) * Math.PI * 2, x = S.pos.x + Math.cos(a) * r, y = S.pos.y + Math.sin(a) * r, c = cellAt(x, y); if (c === TERRAIN.r || c === TERRAIN.c) { const d = dist(x, y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = { x: S.pos.x + (x - S.pos.x) * (d - 1.5) / d, y: S.pos.y + (y - S.pos.y) * (d - 1.5) / d }; } } } if (tw && (!best || dist(tw[2], tw[3], S.pos.x, S.pos.y) < bd)) { GUIDE.target = { x: tw[2], y: tw[3], kind: "struct", want: "망루" }; farmHow = "망루에 올라가 뛰어내리자"; } else if (best) { GUIDE.target = { x: best.x, y: best.y, kind: "spot", strict: true }; farmHow = "바위 끝으로 가서 뛰어내리자"; } } }   // 행글라이더 (394장)
  if (S.pos && cur.id === "cardrive" && me.inv["증기 자동차"]) { craftName = null; if (!me.carOn) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "증기 자동차 몰기" }; farmHow = "증기 자동차에 올라 솥을 데우자 (행동 단추)"; } else { const h = homeStruct(), a = h ? Math.atan2(S.pos.y - h[3], S.pos.x - h[2]) + 0.6 : 0, cx = h ? h[2] : S.pos.x, cy = h ? h[3] : S.pos.y; let tx = cx + Math.cos(a) * 40, ty = cy + Math.sin(a) * 40; for (let k = 0; k < 12 && (cellAt(tx, ty) === TERRAIN.w || cellAt(tx, ty) === TERRAIN.f || cellAt(tx, ty) === TERRAIN.c || cellAt(tx, ty) === TERRAIN.r); k++) { const b = a + (k + 1) * 0.5; tx = cx + Math.cos(b) * 40; ty = cy + Math.sin(b) * 40; } GUIDE.target = { x: tx, y: ty, kind: "spot", strict: true }; farmHow = `덜컹덜컹 들판을 달리자 (${me.carDist || 0}/50m)`; } }   // 증기 자동차 (393장)
  if (S.pos && cur.id === "grambuild" && canCraft("축음기")) { const sp = nearHomeSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.2) { craftName = null; GUIDE.target = sp; farmHow = "집 곁 빈 자리로 가서 놓자"; } }   // 축음기 (392장)
  if (S.pos && cur.id === "cargosend" && (me.railAt || (me.rail && me.rail.length))) { craftName = null; GUIDE.target = me.railAt ? { x: me.railAt[0], y: me.railAt[1], kind: "struct", want: "화물칸에" } : { x: S.pos.x, y: S.pos.y, kind: "spot", want: "화물칸에" }; }
  if (S.pos && cur.id === "stiltride" && me.inv["죽마"]) { craftName = null; if (!me.stiltOn) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "죽마에 오르기", strict: true }; farmHow = "죽마에 올라서자"; } else { const h = homeStruct(), a = (S.clockDay || 0) % 2 ? 0.8 : -0.8; GUIDE.target = h ? { x: h[2] + Math.cos(a) * 14, y: h[3] + Math.sin(a) * 14, kind: "spot", strict: true } : null; farmHow = "휘청이지 않게 천천히 걸어 보자"; } }   // 427장
  if (S.pos && cur.id === "racebuild" && canCraft("청백기")) { const sp = nearHomeSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.2) { craftName = null; GUIDE.target = sp; farmHow = "집 곁 빈자리로 가서 꽂자"; } }   // 434장
  if (S.pos && cur.id === "racerun") { const rc = (me.races || []).find((r) => r[7]); const fl = myStructs().find((st) => st[1] === "청백기"); craftName = null; if (rc && !rc[6]) { GUIDE.target = { x: rc[1], y: rc[2], kind: "spot", strict: true, run: true }; farmHow = "땅! 결승선까지 달려라"; } else if (fl && !rc) { GUIDE.target = { x: fl[2], y: fl[3], kind: "struct", want: "달리기 시합" }; farmHow = "이웃이 모이면 시합을 열자"; } }   // 434장
  if (S.pos && cur.id === "washbuild" && canCraft("세탁기")) { const sp = nearHomeSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.2) { craftName = null; GUIDE.target = sp; farmHow = "집 곁 빈자리로 가서 놓자"; } }   // 433장
  if (S.pos && cur.id === "washrun") { const wm = myStructs().find((st) => st[1] === "세탁기"); if (wm) { craftName = null; const wf = wm[5] || {}, need = (S.balance || {})["wash.water"] ?? 2; if ((wf["돎"] || 0) > 0) { GUIDE.target = { x: wm[2], y: wm[3], kind: "struct", want: "세탁기가 돈다" }; farmHow = "다 돌 때까지 곁에 있자"; } else if ((wf["물"] || 0) < need && !me.inv["물 토기"]) { farmHow = "물 토기에 물을 떠 오자"; const w = nextStepFor("물 토기"); craftName = w.craft || null; if (w.target) GUIDE.target = w.target; } else { GUIDE.target = { x: wm[2], y: wm[3], kind: "struct", want: (wf["물"] || 0) < need ? "세탁기에 물 붓기" : "세탁기 돌리기" }; farmHow = (wf["물"] || 0) < need ? "통에 물을 붓자" : "세탁기를 돌리자"; } } }   // 433장
  if (S.pos && cur.id === "lynx" && !me.lynxSeen) { const tr = nearestRes("tree", 1, 60); if (tr) { craftName = null; GUIDE.target = tr; farmHow = "겨울 어스름 숲 가장자리를 지나 보자 (가지 위를 조심)"; } }   // 432장
  if (S.pos && cur.id === "hanpa") { const hf = nearFire(60, true), hp = (hf && hf[5]) || {}, stock = hf ? hf[3] + (hp["장작"] || 0) * 240 + (hp["나뭇가지"] || 0) * 60 + (me.inv["장작"] || 0) * 240 + (me.inv["나뭇가지"] || 0) * 60 : 0; craftName = null; if (hf && stock < 3000 && !bagFull(me) && ((me.inv["장작"] || 0) + (me.inv["나뭇가지"] || 0)) < 6) { const tr = nearestRes("tree", 1, 40); if (tr) { GUIDE.target = tr; farmHow = "한파엔 불이 빨리 탄다. 땔감을 곱절로 모으자"; } } else if (hf && ((me.inv["장작"] || 0) + (me.inv["나뭇가지"] || 0)) > 0 && stock < 6000) { GUIDE.target = { x: hf[1], y: hf[2], kind: "fire", want: "장작더미에" }; farmHow = "장작더미에 쌓아 두자"; } else if (hf) { GUIDE.target = { x: hf[1], y: hf[2], kind: "spot", strict: true }; farmHow = "불 곁에서 한파가 지나가길 기다리자"; } }   // 431장
  if (S.pos && cur.id === "diarywrite" && me.inv["일기장"]) { craftName = null; const dk = (S.snaps[S.snaps.length - 1] || {}).dark || 0; if (!me.inv["먹"]) { farmHow = "먹부터 갈자 (숯 1, 물 토기)"; craftName = "먹"; } else if (dk < ((S.balance || {})["diary.dark"] ?? 0.3)) { farmHow = "해가 지면 쓰자. 그때까지 하던 일을"; } else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "일기 쓰기", strict: true }; farmHow = "불빛 아래서 오늘 하루를 적자"; } }   // 430장
  if (S.pos && cur.id === "trialopen") { const bq = curPeople().filter((q) => q[0] !== me.id && (q[4] & 4096)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0]; if (bq) { craftName = null; GUIDE.target = (me.trials || []).length ? { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true } : { x: bq[1], y: bq[2], kind: "spot", want: "의 재판 열기" }; farmHow = (me.trials || []).length ? "마을 사람들이 돌을 놓는다. 판결을 기다리자" : "묶인 사람 곁에서 재판을 열자"; } }   // 429장
  if (S.pos && cur.id === "skiride" && me.inv["스키"]) { craftName = null; if (!me.skiOn) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "스키 신기", strict: true }; farmHow = "스키를 신고 폴을 짚자"; } else { const h = homeStruct(), a = Math.floor((me.skiM || 0) / 12) % 2 ? 2.4 : -2.4; GUIDE.target = h ? { x: h[2] + Math.cos(a) * 22, y: h[3] + Math.sin(a) * 22, kind: "spot", strict: true } : null; farmHow = "나무를 피해 쓰윽 미끄러져 보자"; } }   // 428장
  if (S.pos && cur.id === "goatpen") { const sp = nearHomeSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.2 && canCraft("염소 우리")) { craftName = null; GUIDE.target = sp; farmHow = "집 곁 빈자리로 가자"; } }   // 425장
  if (S.pos && (cur.id === "goatput" || cur.id === "goatmilk")) { const st = myStructs().find((x) => x[1] === "염소 우리"), fi = st ? st[5] || {} : {}, fod = ["마른풀", "솔잎", "나물", "열매", "고사리"].some((k) => me.inv[k]); if (st) { craftName = null;
    if (cur.id === "goatput") { GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "새끼 염소" }; farmHow = "우리 곁에서 새끼 염소를 넣자"; }
    else if (fi["우유"]) { GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "젖 짜기" }; farmHow = "쪼그려 앉아 젖을 짜자"; }
    else if ((fi["꼴"] || 0) < (fi["염소"] || 0) && fod) { GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "꼴" }; farmHow = "구유에 꼴을 넣자"; }
    else if ((fi["꼴"] || 0) < (fi["염소"] || 0)) { const r = nearestRes("grass", 1, 120); if (r) { GUIDE.target = r; farmHow = "꼴로 줄 마른풀을 뜯자"; } }
    else { const f = nearFire(60, true); GUIDE.target = f ? { x: f[1] + 1.5, y: f[2] + 1, kind: "spot", strict: true } : { x: st[2] + 2, y: st[3] + 1, kind: "spot", strict: true }; farmHow = "꼴을 넣었다. 날이 밝으면 젖이 돈다. 불 곁에서 기다리자"; } } }   // 425장
  if (S.pos && cur.id === "votebox") { const v = (S.villages || []).find((v) => v[0] === me.village); const sp = v && nearHomeSpot(), ok = sp && dist(sp.x, sp.y, v[2], v[3]) < ((S.balance || {})["village.radius"] ?? 60) - 5; if (v && canCraft("투표함") && ok && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.2) { craftName = null; GUIDE.target = sp; farmHow = "마을 안 빈자리로 가자"; } }   // 424장
  if (S.pos && cur.id === "votecast") { const st = S.structs.find((x) => x[1] === "투표함" && x[4] === me.id); if (st) { craftName = null; const open = (st[5] || {})["투표"]; GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: open ? "나를 이장으로" : "이장 선거 열기" }; farmHow = open ? "한지에 꾹 눌러 찍어 한 표를 던지자" : "투표함 곁에서 이장 선거를 열자"; } }   // 424장
  if (S.pos && cur.id === "brush" && me.inv["칫솔"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "이 닦기" }; farmHow = me.inv["소금"] ? "소금을 찍어 치카치카 닦자" : "소금이 있으면 말끔하다. 없으면 맨 칫솔로라도"; }   // 423장
  if (S.pos && cur.id === "gobuild") { const sp = nearHomeSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 3 && canCraft("바둑판")) { craftName = null; GUIDE.target = Object.assign({ kind: "spot", strict: true }, sp); farmHow = "집 곁 빈자리로 가자"; } }   // 422장
  if (S.pos && cur.id === "goplay") { const st = S.structs.find((x) => x[1] === "바둑판" && x[4] === me.id); if (st) { craftName = null; GUIDE.target = (st[5] || {})["대국"] ? { x: st[2] + 1.2, y: st[3] + 0.6, kind: "spot", strict: true } : { x: st[2], y: st[3], kind: "struct", want: "바둑" }; farmHow = (st[5] || {})["대국"] ? "딱- 딱- 수를 읽으며 판 앞에 앉아 있자" : "바둑판 앞에서 한 판 두자고 하자"; } }   // 422장
  if (S.pos && cur.id === "irnpress" && me.inv["다리미"]) { craftName = null; const f = nearFire(200); if (f && dist(f[1], f[2], S.pos.x, S.pos.y) > 2.5) GUIDE.target = { x: f[1], y: f[2], kind: "fire" }; else GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "다리미" }; farmHow = "타는 불 곁에서 숯불을 담아 옷을 다리자"; }   // 421장
  if (S.pos && cur.id === "polbuild") { const sp = nearHomeSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 3 && canCraft("파출소")) { craftName = null; GUIDE.target = Object.assign({ kind: "spot", strict: true }, sp); farmHow = "마을 어귀 빈자리로 가자"; } }   // 420장
  if (S.pos && cur.id === "pdfly" && me.inv["풍등"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "풍등" }; farmHow = "어두워지면 소원을 빌며 풍등을 띄우자"; }   // 418장
  if (S.pos && cur.id === "popbuild") { const sp = nearHomeSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 3 && canCraft("뻥튀기 기계")) { craftName = null; GUIDE.target = Object.assign({ kind: "spot", strict: true }, sp); farmHow = "집 곁 빈자리로 가자"; } }   // 417장
  if (S.pos && cur.id === "popbang") { const st = S.structs.find((x) => x[1] === "뻥튀기 기계" && x[4] === me.id), gr = ["쌀", "옥수수", "콩", "보리", "조"].find((k) => me.inv[k]); craftName = null; if (st && (st[5] || {})["돎"]) { GUIDE.target = { x: st[2] + 3, y: st[3] + 1, kind: "spot", strict: true }; farmHow = "곧 터진다! 조금 떨어져 귀를 막자"; } else if (st && gr && me.inv["장작"]) { GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "뻥튀기 기계에" }; farmHow = "낟알과 장작을 넣고 손잡이를 돌리자"; } else if (!me.inv["장작"]) { const ns = nextStepFor("장작"); GUIDE.target = ns.target || null; farmHow = "아궁이에 땔 장작부터"; } }   // 417장
  if (S.pos && cur.id === "scaleweigh" && me.inv["저울"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "저울에 제 몸" }; farmHow = "저울에 올라 제 몸을 달아 보자"; }   // 416장
  if (S.pos && cur.id === "ytnburn" && me.inv["연탄"]) { craftName = null; const f = nearFire(200, true); if (f) { GUIDE.target = { x: f[1], y: f[2], kind: "fire", want: "불에 연탄" }; farmHow = "타는 불에 연탄을 넣자"; } }   // 415장
  if (S.pos && cur.id === "ytngrit" && !me.inv["연탄재"]) { craftName = null; const f = me.ytn ? S.fires.find((x) => x[0] === me.ytn[0]) : nearFire(200, true); if (f) { GUIDE.target = me.ytn ? { x: f[1], y: f[2], kind: "fire", want: "연탄재 꺼내" } : { x: f[1] + 1.5, y: f[2] + 0.5, kind: "spot", strict: true }; farmHow = me.ytn ? "다 탄 연탄재를 집게로 꺼내자" : "연탄이 다 탈 때까지 불 곁에서 기다리자"; } }   // 415장
  if (S.pos && cur.id === "ytngrit" && me.inv["연탄재"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "연탄재" }; farmHow = "언 길에 연탄재를 부숴 뿌리자"; }   // 415장
  if (S.pos && cur.id === "kjjeat" && me.inv["김치찌개"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "김치찌개" }; farmHow = "냄비를 가운데 놓고 곁 사람과 나눠 먹자"; }   // 414장
  if (S.pos && cur.id === "saunabuild" && canCraft("찜질방")) { const sp = nearHomeSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.2) { craftName = null; GUIDE.target = sp; farmHow = "집 곁 빈 자리로 가서 짓자"; } }   // 413장
  if (S.pos && cur.id === "saunafire") { let sn = null, bd = 1e9; for (const st of S.structs) if (st[1] === "찜질방") { const d = dist(st[2], st[3], S.pos.x, S.pos.y); if (d < bd) { bd = d; sn = st; } } if (sn) { craftName = null; GUIDE.target = ((sn[5] || {})["열"] || 0) > 0 ? { x: sn[2], y: sn[3] + 0.5, kind: "spot" } : { x: sn[2], y: sn[3], kind: "struct", want: "찜질방 아궁이" }; farmHow = ((sn[5] || {})["열"] || 0) > 0 ? "후끈한 찜질방 안에 앉아 땀을 빼자" : "아궁이에 장작을 때자"; } }
  if (S.pos && cur.id === "ldrclimb" && me.inv["사다리"]) { craftName = null; if (me.ldrTree) GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "사다리 걸고" }; else { const t = nearestRes("tree", 0, 200); if (t) GUIDE.target = { x: t.x, y: t.y + 1.5, kind: "spot" }; } farmHow = "나무 곁에서 사다리를 걸자"; }   // 412장
  if (S.pos && cur.id === "htkeat" && me.inv["호떡"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "호떡 먹기" }; farmHow = "호호 불어 가며 먹자"; }   // 411장
  if (S.pos && cur.id === "divego" && me.inv["물안경"]) { craftName = null; if (me.mukWater) GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "물안경 쓰고" }; else { const rx = riverX(S.pos.y); GUIDE.target = { x: rx + (S.pos.x < rx ? -riverW(S.pos.y) / 2 - 0.6 : riverW(S.pos.y) / 2 + 0.6), y: S.pos.y, kind: "spot" }; } farmHow = "강물 곁에서 숨을 참고 들어가자"; }   // 410장
  if (S.pos && cur.id === "tpfill" && me.inv["탕파"]) { craftName = null; const f = nearFire(200); if (f && dist(f[1], f[2], S.pos.x, S.pos.y) > 2.5) GUIDE.target = { x: f[1], y: f[2], kind: "fire" }; else GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "탕파에" }; farmHow = "타는 불 곁에서 끓는 물을 붓자"; }   // 409장
  if (S.pos && cur.id === "vaultbuild" && canCraft("금고")) { const sp = nearHomeSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.2) { craftName = null; GUIDE.target = sp; farmHow = "집 곁 빈 자리로 가서 세우자"; } }   // 407장
  if (S.pos && cur.id === "vaultput") { let vb = null, bd = 1e9; for (const st of S.structs) if (st[1] === "금고") { const d = dist(st[2], st[3], S.pos.x, S.pos.y); if (d < bd) { bd = d; vb = st; } } if (vb) { craftName = null; GUIDE.target = { x: vb[2], y: vb[3], kind: "struct", want: "금고에 조가비" }; } }
  if (S.pos && cur.id === "flrfire" && me.inv["신호탄"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "신호탄 쏘" }; farmHow = (me.torch || 0) > 0 || (me.lighter || 0) > 0 ? "하늘을 향해 심지에 불을 붙이자 (행동 단추)" : "불 곁에서 심지에 불을 붙이자"; }   // 405장
  if (S.pos && cur.id === "mdueat" && me.inv["만두"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "만두 먹기" }; farmHow = "김이 날 때 먹자 (곁에 사람이 있으면 나눠 먹는다)"; }
  if (S.pos && cur.id === "nmeat" && me.inv["냉면"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "냉면 먹기" }; farmHow = "국수가 붇기 전에 후루룩"; }
  if (S.pos && cur.id === "bsueat" && me.inv["팥빙수"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "팥빙수 먹기" }; farmHow = "녹기 전에 어서 먹자 (곁에 사람이 있으면 숟가락을 나눈다)"; }
  if (S.pos && cur.id === "railride") { const ra = S.me && S.me.railAt; if (ra) { craftName = null; GUIDE.target = { x: ra[0], y: ra[1], kind: "struct", want: "기차 타고" }; } }
  if (S.pos && cur.id === "dgscoop") { const dg = S.structs.find((st) => st[1] === "뒷간" && ((st[5] || {})["똥"] || 0) >= ((S.balance || {})["dg.per"] ?? 2)); if (dg) { craftName = null; GUIDE.target = { x: dg[2], y: dg[3], kind: "struct", want: "뒷간 퍼내기" }; } }
  if (S.pos && cur.id === "gramwind") { const gm = myStructs().find((st) => st[1] === "축음기"); if (gm) { craftName = null; GUIDE.target = { x: gm[2], y: gm[3], kind: "struct", want: "태엽 감기" }; } }
  if (S.pos && cur.id === "radbuild" && canCraft("라디에이터")) { const se = myStructs().find((st) => st[1] === "증기기관"), pipe = ((S.balance || {})["rad.pipe"] ?? 25) - 2, sp = nearHomeSpot(); const spot = se && sp && dist(sp.x, sp.y, se[2], se[3]) <= pipe ? sp : se && { x: se[2] + 4.5, y: se[3] + 1, kind: "spot", strict: true }; if (spot && dist(spot.x, spot.y, S.pos.x, S.pos.y) > 1.2) { craftName = null; GUIDE.target = spot; farmHow = "증기기관 김이 닿는 집 곁 빈 자리로 가자"; } }   // 라디에이터 (391장)
  if (S.pos && cur.id === "radwarm") { const rd = myStructs().find((st) => st[1] === "라디에이터" && (st[5] || {})["따뜻"]); if (rd) { craftName = null; GUIDE.target = { x: rd[2] + 1.2, y: rd[3] + 0.8, kind: "spot", strict: true }; farmHow = "라디에이터 곁에 서서 몸을 녹이자"; } }
  if (S.pos && cur.id === "pressbuild" && canCraft("인쇄기")) { const sp = nearHomeSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.2) { craftName = null; GUIDE.target = sp; farmHow = "집 곁 빈 자리로 가서 세우자"; } }   // 인쇄기 (389장)
  if (S.pos && cur.id === "newsprint") { const pr = myStructs().find((st) => st[1] === "인쇄기"); if (pr) { craftName = null; GUIDE.target = { x: pr[2], y: pr[3], kind: "struct", want: "신문 찍기" }; } }
  if (S.pos && cur.id === "newsread" && me.inv["신문"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "신문 읽기" }; farmHow = "신문을 펼쳐 읽자 (행동 단추)"; }
  if (S.pos && cur.id === "lhsbuild" && canCraft("등대")) { const sp = nearHomeSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.2) { craftName = null; GUIDE.target = sp; farmHow = "집 곁 빈 자리로 가서 세우자"; } }   // 등대 (388장)
  if (S.pos && cur.id === "lhscell") { const lh = myStructs().find((st) => st[1] === "등대" && !((st[5] || {})["전지"])); if (lh) { craftName = null; GUIDE.target = { x: lh[2], y: lh[3], kind: "struct", want: "등대에 전지" }; } }
  if (S.pos && cur.id === "stmbuild" && canCraft("증기기관")) { const sp = nearHomeSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.2) { craftName = null; GUIDE.target = sp; farmHow = "집 곁 빈 자리로 가서 세우자"; } }   // 증기기관 (387장)
  if (S.pos && (cur.id === "stmfeed" || cur.id === "stmtake")) { const se = myStructs().find((st) => st[1] === "증기기관" && (cur.id === "stmfeed" ? !(st[5] || {})["돈다"] : ((st[5] || {})["전지"] || 0) > 0)); if (se) { craftName = null; GUIDE.target = { x: se[2], y: se[3], kind: "struct", want: cur.id === "stmfeed" ? "증기기관 아궁이" : "발전기에서 전지" }; } }
  if (S.pos && cur.id === "solbuild" && canCraft("태양열 조리기")) { const sp = nearHomeSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.2) { craftName = null; GUIDE.target = sp; farmHow = "볕 잘 드는 집 곁 빈 자리로 가서 세우자"; } }   // 태양열 조리기 (386장)
  if (S.pos && cur.id === "solcook") { const sc = myStructs().find((st) => st[1] === "태양열 조리기"), food = cookPick(); if (sc && food) { if (dist(sc[2], sc[3], S.pos.x, S.pos.y) <= ((S.balance || {})["sol.reach"] ?? 3) - 0.6) { craftName = food; GUIDE.target = null; farmHow = `햇빛으로 ${food}을(를) 짓자`; } else { craftName = null; GUIDE.target = { x: sc[2], y: sc[3], kind: "struct" }; farmHow = "태양열 조리기 곁으로 가자"; } } }
  if (S.pos && cur.id === "fbellbuild" && canCraft("불종")) { const sp = nearHomeSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.2) { craftName = null; GUIDE.target = sp; farmHow = "집 곁 빈 자리로 가서 불종을 세우자"; } }   // 불종 (385장)
  if (S.pos && cur.id === "willwrite" && me.inv["유언장"]) { craftName = null; const nm = ((me.mailTo || [])[0] || [0, "이웃"])[1]; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "유언장에", strict: true }; farmHow = `유언장에 ${nm}의 이름을 적자`; }   // 유언장 (384장)
  if (S.pos && cur.id === "clkwake" && me.inv["자명종"] && !(me.act && me.act[0] === "sleep")) {   // 자명종 (383장): 맞추고 불 곁·집에서 잔다
    craftName = null; const dk = ((S.snaps[S.snaps.length - 1] || {}).dark || 0) > 0.45, h = homeStruct();
    if (!dk) { GUIDE.target = null; farmHow = "해가 지면 자명종을 맞추고 자자. 그동안 다른 일을 하자"; }
    else if (!me.clkOn) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "자명종 맞추기", strict: true }; farmHow = "자명종 태엽을 감아 맞춰 두자"; }
    else if (["fire", "shelter", "wreck", "fence"].includes(me.safe)) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: sleepWant(), strict: true }; farmHow = "자명종을 머리맡에 두고 눈을 붙이자"; }
    else if (h) { GUIDE.target = { x: h[2], y: h[3], kind: "spot", strict: true }; farmHow = "집으로 가서 자자"; }
  }
  if (S.pos && (cur.id === "pclsend" || cur.id === "pcltake")) { const mb = mailboxNear(300); if (mb) { craftName = null; GUIDE.target = { x: mb[2], y: mb[3], kind: "struct", want: cur.id === "pclsend" ? "소포 부치기" : "소포 찾기" }; farmHow = cur.id === "pclsend" ? `우체통에서 ${((me.mailTo || [])[0] || [0, "이웃"])[1]}에게 소포를 부치자` : "우체통에서 소포를 풀자"; } }   // 소포 (382장)
  if (S.pos && cur.id === "balbuild" && canCraft("열기구")) { const sp = nearHomeSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.2) { craftName = null; GUIDE.target = sp; farmHow = "집 곁 빈 자리로 가서 열기구를 짓자"; } }   // 열기구 (381장)
  if (S.pos && cur.id === "balfly") { const bl = myStructs().find((st) => st[1] === "열기구" && !(st[5] || {})["날음"]); if (bl) { craftName = null; GUIDE.target = { x: bl[2], y: bl[3], kind: "struct", want: "열기구" }; farmHow = "열기구 곁에서 갈 곳을 골라 띄우자"; } else if (me.act && me.act[0] === "balloon") { craftName = null; GUIDE.target = null; farmHow = "두둥실- 하늘을 건너는 중이다"; } }
  if (S.pos && cur.id === "boardbuild" && canCraft("칠판")) { const sp = nearHomeSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.2) { craftName = null; GUIDE.target = sp; farmHow = "집 곁 빈 자리로 가서 칠판을 세우자"; } }   // 칠판 (379장)
  if (S.pos && cur.id === "boardteach") { const bd = S.structs.find((st) => st[1] === "칠판" && st[4] === me.id); if (bd) { craftName = null; GUIDE.target = { x: bd[2], y: bd[3], kind: "struct", want: "칠판" }; farmHow = "칠판으로 수업하기 (이웃이 없으면 두드려 부르자)"; } }
  if (S.pos && cur.id === "rodbuild" && canCraft("피뢰침")) { const sp = nearHomeSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.2) { craftName = null; GUIDE.target = sp; farmHow = "집 곁 빈 자리로 가서 피뢰침을 세우자"; } }   // 피뢰침 (378장)
  if (S.pos && cur.id === "rodtake") { const rd = S.structs.find((st) => st[1] === "피뢰침" && st[4] === me.id && ((st[5] || {})["전지"] || 0) > 0); if (rd) { craftName = null; GUIDE.target = { x: rd[2], y: rd[3], kind: "struct", want: "전지 꺼내기" }; farmHow = "피뢰침에서 전지 꺼내기"; } }
  if (S.pos && cur.id === "bagsleep" && me.inv["침낭"] && !(me.act && me.act[0] === "sleep")) {   // 침낭 (380장): 집 곁 풀밭에서 하늘 보고 잔다
    craftName = null; const h = homeStruct(), sp = h ? { x: h[2] + 14, y: h[3] + 9 } : { x: S.pos.x, y: S.pos.y };
    if (((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.45) { GUIDE.target = null; farmHow = "해가 지면 침낭을 펴자. 그동안 다른 일을 하자"; }
    else if (!me.bagOk && !["fire", "shelter", "wreck", "fence"].includes(me.safe)) { GUIDE.target = h ? { x: h[2], y: h[3], kind: "spot", strict: true } : null; farmHow = "호랑이 기척이 있다. 오늘은 집 안에서 침낭을 펴자"; }
    else if (dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.5 && me.bagOk) { GUIDE.target = { x: sp.x, y: sp.y, kind: "spot", strict: true }; farmHow = "집 곁 풀밭에 침낭을 펴자. 별을 보며 자 보자"; }
    else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: sleepWant(), strict: true }; farmHow = "침낭 끈을 목까지 조이고 눈을 붙이자"; }
  }
  if (S.pos && cur.id === "kituse" && me.inv["구급상자"]) { craftName = null; const hn = curPeople().filter((q) => q[0] !== me.id && (q[4] & 131072) && dist(q[1], q[2], S.pos.x, S.pos.y) < 30).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
    if (hn && dist(hn[1], hn[2], S.pos.x, S.pos.y) > 2.5) { GUIDE.target = { x: hn[1], y: hn[2], kind: "spot" }; farmHow = "다친 이웃 곁으로 가서 상처를 싸매 주자"; } else { GUIDE.target = null; farmHow = "구급상자로 상처 싸매기 (행동 단추)"; } }   // 구급상자 (377장)
  if (S.pos && cur.id === "tapbuild" && canCraft("수도")) { const sp = tapSpot(); if (!sp) { craftName = null; farmHow = "양수기가 있어야 수도를 놓는다"; } else if (dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.2) { craftName = null; GUIDE.target = sp; farmHow = "집 앞, 양수기에서 관이 닿는 곳으로 가자"; } }   // 수도 (376장)
  if (S.pos && cur.id === "tapdraw") { const tp = S.structs.filter((st) => st[1] === "수도").sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0]; if (tp) { craftName = null; GUIDE.target = { x: tp[2], y: tp[3], kind: "struct", want: "수도꼭지" }; farmHow = "수도꼭지 틀어 물 받기"; } }
  if (S.pos && cur.id === "flashon" && !me.flashOn) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "손전등 켜기", strict: true }; farmHow = "손전등 켜기 (행동 단추)"; }   // 손전등 (375장)
  if (S.pos && cur.id === "tongeat" && (me.inv["통조림"] || me.inv["생선 통조림"])) { craftName = null; GUIDE.target = null; farmHow = "통조림 따 먹기 (행동 단추)"; }
  if (S.pos && cur.id === "racook" && me.inv["라면"]) { craftName = null; GUIDE.target = null; farmHow = "다 끓었다. 식기 전에 라면 먹기 (행동 단추)"; }   // 라면 (372장)
  if (S.pos && cur.id === "vaxme") { craftName = null; GUIDE.target = null; }   // 백신 (369장)
  if (S.pos && cur.id === "vaxgive") {
    const nb = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
    if (nb) { craftName = null; GUIDE.target = { x: nb[1], y: nb[2], kind: "person", pid: nb[0], want: "백신 놓기" }; }
  }
  if (S.pos && cur.id === "clinicrest") {   // 진료소 (368장)
    const cl = myStructs().find((st) => st[1] === "진료소");
    if (cl) { craftName = null; GUIDE.target = { x: cl[2], y: cl[3] + 1.5, kind: "spot", strict: true }; }
  }
  if (S.pos && (cur.id === "ovenon" || cur.id === "bake")) {   // 전기 오븐 (365장)
    const ov = myStructs().find((st) => st[1] === "전기 오븐");
    if (ov && (cur.id === "ovenon" || !ovenNear())) { if (cur.id === "ovenon") craftName = null; GUIDE.target = { x: ov[2], y: ov[3], kind: "struct", want: cur.id === "ovenon" ? "전기 오븐에 전지" : null }; }
  }
  if (S.pos && (cur.id === "telon" || cur.id === "telcall")) {   // 전화기 (363장)
    const tp = myStructs().find((st) => st[1] === "전화기" && telLinesC(st).length > 0) || myStructs().find((st) => st[1] === "전화기");
    if (tp) { craftName = null; GUIDE.target = { x: tp[2], y: tp[3], kind: "struct", want: cur.id === "telon" ? "전화기에 전지" : "전화 걸기" }; }
  }
  if (S.pos && ["bathfill", "bathon", "bathgo"].includes(cur.id)) {   // 목욕통 (362장)
    const tb = myStructs().find((st) => st[1] === "목욕통");
    if (tb && cur.id === "bathfill" && !me.inv["물 토기"]) { const w = nextStepFor("물 토기"); craftName = w.craft || null; if (w.target) GUIDE.target = w.target; farmHow = "물 토기에 물을 떠 오자"; }
    else if (tb) { craftName = null; GUIDE.target = { x: tb[2], y: tb[3], kind: "struct", want: cur.id === "bathfill" ? "목욕통에 물" : cur.id === "bathon" ? "목욕통에 전지" : "몸 담그기" }; }
  }
  if (S.pos && (cur.id === "sewon" || cur.id === "sewmake")) {   // 재봉틀 (361장)
    const sw = myStructs().find((st) => st[1] === "재봉틀");
    if (sw && (cur.id === "sewon" || dist(sw[2], sw[3], S.pos.x, S.pos.y) > ((S.balance || {})["sew.reach"] ?? 3) - 0.6)) { craftName = null; GUIDE.target = { x: sw[2], y: sw[3], kind: "struct", want: cur.id === "sewon" ? "재봉틀에 전지" : undefined, strict: cur.id !== "sewon" }; }
    else if (sw) craftName = sewPick();
  }
  if (S.pos && cur.id === "bmlamps") {   // 불 켜진 마을 (360장)
    const src = bmSrc(), lamps = bmLamps(), need = (S.balance || {})["bm.lamps"] ?? 3, dark = ((S.snaps[S.snaps.length - 1] || {}).dark || 0) > 0.5;
    if (src && lamps.length < need && canCraft("전등")) { const k = lamps.length, a = 0.6 + k * 2.1, wr = Math.max(3, ((S.balance || {})["dyn.wire"] ?? 12) - 5), sp = { x: src[2] + Math.cos(a) * wr, y: src[3] + Math.sin(a) * wr, kind: "spot", strict: true }; if (dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.2) { craftName = null; GUIDE.target = sp; farmHow = `전기 길 곁에 전등을 세우자 (${lamps.length}/${need})`; } }
    else if (src && lamps.length >= need) { craftName = null; GUIDE.target = dark && dist(src[2], src[3], S.pos.x, S.pos.y) > 8 ? { x: src[2], y: src[3], kind: "struct", strict: true } : null; farmHow = dark ? "전등이 환하다. 불 켜진 마을에서 밤을 보내자" : "해가 지면 전기 길 위 전등이 저절로 켜진다"; }
  }
  if (S.pos && cur.id === "tilldo") { const tf = myStructs().filter((st) => st[1] === "밭" && !(st[5] || {})["갈이"] && !fieldCrop(st[5] || {})).sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0]; if (tf) { craftName = null; GUIDE.target = { x: tf[2], y: tf[3], kind: "struct", want: "경운기로 밭" }; } }   // 경운기 (359장)
  if (S.pos && cur.id === "wgtake") { const wg = myStructs().find((st) => st[1] === "바람 발전기" && ((st[5] || {})["전지"] || 0) > 0); if (wg) { craftName = null; GUIDE.target = { x: wg[2], y: wg[3], kind: "struct", want: "발전기에서 전지" }; } }   // 바람 발전기 (358장)
  if (S.pos && cur.id === "jipfish" && ((S.snaps[S.snaps.length - 1] || {}).dark || 0) <= 0.5) { craftName = null; GUIDE.target = null; farmHow = "해가 지면 집어등을 들고 강가로 가자"; }
  else if (S.pos && cur.id === "jipfish") { const fs = fishSpot(me); if (fs) { craftName = null; GUIDE.target = fs; farmHow = "집어등 불빛 아래 물고기가 몰려든다. 낚싯줄을 드리우자"; } }   // 집어등 (357장)
  if (S.pos && (cur.id === "dryfit" || cur.id === "dryon")) { const rk = myStructs().find((st) => st[1] === "덕장" && (cur.id === "dryfit" ? !(st[5] || {})["건조기"] : (st[5] || {})["건조기"] && !(st[5] || {})["전기"])); if (rk) { craftName = null; GUIDE.target = { x: rk[2], y: rk[3], kind: "struct", want: cur.id === "dryfit" ? "건조기 달기" : "건조기에 전지" }; } }   // 전기 건조기 (356장)
  if (S.pos && cur.id === "boatgo" && !(S.wx && S.wx.season === "겨울")) { if (!GUIDE.boatTo || dist(GUIDE.boatTo.x, GUIDE.boatTo.y, S.pos.x, S.pos.y) < 4) { const dy = (GUIDE.boatDir = -(GUIDE.boatDir || -1)) * 70, y = S.pos.y + dy; GUIDE.boatTo = { x: riverX(y), y, kind: "spot", strict: true }; } craftName = null; GUIDE.target = GUIDE.boatTo; farmHow = `강물을 따라 털털털 달리자 (${me.boatWalk || 0}/150m)`; }   // 모터배 (355장)
  if (S.pos && (cur.id === "bffit" || cur.id === "bfon")) { const km = myStructs().find((st) => ["가마", "쇠부리 가마"].includes(st[1]) && (cur.id === "bffit" ? !(st[5] || {})["전기 풀무"] : (st[5] || {})["전기 풀무"] && !(st[5] || {})["전기"])); if (km) { craftName = null; GUIDE.target = { x: km[2], y: km[3], kind: "struct", want: cur.id === "bffit" ? "전기 풀무 달기" : "전기 풀무에 전지" }; } }   // 전기 풀무 (354장)
  if (S.pos && cur.id === "heateron") { const ht = myStructs().find((st) => st[1] === "전기난로" && !(st[5] || {})["전기"]); if (ht) { craftName = null; GUIDE.target = { x: ht[2], y: ht[3], kind: "struct", want: "전기난로에 전지" }; } }   // 전기난로 (353장)
  if (S.pos && (cur.id === "slfit" || cur.id === "slon")) { const tw = myStructs().find((st) => st[1] === "망루" && (cur.id === "slfit" ? !(st[5] || {})["탐조등"] : (st[5] || {})["탐조등"])); if (tw) { craftName = null; GUIDE.target = { x: tw[2], y: tw[3], kind: "struct", want: cur.id === "slfit" ? "탐조등 달기" : "탐조등에 전지" }; } }   // 탐조등 (352장)
  if (S.pos && cur.id === "clampbuild" && canCraft("전등")) { const cp = myStructs().find((st) => st[1] === "닭장" && ((st[5] || {})["닭"] || 0) > 0); if (cp) { let sp = null; for (const a0 of [0, 0.8, -0.8, 1.6, -1.6, 2.4, -2.4, 3.14]) { if (sp) break; const a = Math.atan2(S.pos.y - cp[3], S.pos.x - cp[2]) + a0, x = cp[2] + Math.cos(a) * 4.5, y = cp[3] + Math.sin(a) * 4.5, c = cellAt(x, y); if (!(c === TERRAIN.w || c === TERRAIN.c || inWreck(x, y) || S.structs.some((o) => o[1] !== "돌길" && dist(o[2], o[3], x, y) < 4.2))) sp = { x, y, kind: "spot", strict: true }; } if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 0.8) { craftName = null; GUIDE.target = sp; farmHow = "닭장 곁 빈터로 가자"; } } }   // 닭장 전등 (351장)
  if (S.pos && cur.id === "clampon") { const cp = myStructs().find((c) => c[1] === "닭장" && !coopLitC(c)), lp = cp && S.structs.filter((o) => o[1] === "전등" && dist(o[2], o[3], cp[2], cp[3]) <= ((S.balance || {})["clamp.range"] ?? 7)).sort((a, b) => dist(a[2], a[3], cp[2], cp[3]) - dist(b[2], b[3], cp[2], cp[3]))[0]; if (lp) { craftName = null; GUIDE.target = { x: lp[2], y: lp[3], kind: "struct", want: "전등에 전지" }; } }
  if (S.pos && cur.id === "showon") { const pj = myStructs().find((st) => st[1] === "영사기"); if (pj) { craftName = null; GUIDE.target = { x: pj[2], y: pj[3], kind: "struct", want: "영사기 틀기" }; } }   // 마을 극장 (350장)
  if (S.pos && cur.id === "mmotorfit") { const ml = myStructs().find((st) => ["물레방아", "연자방아", "풍차"].includes(st[1]) && !(st[5] || {})["전동기"]); if (ml) { craftName = null; GUIDE.target = { x: ml[2], y: ml[3], kind: "struct", want: "전동기 달기" }; } }   // 전기 방앗간 (349장)
  if (S.pos && cur.id === "motorfit") { const lm = myStructs().find((st) => st[1] === "베틀" && !(st[5] || {})["전동기"]); if (lm) { craftName = null; GUIDE.target = { x: lm[2], y: lm[3], kind: "struct", want: "전동기 달기" }; } }   // 전동기 (348장)
  if (S.pos && (cur.id === "cookon" || cur.id === "cookmeal")) { const ck = myStructs().find((st) => st[1] === "전기밥솥"), food = cur.id === "cookmeal" && cookPick(); if (ck) { if (cur.id === "cookmeal" && food && dist(ck[2], ck[3], S.pos.x, S.pos.y) <= ((S.balance || {})["cook.reach"] ?? 3) - 0.6) { craftName = food; GUIDE.target = null; } else { craftName = null; GUIDE.target = { x: ck[2], y: ck[3], kind: "struct", want: cur.id === "cookon" ? "전기밥솥에 전지" : undefined, strict: cur.id === "cookmeal" }; } } }   // 전기밥솥 (347장)
  if (S.pos && cur.id === "sawcut") { const tr = nearestRes("tree", 2); if (tr) GUIDE.target = Object.assign(tr, { want: "장작 패기" }); }   // 전기톱 (346장)
  if (S.pos && cur.id === "pumpon") { const pm = myStructs().find((st) => st[1] === "양수기"); if (pm) { craftName = null; GUIDE.target = { x: pm[2], y: pm[3], kind: "struct", want: "양수기에 전지" }; } }
  if (S.pos && (cur.id === "fron" || cur.id === "frput")) { const fr = myStructs().find((st) => st[1] === "냉장고"); if (fr) { craftName = null; GUIDE.target = { x: fr[2], y: fr[3], kind: "struct", want: cur.id === "fron" ? "냉장고에 전지" : "냉장고에 고기" }; } }   // 냉장고 (344장)
  if (S.pos && cur.id === "fanon") { const fn = myStructs().find((st) => st[1] === "선풍기"); if (fn) { craftName = null; GUIDE.target = { x: fn[2], y: fn[3], kind: "struct", want: "선풍기에 전지" }; } }   // 선풍기 (335장)
  if (S.pos && cur.id === "jdgon") { const lp = myStructs().find((st) => st[1] === "전등"); if (lp) { craftName = null; GUIDE.target = { x: lp[2], y: lp[3], kind: "struct", want: "전등에 전지" }; } }   // 전등 (326장)
  if (S.pos && cur.id === "jj2charge" && me.inv["전지"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "휴대폰 채우기", strict: true }; }   // 전지 (325장)
  if (S.pos && cur.id === "sujebi" && me.inv["수제비"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "수제비 먹기", strict: true }; }   // 수제비 (324장)
  if (S.pos && cur.id === "djput") { const dj = myStructs().find((st) => st[1] === "나눔 뒤주"); if (dj) { craftName = null; const has = foods.some((k) => me.inv[k] && k !== "초코바"); if (has) GUIDE.target = { x: dj[2], y: dj[3], kind: "struct", want: "뒤주에" }; else { const sto = myStructs().find((st) => st[1] === "창고" && foods.some((k) => k !== "초코바" && (st[5] || {})[k])); if (sto) { const k = foods.find((f) => f !== "초코바" && (sto[5] || {})[f]); GUIDE.target = { x: sto[2], y: sto[3], kind: "struct", want: k + " 꺼내" }; } } } }   // 나눔 뒤주 (323장)
  if (S.pos && cur.id === "skglide" && me.inv["뼈 스케이트"] && !m.night) {   // 얼음 지치기 (321장): 강 한가운데로 가서 물줄기를 따라 지친다
    const rx = riverX(S.pos.y), onIce = Math.abs(S.pos.x - rx) < riverW(S.pos.y) / 2 - 0.5;
    if (dist(rx, S.pos.y, S.pos.x, S.pos.y) < 120) { craftName = null; const ny = S.pos.y + (onIce ? ((me.skWalk || 0) % 60 < 30 ? 25 : -25) : 0); GUIDE.target = { x: riverX(ny), y: ny, kind: "spot", strict: true }; }
  }
  if (S.pos && cur.id === "sojudrink" && me.inv["소주"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "소주 마시기", strict: true }; }   // 소주 (320장)
  if (S.pos && (cur.id === "daraepick" || cur.id === "daraeeat" || cur.id === "meoruju")) {   // 머루와 다래: 가을 덩굴 나무(해시 53·8=3)에서 나무하기, 다래는 하룻밤 묵혀 먹고, 머루주는 담가 마신다
    if (cur.id === "meoruju") { if (me.inv["머루주"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "머루주 마시기", strict: true }; farmHow = "머루주를 한 사발 들이키자"; } else if (!me.inv["토기"] && canCraft("토기")) craftName = "토기"; }
    else if (cur.id === "daraeeat") { craftName = null; if (me.inv["다래"]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "다래 먹기", strict: true }; farmHow = "말랑하게 익은 다래를 먹자"; } else { const h = homeStruct(); if (h) GUIDE.target = { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true }; farmHow = "풋다래는 하룻밤 묵혀야 익는다. 집 곁에서 기다리자"; } }
    else if (bagFull(me)) { craftName = null; const u = unloadTarget(me); if (u) { GUIDE.target = u; farmHow = "가방이 찼다. 창고에 덜어 두자"; } }
    else { craftName = null; let best = null, bd = 500; for (const [, rs] of S.buckets) for (const r of rs) { if (!isDarae(r) || waspActive(r)) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
      if (best) { GUIDE.target = { x: best.x, y: best.y, kind: "tree", id: best.id }; farmHow = "덩굴 감긴 나무에서 나무를 하며 다래·머루를 따자"; } else farmHow = "가까이에 덩굴 감긴 나무가 없다. 더 둘러보자"; }
  }
  if (S.pos && (cur.id === "deungmake" || cur.id === "deungfill" || cur.id === "deungwish")) {   // 연등: 집 앞에 달고, 기름을 넣고, 연등회 밤엔 등불 곁에
    const h = homeStruct(), lamp = myStructs().find((st) => st[1] === "연등");
    if (cur.id === "deungmake" && h && canCraft("연등") && dist(h[2], h[3], S.pos.x, S.pos.y) > 8) { craftName = null; GUIDE.target = { x: h[2] + 3, y: h[3] + 3.5, kind: "spot", strict: true }; farmHow = "집 앞 밤길에 연등을 달자"; }
    else if (cur.id === "deungfill" && lamp) { craftName = null; if (!me.inv["들기름"] && !me.inv["밀초"]) farmHow = "연등에 넣을 들기름이 없다. 들깨를 짜자"; else { GUIDE.target = { x: lamp[2], y: lamp[3], kind: "struct", want: "연등에 기름 넣기" }; farmHow = "연등 종지에 들기름을 넣자"; } }
    else if (cur.id === "deungwish" && lamp) { craftName = null; if (!(((lamp[5] || {})["기름"] || 0) > 0)) { if (me.inv["들기름"] || me.inv["밀초"]) { GUIDE.target = { x: lamp[2], y: lamp[3], kind: "struct", want: "연등에 기름 넣기" }; farmHow = "연등이 꺼져 있다. 기름부터 넣자"; } else farmHow = "연등에 넣을 들기름이 없다"; } else { GUIDE.target = { x: lamp[2] + 1, y: lamp[3] + 0.5, kind: "spot", strict: true }; farmHow = "켜진 연등 아래 서서 소원을 빌자"; } }
  }
  if (S.pos && cur.id === "ilsikbang") {   // 일식: 토기가 없으면 만들고, 불 곁에서 두드린다 (어둑하면 호랑이가 깬다)
    const f = nearFire(40, true);
    if (!me.inv["토기"] && !me.inv["북"]) { if (canCraft("토기")) craftName = "토기"; farmHow = "두드릴 토기부터 빚자"; }
    else { craftName = null; GUIDE.target = f && dist(f[1], f[2], S.pos.x, S.pos.y) > 4 ? { x: f[1] + 1.5, y: f[2] + 1, kind: "spot", strict: true } : { x: S.pos.x, y: S.pos.y, kind: "spot", want: "불개 쫓기", strict: true }; farmHow = "불 곁에서 두드려 불개를 쫓자"; }
  }
  if (S.pos && (cur.id === "oilpress" || cur.id === "oilmake" || cur.id === "deullamp")) {   // 들기름: 집 곁 불가에 기름틀, 들깨를 볶아 짜고, 등잔에 부어 불을 옮긴다
    const h = homeStruct(), pr = myStructs().find((st) => st[1] === "기름틀"), fire = nearFire(60, true);
    if (cur.id === "oilpress") { const near = fire || h; if (near && canCraft("기름틀") && dist(fire ? near[1] : near[2], fire ? near[2] : near[3], S.pos.x, S.pos.y) > 8) { craftName = null; GUIDE.target = fire ? { x: fire[1] + 3, y: fire[2] + 1.5, kind: "spot", strict: true } : { x: h[2] + 4, y: h[3] + 3, kind: "spot", strict: true }; farmHow = "불 곁에 기름틀을 놓으면 들깨를 볶아 짤 수 있다"; } }
    else if (cur.id === "oilmake" && pr) { craftName = null; if ((me.inv["들깨"] || 0) < ((S.balance || {})["deul.need"] ?? 4)) { GUIDE.done.delete("deulfind"); farmHow = "들깨가 모자라다. 더 털자"; } else { GUIDE.target = { x: pr[2], y: pr[3], kind: "struct", want: "들기름 짜기" }; farmHow = "기름틀에 들깨를 넣고 누르자"; } }
    else if (cur.id === "deullamp" && me.inv["등잔"]) { craftName = null; if (me.torch > 0) farmHow = "등잔이 타고 있다"; else if (fire) { GUIDE.target = { x: fire[1], y: fire[2], kind: "fire", want: "등잔", strict: true }; farmHow = "타는 불에서 등잔 심지에 불을 옮기자"; } else farmHow = "불을 피워 등잔에 불을 옮기자"; }
  }
  if (S.pos && (cur.id === "duckfind" || cur.id === "duckhatch" || cur.id === "duckset" || cur.id === "duckegg")) {   // 논오리: 물가 둥지 → 불 곁에서 품기 → 물 댄 논에 풀기 → 아침 알 줍기
    const B_ = S.balance || {}, paddies = myStructs().filter((st) => st[1] === "논"), h = homeStruct();
    craftName = null;
    if (cur.id === "duckfind") { if (bagFull(me)) { GUIDE.target = unloadTarget(me); farmHow = "가방이 꽉 찼다. 짐을 덜고 둥지를 찾자"; }
      else { const rs = riverSpot(S.pos.y); let best = null, bd = 400; for (const [, b] of S.buckets) for (const r of b) { if (r.kind !== "grass" || r.amt < 1) continue; const wd = Math.abs(r.x - riverX(r.y)) - riverW(r.y) / 2; if (wd > (B_["yeon.near"] ?? 12) - 3 || wd < -1) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
        GUIDE.target = best ? { x: best.x, y: best.y, kind: "grass", id: best.id } : { x: rs.x, y: rs.y, kind: "spot", strict: true }; farmHow = "강가 풀숲을 베며 물오리 둥지를 찾자"; } }
    else if (cur.id === "duckhatch") { const f = nearFire(80, true); const pct = Math.min(99, Math.floor(100 * (me.duckWarm || 0) / (B_["duck.hatch"] ?? 600)));
      if (me.safe === "fire" || me.safe === "shelter") { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "알 품기", strict: true }; farmHow = `따뜻하게 알을 품는 중 (${pct}%)`; }
      else if (f) { GUIDE.target = { x: f[1] + 1.2, y: f[2] + 0.8, kind: "spot", strict: true }; farmHow = `타는 불 곁에서 알을 품자 (${pct}%)`; }
      else if (h) { GUIDE.target = { x: h[2], y: h[3], kind: "struct" }; farmHow = `지붕 밑에서 알을 품자 (${pct}%)`; } else farmHow = "불을 피워 곁에서 알을 품자"; }
    else if (cur.id === "duckset") { const wet = paddies.find((st) => ((st[5] || {})["물"] || 0) >= (B_["duck.wet"] ?? 30) && ((st[5] || {})["오리"] || 0) < (B_["duck.max"] ?? 3));
      if (wet) { GUIDE.target = { x: wet[2], y: wet[3], kind: "struct", want: "새끼오리 풀기" }; farmHow = "물 댄 논에 새끼오리를 풀자"; }
      else if (paddies.length) { GUIDE.target = { x: paddies[0][2], y: paddies[0][3], kind: "struct", want: "물" }; farmHow = "논에 물을 대야 오리가 헤엄친다"; } else farmHow = "오리를 풀 논이 없다. 강가에 논부터 일구자"; }
    else { const eg = paddies.find((st) => ((st[5] || {})["알"] || 0) > 0);
      if (eg) { GUIDE.target = { x: eg[2], y: eg[3], kind: "struct", want: "오리알 줍기" }; farmHow = "논둑 풀숲의 오리알을 줍자"; }
      else if (h) { GUIDE.target = { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true }; farmHow = "아침이면 오리가 알을 낳는다"; } }
  }
  if (S.pos && (cur.id === "crabcatch" || cur.id === "crabdish")) {   // 참게: 횃불 챙기고, 해 지면 불 옮겨 강가에서 비춘다. 잡으면 굽거나 게장
    const m = S.snaps[S.snaps.length - 1] || {}, dk = m.dark || 0, lit = nearFire(60, true);
    const short = cur.id === "crabdish" && (me.inv["참게"] || 0) < 2 && !me.inv["구운 참게"] && !me.inv["게장"];   // 한 마리로는 못 굽는다: 밤에 더 잡자
    craftName = null;
    if (cur.id === "crabdish" && (me.inv["구운 참게"] || me.inv["게장"])) { const dish = me.inv["게장"] ? "게장" : "구운 참게"; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: `${dish} 먹기`, strict: true }; farmHow = `${dish}을 먹자`; }
    else if (cur.id === "crabdish" && !short) { if (canCraft("게장")) craftName = "게장"; else craftName = "구운 참게"; }
    else if (!me.inv["횃불"] && !(me.torch > 0)) { if (canCraft("횃불")) craftName = "횃불"; farmHow = "강가를 비출 횃불부터 만들자"; }
    else if (dk < ((S.balance || {})["crab.dark"] ?? 0.4)) { const h = homeStruct(); if (h) GUIDE.target = { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true }; farmHow = (short ? "참게가 더 있어야 굽는다. " : "") + "참게는 밤에 나온다. 해가 지면 횃불을 들고 강가로 가자"; }
    else if (!(me.torch > 0)) { if (lit) { GUIDE.target = { x: lit[1], y: lit[2], kind: "fire", want: "횃불", strict: true }; farmHow = "타는 불에서 횃불에 불을 옮기자"; } else farmHow = "불을 피워 횃불에 옮겨 붙이자"; }
    else if (me.inRiver) { const rx = riverX(S.pos.y), side = S.pos.x > rx ? 1 : -1; GUIDE.target = { x: rx + side * (riverW(S.pos.y) / 2 + 3), y: S.pos.y, kind: "spot", strict: true }; farmHow = "물에 들어서면 횃불이 꺼진다. 둑으로 나오자"; }
    else { const rs = riverSpot(S.pos.y); rs.x += (S.pos.x > riverX(S.pos.y) ? 1 : -1) * 1.0; GUIDE.target = me.mukWater ? { x: S.pos.x, y: S.pos.y, kind: "spot", want: "참게 잡기", strict: true } : Object.assign(rs, { kind: "spot", want: "참게 잡기" }); farmHow = (me.crabLeft ?? 1) > 0 ? "강가에서 횃불을 비추며 참게를 줍자" : "오늘 밤 참게는 다 지나갔다"; }
  }
  if (S.pos && (cur.id === "yeonfind" || cur.id === "pondmake" || cur.id === "yeonplant" || cur.id === "yeontake")) {   // 연꽃: 강가 풀숲에서 연근, 집 곁에 연못, 묻고 기다렸다 거둔다
    const pond = myStructs().find((st) => st[1] === "연못"), pi = pond ? (pond[5] || {}) : {};
    if (cur.id === "yeonfind" && !bagFull(me)) { craftName = null; const rs = riverSpot(S.pos.y); let best = null, bd = 400; for (const [, b] of S.buckets) for (const r of b) { if (r.kind !== "grass" || r.amt < 1) continue; const wd = Math.abs(r.x - riverX(r.y)) - riverW(r.y) / 2; if (wd > ((S.balance || {})["yeon.near"] ?? 12) - 3 || wd < -1) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
      GUIDE.target = best ? { x: best.x, y: best.y, kind: "grass", id: best.id } : { x: rs.x, y: rs.y, kind: "spot", strict: true }; farmHow = "강가 물풀 사이에서 풀을 베며 연근을 찾자"; }
    else if (cur.id === "yeonfind") { craftName = null; GUIDE.target = unloadTarget(me); farmHow = "가방이 꽉 찼다. 짐을 덜고 연근을 캐자"; }
    else if (cur.id === "pondmake") { const h = homeStruct(); if (h && canCraft("연못") && dist(h[2], h[3], S.pos.x, S.pos.y) > 10) { craftName = null; GUIDE.target = { x: h[2] + 5, y: h[3] + 4, kind: "spot", strict: true }; farmHow = "집 곁으로 가서 연못을 파자"; } }
    else if (cur.id === "yeonplant" && pond) { craftName = null; if (!me.inv["연근"]) { GUIDE.done.delete("yeonfind"); farmHow = "묻을 연근을 먼저 캐자"; } else { GUIDE.target = { x: pond[2], y: pond[3], kind: "struct", want: "연근 묻기" }; farmHow = "연못 진흙에 연근을 묻자"; } }
    else if (cur.id === "yeontake" && pond) { craftName = null; if ((pi["자람"] || 0) >= 100) { GUIDE.target = { x: pond[2], y: pond[3], kind: "struct", want: S.wx && S.wx.season === "가을" ? "연근 캐기" : "연잎 따기" }; farmHow = "다 자란 연을 거두자"; } else { const h = homeStruct(); GUIDE.target = h ? { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true } : { x: pond[2] + 2.5, y: pond[3] + 2, kind: "spot", strict: true }; farmHow = `연잎이 떠오르는 중 (${Math.floor(pi["자람"] || 0)}%)`; } }
  }
  if (S.pos && cur.id === "dorajidig") {   // 도라지: 꽃 핀 도라지 풀숲(해시 47·6=2)으로 가서 캔다
    craftName = null;
    let best = null, bd = 400; for (const [, rs] of S.buckets) for (const r of rs) { if (!dorajiOk(r)) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
    if (best) { GUIDE.target = { x: best.x, y: best.y, kind: "grass", id: best.id, want: "도라지 캐기" }; farmHow = "보랏빛 별꽃이 핀 풀숲에서 도라지를 캐자"; } else farmHow = "가까이에 도라지 꽃이 없다. 더 둘러보자";
  }
  if (S.pos && (cur.id === "mungmake" || cur.id === "mungspread")) {   // 멍석: 창고 앞 빈터에 펴고, 볕 날 때 넌다
    if (cur.id === "mungspread") { const m = myStructs().find((st) => st[1] === "멍석"); if (m) { craftName = null; GUIDE.target = { x: m[2], y: m[3], kind: "struct", want: "곡식 널어", strict: true }; farmHow = S.wx && (S.wx.w === "rain" || S.wx.w === "storm") ? "비가 그치고 볕이 나면 널자" : "멍석에 창고 곡식을 널어 말리자"; } }
    else if (canCraft("멍석")) { const s = myStructs().find((st) => st[1] === "창고"); const sp = s && openSpot(s[2], s[3]); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.2) { craftName = null; GUIDE.target = sp; farmHow = "창고 앞 빈터로 가서 멍석을 펴자"; } }
  }
  if (S.pos && cur.id === "sutsharpen" && me.inv["숫돌"]) {   // 숫돌: 물 토기가 있으면 그 자리, 없으면 강가에서
    craftName = null; if (me.inv["물 토기"] || nearRiver(S.pos.x, S.pos.y)) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "숫돌에 날 갈기", strict: true }; farmHow = "숫돌에 물을 끼얹어 날을 갈자"; }
    else { GUIDE.target = riverSpot(S.pos.y); GUIDE.target.want = "숫돌에 날 갈기"; farmHow = "강가로 가서 날을 갈자"; }
  }
  if (S.pos && (cur.id === "musow" || cur.id === "muharvest")) {   // 무: 빈 밭에 뿌리고, 크면 뽑는다
    const fields = myStructs().filter((st) => st[1] === "밭"), mf = fields.find((st) => (st[5] || {})["무씨"]), empty = fields.find((st) => !fieldCrop(st[5] || {}));
    craftName = null;
    if (cur.id === "musow") { if (empty) { GUIDE.target = { x: empty[2], y: empty[3], kind: "struct", want: "무씨 뿌리기" }; farmHow = "빈 밭에 무씨를 뿌리자"; } else farmHow = "빈 밭이 없다. 거두거나 새 밭을 일구자"; }
    else if (mf) { const fd = mf[5] || {}; if ((fd["자람"] || 0) >= 100) { GUIDE.target = { x: mf[2], y: mf[3], kind: "struct", want: "무 거두기" }; farmHow = "무가 다 컸다. 뽑자"; } else { GUIDE.target = { x: mf[2] + 2.5, y: mf[3] + 2.0, kind: "spot", strict: true }; farmHow = `무가 크는 중 (${Math.floor(fd["자람"] || 0)}%) · 마르면 물을 대자`; } }
  }
  if (S.pos && (cur.id === "gamjasow" || cur.id === "gamjaharvest" || (cur.id === "gamjaroast" && me.inv["구운 감자"]))) {   // 감자: 봄·가을 빈 밭에 묻고, 여물면 캐고, 구운 감자는 그 자리에서
    const fields = myStructs().filter((st) => st[1] === "밭"), gf = fields.find((st) => (st[5] || {})["감자"]), empty = fields.find((st) => !fieldCrop(st[5] || {}));
    craftName = null;
    if (cur.id === "gamjaroast") { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "구운 감자 먹기", strict: true }; farmHow = "구운 감자를 먹자"; }
    else if (cur.id === "gamjasow") { if (!me.inv["감자"]) { GUIDE.done.delete("gamjafind"); farmHow = "감자를 먼저 캐자"; } else if (!(S.wx && ["봄", "가을"].includes(S.wx.season))) { const h = homeStruct(); if (h) GUIDE.target = { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true }; farmHow = "감자는 봄·가을에 묻는다. 그때까지 간직하자"; } else if (empty) { GUIDE.target = { x: empty[2], y: empty[3], kind: "struct", want: "감자 묻기" }; farmHow = "빈 밭에 감자를 묻자"; } else farmHow = "빈 밭이 없다. 거두거나 새 밭을 일구자"; }
    else if (gf) { const fd = gf[5] || {}; if ((fd["자람"] || 0) >= 100) { GUIDE.target = { x: gf[2], y: gf[3], kind: "struct", want: "감자 거두기" }; farmHow = "감자가 여물었다. 캐자"; } else { GUIDE.target = { x: gf[2] + 2.5, y: gf[3] + 2.0, kind: "spot", strict: true }; farmHow = `감자가 크는 중 (${Math.floor(fd["자람"] || 0)}%) · 마르면 물을 대자`; } }
  }
  if (S.pos && cur.id === "coalfind") {   // 석탄 (328장): 검은 바위로
    craftName = null; const cr = coalRockNear(150);
    if (cr) { GUIDE.target = Object.assign(cr, { want: "돌" }); farmHow = `검은 바위에서 돌을 캐자 (${Math.round(dist(cr.x, cr.y, S.pos.x, S.pos.y))}m)`; } else farmHow = "곁에 검은 바위가 없다. 들을 둘러보자";
  }
  if (S.pos && cur.id === "coalburn") {   // 석탄 (328장): 지붕 아래가 아닌 타는 불에
    craftName = null; const fb = nearFire(150, true);
    if (fb) { GUIDE.target = { x: fb[1], y: fb[2], kind: "fire", want: "석탄", strict: true }; farmHow = "타는 불에 석탄을 넣자"; } else farmHow = "불을 피워 석탄을 넣자";
  }
  if (S.pos && cur.id === "ddlog") {   // 고사목: 도끼를 들고 딱따구리 나무로
    craftName = null; const axe = me.inv["돌도끼"] || me.inv["구리 도끼"] || me.inv["쇠도끼"], dt = deadTreeNear(150);
    if (!axe) { if (canCraft("돌도끼")) craftName = "돌도끼"; else { const mf = missingFor("돌도끼")[0], ns = mf ? nextStepFor(mf[0]) : {}; GUIDE.target = ns.target || null; if (ns.craft) craftName = ns.craft; } farmHow = "도끼부터 만들자"; }
    else if (dt) { GUIDE.target = Object.assign(dt, { want: "장작 패기" }); farmHow = `고사목 장작을 패자 (${Math.round(dist(dt.x, dt.y, S.pos.x, S.pos.y))}m)`; }
    else { GUIDE.target = null; farmHow = "곁에 고사목이 없다. 딱따구리 소리를 따라가자"; }
  }
  if (S.pos && cur.id === "jeolgupound" && me.inv["절구"]) {   // 310장 절구: 그 자리에서 찧는다
    craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "절구에", strict: true }; farmHow = "절구에 곡식을 찧자 (쌀이나 조 2되 → 가루 한 줌)";
  }
  if (S.pos && cur.id === "biplay") {   // 비석치기: 돌 둘을 챙겨 트인 들판에서
    craftName = null; const okC = (x, y) => { const c = cellAt(x, y); return c === TERRAIN.m || c === TERRAIN.g; };
    if ((me.inv["돌"] || 0) < 2) { const r = nearestRes("stone", 1, 200); GUIDE.target = r; farmHow = "납작한 돌 둘을 줍자"; }
    else if (!okC(S.pos.x, S.pos.y) || me.safe === "shelter") { GUIDE.target = nearestOpen(); farmHow = "판판한 들판에서 금을 긋자"; }
    else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "비석치기", strict: true }; farmHow = `비석치기 (이번 단계: ${BI_STAGES[me.biStage || 0]}, 가장 높이 ${me.biBest || 0}단계)`; }
  }
  if (S.pos && cur.id === "ganggift") {   // 설날 강정: 아직 못 건넨 가까운 이웃에게
    craftName = null; const q = S.wx && S.wx.seol && curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2) && !(me.gangTo || []).includes(q[0])).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
    if (q && dist(q[1], q[2], S.pos.x, S.pos.y) < 120) { GUIDE.target = { x: q[1], y: q[2], kind: "person", pid: q[0], want: "설날 강정" }; farmHow = `${q[5]}에게 강정을 건네자`; }
    else { GUIDE.target = null; farmHow = S.wx && S.wx.seol ? "강정 건넬 이웃이 곁에 없다" : "설날이 오면 이웃과 강정을 나누자. 그때까진 길양식으로 품에 넣어 두자"; }
  }
  if (S.pos && cur.id === "sgrake") {   // 솔가리: 가까운 소나무 밑으로
    craftName = null; const pn = sgPine(150);
    if (pn) { GUIDE.target = pn; farmHow = `소나무 밑 솔가리를 긁자 (${Math.round(dist(pn.x, pn.y, S.pos.x, S.pos.y))}m)`; }
    else { GUIDE.target = null; farmHow = S.wx && ["rain", "storm"].includes(S.wx.w) ? "비에 솔가리가 젖었다. 그치면 긁자" : "곁에 소나무가 없다"; }
  }
  if (S.pos && cur.id === "yjtrade") {   // 엿장수: 엿판 곁으로 가서 고물을 엿으로
    craftName = null; const st = me.yj && S.structs.find((s) => s[0] === me.yj.id);
    if (st) { GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "엿 바꾸기" }; farmHow = `엿장수에게 ${Object.keys(me.yj.take)[0] || "고물"}을(를) 엿으로 바꾸자 (${Math.round(dist(st[2], st[3], S.pos.x, S.pos.y))}m)`; }
    else { GUIDE.target = null; farmHow = "엿장수는 가위 소리를 내며 마을에 온다"; }
  }
  if (S.pos && (cur.id === "gmcall" || cur.id === "gmfish")) {   // 가마우지: 강가에서 물고기로 부르고, 목에 끈을 매 고기잡이
    craftName = null; const rs = riverSpot(S.pos.y);
    if (S.wx && S.wx.season === "겨울") { GUIDE.target = null; farmHow = "강이 얼었다. 가마우지는 봄까지 쉰다"; }
    else if (cur.id === "gmcall") { GUIDE.target = Object.assign(rs, { kind: "spot", want: "가마우지 부르기", strict: true }); farmHow = "강가에서 물고기를 흔들며 가마우지를 부르자"; }
    else if (!me.inv["끈"]) { craftName = "끈"; GUIDE.target = null; farmHow = "가마우지 목에 맬 끈부터 꼬자"; }
    else if ((me.gmRest || 0) > 0) { GUIDE.target = null; farmHow = `가마우지가 날개를 말린다 (${me.gmRest}초)`; }
    else { GUIDE.target = Object.assign(rs, { kind: "spot", want: "가마우지 풀기", strict: true }); farmHow = "강가에서 가마우지를 풀자"; }
  }
  if (S.pos && cur.id === "dynbuild" && canCraft("물레 발전기")) { if (S.wx && S.wx.season === "겨울") { craftName = null; farmHow = "강이 얼었다. 발전기 물레는 봄에 담그자"; } else { const sp = dynSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.2) { craftName = null; GUIDE.target = sp; farmHow = "발전기는 강물 가장자리에 세운다. 물가로 가자"; } } }   // 발전기 (333장)
  if (S.pos && cur.id === "dyntake") { const dy = myStructs().find((st) => st[1] === "물레 발전기" && ((st[5] || {})["전지"] || 0) > 0); if (dy) { craftName = null; GUIDE.target = { x: dy[2], y: dy[3], kind: "struct", want: "발전기에서 전지" }; farmHow = "발전기에서 전지를 꺼내자"; } }
  if (S.pos && cur.id === "photo") { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "사진 찍기", strict: true }; farmHow = "휴대폰을 들어 찰칵"; }   // 사진첩 (332장)
  if (S.pos && cur.id === "mailsend") {   // 우체통 (330장)
    const mb = mailboxNear(300); if (mb) { craftName = null; GUIDE.target = { x: mb[2], y: mb[3], kind: "struct", want: "편지 부치기" }; farmHow = `우체통에서 ${((me.mailTo || [])[0] || [0, "이웃"])[1]}에게 편지를 부치자`; }
  }
  if (S.pos && cur.id === "bikeride") {   // 자전거 (329장): 트인 들판에서 올라타 곧게 달린다
    craftName = null; const okC = (x, y) => { const c = cellAt(x, y); return c === TERRAIN.m || c === TERRAIN.g; };
    let bestD = null, bl = 0;
    for (let k = 0; k < 16; k++) { const a = k / 16 * Math.PI * 2; let l = 0; while (l < 120 && okC(S.pos.x + Math.cos(a) * (l + 2), S.pos.y + Math.sin(a) * (l + 2))) l += 2; if (l > bl) { bl = l; bestD = a; } }
    if (!me.bikeOn && okC(S.pos.x, S.pos.y) && bl >= 20) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "자전거 타기", strict: true }; farmHow = "안장에 올라 페달을 밟자"; }
    else if (!me.bikeOn) { const t = nearestOpen(); GUIDE.target = t; farmHow = "자전거는 트인 들판에서 탄다"; }
    else if (bestD != null) { GUIDE.target = { x: S.pos.x + Math.cos(bestD) * (bl - 4), y: S.pos.y + Math.sin(bestD) * (bl - 4), kind: "spot", strict: true }; farmHow = `씽씽… 트인 쪽으로 달리자 (이번 ${me.bikeRun || 0}m, 가장 멀리 ${me.bikeBest || 0}m)`; }
  }
  if (S.pos && cur.id === "grroll") {   // 굴렁쇠: 들판에서 굴리기 시작해 트인 쪽으로 곧게 달린다
    craftName = null; const okC = (x, y) => { const c = cellAt(x, y); return c === TERRAIN.m || c === TERRAIN.g; };
    let bestD = null, bl = 0;
    for (let k = 0; k < 16; k++) { const a = k / 16 * Math.PI * 2; let l = 0; while (l < 80 && okC(S.pos.x + Math.cos(a) * (l + 2), S.pos.y + Math.sin(a) * (l + 2))) l += 2; if (l > bl) { bl = l; bestD = a; } }
    if (!me.grOn && okC(S.pos.x, S.pos.y) && bl >= 20) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "굴렁쇠 굴리기", strict: true }; farmHow = "굴렁대로 테를 밀어 굴리자"; }
    else if (!me.grOn) { const t = nearestOpen(); GUIDE.target = t; farmHow = "굴렁쇠는 트인 들판에서 굴린다"; }
    else if (bestD != null) { GUIDE.target = { x: S.pos.x + Math.cos(bestD) * (bl - 4), y: S.pos.y + Math.sin(bestD) * (bl - 4), kind: "spot", strict: true }; farmHow = `또르르… 트인 쪽으로 달리자 (이번 ${me.grRun || 0}m, 가장 멀리 ${me.grBest || 0}m)`; }
  }
  if (S.pos && (cur.id === "sbask" || cur.id === "sbhide")) {   // 숨바꼭질: 이웃에게 청하고, 술래가 세는 동안 멀리 덤불 뒤로
    craftName = null; const bl = S.balance || {}, sb = me.sb;
    if (sb && sb[2] === "hide") {
      const md = (bl["sb.min_d"] ?? 12) + 10; let best = null, bd = 1e9;
      const bx = S.pos.x / 20 | 0, by = S.pos.y / 20 | 0;
      for (let i = bx - 3; i <= bx + 3; i++) for (let j = by - 3; j <= by + 3; j++) for (const r of S.buckets.get(i + "," + j) || []) {
        if (r.kind !== "bush" && r.kind !== "tree") continue; const ds = dist(r.x, r.y, sb[0], sb[1]); if (ds < md || ds > 70 || floodedAt(r.x, r.y, 3)) continue;
        const c = dist(r.x, r.y, S.pos.x, S.pos.y) + (r.kind === "bush" ? 0 : 15); if (c < bd) { bd = c; best = r; } }
      if (best) { GUIDE.target = { x: best.x + 0.8, y: best.y + 0.8, kind: "spot", strict: true }; farmHow = `술래가 ${sb[3]}까지 세는 동안 ${best.kind === "bush" ? "덤불" : "나무"} 뒤에 숨자`; }
      else { GUIDE.target = null; farmHow = `술래가 세는 동안 멀리 숨자 (${sb[3]}초)`; }
    } else if (sb) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true }; farmHow = `숨죽이고 꼼짝 말자. 술래가 찾는 중 (${sb[3]}초)`; }
    else if ((me.sbRest || 0) > 0) { GUIDE.target = null; farmHow = `숨 돌리고 한 판 더 (${me.sbRest}초)`; }
    else { const q = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
      if (q && dist(q[1], q[2], S.pos.x, S.pos.y) < 120) { GUIDE.target = { x: q[1], y: q[2], kind: "person", pid: q[0], want: "숨바꼭질" }; farmHow = `${q[5]}에게 숨바꼭질 하자고 청하자`; }
      else { GUIDE.target = null; farmHow = "같이 놀 이웃이 곁에 없다. 마을로 가자"; } }
  }
  if (S.pos && cur.id === "hgfeast") {   // 환갑잔치: 이웃이 모인 타는 불 곁으로 (먹을 것이 모자라면 먼저 모은다)
    craftName = null; const bl = S.balance || {}, R = bl["hg.r"] ?? 10;
    const fires = S.fires.filter((f) => f[4] && f[3] > 0).map((f) => [f, curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2) && dist(q[1], q[2], f[1], f[2]) <= R - 2).length]).sort((a, b) => b[1] - a[1] || dist(a[0][1], a[0][2], S.pos.x, S.pos.y) - dist(b[0][1], b[0][2], S.pos.x, S.pos.y));
    const best = fires[0];
    if (best && best[1] >= (bl["hg.need"] ?? 3)) { GUIDE.target = { x: best[0][1] + 1.5, y: best[0][2] + 1, kind: "spot", want: "환갑잔치", strict: true }; farmHow = `이웃 ${best[1]}명이 모인 불가에서 잔치를 열자`; }
    else { GUIDE.target = null; farmHow = "이웃이 불가에 모이길 기다리자 (저녁 불가가 좋다)"; }
  }
  if (S.pos && cur.id === "hwsorry") {   // 화해: 언짢아하는 가까운 이웃에게 (낮에)
    craftName = null; const g = me.hwGrudge || [];
    const q = curPeople().filter((q) => g.includes(q[0])).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
    const so = (me.stolen || []).find((k) => me.inv[k]) || (me.inv["막걸리"] ? "막걸리" : shareFood(me.inv));
    if (!so || so === "생고기") { GUIDE.target = null; farmHow = "사과할 때 내밀 먹을 것이나 술부터 챙기자"; }
    else if (q) { GUIDE.target = { x: q[1], y: q[2], kind: "person", pid: q[0], want: "사과" }; farmHow = `${q[5]}에게 ${so}을(를) 들고 사과하러 가자`; }
    else { GUIDE.target = null; farmHow = "언짢아하는 이웃이 곁에 없다"; }
  }
  if (S.pos && cur.id === "bsgift" && me.inv["버선"]) {   // 동지헌말: 가까운 이웃에게
    craftName = null; const q = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
    if (q && dist(q[1], q[2], S.pos.x, S.pos.y) < 120) { GUIDE.target = { x: q[1], y: q[2], kind: "person", pid: q[0], want: "동지 버선" }; farmHow = `${q[5]}에게 새 버선을 지어 드리자`; }
    else { GUIDE.target = null; farmHow = "버선 드릴 이웃이 곁에 없다"; }
  }
  if (S.pos && (cur.id === "hsask" || cur.id === "hsrepay")) {   // 밥 한 술: 가까운 이웃에게 청하고, 은혜 준 이에게 갚는다
    craftName = null; const owe = me.hsOwe || [];
    if (cur.id === "hsrepay" && me.hunger < 60) { GUIDE.target = null; farmHow = "먼저 배를 채우자. 넉넉해지면 은혜를 갚자"; } else {
    const q = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2) && (cur.id === "hsrepay" ? owe.includes(q[0]) : !(me.hsToday || []).includes(q[0]))).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
    if (q && dist(q[1], q[2], S.pos.x, S.pos.y) < (cur.id === "hsrepay" ? 50 : 120)) { GUIDE.target = { x: q[1], y: q[2], kind: "person", pid: q[0], want: cur.id === "hsrepay" ? "은혜 갚기" : "밥 한 술" }; farmHow = cur.id === "hsrepay" ? `${q[5]}에게 먹을 것을 건네 은혜를 갚자` : `${q[5]}에게 밥 한 술 청하자`; }
    else { GUIDE.target = null; farmHow = cur.id === "hsrepay" ? "은혜 준 이웃이 곁에 없다" : "청할 이웃이 곁에 없다. 마을로 가자"; } }
  }
  if (S.pos && cur.id === "jyfollow") {   // 저녁연기: 연기 기둥 쪽으로 곧장 (밤이면 횃불 먼저)
    craftName = null; const sm = me.jySmoke;
    if (!sm) { GUIDE.target = null; farmHow = "해 질 녘 멀리 나가 있으면 집 곁 저녁연기가 보인다"; }
    else { GUIDE.target = { x: sm[0], y: sm[1], kind: "spot", strict: true }; farmHow = `${sm[2]}쪽 ${Math.round(sm[3] / 10) * 10}m 저녁연기를 따라가자`;
      if (((S.snaps[S.snaps.length - 1] || {}).dark || 0) > 0.6) { const keep = GUIDE.target, nt = nightTorch(me); if (!nt) GUIDE.target = keep; else farmHow = "어두워진다. 횃불부터 붙이고 연기를 따라가자"; } }
  }
  if (S.pos && cur.id === "jdsun") {   // 비설거지: 내 장독으로 가서 열고, 볕 쬔 뒤 닫는다
    craftName = null; const ck = myStructs().find((st) => st[1] === "장독" && (((st[5] || {})["익음"] || 0) > 0 || (st[5] || {})["열림"]));
    const rainNow = S.wx && ["rain", "storm"].includes(S.wx.w), darkNow = ((S.snaps[S.snaps.length - 1] || {}).dark || 0) > 0.45;
    if (!ck) { GUIDE.target = null; farmHow = "장을 담근 장독이 없다"; }
    else if ((ck[5] || {})["열림"]) { GUIDE.target = rainNow || darkNow ? { x: ck[2], y: ck[3], kind: "struct", want: "뚜껑 닫기" } : null; farmHow = rainNow ? "비설거지! 장독 뚜껑을 닫자" : darkNow ? "해가 졌다. 밤이슬 맞기 전에 뚜껑을 닫자" : "볕 쬐는 중. 비 오거나 해 지면 닫자"; }
    else if (rainNow || darkNow) { GUIDE.target = null; farmHow = "맑은 낮에 뚜껑을 열자"; }
    else if ((me.jdOpens || 0) > 0) { GUIDE.target = null; farmHow = "볕 쬐는 중"; }
    else { GUIDE.target = { x: ck[2], y: ck[3], kind: "struct", want: "뚜껑 열어" }; farmHow = "장독 뚜껑을 열어 볕을 쬐자"; }
  }
  if (S.pos && cur.id === "prwash") {   // 빨래터: 가까운 강가로 (해 있고 비 안 올 때)
    craftName = null;
    if (((S.snaps[S.snaps.length - 1] || {}).dark || 0) >= 0.6 || (S.wx && ["rain", "storm"].includes(S.wx.w))) { GUIDE.target = null; farmHow = "해 있고 비 안 올 때 빨자"; }
    else if (me.prWater) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "빨래하기", strict: true }; farmHow = "빨랫돌에 옷을 놓고 탕탕 두들겨 빨자"; }
    else { GUIDE.target = Object.assign(riverSpot(S.pos.y), { kind: "spot", want: "빨래하기" }); farmHow = "강가 빨래터로 가자"; }
  }
  if (S.pos && cur.id === "jachiplay" && me.inv["자치기 채"]) {   // 자치기: 가까운 이웃 곁 마당에서 (지붕 밖, 해 있을 때)
    craftName = null; const q = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0], R = (S.balance || {})["jc.r"] ?? 8;
    if (((S.snaps[S.snaps.length - 1] || {}).dark || 0) >= 0.6) { GUIDE.target = null; farmHow = "날이 밝으면 치자"; }
    else if (q && dist(q[1], q[2], S.pos.x, S.pos.y) < 60 && dist(q[1], q[2], S.pos.x, S.pos.y) > R - 2) { GUIDE.target = { x: q[1], y: q[2], kind: "person", pid: q[0], want: "자치기" }; farmHow = `${q[5]}에게 자치기 한 판 하자고 가자`; }
    else { GUIDE.target = me.safe === "shelter" ? null : { x: S.pos.x, y: S.pos.y, kind: "spot", want: "자치기", strict: true }; farmHow = me.safe === "shelter" ? "지붕 밑에선 못 친다. 마당으로 나가자" : "홈에 알을 걸쳐 튕겨 올려 딱! 쳐내자"; }
  }
  if (S.pos && cur.id === "kongseori") {   // 콩서리: 가까운 남의 콩밭으로
    craftName = null; const f = ksField();
    if (!me.ksOpen) { GUIDE.target = null; farmHow = "오늘은 벌써 서리했다. 내일 또 하자"; }
    else if (f) { GUIDE.target = { x: f[2], y: f[3], kind: "struct", want: "콩서리" }; farmHow = "살금살금 남의 콩밭으로 가서 콩대를 뽑자"; }
    else { GUIDE.target = null; farmHow = "꼬투리 찬 남의 콩밭이 보이지 않는다"; }
  }
  if (S.pos && cur.id === "kongroast" && me.inv["구운 콩"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "구운 콩 까먹기", strict: true }; farmHow = "까맣게 그슬린 깍지를 까서 고소한 콩알을 먹자"; }
  if (S.pos && cur.id === "yaho") {   // 야호: 지붕 밖에서 외친다
    craftName = null;
    if (me.safe === "shelter" || me.safe === "wreck") { GUIDE.target = { x: S.pos.x + 4, y: S.pos.y + 3, kind: "spot", strict: true }; farmHow = "밖으로 나가 외치자"; }
    else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "야호", strict: true }; farmHow = me.yahoRest > 0 ? `숨 고르고 다시 외치자 (${me.yahoRest}초)` : "두 손을 입에 모으고 외치자"; }
  }
  if (S.pos && cur.id === "suse") {   // 섣달그믐: 불가에서 눈 뜨고 밤을 새운다 (잠자리로 가지 않는다)
    craftName = null; const f = nearFire(40, true);
    if (!(S.wx && S.wx.suse)) { GUIDE.target = null; farmHow = "겨울 마지막 날 밤을 기다리자"; }
    else if (f && dist(f[1], f[2], S.pos.x, S.pos.y) > 2.5) { GUIDE.target = { x: f[1] + 1.5, y: f[2] + 1.0, kind: "spot", strict: true }; farmHow = "불가에 모여 묵은해를 지키자"; }
    else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true }; farmHow = me.suseSlept ? "깜빡 잠들었다... 이제라도 눈을 뜨고 있자" : "잠들지 말자. 동이 틀 때까지 눈을 뜨고 있자"; }
  }
  if (S.pos && cur.id === "byeolwish") {   // 별똥별: 불빛 안(지붕 밖)에서 빈다
    craftName = null;
    if (!(S.wx && S.wx.byeol)) { GUIDE.target = null; farmHow = "맑은 여름·가을 밤을 기다리자"; }
    else if (me.safe === "shelter") { const f = nearFire(30, true); if (f) { GUIDE.target = { x: f[1], y: f[2], kind: "fire" }; farmHow = "지붕 밑에선 하늘이 안 보인다. 불가로 나가 빌자"; } else { GUIDE.target = null; farmHow = "가까운 불이 없다. 문간에서 하늘만 보자"; } }
    else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "별똥별에 소원", strict: true }; farmHow = me.safe === "wreck" ? "열차 칸 깨진 창 너머로 하늘을 보며 두 손을 모으자" : "하늘을 올려다보며 두 손을 모으자"; }
  }
  if (S.pos && cur.id === "byeolpick") {   // 별똥돌: 날이 밝으면 줍는다 (밤엔 불빛 밖으로 안 나간다)
    craftName = null; const bs = ((S.wx && S.wx.byeolStones) || []).slice().sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
    if (!bs) { GUIDE.target = null; farmHow = "별똥돌을 다른 사람이 주워 갔다"; }
    else { GUIDE.target = { x: bs[1], y: bs[2], kind: "spot", want: "별똥돌 줍기" }; farmHow = `별똥돌이 ${Math.round(dist(bs[1], bs[2], S.pos.x, S.pos.y))}m 떨어진 곳에 박혀 있다`; }
  }
  if (S.pos && (cur.id === "gyejoin" || cur.id === "gyepay")) {   // 계: 가까운 이웃 곁에서 청하고, 장날엔 곗돈을 붓는다
    craftName = null;
    if (cur.id === "gyepay") { if (me.gyeDue && (me.inv["조가비"] || 0) >= ((S.balance || {})["gye.due"] ?? 5)) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "곗돈", strict: true }; farmHow = "곗돈을 붓자"; } else if (me.gyeDue) { GUIDE.target = null; farmHow = "곗돈 조가비가 모자란다. 물건을 팔아 마련하자"; } else { GUIDE.target = null; farmHow = "다음 장날에 곗돈을 붓자"; } }
    else { const q = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
      if (q && dist(q[1], q[2], S.pos.x, S.pos.y) < 120) { GUIDE.target = { x: q[1], y: q[2], kind: "person", pid: q[0], want: "계 들" }; farmHow = `${q[5]}에게 계를 들자고 하자`; } else { GUIDE.target = null; farmHow = "계를 들 이웃이 곁에 없다"; } }
  }
  if (S.pos && (cur.id === "ggsow" || cur.id === "ggharvest" || (cur.id === "ggroast" && me.inv["군고구마"]))) {   // 고구마: 봄·여름 빈 밭에 묻고, 들면 캐고, 군고구마는 이웃 곁에서
    const fields = myStructs().filter((st) => st[1] === "밭"), gf = fields.find((st) => (st[5] || {})["고구마"]), empty = fields.find((st) => !fieldCrop(st[5] || {}));
    craftName = null;
    if (cur.id === "ggroast") { const q = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
      if (q && dist(q[1], q[2], S.pos.x, S.pos.y) < 60 && dist(q[1], q[2], S.pos.x, S.pos.y) > ((S.balance || {})["gg.share_r"] ?? 4) - 1.5) { GUIDE.target = { x: q[1], y: q[2], kind: "person", pid: q[0], want: "군고구마" }; farmHow = `${q[5]} 곁에서 군고구마를 나눠 먹자`; }
      else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "군고구마 먹기", strict: true }; farmHow = "군고구마를 호호 불며 먹자"; } }
    else if (cur.id === "ggsow") { if (!(S.wx && ["봄", "여름"].includes(S.wx.season))) { const h = homeStruct(); if (h) GUIDE.target = { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true }; farmHow = "고구마는 봄·여름에 묻는다. 그때까지 간직하자"; } else if (empty) { GUIDE.target = { x: empty[2], y: empty[3], kind: "struct", want: "고구마 묻기" }; farmHow = "빈 밭에 고구마를 묻자"; } else farmHow = "빈 밭이 없다. 거두거나 새 밭을 일구자"; }
    else if (gf) { const fd = gf[5] || {}; if ((fd["자람"] || 0) >= 100) { GUIDE.target = { x: gf[2], y: gf[3], kind: "struct", want: "고구마 거두기" }; farmHow = "고구마가 다 들었다. 캐자"; } else { GUIDE.target = { x: gf[2] + 2.5, y: gf[3] + 2.0, kind: "spot", strict: true }; farmHow = `고구마가 드는 중 (${Math.floor(fd["자람"] || 0)}%) · 마르면 물을 대자`; } }
  }
  if (S.pos && (cur.id === "toadsand" || cur.id === "toadkeep")) {   // 두꺼비: 모래집은 강가에서, 업두꺼비는 문턱의 두꺼비에게 열매를
    craftName = null;
    if (cur.id === "toadsand") { GUIDE.target = me.mukWater ? { x: S.pos.x, y: S.pos.y, kind: "spot", want: "두껍아 두껍아", strict: true } : Object.assign(riverSpot(S.pos.y), { kind: "spot", want: "두껍아 두껍아" }); farmHow = "강가 모래밭에서 모래집을 짓자"; }
    else { const h = myStructs().find((st) => (st[5] || {})["두꺼비"]); if (h && !me.inv["열매"]) { const b = nearestRes("bush"); if (b) GUIDE.target = { x: b.x, y: b.y, kind: "bush", id: b.id }; farmHow = "두꺼비에게 줄 열매를 덤불에서 따 오자"; } else if (h) { GUIDE.target = { x: h[2], y: h[3], kind: "struct", want: "두꺼비 들이기" }; farmHow = "문턱의 두꺼비 앞에 열매를 놓아 주자"; } }
  }
  if (S.pos && (cur.id === "ghpick" || (cur.id === "ghtea" && me.inv["국화차"]) || cur.id === "ghjungyang")) {   // 국화: 가을 들국화 덤불(해시 43·4=1)로, 차는 그 자리에서 마시고, 중양절엔 국화차·전을 먹는다
    craftName = null;
    const cup = me.inv["국화차"] ? "국화차" : me.inv["국화전"] ? "국화전" : null;
    if (cur.id !== "ghpick" && cup) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: `${cup} ${cup === "국화차" ? "마시기" : "먹기"}`, strict: true }; farmHow = `${cup}를 들자`; }
    else if (cur.id === "ghjungyang" && (me.inv["국화"] || 0) >= 2) craftName = "국화차";
    else if (!bagFull(me)) { let best = null, bd = 400; for (const [, rs] of S.buckets) for (const r of rs) { if (!isGukhwa(r) || r.amt < 1) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
      if (best) { GUIDE.target = { x: best.x, y: best.y, kind: "bush", id: best.id }; farmHow = "노란 국화가 핀 덤불에서 열매를 따며 국화도 따자"; } else farmHow = "가까이에 들국화 덤불이 없다. 더 둘러보자"; }
  }
  if (S.pos && (cur.id === "ehpick" || cur.id === "ehwash" || (cur.id === "ehroast" && me.inv["구운 은행"]))) {   // 은행: 가을 은행나무(해시 41·7=5)로, 씻기는 강가, 구운 은행은 그 자리에서 먹기
    craftName = null;
    if (cur.id === "ehroast") { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "구운 은행 먹기", strict: true }; farmHow = "구운 은행을 먹자"; }
    else if (cur.id === "ehwash") { GUIDE.target = me.mukWater ? { x: S.pos.x, y: S.pos.y, kind: "spot", want: "은행 씻기", strict: true } : Object.assign(riverSpot(S.pos.y), { kind: "spot", want: "은행 씻기" }); farmHow = "강가에서 은행 겉껍질을 씻어 내자"; }
    else if (!bagFull(me)) { let best = null, bd = 500; for (const [, rs] of S.buckets) for (const r of rs) { if (!isEunhaeng(r) || waspActive(r)) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
      if (best) { GUIDE.target = { x: best.x, y: best.y, kind: "tree", id: best.id }; farmHow = "샛노란 은행나무에서 나무를 하며 떨어진 열매를 줍자"; } else farmHow = "가까이에 은행나무가 없다. 더 둘러보자"; }
  }
  if (S.pos && (cur.id === "owlbox" || cur.id === "owlwait" || cur.id === "owltake")) {   // 부엉이: 창고 곁에 달고, 밤을 집 곁에서 넘기고, 펠릿이 쌓이면 줍는다
    const sto = myStructs().find((st) => st[1] === "창고"), bx = myStructs().find((st) => st[1] === "부엉이 집");
    if (cur.id === "owlbox") { if (sto && canCraft("부엉이 집") && dist(sto[2], sto[3], S.pos.x, S.pos.y) > 8) { craftName = null; GUIDE.target = { x: sto[2] + 4, y: sto[3] - 2, kind: "spot", strict: true }; farmHow = "창고 곁으로 가서 달자"; } }
    else if (bx && cur.id === "owltake" && ((bx[5] || {})["펠릿"] || 0) >= 1) { craftName = null; GUIDE.target = { x: bx[2], y: bx[3], kind: "struct", want: "부엉이 집 밑 줍기" }; farmHow = "상자 밑 덩이를 줍자"; }
    else if (bx) { craftName = null; const h = homeStruct(); if (h) GUIDE.target = { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true }; farmHow = cur.id === "owlwait" ? "부엉이는 밤에 찾아온다. 집 곁에서 밤을 넘기자" : "부엉이가 밤새 쥐를 잡으면 상자 밑에 덩이가 쌓인다"; }
  }
  if (S.pos && cur.id === "bongsuadye") {   // 봉숭아물: 끈이 없으면 끈부터, 있으면 그 자리에서 들이기
    if (!me.inv["끈"]) craftName = "끈";
    else { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "봉숭아물 들이기", strict: true }; }
  }
  if (S.pos && (cur.id === "mikudig" || cur.id === "chueotang")) {   // 미꾸라지: 거둔 빈 논으로, 벼가 서 있으면 먼저 거두기, 추어탕은 그 자리에서 먹기
    if (cur.id === "chueotang" && me.inv["추어탕"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "추어탕 먹기", strict: true }; farmHow = "추어탕을 먹자"; }
    else if (cur.id === "mikudig") { const pd = myStructs().filter((st) => st[1] === "논" && ((st[5] || {})["미꾸라지"] || 0) > 0).sort((a, b) => ((b[5] || {})["미꾸라지"] || 0) - ((a[5] || {})["미꾸라지"] || 0))[0];
      craftName = null;
      if (!(S.wx && S.wx.season === "가을")) { const h = homeStruct(); if (h) GUIDE.target = { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true }; farmHow = "미꾸라지는 가을걷이 끝난 논에서 잡는다"; }
      else if (pd) { const fi = pd[5] || {}; if (fieldCrop(fi)) { GUIDE.target = (fi["자람"] || 0) >= 100 ? { x: pd[2], y: pd[3], kind: "struct", want: "거두기" } : { x: pd[2] + 2.5, y: pd[3] + 2, kind: "spot", strict: true }; farmHow = (fi["자람"] || 0) >= 100 ? "벼부터 거두고 진흙을 뒤지자" : "벼가 여물 때까지 기다리자"; } else { GUIDE.target = { x: pd[2], y: pd[3], kind: "struct", want: "미꾸라지 잡기" }; farmHow = "빈 논 진흙을 뒤져 미꾸라지를 잡자"; } } }
  }
  if (S.pos && cur.id === "sungnyung" && me.inv["숭늉"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "숭늉 마시기", strict: true }; farmHow = "구수한 숭늉을 마시자"; }   // 숭늉 (202장)
  if (S.pos && (cur.id === "oksusow" || cur.id === "oksuguard" || cur.id === "oksuharvest")) {   // 옥수수: 빈 밭에 심고, 여물 무렵 밤엔 밭 곁 불, 여물면 거둔다
    const fields = myStructs().filter((st) => st[1] === "밭"), of = fields.find((st) => (st[5] || {})["옥수수씨"]), empty = fields.find((st) => !fieldCrop(st[5] || {}));
    craftName = null;
    if (cur.id === "oksusow") { if (!me.inv["옥수수씨"]) { GUIDE.done.delete("oksuseed"); farmHow = "옥수수씨를 먼저 구하자"; } else if (!(S.wx && ["봄", "여름"].includes(S.wx.season))) { const h = homeStruct(); if (h) GUIDE.target = { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true }; farmHow = "옥수수는 봄·여름에 심는다. 그때까지 씨를 간직하자"; } else if (empty) { GUIDE.target = { x: empty[2], y: empty[3], kind: "struct", want: "옥수수씨 심기" }; farmHow = "빈 밭에 옥수수씨를 심자"; } else farmHow = "빈 밭이 없다. 거두거나 새 밭을 일구자"; }
    else if (of) { const fd = of[5] || {};
      if ((fd["자람"] || 0) >= 100 && !(cur.id === "oksuguard" && (m.dark || 0) > 0.5)) { GUIDE.target = { x: of[2], y: of[3], kind: "struct", want: "옥수수 거두기" }; farmHow = "옥수수가 여물었다. 거두자"; }
      else if (cur.id === "oksuguard") { const g = (S.balance || {})["oksusu.guard"] ?? 12, lit = S.fires.find((f) => f[4] && f[3] > 0 && dist(f[1], f[2], of[2], of[3]) <= g - 1), dead = S.fires.find((f) => dist(f[1], f[2], of[2], of[3]) <= g - 1);
        if (lit) { GUIDE.target = { x: lit[1] + 1.2, y: lit[2] + 1, kind: "spot", strict: true }; farmHow = "밭 곁 불이 켜져 있다. 멧돼지가 못 온다"; }
        else if (dead) { GUIDE.target = { x: dead[1], y: dead[2], kind: "fire", id: dead[0] }; farmHow = "밭 곁 모닥불에 장작을 넣어 켜 두자"; }
        else { craftName = "모닥불"; GUIDE.target = { x: of[2] + 3, y: of[3] + 1.5, kind: "spot", strict: true }; farmHow = "옥수수밭 곁에 모닥불을 피워 두자"; } }
      else { GUIDE.target = { x: of[2] + 2.5, y: of[3] + 2.0, kind: "spot", strict: true }; farmHow = `옥수수가 크는 중 (${Math.floor(fd["자람"] || 0)}%) · 마르면 물을 대자`; } }
    else if (cur.id !== "oksusow") GUIDE.done.delete("oksusow");
  }
  if (S.pos && (cur.id === "pyogomake" || cur.id === "pyogotake")) {   // 표고: 나무 그늘(집 곁 나무)에 세우고, 비 온 뒤 딴다
    const near = (S.balance || {})["pyogo.shade"] ?? 6;
    if (cur.id === "pyogomake") {
      if (canCraft("표고목")) { const h = homeStruct(), hx = h ? h[2] : S.pos.x, hy = h ? h[3] : S.pos.y; let best = null, bd = 60; for (const [, rs] of S.buckets) for (const r of rs) { if (r.kind !== "tree") continue; const d = dist(r.x, r.y, hx, hy); if (d < bd && d > 4) { bd = d; best = r; } }
        if (best && dist(best.x, best.y, S.pos.x, S.pos.y) > near - 1.5) { craftName = null; GUIDE.target = { x: best.x + 1.5, y: best.y + 1.2, kind: "spot", strict: true }; farmHow = "집 곁 나무 그늘로 가서 세우자"; } }
    } else {
      const lg = myStructs().filter((st) => st[1] === "표고목").sort((a, b) => ((b[5] || {})["표고"] || 0) - ((a[5] || {})["표고"] || 0))[0], fi = lg ? (lg[5] || {}) : {};
      craftName = null;
      if (lg && (fi["표고"] || 0) >= 1) { GUIDE.target = { x: lg[2], y: lg[3], kind: "struct", want: "표고 따기" }; farmHow = "표고목에 돋은 표고를 따자"; }
      else if (lg) { const h = homeStruct(); if (h) GUIDE.target = { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true }; farmHow = (fi["자람"] || 0) < 100 ? `균사가 퍼지는 중 (${Math.floor(fi["자람"] || 0)}%). 겨울엔 멈춘다` : "균사가 다 퍼졌다. 비가 오고 나면 표고가 돋는다"; }
    }
  }
  if (S.pos && (cur.id === "ddalgipick" || cur.id === "ddalgieat" || (cur.id === "ddalgicheong" && (me.inv["산딸기"] || 0) < 4))) {   // 산딸기: 익는 철엔 산딸기 덤불(해시 31·4=3)로, 철 밖이면 집 곁 대기, 따면 그 자리에서 먹기
    craftName = null;
    if (cur.id === "ddalgieat" && me.inv["산딸기"]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "산딸기 먹기", strict: true }; farmHow = "무르기 전에 산딸기를 먹자"; }
    else if (!(S.wx && S.wx.ddalgi)) { const h = homeStruct(); if (h) GUIDE.target = { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true }; farmHow = "산딸기는 여름 첫 사흘에만 익는다. 그때 가시덤불을 찾자"; }
    else if (!bagFull(me)) { let best = null, bd = 400; for (const [, rs] of S.buckets) for (const r of rs) { if (!isDdalgi(r) || r.amt < 1) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
      if (best) { GUIDE.target = { x: best.x, y: best.y, kind: "bush", id: best.id }; farmHow = "빨간 알이 다닥다닥한 가시덤불에서 열매를 따면 산딸기도 딴다"; } else farmHow = "가까이에 산딸기 덤불이 없다. 더 둘러보자"; }
  }
  if (S.pos && (cur.id === "sapmake" || cur.id === "saptake")) {   // 고로쇠: 고로쇠나무 곁에 받이를 꽂고, 고이면 따른다
    const near = (S.balance || {})["sap.near"] ?? 2.5;
    if (cur.id === "sapmake") {
      let best = null, bd = 300; for (const [, rs] of S.buckets) for (const r of rs) { if (!isGorosoe(r) || S.structs.some((st) => dist(st[2], st[3], r.x, r.y) < 5)) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
      if (best && canCraft("수액 받이") && bd > near - 0.6) { craftName = null; GUIDE.target = { x: best.x + 1.2, y: best.y + 0.6, kind: "spot", strict: true }; farmHow = "고로쇠나무 밑동으로 가자 (잎이 손바닥처럼 갈라진 나무)"; }
      else if (!best) farmHow = "가까이에 고로쇠나무가 없다. 숲을 더 둘러보자";
    } else {
      const tap = myStructs().filter((st) => st[1] === "수액 받이").sort((a, b) => ((b[5] || {})["수액"] || 0) - ((a[5] || {})["수액"] || 0))[0], v = tap ? ((tap[5] || {})["수액"] || 0) : 0;
      craftName = null;
      if (tap && v >= 1) { GUIDE.target = { x: tap[2], y: tap[3], kind: "struct", want: "고로쇠물 따르기" }; farmHow = "받이에 고인 고로쇠물을 따르자"; }
      else if (tap) { GUIDE.target = { x: tap[2] + 1.5, y: tap[3] + 1, kind: "spot", strict: true }; farmHow = S.wx && S.wx.sap ? `수액이 똑똑 고이는 중 (${v.toFixed(1)}사발)` : "얼었다 녹는 늦겨울·이른 봄 낮에 고인다. 그때 와 보자"; }
    }
  }
  if (S.pos && (cur.id === "borisow" || cur.id === "boritread" || cur.id === "boriharvest")) {   // 보리: 빈 밭에 뿌리고, 들뜨면 밟고, 여물면 거둔다
    const fields = myStructs().filter((st) => st[1] === "밭"), bf = fields.filter((st) => (st[5] || {})["보리"]).sort((a, b) => (((b[5] || {})["들뜸"] || 0) - ((a[5] || {})["들뜸"] || 0)))[0], empty = fields.find((st) => !fieldCrop(st[5] || {}));
    craftName = null;
    if (cur.id === "borisow") { if (!me.inv["보리"]) { GUIDE.done.delete("boriseed"); farmHow = "보리를 먼저 구하자"; } else if (empty) { GUIDE.target = { x: empty[2], y: empty[3], kind: "struct", want: "보리 뿌리기" }; farmHow = "빈 밭에 보리를 뿌리자"; } else farmHow = "빈 밭이 없다. 거두거나 새 밭을 일구자"; }
    else if (bf) { const fi = bf[5] || {}, gr = fi["자람"] || 0;
      if (cur.id === "boritread" && fi["들뜸"]) { GUIDE.target = { x: bf[2], y: bf[3], kind: "struct", want: "보리밟기" }; farmHow = "들뜬 보리밭을 꾹꾹 밟자"; }
      else if (gr >= 100) { GUIDE.target = { x: bf[2], y: bf[3], kind: "struct", want: "보리 거두기" }; farmHow = "보리가 누렇게 여물었다. 거두자"; }
      else { const h = homeStruct(); GUIDE.target = h ? { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true } : null; farmHow = cur.id === "boritread" ? `보리가 자라는 중 (${Math.floor(gr)}%). 아침에 언 땅이 들뜨면 밟자` : `보리가 크는 중 (${Math.floor(gr)}%)`; } }
  }
  if (S.pos && (cur.id === "memilsow" || cur.id === "memilview" || cur.id === "memilharvest")) {   // 메밀: 빈 밭에 뿌리고, 꽃 피면 바라보고, 여물면 거둔다
    const fields = myStructs().filter((st) => st[1] === "밭"), mf = fields.find((st) => (st[5] || {})["메밀"]), empty = fields.find((st) => !fieldCrop(st[5] || {}));
    craftName = null;
    if (cur.id === "memilsow") { if (!me.inv["메밀"]) { GUIDE.done.delete("memilseed"); farmHow = "메밀을 먼저 구하자"; } else if (empty) { GUIDE.target = { x: empty[2], y: empty[3], kind: "struct", want: "메밀 흩뿌리기" }; farmHow = "빈 밭에 메밀을 흩뿌리자"; } else farmHow = "빈 밭이 없다. 거두거나 새 밭을 일구자"; }
    else if (mf) { const gr = (mf[5] || {})["자람"] || 0; if (cur.id === "memilview") { GUIDE.target = { x: mf[2], y: mf[3], kind: "struct", want: "메밀꽃밭" }; farmHow = "하얀 메밀꽃밭을 바라보자"; } else if (gr >= 100) { GUIDE.target = { x: mf[2], y: mf[3], kind: "struct", want: "메밀 거두기" }; farmHow = "메밀이 까맣게 여물었다. 거두자"; } else { GUIDE.target = { x: mf[2] + 2.5, y: mf[3] + 2.0, kind: "spot", strict: true }; farmHow = `메밀이 크는 중 (${Math.floor(gr)}%) · 마르면 물을 대자`; } }
    else if (cur.id === "memilharvest") GUIDE.done.delete("memilsow");
  }
  if (S.pos && cur.id === "memilmuk" && !me.inv["메밀가루"] && (me.inv["메밀"] || 0) < 2 && !me.inv["메밀묵"]) { const st = myStructs().find((x) => x[1] === "창고" && (x[5] || {})["메밀"]); if (st) { craftName = null; GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "메밀 꺼내" }; farmHow = "창고에 둔 메밀을 꺼내 오자"; } else GUIDE.done.delete("memilharvest"); }
  if (S.pos && (cur.id === "urungpick" || ((cur.id === "urungset" || cur.id === "urungjar") && !me.inv["우렁이"]))) {   // 우렁이: 물 찬 논으로, 없으면 강가로 (겨울엔 집 곁에서 봄을 기다린다)
    craftName = null;
    if (cur.id !== "urungpick") GUIDE.done.delete("urungpick");
    const pd = S.structs.filter((st) => st[1] === "논" && ((st[5] || {})["물"] || 0) >= ((S.balance || {})["urung.wet"] ?? 50)).sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0];
    if (S.wx && S.wx.season === "겨울") { const h = homeStruct(); GUIDE.target = h ? { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true } : null; farmHow = "우렁이는 진흙 속에서 겨울잠을 잔다. 봄을 기다리자"; }
    else if (pd && dist(pd[2], pd[3], S.pos.x, S.pos.y) < 120) { GUIDE.target = { x: pd[2], y: pd[3], kind: "struct", want: "우렁이 줍기" }; farmHow = "물 찬 논바닥 진흙을 더듬어 우렁이를 줍자"; }
    else { GUIDE.target = Object.assign(riverSpot(S.pos.y), { kind: "spot", want: "우렁이 줍기" }); farmHow = "얕은 강가 진흙을 더듬어 우렁이를 줍자"; }
  } else if (S.pos && (cur.id === "urungset" || cur.id === "urungjar")) {   // 우렁이를 내 논·물독에
    const kind = cur.id === "urungset" ? "논" : "물독", f = myStructs().find((st) => st[1] === kind && !(st[5] || {})["우렁이"]);
    craftName = null;
    if (f) { GUIDE.target = { x: f[2], y: f[3], kind: "struct", want: cur.id === "urungset" ? "논에 우렁이" : "물독에 우렁이" }; farmHow = cur.id === "urungset" ? "논에 우렁이를 풀자" : "집 곁 물독에 우렁이를 넣자"; }
  }
  if (S.pos && cur.id === "kimmae") {   // 김매기: 김이 가장 수북한 내 밭으로
    const f = myStructs().filter((st) => (st[1] === "밭" || st[1] === "논") && ((st[5] || {})["김"] || 0) > 0).sort((a, b) => ((b[5] || {})["김"] || 0) - ((a[5] || {})["김"] || 0))[0];
    craftName = null;
    if (f) { GUIDE.target = { x: f[2], y: f[3], kind: "struct", want: "김매기" }; farmHow = `김이 돋은 ${f[1]}으로 가 김을 매자`; }
  }
  if (S.pos && cur.id === "salmon") {   // 연어: 돌창이 있으면 여울에서 찌르고, 없으면 낚싯대로
    if (me.inv["돌창"]) { craftName = null; GUIDE.target = me.mukWater ? { x: S.pos.x, y: S.pos.y, kind: "spot", want: "연어 찌르기", strict: true } : Object.assign(riverSpot(S.pos.y), { kind: "spot", want: "연어 찌르기" }); farmHow = "여울에서 돌창으로 거슬러 오르는 연어를 찌르자"; }
    else if (me.inv["낚싯대"]) { craftName = null; GUIDE.target = fishSpot(me); farmHow = "연어 철이다. 강가에서 낚싯줄을 드리우자"; }
    else craftName = "돌창";
  }
  if (S.pos && (cur.id === "snowroll" || cur.id === "snowman" || cur.id === "snowfight")) {   // 눈사람: 마당에서 굴리고, 우리 곁에 세우고, 이웃에게 던진다
    const winter = S.wx && S.wx.season === "겨울", h = homeStruct(), pen = myStructs().find((st) => st[1] === "닭장" || st[1] === "토끼 우리");
    if (!winter) { craftName = null; GUIDE.target = h ? { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true } : null; farmHow = "눈은 겨울에 쌓인다. 철을 기다리자"; }
    else if (cur.id === "snowroll" || (cur.id === "snowman" && (me.inv["눈뭉치"] || 0) < 3) || (cur.id === "snowfight" && !me.inv["눈뭉치"])) { craftName = null; const b = pen || h; GUIDE.target = me.safe === "shelter" && b ? { x: b[2] + 3, y: b[3] + 3, kind: "spot", strict: true } : { x: S.pos.x, y: S.pos.y, kind: "spot", want: "눈 굴리기", strict: true }; farmHow = "마당에서 눈을 꼭꼭 뭉쳐 굴리자"; }
    else if (cur.id === "snowman") { const b = pen || h; if (b && dist(b[2], b[3], S.pos.x, S.pos.y) > 6) { craftName = null; GUIDE.target = { x: b[2] + 3, y: b[3] + 2.5, kind: "spot", strict: true }; farmHow = pen ? "우리 곁으로 가서 눈사람을 세우자" : "마당으로 가서 눈사람을 세우자"; } }
    else { craftName = null; let who = null, bd = 200; for (const q of curPeople()) { if (q[0] === me.id || (q[4] & 2)) continue; const d = dist(q[1], q[2], S.pos.x, S.pos.y); if (d < bd) { bd = d; who = q; } }
      if (who) { GUIDE.target = bd < 6 ? { x: S.pos.x, y: S.pos.y, kind: "spot", want: "눈뭉치 던지기", strict: true } : { x: who[1] + 3, y: who[2] + 1, kind: "spot", strict: true }; farmHow = "이웃에게 눈뭉치를 던지자!"; } else farmHow = "눈싸움할 이웃이 곁에 없다"; }
  }
  if (S.pos && (cur.id === "nakyeop" || cur.id === "danpung")) {   // 단풍: 소나무 아닌 나무가 모인 곳으로
    const fall = S.wx && S.wx.season === "가을", leafy = (r) => r.kind === "tree" && Math.floor(hash(r.id, 3) * 4) !== 3;
    if (!fall) { const h = homeStruct(); craftName = null; GUIDE.target = h ? { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true } : null; farmHow = "단풍은 가을에 든다. 철을 기다리자"; }
    else if (cur.id === "nakyeop" && !bagFull(me)) { let best = null, bd = 400; for (const [, rs] of S.buckets) for (const r of rs) { if (!leafy(r) || r.amt < 1) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
      if (best) { craftName = null; GUIDE.target = { x: best.x, y: best.y, kind: "tree", id: best.id }; farmHow = "물든 나무 밑에서 가지를 주우며 낙엽을 긁어모으자"; } }
    else if (cur.id === "danpung") { const R = (S.balance || {})["danpung.r"] ?? 12, need = (S.balance || {})["danpung.trees"] ?? 3, trees = []; for (const [, rs] of S.buckets) for (const r of rs) if (leafy(r) && dist(r.x, r.y, S.pos.x, S.pos.y) < 200) trees.push(r);
      let best = null, bd = 1e9; for (const r of trees) { const n = trees.filter((q) => dist(q.x, q.y, r.x, r.y) < R - 2).length; if (n < need) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
      craftName = null; if (best) { GUIDE.target = { x: best.x + 2, y: best.y + 1.5, kind: "spot", want: "단풍 구경", strict: true }; farmHow = "붉게 물든 숲 곁에서 단풍을 구경하자"; } else farmHow = "물든 나무가 모인 숲을 찾자"; }
  }
  if (S.pos && (cur.id === "jjwatch" || cur.id === "jjcatch")) {   // 고추잠자리: 가을 낮 떼 곁으로
    craftName = null; let jw = null, bd = 1e9; for (const q of (S.jj || [])) { const d = dist(q[1], q[2], S.pos.x, S.pos.y); if (d < bd) { bd = d; jw = q; } }
    if (!(S.wx && S.wx.season === "가을")) { const h = homeStruct(); GUIDE.target = h ? { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true } : null; farmHow = "고추잠자리는 가을에 난다. 철을 기다리자"; }
    else if (cur.id === "jjcatch" && !me.inv["매미채"]) craftName = "매미채";
    else if (jw) { GUIDE.target = { x: jw[1] + 0.8, y: jw[2] + 0.5, kind: "spot", want: cur.id === "jjcatch" ? "잠자리 잡기" : "날씨 읽기", strict: true }; farmHow = cur.id === "jjcatch" ? "잠자리 떼 곁에서 매미채를 휘두르자" : "잠자리가 높이 나는지 낮게 나는지 살펴보자"; }
    else { const h = homeStruct(); GUIDE.target = h ? { x: h[2] + 9, y: h[3] + 6, kind: "spot", strict: true } : null; farmHow = "지붕 밑을 나와 풀밭으로 가면 잠자리가 모인다"; }
  }
  if (S.pos && cur.id === "geolgyo") {   // 걸교: 칠석 밤 마당에서 바늘 들고 빈다
    craftName = null; const dk = m.dark || 0, cloudy = S.wx && ["rain", "storm", "cloudy"].includes(S.wx.w);
    if (!me.inv["뼈바늘"]) { craftName = "뼈바늘"; farmHow = "뼈바늘을 먼저 만들자"; }
    else if (dk < 0.6) { const f = nearFire(60, true), h = homeStruct(); GUIDE.target = f ? { x: f[1] + 1.2, y: f[2] + 1.0, kind: "spot", strict: true } : h ? { x: h[2], y: h[3] + ((recipes[h[1]].home || {}).radius || 3) + 1.5, kind: "spot", strict: true } : null; farmHow = "오늘은 칠석. 밤이 되면 마당에서 직녀성에 빌자"; }
    else if (cloudy) farmHow = "구름이 별을 가렸다. 걷히길 기다리자 (눈물비)";
    else if (me.safe === "shelter") { const h = homeStruct(), f = nearFire(30, true); GUIDE.target = f ? { x: f[1] + 1.2, y: f[2] + 1.0, kind: "spot", strict: true } : h ? { x: h[2], y: h[3] + ((recipes[h[1]].home || {}).radius || 3) + 1.5, kind: "spot", strict: true } : null; farmHow = "지붕 밑에선 별이 안 보인다. 마당으로 나가자"; }
    else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "걸교" }; farmHow = "오작교 건너 직녀성에 바느질 솜씨를 빌자"; }
  }
  if (S.pos && cur.id === "dalwish") {   // 달맞이: 보름 밤이면 집 앞 마당(불 곁)으로 나가서 빈다
    craftName = null; const dk = m.dark || 0, cloudy = S.wx && ["rain", "storm", "cloudy"].includes(S.wx.w), n = (S.balance || {})["moon.cycle"] ?? 8, left = ((Math.floor(n / 2) - (m.dayNo % n)) + n) % n;
    if (!(S.wx && S.wx.full)) farmHow = `보름까지 ${left}일. 그동안 하던 일을 하자`;
    else if (dk < 0.6) farmHow = "오늘이 보름이다. 달이 뜨면 집 앞에서 빌자";
    else if (cloudy) farmHow = "구름이 달을 가렸다. 걷히길 기다리자";
    else if (me.safe === "shelter") { const h = homeStruct(), f = nearFire(30, true); GUIDE.target = f ? { x: f[1] + 1.2, y: f[2] + 1.0, kind: "spot", strict: true } : h ? { x: h[2], y: h[3] + ((recipes[h[1]].home || {}).radius || 3) + 1.5, kind: "spot", strict: true } : null; farmHow = "지붕 밑에선 달이 안 보인다. 마당으로 나가자"; }
    else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "소원" }; farmHow = "둥근 보름달에 소원을 빌자"; }
  }
  if (S.pos && cur.id === "daramwatch") { craftName = null; const a = nearestRes("acorn", 0, 400); if (a) { const R = ((S.balance || {})["daram.reach"] ?? 5) - 1.5; GUIDE.target = dist(a.x, a.y, S.pos.x, S.pos.y) > R ? { x: a.x + 1.2, y: a.y + 0.8, kind: "spot", strict: true } : { x: S.pos.x, y: S.pos.y, kind: "spot", want: "다람쥐" }; farmHow = me.daramRest > 0 ? "다람쥐가 경계한다. 조금 기다렸다 다시 보자" : "참나무 밑에서 다람쥐를 지켜보자"; } else farmHow = "참나무(도토리 자리)를 찾자"; }
  if (S.pos && cur.id === "daramdig") { craftName = null; const cs = (me.daramCaches || []).slice().sort((a, b) => dist(a[0], a[1], S.pos.x, S.pos.y) - dist(b[0], b[1], S.pos.x, S.pos.y)); if (cs.length) { const c = cs[0]; GUIDE.target = dist(c[0], c[1], S.pos.x, S.pos.y) > 1.8 ? { x: c[0], y: c[1] + 0.5, kind: "spot", strict: true } : { x: S.pos.x, y: S.pos.y, kind: "spot", want: "도토리 파기" }; farmHow = "봐 둔 다람쥐 굴을 파자"; } }
  if (S.pos && cur.id === "namuldig" && !bagFull(me)) { const r = nearestRes("grass", 1, 300); if (r) { craftName = null; GUIDE.target = r; farmHow = "풀숲에서 풀을 뜯으며 봄나물을 찾자"; } }
  if (S.pos && cur.id === "namuleat") { craftName = null; if (me.inv["나물"] || me.inv["나물무침"]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "나물 먹기" }; farmHow = "나물을 먹자 (행동 단추)"; } else if (!bagFull(me)) { const r = nearestRes("grass", 1, 300); if (r) { GUIDE.target = r; farmHow = "먹을 나물을 더 캐자"; } } }
  if (S.pos && cur.id === "jangmadry") {   // 장마 채비: 숯·재가 있으면 내 창고로, 없으면 타는 불 곁에서 재를 긁는다
    craftName = null; const ash = (S.balance || {})["jangma.ash"] ?? 2, st = myStructs().filter((x) => x[1] === "창고").sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0];
    if (!st) farmHow = "곡식을 둘 창고부터 짓자";
    else if (me.inv["숯"] || (me.inv["재"] || 0) + ((st[5] || {})["재"] || 0) >= ash) { GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "눅눅함" }; farmHow = "창고에 숯·재를 넣자"; }
    else { const f = nearFire(300, true); if (me.ashNear > 0) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "재 긁어" }; farmHow = "재를 긁어 담자"; } else if (f) { GUIDE.target = { x: f[1] + 1.0, y: f[2] + 0.8, kind: "spot", strict: true }; farmHow = "불이 타는 동안 재가 쌓인다. 곁에서 기다리자"; } else farmHow = "불을 피우면 재가 쌓인다"; }
  }
  if (S.pos && cur.id === "jebimend") {   // 제비 새끼: 떨어져 있으면 끈 들고 곁으로, 아니면 하던 일
    const c = (S.jb || []).map((q) => [q, dist(q[1], q[2], S.pos.x, S.pos.y)]).sort((a, b) => a[1] - b[1])[0];
    if (c && !me.inv["끈"]) { craftName = "끈"; farmHow = "제비 새끼 다리를 묶을 끈부터 꼬자"; }
    else if (c) { craftName = null; GUIDE.target = c[1] > 2 ? { x: c[0][1], y: c[0][2] + 0.6, kind: "spot", strict: true } : { x: c[0][1], y: c[0][2], kind: "spot", want: "제비 새끼" }; farmHow = "다친 제비 새끼에게 가자"; }
    else { craftName = null; farmHow = "봄·여름 처마 밑 제비 둥지를 지켜보자. 그동안 하던 일을 하자"; }
  }
  if (S.pos && (cur.id === "bakplant" || cur.id === "baktake")) { const h = homeStruct(), fd = h ? h[5] || {} : {}; craftName = null;
    if (h && ((cur.id === "bakplant" && me.inv["박씨"]) || (cur.id === "baktake" && fd["박"]))) { GUIDE.target = { x: h[2], y: h[3], kind: "struct", want: cur.id === "bakplant" ? "박씨 심기" : "박 따기" }; farmHow = cur.id === "bakplant" ? "집 곁에 박씨를 심자" : "지붕의 박을 따자"; }
    else farmHow = cur.id === "bakplant" ? "제비가 박씨를 물어 오길 기다리자" : "박이 여물길 기다리자. 그동안 하던 일을 하자"; }
  if (S.pos && cur.id === "kkachifeed") {   // 까치밥: 감·열매부터, 있으면 가까운 나무로
    craftName = null;
    if (!me.inv["감"] && (me.inv["열매"] || 0) < 2) { const r = nearestRes("bush", 1, 300); if (r) { GUIDE.target = r; farmHow = "까치밥으로 남길 열매를 따자"; } }
    else { const t = nearestRes("tree", 0, 200); if (t) { GUIDE.target = { x: t.x + 1.2, y: t.y + 0.8, kind: "spot", want: "까치밥" }; farmHow = "나무 가지 끝에 까치밥을 남기자"; } }
  }
  if (S.pos && cur.id === "kkachisave" && (me.kkachi || 0) <= 0 && (me.inv["감"] || (me.inv["열매"] || 0) >= 2)) { const t = nearestRes("tree", 0, 200); if (t) { craftName = null; GUIDE.target = { x: t.x + 1.2, y: t.y + 0.8, kind: "spot", want: "까치밥" }; farmHow = "까치가 떠났다. 다시 까치밥을 남기자"; } }
  if (S.pos && cur.id === "jingmake" && canCraft("징검다리")) { const sp = bridgeSpot(true); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.5) { GUIDE.target = sp; farmHow = "강폭이 좁은 여울로 가자"; } }
  if (S.pos && cur.id === "jingcross") {   // 징검다리: 이쪽 둑 → 건너편 둑
    const j = S.structs.filter((st) => st[1] === "징검다리").sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0];
    if (!j && S.structs.length) { GUIDE.done.delete("jingmake"); guideSave(); }   // 큰물에 쓸려 갔으면 다시 놓는다
    if (j) {
      craftName = null; const rx = riverX(j[3]), hw = riverW(j[3]) / 2;
      if (GUIDE.jingFrom == null) GUIDE.jingFrom = S.pos.x > rx ? 1 : -1;   // 처음 선 쪽 둑에서 건너편으로
      const atStart = Math.abs(S.pos.y - j[3]) < 2 && (S.pos.x - rx) * GUIDE.jingFrom > hw + 1, onStones = Math.abs(S.pos.y - j[3]) < 2 && Math.abs(S.pos.x - rx) <= hw + 1;
      if (atStart || onStones || GUIDE.jingGo) { GUIDE.jingGo = true; GUIDE.target = { x: rx - GUIDE.jingFrom * (hw + 3), y: j[3], kind: "spot", strict: true }; farmHow = "돌을 디디며 건너편 둑으로 건너자"; }
      else { GUIDE.target = { x: rx + GUIDE.jingFrom * (hw + 3), y: j[3], kind: "spot", strict: true }; farmHow = "징검다리 이쪽 둑으로 가자"; }
    }
  }
  if (S.pos && cur.id === "bucketread" && me.inv["버킷리스트"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true, want: "버킷리스트 펼쳐" }; farmHow = "버킷리스트를 펼쳐 꿈을 적자"; }   // 440장
  if (S.pos && cur.id === "bucketone") { craftName = null; const left = (me.bucket || []).filter((b) => !b[1]).map((b) => b[0]); farmHow = left.length ? `남은 꿈: ${left.join(" · ")}. 그동안 하던 일을 하자` : "다 이뤘다!"; }
  if (S.pos && cur.id === "bdayblow") { craftName = null; if (me.bdayToday && me.inv["생일 케이크"]) { const h = homeStruct(); const q = curPeople().find((q) => dist(q[1], q[2], S.pos.x, S.pos.y) < 12); GUIDE.target = { x: q ? q[1] + 1 : S.pos.x, y: q ? q[2] : S.pos.y, kind: "spot", strict: true, want: "생일 케이크 먹기" }; farmHow = "오늘은 생일! 케이크를 먹으며 촛불을 불자 (곁에 누가 있으면 나눠 먹자)"; } else farmHow = `생일까지 ${me.bdayIn || "?"}일. 케이크는 아껴 두자. 그동안 하던 일을 하자`; }   // 438장
  if (S.pos && cur.id === "hwmopen") { const h = homeStruct(), need = (S.balance || {})["hwm.food"] ?? 3, have = foods.reduce((a, k) => a + (me.inv[k] || 0), 0); if (h && (have >= need || (me.hwm || []).length)) { craftName = null; GUIDE.target = { x: h[2], y: h[3], kind: "spot", strict: true, want: (me.hwm || []).length ? undefined : "집들이 열기" }; farmHow = (me.hwm || []).length ? "손님을 맞자. 잔치가 끝날 때까지 집에 있자" : "집으로 가서 집들이 상을 차리자"; } else if (h) { craftName = null; farmHow = "먹을 것 셋을 모아 집들이 상을 차리자"; } }   // 437장
  if (S.pos && cur.id === "dambuild" && canCraft("돌담")) { const sp = nearHomeSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.2) { craftName = null; GUIDE.target = sp; farmHow = "집 곁 빈자리로 가서 쌓자"; } }   // 618장
  if (S.pos && cur.id === "gootake") { craftName = null; const n = S.me.goo.nest; if (dist(n[0], n[1], S.pos.x, S.pos.y) <= 3.2) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "개리 알 꺼내기", strict: true }; farmHow = "둥지에서 알을 하나 꺼내자"; } else { GUIDE.target = { x: n[0], y: n[1], kind: "spot" }; farmHow = "강가 개리 둥지로 가자"; } }   // 617장
  if (S.pos && cur.id === "pchlook") { craftName = null; const t = S.me.pch.find((q) => q[3] & 1); if (dist(t[1], t[2], S.pos.x, S.pos.y) <= 3.0) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "복사꽃 구경", strict: true }; farmHow = "복사꽃을 올려다보자"; } else { GUIDE.target = { x: t[1], y: t[2] + 1.5, kind: "spot" }; farmHow = "복사꽃 핀 나무로 가자"; } }   // 615장
  if (S.pos && cur.id === "slkput") { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "소금 놓기", strict: true }; farmHow = "바깥 바위에 소금을 놓자"; }   // 614장
  if (S.pos && cur.id === "eolfind") { craftName = null; const e = S.me.eol; if (e[3] && e[6]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "얼음골", strict: true }; farmHow = "돌 틈 바람을 쐬며 쉬자"; } else { GUIDE.target = { x: e[0], y: e[1], kind: "spot" }; farmHow = "너덜 들머리 얼음골로 가자"; } }   // 613장
  if (S.pos && cur.id === "bcjpick" && me.bcj) { craftName = null; GUIDE.target = { x: me.bcj[0], y: me.bcj[1] + 1.5, kind: "spot", want: "버찌 따기" }; farmHow = "산벚나무에서 까만 버찌를 따자"; }   // 668장
  if (S.pos && cur.id === "omjtaste" && me.omj) { craftName = null; const has = (me.inv || {})["오미자"]; GUIDE.target = { x: me.omj[0], y: me.omj[1] + 1.5, kind: "spot", want: has ? "오미자 맛보기" : "오미자 따기" }; farmHow = has ? "오미자를 씹어 다섯 맛을 찾자" : "숲 가장자리 덩굴에서 오미자를 따자"; }   // 667장
  if (S.pos && cur.id === "mgwpick" && me.mgw) { craftName = null; GUIDE.target = { x: me.mgw[0], y: me.mgw[1] + 1.5, kind: "spot", want: "모과 줍기" }; farmHow = "모과나무 아래서 떨어진 모과를 줍자"; }   // 666장
  if (S.pos && cur.id === "ssopick" && me.sso) { craftName = null; GUIDE.target = { x: me.sso[0], y: me.sso[1] + 1.5, kind: "spot", want: "산수유 따기" }; farmHow = "늙은 산수유나무에서 빨간 열매를 따자"; }   // 665장
  if (S.pos && cur.id === "gnifeed" && me.gni) { craftName = null; GUIDE.target = { x: me.gni[2], y: me.gni[1], kind: "spot", want: "고니에게 모이 던지기" }; farmHow = "여울목 강가에서 고니에게 모이를 주자"; }   // 664장
  if (S.pos && cur.id === "ycicatch" && me.yci) { craftName = null; const c = me.yci; if (c[2] > 2.5) { GUIDE.target = { x: c[0], y: c[1], kind: "spot", sneakR: 14, strict: true }; farmHow = c[2] > 12 ? "찌르르 소리 나는 쪽으로 가자" : "살금살금 다가가자"; } else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true, want: c[4] ? "여치 잡기" : undefined }; farmHow = c[4] ? "지금! 두 손으로 덮자" : "숨죽이고 가만히..."; } }   // 663장
  if (S.pos && cur.id === "csdpull" && me.csd) { craftName = null; const c = me.csd; if (c[0] == null) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "소쿠리 덫 놓기" }; farmHow = "소쿠리를 받쳐 덫을 놓자"; } else if (c[3] !== 1) { const dx = S.pos.x - c[0], dy = S.pos.y - c[1], d = Math.hypot(dx, dy), k = 9 / Math.max(d, 0.01); GUIDE.target = { x: c[0] + (d > 0.5 ? dx * k : 9), y: c[1] + (d > 0.5 ? dy * k : 0), kind: "spot" }; farmHow = c[3] === 0 ? "덫에서 멀찍이 떨어져 숨자" : "끈이 닿게 덫 쪽으로"; } else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: c[2] >= 3 || c[4] < 15 ? "줄 당기기" : undefined }; farmHow = c[2] >= 3 ? "지금이다! 줄을 당기자" : "숨죽이고 참새가 많이 들기를 기다리자"; } }   // 662장
  if (S.pos && cur.id === "ckkpick" && me.ckk) { craftName = null; GUIDE.target = { x: me.ckk[0], y: me.ckk[1] + 1.5, kind: "spot", want: "칡꽃 따기" }; farmHow = "숲 가장자리에서 칡꽃을 따자"; }   // 661장
  if (S.pos && cur.id === "kmjpick" && me.kmj) { craftName = null; GUIDE.target = { x: me.kmj[0], y: me.kmj[1] + 1.5, kind: "spot", want: "까마중 따기" }; farmHow = "까맣게 익은 까마중을 따자"; }   // 660장
  if (S.pos && cur.id === "gubdig" && me.gub) { craftName = null; GUIDE.target = { x: me.gub[1], y: me.gub[2] + 1.5, kind: "spot", want: "두엄 헤집어 굼벵이 찾기" }; farmHow = "두엄 더미를 헤집어 굼벵이를 찾자"; }   // 659장
  if (S.pos && cur.id === "slgshoo" && me.slg) { craftName = null; GUIDE.target = { x: me.slg[1], y: me.slg[2] + 2, kind: "spot", want: "훠이! 솔개 쫓기" }; farmHow = "닭장으로 달려가 솔개를 쫓자"; }   // 658장
  if (S.pos && cur.id === "kwrmake" && me.kwr) { craftName = null; if (!(me.inv || {})["꽈리"]) { GUIDE.target = { x: me.kwr[0], y: me.kwr[1] + 1.5, kind: "spot", want: "꽈리 따기" }; farmHow = "마을 가 덤불에서 빨간 꽈리를 따자"; } else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: me.kwr[6] === 2 ? "꽈리 씨 빼기" : "꽈리 살살 주무르기" }; farmHow = me.kwr[6] === 2 ? "말랑해졌다! 씨를 빼자" : "꽈리를 살살 주무르자"; } }   // 657장
  if (S.pos && cur.id === "tgjcatch" && me.tgj) { craftName = null; GUIDE.target = { x: me.tgj[1], y: me.tgj[2] + 1.5, kind: "spot", want: "땅강아지 잡기" }; farmHow = "밭 두둑 들뜬 흙을 헤쳐 땅강아지를 잡자"; }   // 656장
  if (S.pos && cur.id === "hrswatch" && me.hrs) { craftName = null; if (me.hrs[1]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "하루살이 떼 바라보기" }; } else { const y = S.pos.y, side = S.pos.x > riverX(y) ? 1 : -1; GUIDE.target = { x: riverX(y) + side * (riverW(y) / 2 + 4), y, kind: "spot" }; } farmHow = "강가에서 하루살이 떼를 바라보자"; }   // 655장
  if (S.pos && cur.id === "sdupick" && me.sdu && me.sdu[0] != null) { craftName = null; GUIDE.target = { x: me.sdu[0], y: me.sdu[1] + 1.5, kind: "spot", want: "쇠뜨기 뜯기" }; farmHow = "강둑에서 쇠뜨기를 뜯자"; }   // 654장
  if (S.pos && cur.id === "mdbjump" && me.mdb) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "말뚝박기" }; farmHow = "이웃들 등에 훌쩍 올라타자"; }   // 653장
  if (S.pos && cur.id === "dgrdig" && me.dgr) { if (!me.dgr[4]) { craftName = "돌괭이"; } else { craftName = null; GUIDE.target = { x: me.dgr[0], y: me.dgr[1] + 2.5, kind: "spot", want: "둥굴레 캐기" }; farmHow = "돌괭이로 둥굴레 뿌리를 캐자"; } }   // 652장
  if (S.pos && cur.id === "ppbpull" && me.ppb) { craftName = null; GUIDE.target = { x: me.ppb[0], y: me.ppb[1] + 1.5, kind: "spot", want: "삐비 뽑기" }; farmHow = "띠밭에서 삐비를 뽑자"; }   // 651장
  if (S.pos && cur.id === "gjbhold" && me.gjb) { craftName = null; if (me.gjb[1] >= 0) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot" }; farmHow = "꼼짝 말고 기다리자"; } else if (me.gjb[0]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "손바닥에 모이 올리기" }; farmHow = "손바닥에 모이를 올려 내밀자"; } else { const tr = nearestRes("tree"); if (tr) { GUIDE.target = { x: tr.x, y: tr.y + 2, kind: "spot" }; farmHow = "나무 곁으로 가자"; } } }   // 650장
  if (S.pos && cur.id === "hmsbob" && me.hms) { craftName = null; GUIDE.target = { x: me.hms[2], y: me.hms[3], kind: "spot", want: "까딱 " + me.hms[4] + "번" }; farmHow = "할미새 꽁지 수를 세어 따라 까딱하자"; }   // 649장
  if (S.pos && cur.id === "ekgpick" && me.ekg) { craftName = null; GUIDE.target = { x: me.ekg[0], y: me.ekg[1] + 1.5, kind: "spot", want: "엉겅퀴 잎 따기" }; farmHow = "엉겅퀴 무리에서 잎을 따자"; }   // 648장
  if (S.pos && cur.id === "sgjtap" && me.sgj) { craftName = null; GUIDE.target = { x: me.sgj[2], y: me.sgj[3], kind: "spot", want: "소금쟁이 물 톡톡" }; farmHow = "고인 물가에서 물낯을 톡톡 치자"; }   // 647장
  if (S.pos && cur.id === "gtsfeed" && me.gts) { craftName = null; GUIDE.target = { x: me.gts[0], y: me.gts[1], kind: "spot", want: "굴뚝새 모이 주기" }; farmHow = "내 집 처마에 열매를 얹자"; }   // 646장
  if (S.pos && cur.id === "jlgpick" && me.jlg && me.jlg.length) { craftName = null; const c = me.jlg[0]; GUIDE.target = { x: c[0], y: c[1], kind: "spot", want: "질경이 뜯기" }; farmHow = "길가에 돋은 질경이로"; }   // 645장
  if (S.pos && cur.id === "sbslook" && me.sbs) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "샛별 보기", strict: true }; farmHow = "동쪽 하늘 샛별을 보자"; }   // 644장
  if (S.pos && cur.id === "gjcpick" && me.gjc) { craftName = null; GUIDE.target = { x: me.gjc[0], y: me.gjc[1], kind: "spot", want: "구절초 꺾기" }; farmHow = "하얗게 핀 구절초 무리로"; }   // 643장
  if (S.pos && cur.id === "tkclook" && me.tkc) { craftName = null; GUIDE.target = { x: me.tkc[0], y: me.tkc[1] + 1.2, kind: "spot", want: "때까치 꼬치 살피기" }; farmHow = "가시에 꿴 때까치 꼬치 높이를 보자"; }   // 642장
  if (S.pos && cur.id === "wngwatch" && me.wng) { craftName = null; const n = me.wng; GUIDE.target = { x: n[2], y: n[3], kind: "spot", want: "원앙 구경하기" }; farmHow = n[5] ? `${n[5]}와(과) 나란히 원앙 구경` : "강가 원앙 한 쌍 (길동무와 같이 오면 더 좋다)"; }   // 641장
  if (S.pos && cur.id === "akhcarve" && me.akh) { craftName = null; const a = me.akh, pic = a[3][a[3].length - 1]; GUIDE.target = { x: a[0], y: a[1], kind: "spot", want: `바위에 새기기: ${pic}` }; farmHow = `바위 벽에 ${pic}을(를) 새기자`; }   // 640장
  if (S.pos && cur.id === "cgrlisten" && me.cgr) { craftName = null; GUIDE.target = { x: me.cgr[0], y: me.cgr[1] + 1.2, kind: "spot", want: "청개구리 울음 듣기" }; farmHow = "개굴개굴 우는 잎사귀 곁으로"; }   // 639장
  if (S.pos && cur.id === "pgsplay" && me.pgs) { craftName = null; const o = me.pgs.find((x) => !x[2]); farmHow = "아는 이웃을 찾아가 풀각시 소꿉놀이를 하자"; if (o) { GUIDE.target = { x: o[3], y: o[4], kind: "spot", want: `풀각시 소꿉놀이: ${o[1]}` }; farmHow = `${o[1]}와(과) 풀각시 소꿉놀이`; } }   // 638장
  if (S.pos && cur.id === "jdrfind" && me.jdr) { craftName = null; const n = me.jdr; if (n[6] != null && n[2] === 2) { GUIDE.target = { x: n[6], y: n[7], kind: "spot", want: "종다리 둥지 살피기" }; farmHow = "흔들림이 멈춘 곳: 둥지를 살피자"; } else { const dd = Math.max(0.1, dist(n[0], n[1], S.pos.x, S.pos.y)), w = 20 / dd; GUIDE.target = { x: n[0] + (S.pos.x - n[0]) * w, y: n[1] + (S.pos.y - n[1]) * w, kind: "spot" }; farmHow = n[2] === 0 ? "하늘의 종다리를 보며 기다리자" : (n[2] === 1 ? "가만히! 흔들리는 풀끝을 지켜보자" : "다음에 내려앉을 때까지 멀찍이 기다리자"); } }   // 637장
  if (S.pos && cur.id === "nsgsneak" && me.nsg) { craftName = null; const n = me.nsg; GUIDE.target = { x: n[0] + n[2] * 3.2, y: n[1], kind: "spot" }; farmHow = dist(n[0], n[1], S.pos.x, S.pos.y) < 5 ? `숨죽이고 보자 (${Math.floor(n[4])}/${n[5]}초)` : "뛰지 말고 살금살금 강가 바위로"; }   // 636장
  if (S.pos && cur.id === "hdswait" && me.hds) { craftName = null; const h = me.hds; if (dist(h[0], h[1], S.pos.x, S.pos.y) > 5) { GUIDE.target = { x: h[0], y: h[1] + 3, kind: "spot" }; farmHow = "구멍 난 나무 곁으로 가자"; } else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot" }; farmHow = `꼼짝 말고 기다리자 (${Math.floor(h[2])}/${h[3]}초)`; } }   // 635장
  if (S.pos && cur.id === "nruleave" && me.nru) { craftName = null; const dx = S.pos.x - me.nru[0], dy = S.pos.y - me.nru[1], d = Math.hypot(dx, dy) || 1; GUIDE.target = { x: me.nru[0] + dx / d * 20, y: me.nru[1] + dy / d * 20, kind: "spot" }; farmHow = "만지지 말고 살금살금 물러나자"; }   // 634장
  if (S.pos && cur.id === "mkgcall" && me.mkg) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: me.mkg[1] > 0.35 ? `${me.mkg[0]}!` : "-", strict: true }; farmHow = `맹꽁이 박자: 지금은 "${me.mkg[0]}" (${me.mkg[2]}/${me.mkg[3]})`; }   // 633장
  if (S.pos && cur.id === "wskwatch" && me.wsk) { craftName = null; if (me.wsk[1] || me.wsk[2]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: me.wsk[1] ? "붉은 달 올려다보기 (월식)" : "불빛에 그림자로 월식 보여 주기", strict: true }; farmHow = "붉은 달을 올려다보자"; } }   // 631장
  if (S.pos && cur.id === "agwtease" && me.agw) { const t = me.agw.filter((q) => q[3] === 0).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0]; if (t) { craftName = null; if (dist(t[1], t[2], S.pos.x, S.pos.y) <= ((S.balance || {})["agw.r"] ?? 2.5) - 0.2) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "개미귀신 놀리기 (풀줄기)", strict: true }; farmHow = "풀줄기로 구멍 바닥을 살살"; } else { GUIDE.target = { x: t[1], y: t[2] + 1, kind: "spot" }; farmHow = "처마 밑 깔때기 구멍으로 가자"; } } }   // 630장
  if (S.pos && cur.id === "dbnpick" && me.dbn) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: me.dbn[0] > me.dbn[1] ? "도깨비바늘 떼기" : (me.dbn[2] ? "등에 붙은 도깨비바늘 떼 달라기" : "도깨비바늘 떼기"), strict: true }; farmHow = "옷에 붙은 도깨비바늘을 떼자"; }   // 629장
  if (S.pos && cur.id === "hlmlook" && me.hlm) { craftName = null; if (me.hlm[3] && me.hlm[4]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: me.hlm[2] ? "할미꽃 흰 씨앗 보기" : "할미꽃 들여다보기", strict: true }; farmHow = "고개 숙인 할미꽃을 들여다보자"; } else if (!me.hlm[3]) { GUIDE.target = { x: me.hlm[0], y: me.hlm[1] + 2, kind: "spot" }; farmHow = "볕 드는 풀밭 할미꽃으로 가자"; } }   // 628장
  if (S.pos && cur.id === "eurpick" && me.eur) { const t = me.eur.filter((q) => !q[3]).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0]; if (t) { craftName = null; if (dist(t[1], t[2], S.pos.x, S.pos.y) <= 3.4) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "으름 따기", strict: true }; farmHow = "벌어진 으름을 따자"; } else { GUIDE.target = { x: t[1], y: t[2] + 1.6, kind: "spot" }; farmHow = "보랏빛 열매가 달린 덩굴로 가자"; } } }   // 627장
  if (S.pos && cur.id === "bjegrab") { craftName = null; if (me.bje) { GUIDE.target = me.bje[2] ? { x: S.pos.x, y: S.pos.y, kind: "spot", want: "장어 잡기", strict: true } : { x: me.bje[0], y: me.bje[1], kind: "spot" }; farmHow = "꿈틀대는 장어를 움켜쥐자"; } else { const pd = myStructs().find((st) => (st[1] === "둠벙" || st[1] === "연못") && (st[5] || {})["장어"]); if (pd) { GUIDE.target = dist(pd[2], pd[3], S.pos.x, S.pos.y) <= 4.2 ? { x: S.pos.x, y: S.pos.y, kind: "spot", want: "건지기 (장어", strict: true } : { x: pd[2] + 2, y: pd[3] + 1, kind: "spot" }; farmHow = "둠벙에 든 장어를 건지자"; } } }   // 626장
  if (S.pos && cur.id === "gmtpick" && me.gmt) { const t = me.gmt.filter((q) => !q[3]).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0]; if (t) { craftName = null; if (dist(t[1], t[2], S.pos.x, S.pos.y) <= 3.4) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: me.gmtSoft ? "홍시 따기" : "감 따기", strict: true }; farmHow = "까치밥 하나는 남기고 따자"; } else { GUIDE.target = { x: t[1], y: t[2] + 1.6, kind: "spot" }; farmHow = "주황 감이 달린 감나무로 가자"; } } }   // 625장
  if (S.pos && cur.id === "dbgbuild" && canCraft("둠벙")) { const sp = nearHomeSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.2) { craftName = null; GUIDE.target = sp; farmHow = "밭 곁 빈자리로 가서 파자"; } }   // 624장
  if (S.pos && cur.id === "eunfish" && me.eun) { const e = me.eun; craftName = null; if (e[2]) { if (e[3]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: e[4] ? "놀림낚시" : "은어 잡기", strict: true }; farmHow = e[4] ? "씨은어를 여울에 풀자" : "돌 틈에 몰린 은어를 두 손으로 잡자"; } } else { GUIDE.target = { x: e[0], y: e[1], kind: "spot" }; farmHow = "마을 위쪽 자갈 여울로 가자"; } }   // 623장
  if (S.pos && cur.id === "maelook" && me.mae) { const m = me.mae; craftName = null; if (m[4]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "매화 구경", strict: true }; farmHow = "매화를 올려다보자"; } else { GUIDE.target = { x: m[1], y: m[2] + 2.5, kind: "spot" }; farmHow = "늙은 매화나무를 찾아가자"; } }   // 622장
  if (S.pos && cur.id === "drppick" && me.drp) { const t = me.drp.filter((q) => !q[3]).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0]; if (t) { craftName = null; if (dist(t[1], t[2], S.pos.x, S.pos.y) <= 3.4) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "두릅 따기", strict: true }; farmHow = "가시 조심하며 첫순을 따자"; } else { GUIDE.target = { x: t[1], y: t[2] + 1.4, kind: "spot" }; farmHow = "순이 솟은 두릅나무로 가자"; } } }   // 621장
  if (S.pos && cur.id === "mnrcut" && me.mnr) { const k = me.mnr; craftName = null; GUIDE.target = k[2] ? { x: S.pos.x, y: S.pos.y, kind: "spot", want: "미나리 베기", strict: true } : { x: k[0] + (k[0] < S.pos.x ? 2.5 : -2.5), y: k[1], kind: "spot" }; farmHow = k[2] ? "바짓가랑이를 걷고 미나리를 베자" : "강가 미나리꽝으로 가자"; }   // 620장
  if (S.pos && cur.id === "knmstart") { const k = me.knm, w = !k ? "시루에 콩나물 앉히기" : k[5] ? "콩나물 거두기" : k[6] ? "콩나물 물 주기" : null; if (w) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: w, strict: true }; farmHow = k ? "시루 보자기를 들추자" : "시루에 콩을 앉히자"; } }   // 619장
  if (S.pos && cur.id === "chgplay") { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "칠교 놀이", strict: true }; farmHow = "칠교 조각으로 그림을 맞추자"; }   // 612장
  if (S.pos && cur.id === "nabsee") { craftName = null; const n = S.me.nab.near; GUIDE.target = { x: n[0], y: n[1], kind: "spot" }; farmHow = "봄 풀밭에 나가 첫 나비를 보자"; }   // 611장
  if (S.pos && cur.id === "dewgather") { craftName = null; const d = S.me.dew; if (d[1]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "이슬 모으기", strict: true }; farmHow = "풀잎 이슬을 토기에 털자"; } else { GUIDE.target = { x: d[4], y: d[5], kind: "spot" }; farmHow = "이슬 맺힌 풀밭으로 가자"; } }   // 610장
  if (S.pos && cur.id === "jatknock") { craftName = null; const t = S.me.jat[0]; if (dist(t[1], t[2], S.pos.x, S.pos.y) <= 3.0) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "잣송이 털기", strict: true }; farmHow = "장대로 우듬지를 털자"; } else { GUIDE.target = { x: t[1], y: t[2] + 1.5, kind: "spot" }; farmHow = "잣송이 달린 잣나무로 가자"; } }   // 609장
  if (S.pos && cur.id === "ngrwait") { craftName = null; const n = S.me.ngr; if (n[2] === 0) { GUIDE.target = { x: n[0], y: n[1], kind: "spot" }; farmHow = "살금살금 너구리에게 다가가자"; } else if (n[3] <= 0) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "너구리: 가만히 기다리기", strict: true }; farmHow = "죽은 척한다! 꼼짝 말고 기다리자"; } else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot" }; farmHow = "숨죽이고 기다린다..."; } }   // 608장
  if (S.pos && cur.id === "dmbhang") { craftName = null; const st = myStructs().find((q) => q[1] === "벌통" && (q[5] || {})["벌"] && !(q[5] || {})["매달림"]); if (st) { GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "벌통 매달기" }; farmHow = "밧줄로 벌통을 나뭇가지에 높이 매달자"; } }   // 607장
  if (S.pos && cur.id === "kkofind") { craftName = null; const k = S.me.kko; if (k[1] >= 2) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "꾀꼬리 찾기", strict: true }; farmHow = "바로 머리 위다. 잎 사이를 올려다보자"; } else { const v = { "동": [1, 0], "남동": [0.7, 0.7], "남": [0, 1], "남서": [-0.7, 0.7], "서": [-1, 0], "북서": [-0.7, -0.7], "북": [0, -1], "북동": [0.7, -0.7] }[k[0]] || [0, 0], step = k[1] ? 5 : 14; GUIDE.target = { x: S.pos.x + v[0] * step, y: S.pos.y + v[1] * step, kind: "spot" }; farmHow = `꾀꼴 꾀꼴... ${k[0]}쪽에서 들린다. 소리를 따라가자`; } }   // 606장
  if (S.pos && cur.id === "sygwatch") { craftName = null; const g = S.me.syg; if (g[3] && dist(g[0], g[1], S.pos.x, S.pos.y) > 14) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "산양 지켜보기", strict: true }; farmHow = "숨죽이고 바위턱의 산양을 지켜보자"; } else { GUIDE.target = { x: g[0] - 18, y: g[1] + 4, kind: "spot" }; farmHow = "산양이 놀라지 않게 멀찍이 서자"; } }   // 605장
  if (S.pos && cur.id === "herwatch") { craftName = null; const h = S.me.her; if (h[4]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "왜가리 구경", strict: true }; farmHow = "우듬지의 왜가리 둥지를 올려다보자"; } else { const ts = h[6] && h[6].length ? h[6] : [[h[0], h[1]]], cx = ts.reduce((a, t) => a + t[0], 0) / ts.length, cy = ts.reduce((a, t) => a + t[1], 0) / ts.length; GUIDE.target = { x: cx, y: cy + 9, kind: "spot" }; farmHow = "왜가리 숲으로 가자"; } }   // 604장
  if (S.pos && cur.id === "batwatch") { craftName = null; const c = S.me.bat[0].filter((q) => q[2]).sort((a, b) => dist(a[0], a[1], S.pos.x, S.pos.y) - dist(b[0], b[1], S.pos.x, S.pos.y))[0]; if (c[3]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "박쥐 구경", strict: true }; farmHow = "노을 진 하늘을 올려다보자"; } else { GUIDE.target = { x: c[0], y: c[1] + 8, kind: "spot" }; farmHow = "박쥐 굴 쪽으로 가자"; } }   // 603장
  if (S.pos && cur.id === "drnlook") { craftName = null; const d = S.me.drn; if (d[4]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "웅덩이 들여다보기", strict: true }; farmHow = "돌을 살그머니 들춰 도롱뇽 알을 찾자"; } else { GUIDE.target = { x: d[0] - 1.5, y: d[1] + 1.5, kind: "spot" }; farmHow = "샘물 웅덩이로 가자"; } }   // 602장
  if (S.pos && cur.id === "sskread") { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "쪽지 읽기", strict: true }; farmHow = "이웃이 남긴 쪽지를 읽자"; }   // 601장
  if (S.pos && cur.id === "seoteach") { craftName = null; const c = S.me.seo.can[0], pp = c && curPeople().find((q) => q[0] === c[0]); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "글 가르치기" }; farmHow = `${c[1]}에게 한글을 가르쳐 주자`; } }   // 600장
  if (S.pos && cur.id === "ntrclimb") { craftName = null; const big = (S.balance || {})["ntr.big"] ?? 3; let best = null, bd = 200; for (const [, rs] of S.buckets) for (const r of rs) { if (r.kind !== "tree" || r.amt < big || isPineTree(r) || waspActive(r)) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } } if (best) { GUIDE.target = { x: best.x, y: best.y, kind: "tree", id: best.id, want: "나무 타기" }; farmHow = "가지 많은 큰 나무에 올라 보자"; } else farmHow = "가지 많은 큰 나무를 찾자"; }   // 599장
  if (S.pos && cur.id === "rimlook") { craftName = null; if (S.me.rim[1]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "상고대 구경", strict: true }; farmHow = "얼음꽃 핀 가지를 올려다보자"; } else { let best = null, bd = 300; for (const [, rs] of S.buckets) for (const r of rs) { if (r.kind !== "tree" || waspActive(r)) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } } if (best) { GUIDE.target = { x: best.x + 2, y: best.y + 1, kind: "spot" }; farmHow = "얼음꽃 핀 나무 곁으로 가자"; } } }   // 598장
  if (S.pos && cur.id === "gjjlift") { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "돌 들추기 (가재)", strict: true }; farmHow = "얕은 물 돌을 살그머니 들춰 가재를 찾자"; }   // 597장
  if (S.pos && cur.id === "schtake") { craftName = null; const b = S.me.sch; if (b[4]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "석청 따기", strict: true }; farmHow = "밧줄을 걸고 벼랑에 매달려 석청을 따자"; } else { GUIDE.target = { x: b[0], y: b[1], kind: "spot" }; farmHow = "석청 벌집이 매달린 벼랑 끝으로 가자"; } }   // 596장
  if (S.pos && cur.id === "bchpeel") { craftName = null; const b = S.me.bch; if (b[4]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "자작나무 껍질 벗기기", strict: true }; farmHow = "하얀 줄기에서 껍질을 살살 벗기자"; } else { GUIDE.target = { x: b[0], y: b[1], kind: "spot" }; farmHow = "자작나무 숲으로 가자"; } }   // 595장
  if (S.pos && cur.id === "sgipeel") { craftName = null; const done = new Set(S.me.sgi.slice(1)); let best = null, bd = 400; for (const [, rs] of S.buckets) for (const r of rs) { if (!isPineTree(r) || r.amt < 1 || done.has(r.id) || waspActive(r)) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } } if (best) { GUIDE.target = { x: best.x, y: best.y, kind: "tree", id: best.id, want: "송기 벗기기" }; farmHow = "소나무 겉껍질을 벗겨 송기를 얻자"; } else farmHow = "가까이에 소나무가 없다. 더 둘러보자"; }   // 594장
  if (S.pos && cur.id === "eokwalk") { craftName = null; const e = S.me.eok; if (e[4]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "억새밭 거닐기", strict: true }; farmHow = "은빛 억새 사이를 거닐자"; } else { GUIDE.target = { x: e[0], y: e[1], kind: "spot" }; farmHow = "언덕 억새밭으로 가자"; } }   // 593장
  if (S.pos && cur.id === "ksfwatch") { craftName = null; const k = S.me.ksf; if (k[3]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "물총새 지켜보기", strict: true }; farmHow = "숨죽이고 물총새를 지켜보자"; } else { const ty = k[1] + (S.pos.y >= k[1] ? 7 : -7); GUIDE.target = { x: riverX(ty) + k[2] * (riverW(ty) / 2 + 2), y: ty, kind: "spot" }; farmHow = "물총새가 놀라지 않게 몇 걸음 떨어진 둑으로 가자"; } }   // 592장
  if (S.pos && cur.id === "osrsmoke") { craftName = null; const o = S.me.osr; if (o.out != null) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "오소리 잡기", strict: true }; farmHow = "뛰쳐나온 오소리를 잡자!"; } else if (o.near != null && o.can) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "굴에 연기 피우기", strict: true }; farmHow = "굴 어귀에 마른풀을 쌓고 연기를 피우자"; } else { const d = o.dens.find((q) => q[2] && q[3] !== o.near) || o.dens[0]; GUIDE.target = { x: d[0], y: d[1], kind: "spot" }; farmHow = "오소리 굴 어귀로 가자"; } }   // 591장
  if (S.pos && cur.id === "brncare") { craftName = null; const b = S.me.brn; if (b[2]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "덴 데 꿀 바르기", strict: true }; farmHow = "덴 자리에 꿀을 바르자"; } else if (b[1]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "덴 데 찬물에 식히기", strict: true }; farmHow = "덴 데를 찬물에 담그자"; } else { const rx = riverX(S.pos.y), side = S.pos.x > rx ? 1 : -1; GUIDE.target = { x: rx + side * (riverW(S.pos.y) / 2 + 1), y: S.pos.y, kind: "spot" }; farmHow = "덴 데를 식히러 강가로 가자"; } }   // 590장
  if (S.pos && cur.id === "hmndo") { craftName = null; const h = S.me.hmn.who.find((x) => x[2] >= 50 && !x[3]) || S.me.hmn.who[0]; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: `흉내 내기: ${h[1]}`, strict: true }; farmHow = `곁에 없는 ${h[1]} 흉내를 내 보자 (닮음 ${h[2]}%)`; }   // 589장
  if (S.pos && cur.id === "plmread") { craftName = null; const m = S.me.plm; GUIDE.target = { x: m[2], y: m[3], kind: "person", want: "손금 봐 주기" }; farmHow = `${m[1]}의 손금을 봐 주자`; }   // 588장
  if (S.pos && cur.id === "mchtake") { craftName = null; const m = S.me.mch; GUIDE.target = { x: m[0] + 0.8, y: m[1], kind: "spot", want: "메추라기 둥지: " + (m[3] ? "둘은 두고 줍기" : "다 줍기") }; farmHow = m[3] ? "알 둘은 어미 몫으로 남기고 줍자" : "메추리알을 줍자"; }   // 587장
  if (S.pos && cur.id === "druhide") { craftName = null; const d = S.me.dru, hx = d[0] + 22, hy = d[1]; if (d[4] >= 0) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true }; farmHow = `꼼짝 말고 기다리자 (${Math.round(d[4] * 100)}%)`; } else { GUIDE.target = { x: hx, y: hy, kind: "spot", want: "엎드려 두루미 기다리기" }; farmHow = d[3] ? "풀숲에 납작 엎드려 기다리자" : "두루미가 놀라지 않게 조금 떨어진 풀숲으로 가자"; } }   // 586장
  if (S.pos && cur.id === "sdgfollow") { craftName = null; const s = S.me.sdg; if (s[4]) { GUIDE.target = { x: s[2] + 0.8, y: s[3], kind: "spot", want: "쇠똥구리 굴 파 보기" }; farmHow = "쇠똥구리 굴을 살살 파 보자"; } else { GUIDE.target = { x: s[0] + 1.5, y: s[1], kind: "spot", strict: true }; farmHow = "쇠똥구리를 졸졸 따라가자"; } }   // 585장
  if (S.pos && cur.id === "onbcross") { craftName = null; const o = S.me.onb, west = Math.abs(S.pos.x - o[0]) <= Math.abs(S.pos.x - o[1]); GUIDE.target = { x: west ? o[0] - 1 : o[1] + 1, y: o[2], kind: "spot", want: "외나무다리 건너기" }; farmHow = o[3] ? `두 팔 벌리고 건너 보자 (${o[4]}%)` : "폭포 아래 외나무다리로 가자"; }   // 584장
  if (S.pos && cur.id === "bjrlook") { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "별자리 찾기", strict: true }; farmHow = "고개를 들어 밤하늘의 별자리를 찾아보자"; }   // 583장
  if (S.pos && cur.id === "ybwatch") { craftName = null; const y = S.me.yb; GUIDE.target = { x: y[0] + 2, y: y[1] + 2, kind: "spot", want: "여우 시집가는 것 구경하기" }; farmHow = y[3] ? "숨죽이고 여우 행렬을 구경하자" : "여우 행렬 쪽으로 살금살금 가자"; }   // 582장
  if (S.pos && cur.id === "cldlook") { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "구름 구경", strict: true }; farmHow = S.me.cld[2] ? "이웃과 나란히 누워 구름을 보자" : "풀밭에 누워 구름을 올려다보자"; }   // 581장
  if (S.pos && cur.id === "hdbpush") { craftName = null; const h = S.me.hdb; GUIDE.target = { x: h[0] + 2, y: h[1] + 1, kind: "spot", want: "흔들바위 밀기" }; farmHow = h[2] ? "흔들바위를 끄응 밀어 보자" : "너럭바위 위 흔들바위로 가자"; }   // 580장
  if (S.pos && cur.id === "mrscross") { craftName = null; const m = S.me.mrs, side = S.pos.x > m[0] ? 1 : -1, hw = riverW(m[1]) / 2; GUIDE.target = { x: m[0] + side * (hw + 2), y: m[1], kind: "spot", want: "모래섬 건너가기" }; farmHow = m[5] ? "물을 헤치고 모래섬에 건너가 보자" : "강 한가운데 모래섬 맞은편 강둑으로 가자"; }   // 579장
  if (S.pos && cur.id === "cmtwatch") { craftName = null; const c = S.me.cmt; if (c.calm && c.calm[4]) { GUIDE.target = { x: c.calm[2], y: c.calm[3], kind: "spot", want: "살별 다독이기" }; farmHow = `${c.calm[1]}이(가) 살별을 보고 떤다. 다독여 주자`; } else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "살별 올려다보기", strict: true }; farmHow = "꼬리 긴 살별을 올려다보자"; } }   // 578장
  if (S.pos && cur.id === "hwsdig") { craftName = null; const h = S.me.hws; if (h.show && h.show[4]) { GUIDE.target = { x: h.show[2], y: h.show[3], kind: "spot", want: "화석 보여 주기" }; farmHow = `${h.show[1]}에게 화석을 보여 주자`; } else if (h.dig) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "화석 캐기", strict: true }; farmHow = `바위를 쪼개 화석을 찾자 (오늘 ${h.left}번)`; } else { const sp = rockSpot("__fossil", 0); if (sp) { GUIDE.target = Object.assign({}, sp, { want: "화석 캐기" }); farmHow = "바위 언덕으로 가서 돌을 쪼개 보자"; } } }   // 577장
  if (S.pos && cur.id === "smrclimb") { craftName = null; const m = S.me.smr; GUIDE.target = { x: m[0] - 1, y: m[1], kind: "spot", want: "산마루에 오르기" }; farmHow = m[2] ? (m[3] ? "해가 뜬다! 산마루에 올라 해돋이를 보자" : "바윗길로 산마루에 올라 골짜기를 내려다보자") : "골짜기 동쪽 끝 바윗길로 가 보자"; }   // 576장
  if (S.pos && cur.id === "dsnrest") { craftName = null; const d = S.me.dsn, off = d[5] && d[6]; GUIDE.target = { x: d[0] + 2.5, y: d[1] + 2, kind: "spot", want: off ? "당산제" : "그늘에서 쉬기" }; farmHow = off ? "당산나무에 떡 하나 올리고 당산제를 지내자" : (d[4] ? "느티나무 그늘에서 땀을 식히자" : "마을 들머리 큰 느티나무로 가 보자"); }   // 575장
  if (S.pos && cur.id === "pftrain") { craftName = null; const f = S.me.pf; GUIDE.target = { x: f[0] + f[2] / 2 + 0.5, y: f[1] + 1, kind: "spot", want: f[3] ? "폭포 수련" : "폭포 뒤 굴" }; farmHow = f[3] ? "폭포 밑에서 찬 물줄기를 맞아 보자" : (f[4] ? "물줄기 뒤 굴로 들어가 보자" : "쏴아— 강 위쪽에서 폭포 소리가 난다. 가 보자"); }   // 574장
  if (S.pos && cur.id === "jkdlisten") { craftName = null; const t = S.me.jkd[0]; GUIDE.target = { x: t[2], y: t[3], kind: "spot", want: "잠꼬대 듣기" }; farmHow = `${t[1]}이(가) 불가에서 꾸벅꾸벅 존다. 곁에 가서 귀를 기울여 보자`; }   // 573장
  if (S.pos && cur.id === "nbdwish") { craftName = null; const n = S.me.nbd, t = n.today[0]; if (t) { GUIDE.target = { x: t[2], y: t[3], kind: "spot", want: "생일 축하" }; farmHow = `오늘은 ${t[1]} 생일이다. 곁에 가서 축하하자`; } else if (n.ask) { GUIDE.target = { x: n.ask[2], y: n.ask[3], kind: "spot", want: "생일 묻기" }; farmHow = `${n.ask[1]}에게 생일을 물어 두자`; } }   // 572장
  if (S.pos && cur.id === "kjgmark") { craftName = null; const k = S.me.kjg; GUIDE.target = { x: k[1], y: k[2], kind: "spot", want: "키 재기" }; farmHow = k[5] ? `${k[7]} 키를 재자 (지난번 ${k[6]}cm)` : `${k[7]}을(를) 집 기둥에 세워 키를 재자`; }   // 571장
  if (S.pos && cur.id === "cmwteach") { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "말 가르치기", strict: true }; farmHow = `${S.me.cmw[3]}에게 말을 가르치자`; }   // 570장
  if (S.pos && cur.id === "flewash") { craftName = null; const f = S.me.fle; if (f) { if (f[5] || f[4]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: f[5] ? "쑥으로" : "벼룩 털기", strict: true }; farmHow = f[5] ? `쑥으로 ${f[1]} 털을 문지르자` : `${f[1]}을(를) 강물에 씻기자`; } else { const ry = S.pos.y, side = S.pos.x < riverX(ry) ? -1 : 1; GUIDE.target = { x: riverX(ry) + side * (riverW(ry) / 2 + 1), y: ry, kind: "spot", want: "벼룩 털기", strict: true }; farmHow = f[6] ? `${f[1]}을(를) 데리고 오자` : `${f[1]}을(를) 데리고 강가로 가서 씻기자`; } } }   // 569장
  if (S.pos && cur.id === "bngplay") { craftName = null; const b = S.me.bng; if (b && b[1]) { const m = b[2][0]; GUIDE.target = m ? { x: m[2], y: m[3], kind: "spot", want: "방아깨비 놀이" } : { x: S.pos.x, y: S.pos.y, kind: "spot", want: "방아깨비 놀이", strict: true }; farmHow = m ? `${m[1]} 곁에서 방아깨비 뒷다리를 쥐고 들자` : "방아깨비 뒷다리를 쥐고 들어 보자"; } else if (b) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "방아깨비 잡기", strict: true }; farmHow = b[0] ? "풀숲에서 방아깨비를 살금살금 덮치자" : "놀라 숨었다. 잠깐 기다렸다 다시"; } }   // 568장
  if (S.pos && cur.id === "bucplant") { craftName = null; const b = (S.me.buc || []).find((q) => q[4] || q[5]); if (b) { GUIDE.target = { x: b[1], y: b[2], kind: "spot", want: b[4] ? "부추 베기" : "부추 뿌리 심기" }; farmHow = b[4] ? "다 자랐다. 부추를 베자" : b[5] ? "밭가에 부추 뿌리를 심자" : `부추가 자라는 중 (${b[6]}일 남음)`; } }   // 567장
  if (S.pos && cur.id === "jtusoothe") { craftName = null; const j = S.me.jtu, o = j && curPeople().find((q) => q[0] === j[0]); if (o && j[3]) { GUIDE.target = { x: o[1], y: o[2], kind: "person", pid: o[0], want: "달래기" }; farmHow = j[4] ? `${j[1]}에게 ${josa(j[4] + "을(를)")} 건네 달래자` : `${josa(j[1] + "을(를)")} 말로 달래 보자`; } else if (j) farmHow = `${josa(j[1] + "은(는)")} 오늘은 안 풀린다. 내일 다시`; }   // 566장
  if (S.pos && cur.id === "gsdfree") { craftName = null; const g = S.me.gsd; if (g && g.free) { GUIDE.target = { x: g.free[1], y: g.free[2], kind: "spot", want: "고슴도치 놓아주기" }; farmHow = "내 밭에 고슴도치를 놓아주자"; } else if (g && g.find) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "고슴도치 찾기", strict: true }; farmHow = "덤불 밑을 살살 헤쳐 보자"; } }   // 565장
  if (S.pos && cur.id === "pulblow") { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "풀피리 불기", strict: true }; farmHow = S.me.pul && !S.me.pul[0] ? "입술이 얼얼하다. 잠깐 쉬었다 다시" : "풀잎을 입술에 대고 불자"; }   // 564장
  if (S.pos && cur.id === "gwdtell") { craftName = null; const g = S.me.gwd; if (g) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "무서운 이야기: " + ["오싹하게", "무섭게", "아주 무섭게"][g.best], strict: true }; farmHow = g.best === 0 ? "겁 많은 이웃이 있다. 살살 오싹하게만" : g.best === 1 ? "적당히 무섭게 해 보자" : "다들 담이 세다. 아주 무섭게!"; } }   // 563장
  if (S.pos && cur.id === "mwieat") { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "머위 먹기", strict: true }; farmHow = "머위를 데쳐 쌈 싸 먹자"; }   // 562장
  if (S.pos && cur.id === "anmask") { craftName = null; const a = S.me.anm.ask, pp = a && curPeople().find((q) => q[0] === a[0]); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "어깨 맡기" }; farmHow = `${pp[5]}에게 어깨를 맡기자`; } }   // 561장
  if (S.pos && cur.id === "iskglean") { craftName = null; const f = S.me.isk && S.me.isk[0]; if (f) { GUIDE.target = { x: f[1], y: f[2] + 2, kind: "spot", want: "이삭 줍기" }; farmHow = `${f[5]}네 밭 고랑에서 ${f[4]} 이삭을 줍자`; } }   // 560장
  if (S.pos && cur.id === "hcutcut") { craftName = null; const h = S.me.hcut, a = h && h[3], pp = a && curPeople().find((q) => q[0] === a[0]); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "머리 맡기" }; farmHow = `${pp[5]}에게 머리를 맡기자`; } else if (h && h[2]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "머리 깎기 (혼자", strict: true }; farmHow = "돌날로 조심조심 혼자 깎자"; } }   // 559장
  if (S.pos && cur.id === "nmscarve") { craftName = null; const v = S.me.nms.mate, pp = v && curPeople().find((q) => q[0] === v[0]); if (pp && v[2] && v[3]) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "이름 새기기" }; farmHow = `${pp[5]}와(과) 나무에 이름을 새기자`; } else if (pp && v[2]) { const tr = nearestRes("tree", 0, 40); if (tr) { GUIDE.target = tr; farmHow = "곁의 나무로 가자"; } } else if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0] }; farmHow = `${pp[5]}에게 가자`; } }   // 558장
  if (S.pos && cur.id === "mslvisit") { craftName = null; const v = S.me.msl, pp = v && curPeople().find((q) => q[0] === v[0]); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "밤마실" }; farmHow = `${pp[5]}에게 마실 가자`; } }   // 557장
  if (S.pos && cur.id === "snlrace") { craftName = null; const s = S.me.snl; if (s && s.race) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: s.race[5] && s.race[3] > 0 ? "이슬 털기" : undefined, strict: true }; farmHow = s.race[5] ? "달팽이가 멈췄다! 이슬을 털어 깨우자" : "달팽이를 응원하자"; } else if (s && s.have && s.rival) { const pp = curPeople().find((q) => q[0] === s.rival[0]); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "달팽이 경주" }; farmHow = `${pp[5]}의 달팽이와 겨루자`; } } else if (s && s.find) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "달팽이 찾기", strict: true }; farmHow = "젖은 잎 뒤를 살피자"; } }   // 556장
  if (S.pos && cur.id === "eavlisten") { craftName = null; const e = S.me.eav; if (e && e[6]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "엿듣기", strict: true }; farmHow = `${e[1]}와(과) ${e[3]}의 수다에 귀를 기울이자`; } else if (e) { const d = dist(e[4], e[5], S.pos.x, S.pos.y) || 1, k = 9 / d; GUIDE.target = { x: e[4] + (S.pos.x - e[4]) * k, y: e[5] + (S.pos.y - e[5]) * k, kind: "spot" }; farmHow = "들킬 만큼 가깝지 않게, 들릴 만큼은 다가가자"; } }   // 555장
  if (S.pos && cur.id === "gtrcatch") { craftName = null; const g = S.me.gtr; if (g && g[0]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "귀뚜라미 잡기", strict: true }; farmHow = "귀뚤귀뚤 소리 나는 풀잎 아래를 살그머니 덮치자"; } else if (g && g[2]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "울음 세기", strict: true }; farmHow = "15초 동안 몇 번 우는지 세어 보자"; } }   // 554장
  if (S.pos && cur.id === "btlfight") { craftName = null; const b = S.me.btl; if (b && b.bugs.length && b.rival) { const pp = curPeople().find((q) => q[0] === b.rival[0]); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "벌레 씨름" }; farmHow = `${pp[5]}의 벌레와 씨름을 붙이자`; } } else if (b && b.search) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "벌레 찾기", strict: true }; farmHow = "나무 틈을 살살 뒤져 보자"; } }   // 553장
  if (S.pos && cur.id === "lstreturn") { craftName = null; const l = S.me.lst; if (l && l.has) { const pp = curPeople().find((q) => q[0] === l.has[0]); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "주머니 돌려주기" }; farmHow = `${l.has[1]}에게 주머니를 돌려주자`; } } else if (l && l.at) { GUIDE.target = { x: l.at[0], y: l.at[1], kind: "spot", want: "반짝이는 것 줍기", strict: true }; farmHow = "풀숲에 뭔가 반짝인다"; } }   // 552장
  if (S.pos && cur.id === "dgkscratch") { craftName = null; const d = S.me.dgk; if (d) { const pp = d[2] && curPeople().find((q) => q[0] === d[2]); if (d[0]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "효자손으로 긁기", strict: true }; farmHow = "효자손으로 벅벅"; } else if (d[1]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "나무에 등 비비기", strict: true }; farmHow = "곰처럼 나무에 등을 비비자"; } else if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "등 좀 긁어 줘" }; farmHow = `${pp[5]}에게 등 좀 긁어 달라고 하자`; } else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "혼자 등 긁기", strict: true }; farmHow = "팔을 뒤로 꺾어 보자"; } } }   // 551장
  if (S.pos && cur.id === "liftell") { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "지난날 돌아보기", strict: true }; farmHow = "불꽃을 보며 지난날을 짚어 보자"; }   // 550장
  if (S.pos && cur.id === "srgout") { craftName = null; const s = S.me.srg; if (s && s.d > 0) { if (!s.lie) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "몸 눕혀 기어 나가기", strict: true }; farmHow = "허우적대지 말고 몸을 눕히자"; } else { const b = (s.bogs || []).find((q) => dist(q[1], q[2], S.pos.x, S.pos.y) <= q[3] + 0.5) || [0, S.pos.x - 1, S.pos.y, 3]; const a = Math.atan2(S.pos.y - b[2], S.pos.x - b[1]); GUIDE.target = { x: b[1] + Math.cos(a) * (b[3] + 2.5), y: b[2] + Math.sin(a) * (b[3] + 2.5), kind: "spot" }; farmHow = "천천히 가장자리로 기어 나가자"; } } }   // 549장
  if (S.pos && cur.id === "bgwlet") { craftName = null; const b = S.me.bgw; if (b && b[1] > 0) { const near = curPeople().filter((q) => q[0] !== S.me.id && dist(q[1], q[2], S.pos.x, S.pos.y) < 10); let ax = 0, ay = 0; for (const q of near) { ax += S.pos.x - q[1]; ay += S.pos.y - q[2]; } const n = Math.hypot(ax, ay) || 1; GUIDE.target = { x: S.pos.x + ax / n * 14, y: S.pos.y + ay / n * 14, kind: "spot" }; farmHow = "사람들한테서 좀 떨어지자…"; } else if (b) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "몰래 뀌기", strict: true }; farmHow = "아무도 없다. 지금이다"; } }   // 548장
  if (S.pos && cur.id === "ykjexpose") { craftName = null; const y = S.me.ykj, st = y && S.structs.find((s) => s[0] === y.id); if (st) { GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: y.knows ? "약장수 정체 밝히기" : "약 냄새 맡아 보기" }; farmHow = y.knows ? "물엿에 쑥물이다! 사람들 앞에서 밝히자" : "만병통치약 냄새를 슬쩍 맡아 보자"; } }   // 547장
  if (S.pos && cur.id === "drlcure") { craftName = null; const d = S.me.drl; if (d) { if (d[1]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "따뜻한 찜질", strict: true }; farmHow = "불 곁에서 눈에 찜질하자"; } else if (d[2]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "속눈썹 돌 놓기", strict: true }; farmHow = "속눈썹을 돌에 얹어 길가에 두자"; } else { const f = nearFire(200, true); if (f) { GUIDE.target = { x: f[1], y: f[2], kind: "fire" }; farmHow = "불 곁으로 가서 찜질하자"; } } } }   // 546장
  if (S.pos && cur.id === "giltell") { craftName = null; const g = S.me.gil; if (g) { const D = ["동쪽", "남동쪽", "남쪽", "남서쪽", "서쪽", "북서쪽", "북쪽", "북동쪽"], a = Math.atan2(g[4] - S.pos.y, g[3] - S.pos.x) * 180 / Math.PI; const d = ((Math.round(a / 45) % 8) + 8) % 8; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: `길 일러 주기: ${D[d]}`, strict: true }; farmHow = `${g[1]}이(가) ${g[2]} 가는 길을 묻는다. 지도를 보자`; } }   // 545장
  if (S.pos && cur.id === "sggplay") { craftName = null; const g = S.me.sgg; if (g) { const c = g[5], qs = g[6].filter((q) => q[2] > 0 && q[2] < c.length).sort((a, b) => Math.abs(2 * a[2] - c.length) - Math.abs(2 * b[2] - c.length)); const want = c.length <= 1 || !qs.length ? `맞히기: ${c[0]}` : `묻기: ${qs[0][1]}`; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want, strict: true }; farmHow = `${g[1]}이(가) 생각한 것은? 남은 것 ${c.length}개 · ${g[2]}/${g[3]}고개`; } else { const pp = curPeople().find((q) => q[0] === S.me.sggCan); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "스무고개" }; farmHow = `${pp[5]}에게 스무고개 하자고 하자`; } } }   // 544장
  if (S.pos && cur.id === "hpgbrag") { craftName = null; const h = S.me.hpg; const pp = h && curPeople().find((q) => q[0] === h[0]); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "자랑하기 · 있는 그대로" }; farmHow = `${pp[5]}에게 내 자랑을 해 보자`; } }   // 543장
  if (S.pos && cur.id === "kglside") { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "옆으로 누워 자기", strict: true }; farmHow = "오늘 밤부터 옆으로 돌아누워 자자"; }   // 542장
  if (S.pos && cur.id === "chjdo") { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "아침 체조", strict: true }; farmHow = "국민체조 시~작! 몸을 풀자"; }   // 541장
  if (S.pos && cur.id === "jwrfix") { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "엄지발가락 당기기", strict: true }; farmHow = "엄지발가락을 몸 쪽으로 꾹 당기자!"; }   // 540장
  if (S.pos && cur.id === "cnsmeet") { craftName = null; const c = S.me.cns, pp = c ? curPeople().find((q) => q[0] === c[1]) : null; if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: c[0] ? "첫눈" : "첫눈 약속하기" }; farmHow = c[0] ? `첫눈이다! ${pp[5]}을(를) 만나러 가자` : `${pp[5]}에게 첫눈 오는 날 만나자고 하자`; } }   // 539장
  if (S.pos && cur.id === "hjnmend" && !S.me.hjn[1]) { craftName = "뼈바늘"; GUIDE.target = null; farmHow = "가죽옷을 기울 뼈바늘부터 깎자"; }
  else if (S.pos && cur.id === "hjnmend") { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "가죽옷 기우기", strict: true }; farmHow = "그 자리에 앉아 해진 가죽옷을 기우자"; }   // 538장
  if (S.pos && cur.id === "prtdraw") { craftName = null; const s = S.me.prt, pp = s ? curPeople().find((q) => q[0] === s[0]) : null; if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "얼굴 그려 주기" }; farmHow = `${pp[5]}와(과) 마주 앉아 얼굴을 그려 주자`; } }   // 537장
  if (S.pos && cur.id === "snmshare") { craftName = null; const s = S.me.snm, pp = s ? curPeople().find((q) => q[0] === s[1]) : null; if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: s[0] ? "나눔 거두기" : "나눠 주기" }; farmHow = s[0] ? `${pp[5]}에게 가서 다 자란 ${s[3]}을 나눠 받자` : `${pp[5]}에게 ${s[3]}을 나눠 주자`; } }   // 536장
  if (S.pos && cur.id === "sbrrun") { craftName = null; const s = S.me.sbr, pp = s ? curPeople().find((q) => q[0] === s[1]) : null; if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: s[0] ? "보따리 건네기" : "심부름 거리 묻기" }; farmHow = s[0] ? `${s[3]}이 맡긴 보따리를 ${pp[5]}에게 전하자` : `${pp[5]}에게 심부름 거리가 있는지 묻자`; } else if (s && s[0]) farmHow = `${s[2]}을 찾아 보따리를 전하자`; }   // 535장
  if (S.pos && cur.id === "oesbuy" && me.bobu) { const st = S.structs.find((s) => s[0] === me.bobu.id), w = oesPick(me); craftName = null; if (st && w) { GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: w === "pay" ? "외상값 갚기" : `${w} 외상 달기`, strict: true }; farmHow = w === "pay" ? "보부상에게 외상값을 갚자" : `조가비가 모자라니 ${w}을 외상으로 달아 두자`; } }   // 534장
  if (S.pos && cur.id === "hglbuy" && me.bobu) { const st = S.structs.find((s) => s[0] === me.bobu.id), it = hglPick(me); craftName = null; if (st && it) { const h = (me.hgl || {})[it]; GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: h && h[0] ? `${it} 되부른 값` : `${it} 8할에 달라기`, strict: true }; farmHow = h && h[0] ? `보부상이 되부른 ${h[0]}개에 ${it}을 사자` : `보부상에게 ${it}을 8할에 달라고 해 보자`; } }   // 533장
  if (S.pos && cur.id === "sgwsay") { craftName = null; const g = S.me.sgw, pp = g ? curPeople().find((q) => q[0] === g[0]) : null; if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: g[4] ? `${g[4]} 건네며 사과하기` : "사과하기" }; farmHow = `${pp[5]}에게 고개 숙여 사과하자` + (g[4] ? ` (좋아하는 ${g[4]}을 함께)` : ""); } }   // 532장
  if (S.pos && cur.id === "jjreat") { craftName = null; const it = S.me.inv["찔레순"] ? "찔레순" : "찔레 열매"; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: `${it} 먹기`, strict: true }; farmHow = `${it}을 먹어 보자`; }   // 531장
  if (S.pos && cur.id === "olgrow") { craftName = null; const o = S.me.ol, bk = S.me.olBank; if (!o && bk) { GUIDE.target = { x: bk[0], y: bk[1], kind: "spot", want: "올챙이 뜨기" }; farmHow = "물가에서 빈 토기로 올챙이를 살살 뜨자"; } else if (o && o[2]) { GUIDE.target = { x: S.pos.x + 0.6, y: S.pos.y, kind: "spot", want: "올챙이 들여다보기" }; farmHow = "토기 속 올챙이가 얼마나 자랐나 들여다보자"; } else if (o && o[3]) { GUIDE.target = { x: S.pos.x + 0.6, y: S.pos.y, kind: "spot", want: "개구리 놓아주기" }; farmHow = "새끼 개구리를 놓아주자"; } else if (o && o[4]) { GUIDE.target = { x: o[4][0], y: o[4][1], kind: "spot", want: "개구리 놓아주기" }; farmHow = "물가로 가서 새끼 개구리를 놓아주자"; } else if (o) { farmHow = "내일 또 들여다보자. 하루하루 자란다"; } }   // 530장
  if (S.pos && cur.id === "jeonfry") { craftName = null; const j = S.me.jeon; if (j && j[0] === 2) { GUIDE.target = { x: S.pos.x + 0.6, y: S.pos.y, kind: "spot", want: "부침개 부치기" }; farmHow = "지글지글, 빗소리 들으며 부침개를 부치자"; } else if (j && j[1]) { const pp = curPeople().find((q) => q[0] === j[1][0]); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "부침개 나눠 주기" }; farmHow = `${pp[5]}에게 부침개 한 장 건네자`; } } }   // 529장
  if (S.pos && cur.id === "dtmfix") { craftName = null; const g = S.me.dtm, nx = g && g[4]; const pp = nx ? curPeople().find((q) => q[0] === nx[0]) : null; if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: nx[1] ? "속마음 전하기" : "하소연 듣기" }; farmHow = nx[1] ? `${pp[5]}에게 상대 속마음을 전하자` : `${pp[5]}의 하소연을 들어 주자`; } }   // 528장
  if (S.pos && cur.id === "chefix") { craftName = null; const c = S.me.che; const pp = c && !c[3] ? curPeople().find((q) => q[0] === S.me.chePat) : null; if (c && c[3]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "손 따기", strict: true }; farmHow = "바늘로 엄지 끝을 콕 따자"; } else if (pp && dist(pp[1], pp[2], S.pos.x, S.pos.y) < 25) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "등 두드려" }; farmHow = `${pp[5]}에게 등을 두드려 달라고 하자`; } else if (c) { const a = ((S.clockSec || Date.now() / 1000) / 20) % (Math.PI * 2); GUIDE.target = { x: S.pos.x + Math.cos(a) * 15, y: S.pos.y + Math.sin(a) * 15, kind: "spot" }; farmHow = `걸어서 내리자 (${c[1]}/${c[2]}m)`; } }   // 527장
  if (S.pos && cur.id === "stltalk") { craftName = null; const pp = curPeople().find((q) => q[0] === S.me.stlCan); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "고향 이야기" }; farmHow = `${pp[5]}에게 고향 이야기를 청하자`; } }   // 526장
  if (S.pos && cur.id === "nolwatch") { craftName = null; GUIDE.target = S.me.nolReady === 2 ? { x: S.pos.x - 10, y: S.pos.y, kind: "spot" } : { x: S.pos.x, y: S.pos.y, kind: "spot", want: "노을 보기", strict: true }; farmHow = S.me.nolReady === 2 ? "지붕 밑에선 하늘이 안 보인다. 서쪽으로 몇 걸음 나가자" : "서쪽 하늘을 바라보자"; }   // 525장
  if (S.pos && cur.id === "agjdig") { craftName = null; const g = S.me.agj; if (g) { GUIDE.target = { x: g[0], y: g[1], kind: "spot", want: "반짝이던 자리 뒤지기", strict: true }; farmHow = `반짝이던 자리까지 ${g[2]}m`; } }   // 524장
  if (S.pos && cur.id === "hyangease") { craftName = null; const k = (S.me.hyangKeeps || [])[0]; if (k) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: `옛 물건 보기: ${k}`, strict: true }; farmHow = `${k}을(를) 꺼내 보자`; } else { const pp = curPeople().find((q) => q[0] === S.me.hyangTalk); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "옛날 이야기" }; farmHow = `${pp[5]}와(과) 옛날 이야기를 나누자`; } } }   // 523장
  if (S.pos && cur.id === "cwiask") { craftName = null; const pp = curPeople().find((q) => q[0] === S.me.cwiCan); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "좋아하는지 묻기" }; farmHow = `${pp[5]}에게 뭘 좋아하는지 물어보자`; } }   // 522장
  if (S.pos && cur.id === "brwlend") { craftName = null; const pp = curPeople().find((q) => q[0] === S.me.brwNear); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "빌려주기" }; farmHow = `${pp[5]}에게 ${S.me.brwLend[0]}을(를) 빌려주자`; } }   // 521장
  if (S.pos && cur.id === "smnask") { craftName = null; const pp = curPeople().find((q) => q[0] === S.me.smnCan); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "소문 묻기" }; farmHow = `${pp[5]}에게 요즘 소문을 물어보자`; } }   // 520장
  if (S.pos && cur.id === "hdiwatch") { craftName = null; GUIDE.target = S.me.hdiReady === 2 ? { x: S.pos.x + 10, y: S.pos.y, kind: "spot" } : { x: S.pos.x, y: S.pos.y, kind: "spot", want: "해돋이 보기", strict: true }; farmHow = S.me.hdiReady === 2 ? "지붕 밑에선 해가 안 보인다. 동쪽으로 몇 걸음 나가자" : "동쪽 하늘을 바라보자"; }   // 519장
  if (S.pos && cur.id === "angspit") { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: S.me.angPit ? "앵두씨 뱉기: 보통" : "앵두 먹기", strict: true }; farmHow = S.me.angPit ? "이웃 곁에서 퉤! 바람 부는 날이면 더 멀리 간다" : "앵두를 먹자"; }   // 518장
  if (S.pos && cur.id === "akcplay") { craftName = null; const g = S.me.akc; if (g) { const h = ["가위", "바위", "보"], guess = g[4] < 0 ? 1 : g[5] ? g[4] : (g[4] + 1) % 3; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: `가위바위보: ${h[(guess + 1) % 3]}`, strict: true }; farmHow = g[4] < 0 ? "첫 판. 무얼 낼까?" : `${g[1]}이(가) 지난번에 ${h[g[4]]}를 냈다`; } else { const pp = curPeople().find((q) => q[0] === S.me.akcCan); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "잎 떼기" }; farmHow = `${pp[5]}에게 잎 떼기 하자고 하자`; } } }   // 517장
  if (S.pos && cur.id === "mdlblow") { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "민들레 홀씨 불기", strict: true }; }   // 516장
  if (S.pos && cur.id === "tkpgive") { craftName = null; const pp = curPeople().find((q) => q[0] === S.me.tkpGive); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "꽃반지" }; farmHow = `${pp[5]}에게 꽃반지를 끼워 주자`; } }   // 515장
  if (S.pos && cur.id === "napnap") { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: S.me.napOn ? undefined : "낮잠", strict: true }; farmHow = S.me.napOn ? `쿨쿨… (${S.me.napOn}초)` : "그늘에 누워 눈을 붙이자"; }   // 514장
  if (S.pos && cur.id === "hwpblow") { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "휘파람 불기", strict: true }; farmHow = `솜씨 ${S.me.hwpSkill}%`; }   // 513장
  if (S.pos && cur.id === "ddmplay") { craftName = null; const g = S.me.ddm; if (g && g[3].length) { const o = g[3][0]; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: `땅 튕기기 ${Math.floor(o[0] / 5) + 1}-${o[0] % 5 + 1}`, strict: true }; farmHow = "먹을 땅이 많고 잘 들어갈 칸으로 튕기자"; } else if (!g) { const pp = curPeople().find((q) => q[0] === S.me.ddmCan); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "땅따먹기" }; farmHow = `${pp[5]}에게 땅따먹기 하자고 하자`; } } }   // 512장
  if (S.pos && cur.id === "sbgplay") { craftName = null; const g = S.me.sbg; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: !g ? "사방치기" : g[2] === 0 ? "납작돌 던지기" : "깨금발", strict: true }; farmHow = g ? `${g[0]}번 칸 (돌 ${g[4]}% · 깨금발 ${g[5]}%)` : "땅에 금을 긋자"; }   // 511장
  if (S.pos && cur.id === "gsbplay") {   // 510장: 술래면 가장 가까운 이의 그림자 끝을 쫓고, 아니면 피한다
    const tg = S.wx && S.wx.tag; craftName = null;
    if (!tg) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "그림자밟기" }; farmHow = "이웃들에게 그림자밟기 하자고 하자"; }
    else if (tg[0] === S.me.id) { const sv = tg[4] || [0, 0]; const q = curPeople().filter((q) => q[0] !== S.me.id && tg[3].includes(q[0])).sort((a, b) => dist(a[1] + sv[0], a[2] + sv[1], S.pos.x, S.pos.y) - dist(b[1] + sv[0], b[2] + sv[1], S.pos.x, S.pos.y))[0]; GUIDE.target = q ? { x: q[1] + sv[0], y: q[2] + sv[1], kind: "spot", run: true, strict: true } : null; farmHow = tg[2] > 0 ? `셋을 세자... (${tg[2]}초)` : `그림자 끝을 밟자! (${tg[1]}초)`; }
    else { const q = curPeople().find((q) => q[0] === tg[0]); if (q) { const d = Math.max(0.1, dist(q[1], q[2], S.pos.x, S.pos.y)); GUIDE.target = d < 12 ? { x: S.pos.x + (S.pos.x - q[1]) / d * 6, y: S.pos.y + (S.pos.y - q[2]) / d * 6, kind: "spot", run: true, strict: true } : null; farmHow = `${q[5]}이(가) 술래다! 그림자를 밟히지 말자 (${tg[1]}초)`; } }
  }
  if (S.pos && cur.id === "dksplay") { craftName = null; const g = S.me.dks; if (g) { const mv = ["내리찍기", "걷어올리기", "밀치기"][(g[6] + 2) % 3]; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: mv, strict: true }; farmHow = `상대가 ${g[4]}. 어떻게 받아칠까?`; } else { const pp = curPeople().find((q) => q[0] === S.me.dksCan); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "닭싸움" }; farmHow = `${pp[5]}에게 닭싸움 하자고 하자`; } } }   // 509장
  if (S.pos && cur.id === "hicstop") { craftName = null; const pp = S.me.hicAsk && curPeople().find((q) => q[0] === S.me.hicAsk); GUIDE.target = pp ? { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "놀래 달라" } : { x: S.pos.x, y: S.pos.y, kind: "spot", want: S.me.hicWater ? "물 마시기" : "숨 참기", strict: true }; }   // 508장
  if (S.pos && cur.id === "hicscare") { craftName = null; const pp = curPeople().find((q) => q[0] === S.me.hicScare); if (pp) GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "놀래 주기" }; }
  if (S.pos && cur.id === "yksgive") { craftName = null; const pp = curPeople().find((q) => q[0] === S.me.yksTo); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "약손" }; farmHow = `${pp[5]}의 배를 문질러 주자`; } }   // 507장
  if (S.pos && (cur.id === "nytread" || cur.id === "nytorient")) { craftName = null; const st = S.me.nytStump; GUIDE.target = cur.id === "nytread" && st ? { x: st[0], y: st[1] + 1.5, kind: "spot", want: "나이테 세기", strict: true } : { x: S.pos.x, y: S.pos.y, kind: "spot", want: "나무 보고 방향", strict: true }; }   // 506장
  if (S.pos && cur.id === "soksay") { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "속담 한마디", strict: true }; farmHow = S.me.sokReady ? `"${S.me.sokReady[1]}"` : ""; }   // 505장
  if (S.pos && cur.id === "mblplay") { craftName = null; const g = S.me.mbl; if (g) { const odd = g[7] ? g[6] * 2 >= g[7] : true; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: g[4] === 0 ? (odd ? "홀이다" : "짝이다") : "구슬 " + (1 + (g[2] % 2)) + "알 쥐기", strict: true }; farmHow = g[4] === 0 ? "주민이 쥔 구슬이 홀일까 짝일까" : "몇 알 쥘까? 한쪽만 쥐면 읽힌다"; } else { const pp = curPeople().find((q) => q[0] === S.me.mblCan); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "구슬치기" }; farmHow = `${pp[5]}에게 구슬치기 하자고 하자`; } } }   // 504장
  if (S.pos && cur.id === "bliswrap") { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "쑥으로 물집", strict: true }; farmHow = "쑥을 찧어 물집을 감싸자"; }   // 503장
  if (S.pos && cur.id === "mghplay") { craftName = null; const g = S.me.mgh; if (g) { const go = g[0] === "chant" && g[1] < 7; GUIDE.target = go ? { x: g[2], y: g[3], kind: "spot", strict: true } : { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true }; farmHow = go ? "술래가 외치는 동안 살금살금 다가가자" : "꼼짝 마!"; } else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "무궁화 꽃이", strict: true }; farmHow = "곁의 이웃과 무궁화 꽃이 피었습니다를 하자"; } }   // 502장
  if (S.pos && cur.id === "sgdplay") { craftName = null; const g = S.me.sgd; if (g) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: g[3] === "me_it" ? "수건 놓기" : g[5] ? "뒤 돌아보기" : "수건돌리기 중", strict: true }; farmHow = g[3] === "me_it" ? "내가 술래다. 누구 등 뒤에 수건을 놓을까" : g[5] ? "등 뒤에서 발소리가 난다!" : "가만히 앉아 등 뒤 발소리에 귀 기울이자"; } else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "수건돌리기 하자", strict: true }; farmHow = "곁의 이웃들과 수건돌리기를 열자"; } }   // 501장
  if (S.pos && cur.id === "chrread") { craftName = null; let fl = null, fd = 1e9; for (const st of S.structs || []) if (st[1] === "마을 깃발") { const d = dist(st[2], st[3], S.pos.x, S.pos.y); if (d < fd) { fd = d; fl = st; } } if (fl) { GUIDE.target = { x: fl[2], y: fl[3] + 2, kind: "spot", want: "연대기" }; farmHow = "마을 깃발 아래 연대기를 펼쳐 보자"; } }   // 500장
  if (S.pos && cur.id === "yetask") { craftName = null; const pp = curPeople().find((q) => q[0] === S.me.yetCan[0]); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "예전 이야기" }; farmHow = `${pp[5]}에게 예전 이야기를 청해 보자`; } }   // 499장
  if (S.pos && cur.id === "swplay") { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "그림자: 토끼", strict: true }; farmHow = "불빛에 토끼 그림자부터 만들어 보자"; }   // 498장
  if (S.pos && cur.id === "wrtalk") { craftName = null; if (S.me.wr) { const R_ = ["위로하기", "조언하기", "웃겨 주기"]; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "대답: " + R_[S.me.wr[3] >= 0 ? S.me.wr[3] : 0], strict: true }; farmHow = "고민에 맞는 대답을 고르자"; } else { const pp = curPeople().find((q) => q[0] === (S.me.wrNear || [])[0]); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "고민 들어 주기" }; farmHow = `${pp[5]}이(가) 한숨을 쉰다. 고민을 들어 주자`; } } }   // 497장
  if (S.pos && cur.id === "usshare") { craftName = null; const pp = curPeople().find((q) => q[0] === S.me.usWith); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "같이 쓰기" }; farmHow = `${pp[5]}에게 우산을 같이 쓰자고 하자`; } }   // 496장
  if (S.pos && cur.id === "mntgift") { craftName = null; const pp = curPeople().find((q) => q[0] === S.me.mnt[0]); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "몰래 놓기" }; farmHow = `${pp[5]}이(가) 모르게 선물을 놓자 (${S.me.mnt[2]}을(를) 좋아한다)`; } }   // 495장
  if (S.pos && cur.id === "silplay") { craftName = null; if (S.me.sil) { const s = S.me.sil; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: s[5] >= 0 ? "✓" : "실 뜨기: " + ["엄지로 걸어 뜨기", "새끼손가락으로 걸어 뜨기", "가위 손으로 집어 뒤집기"].find((m, i) => !(s[6] || []).includes(i)), strict: true }; farmHow = s[5] >= 0 ? `'${s[2]}'은 떠 본 모양이다. 기억난 손으로 뜨자` : `'${s[2]}'은 처음 보는 모양이다. 손을 골라 떠 보자`; } else { const pp = curPeople().find((q) => q[0] === S.me.silCan); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "실뜨기" }; farmHow = `${pp[5]}에게 실뜨기 하자고 하자`; } } }   // 494장
  if (S.pos && cur.id === "ggmplay") { craftName = null; if (S.me.ggm) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "말 잇기", strict: true }; farmHow = "끝 글자로 시작하는 말을 고르자"; } else { const pp = curPeople().find((q) => q[0] === S.me.ggmCan); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "끝말잇기" }; farmHow = `${pp[5]}에게 끝말잇기 하자고 하자`; } } }   // 493장
  if (S.pos && cur.id === "gonuplay") { craftName = null; if (S.me.gonu) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "말 옮기기", strict: true }; farmHow = "옮길 말을 고르자 (상대를 가두면 이긴다)"; } else { const pp = curPeople().find((q) => q[0] === S.me.gonuCan); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "고누" }; farmHow = `${pp[5]}에게 고누 한 판 두자고 하자`; } } }   // 492장
  if (S.pos && cur.id === "armplay") { craftName = null; if (S.me.arm) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "힘 주기", strict: true }; farmHow = `힘 주기! (${S.me.arm[2] > 0 ? "밀고 있다" : "밀린다"} ${S.me.arm[2]}, ${S.me.arm[3]}초)`; } else { const pp = curPeople().find((q) => q[0] === S.me.armCan); if (pp) { GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "팔씨름" }; farmHow = `${pp[5]}에게 팔씨름 한 판 하자고 하자`; } } }   // 491장
  if (S.pos && cur.id === "tagplay") {   // 490장: 술래면 가장 가까운 이를 쫓고, 아니면 술래를 피한다
    const tg = S.wx && S.wx.tag; craftName = null;
    if (!tg) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "술래잡기" }; farmHow = "이웃들에게 술래잡기 하자고 하자"; }
    else if (tg[0] === S.me.id) { const q = curPeople().filter((q) => q[0] !== S.me.id && tg[3].includes(q[0])).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0]; GUIDE.target = q ? { x: q[1], y: q[2], kind: "spot", run: true, strict: true } : null; farmHow = tg[2] > 0 ? `셋을 세자... (${tg[2]}초)` : `내가 술래! 뛰어서 잡자 (${tg[1]}초)`; }
    else { const q = curPeople().find((q) => q[0] === tg[0]); if (q) { const d = Math.max(0.1, dist(q[1], q[2], S.pos.x, S.pos.y)); GUIDE.target = d < 12 ? { x: S.pos.x + (S.pos.x - q[1]) / d * 6, y: S.pos.y + (S.pos.y - q[2]) / d * 6, kind: "spot", run: true, strict: true } : null; farmHow = `${q[5]}이(가) 술래다! 피하자 (${tg[1]}초)`; } }
  }
  if (S.pos && cur.id === "kkumask" && S.me.kkumCan) { const pp = curPeople().find((q) => q[0] === S.me.kkumCan); if (pp) { craftName = null; GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "꿈 이야기" }; farmHow = `${pp[5]}에게 간밤의 꿈 이야기를 하자`; } }   // 489장
  if (S.pos && cur.id === "lullsing") { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "자장가" }; }   // 488장
  if (S.pos && cur.id === "gdask" && S.me.gdCan) { const pp = curPeople().find((q) => q[0] === S.me.gdCan); if (pp) { craftName = null; GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "함께 가자" }; farmHow = `${pp[5]}에게 함께 걷자고 청하자`; } }   // 487장
  if (S.pos && cur.id === "yakkeep" && S.me.yak) { const y = S.me.yak; craftName = null; GUIDE.target = { x: y[2], y: y[3], kind: "spot", strict: true }; farmHow = `'${y[4]}'에서 ${y[1]}을(를) 기다리자 (${Math.round(dist(y[2], y[3], S.pos.x, S.pos.y))}m)`; }   // 486장
  if (S.pos && cur.id === "yakok") { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "약속하기" }; }
  if (S.pos && cur.id === "nickget") { const pp = curPeople().filter((pp) => pp[0] !== S.me.id && !/^낯선 /.test(pp[5] || "")).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0]; if (pp && dist(pp[1], pp[2], S.pos.x, S.pos.y) > ((S.balance || {})["nick.r"] ?? 20) - 6) { craftName = null; GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "에게 인사" }; farmHow = "주민 곁으로 가자. 해낸 일을 보고 별명을 붙여 준다"; } }   // 485장
  if (S.pos && cur.id === "plcname" && S.me.plcSug) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "(이)라 부르기" }; farmHow = "둘러보고 마음에 드는 이름을 고르자"; }   // 484장
  if (S.pos && cur.id === "wcopen") { const sp = fishSpot(S.me); if (sp) { craftName = null; GUIDE.target = Object.assign({}, sp, { want: (S.wx && S.wx.wcc) ? "낚싯줄" : "낚시 대회" }); farmHow = (S.wx && S.wx.wcc) ? "대회가 한창이다. 큰 놈을 낚자" : "강가에서 낚시 대회를 열자"; } }   // 483장
  if (S.pos && cur.id === "bkshare") { const pp = curPeople().filter((pp) => pp[0] !== S.me.id && !/^낯선 /.test(pp[5] || "")).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0]; if (pp) { craftName = null; GUIDE.target = { x: pp[1], y: pp[2], kind: "person", pid: pp[0], want: "바구니째" }; farmHow = "가까운 이웃에게 가자"; } }   // 482장
  if (S.pos && cur.id === "dgmread" && S.me.inv["도감"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "도감 보기" }; farmHow = "도감을 펼쳐 보자"; }   // 481장
  if (S.pos && cur.id === "bhbuild" && canCraft("새집")) { const sp = nearHomeSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.2) { craftName = null; GUIDE.target = sp; farmHow = "집 곁 빈 자리로 가서 세우자"; } }   // 480장
  if (S.pos && cur.id === "bhfeed") { const c = myStructs().find((st) => st[1] === "새집" && ((S.wx && S.wx.bhs) || []).some((b) => b[0] === st[0] && b[3] > 0)); if (c) { craftName = null; GUIDE.target = { x: c[2] + 1.4, y: c[3] + 0.9, kind: "spot", strict: true, want: "새끼 박새 먹이 주기" }; farmHow = "새집 곁으로 가자"; } }   // 480장
  if (S.pos && cur.id === "aqbuild" && canCraft("어항")) { const sp = nearHomeSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.2) { craftName = null; GUIDE.target = sp; farmHow = "집 곁 빈 자리로 가서 놓자"; } }   // 479장
  if (S.pos && (cur.id === "aqput" || cur.id === "aqfeed")) { const c = myStructs().find((st) => st[1] === "어항"), a = c && ((S.wx && S.wx.aqs) || []).find((x) => x[0] === c[0]); if (c && a) { const needW = a[2] < 0.5, w = cur.id === "aqfeed" ? "어항 먹이 주기" : needW ? "어항에 물 붓기" : "어항에 물고기 넣기"; const ok = cur.id === "aqfeed" || (needW ? !!S.me.inv["물 토기"] : !!S.me.inv["물고기"]); if (ok) { craftName = null; GUIDE.target = { x: c[2] + 1.6, y: c[3] + 1.0, kind: "spot", strict: true, want: w }; farmHow = needW ? "어항에 물부터 붓자" : "어항 곁으로 가자"; } else { const ns = nextStepFor(needW ? "물 토기" : "물고기"); if (ns && ns.target) { craftName = null; GUIDE.target = ns.target; farmHow = "물 토기에 물을 길어 오자"; } } } }   // 479장
  if (S.pos && cur.id === "sflseed") { const gr = nearestRes("grass", 1, 80); if (gr) { craftName = null; GUIDE.target = gr; farmHow = "풀을 뜯으며 풀숲에 떨어진 해바라기씨를 찾자"; } }   // 478장
  if (S.pos && cur.id === "sflplant" && S.me.inv["해바라기씨"]) { const hs = homeStruct(), sp = hs ? { x: hs[2] + 3.5 + ((S.me.sflPlanted || 0) % 4) * 1.2, y: hs[3] - 2.5 } : { x: S.pos.x, y: S.pos.y }; craftName = null; GUIDE.target = { x: sp.x, y: sp.y, kind: "spot", strict: true, want: "해바라기씨 심기" }; farmHow = "집 곁 볕 드는 마른 땅에 심자"; }   // 478장
  if (S.pos && cur.id === "sfltake") { const s = ((S.wx && S.wx.suns) || []).filter((s) => s[4] === 2 && s[5] > 0).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0]; if (s) { craftName = null; GUIDE.target = { x: s[1] + 0.8, y: s[2] + 0.4, kind: "spot", strict: true, want: "해바라기 씨 거두기" }; farmHow = "고개 숙인 해바라기 곁으로 가서 씨를 털자"; } }   // 478장
  if (S.pos && cur.id === "fbbuild" && canCraft("꽃밭")) { const sp = nearHomeSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.2) { craftName = null; GUIDE.target = sp; farmHow = "집 앞 빈자리로 가서 일구자"; } }   // 477장
  if (S.pos && cur.id === "fbplant") { const c = myStructs().find((st) => st[1] === "꽃밭"); if (c) { craftName = null; GUIDE.target = { x: c[2] + 1.6, y: c[3] + 1.2, kind: "spot", strict: true, want: "꽃 심기" }; farmHow = "꽃밭에 꽃을 옮겨 심자"; } }   // 477장
  if (S.pos && cur.id === "jtgbuild" && canCraft("줄타기 줄") && (me.inv["장작"] || 0) >= 4 && (me.inv["끈"] || 0) >= 4) {   // 476장: 기둥 둘 사이(8m)가 비어 있는 곳
    const L = (S.balance || {})["jtg.len"] ?? 8, free = (x, y) => !(S.structs || []).some((st) => Math.abs(st[2] - x) < L / 2 + 3 && Math.abs(st[3] - y) < 4);
    if (!free(S.pos.x, S.pos.y)) { let best = GUIDE.jtgSpot && free(GUIDE.jtgSpot.x, GUIDE.jtgSpot.y) ? GUIDE.jtgSpot : null; for (let r = 6; !best && r <= 30; r += 4) for (let k = 0; k < 8 && !best; k++) { const x = S.pos.x + Math.cos(k * 0.785) * r, y = S.pos.y + Math.sin(k * 0.785) * r; if (free(x, y)) best = { x, y }; }
      if (best) { GUIDE.jtgSpot = best; craftName = null; GUIDE.target = { x: best.x, y: best.y, kind: "spot", strict: true }; farmHow = "탁 트인 곳으로 가서 줄을 매자"; } } }
  if (S.pos && cur.id === "jtgcross") { craftName = null; const L = (S.balance || {})["jtg.len"] ?? 8;   // 476장
    if (me.jtg) { const sw = me.jtg[2]; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true, want: sw > 0.08 ? "왼쪽" : sw < -0.08 ? "오른쪽" : undefined }; farmHow = `줄 위 ${Math.round(me.jtg[1] * 100)}% · ${sw > 0.08 ? "오른쪽으로 기운다! 부채를 왼쪽으로" : sw < -0.08 ? "왼쪽으로 기운다! 부채를 오른쪽으로" : "중심을 잡고 한 발 한 발"}`; }
    else { const c = (S.structs || []).filter((st) => st[1] === "줄타기 줄").sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0]; if (c) { const wx = c[2] - L / 2 - 0.8, wy = c[3] + 0.3; GUIDE.target = { x: wx, y: wy, kind: "spot", strict: true, want: dist(wx, wy, S.pos.x, S.pos.y) < 1.5 ? "줄에 오르기" : undefined }; farmHow = "서쪽 기둥에서 줄에 오르자"; } } }
  if (S.pos && cur.id === "ballplay") { craftName = null; const bl = ((S.wx && S.wx.balls) || []).filter((b) => dist(b[1], b[2], S.pos.x, S.pos.y) < 60).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];   // 475장
    if (bl) { const dx = bl[1] - S.pos.x, dy = bl[2] - S.pos.y, d = Math.hypot(dx, dy) || 1; GUIDE.target = { x: bl[1] + dx / d * 0.6, y: bl[2] + dy / d * 0.6, kind: "spot", strict: true }; farmHow = bl[3] ? "굴러가는 공을 쫓아가자" : "공으로 걸어 들어가 차자"; }
    else if (me.inv["가죽 공"]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true, want: "공 내려놓기" }; farmHow = "탁 트인 곳에 공을 내려놓자"; } }
  if (S.pos && cur.id === "momsal" && me.momSick) { craftName = null; const home = (S.structs || []).filter((st) => st[4] === me.id && ["풀 천막", "움막", "흙집", "나무집", "기와집", "텐트"].includes(st[1])).sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0];   // 474장
    if (home && dist(home[2], home[3], S.pos.x, S.pos.y) > 1.5 && dist(home[2], home[3], S.pos.x, S.pos.y) < 200) { GUIDE.target = { x: home[2] + 0.5, y: home[3] + 0.5, kind: "spot", strict: true }; farmHow = `몸살이 났다 (고단함 ${me.fatigue}). 집에 가서 쉬자`; } else farmHow = `몸살이 났다 (고단함 ${me.fatigue}). 가만히 쉬며 몸을 풀자`; }
  if (S.pos && cur.id === "nagne" && me.nagne) { craftName = null; const ng = me.nagne, R_ = (S.balance || {})["ng.reach"] ?? 4; const home = (S.structs || []).filter((st) => st[4] === me.id && ["풀 천막", "움막", "흙집", "나무집", "기와집", "텐트"].includes(st[1])).sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0] || myStructs()[0];   // 473장
    if (ng[2] === "come" || ng[2] === "ask") { if (dist(ng[0], ng[1], S.pos.x, S.pos.y) > R_ - 1) { GUIDE.target = { x: ng[0], y: ng[1] + 1.2, kind: "spot", strict: true }; farmHow = "나그네에게 다가가자"; } else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true, want: "나그네 재워 주기" }; farmHow = "하룻밤 재워 주자"; } }
    else if (ng[2] === "follow" && home) { GUIDE.target = { x: home[2] + 0.6, y: home[3] + 0.6, kind: "spot", strict: true }; farmHow = "나그네를 집으로 모시자"; }
    else if (ng[2] === "stay") farmHow = "나그네가 묵고 있다. 아침이면 길을 떠난다"; }
  if (S.pos && cur.id === "btbuild" && canCraft("부탁판")) { const sp = nearHomeSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.2) { craftName = null; GUIDE.target = sp; farmHow = "집 곁 빈자리로 가서 세우자"; } }   // 472장
  if (S.pos && cur.id === "btfill") { const c = (S.structs || []).filter((st) => st[1] === "부탁판").sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0]; if (c) { craftName = null; const r = me.bt && me.bt[1].find((r) => r[6]); GUIDE.target = { x: c[2] + 1.6, y: c[3] + 1.4, kind: "spot", strict: true, want: "부탁 들어주기" }; farmHow = r ? `${r[1]}의 쪽지: ${r[2]} ${r[3]}개 → 조가비 ${r[4]}` : "부탁판 쪽지를 살펴보자";
    const notes = (me.bt && me.bt[0] === c[0] ? me.bt[1] : (GUIDE.btNotes || [])).filter((x) => !x[5]); if (me.bt && me.bt[0] === c[0]) GUIDE.btNotes = me.bt[1];
    if (!r && notes.length) { const pick = notes.filter((x) => ITEM_RES[x[2]] || reachableItem(x[2])).sort((a, b) => (a[3] - (me.inv[a[2]] || 0)) - (b[3] - (me.inv[b[2]] || 0)))[0];   // 쪽지 물건을 모으러 간다 (자동 플레이가 판 앞에서 하루를 서 있었다)
      if (pick && (me.inv[pick[2]] || 0) < pick[3]) { const ns = nextStepFor(pick[2]); if (ns.target) { GUIDE.target = ns.target; farmHow = `${pick[1]}의 쪽지: ${pick[2]} ${me.inv[pick[2]] || 0}/${pick[3]} 모으자`; } else if (ns.craft) { craftName = ns.craft; farmHow = `${pick[1]}의 쪽지: ${pick[2]}부터 만들자`; } } } } }   // 472장
  if (S.pos && cur.id === "lonely" && (me.lonely || 0) > 0) {   // 471장: 가까운 이웃 곁으로 가서 인사
    craftName = null; const q = curPeople().filter((q) => q[0] !== me.id).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
    if (q && dist(q[1], q[2], S.pos.x, S.pos.y) < 2.5) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true, want: "인사하기" }; farmHow = `${q[5]}에게 인사하고 곁에 머물자`; }
    else if (q) { GUIDE.target = { x: q[1], y: q[2], kind: "person", pid: q[0] }; farmHow = "이웃을 찾아가 말이라도 걸어 보자"; }
    else farmHow = "곁에 아무도 없다. \"야호-!\" 외쳐 사람을 찾아보자";
  }
  if (S.pos && cur.id === "dovebuild" && canCraft("비둘기장")) { const sp = nearHomeSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.2) { craftName = null; GUIDE.target = sp; farmHow = "집 곁 빈자리로 가서 세우자"; } }   // 469장
  if (S.pos && (cur.id === "dovefeed" || cur.id === "dovesend")) { const c = myStructs().find((st) => st[1] === "비둘기장"); if (c) { craftName = null; const seed = ["조", "쌀", "보리", "메밀"].find((k) => me.inv[k]); const want = cur.id === "dovesend" ? "비둘기 날리기" : "모이 뿌리기"; if (cur.id === "dovesend" && !(me.doveTo || []).length) { const q = curPeople().filter((q) => q[0] !== me.id).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0]; if (q && dist(q[1], q[2], S.pos.x, S.pos.y) < 2.5) GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true, want: "인사하기" }; else if (q) GUIDE.target = { x: q[1], y: q[2], kind: "person", pid: q[0] }; farmHow = "비둘기는 아는 사람에게만 날아간다. 이웃과 먼저 인사해 이름을 알자"; } else if (cur.id === "dovefeed" && !seed) { const st = myStructs().find((x) => x[1] === "창고" && ["조", "쌀", "보리", "메밀"].some((k) => (x[5] || {})[k])); if (st) { GUIDE.fetch = [["조", "쌀", "보리", "메밀"].find((k) => (st[5] || {})[k]), 1]; GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "만들 재료" }; farmHow = "창고에서 모이로 뿌릴 곡식을 꺼내자"; } else farmHow = "모이로 뿌릴 조·쌀·보리·메밀을 구하자"; } else { GUIDE.target = { x: c[2] + 1.6, y: c[3] + 1.4, kind: "spot", strict: true, want }; farmHow = cur.id === "dovesend" ? "아는 사람에게 비둘기를 날려 보내자" : "비둘기장 앞에 모이를 뿌리자"; } } }
  if (S.pos && cur.id === "mia" && me.mia) {   // 468장: 울음소리 쪽으로 가서 손잡고, 부모에게
    craftName = null; const mm = me.mia;
    if (mm[0] === "lost") { const R_ = (S.balance || {})["mia.reach"] ?? 2.5; if (dist(mm[3], mm[4], S.pos.x, S.pos.y) <= R_ - 0.5) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true, want: "손잡아 주기" }; farmHow = `우는 ${mm[1]}의 손을 잡아 주자`; } else { GUIDE.target = { x: mm[3], y: mm[4], kind: "spot", strict: true }; farmHow = `${mm[6]}쪽 ${mm[5]}m에서 아이 울음소리. 가 보자`; } }
    else { GUIDE.target = { x: mm[3], y: mm[4], kind: "spot", strict: true }; farmHow = `${mm[1]}을(를) ${mm[2]}에게 데려다주자 (${mm[5]}m)`; }
  }
  if (S.pos && cur.id === "chambit" && me.inv["참빗"] && (me.lice || 0) > 0) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true, want: "참빗으로 머리 빗기" }; farmHow = "참빗으로 머리를 빗어 이를 잡자"; }   // 467장
  if (S.pos && cur.id === "pblaunch" && me.inv["종이배"]) { craftName = null; const sp = riverSpot(S.pos.y); GUIDE.target = { x: sp.x, y: sp.y, kind: "spot", strict: true, want: "종이배 띄우기" }; farmHow = "강가로 가서 종이배를 띄우자"; }   // 466장
  if (S.pos && cur.id === "ssbuild" && canCraft("시소")) { const sp = nearHomeSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.2) { craftName = null; GUIDE.target = sp; farmHow = "집 곁 빈자리로 가서 놓자"; } }   // 465장
  if (S.pos && cur.id === "ssride") {   // 465장: 시소에 앉아 기다린다, 꿈쩍 않으면 짐을 내려놓는다
    craftName = null; const b = myStructs().find((st) => st[1] === "시소") || (S.structs || []).filter((st) => st[1] === "시소").sort((a, c) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(c[2], c[3], S.pos.x, S.pos.y))[0];
    if (me.ss) GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true };   // 앉은 채 기다린다 (자리를 뜨면 내린다)
    if (me.ss && me.ss[0] === 2) farmHow = "가방이 무거워 꿈쩍도 않는다. 짐을 내려놓고 다시 타자";
    else if (me.ss) farmHow = me.ss[0] === 1 ? `${me.ss[1]}와(과) 콩닥콩닥 오르내리자` : "건너편에 누가 앉으러 오길 기다리자";
    else if (b) { GUIDE.target = { x: b[2] - 0.6, y: b[3] + 0.2, kind: "spot", strict: true, want: "시소 타기" }; farmHow = "시소에 앉자"; }
  }
  if (S.pos && cur.id === "riddle") {   // 464장: 곁 주민에게 가서 내 달라고, 내면 답을 고른다
    craftName = null;
    if (me.riddle) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "답: ", strict: true }; farmHow = "곰곰이 생각해 답을 고르자"; }
    else { const R_ = (S.balance || {})["rdl.r"] ?? 3, q = curPeople().filter((q) => q[0] !== S.me.id && !(me.rdlToday || []).includes(q[0])).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
      if (q && dist(q[1], q[2], S.pos.x, S.pos.y) < R_ - 0.8) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "수수께끼", strict: true }; farmHow = "수수께끼 하나 내 달라고 하자"; }
      else if (q) { GUIDE.target = { x: q[1], y: q[2], kind: "person", pid: q[0] }; farmHow = "주민에게 가자"; } }
  }
  if (S.pos && cur.id === "singshow" && (me.inv["마이크"] || me.sing)) {   // 462장: 노래자랑이 열렸으면 부르고, 아니면 사람 많은 곳에서 연다
    craftName = null; const R_ = (S.balance || {})["sing.r"] ?? 10, need = (S.balance || {})["sing.min"] ?? 2;
    const others = curPeople().filter((q) => q[0] !== S.me.id);
    if (me.sing && !me.sing[4]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "노래 부르기", strict: true }; farmHow = "무대에 올라 노래를 부르자"; }
    else if (me.sing) farmHow = "손뼉 치며 결과를 기다리자";
    else if (others.filter((q) => dist(q[1], q[2], S.pos.x, S.pos.y) <= R_ - 2).length >= need) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "노래자랑 열기", strict: true }; farmHow = "마이크를 들자"; }
    else { const hub = others.map((q) => [q, others.filter((r) => dist(r[1], r[2], q[1], q[2]) <= R_ - 3).length]).sort((a, b) => b[1] - a[1] || dist(a[0][1], a[0][2], S.pos.x, S.pos.y) - dist(b[0][1], b[0][2], S.pos.x, S.pos.y))[0]; if (hub) { GUIDE.target = { x: hub[0][1], y: hub[0][2], kind: "person", pid: hub[0][0] }; farmHow = "사람들이 모인 곳으로 가자"; } else farmHow = "노래 들어 줄 이웃이 보이지 않는다"; }
  }
  if (S.pos && cur.id === "cranejar" && me.inv["종이학"]) { const h = homeStruct(); if (h) { craftName = null; const R_ = ((S.balance || {})["crane.reach"] ?? 4) - 1.2; GUIDE.target = dist(h[2], h[3], S.pos.x, S.pos.y) > R_ ? { x: h[2] + 1.5, y: h[3] + 1.0, kind: "spot", strict: true } : { x: S.pos.x, y: S.pos.y, kind: "spot", want: "학병에 넣기", strict: true }; farmHow = "처마 밑 학병에 넣자"; } }   // 461장
  if (S.pos && cur.id === "orgplay" && me.inv["오르골"] && !(me.orgLeft > 0)) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "오르골 태엽 감기", strict: true }; farmHow = "끼릭끼릭 태엽을 감자"; }   // 460장
  if (S.pos && cur.id === "ttakplay" && (me.inv["딱지"] || me.inv["왕딱지"])) {   // 459장: 가장 가까운 사람에게 가서 한 판
    craftName = null; const q = curPeople().filter((q) => q[0] !== S.me.id).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
    if (q && dist(q[1], q[2], S.pos.x, S.pos.y) < ((S.balance || {})["ttak.r"] ?? 3) - 0.8) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "딱지치기", strict: true }; farmHow = "짝! 내리쳐 넘기자"; }
    else if (q) { GUIDE.target = { x: q[1], y: q[2], kind: "person", pid: q[0] }; farmHow = "딱지 칠 사람에게 가자"; }
    else farmHow = "딱지 칠 사람이 보이지 않는다";
  }
  if (S.pos && cur.id === "handwarm" && me.inv["손난로"] && !(me.handLeft > 0)) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "손난로 흔들기", strict: true }; farmHow = "탁탁 흔들어 데우자"; }   // 458장
  if (S.pos && cur.id === "coillight" && me.inv["모기향"]) {   // 457장: 불씨가 있으면 선 자리에, 없으면 불가로
    craftName = null;
    if (S.wx && ["rain", "storm"].includes(S.wx.w)) farmHow = "비가 그치면 피우자";
    else if (me.coilCan) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "모기향 피우기", strict: true }; farmHow = "선 자리에 꽂고 불을 붙이자"; }
    else { const f = nearFire(400, true); if (f) { GUIDE.target = { x: f[1] + 1.5, y: f[2] + 0.5, kind: "spot", strict: true }; farmHow = "불씨를 얻으러 모닥불 곁으로"; } else farmHow = "불씨(횃불·부싯돌)가 있어야 붙인다"; }
  }
  if (S.pos && cur.id === "cardgive" && me.inv["명함"]) {   // 456장: 아직 내 명함이 없는 가장 가까운 사람에게
    craftName = null; const to = new Set(me.cardTo || []), q = curPeople().filter((q) => q[0] !== S.me.id && !to.has(q[0])).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
    if (q && dist(q[1], q[2], S.pos.x, S.pos.y) < ((S.balance || {})["card.reach"] ?? 3.5) - 1) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "명함 건네기", strict: true }; farmHow = "두 손으로 명함을 건네자"; }
    else if (q) { GUIDE.target = { x: q[1], y: q[2], kind: "person", pid: q[0] }; farmHow = "명함을 건넬 사람에게 가자"; }
    else farmHow = "명함을 건넬 사람이 보이지 않는다";
  }
  if (S.pos && cur.id === "cofdrink" && me.inv["보리 커피"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "보리 커피 마시기", strict: true }; farmHow = "따끈할 때 마시자"; }   // 455장
  if (S.pos && cur.id === "cofdrink" && !me.inv["보리 커피"] && !me.inv["물 토기"] && me.inv["토기"]) { craftName = null; const rs = riverSpot(S.pos.y); if (rs) { GUIDE.target = rs; farmHow = "강가에서 토기에 물을 긷자"; } }
  if (S.pos && cur.id === "bqgive") {   // 454장: 묶고, 짝(없으면 가장 가까운 이웃)에게 건넨다
    craftName = null;
    if (!me.inv["꽃다발"]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "꽃다발 묶기", strict: true }; farmHow = "꽃을 모아 끈으로 묶자"; }
    else { const ppl = curPeople().filter((q) => q[0] !== S.me.id), q = (me.spouse && me.spouse[2] && ppl.find((q) => q[0] === me.spouse[0])) || ppl.sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
      if (q) { GUIDE.target = { x: q[1], y: q[2], kind: "person", pid: q[0], want: "꽃다발" }; farmHow = `${me.spouse && q[0] === me.spouse[0] ? "짝" : "이웃"}에게 꽃다발을 건네자`; } else farmHow = "건넬 사람이 보이지 않는다"; }
  }
  if (S.pos && cur.id === "matspread" && me.inv["돗자리"]) {   // 453장: 맑은 낮, 트인 풀밭(집·불 곁)에 편다
    craftName = null;
    if ((S.wx && ["rain", "storm"].includes(S.wx.w)) || m.night || (m.dark || 0) > 0.3) farmHow = "맑은 낮에 펴자";
    else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "돗자리 펴기", strict: true }; farmHow = "여기 돗자리를 펴자"; }
  }
  if (S.pos && cur.id === "ringgive" && me.inv["쌍가락지"] && me.spouse && me.spouse[2]) {   // 452장: 짝 곁으로 가서 끼워 준다
    craftName = null; const q = curPeople().find((q) => q[0] === me.spouse[0]);
    if (q && dist(q[1], q[2], S.pos.x, S.pos.y) < ((S.balance || {})["ring.reach"] ?? 3) - 0.8) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "가락지 끼워 주기", strict: true }; farmHow = "짝의 손가락에 가락지를 끼워 주자"; }
    else if (q) { GUIDE.target = { x: q[1], y: q[2], kind: "person", pid: q[0] }; farmHow = "짝 곁으로 가자"; }
    else farmHow = "짝이 보이지 않는다. 함께 있을 때 끼워 주자";
  }
  if (S.pos && (cur.id === "hwamake" || cur.id === "hwawater")) {   // 451장: 화분을 문가에 놓고, 물 토기를 들고 가 물 주기
    const h = myStructs().find((st) => recipes[st[1]] && recipes[st[1]].home), R_ = ((S.balance || {})["hwa.reach"] ?? 4) - 1;
    if (h && cur.id === "hwamake" && me.inv["화분"]) { craftName = null; if (dist(h[2], h[3], S.pos.x, S.pos.y) < R_) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "화분 놓기", strict: true }; farmHow = "문가 볕 드는 자리에 화분을 놓자"; } else { GUIDE.target = { x: h[2] + 1.5, y: h[3] + 1.5, kind: "spot" }; farmHow = "화분을 놓을 집으로 가자"; } }
    else if (h && cur.id === "hwawater" && me.hwa) {
      craftName = null;
      if (me.inv["물 토기"]) { if (dist(h[2], h[3], S.pos.x, S.pos.y) < R_) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "화분에 물 주기", strict: true }; farmHow = "화분에 물을 주자"; } else { GUIDE.target = { x: h[2] + 1.5, y: h[3] + 1.5, kind: "spot" }; farmHow = "물 토기를 들고 화분으로 가자"; } }
      else if (me.inv["토기"]) { const rs = riverSpot(S.pos.y); if (rs) { GUIDE.target = rs; farmHow = "강가에서 토기에 물을 긷자"; } }
      else farmHow = "물 길을 토기부터 마련하자";
    }
  }
  if (S.pos && cur.id === "bubblow" && me.inv["비눗물"]) {   // 450장: 사람들 곁으로 가서 분다
    craftName = null; const ppl = curPeople().filter((q) => q[0] !== S.me.id).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y)), q = ppl[0], R_ = ((S.balance || {})["bub.r"] ?? 10);
    if (S.wx && ["rain", "storm"].includes(S.wx.w)) farmHow = "비가 그치면 불자";
    else if (!q || dist(q[1], q[2], S.pos.x, S.pos.y) < R_ - 2 || dist(q[1], q[2], S.pos.x, S.pos.y) > 120) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "비눗방울 불기", strict: true }; farmHow = "후~ 비눗방울을 불자"; }
    else { GUIDE.target = { x: q[1], y: q[2], kind: "spot" }; farmHow = "사람들 곁으로 가서 불자"; }
  }
  if (S.pos && cur.id === "pghang" && me.inv["풍경"]) {   // 449장: 내 집 곁으로 가서 단다
    craftName = null; const h = myStructs().find((st) => recipes[st[1]] && recipes[st[1]].home);
    if (!h) farmHow = "풍경을 달 내 집이 없다. 집부터 짓자";
    else if (dist(h[2], h[3], S.pos.x, S.pos.y) < ((S.balance || {})["pg.reach"] ?? 4) - 1) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "풍경 달기", strict: true }; farmHow = "처마 끝에 풍경을 달자"; }
    else { GUIDE.target = { x: h[2] + 1.5, y: h[3] + 1.5, kind: "spot" }; farmHow = "풍경을 달 집으로 가자"; }
  }
  if (S.pos && cur.id === "xmasdeco" && me.inv["한지"]) {   // 448장: 집에서 가까운 소나무를 꾸민다
    craftName = null; const h = myStructs().find((st) => recipes[st[1]] && recipes[st[1]].home), ox = h ? h[2] : S.pos.x, oy = h ? h[3] : S.pos.y, done = new Set(((S.wx && S.wx.xmasTrees) || []).map((t) => t[0]));
    let best = null, bd = 1e9; for (const [, rs] of S.buckets) for (const r of rs) { if (!isPineTree(r) || done.has(r.id) || waspActive(r)) continue; const d = dist(r.x, r.y, ox, oy) + dist(r.x, r.y, S.pos.x, S.pos.y) * 0.3; if (d < bd) { bd = d; best = r; } }
    if (!best) farmHow = "둘레에 소나무가 안 보인다. 길을 나서면 소나무 숲이 있다";
    else { GUIDE.target = { x: best.x, y: best.y, kind: "tree", id: best.id, want: "트리 꾸미기", strict: true }; farmHow = dist(best.x, best.y, S.pos.x, S.pos.y) < 3 ? "한지를 오려 소나무에 사슬과 별을 달자" : "꾸밀 소나무로 가자"; }
  }
  if (S.pos && cur.id === "xmasgift" && me.inv["선물 꾸러미"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "선물 꾸러미 풀기", strict: true }; farmHow = "꾸러미를 풀어 보자"; }
  if (S.pos && cur.id === "babyfeed" && me.baby && me.baby[0]) {   // 447장
    craftName = null; const fd = ["우유", "조 죽", "호박죽", "쌀밥"].find((k) => me.inv[k]), h = myStructs().find((st) => recipes[st[1]] && recipes[st[1]].home);
    if (!fd) farmHow = "아기 먹일 우유나 죽을 마련하자 (조 죽: 조 + 물)";
    else if (me.babyNear) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "먹이기", strict: true }; farmHow = `${me.baby[0]}에게 ${fd}을(를) 떠먹이자`; }
    else if (h) { GUIDE.target = { x: h[2] + 1.5, y: h[3] + 2, kind: "spot" }; farmHow = "아기가 있는 집으로 가자"; }
  }
  if (S.pos && cur.id === "planefly" && me.inv["경비행기"] && !m.night) {   // 446장: 트인 들판을 찾아가 뜬다
    craftName = null;
    if (S.wx && ["rain", "storm", "snow"].includes(S.wx.w)) farmHow = "비바람엔 못 뜬다. 날이 개면 뜨자. 그동안 하던 일을 하자";
    else if (me.planeOk) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "경비행기로", strict: true }; farmHow = "여기서 뜨자. 부르릉!"; }
    else if (typeof cellAt === "function") { let best = null, bd = 1e9; const ok = (x, y) => [TERRAIN.m, TERRAIN.g].includes(cellAt(x, y)); for (let r = 10; r <= 200 && !best; r += 10) for (let k = 0; k < 16; k++) { const a = k * Math.PI / 8, x = S.pos.x + Math.cos(a) * r, y = S.pos.y + Math.sin(a) * r; if (ok(x, y) && [0, 1, 2, 3, 4, 5, 6, 7].every((j) => ok(x + Math.cos(j * Math.PI / 4) * 13, y + Math.sin(j * Math.PI / 4) * 13))) { const d = dist(x, y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = { x, y, kind: "spot" }; } } } if (best) { GUIDE.target = best; farmHow = "둘레가 트인 너른 들판으로 가자"; } }
  }
  if (S.pos && cur.id === "bmulfind") { craftName = null; const h = (me.bmulHints || []).slice().sort((a, b) => dist(a[2] + Math.cos(a[4]) * a[5], a[3] + Math.sin(a[4]) * a[5], S.pos.x, S.pos.y) - dist(b[2] + Math.cos(b[4]) * b[5], b[3] + Math.sin(b[4]) * b[5], S.pos.x, S.pos.y))[0]; if (me.bmulHere) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "보물 파기", strict: true }; farmHow = "여기다! 파 보자"; } else if (h) { GUIDE.target = { x: h[2] + Math.cos(h[4]) * h[5], y: h[3] + Math.sin(h[4]) * h[5], kind: "spot", strict: true }; farmHow = h[1]; } }   // 445장
  if (S.pos && cur.id === "bmulhide" && me.inv["보물쪽지"]) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "보물 숨기기", strict: true }; farmHow = "여기 묻자"; }   // 445장
  if (S.pos && cur.id === "jrjump" && me.inv["줄넘기"]) { craftName = null; if ((me.stamina || 0) >= ((S.balance || {})["jr.stamina"] ?? 15)) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "줄넘기", strict: true }; farmHow = "여기서 줄넘기를 넘자"; } else farmHow = "기력이 차면 넘자. 그동안 하던 일을 하자"; }   // 444장
  if (S.pos && cur.id === "dosieat" && me.inv["도시락"]) {   // 443장: 집·불에서 멀리 나가 낮에 먹는다
    craftName = null; const dark = ((S.snaps[S.snaps.length - 1] || {}).dark || 0);
    if (dark >= 0.3) farmHow = "낮에 멀리 일하러 나가서 열자. 그동안 하던 일을 하자";
    else if (me.dosiOut) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "도시락", strict: true }; farmHow = "여기서 도시락을 열자. 들밥이다!"; }
    else if (backTo) { const far = ((S.balance || {})["dosi.far"] ?? 40) + 12, a = Math.atan2(S.pos.y - backTo[3], S.pos.x - backTo[2]) || 0.7; GUIDE.target = { x: backTo[2] + Math.cos(a) * far, y: backTo[3] + Math.sin(a) * far, kind: "spot" }; farmHow = "집·불에서 멀리 들로 나가자"; }
  }
  if (S.pos && cur.id === "gunshoot" && GUIDE.target && GUIDE.target.kind === "animal" && dist(GUIDE.target.x, GUIDE.target.y, S.pos.x, S.pos.y) < ((S.balance || {})["gun.range"] ?? 25) * 0.7 && !(me.gunWait > 0)) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "엽총", strict: true }; farmHow = "멈춰 서서 겨누고 쏘자. 탕!"; }   // 442장
  if (S.pos && cur.id === "pysbuild" && canCraft("평상")) { const sp = nearHomeSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.2) { craftName = null; GUIDE.target = sp; farmHow = "집 곁 빈자리로 가서 놓자"; } }   // 441장
  if (S.pos && cur.id === "pyschat") { const b = myStructs().find((st) => st[1] === "평상"); if (b) { craftName = null; GUIDE.target = { x: b[2] + 1.0, y: b[3] + 0.6, kind: "spot", strict: true }; farmHow = ((S.snaps[S.snaps.length - 1] || {}).dark || 0) < 0.3 ? "해 질 녘까지 평상에 앉아 쉬자. 해 지면 이웃이 모여든다" : "평상에 앉아 이웃을 기다리자"; } }   // 441장
  if (S.pos && cur.id === "capbuild" && canCraft("타임캡슐")) { const sp = nearHomeSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.2) { craftName = null; GUIDE.target = sp; farmHow = "집 곁 빈자리로 가서 묻자"; } }   // 436장
  if (S.pos && (cur.id === "capseal" || cur.id === "capopen")) { const cp = myStructs().find((st) => st[1] === "타임캡슐"); craftName = null; if (cp) { const op = (cp[5] || {})["봉"] || 0; if (!op) { GUIDE.target = { x: cp[2], y: cp[3], kind: "struct", want: Object.keys(cp[5] || {}).some((k) => k.startsWith("물건:")) ? "타임캡슐 봉하기" : "타임캡슐에" }; farmHow = "소중한 것을 넣고 봉하자"; } else if ((S.clockDay || 0) >= op) { GUIDE.target = { x: cp[2], y: cp[3], kind: "struct", want: "타임캡슐 열기" }; farmHow = "날이 찼다. 그때의 나를 만나러 가자"; } else farmHow = `${op - (S.clockDay || 0)}일 뒤에 연다. 그동안 하던 일을 하자`; } }
  if (S.pos && cur.id === "avasafe" && !(S.ls || []).some((q) => !q[3])) { craftName = null; farmHow = "눈 쌓인 벼랑 밑을 지날 땐 위를 살피자. 그동안 하던 일을 하자"; }   // 435장
  if (S.pos && cur.id === "slidesafe" && !(S.ls || []).some((q) => !q[3])) { craftName = null; farmHow = "큰비가 오래 오면 벼랑 밑을 조심하자. 그동안 하던 일을 하자"; }
  if (S.pos && cur.id === "ibullay") { const h = homeStruct(); if (h) { craftName = null; GUIDE.target = { x: h[2], y: h[3], kind: "struct", want: "이불 펴기" }; farmHow = "집으로 가서 이불을 펴자"; } }
  if (S.pos && cur.id === "hoebyeok") { const h = homeStruct(); if (h) { craftName = null; GUIDE.target = { x: h[2], y: h[3], kind: "struct", want: "회칠" }; farmHow = "집으로 가서 벽에 회칠하자"; } }
  if (S.pos && cur.id === "changho") { const h = homeStruct(); if (h) { craftName = null; GUIDE.target = { x: h[2], y: h[3], kind: "struct", want: "창호지" }; farmHow = "집으로 가서 창호지를 바르자"; } }
  if (S.pos && cur.id === "jumakmake" && canCraft("주막")) {   // 주막 자리: 집 곁 빈 마당
    const h = homeStruct(), sp = h && openSpot(h[2], h[3]);
    if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.2) { GUIDE.target = sp; craftName = null; farmHow = "주막 지을 빈터로"; }
  }
  if (S.pos && (cur.id === "jumakstock" || cur.id === "jumaktake")) {   // 주막: 상 차리고 돈궤 챙기기 (손님을 기다릴 땐 주막 곁에서)
    const jm = myStructs().find((st) => st[1] === "주막");
    if (jm) { craftName = null; const coins = (jm[5] || {})["조가비"]; GUIDE.target = cur.id === "jumakstock" ? { x: jm[2], y: jm[3], kind: "struct", want: "차림 올리기" } : coins ? { x: jm[2], y: jm[3], kind: "struct", want: "조가비" } : { x: jm[2] + 2.5, y: jm[3] + 2, kind: "spot", strict: true }; farmHow = cur.id === "jumaktake" && !coins ? "길손이 들기를 기다리자" : "주막으로"; }
  }
  if (S.pos && cur.id === "ropebind") {   // 포승줄: 가장 가까운 수배 도둑에게
    craftName = null;
    let bd = 300, who = null; for (const q of curPeople()) { if (q[0] === me.id || !(q[4] & 2048) || (q[4] & 4096)) continue; const d = dist(q[1], q[2], S.pos.x, S.pos.y); if (d < bd) { bd = d; who = q; } }
    const h = homeStruct();
    if (who) { GUIDE.target = { x: who[1], y: who[2], kind: "person", pid: who[0], want: "포승줄로 묶기" }; farmHow = "도둑에게 살금살금 다가가 묶자"; }
    else if (h) { GUIDE.target = { x: h[2] + 2, y: h[3] + 2, kind: "spot", strict: true }; farmHow = "도둑이 들키기를 기다리자 (밤에 불가를 지키자)"; }
  }
  if (S.pos && cur.id === "cattame") {   // 고양이: 들고양이에게 물고기를 (없으면 강에서 낚아 온다)
    const ct = (S.ct || []).filter((c) => c[3] == null).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
    const food = ["물고기", "구운 물고기", "생고기"].some((f) => me.inv[f]);
    if (ct && food) { craftName = null; GUIDE.target = { x: ct[1], y: ct[2], kind: "spot", want: "고양이에게" }; farmHow = "살금살금 다가가 물고기를 건네자"; }
    else if (ct) { craftName = null; farmHow = "고양이에게 줄 물고기나 고기를 구하자"; }
    else { craftName = null; const st = myStructs().find((s) => s[1] === "창고"); if (st) { GUIDE.target = { x: st[2] + 2, y: st[3] + 2, kind: "spot", strict: true }; farmHow = "창고에 쥐가 꾀면 들고양이가 찾아온다"; } }
  }
  if (S.pos && (cur.id === "cottonsow" || cur.id === "cottonharvest")) {   // 목화: 빈 밭에 심고, 다 자라면 거둔다
    const fields = myStructs().filter((st) => st[1] === "밭"), cf = fields.find((st) => (st[5] || {})["목화씨"]), empty = fields.find((st) => !fieldCrop(st[5] || {}));
    craftName = null;
    if (cur.id === "cottonsow") { if (!me.inv["목화씨"]) { GUIDE.done.delete("cottonseed"); farmHow = "목화씨를 먼저 구하자"; } else if (empty) { GUIDE.target = { x: empty[2], y: empty[3], kind: "struct", want: "목화씨" }; farmHow = "빈 밭에 목화씨를 심자"; } else farmHow = "빈 밭이 없다. 거두거나 새 밭을 일구자"; }
    else if (cf) { const fd = cf[5] || {}; if ((fd["자람"] || 0) >= 100) { GUIDE.target = { x: cf[2], y: cf[3], kind: "struct", want: "목화 거두기" }; farmHow = "목화가 하얗게 터졌다. 거두자"; } else { GUIDE.target = { x: cf[2] + 2.5, y: cf[3] + 2.0, kind: "spot", strict: true }; farmHow = `목화가 자라는 중 (${Math.floor(fd["자람"] || 0)}%) · 마르면 물을 대자`; } }
    else GUIDE.done.delete("cottonsow");
  }
  if (S.pos && (cur.id === "molecatch" || (cur.id === "pinwheel" && me.inv["바람개비"]))) {   // 두더지: 든 밭으로, 바람개비는 아직 안 꽂은 내 밭으로
    const fields = myStructs().filter((st) => st[1] === "밭"), f = cur.id === "molecatch" ? fields.find((st) => (st[5] || {})["두더지"]) : fields.find((st) => !(st[5] || {})["바람개비"]);
    craftName = null;
    if (f) { GUIDE.target = { x: f[2], y: f[3], kind: "struct", want: cur.id === "molecatch" ? "두더지" : "바람개비" }; farmHow = cur.id === "molecatch" ? "두더지 든 밭으로 가 굴을 파자" : "밭에 바람개비를 꽂자"; }
  }
  if (S.pos && cur.id === "mukgam") {   // 멱감기: 가까운 강가로 (물이 불었으면 기다린다)
    craftName = null;
    if (S.wx && (S.wx.flood || 0) >= ((S.balance || {})["muk.flood"] ?? 0.5)) farmHow = "강물이 불었다. 물이 빠지길 기다리자";
    else { GUIDE.target = Object.assign(riverSpot(S.pos.y), { kind: "spot", want: "멱 감기" }); farmHow = "강가에서 멱을 감자"; }
  }
  if (S.pos && (cur.id === "melonsow" || cur.id === "melonharvest" || cur.id === "wondu")) {   // 참외: 빈 밭에 심고, 곁에 원두막, 익으면 거둔다
    const fields = myStructs().filter((st) => st[1] === "밭"), mf = fields.find((st) => (st[5] || {})["참외씨"]), empty = fields.find((st) => !fieldCrop(st[5] || {}));
    if (cur.id === "melonsow") { craftName = null; if (!me.inv["참외씨"]) { GUIDE.done.delete("melonseed"); farmHow = "참외씨를 먼저 구하자"; } else if (empty) { GUIDE.target = { x: empty[2], y: empty[3], kind: "struct", want: "참외씨" }; farmHow = "빈 밭에 참외씨를 심자"; } else farmHow = "빈 밭이 없다. 거두거나 새 밭을 일구자"; }
    else if (cur.id === "wondu") { const f = mf || fields[0]; if (f && dist(f[2], f[3], S.pos.x, S.pos.y) > 6) { craftName = null; GUIDE.target = { x: f[2] + 4, y: f[3] + 3, kind: "spot", strict: true }; farmHow = "참외밭 곁으로 가서 원두막을 짓자"; } }
    else if (mf) { craftName = null; const fd = mf[5] || {}; if ((fd["자람"] || 0) >= 100) { GUIDE.target = { x: mf[2], y: mf[3], kind: "struct", want: "참외 거두기" }; farmHow = "참외가 노랗게 익었다. 거두자"; } else { GUIDE.target = { x: mf[2] + 2.5, y: mf[3] + 2.0, kind: "spot", strict: true }; farmHow = `참외가 크는 중 (${Math.floor(fd["자람"] || 0)}%) · 마르면 물을 대자`; } }
    else if (cur.id === "melonharvest") GUIDE.done.delete("melonsow");
  }
  if (S.pos && (cur.id === "hobaksow" || cur.id === "hobakharvest" || cur.id === "hobakjuk")) {   // 호박: 빈 밭에 심고, 익으면 거두고, 쌀과 함께 죽을 쑨다
    const fields = myStructs().filter((st) => st[1] === "밭"), hf = fields.find((st) => (st[5] || {})["호박씨"]), empty = fields.find((st) => !fieldCrop(st[5] || {}));
    if (cur.id === "hobaksow") { craftName = null; if (!me.inv["호박씨"]) { GUIDE.done.delete("hobakseed"); farmHow = "호박씨를 먼저 구하자"; } else if (empty) { GUIDE.target = { x: empty[2], y: empty[3], kind: "struct", want: "호박씨" }; farmHow = "빈 밭에 호박씨를 심자"; } else farmHow = "빈 밭이 없다. 거두거나 새 밭을 일구자"; }
    else if (cur.id === "hobakjuk") { if (me.inv["호박죽"]) { craftName = null; farmHow = "가방에서 호박죽을 먹자"; } else if (!me.inv["호박"]) { const st = myStructs().find((x) => x[1] === "창고" && (x[5] || {})["호박"]); craftName = null; if (st) { GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "호박 꺼내" }; farmHow = "창고에 둔 호박을 꺼내 오자"; } else GUIDE.done.delete("hobakharvest"); } else if (!me.inv["쌀"]) { const st = myStructs().find((x) => x[1] === "창고" && (x[5] || {})["쌀"]); craftName = null; if (st) { GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "쌀 꺼내" }; farmHow = "창고에 둔 쌀을 꺼내 오자"; } else farmHow = "쌀이 없다. 논에서 벼를 거두자"; } }
    else if (hf) { craftName = null; const fd = hf[5] || {}; if ((fd["자람"] || 0) >= 100) { GUIDE.target = { x: hf[2], y: hf[3], kind: "struct", want: "호박 거두기" }; farmHow = "호박이 누렇게 익었다. 거두자"; } else { GUIDE.target = { x: hf[2] + 2.5, y: hf[3] + 2.0, kind: "spot", strict: true }; farmHow = `호박이 크는 중 (${Math.floor(fd["자람"] || 0)}%) · 마르면 물을 대자`; } }
    else if (cur.id === "hobakharvest") GUIDE.done.delete("hobaksow");
  }
  if (S.pos && cur.id === "frogcatch") {   // 개구리: 개구리가 가장 많은 내 논으로
    const f = myStructs().filter((st) => st[1] === "논" && ((st[5] || {})["개구리"] || 0) > 0).sort((a, b) => (b[5]["개구리"] || 0) - (a[5]["개구리"] || 0))[0];
    if (f) { craftName = null; GUIDE.target = { x: f[2], y: f[3], kind: "struct", want: "개구리 잡기" }; farmHow = "논두렁 개구리를 덮쳐 잡자"; }
  }
  if (S.pos && cur.id === "bureom") {   // 부럼: 밤·도토리가 있으면 그 자리에서 깨문다
    craftName = null;
    if (((me.inv["밤"] || 0) + (me.inv["도토리"] || 0) + (me.inv["개암"] || 0)) < ((S.balance || {})["bureom.need"] ?? 2)) {
      const st = myStructs().find((s) => s[1] === "창고" && (((s[5] || {})["밤"] || 0) + ((s[5] || {})["도토리"] || 0)) > 0);
      if (st) { GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: (st[5] || {})["밤"] ? "밤 꺼내" : "도토리 꺼내" }; farmHow = "창고에 둔 밤·도토리를 꺼내자"; }
      else farmHow = "깨물 밤·도토리가 없다. 가을에 모아 두자";
    } else farmHow = "부럼을 딱! 깨물자";
  }
  if (S.pos && cur.id === "sikhye" && me.inv["식혜"]) { craftName = null; farmHow = "식혜를 마시자"; }
  if (S.pos && cur.id === "daseulsoup" && me.inv["다슬기국"]) { craftName = null; farmHow = "다슬기국을 먹자 (가방에서 먹기)"; }
  if (S.pos && cur.id === "daseulsoup" && !me.inv["다슬기국"] && (me.inv["다슬기"] || 0) < 4) GUIDE.done.delete("daseulpick");
  if (S.pos && cur.id === "daseulpick") {   // 다슬기: 강가로 (물이 불었으면 기다린다)
    craftName = null;
    if (S.wx && (S.wx.flood || 0) >= ((S.balance || {})["muk.flood"] ?? 0.5)) farmHow = "강물이 불었다. 물이 빠지길 기다리자";
    else { GUIDE.target = Object.assign(riverSpot(S.pos.y), { kind: "spot", want: "다슬기" }); farmHow = "강가 돌 밑을 더듬어 다슬기를 줍자"; }
  }
  if (S.pos && cur.id === "mulsu") {   // 물수제비: 돌이 없으면 돌부터, 있으면 강가로
    craftName = null;
    if (!me.inv["돌"]) { let best = null, bd = 400; for (const [, rs] of S.buckets) for (const r of rs) { if (r.kind !== "stone" || r.amt < 1) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } } if (best) { GUIDE.target = { x: best.x, y: best.y, kind: "stone", id: best.id }; farmHow = "납작한 돌을 줍자"; } }
    else if (S.wx && (S.wx.flood || 0) >= ((S.balance || {})["muk.flood"] ?? 0.5)) farmHow = "강물이 불었다. 물이 잔잔해지길 기다리자";
    else { GUIDE.target = Object.assign(riverSpot(S.pos.y), { kind: "spot", want: "물수제비" }); farmHow = "강가에서 돌을 물낯에 비스듬히 던지자"; }
  }
  if (S.pos && cur.id === "sebae") {   // 설날: 아직 세배 안 한 가장 가까운 이웃 곁으로
    let best = null, bd = 400; for (const q of curPeople()) { if (q[0] === me.id || (me.seolBowed || []).includes(q[0]) || (q[4] & 2)) continue; const d = dist(q[1], q[2], S.pos.x, S.pos.y); if (d < bd) { bd = d; best = q; } }
    craftName = null;
    if (best) { GUIDE.target = { x: best[1], y: best[2], kind: "person", pid: best[0], want: "세배하기" }; farmHow = "이웃 곁에 가서 큰절을 올리자"; }
    else farmHow = "세배할 이웃이 안 보인다. 마을이나 열차 칸 곁으로 가 보자";
  }
  if (S.pos && cur.id === "baljaread") {   // 발자국: 내 것이 아닌 가장 가까운 발자국 곁으로
    let best = null, bd = 60; for (const q of S.fp || []) { if (q[2] === "person" && q[4] < 0.05) continue; const d = dist(q[0], q[1], S.pos.x, S.pos.y); if (d < bd) { bd = d; best = q; } }
    craftName = null;
    if (best) { GUIDE.target = { x: best[0], y: best[1], kind: "spot", want: "발자국 살피기" }; farmHow = "눈밭 발자국 곁에 서서 살피자"; }
    else { const h = homeStruct(); if (h) GUIDE.target = { x: h[2] + 8, y: h[3] + 4, kind: "spot", strict: true }; farmHow = "짐승이 지나가길 기다리자. 토끼·사슴이 눈밭에 자국을 남긴다"; }
  }
  if (S.pos && (cur.id === "daecut" || cur.id === "juksun" || cur.id === "daetong") && !bagFull(me)) {   // 대숲: 그림과 같은 해시(13·7=3, 칡 나무 빼고) 나무로
    const tool = cur.id === "juksun" ? "돌괭이" : "돌도끼";
    if (cur.id === "daetong") {
      if (me.inv["대나무"] && !me.inv["쌀"]) { const st = myStructs().find((x) => x[1] === "창고" && (x[5] || {})["쌀"]); if (st) { craftName = null; GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "쌀 꺼내" }; farmHow = "창고에 둔 쌀을 꺼내 오자"; } else farmHow = "쌀이 없다. 논에서 벼를 거두자"; }
      else if (!me.inv["대나무"] && !me.inv["대통밥"]) GUIDE.done.delete("daecut");
      else if (me.inv["대통밥"]) { craftName = null; farmHow = "가방에서 대통밥을 먹자"; }
    } else if (cur.id === "juksun" && S.wx && S.wx.season !== "봄") { const h = homeStruct(); craftName = null; GUIDE.target = h ? { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true } : null; farmHow = "죽순은 봄에 올라온다. 철을 기다리자"; }
    else if (!me.inv[tool]) craftName = tool;
    else { let best = null, bd = 400; for (const [, rs] of S.buckets) for (const r of rs) { if (r.kind !== "tree" || r.amt < 1 || Math.floor(hash(r.id, 13) * 7) !== 3 || Math.floor(hash(r.id, 7) * 5) === 2) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
      if (best) { craftName = null; GUIDE.target = { x: best.x, y: best.y, kind: "tree", id: best.id }; farmHow = cur.id === "juksun" ? "대숲 발치를 돌괭이로 파자 (가지를 줍다 보면 죽순이 나온다)" : "대숲 곁 나무에서 가지를 주우며 대나무를 베자"; } }
  }
  if (S.pos && (cur.id === "songleaf" || cur.id === "songpyeon" || cur.id === "songshare")) {   // 송편: 솔잎은 소나무(해시 3·4=3), 쌀·콩은 창고, 추석엔 이웃 있는 불가로
    const need = { 쌀: 1, 콩: 1, 솔잎: 1 }, lack = cur.id === "songleaf" ? "솔잎" : Object.keys(need).find((k) => !me.inv[k]);
    if (lack === "솔잎" && !bagFull(me)) { let best = null, bd = 400; for (const [, rs] of S.buckets) for (const r of rs) { if (r.kind !== "tree" || r.amt < 1 || Math.floor(hash(r.id, 3) * 4) !== 3) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
      if (best) { craftName = null; GUIDE.target = { x: best.x, y: best.y, kind: "tree", id: best.id }; farmHow = "소나무에서 가지를 주우며 솔잎을 훑자"; } }
    else if (lack) { const st = myStructs().find((x) => x[1] === "창고" && (x[5] || {})[lack]); craftName = null; if (st) { GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: lack + " 꺼내" }; farmHow = `창고에 둔 ${lack}을 꺼내 오자`; } else farmHow = lack === "쌀" ? "쌀이 없다. 논에서 벼를 거두자" : "콩이 없다. 밭에 콩을 심어 거두자"; }
    else if (cur.id === "songshare") { const ppl = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2));
      const fi = S.fires.filter((f) => f[4] && f[3] > 0 && ppl.some((q) => dist(q[1], q[2], f[1], f[2]) < 7)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
      if (fi && dist(fi[1], fi[2], S.pos.x, S.pos.y) > 3) { craftName = null; GUIDE.target = { x: fi[1] + 1.5, y: fi[2] + 1, kind: "spot", strict: true }; farmHow = "이웃이 모인 불가로 가서 송편을 찌자"; }
      else if (!fi) farmHow = "이웃이 모인 불가가 안 보인다. 마을이나 열차 칸 곁으로 가 보자"; }
  }
  if (S.pos && cur.id === "gireogiwatch") {   // 기러기: 떼가 가까우면 그 자리에서 올려다본다, 없으면 땔감을 하며 기다린다
    craftName = null;
    if (me.gireogiNear) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "기러기 떼", strict: true }; farmHow = "끼룩끼룩! 하늘을 올려다보자"; }
    else if (!bagFull(me)) { GUIDE.target = nearestRes("tree", 1, 120); farmHow = "가을 낮엔 기러기가 지나간다. 땔감을 하며 하늘을 살피자"; }
  }
  if (S.pos && cur.id === "paengimake" && me.inv["팽이"] && !me.inv["팽이채"]) craftName = "팽이채";   // 팽이 다음 채
  if (S.pos && cur.id === "paengispin") {   // 팽이: 채가 끊어졌으면 다시, 겨울엔 언 강가로
    if (!me.inv["팽이"] || !me.inv["팽이채"]) GUIDE.done.delete("paengimake");
    else if (S.wx && S.wx.season !== "겨울") { const h = homeStruct(); craftName = null; GUIDE.target = h ? { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true } : null; farmHow = "팽이는 겨울 얼음 위에서 친다. 철을 기다리자"; }
    else { craftName = null; GUIDE.target = me.paengiIce ? { x: S.pos.x, y: S.pos.y, kind: "spot", want: "팽이 치기", strict: true } : Object.assign(riverSpot(S.pos.y), { kind: "spot", want: "팽이 치기" }); farmHow = "언 강가에서 채로 팽이를 치자"; }
  }
  if (S.pos && cur.id === "patfind" && !bagFull(me)) { const b = nearestRes("bush", 1, 200); if (b) { craftName = null; GUIDE.target = b; farmHow = "덤불에서 가지를 주우며 팥 꼬투리를 찾자"; } }
  if (S.pos && cur.id === "patjuk") {   // 동지 팥죽: 팥·쌀 모으기 → 쑤기 → 집 곁에서 먹기
    if (me.inv["팥죽"]) { const h = homeStruct(); craftName = null; GUIDE.target = h && dist(h[2], h[3], S.pos.x, S.pos.y) > 6 ? { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true } : { x: S.pos.x, y: S.pos.y, kind: "spot", want: "팥죽 먹기", strict: true }; farmHow = "집 곁에서 동지 팥죽을 먹고 대문에도 뿌리자"; }
    else if ((me.inv["팥"] || 0) < 2) { GUIDE.done.delete("patfind"); const b = nearestRes("bush", 1, 200); if (b && !bagFull(me)) { craftName = null; GUIDE.target = b; farmHow = "팥이 모자라다. 덤불에서 더 따자"; } }
    else if (!me.inv["쌀"]) { const st = myStructs().find((x) => x[1] === "창고" && (x[5] || {})["쌀"]); craftName = null; if (st) { GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "쌀 꺼내" }; farmHow = "창고에 둔 쌀을 꺼내 오자"; } else farmHow = "쌀이 없다. 논에서 벼를 거두자"; }
  }
  if (S.pos && (cur.id === "jindal" || cur.id === "hwajeon" || cur.id === "hwajeonparty")) {   // 화전: 진달래 덤불(해시 17·3=1), 쌀은 창고, 삼짇날엔 이웃 있는 불가로
    const need = (me.inv["진달래"] || 0) < 2 && !(cur.id !== "jindal" && S.wx && S.wx.season !== "봄");
    if ((cur.id === "jindal" || need) && !bagFull(me)) { let best = null, bd = 400; for (const [, rs] of S.buckets) for (const r of rs) { if (r.kind !== "bush" || r.amt < 1 || Math.floor(hash(r.id, 17) * 3) !== 1) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
      if (best) { craftName = null; GUIDE.target = { x: best.x, y: best.y, kind: "bush", id: best.id }; farmHow = "분홍 꽃 핀 진달래 덤불에서 열매를 따다 보면 꽃도 딴다"; } }
    else if (!me.inv["쌀"]) { const st = myStructs().find((x) => x[1] === "창고" && (x[5] || {})["쌀"]); if (st) { craftName = null; GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "쌀 꺼내" }; farmHow = "창고에 둔 쌀을 꺼내 오자"; } }
    else if (cur.id === "hwajeonparty" && me.inv["기름"]) { const ppl = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2));
      const fi = S.fires.filter((f) => f[4] && f[3] > 0 && ppl.some((q) => dist(q[1], q[2], f[1], f[2]) < 7)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
      if (fi && dist(fi[1], fi[2], S.pos.x, S.pos.y) > 3) { craftName = null; GUIDE.target = { x: fi[1] + 1.5, y: fi[2] + 1, kind: "spot", strict: true }; farmHow = "이웃이 모인 불가로 가서 화전을 부치자"; } }
  }
  if (S.pos && (cur.id === "changpo" || cur.id === "changpowash")) {   // 창포: 강가 풀숲, 감기는 강가에서
    craftName = null;
    if (cur.id === "changpowash" && !me.inv["창포"]) GUIDE.done.delete("changpo");
    else if (cur.id === "changpo" && !bagFull(me)) { const rs = riverSpot(S.pos.y); let best = null, bd = 400; for (const [, b] of S.buckets) for (const r of b) { if (r.kind !== "grass" || r.amt < 1) continue; const wd = Math.abs(r.x - riverX(r.y)) - riverW(r.y) / 2; if (wd > ((S.balance || {})["changpo.near"] ?? 8) - 1 || wd < -1) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
      GUIDE.target = best ? { x: best.x, y: best.y, kind: "grass", id: best.id } : { x: rs.x, y: rs.y, kind: "spot", strict: true }; farmHow = "강가 물풀 사이에서 풀을 뜯으며 창포를 찾자"; }
    else if (cur.id === "changpo") GUIDE.target = unloadTarget(me);   // 가방이 꽉 차면 창포를 못 담는다
    else if (cur.id === "changpowash") { GUIDE.target = me.mukWater ? { x: S.pos.x, y: S.pos.y, kind: "spot", want: "창포물에 머리 감기", strict: true } : Object.assign(riverSpot(S.pos.y), { kind: "spot", want: "창포물에 머리 감기" }); farmHow = "강가에서 창포물에 머리를 감자"; }
  }
  if (S.pos && (cur.id === "maemishell" || cur.id === "maemicatch" || cur.id === "maemibait")) {   // 매미: 그림과 같은 해시(19·3=0, 칡·대숲 빼고) 나무로
    const summer = S.wx && S.wx.season === "여름";
    if (cur.id === "maemibait") {
      if (!me.inv["매미"]) { if (summer) GUIDE.done.delete("maemicatch"); else { const h = homeStruct(); craftName = null; GUIDE.target = h ? { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true } : null; farmHow = "매미는 여름에 운다. 철을 기다리자"; } }
      else if (!me.inv["낚싯대"]) craftName = "낚싯대";
      else { craftName = null; GUIDE.target = fishSpot(me); farmHow = "매미를 미끼로 강가에서 낚싯줄을 드리우자"; }
    } else if (!summer || (m.dark || 0) > 0.5) { const h = homeStruct(); craftName = null; GUIDE.target = h ? { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true } : null; farmHow = "매미는 여름 낮에 운다. 철을 기다리자"; }
    else if (cur.id === "maemicatch" && !me.inv["매미채"]) GUIDE.done.delete("maeminet");
    else if (cur.id === "maemishell" && bagFull(me)) {}
    else { let best = null, bd = 400; for (const [, rs] of S.buckets) for (const r of rs) { if (r.kind !== "tree" || (cur.id === "maemishell" && r.amt < 1) || !isMaemiTree(r)) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
      if (best) { craftName = null; GUIDE.target = cur.id === "maemicatch" ? { x: best.x + 1.2, y: best.y + 0.6, kind: "spot", want: "매미 잡기", strict: true } : { x: best.x, y: best.y, kind: "tree", id: best.id }; farmHow = cur.id === "maemicatch" ? "맴맴 우는 나무 곁에서 매미채를 휘두르자" : "맴맴 우는 나무에서 가지를 주우며 매미 허물을 찾자"; } }
  }
  if (S.pos && (cur.id === "dak" || cur.id === "samgye" || cur.id === "boknal")) {   // 복날: 닭장 닭, 쌀은 창고, 약초는 숲 그늘
    const co = myStructs().filter((st) => st[1] === "닭장" && ((st[5] || {})["닭"] || 0) >= 2).sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0];
    if (cur.id === "dak") { craftName = null; if (co) { GUIDE.target = { x: co[2], y: co[3], kind: "struct", want: "닭 한 마리 잡기" }; farmHow = "닭장에서 통통한 닭 한 마리를 잡자"; } }
    else if (cur.id === "boknal" && me.inv["삼계탕"]) { craftName = null; farmHow = "가방에서 삼계탕을 먹자"; }
    else { const need = { 닭: 1, 쌀: 1, 약초: 1 }, lack = Object.keys(need).find((k) => !me.inv[k]);
      if (lack === "닭") { if (co) { craftName = null; GUIDE.target = { x: co[2], y: co[3], kind: "struct", want: "닭 한 마리 잡기" }; farmHow = "닭장에서 닭 한 마리를 잡자"; } }
      else if (lack === "쌀") { const st = myStructs().find((x) => x[1] === "창고" && (x[5] || {})["쌀"]); craftName = null; if (st) { GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "쌀 꺼내" }; farmHow = "창고에 둔 쌀을 꺼내 오자"; } else farmHow = "쌀이 없다. 논에서 벼를 거두자"; }
      else if (!lack) craftName = "삼계탕"; }
  }
  if (S.pos && cur.id === "bunbox") { const hv = myStructs().find((st) => st[1] === "벌통"); if (hv && dist(hv[2], hv[3], S.pos.x, S.pos.y) > 12 && canCraft("벌통")) { craftName = null; GUIDE.target = { x: hv[2] + 4, y: hv[3] + 2, kind: "spot", strict: true }; farmHow = "벌통 곁으로 가서 빈 벌통을 하나 더 놓자"; } }
  if (S.pos && cur.id === "bunbong") {   // 분봉: 벌 떼가 있으면 그리로, 없으면 벌통 곁에서 기다린다
    craftName = null; const w = (S.sw || [])[0], hv = myStructs().find((st) => st[1] === "벌통" && (st[5] || {})["벌"]);
    if (!myStructs().some((st) => st[1] === "벌통" && !(st[5] || {})["벌"])) GUIDE.done.delete("bunbox");
    else if (w) { GUIDE.target = { x: w[1] + 0.5, y: w[2] + 1.2, kind: "spot", want: "벌 떼 받기", strict: true }; farmHow = "나뭇가지에 매달린 벌 떼를 빈 벌통에 받자"; }
    else if (hv) { GUIDE.target = { x: hv[2] + 2, y: hv[3] + 2, kind: "spot", strict: true }; farmHow = "꿀이 가득 찬 벌통은 봄에 분봉한다. 곁에서 기다리자"; }
  }
  if (S.pos && cur.id === "chikdig" && !bagFull(me)) {   // 칡: 돌괭이부터, 그다음 칡 감긴 나무(그림과 같은 해시)로
    if (!me.inv["돌괭이"]) craftName = "돌괭이";
    else { let best = null, bd = 400; for (const [, rs] of S.buckets) for (const r of rs) { if (r.kind !== "tree" || r.amt < 1 || Math.floor(hash(r.id, 7) * 5) !== 2) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
      if (best) { craftName = null; GUIDE.target = { x: best.x, y: best.y, kind: "tree", id: best.id }; farmHow = "넝쿨 감긴 나무 밑을 돌괭이로 파자 (가지를 줍다 보면 캔다)"; } }
  }
  if (S.pos && cur.id === "bamroast" && !me.inv["밤"] && me.inv["밤송이"]) craftName = "밤";   // 밤송이부터 깐다
  if (S.pos && cur.id === "bamroast" && !me.inv["밤"] && !me.inv["밤송이"] && !me.inv["군밤"]) GUIDE.done.delete("bamfind");
  if (S.pos && cur.id === "bamfind" && !bagFull(me)) {   // 밤송이: 가까운 밤나무(그림과 같은 해시 1)에서 가지 줍기
    let best = null, bd = 400; for (const [, rs] of S.buckets) for (const r of rs) { if (r.kind !== "tree" || r.amt < 1 || Math.floor(hash(r.id, 3) * 4) !== 1) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
    if (best) { craftName = null; GUIDE.target = { x: best.x, y: best.y, kind: "tree", id: best.id }; farmHow = "밤나무 가지를 주우면 밤송이가 떨어진다"; }
  }
  if (S.pos && cur.id === "solbang" && !bagFull(me)) {   // 솔방울: 가까운 소나무(그림과 같은 해시)에서 가지 줍기
    let best = null, bd = 400; for (const [, rs] of S.buckets) for (const r of rs) { if (r.kind !== "tree" || r.amt < 1 || Math.floor(hash(r.id, 3) * 4) !== 3) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
    if (best) { craftName = null; GUIDE.target = { x: best.x, y: best.y, kind: "tree", id: best.id }; farmHow = "소나무 가지를 주우면 솔방울이 툭 떨어진다"; }
  }
  if (S.pos && cur.id === "godrumknock") {   // 고드름: 작대기 들고 고드름 달린 처마 곁으로 (내 집 먼저)
    craftName = null;
    const hs = S.structs.filter((st) => ((st[5] || {})["고드름"] || 0) >= 1 && (recipes[st[1]] || {}).place === "shelter").sort((a, b) => (b[4] === me.id) - (a[4] === me.id) || dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y));
    const h = homeStruct();
    if (!me.inv["나뭇가지"] && !me.inv["장작"] && !me.inv["지팡이"]) { const ns = nextStepFor("나뭇가지"); GUIDE.target = ns.target || null; craftName = ns.craft || null; farmHow = "고드름을 칠 작대기(나뭇가지)부터"; }
    else if (hs.length) { GUIDE.target = { x: hs[0][2], y: hs[0][3], kind: "struct", want: "처마 고드름 따기" }; farmHow = "작대기로 처마 고드름을 쳐서 떨어뜨리자. 성한 건 얼음덩이가 된다"; }
    else if (h) { GUIDE.target = { x: h[2] + 7, y: h[3] + 3, kind: "spot", strict: true }; farmHow = "지붕에 눈이 남은 채 해가 나면 고드름이 달린다. 처마 밑은 피해 기다리자"; }
  }
  if (S.pos && cur.id === "snowsweep") {   // 폭설: 눈 쌓인 집(내 집 먼저) 곁으로
    craftName = null;
    const hs = S.structs.filter((st) => ((st[5] || {})["눈"] || 0) >= 1 && (recipes[st[1]] || {}).place === "shelter").sort((a, b) => (b[4] === me.id) - (a[4] === me.id) || dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y));
    const h = homeStruct();
    if (hs.length) { GUIDE.target = { x: hs[0][2], y: hs[0][3], kind: "struct", want: "지붕 눈 쓸기" }; farmHow = "넉가래로 지붕 눈을 쓸어 내리자"; }
    else if (h) { GUIDE.target = { x: h[2] + 2, y: h[3] + 2, kind: "spot", strict: true }; farmHow = "눈이 쌓이길 기다리자 (겨울 눈 오는 날)"; }
  }
  if (S.pos && cur.id === "hwangsamask") {   // 황사: 수건을 쓰고 집 밖 마당에 머문다
    const h = homeStruct(); craftName = null;
    if (h) { const sp = { x: h[2] + 9, y: h[3] + 3, kind: "spot", strict: true }; GUIDE.target = sp; farmHow = S.wx && S.wx.dust ? "수건을 쓰고 마당에서 일하자. 누런 먼지가 덜 들어간다" : "봄날 황사가 오기를 기다리자"; }
  }
  if (S.pos && (cur.id === "hailcover" || cur.id === "ggotcover" || cur.id === "seoricover")) {   // 우박·꽃샘추위·첫서리: 가까운 내 밭에 거적을 덮는다
    const soft = cur.id !== "hailcover";
    const f = myStructs().filter((st) => (st[1] === "밭" || st[1] === "논") && !(st[5] || {})["덮개"] && (!soft || (fieldCrop(st[5] || {}) && !(st[5] || {})["온실"])) && (cur.id !== "seoricover" || (!(st[5] || {})["배추씨"] && ((st[5] || {})["자람"] || 0) < 100))).sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0];
    if (cur.id === "seoricover" && !(S.wx && S.wx.seori === 1)) { const h = homeStruct(); craftName = null; GUIDE.target = h ? { x: h[2] + 1.5, y: h[3] + 2, kind: "spot", strict: true } : null; farmHow = "늦가을 맑고 바람 없는 저녁이면 서리 예보가 난다. 그때 덜 여문 밭에 거적을 덮자"; }   // 철 밖: 집 곁에서 기다린다
    else if (soft && !me.inv["거적"]) { craftName = "거적"; farmHow = "거적부터 엮자 (마른풀 4, 밧줄 1)"; }
    else if (f) { craftName = null; GUIDE.target = { x: f[2], y: f[3], kind: "struct", want: "거적 덮기" }; farmHow = "밭 곁에 서서 거적을 씌우자"; }
    else craftName = soft ? null : "밭";
  }
  if (S.pos && (cur.ch || 1) === 113) {   // 강강술래: 밤이 되면 사람이 가장 많이 모인 곳으로
    const dk = (S.snaps[S.snaps.length - 1] || {}).dark || 0, R = (S.balance || {})["gang.range"] ?? 10, h = homeStruct();
    if (cur.id === "ganggang" && !me.ganging) {
      craftName = null;
      const ps = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2));
      let best = null, bn = 0; for (const q of ps) { const n = ps.filter((o) => dist(o[1], o[2], q[1], q[2]) <= R - 3).length; if (n > bn) { bn = n; best = q; } }
      if (dk <= 0.5) { GUIDE.target = h ? { x: h[2] + 2, y: h[3] + 2, kind: "spot", strict: true } : null; farmHow = "해가 지면 이웃과 강강술래를 돌자"; }
      else if (S.wx && (S.wx.w === "rain" || S.wx.w === "storm")) farmHow = "비가 그친 밤에 돌자";
      else if (best && dist(best[1], best[2], S.pos.x, S.pos.y) > R - 3) { GUIDE.target = { x: best[1], y: best[2], kind: "spot", strict: true }; farmHow = `이웃이 모인 곳으로 (${bn + 1}명)`; }
      else if (best) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "강강술래" }; farmHow = "손을 잡고 강강술래를 열자"; }
      else farmHow = "곁에 이웃이 없다. 마을로 가 보자";
    } else if (me.ganging) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true }; farmHow = "강강~ 술래~ 함께 돈다"; }
  }
  if (S.pos && (cur.ch || 1) === 112) {   // 배추와 김장: 씨 털기 → 빈 밭에 뿌리기 → 기다려 거두기 → 집 곁 김장
    const fields = myStructs().filter((st) => st[1] === "밭"), cabF = fields.find((st) => (st[5] || {})["배추씨"]), empty = fields.find((st) => !fieldCrop(st[5] || {}));
    const bl = S.balance || {}, h = homeStruct(), store = myStructs().find((st) => st[1] === "창고"), sv = (store && store[5]) || {};
    if (cur.id === "baechusow" && me.inv["배추씨"]) { craftName = null; if (empty) { GUIDE.target = { x: empty[2], y: empty[3], kind: "struct", want: "배추씨" }; farmHow = "빈 밭에 배추씨를 뿌리자"; } else farmHow = "빈 밭이 없다. 거두거나 새 밭을 일구자"; }
    else if (cur.id === "baechuharvest" && cabF) { craftName = null; const fd = cabF[5] || {}; if ((fd["자람"] || 0) >= 100) { GUIDE.target = { x: cabF[2], y: cabF[3], kind: "struct", want: "배추 거두기" }; farmHow = "배추가 다 찼다. 거두자"; } else { GUIDE.target = { x: cabF[2] + 2.5, y: cabF[3] + 2.0, kind: "spot", strict: true }; farmHow = `배추가 자라는 중 (${Math.floor(fd["자람"] || 0)}%) · 마르면 물을 대자`; } }
    else if (cur.id === "gimjang" && h && !me.gimjangDone) {
      const nb = bl["kimchi.batch"] ?? 6, ns = bl["kimchi.salt"] ?? 2;
      if ((me.inv["배추"] || 0) < nb && sv["배추"] && !bagFull(me)) { GUIDE.fetch = ["배추", Math.min(sv["배추"], nb - (me.inv["배추"] || 0))]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = "창고에서 배추를 챙기자"; craftName = null; }
      else if ((me.inv["배추"] || 0) < nb) { farmHow = `배추가 모자란다 (${me.inv["배추"] || 0}/${nb}) · 배추를 더 기르자`; GUIDE.done.delete("baechuharvest"); GUIDE.done.delete("baechusow"); }
      else if ((me.inv["소금"] || 0) < ns && sv["소금"] && !bagFull(me)) { GUIDE.fetch = ["소금", Math.min(sv["소금"], ns)]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = "창고에서 소금을 챙기자"; craftName = null; }
      else if ((me.inv["소금"] || 0) < ns) { craftName = "소금"; farmHow = "김장할 소금을 굽자"; }
      else if (!me.inv["토기"] && sv["토기"] && !bagFull(me)) { GUIDE.fetch = ["토기", 1]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = "창고에서 토기를 챙기자"; craftName = null; }
      else if (!me.inv["토기"]) { craftName = "토기"; farmHow = "김치 담글 토기를 굽자"; }
      else { craftName = null; const R = (bl["kimchi.home"] ?? 6) - 2; GUIDE.target = dist(h[2], h[3], S.pos.x, S.pos.y) > R ? { x: h[2] + 1.5, y: h[3] + 2.0, kind: "spot", strict: true } : { x: S.pos.x, y: S.pos.y, kind: "spot", want: "김장하기" }; farmHow = "집 곁에서 김장을 하자"; }
    }
  }
  if (S.pos && (cur.ch || 1) === 111) {   // 줄다리기: 동아줄 들고 마을 깃발 앞으로
    const v = (S.villages || []).find((v) => v[0] === me.village);
    if (cur.id === "julplay" && !me.inv["동아줄"]) { GUIDE.done.delete("julmake"); guideSave(); }
    else if (cur.id === "julplay" && !v) farmHow = "줄다리기는 마을 깃발 앞에서 한다. 마을에 들거나 깃발을 세우자";
    else if (cur.id === "julplay" && me.julDone) farmHow = "이번 철 줄다리기는 했다. 다음 철에 또";
    else if (cur.id === "julplay") { craftName = null; const R = (S.balance || {})["jul.reach"] ?? 8; GUIDE.target = dist(v[2], v[3], S.pos.x, S.pos.y) > R - 2 ? { x: v[2] + 2.0, y: v[3] + 2.5, kind: "spot", strict: true } : { x: S.pos.x, y: S.pos.y, kind: "spot", want: "줄다리기" }; farmHow = `'${v[1]}' 깃발 앞에서 줄다리기를 하자`; }
  }
  if (S.pos && (cur.ch || 1) === 110) {   // 벼락: 폭우면 집 안으로, 그치면 벼락 맞은 나무로 가서 부적 깎기
    const storm = S.wx && S.wx.w === "storm", h = homeStruct();
    const bt = (S.bt || []).slice().sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
    craftName = null;
    if (storm && cur.id === "boltsafe" && h) { GUIDE.target = { x: h[2], y: h[3], kind: "spot", strict: true }; farmHow = dist(h[2], h[3], S.pos.x, S.pos.y) > 2.5 ? "천둥이 운다! 나무 밑을 피해 집 안으로" : "집 안에서 벼락이 지나가길 기다리자"; }
    else if (!storm && bt && !me.inv["돌날"] && !me.inv["청동 검"]) { craftName = "돌날"; farmHow = "부적을 깎을 돌날부터 만들자"; }
    else if (!storm && bt) { const R = ((S.balance || {})["bolt.reach"] ?? 3) - 1; GUIDE.target = dist(bt[1], bt[2], S.pos.x, S.pos.y) > R ? { x: bt[1] + 1.6, y: bt[2] + 0.6, kind: "spot", strict: true } : { x: bt[1], y: bt[2], kind: "spot", want: "벼락부적" }; farmHow = `벼락 맞은 나무에서 부적을 깎자 (${Math.round(dist(bt[1], bt[2], S.pos.x, S.pos.y))}m)`; }
    else if (storm && bt && cur.id === "boltcarve") { GUIDE.target = h ? { x: h[2], y: h[3], kind: "spot", strict: true } : null; farmHow = "비가 그치면 벼락 맞은 나무로 가자"; }
    else { GUIDE.target = h ? { x: h[2], y: h[3], kind: "spot", strict: true } : null; farmHow = "폭우가 오면 집 안에서 버티자. 벼락 맞은 나무가 생기면 부적을 깎는다"; }
  }
  if (S.pos && (cur.ch || 1) === 109) {   // 엿치기: 엿이 모자라면 다시 만들고, 가까운 이웃에게
    if (cur.id === "yeotchigi" && (me.inv["엿"] || 0) < 2) { for (const k of ["yeotmake", "jocheong", "yeotmalt"]) GUIDE.done.delete(k); guideSave(); }
    else if (cur.id === "yeotchigi") {
      craftName = null; const rest = me.yeotRest || {};
      const v = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2) && !rest[q[0]]).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
      if (v) { GUIDE.target = { x: v[1], y: v[2], kind: "person", pid: v[0], want: "엿치기" }; farmHow = `${v[5]}와(과) 엿을 뚝 부러뜨려 보자`; }
      else farmHow = "같이 엿치기 할 이웃이 보이지 않는다. 마을로 가 보자";
    }
  }
  if (S.pos && (cur.ch || 1) === 108) {   // 매사냥: 고기 챙기기 → 나무 곁에서 부르기 → 토끼·꿩 쪽으로 가서 날리기
    const bl = S.balance || {}, store = myStructs().find((st) => st[1] === "창고"), sv = (store && store[5]) || {};
    const hfood = ["생고기", "고기", "구운 고기", "육포", "물고기"].find((k) => me.inv[k]);
    const fetchMeat = () => { const it = ["생고기", "구운 고기", "육포", "물고기", "고기"].find((k) => sv[k]); if (it && !bagFull(me)) { GUIDE.fetch = [it, Math.min(sv[it], 3)]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = "창고에서 매 먹일 고기를 챙기자"; craftName = null; return true; } return false; };
    if (cur.id === "hawkcall" && me.inv["매 장갑"] && !me.hawk) {
      craftName = null;
      if (!hfood) { if (!fetchMeat()) farmHow = "매를 꾈 고기가 없다. 사냥하거나 물고기를 잡자"; }
      else { const t = nearestRes("tree", 1, 300), R = bl["hawk.tree"] ?? 5;
        if (!t) farmHow = "큰 나무를 찾자";
        else if (dist(t.x, t.y, S.pos.x, S.pos.y) > R - 1.5) { GUIDE.target = { x: t.x + 2.2, y: t.y + 1.0, kind: "spot", strict: true }; farmHow = "매가 내려다볼 큰 나무 곁으로"; }
        else if (!(me.act && me.act[0] === "hawk")) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "매 부르기" }; farmHow = "고기를 흔들며 매를 부르자"; } }
    } else if (cur.id === "hawkhunt" && me.hawk) {
      craftName = null;
      if (me.hawkHungry) { if (hfood) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "매 먹이기" }; farmHow = "매가 보챈다. 고기를 먹이자"; } else if (!fetchMeat()) farmHow = "매 먹일 고기를 구하자"; }
      else { let an = null, bd = 500; for (const a of (S.animals || [])) { if (a[1] !== "rabbit" && a[1] !== "pheasant") continue; const d = dist(a[2], a[3], S.pos.x, S.pos.y); if (d < bd) { bd = d; an = a; } }
        const R = (bl["hawk.range"] ?? 45) - 6;
        if (!an) farmHow = "들판에서 토끼나 꿩을 찾자";
        else if (bd > R) { GUIDE.target = { x: an[2], y: an[3], kind: "spot", strict: true }; farmHow = `${ANIMAL_NM[an[1]] || "짐승"} 쪽으로 (${Math.round(bd)}m)`; }
        else if (me.hawkRest) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true }; farmHow = `매가 숨을 고른다 (${me.hawkRest}초)`; }
        else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "매 날리기" }; farmHow = `${ANIMAL_NM[an[1]] || "짐승"}에게 매를 날리자 (${Math.round(bd)}m)`; } }
    }
  }
  if (S.pos && (cur.ch || 1) === 106) {   // 침술: 앓거나 다친 사람(가까운 사람부터)에게 가서 놓는다
    if (cur.id === "chimgive" && me.inv["침"]) {
      craftName = null;
      const pt = curPeople().filter((q) => q[0] !== me.id && (q[4] & (128 | 1024)) && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
      if (pt) { GUIDE.target = { x: pt[1], y: pt[2], kind: "person", pid: pt[0], want: "침 놓기" }; farmHow = `${pt[5]}에게 침을 놓자`; }
      else farmHow = "앓거나 다친 이웃이 보이지 않는다. 마을을 둘러보자";
    }
  }
  if (S.pos && (cur.ch || 1) === 105) {   // 돌팔매: 가까운 토끼·꿩·사슴 쪽으로 가서 던진다
    if (cur.id === "slinghit" && me.inv["돌팔매"]) {
      craftName = null;
      if (!me.inv["돌"]) { GUIDE.target = nearestRes("stone", 1, 300); farmHow = "던질 돌을 줍자"; }
      else { let an = null, bd = 400; for (const a of (S.animals || [])) { if (a[1] === "bear" || a[1] === "boar" || a[1] === "horse") continue; const d = dist(a[2], a[3], S.pos.x, S.pos.y); if (d < bd) { bd = d; an = a; } }
        if (an) { const R = ((S.balance || {})["sling.range"] ?? 12) - 3; GUIDE.target = bd > R ? { x: an[2], y: an[3], kind: "spot", strict: true } : { x: S.pos.x, y: S.pos.y, kind: "spot", want: "돌팔매" }; farmHow = `${ANIMAL_NM[an[1]] || "짐승"}에게 돌팔매 (${Math.round(bd)}m)`; }
        else farmHow = "들판에서 토끼나 꿩을 찾자"; }
    }
  }
  if (S.pos && (cur.ch || 1) === 104) {   // 돼지 치기: 우리를 치고, 새끼를 넣고, 먹이고, 자라면 잡는다
    const h = homeStruct(), pen = myStructs().find((st) => st[1] === "돼지우리"), fi = pen ? pen[5] || {} : {}, feed = ["비지", "도토리", "열매", "조", "콩", "버섯"].some((k) => me.inv[k]);
    if (cur.id === "pigpenmake" && h && canCraft("돼지우리")) { const sp = jarSpot(h); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.0) { GUIDE.target = { x: sp.x, y: sp.y, kind: "spot", strict: true }; craftName = null; farmHow = "돼지우리는 집 곁에"; } }
    else if (cur.id === "pigput" && pen) { craftName = null; if (me.inv["멧돼지 새끼"]) { GUIDE.target = { x: pen[2], y: pen[3], kind: "struct", want: "새끼 넣기" }; farmHow = "새끼를 우리에 넣자"; } else farmHow = "봄·여름 멧돼지를 잡으면 덤불 속 새끼를 데려올 수 있다"; }
    else if ((cur.id === "pigfeed" || cur.id === "pigtake") && pen && !fi["먹이"] && (fi["새끼"] || fi["돼지"])) { craftName = null; if (feed) { GUIDE.target = { x: pen[2], y: pen[3], kind: "struct", want: "구유에" }; farmHow = "구유에 먹이를 붓자"; } else { GUIDE.target = nearestRes("bush", 1, 300); farmHow = "돼지 먹일 열매를 따자"; } }
    else if (cur.id === "pigfeed" && pen && feed) { craftName = null; GUIDE.target = { x: pen[2], y: pen[3], kind: "struct", want: "구유에" }; farmHow = "구유에 먹이를 붓자"; }
    else if (cur.id === "pigtake" && pen) { craftName = null; if (fi["돼지"]) { GUIDE.target = { x: pen[2], y: pen[3], kind: "struct", want: "돼지 잡기" }; farmHow = "다 자란 돼지를 잡자"; } else { GUIDE.target = { x: pen[2] + 2.5, y: pen[3] + 2.5, kind: "spot", strict: true }; farmHow = `새끼가 자라는 중 (${Math.floor(fi["자람"] || 0)}%)`; } }
  }
  if (S.pos && (cur.ch || 1) === 103) {   // 심마니: 가장 가까운 산삼을 찾아 캐고, 먹는다
    if (cur.id === "ginsengdig") { const r = nearestRes("ginseng", 1, 1500); craftName = null; if (r) { GUIDE.target = r; farmHow = `깊은 숲 (${Math.round(dist(r.x, r.y, S.pos.x, S.pos.y))}m) · 다섯 갈래 잎을 찾자`; } else farmHow = "캘 수 있는 산삼이 없다. 다시 날 때를 기다리자"; }
    else if (cur.id === "ginsengeat" && me.inv["산삼"]) { craftName = null; GUIDE.wantGinseng = true; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "산삼 먹기" }; farmHow = "산삼을 먹자 (가방에서 먹기)"; }
  }
  if (S.pos && (cur.ch || 1) === 102) {   // 표지 장대: 집에서 강 쪽 길목에 세우고 매듭 뜻을 건다
    const h = homeStruct(), sg = myStructs().find((st) => st[1] === "표지 장대");
    if (cur.id === "signmake" && h && canCraft("표지 장대")) { const sp = jarSpot(h); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.0) { GUIDE.target = { x: sp.x, y: sp.y, kind: "spot", strict: true }; craftName = null; farmHow = "표지는 사람이 지나는 집 앞 길목에"; } }
    else if (cur.id === "signset" && sg) { craftName = null; GUIDE.target = { x: sg[2], y: sg[3], kind: "struct", want: "매듭 걸기" }; farmHow = "표지에 뜻을 걸자"; }
  }
  if (S.pos && (cur.ch || 1) === 101) {   // 모기: 모기장을 짓고, 여름밤엔 집에서 잔다
    const h = homeStruct(), dk = (S.snaps[S.snaps.length - 1] || {}).dark || 0;
    if (cur.id === "mosqnight" && h && me.inv["모기장"]) {
      craftName = null;
      if (dk < 0.45) { GUIDE.target = { x: h[2] + 1.0, y: h[3] + 1.0, kind: "spot", strict: true }; farmHow = "해가 지면 모기장을 치고 집에서 자자"; }
      else farmHow = "모기장을 치고 집에서 자자";
    }
  }
  if (S.pos && (cur.ch || 1) === 100) {   // 대동제: 마을 깃발 곁으로 가서 연다 (먹을거리가 모자라면 모은다)
    const v = (S.villages || []).find((v) => v[0] === me.village), FD = ["쌀밥", "된장국", "떡", "고기 국", "콩조밥", "조 죽", "구운 고기", "구운 물고기", "육포", "말린 생선", "도토리묵", "꿀떡", "열매"];
    const st = myStructs().find((x) => x[1] === "창고"), need = (S.balance || {})["daedong.food"] ?? 6, have = FD.reduce((a, f) => a + (me.inv[f] || 0) + (st ? ((st[5] || {})[f] || 0) : 0), 0);
    if (cur.id === "daedong" && !v) farmHow = "대동제는 마을 사람이 연다. 마을에 들거나 깃발을 세우자";
    else if (cur.id === "daedong" && me.daedongDone) farmHow = "이번 철 대동제는 열었다. 다음 철에 또";
    else if (cur.id === "daedong" && have < need) { craftName = null; GUIDE.target = nearestRes("bush", 1, 300); farmHow = `잔칫상에 올릴 먹을거리를 모으자 (${have}/${need})`; }
    else if (cur.id === "daedong") { craftName = null; GUIDE.target = { x: v[2] + 1.5, y: v[3] + 2.0, kind: "spot", want: "대동제" }; farmHow = `'${v[1]}' 한가운데서 대동제를 열자`; }
  }
  if (S.pos && (cur.ch || 1) === 99) {   // 메뚜기 떼: 떼가 보이면 가서 잡고, 넷이 모이면 볶는다
    const lc = (S.lc || []).slice().sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0], h = homeStruct(), have = me.inv["메뚜기"] || 0;
    if ((cur.id === "locustcatch" || (cur.id === "locustroast" && have < 4)) && lc) { craftName = null; GUIDE.target = { x: lc[1], y: lc[2], kind: "spot", want: "메뚜기 잡기" }; farmHow = `메뚜기 떼다! 덮쳐 잡자 (${have}마리)`; }
    else if ((cur.id === "locustcatch" || (cur.id === "locustroast" && have < 4)) && h) { craftName = null; GUIDE.target = { x: h[2] + 1.5, y: h[3] + 1.5, kind: "spot", strict: true }; farmHow = "메뚜기 떼가 오면 잡자. 밭 곁에 불을 피워 두면 연기가 막는다"; }
  }
  if (S.pos && (cur.ch || 1) === 98) {   // 성묘: 가장 가까운 무덤(풀 덮인 것 먼저)에 가서 벌초
    const gs = S.graves.filter((g) => g[3] && g[6] !== "drop" && !(me.tendedToday || []).includes(g[0])).sort((a, b) => (b[9] ? 1 : 0) - (a[9] ? 1 : 0) || dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y)), gr = gs[0];
    const cut = ["청동 낫", "돌날", "쇠도끼"].some((k) => me.inv[k]);
    if (cur.id === "seongmyo" && gr) { craftName = null; if (!cut) { craftName = "돌날"; farmHow = "벌초할 돌날부터 만들자"; } else { GUIDE.target = { x: gr[1], y: gr[2], kind: "grave", want: "벌초" }; farmHow = `${gr[3]}의 무덤을 돌보자`; } }
  }
  if (S.pos && (cur.ch || 1) === 97) {   // 도랑: 집 높이 강가에서 파고, 밭 물기가 떨어지면 도랑물이 채우는 것을 본다
    const dc = myStructs().find((st) => st[1] === "도랑"), fl = dc && S.structs.find((x) => x[0] === (dc[5] || {})["밭"]);
    if (cur.id === "ditchdig" && canCraft("도랑")) { const sp = ditchSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.0) { GUIDE.target = sp; craftName = null; farmHow = "도랑은 집 앞 강가에서 파자"; } }
    else if (cur.id === "ditchflow" && fl) { craftName = null; if (dist(fl[2], fl[3], S.pos.x, S.pos.y) > 6) GUIDE.target = { x: fl[2] + 2.5, y: fl[3] + 2.5, kind: "spot", strict: true }; farmHow = `밭 물기 ${Math.round((fl[5] || {})["물"] ?? 0)} · ${(S.balance || {})["ditch.level"] ?? 60} 밑으로 마르면 도랑물이 든다`; }
  }
  if (S.pos && (cur.ch || 1) === 96) {   // 통발: 집 앞 강가에 담그고, 미끼를 넣고, 들면 건진다
    const tb = myStructs().find((st) => st[1] === "통발"), fi = tb ? tb[5] || {} : {}, n = (fi["물고기"] || 0) + (fi["가재"] || 0), bait = ["열매", "비지", "뼈", "생고기"].find((k) => me.inv[k]);
    if (cur.id === "tongbalmake" && canCraft("통발")) { const sp = tongbalSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.0) { GUIDE.target = sp; craftName = null; farmHow = "통발은 집 앞 강가에 담그자"; } }
    else if (tb && n && cur.id !== "tongbalmake") { craftName = null; GUIDE.target = { x: tb[2], y: tb[3], kind: "struct", want: "통발 건지기" }; farmHow = "통발에 들었다. 건지자"; }
    else if (tb && !fi["미끼"] && cur.id !== "tongbalmake") { craftName = null; if (bait) { GUIDE.target = { x: tb[2], y: tb[3], kind: "struct", want: "미끼 넣기" }; farmHow = josa(`통발에 ${bait}을(를) 미끼로 넣자`); } else { GUIDE.target = nearestRes("bush", 1, 300); farmHow = "미끼로 쓸 열매를 따자"; } }
    else if (tb && cur.id === "tongbaltake") { craftName = null; const sd = tb[2] > riverX(tb[3]) ? 1 : -1, wx = riverX(tb[3]) + sd * (riverW(tb[3]) / 2 + 6), wy = tb[3] + 3; if (dist(wx, wy, S.pos.x, S.pos.y) > 2.5) GUIDE.target = { x: wx, y: wy, kind: "spot", strict: true }; farmHow = "미끼 냄새가 퍼진다. 둑에서 들기를 기다리자 (밤에 더 잘 든다)"; }
  }
  if (S.pos && (cur.ch || 1) === 95) {   // 돌길: 집에서 한 줄로 세 칸을 깔고, 그 위로 오간다
    const h = homeStruct(), rd = myStructs().filter((st) => st[1] === "돌길");
    if (cur.id === "roadlay" && h && canCraft("돌길")) {
      const sp = roadSpots(h), nx = sp && sp.find((q) => !S.structs.some((st) => st[1] === "돌길" && dist(st[2], st[3], q.x, q.y) < 2.2));
      if (nx && dist(nx.x, nx.y, S.pos.x, S.pos.y) > 2.0) { GUIDE.target = { x: nx.x, y: nx.y, kind: "spot", strict: true }; craftName = null; farmHow = `집에서 한 줄로 돌길을 잇자 (${rd.length}/3)`; }
    } else if (cur.id === "roadwalk" && rd.length >= 2) {
      const ends = rd.slice().sort((a, b) => dist(a[2], a[3], h ? h[2] : 0, h ? h[3] : 0) - dist(b[2], b[3], h ? h[2] : 0, h ? h[3] : 0)), a = ends[0], b = ends[ends.length - 1];
      if (GUIDE.roadEnd == null) GUIDE.roadEnd = 1;
      let t = GUIDE.roadEnd ? b : a; if (dist(t[2], t[3], S.pos.x, S.pos.y) < 1.2) { GUIDE.roadEnd = GUIDE.roadEnd ? 0 : 1; t = GUIDE.roadEnd ? b : a; }
      craftName = null; GUIDE.target = { x: t[2], y: t[3], kind: "spot", strict: true }; farmHow = `돌길 위로 오가 보자 (${S.me.roadWalk || 0}/20m)`;
    }
  }
  if (S.pos && (cur.ch || 1) === 94) {   // 해시계: 세우고, 낮에 읽고, 봄·여름 첫머리에 빈 밭에 뿌린다
    const h = homeStruct(), dl = myStructs().find((st) => st[1] === "해시계"), dk = (S.snaps[S.snaps.length - 1] || {}).dark || 0;
    const empty = myStructs().filter((st) => st[1] === "밭" && !((st[5] || {})["씨앗"] || (st[5] || {})["콩"]));
    if (cur.id === "sundialmake" && h && canCraft("해시계")) { const sp = jarSpot(h); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.0) { GUIDE.target = { x: sp.x, y: sp.y, kind: "spot", strict: true }; craftName = null; farmHow = "해시계는 해가 잘 드는 집 앞에"; } }
    else if (cur.id === "sundialread" && dl) { craftName = null; if (dk > 0.3) { GUIDE.target = { x: dl[2] + 1.5, y: dl[3] + 1.5, kind: "spot", strict: true }; farmHow = "해가 뜨면 그림자를 읽자"; } else { GUIDE.target = { x: dl[2], y: dl[3], kind: "struct", want: "그림자 읽기" }; farmHow = "해시계 그림자를 읽자"; } }
    else if (cur.id === "timelysow") {
      const sd = me.seasonDay, win = (S.balance || {})["sundial.window"] ?? 2; craftName = null;
      if (sd && sd[0] > win) { GUIDE.target = dl ? { x: dl[2] + 1.5, y: dl[3] + 1.5, kind: "spot", strict: true } : null; farmHow = `철 첫머리가 지났다. 다음 철까지 ${sd[1]}일, 그때 뿌리자`; }
      else if (!empty.length) farmHow = "빈 밭이 있어야 한다. 거두거나 밭을 하나 더 갈자";
      else if (!me.inv["씨앗"] && !me.inv["콩"]) { GUIDE.target = nearestRes("grass", 1, 200); farmHow = "뿌릴 씨앗을 모으자 (마른풀을 털면 나온다)"; }
      else { GUIDE.target = { x: empty[0][2], y: empty[0][3], kind: "struct", want: me.inv["씨앗"] ? "씨 뿌리기" : "콩 심기" }; farmHow = `${S.wx ? S.wx.season : "철"} ${sd ? sd[0] : "?"}일째, 때맞춰 뿌리자`; }
    }
  }
  if (S.pos && (cur.ch || 1) === 93) {   // 두엄: 밭 곁에 더미를 만들고, 쌓고, 삭으면 퍼서 밭에 뿌린다
    const fls = myStructs().filter((st) => st[1] === "밭" || st[1] === "논"), hp = myStructs().find((st) => st[1] === "두엄 더미"), fi = hp ? hp[5] || {} : {};
    const stuff = ["비지", "뼈", "독버섯", "짚", "마른풀"].some((k) => me.inv[k]);
    if (cur.id === "compostmake" && fls.length && canCraft("두엄 더미")) { const sp = jarSpot(fls[0]); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.0) { GUIDE.target = { x: sp.x, y: sp.y, kind: "spot", strict: true }; craftName = null; farmHow = "두엄 더미는 밭 곁에"; } }
    else if (cur.id === "compostput" && hp) { craftName = null; if (stuff) { GUIDE.target = { x: hp[2], y: hp[3], kind: "struct", want: "쌓기" }; farmHow = "두엄 더미에 쌓자"; } else { GUIDE.target = nearestRes("grass", 1, 200); farmHow = "두엄 거리로 풀을 뜯자"; } }
    else if (cur.id === "composttake" && hp) { craftName = null; if (fi["거름"] > 0) { GUIDE.target = { x: hp[2], y: hp[3], kind: "struct", want: "거름 푸기" }; farmHow = "거름을 푸자"; } else if ((fi["삭는"] || 0) >= ((S.balance || {})["compost.batch"] ?? 3)) { GUIDE.target = { x: hp[2] + 1.8, y: hp[3] + 1.5, kind: "spot", strict: true }; farmHow = `두엄이 삭는 중 (${Math.ceil((fi["익음"] || 0) / 60)}분)`; } else { GUIDE.done.delete("compostput"); guideSave(); } }
    else if (cur.id === "manure" && me.inv["거름"] && fls.length) { const f = fls.slice().sort((a, b) => (((a[5] || {})["땅심"] ?? 100) - ((b[5] || {})["땅심"] ?? 100)))[0]; craftName = null; GUIDE.target = { x: f[2], y: f[3], kind: "struct", want: "거름 뿌리기" }; farmHow = `땅심이 가장 낮은 밭에 거름을 뿌리자 (${Math.round((f[5] || {})["땅심"] ?? 100)})`; }
  }
  if (S.pos && (cur.ch || 1) === 92) {   // 곶감: 덕장에 감 걸고 거두어 나눈다
    const rk = myStructs().find((st) => st[1] === "덕장"), fi = rk ? rk[5] || {} : {};
    if (cur.id === "gamhang") { craftName = null; if (!rk) { craftName = canCraft("덕장") ? "덕장" : null; farmHow = "감 걸 덕장부터 세우자"; } else if ((fi["말린 생선"] || fi["육포"] || fi["곶감"])) { GUIDE.target = { x: rk[2], y: rk[3], kind: "struct", want: "거두기" }; farmHow = "덕장의 마른 것부터 거두자"; } else { GUIDE.target = { x: rk[2], y: rk[3], kind: "struct", want: "걸기" }; farmHow = "덕장에 감을 걸자"; } }
    else if (cur.id === "gotgam" && rk) { craftName = null; if (fi["곶감"]) { GUIDE.target = { x: rk[2], y: rk[3], kind: "struct", want: "거두기" }; farmHow = "곶감이 다 됐다. 거두자"; } else if (fi["감"]) { GUIDE.target = { x: rk[2] + 1.8, y: rk[3] + 1.5, kind: "spot", strict: true }; farmHow = `감이 마르는 중 (${Math.ceil((fi["말림"] || 0) / 60)}분)`; } else { GUIDE.done.delete("gamhang"); guideSave(); } }
    else if (cur.id === "gotgamshare" && me.inv["곶감"]) {
      const v = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
      craftName = null; if (v) { GUIDE.target = { x: v[1], y: v[2], kind: "person", pid: v[0], want: "곶감 건네" }; farmHow = `${v[5]}에게 곶감을 건네자`; } else farmHow = "나눌 이웃이 보이지 않는다";
    }
  }
  if (S.pos && (cur.ch || 1) === 91) {   // 다듬이: 다듬잇돌 자리·삼베 챙기기·두드리기
    const h = homeStruct(), ds = myStructs().find((st) => st[1] === "다듬잇돌"), store = myStructs().find((st) => st[1] === "창고"), sv = (store && store[5]) || {};
    const fetch = (it, n, why) => { if (sv[it] && !bagFull(me)) { GUIDE.fetch = [it, Math.min(sv[it], n)]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = why; craftName = null; return true; } return false; };
    if (cur.id === "dadumstone" && h && canCraft("다듬잇돌")) { const sp = jarSpot(h); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.0) { GUIDE.target = { x: sp.x, y: sp.y, kind: "spot", strict: true }; craftName = null; farmHow = "다듬잇돌은 집 곁 빈터에"; } }
    else if (cur.id === "dadum" && ds) {
      const need = 3 - (me.inv["다듬은 삼베"] || 0);
      if (!me.inv["삼베"]) { if (!fetch("삼베", need, "다듬을 삼베를 챙기자")) { craftName = canCraft("삼베") ? "삼베" : null; farmHow = "다듬을 삼베를 짜자 (베틀)"; } }
      else { craftName = null; GUIDE.target = { x: ds[2], y: ds[3], kind: "struct", want: "삼베 두드리기" }; farmHow = `다듬잇돌에 삼베를 두드리자 (${3 - need}/3)`; }
    } else if (cur.id === "durumagi" && !canCraft("두루마기") && !me.inv["실"] && !fetch("실", 1, "창고의 실을 챙기자")) { craftName = canCraft("실") ? "실" : null; farmHow = "옷 지을 실을 잣자"; }
  }
  if (S.pos && (cur.ch || 1) === 90) {   // 대장간: 부탁받은 쇠도끼를 벼려 건넨다 (쇠가 없으면 89장처럼 사철·숯으로 다시)
    const od = me.smithOrder, h = homeStruct(), bl = myStructs().find((st) => st[1] === "쇠부리 가마"), store = myStructs().find((st) => st[1] === "창고"), sv = (store && store[5]) || {};
    const fetch = (it, n, why) => { if (sv[it] && !bagFull(me)) { GUIDE.fetch = [it, Math.min(sv[it], n)]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = why; craftName = null; return true; } return false; };
    const ore = (S.balance || {})["iron.ore"] ?? 4, coal = (S.balance || {})["iron.coal"] ?? 3;
    if (cur.id === "smithorder") { craftName = null; GUIDE.target = h ? { x: h[2] + 1.5, y: h[3] + 2.5, kind: "spot", strict: true } : { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true }; farmHow = "쇠를 부린다는 소문이 났다. 집에서 이웃이 찾아오기를 기다리자"; }
    else if (od && cur.id === "smithforge") {
      const fi = bl ? bl[5] || {} : {};
      if (canCraft(od[2])) craftName = od[2];
      else if (!me.inv["쇠"] && !fetch("쇠", 1, "창고의 쇠를 챙기자")) {
        craftName = null;
        if (bl && fi["쇠"] > 0) { GUIDE.target = { x: bl[2], y: bl[3], kind: "struct", want: "쇠 꺼내기" }; farmHow = "가마에서 쇠를 꺼내자"; }
        else if (bl && fi["부리는"] > 0) { GUIDE.target = { x: bl[2] + 1.8, y: bl[3] + 1.2, kind: "spot", strict: true }; farmHow = `풀무를 밟자 (${Math.ceil(fi["부리는"])}초)`; }
        else if ((me.inv["사철"] || 0) < ore && !fetch("사철", ore, "창고의 사철을 챙기자")) { const ry = h ? h[3] : S.pos.y, side = (h ? h[2] : S.pos.x) > riverX(ry) ? 1 : -1; GUIDE.target = bagFull(me) ? unloadTarget(me) : { x: riverX(ry) + side * (riverW(ry) / 2 + 2.2), y: ry, kind: "spot", want: "사철" }; farmHow = `쇠 부릴 사철을 거르자 (${me.inv["사철"] || 0}/${ore})`; }
        else if ((me.inv["숯"] || 0) < coal && !fetch("숯", coal, "창고의 숯을 챙기자")) farmHow = `숯 ${coal}이 있어야 한다. 숯가마에서 굽자`;
        else if (bl) { GUIDE.target = { x: bl[2], y: bl[3], kind: "struct", want: "쇠부리 가마 지피기" }; farmHow = "쇠부리 가마를 지피자"; }
      } else if ((me.inv["끈"] || 0) < 1 && !fetch("끈", 1, "자루 묶을 끈을 챙기자")) { craftName = canCraft("끈") ? "끈" : null; if (!craftName) GUIDE.target = nearestRes("grass", 1, 200); farmHow = "자루 묶을 끈을 꼬자"; }
      else if ((me.inv["나뭇가지"] || 0) < 1 && !fetch("나뭇가지", 1, "자루 할 나뭇가지를 챙기자")) { craftName = null; GUIDE.target = nearestRes("tree", 1, 200); farmHow = "자루 할 나뭇가지를 꺾자"; }
    } else if (od && cur.id === "smithgive") {
      const b = curPeople().find((q) => q[0] === od[0]); craftName = null;
      if (!me.inv[od[2]]) { GUIDE.done.delete("smithforge"); guideSave(); }
      else if (b) { GUIDE.target = { x: b[1], y: b[2], kind: "person", pid: b[0], want: `${od[2]} 건네` }; farmHow = josa(`${od[1]}에게 ${od[2]}을(를) 건네자 (조가비 ${od[3]})`); }
      else farmHow = josa(`${od[1]}을(를) 찾아가자`);
    } else if (!od && cur.id !== "smithorder") { GUIDE.done.delete("smithorder"); guideSave(); }
  }
  if (S.pos && (cur.ch || 1) === 89) {   // 쇠부리: 사철 거르기 → 가마 쌓기 → 숯으로 부리기 → 풀무질하며 기다려 꺼내기
    const h = homeStruct(), bl = myStructs().find((st) => st[1] === "쇠부리 가마"), store = myStructs().find((st) => st[1] === "창고"), sv = (store && store[5]) || {};
    const fetch = (it, n, why) => { if (sv[it] && !bagFull(me)) { GUIDE.fetch = [it, Math.min(sv[it], n)]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = why; craftName = null; return true; } return false; };
    const ore = (S.balance || {})["iron.ore"] ?? 4, coal = (S.balance || {})["iron.coal"] ?? 3;
    if (cur.id === "sachul") {
      craftName = null;
      if (!me.inv["토기"] && !me.inv["물 토기"]) { if (!fetch("토기", 1, "사철 거를 토기를 챙기자")) { craftName = canCraft("토기") ? "토기" : null; farmHow = "사철 거를 토기를 빚자"; } }
      else if (S.wx && S.wx.season === "겨울") { GUIDE.target = h ? { x: h[2] + 1.5, y: h[3] + 2.5, kind: "spot", strict: true } : null; farmHow = "강이 얼었다. 봄에 사철을 거르자"; }
      else if (bagFull(me)) { GUIDE.target = unloadTarget(me); farmHow = "가방이 꽉 찼다. 짐을 덜자"; }
      else { const ry = h ? h[3] : S.pos.y, side = (h ? h[2] : S.pos.x) > riverX(ry) ? 1 : -1; GUIDE.target = { x: riverX(ry) + side * (riverW(ry) / 2 + 2.2), y: ry, kind: "spot", want: "사철" }; farmHow = `강가 모래톱에서 사철을 거르자 (${me.inv["사철"] || 0}/${ore})`; }
    } else if (cur.id === "bloomery" && h) {
      if (canCraft("쇠부리 가마")) { const sp = jarSpot(h); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.0) { GUIDE.target = { x: sp.x, y: sp.y, kind: "spot", strict: true }; craftName = null; farmHow = "쇠부리 가마는 집 곁 빈터에"; } }
      else if ((me.inv["진흙"] || 0) < 4 && !fetch("진흙", 4, "창고의 진흙을 챙기자")) { craftName = null; GUIDE.target = nearestRes("clay", 1, 400); farmHow = "강가에서 진흙을 파 오자"; }
      else if ((me.inv["돌"] || 0) < 8 && !fetch("돌", 8, "창고의 돌을 챙기자")) { craftName = null; GUIDE.target = nearestRes("stone", 1, 300); farmHow = "돌을 모으자"; }
      else if (!me.inv["가죽"] && !fetch("가죽", 1, "풀무 만들 가죽을 챙기자")) { craftName = null; farmHow = "풀무 만들 가죽이 있어야 한다 (사냥)"; }
    } else if (cur.id === "ironsmelt" && bl) {
      if ((me.inv["사철"] || 0) < ore && !fetch("사철", ore, "창고의 사철을 챙기자")) { GUIDE.done.delete("sachul"); guideSave(); }
      else if ((me.inv["숯"] || 0) < coal && !fetch("숯", coal, "창고의 숯을 챙기자")) { const ck = myStructs().find((st) => st[1] === "숯가마"); craftName = null; if (ck) GUIDE.target = { x: ck[2], y: ck[3], kind: "struct" }; farmHow = `숯 ${coal}이 있어야 한다. 숯가마에서 숯을 굽자`; }
      else if (!GUIDE.fetch) { craftName = null; GUIDE.target = { x: bl[2], y: bl[3], kind: "struct", want: "쇠부리 가마 지피기" }; farmHow = "사철과 숯을 넣고 쇠부리 가마를 지피자"; }
    } else if (cur.id === "irontake" && bl) {
      const fi = bl[5] || {}; craftName = null;
      if (fi["쇠"] > 0) { GUIDE.target = { x: bl[2], y: bl[3], kind: "struct", want: "쇠 꺼내기" }; farmHow = "쇠가 다 됐다. 꺼내자"; }
      else if (fi["부리는"] > 0) { GUIDE.target = { x: bl[2] + 1.8, y: bl[3] + 1.2, kind: "spot", strict: true }; farmHow = `가마 곁에서 풀무를 밟자 (${Math.ceil(fi["부리는"])}초)`; }
      else { GUIDE.done.delete("ironsmelt"); guideSave(); }
    }
  }
  if (S.pos && (cur.ch || 1) === 88) {   // 늑대 울음: 우리 곁에 횃대를 세우고, 늑대가 오는 밤엔 불을 밝힌다
    const pen = penOf(), h = homeStruct(), store = myStructs().find((st) => st[1] === "창고"), sv = (store && store[5]) || {};
    const fetch = (it, n, why) => { if (sv[it] && !bagFull(me)) { GUIDE.fetch = [it, Math.min(sv[it], n)]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = why; craftName = null; return true; } return false; };
    const need = (it, n, res) => { if ((me.inv[it] || 0) >= n) return false; if (!fetch(it, n, `창고의 ${it}을(를) 챙기자`)) { craftName = it === "장작" && canCraft("장작") ? "장작" : null; if (!craftName) GUIDE.target = nearestRes(res, 1, 200); farmHow = `${it}을(를) 모으자`; } return true; };
    const rad = ((S.balance || {})["torchpost.radius"] ?? 5) + 2, post = pen && myStructs().find((st) => st[1] === "횃대" && dist(st[2], st[3], pen[2], pen[3]) < rad);
    const dk = (S.snaps[S.snaps.length - 1] || {}).dark || 0, hf = h ? S.fires.filter((f) => f[4] && dist(f[1], f[2], h[2], h[3]) < 40).sort((a, b) => dist(a[1], a[2], h[2], h[3]) - dist(b[1], b[2], h[2], h[3]))[0] : nearFire(40, true);
    const waitAt = (why) => { craftName = null; GUIDE.target = hf ? { x: hf[1] + 1.5, y: hf[2] + 1.5, kind: "spot", strict: true } : { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true }; farmHow = why; };
    if (pen && cur.id === "wolfpost" && !post) {
      if (!canCraft("횃대")) { need("장작", 2, "tree") || need("돌", 3, "rock") || need("마른풀", 1, "grass"); }
      else {
        const ok = (q) => !S.structs.some((st) => dist(st[2], st[3], q.x, q.y) < (st[1] === "횃대" ? 6.5 : 4.3)) && !S.fires.some((f) => dist(f[1], f[2], q.x, q.y) < 3) && !inWreck(q.x, q.y) && cellAt(q.x, q.y) !== TERRAIN.w;
        const sp = [[0, 4.6], [4.6, 0], [-4.6, 0], [0, -4.6], [3.4, 3.4], [-3.4, 3.4], [3.4, -3.4], [-3.4, -3.4], [0, 6], [6, 0], [-6, 0]].map(([dx, dy]) => ({ x: pen[2] + dx, y: pen[3] + dy })).find(ok);
        if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.0) { GUIDE.target = { x: sp.x, y: sp.y, kind: "spot", strict: true }; craftName = null; farmHow = `횃대는 ${pen[1]} 바로 곁에`; }
        else if (!sp) farmHow = `${pen[1]} 곁에 빈자리가 없다`;
      }
    } else if (pen && cur.id === "wolfnight") {
      const warn = (me.wolfWarn || [])[0], left = post ? ((post[5] || {})["불"] || 0) : 0;
      if (!(S.wx && S.wx.season === "겨울")) waitAt("늑대는 겨울밤에 내려온다. 겨울을 기다리자");
      else if (!post) { GUIDE.done.delete("wolfpost"); guideSave(); }
      else if ((warn || dk > 0.3) && left < 200) {
        if (!me.inv["장작"] && need("장작", 1, "tree")) {}
        else { craftName = null; GUIDE.target = { x: post[2], y: post[3], kind: "struct", want: "횃대에" }; farmHow = warn ? `늑대 울음! ${pen[1]} 곁 횃대에 불을 밝히자` : `밤새 ${pen[1]} 곁 횃대가 꺼지지 않게`; }
      } else if (dk > 0.3) waitAt(warn ? josa(`횃대가 ${pen[1]}을(를) 지킨다. 불가에서 기다리자 (${warn[3] != null ? warn[3] + "초 뒤" : "밤이 깊으면"} 늑대)`) : "오늘 밤은 조용하다. 내일 밤을 기다리자");
      else waitAt("해 질 녘 늑대 울음이 들리는지 귀 기울이자");
    }
  }
  if (S.pos && (cur.ch || 1) === 87) {   // 맷돌과 두부: 재료가 모자라면 창고에서, 콩물엔 물 토기, 나누기는 가까운 이웃에게
    const store = myStructs().find((st) => st[1] === "창고"), sv = (store && store[5]) || {};
    const fetch = (it, n, why) => { if (sv[it] && !bagFull(me)) { GUIDE.fetch = [it, Math.min(sv[it], n)]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = why; craftName = null; return true; } return false; };
    if (cur.id === "kongmul" && !canCraft("콩물")) {
      if ((me.inv["콩"] || 0) < 3 && !fetch("콩", 3, "갈 콩을 창고에서 챙기자")) farmHow = "콩 3이 있어야 한다. 밭에 콩을 심어 거두자";
      else if (!me.inv["물 토기"] && (me.inv["토기"] || fetch("토기", 1, "물 길을 토기를 챙기자"))) { if (!GUIDE.fetch) { craftName = null; GUIDE.target = riverSpot(S.pos.y); farmHow = "토기에 강물을 긷자"; } }
    } else if (cur.id === "dubu" && !canCraft("두부") && me.inv["콩물"] && !me.inv["소금"] && !fetch("소금", 1, "간수로 칠 소금을 챙기자")) { craftName = null; GUIDE.target = nearestRes("salt", 1, 900); farmHow = "간수로 칠 소금을 캐 오자"; }
    else if (cur.id === "dubushare" && me.inv["두부"]) {
      const v = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
      craftName = null;
      if (v) { GUIDE.target = { x: v[1], y: v[2], kind: "person", pid: v[0], want: "두부 나눠" }; GUIDE.share = "두부"; farmHow = `${v[5]}에게 두부 한 모를 건네자`; } else farmHow = "나눌 이웃이 보이지 않는다";
    } else if (cur.id === "dubushare" && !me.inv["두부"]) { craftName = canCraft("두부") ? "두부" : canCraft("콩물") ? "콩물" : null; farmHow = "나눌 두부를 다시 만들자"; }
  }
  if (S.pos && (cur.ch || 1) === 86) {   // 허수아비: 밭가에 세우고 삿갓을 씌운 뒤, 밭을 비워 참새를 쫓게 한다
    const fls = myStructs().filter((st) => st[1] === "밭" || st[1] === "논"), sc = myStructs().find((st) => st[1] === "허수아비");
    const store = myStructs().find((st) => st[1] === "창고"), sv = (store && store[5]) || {};
    const fetch = (it, n, why) => { if (sv[it] && !bagFull(me)) { GUIDE.fetch = [it, Math.min(sv[it], n)]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = why; craftName = null; return true; } return false; };
    const need = (it, n, res) => { if ((me.inv[it] || 0) >= n) return false; if (!fetch(it, n, `창고의 ${it}을(를) 챙기자`)) { craftName = it === "끈" && canCraft("끈") ? "끈" : null; if (!craftName) GUIDE.target = nearestRes(res, 1, 200); farmHow = `${it}을(를) 모으자`; } return true; };
    const ripe = fls.find((st) => ((st[5] || {})["자람"] || 0) >= ((S.balance || {})["bird.ripe"] ?? 60) && ((st[5] || {})["씨앗"] || (st[5] || {})["콩"] || (st[5] || {})["볍씨"]));
    if (cur.id === "hsmake" && fls.length) {
      if (!canCraft("허수아비")) { need("마른풀", 4, "grass") || need("나뭇가지", 3, "tree") || need("끈", 1, "grass"); }
      else { const sp = jarSpot(fls[0]); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.0) { GUIDE.target = { x: sp.x, y: sp.y, kind: "spot", strict: true }; craftName = null; farmHow = "허수아비는 밭에서 몇 걸음 떨어진 곳에 세우자"; } else craftName = "허수아비"; }
    } else if (cur.id === "hsmake") { craftName = "밭"; farmHow = "지킬 밭부터 갈자"; }
    else if (cur.id === "hshat" && sc) {
      if (!me.inv["삿갓"]) { if (canCraft("삿갓")) { craftName = "삿갓"; farmHow = "허수아비에게 씌울 삿갓을 엮자"; } else { need("마른풀", 4, "grass") || need("나뭇가지", 3, "tree") || need("끈", 1, "grass"); } }
      else { craftName = null; GUIDE.target = { x: sc[2], y: sc[3], kind: "struct", want: "삿갓" }; farmHow = "허수아비에게 삿갓을 씌우자"; }
    } else if (cur.id === "hssave" && sc) {
      const guard = ((S.balance || {})["farm.guard_range"] ?? 8) + 3;
      if (!ripe) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true }; farmHow = "밭이 여물면 참새가 온다. 씨를 뿌리고 물을 주며 기다리자"; }
      else if (dist(ripe[2], ripe[3], S.pos.x, S.pos.y) < guard) { const h = homeStruct(), ax = h ? h[2] : ripe[2] - 14, ay = h ? h[3] + 3 : ripe[3]; const d = Math.max(dist(ax, ay, ripe[2], ripe[3]), 0.01), k = Math.max(guard + 1, d) / d; craftName = null; GUIDE.target = { x: ripe[2] + (ax - ripe[2]) * k, y: ripe[3] + (ay - ripe[3]) * k, kind: "spot", strict: true }; farmHow = "사람이 곁에 있으면 참새가 오지 않는다. 밭에서 물러나 허수아비에게 맡기자"; }
      else { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true }; farmHow = `허수아비가 밭을 지킨다 (쫓은 참새 떼 ${me.scareSaves || 0}, 쪼인 포기 ${me.sparrowLosses || 0})`; }
    }
  }
  if (S.pos && (cur.ch || 1) === 85 && (cur.id === "thatch" || cur.id === "thatchhelp")) {   // 이엉 잇기: 삭은 지붕에 이엉을 얹는다 (이웃과 함께면 더 두텁게)
    const h = homeStruct(), roof = h ? ((h[5] || {})["지붕"] ?? 100) : 100, full = (S.balance || {})["thatch.full"] ?? 90;
    const store = myStructs().find((st) => st[1] === "창고"), sv = (store && store[5]) || {};
    const fetch = (it, n, why) => { if (sv[it] && !bagFull(me)) { GUIDE.fetch = [it, Math.min(sv[it], n)]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = why; craftName = null; return true; } return false; };
    const nb = h && curPeople().filter((q) => q[0] !== S.me.id && dist(q[1], q[2], h[2], h[3]) < ((S.balance || {})["thatch.near"] ?? 10) - 1).length;
    const homeAt = h && { x: h[2], y: h[3], kind: "struct", want: "이엉" };
    if (!h) farmHow = "집이 있어야 지붕을 잇는다";
    else if (roof >= full) { craftName = null; GUIDE.target = { x: h[2] + 1.5, y: h[3] + 2.5, kind: "spot", strict: true }; farmHow = `지붕이 아직 튼튼하다 (${Math.round(roof)}). 삭으면 다시 잇자`; }
    else if (!me.inv["이엉"]) {
      if ((me.inv["마른풀"] || 0) < 6 && !fetch("마른풀", 6, "이엉 엮을 마른풀을 챙기자")) { craftName = null; GUIDE.target = nearestRes("grass", 1, 200); farmHow = "이엉 엮을 마른풀을 뜯자"; }
      else if (!me.inv["끈"] && !fetch("끈", 1, "이엉 묶을 끈을 챙기자")) { craftName = canCraft("끈") ? "끈" : null; if (!craftName) GUIDE.target = nearestRes("grass", 1, 200); farmHow = "끈을 꼬자"; }
      else { craftName = "이엉"; farmHow = "이엉을 엮자"; }
    } else if (cur.id === "thatch" || me.pumasiHelpers > 0 || nb) { craftName = null; GUIDE.target = homeAt; farmHow = `지붕에 이엉을 잇자 (지붕 ${Math.round(roof)}${nb || me.pumasiHelpers ? ", 이웃이 거든다" : ""})`; }
    else if (!me.pumasiToday && me.village) {
      const v = curPeople().filter((q) => q[0] !== S.me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
      if (v && dist(v[1], v[2], S.pos.x, S.pos.y) > 30) { craftName = null; GUIDE.target = { x: v[1], y: v[2], kind: "spot", strict: true }; farmHow = `${v[5]} 곁으로 가서 품앗이를 청하자`; }
      else if (v) { craftName = null; GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "품앗이 청하기" }; farmHow = "지붕 이을 일손을 품앗이로 청하자"; }
      else { GUIDE.target = { x: h[2] + 1.5, y: h[3] + 2.5, kind: "spot", strict: true }; farmHow = "이웃이 오면 함께 지붕을 잇자"; }
    } else { craftName = null; GUIDE.target = { x: h[2] + 1.5, y: h[3] + 2.5, kind: "spot", strict: true }; farmHow = "이웃이 집 곁에 오면 함께 지붕을 잇자"; }
  }
  if (S.pos && (cur.ch || 1) === 84 && cur.id === "jwibul") {   // 쥐불놀이: 겨울·봄 밤에 불 붙은 횃불로 빈 밭둑을 태운다
    const h = homeStruct(), dk = (S.snaps[S.snaps.length - 1] || {}).dark || 0, needDark = (S.balance || {})["jwibul.dark"] ?? 0.4;
    const hf = h ? S.fires.filter((f) => f[4] && dist(f[1], f[2], h[2], h[3]) < 40).sort((a, b) => dist(a[1], a[2], h[2], h[3]) - dist(b[1], b[2], h[2], h[3]))[0] : nearFire(40, true);
    const fls = myStructs().filter((st) => (st[1] === "밭" || st[1] === "논") && !((st[5] || {})["씨앗"] || (st[5] || {})["콩"] || (st[5] || {})["볍씨"]) && (st[5] || {})["쥐불"] !== me.jwibulYear)
      .sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y));
    const waitAt = (why) => { craftName = null; GUIDE.target = hf ? { x: hf[1] + 1.5, y: hf[2] + 1.5, kind: "spot", strict: true } : null; farmHow = why; };
    if (S.wx && !["겨울", "봄"].includes(S.wx.season)) waitAt("쥐불은 겨울 끝·봄 갈이 전에 놓는다. 철을 기다리자");
    else if (!fls.length) {
      if (myStructs().some((st) => st[1] === "밭")) waitAt("밭이 비면 쥐불을 놓자 (심은 것을 거둔 뒤)");
      else { craftName = "밭"; if (h && dist(h[2], h[3], S.pos.x, S.pos.y) > 9) GUIDE.target = { x: h[2] + 4, y: h[3] + 1, kind: "spot" }; farmHow = "쥐불 놓을 밭부터 갈자"; }
    } else if (!(me.torch > 0) && !me.inv["횃불"]) { craftName = canCraft("횃불") ? "횃불" : null; if (!craftName) GUIDE.target = nearestRes("grass", 1, 200); farmHow = "횃불을 만들자 (나뭇가지 1, 마른풀 1)"; }
    else if (dk < needDark) waitAt("해가 지기를 기다리자. 어두워야 쥐불이 잘 보인다");
    else if (!(me.torch > 0)) { craftName = null; if (hf) GUIDE.target = { x: hf[1], y: hf[2], kind: "fire", want: "횃불에 불" }; farmHow = "모닥불에서 횃불에 불을 옮기자"; }
    else { const f = fls[0]; craftName = null; GUIDE.target = { x: f[2], y: f[3], kind: "struct", want: "쥐불" }; farmHow = `${f[1]}둑에 쥐불을 놓자 · 횃불 ${Math.round(me.torch / 60)}분 남음`; }
  }
  if (S.pos && (cur.ch || 1) === 83) {   // 돌림병: 쑥 연기를 피우고 앓는 이웃에게 약탕을
    const h = homeStruct(), store = myStructs().find((st) => st[1] === "창고"), sv = (store && store[5]) || {};
    const hf = h ? S.fires.filter((f) => f[4] && dist(f[1], f[2], h[2], h[3]) < 40).sort((a, b) => dist(a[1], a[2], h[2], h[3]) - dist(b[1], b[2], h[2], h[3]))[0] : nearFire(40, true);
    const fetch = (it, n, why) => { if (sv[it] && !bagFull(me)) { GUIDE.fetch = [it, Math.min(sv[it], n)]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = why; craftName = null; return true; } return false; };
    if (cur.id === "ssuk" && (me.inv["약초"] || 0) < 2 && !fetch("약초", 2, "창고의 약초를 챙기자")) { craftName = null; GUIDE.target = nearestRes("herb", 1, 300); farmHow = "쑥으로 쓸 약초를 캐자"; }
    else if (cur.id === "smudge" && hf) { craftName = null; GUIDE.target = { x: hf[1], y: hf[2], kind: "fire", want: "쑥 다발" }; }
    else if (cur.id === "plaguecure") {
      const sick = curPeople().filter((q) => q[0] !== S.me.id && (q[4] & 512)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
      if (!me.inv["약탕"]) {
        if (!fetch("약탕", 1, "창고의 약탕을 챙기자")) {
          if ((me.inv["약초"] || 0) >= 2 && me.inv["토기"]) { craftName = "약탕"; if (hf && dist(hf[1], hf[2], S.pos.x, S.pos.y) > 3) { GUIDE.target = { x: hf[1], y: hf[2], kind: "fire", strict: true }; craftName = null; } farmHow = "불가에서 약탕을 달이자"; }
          else if ((me.inv["약초"] || 0) < 2 && !fetch("약초", 2, "약탕 달일 약초를 챙기자")) { craftName = null; GUIDE.target = nearestRes("herb", 1, 300); farmHow = "약탕 달일 약초를 캐자"; }
          else if (!me.inv["토기"] && !fetch("토기", 1, "약탕 달일 토기를 챙기자")) { craftName = canCraft("토기") ? "토기" : null; farmHow = "약탕 달일 토기를 빚자"; }
        }
      } else if (sick) { craftName = null; GUIDE.target = { x: sick[1], y: sick[2], kind: "person", pid: sick[0], want: "약탕 건네기" }; farmHow = josa(`${sick[5]}이(가) 돌림병을 앓는다. 약탕을 건네자`); }
      else { craftName = null; if (hf) GUIDE.target = { x: hf[1] + 1.5, y: hf[2] + 1.5, kind: "spot", strict: true }; farmHow = "앓는 이웃이 생기면 약탕을 건네자. 쑥 연기 곁에서 기다리자"; }
    }
  }
  if (S.pos && (cur.ch || 1) === 82) {   // 혼례: 가장 고마워하는 이웃에게 먹을 것을 건네 가까워지고 청혼한다
    const need = (S.balance || {})["wed.trust"] ?? 4, cands = me.wedCands || [], best = cands[0], who = best && curPeople().find((q) => q[0] === best[0]);
    const store = myStructs().find((st) => st[1] === "창고"), sv = (store && store[5]) || {};
    const food = ["구운 고기", "육포", "구운 물고기", "떡", "열매", "조 죽"].find((k) => me.inv[k]), sfood = ["구운 고기", "육포", "열매", "떡"].find((k) => sv[k]);
    if (cur.id === "wedfriend" && who) {
      craftName = null;
      if (food) { GUIDE.target = { x: who[1], y: who[2], kind: "person", pid: who[0], want: "나눠 주기" }; farmHow = josa(`${who[5]}에게 ${food}을(를) 건네자 (고마움 ${best[1]}/${need})`); }
      else if (sfood && !bagFull(me)) { GUIDE.fetch = [sfood, Math.min(sv[sfood], 4)]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = `창고의 ${sfood}을(를) 선물로 챙기자`; }
      else { GUIDE.target = nearestRes("bush", 1, 200); farmHow = "선물할 열매를 따자"; }
    } else if (cur.id === "wedding" && me.inv["청실홍실"]) {
      const ok = cands.find((c) => c[1] >= need), q = ok && curPeople().find((x) => x[0] === ok[0]);
      if (q) { GUIDE.target = { x: q[1], y: q[2], kind: "person", pid: q[0], want: "청혼하기" }; farmHow = `${q[5]}에게 청실홍실을 내밀자`; }
      else { GUIDE.done.delete("wedfriend"); guideSave(); }
    }
  }
  if (S.pos && (cur.ch || 1) === 81) {   // 산불: 물 토기를 길어 타는 나무에 끼얹는다
    const h = homeStruct(), store = myStructs().find((st) => st[1] === "창고"), sv = (store && store[5]) || {};
    const fires = (S.wf || []).slice().sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y)), fire = fires[0];
    const heat = (S.balance || {})["wildfire.heat"] ?? 2.5;
    craftName = null;
    if (me.inv["물 토기"] && fire && cur.id !== "wfpot") {   // 불길(데는 거리) 바로 밖, 내 쪽에서 끼얹는다
      const r = heat + 0.8, base = Math.atan2(S.pos.y - fire[2], S.pos.x - fire[1]), cool = (q) => fires.every((f) => dist(f[1], f[2], q.x, q.y) > heat + 0.4);
      const spots = [0, 0.6, -0.6, 1.2, -1.2, 1.8, -1.8, 2.5, -2.5, Math.PI].map((da) => ({ x: fire[1] + Math.cos(base + da) * r, y: fire[2] + Math.sin(base + da) * r }));
      const sp = spots.find(cool), hot = fires.some((f) => dist(f[1], f[2], S.pos.x, S.pos.y) < heat + 0.3);
      if (dist(fire[1], fire[2], S.pos.x, S.pos.y) < heat + 1.3) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "불 끄기", strict: true }; farmHow = `물을 끼얹자! (타는 나무 ${fires.length}그루)`; }   // 닿으면 바로 끼얹는다
      else if (hot) { const f0 = fires[0], dd = Math.max(dist(f0[1], f0[2], S.pos.x, S.pos.y), 0.01); GUIDE.target = sp || { x: S.pos.x + (S.pos.x - f0[1]) / dd * 3, y: S.pos.y + (S.pos.y - f0[2]) / dd * 3 }; GUIDE.target.kind = "spot"; GUIDE.target.strict = true; farmHow = "뜨겁다! 불길 밖으로 물러서자"; }
      else if (sp) { GUIDE.target = { x: sp.x, y: sp.y, kind: "spot", want: "불 끄기", strict: true }; farmHow = `타는 나무 ${fires.length}그루. 불길에 데지 않게 곁에서 끼얹자`; }
      else farmHow = "불길이 너무 세다. 가장자리부터 끄자";
    } else if (!me.inv["물 토기"] && (cur.id === "wfpot" || fire)) {
      if (me.inv["토기"]) { GUIDE.target = riverSpot(S.pos.y); farmHow = "토기에 강물을 길어 오자"; }
      else if (sv["토기"] && !bagFull(me)) { GUIDE.fetch = ["토기", Math.min(2, sv["토기"])]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = "창고의 토기를 챙기자"; }
      else if (canCraft("토기")) { craftName = "토기"; farmHow = "물을 길을 토기를 빚자"; }
      else { GUIDE.target = nearestRes("clay", 1, 300); farmHow = "토기를 빚을 진흙을 캐 오자"; }
    } else if (!fire && cur.id !== "wfpot") {
      const hf = h ? S.fires.filter((f) => f[4] && dist(f[1], f[2], h[2], h[3]) < 40)[0] : null;
      if (hf) GUIDE.target = { x: hf[1] + 1.5, y: hf[2] + 1.5, kind: "spot", strict: true };
      farmHow = (me.dryDays || 0) > 1 ? `비가 ${me.dryDays}일째 오지 않았다. 불을 비울 땐 조심하자` : "산불이 나면 바로 끄러 가자. 모닥불 곁을 지키자";
    }
  }
  if (S.pos && (cur.ch || 1) === 80) {   // 기우제: 사람 많은 불가(마을)에서 빈다
    const h = homeStruct(), OFF = ["떡", "막걸리", "구운 고기", "꿀떡", "쌀밥", "삶은 알", "구운 물고기"], store = myStructs().find((st) => st[1] === "창고"), sv = (store && store[5]) || {};
    const off = OFF.find((k) => me.inv[k]), so = OFF.find((k) => sv[k]);
    const hf = h ? S.fires.filter((f) => f[4] && dist(f[1], f[2], h[2], h[3]) < 40).sort((a, b) => dist(a[1], a[2], h[2], h[3]) - dist(b[1], b[2], h[2], h[3]))[0] : nearFire(40, true);
    if (!off && cur.id !== "giujerain" || !off && !(me.giujeing > 0)) {
      if (so && !bagFull(me)) { craftName = null; GUIDE.fetch = [so, 1]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = `창고의 ${so}을(를) 제물로 챙기자`; }
      else if (me.inv["생고기"] && canCraft("구운 고기")) { craftName = "구운 고기"; farmHow = "제물로 고기를 굽자"; }
      else { craftName = null; GUIDE.target = nearestRes("deer", 1, 300) || nearestRes("bush", 1, 200); farmHow = "제물로 올릴 고기를 마련하자"; }
    } else if (cur.id !== "giujeoff") {
      craftName = null;
      if (!S.wx || S.wx.season !== "여름") farmHow = "기우제는 가문 여름에 지낸다. 여름을 기다리자";
      else if (S.wx.w === "rain" || S.wx.w === "storm") { farmHow = "비가 온다. 비가 그치면 빌자"; if (hf) GUIDE.target = { x: hf[1] + 1.5, y: hf[2] + 1.5, kind: "spot", strict: true }; }
      else if (me.giujeing > 0 || me.giujeRest > 0) { if (hf) GUIDE.target = { x: hf[1] + 1.5, y: hf[2] + 1.5, kind: "spot", strict: true }; farmHow = me.giujeing > 0 ? `하늘에 빌고 있다 (${me.giujeing}초)` : `하늘이 답하기를 기다리자 (${me.giujeRest}초 뒤 다시)`; }
      else if (hf) GUIDE.target = { x: hf[1] + 1.5, y: hf[2] + 1.5, kind: "spot", want: "기우제 지내기", strict: true };
    }
  }
  if (S.pos && (cur.ch || 1) === 79) {   // 장날
    const h = homeStruct(), stall = myStructs().find((st) => st[1] === "가판"), store = myStructs().find((st) => st[1] === "창고"), sv = (store && store[5]) || {};
    const KEEP = ["돌도끼", "돌창", "활", "화살", "라이터", "휴대폰", "부싯돌", "횃불", "수레", "가죽옷", "돌괭이", "낚싯대", "도롱이", "삿갓", "지게", "말", "달구지", "초코바"];
    const sellable = (it) => stall && !KEEP.includes(it) && it !== "조가비" && stallSells(stall, it) && !(recipes[it] && recipes[it].place);
    if (cur.id === "jangstall" && h && canCraft("가판")) {
      const sp = [[5, 8], [-5, 8], [8, 5], [-8, 5]].map(([dx, dy]) => ({ x: h[2] + dx, y: h[3] + dy })).find((q) => !S.structs.some((st) => dist(st[2], st[3], q.x, q.y) < 4.3) && !S.fires.some((f) => dist(f[1], f[2], q.x, q.y) < 3)) || { x: h[2] + 5, y: h[3] + 8 };
      if (dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.0) { GUIDE.target = { x: sp.x, y: sp.y, kind: "spot", strict: true }; craftName = null; farmHow = "가판은 사람이 지나는 집 앞 길가에"; }
    } else if (cur.id === "jangput" && stall) {
      const it = Object.keys(me.inv).filter(sellable).sort((a, b) => (me.inv[b] || 0) - (me.inv[a] || 0))[0];
      if (it) { if (dist(stall[2], stall[3], S.pos.x, S.pos.y) < 3.2) S.selItem = it; GUIDE.target = { x: stall[2], y: stall[3], kind: "struct", want: `가판에 ${it} 올리기`, strict: true }; }
      else { const si = Object.keys(sv).find((k) => sv[k] >= 2 && sellable(k)); if (si && !bagFull(me)) { GUIDE.fetch = [si, Math.min(sv[si], 4)]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = `창고의 ${si}을(를) 가판에 내자`; } else { GUIDE.target = nearestRes("grass", 1, 120); farmHow = "팔 마른풀이라도 모으자"; } }
    } else if ((cur.id === "jangcall" || cur.id === "jangsell") && stall) {
      const goods = Object.keys(stall[5] || {}).filter((k) => k !== "조가비");
      if (!goods.length) { GUIDE.done.delete("jangput"); guideSave(); }
      else if (!me.jangnalToday) { GUIDE.target = { x: stall[2] + 1.5, y: stall[3] + 2, kind: "spot", strict: true }; farmHow = me.jangnalNext ? `장날은 ${me.jangnalNext}일 뒤. 그동안 팔 물건을 모으자` : "장이 파했다. 다음 장날을 기다리자"; }
      else if (!(me.jangnalRest > 0)) GUIDE.target = { x: stall[2], y: stall[3], kind: "struct", want: "손님 부르기", strict: true };
      else { GUIDE.target = { x: stall[2] + 1.5, y: stall[3] + 2, kind: "spot", strict: true }; farmHow = `손님을 기다리자 (오늘 ${me.jangnalBest || 0}개)`; }
    }
  }
  if (S.pos && (cur.ch || 1) === 78) {   // 도롱이와 삿갓
    const store = myStructs().find((st) => st[1] === "창고"), sv = (store && store[5]) || {}, h = homeStruct();
    const lack = cur.id === "doroi" ? [["마른풀", 8], ["끈", 2]] : cur.id === "satgat" ? [["마른풀", 4], ["나뭇가지", 3], ["끈", 1]] : null;
    const miss = lack && lack.find(([k, n]) => (me.inv[k] || 0) < n);
    if (miss && sv[miss[0]] && !bagFull(me)) { craftName = null; GUIDE.fetch = [miss[0], Math.min(sv[miss[0]], miss[1] - (me.inv[miss[0]] || 0))]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = `창고의 ${miss[0]}을(를) 챙기자`; }
    else if (cur.id === "rainwork") {
      const wet = S.wx && (S.wx.w === "rain" || S.wx.w === "storm");
      if (wet) { GUIDE.target = nearestRes("grass", 1, 120) || nearestRes("tree", 1, 120); farmHow = `빗속에서 일하자 (${me.rainWork || 0}/3)`; }
      else if (h) { GUIDE.target = { x: h[2] + 2, y: h[3] + 3, kind: "spot", strict: true }; farmHow = "비 오는 날을 기다리자"; }
    }
  }
  if (S.pos && (cur.ch || 1) === 77) {   // 보부상: 채우기 쉬운 주문부터 (가방 → 창고 → 만들기 → 줍기), 남의 마을은 값을 더 쳐 준다
    const store = myStructs().find((st) => st[1] === "창고"), sv = (store && store[5]) || {}, RES = { "마른풀": "grass", "나뭇가지": "tree", "장작": "tree", "약초": "herb", "돌": "stone" };
    const cost = (o) => (me.inv[o[3]] || 0) >= o[4] ? 0 : (me.inv[o[3]] || 0) + (sv[o[3]] || 0) >= o[4] ? 1 : recipes[o[3]] && canCraft(o[3]) ? 2 : RES[o[3]] ? 3 : 9;
    const os = (me.orders || []).filter((o) => !(o[7] > 0)).map((o) => [o, cost(o) * 200 + dist(o[1], o[2], S.pos.x, S.pos.y) - o[5]]).filter(([o, c]) => cost(o) < 9).sort((a, b) => a[1] - b[1]);
    const o = os.length ? os[0][0] : null, have = o ? me.inv[o[3]] || 0 : 0;
    craftName = null;
    if (!o) { const w = (me.orders || []).filter((x) => x[7] > 0).sort((a, b) => a[7] - b[7])[0]; if (w) { GUIDE.target = { x: w[1] + 2, y: w[2] + 2.5, kind: "spot", strict: true }; farmHow = `새 주문을 기다리자 (${w[7]}초)`; } else farmHow = "마을 깃발이 보이는 곳을 찾아가자"; }
    else if (have >= o[4]) { GUIDE.target = { x: o[1], y: o[2], kind: "struct", want: "주문 채우기", strict: true }; farmHow = `${o[6]}에 ${o[3]} ${o[4]}개를 갖다주자 (조가비 ${o[5]})`; }
    else if (sv[o[3]] && !bagFull(me)) { GUIDE.fetch = [o[3], Math.min(sv[o[3]], o[4] - have)]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = `창고의 ${o[3]}을(를) 챙기자`; }
    else if (recipes[o[3]] && canCraft(o[3])) { craftName = o[3]; farmHow = `주문받은 ${o[3]}을(를) 만들자 (${have}/${o[4]})`; }
    else { GUIDE.target = nearestRes(RES[o[3]], 1, 300); farmHow = `주문받은 ${o[3]}을(를) 모으자 (${have}/${o[4]})`; }
  }
  if (S.pos && (cur.ch || 1) === 76) {   // 횃대
    const h = homeStruct(), posts = myStructs().filter((st) => st[1] === "횃대"), store = myStructs().find((st) => st[1] === "창고");
    const fetch = (it, n, why) => { if (store && (store[5] || {})[it] && !bagFull(me)) { GUIDE.fetch = [it, Math.min(store[5][it], n)]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = why; return true; } return false; };
    const wood = (S.balance || {})["torchpost.wood"] ?? 1, flame = me.torch > 0 || me.inv["라이터"] || me.inv["부싯돌"] || me.inv["횃불"];
    const unlit = posts.find((st) => !((st[5] || {})["불"] > 0));
    const needPost = cur.id === "tpmake" ? posts.length < 1 : cur.id === "tptwo" && posts.length < 2;
    if (needPost && h) {
      if (canCraft("횃대")) {
        const ok = (q) => !S.structs.some((st) => dist(st[2], st[3], q.x, q.y) < (st[1] === "횃대" ? 6.5 : 4.3)) && !S.fires.some((f) => dist(f[1], f[2], q.x, q.y) < 3) && !inWreck(q.x, q.y) && cellAt(q.x, q.y) !== TERRAIN.w;
        const sp = [[0, 9], [9, 2], [-9, 2], [0, -9], [7, 9], [-7, 9], [9, -7], [-9, -7], [0, 16], [14, 4]].map(([dx, dy]) => ({ x: h[2] + dx, y: h[3] + dy })).find(ok);
        if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.0) { GUIDE.target = { x: sp.x, y: sp.y, kind: "spot", strict: true }; craftName = null; farmHow = "횃대는 집에서 밭·우물로 가는 길목에"; }
      }
    } else if ((cur.id === "tplight" || cur.id === "tptwo") && unlit) {
      craftName = null;
      if ((me.inv["장작"] || 0) < wood) { if (!fetch("장작", 2, "창고의 장작을 챙기자")) { GUIDE.target = nearestRes("tree", 1, 200); farmHow = "불 붙일 장작을 마련하자"; } }
      else if (!flame && !S.fires.some((f) => f[4] && dist(f[1], f[2], unlit[2], unlit[3]) < 6)) { if (!fetch("부싯돌", 1, "불씨로 창고의 부싯돌을 챙기자")) { craftName = "횃불"; farmHow = "불씨로 쓸 횃불을 만들자"; } }
      else GUIDE.target = { x: unlit[2], y: unlit[3], kind: "struct", want: "횃대에 불", strict: true };
    }
  }
  if (S.pos && (cur.ch || 1) === 75) {   // 약초밭
    const h = homeStruct(), bed = myStructs().find((st) => st[1] === "약초밭");
    if (cur.id === "herbbedmake" && h && canCraft("약초밭")) {
      const sp = [[6, 7], [-6, 8], [9, -3], [-9, -3], [3, 10]].map(([dx, dy]) => ({ x: h[2] + dx, y: h[3] + dy })).find((q) => !S.structs.some((st) => dist(st[2], st[3], q.x, q.y) < 4.3) && !S.fires.some((f) => dist(f[1], f[2], q.x, q.y) < 3)) || { x: h[2] + 6, y: h[3] + 7 };
      if (dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.0) { GUIDE.target = { x: sp.x, y: sp.y, kind: "spot", strict: true }; craftName = null; farmHow = "약초밭은 집 곁에"; }
    } else if (cur.id === "herbbedtake" && bed) {
      if ((bed[5] || {})["약초"] > 0) GUIDE.target = { x: bed[2], y: bed[3], kind: "struct", want: "약초 캐기", strict: true };
      else { GUIDE.target = { x: bed[2] + 1.5, y: bed[3] + 1.8, kind: "spot", strict: true }; farmHow = "약초가 자라기를 기다리자"; }
    }
  }
  if (S.pos && (cur.ch || 1) === 74) {   // 닭 치기
    const h = homeStruct(), coop = myStructs().find((st) => st[1] === "닭장"), store = myStructs().find((st) => st[1] === "창고"), fi = coop ? coop[5] || {} : {};
    const fetch = (it, n, why) => { if (store && (store[5] || {})[it] && !bagFull(me)) { GUIDE.fetch = [it, Math.min(store[5][it], n)]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = why; return true; } return false; };
    if (cur.id === "nest" && S.wx && !["봄", "여름"].includes(S.wx.season)) farmHow = "꿩 알은 봄·여름에만 있다. 철을 기다리자";
    else if (cur.id === "coopmake" && h && canCraft("닭장")) {
      const sp = [[-7, 5], [7, 6], [-8, -4], [8, -5], [0, 9]].map(([dx, dy]) => ({ x: h[2] + dx, y: h[3] + dy })).find((q) => !S.structs.some((st) => dist(st[2], st[3], q.x, q.y) < 4.3) && !S.fires.some((f) => dist(f[1], f[2], q.x, q.y) < 3)) || { x: h[2] - 7, y: h[3] + 5 };
      if (dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.0) { GUIDE.target = { x: sp.x, y: sp.y, kind: "spot", strict: true }; craftName = null; farmHow = "닭장은 집 곁에"; }
    } else if (cur.id === "coopput" && coop) { if (me.inv["꿩 알"]) GUIDE.target = { x: coop[2], y: coop[3], kind: "struct", want: "꿩 알 품히기", strict: true }; else { GUIDE.done.delete("nest"); guideSave(); } }
    else if ((cur.id === "hatch" || cur.id === "coopfeed" || cur.id === "eggtake") && coop) {
      const feed = ["조", "씨앗", "볍씨", "콩"].find((k) => me.inv[k]);
      if (fi["알"] > 0) GUIDE.target = { x: coop[2], y: coop[3], kind: "struct", want: "알 거두기", strict: true };
      else if (fi["닭"] > 0 && !(fi["모이"] > 0)) { if (feed) GUIDE.target = { x: coop[2], y: coop[3], kind: "struct", want: "모이 주기", strict: true }; else if (!fetch("조", 4, "창고의 조를 모이로 꺼내자") && !fetch("씨앗", 4, "창고의 씨앗을 모이로 꺼내자")) { GUIDE.target = nearestRes("grass", 1, 200); farmHow = "모이로 줄 씨앗을 털자"; } }
      else if (cur.id === "hatch" && !feed && !fetch("씨앗", 4, "모이로 줄 씨앗을 챙겨 두자") && !fetch("조", 4, "모이로 줄 조를 챙겨 두자")) { GUIDE.target = nearestRes("grass", 1, 200); farmHow = "기다리는 동안 모이로 줄 씨앗을 털자"; }
      else { GUIDE.target = { x: coop[2] + 1.5, y: coop[3] + 1.8, kind: "spot", strict: true }; farmHow = fi["품는 알"] ? "알이 깨기를 기다리자" : "닭이 알을 낳기를 기다리자"; }
    }
  }
  if (S.pos && (cur.ch || 1) === 73) {   // 단오 그네
    const sw = S.structs.filter((st) => st[1] === "그네").sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0];
    if (cur.id === "swingmake" && canCraft("그네")) {
      const h = homeStruct(), ox = h ? h[2] : S.pos.x, oy = h ? h[3] : S.pos.y; let t = null, td = 120;   // 집에서 가까운 큰 나무 (열차 칸에 가린 나무는 빼고)
      for (let i = (ox / 20 | 0) - 6; i <= (ox / 20 | 0) + 6; i++) for (let j = (oy / 20 | 0) - 6; j <= (oy / 20 | 0) + 6; j++) for (const r of S.buckets.get(i + "," + j) || []) { if (r.kind !== "tree" || r.amt < 2 || inWreck(r.x, r.y) || inWreck(r.x + 3, r.y) || inWreck(r.x - 3, r.y) || inWreck(r.x, r.y + 3) || inWreck(r.x, r.y - 3)) continue; const d = dist(r.x, r.y, ox, oy); if (d > 8 && d < td) { td = d; t = r; } }
      if (t) {
        const ok = (x, y) => !S.structs.some((st) => dist(st[2], st[3], x, y) < 4.3) && !S.fires.some((f) => dist(f[1], f[2], x, y) < 3);
        const sp = [[2.0, 1.0], [-2.0, 1.0], [0, 2.2], [2.0, -1.0], [-2.0, -1.0]].map(([dx, dy]) => ({ x: t.x + dx, y: t.y + dy })).find((q) => ok(q.x, q.y));
        if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.0) { GUIDE.target = { x: sp.x, y: sp.y, kind: "spot", strict: true }; craftName = null; farmHow = "그네를 맬 큰 나무 곁으로"; }
      }
    } else if (cur.id !== "swingmake" && sw && !(me.act && me.act[0] === "swing")) {
      GUIDE.target = { x: sw[2], y: sw[3], kind: "struct", want: "그네 타기", strict: true }; farmHow = `발을 힘껏 굴러 보자 (최고 ${me.swingBest || 0}m)`;
    }
  }
  if (S.pos && (cur.ch || 1) === 72) {   // 벌통 치기
    const h = homeStruct(), box = myStructs().find((st) => st[1] === "벌통"), store = myStructs().find((st) => st[1] === "창고");
    const hf = h ? S.fires.filter((f) => dist(f[1], f[2], h[2], h[3]) < 40).sort((a, b) => dist(a[1], a[2], h[2], h[3]) - dist(b[1], b[2], h[2], h[3]))[0] : nearFire(40);
    if (cur.id === "beeboxmake" && hf) {
      const lack = [["장작", 2], ["마른풀", 3], ["밀랍", 1]].find(([k, n]) => (me.inv[k] || 0) < n);
      if (lack && store && (store[5] || {})[lack[0]] && !bagFull(me)) { GUIDE.fetch = [lack[0], lack[1] - (me.inv[lack[0]] || 0)]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = `창고의 ${lack[0]}을 꺼내자`; }
      else if (lack && lack[0] === "밀랍") { craftName = null; GUIDE.target = nearestRes("hive", 1, 600); farmHow = "밀랍이 없다. 연기를 피워 숲 벌집에서 따 오자"; }
      else if (!lack) {
        const sp = [[-2.0, -2.0], [2.0, -2.0], [-2.4, 1.4], [2.4, 1.4], [0, -2.6], [0, 2.6]].map(([dx, dy]) => ({ x: hf[1] + dx, y: hf[2] + dy })).find((q) => !S.structs.some((st) => dist(st[2], st[3], q.x, q.y) < 4.3)) || { x: hf[1] - 2, y: hf[2] - 2 };
        if (dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.0) { GUIDE.target = { x: sp.x, y: sp.y, kind: "spot", strict: true }; craftName = null; farmHow = "벌통은 연기를 쐬기 좋은 불가 곁에"; }
      }
    } else if ((cur.id === "beesettle" || cur.id === "beetake") && box) {
      const fi = box[5] || {};
      if (cur.id === "beetake" && fi["꿀"] > 0) GUIDE.target = { x: box[2], y: box[3], kind: "struct", want: "꿀 뜨기", strict: true };
      else { GUIDE.target = { x: box[2] + 1.5, y: box[3] + 1.5, kind: "spot", strict: true }; farmHow = cur.id === "beesettle" ? "벌 떼가 깃들기를 기다리자" : "꿀이 고이기를 기다리자"; }
    }
  }
  if (S.pos && (cur.ch || 1) === 71) {   // 갑옷과 투구
    const store = myStructs().find((st) => st[1] === "창고");
    const need = cur.id === "vestmake" ? [["가죽", 4], ["끈", 3], ["뼈바늘", 1]] : cur.id === "helmmake" ? [["청동", 2], ["가죽", 1], ["거푸집", 1]] : [];
    if (need.length && !canCraft(cur.craft)) {
      const lack = need.find(([k, n]) => (me.inv[k] || 0) < n);
      if (lack && store && (store[5] || {})[lack[0]] && !bagFull(me)) { GUIDE.fetch = [lack[0], lack[1] - (me.inv[lack[0]] || 0)]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = `창고의 ${lack[0]}을 꺼내자`; }
      else if (lack && lack[0] === "가죽") { craftName = null; GUIDE.target = animalTarget(["deer", "boar"]); farmHow = "가죽이 모자란다. 사슴을 잡자"; }
      else if (lack && lack[0] === "청동") { craftName = null; farmHow = "청동이 모자란다. 가마에서 청동을 부어 오자"; }
    }
  }
  if (S.pos && (cur.ch || 1) === 70) {   // 가마솥
    const h = homeStruct(), pot = myStructs().find((st) => st[1] === "가마솥"), store = myStructs().find((st) => st[1] === "창고");
    const hf = h ? S.fires.filter((f) => dist(f[1], f[2], h[2], h[3]) < 40).sort((a, b) => dist(a[1], a[2], h[2], h[3]) - dist(b[1], b[2], h[2], h[3]))[0] : nearFire(40);
    const fetch = (it, n, why) => { if (store && (store[5] || {})[it] && !bagFull(me)) { GUIDE.fetch = [it, Math.min(store[5][it], n)]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = why; return true; } return false; };
    if (cur.id === "sotmake" && hf) {
      const lack = [["청동", 2], ["돌", 4]].find(([k, n]) => (me.inv[k] || 0) < n);
      if (lack && !fetch(lack[0], lack[1] - (me.inv[lack[0]] || 0), `창고의 ${lack[0]}을 꺼내자`)) { if (lack[0] === "돌") { craftName = null; GUIDE.target = nearestRes("stone", 1, 300); } else { craftName = null; farmHow = "청동이 모자란다. 가마에서 청동을 부어 오자"; } }
      else if (!lack) {
        const sp = [[2.0, 1.0], [-2.0, 1.0], [0, 2.2], [1.8, -1.2], [-1.8, -1.2], [0, -2.2]].map(([dx, dy]) => ({ x: hf[1] + dx, y: hf[2] + dy })).find((q) => !S.structs.some((st) => dist(st[2], st[3], q.x, q.y) < 4.3)) || { x: hf[1] + 2.6, y: hf[2] + 1.2 };
        if (dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.0) { GUIDE.target = { x: sp.x, y: sp.y, kind: "spot", strict: true }; craftName = null; farmHow = "가마솥은 모닥불 바로 곁에"; }
      }
    } else if ((cur.id === "sotcook" || cur.id === "sotshare") && pot) {
      const soups = ["고기 국", "된장국", "버섯국", "조 죽"], ready = soups.find((n) => me.inv[n]);
      if (cur.id === "sotshare" && ready) {
        const v = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
        if (v) { GUIDE.target = { x: v[1], y: v[2], kind: "person", pid: v[0], want: `${ready} 나눠` }; GUIDE.share = ready; farmHow = `${v[5]}에게 ${ready} 한 그릇`; } else farmHow = "나눌 이웃이 보이지 않는다";
      } else {
        const f = nearFire(12) || hf, mx = f ? (f[1] + pot[2]) / 2 : pot[2] + 1, my = f ? (f[2] + pot[3]) / 2 : pot[3];
        const can = soups.find((n) => canCraft(n));
        if (!can) { if (!me.inv["토기"] && !fetch("토기", 1, "창고의 토기를 꺼내자")) { craftName = "토기"; } else if (!me.inv["생고기"] && !fetch("생고기", 1, "국 끓일 고기를 꺼내자") && !fetch("조", 3, "죽 쑬 조를 꺼내자")) { GUIDE.target = animalTarget(["deer", "rabbit"]); farmHow = "국 끓일 고기를 잡자"; } else if (!me.inv["열매"] && me.inv["생고기"] && !fetch("열매", 1, "창고의 열매를 꺼내자")) { GUIDE.target = nearestRes("bush", 1, 300); farmHow = "국에 넣을 열매를 따자"; } }
        else if (dist(mx, my, S.pos.x, S.pos.y) > 2.0) { GUIDE.target = { x: mx, y: my, kind: "spot", strict: true }; craftName = null; farmHow = "가마솥 곁으로 가자"; }
        else craftName = can;
      }
    }
  }
  if (S.pos && (cur.ch || 1) === 69) {   // 청동 낫
    if (cur.id === "sicklemake" && !canCraft("청동 낫")) {
      const store = myStructs().find((st) => st[1] === "창고"), lack = [["청동", 1], ["나뭇가지", 1], ["끈", 1], ["돌", 1]].find(([k, n]) => (me.inv[k] || 0) < n);
      if (lack && store && (store[5] || {})[lack[0]] && !bagFull(me)) { GUIDE.fetch = [lack[0], 1]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = `창고의 ${lack[0]}을 꺼내자`; }
      else if (lack && lack[0] === "청동") { craftName = null; farmHow = "청동이 없다. 가마에서 청동을 부어 오자"; }
      else if (lack && lack[0] === "돌") { craftName = null; GUIDE.target = nearestRes("stone", 1, 300); farmHow = "두드릴 돌을 줍자"; }
    } else if (cur.id === "sicklereap") {
      if (!me.inv["청동 낫"]) { GUIDE.done.delete("sicklemake"); guideSave(); }
      else if (bagFull(me)) { const store = myStructs().find((st) => st[1] === "창고"); if (store) { GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "마른풀" }; farmHow = "가방이 찼다. 마른풀을 창고에 넣자"; } }
      else { GUIDE.target = nearestRes("grass", 1, 200) || nearestRes("hemp", 1, 300); farmHow = `낫으로 쓱쓱 베자 (${me.sickleReaps || 0}/10, 더 나온 것 ${me.sickleExtra || 0})`; }
    }
  }
  if (S.pos && (cur.ch || 1) === 68) {   // 장승
    const h = homeStruct(), js = myStructs().find((st) => st[1] === "장승");
    if (cur.id === "jangmake" && h) {
      const store = myStructs().find((st) => st[1] === "창고"), lack = [["장작", 4], ["숯", 1]].find(([k, n]) => (me.inv[k] || 0) < n);
      if (lack && store && (store[5] || {})[lack[0]] && !bagFull(me)) { GUIDE.fetch = [lack[0], lack[1] - (me.inv[lack[0]] || 0)]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = `창고의 ${lack[0]}을 꺼내자`; }
      else if (lack && lack[0] === "숯") { craftName = null; farmHow = "숯이 없다. 숯가마에서 숯을 구워 오자"; }
      else if (!lack) { const sx = h[2] + 6, sy = h[3] + 5; if (dist(sx, sy, S.pos.x, S.pos.y) > 2.5) { GUIDE.target = { x: sx, y: sy, kind: "spot", strict: true }; craftName = null; farmHow = "장승은 집 어귀에"; } }
    } else if (cur.id === "jangguard" && js) {
      if (!GUIDE.target) { GUIDE.target = { x: js[2] - 1.5, y: js[3] + 1.5, kind: "spot", strict: true }; farmHow = "밤이 오길 기다리자. 장승이 마을을 지킨다"; }
    }
  }
  if (S.pos && (cur.ch || 1) === 67) {   // 탈춤
    const h = homeStruct(), spot = h ? { x: h[2] - 6, y: h[3] + 3 } : { x: S.pos.x, y: S.pos.y };
    if (cur.id === "talmake" && !canCraft("탈") && !me.inv["열매물"]) {
      const store = myStructs().find((st) => st[1] === "창고");
      if (store && (store[5] || {})["열매물"] && !bagFull(me)) { GUIDE.fetch = ["열매물", 1]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = "창고의 열매물을 꺼내자"; }
      else { craftName = "열매물"; farmHow = "탈에 칠할 열매물부터 끓이자 (열매 5, 물 토기)"; }
    } else if (cur.id === "talplay" || cur.id === "talcrowd") {
      const tally = `구경꾼 가장 많이 ${me.talchumBest || 0}명`;
      if (dist(spot.x, spot.y, S.pos.x, S.pos.y) > 3) { GUIDE.target = { x: spot.x, y: spot.y, kind: "spot", strict: true }; farmHow = "사람들이 오가는 집 앞 마당으로 가자"; }
      else if (me.dancing > 0) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true }; farmHow = `덩실덩실! 구경꾼이 모여든다 (${me.dancing}초, ${tally})`; }
      else if (me.talchumRest > 0) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true }; farmHow = `숨을 고르고 다시 추자 (${me.talchumRest}초, ${tally})`; }
      else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "춤판" }; farmHow = `탈을 쓰고 춤판을 벌이자 (${tally})`; }
    }
  }
  if (S.pos && (cur.ch || 1) === 66) {   // 씨름
    const h = homeStruct(), ring = S.structs.filter((st) => st[1] === "씨름판").sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0];
    const R = (S.balance || {})["ssireum.ring"] ?? 10, rest = me.ssireumRest || {};
    if (cur.id === "ssireumbuild" && h) {
      const sx = h[2] - 2, sy = h[3] + 8;
      if (dist(sx, sy, S.pos.x, S.pos.y) > 2.5) { GUIDE.target = { x: sx, y: sy, kind: "spot", strict: true }; craftName = null; farmHow = "씨름판은 집 곁 너른 땅에"; }
    } else if (ring && cur.id !== "ssireumbuild") {
      {
        const v = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2) && !(rest[q[0]] > 0) && dist(q[1], q[2], ring[2], ring[3]) < R - 1.5).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
        const tally = `오늘 ${me.ssireumStreak || 0}연승`;
        if (v) { GUIDE.target = { x: v[1], y: v[2], kind: "person", pid: v[0], want: "씨름 한 판" }; farmHow = `${v[5]}와(과) 샅바를 잡자 (${tally})`; }
        else { GUIDE.target = { x: ring[2], y: ring[3] + 1, kind: "spot", strict: true }; farmHow = `씨름판에서 상대를 기다리자 (${tally})`; }
      }
    }
  }
  if (S.pos && (cur.ch || 1) === 65) {   // 말 쟁기
    const h = homeStruct(), store = myStructs().find((st) => st[1] === "창고"), fields = myStructs().filter((st) => st[1] === "밭");
    const fetch = (it, n, why) => { if (store && (store[5] || {})[it] && !bagFull(me)) { GUIDE.fetch = [it, Math.min(store[5][it], n)]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = why; return true; } return false; };
    const empty = (st) => !fieldCrop(st[5] || {});
    if (!me.inv["말"]) { GUIDE.done.delete("horseride"); GUIDE.done.delete("horsetame"); guideSave(); }
    else if (cur.id === "plowmake" && !canCraft("쟁기")) {
      const lack = [["장작", 3], ["청동", 1], ["끈", 2]].find(([k, n]) => (me.inv[k] || 0) < n);
      if (lack && !fetch(lack[0], lack[1] - (me.inv[lack[0]] || 0), `창고의 ${lack[0]}을 꺼내자`) && lack[0] === "청동") { craftName = null; farmHow = "청동이 없다. 가마에서 구리와 주석돌로 청동을 부어 오자"; }
    } else if (cur.id === "plowfield") {
      const f = fields.filter((st) => empty(st) && !(st[5] || {})["갈이"]).sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0];
      if (f) { GUIDE.target = { x: f[2], y: f[3], kind: "struct", want: "쟁기로 밭", strict: true }; farmHow = "말 쟁기로 밭을 갈자"; }
      else if (h) {   // 빈 밭이 없으면 하나 더 일군다
        const sx = h[2] - 5, sy = h[3] - 6;
        if (dist(sx, sy, S.pos.x, S.pos.y) > 2.5) { GUIDE.target = { x: sx, y: sy, kind: "spot", strict: true }; craftName = null; farmHow = "빈 밭이 없다. 집 곁에 밭을 하나 더 일구자"; }
        else craftName = "밭";
      }
    } else if (cur.id === "plowsow") {
      const f = fields.find((st) => empty(st) && (st[5] || {})["갈이"]);
      const seed = ["씨앗", "콩"].find((k) => me.inv[k]);
      if (!f) { GUIDE.done.delete("plowfield"); guideSave(); }
      else if (!seed) { if (!fetch("씨앗", 6, "창고의 씨앗을 꺼내자") && !fetch("콩", 6, "창고의 콩을 꺼내자")) { craftName = "씨앗"; farmHow = "뿌릴 씨앗을 모으자"; } }
      else { GUIDE.target = { x: f[2], y: f[3], kind: "struct", want: seed === "콩" ? "콩 심기" : "씨 뿌리기", strict: true }; farmHow = "갈아 둔 밭에 씨를 뿌리자"; }
    }
  }
  if (S.pos && (cur.ch || 1) === 64) {   // 품앗이
    const near = (ids) => curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2) && (!ids || ids.includes(q[0]))).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
    if (me.village == null) { farmHow = "품앗이는 마을 사람끼리. 마을부터 꾸리자"; }
    else if (cur.id === "pumasicall") { const v = near(); if (v && dist(v[1], v[2], S.pos.x, S.pos.y) > 40) { GUIDE.target = { x: v[1], y: v[2], kind: "spot", strict: true }; farmHow = `${v[5]} 곁으로 가서 품앗이를 청하자`; } else if (v) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "품앗이 청하기" }; farmHow = "품앗이를 청하자"; } else farmHow = "이웃이 보이지 않는다. 마을로 가 보자"; }
    else if (cur.id === "pumasiwork") {
      if (!(me.pumasiHelpers > 0)) { if (me.pumasiToday) farmHow = "오늘 품앗이는 끝났다. 내일 다시 청하자"; else { GUIDE.done.delete("pumasicall"); guideSave(); } }
      else { GUIDE.target = nearestRes("tree", 1, 80) || nearestRes("bush", 1, 80) || nearestRes("grass", 1, 80); farmHow = `일손과 함께 거두자 (더 거둔 것 ${me.pumasiExtra || 0}/10, 일손 ${me.pumasiHelpers}명)`; }
    } else if (cur.id === "pumasirepay") {
      const owe = me.pumasiOwe || [], food = shareFood(me.inv);
      if (!owe.length) farmHow = "갚을 품이 없다";
      else if (!food) { const st = myStructs().find((x) => x[1] === "창고"); const f = st && [...foods].find((it) => (st[5] || {})[it]); if (f) { GUIDE.fetch = [f, 1]; GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "만들 재료" }; farmHow = "품 갚을 먹을 것을 창고에서 꺼내자"; } else { GUIDE.target = nearestRes("bush", 1, 300); farmHow = "품 갚을 열매를 따자"; } }
      else { const v = near(owe); if (v) { GUIDE.target = { x: v[1], y: v[2], kind: "person", pid: v[0], want: "품 갚기" }; farmHow = `${v[5]}에게 ${food}을 건네 품을 갚자`; } else farmHow = "도와준 이웃이 보이지 않는다"; }
    }
  }
  if (S.pos && (cur.ch || 1) === 63) {   // 연자방아
    const h = homeStruct(), yj = myStructs().find((st) => st[1] === "연자방아"), store = myStructs().find((st) => st[1] === "창고");
    const fetch = (it, n, why) => { if (store && (store[5] || {})[it] && !bagFull(me)) { GUIDE.fetch = [it, Math.min(store[5][it], n)]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = why; return true; } return false; };
    if (!me.inv["말"]) { GUIDE.done.delete("horseride"); GUIDE.done.delete("horsetame"); guideSave(); }
    else if (cur.id === "yeonjabuild") {
      if (!canCraft("연자방아")) { const lack = [["돌", 8], ["장작", 4], ["끈", 2]].find(([k, n]) => (me.inv[k] || 0) < n); if (lack && !fetch(lack[0], lack[1] - (me.inv[lack[0]] || 0), `창고의 ${lack[0]}을 꺼내자`) && lack[0] === "돌") { GUIDE.target = nearestRes("stone", 1, 300); farmHow = `연자방아 돌을 모으자 (${me.inv["돌"] || 0}/8)`; } }
      else if (h && dist(h[2] - 7, h[3] + 6, S.pos.x, S.pos.y) > 2.5) { GUIDE.target = { x: h[2] - 7, y: h[3] + 6, kind: "spot", strict: true }; craftName = null; farmHow = "연자방아는 집 곁 너른 땅에"; }
    } else if ((cur.id === "yeonjagrind" || (cur.id === "yeonjatteok" && (me.inv["가루"] || 0) < 3)) && yj) {
      if (cur.id === "yeonjatteok") craftName = null;
      const fi = yj[5] || {}, g = ["쌀", "조"].find((k) => me.inv[k]);
      if (fi["가루"] && ((fi["곡식"] || 0) < 1 || cur.id === "yeonjatteok")) { GUIDE.target = { x: yj[2], y: yj[3], kind: "struct", want: "가루", strict: true }; farmHow = "가루를 퍼 담자"; }
      else if ((fi["곡식"] || 0) > 0) { GUIDE.target = dist(yj[2], yj[3], S.pos.x, S.pos.y) > 3 ? { x: yj[2] + 1.5, y: yj[3] + 1.5, kind: "spot", strict: true } : { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true }; farmHow = `말과 함께 곁에서 기다리자 (곡식 ${fi["곡식"]}되)`; }
      else if (!g) { if (!fetch("조", 3, "찧을 조를 창고에서 꺼내자") && !fetch("쌀", 3, "찧을 쌀을 창고에서 꺼내자")) { const f = myStructs().find((st) => (st[1] === "밭" || st[1] === "논") && fieldCrop(st[5] || {})); GUIDE.target = f ? { x: f[2], y: f[3], kind: "struct" } : null; farmHow = "찧을 곡식(조·쌀)을 거두자"; } }
      else { GUIDE.target = { x: yj[2], y: yj[3], kind: "struct", want: "되 찧기", strict: true }; farmHow = "돌확에 곡식을 붓자"; }
    }
  }
  if (S.pos && (cur.ch || 1) === 62) {   // 말 위의 활
    const arrows = (me.inv["화살"] || 0) + (me.inv["깃 화살"] || 0);
    if (!me.inv["말"]) { GUIDE.done.delete("horseride"); GUIDE.done.delete("horsetame"); guideSave(); }
    else if (cur.id === "mountarm") { if (!me.inv["활"] && !me.inv["각궁"]) { craftName = "활"; farmHow = "활부터"; } else if (canCraft("화살")) { craftName = "화살"; farmHow = `화살을 깎자 (${arrows}/6)`; } else { const ns = nextStepFor("화살"); if (ns.target) GUIDE.target = ns.target; if (ns.craft) craftName = ns.craft; farmHow = `화살 재료를 모으자 (${arrows}/6)`; } }
    else if (cur.id === "mounthit" || cur.id === "mountkill") {
      const lying = groundItem("화살", 50) || groundItem("생고기", 40);
      if (lying) { GUIDE.target = lying; farmHow = "잡은 짐승과 화살을 챙기자"; }
      else if (!arrows) { GUIDE.done.delete("mountarm"); guideSave(); }
      else { GUIDE.target = animalTarget(["deer", "rabbit"]); farmHow = me.riding ? "말을 달리며 쏘자" : "말은 물에선 내린다. 뭍으로 나가 쏘자"; }
    }
  }
  if (S.pos && (cur.ch || 1) === 61) {   // 달구지
    const store = myStructs().find((st) => st[1] === "창고"), cnt = Object.entries(me.inv).reduce((a, [k, b]) => a + (["조가비", "말", "달구지"].includes(k) ? 0 : b), 0);
    if (!me.inv["말"]) { GUIDE.done.delete("horseride"); GUIDE.done.delete("horsetame"); guideSave(); }
    else if (cur.id === "cartmake" && canCraft("달구지") === false) {
      const lack = ["장작", "나뭇가지", "끈"].find((k) => (me.inv[k] || 0) < ({ "장작": 6, "나뭇가지": 4, "끈": 4 })[k]);
      if (lack && store && (store[5] || {})[lack] && !bagFull(me)) { GUIDE.fetch = [lack, Math.min(store[5][lack], 6)]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = `창고의 ${lack}을 꺼내자`; }
    } else if (cur.id === "cartfill") {
      if (!me.inv["달구지"]) { GUIDE.done.delete("cartmake"); guideSave(); }
      else { GUIDE.target = nearestRes("tree", 1, 150) || nearestRes("stone", 1, 150) || nearestRes("grass", 1, 150); farmHow = `달구지에 짐을 싣자 (${cnt}/40)`; }
    } else if (cur.id === "cartstore" && store) {
      if (cnt < 8 && (me.cartStored || 0) < 40) { GUIDE.target = nearestRes("tree", 1, 150) || nearestRes("stone", 1, 150); farmHow = `짐을 더 싣고 와서 부리자 (부린 짐 ${me.cartStored || 0}/40)`; }
      else { GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "넣기" }; farmHow = `창고에 짐을 부리자 (${me.cartStored || 0}/40)`; }
    }
  }
  if (S.pos && (cur.ch || 1) === 60) {   // 들말 길들이기
    const store = myStructs().find((st) => st[1] === "창고");
    if (cur.id === "horsebean") { if (store && (store[5] || {})["콩"] && !bagFull(me)) { GUIDE.fetch = ["콩", Math.min(store[5]["콩"], 3 - (me.inv["콩"] || 0))]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = "창고의 콩을 꺼내자"; } else { GUIDE.target = nearestRes("bush", 1, 300); farmHow = `덤불 열매를 따면 콩이 섞여 나온다 (콩 ${me.inv["콩"] || 0}/3)`; } }
    else if (cur.id === "horsetame") {
      if (!me.inv["콩"]) { GUIDE.done.delete("horsebean"); guideSave(); }
      else { const t = animalTarget(["horse"]); GUIDE.target = t && t.aid != null ? Object.assign(t, { want: "콩 건네기" }) : t; farmHow = t && t.aid != null ? "콩을 쥐고 살금살금 다가가자 (Ctrl·조이스틱 살짝)" : "말발굽 자국을 따라 너른 풀밭으로"; }
    } else if (cur.id === "horseride") {
      if (!me.inv["말"]) { GUIDE.done.delete("horsetame"); guideSave(); }
      else { const h = homeStruct(); const away = h && dist(h[2], h[3], S.pos.x, S.pos.y) < 120; GUIDE.target = h ? (away ? { x: h[2] + 160, y: h[3] - 40, kind: "spot", strict: true } : { x: h[2], y: h[3], kind: "spot", strict: true }) : null; farmHow = `말을 타고 들판을 달려 보자 (${me.horseWalk || 0}/300m)`; }
    }
  }
  if (S.pos && (cur.ch || 1) === 59) {   // 돌림판
    const h = homeStruct(), wh = myStructs().find((st) => st[1] === "돌림판");
    let hf = null; if (h) { let bd = 60; for (const f of S.fires) { const d = dist(f[1], f[2], h[2], h[3]); if (d < bd) { bd = d; hf = f; } } }
    if (cur.id === "wheelbuild" && (hf || h)) { const sp = hf ? { x: hf[1] + 2.2, y: hf[2] + 0.8 } : { x: h[2] + 4, y: h[3] + 4 }; if (dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.6) { GUIDE.target = Object.assign(sp, { kind: "spot", strict: true }); if (canCraft("돌림판")) { craftName = null; farmHow = hf ? "돌림판은 불 곁에 놓자" : "돌림판은 집 곁에 놓고 곁에 불을 피우자"; } } }
    else if (cur.id === "wheelpot" && wh) {
      const f = S.fires.filter((q) => q[4]).sort((a, b) => dist(a[1], a[2], wh[2], wh[3]) - dist(b[1], b[2], wh[2], wh[3]))[0];
      const mid = f && dist(f[1], f[2], wh[2], wh[3]) < 6 ? { x: (f[1] + wh[2]) / 2, y: (f[2] + wh[3]) / 2 } : { x: wh[2], y: wh[3] };
      if ((me.inv["진흙"] || 0) < 3) { GUIDE.target = nearestRes("clay", 1, 300); farmHow = `토기 빚을 진흙을 캐자 (${me.inv["진흙"] || 0}/3)`; }
      else if (!f || dist(f[1], f[2], wh[2], wh[3]) >= 6) { const pit = S.fires.filter((q) => !q[4] && dist(q[1], q[2], wh[2], wh[3]) < 6)[0];
        if (pit) { GUIDE.target = fireTarget(pit, me); farmHow = "돌림판 곁 불을 피우자"; }
        else { const sp = { x: wh[2] - 2.6, y: wh[3] }; if (dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.0) GUIDE.target = Object.assign(sp, { kind: "spot", strict: true }); else craftName = "모닥불 자리"; farmHow = "돌림판 곁에 모닥불 자리를 만들자"; } }
      else if (dist(mid.x, mid.y, S.pos.x, S.pos.y) > 1.2) { GUIDE.target = { x: mid.x, y: mid.y, kind: "spot", strict: true }; farmHow = "돌림판과 불 사이에 서자"; }
      else { craftName = "토기"; farmHow = `돌림판을 돌려 토기를 빚자 (${me.wheelPots || 0}/4)`; }
    } else if (cur.id === "potgift") {
      if (!me.inv["토기"]) { craftName = "토기"; farmHow = "나눌 토기를 빚자"; }
      else { const v = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
        if (v) { GUIDE.target = { x: v[1], y: v[2], kind: "person", pid: v[0], want: "토기" }; farmHow = `${v[5]}에게 토기를 건네자`; } else { GUIDE.target = null; farmHow = "이웃이 보이지 않는다. 마을로 가 보자"; } }
    }
  }
  if (S.pos && (cur.ch || 1) === 58) {   // 반달곰
    const bear = S.animals.find((a) => a[1] === "bear" && dist(a[2], a[3], S.pos.x, S.pos.y) < 25), fire = nearFire(300, true);
    const arrows = (me.inv["화살"] || 0) + (me.inv["깃 화살"] || 0);
    const awake = S.animals.find((a) => a[1] === "bear" && !a[5] && dist(a[2], a[3], S.pos.x, S.pos.y) < 20);
    const away = (r) => { const ang = Math.atan2(S.pos.y - awake[3], S.pos.x - awake[2]); return { x: S.pos.x + Math.cos(ang) * r, y: S.pos.y + Math.sin(ang) * r, kind: "spot", strict: true }; };
    if (awake && (cur.id !== "bearhunt" || !arrows)) { GUIDE.target = away(30); craftName = null; farmHow = "화살이 없다! 곰에게서 멀리 물러서자"; }
    else if (cur.id === "beararm") {
      if (!me.inv["활"] && !me.inv["각궁"]) { craftName = "활"; farmHow = "활부터 만들자"; }
      else if (canCraft("화살")) { craftName = "화살"; farmHow = `화살을 넉넉히 (${arrows}/8)`; }
      else { const ns = nextStepFor("화살"); if (ns.target) GUIDE.target = ns.target; if (ns.craft) craftName = ns.craft; farmHow = `화살 재료를 모으자 (${arrows}/8)`; }
    } else if (cur.id === "bearhunt") {
      const lying = groundItem("곰가죽", 150) || (!awake && groundItem("화살", 40));
      if (lying) { GUIDE.target = lying; farmHow = "곰가죽과 화살을 챙기자"; }
      else if (me.hp < 55) { if (fire && (!awake || dist(fire[1], fire[2], S.pos.x, S.pos.y) < 60)) { GUIDE.target = { x: fire[1], y: fire[2], kind: "spot", strict: true }; farmHow = awake ? "다쳤다! 불가로 물러서자. 곰은 불빛 안으로 오지 않는다" : "다친 몸이 나을 때까지 불가에서 쉬자"; } else if (awake) { GUIDE.target = away(30); farmHow = "다쳤다! 곰에게서 멀리 물러서자"; } else if (fire) { GUIDE.target = { x: fire[1], y: fire[2], kind: "spot", strict: true }; farmHow = "다친 몸이 나을 때까지 불가에서 쉬자"; } else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true }; farmHow = "다쳤다. 몸이 나을 때까지 쉬자"; } }
      else if (awake && dist(awake[2], awake[3], S.pos.x, S.pos.y) < 6) { GUIDE.target = away(12); farmHow = "곰이 코앞이다! 뒤로 물러서며 쏘자"; }
      else if (arrows < 3 && !awake) { GUIDE.done.delete("beararm"); guideSave(); }
      else if (me.inv["꿀"] || me.inv["꿀떡"]) { const st = myStructs().find((x) => x[1] === "창고"); GUIDE.target = st ? { x: st[2], y: st[3], kind: "struct", want: "먹을거리" } : null; farmHow = "꿀 냄새를 맡으면 곰이 덮친다. 꿀은 창고에 두고 가자"; }
      else { const t = animalTarget(["bear"]); const sleeping = S.animals.some((a) => a[1] === "bear" && a[5] && t && a[2] === t.x && a[3] === t.y);
        GUIDE.target = sleeping ? null : t; farmHow = sleeping ? "곰이 겨울잠을 잔다. 봄이 오면 다시 찾자" : t ? (bear ? "반달곰이다! 활로 쏘고, 다가오면 뛰어 물러서며 다시 쏘자" : `곰 발자국을 따라 깊은 숲으로 (${Math.round(dist(t.x, t.y, S.pos.x, S.pos.y))}m)`) : "곰 자취가 보이지 않는다"; }
    }
  }
  if (S.pos && (cur.ch || 1) === 57) {   // 막걸리 빚기
    const h = homeStruct(), jar = myStructs().find((st) => st[1] === "술독"), store = myStructs().find((st) => st[1] === "창고");
    const fetch = (it, n, why) => { if (store && (store[5] || {})[it] && !bagFull(me)) { GUIDE.fetch = [it, Math.min(store[5][it], n)]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = why; return true; } return false; };
    const water = (why) => { const src = waterSource(me); if (src) { GUIDE.target = src; farmHow = why; } else if (!fetch("토기", 1, "물 길을 토기를 창고에서 꺼내자")) { craftName = "토기"; farmHow = "물 길을 토기부터"; } };
    if (cur.id === "nuruk") {
      if ((me.inv["조"] || 0) < 2) { craftName = null; if (!fetch("조", 2 - (me.inv["조"] || 0), "누룩 띄울 조를 창고에서 꺼내자")) { const f = myStructs().find((st) => st[1] === "밭" && fieldCrop(st[5] || {})); GUIDE.target = f ? { x: f[2], y: f[3], kind: "struct" } : nearestRes("bush", 1, 300); farmHow = `누룩 띄울 조가 모자란다 (${me.inv["조"] || 0}/2)`; } }
      else if (!me.inv["물 토기"]) { craftName = null; water("조를 축일 물을 토기에 길어 오자"); }
    } else if (cur.id === "suldok" && canCraft("술독") && h && dist(h[2], h[3], S.pos.x, S.pos.y) > 10) { GUIDE.target = { x: h[2] - 5, y: h[3] - 4, kind: "spot", strict: true }; farmHow = "술독은 집 곁 그늘에 앉히자"; }
    else if (cur.id === "brewput" && jar) {
      const fi = jar[5] || {};
      if ((fi["익음"] || 0) > 0 || fi["막걸리"]) { GUIDE.done.add("brewput"); guideSave(); }
      else if (!me.inv["누룩"]) { GUIDE.done.delete("nuruk"); guideSave(); }
      else if ((me.inv["쌀밥"] || 0) < 2) { if (!fetch("쌀밥", 2 - (me.inv["쌀밥"] || 0), "술 빚을 쌀밥을 창고에서 꺼내자")) { if ((me.inv["쌀"] || 0) >= 3) { craftName = "쌀밥"; farmHow = "고두밥을 짓자 (쌀 3)"; } else if (!fetch("쌀", 3 - (me.inv["쌀"] || 0), "쌀을 창고에서 꺼내자")) { const f = myStructs().find((st) => st[1] === "논" && fieldCrop(st[5] || {})); GUIDE.target = f ? { x: f[2], y: f[3], kind: "struct" } : null; farmHow = `쌀밥이 모자란다 (${me.inv["쌀밥"] || 0}/2). 논에서 벼를 거두자`; } } }
      else if (!me.inv["물 토기"]) water("술독에 부을 물을 토기에 길어 오자");
      else { GUIDE.target = { x: jar[2], y: jar[3], kind: "struct", want: "술 빚기", strict: true }; farmHow = "술독에 쌀밥과 누룩을 안치자"; }
    } else if (cur.id === "brewtake" && jar) {
      const fi = jar[5] || {};
      if (fi["막걸리"]) { GUIDE.target = { x: jar[2], y: jar[3], kind: "struct", want: "막걸리", strict: true }; farmHow = "막걸리가 다 익었다! 떠 담자"; }
      else if ((fi["익음"] || 0) > 0) { GUIDE.target = null; farmHow = `술이 괴는 중 · ${Math.floor(fi["익음"])}%. 그동안 다른 일을 하자`; }
      else { GUIDE.done.delete("brewput"); guideSave(); }
    } else if (cur.id === "sulshare") {
      if (!me.inv["막걸리"]) { GUIDE.done.delete("brewtake"); GUIDE.done.delete("brewput"); guideSave(); }
      else { const v = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
        if (v) { GUIDE.target = { x: v[1], y: v[2], kind: "person", pid: v[0], want: "막걸리" }; farmHow = `${v[5]}에게 막걸리 한 사발 건네자`; } else { GUIDE.target = null; farmHow = "같이 마실 이웃이 없다. 마을로 가 보자"; } }
    }
  }
  if (S.pos && (cur.ch || 1) === 56) {   // 가죽 북
    if (cur.id === "drummake" && !me.inv["가죽"]) { GUIDE.target = animalTarget(["deer", "boar"]); farmHow = "북에 메울 가죽부터. 사슴을 잡자"; }
    else if ((cur.id === "drumbeat" || cur.id === "drumwork") && !me.inv["북"]) { GUIDE.done.delete("drummake"); guideSave(); }
    else if (cur.id === "drumbeat") {
      const v = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
      if (v && dist(v[1], v[2], S.pos.x, S.pos.y) > 25) { GUIDE.target = { x: v[1], y: v[2], kind: "spot", strict: true }; farmHow = `${v[5]} 곁으로 가서 북을 치자`; }
      else if (v) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "북 치기" }; farmHow = me.drumRest > 0 ? `팔을 쉬는 중 (${me.drumRest}초)` : "둥둥 북을 울리자"; }
      else { GUIDE.target = null; farmHow = "북소리를 들을 이웃이 없다. 마을로 가 보자"; }
    } else if (cur.id === "drumwork") {
      if (!(me.heung > 0) && !(me.drumRest > 0)) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "북 치기" }; farmHow = "북을 쳐 흥을 돋우자"; }
      else { GUIDE.target = nearestRes(["tree", "bush", "grass", "stone"].find((k) => nearestRes(k, 1, 80)) || "grass", 1, 200); farmHow = `흥 난 김에 거두자 (${me.heungGathers || 0}/10${me.heung > 0 ? `, 흥 ${me.heung}초` : ""})`; }
    }
  }
  if (S.pos && (cur.ch || 1) === 55) {   // 윷놀이
    if ((cur.id === "yutplay" || cur.id === "yutwin") && !me.inv["윷"]) { GUIDE.done.delete("yutmake"); guideSave(); }
    else if (cur.id === "yutplay" || cur.id === "yutwin") {
      const v = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
      if (v) { GUIDE.target = { x: v[1], y: v[2], kind: "person", pid: v[0], want: "윷놀이" }; farmHow = cur.id === "yutplay" ? `${v[5]}와(과) 윷을 던져 보자` : `${v[5]}와(과) 한 판 더! (${me.yutWins || 0}승 ${(me.yutPlays || 0) - (me.yutWins || 0)}패)`; }
      else { GUIDE.target = null; farmHow = "같이 놀 이웃이 보이지 않는다. 마을로 가 보자"; }
    }
  }
  if (S.pos && (cur.ch || 1) === 54) {   // 솟대
    const sd = myStructs().find((st) => st[1] === "솟대");
    if (cur.id === "sotdaebuild" && !GUIDE.target) { const h = homeStruct(); if (h && dist(h[2], h[3], S.pos.x, S.pos.y) > 15) GUIDE.target = { x: h[2] + 5, y: h[3] + 7, kind: "spot" }; }   // 마을 어귀에
    else if (cur.id === "sotdaepray" && sd) { GUIDE.target = { x: sd[2], y: sd[3], kind: "struct", want: "솟대 아래에서 빌", strict: true }; farmHow = "솟대 아래에서 두 손을 모으자"; }
    else if (cur.id === "sotdaeward" && sd) { GUIDE.target = dist(sd[2], sd[3], S.pos.x, S.pos.y) > 12 ? { x: sd[2], y: sd[3], kind: "spot", strict: true } : null; farmHow = "떠돌이가 솟대를 보러 오길 기다리자. 그동안 다른 일을 하자"; }
  }
  if (S.pos && (cur.ch || 1) === 53) {   // 꿩과 깃 화살
    const armed = me.inv["활"] && (me.inv["화살"] || me.inv["깃 화살"]);
    if (cur.id === "pheasant" || cur.id === "featherhit") {
      if (cur.id === "pheasant" && !me.inv["깃털"] && groundItem("깃털", 120)) { GUIDE.target = groundItem("깃털", 120); farmHow = "잡은 꿩의 깃털을 줍자"; }
      else if (!me.inv["활"]) { craftName = "활"; farmHow = "날랜 새는 활로 잡자. 활부터"; }
      else if (!armed) { craftName = "화살"; farmHow = "쏠 화살부터"; }
      else { GUIDE.target = animalTarget(cur.id === "pheasant" ? ["pheasant"] : ["pheasant", "deer", "rabbit"]); farmHow = cur.id === "pheasant" ? "풀밭의 꿩을 활로 쏘자" : "깃 화살로 짐승을 쏘자"; }
    } else if (cur.id === "featherarrow" && !me.inv["깃털"] && !(me.inv["깃 화살"] >= 3)) {
      const gt = groundItem("깃털", 200); if (gt) { GUIDE.target = gt; farmHow = "잡은 꿩의 깃털을 줍자"; } else { GUIDE.done.delete("pheasant"); guideSave(); }
    }
  }
  if (S.pos && (cur.ch || 1) === 52) {   // 지게
    const load = (S.balance || {})["jige.load"] ?? 16;
    if (cur.id === "jigemake" && !me.inv["가죽"] && !me.inv["지게"]) { const st = myStructs().find((x) => x[1] === "창고" && (x[5] || {})["가죽"]); if (st) { GUIDE.fetch = ["가죽", 1]; GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "만들 재료" }; farmHow = "창고에서 멜빵 가죽을 챙기자"; } else { GUIDE.target = animalTarget(["deer", "rabbit"]); farmHow = "멜빵에 쓸 가죽을 구하자"; } }
    else if (cur.id === "jigeload") {
      if (!me.inv["지게"]) { GUIDE.done.delete("jigemake"); guideSave(); }
      else if (!me.inv["돌도끼"] && !me.inv["구리 도끼"]) { craftName = "돌도끼"; farmHow = "장작을 팰 도끼부터"; }
      else if (bagFull(me)) { GUIDE.target = unloadTarget(me); farmHow = "지게에 자리가 없다. 다른 짐을 덜자"; }
      else { const r = nearestRes("tree", 2, 300); GUIDE.target = r ? Object.assign(r, { want: "장작" }) : null; farmHow = `장작을 패서 지게에 얹자 (${me.inv["장작"] || 0}/${load})`; }
    } else if (cur.id === "jigepile") {
      const h = homeStruct(), at = h ? { x: h[2], y: h[3] } : S.pos;   // 집 곁 불 (멀리서 패 왔어도)
      let f = null, bd = 1e9; for (const q of S.fires) { const d = dist(q[1], q[2], at.x, at.y); if (d < bd) { bd = d; f = q; } }
      if (f && bd < 60) { GUIDE.target = { x: f[1], y: f[2], kind: "fire", want: "장작더미에 장작", strict: true }; farmHow = "집 곁 불가 장작더미에 한 짐을 부리자"; }
      else if (h) { GUIDE.target = { x: h[2], y: h[3], kind: "spot", strict: true }; farmHow = "집으로 한 짐을 지고 가자"; }
    }
  }
  if (S.pos && (cur.ch || 1) === 51) {   // 각궁
    if (cur.id === "glue" && me.inv["가죽"] && !me.inv["물 토기"]) { craftName = null; const src = waterSource(me); if (src) { GUIDE.target = src; farmHow = "가죽을 골 물을 토기에 길어 오자"; } else { craftName = "토기"; farmHow = "물 길을 토기부터 빚자"; } }
    else if (cur.id === "glue" && !me.inv["가죽"]) { const st = myStructs().find((x) => x[1] === "창고" && (x[5] || {})["가죽"]); if (st) { GUIDE.fetch = ["가죽", 1]; GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "만들 재료" }; farmHow = "창고에서 가죽을 챙기자"; } else { GUIDE.target = animalTarget(["deer", "rabbit"]); farmHow = "아교를 골 가죽을 구하자 (짐승 사냥)"; } }
    else if (cur.id === "gakgung" && !me.inv["활"]) { craftName = "활"; farmHow = "뼈를 덧댈 활부터"; }
    else if (cur.id === "gakgung" && (me.inv["뼈"] || 0) < 2) { const st = myStructs().find((x) => x[1] === "창고" && ((x[5] || {})["뼈"] || 0) >= 2 - (me.inv["뼈"] || 0)); if (st) { GUIDE.fetch = ["뼈", 2 - (me.inv["뼈"] || 0)]; GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "만들 재료" }; farmHow = "창고에서 뼈를 챙기자"; } else { GUIDE.target = animalTarget(["deer"]); farmHow = `덧댈 뼈를 구하자: 사슴을 잡자 (뼈 ${me.inv["뼈"] || 0}/2)`; } }
    else if (cur.id === "gakhunt") {
      if (!me.inv["화살"]) { craftName = "화살"; farmHow = "쏠 화살부터"; }
      else { GUIDE.target = animalTarget(["deer", "rabbit"]); farmHow = "각궁으로 멀리서 쏘자"; }
    }
  }
  if (S.pos && (cur.ch || 1) === 50) {   // 망루
    const tw = myStructs().find((x) => x[1] === "망루");
    if (cur.id === "towerbuild" && !GUIDE.target) { const h = homeStruct(); if (h && dist(h[2], h[3], S.pos.x, S.pos.y) > 15) GUIDE.target = { x: h[2] - 6, y: h[3] + 4, kind: "spot" }; }   // 마을 곁에
    else if (cur.id === "towerclimb" && tw) { GUIDE.target = me.onTower ? null : { x: tw[2], y: tw[3], kind: "struct", want: "망루에 올라", strict: true }; farmHow = "망루에 올라 둘레를 살피자"; }
    else if (cur.id === "towerhunt") {
      if (!(me.inv["활"] && me.inv["화살"]) && !me.inv["돌창"] && !me.inv["청동 검"]) { craftName = me.inv["활"] ? "화살" : "돌창"; farmHow = "사냥할 창이나 화살부터"; }
      else { GUIDE.target = animalTarget(["deer", "rabbit"]); farmHow = "망루에서 본 쪽으로 가서 사냥하자"; }
    }
  }
  if (S.pos && (cur.ch || 1) === 49) {   // 얼음 굴
    const ih = myStructs().find((x) => x[1] === "얼음 굴"), fi = ih ? ih[5] || {} : {};
    const toHouse = (want, how) => { GUIDE.target = { x: ih[2], y: ih[3], kind: "struct", want, strict: true }; farmHow = how; };
    if (cur.id === "icecut") {
      const frozen = S.wx && S.wx.season === "겨울";
      if (!me.inv["돌도끼"] && !me.inv["구리 도끼"]) { craftName = "돌도끼"; farmHow = "얼음을 떠낼 도끼부터"; }
      else if (!frozen) { GUIDE.target = null; farmHow = "겨울에 강이 얼면 얼음을 떠 오자"; }
      else if (bagFull(me)) { GUIDE.target = unloadTarget(me); farmHow = "가방이 꽉 찼다. 짐을 덜자"; }
      else {
        const h = homeStruct(), y0 = (h ? h[3] : S.pos.y) + ((me.iceBlocks || 0) / 2 | 0) * 5, rx = riverX(y0);
        const near = S.structs.some((st) => st[1] === "얼음 구멍" && dist(st[2], st[3], S.pos.x, S.pos.y) < 2.6);
        const spot = { x: rx + (S.pos.x > rx ? 1 : -1) * (riverW(y0) / 2 - 1.5), y: y0, kind: "river", want: "얼음덩이 떠내기" };
        GUIDE.target = near ? Object.assign(spot, { y: y0 + 4, kind: "spot", strict: true }) : spot; farmHow = `언 강에서 얼음덩이를 떠내자 (${me.iceBlocks || 0}/4)`;
      }
    } else if (cur.id === "icestore" && ih) {
      if (me.inv["얼음덩이"]) toHouse("넣기", "얼음 굴에 얼음덩이를 넣자");
      else if ((me.icePuts || 0) < 4) { GUIDE.done.delete("icecut"); guideSave(); }
    } else if (cur.id === "icemeat" && ih) {
      if (me.inv["생고기"] || me.inv["물고기"]) toHouse("넣기", "얼음 굴에 고기를 넣어 두자");
      else if (me.inv["낚싯대"]) { const sp = fishSpot(me); GUIDE.target = sp; farmHow = sp.want === "얼음" ? "언 강에 구멍을 뚫고 굴에 넣어 둘 물고기를 낚자" : "굴에 넣어 둘 물고기를 낚자"; }
      else { const a = animalTarget(["deer", "rabbit", "boar"]); if (a) { GUIDE.target = a; farmHow = "굴에 넣어 둘 고기를 사냥하자"; } else if (!me.inv["낚싯대"]) { craftName = "낚싯대"; farmHow = "굴에 넣을 물고기를 낚을 낚싯대부터"; } }
    } else if (cur.id === "icesummer" && ih) {
      if (!me.inv["얼음덩이"]) { if (fi["얼음덩이"]) toHouse("얼음덩이 꺼내", "굴에서 얼음덩이를 하나 꺼내자"); else { GUIDE.target = null; farmHow = "굴에 얼음이 다 녹았다. 겨울에 더 떠 와 넣자"; } }
      else { const v = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
        if (v) { GUIDE.target = { x: v[1], y: v[2], kind: "person", pid: v[0], want: "얼음덩이 건네기" }; farmHow = josa(`${v[5]}에게 얼음덩이를 건네자`); }
        else { GUIDE.target = null; farmHow = "이웃이 보이지 않는다. 마을로 가 보자"; } }
    }
  }
  if (S.pos && (cur.ch || 1) === 48) {   // 숯 굽기
    const ck = myStructs().find((x) => x[1] === "숯가마"), fi = ck ? ck[5] || {} : {};
    if (cur.id === "charload" && ck) {
      if (fi["굽는"] || fi["숯"]) { /* 누가 이미 넣었다 */ }
      else if ((me.inv["장작"] || 0) >= 4) { GUIDE.target = { x: ck[2], y: ck[3], kind: "struct", want: "뜸 들이기", strict: true }; farmHow = `숯가마에 장작 ${me.inv["장작"]}개를 넣자`; }
      else { const r = nearestRes("tree", 2, 300); GUIDE.target = r && me.inv["돌도끼"] ? Object.assign(r, { want: "장작" }) : r; farmHow = me.inv["돌도끼"] ? `숯 구울 장작을 패자 (${me.inv["장작"] || 0}/4)` : "장작을 팰 돌도끼가 없다"; if (!me.inv["돌도끼"]) craftName = "돌도끼"; }
    } else if (cur.id === "chartake" && ck) {
      if (fi["숯"]) { if (bagFull(me)) { GUIDE.target = unloadTarget(me); farmHow = "숯이 다 되었다! 가방을 덜자"; } else { GUIDE.target = { x: ck[2], y: ck[3], kind: "struct", want: "숯 꺼내기", strict: true }; farmHow = "숯이 다 되었다! 꺼내자"; } }
      else if (!fi["굽는"]) { GUIDE.done.delete("charload"); guideSave(); }
      else { GUIDE.target = dist(ck[2], ck[3], S.pos.x, S.pos.y) > 12 ? { x: ck[2], y: ck[3], kind: "spot", strict: true } : null; farmHow = `숯가마가 뜸 들이는 중 (${Math.ceil(fi["굽는"] / 60)}분). 그동안 다른 일을 하자`; }
    } else if (cur.id === "charfire") {
      const f = nearFire(300, true) || nearFire(300, false);
      if (!me.inv["숯"]) { if (fi["숯"]) GUIDE.target = { x: ck[2], y: ck[3], kind: "struct", want: "숯 꺼내기", strict: true }; else { GUIDE.done.delete("chartake"); GUIDE.done.delete("charload"); guideSave(); } }
      else if (f) { GUIDE.target = { x: f[1], y: f[2], kind: "fire", want: "불에 숯", strict: true }; farmHow = "불에 숯을 넣어 보자"; }
    }
  }
  if (S.pos && (cur.ch || 1) === 47) {   // 누에치기
    const tr = silkTray(), fi = tr ? tr[5] || {} : {};
    if (cur.id === "mulberry" && !GUIDE.target) { GUIDE.target = nearestRes("mulberry", 1, 400); if (!GUIDE.target) farmHow = "뽕잎이 다시 돋기를 기다리자 (겨울엔 잎이 없다)"; }
    else if (cur.id === "silkput" && tr) {
      if (!me.inv["누에"] || !me.inv["뽕잎"]) { GUIDE.target = nearestRes("mulberry", 1, 400); farmHow = me.inv["누에"] ? "누에에게 먹일 뽕잎을 따자" : "뽕잎을 따며 잎 뒤 누에를 찾자"; }
      else { GUIDE.target = { x: tr[2], y: tr[3], kind: "struct", want: "뽕잎 넣기", strict: true }; farmHow = "채반에 누에와 뽕잎을 넣자"; }
    } else if (cur.id === "silkwait" && tr) {
      const lcap = (S.balance || {})["silk.leaf_cap"] ?? 12, leaves = fi["뽕잎"] || 0;
      if (fi["고치"]) { if (bagFull(me)) { GUIDE.target = unloadTarget(me); farmHow = "고치를 지었다! 거둘 자리가 없다. 가방을 덜자"; } else { GUIDE.target = { x: tr[2], y: tr[3], kind: "struct", want: "고치 거두기", strict: true }; farmHow = "누에가 고치를 지었다! 거두자"; } }
      else if (!fi["누에"]) { GUIDE.done.delete("silkput"); guideSave(); }
      else if (leaves < 4 && me.inv["뽕잎"]) { GUIDE.target = { x: tr[2], y: tr[3], kind: "struct", want: "뽕잎 넣기", strict: true }; farmHow = `채반에 뽕잎을 더 넣자 (${leaves}/${lcap})`; }
      else if (leaves < 4) { GUIDE.target = nearestRes("mulberry", 1, 400); farmHow = `누에 잎이 떨어져 간다 (${leaves}장). 뽕잎을 따 오자`; }
      else { GUIDE.target = dist(tr[2], tr[3], S.pos.x, S.pos.y) > 10 ? { x: tr[2], y: tr[3], kind: "spot", strict: true } : null; farmHow = `누에가 자라는 중 (${Math.floor(fi["자람"] || 0)}%, 잎 ${leaves}장). 그동안 다른 일을 하자`; }
    } else if (cur.id === "silkthread" && me.inv["고치"] && !me.inv["물 토기"]) {
      craftName = null; const src = waterSource(me);
      if (src) { GUIDE.target = src; farmHow = "고치를 삶을 물을 토기에 길어 오자"; } else { craftName = "토기"; farmHow = "물 길을 토기부터 빚자"; }
    } else if (cur.id === "silkthread" && !me.inv["고치"] && (me.inv["명주실"] || 0) < 2) {
      GUIDE.done.delete("silkwait"); guideSave();
    }
  }
  if (S.pos && (cur.ch || 1) === 46) {   // 옥 귀걸이
    if (cur.id === "earring" && !me.inv["옥돌"] && !me.inv["옥 귀걸이"]) { GUIDE.done.delete("jadefind"); guideSave(); }
    else if (cur.id === "whetstone" && (me.inv["돌"] || 0) < 2) { GUIDE.target = nearestRes("stone", 1, 300); farmHow = "숫돌 만들 돌 둘을 줍자"; }
    else if (cur.id === "jadepledge") {
      if ((me.inv["옥 귀걸이"] || 0) < 2) { GUIDE.done.delete("earring"); if (!me.inv["옥돌"]) GUIDE.done.delete("jadefind"); guideSave(); }
      else { const v = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
        if (v) { GUIDE.target = { x: v[1], y: v[2], kind: "person", pid: v[0], want: "옥 귀걸이 한 짝" }; farmHow = `${v[5]}에게 한 짝을 건네 벗을 맺자`; }
        else { GUIDE.target = null; farmHow = "이웃이 보이지 않는다. 마을로 가 보자"; } }
    }
  }
  if (S.pos && (cur.ch || 1) === 45) {   // 통나무배
    if (cur.id === "canoerow" || cur.id === "canoefish") {
      const frozen = S.wx && S.wx.season === "겨울";
      if (!me.inv["통나무배"]) { GUIDE.done.delete("canoemake"); guideSave(); }
      else if (frozen) { GUIDE.target = null; farmHow = "강이 얼었다. 봄에 배를 띄우자"; }
      else if (cur.id === "canoefish" && !me.inv["낚싯대"]) { craftName = "낚싯대"; farmHow = "배에서 낚을 낚싯대부터"; }
      else {
        const onWater = cellAt(S.pos.x, S.pos.y) === TERRAIN.w;
        if (cur.id === "canoerow") {
          if (!GUIDE.rowTo || dist(GUIDE.rowTo.x, GUIDE.rowTo.y, S.pos.x, S.pos.y) < 4) { const dy = (GUIDE.rowDir = -(GUIDE.rowDir || -1)) * 45, y = S.pos.y + dy; GUIDE.rowTo = { x: riverX(y), y, kind: "spot", strict: true }; }
          GUIDE.target = GUIDE.rowTo; farmHow = `강물을 따라 저어 가자 (${me.canoeWalk || 0}/100m)`;
        } else if (!onWater || Math.abs(S.pos.x - riverX(S.pos.y)) > 2) { GUIDE.target = { x: riverX(S.pos.y), y: S.pos.y, kind: "spot", strict: true }; farmHow = "배를 저어 강 한가운데로 가자"; }
        else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "낚싯줄" }; farmHow = `강 한가운데서 낚자 (${me.canoeFish || 0}/2)`; }
      }
    }
  }
  if (S.pos && (cur.ch || 1) === 44) {   // 둑을 쌓다
    if (cur.id === "leveefield") {
      const lv = myStructs().find((x) => x[1] === "둑");
      if (!lv) { GUIDE.done.delete("leveebuild"); guideSave(); }
      else {
        const rx = riverX(lv[3]), side = lv[2] > rx ? 1 : -1, x = lv[2] + side * 5, y = lv[3];
        craftName = "밭";
        if (dist(x, y, S.pos.x, S.pos.y) > 1.5 || placeBlocked("밭")) { GUIDE.target = { x, y, kind: "spot", strict: true }; }
        farmHow = "둑 바로 뒤에 밭을 일구자";
      }
    }
  }
  if (S.pos && (cur.ch || 1) === 43) {   // 개썰매
    if (cur.id === "sledride") {
      const dg = myDog();
      if (!me.inv["썰매"]) { GUIDE.done.delete("sledmake"); guideSave(); }
      else if (!dg) { GUIDE.target = null; farmHow = "길든 개가 없다. 숲의 늑대 강아지를 길들이자"; }
      else if (dg[6] & 4) { GUIDE.target = { x: dg[1], y: dg[2], kind: "dog", did: dg[0], want: "따라와" }; farmHow = "기다리는 개에게 가서 \"따라와!\" 하자"; }
      else if (!me.sledOn) { GUIDE.target = { x: dg[1], y: dg[2], kind: "spot", strict: true }; farmHow = "개 곁으로 가자. 썰매 끈을 맨다"; }
      else {
        const home = myStructs().find((x) => recipes[x[1]] && recipes[x[1]].home) || null, hx = home ? home[2] : S.pos.x, hy = home ? home[3] : S.pos.y;
        if (!GUIDE.walkTo || dist(GUIDE.walkTo.x, GUIDE.walkTo.y, S.pos.x, S.pos.y) < 4) {
          let best = null; for (const [, arr] of S.buckets) for (const r of arr) { if (r.kind !== "tree") continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y), dh = dist(r.x, r.y, hx, hy); if (d > 60 && d < 140 && dh < 140 && !floodedAt(r.x, r.y, 3) && (!best || d < best[0])) best = [d, r]; }
          GUIDE.walkTo = best ? { x: best[1].x + 1.5, y: best[1].y + 1.5, kind: "spot", strict: true } : { x: hx, y: hy, kind: "spot", strict: true };
        }
        GUIDE.target = GUIDE.walkTo; farmHow = `개썰매로 달리자 (${me.sledWalk || 0}/200m)`;
      }
    }
  }
  if (S.pos && (cur.ch || 1) === 42) {   // 빗살무늬 독
    const jar = myStructs().find((x) => x[1] === "곡식 독");
    if (cur.id === "grainstore" && jar) {
      const GR = ["조", "콩", "쌀", "도토리", "도토리 가루", "가루"], have = GR.reduce((a, k) => a + (me.inv[k] || 0), 0), need = 10 - (me.jarGrainPuts || 0);
      const st = myStructs().find((x) => x[1] === "창고" && GR.some((k) => (x[5] || {})[k]));
      if (have >= need || (have && bagFull(me))) { GUIDE.target = { x: jar[2], y: jar[3], kind: "struct", want: "곡식 붓기", strict: true }; farmHow = "곡식을 독에 붓자"; }
      else if (st && !bagFull(me)) { const k = GR.filter((x) => st[5][x]).sort((a, b) => st[5][b] - st[5][a])[0]; GUIDE.fetch = [k, Math.min(st[5][k], need - have, 10)]; GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "만들 재료" }; farmHow = josa(`창고의 ${k}을(를) 독으로 옮기자 (쥐가 갉아 먹기 전에)`); }
      else if (have) { GUIDE.target = { x: jar[2], y: jar[3], kind: "struct", want: "곡식 붓기", strict: true }; farmHow = "가진 곡식부터 독에 붓자"; }
      else { GUIDE.target = nearestRes("acorn", 1, 300) || nearestRes("bush", 1, 300); farmHow = "독에 넣을 곡식(도토리라도)을 모으자"; }
    }
  }
  if (S.pos && (cur.ch || 1) === 41) {   // 연을 날리다
    if (cur.id === "kitefly" || cur.id === "kitecrowd") {
      const wet = S.wx && /rain|storm/.test(S.wx.w || ""), f = nearFire(300, true);
      if (!me.inv["연"]) { GUIDE.done.delete("kitemake"); guideSave(); }
      else if (cur.id === "kitecrowd" && f && dist(f[1], f[2], S.pos.x, S.pos.y) > 12) { GUIDE.target = { x: f[1], y: f[2], kind: "spot", strict: true }; farmHow = "이웃들이 모인 불가로 가서 띄우자"; }
      else if (wet) { GUIDE.target = null; farmHow = "비가 온다. 갠 뒤에 띄우자"; }
      else if (!(me.kiteH > 0)) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "연 띄우기" }; farmHow = "연을 띄우자"; }
      else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true }; farmHow = `연이 오른다 (${Math.round(me.kiteH)}m${cur.id === "kitecrowd" ? `, 올려다본 이웃 ${me.kiteWatchers || 0}/2` : "/15m"}). 뛰지 말고 가만히`; }
    }
  }
  if (S.pos && (cur.ch || 1) === 40) {   // 과녁을 쏘다
    const tg = myStructs().find((x) => x[1] === "과녁");
    if ((cur.id === "targethit" || cur.id === "targetmatch") && tg) {
      const stuck = (tg[5] || {})["화살"] || 0, lying = groundItem("화살");
      if (!me.inv["활"]) { craftName = "활"; farmHow = "활이 없다. 활부터 만들자"; }
      else if (!me.inv["화살"]) {
        if (stuck) { GUIDE.target = { x: tg[2], y: tg[3], kind: "struct", want: "화살 뽑기", strict: true }; farmHow = "과녁에 꽂힌 화살을 뽑아 오자"; }
        else if (lying && dist(lying.x, lying.y, tg[2], tg[3]) < 12) { GUIDE.target = lying; farmHow = "빗나간 화살을 주워 오자"; }
        else { craftName = "화살"; farmHow = "화살을 깎자"; }
      } else {
        const d = dist(tg[2], tg[3], S.pos.x, S.pos.y), want = 9;
        const ok = d >= ((S.balance || {})["archery.min_dist"] ?? 6) + 0.5 && d <= 14;
        GUIDE.target = ok ? { x: S.pos.x, y: S.pos.y, kind: "spot", want: "과녁 쏘기" } : { x: tg[2] + (d > 0.5 ? (S.pos.x - tg[2]) / d : 1) * want, y: tg[3] + (d > 0.5 ? (S.pos.y - tg[3]) / d : 0) * want, kind: "spot", strict: true };
        farmHow = cur.id === "targethit" ? `과녁을 맞히자 (${me.archeryHits || 0}/5, 화살 ${me.inv["화살"]})` : "이웃이 곁에 오면 한 발씩 겨룬다. 과녁을 쏘자";
      }
    }
  }
  if (S.pos && (cur.ch || 1) === 39) {   // 쪽빛 물들이기
    const waterFor = (name, how) => { craftName = null; const src = waterSource(me); if (src) { GUIDE.target = src; farmHow = how; } else { craftName = "토기"; farmHow = "물 길을 토기부터 빚자"; } };
    if (cur.id === "indigodye" && (me.inv["쪽 잎"] || 0) >= 4 && !me.inv["물 토기"]) waterFor("쪽물", "쪽 잎을 우릴 물을 토기에 길어 오자");
    else if (cur.id === "dyeit") { if (!me.inv["쪽물"]) { GUIDE.done.delete("indigodye"); GUIDE.done.delete("indigo"); guideSave(); } else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "윗옷 물들이기" }; farmHow = "쪽물에 윗옷을 담그자"; } }
    else if (cur.id === "dyegift") {
      const dy = ["쪽물", "열매물"].find((k) => me.inv[k]);
      if (!dy) {
        const mk = (me.inv["열매"] || 0) >= 5 ? "열매물" : (me.inv["쪽 잎"] || 0) >= 4 ? "쪽물" : null;
        if (mk && !me.inv["물 토기"]) waterFor(mk, "물감을 우릴 물을 토기에 길어 오자");
        else if (mk) { craftName = mk; farmHow = `이웃에게 줄 ${mk}을 우리자`; }
        else { GUIDE.target = nearestRes("indigo", 1, 300) || nearestRes("bush", 1, 300); farmHow = "이웃에게 줄 물감 거리(쪽 잎 4나 열매 5)를 모으자"; }
      } else { const v = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
        if (v) { GUIDE.target = { x: v[1], y: v[2], kind: "person", pid: v[0], want: `${dy} 건네기` }; farmHow = josa(`${v[5]}에게 ${dy}을(를) 건네자`); }
        else { GUIDE.target = null; farmHow = "이웃이 보이지 않는다. 마을로 가 보자"; } }
    }
  }
  if (S.pos && (cur.ch || 1) === 38) {   // 짚신 삼기
    if (cur.id === "shoewalk") {
      if (!me.inv["짚신"]) { GUIDE.done.delete("shoemake"); guideSave(); }
      else {   // 100~200m 떨어진 나무까지 갔다가 다른 나무로 (불가·집에서 너무 멀지 않게)
        const home = myStructs().find((x) => recipes[x[1]] && recipes[x[1]].home) || null, hx = home ? home[2] : S.pos.x, hy = home ? home[3] : S.pos.y;
        if (!GUIDE.walkTo || dist(GUIDE.walkTo.x, GUIDE.walkTo.y, S.pos.x, S.pos.y) < 4) {
          let best = null; for (const [, arr] of S.buckets) for (const r of arr) { if (r.kind !== "tree") continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y), dh = dist(r.x, r.y, hx, hy); if (d > 80 && d < 160 && dh < 160 && !floodedAt(r.x, r.y, 3) && (!best || d < best[0])) best = [d, r]; }
          GUIDE.walkTo = best ? { x: best[1].x + 1.5, y: best[1].y + 1.5, kind: "spot", strict: true } : { x: hx, y: hy, kind: "spot", strict: true };
        }
        GUIDE.target = GUIDE.walkTo; farmHow = `짚신 신고 걷자 (${me.shoeWalk || 0}/300m)`;
      }
    }
    else if (cur.id === "shoegift") {
      if (!me.inv["짚신"] || (me.inv["짚신"] < 2 && canCraft("짚신"))) { craftName = "짚신"; farmHow = "이웃에게 줄 짚신을 하나 더 삼자 (내 것은 신고)"; }
      else { const v = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
        if (v) { GUIDE.target = { x: v[1], y: v[2], kind: "person", pid: v[0], want: "짚신 한 켤레" }; farmHow = josa(`${v[5]}에게 짚신을 건네자`); }
        else { GUIDE.target = null; farmHow = "이웃이 보이지 않는다. 마을로 가 보자"; } }
    }
  }
  if (S.pos && (cur.ch || 1) === 37) {   // 돌탑에 비는 마음
    const cn = S.structs.find((x) => x[1] === "돌탑" && x[4] === me.id);
    if ((cur.id === "cairnwish" || cur.id === "cairntall") && cn) {
      const n = (cn[5] || {})["돌"] || 0, tall = (S.balance || {})["cairn.tall"] ?? 20;
      const carry = cur.id === "cairnwish" ? 1 : Math.max(1, Math.min(6, tall - n));   // 돌을 몇 개씩 모아 한 번에 얹는다
      if ((me.inv["돌"] || 0) >= carry || (me.inv["돌"] && bagFull(me)) || (me.inv["돌"] && dist(cn[2], cn[3], S.pos.x, S.pos.y) < 3.4)) { GUIDE.target = { x: cn[2], y: cn[3], kind: "struct", want: "돌탑에 돌 얹", strict: true }; farmHow = cur.id === "cairnwish" ? "돌을 얹고 소원을 빌자" : `돌을 얹자 (${n}/${tall})`; }
      else { GUIDE.target = nearestRes("stone", 1, 300); farmHow = `얹을 돌을 줍자 (${n}/${tall})`; }
    }
    else if (cur.id === "cairnhelp" && cn) { GUIDE.target = dist(cn[2], cn[3], S.pos.x, S.pos.y) > 10 ? { x: cn[2], y: cn[3], kind: "spot", strict: true } : null; farmHow = `이웃이 지나다 돌을 얹길 기다리자 (${me.cairnHelpers || 0}/2). 그동안 다른 일을 하자`; }
  }
  if (S.pos && (cur.ch || 1) === 36) {   // 덕장에 말리다
    const rk = myStructs().find((x) => x[1] === "덕장"), fi = rk ? rk[5] || {} : {};
    const raw = (fi["물고기"] || 0) + (fi["생고기"] || 0), dry = (fi["말린 생선"] || 0) + (fi["육포"] || 0);
    if (cur.id === "rackhang" && rk) {
      if (me.inv["물고기"] || me.inv["생고기"]) { GUIDE.target = { x: rk[2], y: rk[3], kind: "struct", want: "덕장에 물고기", strict: true }; farmHow = "덕장 가로대에 줄줄이 걸자"; }
      else if (!me.inv["낚싯대"]) { craftName = "낚싯대"; farmHow = `낚싯대가 없다. 새로 만들어 물고기를 잡자 (${me.rackHangs || 0}/3)`; }
      else { GUIDE.target = fishSpot(me); farmHow = `걸어 말릴 물고기를 잡자 (${me.rackHangs || 0}/3)`; }
    }
    else if (cur.id === "rackdry" && rk) {
      if (dry && bagFull(me)) { GUIDE.target = unloadTarget(me); farmHow = "다 말랐다! 거둘 자리가 없다. 가방을 덜자"; }
      else if (dry) { GUIDE.target = { x: rk[2], y: rk[3], kind: "struct", want: "마른 것 거두", strict: true }; farmHow = "다 말랐다! 거두자"; }
      else if (!raw) { GUIDE.done.delete("rackhang"); guideSave(); }
      else { GUIDE.target = null; farmHow = (S.wx && /rain|storm/.test(S.wx.w || "") ? "비가 와서 마르지 않는다. " : "") + `꾸덕꾸덕 마르는 중 (${Math.ceil((fi["말림"] || 0) / 60)}분). 그동안 다른 일을 하자`; }
    }
    else if (cur.id === "dryshare") {
      if (!me.inv["말린 생선"]) { if (dry) { GUIDE.target = rk ? { x: rk[2], y: rk[3], kind: "struct", want: "마른 것 거두", strict: true } : null; farmHow = "덕장에서 마른 것을 거두자"; } else { GUIDE.done.delete("rackhang"); GUIDE.done.delete("rackdry"); guideSave(); } }
      else { const v = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
        if (v) { GUIDE.target = { x: v[1], y: v[2], kind: "person", pid: v[0], want: "말린 생선 나눠" }; farmHow = josa(`${v[5]}에게 말린 생선을 나누자`); }
        else { GUIDE.target = null; farmHow = "이웃이 보이지 않는다. 마을로 가 보자"; } }
    }
  }
  if (S.pos && (cur.ch || 1) === 35) {   // 버섯 따기
    if (cur.id === "mushsoup" && (me.inv["버섯"] || 0) >= 3 && !me.inv["물 토기"]) {
      craftName = null; const src = waterSource(me);
      if (src) { GUIDE.target = src; farmHow = "국 끓일 물을 토기에 길어 오자"; } else { craftName = "토기"; farmHow = "물 길을 토기부터 빚자"; }
    }
    else if (cur.id === "mushsoup" && (me.inv["버섯"] || 0) < 3) { GUIDE.target = nearestRes("mushroom", 1, 300); farmHow = "버섯이 모자란다. 갈색 버섯을 더 따자"; }
    else if (cur.id === "mushwarn") {
      const v = curPeople().filter((q) => q[0] !== me.id && (q[4] & 256)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
      if (v) { GUIDE.target = { x: v[1], y: v[2], kind: "person", pid: v[0], want: "독버섯이라고" }; farmHow = josa(`${v[5]}이(가) 빨간 버섯을 들고 있다! 먹기 전에 알려 주자`); }
      else { const f = nearFire(300, true); GUIDE.target = f ? { x: f[1], y: f[2], kind: "spot", strict: true } : null; farmHow = "이웃들이 숲에서 버섯을 따 온다. 불가에서 지켜보자"; }
    }
  }
  if (S.pos && (cur.ch || 1) === 34) {   // 도토리묵
    if (cur.id === "muk" && (me.inv["도토리 가루"] || 0) >= 2 && !me.inv["물 토기"]) {
      craftName = null; const src = waterSource(me);
      if (src) { GUIDE.target = src; farmHow = "묵을 쑬 물을 토기에 길어 오자"; } else { craftName = "토기"; farmHow = "물 길을 토기부터 빚자"; }
    }
    else if (cur.id === "mukshare") {
      if (!me.inv["도토리묵"]) { GUIDE.done.delete("muk"); guideSave(); }
      else { const v = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
        if (v) { GUIDE.target = { x: v[1], y: v[2], kind: "person", pid: v[0], want: "도토리묵 나눠" }; farmHow = `${v[5]}에게 묵을 나누자`; }
        else { const vl = S.villages.find((x) => x[0] === me.village); GUIDE.target = vl ? { x: vl[2], y: vl[3], kind: "spot", strict: true } : null; farmHow = "이웃이 보이지 않는다. 마을로 가 보자"; } }
    }
  }
  if (S.pos && (cur.ch || 1) === 33) {   // 멧돼지 사냥
    const boarNear = S.animals.find((a) => a[1] === "boar" && dist(a[2], a[3], S.pos.x, S.pos.y) < 15);
    const fire = nearFire(300, true);
    if (cur.id === "jegikick" && !me.inv["제기"]) { const ns = nextStepFor("제기"); GUIDE.target = ns.target || null; craftName = ns.craft || null; farmHow = "제기가 망가졌다. 한지로 조가비를 싸서 다시 만들자"; }
    if (cur.id === "boararm") { const ns = nextStepFor("돌창"); if (ns.target) GUIDE.target = ns.target; if (ns.craft) craftName = ns.craft; farmHow = "멧돼지를 잡을 돌창부터 만들자"; }
    else if (cur.id === "boarhunt") {
      if (me.hp < 45) { if (fire) { GUIDE.target = { x: fire[1], y: fire[2], kind: "spot", strict: true }; farmHow = boarNear ? "다쳤다! 불가로 물러서자. 멧돼지는 불빛 안으로 오지 않는다" : "다친 몸이 나을 때까지 불가에서 쉬자"; } else farmHow = "다쳤다. 몸이 나을 때까지 멀리 피하자"; }
      else { const t = animalTarget(["boar"]); GUIDE.target = t; farmHow = t ? (boarNear ? "멧돼지다! 찌르고, 들이받으면 버티자" : `숲에서 멧돼지를 찾자 (${Math.round(dist(t.x, t.y, S.pos.x, S.pos.y))}m)`) : "멧돼지가 보이지 않는다. 숲 깊이 가 보자"; }
    }
    else if (cur.id === "tusk" && !me.inv["엄니"]) { craftName = null; const gt = groundItem("엄니", 120); if (gt) { GUIDE.target = gt; farmHow = "잡은 멧돼지 곁에서 엄니를 챙기자"; } else { const t = animalTarget(["boar"]); GUIDE.target = me.hp < 45 ? null : t; farmHow = "엄니가 없다. 멧돼지를 한 마리 더 잡자"; } }
    else if (cur.id === "boarshare") {
      if (!me.inv["생고기"]) { const gt = groundItem("생고기", 120); if (gt) { GUIDE.target = gt; farmHow = "멧돼지 고기를 챙기자"; } else farmHow = "나눌 고기가 없다. 다시 사냥하자"; }
      else { const v = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
        if (v) { GUIDE.target = { x: v[1], y: v[2], kind: "person", pid: v[0], want: "멧돼지 고기" }; farmHow = `${v[5]}에게 고기를 나누자`; }
        else { const vl = S.villages.find((x) => x[0] === me.village); GUIDE.target = vl ? { x: vl[2], y: vl[3], kind: "spot", strict: true } : null; farmHow = "이웃이 보이지 않는다. 마을로 가 보자"; } }
    }
  }
  GUIDE.mapPick = null;
  if (S.pos && (cur.ch || 1) === 32 && me.inv["지도"]) {   // 지도를 그리다
    if (cur.id === "mapopen") { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "지도 펼쳐", strict: true }; farmHow = "지도를 펼쳐 보자 (N 키나 메뉴의 지도)"; }
    else if (cur.id === "mapwalk") {
      const h = homeStruct(), far = h && dist(h[2], h[3], S.pos.x, S.pos.y) > 40 ? { x: h[2], y: h[3] } : (() => { const w_ = S.wreck; return w_ && dist(w_[0], w_[1], S.pos.x, S.pos.y) > 40 ? { x: w_[0], y: w_[1] + 6 } : { x: S.pos.x + 40, y: S.pos.y }; })();
      GUIDE.target = null; GUIDE.mapPick = far; farmHow = "지도를 펼쳐 가 볼 곳(집이나 열차)을 누르자";
    }
  }
  if (S.pos && (cur.ch || 1) === 31) {   // 토끼를 기르다
    const sn = myStructs().find((st) => st[1] === "올가미"), hu = myStructs().find((st) => st[1] === "토끼 우리"), h = homeStruct();
    const bait = me.inv["열매"] || me.inv["콩"] || me.inv["조"];
    const catchRabbit = () => {   // 올가미: 걸렸으면 꺼내고, 미끼가 없으면 걸고, 걸었으면 멀찍이 물러나 기다린다
      if (!sn) { GUIDE.done.delete("snareset"); guideSave(); return; }
      const fi = sn[5] || {}, d = dist(sn[2], sn[3], S.pos.x, S.pos.y);
      if (fi["토끼"] && bagFull(me)) { const u = unloadTarget(me); GUIDE.target = u; farmHow = "올가미에 토끼가 걸렸다! 품에 안을 자리가 없다. 가방을 덜고 오자"; }
      else if (fi["토끼"]) { GUIDE.target = { x: sn[2], y: sn[3], kind: "struct", want: "산 토끼 꺼내", strict: true }; farmHow = "올가미에 토끼가 걸렸다! 꺼내자"; }
      else if (!fi["미끼"]) { if (bait) { GUIDE.target = { x: sn[2], y: sn[3], kind: "struct", want: "미끼 걸기", strict: true }; farmHow = "올가미에 열매 미끼를 걸자"; } else { GUIDE.target = nearestRes("bush", 1, 300); farmHow = "미끼로 쓸 열매를 따자"; } }
      else if (d < 16) { const back = h && dist(h[2], h[3], sn[2], sn[3]) > 16 ? h : null; GUIDE.target = back ? { x: back[2], y: back[3], kind: "spot", strict: true } : { x: sn[2] + (S.pos.x - sn[2]) / Math.max(1, d) * 18, y: sn[3] + (S.pos.y - sn[3]) / Math.max(1, d) * 18, kind: "spot", strict: true }; farmHow = "토끼가 겁먹지 않게 멀찍이 물러나자"; }
      else { GUIDE.target = null; farmHow = `토끼가 미끼에 다가오길 기다리자 (올가미 ${Math.round(d)}m). 그동안 다른 일을 하자`; }
    };
    if (cur.id === "snareset" && canCraft("올가미")) { const sp = snareSpot(); if (sp && placeBlocked("올가미")) { GUIDE.target = sp; farmHow = `불에서 먼 풀밭으로 가서 놓자 (${Math.round(dist(sp.x, sp.y, S.pos.x, S.pos.y))}m)`; } }
    else if (cur.id === "snarebait" || cur.id === "rabbitcatch") catchRabbit();
    else if (cur.id === "hutchput" && hu) { if (me.inv["산 토끼"]) { GUIDE.target = { x: hu[2], y: hu[3], kind: "struct", want: "산 토끼 넣", strict: true }; farmHow = "산 토끼를 우리에 넣자"; } else catchRabbit(); }
    else if ((cur.id === "hutchfeed" || cur.id === "breed") && hu) {
      const fi = hu[5] || {}, n = fi["토끼"] || 0;
      if (n < 2) { if (me.inv["산 토끼"]) { GUIDE.target = { x: hu[2], y: hu[3], kind: "struct", want: "산 토끼 넣", strict: true }; farmHow = "산 토끼를 우리에 넣자"; } else catchRabbit(); }
      else if ((fi["먹이"] || 0) < 300 * n) { if (me.inv["마른풀"] || me.inv["열매"]) { GUIDE.target = { x: hu[2], y: hu[3], kind: "struct", want: "먹이 주기", strict: true }; farmHow = "우리에 풀을 넣어 주자"; } else { GUIDE.target = nearestRes("grass", 1, 300); farmHow = "토끼에게 줄 마른풀을 뜯자"; } }
      else if (cur.id === "breed") { GUIDE.target = null; farmHow = `먹이가 넉넉하다 (${Math.ceil((fi["먹이"] || 0) / n / 60)}분). 새끼를 기다리자`; }
    }
  }
  if (S.pos && (cur.ch || 1) === 30) {   // 흙피리 소리
    if (cur.id === "fluteplay" || cur.id === "flutecrowd") {
      if (!me.inv["흙피리"]) { GUIDE.done.delete("flutemake"); guideSave(); }
      else if (me.fluting > 0) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true }; farmHow = "가락이 끝날 때까지 자리를 지키자"; }
      else {
        const near = curPeople().filter((q) => q[0] !== me.id && dist(q[1], q[2], S.pos.x, S.pos.y) < 50).length;
        const vl = S.villages.find((x) => x[0] === me.village) || S.villages.slice().sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0];
        if (cur.id === "fluteplay" || near >= 2 || !vl || dist(vl[2], vl[3], S.pos.x, S.pos.y) < 8) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "흙피리 불기", strict: true }; farmHow = near ? `곁에 ${near}명. 흙피리를 불자` : "흙피리를 불자"; }
        else { GUIDE.target = { x: vl[2], y: vl[3], kind: "spot", strict: true }; farmHow = "이웃이 많은 마을로 가서 불자"; }
      }
    }
  }
  if (S.pos && (cur.ch || 1) === 29) {   // 벌꿀 따기
    const lit = nearFire(400, true), store = myStructs().find((st) => st[1] === "창고"), r = nearestRes("hive", 1, 600);
    const smokeOk = (me.torch || 0) > (r ? dist(r.x, r.y, S.pos.x, S.pos.y) / 2 + 30 : 30);   // 벌집까지 가서 딸 동안 횃불이 버티나
    const getSmoke = () => {   // 횃불 만들고 불 옮기기
      if (!me.inv["횃불"] && !me.inv["밀초"]) { if (canCraft("횃불")) craftName = "횃불"; else { const m_ = missingFor("횃불")[0]; if (m_) { const ns = nextStepFor(m_[0]); if (ns.target) GUIDE.target = ns.target; if (ns.craft) craftName = ns.craft; } } farmHow = "벌을 달랠 횃불부터 만들자 (나뭇가지와 마른풀)"; }
      else if (lit) { GUIDE.target = { x: lit[1], y: lit[2], kind: "fire", want: me.inv["횃불"] ? "횃불" : "밀초", strict: true }; farmHow = "타는 불에서 횃불에 불을 옮기자. 연기가 벌을 달랜다"; }
      else farmHow = "불을 피워 횃불에 옮겨 붙이자";
    };
    if (cur.id === "smoke") getSmoke();
    else if (cur.id === "honey" || (cur.id === "candle" && (me.inv["밀랍"] || 0) < 2) || (cur.id === "honeyshare" && !me.inv["꿀"] && !me.inv["꿀떡"] && !(store && (store[5] || {})["꿀"]))) {
      if (cur.id !== "honey") craftName = null;
      if (!r) farmHow = "벌집이 보이지 않는다. 숲 큰 나무를 둘러보자";
      else if (!smokeOk && !(me.torch > 0 && dist(r.x, r.y, S.pos.x, S.pos.y) < 3)) getSmoke();
      else { GUIDE.target = r; farmHow = `벌집 (${Math.round(dist(r.x, r.y, S.pos.x, S.pos.y))}m) · 횃불이 ${Math.round(me.torch / 60)}분 남았다` + (cur.id === "candle" ? ` · 밀랍 ${me.inv["밀랍"] || 0}/2` : ""); }
    }
    else if (cur.id === "honeyshare") {
      if (!me.inv["꿀"] && !me.inv["꿀떡"]) { if (!bagFull(me)) { GUIDE.fetch = ["꿀", 1]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = "나눌 꿀을 창고에서 꺼내자"; } }
      else { const v = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
        if (v) { GUIDE.target = { x: v[1], y: v[2], kind: "person", pid: v[0], want: "나눠 주기" }; farmHow = `${v[5]}에게 꿀을 건네자`; }
        else { const vl = S.villages.find((x) => x[0] === me.village); GUIDE.target = vl ? { x: vl[2], y: vl[3], kind: "spot", strict: true } : null; farmHow = "이웃이 보이지 않는다. 마을로 가 보자"; } }
    }
  }
  if (S.pos && (cur.ch || 1) === 28) {   // 구들을 놓다
    const h = homeStruct(), og = myStructs().find((st) => st[1] === "구들"), store = myStructs().find((st) => st[1] === "창고"), wood = (S.balance || {})["ondol.wood"] ?? 3;
    const getWood = (why) => { const n = wood - (me.inv["장작"] || 0); if (store && ((store[5] || {})["장작"] || 0) >= n && !bagFull(me)) { GUIDE.fetch = ["장작", n]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = why; } else if (me.inv["나뭇가지"] >= 2 || me.inv["통나무"]) { craftName = "장작"; farmHow = why; } else { GUIDE.target = nearestRes("tree", 1, 200); farmHow = why + " (나무를 하자)"; } };
    if (cur.id === "ondolbuild" && canCraft("구들") && h && placeBlocked("구들")) { GUIDE.target = { x: h[2] + 1, y: h[3] + 1, kind: "spot", strict: true }; farmHow = "내 집 곁으로 가서 놓자"; }
    else if (cur.id === "ondolfire" && og) { if ((me.inv["장작"] || 0) >= wood) { GUIDE.target = { x: og[2], y: og[3], kind: "struct", want: "구들 불 때", strict: true }; farmHow = "아궁이에 장작을 밀어 넣자"; } else getWood(`아궁이에 땔 장작 ${wood}개를 챙기자`); }
    else if (cur.id === "ondolnight" && og && h) {
      const left = (og[5] || {})["데움"] || 0, dark = (m.dark || 0) > 0.2 || m.night || duskSoon;
      if (!dark) { craftName = null; GUIDE.target = null; farmHow = "해가 지면 구들방에서 자자. 그동안 다른 일을 하자"; if ((me.inv["장작"] || 0) < wood) getWood(`밤에 땔 장작 ${wood}개를 미리 챙기자`); }
      else if (left < 400) { if ((me.inv["장작"] || 0) >= wood) { GUIDE.target = { x: og[2], y: og[3], kind: "struct", want: "구들 불 때", strict: true }; farmHow = "자기 전에 아궁이에 불을 때자"; } else getWood(`아궁이에 땔 장작 ${wood}개가 모자란다`); }
      else if (dist(h[2], h[3], S.pos.x, S.pos.y) < ((recipes[h[1]].home || {}).radius || 2) - 0.3) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: sleepWant(), strict: true }; farmHow = "방바닥이 따끈하다. 눈을 붙이자"; }
      else { GUIDE.target = { x: h[2], y: h[3], kind: "spot", strict: true }; farmHow = "구들방(집 안)으로 들어가자"; }
    }
  }
  if (S.pos && (cur.ch || 1) === 27) {   // 우물을 파다
    const wl = myStructs().find((st) => st[1] === "우물"), store = myStructs().find((st) => st[1] === "창고");
    const fetch = (it, n, why) => { if (store && (store[5] || {})[it] && !bagFull(me)) { GUIDE.fetch = [it, Math.min(store[5][it], n)]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = why; return true; } return false; };
    if (cur.id === "welldig" && canCraft("우물")) { const sp = wellSpot(); if (sp && placeBlocked("우물")) { GUIDE.target = sp; farmHow = `강에서 먼 집 곁으로 가서 파자 (${Math.round(dist(sp.x, sp.y, S.pos.x, S.pos.y))}m)`; } }
    else if (cur.id === "welldraw" && wl) {
      if (me.inv["토기"]) { GUIDE.target = { x: wl[2], y: wl[3], kind: "struct", want: "우물물 긷", strict: true }; farmHow = "빈 토기를 들고 우물에서 물을 긷자"; }
      else if (!fetch("토기", 1, "물 길을 빈 토기를 창고에서 꺼내자")) {
        if (me.inv["물 토기"]) { const jr = myStructs().find((st) => st[1] === "물독" && ((st[5] || {})["물"] || 0) < 180), fl = myStructs().find((st) => st[1] === "밭" && fieldWater(st[5] || {}) < 85);
          if (jr) { GUIDE.target = { x: jr[2], y: jr[3], kind: "struct", want: "물독에 물 붓" }; farmHow = "물 토기를 물독에 붓고 빈 토기로 우물에 가자"; }
          else if (fl) { GUIDE.target = { x: fl[2], y: fl[3], kind: "struct", want: "밭에 물 주" }; farmHow = "물 토기를 밭에 붓고 빈 토기로 우물에 가자"; }
          else { craftName = "토기"; farmHow = "빈 토기를 하나 더 빚자"; } }
        else { craftName = "토기"; farmHow = "물 길을 토기부터 빚자"; }
      }
    }
    else if (cur.id === "welldrink" && wl) { GUIDE.target = { x: wl[2], y: wl[3], kind: "struct", want: "우물물 마시기", strict: true }; farmHow = "두레박으로 우물물을 떠 마시자"; }
    else if (cur.id === "wellshare" && wl) farmHow = "이웃이 낮에 우물을 찾아온다. 그동안 다른 일을 하자";
  }
  if (S.pos && (cur.ch || 1) === 26) {   // 소금을 찾아서
    const salt = me.inv["소금"] || 0;
    if (cur.id === "saltgo") { const r = nearestRes("salt", 1, 1200); if (r) { GUIDE.target = r; farmHow = `하얀 소금밭 (${Math.round(dist(r.x, r.y, S.pos.x, S.pos.y))}m) · 소금 흙 ${me.inv["소금 흙"] || 0}/6`; } else farmHow = "소금밭이 보이지 않는다. 멀리 너른 땅을 찾아보자"; }
    else if (cur.id === "saltboil" && (me.inv["소금 흙"] || 0) < 3 && salt < 2) { craftName = null; const r = nearestRes("salt", 1, 1200); GUIDE.target = r; farmHow = "소금 흙이 모자란다. 소금밭에 다시 다녀오자"; }
    else if (cur.id === "saltmeat") {
      if (!salt) { GUIDE.done.delete("saltboil"); guideSave(); }
      else if ((me.inv["물고기"] || 0) >= 2) craftName = "자반";
      else if ((me.inv["생고기"] || 0) >= 2) craftName = "절인 고기";
      else { const st = myStructs().find((x) => x[1] === "창고" && ((x[5] || {})["생고기"] >= 2 || (x[5] || {})["물고기"] >= 2)); const it = st && ((st[5] || {})["물고기"] >= 2 ? "물고기" : "생고기");
        if (st && !bagFull(me)) { GUIDE.fetch = [it, 2]; GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "만들 재료" }; farmHow = `창고의 ${it}을(를) 꺼내 절이자`; }
        else { craftName = "절인 고기"; farmHow = "절일 고기를 구하자 (사냥하거나 물고기를 잡자)"; } }
    }
    else if (cur.id === "saltshare") {
      if (!salt) { const st = myStructs().find((x) => x[1] === "창고" && (x[5] || {})["소금"]); if (st) { GUIDE.fetch = ["소금", 1]; GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "만들 재료" }; farmHow = "나눌 소금을 창고에서 꺼내자"; } else if ((me.inv["소금 흙"] || 0) >= 3) { craftName = "소금"; farmHow = "나눌 소금을 졸이자"; } else { GUIDE.target = nearestRes("salt", 1, 1200); farmHow = "나눌 소금이 없다. 소금밭에 다녀오자"; } }
      else { const v = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
        if (v) { GUIDE.target = { x: v[1], y: v[2], kind: "person", pid: v[0], want: "소금 나눠" }; farmHow = `${v[5]}에게 소금 한 줌을 건네자`; }
        else { const vl = S.villages.find((x) => x[0] === me.village); GUIDE.target = vl ? { x: vl[2], y: vl[3], kind: "spot", strict: true } : null; farmHow = "이웃이 보이지 않는다. 마을로 가 보자"; } }
    }
  }
  if (S.pos && (cur.ch || 1) === 25) {   // 바위에 새긴 그림
    const cs = myStructs().find((st) => st[1] === "새김 바위");
    if (cur.id === "carvestone" && canCraft("새김 바위")) { const sp = carveSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.5 && placeBlocked("새김 바위")) { GUIDE.target = sp; farmHow = `바위 언덕으로 가서 다듬자 (${Math.round(dist(sp.x, sp.y, S.pos.x, S.pos.y))}m)`; } }
    else if (cur.id === "carve" && cs) {
      const carved = Object.keys(cs[5] || {}), can = (me.knows || []).filter((k) => recipes[k] && recipes[k].invent && !carved.includes(k));
      if (!me.inv["돌날"] && !me.inv["청동 검"]) { craftName = "돌날"; farmHow = "바위를 쪼을 돌날부터"; }
      else if (!can.length) { GUIDE.target = null; farmHow = "새길 발명이 없다. 꿈에서 새 발명을 떠올리자"; }
      else { GUIDE.target = { x: cs[2], y: cs[3], kind: "struct", want: `${can[0]} 새기기`, strict: true }; farmHow = `바위에 '${can[0]}' 만드는 법을 새기자 (${me.carvings || 0}/2)`; }
    }
    else if (cur.id === "rockread") { GUIDE.target = null; farmHow = "이웃이 바위 그림을 읽으러 오길 기다리자. 그동안 다른 일을 하자"; }
  }
  if (S.pos && (cur.ch || 1) === 24) {   // 봉화를 올리다
    const bc = myStructs().find((st) => st[1] === "봉화대"), wood = (S.balance || {})["beacon.wood"] ?? 4, dark = (S.snaps[S.snaps.length - 1] || {}).dark || 0;
    const spark = me.inv["라이터"] || me.inv["부싯돌"] || me.inv["횃불"], store = myStructs().find((st) => st[1] === "창고");
    const bLack = cur.id === "beaconbuild" && Object.entries(recipeNeed("봉화대")).find(([k, n]) => (me.inv[k] || 0) < n), bSt = bLack && myStructs().find((x) => x[1] === "창고" && (x[5] || {})[bLack[0]]);
    if (bSt && bagFull(me)) { GUIDE.target = unloadTarget(me); craftName = null; farmHow = josa(`가방이 꽉 찼다. 봉화대에 쓸 ${bLack[0]}을(를) 챙길 자리를 내자`); }
    else if (bSt) { GUIDE.fetch = [bLack[0], Math.min(bSt[5][bLack[0]], bLack[1] - (me.inv[bLack[0]] || 0))]; GUIDE.target = { x: bSt[2], y: bSt[3], kind: "struct", want: "만들 재료" }; craftName = null; farmHow = josa(`봉화대에 쓸 ${bLack[0]}을(를) 창고에서 챙기자 (바위 언덕은 창고에서 멀다)`); }   // 재미 시험: r34 열여섯째 돌이 창고에 있어 집 곁에선 '재료가 모였다'·바위 언덕(110m)에선 모자라 1초마다 오감
    else if (cur.id === "beaconbuild" && canCraft("봉화대")) { const sp = beaconSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.5 && placeBlocked("봉화대")) { GUIDE.target = sp; farmHow = `바위 언덕으로 가서 쌓자 (${Math.round(dist(sp.x, sp.y, S.pos.x, S.pos.y))}m)`; } }
    else if (cur.id === "beaconfuel") {
      if (!spark) { if (store && (store[5] || {})["부싯돌"]) { GUIDE.fetch = ["부싯돌", 1]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = "창고에서 불씨(부싯돌)를 챙기자"; } else { GUIDE.target = nearestRes("flint", 1, 300); farmHow = "불씨로 쓸 부싯돌을 줍자"; } }
      else if ((me.inv["장작"] || 0) < wood) {
        if (store && (store[5] || {})["장작"] && !bagFull(me)) { GUIDE.fetch = ["장작", Math.min(store[5]["장작"], wood - (me.inv["장작"] || 0))]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = "창고의 장작을 챙기자"; }
        else { const ns = nextStepFor("장작"); GUIDE.target = ns.target || null; craftName = ns.craft || null; farmHow = `봉화에 넣을 장작 ${me.inv["장작"] || 0}/${wood}`; }
      }
      else if (!me.inv["마른풀"]) { GUIDE.target = nearestRes("grass", 1, 200); farmHow = "불쏘시개로 쓸 마른풀 1"; }
    }
    else if ((cur.id === "beaconlight" || cur.id === "beaconcall") && bc) {
      const lit = ((bc[5] || {})["타는"] || 0) > 0, ready = (me.inv["장작"] || 0) >= wood && me.inv["마른풀"] && spark;
      if (lit) { GUIDE.target = dist(bc[2], bc[3], S.pos.x, S.pos.y) > 5 ? { x: bc[2] + 3, y: bc[3] + 2, kind: "spot", strict: true } : null; farmHow = `봉화가 오른다. 곁에서 이웃을 기다리자 (${Math.ceil(bc[5]["타는"])}초)`; }
      else if (dark > 0.3) { GUIDE.target = null; farmHow = "이웃은 밤엔 오지 않는다. 해가 뜨면 봉화를 올리자"; }
      else if (!ready) {   // 다시 올릴 땔감·불씨
        if ((me.inv["장작"] || 0) < wood) { const ns = nextStepFor("장작"); GUIDE.target = ns.target || null; craftName = ns.craft || null; farmHow = `봉화에 넣을 장작 ${me.inv["장작"] || 0}/${wood}`; }
        else if (!me.inv["마른풀"]) { GUIDE.target = nearestRes("grass", 1, 200); farmHow = "불쏘시개로 쓸 마른풀 1"; }
        else { GUIDE.target = nearestRes("flint", 1, 300); farmHow = "불씨로 쓸 부싯돌을 줍자"; }
      }
      else { GUIDE.target = { x: bc[2], y: bc[3], kind: "struct", want: "봉화 올리기", strict: true }; farmHow = "봉화대에 장작과 마른풀을 넣고 불을 올리자!"; }
    }
  }
  if (S.pos && (cur.ch || 1) === 23) {   // 장 담그는 날
    const h = homeStruct(), crock = myStructs().find((st) => st[1] === "장독"), store = myStructs().find((st) => st[1] === "창고");
    const fetch = (it, n, why) => { if (store && (store[5] || {})[it] && !bagFull(me)) { GUIDE.fetch = [it, Math.min(store[5][it], n)]; GUIDE.target = { x: store[2], y: store[3], kind: "struct", want: "만들 재료" }; farmHow = why; return true; } return false; };
    const rebrew = (why) => {   // 재미 시험: r34 열여섯째 된장을 다 써(먹어) 빈 장독 앞에 하루 서 있었다 → 장을 다시 담근다
      const fi = crock[5] || {}; craftName = null;
      if ((fi["익음"] || 0) > 0) { GUIDE.target = null; farmHow = `${why} 된장이 익는 중 · ${Math.floor(fi["익음"])}%. 그동안 다른 일을 하자`; }
      else if (me.inv["메주"] && me.inv["물 토기"]) { GUIDE.target = { x: crock[2], y: crock[3], kind: "struct", want: "장 담그기", strict: true }; farmHow = `${why} 된장이 떨어졌다. 장독에 메주를 넣고 물을 붓자`; }
      else if (me.inv["메주"]) { const src = waterSource(me); if (src) { GUIDE.target = src; farmHow = "메주에 부을 물을 토기에 길어 오자"; } else if (!fetch("토기", 1, "물 길을 토기를 창고에서 꺼내자")) { craftName = "토기"; farmHow = "물 길을 토기부터 빚자"; } }
      else if ((me.inv["콩"] || 0) >= 4) { craftName = "메주"; farmHow = `${why} 된장이 떨어졌다. 메주를 다시 쑤자`; }
      else if (!fetch("콩", 4 - (me.inv["콩"] || 0), "메주 쑬 콩을 창고에서 꺼내자")) { GUIDE.target = nearestRes("bush", 1, 300); farmHow = `${why} 된장이 떨어졌다. 메주 쑬 콩 (${me.inv["콩"] || 0}/4) · 덤불 열매를 따면 섞여 나온다`; }
    };
    if (cur.id === "jangbean") { const lack = 8 - (me.inv["콩"] || 0) - 4 * (me.inv["메주"] || 0); if (!fetch("콩", lack, "창고의 콩을 꺼내자")) { GUIDE.target = nearestRes("bush", 1, 300); farmHow = `덤불 열매를 따면 콩이 섞여 나온다 (콩 ${me.inv["콩"] || 0}/8)`; } }
    else if (cur.id === "meju" && (me.inv["콩"] || 0) < 4) { craftName = null; if (!fetch("콩", 4 - (me.inv["콩"] || 0), "메주 쑬 콩을 창고에서 꺼내자")) { GUIDE.target = nearestRes("bush", 1, 300); farmHow = `콩이 모자란다 (${me.inv["콩"] || 0}/4). 덤불 열매를 따자`; } }
    else if (cur.id === "crock" && canCraft("장독") && h && dist(h[2], h[3], S.pos.x, S.pos.y) > 10) { GUIDE.target = { x: h[2] + 5, y: h[3] - 4, kind: "spot", strict: true }; farmHow = "장독은 볕 드는 집 곁에 앉히자"; }
    else if (cur.id === "steep" && crock) {
      const fi = crock[5] || {};
      if ((fi["익음"] || 0) > 0 || fi["된장"]) { GUIDE.done.add("steep"); guideSave(); }
      else if (!me.inv["메주"]) { craftName = "메주"; farmHow = "담글 메주를 쑤자"; }
      else if (!me.inv["물 토기"]) { const src = waterSource(me); if (src) { GUIDE.target = src; farmHow = "메주에 부을 물을 토기에 길어 오자"; } else if (!fetch("토기", 1, "물 길을 토기를 창고에서 꺼내자")) { craftName = "토기"; farmHow = "물 길을 토기부터 빚자"; } }
      else { GUIDE.target = { x: crock[2], y: crock[3], kind: "struct", want: "장 담그기", strict: true }; farmHow = "장독에 메주를 넣고 물을 붓자"; }
    }
    else if (cur.id === "ripen" && crock) {
      const fi = crock[5] || {};
      if (fi["된장"]) { GUIDE.target = { x: crock[2], y: crock[3], kind: "struct", want: "된장", strict: true }; farmHow = "된장이 다 익었다! 퍼 담자"; }
      else if ((fi["익음"] || 0) > 0) { GUIDE.target = null; farmHow = `장이 익는 중 · ${Math.floor(fi["익음"])}%. 그동안 다른 일을 하자`; }
      else { GUIDE.done.delete("steep"); guideSave(); }
    }
    else if (cur.id === "soup" && !me.inv["된장"] && !me.inv["된장국"] && crock && !(store && (store[5] || {})["된장"])) { craftName = null; if ((crock[5] || {})["된장"]) { GUIDE.target = { x: crock[2], y: crock[3], kind: "struct", want: "된장", strict: true }; farmHow = "된장국에 넣을 된장을 장독에서 푸자"; } else rebrew("된장국에 넣을"); }
    else if (cur.id === "soup" && !me.inv["조"] && !me.inv["된장국"]) { craftName = null; if (!fetch("조", 1, "된장국에 넣을 조를 창고에서 꺼내자")) { const f = myStructs().find((st) => st[1] === "밭" && fieldCrop(st[5] || {})); GUIDE.target = f ? { x: f[2], y: f[3], kind: "struct" } : null; farmHow = "된장국에 넣을 조가 없다. 밭에서 거두자";
      const ef = !f && myStructs().find((st) => st[1] === "밭" && !fieldCrop(st[5] || {}));   // 재미 시험: r34 열여섯째 밭이 다 비어 대상 없이 "밭에서 거두자"로 서 있다 자동 걸음으로 160m 헤매며 체력 54 → 빈 밭에 씨앗부터
      if (ef && S.wx && S.wx.season === "겨울") farmHow = "된장국에 넣을 조가 없다. 봄에 밭에 씨앗을 뿌리자. 그동안 다른 일을 하자";
      else if (ef && me.inv["씨앗"]) { GUIDE.target = { x: ef[2], y: ef[3], kind: "struct", want: "씨" }; farmHow = "된장국에 넣을 조가 없다. 빈 밭에 씨앗부터 뿌리자"; }
      else if (ef) { craftName = canCraft("씨앗") ? "씨앗" : null; if (!craftName) { const ns = nextStepFor("마른풀") || {}; GUIDE.target = ns.target || null; } farmHow = "된장국에 넣을 조가 없다. 빈 밭에 뿌릴 씨앗부터 (마른풀 둘)"; }
      else if (f) { const fc = farmCare(f, me); if (!((f[5] || {})["자람"] >= 100)) { GUIDE.target = fc.target; farmHow = "된장국에 넣을 조가 자라는 중 · " + fc.how; } } } }
    else if (cur.id === "jangshare") {
      if (!me.inv["된장"]) { if (!fetch("된장", 1, "나눌 된장을 창고에서 꺼내자") && crock) { if ((crock[5] || {})["된장"]) { GUIDE.target = { x: crock[2], y: crock[3], kind: "struct", want: "된장", strict: true }; farmHow = "나눌 된장을 장독에서 푸자"; } else rebrew("나눌"); } }
      else { const v = curPeople().filter((q) => q[0] !== me.id && !(q[4] & 2)).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0];
        if (v) { GUIDE.target = { x: v[1], y: v[2], kind: "person", pid: v[0], want: "된장 나눠" }; farmHow = `${v[5]}에게 된장을 건네자`; }
        else { const vl = S.villages.find((x) => x[0] === me.village); GUIDE.target = vl ? { x: vl[2], y: vl[3], kind: "spot", strict: true } : null; farmHow = "이웃이 보이지 않는다. 마을로 가 보자"; } }
    }
  }
  if (S.pos && (cur.ch || 1) === 22) {   // 청동을 부어
    const bronze = () => { const ns = nextStepFor("청동"); GUIDE.target = ns.target || null; craftName = ns.craft || null; farmHow = ns.wait ? "가마가 달아올랐다. 다 될 때까지 곁에서 기다리자 (따뜻하다)" : !me.inv["거푸집"] ? "청동을 부을 거푸집부터" : (me.inv["구리"] || 0) < ((S.balance || {})["bronze.copper"] ?? 1) ? "청동에 넣을 구리부터 녹이자" : (me.inv["주석돌"] || 0) < ((S.balance || {})["bronze.tin"] ?? 1) ? "강 건너편에서 주석돌을 캐 오자" : "가마에 구리와 주석돌을 넣고 청동을 붓자"; };
    if (cur.id === "tin") { const r = nearestRes("tin", 1, 1500); if (r) { GUIDE.target = r; farmHow = `강 건너편 둔덕의 희끗한 주석돌 (${Math.round(dist(r.x, r.y, S.pos.x, S.pos.y))}m)${S.structs.some((st) => st[1] === "다리") ? " · 다리로 건너자" : ""}`; } else farmHow = "주석돌이 보이지 않는다. 강을 건너 둔덕을 찾아보자"; }
    else if (cur.id === "cast") bronze();
    else if ((cur.id === "sword" || cur.id === "mirror") && !me.inv["청동"]) bronze();
    else if (cur.id === "shine") {
      const dark = (S.snaps[S.snaps.length - 1] || {}).dark || 0, rainy = S.wx && ["rain", "storm", "snow"].includes(S.wx.w);
      const range = (S.balance || {})["mirror.range"] ?? 30, ppl = curPeople().filter((q) => q[0] !== me.id);
      const seen = ppl.some((q) => dist(q[1], q[2], S.pos.x, S.pos.y) < range - 4);
      if (dark > 0.25 || rainy) { GUIDE.target = null; farmHow = rainy ? "구름이 걷히면 거울을 비추자" : "해가 뜨면 거울을 비추자"; }
      else if (seen) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "청동 거울 비추기", strict: true }; farmHow = "이웃이 보는 앞에서 거울을 해에 비추자!"; }
      else { const v = ppl.sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0]; GUIDE.target = v ? { x: v[1], y: v[2], kind: "spot", strict: true } : null; farmHow = v ? "이웃이 있는 곳으로 가서 거울을 비추자" : "이웃이 보이지 않는다. 마을로 가 보자"; if (!v) { const vl = S.villages.find((x) => x[0] === me.village); if (vl) GUIDE.target = { x: vl[2], y: vl[3], kind: "spot", strict: true }; } }
    }
    if (GUIDE.target) GUIDE.target = viaBridge(GUIDE.target);
  }
  if (S.pos && (cur.ch || 1) === 21) {   // 강을 건너는 다리
    const br = S.structs.find((st) => st[1] === "다리" && st[4] === me.id) || S.structs.filter((st) => st[1] === "다리").sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0];
    if (cur.id === "lashing" && !canCraft("밧줄") && (me.inv["실"] || 0) < 3) { craftName = null; const p = threadPlan(me, 3); GUIDE.target = p.target; farmHow = `밧줄을 꼴 실 · ${p.how}`; if (p.craft) craftName = p.craft; }
    else if (cur.id === "bridgebuild" && canCraft("다리")) { if (S.wx && S.wx.flood > 0.5) { craftName = null; GUIDE.target = null; farmHow = "강물이 불었다. 물이 빠지면 다리를 놓고 그동안 다른 일을 하자"; } else { const sp = bridgeSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.2) { GUIDE.target = sp; farmHow = "강폭이 좁은 물가에서 다리를 놓자"; } } }
    else if (cur.id === "cross" && br) {   // 다리 건너편 둑까지 갔다가 돌아오기
      GUIDE.target = bridgeCrossTarget(br);   // 다리 머리로 가서 다리를 따라 (강물로 걸어 들어가지 않게)
      farmHow = `다리로 강 건너편까지 (건넌 번 ${me.crossings || 0}/2)`;
    }
  }
  if (S.pos && (cur.ch || 1) === 20) {   // 물레방아
    const mill = S.structs.find((st) => st[1] === "물레방아" && st[4] === me.id);
    const flourPlan = (want) => {   // 가루가 want 되가 될 때까지: 퍼 담기 → 찧는 중 기다리기 → 곡식 붓기 → 창고에서 곡식 꺼내기
      craftName = null;
      if (!mill) { GUIDE.done.delete("millbuild"); guideSave(); return; }
      const fi = mill[5] || {}, g = ["쌀", "조"].find((k) => me.inv[k]);
      if (fi["가루"]) { GUIDE.target = { x: mill[2], y: mill[3], kind: "struct", want: "가루", strict: true }; farmHow = `물레방아가 다 찧었다. 가루를 퍼 담자 (가루 ${me.inv["가루"] || 0}/${want})`; }
      else if ((fi["곡식"] || 0) > 0) { GUIDE.target = dist(mill[2], mill[3], S.pos.x, S.pos.y) > 6 ? { x: mill[2], y: mill[3], kind: "struct", strict: true } : null; farmHow = S.wx && S.wx.season === "겨울" ? "강이 얼어 물레방아가 멈췄다. 봄을 기다리자" : `쿵덕쿵덕 찧는 중 (곡식 ${fi["곡식"]}되). 곁에서 기다리자`; }
      else if (g) { GUIDE.target = { x: mill[2], y: mill[3], kind: "struct", want: "찧기", strict: true }; farmHow = `물레방아에 ${g}을(를) 붓자`; }
      else { const st = myStructs().find((x) => x[1] === "창고" && ((x[5] || {})["조"] || (x[5] || {})["쌀"])); if (st) { const it = (st[5] || {})["쌀"] ? "쌀" : "조"; GUIDE.fetch = [it, Math.min(st[5][it], 4)]; GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "만들 재료" }; farmHow = `창고에서 찧을 ${it}을(를) 꺼내자`; } else { const gp = grainPlan(me, "찧을"); GUIDE.target = gp.target || null; if (gp.craft) craftName = gp.craft; farmHow = gp.how; } }
    };
    if (cur.id === "millbuild" && !me.inv["밧줄"] && (me.inv["실"] || 0) < 3) { craftName = null; const p = threadPlan(me, 3); GUIDE.target = p.target; farmHow = `물레방아 밧줄을 꼴 실 · ${p.how}`; if (p.craft) craftName = p.craft; }
    else if (cur.id === "millbuild" && canCraft("물레방아")) { if (S.wx && S.wx.season === "겨울") { craftName = null; farmHow = "강이 얼었다. 물레방아는 봄에 세우자"; } else { const sp = millSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.2) { GUIDE.target = sp; farmHow = "물레방아는 강물 가장자리에 세운다. 물가로 가자"; } } }
    else if (cur.id === "grind") flourPlan(4);
    else if (cur.id === "tteok" && (me.inv["가루"] || 0) < 3) flourPlan(3);
    else if (cur.id === "tteokshare") {
      if (!me.inv["떡"]) { if ((me.inv["가루"] || 0) >= 3) craftName = "떡"; else flourPlan(3); }
      else {
        let who = null, bd = 300; for (const q of curPeople()) { if (q[0] === me.id || (q[4] & 2)) continue; const d = dist(q[1], q[2], S.pos.x, S.pos.y); if (d < bd) { bd = d; who = q; } }
        if (who) { GUIDE.target = { x: who[1], y: who[2], kind: "person", pid: who[0], want: "떡 나눠" }; farmHow = josa(`${who[5]}에게 떡을 나누자`); }
        else { const f = nearFire(400, true); GUIDE.target = f ? { x: f[1], y: f[2], kind: "fire" } : null; farmHow = "곁에 사람이 없다. 불가에서 이웃을 기다리자"; }
      }
    }
  }
  if (S.pos && (cur.ch || 1) === 19) {   // 약초와 아픔
    const herbs = (n) => { craftName = null; const r = nearestRes("herb", 1, 600); if (r) { GUIDE.target = r; farmHow = `큰 나무 그늘의 약초 (${Math.round(dist(r.x, r.y, S.pos.x, S.pos.y))}m) · ${me.inv["약초"] || 0}/${n}`; } else farmHow = "약초가 보이지 않는다. 큰 나무 밑에 다시 돋을 때까지 그동안 다른 일을 하자"; };
    if (cur.id === "herb") herbs(4);
    else if ((cur.id === "brew" || cur.id === "medkit" || (cur.id === "tend" && !me.inv["약탕"])) && (me.inv["약초"] || 0) < 2) herbs(2);
    else if (cur.id === "tend" && !me.inv["약탕"]) { craftName = "약탕"; farmHow = "건넬 약탕을 달이자"; }
    else if (cur.id === "medkit") { craftName = "약탕"; }
    else if (cur.id === "tend") {
      let who = null, bd = 400; for (const q of curPeople()) { if (q[0] === me.id || !(q[4] & 128) || (q[4] & 2)) continue; const d = dist(q[1], q[2], S.pos.x, S.pos.y); if (d < bd) { bd = d; who = q; } }
      if (who) { GUIDE.target = { x: who[1], y: who[2], kind: "person", pid: who[0], want: "약탕 건네기" }; farmHow = josa(`${who[5]}이(가) 앓고 있다. 약탕을 건네자`); }
      else { const f = nearFire(400, true); GUIDE.target = f && dist(f[1], f[2], S.pos.x, S.pos.y) > 6 ? { x: f[1], y: f[2], kind: "fire" } : null; farmHow = "지금은 앓는 이웃이 없다. 하던 일을 하며 불가에 모이는 이웃을 살피자"; }
    }
  }
  if (S.pos && (cur.ch || 1) === 18) {   // 베틀과 삼베
    const lm = myStructs().find((st) => st[1] === "베틀"), tn = (S.balance || {})["loom.threads"] ?? 2;
    const cloth = (want) => {   // 삼베가 want 필이 될 때까지: 끊어 내기 → 짜는 중 기다리기 → 실 걸기 → 실 잣기
      if (!lm) { GUIDE.done.delete("loom"); guideSave(); return; }
      const fi = lm[5] || {};
      craftName = null;
      if (fi["삼베"]) { GUIDE.target = { x: lm[2], y: lm[3], kind: "struct", want: "삼베", strict: true }; farmHow = "베틀에 삼베가 다 짜였다. 끊어 내자"; }
      else if ((fi["짜는"] || 0) > 0) { GUIDE.target = dist(lm[2], lm[3], S.pos.x, S.pos.y) > 6 ? { x: lm[2], y: lm[3], kind: "struct", strict: true } : null; farmHow = `베를 짜는 중 (${Math.ceil(fi["짜는"])}초). 곁에서 기다리자`; }
      else if ((me.inv["실"] || 0) >= tn) { GUIDE.target = { x: lm[2], y: lm[3], kind: "struct", want: "실 걸기", strict: true }; farmHow = `베틀에 실 ${tn}타래를 걸자 (삼베 ${me.inv["삼베"] || 0}/${want})`; }
      else { const p = threadPlan(me, tn); GUIDE.target = p.target; if (p.craft) craftName = p.craft; farmHow = `삼베를 짤 실 · ${p.how}`; }
    };
    if (cur.id === "loom" && !knowsRecipe("베틀")) { const p = threadPlan(me, 1); GUIDE.target = p.target; craftName = p.craft || null; farmHow = `베틀은 실을 손에 쥐어 봐야 떠오른다 · ${p.how}`; }   // 재미 시험: r34 열여섯째 실을 밧줄에 다 써서 베틀(after 실)을 몰라, 재료가 모였다며 만들기 창에 없는 베틀을 하루 가까이 눌렀다
    else if (cur.id === "loom" && canCraft("베틀")) { const h = homeStruct(); if (h && dist(h[2], h[3], S.pos.x, S.pos.y) > 10) { GUIDE.target = tightSpot(h[2], h[3], 9.5) || { x: h[2] - 5, y: h[3] - 4, kind: "spot", strict: true }; craftName = null; farmHow = "베틀은 집 곁에 세우자"; } }
    else if (cur.id === "weave") cloth(2);
    else if (cur.id === "sack" && !me.inv["삼베"]) cloth(1);
    else if (cur.id === "shirt" && (me.inv["삼베"] || 0) < 2) cloth(2);
    else if (cur.id === "clothgift") {
      if ((me.inv["삼베옷"] || 0) < 2) {   // 내 옷은 두고, 한 벌 더 지어 건넨다
        if ((me.inv["삼베"] || 0) >= 2) { craftName = "삼베옷"; farmHow = "이웃에게 줄 삼베옷을 한 벌 짓자"; } else cloth(2);
      } else {
        let who = null, bd = 300; for (const q of curPeople()) { if (q[0] === me.id || (q[4] & 2)) continue; const d = dist(q[1], q[2], S.pos.x, S.pos.y); if (d < bd) { bd = d; who = q; } }
        if (who) { GUIDE.target = { x: who[1], y: who[2], kind: "person", pid: who[0], want: "삼베옷 지어" }; farmHow = josa(`${who[5]}에게 삼베옷을 건네자`); }
        else { const f = nearFire(400, true); GUIDE.target = f ? { x: f[1], y: f[2], kind: "fire" } : null; farmHow = "곁에 사람이 없다. 불가에서 이웃을 기다리자"; }
      }
    }
  }
  if (S.pos && (cur.ch || 1) === 15) {   // 삼실과 그물
    const sw = myStructs().find((st) => st[1] === "물레"), need = (S.balance || {})["spin.stalks"] ?? 3;
    const hemp = (n) => { const p = hempPlan(me, n); GUIDE.target = p.target; farmHow = p.how; };
    const thread = () => { if (!sw) { GUIDE.done.delete("wheel"); guideSave(); return; } const p = threadPlan(me, 4); GUIDE.target = p.target; farmHow = p.how; };
    if (cur.id === "hemp") hemp(6);
    else if (cur.id === "wheel" && canCraft("물레")) { const h = homeStruct(); if (h && dist(h[2], h[3], S.pos.x, S.pos.y) > 10) { GUIDE.target = { x: h[2] + 5, y: h[3] - 4, kind: "spot", strict: true }; farmHow = "물레는 집 곁에 세우자"; } }
    else if (cur.id === "spin") { craftName = null; thread(); }
    else if (cur.id === "net" && (me.inv["실"] || 0) < 4) { craftName = null; thread(); }
    else if (cur.id === "net" && canCraft("그물")) {
      if (S.wx && S.wx.season === "겨울") { craftName = null; farmHow = "강이 얼었다. 그물은 봄에 치자"; }
      else { const sp = netSpot(); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.2) { GUIDE.target = sp; farmHow = "그물은 강물 가장자리에 친다. 물가로 가자"; } }
    }
    else if (cur.id === "haul") {
      const nets = myStructs().filter((st) => st[1] === "그물"), full = nets.filter((st) => ((st[5] || {})["물고기"] || 0) > 0).sort((a, b) => ((b[5] || {})["물고기"] || 0) - ((a[5] || {})["물고기"] || 0))[0];
      if (!nets.length) { GUIDE.done.delete("net"); guideSave(); }
      else if (full && (((full[5] || {})["물고기"] || 0) >= 2 || (me.netFish || 0) + ((full[5] || {})["물고기"] || 0) >= 4)) { GUIDE.target = { x: full[2], y: full[3], kind: "struct", want: "건지기", strict: true }; farmHow = `그물에 물고기 ${(full[5] || {})["물고기"]}마리! 건지자 (${me.netFish || 0}/4)`; }
      else { GUIDE.target = null; farmHow = `그물에 물고기가 걸리길 기다리자. 그동안 다른 일을 하자 (건진 물고기 ${me.netFish || 0}/4)`; }
    }
  }
  if (S.pos && (cur.ch || 1) === 14) {   // 구리를 녹이다
    const h = homeStruct(), fire = h ? S.fires.find((f) => dist(f[1], f[2], h[2], h[3]) < 15) : nearFire(60, false);
    const copper = (need) => { const ns = nextStepFor("구리"); GUIDE.target = ns.target || null; if (ns.craft) craftName = ns.craft; farmHow = ns.wait ? "가마가 달아올랐다. 구리가 녹아 나올 때까지 곁에서 기다리자 (따뜻하다)" : `구리 ${need}덩이가 있어야 한다. 가마에서 녹이자`; };
    if (cur.id === "ore") { if ((me.inv["구리돌"] || 0) < 2) { const r = nearestRes("copper", 1, 900); if (r) { GUIDE.target = r; farmHow = `푸른 줄무늬 구리돌 (${Math.round(dist(r.x, r.y, S.pos.x, S.pos.y))}m)`; } else farmHow = "구리돌이 보이지 않는다. 바위 지대(회색 땅)를 찾아보자"; } }
    else if (cur.id === "kiln" && canCraft("가마") && h && dist(h[2], h[3], S.pos.x, S.pos.y) > 10) { GUIDE.target = { x: h[2] - 5, y: h[3] + 4, kind: "spot", strict: true }; farmHow = "가마는 집 곁에 쌓자"; }
    else if (cur.id === "smelt") copper(1);
    else if (cur.id === "axe" && !me.inv["구리"]) { craftName = null; copper(1); }
    else if (cur.id === "bell" && (me.inv["구리"] || 0) < 2) { craftName = null; copper(2); }
    else if (cur.id === "bell" && canCraft("마을 종") && bellSpot() && dist(bellSpot().x, bellSpot().y, S.pos.x, S.pos.y) > 1.5) { GUIDE.target = bellSpot(); farmHow = "종은 불가 곁에 달자 (밤에 불빛 안에서 칠 수 있게)"; }
    else if (cur.id === "ring") {
      const b = S.structs.find((st) => st[1] === "마을 종" && st[4] === me.id);
      const bLit = b && S.fires.some((f) => f[4] && f[3] > 0 && dist(f[1], f[2], b[2], b[3]) < (f[6] || 8) - 2.5);   // 종이 불빛 안인가 (밤엔 불빛 밖으로 못 나간다)
      const bFire = b && S.fires.find((f) => dist(f[1], f[2], b[2], b[3]) < 7);
      if (!b) { GUIDE.done.delete("bell"); guideSave(); }
      else if (!bLit && (m.dark || 0) <= 0.45) {   // 낮이면 언제든 종 곁 불부터 (run34: 해 질 녘에야 나서면 땔감 구하다 밤이 왔다)
        const sp = !bFire && bellFireSpot(b), nf = !bFire && !sp && S.fires.filter((f) => dist(f[1], f[2], b[2], b[3]) < 11).sort((x, y) => dist(x[1], x[2], b[2], b[3]) - dist(y[1], y[2], b[2], b[3]))[0];   // 새 불 자리가 없으면(곁 불 8m 안) 그 곁 불을 지피자
        if (bFire || nf) { GUIDE.target = fireTarget(bFire || nf, me); farmHow = bFire ? "종 곁 불이 꺼져 있다. 밤에 불빛 안에서 종을 치게 불을 지피자" : "종 곁 불을 넉넉히 지피자. 땔감이 많으면 불빛이 넓어져 종까지 닿는다"; }
        else if (sp) { craftName = "모닥불 자리"; if (canCraft("모닥불 자리") && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.5) GUIDE.target = sp; farmHow = "종이 불빛 밖이다. 종 곁에 모닥불을 피우자 (밤에 불빛 안에서 칠 수 있게)"; }
      }
      else if (!bLit && (m.dark || 0) > 0.45) { farmHow = "종이 불빛 밖이라 밤엔 못 간다. 내일 해 지기 전에 종 곁에 불을 피우자"; if (S.pos && me.safe) GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: sleepWant(), strict: true }; }
      else if (!bLit) farmHow = "해 지기 전에 종 곁에 불을 피워 두자 (밤에 불빛 안에서 종을 치게)";
      else if ((m.dark || 0) <= 0.45 && ((m.dark || 0) > 0.05 || (m.dusk != null && m.dusk < 500)) && (() => { const lf = S.fires.find((f) => f[4] && f[3] > 0 && dist(f[1], f[2], b[2], b[3]) < (f[6] || 8) - 2.5); return lf && lf[3] + pileCount(lf) * 60 < 600; })()) {   // 종 곁 불이 밤새 버티게 땔감부터 (새로 피운 불은 금방 꺼진다)
        const lf = S.fires.find((f) => f[4] && f[3] > 0 && dist(f[1], f[2], b[2], b[3]) < (f[6] || 8) - 2.5);
        if (me.inv["장작"] || me.inv["나뭇가지"]) GUIDE.target = { x: lf[1], y: lf[2], kind: "fire", want: "넣기" };
        else GUIDE.target = fireTarget([lf[0], lf[1], lf[2], 0, true, lf[5]], me);
        farmHow = "종 곁 불이 밤새 타도록 땔감을 넉넉히 넣어 두자";
      }
      else if ((m.dark || 0) > 0.45) { GUIDE.target = { x: b[2], y: b[3], kind: "struct", want: "종 치기", strict: true }; farmHow = (S.tigers || []).some((t) => t[4] !== "trapped" && dist(t[1], t[2], b[2], b[3]) < 90) ? "호랑이가 가까이 왔다! 종을 치자" : "밤이다. 종을 쳐서 마을을 깨우고 호랑이를 쫓자"; }
      else farmHow = "밤이 되면 종 곁에서 마을을 지키자";
    }
  }
  if (S.pos && (cur.ch || 1) === 13) {   // 호랑이 덫
    const tr = myTrap(), tg = trappedTiger(), armed = me.inv["돌창"] || (me.inv["활"] && me.inv["화살"]);
    if (cur.id === "tale") {
      const hideSt = !me.inv["호랑이 가죽"] && myStructs().find((st) => st[1] === "창고" && (st[5] || {})["호랑이 가죽"]);
      const hideG = !me.inv["호랑이 가죽"] && !hideSt && groundItem("호랑이 가죽", 300);
      if (hideSt) { GUIDE.fetch = ["호랑이 가죽", 1]; GUIDE.target = { x: hideSt[2], y: hideSt[3], kind: "struct", want: "만들 재료" }; farmHow = "창고에 둔 호랑이 가죽을 챙기자"; }
      else if (hideG) { GUIDE.target = hideG; farmHow = "내려놓은 호랑이 가죽을 다시 줍자"; }
      else if (!me.inv["호랑이 가죽"] && !(me.tigerKills > 0)) farmHow = "호랑이 가죽을 잃었다. 이야기할 거리가 없다... 다음 덫을 놓자";   // 재미 시험 120: 잡은 사람은 가죽 없이도 이야기한다
      else if ((m.dark || 0) <= 0.45) {   // 해 질 녘엔 미리 사람들이 모이는 불가로 (밤에 불빛 밖을 걷지 않게)
        const f = (m.dark || 0) > 0.15 && nearFire(150, true); if (f && dist(f[1], f[2], S.pos.x, S.pos.y) > 5) GUIDE.target = { x: f[1], y: f[2], kind: "fire", strict: true };
        farmHow = "밤이 되면 사람들이 모인 불가에서 호랑이 이야기를 하자" + (f ? ". 해가 지기 전에 불가로" : "");
        if ((m.dark || 0) <= 0.15) GUIDE.defer.add("tale");   // 재미 시험 29: 한낮 내내 할 일 없이 별명 청하기·창고 뼈 꺼내기 → 저녁까지 다음 일 먼저
      }
      else {   // 사람이 모인 불가로 (내 불가에 아무도 없으면 이웃 불가로)
        let f = null, bd = 250; for (const x of S.fires) { if (!x[4] || !(x[3] > 0)) continue; const d = dist(x[1], x[2], S.pos.x, S.pos.y); if (d < bd && curPeople().some((q) => q[0] !== me.id && dist(q[1], q[2], x[1], x[2]) < 7)) { bd = d; f = x; } }
        if (f) { GUIDE.target = dist(f[1], f[2], S.pos.x, S.pos.y) > 4 ? { x: f[1], y: f[2], kind: "fire", strict: true } : { x: S.pos.x, y: S.pos.y, kind: "spot", want: "이야기", strict: true }; farmHow = "불가에 모인 사람들에게 호랑이 잡은 이야기를 들려주자"; }   // 불 곁이면 바로 이야기 (불 단추를 누르지 않게)
        else farmHow = "불가에 들어 줄 사람이 없다. 이웃이 모인 불가가 보이면 그리로, 아니면 내일 밤에";
      }
    } else if (cur.id !== "trappit") {
      const freeT = tg && (m.night || (m.dark || 0) > 0.45) && !((me.torch || 0) > 0) && (S.tigers || []).find((t) => t[4] !== "trapped" && t[4] !== "flee" && (dist(t[1], t[2], tg[1], tg[2]) < 70 || dist(t[1], t[2], S.pos.x, S.pos.y) < 70));   // 재미 시험 68: r34 93일째 밤 함정 호랑이를 찌르러 지붕 밖으로 나서자 맴돌던 다른 호랑이가 덮쳐 죽음 → 밤에 다른 호랑이가 곁에 있으면 (횃불 없이는) 안에서 기다린다
      if (freeT && armed) {   // 재미 시험 119: r34 209일째 함정 호랑이 10m 앞에서 돌아서 잠들어 13초 만에 함정을 부수고 달아남 → 횃불을 붙여 들고 나가자
        const nt = nightTorch(me); if (nt) return nt;
        const lf = nearFire(12, true);
        if (lf && me.inv["횃불"]) { setCraftHint(null); GUIDE.target = { x: lf[1], y: lf[2], kind: "spot", want: "횃불에 불 옮기기", strict: true }; return `<div class="gt" title="구덩이에 호랑이가 빠졌다! 다른 호랑이가 맴도니 곁 불에서 횃불에 불을 옮겨 들고 나가자 (호랑이는 횃불을 꺼린다)">${iconImg("횃불", "gic")}</div>`; }
        if (lf && !me.inv["횃불"] && canCraft("횃불")) { GUIDE.craft = "횃불"; setCraftHint("횃불"); return `<div class="gt" title="구덩이에 호랑이가 빠졌다! 다른 호랑이가 맴도니 횃불부터 만들어 불을 붙여 들고 나가자">${iconImg("횃불", "gic")}</div>`; }
      }
      if (freeT && armed) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true }; farmHow = "구덩이에 호랑이가 빠졌지만 다른 호랑이가 어둠 속을 맴돈다. 지금 나서지 말고 안에서 기다리자"; }
      else if (tg && armed) { GUIDE.target = { x: tg[1], y: tg[2], kind: "tiger", tid: tg[0] }; farmHow = me.inv["돌창"] ? "구덩이에 호랑이가 빠졌다! 앞발이 안 닿게 창 끝 거리에서 찌르자" : "구덩이에 호랑이가 빠졌다! 멀찍이서 활을 쏘자"; }
      else if (tg) { craftName = "돌창"; farmHow = "구덩이에 호랑이가 빠졌는데 맨손이다! 돌창부터"; }
      else if (!tr) {   // 재미 시험 27: 집 곁 장작더미 가지로 '재료가 모였다' → 집 곁에서 파려다 '불에서 멀리'에 막혀 몇 시간 오락가락. 함정 자리엔 장작더미가 없으니 가방에 챙겨 간다
        const sp = trapSpot(), lack = Object.entries(recipeNeed("함정")).find(([k, n]) => (me.inv[k] || 0) < n);
        if (lack && sp) { GUIDE.target = nearestRes(lack[0] === "마른풀" ? "grass" : "tree", 1, 200); farmHow = `함정이 부서졌다. 함정 자리엔 장작더미가 없으니 ${lack[0]}을(를) 가방에 챙기자`; }
        else { craftName = "함정"; if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.5) GUIDE.target = sp; farmHow = "함정이 부서졌다. 다시 파자"; }
      }
      else if (!((tr[5] || {})["미끼"])) {
        if (me.inv["생고기"]) { GUIDE.target = { x: tr[2], y: tr[3], kind: "struct", want: "미끼" }; farmHow = "함정에 생고기를 미끼로 얹자"; }
        else { const ns = nextStepFor("생고기"); GUIDE.target = ns.target || null; if (ns.craft) craftName = ns.craft; farmHow = "미끼로 쓸 생고기가 없다. 짐승을 잡자"; }
      }
      else if (!armed) { craftName = "돌창"; farmHow = "호랑이가 빠지면 찌를 돌창을 만들어 두자"; }
      else farmHow = (m.dark || 0) > 0.45 ? "미끼를 놓았다. 불가에서 기다리자. 구덩이에 빠지면 울부짖는 소리가 난다" : "미끼를 놓았다. 밤이 오면 호랑이가 냄새를 맡는다. 낮엔 하던 일을 하자";
      if ((m.dark || 0) <= 0.45 && tr && (tr[5] || {})["미끼"] && armed && !tg) { GUIDE.defer.add(cur.id); for (const id of ["caught", "slay", "tale"]) GUIDE.defer.add(id); }   // 재미 시험 26: 낮에 미끼 얹고 할 일 없이 '야호'·창고 들락날락 → 밤까지 다음 일 먼저
    } else if (canCraft("함정")) {
      const sp = trapSpot(), lack = Object.entries(recipeNeed("함정")).find(([k, n]) => (me.inv[k] || 0) < n);
      if (lack && sp) { GUIDE.target = nearestRes(lack[0] === "마른풀" ? "grass" : "tree", 1, 200); craftName = null; farmHow = `함정 자리엔 장작더미가 없다. ${lack[0]}을(를) 가방에 챙겨 가자`; }
      else if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.5) { GUIDE.target = sp; farmHow = "불에서 멀리, 호랑이 굴 쪽 길목으로 가서 함정을 파자"; }
    }
  }
  if (S.pos && (cur.ch || 1) === 11) {   // 곁을 지키는 개
    const dog = myDog(), food = DOG_FOODS.find((it) => me.inv[it]);
    const getFood = (pre) => { const ns = nextStepFor("뼈"); GUIDE.target = ns.target || null; if (ns.craft) craftName = ns.craft; farmHow = pre + "뼈나 고기가 없다. 짐승을 잡자"; };
    if (cur.id === "pup" || cur.id === "tame") {
      let pup = null, bd = 400; for (const d of S.dogs || []) { if (d[4]) continue; const dd = dist(d[1], d[2], S.pos.x, S.pos.y) - d[5] * 2; if (dd < bd) { bd = dd; pup = d; } }   // 믿음이 쌓인 강아지부터
      if (!food) getFood("");
      else if (pup && (pup[6] & 8)) { GUIDE.target = dist(pup[1], pup[2], S.pos.x, S.pos.y) > 6 ? { x: pup[1], y: pup[2], kind: "dog", did: pup[0], strict: true } : null; farmHow = `강아지가 배불러 한다 (믿음 ${pup[5]}%). 곁에서 조금 기다렸다 다시 주자`; }
      else if (pup) { GUIDE.target = { x: pup[1], y: pup[2], kind: "dog", did: pup[0], want: "강아지에게" }; farmHow = cur.id === "pup" ? "강아지다! 천천히 다가가 먹이를 건네자" : josa(`${food}을(를) 들고 천천히 다가가 건네자 (믿음 ${pup[5]}%)`); }
      else if (S.dogTrail) { GUIDE.target = { x: S.dogTrail[0], y: S.dogTrail[1], kind: "spot" }; farmHow = "숲 쪽에서 강아지 낑낑대는 소리가 난다. 가 보자"; }
      else {   // 재미 시험: 대상 없이 "숲 가장자리를 걸어 보자"만 띄워 집 앞에서 열매 따기 113번 → 집 둘레 숲 쪽을 돌아본다
        const h = homeStruct(), cx = h ? h[2] : S.pos.x, cy = h ? h[3] : S.pos.y, wd = GUIDE.dogWander;
        if (!wd || Date.now() > wd.until || dist(wd.x, wd.y, S.pos.x, S.pos.y) < 4) { const a = Math.random() * TAU, r = 60 + Math.random() * 60, x = cx + Math.cos(a) * r, y = cy + Math.sin(a) * r, c = cellAt(x, y); GUIDE.dogWander = c === TERRAIN.w || c === TERRAIN.c || (x > riverX(y)) !== (cx > riverX(cy)) ? null : { x, y, until: Date.now() + 45000 }; }
        GUIDE.target = GUIDE.dogWander ? { x: GUIDE.dogWander.x, y: GUIDE.dogWander.y, kind: "spot" } : null; farmHow = "강아지가 보이지 않는다. 숲 가장자리를 걸어 보자";
      }
    } else if (cur.id === "dfeed") {
      if (!dog) { GUIDE.done.delete("tame"); guideSave(); }
      else if (!food) getFood("개 밥 · ");
      else if (dog[6] & 8) { GUIDE.target = null; farmHow = josa(`${dog[7] || "개"}이(가) 아직 배부르다. 배고파지면 밥을 주고, 그동안 다른 일을 하자`); }   // 재미 시험: r34 310일째 개가 배부르면 대상 없이 서서 깨금발·납작돌만 — "다른 일을 하자" 로 낮엔 waitDefer
      else { GUIDE.target = { x: dog[1], y: dog[2], kind: "dog", did: dog[0], want: "에게 " + food }; farmHow = josa(`${dog[7] || "개"}에게 ${food}을(를) 주자`); }
    } else if (cur.id === "dhunt") {
      if (!dog) { GUIDE.done.delete("tame"); guideSave(); }
      else if (dog[6] & 2) { GUIDE.target = food ? { x: dog[1], y: dog[2], kind: "dog", did: dog[0], want: "에게 " + food } : null; if (!food) getFood("배고픈 개는 사냥을 안 한다 · "); else farmHow = "배고픈 개는 사냥을 안 한다. 먼저 밥을 주자"; }
      else if (dog[6] & 4) { GUIDE.target = { x: dog[1], y: dog[2], kind: "dog", did: dog[0], want: "따라와" }; farmHow = "개가 기다리고 있다. \"따라와\" 하고 데려가자"; }
      else {
        let rb = null, bd = 120; for (const a of S.animals) { if (a[1] !== "rabbit") continue; const d = dist(a[2], a[3], S.pos.x, S.pos.y); if (d < bd) { bd = d; rb = a; } }
        if (rb) { GUIDE.target = bd > 8 ? { x: rb[2], y: rb[3], kind: "spot", strict: true } : null; farmHow = "토끼 쪽으로 개와 함께 걷자. 개가 쫓아가 물어 온다"; }
        else if (S.trail && S.trail[2] === "rabbit") { GUIDE.target = { x: S.trail[0], y: S.trail[1], kind: "spot", strict: true }; farmHow = "토끼 자취를 따라 개와 함께 풀밭으로"; }
        else { GUIDE.target = animalTarget(["rabbit", "deer"]); if (GUIDE.target) GUIDE.target = { x: GUIDE.target.x, y: GUIDE.target.y, kind: "spot", strict: true }; farmHow = "풀밭으로 가서 토끼를 찾자. 개가 냄새를 맡는다"; }
      }
    } else if (cur.id === "dguard") {
      const home = homeStruct();
      if (!dog) { GUIDE.done.delete("tame"); guideSave(); }
      else if ((dog[6] & 2) && food) { GUIDE.target = { x: dog[1], y: dog[2], kind: "dog", did: dog[0], want: "에게 " + food }; farmHow = "배고픈 개는 짖지도 않는다. 밤이 오기 전에 밥을 주자"; }
      else { const f = nearFire(400, true); GUIDE.target = home && dist(home[2], home[3], S.pos.x, S.pos.y) > 8 ? { x: home[2], y: home[3], kind: "struct", strict: true } : f && dist(f[1], f[2], S.pos.x, S.pos.y) > 6 ? { x: f[1], y: f[2], kind: "fire", strict: true } : null; farmHow = (m.dark || 0) > 0.45 ? "개와 함께 불가에서 밤을 지키자. 호랑이가 오면 개가 먼저 안다" : "밤이 오면 개와 함께 집 곁 불가에서 지내자"; }
    }
  }
  if (S.pos && (cur.ch || 1) === 10) {   // 얼어붙은 강
    const winter = S.wx && S.wx.season === "겨울", tool = me.inv["돌도끼"] || me.inv["돌창"] || me.inv["돌"];
    const goFish = (pre) => {   // 낚싯대가 없으면 만들고, 겨울엔 얼음 깰 것부터
      if (!me.inv["낚싯대"]) { craftName = "낚싯대"; GUIDE.target = null; farmHow = null; return; }
      const sp = fishSpot(me);
      if (winter && S.wx && S.wx.thinIce && !me.inv["장대"] && S.pos && sp && (sp.want === "얼음" || sp.kind === "struct")) { GUIDE.target = null; farmHow = "겨울 첫날·마지막 날 강 얼음은 살얼음이다. 오늘은 강에 들지 말고 내일 낚자"; if ((m.dark || 0) < 0.45) GUIDE.defer.add(cur.id); return; }   // 재미 시험 13: 겨울 첫날 안내를 따라 살얼음에 올라 2초 사이 네 번 빠져 체온 83→6
      if (winter && sp.want === "얼음" && !tool) { GUIDE.target = nearestRes("stone", 1, 300); farmHow = "얼음을 깰 돌이 없다. 돌을 주워 오자"; return; }
      GUIDE.target = sp; farmHow = pre + (sp.want === "얼음" ? "언 강 위로 가서 얼음에 구멍을 뚫자" : winter ? "얼음 구멍에 낚싯줄을 드리우자" : "강가에서 낚싯줄을 드리우자");
    };
    if (cur.id === "fish") goFish(`물고기 ${me.fish || 0}/3 · `);
    else if (cur.id === "grill" && !me.inv["물고기"] && !me.inv["구운 물고기"]) { craftName = null; goFish("구울 물고기가 없다 · "); }
    else if (cur.id === "share") {
      const food = shareFood(me.inv);
      let who = null, bd = 250; for (const q of curPeople()) { if (q[0] === me.id || (q[4] & 2)) continue; const d = dist(q[1], q[2], S.pos.x, S.pos.y) * (q[8] === "hungry" ? 0.4 : 1); if (d < bd) { bd = d; who = q; } }
      if (!food) { if (me.inv["물고기"]) { craftName = "구운 물고기"; farmHow = null; } else goFish("나눌 먹을 것이 없다 · "); }
      else if (who) { GUIDE.target = { x: who[1], y: who[2], kind: "person", pid: who[0], want: "나눠 주기" }; farmHow = josa(`${who[5]}에게 ${food}을(를) 나눠 주자${who[8] === "hungry" ? " (배고파 보인다)" : ""}`); }
      else { const f = nearFire(400, true); GUIDE.target = f ? { x: f[1], y: f[2], kind: "fire" } : null; farmHow = "곁에 사람이 없다. 불가에서 이웃을 기다리자"; }
    } else if (cur.id === "icefish" && winter) goFish("");
    if (cur.id === "icefish" && !winter && springHow) springHow = "강이 얼기를 기다리며 겨울 채비 · " + springHow;
    else if (cur.id === "icefish" && !winter) farmHow = "겨울이 오면 강이 언다. 그때까지 겨울 채비를 하자";
    if (cur.id === "thaw" && springPrep(me).ready && me.inv["낚싯대"] && (m.dark || 0) < 0.45 && winter) {   // 채비가 끝나도 겨울은 길다: 낮엔 얼음 구멍 낚시
      const st = myStructs().find((x) => x[1] === "창고");
      if ((me.inv["물고기"] || 0) >= 3 && st) { GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "먹을거리" }; springHow = "얼어서 상하지 않는 물고기를 창고에 쌓자"; }
      else { goFish("겨울 낮엔 얼음 구멍 낚시 · "); springHow = farmHow; farmHow = null; }
    }
  }
  if (S.pos && ["field", "sow", "sprout", "harvest"].includes(cur.id)) {
    const fls7 = myStructs().filter((st) => st[1] === "밭"), jo7 = fls7.filter((st) => (st[5] || {})["씨앗"]).sort((p, q) => ((q[5] || {})["자람"] || 0) - ((p[5] || {})["자람"] || 0))[0];
    const fl = (cur.id === "sprout" || cur.id === "harvest") ? (jo7 || fls7.find((st) => !fieldCrop(st[5] || {})) || fls7[0]) : fls7[0], fd = fl ? fl[5] || {} : {}, h = homeStruct();   // 조 심은 밭부터 (콩 밭·빈 밭 앞에서 기다리지 않게)
    if (cur.id === "field" && h && dist(h[2], h[3], S.pos.x, S.pos.y) > 9) GUIDE.target = { x: h[2] + 4, y: h[3] + 1, kind: "spot" };   // 집 곁에 가서 간다
    if (fl && cur.id !== "field") {
      const at = { x: fl[2], y: fl[3], kind: "struct" };
      const stS = myStructs().find((x) => x[1] === "창고" && (x[5] || {})["씨앗"]);   // 창고에 둔 씨앗이 있으면 꺼내 온다
      if (cur.id === "sow") { if (me.inv["씨앗"]) GUIDE.target = Object.assign(at, { want: "씨" }); else if (stS) { GUIDE.target = { x: stS[2], y: stS[3], kind: "struct", want: "씨앗 꺼내기" }; farmHow = "창고에 둔 씨앗을 꺼내 오자"; } else { craftName = "씨앗"; GUIDE.target = null; } }
      else if (cur.id === "harvest" && fd["자람"] >= 100) GUIDE.target = Object.assign(at, { want: "거두" });
      else if (!fd["씨앗"] && !fieldCrop(fd)) { GUIDE.target = me.inv["씨앗"] ? Object.assign(at, { want: "씨" }) : null; if (!me.inv["씨앗"]) craftName = "씨앗"; farmHow = me.inv["씨앗"] ? "밭이 비었다. 조 씨앗을 뿌리자" : "밭이 비었다. 씨앗을 다시 모아 뿌리자"; }
      else { const thirsty = fls7.filter((st) => fieldCrop(st[5] || {}) && ((st[5] || {})["자람"] || 0) < 100 && fieldWater(st[5] || {}) < 25).sort((p, q) => fieldWater(p[5] || {}) - fieldWater(q[5] || {}))[0];   // 다른 밭(콩)이 타들어 가면 그 밭부터
        const fc = farmCare(thirsty || fl, me); GUIDE.target = fc.target; farmHow = fc.how; if (fc.craft) { craftName = fc.craft; farmHow = null; } }   // 자라는 동안: 물 대기, 토끼 쫓기
    }
  }
  if (S.pos && (cur.ch || 1) === 8 && cur.id !== "bean") {   // 한여름 밭
    const fls = myStructs().filter((st) => st[1] === "밭"), h = homeStruct();
    const dry = fls.filter((st) => fieldCrop(st[5] || {})).sort((a, b) => fieldWater(a[5] || {}) - fieldWater(b[5] || {}))[0] || fls[0];
    const fetchPot = () => { const stP = myStructs().find((x) => x[1] === "창고" && (x[5] || {})["토기"]); if (stP) { GUIDE.target = { x: stP[2], y: stP[3], kind: "struct", want: "토기 꺼내" }; farmHow = "창고에 둔 토기를 꺼내 오자"; } else { craftName = "토기"; GUIDE.target = null; } };
    if (!fls.length) { craftName = "밭"; if (h && dist(h[2], h[3], S.pos.x, S.pos.y) > 9) GUIDE.target = { x: h[2] + 4, y: h[3] + 1, kind: "spot" }; farmHow = "밭이 없다. 돌괭이로 집 곁에 밭부터 갈자"; }
    else if (cur.id === "draw") { const src = waterSource(me); if (src) { GUIDE.target = src; farmHow = src.kind === "river" ? "빈 토기를 들고 강가로 가서 E" : "물독의 물을 토기에 긷자"; } else fetchPot(); }
    else if (cur.id === "water") { if (me.inv["물 토기"]) { GUIDE.target = { x: dry[2], y: dry[3], kind: "struct", want: "물 주" }; farmHow = `밭에 물을 붓자 (물기 ${Math.round(fieldWater(dry[5] || {}))})`; } else { const src = waterSource(me); if (src) GUIDE.target = src; else fetchPot(); } }
    else if (cur.id === "jar") { const sp = jarSpot(dry); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.5 && canCraft("물독")) { GUIDE.target = sp; farmHow = "밭 곁 빈 자리로 가서 물독을 놓자"; } }
    else if (cur.id === "beansow") {
      const empty = fls.find((st) => !fieldCrop(st[5] || {}));
      if (!me.inv["콩"]) { const stB = myStructs().find((x) => x[1] === "창고" && (x[5] || {})["콩"]); GUIDE.target = stB ? { x: stB[2], y: stB[3], kind: "struct", want: "콩 꺼내" } : nearestRes("bush", 1, 300); farmHow = stB ? "창고에 둔 콩을 꺼내 오자" : "콩이 없다. 덤불에서 콩 꼬투리를 더 찾자"; }
      else if (empty) { GUIDE.target = { x: empty[2], y: empty[3], kind: "struct", want: "콩 심" }; farmHow = fieldSoil(empty[5] || {}) < 60 ? `땅심 ${Math.round(fieldSoil(empty[5] || {}))}: 지친 땅에 콩을 심자` : "빈 밭에 콩을 심자. 콩은 땅을 살린다"; }
      else if (fls.some((st) => (st[5] || {})["자람"] >= 100)) { const r = fls.find((st) => (st[5] || {})["자람"] >= 100); GUIDE.target = { x: r[2], y: r[3], kind: "struct", want: "거두" }; farmHow = "여문 것부터 거두고 그 밭에 콩을 심자"; }
      else { craftName = "밭"; const sp = jarSpot(fls[0]); if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.5) GUIDE.target = sp; farmHow = "밭이 다 자라는 중이다. 곁에 밭을 하나 더 갈아 콩을 심자"; }
    }
    else if (cur.id === "beanharv") {
      const bf = fls.find((st) => (st[5] || {})["콩"]);
      if (!bf) { GUIDE.done.delete("beansow"); guideSave(); farmHow = "콩이 다 시들거나 먹혔다. 다시 심자"; }
      else if ((bf[5] || {})["자람"] >= 100) { GUIDE.target = { x: bf[2], y: bf[3], kind: "struct", want: "거두" }; farmHow = "콩 꼬투리가 여물었다! 거두자"; }
      else { const fc = farmCare(bf, me); GUIDE.target = fc.target; farmHow = fc.how; if (fc.craft) { craftName = fc.craft; farmHow = null; } }
    }
    else if (cur.id === "bap") {
      const lack = ["조", "콩"].find((it) => (me.inv[it] || 0) < 2);
      if (lack) {
        const stG = myStructs().find((x) => x[1] === "창고" && (x[5] || {})[lack]);
        const ripe = fls.find((st) => (st[5] || {})["자람"] >= 100 && fieldCrop(st[5] || {}));
        if (stG) { GUIDE.target = { x: stG[2], y: stG[3], kind: "struct", want: lack + " 꺼내" }; farmHow = josa(`창고에 둔 ${lack}을(를) 꺼내 오자`); craftName = null; }
        else if (ripe) { GUIDE.target = { x: ripe[2], y: ripe[3], kind: "struct", want: "거두" }; farmHow = "여문 밭부터 거두자"; craftName = null; }
        else { const empty = fls.find((st) => !fieldCrop(st[5] || {})), seed = lack === "조" ? "씨앗" : "콩";
          if (empty && me.inv[seed]) { GUIDE.target = { x: empty[2], y: empty[3], kind: "struct", want: lack === "조" ? "조 씨" : "콩 심" }; farmHow = josa(`${lack}이(가) 모자라다. 밭에 ${lack === "조" ? "조 씨를 뿌리자" : "콩을 심자"}`); craftName = null; }
          else if (lack === "조" && !me.inv["씨앗"] && empty) { craftName = "씨앗"; farmHow = "조가 모자라다. 마른풀로 씨앗을 모아 뿌리자"; }
          else { const g = fls.find((st) => fieldCrop(st[5] || {})); if (g) { const fc = farmCare(g, me); GUIDE.target = fc.target; farmHow = josa(`${lack}이(가) 여물기를 기다리자 · `) + fc.how; craftName = fc.craft || null; if (fc.craft) farmHow = null; } else if (lack === "콩") { GUIDE.target = nearestRes("bush", 1, 300); farmHow = "콩이 모자라다. 덤불에서 콩 꼬투리를 찾자"; craftName = null; } }
        }
      } else if (!me.inv["토기"] && !me.inv["물 토기"]) fetchPot();
    }
  }
  if (S.pos && ["grain", "seedkeep", "frost"].includes(cur.id)) {   // 가을걷이
    const room = storeRoom;
    const stores = myStructs().filter((x) => x[1] === "창고"), stS = stores.find((x) => room(x) > 0) || stores[0];
    const toStore = (it, why) => { if (room(stS) <= 0) { craftName = "창고"; farmHow = null; return; } GUIDE.target = { x: stS[2], y: stS[3], kind: "struct", want: why }; farmHow = josa(`${it}을(를) 창고에 넣자`); };
    const fn = farmNext(me), season = S.wx && S.wx.season;
    const applyFarm = (pre) => { GUIDE.target = fn.target || null; farmHow = (pre || "") + fn.how; if (fn.craft) { craftName = fn.craft; farmHow = null; } };
    if (!stS) { craftName = "창고"; }
    else if (cur.id === "grain") {
      const it = ["조", "콩"].find((x) => (me.inv[x] || 0) >= 2);
      if (it) toStore(it, "곡식");
      else applyFarm(`창고 곡식 ${storeCount(["조", "콩"])}/10 · `);
    } else if (cur.id === "seedkeep") {
      const seedShort = 6 - storeCount(["씨앗"]);
      if (seedShort > 0 && (me.inv["씨앗"] || 0) < seedShort && !bagFull(me)) { craftName = "씨앗"; farmHow = null; }   // 모자란 만큼 다 만든 뒤 한 번에 넣는다
      else if (me.inv["씨앗"] && seedShort > 0) toStore("씨앗", "씨앗 갈무리");
      else if (me.inv["콩"] && storeCount(["콩"]) < 3) toStore("콩", "씨앗 갈무리");
      else if (storeCount(["씨앗"]) < 6) { craftName = "씨앗"; farmHow = null; }
      else { const ripe = myStructs().find((st) => st[1] === "밭" && (st[5] || {})["콩"] && (st[5] || {})["자람"] >= 100); GUIDE.target = ripe ? { x: ripe[2], y: ripe[3], kind: "struct", want: "거두" } : nearestRes("bush", 1, 300); farmHow = "콩이 모자라다. 덤불에서 콩 꼬투리를 찾거나 콩밭을 거두자"; }
    } else {   // 첫서리 전에
      if (season === "가을") applyFarm("겨울이 오기 전에 · ");
      else { const sd = (S.balance || {})["time.season_days"] || 6, days = S.clockDay ? Math.max(1, sd - ((S.clockDay - 1) % (sd * 4))) : 0; applyFarm(season === "여름" && days ? `가을까지 ${days}일 · 밭을 키워 두자 · ` : "가을까지 밭을 키워 두자 · "); }
    }
  }
  if (cur.upgrade) { // 내 집의 다음 단계
    const home = myStructs().find((st) => recipes[st[1]] && recipes[st[1]].home);
    const next = home && Object.keys(recipes).find((n) => recipes[n].upgrade_from === home[1]);
    if (next) { craftName = next; if (knowsRecipe(next) && dist(home[2], home[3], S.pos.x, S.pos.y) > 3.5) GUIDE.target = { x: home[2], y: home[3], kind: "struct" }; }
    else if (!home) { const h1 = Object.keys(recipes).find((n) => recipes[n].home && !recipes[n].upgrade_from && knowsRecipe(n)); if (h1) craftName = h1; } // 집이 없어졌으면 다시 짓기부터
  }
  let learnSub = null, learnMiss = null, learnAhead = null, learnIdle = false;
  // 만드는 법을 아직 모른다: 배울 길로 데려간다 (밤엔 불가 이야기, 낮엔 아는 사람에게 묻기)
  if (craftName && cur.id !== "invent" && recipes[craftName] && recipes[craftName].invent && !knowsRecipe(craftName)) {
    GUIDE.learn = craftName; craftName = null;
    if (GUIDE.wantSent !== GUIDE.learn) { GUIDE.wantSent = GUIDE.learn; send({ t: "dream_want", r: GUIDE.learn }); }   // 꿈에 잘 나오게 서버에 알린다
    GUIDE.target = learnTarget(GUIDE.learn, m, me);
    if (!GUIDE.target && (m.dark || 0) <= 0.45) {   // 낮인데 물을 사람이 곁에 없다: 기다리지 말고 재료부터 모아 두자
      const lm = missingFor(GUIDE.learn, !!(cur.upgrade || (recipes[GUIDE.learn].upgrade_from && myStructs().some((st) => st[1] === recipes[GUIDE.learn].upgrade_from))));   // 재미 시험 114: 고쳐 지을 집이 있으면 고쳐 짓는 재료만 (새로 짓는 가지 8·풀 6·끈 2 를 모으다 가방이 차 마른풀 버리기↔줍기)
      if (lm.length) { const ns = nextStepFor(lm[0][0]); GUIDE.target = ns.target || null; learnSub = ns.craft || null; learnMiss = lm; }
      else { const pa = prepAhead(cur); if (pa) { GUIDE.target = pa.target || null; learnSub = pa.craft || null; learnMiss = pa.miss; learnAhead = pa.name; } }
      if (!GUIDE.target && !learnSub && GUIDE_STEPS.some((s) => s !== cur && !GUIDE.done.has(s.id) && !GUIDE.defer.has(s.id))) GUIDE.defer.add(cur.id);   // 다음 갱신부터 뒤 단계를 먼저
      if (!GUIDE.target && !learnSub) { learnIdle = true; const f = nearFire(3000, true) || nearFire(3000); if (f && dist(f[1], f[2], S.pos.x, S.pos.y) > 8) GUIDE.target = { x: f[1], y: f[2], kind: "fire" }; }   // 할 일이 없으면 불가에서 밤을 기다린다
    }
  }
  GUIDE.craftName = craftName || springKeep || null;   // 재미 시험 130: 새 창고 지을 돌을 주워 가방이 차면 짐 덜기(bagSurplus)가 그 돌을 내려놓아 줍기↔내려놓기로 집에서 80m 멀어졌다
  if (craftName && !(recipes[craftName] || {}).place) GUIDE.keepCraft = [cur.id, craftName];   // 해 질 녘 등으로 craftName이 비어도 창고에 넣지 않게 (run34 78일째: 모은 가죽 3을 창고에 넣고 다시 사냥)
  const miss = craftName ? missingFor(craftName, !!cur.upgrade) : cur.id === "light" ? lightMissing(me) : [];
  let sub = learnSub; // 재료를 먼저 만들어야 하면 그것 (예: 끈)
  if (craftName && miss.length) { let ns = {}, ns0 = null; for (const mm of miss) { ns = nextStepFor(mm[0]); if (ns.target && floodedAt(ns.target.x, ns.target.y, 3) && !ns.craft) { ns0 = ns0 || ns; continue; } if (ns.target || ns.craft || ns.wait) break; } if (!(ns.target || ns.craft || ns.wait) && ns0) ns = ns0; if (ns.target) GUIDE.target = ns.target; sub = ns.craft || null; }   // 재미 시험 78: r34 122일째 큰물에 토기(강가 진흙) 길이 막혀 "물 빠질 때까지 기다리자"로 세 시간 서 있었다. 생고기(사냥)는 할 수 있었다 → 물 찬 곳 길은 뒤로   // 재미 시험 62: r34 79일째 뇌우에 강가 진흙이 잠겨 토기 길이 막히자, 둘째 재료(생고기)는 보지 않고 반나절 서서 잠자리 날씨 읽기만 → 막힌 재료는 건너뛰고 다음 재료부터
  if (cur.id === "light" && miss.length) { const k = ITEM_RES[miss[0][0]]; GUIDE.target = k ? (nearestRes(k) || (nextStepFor(miss[0][0]) || {}).target || null) : null; }   // 80m 밖이면 더 멀리·자갈밭까지 (run34 367일째: 부싯돌을 못 찾아 하루 내내 제자리)
  if (miss.length && !GUIDE.target && !bagFull(me)) {   // 모자란 재료가 내 창고에 있으면 꺼내 온다 (다시 캐러 다니지 않게)
    for (const [it, n, h] of miss) { const st = myStructs().find((x) => x[1] === "창고" && (x[5] || {})[it]); if (st) { GUIDE.fetch = [it, Math.min(n - h, st[5][it])]; GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "만들 재료" }; break; } }
  }
  if (miss.length && !GUIDE.target) { const k = ITEM_RES[miss[0][0]]; if (k) GUIDE.target = nearestRes(k); }
  let aheadName = null;   // 재미 시험 62: 모자란 재료를 지금 구할 길이 없으면(비에 강가가 잠김 등) 서 있지 말고 이 장 다른 일 재료부터
  if (miss.length && !GUIDE.target && !sub && (m.dark || 0) <= 0.45 && !bagFull(me)) { const pa = prepAhead(cur); if (pa && !(pa.target && pa.target.want === "만들 재료")) { GUIDE.target = pa.target || null; sub = pa.craft || null; aheadName = pa.name; } else GUIDE.fetch = null; }   // 창고에서 꺼내 오기는 빼고 (꺼내면 가방이 차서 도로 넣기를 되풀이)
  const bagLack = (name) => Object.entries(recipeNeed(name)).filter(([it, n]) => (me.inv[it] || 0) < n);   // 가방에 모자란 것 (창고에서 먼 곳에 지을 때)
  const farBuild = craftName && (craftName === "물독" || ["beacon", "carving", "net", "paddy", "mill", "bridge", "well", "snare"].includes(recipes[craftName] && recipes[craftName].place));   // 집에서 먼 곳에 짓는 것
  let fetchingFar = false;
  if (farBuild && !miss.length && bagLack(craftName).length && !bagFull(me)) {   // 물독은 밭 곁, 봉화대는 바위 언덕 등: 창고 재료가 셈에 안 드는 먼 곳이면 가방에 챙겨 간다
    for (const [it, n] of bagLack(craftName)) { const st = myStructs().find((x) => x[1] === "창고" && (x[5] || {})[it]); if (st) { GUIDE.fetch = [it, Math.min(n - (me.inv[it] || 0), st[5][it])]; GUIDE.target = { x: st[2], y: st[3], kind: "struct", want: "만들 재료" }; fetchingFar = true; break; } }
  }
  else if (craftName && !miss.length && recipes[craftName] && recipes[craftName].place && recipes[craftName].place !== "fire" && !canCraft(craftName)) {   // 재료는 집 둘레에 다 있다: 집으로 가서 짓자
    const h = homeStruct(), sup = buildSupply(craftName), lack = Object.entries(recipeNeed(craftName)).filter(([k, n]) => (me.inv[k] || 0) + (sup[k] || 0) + (k === "끈" ? (me.inv["넥타이"] || 0) : 0) < n);
    // 재미 시험 83: r34 132일째 집 곁이 붐벼 빈 마당(10m)에선 집 불 장작더미 가지가 안 닿고, 집 곁에선 "못 짓는다" — 둘 사이를 스무 번 → 집 곁(15m)에 와 있으면 모자란 것을 가방에 챙긴다
    if (h && dist(h[2], h[3], S.pos.x, S.pos.y) <= 15 && lack.length && !bagFull(me) && (placeBlocked(craftName) || (GUIDE.freeSpot && GUIDE.freeSpot.c === craftName) || craftName === "창고")) { const ns = nextStepFor(lack[0][0]); if (ns.target) { GUIDE.target = ns.target; GUIDE.lackGather = Date.now(); } else if (ns.craft) sub = ns.craft; else if (dist(h[2], h[3], S.pos.x, S.pos.y) > 3.5) GUIDE.target = { x: h[2], y: h[3], kind: "struct" }; }
    else if (h && dist(h[2], h[3], S.pos.x, S.pos.y) > 3.5) GUIDE.target = { x: h[2], y: h[3], kind: "struct" };
  }
  if (craftName === "창고" && !miss.length && !sub) {   // 창고는 집 곁에 (집 지을 때 꺼내 쓰고, 멀리 두면 재료가 셈에 안 든다)
    const h = homeStruct(), near = h && { x: h[2] + 5, y: h[3] + 3, kind: "spot", strict: true };
    const rng = (S.balance || {})["craft.build_supply_range"] ?? 10, pf = h ? S.fires.filter((f) => f[5] && dist(f[1], f[2], h[2], h[3]) <= rng && Object.keys(recipeNeed("창고")).some((k) => f[5][k])) : [], ok = pf.length ? (x, y) => pf.some((f) => dist(f[1], f[2], x, y) <= rng - 1.5) : null;   // 재미 시험 83: 집 불 장작더미의 가지가 닿는 빈 마당으로 (10m 밖 마당에선 재료가 모자라 "집으로"↔"못 짓는다"를 스무 번)
    const sp = near && (S.structs.some((st) => dist(st[2], st[3], near.x, near.y) < 6) ? (ok && (openSpot(h[2], h[3], ok) || tightSpot(pf[0][1], pf[0][2], rng - 1.5))) || openSpot(h[2], h[3]) : near);   // 장작더미 곁 6m 빈 마당이 없으면 서버 규칙(4m)대로 불 곁 빈 자리 (재미 시험: r34 열여덟째 장작더미 닿는 마당이 없어 먼 마당↔가지 줍기를 오감)   // 집 곁이 꽉 찼으면 가까운 빈 마당 (run27: 막힌 자리와 빈 땅을 오감)
    if (sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 2.5 && (placeBlocked("창고") || dist(h[2], h[3], S.pos.x, S.pos.y) > 25) && !(GUIDE.lackGather && Date.now() - GUIDE.lackGather < 1500)) GUIDE.target = sp;   // 재미 시험 83: 모자란 재료를 챙기러 가는 길엔 빈 마당으로 끌어당기지 않는다
  }
  let bagHow = null;   // 짓는 데 재료가 많이 들어 가방이 넘친다: 집 곁 장작더미·창고에 쌓아 두게
  const yjSt = bagFull(me) && me.yj && me.yj.left > 0 && Object.keys(me.yj.take).length && S.structs.find((s) => s[0] === me.yj.id);   // 295장: 가방이 찼는데 엿장수가 왔으면 고물부터 덜자
  if (yjSt && dist(yjSt[2], yjSt[3], S.pos.x, S.pos.y) < 120) { GUIDE.target = { x: yjSt[2], y: yjSt[3], kind: "struct", want: "엿 바꾸기" }; sub = null; bagHow = "가방이 꽉 찼다. 엿장수에게 고물을 엿으로 바꾸자"; }
  else if (bagFull(me) && !me.inv["망태기"] && !me.inv["지게"] && !me.inv["삼베 자루"] && canCraft("망태기")) { sub = "망태기"; GUIDE.target = null; bagHow = "가방이 꽉 찼다. 끈과 마른풀로 망태기를 엮어 메면 더 든다"; }   // 293장: 새 사람은 무덤 짐으로 가방이 금방 찬다 (run34)
  const subNow = !!(sub && recipes[sub] && canCraft(sub));   // 재미 시험 44: 끈을 꼴 마른풀이 다 있는데 가방이 찼다고 그 마른풀을 내려놓고 다시 뜯기를 반나절 → 지금 만들 수 있는 중간 재료는 만들고 본다 (만들면 짐이 준다)
  if (craftName && miss.length && bagFull(me) && !subNow && recipes[craftName] && recipes[craftName].place && recipes[craftName].place !== "fire") {
    winterWoodShort(m, me, false); const u = unloadTarget(me); if (u) { GUIDE.target = u; sub = null; bagHow = "가방이 꽉 찼다. 장작은 장작더미에, 나머지는 창고에 쌓아 두면 곁에서 지을 때 꺼내 쓴다"; }
  }
  else if (GUIDE.learn && learnMiss && bagFull(me) && !subNow && !(GUIDE.target && GUIDE.target.kind === "person")) {   // 배울 때를 기다리며 재료를 모으는데 가방이 꽉 찼다
    winterWoodShort(m, me, false); const u = unloadTarget(me); if (u) { GUIDE.target = u; sub = null; bagHow = "가방이 꽉 찼다. 장작은 장작더미에, 나머지는 창고에 쌓아 두자. 집·울타리를 지을 때 곁에서 꺼내 쓴다"; }
  }
  if (!bagHow && bagFull(me) && !subNow && GUIDE.target && Object.values(ITEM_RES).includes(GUIDE.target.kind)) {   // 주우러 가는데 가방이 꽉 찼다: 먼저 비우자 (안 그러면 주워도 안 들어간다)
    const u = unloadTarget(me); if (u) { GUIDE.target = u; sub = null; bagHow = "가방이 꽉 찼다. 창고나 장작더미에 덜어 두고 오자"; }
    else bagHow = "가방이 꽉 찼다. 가방에서 덜 쓰는 것을 골라 내려놓자";
  }
  // 만들 수 있으면 만들기 버튼을 반짝인다
  const blockedHere = !sub && !fetchingFar && craftName && !(miss.length && recipes[craftName] && recipes[craftName].fire && !recipes[craftName].place) && !(miss.length && ["net", "paddy", "mill", "bridge", "beacon", "carving"].includes(recipes[craftName] && recipes[craftName].place)) && !(miss.length && GUIDE.target && (Object.values(ITEM_RES).includes(GUIDE.target.kind) || ["fire", "grave", "animal", "person"].includes(GUIDE.target.kind) || (GUIDE.target.kind === "struct" && GUIDE.target.want))) && placeBlocked(craftName);   // 재미 시험 47: 창고에서 토기·장작을 꺼내러 가면 창고 곁이 막혔다고 집으로 되돌려 집↔창고를 69번 오감   // 재료 모으러 가는 길이면 빈 땅으로 끌고 가지 않는다 (run26: 나무↔빈 땅 오가기. 재미 시험 38: 모자란 토기를 구우러 불가에 닿을 즈음 "흙집 곁에서 고쳐 짓자"로 되돌아가 하루 넘게 오감)   // 강가에 짓는 것은 재료를 다 모은 뒤에 강가로   // 불에서 만드는 것은 재료가 다 모인 뒤에 불가로
  let fireHow = null;
  // 재미 시험: r34 310일째 잔칫상 재료를 집 160m 밖에서 다 모으면 그 자리에 차렸고, 집에서 잔치 소식 거리 절반 밖 상은 myTable 이 없는 셈이라
  // 재료 모으기↔차리기를 10시간 되풀이했다 → 잔칫상은 집 곁 빈 자리로 가서 차린다
  const tH = cur && cur.id === "table" && craftName === "잔칫상" && !miss.length && !sub && homeStruct(), tR = ((S.balance || {})["feast.call_range"] ?? 160) / 2 - 10;
  const tableHome = tH && dist(S.pos.x, S.pos.y, tH[2], tH[3]) > Math.min(25, tR) ? (GUIDE.tableSpot && dist(GUIDE.tableSpot.x, GUIDE.tableSpot.y, tH[2], tH[3]) < 30 && !S.structs.some((st) => st[1] !== "돌길" && dist(st[2], st[3], GUIDE.tableSpot.x, GUIDE.tableSpot.y) < 4.2) ? GUIDE.tableSpot : (GUIDE.tableSpot = openSpot(tH[2], tH[3]) || tightSpot(tH[2], tH[3], 25))) : null;
  if (tableHome) GUIDE.target = tableHome;
  else if (blockedHere && recipes[craftName].fire && !recipes[craftName].place) {   // 불이 있어야 만드는 것 (토기 굽기 등)
    const lit = nearFire(400, true), u = nearFire(400, false), lm = lightMissing(me);
    if (lit) GUIDE.target = { x: lit[1], y: lit[2], kind: "fire", strict: true };   // 불가에 가서 다른 일(고기 굽기 등)을 하지 않게: 닿으면 만들기 단추로
    else if (!u) {   // 400m 안에 불 자리가 없다 (먼 길): 더 먼 곳의 타는 불이나 집으로 돌아가서 만든다
      const far = nearFire(5000, true) || nearFire(5000, false), h = homeStruct();
      if (far) { GUIDE.target = { x: far[1], y: far[2], kind: "fire", strict: true }; fireHow = `불 곁에서 만들자 (${Math.round(dist(far[1], far[2], S.pos.x, S.pos.y))}m)`; }
      else if (h) { GUIDE.target = { x: h[2], y: h[3], kind: "struct", strict: true }; fireHow = "집으로 돌아가 불을 피우자"; }
      else { sub = "모닥불 자리"; fireHow = "여기에 불 자리를 만들자"; }
    }
    else if (!lm.length) { GUIDE.target = u ? fireTarget(u, me) : null; fireHow = u && GUIDE.target && GUIDE.target.kind !== "fire" ? "불 자리에 탈 것이 없다. 땔감부터 구해 오자" : "불이 꺼져 있다. 불 자리 옆에서 불을 붙이자"; }
    else { const it = lm[0][0]; if (it === "활비비") sub = "활비비"; else GUIDE.target = nearestRes(ITEM_RES[it], 1, 300) || (it === "부싯돌" ? gravelSpot() : null); fireHow = "불이 꺼졌는데 불 붙일 도구가 없다. " + lm.map(([x]) => x).join(" · ") + "부터 구하자"; }
  }
  else if (blockedHere && recipes[craftName].upgrade_from && myStructs().some((st) => st[1] === recipes[craftName].upgrade_from)) {   // 고쳐 짓기는 빈 땅이 아니라 그 집 곁에서
    const h = myStructs().find((st) => st[1] === recipes[craftName].upgrade_from); GUIDE.target = { x: h[2], y: h[3], kind: "struct", strict: true };
  }
  else if (blockedHere && recipes[craftName].place === "fence") GUIDE.target = fenceSpot();   // 재미 시험 71: r34 100~101일째 남의 울타리 3m 곁에서 "가까이에 이미 울타리가 있다"만 여덟 번 → 다른 울타리와 11m 넘게 떨어진 집 곁으로
  else if (blockedHere && recipes[craftName].place === "net") GUIDE.target = netSpot();
  else if (blockedHere && recipes[craftName].place === "mill") GUIDE.target = millSpot();
  else if (blockedHere && recipes[craftName].place === "bridge") GUIDE.target = bridgeSpot(craftName === "징검다리");
  else if (blockedHere && recipes[craftName].place === "beacon") GUIDE.target = beaconSpot();
  else if (blockedHere && recipes[craftName].place === "carving") GUIDE.target = carveSpot();
  else if (blockedHere && recipes[craftName].place === "well") GUIDE.target = wellSpot();
  else if (blockedHere && recipes[craftName].place === "snare") GUIDE.target = snareSpot();
  else if (blockedHere && recipes[craftName].place === "levee") GUIDE.target = leveeSpot();
  else if (blockedHere && flagAway) GUIDE.target = flagAway;
  else if (blockedHere && recipes[craftName].place === "paddy") GUIDE.target = paddySpot();   // 그물은 빈 땅이 아니라 강가로
  else if (blockedHere && craftName === "베틀" && homeStruct() && tightSpot(homeStruct()[2], homeStruct()[3], 9.5)) GUIDE.target = tightSpot(homeStruct()[2], homeStruct()[3], 9.5);   // 베틀도 집 10m 안 빈 자리로 (재미 시험: r34 열여섯째 정해 둔 집 곁 자리가 가판에 막혀 빈 땅(12m)↔집 곁을 오감)
  else if (blockedHere && craftName === "마을 종" && bellSpot()) GUIDE.target = bellSpot();   // 종은 아무 빈 땅이 아니라 불가 곁 빈 자리로 (재미 시험: r34 280일째 걸어가는 길에 막힌 자리를 지날 때마다 빈 땅↔불가를 오가 하루 반)
  else if (blockedHere && recipes[craftName].place === "trap") GUIDE.target = trapSpot();   // 함정은 아무 빈 땅이 아니라 굴 쪽 길목으로 (재미 시험: 길목으로 가는 길에 막힌 자리를 지나면 빈 땅↔길목을 오갔다)
  else if (blockedHere && craftName === "물독") { const fl = myStructs().filter((st) => st[1] === "밭").sort((a, b) => dist(a[2], a[3], S.pos.x, S.pos.y) - dist(b[2], b[3], S.pos.x, S.pos.y))[0], sp = fl && jarSpot(fl); GUIDE.target = sp || null; }   // 물독은 아무 빈 땅이 아니라 밭 곁 빈 자리로 (빈 땅은 밭에서 24m 떨어져 물이 안 닿았다)
  else if (blockedHere && !(craftName === "창고" && GUIDE.target && GUIDE.target.kind === "spot" && GUIDE.target.strict)) {   // 창고는 위에서 정한 집 곁 빈 마당을 그대로   // 재미 시험 70: r34 100일째 창고 지을 빈 땅을 지금 선 자리에서 찾아 걸을 때마다 바뀌고, 닿으면 집 곁 자리로 되돌아가 "가까이 지은 것이 있어"를 오갔다 → 집 곁에서 찾고 한동안 같은 자리를 지킨다
    const fz = recipes[craftName] && recipes[craftName].place === "fire", hm = homeStruct(), keep = GUIDE.freeSpot;
    if (keep && keep.c === craftName && keep.until > Date.now() && !S.structs.some((st) => dist(st[2], st[3], keep.x, keep.y) < 4.2) && !(hm && (craftName === "장독" || craftName === "가마") && dist(hm[2], hm[3], keep.x, keep.y) > 11)) GUIDE.target = { x: keep.x, y: keep.y, kind: "spot" };
    else {   // 재미 시험 83: r34 132일째 새 창고 재료(가지)가 집 불 장작더미에 있는데 빈 자리를 10m 밖에 골라, 거기선 재료가 안 닿아 "집으로"↔"여기엔 못 짓는다"를 스무 번 → 장작더미 재료를 쓰면 그 불 곁(build_supply_range)에서 고른다
      const rng = (S.balance || {})["craft.build_supply_range"] ?? 10, pc = hm ? [hm[2], hm[3]] : [S.pos.x, S.pos.y], pf = S.fires.filter((f) => f[5] && Object.keys(f[5]).length && dist(f[1], f[2], pc[0], pc[1]) <= rng && Object.keys(recipeNeed(craftName)).some((k) => f[5][k])), ok = pf.length ? (x, y) => pf.some((f) => dist(f[1], f[2], x, y) <= rng - 1) : null;
      const lim2 = hm && (craftName === "장독" || craftName === "가마") ? 11 : 0, near = (x, y) => !lim2 || dist(hm[2], hm[3], x, y) <= lim2, okH = (x, y) => (!ok || ok(x, y)) && near(x, y);   // 재미 시험: 가마 빈 자리를 집 12m 밖에 골라 "집 곁으로"↔"여기엔 못 짓는다"를 이틀 (760번)
      GUIDE.target = hm && dist(hm[2], hm[3], S.pos.x, S.pos.y) < 60 ? freeSpotNear(fz, hm[2], hm[3], okH) || freeSpotNear(fz, hm[2], hm[3], lim2 ? near : undefined) || (lim2 ? tightSpot(hm[2], hm[3], lim2) : freeSpotNear(fz)) : freeSpotNear(fz, undefined, undefined, ok) || freeSpotNear(fz); if (GUIDE.target) GUIDE.freeSpot = { x: GUIDE.target.x, y: GUIDE.target.y, c: craftName, until: Date.now() + 90000 }; }
  }   // 지을 자리가 막혔으면 빈 땅으로 데려간다
  const upHome = cur.upgrade && myStructs().find((st) => recipes[st[1]] && recipes[st[1]].home);
  const farFromField = craftName === "물독" && !myStructs().some((st) => st[1] === "밭" && dist(st[2], st[3], S.pos.x, S.pos.y) < 6.5);   // 물독은 밭 곁에 놓아야 물이 닿는다
  if (farFromField && canCraft("물독") && !GUIDE.fetch) { const fl = myStructs().find((st) => st[1] === "밭"), sp = fl && jarSpot(fl); if (sp) GUIDE.target = sp; }
  const farFromTrap = craftName === "함정" && (() => { const sp = trapSpot(); return sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.5; })();   // 함정은 굴 쪽 길목에서 판다
  const farFromBellFire = craftName === "모닥불 자리" && cur.id === "ring" && (() => { const b = S.structs.find((st) => st[1] === "마을 종" && st[4] === me.id), sp = b && bellFireSpot(b); return sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.5; })();   // 종 곁 불은 종 곁에서 피운다
  { const hs = homeStruct(), lim = craftName === "창고" ? 9 : (craftName === "장독" || craftName === "가마") ? 12 : 0;   // 창고·장독·가마는 집 곁에 짓는다: 재료가 모였는데 집에서 멀면 집 곁으로 (run34 222일째 집 10m 밖에서 창고를 못 짓고 엉뚱한 단추만 눌렀다)
    if (lim && hs && S.pos && !GUIDE.target && canCraft(craftName) && dist(hs[2], hs[3], S.pos.x, S.pos.y) > lim) { const d = Math.max(dist(hs[2], hs[3], S.pos.x, S.pos.y), 0.01); GUIDE.target = { x: hs[2] + (S.pos.x - hs[2]) / d * (lim - 3), y: hs[3] + (S.pos.y - hs[3]) / d * (lim - 3), kind: "spot" }; } }
  const farFromBell = craftName === "마을 종" && (() => { const sp = bellSpot(); return sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.5; })();   // 종은 불가 곁에 (밤에 불빛 안에서 치게)
  if (GUIDE.target && GUIDE.target.kind !== "spot" && floodedAt(GUIDE.target.x, GUIDE.target.y, 3)) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true }; craftName = null; farmHow = "강물이 불었다. 물이 빠질 때까지 강가에 가지 말자"; }   // 큰물 때 강가 일은 미룬다
  const farFromRiverSpot = (craftName === "논" || craftName === "그물" || craftName === "물레방아" || craftName === "다리" || craftName === "징검다리") && (() => { const sp = craftName === "논" ? paddySpot() : craftName === "물레방아" ? millSpot() : craftName === "다리" ? bridgeSpot() : craftName === "징검다리" ? bridgeSpot(true) : netSpot(); return sp && dist(sp.x, sp.y, S.pos.x, S.pos.y) > 1.5; })();   // 논·그물은 집 가까운 강가에 (먼 곳에서 바로 짓지 않게)
  // 재미 시험 58: 창고는 집 9m 안에서만 짓게 했는데 집 곁이 붐비면 빈 마당(openSpot)은 10~22m라, 닿으면 "집에서 멀다"·떠나면 "막혔다"로 자리를 1초마다 바꾸며 반나절 → 집 25m 안이면 짓는다 (창고 넣기 셈은 40m)
  if (S.pos && craftName && recipes[craftName] && recipes[craftName].after && !recipes[craftName].invent && !knowsRecipe(craftName)) {   // 앞 재료(after)를 다 써서 만드는 법이 안 떠오른다: 앞 재료부터 (재미 시험: r34 구리를 도끼에 다 써 거푸집이 만들기 창에 없는데 "재료가 모였다"로 하루)
    const af = recipes[craftName].after, ns = nextStepFor(af) || {};
    farmHow = josa(`${craftName}은(를) 만들려면 ${af}을(를) 한 번 손에 쥐어 봐야 떠오른다`) + (ns.target || ns.craft ? "" : ". 그동안 다른 일을 하자");
    GUIDE.target = ns.target || null; craftName = ns.craft || null;
  }
  const ready = !blockedHere && !farFromField && !farFromTrap && !farFromBell && !farFromBellFire && !farFromRiverSpot && craftName && canCraft(craftName) && !(upHome && dist(upHome[2], upHome[3], S.pos.x, S.pos.y) > 3.5) && !(craftName === "창고" && homeStruct() && dist(homeStruct()[2], homeStruct()[3], S.pos.x, S.pos.y) > 25) && !((craftName === "장독" || craftName === "가마") && homeStruct() && dist(homeStruct()[2], homeStruct()[3], S.pos.x, S.pos.y) > 12);   // 장독·가마는 집 곁에   // 고쳐 짓기는 집에 가서
  if (upHome && craftName && canCraft(craftName) && S.pos && dist(upHome[2], upHome[3], S.pos.x, S.pos.y) > 3.5 && !GUIDE.fetch) GUIDE.target = { x: upHome[2] + 1, y: upHome[3] + 1, kind: "spot", strict: true };   // 재미 시험 20: 재료가 다 모였는데 집 5m 밖에 멈춰 "집 곁에서 고쳐 짓자"만 열 번 (고쳐 짓기는 3.5m 안)
  { const dk = (S.snaps[S.snaps.length - 1] || {}).dark || 0;   // run34 352일째 새벽: 겨울밤 불쏘시개 없이 불가에서 자다 불이 꺼지고, 이웃이 떠나자 호랑이. 해 지기 전에 마른풀·솔가리부터
    if (S.pos && dk > 0.12 && dk < 0.5 && !GUIDE.fetch && lightMissing(me).some(([it]) => it === "마른풀")) { const gr = nearestRes("grass", 1, 60) || sgPine(60); if (gr) { GUIDE.target = gr; craftName = null; farmHow = "해 지기 전에 불쏘시개(마른풀·솔가리)부터 챙기자. 밤에 불이 꺼지면 다시 붙여야 한다"; } } }
  let nightWait = false;
  if (nightSafe && GUIDE.target && GUIDE.target.kind !== "tiger" && dist(GUIDE.target.x, GUIDE.target.y, litFire[1], litFire[2]) > Math.min((litFire[6] || 8) - 2.5 - INTERACT.reach, (litFire[6] || 8) * 0.55)) {   // 밤엔 불빛 밖으로 내보내지 않는다 (가장자리엔 호랑이가 붙어 있다: run34 74일째 불빛 끝 나무에서 물림)
    const hnW = S.wx && (S.wx.season === "겨울" || me.safe === "fence" || S.wx.w === "storm") && me.safe !== "shelter" && S.pos && myStructs().find((st) => recipes[st[1]] && recipes[st[1]].home && dist(st[2], st[3], S.pos.x, S.pos.y) < (S.wx.season === "겨울" ? 15 : 20));   // 재미 시험 77: r34 118일째 봄밤 울타리 안 나무 2m 곁에서 자다 폭우 벼락 두 번에 죽음 (12m 곁에 내 나무집) → 울타리 안·폭우면 곁의 내 집에서   // 재미 시험 55: 겨울밤 집 5m 곁 울타리 안에서 그 자리에 자다 얼어 갔다 → 코앞 집 안에서 잔다
    GUIDE.target = hnW ? { x: hnW[2], y: hnW[3], kind: "struct", want: sleepWant(), strict: true } : ["fire", "shelter", "wreck", "fence"].includes(me.safe) && S.pos ? { x: S.pos.x, y: S.pos.y, kind: "spot", want: sleepWant() } : null; nightWait = true;   // 할 일은 날이 밝으면: 그동안 자 두자
  }
  if (nightWait && S.pos && litFire && me.safe === "fire" && lightMissing(me).some(([it]) => it === "마른풀")) {   // run34 341일째 새벽: 불쏘시개 하나 없이 불가에서 잠들었다가 불이 꺼지자 다시 못 붙이고, 이웃이 떠나자 호랑이. 자기 전에 불빛 안 마른풀부터
    const gr = nearestRes("grass", 1, 14) || sgPine(14); if (gr && dist(gr.x, gr.y, litFire[1], litFire[2]) < (litFire[6] || 8) * 0.55) { GUIDE.target = gr; nightWait = false; farmHow = "불이 꺼지면 다시 붙일 불쏘시개가 없다. 자기 전에 불빛 안 마른풀부터 뜯어 두자"; craftName = null; }
  }
  if (!nightWait && nightish && GUIDE.target && GUIDE.target.kind !== "tiger" && !(cur && (cur.id === "ganggang" || cur.id === "dokkaebi" || cur.id === "ring" || cur.id === "stargaze" || cur.id === "dalwish" || cur.id === "geolgyo" || cur.id === "flycatch" || cur.id === "daljiplight" || cur.id === "waspburn" || cur.id === "crabcatch" || cur.id === "crabdish" || cur.id === "ilsikbang" || cur.id === "deungwish" || cur.id === "sjlisten" || cur.id === "dapgyo" || cur.id === "halolook")) && ["shelter", "wreck"].includes(me.safe) && !(me.warmth < 8) && dist(GUIDE.target.x, GUIDE.target.y, S.pos.x, S.pos.y) > INTERACT.reach + 1.5
      && !S.structs.some((st) => recipes[st[1]] && recipes[st[1]].home && dist(st[2], st[3], GUIDE.target.x, GUIDE.target.y) < ((recipes[st[1]].home.radius || 3) - 0.5) && dist(st[2], st[3], S.pos.x, S.pos.y) < (recipes[st[1]].home.radius || 3) + 1)
      && !S.fires.some((fi) => fi[4] && fi[3] > 0 && dist(fi[1], fi[2], GUIDE.target.x, GUIDE.target.y) < (fi[6] || 4) - 2 && dist(fi[1], fi[2], S.pos.x, S.pos.y) < (fi[6] || 4) + 6)) {   // 밤에 집·열차 칸 안이면 어둠을 가로질러 나서지 않는다
    GUIDE.target = S.pos ? { x: S.pos.x, y: S.pos.y, kind: "spot", want: sleepWant() } : null; nightWait = true;
  }
  // 재미 시험 73: r34 106일째 가을밤 울타리 안에서 자다 새벽 체온 37에 깨어 울타리 밖 풀(씨앗 재료)을 뜯으러 나섰다 호랑이 → 밤엔 울타리 밖 일도 날이 밝으면
  if (!nightWait && nightish && GUIDE.target && GUIDE.target.kind !== "tiger" && me.safe === "fence" && S.pos && !(me.warmth < 8) && !(cur && cur.night)) {
    const fr = (S.balance || {})["village.fence_radius"] ?? 5.5, fc = S.structs.find((st) => recipes[st[1]] && recipes[st[1]].place === "fence" && dist(st[2], st[3], S.pos.x, S.pos.y) < fr);
    if (fc && dist(GUIDE.target.x, GUIDE.target.y, fc[2], fc[3]) > fr - 0.5 - (GUIDE.target.kind === "spot" ? 0 : INTERACT.reach)
      && !S.fires.some((fi) => fi[4] && fi[3] > 0 && dist(fi[1], fi[2], GUIDE.target.x, GUIDE.target.y) < (fi[6] || 4) - 2 && dist(fi[1], fi[2], S.pos.x, S.pos.y) < (fi[6] || 4) + 6)) {
      const hm = myStructs().find((st) => recipes[st[1]] && recipes[st[1]].home && dist(st[2], st[3], S.pos.x, S.pos.y) < 20);   // 재미 시험 77: 울타리 안 한데서 자다 폭우 벼락 → 곁의 내 집이 있으면 거기서
      GUIDE.target = hm ? { x: hm[2], y: hm[3], kind: "struct", want: sleepWant(), strict: true } : { x: S.pos.x, y: S.pos.y, kind: "spot", want: sleepWant() }; nightWait = true; } }
  if (nightish && me.safe === "shelter" && S.pos && !(cur && cur.id === "ring")) {   // 밤에 남의 지붕 없는 천막에서 자면 얼어 간다: 가까운 내 집이 더 나으면 들어가 잔다 (run34 52일째)
    const homeOf = (st) => recipes[st[1]] && recipes[st[1]].home, roof = (st) => ((st[5] || {})["지붕"] ?? 100);
    const here = S.structs.filter((st) => homeOf(st) && dist(st[2], st[3], S.pos.x, S.pos.y) < homeOf(st).radius).sort((a, b) => homeOf(b).tier - homeOf(a).tier)[0];
    const mine = myStructs().filter((st) => homeOf(st) && roof(st) >= 15).sort((a, b) => homeOf(b).tier - homeOf(a).tier)[0];
    if (here && mine && here !== mine && (here[4] !== me.id || roof(here) < 15) && (homeOf(mine).tier > homeOf(here).tier || roof(here) < 15) && dist(mine[2], mine[3], S.pos.x, S.pos.y) < 25) {
      GUIDE.target = { x: mine[2], y: mine[3] + homeOf(mine).radius * 0.4, kind: "spot", want: sleepWant(), strict: true }; nightWait = true; farmHow = "지붕 없는 남의 천막이다. 곁의 내 집으로 들어가 자자";
    }
  }

  if (S.pos && ((S.wx && S.wx.quake) || me.quakeWarn)) {   // 지진: 땅이 울면(지동의 구슬이 떨어지면) 무엇보다 먼저 집 밖 너른 데로
    const h = S.structs.find((st) => recipes[st[1]] && recipes[st[1]].home && dist(st[2], st[3], S.pos.x, S.pos.y) < (recipes[st[1]].home.radius || 3) + 1), sp = h ? openSpot(h[2], h[3]) : null;
    // 재미 시험: r34 182일째 한밤 지진에 집 밖 17m 너른 데(불빛 밖)로 나가자마자 호랑이에 죽음 → 어두우면 타는 불빛 안, 집 반지름 밖 빈 자리
    const lightSpot = h && ((m.dark || 0) > 0.45 || m.night) && (() => {
      const homes = S.structs.filter((st) => recipes[st[1]] && recipes[st[1]].home);
      for (const f of S.fires.filter((f) => f[4] && f[3] > 0 && dist(f[1], f[2], S.pos.x, S.pos.y) < 40).sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))) {
        for (let r = 1.5; r <= Math.max(1.5, (f[6] || 4) - 2); r += 1) for (let k = 0; k < 12; k++) {
          const x = f[1] + Math.cos(k / 12 * TAU) * r, y = f[2] + Math.sin(k / 12 * TAU) * r, c = cellAt(x, y);
          if (c === TERRAIN.w || homes.some((st) => dist(st[2], st[3], x, y) < (recipes[st[1]].home.radius || 3) + 1.5)) continue;
          return { x, y, kind: "spot" };
        }
      }
      return null;
    })();
    if (lightSpot) { GUIDE.target = Object.assign(lightSpot, { strict: true }); nightWait = false; }
    else if (sp) { GUIDE.target = Object.assign({}, sp, { strict: true }); nightWait = false; }
  }
  const fogR = (S.balance || {})["fog.lost"] ?? 25, fogFar = (t) => !me.inv["지남철"] && !S.fires.some((f) => dist(f[1], f[2], t.x, t.y) < fogR) && !S.structs.some((st) => (st[4] === me.id || st[1] === "마을 종") && dist(st[2], st[3], t.x, t.y) < fogR);   // 재미 시험: r34 175일째 안개에 집 25m 밖 구리돌 → 길 잃음 → 집 쪽 → 안 잃음 → 다시 구리돌을 1초마다 → 대상이 헤맬 곳이어도 미룬다
  if (S.pos && S.wx && S.wx.fog && (me.fogLost || (GUIDE.target && fogFar(GUIDE.target))) && !(cur && ["fogfish", "fogbell"].includes(cur.id)) && GUIDE.target && (dist(GUIDE.target.x, GUIDE.target.y, S.pos.x, S.pos.y) > 10 || Date.now() - (GUIDE.fogHoldT || 0) < 30000)) {   // 안개에 길을 잃었다: 먼 일은 미루고 집 쪽으로   // 재미 시험 137: 10m 안 짐승이면 쫓고 멀어지면 집으로를 1~3초마다 번갈아 집에서 점점 멀어졌다 → 한 번 걸리면 30초는 집 쪽
    const h = homeStruct(); if (h) { GUIDE.fogHoldT = GUIDE.fogHoldT && Date.now() - GUIDE.fogHoldT < 30000 ? GUIDE.fogHoldT : Date.now(); GUIDE.target = { x: h[2], y: h[3] + 2, kind: "spot", strict: true }; nightWait = false; farmHow = "안개가 짙다. 집·불에서 멀리 가면 길을 잃는다. 안개가 걷힐 때까지 집 곁에서 기다리자"; craftName = null; sub = null; }
  }
  if (S.pos && S.wx && S.wx.heat === 2 && ((me.heat || 0) > 50 || (GUIDE.heatRest && (me.heat || 0) > 10))) {   // 불볕더위: 더위가 쌓이면 나무 그늘에서 식히고 물을 마신다
    GUIDE.heatRest = true;
    const tr = nearestRes("tree", 1, 60);
    if ((me.heat || 0) > 40 && me.inv["물 토기"]) GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "물 토기 마시기" };
    else if (me.safe !== "shelter" && tr) GUIDE.target = { x: tr.x + 1.0, y: tr.y + 0.8, kind: "spot", strict: true };
  } else GUIDE.heatRest = false;
  if (S.pos && (S.ls || []).length) {   // 산사태: 흙이 굴러 내리면 묻힐 자리 밖으로 (벼랑 반대쪽)
    const ls = S.ls.find((q) => !q[3] && dist(q[0], q[1], S.pos.x, S.pos.y) < q[2] + 4);
    if (ls) { const d = Math.max(dist(ls[0], ls[1], S.pos.x, S.pos.y), 0.5), ax = (S.pos.x - ls[5]) || 0.01, ay = (S.pos.y - ls[6]) || 0.01, ad = Math.hypot(ax, ay); GUIDE.target = { x: ls[0] + ax / ad * (ls[2] + 7), y: ls[1] + ay / ad * (ls[2] + 7), kind: "spot", strict: true }; nightWait = false; }
  }
  if (S.pos && (me.avaBuried || 0) > 0) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true, want: "눈 헤치기" }; farmHow = "눈에 파묻혔다! 눈을 헤쳐 빠져나오자"; craftName = null; nightWait = false; }   // 435장 눈사태
  else if (S.pos && (me.avaNear || []).length) { const q = me.avaNear[0]; GUIDE.target = { x: q[2] + 1, y: q[3], kind: "spot", strict: true, want: "파내기" }; farmHow = `${q[1]}이(가) 눈에 묻혔다! 얼른 파내자`; craftName = null; nightWait = false; }
  if (S.pos && S.wx && S.wx.w === "storm" && me.safe === "shelter" && GUIDE.target && (() => { const R = ((S.balance || {})["bolt.splash"] ?? 3.5) + 1.5, t = GUIDE.target; const bx = t.x / 20 | 0, by = t.y / 20 | 0; for (let i = bx - 1; i <= bx + 1; i++) for (let j = by - 1; j <= by + 1; j++) for (const r of S.buckets.get(i + "," + j) || []) if (r.kind === "tree" && dist(r.x, r.y, t.x, t.y) < R) return true; return false; })()) {   // 천둥 칠 땐 집 안에서 나무 곁 일로 나서지 않는다 (run34 228일째: 창고 자리를 찾아 집과 나무 곁을 오가다 벼락, 체력 100→55)
    GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true }; farmHow = "천둥이 운다. 나무 곁 일은 비가 그친 뒤에 하고 집 안에서 기다리자"; craftName = null; sub = null;
  }
  if (S.pos && S.wx && S.wx.w === "storm" && me.safe === "shelter" && GUIDE.target && !GUIDE.craft && dist(GUIDE.target.x, GUIDE.target.y, S.pos.x, S.pos.y) > 12 && (stormTreeAt(GUIDE.target.x, GUIDE.target.y) || (() => { const t = GUIDE.target, L = dist(t.x, t.y, S.pos.x, S.pos.y); for (let k = 3; k < L; k += 2) if (stormTreeAt(S.pos.x + (t.x - S.pos.x) * k / L, S.pos.y + (t.y - S.pos.y) * k / L)) return true; return false; })())) {   // 재미 시험 129: r34 열두째 223일째 뇌우에 집 문턱에서 "강아지 찾으러 가 보자"(나무 사이 240m)와 "나무 곁을 떠나 집 안으로"를 오감 → 집 안이면 비가 그칠 때까지 머문다
    GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true }; farmHow = "천둥이 운다. 나무 사이로 나서지 말고 비가 그칠 때까지 집 안에서 기다리자"; craftName = null; sub = null;
  }
  if (S.pos && S.wx && S.wx.w === "storm" && me.safe !== "shelter") {   // 벼락: 폭우엔 큰 나무 곁에 서 있지 않는다 (run30: 밭 곁 나무 밑에서 일하다 벼락 세 번 맞아 죽음)
    const R = ((S.balance || {})["bolt.splash"] ?? 3.5) + 1.5;
    const treeAt = (x, y) => { let best = null, bd = R; const bx = x / 20 | 0, by = y / 20 | 0; for (let i = bx - 1; i <= bx + 1; i++) for (let j = by - 1; j <= by + 1; j++) for (const r of S.buckets.get(i + "," + j) || []) { if (r.kind !== "tree") continue; const d = dist(r.x, r.y, x, y); if (d < bd) { bd = d; best = r; } } return best; };
    const pathTree = (t) => { const L = dist(t.x, t.y, S.pos.x, S.pos.y); if (L < R + 3) return null; for (let k = 3; k < L; k += 2) { const tr = stormTreeAt(S.pos.x + (t.x - S.pos.x) * k / L, S.pos.y + (t.y - S.pos.y) * k / L); if (tr) return true; } return null; };   // 재미 시험: r34 169일째 뇌우에 사냥감까지 곧은 길이 큰 나무 곁을 지나 "나무에서 떨어지자"와 1초마다 오감 → 길이 나무 곁을 지나도 기다린다
    const h = homeStruct(), tHere = treeAt(S.pos.x, S.pos.y), tGo = GUIDE.target && (treeAt(GUIDE.target.x, GUIDE.target.y) || pathTree(GUIDE.target));
    if (tHere || tGo) {
      if (h && dist(h[2], h[3], S.pos.x, S.pos.y) < 40) { GUIDE.target = { x: h[2], y: h[3], kind: "spot", strict: true }; farmHow = "천둥이 운다! 나무 곁을 떠나 집 안으로"; }
      else if (tHere) { const d = Math.max(dist(tHere.x, tHere.y, S.pos.x, S.pos.y), 0.3); GUIDE.target = { x: tHere.x + (S.pos.x - tHere.x) / d * (R + 2), y: tHere.y + (S.pos.y - tHere.y) / d * (R + 2), kind: "spot", strict: true }; farmHow = "천둥이 운다! 큰 나무에서 떨어지자"; }
      else { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true }; farmHow = "천둥이 운다. 나무 밑으로 가지 말고 비가 그치길 기다리자"; }   // 재미 시험 125: strict 없어 기다리는 동안 곁 줍기를 눌러 꽉 찬 가방에 "더 들 수 없다" 38번
      nightWait = false;
    }
  }
  if (S.pos && (S.sn || []).length) {   // 독사: 지팡이가 있으면 잡고, 없으면 뱀 곁(가던 곳 포함)에서 물러선다
    const sn = S.sn.map((q) => [q, dist(q[1], q[2], S.pos.x, S.pos.y)]).sort((a, b) => a[1] - b[1])[0];
    const tq = GUIDE.target && S.sn.find((q) => dist(q[1], q[2], GUIDE.target.x, GUIDE.target.y) < 3);
    if (me.inv["지팡이"] && sn[1] < 12) GUIDE.target = { x: sn[0][1], y: sn[0][2], kind: "spot", want: "독사 잡기" };
    else if (sn[1] < 4 || tq) { const q = sn[1] < 4 ? sn[0] : tq, d = Math.max(dist(q[1], q[2], S.pos.x, S.pos.y), 0.01); GUIDE.target = { x: S.pos.x + (S.pos.x - q[1]) / d * 4, y: S.pos.y + (S.pos.y - q[2]) / d * 4, kind: "spot", strict: true }; }
  }
  if (cur.id === "dream" && me.safe === "fire" && !m.night && m.dusk != null && m.dusk < 600 && GUIDE.target && S.pos && dist(GUIDE.target.x, GUIDE.target.y, S.pos.x, S.pos.y) > 20) GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true };   // 재미 시험 127: r34 열두째 219일째 꿈 단계에 이웃 모인 불가에 있다가 "집 곁에 있자"로 60m 불 없는 풀 천막에 가서 자 체온 97→33 → 해 질 녘 꿈 단계는 불가에 머문다
  let duskHold = false;   // 해 지기 전에 다녀올 수 없는 먼 곳이면 내일로 (멀리 사냥 갔다 길에서 밤을 맞지 않게)
  if (!nightWait && !m.night && m.dusk != null && GUIDE.target && S.pos && (backTo || backF) && !(cur.id === "dream" && me.safe === "fire")) {
    const bt = backTo && !coldTent, bx = bt ? backTo[2] : backF[1], by = bt ? backTo[3] : backF[2], far = dist(GUIDE.target.x, GUIDE.target.y, bx, by);
    if (far > 20 && (far + dist(GUIDE.target.x, GUIDE.target.y, S.pos.x, S.pos.y)) / 2.5 + 150 > m.dusk) { GUIDE.target = { x: bx, y: by, kind: "spot", strict: true }; duskHold = true; }
  }
  { const h = homeStruct(), roof = h ? ((h[5] || {})["지붕"] ?? 100) : 100;   // 이엉: 어느 장에서든 지붕이 새면 낮에 손본다 (재료가 있을 때만)
    if (h && S.pos && !m.night && !nightWait && (cur.ch || 1) !== 85 && roof < ((S.balance || {})["thatch.leak"] ?? 40) && !duskHold) {
      if (me.inv["이엉"]) { GUIDE.target = { x: h[2], y: h[3], kind: "struct", want: "이엉" }; farmHow = `지붕이 샌다 (${Math.round(roof)}). 이엉을 잇자`; craftName = null; sub = null; }
      else if (canCraft("이엉")) { sub = "이엉"; farmHow = `지붕이 샌다 (${Math.round(roof)}). 이엉을 엮자`; }
      else if (roof < 20 && !bagFull(me)) {   // 지붕이 다 삭았는데 재료가 없다: 마른풀·끈부터 (run33: 지붕 0인 나무집에서 겨울밤 얼어 죽을 뻔)
        const stHas = (it) => myStructs().some((x) => x[1] === "창고" && ((x[5] || {})[it] || 0) > 0 && dist(x[2], x[3], h[2], h[3]) < 80);   // 재미 시험 91: 창고에 마른풀 31·끈 6을 두고 들판에서 뜯었다 → 창고 것부터 꺼낸다
        const gs = (me.inv["마른풀"] || 0) < 6 && (stHas("마른풀") ? nextStepFor("마른풀") : null), gr = (gs && gs.target) || ((me.inv["마른풀"] || 0) < 6 && nearestRes("grass", 1, 150));
        if (gr) { GUIDE.target = gr; craftName = null; sub = null; farmHow = `지붕이 다 삭았다 (${Math.round(roof)}). 이엉 엮을 마른풀을 ${gr.kind === "struct" ? "창고에서 꺼내자" : "뜯자"} (${me.inv["마른풀"] || 0}/6)`; }
        else if (!me.inv["끈"] && stHas("끈") && (nextStepFor("끈").target || {}).kind === "struct") { GUIDE.target = nextStepFor("끈").target; craftName = null; sub = null; farmHow = "이엉을 묶을 끈을 창고에서 꺼내자"; }
        else if (!me.inv["끈"] && canCraft("끈")) { sub = "끈"; farmHow = "이엉을 묶을 끈부터 꼬자"; }
      }
      else if (roof < 20 && (me.inv["마른풀"] || 0) < 6) { const u = unloadTarget(me); if (u) { GUIDE.target = u; craftName = null; sub = null; farmHow = `지붕이 다 삭았다 (${Math.round(roof)}). 이엉 마른풀 들 자리를 만들게 덜 쓰는 것을 창고에 넣자`; } }   // run34 486일째: 가방이 지니는 것으로 차 마른풀 6을 못 듦
    }
  }
  const wfHeat = (S.balance || {})["wildfire.heat"] ?? 2.5, wfs = S.wf || [];   // 산불: 어느 장에서든 불길 속엔 서 있지 않는다 (물이 있으면 끼얹는다)
  const shkR = (S.balance || {})["shk.reach"] ?? 8, shkOk = !!me.inv["소화기"] && ((me.shkLeft || 0) > 0 || (me.inv["소금"] || 0) >= ((S.balance || {})["shk.salt"] ?? 2));
  if (S.pos && wfs.length && shkOk) {   // 소화기 (373장): 불길 몇 걸음 밖에서 뿜는다
    const near = wfs.slice().sort((a, b) => dist(a[1], a[2], S.pos.x, S.pos.y) - dist(b[1], b[2], S.pos.x, S.pos.y))[0], d = dist(near[1], near[2], S.pos.x, S.pos.y);
    if (d < shkR - 0.5 && d > wfHeat + 0.6) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "소화기", strict: true }; farmHow = "산불이다! 소화기 뿜기 (행동 단추)"; craftName = null; sub = null; }
    else if (d >= shkR - 0.5 && (cur.id === "shkuse" || d < 40)) { const k = Math.max(d, 0.01), stand = Math.min(shkR - 2, Math.max(wfHeat + 2, 5)); GUIDE.target = { x: near[1] + (S.pos.x - near[1]) / k * stand, y: near[2] + (S.pos.y - near[2]) / k * stand, kind: "spot", strict: true }; farmHow = "산불이다! 소화기가 닿는 데까지 다가가자"; craftName = null; sub = null; }
  }
  if (S.pos && wfs.length && (cur.ch || 1) !== 81 && !(shkOk && GUIDE.target && GUIDE.target.want === "소화기")) {
    const burn = wfs.find((f) => dist(f[1], f[2], S.pos.x, S.pos.y) < wfHeat + 0.6);
    if (burn && me.inv["물 토기"]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "불 끄기", strict: true }; farmHow = "산불이다! 물을 끼얹자"; craftName = null; sub = null; }
    else if (burn) { const d = Math.max(dist(burn[1], burn[2], S.pos.x, S.pos.y), 0.01); GUIDE.target = { x: S.pos.x + (S.pos.x - burn[1]) / d * 5, y: S.pos.y + (S.pos.y - burn[2]) / d * 5, kind: "spot", strict: true }; farmHow = "산불이다! 불길에서 물러서자"; craftName = null; sub = null; }
    else if (GUIDE.target && wfs.some((f) => dist(f[1], f[2], GUIDE.target.x, GUIDE.target.y) < wfHeat + 0.5)) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", strict: true }; farmHow = "그쪽은 산불이 타고 있다. 불이 잦아들 때까지 다른 일을 하자"; }
  }
  setCraftHint(sub || (ready ? craftName : null));
  GUIDE.craft = sub || (ready ? craftName : null);
  const ch = cur.ch || 1, chSteps = GUIDE_STEPS.filter((s) => (s.ch || 1) === ch);
  const idx = chSteps.indexOf(cur);
  let prog = "";
  if (cur.item && cur.n > 1) prog = ` <span class="gp">${Math.min(me.inv[cur.item] || 0, cur.n)}/${cur.n}</span>`;
  if (springProg) prog = ` <span class="gp">${springProg}</span>`;
  if (cur.id === "wood") { const f = nearFire(40, true); prog = ` <span class="gp">${Math.min(f ? Math.max(pileCount(f), Math.floor(f[3] / 90)) : 0, 4)}/4</span>`; }
  let how = cur.how;
  if (GUIDE.learn) how = `${GUIDE.learn} 만드는 법을 아직 모른다. 아는 사람 곁에서 "물어보기". 아무도 모르면 밤에 불 곁에서 잠들어 꿈에서 떠올리자`;
  if (GUIDE.learn && learnMiss) how = `${GUIDE.learn} 만드는 법은 아는 사람에게 묻거나 밤에 불 곁에서 꿈꾸자. 그동안 ${learnAhead ? learnAhead + " " : ""}재료 모으기: ` + learnMiss.map(([it, n, h]) => `${it} ${h}/${n}`).join(" · ");
  if (GUIDE.learn && learnIdle) how = `미리 해 둘 일은 다 했다. 불가에서 밤을 기다리자. 밤에 불 곁에서 잠들면 ${GUIDE.learn} 만드는 법이 꿈에 떠오를 수 있다 (낮에 지나가는 사람에게 물어봐도 된다)`;
  if (GUIDE.learn && S.askHelp) { const q = curPeople().find((q) => q[0] === S.askHelp); if (q) how = josa(`${q[5]}이(가) 먼저 거들어 달란다. ${GIFTS.some((it) => me.inv[it]) ? "먹을 것이나 땔감 하나를 건네자" : "열매나 나뭇가지를 구해 건네자"}`); }
  else if (GUIDE.learn && S.askHint && !(S.ask && S.ask[S.askHint.pid + ":" + GUIDE.learn])) how = `${GUIDE.learn} 만드는 법을 아는 사람이 있단다. 찾아가 물어보자`;
  if (bagHow && (GUIDE.learn || !craftName || miss.length)) how = bagHow;
  if (blockedHere) how = fireHow || blockedHere;
  else if (farFromField && canCraft("물독")) how = "재료가 모였다! 밭 곁으로 가서 물독을 놓자 (밭에서 7m 안이라야 물이 닿는다)";
  else if (craftName && canCraft(craftName)) how = `재료가 모였다! 만들기(${isTouch ? "위 버튼" : "C"})에서 ${craftName}`;
  else if (sub) how = `먼저 ${sub}부터 만들자 (만들기${isTouch ? "" : " C"})`;
  else if (cur.id === "light" && miss.length) how = (miss.some(([it]) => it === "활비비") ? "만들기에서 활비비를 만들자" : "불 붙일 도구가 없다. 부싯돌을 돌에 부딪쳐 불똥을 튀기자") + " · " + miss.map(([it]) => it).join(" · ");
  else if (cur.id === "prep" || cur.id === "prep9" || (cur.id === "icefish" && springHow)) how = springHow || cur.how;
  else if (farmHow) { how = farmHow; const noBeast = daytime && !GUIDE.target && !craftName && /짐승|사냥|생고기|사슴|토끼/.test(farmHow) && !animalTarget(["deer", "rabbit"]); if (noBeast) how = farmHow + " · 이쪽 강가엔 짐승이 안 보인다. 짐승이 돌아올 때까지 다른 일을 하자";   // 재미 시험: r34 174일째 "미끼로 쓸 생고기가 없다. 짐승을 잡자"에 대상이 없어 불가에 멍하니 (방아깨비만 27번)
    if (daytime && !GUIDE.target && !craftName && !trapNow && (noBeast || /(다른|하던) 일을? 하자|다른 일을 하며|물꼬를 지키며 다른 일/.test(farmHow)) && GUIDE_STEPS.some((s) => s !== cur && !GUIDE.done.has(s.id) && !GUIDE.defer.has(s.id) && !((GUIDE.waitDefer || {})[s.id] > Date.now()) && !s.event && !s.night && !s.late && inSeason(s))) (GUIDE.waitDefer = GUIDE.waitDefer || {})[cur.id] = Date.now() + 90000; }   // 재미 시험 29: "그동안 다른 일을 하자"인데 할 일을 안 알려 줘 그물 곁에서 다섯 시간 → 낮엔 다음 일을 먼저
  else if (cur.id === "spring" || cur.id === "thaw") how = springHow ? `${springHow} · ${seasonGoal(m, true)}` : seasonGoal(m);
  else if (nightWait) how = "밤이다. 불빛 밖 일은 날이 밝으면 하고, 지금은 눈을 붙여 두자 (꿈에서 발명이 떠오른다)";
  else if (duskHold) how = "곧 해가 진다. 멀리 가는 일은 내일 하고, 집 곁에 있자";
  else if (bagHow) how = bagHow;
  else if (miss.length && bagFull(me)) { how = "가방이 꽉 찼다. 창고에 덜어 두거나 남는 것을 내려놓자"; if (!GUIDE.target || Object.values(ITEM_RES).includes(GUIDE.target.kind) || GUIDE.target.kind === "grave") GUIDE.target = unloadTarget(me); }   // 재미 시험 72: 가방이 꽉 찬 채 떨어진 물건(grave) 줍기로 가서 "더 들 수 없다" 60번
  else if (miss.length && aheadName) how = `지금은 ${miss.map(([it]) => it).join("·")} 구할 길이 없다. 그동안 ${aheadName} 재료부터 모으자`;
  else if (miss.length) how = "재료 모으기: " + miss.map(([it, n, h]) => `${it} ${h}/${n}`).join(" · ");
  if (miss.length && !GUIDE.target && !sub && !aheadName && daytime && !trapNow && miss.some(([it]) => it === "생고기" || it === "가죽" || it === "뼈") && !animalTarget(["deer", "rabbit"])) {   // 재미 시험: 강 건너 짐승을 안 노리게 하자 "생고기 0/2"만 띄우고 불가에 멍하니 → 이쪽에 짐승이 없다고 알리고 낮엔 다음 일 먼저
    how = `이쪽 강가엔 짐승이 안 보인다 (헤엄쳐 건너면 몸이 언다). 짐승이 돌아올 때까지 다른 일을 하자 · ` + miss.map(([it, n, h]) => `${it} ${h}/${n}`).join(" · ");
    if (GUIDE_STEPS.some((s) => s !== cur && !GUIDE.done.has(s.id) && !GUIDE.defer.has(s.id) && !((GUIDE.waitDefer || {})[s.id] > Date.now()) && !s.event && !s.night && !s.late && inSeason(s))) (GUIDE.waitDefer = GUIDE.waitDefer || {})[cur.id] = Date.now() + 90000;
  }
  {   // 재미 시험: r34 174일째 "호랑이 가죽을 잃었다… 다음 덫을 놓자"처럼 갈 곳도 만들 것도 없는 안내에 낮 내내 불가에 멍하니 → 낮에 90초 넘게 그대로면 3분 미루고 다음 일 먼저
    const idle = daytime && !GUIDE.target && !GUIDE.fetch && !(craftName && canCraft(craftName)) && !sub && !trapNow && !cur.event && !/기다리|지키|자라|익|마르|눈을 붙|잠|밤|비가|그치|불어/.test(how);
    const sm = GUIDE.stall = GUIDE.stall || {}, now = Date.now(), st = sm[cur.id];   // 단계마다 따로 센다 (같은 장 다른 단계와 번갈아 떠도 끊기지 않게)
    if (!idle) delete sm[cur.id];
    else if (me.act) {}   // 하던 짓(줍기·먹기)은 멈춤 셈을 끊지 않는다
    else if (!st || now - st.last > 150000) sm[cur.id] = { t: now, last: now };
    else { st.last = now; if (now - st.t > 90000 && GUIDE_STEPS.some((s) => s !== cur && !GUIDE.done.has(s.id) && !GUIDE.defer.has(s.id) && !((GUIDE.waitDefer || {})[s.id] > now) && !s.event && !s.night && !s.late && inSeason(s))) { (GUIDE.waitDefer = GUIDE.waitDefer || {})[cur.id] = now + 180000; delete sm[cur.id]; } }
  }
  const dots = chSteps.map((s, i) => `<i class="${GUIDE.done.has(s.id) ? "on" : i === idx ? "now" : ""}"></i>`).join("");
  const gic = ((cur.id === "invent" || cur.id === "upgrade") && craftName) || cur.icon || cur.item || cur.craft || (cur.fire ? "__fire" : RES_ITEM[cur.res]) || "__hand";
  const missI = miss.map(([it]) => iconImg(it, "gmi")).join("");
  return `<div class="gt" title="${esc(cur.text)} · ${esc(how)}">${iconImg(gic, "gic")}${prog}${missI ? `<span class="gmiss">${missI}</span>` : ""}</div><div class="gd">${dots}</div>`;
}
// 겨울 채비 목표: 창고 먹을거리와 집 곁 장작더미 (관리자에서 바꿀 수 있게 balance 값이 오면 그것을 쓴다)
function springPrep(me) {
  if (!me) return {};
  const B_ = S.balance || {}, woodGoal = B_["guide.winter_wood"] ?? 24;
  let foodGoal = B_["guide.winter_food_days"] ?? 4;
  if (S.wx && S.wx.season === "겨울" && S.clockDay) { const sd = B_["time.season_days"] || 6, dy = (S.clockDay - 1) % (sd * 4) + 1; foodGoal = Math.max(1, sd * 3 + 1 - dy); }   // 겨울엔 봄까지 남은 날수만큼
  const h = homeStruct(), cap = B_["village.store_capacity"] || 100, mine = myStructs().filter((x) => x[1] === "창고");
  const st = mine.find((x) => storeRoom(x) > 0) || null;   // 꽉 찬 창고엔 더 못 넣는다 (run25: 뼈·씨앗으로 찬 창고 앞에서 열매만 따다 먹기를 되풀이)
  const at = h ? { x: h[2], y: h[3] } : S.pos;
  let f = null, bd = 60; for (const q of S.fires) { const d = dist(q[1], q[2], at.x, at.y); if (d < bd) { bd = d; f = q; } }
  const woodStore = !st && f && mine.find((x) => (x[5] || {})["장작"] || (x[5] || {})["나뭇가지"]);   // 재미 시험 64: r34 85일째 창고 100칸에 장작 16·가지 5가 차 있는데 장작더미는 비고, 창고를 하나 더 지으러 마른풀만 뜯었다 → 창고 땔감을 장작더미로 옮겨 자리를 낸다
  if (mine.length && !st && !woodStore && stockDays() < foodGoal && !GUIDE.craftName) GUIDE.craftName = "창고";   // 새 창고 지을 가지는 장작더미에 넣지 않게 (unloadTarget·bagSurplus가 본다)
  const food = stockDays(), wood = f ? (f[5]["장작"] || 0) + (f[5]["나뭇가지"] || 0) : 0;
  const storeBuild = mine.length && !st && !woodStore && food < foodGoal;   // 재미 시험 83: 새 창고 지을 가지를 주워 오면 땔감 쌓기가 장작더미에 넣어 버려 "못 짓는다"↔"집으로"를 수십 번 (r34 132일째) → 창고 지을 동안 가지는 들고 있는다
  const pileCarry = f && wood < woodGoal && (me.inv["장작"] ? "장작" : me.inv["나뭇가지"] >= 3 && !storeBuild ? "나뭇가지" : null);   // 재미 시험 63: r34 83일째 장작 4를 패면 가방이 차서 창고에 넣고 또 패기를 하루 내내, 장작더미는 4/24 그대로 → 땔감은 장작더미로
  if (pileCarry && (me.inv[pileCarry] >= 6 || (woodStore && me.inv[pileCarry] >= 1))) return { target: { x: f[1], y: f[2], kind: "fire", want: "장작더미에 " + pileCarry }, how: `땔감은 장작더미에 쌓자 (${wood}/${woodGoal})`, prog: `${wood}/${woodGoal}` };
  if (woodStore && !bagFull(me) && wood < woodGoal) { const it = woodStore[5]["장작"] ? "장작" : "나뭇가지"; GUIDE.fetch = [it, Math.min(woodStore[5][it], 8, woodGoal - wood)]; return { target: { x: woodStore[2], y: woodStore[3], kind: "struct", want: "만들 재료" }, how: `창고가 꽉 찼다. 창고의 ${it}을 장작더미로 옮겨 자리를 내자`, prog: `${wood}/${woodGoal}` }; }
  if (bagFull(me) && pileCarry) return { target: { x: f[1], y: f[2], kind: "fire", want: "장작더미에 " + pileCarry }, how: `가방이 꽉 찼다. 땔감은 장작더미에 쌓자 (${wood}/${woodGoal})`, prog: `${wood}/${woodGoal}` };
  if (bagFull(me)) { const u = unloadTarget(me); if (u) return { target: u, how: "가방이 꽉 찼다. 창고와 장작더미에 쌓아 두자", keep: storeBuild ? "창고" : null }; }
  if (mine.length && !st && food < foodGoal) return { craft: "창고", how: `창고가 꽉 찼다. 먹을거리 둘 창고를 하나 더 짓자 (${food}일치 / ${foodGoal}일치)`, prog: `${food}/${foodGoal}일` };
  if (st && food < foodGoal) {
    let ek = GUIDE.eveKeep ? 2 : 0; const spare = {}; for (const it of [...foods, "생고기"]) { const n = me.inv[it] || 0, k = it === "생고기" ? 0 : Math.min(ek, n); ek -= k; spare[it] = n - k; }   // 재미 시험 80: r34 125일째 저녁 "밤참 꺼내기"↔"겨울 먹을거리 넣기"를 두 시간 → 저녁엔 밤참 둘은 넣을 것으로 치지 않는다
    const has = [...foods, "생고기"].find((it) => spare[it] > 0);
    const t = has && (spare[has] >= 3 || !nearestRes("bush", 1, 120)) ? { x: st[2], y: st[3], kind: "struct", want: "먹을거리" } : nearestRes("bush", 1, 300) || (has ? { x: st[2], y: st[3], kind: "struct", want: "먹을거리" } : animalTarget(["deer", "rabbit"]));
    return { target: t, how: `겨울 먹을거리를 창고에 쌓자: ${food}일치 / ${foodGoal}일치 (구운 고기는 열매 세 개보다 배부르다)`, prog: `${food}/${foodGoal}일` };
  }
  if (f && wood < woodGoal) {
    const carry = me.inv["장작"] ? "장작" : me.inv["나뭇가지"] ? "나뭇가지" : null;
    const t = carry && (me.inv[carry] >= 4 || !nearestRes("tree", 1, 120)) ? { x: f[1], y: f[2], kind: "fire", want: "장작더미에 " + carry } : (() => { const r = nearestRes("tree", me.inv["돌도끼"] ? 2 : 1, 300); return r && me.inv["돌도끼"] ? Object.assign(r, { want: "장작" }) : r; })();
    return { target: t, how: `겨울 땔감을 장작더미에 쌓자 (${wood}/${woodGoal})`, prog: `${wood}/${woodGoal}` };
  }
  if (f && !f[4] && !lightMissing(me).length) return { target: fireTarget(f, me), how: "불이 꺼졌다. 다시 붙이자" };
  if (!st && !mine.length) { const ss = myStructs().length; return { target: null, how: ss ? "창고가 없다. 만들기에서 창고부터 짓자" : null }; }   // 재미 시험 54: 창고가 다 찼을 뿐인데(먹을거리는 넉넉) "창고가 없다"며 할 일 없이 서서 팔씨름만 청했다
  return { target: f ? { x: f[1] + 1.5, y: f[2] + 1.5, kind: "spot", strict: true } : null, how: "겨울 채비 끝! 불을 지키고 이웃을 돕자", ready: true };   // 할 일이 없으면 불가에서 (E가 창고 꺼내기를 되풀이하지 않게)
}
// 큰물: 불어난 강가 (자원 찾기·안내가 물속으로 데려가지 않게)
// 큰물 때 몸을 둘 곳: 물이 안 든 타는 불·내 집·열차 칸 가운데 가까운 곳
// 재미 시험 67: r34 92일째 소나기로 불어난 강 건너 집으로 곧장 걸어 물살에 휩쓸림, 재현에선 강가를 오가다 물살·벼락 → 낮에 강이 불었으면 건너편 일은 미루고 이쪽 물 밖·나무 없는 곳에서 기다린다 (hud 가 guideUpdate 뒤에 부른다)
function floodHold(m) {
  const f = (S.wx && S.wx.flood) || 0, t = GUIDE.target, me = S.me;
  if (f <= 0.5 || !t || !S.pos || !me || m.night || me.inv["떼배"] || me.inv["통나무배"] || t.x == null) return null;
  const side = (x, y) => (x < riverX(y) ? -1 : 1), my = side(S.pos.x, S.pos.y);
  if (side(t.x, t.y) === my && !floodedAt(t.x, t.y, 0)) return null;
  if (floodedAt(S.pos.x, S.pos.y, 0)) return null;   // 물살 속이면 위의 물 밖으로 안내가 먼저
  const dry = dryRefuge(200);
  if (dry && side(dry.x, dry.y) === my) GUIDE.target = dry;
  else {
    const treeNear = (x, y) => { const bx = x / 20 | 0, by = y / 20 | 0; for (let i = bx - 1; i <= bx + 1; i++) for (let j = by - 1; j <= by + 1; j++) for (const r of S.buckets.get(i + "," + j) || []) if (r.kind === "tree" && dist(r.x, r.y, x, y) < 6) return true; return false; };
    let spot = null; for (const k of [14, 20, 26, 34, 44]) for (const dy of [0, 8, -8, 16, -16]) { const y = S.pos.y + dy, x = riverX(y) + my * (riverW(y) / 2 + f + k); if (!spot && !treeNear(x, y) && cellAt(x, y) !== TERRAIN.w && cellAt(x, y) !== TERRAIN.c) spot = { x, y }; }
    GUIDE.target = Object.assign(spot || { x: riverX(S.pos.y) + my * (riverW(S.pos.y) / 2 + f + 14), y: S.pos.y }, { kind: "spot", strict: true });
  }
  setCraftHint(null);
  return `<div class="gt" title="강물이 불었다. 물이 빠질 때까지 건너지 말고 이쪽 물 밖에서 기다리자">${iconImg("__walk", "gic")}</div>`;
}
function dryRefuge(r) {
  if (!S.pos) return null; let best = null, bd = r;
  const take = (x, y, t) => { if (floodedAt(x, y, 0.5)) return; const d = dist(x, y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = Object.assign({ x, y }, t); } };
  for (const f of S.fires) if (f[4]) take(f[1], f[2], { kind: "fire" });
  for (const st of myStructs()) if (recipes[st[1]] && recipes[st[1]].home) take(st[2], st[3], { kind: "struct" });
  if (S.wreck) take(S.wreck[0], S.wreck[1], { kind: "spot", want: sleepWant(), strict: true });
  return best;
}
function floodedAt(x, y, margin = 0) { const f = (S.wx && S.wx.flood) || 0; return f > 0.3 && Math.abs(x - riverX(y)) < riverW(y) / 2 + f + margin; }
// 밤에 불빛 밖으로 나서야 할 때: 라이터가 있으면 횃불부터 만들어 붙인다 (호랑이는 횃불 든 사람을 덮치지 않는다)
function bridgeCrossTarget(br) {   // 다리 건너편 둑으로. 떠난 둑은 뭍에 있을 때만 정한다 (다리 한가운데를 넘자마자 되돌아서지 않게)
  const rx = riverX(br[3]), hw = riverW(br[3]) / 2;
  if (Math.abs(S.pos.x - rx) > hw || GUIDE.crossFrom == null || GUIDE.crossBr !== br[0]) { GUIDE.crossFrom = S.pos.x > rx ? 1 : -1; GUIDE.crossBr = br[0]; }
  const side = GUIDE.crossFrom, far = rx - side * (hw + 5), near = rx + side * (hw + 3);
  const onLine = Math.abs(S.pos.y - br[3]) < ((S.balance || {})["bridge.half"] ?? 1.6) - 0.3;
  return onLine || Math.abs(S.pos.x - rx) < hw ? { x: far, y: br[3], kind: "spot", strict: true } : { x: near, y: br[3], kind: "spot", strict: true };
}
// 밤 집 안이 식는데 모닥불 자리 재료가 하나 모자라다: 코앞(땅에 떨어진 것·곁 자원)에서 채운다. 멀면 횃불부터
function coldMatOn() { return !!(GUIDE.coldMatT && Date.now() - GUIDE.coldMatT < 15000); }
function coldFireMat(me, m) {
  if (!S.pos || bagFull(me)) return null;
  const mf = missingFor("모닥불 자리")[0]; if (!mf) return null;
  const ns = nextStepFor(mf[0]), t = ns && ns.target; if (!t || t.x == null) return null;
  const d = dist(t.x, t.y, S.pos.x, S.pos.y), dark = m.night || (m.dark || 0) > 0.6;
  if (d > 15) return null;
  if (dark && d > 2.5 && !((me.torch || 0) > 0)) { const nt = nightTorch(me); if (nt) { GUIDE.coldMatT = Date.now(); return nt; } if (d > 10 || (me.warmth > 8 && (S.tigers || []).some((tg) => tg[4] !== "trapped" && tg[4] !== "flee" && dist(tg[1], tg[2], S.pos.x, S.pos.y) < 45))) return null; }   // run34 389일째 새벽: 횃불 2개를 든 채 맨손으로 5m 창고에 나섰다 호랑이에게 한 번에 (8m → 2.5m). 재미 시험 43: 체온 25에 6m 무덤으로 가지 주우러 나섰다 맴돌던 호랑이에게 (체온 25→8: 체온 0에서도 체력이 다 닳기까지 버틸 틈이 있다)
  GUIDE.target = t; setCraftHint(null); GUIDE.coldMatT = Date.now();
  return `<div class="gt" title="집 안이 식어 간다. 곁에서 모닥불 자리 재료 ${mf[0]}부터 채우자">${iconImg("__moon", "gic")}${iconImg(mf[0], "gic")}</div>`;
}
// 밤에 먼 불로 어둠을 건너지 않고 곁에 모닥불 자리를 만든다: 만들 수 있으면 만들고, 모자란 재료가 60m 안에 있으면 그것부터 (run34 311일째 밤: 폭우에 풀 천막이 무너진 뒤 354m 밖 꺼진 불로 가다 호랑이)
function pitHere(me) {
  if (!S.pos) return null;
  if (canCraft("모닥불 자리")) { GUIDE.craft = "모닥불 자리"; setCraftHint("모닥불 자리"); return `<div class="gt" title="먼 불까지 어둠을 건너지 말고 여기에 모닥불 자리를 만들어 불을 피우자">${iconImg("__moon", "gic")}${iconImg("__fire", "gic")}</div>`; }
  const pn = (recipes["모닥불 자리"] || {}).need || {}, miss = Object.keys(pn).find((k) => (me.inv[k] || 0) < pn[k]), nsp = miss && nextStepFor(miss);
  if (nsp && nsp.target && dist(nsp.target.x, nsp.target.y, S.pos.x, S.pos.y) < 60) { GUIDE.target = nsp.target; setCraftHint(null); return `<div class="gt" title="먼 불까지 어둠을 건너지 말고 곁에서 ${miss}부터 모아 모닥불 자리를 만들자">${iconImg("__moon", "gic")}${iconImg(miss, "gic")}</div>`; }
  return null;
}
// 430장 일기장: 자기 전에 오늘 일기부터 (일기장과 먹이 있고 아직 안 썼으면)
function sleepWant() { const me = S.me, dk = (S.snaps[S.snaps.length - 1] || {}).dark || 0; return me && me.inv["일기장"] && me.inv["먹"] && !me.diaryToday && dk >= ((S.balance || {})["diary.dark"] ?? 0.3) ? "일기 쓰기" : "눈 붙이기"; }
function tigerLurkDark(me) {   // 어두운데 불빛 없이, 호랑이가 곁을 맴돈다 (run34 393일째)
  if (!S.pos || (me.torch || 0) > 0) return false;
  return (S.tigers || []).some((t) => t[4] !== "trapped" && t[4] !== "flee" && dist(t[1], t[2], S.pos.x, S.pos.y) < 45);
}
function nightTorch(me) {
  if (!((me.torch || 0) > 0) && me.inv["손전등"] && ((me.flashLeft || 0) > 0 || me.inv["전지"]) && S.pos) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "손전등 켜기", strict: true }; return `<div class="gt" title="어둠 속으로 나서기 전에 손전등을 켜자 (호랑이가 불빛을 꺼린다)">${iconImg("손전등", "gic")}</div>`; }   // 손전등 (375장)
  if ((me.torch || 0) > 0 || !((me.inv["라이터"] && (me.lighter || 0) > 0) || me.inv["성냥"]) || !S.pos) return null;   // run34 247일째: 가스 빈 라이터로 횃불을 붙이려 어둠 속에 서 있다 호랑이
  if (me.inv["횃불"]) { GUIDE.target = { x: S.pos.x, y: S.pos.y, kind: "spot", want: "횃불 붙이기", strict: true }; return `<div class="gt" title="어둠 속으로 나서기 전에 라이터로 횃불을 붙이자 (호랑이가 불빛을 꺼린다)">${iconImg("횃불", "gic")}</div>`; }
  if (canCraft("횃불")) { GUIDE.craft = "횃불"; setCraftHint("횃불"); return `<div class="gt" title="어둠 속으로 나서기 전에 횃불부터 만들자 (호랑이가 불빛을 꺼린다)">${iconImg("횃불", "gic")}</div>`; }
  return null;
}
const BI_STAGES = ["던지기", "한 발 뛰어 던지기", "발등에 얹어 차기", "무릎에 끼워 가기", "배에 얹어 가기", "어깨에 얹어 가기", "머리에 이고 가기"];   // 비석치기 (298장, biseok.py STAGES)
// 우체통 (330장): 가장 가까운 것
function mailboxNear(range = 150) { if (!S.pos) return null; let best = null, bd = range; for (const st of S.structs) if (st[1] === "우체통") { const d = dist(st[2], st[3], S.pos.x, S.pos.y); if (d < bd) { bd = d; best = st; } } return best; }
// 검은 바위 (328장 석탄): 캘 돌이 남은 가장 가까운 것
function coalRockNear(range = 80) {
  if (!S.pos || typeof isCoalRock !== "function") return null; let best = null, bd = range;
  const bx = S.pos.x / 20 | 0, by = S.pos.y / 20 | 0, k = Math.ceil(range / 20);
  for (let i = bx - k; i <= bx + k; i++) for (let j = by - k; j <= by + k; j++) for (const r of S.buckets.get(i + "," + j) || []) {
    if (!isCoalRock(r) || r.amt < 1 || underBuilt(r) || floodedAt(r.x, r.y, 3)) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
  return best ? { x: best.x, y: best.y, kind: "stone", id: best.id } : null;
}
// 고사목 (299장): 딱따구리가 쪼는 나무가 먼저, 아니면 가까운 고사목 (장작 팰 만큼 남은 것)
const KII_CROPS = ["볍씨", "씨앗", "보리", "메밀", "들깨"];   // 300장 키질
function deadTreeNear(range = 80) {
  if (!S.pos || typeof isDeadTree !== "function") return null; const dd = S.me && S.me.ddTree; let best = null, bd = range;
  const bx = S.pos.x / 20 | 0, by = S.pos.y / 20 | 0, k = Math.ceil(range / 20);
  for (let i = bx - k; i <= bx + k; i++) for (let j = by - k; j <= by + k; j++) for (const r of S.buckets.get(i + "," + j) || []) {
    if (!isDeadTree(r) || r.amt < 2 || underBuilt(r) || floodedAt(r.x, r.y, 3)) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y) - (dd && dd[0] === r.id ? 30 : 0); if (d < bd) { bd = d; best = r; } }
  return best ? { x: best.x, y: best.y, kind: "tree", id: best.id } : null;
}
// 솔가리 긁을 소나무 (296장): 오늘 긁지 않은 가장 가까운 소나무
function sgPine(range = 80) {
  if (!S.pos || (S.wx && ["rain", "storm"].includes(S.wx.w))) return null; const done = (S.me && S.me.sgDone) || []; let best = null, bd = range;
  const bx = S.pos.x / 20 | 0, by = S.pos.y / 20 | 0, k = Math.ceil(range / 20);
  for (let i = bx - k; i <= bx + k; i++) for (let j = by - k; j <= by + k; j++) for (const r of S.buckets.get(i + "," + j) || []) {
    if (!isPineTree(r) || done.includes(r.id) || underBuilt(r) || floodedAt(r.x, r.y, 3) || waspActive(r)) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; } }
  return best ? { x: best.x, y: best.y, kind: "tree", id: best.id, want: "솔가리 긁기" } : null;
}
// 굴렁쇠 굴릴 트인 들판: 둘레 120m에서 사방 20m가 들판·자갈인 가까운 곳 (292장)
function nearestOpen() {
  if (!S.pos) return null; const ok = (x, y) => { const c = cellAt(x, y); return c === TERRAIN.m || c === TERRAIN.g; };
  let best = null, bd = 1e9;
  for (let r = 10; r <= 120; r += 10) for (let k = 0; k < 12; k++) { const a = k / 12 * Math.PI * 2, x = S.pos.x + Math.cos(a) * r, y = S.pos.y + Math.sin(a) * r;
    if (!ok(x, y) || floodedAt(x, y, 3)) continue; let open = true; for (let q = 0; q < 4 && open; q++) { const b = q / 4 * Math.PI * 2; if (!ok(x + Math.cos(b) * 20, y + Math.sin(b) * 20)) open = false; }
    if (open && r < bd) { bd = r; best = { x, y, kind: "spot", strict: true }; } }
  return best;
}
function gravelSpot() {   // 가장 가까운 자갈밭 (부싯돌이 나는 땅). 북쪽 상류를 조금 더 쳐 준다
  if (!S.pos) return null; let best = null, bd = 1e9;
  for (let r = 40; r <= 1200; r += 40) { for (let k = 0; k < 24; k++) { const a = (k / 24) * TAU, x = S.pos.x + Math.cos(a) * r, y = S.pos.y + Math.sin(a) * r; if (cellAt(x, y) !== TERRAIN.g) continue; const d = r + (y > 760 ? 150 : 0); if (d < bd) { bd = d; best = { x, y, kind: "spot" }; } } if (best && bd < r) break; }
  return best;
}
// 재미 시험: r34 169일째 뇌우에 "나무에서 떨어지자"와 나무 곁 덤불·짐승("열매 따 먹자"·사냥)을 1~2초마다 오감 → 뇌우엔 큰 나무 곁 자원·짐승은 고르지 않는다
function stormTreeAt(x, y) {
  if (!(S.wx && S.wx.w === "storm")) return false;
  const R = ((S.balance || {})["bolt.splash"] ?? 3.5) + 2, bx = x / 20 | 0, by = y / 20 | 0;
  for (let i = bx - 1; i <= bx + 1; i++) for (let j = by - 1; j <= by + 1; j++) for (const r of S.buckets.get(i + "," + j) || []) if (r.kind === "tree" && dist(r.x, r.y, x, y) < R) return true;
  return false;
}
function nearestRes(kind, min = 1, range = 80) {
  if (!S.pos) return null; let best = null, bd = range;
  const bx = S.pos.x / 20 | 0, by = S.pos.y / 20 | 0, k = Math.ceil(range / 20);
  const boars = (S.animals || []).filter((a) => (a[1] === "boar" || a[1] === "bear") && !a[5] && dist(a[2], a[3], S.pos.x, S.pos.y) < range + 20), boarAt = (x, y) => boars.some((a) => dist(a[2], a[3], x, y) < (a[1] === "bear" ? 15 : 7));   // 재미 시험 57: 깨어 있는 반달곰 곁 풀·나무도 고르지 않는다 (곰 곁에서 끈 재료를 뜯다 네 대 맞음)
  const iceSide = S.wx && S.wx.thinIce && !(S.me && S.me.inv["장대"]) ? S.pos.x > riverX(S.pos.y) : null, overIce = (x, y) => iceSide !== null && (x > riverX(y)) !== iceSide;   // 재미 시험 41: 겨울 첫날 살얼음 강 건너 나무로 땔감 하러 가다 네 번 빠져 체온 98→0   // 재미 시험 30: 사흘째 덤불 곁 멧돼지에게 연달아 받혀 체력 30 → 멧돼지 곁 자원은 피한다
  for (let i = bx - k; i <= bx + k; i++) for (let j = by - k; j <= by + k; j++) for (const r of S.buckets.get(i + "," + j) || []) {
    if (r.kind !== kind || r.amt < min || underBuilt(r) || floodedAt(r.x, r.y, 3) || (kind === "tree" && waspActive(r)) || boarAt(r.x, r.y) || overIce(r.x, r.y) || (kind !== "tree" && stormTreeAt(r.x, r.y)) || (GUIDE.resBad && GUIDE.resBad.get(r.id) > Date.now())) continue; const d = dist(r.x, r.y, S.pos.x, S.pos.y); if (d < bd) { bd = d; best = r; }   // 말벌집 나무는 피한다 (204장)
  }
  if (best && bd < 1.8) {   // run34 359일째: 곁에 서서도 뜯기지 않는 풀(남의 움막 밑)을 7시간 바라보다 굶었다 → 15초 넘게 줄지 않으면 2분 동안 다른 데로
    const now = Date.now(), ra = GUIDE.resAt;
    if (!ra || ra.id !== best.id || ra.amt !== best.amt || (S.me && S.me.act)) GUIDE.resAt = { id: best.id, t: now, amt: best.amt };
    else if (now - ra.t > 15000) { (GUIDE.resBad = GUIDE.resBad || new Map()).set(best.id, now + 120000); GUIDE.resAt = null; return nearestRes(kind, min, range); }
  }
  return best ? { x: best.x, y: best.y, kind, id: best.id } : null;
}
// 처음 온 사람에게 조작법 한 줄 (한 번 움직이고 한 번 행동하면 사라진다)
const HOWTO = { moved: false, acted: false, shown: false };
function howtoUpdate() {
  const el = $("howto"); if (!el || !S.playing) return;
  let seen = false; try { seen = localStorage.getItem("seonsa.howto") === "1"; } catch (e) { /* 무시 */ }
  if (seen || (HOWTO.moved && HOWTO.acted)) { if (!el.classList.contains("hidden")) { el.classList.add("hidden"); try { localStorage.setItem("seonsa.howto", "1"); } catch (e) { /* 무시 */ } } return; }
  if (S.input.x || S.input.y || S.auto) HOWTO.moved = true;
  if (S.me && S.me.act) HOWTO.acted = true;
  const html = isTouch
    ? `<span class="${HOWTO.moved ? "ok" : ""}">${iconImg("__joy", "hic")}${iconImg("__walk", "hic")}</span><span class="${HOWTO.acted ? "ok" : ""}"><kbd>E</kbd>${iconImg("__hand", "hic")}</span>`
    : `<span class="${HOWTO.moved ? "ok" : ""}"><kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd>${iconImg("__walk", "hic")}</span><span class="${HOWTO.acted ? "ok" : ""}"><kbd>E</kbd>${iconImg("__hand", "hic")}</span>`;
  if (el.dataset.h !== html) { el.dataset.h = html; el.innerHTML = html; }
  el.classList.remove("hidden");
}
function guideCheer(st) { Snd.play && Snd.play("pick", 1); }
function setCraftHint(name) {
  const b = $("btnCraft"); if (!b) return;
  b.classList.toggle("nudge", !!name);
  if (name && !$("craft").classList.contains("hidden")) {
    const btn = $("craft").querySelector(`button[data-r="${name}"]`); if (btn) btn.classList.add("nudge");
  }
}

// 땅 위: 다음에 갈 곳에 작은 깃발 (대상 표시와 겹치면 안 그린다)
function drawGuideGround(toX, toY, sc, now) {
  const t = GUIDE.target; if (!t || !S.playing) return;
  const f = ctxActs[0] && ctxActs[0][3];
  if (f && dist(f.x, f.y, t.x, t.y) < 0.5) return;
  if (dist(t.x, t.y, S.pos.x, S.pos.y) < 2.2) return;
  const lift = t.kind === "tree" ? sc * 3.6 : t.kind === "fire" ? sc * 1.8 : t.kind === "person" ? sc * 2.8 : sc * 1.4;
  const x = toX(t.x), y = toY(t.y) - lift - Math.abs(Math.sin(now / 260)) * sc * 0.35;
  ctx.save();
  ctx.fillStyle = "#ffd36a"; ctx.strokeStyle = THEME.ink; ctx.lineWidth = 3; ctx.lineJoin = "round";
  ctx.beginPath(); ctx.moveTo(x, y + 12); ctx.lineTo(x - 11, y - 4); ctx.lineTo(x - 4, y - 4); ctx.lineTo(x - 4, y - 16); ctx.lineTo(x + 4, y - 16); ctx.lineTo(x + 4, y - 4); ctx.lineTo(x + 11, y - 4); ctx.closePath();
  ctx.fill(); ctx.stroke();
  ctx.restore();
}
// 화면 밖이면 가장자리에 방향 화살표
function drawGuideArrow(toX, toY, sc, now) {
  const t = GUIDE.target; if (!t || !S.playing) return null;
  const sx = toX(t.x), sy = toY(t.y);
  if (sx > 40 && sx < W - 40 && sy > 60 && sy < H - 40) return null;
  const a = Math.atan2(sy - H / 2, sx - W / 2), r = Math.min(W, H) / 2 - 46;
  const ax = W / 2 + Math.cos(a) * r, ay = H / 2 + Math.sin(a) * r;
  ctx.save(); ctx.translate(ax, ay); ctx.rotate(a);
  const bob = Math.sin(now / 200) * 3;
  ctx.fillStyle = "#ffd36a"; ctx.strokeStyle = THEME.ink; ctx.lineWidth = 3; ctx.lineJoin = "round";
  ctx.beginPath(); ctx.moveTo(16 + bob, 0); ctx.lineTo(-8 + bob, -12); ctx.lineTo(-3 + bob, 0); ctx.lineTo(-8 + bob, 12); ctx.closePath(); ctx.fill(); ctx.stroke();
  ctx.restore();
  const ic = iconCanvas(t.kind === "fire" ? "__fire" : t.kind === "person" ? "__chat" : t.kind === "animal" ? "가죽" : RES_ITEM[t.kind] || "__hand", 64);
  if (ic) ctx.drawImage(ic, ax - Math.cos(a) * 36 - 15, ay - Math.sin(a) * 32 - 15, 30, 30);
  if (S.pos) worldLabel(`${Math.round(dist(t.x, t.y, S.pos.x, S.pos.y))}m`, ax - Math.cos(a) * 36, ay - Math.sin(a) * 32 + 26, 18, "#fff1c9");
  return { a, fire: t.kind === "fire" };   // 불 방향 표시가 겹치지 않게 알려 준다
}
