import { GAME_DATA } from '../battle/data';
import { EROSION } from '../battle/engine';
import { josa } from '../ui/josa';
import { formatMoney, newDay, payToll } from './journey';
import { hpOf, isJoined, joinedIds, joinMember, maxHpOf, MAX_FRONT, RING_CRACKED_STAFF, type SaveData } from './progress';
import { WORLD, endChapter, type MapNode, type StoryEffect } from './world';

/**
 * 장(이야기) 진행: 지도의 어느 칸이 보이고 갈 수 있는지, 칸에 닿거나 이야기 전투를 앞두거나 이겼을 때 무엇이 바뀌는지.
 * 한 번 일어난 일은 journey.seen 에 「event.…」 열쇠로 적어 다시 일어나지 않는다.
 * 장 이름·순서는 data/chapters.json — 이야기를 더할 때는 뒤에 장을 덧붙인다.
 */
export function chapterName(chapter: number): string {
  if (chapter >= endChapter()) return WORLD.chapters.end.name;
  return WORLD.chapters.chapters[chapter]?.name ?? '';
}

/** 장이 넘어갈 때 한 번 나오는 장면: 장 이름 카드 `chapter.N`, 이야기 끝이면 `end.N`(장을 덧붙이면 N이 바뀌어 새 끝 장면이 다시 나온다). */
export function chapterCardKey(chapter: number): string {
  return chapter >= endChapter() ? `end.${chapter}` : `chapter.${chapter}`;
}

/** 막간(국가 이야기)의 장면 열쇠 — 이야기 효과에 막간이 없으면 빈 글자(장면이 없으니 아무것도 나오지 않는다) */
export function interludeKey(eff: StoryEffect | undefined): string {
  return eff?.interlude ? `interlude.${eff.interlude}` : '';
}

/** 지도에 보이는가(이 장에 이르렀다). 지나온 프롤로그 칸도 보이기는 한다. */
export function revealed(save: SaveData, id: string): boolean {
  return (WORLD.map.nodes[id]?.chapter ?? 0) <= save.journey.chapter;
}

/**
 * 먼저 끝내야 할 칸을 끝냈는가: 이야기 전투 칸은 이겼는가, 그 밖의 칸은 그 칸의 일을 마쳤는가.
 * 할 일(task)이 없는 칸은 닿기만 하면 마친 것이다(`done.<칸>` — 처음 닿을 때 적는다).
 */
export function nodeDone(save: SaveData, id: string): boolean {
  if (save.journey.cleared.includes(id)) return true;
  const n = WORLD.map.nodes[id];
  return !!n && n.type !== 'boss' && save.journey.seen.includes(doneKey(id));
}

export function doneKey(id: string): string {
  return `done.${id}`;
}

/**
 * 이 장에서 다음에 할 일이 있는 칸 — 지도 위쪽에 「다음 ▶」로 보인다. 이야기 끝이면 null.
 * 지도 데이터의 칸 순서(이야기 순서)대로, 이 장의 칸 가운데 아직 이기지 않은 이야기 전투·마치지 않은 일(몫)·
 * 처음 닿을 때 일이 있는데(합류·막간·물건·장 넘김) 아직 닿지 않은 칸의 첫째.
 */
export function nextGoal(save: SaveData): string | null {
  const j = save.journey;
  if (j.chapter >= endChapter()) return null;
  for (const [id, n] of Object.entries(WORLD.map.nodes)) {
    if ((n.chapter ?? 0) !== j.chapter) continue;
    if (n.story) {
      if (!j.cleared.includes(id)) return id;
    } else if (n.task) {
      if (!nodeDone(save, id)) return id;
    } else if (n.onArrive && !j.seen.includes(`event.arrive.${id}`)) {
      return id;
    }
  }
  return null;
}

/** 지난 장에 막힌 칸인가(until 이 지났고 다시 열리는 장 reopen 에 아직 이르지 않았다) */
function pastUntil(n: MapNode, chapter: number): boolean {
  return n.until !== undefined && chapter > n.until && !(n.reopen !== undefined && chapter >= n.reopen);
}

/** 지금 갈 수 있는가: 장·지나온 곳(프롤로그)·먼저 끝내야 할 칸·합류해야 할 동료 */
export function nodeOpen(save: SaveData, id: string): boolean {
  const n = WORLD.map.nodes[id];
  if (!n || !revealed(save, id)) return false;
  if (pastUntil(n, save.journey.chapter)) return false;
  if (n.requires?.some((r) => !nodeDone(save, r))) return false;
  if (n.needs?.some((m) => !isJoined(save, m))) return false;
  if (n.closedBy && save.journey.unlocks.includes(n.closedBy)) return false;
  return true;
}

