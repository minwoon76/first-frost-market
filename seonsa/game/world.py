"""세계 = 뼈대(core) + 시스템 모듈들.

새 시스템을 넣으려면: systems/ 에 모듈을 만들고, 아래 World 의 부모 목록과
SYSTEM_INIT / SYSTEM_STEPS 에 이름을 넣는다. 매 틱 순서가 바뀌면 게임 결과가 달라지니 순서는 신중히.
"""
from .core import WorldCore
from .systems.survival import SurvivalSystem
from .systems.gathering import GatheringSystem
from .systems.crafting import CraftingSystem
from .systems.items import ItemSystem
from .systems.fire import FireSystem
from .systems.social import SocialSystem
from .systems.combat import CombatSystem
from .systems.tiger import TigerSystem
from .systems.animals import AnimalSystem
from .systems.village import VillageSystem
from .systems.weather import WeatherSystem
from .systems.records import RecordSystem
from .systems.persistence import PersistenceSystem
from .systems.view import ViewSystem
from .systems.sleep import SleepSystem
from .systems.market import MarketSystem
from .systems.mood import MoodSystem
from .systems.sites import SiteSystem
from .systems.stories import StorySystem
from .systems.farming import FarmingSystem
from .systems.fishing import FishingSystem
from .systems.dogs import DogSystem
from .systems.feast import FeastSystem
from .systems.traps import TrapSystem
from .systems.kiln import KilnSystem
from .systems.weaving import WeavingSystem
from .systems.loom import LoomSystem
from .systems.sickness import SicknessSystem
from .systems.mill import MillSystem
from .systems.bridge import BridgeSystem
from .systems.bronze import BronzeSystem
from .systems.ferment import FermentSystem
from .systems.beacon import BeaconSystem
from .systems.carving import CarvingSystem
from .systems.well import WellSystem
from .systems.ondol import OndolSystem
from .systems.honey import HoneySystem
from .systems.mushroom import MushroomSystem
from .systems.rack import RackSystem
from .systems.cairn import CairnSystem
from .systems.dye import DyeSystem
from .systems.jade import JadeSystem
from .systems.silk import SilkSystem
from .systems.charcoal import CharcoalSystem
from .systems.icehouse import IcehouseSystem
from .systems.tower import TowerSystem
from .systems.sotdae import SotdaeSystem
from .systems.yut import YutSystem
from .systems.drum import DrumSystem
from .systems.brew import BrewSystem
from .systems.bear import BearSystem
from .systems.wheel import WheelSystem
from .systems.horse import HorseSystem
from .systems.pumasi import PumasiSystem
from .systems.plow import PlowSystem
from .systems.ssireum import SsireumSystem
from .systems.talchum import TalchumSystem
from .systems.jangseung import JangseungSystem
from .systems.sickle import SickleSystem
from .systems.sot import SotSystem
from .systems.armor import ArmorSystem
from .systems.beebox import BeeboxSystem
from .systems.swing import SwingSystem
from .systems.coop import CoopSystem
from .systems.herbbed import HerbbedSystem
from .systems.torchpost import TorchpostSystem
from .systems.peddler import PeddlerSystem
from .systems.straw import StrawSystem
from .systems.jangnal import JangnalSystem
from .systems.giuje import GiujeSystem
from .systems.wildfire import WildfireSystem
from .systems.wedding import WeddingSystem
from .systems.plague import PlagueSystem
from .systems.jwibul import JwibulSystem
from .systems.thatch import ThatchSystem
from .systems.scarecrow import ScarecrowSystem
from .systems.wolf import WolfSystem
from .systems.iron import IronSystem
from .systems.smith import SmithSystem
from .systems.dadum import DadumSystem
from .systems.gotgam import GotgamSystem
from .systems.compost import CompostSystem
from .systems.sundial import SundialSystem
from .systems.road import RoadSystem
from .systems.tongbal import TongbalSystem
from .systems.ditch import DitchSystem
from .systems.seongmyo import SeongmyoSystem
from .systems.locust import LocustSystem
from .systems.daedong import DaedongSystem
from .systems.mosquito import MosquitoSystem
from .systems.signpost import SignpostSystem
from .systems.ginseng import GinsengSystem
from .systems.pigpen import PigpenSystem
from .systems.sling import SlingSystem
from .systems.chim import ChimSystem
from .systems.giwa import GiwaSystem
from .systems.hawk import HawkSystem
from .systems.yeot import YeotSystem
from .systems.bolt import BoltSystem
from .systems.juldarigi import JuldarigiSystem
from .systems.kimchi import KimchiSystem
from .systems.ganggang import GanggangSystem
from .systems.naru import NaruSystem
from .systems.hail import HailSystem
from .systems.neol import NeolSystem
from .systems.hwangsa import HwangsaSystem
from .systems.snowload import SnowloadSystem
from .systems.onsen import OnsenSystem
from .systems.compass import CompassSystem
from .systems.cat import CatSystem
from .systems.rope import RopeSystem
from .systems.jumak import JumakSystem
from .systems.hanji import HanjiSystem
from .systems.hoebyeok import HoebyeokSystem
from .systems.snake import SnakeSystem
from .systems.heat import HeatSystem
from .systems.cheomseong import CheomseongSystem
from .systems.soap import SoapSystem
from .systems.ibul import IbulSystem
from .systems.sansatae import SansataeSystem
from .systems.banddi import BanddiSystem
from .systems.gamani import GamaniSystem
from .systems.yeou import YeouSystem
from .systems.angae import AngaeSystem
from .systems.janggap import JanggapSystem
from .systems.kkachi import KkachiSystem
from .systems.jinggeom import JinggeomSystem
from .systems.namul import NamulSystem
from .systems.jebi import JebiSystem
from .systems.jangma import JangmaSystem
from .systems.daram import DaramSystem
from .systems.dal import DalSystem
from .systems.binpan import BinpanSystem
from .systems.mujigae import MujigaeSystem
from .systems.jegi import JegiSystem
from .systems.godrum import GodrumSystem
from .systems.solbang import SolbangSystem
from .systems.balja import BaljaSystem
from .systems.seol import SeolSystem
from .systems.dokhwasal import DokhwasalSystem
from .systems.mukgam import MukgamSystem
from .systems.mokhwa import MokhwaSystem
from .systems.dudeoji import DudeojiSystem
from .systems.bam import BamSystem
from .systems.mulsu import MulsuSystem
from .systems.ggotsaem import GgotsaemSystem
from .systems.daseulgi import DaseulgiSystem
from .systems.chik import ChikSystem
from .systems.daenamu import DaenamuSystem
from .systems.songpyeon import SongpyeonSystem
from .systems.gireogi import GireogiSystem
from .systems.paengi import PaengiSystem
from .systems.patjuk import PatjukSystem
from .systems.hwajeon import HwajeonSystem
from .systems.changpo import ChangpoSystem
from .systems.bunbong import BunbongSystem
from .systems.maemi import MaemiSystem
from .systems.boknal import BoknalSystem
from .systems.hobak import HobakSystem
from .systems.chilseok import ChilseokSystem
from .systems.jamjari import JamjariSystem
from .systems.danpung import DanpungSystem
from .systems.nunsaram import NunsaramSystem
from .systems.yeoneo import YeoneoSystem
from .systems.kimmae import KimmaeSystem
from .systems.urung import UrungSystem
from .systems.memil import MemilSystem
from .systems.sonagi import SonagiSystem
from .systems.daljip import DaljipSystem
from .systems.hwaro import HwaroSystem
from .systems.ttokme import TtokmeSystem
from .systems.monae import MonaeSystem
from .systems.seori import SeoriSystem
from .systems.bori import BoriSystem
from .systems.gorosoe import GorosoeSystem
from .systems.ddalgi import DdalgiSystem
from .systems.pyogo import PyogoSystem
from .systems.oksusu import OksusuSystem
from .systems.nurungji import NurungjiSystem
from .systems.mikkuraji import MikkurajiSystem
from .systems.malbeol import MalbeolSystem
from .systems.bongsua import BongsuaSystem
from .systems.buheong import BuheongSystem
from .systems.eunhaeng import EunhaengSystem
from .systems.gukhwa import GukhwaSystem
from .systems.dukkeobi import DukkeobiSystem
from .systems.gamja import GamjaSystem
from .systems.doraji import DorajiSystem
from .systems.yeonmot import YeonmotSystem
from .systems.chamge import ChamgeSystem
from .systems.ori import OriSystem
from .systems.deulkkae import DeulkkaeSystem
from .systems.ilsik import IlsikSystem
from .systems.yeondeung import YeondeungSystem
from .systems.darae import DaraeSystem
from .systems.jeotgal import JeotgalSystem
from .systems.gosari import GosariSystem
from .systems.kkamagwi import KkamagwiSystem
from .systems.ssuk import SsukSystem
from .systems.cheongguk import CheonggukSystem
from .systems.sojjeok import SojjeokSystem
from .systems.otchil import OtchilSystem
from .systems.jinchang import JinchangSystem
from .systems.yakgwa import YakgwaSystem
from .systems.galdae import GaldaeSystem
from .systems.deowi import DeowiSystem
from .systems.dorikkae import DorikkaeSystem
from .systems.gaeam import GaeamSystem
from .systems.gosure import GosureSystem
from .systems.mulji import MuljiSystem
from .systems.sareoreum import SareoreumSystem
from .systems.songjin import SongjinSystem
from .systems.geumjul import GeumjulSystem
from .systems.daechu import DaechuSystem
from .systems.saecham import SaechamSystem
from .systems.chukugi import ChukugiSystem
from .systems.jireongi import JireongiSystem
from .systems.deungmok import DeungmokSystem
from .systems.homissi import HomissiSystem
from .systems.songhwa import SonghwaSystem
from .systems.mu import MuSystem
from .systems.sutdol import SutdolSystem
from .systems.meongseok import MeongseokSystem
from .systems.jori import JoriSystem
from .systems.sirutteok import SirutteokSystem
from .systems.jokjebi import JokjebiSystem
from .systems.sikmok import SikmokSystem
from .systems.tuho import TuhoSystem
from .systems.ipchun import IpchunSystem
from .systems.mosi import MosiSystem
from .systems.goyak import GoyakSystem
from .systems.gonggi import GonggiSystem
from .systems.bobusang import BobusangSystem
from .systems.sudal import SudalSystem
from .systems.uchigi import UchigiSystem
from .systems.nokgak import NokgakSystem
from .systems.seolpi import SeolpiSystem
from .systems.buchae import BuchaeSystem
from .systems.jindeugi import JindeugiSystem
from .systems.yaksu import YaksuSystem
from .systems.odi import OdiSystem
from .systems.beodeul import BeodeulSystem
from .systems.ogok import OgokSystem
from .systems.gwibalgi import GwibalgiSystem
from .systems.bingeo import BingeoSystem
from .systems.dapgyo import DapgyoSystem
from .systems.gorani import GoraniSystem
from .systems.majung import MajungSystem
from .systems.dalmuri import DalmuriSystem
from .systems.jokdae import JokdaeSystem
from .systems.siraegi import SiraegiSystem
from .systems.tokki import TokkiSystem
from .systems.goguma import GogumaSystem
from .systems.dongsang import DongsangSystem
from .systems.gye import GyeSystem
from .systems.byeol import ByeolSystem
from .systems.suse import SuseSystem
from .systems.yaho import YahoSystem
from .systems.kongseori import KongseoriSystem
from .systems.jachigi import JachigiSystem
from .systems.ppallae import PpallaeSystem
from .systems.jangdok import JangdokSystem
from .systems.jeonyeok import JeonyeokSystem
from .systems.bapsul import BapsulSystem
from .systems.beoseon import BeoseonSystem
from .systems.hwahae import HwahaeSystem
from .systems.hwangap import HwangapSystem
from .systems.sumba import SumbaSystem
from .systems.gulleong import GulleongSystem
from .systems.gamau import GamauSystem
from .systems.yeotjangsu import YeotjangsuSystem
from .systems.solgari import SolgariSystem
from .systems.gangjeong import GangjeongSystem
from .systems.biseok import BiseokSystem
from .systems.ddakttagu import DdakttaguSystem
from .systems.kii import KiiSystem
from .systems.gaemi import GaemiSystem
from .systems.geomi import GeomiSystem
from .systems.megi import MegiSystem
from .systems.sangyeo import SangyeoSystem
from .systems.neowa import NeowaSystem
from .systems.kkwong import KkwongSystem
from .systems.nongak import NongakSystem
from .systems.mudang import MudangSystem
from .systems.doreurae import DoreuraeSystem
from .systems.jeolgu import JeolguSystem
from .systems.jipbang import JipbangSystem
from .systems.jwideot import JwideotSystem
from .systems.mulchong import MulchongSystem
from .systems.yongdure import YongdureSystem
from .systems.pungcha import PungchaSystem
from .systems.hwayak import HwayakSystem
from .systems.bungeo import BungeoSystem
from .systems.seongnyang import SeongnyangSystem
from .systems.sokuri import SokuriSystem
from .systems.soju import SojuSystem
from .systems.eolgeum import EolgeumSystem
from .systems.jumeok import JumeokSystem
from .systems.duiju import DuijuSystem
from .systems.sujebi import SujebiSystem
from .systems.jeonji import JeonjiSystem
from .systems.jeondeung import JeondeungSystem
from .systems.jeongi import JeongiSystem
from .systems.seoktan import SeoktanSystem
from .systems.jajeongeo import JajeongeoSystem
from .systems.pyeonji import PyeonjiSystem
from .systems.bungdae import BungdaeSystem
from .systems.sajin import SajinSystem
from .systems.baljeon import BaljeonSystem
from .systems.mujeon import MujeonSystem
from .systems.seonpung import SeonpungSystem
from .systems.gyeongbo import GyeongboSystem
from .systems.hwakseong import HwakseongSystem
from .systems.gulttuk import GulttukSystem
from .systems.jangpan import JangpanSystem
from .systems.radio import RadioSystem
from .systems.boonbyeong import BoonbyeongSystem
from .systems.tent import TentSystem
from .systems.jeonbong import JeonbongSystem
from .systems.naengjang import NaengjangSystem
from .systems.nanro import NanroSystem
from .systems.pulmu import PulmuSystem
from .systems.moteo import MoteoSystem
from .systems.geonjo import GeonjoSystem
from .systems.jibeo import JibeoSystem
from .systems.baram import BaramSystem
from .systems.gyeongun import GyeongunSystem
from .systems.bulmaeul import BulmaeulSystem
from .systems.jaebong import JaebongSystem
from .systems.mogyok import MogyokSystem
from .systems.jeonhwa import JeonhwaSystem
from .systems.jesedong import JesedongSystem
from .systems.obeun import ObeunSystem
from .systems.hyeonmi import HyeonmiSystem
from .systems.penicillin import PenicillinSystem
from .systems.uiwon import UiwonSystem
from .systems.baeksin import BaeksinSystem
from .systems.angyeong import AngyeongSystem
from .systems.deulgeot import DeulgeotSystem
from .systems.ramyeon import RamyeonSystem
from .systems.sohwa import SohwaSystem
from .systems.tongjorim import TongjorimSystem
from .systems.sonjeon import SonjeonSystem
from .systems.sudo import SudoSystem
from .systems.gugeup import GugeupSystem
from .systems.piroe import PiroeSystem
from .systems.chilpan import ChilpanSystem
from .systems.chimnang import ChimnangSystem
from .systems.yeolgi import YeolgiSystem
from .systems.sopo import SopoSystem
from .systems.jamyeong import JamyeongSystem
from .systems.yueon import YueonSystem
from .systems.buljong import BuljongSystem
from .systems.taeyang import TaeyangSystem
from .systems.jeunggi import JeunggiSystem
from .systems.deungdae import DeungdaeSystem
from .systems.sinmun import SinmunSystem
from .systems.jamulsoe import JamulsoeSystem
from .systems.radiator import RadiatorSystem
from .systems.chugeum import ChugeumSystem
from .systems.jadongcha import JadongchaSystem
from .systems.geullaideo import GeullaideoSystem
from .systems.anjeonmo import AnjeonmoSystem
from .systems.gumyeong import GumyeongSystem
from .systems.dwitgan import DwitganSystem
from .systems.ondogye import OndogyeSystem
from .systems.janghwa import JanghwaSystem
from .systems.gicha import GichaSystem
from .systems.bingsu import BingsuSystem
from .systems.hwamul import HwamulSystem
from .systems.sigyetap import SigyetapSystem
from .systems.mandu import ManduSystem
from .systems.sinhotan import SinhotanSystem
from .systems.bangdok import BangdokSystem
from .systems.geumgo import GeumgoSystem
from .systems.geonppang import GeonppangSystem
from .systems.tangpa import TangpaSystem
from .systems.mulangyeong import MulangyeongSystem
from .systems.hotteok import HotteokSystem
from .systems.sadari import SadariSystem
from .systems.jjimjil import JjimjilSystem
from .systems.jjigae import JjigaeSystem
from .systems.yeontan import YeontanSystem
from .systems.jeoul import JeoulSystem
from .systems.ppeong import PpeongSystem
from .systems.pungdeung import PungdeungSystem
from .systems.bangpae import BangpaeSystem
from .systems.pachulso import PachulsoSystem
from .systems.darimi import DarimiSystem
from .systems.baduk import BadukSystem
from .systems.chisol import ChisolSystem
from .systems.seongeo import SeongeoSystem
from .systems.yeomso import YeomsoSystem
from .systems.bumok import BumokSystem
from .systems.jukma import JukmaSystem
from .systems.seuki import SeukiSystem
from .systems.jaepan import JaepanSystem
from .systems.ilgi import IlgiSystem
from .systems.hanpa import HanpaSystem
from .systems.seuraso import SeurasoSystem
from .systems.setakgi import SetakgiSystem
from .systems.undonghoe import UndonghoeSystem
from .systems.nunsatae import NunsataeSystem
from .systems.taimkaepsul import TaimkaepsulSystem
from .systems.jipdeuri import JipdeuriSystem
from .systems.saengil import SaengilSystem
from .systems.sanjeok import SanjeokSystem
from .systems.beokit import BeokitSystem
from .systems.pyeongsang import PyeongsangSystem
from .systems.yeopchong import YeopchongSystem
from .systems.dosirak import DosirakSystem
from .systems.julneomgi import JulneomgiSystem
from .systems.bomul import BomulSystem
from .systems.bihaenggi import BihaenggiSystem
from .systems.agi import AgiSystem
from .systems.seongtan import SeongtanSystem
from .systems.punggyeong import PunggyeongSystem
from .systems.binutbang import BinutbangSystem
from .systems.hwabun import HwabunSystem
from .systems.garakji import GarakjiSystem
from .systems.dotjari import DotjariSystem
from .systems.kkotdabal import KkotdabalSystem
from .systems.keopi import KeopiSystem
from .systems.myeongham import MyeonghamSystem
from .systems.mogihyang import MogihyangSystem
from .systems.sonnallo import SonnalloSystem
from .systems.ttakji import TtakjiSystem
from .systems.orgol import OrgolSystem
from .systems.jongihak import JongihakSystem
from .systems.noraejarang import NoraejarangSystem
from .systems.gomin import GominSystem
from .systems.susukkekki import SusukkekkiSystem
from .systems.siso import SisoSystem
from .systems.jongibae import JongibaeSystem
from .systems.chambit import ChambitSystem
from .systems.mia import MiaSystem
from .systems.bidulgi import BidulgiSystem
from .systems.hoeori import HoeoriSystem
from .systems.oeroum import OeroumSystem
from .systems.butak import ButakSystem
from .systems.nagne import NagneSystem
from .systems.gwaro import GwaroSystem
from .systems.gongchagi import GongchagiSystem
from .systems.jultagi import JultagiSystem
from .systems.kkotbat import KkotbatSystem
from .systems.haebaragi import HaebaragiSystem
from .systems.eohang import EohangSystem
from .systems.saejip import SaejipSystem
from .systems.dogam import DogamSystem
from .systems.bagu import BaguniSystem
from .systems.away import AwaySystem
from .systems.wolcheok import WolcheokSystem
from .systems.jimyeong import JimyeongSystem
from .systems.byeolmyeong import ByeolmyeongSystem
from .systems.yaksok import YaksokSystem
from .systems.gildongmu import GildongmuSystem
from .systems.jajangga import JajanggaSystem
from .systems.haemong import HaemongSystem
from .systems.sullae import SullaeSystem
from .systems.palssireum import PalssireumSystem
from .systems.gonu import GonuSystem
from .systems.kkeutmal import KkeutmalSystem
from .systems.siltteugi import SiltteugiSystem
from .systems.manitto import ManittoSystem
from .systems.usan import UsanSystem
from .systems.sangdam import SangdamSystem
from .systems.geurimja import GeurimjaSystem
from .systems.yetiyagi import YetiyagiSystem
from .systems.yeondaegi import YeondaegiSystem
from .systems.sugeon import SugeonSystem
from .systems.mugunghwa import MugunghwaSystem
from .systems.muljip import MuljipSystem
from .systems.guseul import GuseulSystem
from .systems.sokdam import SokdamSystem
from .systems.naite import NaiteSystem
from .systems.yakson import YaksonSystem
from .systems.ttalkkuk import TtalkkukSystem
from .systems.dakssaum import DakssaumSystem
from .systems.sabang import SabangSystem
from .systems.ttangttameokgi import TtangttameokgiSystem
from .systems.hwiparam import HwiparamSystem
from .systems.natjam import NatjamSystem
from .systems.tokkipul import TokkipulSystem
from .systems.mindeulle import MindeulleSystem
from .systems.akasia import AkasiaSystem
from .systems.aengdu import AengduSystem
from .systems.haedoji import HaedojiSystem
from .systems.somun import SomunSystem
from .systems.billyeo import BillyeoSystem
from .systems.chwihyang import ChwihyangSystem
from .systems.gohyang import GohyangSystem
from .systems.ajirang import AjirangSystem
from .systems.noeul import NoeulSystem
from .systems.saturi import SaturiSystem
from .systems.chehada import ChehadaSystem
from .systems.datum import DatumSystem
from .systems.buchimgae import BuchimgaeSystem
from .systems.olchaengi import OlchaengiSystem
from .systems.jjille import JjilleSystem
from .systems.sagwa import SagwaSystem
from .systems.heungjeong import HeungjeongSystem
from .systems.oesang import OesangSystem
from .systems.simbureum import SimbureumSystem
from .systems.ssiat import SsiatSystem
from .systems.chosang import ChosangSystem
from .systems.haejin import HaejinSystem
from .systems.cheotnun import CheotnunSystem
from .systems.darijwi import DarijwiSystem
from .systems.achimchejo import AchimchejoSystem
from .systems.kogol import KogolSystem
from .systems.heopung import HeopungSystem
from .systems.seumugogae import SeumugogaeSystem
from .systems.gilannae import GilannaeSystem
from .systems.daraekki import DaraekkiSystem
from .systems.yakjangsu import YakjangsuSystem
from .systems.banggwi import BanggwiSystem
from .systems.surung import SurungSystem
from .systems.salaon import SalaonSystem
from .systems.deunggeuk import DeunggeukSystem
from .systems.bunsil import BunsilSystem
from .systems.beolle import BeolleSystem
from .systems.gwitturami import GwitturamiSystem
from .systems.yeotdeut import YeotdeutSystem
from .systems.dalpaengi import DalpaengiSystem
from .systems.bammasil import BammasilSystem
from .systems.ireum import IreumSystem
from .systems.meori import MeoriSystem
from .systems.isak import IsakSystem
from .systems.anma import AnmaSystem
from .systems.meowi import MeowiSystem
from .systems.goedam import GoedamSystem
from .systems.pulpiri import PulpiriSystem
from .systems.gosum import GosumSystem
from .systems.jiltu import JiltuSystem
from .systems.buchu import BuchuSystem
from .systems.banga import BangaSystem
from .systems.byeoruk import ByeorukSystem
from .systems.cheotmal import CheotmalSystem
from .systems.heolgi import HeolgiSystem
from .systems.kijaegi import KijaegiSystem
from .systems.yangsu import YangsuSystem
from .systems.jeongitop import JeongitopSystem
from .systems.bapsot import BapsotSystem
from .systems.jeondong import JeondongSystem
from .systems.yeongsa import YeongsaSystem
from .systems.dakjang import DakjangSystem
from .systems.tamjo import TamjoSystem
from .systems.bureom import BureomSystem
from .systems.gaeguri import GaeguriSystem
from .systems.sikhye import SikhyeSystem
from .systems.chamoe import ChamoeSystem
from .systems.dokkaebi import DokkaebiSystem
from .systems.glass import GlassSystem
from .systems.jijin import JijinSystem
from .systems.onsil import OnsilSystem
from .systems.scope import ScopeSystem
from .systems.book import BookSystem
from .systems.taepung import TaepungSystem
from .systems.cave import CaveSystem
from .systems.archery import ArcherySystem
from .systems.kite import KiteSystem
from .systems.grainjar import GrainJarSystem
from .systems.sled import SledSystem
from .systems.levee import LeveeSystem
from .systems.music import MusicSystem
from .systems.rabbitry import RabbitrySystem
from .systems.boar import BoarSystem
from .systems.dolmen import DolmenSystem


