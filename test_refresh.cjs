const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { join } = require('node:path');
const { test } = require('node:test');
const vm = require('node:vm');

test('background refresh yields to actions and keeps action feedback', async () => {
  const script = readFileSync(join(__dirname, 'index.html'), 'utf8')
    .match(/<script>([\s\S]*?)<\/script>/)[1];
  const elements = new Map();
  const requests = [];
  const stored = new Map();
  const views = [];
  const context = vm.createContext({
    document: {
      hidden: false,
      addEventListener() {},
      getElementById(id) {
        if (!elements.has(id)) elements.set(id, {add() {}});
        return elements.get(id);
      },
    },
    location: {protocol: 'http:'},
    sessionStorage: {getItem: name=>stored.get(name), setItem: (name,value)=>stored.set(name,value),
      removeItem: name=>stored.delete(name)},
    crypto: {getRandomValues: bytes=>bytes.fill(8)},
    Option: function Option() {},
    setInterval() {},
    AbortController,
    views,
    fetch(url, options) {
      return new Promise((resolve,reject) => requests.push({...options, resolve,reject}));
    },
  });
  vm.runInContext(script + '\nrender = data => views.push(data); token = "resident";', context);
  const run = code => vm.runInContext(code, context);
  const respond = (index, data, ok = true) => requests[index].resolve({ok, json: async () => data});

  const stale = run('refreshInBackground()');
  await run('refreshInBackground()');
  assert.equal(requests.length, 1);
  const move = run('send("move", {place:"장터"})');
  assert.equal(requests[0].signal.aborted, true);
  await run('refreshInBackground()');
  assert.equal(requests.length, 2);
  respond(1, {place: '장터', offers: [], regrow_seconds: 30, craft_job: {item: '갯벌화', remaining_ms: 1500}});
  await move;
  respond(0, {place: '숲', offers: [], craft_job: null});
  await stale;
  assert.deepEqual(views.map(view => view.place), ['장터']);
  assert.equal(elements.get('message').textContent, '장터에 도착했습니다.');

  const same = run('refreshInBackground()');
  respond(2, {place: '장터', offers: [], regrow_seconds: 25, craft_job: {item: '갯벌화', remaining_ms: 1000}});
  await same;
  assert.equal(views.length, 1);

  const changed = run('refreshInBackground()');
  respond(3, {place: '장터', offers: [{id: 5}], craft_job: {item: '갯벌화', remaining_ms: 0}});
  await changed;
  assert.equal(views[1].offers[0].id, 5);
  assert.equal(views[1].craft_job.remaining_ms, 0);

  const failure = run('refreshInBackground()');
  respond(4, {error: '일시 오류'}, false);
  await failure;
  assert.equal(views.length, 2);
  assert.equal(elements.get('message').textContent, '장터에 도착했습니다.');
  context.document.hidden = true;
  await run('refreshInBackground()');
  assert.equal(requests.length, 5);

  const transfer = run('transferWarehouse("warehouse_deposit","나무",2)');
  const original = JSON.parse(requests[5].body);
  requests[5].reject(new TypeError('connection lost'));
  await transfer;
  assert.equal(JSON.parse(stored.get('frost-warehouse-transfer')).id, original.request_id);
  await run('transferWarehouse("warehouse_deposit","나무",3)');
  assert.equal(requests.length, 6);
  const retry = run('retryWarehouseTransfer()');
  assert.deepEqual(JSON.parse(requests[6].body), original);
  respond(6, {place: '공동 창고'});
  await retry;
  assert.equal(stored.has('frost-warehouse-transfer'), false);
  context.document.hidden = false;
  run('updateView({place:"장터",board_stamp:"1:60",board:[{id:7}],hidden_board:[],recipe_stamp:"fixed",order_recipes:{tea:[{quality:80}]}})');
  const known = run('refreshInBackground()');
  assert.equal(JSON.parse(requests[7].body).board_stamp, '1:60');
  assert.equal(JSON.parse(requests[7].body).recipe_stamp, 'fixed');
  respond(7, {place: '장터', board_stamp: '1:60', board_unchanged: true,
    recipe_stamp: 'fixed', recipes_unchanged: true, offer_stamp: '장터:4', offers: [{id: 3}]});
  await known;
  assert.equal(views.at(-1).board[0].id, 7);
  assert.equal(views.at(-1).order_recipes.tea[0].quality, 80);
  assert.equal(views.at(-1).offers[0].id, 3);
  const delivery = run('startMarketRequest("deliver_order",{id:7,assignment:2,item:"보존식"})');
  const deliveryBody = JSON.parse(requests[8].body);
  requests[8].reject(new TypeError('connection lost after delivery'));
  await delivery;
  assert.equal(JSON.parse(stored.get('frost-order-delivery')).assignment, 2);
  assert.equal(elements.get('delivery-retry').hidden, false);
  const confirmation = run('retryMarketRequest("deliver_order")');
  assert.deepEqual(JSON.parse(requests[9].body), deliveryBody);
  respond(9, {place: '장터', orders: [{id: 7, status: 'completed'}]});
  await confirmation;
  assert.equal(stored.has('frost-order-delivery'), false);
  assert.equal(elements.get('delivery-retry').hidden, true);
  const exchange = run('startMarketRequest("buy",{id:9,item:"나무"})');
  const purchaseBody = JSON.parse(requests[10].body);
  assert.equal(purchaseBody.confirm_replay, true);
  requests[10].reject(new TypeError('connection lost after purchase'));
  await exchange;
  assert.equal(elements.get('purchase-retry').hidden, false);
  const purchase = run('retryMarketRequest("buy")');
  assert.deepEqual(JSON.parse(requests[11].body), purchaseBody);
  respond(11, {place: '장터', offers: []});
  await purchase;
  assert.equal(stored.has('frost-market-purchase'), false);
  const craft = run('settleCraft("collect_craft","0123456789abcdef")');
  const craftBody = JSON.parse(requests[12].body);
  assert.equal(craftBody.confirm_replay, true);
  requests[12].reject(new TypeError('connection lost after collection'));
  await craft;
  assert.equal(JSON.parse(stored.get('frost-craft-settlement')).jobId, craftBody.job_id);
  assert.equal(elements.get('craft-retry').hidden, false);
  const retryCraft = run('retryCraft()');
  assert.deepEqual(JSON.parse(requests[13].body), craftBody);
  respond(13, {place: '장터', craft_receipts: [{item: '보존식', status: 'collected'}]});
  await retryCraft;
  assert.equal(stored.has('frost-craft-settlement'), false);
  assert.equal(elements.get('craft-retry').hidden, true);
  const repair = run('startRepair("repair_complete",{id:42})');
  const repairBody = JSON.parse(requests[14].body);
  requests[14].reject(new TypeError('connection lost after repair'));
  await repair;
  assert.equal(JSON.parse(stored.get('frost-repair-settlement')).details.id, 42);
  assert.equal(elements.get('repair-retry').hidden, false);
  const retryRepair = run('retryRepair()');
  assert.deepEqual(JSON.parse(requests[15].body), repairBody);
  respond(15, {place: '재봉 작업대', footwear_orders: [{id: 42, status: 'completed'}]});
  await retryRepair;
  assert.equal(stored.has('frost-repair-settlement'), false);
  assert.equal(elements.get('repair-retry').hidden, true);
  const unavailable = run('startMarketRequest("buy",{id:11,item:"서리 열매"})');
  requests[16].resolve({ok:false,status:400,json:async()=>({error:'매물이 없습니다.'})});
  await unavailable;
  assert.equal(stored.has('frost-market-purchase'), false);
  assert.equal(JSON.parse(requests[17].body).command, 'status');
  respond(17, {place:'언덕 교역소', offers:[{id:12}]});
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(views.at(-1).offers[0].id, 12);
  assert.equal(elements.get('message').textContent, '매물이 없습니다.');
  run('updateView({place:"장터",offer_stamp:"장터:8",offers:[{id:71}]})');
  const sameOffers = run('refreshInBackground()');
  assert.equal(JSON.parse(requests[18].body).offer_stamp, '장터:8');
  respond(18, {place: '장터', offer_stamp: '장터:8', offers_unchanged: true, orders: []});
  await sameOffers;
  assert.equal(views.at(-1).offers[0].id, 71);
  const differentMarket = run('refreshInBackground()');
  respond(19, {place:'해안 교역소', offer_stamp:'해안 교역소:0', offers:[]});
  await differentMarket;
  assert.deepEqual(views.at(-1).offers, []);

  const ledge = '동쪽 돌턱';
  const panel = {children: [], replaceChildren() { this.children = []; },
    append(...nodes) { this.children.push(...nodes); }};
  context.document.createElement = () => ({children: [], append(...nodes) { this.children.push(...nodes); }});
  context.ledgePanel = panel;
  run('render = data => renderHarvestPath(ledgePanel, data.harvest_route);');
  const open = {place:ledge,item:'부싯돌',route:[],open:true,stock:1};
  context.ledgeOpen = {place:ledge, harvest_route:open};
  run('updateView(ledgeOpen);');
  const gather = () => panel.children.find(node=>node.textContent==='부싯돌 채집');
  assert.equal(gather().disabled, false);
  const empty = run('refreshInBackground()');
  assert.equal(JSON.parse(requests[20].body).harvest_target, ledge);
  respond(20, {place:ledge, harvest_route:{...open,stock:0}});
  await empty;
  assert.equal(gather().disabled, true);
  const winter = run('refreshInBackground()');
  respond(21, {place:ledge, harvest_route:{...open,open:false,stock:null,route:null,
    harvest_return:{at_source:true,route:['돌턱 내리막','자작나무 귀환길','동쪽 바위 쉼터'],
      arrival:{warmth:25,hunger:40}}}});
  await winter;
  assert.equal(gather(), undefined);
  assert.ok(panel.children.some(node=>node.textContent==='쉼터로 돌아가기 · 돌턱 내리막'));
  assert.equal(elements.get('message').textContent, '매물이 없습니다.');
  const shrub='동쪽 서리 덤불';
  const ridge='동쪽 고갯마루';
  const camp='동쪽 돌담 쉼터';
  const travel={item:'서리 열매차',station:camp,method_index:0,order_id:31,assignment:2};
  const staging={place:shrub,item:'서리 열매',open:false,route:null,recipe_trip:travel,
    missing_materials:{'서리 열매':1},station_route:{route:[]},
    early_entry:{route:[ridge,camp],at:1800,arrival:{warmth:90,hunger:70}}};
  context.preFrost={place:'동쪽 바위 쉼터',harvest_route:staging};
  run('updateView(preFrost);');
  const advance=panel.children.find(node=>node.textContent==='돌담으로 먼저 이동 · '+ridge).onclick();
  assert.equal(JSON.parse(requests[22].body).harvest_target, shrub);
  assert.deepEqual(JSON.parse(requests[22].body).recipe_trip, travel);
  respond(22, {place:ridge,harvest_route:{...staging,early_entry:{...staging.early_entry,route:[camp]}}});
  await advance;
  const frost=run('refreshInBackground()');
  assert.equal(JSON.parse(requests[23].body).harvest_target, shrub);
  assert.deepEqual(JSON.parse(requests[23].body).recipe_trip,travel);
  respond(23, {place:camp,harvest_route:{...staging,open:true,stock:2,route:['돌담 잔가지터',shrub],early_entry:null}});
  await frost;
  assert.ok(!panel.children.some(node=>node.textContent.includes('돌담으로 먼저 이동')));
  assert.ok(panel.children.some(node=>node.textContent==='채집하러 이동 · 돌담 잔가지터'));
  context.lateFrost={place:'동쪽 바위 쉼터',harvest_route:{...staging,
    early_entry:{...staging.early_entry,misses_deadline:true},
    exchange_alternatives:[
      {market:'장터',item:'서리 열매',price:'나무',quality:null,can_pay:false,payment_after_warehouse:true,
       after_warehouse:{나무:1},warehouse_market_route:{route:['장터'],arrival:{warmth:45,hunger:60}},
       route:['오리나무 둔치']},
      {market:'장터',item:'서리 열매차',price:'나무',quality:85,can_pay:true,route:['오리나무 둔치'],
       after_warehouse:{},remaining_order:0}
    ]}};
  run('updateView(lateFrost);');
  assert.ok(panel.children.some(node=>node.textContent.includes('주문 마감에 늦습니다')));
  assert.ok(!panel.children.some(node=>node.textContent.includes('돌담으로 먼저 이동')));
  assert.ok(panel.children.some(node=>node.children?.some(child=>child.textContent?.includes('교환하러 이동'))));
  assert.ok(panel.children.some(node=>node.textContent?.includes('교환 후 제작 없이 납품 가능')));
  assert.ok(panel.children.some(node=>node.textContent?.includes('창고 출고와 교환으로 제작 재료 충족')));
  assert.ok(panel.children.some(node=>/창고 출고 후 지불 가능.*창고 출고 후 교환 시 부족 나무 1개/.test(node.textContent)));
  assert.ok(panel.children.some(node=>/창고에서 장터까지 1칸.*교환 도착 체온 45/.test(node.textContent)));
  context.partialNuts={place:'장터',harvest_route:{place:'밤나무 골짜기',item:'산밤',open:true,route:['물가'],stock:1,
    recipe_trip:{item:'산밤 보존식',station:'모닥불',method_index:0},
    station_route:{route:['모닥불']},missing_materials:{산밤:2}}};
  run('updateView(partialNuts);');
  assert.ok(panel.children.some(node=>node.textContent?.includes('필요 2개 중 여기서 1개 가능')));
  assert.ok(panel.children.some(node=>node.textContent==='채집하러 이동 · 물가'));
  const winterOrder={item:'산밤 보존식',station:'모닥불',method_index:0,order_id:91,assignment:3};
  context.warehousePlan={place:'공동 창고',harvest_route:{recipe_trip:winterOrder,missing_materials:{산밤:1},
    station_route:{route:['장터','모닥불']},warehouse_alternative:{route:[],supplies:{산밤:1},
      remaining_materials:{},station:{place:'모닥불',route:['장터','모닥불'],arrival:{warmth:55,hunger:42},
        recovery:[{command:'eat',item:'서리 열매차'}]}}}};
  run('updateView(warehousePlan);');
  assert.ok(panel.children.some(node=>/출고 뒤 제작 재료 충족.*모닥불까지 2칸.*도착 체온 55/.test(node.textContent)));
  assert.ok(panel.children.some(node=>node.textContent==='서리 열매차 먹고 출발 준비'));
  const withdraw=panel.children.flatMap(node=>node.children||[])
    .find(node=>node.textContent==='산밤 1개 출고').onclick();
  const stockRequest=JSON.parse(requests[24].body);
  assert.equal(stockRequest.command,'warehouse_withdraw');
  assert.deepEqual(stockRequest.recipe_trip,winterOrder);
  assert.equal(stockRequest.quantity,1);
  assert.ok(stockRequest.request_id);
  respond(24,{place:'공동 창고',harvest_route:{...context.warehousePlan.harvest_route,
    warehouse_alternative:null,missing_materials:{}}});
  await withdraw;
  assert.ok(!panel.children.flatMap(node=>node.children||[]).some(node=>node.textContent==='산밤 1개 출고'));
  context.partialWarehouse={...context.warehousePlan,harvest_route:{...context.warehousePlan.harvest_route,
    missing_materials:{산밤:2},warehouse_alternative:{...context.warehousePlan.harvest_route.warehouse_alternative,
     remaining_materials:{산밤:1}}}};
  run('updateView(partialWarehouse);');
  assert.ok(panel.children.some(node=>node.textContent?.includes('출고 뒤 부족 산밤 1개')));
  context.multiSupply={...context.warehousePlan,harvest_route:{...context.warehousePlan.harvest_route,
    missing_materials:{나무:1,산밤:1},warehouse_alternative:{...context.warehousePlan.harvest_route.warehouse_alternative,
     supplies:{나무:1,산밤:1}}}};
  run('updateView(multiSupply);');
  assert.ok(panel.children.flatMap(node=>node.children||[]).some(node=>node.textContent==='나무 1개 출고'));
  assert.ok(panel.children.flatMap(node=>node.children||[]).some(node=>node.textContent==='산밤 1개 출고'));
  const staleStock=panel.children.flatMap(node=>node.children||[])
    .find(node=>node.textContent==='산밤 1개 출고').onclick();
  requests[25].resolve({ok:false,status:400,json:async()=>({error:'공동 창고 재고가 부족합니다.'})});
  await staleStock;
  assert.equal(JSON.parse(requests[26].body).command,'status');
  assert.deepEqual(JSON.parse(requests[26].body).recipe_trip,winterOrder);
  respond(26,{place:'공동 창고',harvest_route:{...context.warehousePlan.harvest_route,warehouse_alternative:null}});
  await new Promise(resolve=>setImmediate(resolve));
  assert.ok(!panel.children.flatMap(node=>node.children||[]).some(node=>node.textContent==='산밤 1개 출고'));
  assert.equal(elements.get('message').textContent,'공동 창고 재고가 부족합니다.');
  context.lastSupply={...context.multiSupply,harvest_route:{...context.multiSupply.harvest_route,
    missing_materials:{나무:1},warehouse_alternative:{...context.multiSupply.harvest_route.warehouse_alternative,
     supplies:{나무:1}}}};
  run('updateView(lastSupply);');
  const lastButtons=panel.children.flatMap(node=>node.children||[]);
  assert.ok(lastButtons.some(node=>node.textContent==='나무 1개 출고'));
  assert.ok(!lastButtons.some(node=>node.textContent==='산밤 1개 출고'));
  context.readySupply={...context.lastSupply,harvest_route:{...context.lastSupply.harvest_route,
    missing_materials:{},warehouse_alternative:null}};
  run('updateView(readySupply);');
  assert.ok(!panel.children.flatMap(node=>node.children||[]).some(node=>node.textContent?.includes('출고')));
  assert.ok(panel.children.some(node=>node.textContent==='제작 재료를 모두 모았습니다.'));
});