/** 갈 수 없는 이유(보이는데 막힌 칸) */
export function lockReason(save: SaveData, id: string): string | null {
  const n = WORLD.map.nodes[id];
  if (!n) return null;
  if (pastUntil(n, save.journey.chapter)) return n.untilNote ?? '지나온 곳 — 돌아갈 수 없다';
  if (n.closedBy && save.journey.unlocks.includes(n.closedBy)) return n.closedNote ?? '닫혔다 — 들어갈 수 없다';
  const r = n.requires?.find((x) => !nodeDone(save, x));
  if (r) return `먼저 「${WORLD.map.nodes[r].name}」에서 할 일이 있다`;
  const m = n.needs?.find((x) => !isJoined(save, x));
  // 아직 만나지 않은 동료의 이름은 대지 않는다.
  if (m) return '길을 아는 사람이 있어야 지나갈 수 있다';
  return null;
}

export interface EffectNotes {
  joined: string[];
  unlocked: string[];
  chapter?: number;
  claim?: number;
  notes: string[];
}

const UNLOCK_NAMES: Record<string, string> = {
  share: '「나눠 지기」 — 청구서를 동료와 나눠 진다(전투 명령판 위 ⇄)',
  blast: '켈리의 「접촉 폭발」 — 동료·술법에서 장착',
  soemeogi: '오벨의 요괴 「쇠먹이」 — 동료·술법에서 장착',
  grassLine: '소문 둘째 줄 「풀 고를 줄 안대」 — 실베인 땅(7·8장)에서 켈리가 출전해 있으면 먹을 것 채집 +1',
  shareBear: '「어귀의 말」 — 나눠 진 몫은 받는 쪽에 1라운드 늦게 오고, 동료가 덜 거절한다(HP 15%·청구서 넷 넘게일 때만)',
  ringCracked: `쇠 테가 갈라졌다 — 켈리의 지팡이는 ${RING_CRACKED_STAFF}까지만 찬다(수리해도)`,
  gate: '유안의 「외길의 문」 — 동료·술법에서 장착',
  pursuit: '자플랜 추적대가 산 밖 길에서 기다린다 — 할름에 오래 머물수록 바깥 길 습격이 잦아진다',
  broker: '타르실 중개인이 할름에 좌판을 폈다 — 돈을 보리로 바꿔 준다(10돈 → 1되)',
  passage: '그렌의 통행 허가 — 추적대 순찰이 끝났다',
  convoy: '호송 의뢰 — 세 끼: 남쪽 큰 창고까지 걷고 야영해도 식량이 줄지 않는다. 계약 제2조: 그동안 이야기 전투에서 폭발 · 폭파를 쓸 수 없다',
  convoyDone: '호송 의뢰가 끝났다 — 세 끼 · 제2조 끝',
  allot: '오벨의 「강화 배분표」 — 오벨이 출전해 있으면 켈리의 첫 속도 · 첫 근력 강화는 지팡이가 들지 않는다',
  react: '켈리의 「반응」 — 동료·술법에서 장착',
  joint: '켈리의 「관절 타격」 — 동료·술법에서 장착',
  bounty: '현상금 스물넉 냥 — 생사 불문. 들길에 현상금 사냥꾼이 나온다(그물로 켈리를 노린다)',
  expelled: '장터 감고가 내보냈다 — 장터 마을에는 다시 들어갈 수 없다',
  refugees: '피란 의뢰 — 모래벌까지 호위. 화덕의 걸음: 하루 두 칸, 강행군 없음 · 화덕의 온기: 야영하면 HP +40%, 피로 -1 · 짐승 습격 절반. 계약 제2조: 그동안 이야기 전투에서 폭발 · 폭파를 쓸 수 없다',
  refugeesDone: '8월 19일. 이행. — 피란 의뢰가 끝났다(화덕의 걸음 · 제2조 끝)',
  sixth: '켈리의 「여섯 번째」 — 여섯이 값을 나눠 낸다(유안이 서 있어야 한다 · 한 전투에 한 번). 동료·술법에서 장착',
  sacksChoice: '짐칸에 자플랜 징발 곡식 자루가 실려 왔다 — 어떻게 할지 고른다',
};
/** 배움이 아닌 소식(그대로 알린다) */
const NEWS = new Set(['ringCracked', 'pursuit', 'broker', 'passage', 'convoy', 'convoyDone', 'bounty', 'expelled', 'refugees', 'refugeesDone', 'sacksChoice']);
/** 지우는 배움의 소식(은실 테) */
const DROP_NAMES: Record<string, string> = {
  ringCracked: '은실 테 두 줄 — 쇠 테 갈라짐이 풀렸다. 켈리의 지팡이가 다시 100까지 찬다',
};

