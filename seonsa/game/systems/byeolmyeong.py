"""별명 (사백여든다섯째 장 "별명").

- 주민은 내가 한 일을 보고 별명을 붙여 부른다. 깨어 있는 주민이 곁(B["nick.r"]m)에 있을 때 하루 한 번 새 별명이 붙는다.
  - 해낸 일(NICKS 표: 기록 이름·문턱)마다 별명 하나. 여럿이면 가장 이름난(값/문턱이 큰) 것부터.
  - "호랑이 잡은 ○○", "월척 낚은 ○○", "인심 좋은 ○○"... 이름표 앞에 붙어 모두에게 보인다 (wx "nicks").
- 나쁜 별명도 있다 (이투성이·덜렁이·손버릇 나쁜). 붙으면 B["nick.bad_days"]일 동안 떼지 못한다.
- 얻은 별명은 모아 두고, 그중 하나를 골라 불러 달랄 수 있다 (nick_wear{i}).
- 새 좋은 별명이 붙으면 작은 기쁨 B["nick.joy"]초.
- 기록: nick, nicks(목록), nick_day, nick_lock, nick_wears.
"""
from ..config import B
from ..terrain import dist

# (기록 이름, 문턱, 별명, 나쁜가, 주민이 하는 말)
NICKS = (
    ("nights", 7, "이레를 버틴", False, "이레를 버텼다지? 이제 어엿한 이 땅 사람이네."),
    ("nights", 30, "한 달 버틴", False, "벌써 한 달을 살아 냈구먼."),
    ("nights", 100, "백 밤 버틴", False, "백 밤을 버틴 사람은 처음 보네."),
    ("kills", 1, "호랑이 잡은", False, "호랑이를 잡았다며! 온 마을이 그 얘기뿐이야."),
    ("wc_big", 1, "월척 낚은", False, "한 자 넘는 놈을 낚았다면서?"),
    ("fish_caught", 40, "고기잡이", False, "강가에 가면 늘 당신이 있더라."),
    ("hunts", 10, "사냥꾼", False, "사냥 솜씨가 보통이 아니야."),
    ("harvests", 15, "농사꾼", False, "밭이 늘 푸르더군."),
    ("bk_shares", 3, "인심 좋은", False, "바구니째 나눠 주는 사람은 당신뿐이야."),
    ("plc_named", 2, "이름 짓는", False, "그 땅 이름들, 다 당신이 지었다며?"),
    ("rdl_right", 5, "척척박사", False, "내 수수께끼를 다 맞히다니."),
    ("ssireum_wins", 3, "천하장사", False, "씨름판에서 당할 사람이 없어."),
    ("race_wins", 2, "날쌘돌이", False, "바람보다 빠르더라."),
    ("sing_wins", 2, "꾀꼬리", False, "노랫소리가 아직 귀에 맴돌아."),
    ("letters_sent", 5, "편지쟁이", False, "또 편지 쓰는구먼."),
    ("fb_planted", 5, "꽃 가꾸는", False, "꽃밭 앞을 지나면 기분이 좋아져."),
    ("books_written", 1, "글쟁이", False, "책을 썼다며? 대단하네."),
    ("baby_born_n", 1, "아기 키우는", False, "아기는 잘 크지?"),
    ("jtg_cross", 3, "줄광대", False, "줄 위에서 춤추는 걸 봤어."),
    ("jdr_finds", 3, "종달이", True, "봄 풀밭에선 하늘을 보다가 풀끝을 봐. 둥지는 내린 데가 아니야."),
    ("nsg_seen", 3, "살금살금", True, "강가에선 꼭 까치발로 걸어. 남생이 놀랄까 봐."),
    ("hds_seen", 3, "해 질 녘 나무 밑", True, "해 질 녘이면 늘 큰 나무 밑에 꼼짝 않고 서 있어. 하늘다람쥐 기다린대."),
    ("nru_left", 3, "노루 지킴이", True, "풀숲에서 노루 새끼를 봐도 절대 안 만진대. 어미가 온다고."),
    ("mkg_duets", 3, "맹꽁이", True, "비 오는 밤이면 논둑에 쪼그려 앉아 맹꽁이랑 맹꽁맹꽁 주고받는대."),
    ("sss_wins", 3, "손뼉 장단꾼", True, "그 사람이랑 쎄쎄쎄 하면 끝이 안 난대. 장단을 한 번 보면 다 외운다나."),
    ("gml_made", 2, "갈옷쟁이", True, "그 집은 여름마다 땡감 물을 들여 갈옷을 지어 입는대. 땀 냄새가 하나도 안 난다나."),
    ("tkg_wins", 3, "택견꾼", True, "그 사람 품밟기 하는 거 봤어? 멧돼지가 들이받아도 휙 틀어 피한대."),
    ("mbg_wins", 3, "물방개 도사", True, "그 사람이 토기를 톡 치면 물방개가 꼭 고른 칸으로 들어간대. 물방개랑 말이 통하나 봐."),
    ("dmn_wins", 3, "동대문 빠꼼이", True, "동대문 놀이만 하면 문 닫히기 직전에 쏙 빠져나간대. 한 번도 안 갇힌다나."),
    ("htt_cleared", 3, "후투티 밭", True, "그 집 밭엔 후투티가 와서 땅강아지를 다 잡아 준대. 주인이 멀찍이 비켜 준다나."),
    ("sdk_looks", 3, "쏙독새 지킴이", True, "그 사람은 여름밤마다 풀밭에 쪼그려 앉아 쏙독새를 본대. 알 밟을까 봐 까치발로 다닌다나."),
    ("prs_seen", 3, "파랑새 본 사람", True, "그 사람은 파랑새를 몇 번이나 봤대. 그래서 그렇게 복이 많은가."),
    ("yss_wins", 3, "연싸움 장수", True, "정월에 그 사람이랑 연싸움 붙으면 백이면 백 줄이 끊긴대."),
    ("ltt_saves", 3, "땡 대장", True, "얼음땡 하면 그 사람이 얼어붙은 애들을 다 땡! 해서 살려 줘."),
    ("chs_looks", 5, "장독대 채송화", True, "그 집 장독대엔 채송화가 다닥다닥 폈더라. 할머니 집 같아."),
    ("gkr_gives", 3, "달걀 꾸러미", True, "그 사람한테 달걀 꾸러미 받아 봤어? 하나도 안 깨지고 줄줄이 들었더라."),
    ("tbg_heard", 5, "뜸부기 동무", True, "아침저녁 논둑에 가만히 서 있는 사람 봤어? 뜸부기 소리 듣는 거래."),
    ("hwn_harvests", 3, "황새 풍년", True, "그 집 밭은 황새 둥지 곁이라 해마다 풍년이래. 황새가 복을 물어 온다나."),
    ("pss_wins", 6, "풀싸움 장사", True, "풀싸움만 하면 꽃대가 안 끊어진대. 이웃마다 당기는 버릇을 다 꿰고 있다나."),
    ("yuy_wins", 5, "날쌘돌이", True, "여우 놀이만 하면 아무도 못 잡는대. 살았다 소리에 바람처럼 내뺀다나."),
    ("tjj_plants", 3, "탱자 울타리", True, "밭마다 탱자 울타리를 둘렀대. 토끼가 그 밭은 쳐다도 안 본다나."),
    ("ppk_fledges", 3, "둥지 지킴이", True, "해마다 덤불 속 뱁새 둥지를 처음부터 끝까지 지켜본대. 새들도 그 사람은 안 무서워한다나."),
    ("kkj_wins", 5, "꼬리잡기 대장", True, "꼬리잡기만 했다 하면 꼬리를 덥석 잡는대. 길목을 기가 막히게 막는다나."),
    ("bcj_wins", 3, "씨 뱉기 장수", True, "버찌 씨를 뱉으면 저 멀리까지 날아간대. 아무도 못 이긴다나."),
    ("omj_cups", 5, "오미자 화채", True, "여름이면 꼭 오미자 화채를 타 마신대. 분홍빛이 참 곱다나."),
    ("mgw_nights", 6, "모과 방", True, "그 집 방에 들어서면 모과 향이 은은하대. 머리맡에 늘 모과를 둔다나."),
    ("sso_cups", 6, "산수유 차", True, "겨우내 산수유 차를 달고 산대. 그래서 고뿔 한 번 안 걸린다나."),
    ("gni_byes", 1, "고니 벗", True, "봄이 오면 고니 떼가 그 사람 머리 위를 한 바퀴 돌고 간대. 겨우내 여울목에서 모이를 줬다나."),
    ("yci_nights", 6, "여치 머리맡", True, "그 집 머리맡엔 여치집이 매달려 밤새 찌르르 운대. 그래서 그 사람 잠이 그렇게 달대."),
    ("csd_caught", 12, "참새 할배", True, "겨울이면 그 사람이 마당에 소쿠리를 받쳐 놓고 숨어 있대. 줄을 당기는 때가 기가 막혀서 한 번에 너덧 마리씩 잡는대."),
    ("ckk_sober", 3, "해장 선수", True, "술자리 다음 날이면 다들 그 집으로 간대. 보랏빛 칡꽃 차 한 잔이면 술이 싹 깬대."),
    ("kmj_eaten", 10, "보랏빛 혀", True, "늦여름이면 그 사람 혀가 늘 보랏빛이래. 까마중 익는 날을 어찌나 잘 아는지."),
    ("gub_found", 20, "굼벵이 부자", True, "그 집 두엄 더미엔 굼벵이가 바글바글하대. 그 집 닭은 알을 쑥쑥 낳고, 그 사람 낚싯대엔 물고기가 줄줄이 문대."),
    ("slg_saves", 4, "솔개 쫓는 이", True, "하늘에 솔개 그림자만 돌면 그 사람이 어디선가 달려와 훠이훠이 한대. 그 동네 병아리는 다 그 사람 덕에 컸대."),
    ("kwr_made", 5, "꽈리 손", True, "그 사람 손끝이 얼마나 야무진지 꽈리를 하나도 안 터뜨리고 속을 뺀대. 저녁마다 꽈르륵 소리가 난대."),
    ("tgj_caught", 5, "땅강아지 손", True, "비만 그치면 그 사람이 밭에 쪼그려 앉아 땅강아지를 잡는대. 그 집 밭엔 두더지도 안 꼬인대."),
    ("hrs_fish", 5, "노을 낚시꾼", True, "하루살이 떼 뜨는 저녁이면 그 사람이 강가에서 물고기를 줄줄이 낚는대."),
    ("sdu_scrubs", 6, "반들 그릇", True, "그 집 그릇은 쇠뜨기로 닦아서 늘 반들반들하대. 그 집 밥 먹고 배탈 난 사람이 없대."),
    ("mdb_falls", 5, "말뚝 와르르", True, "그 사람이 말뚝박기 하면 말이 꼭 무너진대. 그래서 다들 데굴데굴 웃는대."),
    ("mdb_holds", 8, "날쌘 말뚝", True, "말뚝박기 하면 사뿐히 올라타는데 말이 끄떡없대."),
    ("dgr_cups", 5, "둥굴레 찻집", True, "그 집에 가면 늘 구수한 둥굴레 차 냄새가 난대."),
    ("ppb_shared", 6, "삐비 언니", True, "봄이면 띠밭에서 삐비를 뽑아 동네 사람들한테 하나씩 나눠 준대."),
    ("gjb_lands", 10, "새 손바닥", True, "그 사람이 손만 내밀면 곤줄박이가 내려앉는대. 새들이 다 아는 사람이래."),
    ("hms_friends", 3, "할미새 동무", True, "강가 할미새랑 꽁지 까딱 놀이를 한대. 새가 그 사람만 보면 쪼르르 온대."),
    ("ekg_heals", 5, "엉겅퀴 손", True, "다치면 그 사람한테 가 봐. 엉겅퀴 잎을 찧어 붙여 피를 멎게 해 준대."),
    ("sgj_taps", 12, "소금쟁이 꾼", True, "물낯을 톡톡 치면 소금쟁이가 몰려온대. 그 사람 앞에선 소금쟁이도 속는대."),
    ("gts_songs", 5, "굴뚝새 집", True, "그 집 처마엔 겨울마다 굴뚝새가 산대. 아침마다 노래를 들려준대."),
    ("jlg_picks", 4, "길섶", True, "그 사람 따라가면 길이 나. 질경이 뜯으면서 다니거든."),
    ("sbs_looks", 5, "샛별", True, "그 사람은 샛별 보고 일어난대. 닭보다 먼저."),
    ("gjc_sleeps", 3, "국화 향", True, "그 사람 곁에선 늘 국화 냄새가 나. 구절초 차를 달고 산대."),
    ("tkc_looks", 2, "눈 점쟁이", True, "가을마다 때까치 꼬치를 보고 겨울 눈을 맞힌대. 그 사람이 넉가래 만들면 눈 많은 해야."),
    ("wng_pairs", 3, "원앙", True, "강가에 원앙 보러 갈 땐 꼭 누구랑 같이 간대. 혼자는 안 간대."),
    ("akh_done", 1, "바위쟁이", True, "마을 곁 바위 벽 봤어? 그 사람 이야기가 다 새겨져 있어."),
    ("cgr_dry", 3, "청개구리", True, "그 사람이 지붕 밑으로 들어가면 곧 비가 와. 개구리 말을 알아듣는대."),
    ("pgs_plays", 5, "소꿉 대장", True, "풀각시만 들면 누구랑이든 소꿉놀이를 한대. 다 큰 어른이."),
    ("mso_shared", 4, "미숫가루 아저씨", True, "땀 흘리는 사람만 보면 미숫가루를 한 사발씩 타 준대. 여름엔 그 사람 곁에 가 있어."),
    ("wsk_spread", 3, "달 그림자 선생", True, "월식 때 다들 무서워하는데, 그 사람한테 배운 사람들은 하나도 안 무서워해."),
    ("agw_caught", 5, "개미귀신 낚시꾼", True, "여름이면 처마 밑에 쭈그려 앉아 풀줄기로 개미귀신을 낚는대. 다 큰 어른이."),
    ("dbn_laughs", 3, "도깨비바늘 장난꾸러기", True, "가을이면 등 조심해. 언제 붙였는지도 모르게 도깨비바늘을 붙이고 깔깔댄대."),
    ("hlm_sprays", 3, "할미꽃 약쟁이", True, "그 집 밭엔 진딧물이 안 붙어. 봄마다 할미꽃 뿌리를 달여 뿌린대."),
    ("eur_shared", 4, "으름 언니", True, "가을이면 숲에서 으름을 따다 하나씩 나눠 줘. 씨 뱉기는 못 이겨."),
    ("bje_caught", 3, "장어 손", True, "비 오는 밤이면 강가에 나가 맨손으로 장어를 잡아 온대. 손에 짚을 칭칭 감고."),
    ("gmt_hongsi", 12, "홍시 장대", True, "가을이면 장대 끝에 망태기 달고 다녀. 홍시 하나 안 터뜨린대."),
    ("dbg_saved", 500, "둠벙 지기", True, "가물어도 그 집 밭만 파래. 웅덩이 하나로 여름을 난대."),
    ("eun_caught", 20, "여울 낚시꾼", True, "여름 내내 여울에 서 있어. 은어로 은어를 낚는대. 몸에서 수박 냄새가 나."),
    ("mae_snow", 2, "탐매객", True, "눈 오는 날이면 매화 찾아 산을 헤맨대. 꽃 한 송이 보려고 그 추위에."),
    ("drp_picks", 8, "두릅 귀신", True, "봄만 되면 산을 훑어. 어느 덤불이 두릅나무인지 눈 감고도 안대."),
    ("mnr_cuts", 6, "미나리꽝 단골", True, "봄만 되면 바짓가랑이 걷고 강가에 서 있어. 거머리도 안 무서워해."),
    ("knm_grown", 3, "콩나물 시루", True, "방구석 시루에서 늘 물 떨어지는 소리가 난대. 하루 두 번 꼬박꼬박."),
    ("dam_stones", 60, "돌담 쌓는 사람", True, "주머니에 늘 돌이 들어 있어. 길에서 둥근 돌만 보면 줍는대."),
    ("goo_honks", 3, "거위 대장", True, "그 집 닭장엔 거위가 산대. 밤에 여우가 얼씬만 해도 온 동네가 깨."),
    ("pil_nights", 30, "베개 장수", True, "메밀 베개만 베면 업어 가도 모른대. 베개 속 가는 날이 그 집 잔칫날이래."),
    ("pch_looks", 5, "복사꽃 손님", True, "봄마다 복숭아나무 밑에 앉아 있대. 무릉도원에서 왔냐고들 해."),
    ("slk_deer", 5, "사슴 동무", True, "해 질 녘마다 바위에 소금을 놓는대. 사슴이 그 사람 냄새를 안다나."),
    ("eol_ices", 5, "얼음골 지기", True, "한여름에 얼음을 들고 다녀. 어디서 났냐 물으면 씩 웃기만 한대."),
    ("chg_n", 12, "칠교 박사", True, "칠교 조각 일곱 개로 못 만드는 게 없어. 비만 오면 그 집 처마 밑에 애들이 몰린대."),
    ("nab_same", 3, "나비 동무", True, "봄마다 첫 나비 이야기를 하고 다녀. 같은 나비를 본 사람이 벌써 여럿이래."),
    ("dew_gathers", 6, "이슬 아씨", True, "해 뜨기 전에 토기 들고 풀밭을 쏘다녀. 바짓가랑이가 늘 젖어 있대."),
    ("jat_cones", 12, "청설모 맞수", True, "가을만 되면 장대 들고 잣나무 밑에 서 있어. 청설모가 그 사람만 보면 꼬리를 부르르 떤대."),
    ("ngr_fooled", 3, "너구리 친구", True, "죽은 척하는 너구리를 끝까지 기다려 주는 사람이야. 너구리들도 그 사람 앞에선 연기를 짧게 한대."),
    ("dmb_hung", 2, "벌통 매다는 사람", True, "그 집 벌통은 다 나무에 대롱대롱 매달려 있어. 담비가 밑에서 군침만 흘린대."),
    ("kko_finds", 6, "꾀꼬리 귀", True, "숲에서 꾀꼬리 소리만 나면 어느 나무인지 단번에 짚어. 귀가 밝아."),
    ("syg_watches", 5, "산양 벗", True, "아침마다 산마루 벼랑 밑에 가만히 앉아 있어. 산양이 그 사람은 안 피한대."),
    ("her_watches", 8, "왜가리 할매", True, "마을 숲 왜가리 둥지는 그 사람이 지켜. 도끼 들고 가면 눈을 부릅떠."),
    ("bat_watches", 6, "박쥐 동무", True, "해만 지면 굴 앞에 앉아 있어. 박쥐 떼가 그 사람 머리 위로 인사하고 나간대."),
    ("drn_babies", 30, "도롱뇽 지킴이", True, "그 웅덩이 알엔 손도 안 대. 여름마다 새끼 도롱뇽이 바글바글해."),
    ("ssk_read", 10, "쪽지 부자", True, "그 집 머리맡엔 이웃들 쪽지가 수북해. 다들 그 사람한테 글 배웠거든."),
    ("seo_students", 2, "훈장님", True, "그 사람한테 글을 배웠어. 이제 내 이름을 쓸 줄 알아."),
    ("ntr_climbs", 8, "다람쥐", True, "나무만 보면 올라가. 우듬지에서 호랑이 오는 걸 먼저 봐."),
    ("rim_looks", 4, "얼음꽃 아침", True, "상고대 핀 아침이면 꼭 숲에 서 있어. 추위도 잊고."),
    ("gjj_caught", 10, "가재 손", True, "돌만 들추면 가재가 나와. 손이 얼마나 빠른지 집게도 못 물어."),
    ("sch_takes", 2, "벼랑 꿀꾼", True, "남쪽 벼랑에 밧줄 하나 걸고 매달려 석청을 따. 간도 크지."),
    ("bch_wet_lit", 3, "빗속 불씨", True, "비가 억수로 와도 그 사람은 불을 살려. 자작나무 껍질을 늘 품에 넣고 다니거든."),
    ("sgi_cakes", 4, "송기떡 할매", True, "봄마다 송기떡을 쪄. 배고픈 철에 그 집 가면 떡 한 덩이는 얻어먹어."),
    ("eok_walks", 5, "억새 길손", True, "가을이면 억새밭에 가 있어. 은빛 물결 보고 오면 얼굴이 환해."),
    ("ksf_fish", 5, "물총새 눈", True, "물총새가 고기 잡는 데를 귀신같이 알아. 그 사람 따라 낚시 가면 빈손으로는 안 와."),
    ("osr_catches", 2, "오소리 사냥꾼", True, "굴에 연기 피워 오소리를 잡아. 그 사람 오소리 기름이면 덴 데도 금방 나아."),
    ("brn_scars", 3, "흉터 손", False, "그 사람 손등에 덴 자국이 몇 개야. 불 다루는 솜씨는 좋은데 식힐 줄을 몰라."),
    ("hmn_hits", 4, "흉내쟁이", False, "그 사람 흉내 한번 내면 다들 뒤집어져. 근데 내 흉내는 내지 말아 줬으면."),
    ("plm_hits", 3, "용한 손금쟁이", False, "그 사람한테 손금 봐 달래 봐. 어떻게 아는지 소름 돋게 맞힌대."),
    ("mch_left", 5, "들판 인심", False, "그 사람은 메추리알을 꼭 두 개씩 남겨 둔대. 그래서 그 들엔 메추라기가 끊이질 않아."),
    ("dru_dances", 5, "학춤꾼", False, "그 사람 학춤 한번 보면 웃음이 안 멈춰. 두루미한테 배웠대."),
    ("sdg_digs", 5, "쇠똥구리 동무", False, "그 사람은 여름이면 쇠똥구리 꽁무니만 졸졸 따라다닌대."),
    ("onb_crosses", 12, "외나무 다람쥐", False, "그 사람은 외나무다리를 뛰어서 건넌대. 다람쥐가 따로 없어."),
    ("onb_falls", 4, "풍덩이", False, "그 사람 외나무다리에서 또 빠졌대. 강물이 반가워서 그런가 봐."),
    ("bjr_shares", 6, "별 선생", False, "그 사람한테 밤에 물어봐. 별자리 이름을 줄줄 꿴대."),
    ("yb_watches", 3, "여우 사돈", False, "그 사람은 여우비만 오면 여우 혼례 구경을 간대. 여우랑 사돈 맺겠어."),
    ("cld_agree", 5, "구름 읽는 사람", False, "그 사람이랑 구름을 보면 꼭 같은 게 보인대. 마음이 잘 맞는 거지."),
    ("hdb_pushes", 10, "흔들바위 장사", False, "그 사람은 날마다 흔들바위를 밀러 간대. 언젠간 굴러떨어뜨릴 기세야."),
    ("mrs_crosses", 5, "모래섬 지기", False, "그 사람은 물만 빠지면 강 한가운데 모래섬에 가 누워 있대."),
    ("cmt_calms", 3, "하늘 박사", False, "살별이 떠도 그 사람만은 끄떡없대. 얼음 덩어리라나."),
    ("hws_found", 10, "화석 박사", False, "그 사람 집엔 돌 속 조개랑 벌레가 잔뜩 있대."),
    ("smr_suns", 3, "해맞이꾼", False, "그 사람은 동트기 전에 산마루에 올라 해를 맞는대."),
    ("dsn_chats", 8, "느티나무 수다쟁이", False, "그 사람은 여름 한낮이면 당산나무 밑에 앉아 있대."),
    ("pf_n", 10, "폭포 도사", False, "그 사람은 찬 폭포를 맞고도 콧노래를 부른대."),
    ("jkd_heard", 6, "귀 밝은 이", False, "그 사람 앞에선 졸지 마. 잠꼬대까지 다 듣는대."),
    ("nbd_wished", 5, "생일 챙김이", False, "그 사람은 이웃 생일을 하나도 안 잊는대."),
    ("kjg_n", 8, "키 금", False, "그 집 기둥엔 아이 키 금이 사다리처럼 그어져 있대."),
    ("cmw_mornings", 20, "아침 인사", False, "그 집 아이는 아침마다 부모를 부르며 깨운대."),
    ("fle_washed", 4, "개목욕", False, "그 사람 개는 늘 털이 보송보송하대. 강가에서 씻기는 걸 봤다나."),
    ("bng_laughs", 8, "방아깨비", False, "그 사람이 방아깨비를 들면 동네 사람들이 배를 잡고 웃는대."),
    ("buc_cuts", 6, "부추밭", False, "그 사람 밭가엔 베어도 베어도 부추가 또 올라온대."),
    ("jtu_soothed", 3, "달래기 선수", False, "그 사람은 토라진 사람 마음을 기막히게 푼대."),
    ("gsd_wintered", 1, "고슴도치 집", False, "그 사람 밭 귀퉁이 마른풀 더미엔 고슴도치가 겨울잠을 잔대."),
    ("pul_good", 10, "풀피리", False, "그 사람이 풀잎을 불면 온 들판이 삐리리 한대."),
    ("gwd_hits", 5, "이야기꾼", False, "밤에 그 사람 불가에 가면 소름 돋는 얘기를 들을 수 있대."),
    ("mwi_cured", 3, "쓴맛 박사", False, "체하면 그 사람한테 머위 얻어먹어."),
    ("anm_gives", 7, "약손", False, "어깨 뭉치면 그 사람한테 가 봐. 손이 약손이야."),
    ("isk_shared", 5, "넉넉한 고랑", False, "그 사람 밭은 이삭을 일부러 남겨 둔대."),
    ("hcut_gives", 5, "동네 이발사", False, "머리 다듬을 땐 그 사람한테 가 봐."),
    ("nms_n", 3, "나무 새김꾼", False, "마을 나무마다 그 사람 이름이 새겨져 있대."),
    ("msl_n", 7, "마실꾼", False, "저녁만 되면 그 사람이 불가에 와 앉아 있대."),
    ("snl_wins", 5, "달팽이 조련사", False, "그 사람 달팽이는 이슬 한 방울에 날아간대."),
    ("eav_caught", 3, "귀가 당나귀", False, "그 사람 곁에선 말조심해. 다 엿듣는대."),
    ("gtr_counts", 5, "귀뚜라미 온도계", False, "그 사람 귀뚜라미 울음만 듣고 밤 기온을 맞힌대."),
    ("btl_wins", 5, "벌레 대장", False, "그 사람 사슴벌레한테 이긴 벌레가 없대."),
    ("lst_returned", 3, "정직한", False, "그 사람한테 떨어뜨린 건 꼭 돌아와. 믿어도 돼."),
    ("lst_caught", 2, "주운 돈 먹는", True, "남의 주머니 주워다 슬쩍하더라. 조심해."),
    ("dgk_trees", 5, "등 비비는 곰", False, "나무에 등 비비는 거 보면 영락없는 곰이야."),
    ("lif_heard", 20, "이야기보따리", False, "그 사람 지난 얘기 듣다 보면 밤 새는 줄 몰라."),
    ("srg_n", 5, "진흙발", False, "또 수렁에 빠졌어? 발에 진흙 마를 날이 없네."),
    ("bgw_loud", 3, "방귀대장", False, "그 사람 방귀 소리에 호랑이도 도망간대."),
    ("bgw_caught", 2, "방귀 뀐 놈이 성낸다", True, "자기가 뀌어 놓고 남 탓하더라니까."),
    ("ykj_exposed", 2, "약장수 잡는", False, "그 사람 앞에선 엉터리 약 못 팔아. 코가 개코야."),
    ("drl_passed", 2, "돌부리 조심", True, "그 사람 지나간 길엔 돌멩이가 놓여 있어. 차지 마!"),
    ("gil_right", 10, "걸어 다니는 지도", False, "길 모르면 그 사람한테 물어. 눈 감고도 알더라."),
    ("gil_wrong", 3, "길치", True, "그 사람한테 길 물었다가 산 넘어갈 뻔했어."),
    ("sgg_wins", 10, "척척박사", False, "뭘 생각하든 다섯 고개면 맞혀. 무섭다니까."),
    ("hpg_caught", 3, "허풍쟁이", True, "그 사람 말은 반만 믿어. 호랑이가 열 마리래."),
    ("kgl_teased", 3, "코골이", False, "밤마다 드르렁드르렁, 천둥이 따로 없다니까."),
    ("chj_best", 7, "아침 체조", False, "아침마다 팔 돌리는 소리에 잠이 깬다니까."),
    ("jwr_helped", 1, "물귀신 잡는", False, "물에 빠진 사람 건졌다며? 대단해."),
    ("cns_met", 2, "첫눈의", False, "첫눈만 오면 누굴 만나러 간다며? 다 알아."),
    ("hjn_mends", 4, "기워 입는", False, "옷 덧댄 자리 보니 손재주 좋네."),
    ("prt_best_n", 3, "환쟁이", False, "우리 집 벽에 걸린 그림, 다들 당신 솜씨냐고 물어."),
    ("snm_given", 6, "씨 뿌리는", False, "마을 집집마다 당신 씨앗이 자라고 있어."),
    ("sbr_peeks", 3, "보따리 풀어 보는", True, "남의 보따리는 왜 자꾸 풀어 봐?"),
    ("sbr_done", 5, "발 빠른 심부름꾼", False, "급한 일 있으면 당신한테 맡기면 된다더라."),
    ("oes_cut", 1, "외상값 떼먹은", True, "보부상이 당신 이름에 빨간 줄 그었다더라."),
    ("oes_trust", 3, "셈 바른", False, "외상도 꼬박꼬박 갚는다며? 보부상이 칭찬하더라."),
    ("hgl_saved", 20, "흥정꾼", False, "보부상이 당신만 보면 한숨부터 쉰다던데."),
    ("sgw_forgiven", 3, "먼저 손 내미는", False, "잘못하면 먼저 고개 숙일 줄 아는 사람이잖아."),
    ("jjr_pricks", 8, "가시손", False, "손 좀 봐, 찔레덤불이랑 싸웠어?"),
    ("ol_freed", 12, "개구리 엄마", False, "논에 개구리 소리가 부쩍 늘었더라. 당신 덕이지?"),
    ("jeon_shares", 6, "부침개 장인", False, "비만 오면 당신네 불가 냄새부터 기다려진다니까."),
    ("dtm_made", 3, "중재꾼", False, "싸움 나면 당신부터 찾는다니까."),
    ("che_n", 5, "허겁지겁", True, "천천히 좀 먹어, 누가 안 뺏어 가."),
    ("stl_greets", 7, "팔도 말쟁이", False, "고향 말로 인사해 주니 눈물 나게 반갑더라."),
    ("nol_hearts", 1, "노을 같은", False, "그 사람이랑 노을 보는 거, 다 봤어~"),
    ("agj_found", 5, "신기루 쫓는", False, "또 아지랑이 따라 저 멀리 갔다 왔어?"),
    ("hyang_cures", 7, "정 붙인", False, "이제 완전히 이 동네 사람이네."),
    ("cwi_hits", 5, "눈치 빠른", False, "내 마음을 어떻게 그렇게 잘 알아?"),
    ("brw_lent", 5, "인심 좋은", False, "연장 빌리려면 당신한테 가면 된다더라."),
    ("smn_good", 5, "소문난", False, "어딜 가나 당신 칭찬이야."),
    ("hdi_count", 7, "아침 해", False, "해보다 먼저 일어나는 사람이네."),
    ("ang_wins", 5, "앵두씨 대포", False, "입술이 무슨 새총이야?"),
    ("akc_wins", 5, "손 읽는", False, "가위바위보로 당신을 어떻게 이겨?"),
    ("mdl_wishes", 5, "소원쟁이", False, "홀씨만 보면 눈 감고 뭘 그리 빌어?"),
    ("tkp_clovers", 3, "행운아", False, "당신 발밑엔 늘 네잎클로버가 있더라."),
    ("tkp_rings_given", 3, "꽃반지", False, "손가락마다 당신이 준 꽃반지야."),
    ("nap_count", 5, "낮잠꾸러기", False, "그늘만 보면 눕더라, 당신."),
    ("nap_spread", 10, "하품 장이", False, "당신 하품은 온 마을에 옮아."),
    ("hwp_calls", 5, "휘파람쟁이", False, "휘익— 하면 다들 당신인 줄 알아."),
    ("hwp_snakes", 2, "밤 휘파람", True, "밤에 휘파람 불지 말랬잖아!"),
    ("ddm_wins", 5, "땅 부자", False, "손가락 하나로 온 마당을 다 먹더라."),
    ("sbg_wins", 3, "깨금발 장사", False, "한 발로도 우리보다 잘 다니더라."),
    ("gsb_steps", 5, "그림자 사냥꾼", False, "당신이 쫓아오면 해부터 쳐다보게 돼."),
    ("dks_wins", 5, "싸움닭", False, "당신 무릎은 바위 같아."),
    ("hic_scares", 3, "깜짝 놀래는", False, "뒤에 서 있으면 괜히 등골이 서늘해."),
    ("yks_gives", 3, "약손", False, "배가 아프면 당신부터 찾게 돼."),
    ("nyt_count", 8, "나무 나이 세는", False, "그루터기만 보면 쪼그려 앉아 세더라."),
    ("sok_n", 10, "속담 박사", False, "당신 말엔 늘 뼈가 있어."),
    ("mbl_won", 20, "구슬 왕", False, "당신 주먹은 도무지 못 읽겠어."),
    ("mbl_backs", 2, "마음 넉넉한", False, "딴 구슬을 돌려주는 사람은 처음 봤어."),
    ("mgh_wins", 5, "얼음 발", False, "돌아보면 당신은 늘 돌처럼 서 있더라."),
    ("sgd_points", 10, "눈치 백단", False, "당신 등 뒤엔 수건을 못 놓겠어."),
    ("yet_total", 8, "말동무", False, "당신한텐 뭐든 얘기하게 돼."),
    ("sw_hits", 10, "그림자 손", False, "밤마다 당신 손그림자 보러 와."),
    ("wr_solved", 5, "마을 상담사", False, "고민 있으면 당신한테 가게 돼."),
    ("us_shares", 5, "우산 장수", False, "비 오면 당신부터 찾게 돼."),
    ("mnt_secret", 3, "우렁각시", False, "몰래 챙겨 주는 게 당신이었구나."),
    ("sil_done", 5, "실뜨기 손", False, "당신 손가락은 거미 같아."),
    ("ggm_wins", 5, "말 박사", False, "당신이랑 끝말잇기 하면 말이 바닥나."),
    ("gonu_wins", 5, "고누 귀신", False, "당신이랑 고누 두면 머리가 지끈해."),
    ("arm_wins", 5, "팔뚝 굵은", False, "그 팔뚝이면 바위도 넘기겠어."),
    ("tag_catches", 10, "술래잡기 왕", False, "당신이 술래면 다들 도망가기 바빠."),
    ("kkum_asked", 7, "꿈 많은", False, "오늘은 또 무슨 꿈을 꿨어?"),
    ("lull_sung", 10, "자장가 부르는", False, "당신 노래만 들으면 스르르 잠이 와."),
    ("gd_trips", 5, "길동무 많은", False, "당신이랑 걸으면 길이 짧아져."),
    ("yak_kept", 3, "약속 지키는", False, "약속 하나는 칼같이 지키더군."),
    ("yak_broken", 2, "약속 어기는", True, "또 바람맞힐 거지?"),
    ("lice_got", 5, "이투성이", True, "좀 떨어져 서. 이가 옮을라."),
    ("bone_breaks", 2, "덜렁이", True, "또 다쳤어? 조심 좀 해."),
    ("rope_caught", 1, "손버릇 나쁜", True, "내 물건 근처엔 오지 마."),
)