test('order panel renders active orders and personal history independently', () => {
  const script = readFileSync(join(__dirname, 'index.html'), 'utf8')
    .match(/<script>([\s\S]*?)<\/script>/)[1];
  const elements = new Map();
  function element() {
    return {
      children: [],
      style: {},
      focus() { this.focused = true; },
      attributes: {},
      setAttribute(name, value) { this.attributes[name] = value; },
      textContent: '',
      add() {},
      append(...children) { this.children.push(...children); },
      replaceChildren(...children) { this.children = children; },
    };
  }
  const doc = {
    addEventListener() {},
    createElement: element,
    getElementById(id) {
      if (!elements.has(id)) elements.set(id, element());
      return elements.get(id);
    },
  };
  const order = {requester: '요리 주민', item: '곡식죽', quantity: 1, minimum: 85,
    reward: '나무', deadline: 1, materials: {}, assigned: true, assignment: 4, eligible_quantity: 1};
  const view = {
    player: {bag: {}, quality: {}},
    offers: [], place: '장터', destinations: ['서쪽 시험 지점'], history_next: 1, shelter_route: ['서쪽 시험 지점','집'], shelter_cost: {hunger: 4, warmth: 8},
    map: [{name: '서쪽 시험 지점', x: -1, y: -1}, {name: '장터', x: 2, y: 1}],
    world: {day: 1, weather: '가을', weather_changes_at: 900, tide_changes_at: 120},
    order_recipes: {'곡식죽': [{quality: 85, places: ['모닥불'], seconds: 6,
      minimum_xp: 3, profession: '요리', materials: {'곡식': 2}}]},
    orders: [
      {...order, id: 2, status: 'accepted'},
      {...order, id: 1, status: 'completed'},
    ],
  };
  const context = vm.createContext({
    document: doc, location: {protocol: 'http:'}, sessionStorage: {getItem() {}},
    Option: function Option() {}, setInterval() {}, clearTimeout() {}, view,
  });
  doc.getElementById('order-item').value = '곡식죽';
  doc.getElementById('minimum').valueAsNumber = 90;
  view.harvest_conditions = [
    {place: '곡식밭', item: '곡식', open: false},
    {place: '소나무 숲', item: '송진', open: true, stock: 2, capacity: 3, regrow_at: 30, changes_at: 50},
  ];
  vm.runInContext(script + '\nrender(view);', context);
  vm.runInContext(`renderRepair({bag:{나무:1},footwear:'갯벌화',footwear_quality:90,footwear_condition:40},[
    {id:1,requester:'의뢰 주민',item:'방한화',quality:null,condition:20,reward:'나무',deadline:10,status:'open',mine:false},
    {id:2,requester:'내 주문',item:'갯벌화',quality:90,condition:30,reward:'생선',status:'completed',mine:true}
  ],true);`, context);
  assert.equal(elements.get('repair-panel').hidden, false);
  assert.equal(elements.get('repair-form').hidden, false);
  assert.equal(elements.get('repair-open').children[0].children.at(-1).disabled, true);
  assert.match(elements.get('repair-closed').children[0].children.at(-1), /수선 완료/);
  vm.runInContext(`renderRepair({bag:{}},[{id:1,requester:'내 주문',item:'방한화',quality:null,
    condition:20,reward:'나무',deadline:10,status:'open',mine:true}],false);`, context);
  assert.equal(elements.get('repair-form').hidden, true);
  assert.equal(elements.get('repair-panel').hidden, false);
  assert.equal(elements.get('repair-open').children[0].children.length, 1);
  vm.runInContext(`renderRepair({bag:{}},[],true,20,40);`, context);
  assert.deepEqual(elements.get('repair-pages').children.map(node=>node.textContent),
    ['처음 의뢰 목록','다음 수선 의뢰']);
  vm.runInContext(`renderRepair({bag:{나무:3},footwear:'갯벌화',footwear_quality:90,footwear_condition:30},[
    {id:3,requester:'내 주문',item:'갯벌화',quality:90,condition:40,reward:'나무',reward_quantity:2,
      status:'completed',mine:true}
  ],true);`, context);
  const reuse = elements.get('repair-closed').children[0].children.at(-1);
  assert.equal(reuse.textContent, '이 조건으로 다시 작성');
  reuse.onclick();
  assert.equal(elements.get('repair-pair').value, 'worn');
  assert.equal(elements.get('repair-pair').focused, true);
  assert.equal(elements.get('repair-reward').value, '나무');
  assert.equal(elements.get('repair-quantity').value, 2);
  assert.match(elements.get('repair-selected-materials').textContent, /가죽 1/);



  vm.runInContext(`recipeGuide={'돌굴 생선구이':[{quality:85,places:['돌굴 쉼터'],materials:{생선:1,부싯돌:1},seconds:5}]};
    recipeBag={생선:1};
    materialSources=[{place:'물가',item:'생선',open:true,stock:2},{place:'바람 고개',item:'부싯돌',open:false,changes_at:90}];
    caveRecipeRoute={route:['물가','돌굴 쉼터'],arrival:{warmth:30,hunger:60}};
    $('order-item').value='돌굴 생선구이'; renderOrderRecipe();`, context);
  const caveRecipe = elements.get('order-recipe').children[0];
  assert.match(caveRecipe.textContent,/물가 · 재고 2개.*바람 고개 · 현재 채집 중단.*1개 부족/);
  assert.equal(caveRecipe.children.at(-1).textContent,'돌굴로 출발 · 물가');
  vm.runInContext(`const routeRequests=[]; const originalSend=send;
    send=(command,extra)=>routeRequests.push({command,...extra});
    materialSources[1].open=true;
    recipeHarvestRoute={...materialSources[1],stock:2,route:['물가','바람 고개'],arrival:{warmth:50,hunger:70}};
    renderOrderRecipe();`, context);
  const recipeWithPath = elements.get('order-recipe').children[0];
  const routeButtons = recipeWithPath.children.filter(node=>node.textContent?.includes('채집 길 보기'));
  assert.deepEqual(Array.from(routeButtons,node=>node.textContent), ['부싯돌 채집 길 보기 · 바람 고개']);
  routeButtons[0].onclick();
  const path = recipeWithPath.children.at(-1);
  assert.match(path.children[0].textContent, /물가 → 바람 고개.*예상 체온 50 \/ 포만감 70/);
  path.children.at(-1).onclick();
  assert.equal(vm.runInContext('JSON.stringify(routeRequests)', context), JSON.stringify([
    {command:'status',harvest_target:'바람 고개',recipe_trip:{item:'돌굴 생선구이',station:'돌굴 쉼터',method_index:0}}, {command:'move',place:'물가'},
  ]));
  recipeWithPath.children.find(node=>node.textContent==='제작 길 보기 · 돌굴 쉼터').onclick();
  assert.equal(vm.runInContext('JSON.stringify(routeRequests.at(-1))', context), JSON.stringify({
    command:'status',harvest_target:null,recipe_trip:{item:'돌굴 생선구이',station:'돌굴 쉼터',method_index:0}
  }));
  vm.runInContext(`renderHarvestPath($('harvest-route'),{
    recipe_trip:{item:'돌굴 생선구이',station:'돌굴 쉼터',method_index:0},
    missing_materials:{},station_route:{route:['돌굴 쉼터']}
  });`, context);
  const directPath = elements.get('harvest-route').children;
  assert.deepEqual(directPath.map(node=>node.textContent),[
    '경로 접기','제작 재료를 모두 모았습니다.','돌굴 생선구이 제작 장소 · 돌굴 쉼터 · 돌굴 쉼터',
    '제작 장소로 이동 · 돌굴 쉼터'
  ]);
  directPath[0].onclick();
  assert.equal(vm.runInContext('JSON.stringify(routeRequests.at(-1))', context), JSON.stringify({
    command:'status',harvest_target:null,recipe_trip:null
  }));
  vm.runInContext(`renderHarvestPath($('harvest-route'),{
    recipe_trip:{item:'돌굴 생선구이',station:'돌굴 쉼터',method_index:0},
    missing_materials:{부싯돌:1},station_route:{route:['돌굴 쉼터']},
    reopening_sources:[{item:'부싯돌',at:120,places:['바람 고개','얼음 협곡']}]
  });`, context);
  assert.match(elements.get('harvest-route').children[2].textContent,
    /부싯돌 채집 중단.*먼저 재개 예정 · 바람 고개, 얼음 협곡/);

  vm.runInContext(`recipeHarvestRoute.recipe_trip={item:'돌굴 생선구이',station:'돌굴 쉼터',method_index:0};
    recipeHarvestRoute.missing_materials={부싯돌:1};
    recipeHarvestRoute.alternative_sources=[{item:'생선',place:'물가',stock:2,steps:3,
      arrival:{warmth:48,hunger:70}}];
    recipeHarvestRoute.route=[];
    recipeHarvestRoute.station_route={route:['돌굴 쉼터'],arrival:{warmth:40,hunger:60}};
    renderOrderRecipe();`, context);
  const returnPath = elements.get('order-recipe').children[0].children.at(-1);
  assert.match(returnPath.children[2].textContent, /남은 재료 · 부싯돌 1개/);
  returnPath.children[3].onclick();
  assert.equal(vm.runInContext('routeRequests.at(-1).command', context), 'gather');
  const alternate = returnPath.children[4];
  assert.match(alternate.textContent, /생선 채집 길 · 물가 · 재고 2개 · 3칸 · 예상 체온 48 \/ 포만감 70/);
  alternate.onclick();
  assert.equal(vm.runInContext('JSON.stringify(routeRequests.at(-1))', context), JSON.stringify({
    command:'status',harvest_target:'물가',
    recipe_trip:{item:'돌굴 생선구이',station:'돌굴 쉼터',method_index:0},
  }));
  assert.match(returnPath.children.at(-2).textContent, /돌굴 생선구이 제작 장소.*예상 체온 40/);
  returnPath.children.at(-1).onclick();
  assert.equal(vm.runInContext('JSON.stringify(routeRequests.at(-1))', context),
    JSON.stringify({command:'move',place:'돌굴 쉼터'}));
  vm.runInContext(`craftCapacity={cave_fish:{maximum:1,reason:null}}; craftButtons=[];
    $('craft-quantity').valueAsNumber=1;
    renderHarvestPath($('harvest-route'),{...recipeHarvestRoute,route:['바람 고개'],
     missing_materials:{},alternative_sources:[],station_method:'cave_fish',
     station_route:{route:[]}},false);
    updateCraftAvailability();`, context);
  const start = elements.get('harvest-route').children.at(-1);
  assert.equal(start.textContent,'돌굴 생선구이 제작 시작');
  assert.equal(start.disabled,false);
  start.onclick();
  assert.equal(vm.runInContext('JSON.stringify(routeRequests.at(-1))', context),
    JSON.stringify({command:'craft',method:'cave_fish'}));
  vm.runInContext(`$('craft-quantity').valueAsNumber=2; updateCraftAvailability();`, context);
  assert.equal(start.disabled,true);
  vm.runInContext(`craftCapacity={cave_fish:{maximum:2,reason:null}}; craftButtons=[];
    $('craft-quantity').valueAsNumber=1;
    renderHarvestPath($('harvest-route'),{...recipeHarvestRoute,route:[],
     missing_materials:{},alternative_sources:[],station_method:'cave_fish',
     craft_goal:{id:91,remaining:2,batch:2},station_route:{route:[]}},false);
    updateCraftAvailability();`, context);
  const batch = elements.get('harvest-route').children.at(-1);
  assert.equal(batch.textContent,'돌굴 생선구이 2개 제작 시작');
  assert.equal(batch.disabled,false);
  batch.onclick();
  assert.equal(vm.runInContext('JSON.stringify(routeRequests.at(-1))', context),
    JSON.stringify({command:'craft',method:'cave_fish',quantity:2}));
  vm.runInContext(`craftCapacity.cave_fish.maximum=1; updateCraftAvailability();`, context);
  assert.equal(batch.disabled,true);
  vm.runInContext(`craftButtons=[];
    renderHarvestPath($('harvest-route'),{...recipeHarvestRoute,open:true,route:[],stock:0,
     regrow_at:120,changes_at:180,missing_materials:{부싯돌:1},
     craft_goal:{id:91,remaining:2,batch:2},station_method:'cave_fish',station_route:{route:[]}},false);
    updateCraftAvailability();`, context);
  const partialPath = elements.get('harvest-route').children;
  assert.match(partialPath[0].textContent, /재고 0개.*한 개 재생 예정.*채집 중단 예정/);
  const partial = partialPath.at(-1);
  assert.equal(partial.textContent,'돌굴 생선구이 1개 제작 시작');
  assert.equal(partial.disabled,false);
  partial.onclick();
  assert.equal(vm.runInContext('JSON.stringify(routeRequests.at(-1))', context),
    JSON.stringify({command:'craft',method:'cave_fish',quantity:1}));
  vm.runInContext(`renderHarvestPath($('harvest-route'),{...recipeHarvestRoute,
    craft_goal:{id:91,remaining:0,batch:0,in_progress:2}
  });`, context);
  const waitingPath = elements.get('harvest-route').children;
  assert.deepEqual(waitingPath.map(node=>node.textContent),
    ['주문 #91 · 돌굴 생선구이 2개 제작 중 또는 수령 대기', '경로 접기']);
  vm.runInContext(`renderHarvestPath($('harvest-route'),{...recipeHarvestRoute,
    craft_goal:{id:91,remaining:0,batch:0,in_progress:2},
    craft_departure:{market:'장터',route:['고지대 굽잇길','장터'],weather:'폭설',
      arrival:{warmth:0,hunger:22},shelter_detour:['고지대 쉼터'],
      recovery:[{command:'use_shared_fire'},{command:'eat',item:'산밤'}]},craft_late:true
  });`, context);
  assert.match(elements.get('harvest-route').children[0].textContent,
    /제작 완료 예상 · 폭설 · 장터 · 예상 경로 고지대 굽잇길 → 장터.*도착 예상 체온 0 \/ 포만감 22.*회복하세요.*예상 대피 경로 고지대 쉼터.*주문 마감에 늦습니다/);

  const recoveryPath = elements.get('harvest-route').children;
  recoveryPath[1].onclick();
  recoveryPath[2].onclick();
  assert.equal(vm.runInContext('JSON.stringify(routeRequests.slice(-2))', context), JSON.stringify([
    {command:'use_shared_fire'},{command:'eat',item:'산밤'}
  ]));
  vm.runInContext(`renderHarvestPath($('harvest-route'),{...recipeHarvestRoute,
    delivery_route:{market:'장터',quantity:1,minimum:85,route:['바위 내리막','장터'],
      arrival:{warmth:15,hunger:30}}});`, context);
  const deliveryPath = elements.get('harvest-route').children;
  assert.equal(deliveryPath.length, 3);
  assert.equal(deliveryPath[0].textContent, '경로 접기');
  assert.match(deliveryPath.at(-2).textContent, /납품 장소 · 장터.*바위 내리막 → 장터.*예상 체온 15/);
  deliveryPath.at(-1).onclick();
  assert.equal(vm.runInContext('JSON.stringify(routeRequests.at(-1))', context),
    JSON.stringify({command:'move',place:'바위 내리막'}));
  vm.runInContext(`startMarketRequest=(command,row)=>routeRequests.push({command,id:row.id,assignment:row.assignment});
    renderHarvestPath($('harvest-route'),{...recipeHarvestRoute,
     delivery_route:{id:12,assignment:4,market:'장터',quantity:1,minimum:85,route:[]}});`, context);
  const submit = elements.get('harvest-route').children.at(-1);
  assert.equal(submit.textContent,'주문 #12 납품');
  submit.onclick();
  assert.equal(vm.runInContext('JSON.stringify(routeRequests.at(-1))', context),
    JSON.stringify({command:'deliver_order',id:12,assignment:4}));
  vm.runInContext(`renderHarvestPath($('harvest-route'),{...recipeHarvestRoute,
    delivery_route:{id:12,assignment:4,market:'장터',quantity:1,minimum:85,route:[],deadline:110},
    delivery_alternatives:[{id:13,market:'언덕 교역소',quantity:1,minimum:85,route:null,deadline:95,reopens_at:120}]
  });`, context);
  assert.match(elements.get('harvest-route').children.at(-1).textContent,
    /언덕 교역소.*현재 통행로 없음.*마감.*통행 재개 예정.*마감 전 이 길로 납품 불가/);
  vm.runInContext(`renderHarvestPath($('harvest-route'),{...recipeHarvestRoute,
    delivery_route:{id:12,market:'장터',quantity:1,minimum:85,route:[]},
    delivery_alternatives:[{id:13,market:'언덕 교역소',quantity:1,minimum:85,route:['북쪽 강둑'],
      arrival:{warmth:15,hunger:0},recovery:[{command:'eat',item:'산밤'}]}]
  });`, context);
  const candidatePath = elements.get('harvest-route').children;
  assert.equal(candidatePath[2].textContent, '주문 #12 납품');
  assert.match(candidatePath[3].textContent, /언덕 교역소.*포만감 0/);
  assert.equal(candidatePath[4].textContent, '산밤 먹고 출발 준비');

  vm.runInContext(`renderHarvestPath($('harvest-route'),{...recipeHarvestRoute,route:[],
    missing_materials:{부싯돌:1},station_route:{route:[]},
    craft_goal:{id:91,remaining:2,batch:2},
    delivery_route:{id:12,assignment:4,market:'장터',quantity:1,minimum:85,route:[]}
  });`, context);
  const mixedPath = elements.get('harvest-route').children;
  assert.equal(mixedPath[2].textContent, '주문 #12 납품');
  assert.ok(mixedPath.some(node=>node.textContent==='남은 재료 · 부싯돌 1개'));
  vm.runInContext(`renderHarvestPath($('harvest-route'),{
    place:'동쪽 샘터',item:'생선',open:false,route:null,
    missing_materials:{생선:1},craft_goal:{id:92,remaining:1,batch:1},craft_deadline:2400,
    recipe_trip:{item:'정성 보존식',station:'동쪽 돌담 쉼터',method_index:0,order_id:92,assignment:4},
    station_route:{route:null,reopens_at:3600,reopening_misses_deadline:true,
      reopening:{weather:'가을',route:['동쪽 고갯마루','동쪽 돌담 쉼터'],arrival:{warmth:60,hunger:50}},
      alternatives:[{place:'모닥불',route:['오리나무 둔치'],arrival:{warmth:30,hunger:0},
        recovery:[{command:'eat',item:'서리 열매차'}],shelter_detour:['물길 바람막이']}]}
  });`, context);
  const fallbackPath = elements.get('harvest-route').children;
  assert.ok(fallbackPath.some(node=>/다시 열리면 주문 마감에 늦습니다/.test(node.textContent)));
  assert.ok(fallbackPath.some(node=>/가을 재개 시 예상 제작 길.*동쪽 고갯마루.*도착 체온 60/.test(node.textContent)));
  assert.ok(!fallbackPath.some(node=>node.textContent==='제작 장소로 이동 · 동쪽 고갯마루'));
  assert.ok(fallbackPath.some(node=>node.textContent==='서리 열매차 먹고 출발 준비'));
  assert.ok(fallbackPath.some(node=>node.textContent==='모닥불 출발 전 먼저 대피 · 물길 바람막이'));
  fallbackPath.find(node=>node.textContent==='같은 제작법 · 모닥불 · 1칸 · 예상 체온 30 / 포만감 0').onclick();
  assert.equal(vm.runInContext('JSON.stringify(routeRequests.at(-1))', context), JSON.stringify({
    command:'status',harvest_target:'동쪽 샘터',
    recipe_trip:{item:'정성 보존식',station:'모닥불',method_index:0,order_id:92,assignment:4}
  }));
  vm.runInContext(`renderHarvestPath($('harvest-route'),{
    place:'돌담 잔가지터',item:'나무',open:true,stock:1,route:null,
    reopening:{weather:'찬비',stock:2},reopening_misses_deadline:true,
    available_source:'눈바람 전망턱',alternative_sources:[{place:'눈바람 전망턱',item:'나무',stock:1,steps:8,
      recovery:[{command:'eat',item:'서리 열매차'}],
      field_return:{route:['돌담 바람길','동쪽 돌담 쉼터'],arrival:{warmth:0,hunger:30},
        recovery:[{command:'eat',item:'서리 열매차'}]}}],
    recipe_trip:{item:'정성 보존식',station:'동쪽 돌담 쉼터',method_index:0},
    missing_materials:{나무:1},station_route:{route:null}
  });`, context);
  const disconnected = elements.get('harvest-route').children;
  assert.ok(disconnected.some(node=>/현재 통행로 없음.*통행이 재개될 때까지.*마감/.test(node.textContent)));
  assert.ok(disconnected.some(node=>/나무 지금 채집 가능 · 눈바람 전망턱.*귀환 돌담 바람길.*도착 체온 0.*왕복에 회복 필요/.test(node.textContent)));
  assert.equal(disconnected.filter(node=>node.textContent==='서리 열매차 먹고 출발 준비').length,1);
  assert.ok(!disconnected.some(node=>node.textContent.includes('채집하러 이동')));
  vm.runInContext(`renderHarvestPath($('harvest-route'),{
    place:'오리나무 둔치',item:'나무',open:false,route:null,
    reopening:{weather:'가을',stock:2},reopening_misses_deadline:true,
    harvest_return:{at_source:true,route:['자갈 물굽이','얼음 골짜기 쉼터'],
      arrival:{warmth:0,hunger:0},recovery:[{command:'eat',item:'산밤'}],
      windbreak:{route:['자갈 물굽이','물길 바람막이'],arrival:{warmth:5,hunger:4},
        shared_fire:{wood:1,used:false},warming_source:'shared_fire',
        craft_wood:{reserved:2,spare:0,missing:1},
        warmed_return:{arrival:{warmth:16,hunger:0},recovery:[{command:'eat',item:'산밤'}]}}}
  });`, context);
  const thawPath=elements.get('harvest-route').children;
  vm.runInContext(`renderHarvestPath($('harvest-route'),{
    place:'갯벌',item:'조개',open:false,route:null,changes_at:240,
    route_reopens_at:240,reopening:{tide:'썰물',stock:4},reopening_misses_deadline:true,
    reopening_route:{route:['갯벌'],arrival:{warmth:70,hunger:0},
      shelter_detour:['모닥불'],recovery:[{command:'eat',item:'생선'}]}
  });`, context);
  assert.match(elements.get('harvest-route').children[0].textContent,
    /채집 중단.*썰물 통행 재개 시 예상 재고 4개.*주문 마감 전 제작/);
  const futureTidal=elements.get('harvest-route').children[1];
  assert.match(futureTidal.textContent,/재개 시 예상 경로.*갯벌.*도착 체온 70.*포만감 0/);
  assert.equal(futureTidal.onclick, undefined);
  const tidalControls=elements.get('harvest-route').children;
  tidalControls.find(node=>node.textContent==='생선 먹고 출발 준비').onclick();
  assert.equal(vm.runInContext('JSON.stringify(routeRequests.at(-1))', context),
    JSON.stringify({command:'eat',item:'생선'}));
  tidalControls.find(node=>node.textContent==='재개 전 먼저 대피 · 모닥불').onclick();
  assert.equal(vm.runInContext('JSON.stringify(routeRequests.at(-1))', context),
    JSON.stringify({command:'move',place:'모닥불'}));
  vm.runInContext(`renderHarvestPath($('harvest-route'),{
    place:'소금 웅덩이',item:'소금',open:false,route:null,changes_at:240,
    route_reopens_at:240,reopening:{tide:'썰물',stock:2},reopening_misses_deadline:true,
    recipe_trip:{item:'소금 보존식',station:'해안 쉼터',method_index:0},
    missing_materials:{소금:1},station_route:{route:['해안 둑']},
    exchange_alternatives:[{item:'소금',market:'장터',price:'나무',can_pay:true,quality:null,
      route:['공동 창고'],remaining_materials:{}}]
  });`, context);
  assert.ok(elements.get('harvest-route').children.some(node=>
    /재개를 기다리는 대신 장터 교환.*소금.*교환 후 재료 충족/.test(node.textContent)));

  assert.match(thawPath[0].textContent,/채집 중단.*가을 통행 재개 시 예상 재고 2개.*주문 마감 전 제작.*쉼터로 귀환 가능/);
  assert.ok(thawPath.some(node=>node.textContent==='쉼터로 돌아가기 · 자갈 물굽이'));
  assert.ok(thawPath.some(node=>node.textContent==='바람막이로 이동 · 자갈 물굽이'));
  assert.ok(thawPath.some(node=>/현재 공동 땔감 1개.*도착 시 공동 땔감이 남아 있으면.*출발 전에 포만감을 회복/.test(node.textContent)));
  assert.equal(thawPath.filter(node=>node.textContent==='산밤 먹고 출발 준비').length,1);
  assert.ok(thawPath.some(node=>/제작용 나무 2개.*여분 0개.*제작용 1개 더 필요/.test(node.textContent)));
  vm.runInContext(`renderHarvestPath($('harvest-route'),{
    place:'오리나무 둔치',item:'나무',open:true,route:[],stock:0,
    gather_tools:{basket:2,pack:3},
    harvest_return:{at_source:true,route:['자갈 물굽이'],arrival:{warmth:50,hunger:40}}
  });`, context);
  const depletedPath=elements.get('harvest-route').children;
  assert.deepEqual(depletedPath.slice(1,4).map(node=>node.textContent),
    ['나무 채집','바구니로 채집 · 최대 2개','원정 가방으로 채집 · 최대 3개']);
  assert.ok(depletedPath.slice(1,4).every(node=>node.disabled));
  assert.ok(depletedPath.some(node=>node.textContent==='쉼터로 돌아가기 · 자갈 물굽이'&&!node.disabled));
  vm.runInContext(`renderHarvestPath($('harvest-route'),{
    place:'동쪽 샘터',item:'생선',open:true,route:[],stock:0,
    regrow_at:1200,changes_at:1100,route_reopens_at:3800,reopening:{weather:'가을',stock:3},
    harvest_return:{at_source:true,route:['동쪽 바위 쉼터'],arrival:{warmth:47,hunger:41}}
  });`, context);
  const springPath=elements.get('harvest-route').children;
  assert.match(springPath[0].textContent,/채집 중단 예정.*가을 통행 재개 시 예상 재고 3개/);
  assert.doesNotMatch(springPath[0].textContent,/한 개 재생 예정/);
  assert.ok(springPath.some(node=>node.textContent==='생선 채집'&&node.disabled));
  assert.ok(springPath.some(node=>node.textContent==='쉼터로 돌아가기 · 동쪽 바위 쉼터'&&!node.disabled));
  vm.runInContext(`const closingSpring={
    place:'동쪽 샘터',item:'생선',open:true,route:['동쪽 샘터'],stock:0,
    regrow_at:1200,changes_at:1100,route_reopens_at:3800,reopening:{weather:'가을',stock:3},
    reopening_misses_deadline:true,available_source:'물가',
    recipe_trip:{item:'소금 보존식',station:'모닥불',method_index:0,order_id:7,assignment:2},
    missing_materials:{생선:1},station_route:{route:['모닥불']},
    alternative_sources:[{place:'물가',item:'생선',stock:8}]
  }; renderHarvestPath($('harvest-route'),closingSpring);`, context);
  const alternateSpring=elements.get('harvest-route').children;
  assert.match(alternateSpring[0].textContent,/다시 열릴 때까지 기다리면 주문 마감 전 제작/);
  assert.ok(!alternateSpring.some(node=>node.textContent.endsWith('이동 · 동쪽 샘터')));
  alternateSpring.find(node=>node.textContent==='생선 지금 채집 가능 · 물가 · 재고 8개').onclick();
  assert.equal(vm.runInContext('JSON.stringify(routeRequests.at(-1))', context), JSON.stringify({
    command:'status',harvest_target:'물가',
    recipe_trip:{item:'소금 보존식',station:'모닥불',method_index:0,order_id:7,assignment:2},
  }));
  vm.runInContext(`renderHarvestPath($('harvest-route'),{...closingSpring,available_source:null,
    alternative_sources:[{place:'물가',item:'생선',stock:0,regrow_at:1080,
      arrival:{warmth:0,hunger:40},recovery:[{command:'eat',item:'원정 보존식'}],
      shelter_detour:['언덕 마을']}]});`, context);
  const exhaustedSpring=elements.get('harvest-route').children;
  assert.ok(!exhaustedSpring.some(node=>node.textContent.includes('지금 채집 가능')));
  assert.ok(!exhaustedSpring.some(node=>node.textContent.endsWith('이동 · 동쪽 샘터')));
  exhaustedSpring.find(node=>node.textContent==='원정 보존식 먹고 출발 준비').onclick();
  assert.equal(vm.runInContext('JSON.stringify(routeRequests.at(-1))', context),
    JSON.stringify({command:'eat',item:'원정 보존식'}));
  exhaustedSpring.find(node=>node.textContent==='물가 출발 전 먼저 대피 · 언덕 마을').onclick();
  assert.equal(vm.runInContext('JSON.stringify(routeRequests.at(-1))', context),
    JSON.stringify({command:'move',place:'언덕 마을'}));
  vm.runInContext(`renderHarvestPath($('harvest-route'),{...closingSpring,available_source:null,
    reopening:null,regrow_at:1000});`, context);
  assert.ok(elements.get('harvest-route').children.some(
    node=>node.textContent==='재생을 기다리러 이동 · 동쪽 샘터'));
  assert.ok(exhaustedSpring.some(node=>/물가.*재고 0개.*출발 전 회복 필요.*한 개 재생 예정/.test(node.textContent)));
  vm.runInContext(`renderHarvestPath($('harvest-route'),{
    place:'동쪽 샘터',item:'생선',open:false,route:null,
    harvest_return:{at_source:true,route:['동쪽 바위 쉼터'],arrival:{warmth:35,hunger:41},
      shared_fire:{wood:0,used:false},spare_wood:1}
  });`, context);
  const closedSpring=elements.get('harvest-route').children;
  vm.runInContext(`renderHarvestPath($('harvest-route'),{
    place:'동쪽 자작나무 숲',item:'나무',open:true,route:[],stock:1,
    harvest_return:{at_source:true,route:['자작나무 귀환길','동쪽 바위 쉼터'],
      arrival:{warmth:40,hunger:32},shared_fire:{wood:1,used:false},reserved_wood:1,spare_wood:1,
      warming:{source:"shared_fire",wood:1,warmth:75},recovery:[{command:"use_ember_kit"}],
      after_close:{weather:'찬비',at:900,route:['자작나무 귀환길','동쪽 바위 쉼터'],
        arrival:{warmth:0,hunger:32},recovery:[{command:'eat',item:'서리 열매차'}]}}
  });`, context);
  const birchPath=elements.get('harvest-route').children;

  assert.ok(birchPath.some(node=>node.textContent==='나무 채집'&&!node.disabled));
  assert.ok(birchPath.some(node=>/자작나무 귀환길.*체온 40.*공동 땔감 1개.*제작용 나무 1개.*여분 나무 1개.*공동 땔감이 남아 있으면 1개로 체온 75/.test(node.textContent)));
  assert.ok(birchPath.some(node=>node.textContent==='쉼터로 돌아가기 · 자작나무 귀환길'));
  assert.ok(birchPath.some(node=>node.textContent==='원정 불씨통으로 몸 녹이기'));
  assert.ok(birchPath.some(node=>/찬비 귀환 예보.*자작나무 귀환길.*체온 0.*기다리기 전에/.test(node.textContent)));
  assert.ok(birchPath.some(node=>node.textContent==='서리 열매차 먹고 출발 준비'));

  assert.ok(closedSpring.some(node=>/쉼터로 귀환.*체온 35.*공동 땔감 0개.*여분 나무 1개/.test(node.textContent)));
  assert.ok(closedSpring.some(node=>node.textContent==='쉼터로 돌아가기 · 동쪽 바위 쉼터'&&!node.disabled));
  assert.ok(!closedSpring.some(node=>node.textContent==='생선 채집'));
  vm.runInContext(`renderHarvestPath($('harvest-route'),{
    place:'동쪽 돌턱',item:'부싯돌',open:false,route:null,
    delivery_route:{id:31,market:'장터',quantity:1,minimum:80,route:['돌턱 내리막']},
    harvest_return:{at_source:true,route:['돌턱 내리막','자작나무 귀환길','동쪽 바위 쉼터'],
      arrival:{warmth:9,hunger:31}}
  });`, context);
  const deliveryRetreat=elements.get('harvest-route').children;
  assert.ok(deliveryRetreat.some(node=>node.textContent==='납품하러 이동 · 돌턱 내리막'));
  assert.ok(deliveryRetreat.some(node=>node.textContent==='쉼터로 돌아가기 · 돌턱 내리막'));
  assert.ok(!deliveryRetreat.some(node=>node.textContent==='부싯돌 채집'));
  vm.runInContext(`renderHarvestPath($('harvest-route'),{
    place:'동쪽 돌턱',item:'부싯돌',open:false,route:null,
    recipe_trip:{item:'원정 불씨통'},craft_goal:{id:32,remaining:0,in_progress:1},
    harvest_return:{at_source:true,route:['돌턱 내리막','자작나무 귀환길','동쪽 바위 쉼터'],
      arrival:{warmth:9,hunger:31}}
  });`, context);
  const pendingRetreat=elements.get('harvest-route').children;
  assert.ok(pendingRetreat.some(node=>/주문 #32.*수령 대기/.test(node.textContent)));
  assert.ok(pendingRetreat.some(node=>node.textContent==='쉼터로 돌아가기 · 돌턱 내리막'));
  assert.equal(pendingRetreat.filter(node=>node.textContent==='경로 접기').length, 1);
  vm.runInContext(`renderHarvestPath($('harvest-route'),{
    place:'오리나무 둔치',item:'나무',open:true,route:null,stock:2,changes_at:1800,route_reopens_at:3600
  });`, context);
  assert.match(elements.get('harvest-route').children[0].textContent,
    /현재 통행로 없음.*채집 중단 예정.*채집터까지 통행 재개 예상/);
  vm.runInContext(`materialSources[1].open=false;
    recipeHarvestRoute={...recipeHarvestRoute,open:false,route:null,arrival:null,recipe_trip:null};
    renderOrderRecipe(); send=originalSend;`, context);
  const closedPath = elements.get('order-recipe').children[0].children.at(-1);
  assert.match(closedPath.children[0].textContent, /채집 중단/);
  assert.equal(closedPath.children.at(-1).textContent,'경로 접기');
  doc.getElementById('order-item').value='곡식죽';
  vm.runInContext('render(view);', context);
  assert.equal(elements.get('minimum').max, '85');
  assert.equal(elements.get('minimum').value, '85');
  assert.match(elements.get('order-recipe').children[0].textContent,
    /품질 85.*모닥불.*요리 3 XP.*곡식 2개.*곡식밭 · 현재 채집 중단/);
  assert.match(elements.get('harvest-conditions').children[1].textContent, /송진 · 2\/3개.*한 개 재생.*채집 중단 예정/);
  doc.getElementById('warehouse-quantity').valueAsNumber = 1;
  view.warehouse = {stock: {'나무': 1}, capacity: 40, transfer_max: 10, role: 'keeper',
    resident_id: '1234567890abcdef', permissions: [],
    transfers: [{resident: '나무 주민', item: '나무', change: 1, occurred_at: 1}]};
  vm.runInContext('render(view);', context);
  assert.equal(elements.get('warehouse-permissions').hidden, true);
  assert.equal(elements.get('warehouse-stock').children[0].children.at(-1).textContent, '출고');
  assert.equal(elements.get('warehouse-stock').children[0].children.at(-1).disabled, false);
  assert.match(elements.get('warehouse-transfers').children[0].textContent, /나무 주민.*나무 1개 기여/);
  view.board = [{id: 1, category: '교역', title: '송진', body: '<b>교환</b>',
    author: '게시 주민', expires_at: 120, mine: false}];
  vm.runInContext('render(view);', context);
  const notice = elements.get('board-notices').children[0];
  assert.equal(notice.children[1].textContent, '<b>교환</b>');
  assert.equal(notice.children.some(child=>child.textContent==='내 게시글 닫기'), false);
  assert.equal(notice.children.some(child=>child.textContent==='글 숨기기'), true);
  assert.match(elements.get('shelter-route').children[0].textContent, /서쪽 시험 지점 → 집.*체온 −8.*포만감 −4/);
  view.starter = {gathered: true, cooked: false, traded: false};
  view.starter_hint = {target: '물가', action: '생선 채집', route: ['물가']};
  vm.runInContext('render(view);', context);
  assert.match(elements.get('starter-summary').textContent, /1\/3 완료/);
  assert.match(elements.get('starter-steps').children[1].textContent, /모닥불/);
  assert.equal(elements.get('starter-next').children[1].textContent, '다음 칸 · 물가');
  view.survival_hint = {action: '생선을 먹으세요.', command: 'eat', item: '생선'};
  vm.runInContext('render(view);', context);
  assert.equal(elements.get('survival-hint').children[1].textContent, '지금 회복');
  view.player.bag = {'나무': 1};
  view.offers = [
    {id: 1, seller: '나무 주민', item: '곡식', price: '나무', quality: null, mine: false},
    {id: 2, seller: '조개 주민', item: '조개', price: '송진', quality: null, mine: false},
    {id: 3, seller: '내 주민', item: '생선', price: '점토', quality: null, mine: true},
  ];
  vm.runInContext('render(view);', context);
  const offers = elements.get('offers');
  assert.equal(offers.children[1].children[0].disabled, true);
  const filter = elements.get('offer-filter');
  filter.value = 'ready';
  filter.onchange();
  assert.equal(offers.children.length, 1);
  assert.match(offers.children[0].textContent, /나무 주민/);
  const keptRow = offers.children[0];
  view.world.tide_changes_at += 120;
  vm.runInContext('render(view);', context);
  assert.equal(filter.value, 'ready');
  assert.equal(offers.children[0], keptRow);
  view.player.bag = {'송진': 1};
  vm.runInContext('render(view);', context);
  assert.equal(filter.value, 'ready');
  assert.equal(offers.children.length, 1);
  assert.match(offers.children[0].textContent, /조개 주민/);
  filter.value = 'mine';
  filter.onchange();
  assert.equal(offers.children.length, 1);
  assert.equal(offers.children[0].children[0].textContent, '취소');
  view.market_routes = [{place:'언덕 교역소',offers:2,open_orders:3,route:null,reopens_at:60}];
  view.remote_orders = [{id:7,market:'언덕 교역소',item:'향풀차',quantity:1,minimum:80,status:'open',deadline:120,mine:true}];
  vm.runInContext('render(view);', context);
  assert.match(elements.get('market-routes').children[0].textContent, /언덕 교역소.*매물 2건.*게시 주문 3건.*통행로 없음.*다리 진입 재개 예정/);
  assert.match(elements.get('remote-order-rows').children[0].textContent, /언덕 교역소.*내 주문.*향풀차/);
  view.wildlife = [{species:'산새',moves_at:60}];
  vm.runInContext('render(view);', context);
  assert.match(elements.get('wildlife').textContent, /산새 관찰 가능.*이동 예정/);
  assert.equal(elements.get('wildlife-actions').children[0].disabled, false);
  view.wildlife_journal = [{day:1,species:'산새',place:'숲',observed_at:30}];
  vm.runInContext('render(view);', context);
  assert.equal(elements.get('wildlife-actions').children[0].disabled, true);
  assert.match(elements.get('wildlife-entries').children[0].textContent, /1일차 · 산새 · 숲/);
  vm.runInContext(`renderSnowExpedition($('highland-route'),{
    route:['서리 전망대','고지대 쉼터'],snow_route:['고지대 굽잇길','고지대 쉼터'],
    pass_open:true,changes_at:90,arrival:{warmth:78,hunger:90}
  },'고지대 원정','서리 전망대');`, context);
  const highland = elements.get('highland-route');
  assert.match(highland.children[0].textContent, /서리 전망대 → 고지대 쉼터.*체온 78/);
  assert.match(highland.children[1].textContent, /진입 중단 예정.*폭설 우회 고지대 굽잇길/);
  assert.equal(highland.children[2].textContent,'고지대 원정 · 서리 전망대');
  view.ice_valley_expedition = {route:['얼음 협곡','얼음 골짜기 쉼터'],
    snow_route:['눈길 우회로','얼음 골짜기 쉼터'], pass_open:true, changes_at:90,
    arrival:{warmth:55,hunger:70}};
  vm.runInContext('render(view);', context);
  const valley = elements.get('ice-valley-route');
  assert.match(valley.children[0].textContent, /얼음 협곡 → 얼음 골짜기 쉼터.*체온 55/);
  assert.match(valley.children[1].textContent, /얼음 협곡.*진입 중단 예정.*폭설 우회 눈길 우회로/);
  assert.equal(valley.children[2].textContent,'얼음 골짜기 원정 · 얼음 협곡');

  const mapGrid = elements.get('places');
  assert.equal(mapGrid.style.gridTemplateColumns, 'repeat(4,minmax(52px,1fr))');
  assert.deepEqual(mapGrid.children.map(node=>[node.style.gridColumn,node.style.gridRow]), [[1,1],[4,3]]);
  assert.equal(mapGrid.children[0].disabled, false);
  assert.equal(mapGrid.children[1].attributes['aria-current'], 'true');
  assert.equal(elements.get('orders').children.length, 1);
  assert.equal(elements.get('orders').children[0].children.at(-1).textContent, '납품');
  const orderFilter = elements.get('order-filter');
  orderFilter.value = 'ready';
  orderFilter.onchange();
  assert.equal(elements.get('orders').children[0].hidden, false);
  view.orders[0].eligible_quantity = 0;
  vm.runInContext('render(view);', context);
  assert.equal(elements.get('orders').children[0].hidden, true);
  assert.equal(elements.get('no-orders').hidden, false);
  orderFilter.value = 'mine';
  orderFilter.onchange();
  assert.equal(elements.get('orders').children[0].hidden, false);
  const production = elements.get('orders').children[0].children.find(node=>node.textContent==='제작 길 · 모닥불 · 품질 85');
  assert.ok(production);
  vm.runInContext('send=(command,extra)=>routeRequests.push({command,...extra});', context);
  production.onclick();
  assert.equal(vm.runInContext('JSON.stringify(routeRequests.at(-1))', context), JSON.stringify({
    command:'status',harvest_target:null,
    recipe_trip:{item:'곡식죽',station:'모닥불',method_index:0,order_id:2,assignment:4}
  }));
  vm.runInContext('send=originalSend;', context);
  assert.equal(elements.get('past-orders').children.length, 1);
  assert.match(elements.get('past-orders').children[0].textContent, /완료/);
  assert.deepEqual(elements.get('past-orders').children[0].children, []);
  assert.equal(elements.get('order-history').hidden, false);
  assert.equal(elements.get('order-history-title').textContent, '내 주문 이력 1건');

  assert.equal(elements.get('history-pages').children[0].textContent, '이전 이력');
  view.history_before = view.history_next;
  view.history_next = null;
  view.orders = [{...order, id: 2, status: 'expired'}, view.orders[1]];
  vm.runInContext('render(view);', context);
  assert.equal(elements.get('orders').children.length, 0);
  assert.equal(elements.get('no-orders').hidden, false);
  assert.equal(elements.get('past-orders').children.length, 2);
  view.place='모닥불';
  view.craft_capacity={quick:{item:'원정 보존식',maximum:2,reason:null}};
  const craftQuantity=elements.get('craft-quantity');
  craftQuantity.valueAsNumber=2;
  vm.runInContext('render(view);', context);
  const quick=elements.get('work').children.find(node=>node.textContent?.startsWith('빠르게 굽기'));
  assert.equal(quick.disabled,false);
  craftQuantity.valueAsNumber=3;
  craftQuantity.oninput();
  assert.equal(quick.disabled,true);
  assert.equal(elements.get('history-pages').children[0].textContent, '최신 이력');
  vm.runInContext(`render({...view,place:'동쪽 바위 쉼터',shelter:true,
    player:{...view.player,warmth:40,bag:{나무:1}},
    harvest_route:{station_wood:{reserved:1,spare:0}},
    community_fire:{wood:1,capacity:6,used:false,recovery:35},
    craft_capacity:{quick:{maximum:1,reason:null}}});`, context);
  assert.ok(elements.get('supplies').children.includes('제작용 나무 1개 · 회복에 쓸 여분 0개 '));
  assert.ok(elements.get('supplies').children.some(
    node=>node.textContent==='몸 녹이기 · 제작용 나무 1 사용'));
  assert.ok(elements.get('community-fire').children.some(
    node=>node.textContent==='공동 땔감으로 몸 녹이기 · 체온 35'&&!node.disabled));
  assert.equal(elements.get('craft-batch').hidden,false);
  assert.ok(elements.get('work').children.some(node=>node.textContent==='빠르게 굽기 · 나무 1, 생선 1'));
  assert.ok(!elements.get('work').children.some(node=>node.textContent?.includes('천천히 말리기')));
  vm.runInContext(`render({...view,place:'동쪽 돌담 쉼터',shelter:true,
    player:{...view.player,warmth:20,bag:{'서리 열매차':1}},
    tea_order_stock:{required:1,can_spare:false}});`, context);
  assert.ok(elements.get('supplies').children.includes('열매차 주문에 1개 필요 '));
  assert.ok(elements.get('supplies').children.some(node=>node.textContent==='주문분 서리 열매차 마시기'));
  vm.runInContext(`render({...view,place:'동쪽 돌담 쉼터',shelter:true,
    player:{...view.player,warmth:20,bag:{'서리 열매차':2}},
    tea_order_stock:{required:1,can_spare:true}});`, context);
  assert.ok(elements.get('supplies').children.some(node=>node.textContent==='여분 서리 열매차 마시기'));
  vm.runInContext(`render({...view,place:'동쪽 바위 쉼터',
    stone_shelter_route:{route:['동쪽 고갯마루','동쪽 돌담 쉼터'],arrival:{warmth:90,hunger:55},changes_at:3200,
      craft_supplies:[{item:'정성 보존식',missing:{},reason:'숙련 부족',maximum:0},
        {item:'서리 열매차',missing:{'서리 열매':1},maximum:0}]}});`, context);
  assert.ok(elements.get('work').children.some(node=>node.textContent==='정성 보존식 · 가방 재료 충족 · 숙련 부족'));
  assert.ok(elements.get('work').children.some(node=>node.textContent==='서리 열매차 · 부족 서리 열매 1개'));
  vm.runInContext(`render({...view,place:'눈바람 전망턱',
    lookout_shelters:[{place:'동쪽 돌담 쉼터',route:['돌담 바람길','동쪽 돌담 쉼터'],
      arrival:{warmth:18,hunger:37},shared_fire:{wood:0,used:false}},
     {place:'눈골 바람막이',route:['눈골 오솔길','눈골 바람막이'],
      arrival:{warmth:18,hunger:37},shared_fire:{wood:1,used:false},warmed:53}]});`, context);
  assert.ok(elements.get('work').children.some(node=>/동쪽 돌담 쉼터.*공동 땔감 0개/.test(node.textContent)));
  assert.ok(elements.get('work').children.some(node=>/눈골 바람막이.*공동 땔감 1개.*회복 후 체온 53/.test(node.textContent)));
  assert.ok(elements.get('work').children.some(node=>node.children?.some(
    child=>child.textContent==='눈골 바람막이로 이동 · 눈골 오솔길')));
  vm.runInContext(`render({...view,place:'눈바람 전망턱',
    lookout_shelters:[{place:'동쪽 돌담 쉼터',route:['돌담 바람길','동쪽 돌담 쉼터'],
      arrival:{warmth:18,hunger:37},shared_fire:{wood:1,used:false},warmed:53},
     {place:'눈골 바람막이',route:['눈골 오솔길','눈골 바람막이'],
      arrival:{warmth:18,hunger:37},shared_fire:{wood:0,used:false}}]});`, context);
  assert.ok(elements.get('work').children.some(node=>/동쪽 돌담 쉼터.*공동 땔감 1개.*회복 후 체온 53/.test(node.textContent)));
  assert.ok(elements.get('work').children.some(node=>/눈골 바람막이.*공동 땔감 0개/.test(node.textContent)));
  assert.ok(!elements.get('work').children.some(node=>/눈골 바람막이.*회복 후 체온/.test(node.textContent)));
  vm.runInContext(`render({...view,place:'눈골 바람막이',shelter:true,
    warehouse_convoy:{cargo:{나무:1,산밤:1},craft_reserve:{나무:1,산밤:1},spare_cargo:{나무:0,산밤:0},
     route:['눈골 오솔길','눈바람 전망턱','돌담 바람길'],
     arrival:{warmth:0,hunger:0},recovery:[{command:'eat',item:'원정 보존식'}],
     rest_stop:{place:'동쪽 돌담 쉼터',route:['눈골 오솔길','눈바람 전망턱','돌담 바람길','동쪽 돌담 쉼터'],
       arrival:{warmth:24,hunger:32},shared_fire:{wood:1,used:false}}}});`, context);
  assert.ok(elements.get('work').children.some(node=>/중앙 창고 보급.*나무 1개.*산밤 1개.*도착 체온 0.*출발 전 회복 필요/.test(node.textContent)));
  assert.ok(elements.get('work').children.some(node=>/선택 제작용 나무 1개.*그 외 여분 나무 0개/.test(node.textContent)));
  assert.ok(elements.get('work').children.some(node=>node.textContent==='중앙 창고로 이동 · 눈골 오솔길'));
  vm.runInContext('send=(command,extra)=>routeRequests.push({command,...extra});',context);
  elements.get('work').children.find(node=>node.textContent==='중앙 창고로 이동 · 눈골 오솔길').onclick();
  assert.equal(vm.runInContext('JSON.stringify(routeRequests.at(-1))', context),
    JSON.stringify({command:'move',place:'눈골 오솔길',warehouse_trip:true}));
  vm.runInContext('send=originalSend;',context);
  assert.ok(elements.get('work').children.some(node=>node.textContent==='원정 보존식 먹고 출발 준비'));
  assert.ok(elements.get('work').children.some(node=>/중간 쉼터.*동쪽 돌담 쉼터.*공동 땔감 1개/.test(node.textContent)));
});


test('remembered resident resumes on a fresh tab and is cleared only on explicit exit', async () => {
  const script = readFileSync(join(__dirname, 'index.html'), 'utf8')
    .match(/<script>([\s\S]*?)<\/script>/)[1];
  const resident = new Map([['frost-remembered-resident', 'saved-resident']]);
  const trip = {item:'돌굴 생선구이',station:'돌굴 쉼터',method_index:0};
  const storage = new Map([['frost-recipe-trip', JSON.stringify({resident:'saved-resident',
    target:'바람 고개',recipe:trip})]]);
  const wrapper = state => ({
    getItem: name => state.get(name),
    setItem: (name, value) => state.set(name, value),
    removeItem: name => state.delete(name),
  });
  const nodes = new Map();
  const requests = [];
  const newContext = () => vm.createContext({
    document: {addEventListener() {}, getElementById(id) {
      if(!nodes.has(id))nodes.set(id,{add(){},reset(){}});
      return nodes.get(id);
    }},
    location: {protocol: 'http:'}, sessionStorage: wrapper(storage), localStorage: wrapper(resident),
    Option: function Option() {}, setInterval() {}, clearTimeout() {},
    fetch(url, options) {
      requests.push(JSON.parse(options.body));
      return Promise.reject(new TypeError('offline for test'));
    },
  });
  const context = newContext();
  vm.runInContext(script, context);
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(requests[0].token, 'saved-resident');
  assert.equal(requests[0].harvest_target, '바람 고개');
  assert.deepEqual(requests[0].recipe_trip, trip);
  vm.runInContext(`render = () => {};
    updateView({place:'얼음 골짜기 쉼터',harvest_route:{place:'오리나무 둔치',route:null},
      warehouse_convoy:{active:true,cargo:{산밤:1},route:['눈그늘 열매터']}});`, context);
  assert.deepEqual(JSON.parse(storage.get('frost-recipe-trip')),
    {resident:'saved-resident',target:'오리나무 둔치',recipe:null});
  assert.equal(JSON.parse(storage.get('frost-warehouse-trip')).resident,'saved-resident');
  const reloaded = newContext();
  vm.runInContext(script, reloaded);
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(requests[1].harvest_target, '오리나무 둔치');
  assert.equal(requests[1].recipe_trip, null);
  assert.equal(requests[1].warehouse_trip,true);
  vm.runInContext(`render = () => {}; updateView({place:'얼음 골짜기 쉼터',harvest_route:null});`, reloaded);
  assert.equal(storage.has('frost-recipe-trip'), false);
  assert.equal(storage.has('frost-warehouse-trip'), false);
  storage.set('frost-warehouse-trip',JSON.stringify({resident:'another-resident'}));
  storage.set('frost-recipe-trip', JSON.stringify({resident:'another-resident',target:'오리나무 둔치'}));
  vm.runInContext(script, newContext());
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(requests[2].harvest_target, null);
  assert.equal(requests[2].warehouse_trip,undefined);
  assert.equal(storage.get('frost-resident'), 'saved-resident');
  nodes.get('remember-resident').onclick();
  assert.equal(resident.has('frost-remembered-resident'), false);
  assert.equal(storage.get('frost-resident'), 'saved-resident');
  nodes.get('remember-resident').onclick();
  assert.equal(resident.get('frost-remembered-resident'), 'saved-resident');
  nodes.get('exit-resident').onclick();
  assert.equal(resident.has('frost-remembered-resident'), false);
  assert.deepEqual(JSON.parse(resident.get('frost-known-residents')).map(entry => entry.token), ['saved-resident']);
  assert.equal(storage.has('frost-resident'), false);
  assert.equal(storage.has('frost-recipe-trip'), false);
  assert.equal(storage.has('frost-warehouse-trip'),false);
  assert.equal(nodes.get('login').hidden, false);
});