/** 이야기 효과를 저장본에 적용한다. 장은 앞으로만 넘어간다. rng 는 머무는 날(days)의 날씨에 쓴다. */
export function applyEffect(save: SaveData, eff: StoryEffect | undefined, rng: () => number = Math.random): EffectNotes {
  const out: EffectNotes = { joined: [], unlocked: [], notes: [] };
  if (!eff) return out;
  const j = save.journey;
  if (eff.chapter !== undefined && eff.chapter > j.chapter) {
    j.chapter = eff.chapter;
    out.chapter = eff.chapter;
    out.notes.push(
      eff.chapter >= endChapter() ? '이야기는 여기까지 — 다음 이야기에서 이어진다' : `${chapterName(eff.chapter)} — 새 길이 열렸다`,
    );
  }
  for (const id of eff.join ?? []) {
    if (joinMember(save, id)) {
      out.joined.push(id);
      out.notes.push(`${josa(GAME_DATA.characters[id].name, '이')} 일행에 들었다 (Lv${save.members[id].level})`);
    }
  }
  for (const key of eff.unlock ?? []) {
    if (j.unlocks.includes(key)) continue;
    j.unlocks.push(key);
    out.unlocked.push(key);
    // 배움이 아닌 것(쇠 테 갈라짐 · 추적대 · 중개인 · 통행 허가)은 그대로 알린다
    out.notes.push(NEWS.has(key) ? UNLOCK_NAMES[key] : `배웠다: ${UNLOCK_NAMES[key] ?? key}`);
    if (key === 'pursuit' && !j.pursuitDay) j.pursuitDay = j.day;
  }
  for (const key of eff.drop ?? []) {
    if (!j.unlocks.includes(key)) continue;
    j.unlocks = j.unlocks.filter((k) => k !== key);
    out.notes.push(DROP_NAMES[key] ?? `${key} — 풀렸다`);
  }
  if (eff.food) {
    j.food += eff.food;
    out.notes.push(`식량 +${eff.food}`);
  }
  if (eff.money) {
    j.money += eff.money;
    out.notes.push(`돈 +${eff.money}돈`);
  }
  if (eff.barley) {
    j.barley += eff.barley;
    out.notes.push(`보리 +${eff.barley}되 (${j.barley}되)`);
  }
  if (eff.heal) {
    for (const id of joinedIds(save)) {
      const max = maxHpOf(save, id);
      save.members[id].hp = Math.min(max, hpOf(save, id) + Math.ceil(max * eff.heal));
    }
    out.notes.push(eff.heal >= 1 ? '몸을 추슬렀다 — HP가 가득 찼다' : `몸을 추슬렀다 — HP +${Math.round(eff.heal * 100)}%`);
  }
  if (eff.claimPct) {
    out.claim = Math.floor(j.money * eff.claimPct);
  }
  for (const [item, n] of Object.entries(eff.items ?? {})) {
    j.items[item] = (j.items[item] ?? 0) + n;
    out.notes.push(`받았다: ${GAME_DATA.items[item]?.name ?? item}${n > 1 ? ` ×${n}` : ''} (가방)`);
  }
  for (const [id, n] of Object.entries(eff.erosion ?? {})) {
    const m = save.members[id];
    if (!m || !isJoined(save, id)) continue;
    m.erosion = Math.min(EROSION.max, Math.max(0, m.erosion + n));
    // 멀리 가는 동료(늑대가 된 고슈)의 침식은 따로 알리지 않는다
    if (!eff.away?.includes(id)) out.notes.push(`${GAME_DATA.characters[id].name}의 침식 ${n > 0 ? '+' : ''}${n} (${m.erosion})`);
  }
  for (const [id, change] of Object.entries(eff.resources ?? {})) {
    const m = save.members[id];
    if (!m || !isJoined(save, id)) continue;
    for (const [res, delta] of Object.entries(change)) {
      const max = GAME_DATA.characters[id].resources[res] ?? 0;
      m.resources[res] = Math.min(max, Math.max(0, (m.resources[res] ?? max) + delta));
      out.notes.push(`${GAME_DATA.characters[id].name}의 ${RESOURCE_NAMES[res] ?? res} ${delta > 0 ? '+' : ''}${delta}`);
    }
  }
  for (const [id, n] of Object.entries(eff.lumps ?? {})) {
    const m = save.members[id];
    if (!m || !isJoined(save, id)) continue;
    m.lumps += n;
    out.notes.push(`${GAME_DATA.characters[id].name}의 혹 +${n} (${m.lumps})`);
  }
  const wounded: string[] = [];
  for (const [id, w] of Object.entries(eff.wounds ?? {})) {
    const m = save.members[id];
    if (!m || !isJoined(save, id)) continue;
    m.wound = { ...w, ...(w.later ? { later: { ...w.later } } : {}) };
    m.hp = Math.min(hpOf(save, id), maxHpOf(save, id));
    wounded.push(`${GAME_DATA.characters[id].name} ${w.name} ${w.days}일`);
  }
  if (wounded.length) out.notes.push(`청구서 — ${wounded.join(' · ')}`);
  for (const id of eff.away ?? []) {
    if (!isJoined(save, id) || j.away.includes(id)) continue;
    j.away.push(id);
    save.formation = save.formation.filter((x) => x !== id);
    if (!save.formation.length) save.formation = ['kelly'];
    out.notes.push(`${josa(GAME_DATA.characters[id].name, '은')} 멀리 있다 — 출전할 수 없다`);
  }
  if (eff.wolf !== undefined) j.wolf = eff.wolf;
  for (const id of eff.back ?? []) {
    if (!j.away.includes(id)) continue;
    j.away = j.away.filter((x) => x !== id);
    if (save.formation.length < MAX_FRONT && !save.formation.includes(id)) save.formation.push(id);
    out.notes.push(`${josa(GAME_DATA.characters[id].name, '이')} 돌아왔다 — 다시 출전할 수 있다`);
  }
  if (eff.days) {
    const healed: string[] = [];
    for (let d = 0; d < eff.days; d++) healed.push(...newDay(save, rng));
    out.notes.push(`${eff.days === 1 ? '하루' : `${eff.days}일`}가 지났다 — ${j.day}일째`, ...healed);
  }
  if (eff.cartsStart !== undefined && j.carts === null) {
    j.carts = eff.cartsStart;
    out.notes.push(`곡물청 수레 ${eff.cartsStart} — 남쪽 큰 창고까지 지킨다`);
  }
  if (eff.carts && j.carts !== null) {
    j.carts = Math.max(0, j.carts + eff.carts);
    out.notes.push(eff.carts < 0 ? `들길을 돈 기병이 맨 뒤 수레 ${-eff.carts}을 빼앗았다 — 남은 수레 ${j.carts}` : `빼앗긴 수레 ${eff.carts}을 되찾았다 — 수레 ${j.carts}`);
  }
  if (eff.convoyEnd !== undefined && j.unlocks.includes('convoy') && !j.unlocks.includes('convoyDone')) {
    j.unlocks.push('convoyDone');
    const carts = j.carts ?? 0;
    const pay = carts * eff.convoyEnd;
    j.money += pay;
    out.notes.push(`호송 끝 — 헤델이 센 수레 ${carts} · 곡물청 사례 ${formatMoney(pay)}. 세 끼 · 제2조 끝`);
  }
  if (eff.hens !== undefined && j.hens === null) {
    j.hens = eff.hens;
    out.notes.push(`보수 칸 「닭 ${eff.hens}.」 — 닭 금고(니카의 잔액): 야영한 새벽마다 달걀 하나(식량 +1)`);
  }
  if (eff.toll) out.notes.push(payToll(save));
  return out;
}