class ByeolmyeongSystem:
    COMMANDS = {"nick_wear": ("_cmd_nick_wear", True)}

    def nick_earned(self, p):
        """해낸 일 가운데 아직 별명으로 받지 않은 것, 이름난 차례로."""
        have = set(getattr(p, "nicks", None) or [])
        out = []
        for key, need, nick, bad, line in NICKS:
            v = getattr(p, key, 0) or 0
            if not isinstance(v, (int, float)) or v < need or nick in have:
                continue
            out.append((v / need * (0.5 if key == "nights" else 1.0) + (100 if bad else 0), nick, bad, line))   # 버틴 날보다 해낸 일이 먼저
        out.sort(key=lambda e: -e[0])
        return out

    def nick_bad(self, nick):
        return any(n == nick and bad for _, _, n, bad, _ in NICKS)

    def nick_locked(self, p):
        return max(0, int(getattr(p, "nick_lock", -1)) - self.day_no)

    def nick_caller(self, p):
        best, bd = None, B["nick.r"]
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.downed:
                continue
            if o.action and o.action.get("kind") == "sleep":
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o, d
        return best

    def _step_byeolmyeong(self, dt):
        self._nick_acc = getattr(self, "_nick_acc", 0.0) + dt
        if self._nick_acc < 5.0:
            return
        self._nick_acc = 0.0
        for p in self.people.values():
            if p.bot or not p.alive or not p.present or not p.active:
                continue
            if getattr(p, "nick_day", None) == self.day_no:
                continue
            earned = self.nick_earned(p)
            if not earned:
                continue
            o = self.nick_caller(p)
            if not o:
                continue
            _, nick, bad, line = earned[0]
            p.nicks = list(getattr(p, "nicks", None) or []) + [nick]
            p.nick_day = self.day_no
            if bad:
                p.nick = nick
                p.nick_lock = self.day_no + int(B["nick.bad_days"])
                p.say(f"{o.name}: \"{line}\" — 이제 다들 '{nick} {p.name}'(이)라 부른다. 며칠은 떼기 어렵겠다.", "bad")
            else:
                if not self.nick_locked(p):
                    p.nick = nick
                p.joy = max(getattr(p, "joy", 0.0), B["nick.joy"])
                p.say(f"{o.name}: \"{line}\" — 이제 다들 '{nick} {p.name}'(이)라 부른다.", "good")
            self.broadcast(f"주민들이 {p.name}을(를) '{nick} {p.name}'(이)라 부르기 시작했다.", "info", p.x, p.y, 40)

    def _cmd_nick_wear(self, p, msg):
        nicks = list(getattr(p, "nicks", None) or [])
        if not nicks:
            return p.say("아직 별명이 없다. 이름난 일을 해내면 주민들이 붙여 준다.")
        left = self.nick_locked(p)
        if left:
            return p.say(f"'{p.nick}'(이)라는 별명이 아직 입에 붙어 있다. {left}일은 지나야 잊힌다.")
        try:
            i = int(msg.get("i", 0))
        except (TypeError, ValueError):
            i = 0
        good = [n for n in nicks if not self.nick_bad(n)]
        if not good:
            return p.say("내세울 만한 별명이 아직 없다.")
        nick = good[i % len(good)]
        if nick == getattr(p, "nick", None):
            return p.say(f"벌써 '{nick} {p.name}'(이)라 불린다.")
        p.nick = nick
        p.nick_wears = getattr(p, "nick_wears", 0) + 1
        p.say(f"이웃들에게 '{nick} {p.name}'(이)라 불러 달라고 했다.", "good")
        return True

    def nick_view(self):
        return {str(o.id): o.nick for o in self.people.values() if o.alive and getattr(o, "nick", None)}

    def nick_choices(self, p):
        if self.nick_locked(p):
            return []
        return [n for n in (getattr(p, "nicks", None) or []) if not self.nick_bad(n)]