class World(SurvivalSystem, SleepSystem, StorySystem, GatheringSystem, CraftingSystem, ItemSystem, FireSystem, SocialSystem, CombatSystem,
            TigerSystem, AnimalSystem, FarmingSystem, FishingSystem, DogSystem, FeastSystem, TrapSystem, KilnSystem, WeavingSystem, LoomSystem, SicknessSystem, MillSystem, BridgeSystem, BronzeSystem, FermentSystem, BeaconSystem, CarvingSystem, WellSystem, OndolSystem, HoneySystem, MushroomSystem, RackSystem, CairnSystem, DyeSystem, JadeSystem, SilkSystem, CharcoalSystem, IcehouseSystem, TowerSystem, SotdaeSystem, YutSystem, DrumSystem, BrewSystem, BearSystem, WheelSystem, HorseSystem, PumasiSystem, PlowSystem, SsireumSystem, TalchumSystem, JangseungSystem, SickleSystem, SotSystem, ArmorSystem, BeeboxSystem, SwingSystem, CoopSystem, HerbbedSystem, TorchpostSystem, PeddlerSystem, StrawSystem, JangnalSystem, GiujeSystem, WildfireSystem, WeddingSystem, PlagueSystem, JwibulSystem, ThatchSystem, ScarecrowSystem, WolfSystem, IronSystem, SmithSystem, DadumSystem, GotgamSystem, CompostSystem, SundialSystem, RoadSystem, TongbalSystem, DitchSystem, SeongmyoSystem, LocustSystem, DaedongSystem, MosquitoSystem, SignpostSystem, GinsengSystem, PigpenSystem, SlingSystem, ChimSystem, GiwaSystem, HawkSystem, YeotSystem, BoltSystem, JuldarigiSystem, KimchiSystem, GanggangSystem, NaruSystem, HailSystem, NeolSystem, HwangsaSystem, SnowloadSystem, OnsenSystem, CompassSystem, CatSystem, RopeSystem, JumakSystem, HanjiSystem, DokkaebiSystem, GlassSystem, JijinSystem, OnsilSystem, ScopeSystem, BookSystem, TaepungSystem, CaveSystem, HoebyeokSystem, SnakeSystem, HeatSystem, CheomseongSystem, SoapSystem, IbulSystem, SansataeSystem, BanddiSystem, GamaniSystem, YeouSystem, AngaeSystem, JanggapSystem, KkachiSystem, JinggeomSystem, NamulSystem, JebiSystem, JangmaSystem, DaramSystem, DalSystem, BinpanSystem, MujigaeSystem, JegiSystem, GodrumSystem, SolbangSystem, BaljaSystem, SeolSystem, DokhwasalSystem, MukgamSystem, MokhwaSystem, DudeojiSystem, BamSystem, MulsuSystem, GgotsaemSystem, DaseulgiSystem, ChikSystem, BureomSystem, GaeguriSystem, SikhyeSystem, ChamoeSystem, DaenamuSystem, SongpyeonSystem, GireogiSystem, PaengiSystem, PatjukSystem, HwajeonSystem, ChangpoSystem, BunbongSystem, MaemiSystem, BoknalSystem, HobakSystem, ChilseokSystem, JamjariSystem, DanpungSystem, NunsaramSystem, YeoneoSystem, KimmaeSystem, UrungSystem, MemilSystem, SonagiSystem, DaljipSystem, HwaroSystem, TtokmeSystem, MonaeSystem, SeoriSystem, BoriSystem, GorosoeSystem, DdalgiSystem, PyogoSystem, OksusuSystem, NurungjiSystem, MikkurajiSystem, MalbeolSystem, BongsuaSystem, BuheongSystem, EunhaengSystem, GukhwaSystem, DukkeobiSystem, GamjaSystem, DorajiSystem, YeonmotSystem, ChamgeSystem, OriSystem, DeulkkaeSystem, IlsikSystem, YeondeungSystem, DaraeSystem, JeotgalSystem, GosariSystem, KkamagwiSystem, SsukSystem, CheonggukSystem, SojjeokSystem, OtchilSystem, JinchangSystem, YakgwaSystem, GaldaeSystem, DeowiSystem, DorikkaeSystem, GaeamSystem, GosureSystem, MuljiSystem, SareoreumSystem, SongjinSystem, GeumjulSystem, DaechuSystem, SaechamSystem, ChukugiSystem, JireongiSystem, DeungmokSystem, HomissiSystem, SonghwaSystem, MuSystem, SutdolSystem, MeongseokSystem, JoriSystem, SirutteokSystem, JokjebiSystem, SikmokSystem, TuhoSystem, IpchunSystem, MosiSystem, GoyakSystem, GonggiSystem, BobusangSystem, SudalSystem, UchigiSystem, NokgakSystem, SeolpiSystem, BuchaeSystem, JindeugiSystem, YaksuSystem, OdiSystem, BeodeulSystem, OgokSystem, GwibalgiSystem, BingeoSystem, DapgyoSystem, GoraniSystem, MajungSystem, DalmuriSystem, JokdaeSystem, SiraegiSystem, TokkiSystem, GogumaSystem, DongsangSystem, GyeSystem, ByeolSystem, SuseSystem, YahoSystem, KongseoriSystem, JachigiSystem, PpallaeSystem, JangdokSystem, JeonyeokSystem, BapsulSystem, BeoseonSystem, HwahaeSystem, HwangapSystem, SumbaSystem, GulleongSystem, GamauSystem, YeotjangsuSystem, SolgariSystem, GangjeongSystem, BiseokSystem, DdakttaguSystem, KiiSystem, GaemiSystem, GeomiSystem, MegiSystem, SangyeoSystem, NeowaSystem, KkwongSystem, NongakSystem, MudangSystem, DoreuraeSystem, JeolguSystem, JipbangSystem, JwideotSystem, MulchongSystem, YongdureSystem, PungchaSystem, HwayakSystem, BungeoSystem, SeongnyangSystem, SokuriSystem, SojuSystem, EolgeumSystem, JumeokSystem, DuijuSystem, SujebiSystem, JeonjiSystem, JeondeungSystem, JeongiSystem, SeoktanSystem, JajeongeoSystem, PyeonjiSystem, BungdaeSystem, SajinSystem, BaljeonSystem, MujeonSystem, SeonpungSystem, GyeongboSystem, HwakseongSystem, GulttukSystem, JangpanSystem, RadioSystem, BoonbyeongSystem, TentSystem, JeonbongSystem, NaengjangSystem, YangsuSystem, JeongitopSystem, BapsotSystem, JeondongSystem, YeongsaSystem, DakjangSystem, TamjoSystem, NanroSystem, PulmuSystem, MoteoSystem, GeonjoSystem, JibeoSystem, BaramSystem, GyeongunSystem, BulmaeulSystem, JaebongSystem, MogyokSystem, JeonhwaSystem, JesedongSystem, ObeunSystem, HyeonmiSystem, PenicillinSystem, UiwonSystem, BaeksinSystem, AngyeongSystem, DeulgeotSystem, RamyeonSystem, SohwaSystem, TongjorimSystem, SonjeonSystem, SudoSystem, GugeupSystem, PiroeSystem, ChilpanSystem, ChimnangSystem, YeolgiSystem, SopoSystem, JamyeongSystem, YueonSystem, BuljongSystem, TaeyangSystem, JeunggiSystem, DeungdaeSystem, SinmunSystem, JamulsoeSystem, RadiatorSystem, ChugeumSystem, JadongchaSystem, GeullaideoSystem, AnjeonmoSystem, GumyeongSystem, DwitganSystem, OndogyeSystem, JanghwaSystem, GichaSystem, BingsuSystem, HwamulSystem, SigyetapSystem, ManduSystem, SinhotanSystem, BangdokSystem, GeumgoSystem, GeonppangSystem, TangpaSystem, MulangyeongSystem, HotteokSystem, SadariSystem, JjimjilSystem, JjigaeSystem, YeontanSystem, JeoulSystem, PpeongSystem, PungdeungSystem, BangpaeSystem, PachulsoSystem, DarimiSystem, BadukSystem, ChisolSystem, SeongeoSystem, YeomsoSystem, BumokSystem, JukmaSystem, SeukiSystem, JaepanSystem, IlgiSystem, HanpaSystem, SeurasoSystem, SetakgiSystem, UndonghoeSystem, NunsataeSystem, TaimkaepsulSystem, JipdeuriSystem, SaengilSystem, SanjeokSystem, BeokitSystem, PyeongsangSystem, YeopchongSystem, DosirakSystem, JulneomgiSystem, BomulSystem, BihaenggiSystem, AgiSystem, SeongtanSystem, PunggyeongSystem, BinutbangSystem, HwabunSystem, GarakjiSystem, DotjariSystem, KkotdabalSystem, KeopiSystem, MyeonghamSystem, MogihyangSystem, SonnalloSystem, TtakjiSystem, OrgolSystem, JongihakSystem, NoraejarangSystem, GominSystem, SusukkekkiSystem, SisoSystem, JongibaeSystem, ChambitSystem, MiaSystem, BidulgiSystem, HoeoriSystem, OeroumSystem, ButakSystem, NagneSystem, GwaroSystem, GongchagiSystem, JultagiSystem, KkotbatSystem, HaebaragiSystem, EohangSystem, SaejipSystem, DogamSystem, BaguniSystem, WolcheokSystem, JimyeongSystem, ByeolmyeongSystem, YaksokSystem, GildongmuSystem, JajanggaSystem, HaemongSystem, SullaeSystem, PalssireumSystem, GonuSystem, KkeutmalSystem, SiltteugiSystem, ManittoSystem, UsanSystem, SangdamSystem, GeurimjaSystem, YetiyagiSystem, YeondaegiSystem, SugeonSystem, MugunghwaSystem, MuljipSystem, GuseulSystem, SokdamSystem, NaiteSystem, YaksonSystem, TtalkkukSystem, DakssaumSystem, SabangSystem, TtangttameokgiSystem, HwiparamSystem, NatjamSystem, TokkipulSystem, MindeulleSystem, AkasiaSystem, AengduSystem, HaedojiSystem, SomunSystem, BillyeoSystem, ChwihyangSystem, GohyangSystem, AjirangSystem, NoeulSystem, SaturiSystem, ChehadaSystem, DatumSystem, BuchimgaeSystem, OlchaengiSystem, JjilleSystem, SagwaSystem, HeungjeongSystem, OesangSystem, SimbureumSystem, SsiatSystem, ChosangSystem, HaejinSystem, CheotnunSystem, DarijwiSystem, AchimchejoSystem, KogolSystem, HeopungSystem, SeumugogaeSystem, GilannaeSystem, DaraekkiSystem, YakjangsuSystem, BanggwiSystem, SurungSystem, SalaonSystem, DeunggeukSystem, BunsilSystem, BeolleSystem, GwitturamiSystem, YeotdeutSystem, DalpaengiSystem, BammasilSystem, IreumSystem, MeoriSystem, IsakSystem, AnmaSystem, MeowiSystem, GoedamSystem, PulpiriSystem, GosumSystem, JiltuSystem, BuchuSystem, BangaSystem, ByeorukSystem, CheotmalSystem, HeolgiSystem, KijaegiSystem, ArcherySystem, KiteSystem, GrainJarSystem, SledSystem, LeveeSystem, MusicSystem, RabbitrySystem, BoarSystem, DolmenSystem, VillageSystem, SiteSystem, MarketSystem, MoodSystem, WeatherSystem, RecordSystem, PersistenceSystem, ViewSystem, AwaySystem,
            WorldCore):
    # 세계를 만들 때 부르는 순서 (자원 배치 다음)
    SYSTEM_INIT = ("init_village", "init_records", "init_weather", "init_persistence", "init_animals", "init_farming", "init_fishing", "init_dogs", "init_feast", "init_kiln", "init_weaving", "init_loom", "init_sickness", "init_mill", "init_bridge", "init_ferment", "init_beacon", "init_ondol", "init_music", "init_mushroom", "init_rack", "init_cairn", "init_kite", "init_grainjar", "init_sled", "init_jade", "init_silk", "init_charcoal", "init_icehouse", "init_tower", "init_sotdae", "init_brew", "init_rabbitry", "init_dolmen", "init_talchum", "init_beebox", "init_coop", "init_herbbed", "init_torchpost", "init_straw", "init_wildfire", "init_plague", "init_thatch", "init_scarecrow", "init_wolf", "init_iron", "init_smith", "init_compost", "init_tongbal", "init_seongmyo", "init_locust", "init_mosquito", "init_signpost", "init_pigpen", "init_bolt", "init_ganggang", "init_hail", "init_hwangsa", "init_snowload", "init_onsen", "init_cat", "init_dokkaebi", "init_jijin", "init_taepung", "init_cave", "init_snake", "init_heat", "init_soap", "init_sansatae", "init_banddi", "init_yeou", "init_angae", "init_kkachi", "init_jebi", "init_jangma", "init_binpan", "init_mujigae", "init_godrum", "init_balja", "init_seol", "init_dokhwasal", "init_mulsu", "init_ggotsaem", "init_hanpa", "init_gaeguri", "init_chamoe", "init_gireogi", "init_bunbong")
    # 매 틱 순서
    SYSTEM_STEPS = (
        "_step_clock",          # 해 지고 뜨는 순간 (호랑이 깨우기 / 돌려보내기)
        "_step_train",          # 다음 열차
        "_step_people",         # 이동, 행동 마무리, 배고픔·체온·체력
        "_step_sleep",          # 잠: 회복과 꿈
        "_step_mood",           # 기분 (웃음이 잦아든다)
        "_step_fires",          # 땔감 소모
        "_step_tigers",         # 호랑이
        "_step_animals",        # 동물
        "_step_dogs",           # 개: 들개 강아지, 따라오기, 짖기, 토끼 쫓기
        "_step_farming",        # 밭: 자라기, 토끼
        "_step_fishing",        # 물고기 다시 늘기, 얼음 구멍 다시 얼기
        "_step_feast",          # 잔치: 남은 시간, 끝나면 손님 셈
        "_step_kiln",           # 가마: 구리 굽기
        "_step_weaving",        # 물레·그물
        "_step_loom",           # 베틀
        "_step_sickness",       # 배탈·고뿔
        "_step_mill",           # 물레방아
        "_step_bridge",         # 다리 건너기
        "_step_ferment",        # 장독의 된장 익기
        "_step_beacon",         # 봉화
        "_step_ondol",          # 구들 식기, 구들방 잠
        "_step_sled",           # 개가 끄는 썰매
        "_step_jade",           # 옥 귀걸이 벗이 달려온다
        "_step_silk",           # 채반 누에가 자라 고치를 짓는다
        "_step_charcoal",       # 숯가마 뜸 들이기
        "_step_icehouse",       # 얼음 굴 얼음이 녹고, 가방 얼음도 녹는다
        "_step_brew",           # 술독: 막걸리가 괸다
        "_step_sotdae",         # 솟대: 밤 호랑이를 물리고 떠돌이를 마을로
        "_step_tower",          # 망루: 다가오는 호랑이를 알린다
        "_step_grainjar",       # 창고 쥐
        "_step_kite",           # 연 높이, 올려다보는 이웃
        "_step_cairn",          # 높은 돌탑 곁은 기분이 좋다
        "_step_rack",           # 덕장 말리기
        "_step_mushroom",       # 주민이 따 온 독버섯 먹기
        "_step_music",          # 흙피리 듣는 사람 세기
        "_step_talchum",        # 탈춤 구경꾼 세기·구경값
        "_step_beebox",         # 벌통: 벌 깃들기, 꿀 고이기
        "_step_coop",           # 닭장: 알 품기, 알 낳기
        "_step_herbbed",        # 약초밭: 약초 자라기
        "_step_torchpost",      # 횃대: 불 닳기, 폭우에 꺼짐
        "_step_straw",          # 도롱이: 비 속에서 보낸 시간
        "_step_giuje",          # 기우제: 다 빌고 나면 비가 올지
        "_step_wildfire",       # 산불: 불똥, 번짐, 그을림
        "_step_plague",         # 돌림병: 들어오고 옮고, 쑥 연기
        "_step_thatch",         # 이엉: 사람 집 지붕이 삭는다
        "_step_scarecrow",      # 참새 떼와 허수아비
        "_step_wolf",           # 겨울밤 늑대 떼와 가축
        "_step_iron",           # 쇠부리 가마
        "_step_smith",          # 이웃의 쇠 연장 부탁
        "_step_compost",        # 두엄 삭히기
        "_step_tongbal",        # 통발
        "_step_locust",         # 메뚜기 떼
        "_step_mosquito",       # 모기
        "_step_signpost",       # 표지 장대
        "_step_pigpen",         # 돼지우리
        "_step_hawk",           # 매 배고픔
        "_step_bolt",           # 폭우 속 벼락
        "_step_ganggang", "_step_hail", "_step_hwangsa", "_step_snowload", "_step_onsen", "_step_cat", "_step_rope", "_step_jumak", "_step_dokkaebi", "_step_jijin", "_step_taepung", "_step_cave", "_step_snake", "_step_heat", "_step_soap", "_step_sansatae", "_step_banddi", "_step_yeou", "_step_angae", "_step_kkachi", "_step_jebi", "_step_jangma", "_step_binpan", "_step_mujigae", "_step_godrum", "_step_balja", "_step_seol", "_step_dokhwasal", "_step_mulsu", "_step_ggotsaem", "_step_hanpa", "_step_seuraso", "_step_setakgi", "_step_undonghoe", "_step_nunsatae", "_step_jipdeuri", "_step_saengil", "_step_sanjeok", "_step_bomul", "_step_bihaenggi", "_step_agi", "_step_seongtan", "_step_punggyeong", "_step_hwabun", "_step_garakji", "_step_dotjari", "_step_keopi", "_step_mogihyang", "_step_sonnallo", "_step_orgol", "_step_noraejarang", "_step_gomin", "_step_siso", "_step_jongibae", "_step_chambit", "_step_mia", "_step_bidulgi", "_step_hoeori", "_step_oeroum", "_step_butak", "_step_nagne", "_step_gwaro", "_step_gongchagi", "_step_jultagi", "_step_kkotbat", "_step_haebaragi", "_step_eohang", "_step_saejip", "_step_dogam", "_step_wolcheok", "_step_jimyeong", "_step_byeolmyeong", "_step_yaksok", "_step_gildongmu", "_step_jajangga", "_step_sullae", "_step_palssireum", "_step_gonu", "_step_kkeutmal", "_step_siltteugi", "_step_manitto", "_step_usan", "_step_sangdam", "_step_yeondaegi", "_step_sugeon", "_step_mugunghwa", "_step_muljip", "_step_sokdam", "_step_ttalkkuk", "_step_natjam", "_step_somun", "_step_billyeo", "_step_gohyang", "_step_ajirang", "_step_chehada", "_step_datum", "_step_oesang", "_step_simbureum", "_step_haejin", "_step_cheotnun", "_step_darijwi", "_step_gilannae", "_step_daraekki", "_step_yakjangsu", "_step_banggwi", "_step_surung", "_step_deunggeuk", "_step_bunsil", "_step_dalpaengi", "_step_ireum", "_step_meori", "_step_isak", "_step_anma", "_step_gosum", "_step_jiltu", "_step_buchu", "_step_byeoruk", "_step_cheotmal", "_step_beokit", "_step_pyeongsang", "_step_gaeguri", "_step_chamoe", "_step_gireogi", "_step_bunbong", "_step_chilseok", "_step_jamjari", "_step_nunsaram", "_step_urung", "_step_sonagi", "_step_daljip", "_step_hwaro", "_step_ttok", "_step_mo", "_step_seori", "_step_bori", "_step_gorosoe", "_step_ddalgi", "_step_pyogo", "_step_oksusu", "_step_miku", "_step_malbeol", "_step_bongsua", "_step_buheong", "_step_eunhaeng", "_step_dukkeobi", "_step_yeonmot", "_step_ori", "_step_ilsik", "_step_yeondeung", "_step_darae", "_step_jeotgal", "_step_kkamagwi", "_step_cheongguk", "_step_otchil", "_step_jinchang", "_step_sareoreum", "_step_chukugi", "_step_jokjebi", "_step_sikmok", "_step_bobusang", "_step_sudal", "_step_uchigi", "_step_seolpi", "_step_jindeugi", "_step_odi", "_step_gwibalgi", "_step_gorani", "_step_dalmuri", "_step_dongsang", "_step_gye", "_step_byeol", "_step_suse", "_step_jangdok", "_step_jeonyeok", "_step_hwangap", "_step_sumba", "_step_yeotjangsu", "_step_ddakttagu", "_step_gaemi", "_step_geomi", "_step_megi", "_step_nongak", "_step_bungeo", "_step_jeongi", "_step_pyeonji", "_step_baljeon", "_step_seonpung", "_step_gyeongbo", "_step_jangpan", "_step_radio", "_step_jeonbong", "_step_naengjang", "_step_yangsu", "_step_yeongsa", "_step_tamjo", "_step_nanro", "_step_bulmaeul", "_step_uiwon", "_step_deulgeot", "_step_yeolgi", "_step_sopo", "_step_buljong", "_step_jeunggi", "_step_deungdae", "_step_radiator", "_step_chugeum", "_step_geullaideo", "_step_dwitgan", "_step_ondogye", "_step_gicha", "_step_sigyetap", "_step_sinhotan", "_step_geumgo", "_step_geonppang", "_step_tangpa", "_step_jjimjil", "_step_yeontan", "_step_ppeong", "_step_pungdeung", "_step_pachulso", "_step_jaepan", "_step_darimi", "_step_baduk", "_step_chisol", "_step_seongeo", "_step_yeomso", "_step_bumok",       # 강강술래 원 돌리기
        "_step_rabbitry",       # 올가미·토끼 우리
        "_step_dolmen",         # 큰 돌·고인돌
        "_step_weather",        # 계절·날씨·홍수 피해
        "_step_flood_current",  # 물살
        "_step_autosave",       # 자동 저장
        "_step_regrow",         # 자원 다시 자라기
    )