const RESOURCE_NAMES: Record<string, string> = { staff: '지팡이', reagent: '시약', offering: '예물' };

/** 한 번만 일어나는 일: 이미 일어났으면 null */
function once(save: SaveData, key: string, eff: StoryEffect | undefined): EffectNotes | null {
  if (!eff || save.journey.seen.includes(key)) return null;
  save.journey.seen.push(key);
  return applyEffect(save, eff);
}

/** 칸에 처음 닿았을 때(합류 등). 할 일이 없는 칸은 이때 마친 것으로 적는다. */
export function arriveEffects(save: SaveData, nodeId: string): EffectNotes | null {
  const n = WORLD.map.nodes[nodeId];
  const key = doneKey(nodeId);
  if (n && n.type !== 'boss' && !n.task && !save.journey.seen.includes(key)) save.journey.seen.push(key);
  return once(save, `event.arrive.${nodeId}`, n?.onArrive);
}

/** 이야기 전투를 앞두고(앞 장면이 끝날 때) */
export function beforeEffects(save: SaveData, nodeId: string): EffectNotes | null {
  return once(save, `event.before.${nodeId}`, WORLD.map.nodes[nodeId]?.onBefore);
}

/** 이야기 전투를 이겼을 때 */
export function winEffects(save: SaveData, nodeId: string): EffectNotes | null {
  return once(save, `event.win.${nodeId}`, WORLD.map.nodes[nodeId]?.onWin);
}

export function node(id: string): MapNode {
  return WORLD.map.nodes[id];
}
