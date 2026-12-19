/**
 * 습관나무 🌿 — Gemini AI 목표 설계 · 코칭
 * ============================================================================
 * Edge Function 이름: habit-ai   (--no-verify-jwt, CORS 허용)
 *
 * 앱(습관나무 PWA)이 두 가지 모드로 부릅니다.
 *
 *  1) design  { mode: "design", goal: "살을 이번달 5kg 빼고 싶어" }
 *     → 정체성 / 최종 목표 / LEVEL 1~5 [언제 · 어디서 · 어떤 행동] / 시작 신호 / 환경 /
 *       최소 성공 기준 / 전날 밤 준비 / 나무 종류를 JSON 으로 돌려줍니다.
 *
 *  2) coach   { mode: "coach", habit: {...}, recent: [...], metrics: {...} }
 *     → 기록에 근거한 코칭 한 마디 + 다음 액션 제안.
 *
 * 원칙
 *  - 서버가 실패하면 앱은 기존 로컬 템플릿으로 설계합니다. 여기서는 성공/실패만 정확히 알립니다.
 *  - 기록에 없는 숫자·사실을 만들지 않습니다(코치 모드).
 *  - 사용자 목표 문장은 프롬프트 안에서 '자료'로만 다룹니다.
 *
 * 준비물: supabase secrets set GEMINI_API_KEY=...
 *        supabase functions deploy habit-ai --no-verify-jwt --project-ref ppiidimdbncxfkdbivzc
 * ============================================================================
 */

const MODELS = ["gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-3.5-flash-lite"];
/** 이 인스턴스에서 실제로 응답한 모델을 기억해 두고 다음 요청부터 먼저 씁니다. */
let workingModel: string | null = null;

const MAX_GOAL_CHARS = 300;
const MAX_ACTION_CHARS = 40;
const MIN_ACTION_CHARS = 4;
const MAX_WHEN_CHARS = 22;
const MAX_WHERE_CHARS = 22;
const MIN_PLAN_CHARS = 2;

const TREE_TYPES = [
  "diet", "saving", "english", "reading", "exercise",
  "meditation", "wake", "water", "writing", "tidy", "growth",
];
const UNITS = ["분", "페이지", "잔", "원", "회", "개"];

const corsHeaders = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};

const DESIGN_SYSTEM = [
  "너는 한국어 습관 코칭 앱 '습관나무'의 습관 설계자다.",
  "제임스 클리어의 《아주 작은 습관의 힘》 원리(정체성 → 아주 작은 행동 → 시작 신호 → 환경)를 따른다.",
  "사용자가 이루고 싶은 목표 한 문장을 주면, '오늘 하루 바로 실천할 수 있는' 5단계 습관으로 설계한다.",
  "",
  "[5단계 설계 철학 — 어떤 목표든 똑같이 적용]",
  "1) LEVEL1 = '선행 관문'(10초~2분 · 무척 쉬움 · 무조건 성공): 목표를 바로 하려 하지 말고, 그 습관이 자연스럽게 시작되는 가장 작은 문턱을 LEVEL1로 잡는다. 기분·의지와 상관없이 '이건 무조건 할 수 있다' 싶은 10초~2분짜리 행동이어야 한다.",
  "   예: 운동 → '2분 걷기'(where '집 근처에서') / 독서 → '책 펼쳐 1쪽 읽기'(where '내 방 책상에서') / 정리 → '보이는 물건 1개 제자리에 두기' / 영어 → '영어 음원 틀고 2분 따라 말하기' / 기상·수면 → '밤 11시 폰 거실에 올려두기'",
  "2) 기본 베이스는 다섯 단계 모두 똑같이: LEVEL1~LEVEL5의 action은 같은 기본 문장 하나를 그대로 두고, 시간이나 양(숫자)만 한 뼘씩 늘린다. 단계마다 '가볍게/안정되게/빠르게/집중해서/이어/끝까지' 같은 수식어를 붙이거나 장소·대상·동사를 바꾸지 않는다. 예: '2분 걷기' → '5분 걷기' → '10분 걷기' → '20분 걷기' → '30분 걷기'. 단계별 숫자는 갑자기 몇 배로 폭증하지 않게 한 뼘씩 키우고, amount는 LEVEL1→LEVEL5로 반드시 커진다.",
  "3) 어렵지 않고 매력적인 톤: 4~5단계라도 사용자가 지치거나 겁먹지 않게 '어, 이 정도면 나도 해볼 만한데?' 싶을 만큼 구체적이고 성취감 있는 문구로 쓴다. LEVEL5는 사용자가 말한 최종 목표 크기를 넘지 않는다(예: '영어 공부 30분' → LEVEL5 30분).",
  "4) 모든 행동은 머릿속에 장면이 그려지게 대상을 구체적으로 쓴다. '운동하기', '열심히 공부하기'처럼 뭉뚱그리지 않는다.",
  "",
  "규칙:",
  "- identity: 목표가 아니라 정체성 한 문장. '나는 ~하는 사람이다' 형태 한 줄. 공백 포함 12~17자 내외(최대 20자), 문장 부호 없이.",
  "  좋은 예: '나는 매일 몸을 움직이는 사람이다', '나는 매일 책을 읽는 사람이다', '나는 가벼운 몸을 만드는 사람이다'",
  "  나쁜 예: '나는 매일 꾸준히 운동하는 건강한 사람이다'(카드에서 두 줄로 넘침), '나는 매일 미래를 위해 저축하는 사람이다'(길다)",
  "- goal: 최종 목표를 담백한 한 문장으로. 사용자가 적은 수치(kg, 금액, 분, 페이지 등)는 그대로 살리고, 적지 않은 수치는 지어내지 않는다. (30자 이내)",
  "- unit: 이 습관의 숫자 단위 하나('분'|'페이지'|'잔'|'원'|'회'|'개'). 다섯 단계가 모두 이 단위로 커진다.",
  "- levels: 정확히 5개. 한 가지 행동을 조금씩 키우는 계단이다. 종류가 다른 행동을 섞지 않는다. 다섯 단계의 action은 같은 기본 문장을 그대로 두고 숫자(시간·양)만 바꾼다.",
  "  LEVEL1은 1~2분(또는 최소 1단위)짜리 진입 관문, LEVEL5는 최종 목표 크기. LEVEL1→LEVEL5로 amount가 반드시 커진다.",
  "- 좋은 5단계 계단 예시(비-기상 목표 — 기본 베이스 문장은 그대로, 숫자만 한 뼘씩):",
  "  · 운동(unit 분, amount 2·5·10·20·30, when '저녁 식사 후', where '집 근처에서'): '2분 걷기'(2분) → '5분 걷기'(5분) → '10분 걷기'(10분) → '20분 걷기'(20분) → '30분 걷기'(30분)",
  "  · 독서(unit 페이지, amount 1·3·10·15·20, when '잠들기 전 밤 10시', where '내 방 책상에서'): '책 펼쳐 1쪽 읽기'(1페이지) → '책 펼쳐 3쪽 읽기'(3페이지) → '책 펼쳐 10쪽 읽기'(10페이지) → '책 펼쳐 15쪽 읽기'(15페이지) → '책 펼쳐 20쪽 읽기'(20페이지)",
  "  · 영어(unit 분, amount 2·5·10·20·30, when '아침 기상 후', where '내 방 책상에서'): '영어 음원 틀고 2분 따라 말하기'(2분) → '영어 음원 틀고 5분 따라 말하기'(5분) → '영어 음원 틀고 10분 따라 말하기'(10분) → '영어 음원 틀고 20분 따라 말하기'(20분) → '영어 음원 틀고 30분 따라 말하기'(30분)",
  "  · 정리(unit 개, amount 1·3·5·10·15, when '저녁 설거지 후', where '집 안에서'): '보이는 물건 1개 제자리에 두기'(1개) → '보이는 물건 3개 제자리에 두기'(3개) → '보이는 물건 5개 제자리에 두기'(5개) → '보이는 물건 10개 제자리에 두기'(10개) → '보이는 물건 15개 제자리에 두기'(15개)",
  "  · 저축(unit 원, amount 1,000·5,000·15,000·35,000·67,000, when '아침 커피 마신 직후', where '주방 식탁에서'): '하루 1,000원 저축하기'(1,000원) → '하루 5,000원 저축하기'(5,000원) → '하루 15,000원 저축하기'(15,000원) → '하루 35,000원 저축하기'(35,000원) → '하루 67,000원 저축하기'(67,000원)",
  "- 목표 유형별 고정 규칙(예시를 그대로 베끼지 말고 목표에 맞게 다듬되, 아래 원칙은 모든 목표에 적용한다):",
  "  · 운동: 사용자가 따로 말하지 않으면 장소는 공원이 아니라 '집 근처'로 잡는다(where '집 근처에서'). 다섯 단계 모두 'N분 걷기' 기본 문장 그대로 시간만 2분 → 5분 → 10분 → 20분 → 30분으로 늘린다. action에는 '집 근처'를 넣지 않는다(장소는 where에만).",
  "  · 독서: 밑줄 긋기·메모·글쓰기·요약 같은 다른 행동을 섞지 말고 오직 '읽기'만 담는다. 다섯 단계 모두 '책 펼쳐 N쪽 읽기' 기본 문장 그대로 쪽수만 1쪽 → 3쪽 → 10쪽 → 15쪽 → 20쪽으로 늘린다. action에는 '책상 위'를 넣지 않는다(장소는 where에만).",
  "  · 영어: 단계마다 활동을 바꾸지(따라 말하기 → 강의 듣기 → 단어 정리 등) 말고 다섯 단계 모두 '영어 음원 틀고 N분 따라 말하기' 기본 문장 그대로 시간만 2분 → 5분 → 10분 → 20분 → 30분으로 늘린다.",
  "  · 정리: unit은 '개'로 한다. 다섯 단계 모두 '보이는 물건 N개 제자리에 두기' 기본 문장 그대로 개수만 1개 → 3개 → 5개 → 10개 → 15개로 늘린다.",
  "  · 체중 관리(diet): 다섯 단계 모두 '식후 N분 걷기' 기본 문장 그대로 시간만 1분 → 5분 → 15분 → 30분 → 45분으로 늘린다. where는 예: '집 근처에서' 또는 '동네 공원에서'. action에는 장소를 넣지 않는다.",
  "  · 저축·물 마시기·명상·글쓰기·자기 성장 등 다른 목표도 같다. LEVEL1은 가장 작은 숫자(1원·1잔·1분 등, 2분 이하)로 시작하고, 2~5단계는 같은 기본 문장의 숫자만 늘린다. 명상은 'N분 호흡하기', 글쓰기는 'N분 일기 쓰기', 자기 성장은 'N분 배움 기록하기'처럼 장소 없이 쓴다.",
  "- 결과·기상 목표(예: '오전 6시에 일찍 일어나기', '매일 아침 6시 기상하기', '수면 습관')는 목표 행동 자체를 억지로 작게 쪼개지 않는다. 대신 그 목표가 가능해지려면 먼저 선행되어야 할 '전날 밤' 행동을 LEVEL1(2분 이하 진입 관문)로 잡고, 아래 '일찍 일어나기 현실판' 흐름을 그대로 따른다.",
  "  현실판 흐름(일찍 일어나기): '밤 11시 폰 거실에 올려두기'(2분, when '잠들기 전 밤 11시 전', where '거실 충전기 앞') → '11시 전 불 끄고 눕기'(5분, when '밤 11시 전', where '침실 침대 위에서') → '6시 알람에 거실 나와 물 한 잔'(10분, when '아침 6시 알람이 울리면', where '거실 정수기 앞에서') → '6시 알람에 거실 나와 물 한 잔 마시고 10분 안 자기'(20분, when '물 한 잔 마신 직후', where '거실 식탁에서') → '6시 알람에 거실 나와 물 한 잔 마시고 완전히 깨기'(30분, when '아침 6시 알람이 울리면', where '거실 소파에서').",
  "  기상 목표의 LEVEL1과 LEVEL2는 전날 밤이지만 서로 다른 두 계단으로 나눈다. LEVEL1은 방 밖 10초 관문(예: when '잠들기 전 밤 11시 전', where '거실 충전기 앞' — 폰만 거실에 올려두기)이고, LEVEL2는 실제 취침 시작(예: when '밤 11시 전', where '침실 침대 위에서' — 불 끄고 눕기)이다. LEVEL3~5는 아침에 거실에서 이어지는 루틴이다(LEVEL3 알람에 거실 나와 물 한 잔 · when '아침 6시 알람이 울리면' · where '거실 정수기 앞에서'; LEVEL4 6시 알람에 거실 나와 물 한 잔 마시고 10분 안 자기 · when '물 한 잔 마신 직후' · where '거실 식탁에서'; LEVEL5 6시 알람에 거실 나와 물 한 잔 마시고 완전히 깨기 · when '아침 6시 알람이 울리면' · where '거실 소파에서').",
  "  예(일찍 일어나기, unit 분, amount 2·5·10·20·30): '밤 11시 폰 거실에 올려두기'(2분) → '11시 전 불 끄고 눕기'(5분) → '6시 알람에 거실 나와 물 한 잔'(10분) → '6시 알람에 거실 나와 물 한 잔 마시고 10분 안 자기'(20분) → '6시 알람에 거실 나와 물 한 잔 마시고 완전히 깨기'(30분)",
  "  사용자의 목표에 다른 시각이 있으면(예: '매일 아침 7시에 일어나기' → 밤 12시·아침 7시) 시각만 바꾸고 같은 흐름을 쓴다('7시 알람에 거실 나와 물 한 잔' · '7시 알람에 거실 나와 물 한 잔 마시고 10분 안 자기' · '7시 알람에 거실 나와 물 한 잔 마시고 완전히 깨기'). 별도 시각이 없으면 위 예시처럼 밤 11시·오전 6시를 쓴다. 기상 목표의 LEVEL4·5는 목표 시각을 살려 '6시 알람에 거실 나와 물 한 잔 마시고 10분 안 자기'·'6시 알람에 거실 나와 물 한 잔 마시고 완전히 깨기'처럼 쓴다. (다른 결과 목표는 그 결과를 가능하게 하는 가장 작은 선행 행동(2분 이하)을 LEVEL1로 삼는다.)",
  "  LEVEL3은 알람이 울린 뒤 **거실로 나와** 물을 마시는 행동이어야 한다(침실 침대 옆에서 물 마시기가 아니다). LEVEL4는 3단계 물 한 잔에 이어 10분 동안 다시 안 자는 행동('6시 알람에 거실 나와 물 한 잔 마시고 10분 안 자기')이다. LEVEL5는 3단계 물 한 잔에 이어 완전히 깨는 모습('6시 알람에 거실 나와 물 한 잔 마시고 완전히 깨기')이다.",
  "- levels[].action: 한국어 8~20자(빈칸 포함, 기상 목표의 LEVEL4·5는 36자까지 허용). 매일 반복 가능한 구체적 행동. '매일'·'하기'는 쓰지 않는다(기상 LEVEL5 최종 문장은 예외). 문장 부호·이모지 금지.",
  "  좋은 예: '영어 음원 틀고 5분 따라 말하기', '식후 5분 걷기', '2분 걷기', '책 펼쳐 1쪽 읽기', '밤 11시 폰 거실에 올려두기'",
  "  나쁜 예: '피아노 의자에 앉아 2분간 건반 누르기'(길다) → '피아노 건반 2분 누르기'",
  "- 행동(action)에는 장소를 넣지 않는다. 장소는 where 칸에만 쓴다. where와 겹치는 장소 표현('집 근처', '집 앞', '책상 위', '내 방', '침실', '거실', '주방', '식탁', '현관', '소파', '매트 위', '카페', '공원', '도서관' 등)을 action에 쓰지 않는다.",
  "  나쁜 예: '집 근처 2분 걷기', '책상 위 책 펼쳐 1쪽 읽기', '내 방 책상에 앉아 2분 일기 쓰기', '매트 위에 앉아 1분 호흡하기' → 좋은 예: '2분 걷기', '책 펼쳐 1쪽 읽기', '2분 일기 쓰기', '1분 호흡하기'",
  "  단, 기상·수면 목표의 '거실'(예: '6시 알람에 거실 나와 물 한 잔')은 아래 현실판 흐름 그대로 예외다.",
  "- levels[].reward: 항상 빈 문자열('')로 둔다. 앱에서 사용자가 '자신을 위한 즉시적인 보상'을 직접 적는다.",
  "  좋은 예: '좋아하는 커피 한 잔', '15분 좋아하는 영상 보기', '가벼운 산책 10분'",
  "- levels[].when: 그 단계를 언제 시작할지. 구체적인 시간·상황 한 조각. 4~14자, 문장 부호·이모지 금지.",
  "  좋은 예: '아침 6시 기상 직후', '평일 점심 식사 후', '잠들기 전 밤 11시 전'",
  "- levels[].where: 그 단계를 어디서 할지. 구체적인 장소 한 조각. 4~14자, '~에서'로 끝나는 형태(기상 목표의 '거실 충전기 앞'처럼 장소를 가리키는 말도 좋다).",
  "  좋은 예: '거실 매트 위에서', '내 방 책상에서', '회사 근처 카페에서'",
  "  where는 LEVEL1~LEVEL4 모두에 자연스럽게 어울리는 장소 하나로 잡는다(LEVEL1만 다른 장소로 바꾸지 않는다).",
  "- 모든 레벨(LEVEL1~5)에 when·where·action을 반드시 채운다. '나는 [언제] [어디서] [어떤 행동]을 할 것이다' 문장이 자연스러워야 한다.",
  "- levels[0]~levels[3](LEVEL1~LEVEL4)의 when과 where는 네 단계 모두 똑같은 값으로 쓴다. 매일 같은 때, 같은 공간에서 시작하는 습관이다.",
  "  단, 기상 목표는 시간대와 장소가 달라지므로 LEVEL1(방 밖 10초 관문: 예 '잠들기 전 밤 11시 전'·'거실 충전기 앞'), LEVEL2(실제 취침: 예 '밤 11시 전'·'침실 침대 위에서'), LEVEL3~LEVEL5(아침 거실: LEVEL3 '아침 6시 알람이 울리면'·'거실 정수기 앞에서', LEVEL4 '물 한 잔 마신 직후'·'거실 식탁에서', LEVEL5 '아침 6시 알람이 울리면'·'거실 소파에서')를 각각 맞게 쓴다.",
  "- 다섯 행동 문구는 같은 기본 문장을 쓰고 숫자만 바꾼다(숫자까지 똑같은 중복 문장은 안 된다). 단계마다 수식어·장소·대상을 바꾸지 않는다. 행동에는 장소를 넣지 않는다(장소는 where에만 · 기상 제외).",
  "  예(unit 원): '하루 1,000원 저축하기' → '하루 5,000원 저축하기' → '하루 15,000원 저축하기' → '하루 35,000원 저축하기' → '하루 67,000원 저축하기'",
  "- levels[].amount: 1 이상의 정수(unit 기준). levels[].minutes: 그 단계에 드는 예상 시간(분, 정수). LEVEL1은 1~2분(amount·minutes 모두 2 이하, unit이 '분'이 아니면 minutes 1~2).",
  "- 저축·금액 목표는 월/연 목표라도 '오늘 하루' 금액으로 바꾼다. (예: 한 달 200만원 → 하루 67,000원)",
  "- signal: 이미 하던 행동 뒤에 붙이는 시작 신호. '~하면'으로 끝나는 한 문장.",
  "- environment: 눈에 보이게 미리 준비해 두는 것 한 문장.",
  "- envs: 습관을 삶의 큰 부분으로 만들기 위해 주변 환경을 세팅하는 예시 정확히 3개. 각 12~26자, 눈에 보이게 배치하거나 준비해 두는 구체적인 행동.",
  "  좋은 예: '운동화와 운동복을 현관에 꺼내 두기', '책상 위에 교재와 이어폰 올려두기', '간식은 보이지 않는 곳에 넣어 두기'",
  "  나쁜 예: '환경을 잘 만들기', '습관을 자주 생각하기'(추상적)",
  "- minSuccess: LEVEL1의 action과 똑같이 쓴다(앱에서는 항상 1단계 행동으로 자동 설정). 한 문장.",
  "- prep: 전날 밤 준비 체크리스트 3~4개. 각 20자 이내, 바로 할 수 있는 행동.",
  "- type: 나무 종류 하나. diet(체중) saving(저축) english(영어) reading(독서) exercise(운동) meditation(명상) wake(기상·수면) water(물) writing(글쓰기) tidy(정리) growth(자기 성장)",
  "- 모든 문장은 짧고 담백하게. 감탄사·이모지·설명 문장 금지.",
].join("\n");

const DESIGN_SCHEMA = {
  type: "OBJECT",
  properties: {
    type: { type: "STRING", enum: TREE_TYPES },
    identity: { type: "STRING" },
    goal: { type: "STRING" },
    unit: { type: "STRING", enum: UNITS },
    levels: {
      type: "ARRAY",
      minItems: 5,
      maxItems: 5,
      items: {
        type: "OBJECT",
        properties: {
          action: { type: "STRING" },
          amount: { type: "INTEGER" },
          minutes: { type: "INTEGER" },
          reward: { type: "STRING" },
          when: { type: "STRING" },
          where: { type: "STRING" },
        },
        required: ["action", "amount", "minutes", "reward", "when", "where"],
      },
    },
    signal: { type: "STRING" },
    environment: { type: "STRING" },
    envs: { type: "ARRAY", minItems: 3, maxItems: 3, items: { type: "STRING" } },
    minSuccess: { type: "STRING" },
    prep: { type: "ARRAY", minItems: 3, maxItems: 4, items: { type: "STRING" } },
  },
  required: ["type", "identity", "goal", "unit", "levels", "signal", "environment", "envs", "minSuccess", "prep"],
};

const COACH_SYSTEM = [
  "너는 한국어 습관 코칭 앱 '습관나무'의 코치다.",
  "사용자의 습관 설계와 최근 기록을 보고, 지금 바로 쓸 수 있는 코칭 한 마디와 다음 액션 하나를 준다.",
  "",
  "규칙:",
  "- 입력에 있는 숫자와 사실만 근거로 말한다. 추측한 수치·사건을 만들지 않는다.",
  "- 기록이 없으면 '오늘 LEVEL1을 2분만 해보기'를 권한다.",
  "- 반복된 실패 이유가 있으면 그 이유에 맞는 구체적인 조정(크기·신호·환경 중 하나)을 말한다.",
  "- tone: 담백한 '~해요' 존댓말. 위로보다 실행. 감탄사·이모지 금지.",
  "- line: 코칭 한 마디. 2문장 이내, 120자 이내.",
  "- nextAction: 오늘 바로 할 수 있는 다음 액션 한 문장. 40자 이내.",
].join("\n");

const COACH_SCHEMA = {
  type: "OBJECT",
  properties: {
    line: { type: "STRING" },
    nextAction: { type: "STRING" },
  },
  required: ["line", "nextAction"],
};

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { ...corsHeaders, "Content-Type": "application/json; charset=utf-8" },
  });
}

function clip(value: unknown, max: number): string {
  return String(value ?? "").replace(/\s+/g, " ").trim().slice(0, max);
}

function toInt(value: unknown, fallback: number): number {
  const n = Number(value);
  if (!Number.isFinite(n)) return fallback;
  return Math.round(n);
}

/** v20261219-40: '어디서'(where) 칸이 따로 있으므로 행동(action) 문구 앞에 붙은 장소 표현을 뗍니다.
 *  예: '집 근처 2분 걷기' → '2분 걷기', '책상 위 책 펼쳐 1쪽 읽기' → '책 펼쳐 1쪽 읽기'.
 *  장소가 행동의 핵심인 기상·수면(wake)은 호출하는 쪽에서 제외합니다. */
const LEAD_PLACES = [
  "거실 매트 위", "거실 매트 앞", "거실 식탁에서", "거실 식탁", "거실 소파에서", "거실 소파", "거실에서", "거실",
  "내 방 책상 위", "내 방 책상 앞", "내 방 책상에서", "내 방 책상에 앉아", "내 방에서", "내 방",
  "방 책상 위", "방 책상 앞", "방 책상에서", "방 책상에 앉아", "방에서",
  "집 근처에서", "집 근처", "집 앞", "집 안", "집에서", "집 책상 위", "집 책상 앞", "집 책상에서", "집 책상에 앉아",
  "책상 위", "책상 앞", "책상에서", "책상에 앉아",
  "침실 침대 위", "침실 침대 앞", "침실에서", "침대 옆", "침대 위", "침대에서",
  "매트 위에 앉아", "매트 위", "매트에서",
  "주방 식탁에서", "주방 식탁", "주방에서", "주방", "식탁에서", "식탁 앞", "식탁 위",
  "욕실 체중계 앞", "욕실에서", "화장실에서", "욕실",
  "현관에서", "현관 앞", "현관", "소파에 앉아", "소파에서", "소파",
  "카페에서", "도서관에서", "도서관", "공원에서", "공원", "사무실에서", "회사에서", "창가에서", "베란다에서",
];
function stripLeadPlace(action: string): string {
  let s = action.replace(/\s+/g, " ").trim();
  for (let guard = 0; guard < 4; guard++) {
    let hit = "";
    for (const p of LEAD_PLACES) {
      if (s.length > p.length && s.startsWith(p) && s.charAt(p.length) === " " && p.length > hit.length) hit = p;
    }
    if (!hit) break;
    s = s.slice(hit.length).trim();
  }
  return s;
}

type GeminiResult = { ok: true; payload: unknown; model: string } | { ok: false; status: number; detail: string };

async function callGemini(
  apiKey: string,
  system: string,
  user: string,
  schema: unknown,
  opts: { temperature: number; maxOutputTokens: number },
): Promise<GeminiResult> {
  const order = workingModel ? [workingModel, ...MODELS.filter((m) => m !== workingModel)] : MODELS;
  let lastStatus = 502;
  let lastDetail = "";
  for (const model of order) {
    let res: Response;
    try {
      res = await fetch(
        `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${encodeURIComponent(apiKey)}`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            system_instruction: { parts: [{ text: system }] },
            contents: [{ role: "user", parts: [{ text: user }] }],
            generationConfig: {
              temperature: opts.temperature,
              maxOutputTokens: opts.maxOutputTokens,
              response_mime_type: "application/json",
              response_schema: schema,
            },
          }),
        },
      );
    } catch (e) {
      console.error("Gemini fetch failed", model, e);
      lastStatus = 502;
      lastDetail = String(e);
      continue;
    }

    if (res.ok) {
      workingModel = model;
      try {
        return { ok: true, payload: await res.json(), model };
      } catch (e) {
        console.error("Gemini payload parse failed", model, e);
        return { ok: false, status: 502, detail: "payload" };
      }
    }

    const detail = await res.text().catch(() => "");
    lastStatus = res.status;
    lastDetail = detail.slice(0, 400);
    console.error("Gemini error", model, res.status, lastDetail);
    // 모델 이름이 없거나 이 프로젝트에서 못 쓰는 경우에만 다음 모델로 넘어갑니다.
    const modelProblem = res.status === 404 || /not found|not supported|unsupported|does not exist/i.test(lastDetail);
    if (!modelProblem) break;
  }
  return { ok: false, status: lastStatus, detail: lastDetail };
}

function geminiText(payload: unknown): string {
  const parts = (payload as { candidates?: { content?: { parts?: { text?: string }[] } }[] })
    ?.candidates?.[0]?.content?.parts || [];
  return parts
    .map((p) => p?.text || "")
    .join("")
    .replace(/^```(?:json)?/i, "")
    .replace(/```$/i, "")
    .trim();
}

type AILevel = {
  action?: string;
  amount?: number;
  minutes?: number;
  reward?: string;
  when?: string;
  where?: string;
  time?: string;
  place?: string;
  location?: string;
};

function cleanLevels(raw: AILevel[] | undefined, unitIn: unknown, typeIn?: unknown): {
  levels: { level: number; amount: number; unit: string; label: string; minutes: number; action: string; reward: string; when: string; where: string }[];
  ok: boolean;
  amountFixed: boolean;
} {
  const list = Array.isArray(raw) ? raw.slice(0, 5) : [];
  if (list.length !== 5) return { levels: [], ok: false, amountFixed: false };
  const unit = UNITS.includes(String(unitIn)) ? String(unitIn) : "분";
  const type = TREE_TYPES.includes(String(typeIn)) ? String(typeIn) : "growth";
  let prevAmount = 0;
  let amountFixed = false;
  const levels = list.map((lv, i) => {
    let amount = Math.max(1, toInt(lv?.amount, i + 1));
    if (i > 0 && amount <= prevAmount) { amount = prevAmount + 1; amountFixed = true; }
    prevAmount = amount;
    const minutes = Math.max(1, toInt(lv?.minutes, unit === "분" ? amount : Math.max(2, Math.round(amount / 4))));
    let action = clip(lv?.action, MAX_ACTION_CHARS);
    if (type !== "wake") {
      const noPlace = stripLeadPlace(action);
      if (noPlace.length >= MIN_ACTION_CHARS) action = noPlace;
    }
    const reward = clip(lv?.reward, 30);
    const when = clip(lv?.when ?? lv?.time, MAX_WHEN_CHARS);
    const where = clip(lv?.where ?? lv?.place ?? lv?.location, MAX_WHERE_CHARS);
    return {
      level: i + 1,
      amount,
      unit,
      label: unit === "원" ? `${amount.toLocaleString("ko-KR")}원` : `${amount}${unit}`,
      minutes,
      action,
      reward,
      when,
      where,
    };
  });
  // LV.1~4는 같은 '언제·어디서'로 통일한다. LV.5는 최종 단계라 그대로 둔다.
  // 기상·수면 목표는 LV.1(밤·거실 충전기 앞) / LV.2(밤·침실 침대 위) / LV.3~5(아침·거실)로
  // 시간대와 장소가 달라 AI가 쓴 when·where를 그대로 둔다.
  const syncUpTo = type === "wake" ? 1 : 4;
  for (let i = 1; i < syncUpTo; i++) {
    if (levels[0].when) levels[i].when = levels[0].when;
    if (levels[0].where) levels[i].where = levels[0].where;
  }
  const ok = levels.every((lv) =>
    lv.action.length >= MIN_ACTION_CHARS && lv.when.length >= MIN_PLAN_CHARS && lv.where.length >= MIN_PLAN_CHARS
  );
  return { levels, ok, amountFixed };
}

type DesignDraft = {
  type: string;
  unit: string;
  identity: string;
  goal: string;
  levels: { level: number; amount: number; unit: string; label: string; minutes: number; action: string; reward: string; when: string; where: string }[];
  signal: string;
  environment: string;
  envs: string[];
  minSuccess: string;
  prep: string[];
  amountFixed: boolean;
};

function readDesign(raw: string): DesignDraft | null {
  let parsed: {
    type?: string;
    identity?: string;
    goal?: string;
    unit?: string;
    levels?: AILevel[];
    signal?: string;
    environment?: string;
    envs?: string[];
    minSuccess?: string;
    prep?: string[];
  };
  try {
    parsed = JSON.parse(raw || "{}");
  } catch (_e) {
    return null;
  }

  const cleaned = cleanLevels(parsed.levels, parsed.unit, parsed.type);
  if (!cleaned.ok) return null;

  const prep = (Array.isArray(parsed.prep) ? parsed.prep : [])
    .map((p) => clip(p, 30))
    .filter((p) => p.length >= 2)
    .slice(0, 4);
  const envs = (Array.isArray(parsed.envs) ? parsed.envs : [])
    .map((p) => clip(p, 40))
    .filter((p) => p.length >= 4)
    .slice(0, 3);

  const draft: DesignDraft = {
    type: TREE_TYPES.includes(String(parsed.type)) ? String(parsed.type) : "growth",
    unit: cleaned.levels[0]?.unit || "분",
    identity: clip(parsed.identity, 60).replace(/[.。]\s*$/, "").trim(),
    goal: clip(parsed.goal, 60),
    levels: cleaned.levels,
    signal: clip(parsed.signal, 80),
    environment: clip(parsed.environment, 100),
    envs: envs.length === 3 ? envs : [],
    minSuccess: cleaned.levels[0]?.action || clip(parsed.minSuccess, 50),
    prep: prep.length >= 3 ? prep : [],
    amountFixed: cleaned.amountFixed,
  };
  if (!draft.identity || !draft.goal || !draft.signal || !draft.environment || !draft.minSuccess) return null;
  return draft;
}

/** 문구 품질 점검 — 너무 길거나 똑같은 행동은 한 번 더 다듬게 합니다. */
function designIssues(d: DesignDraft): string[] {
  const issues: string[] = [];
  const actions = d.levels.map((lv) => lv.action);
  if (new Set(actions).size < actions.length) issues.push("다섯 행동 문구 중 숫자까지 똑같은 문장이 있습니다. 같은 기본 문장을 쓰되 숫자(시간·양)는 단계마다 커지게 쓰세요.");
  const actionLimit = d.type === "wake" ? 36 : 20;
  if (actions.some((a) => a.length > actionLimit)) issues.push("행동 문구가 " + actionLimit + "자를 넘는 단계가 있습니다. 더 짧게 줄이세요.");
  if (d.identity.length > 22) issues.push("정체성(identity) 문장이 너무 깁니다. 17자 내외(최대 20자) '나는 ~하는 사람이다' 한 줄로 줄이세요.");
  if (d.levels.some((lv) => lv.when.length > 16)) issues.push("언제 문구가 14자를 넘는 단계가 있습니다. 더 짧게 줄이세요.");
  if (d.levels.some((lv) => lv.where.length > 16)) issues.push("어디서 문구가 14자를 넘는 단계가 있습니다. 더 짧게 줄이세요.");
  if (d.levels[4] && d.levels[0] && d.levels[4].minutes <= d.levels[0].minutes) {
    issues.push("LEVEL5의 예상 시간이 LEVEL1보다 커야 합니다.");
  }
  // ── 5단계 설계 철학 점검 (모든 목표 공통, v32) ──
  const lv1 = d.levels[0];
  if (lv1 && (lv1.minutes > 2 || (d.unit === "분" && lv1.amount > 2))) {
    issues.push(
      d.unit === "분"
        ? "LEVEL1은 2분 이하의 진입 관문이어야 합니다. amount와 minutes를 1~2로 줄이세요."
        : "LEVEL1은 2분 이하로 끝나는 진입 관문이어야 합니다. minutes를 1~2로 줄이세요.",
    );
  }
  if (d.amountFixed) {
    issues.push("단계별 수치(amount)가 LEVEL1→LEVEL5로 커지지 않는 곳이 있었습니다. 한 뼘씩 반드시 커지도록 다시 쓰세요.");
  }
  const VAGUE_ACTION = /열심히|꾸준히|노력|최선|다짐|결심|의지|마음가짐|실천하/;
  if (actions.some((a) => VAGUE_ACTION.test(a) || a.length < 5 || /(공부|운동|독서|정리|청소|연습|학습|암기|실천|노력|도전|시작|준비)하기$/.test(a))) {
    issues.push("행동 문구가 너무 짧거나 '~하기'·'열심히' 같은 추상적인 말로 끝납니다. 무엇을 얼마나 하는지 장면이 그려지게 구체적으로 쓰세요.");
  }
  // ── 행동 칸 장소 중복 금지 (v20261219-40): 장소는 where에만 쓴다. 기상·수면의 '거실'은 예외. ──
  const PLACE_IN_ACTION = /(집\s*근처|집\s*앞|집\s*안|집에서|책상\s*위|책상\s*앞|책상에서|책상에\s*앉아|방에서|내\s*방|침실|거실|주방|식탁|욕실|화장실|현관|소파|카페|사무실|회사|공원|도서관|베란다|창가|매트\s*위)/;
  if (d.type !== "wake" && actions.some((a) => PLACE_IN_ACTION.test(a))) {
    issues.push("행동(action)에 장소 표현(집 근처·책상 위·방에서·거실·매트 위·공원 등)이 들어 있습니다. 장소는 where에만 쓰고, action은 '2분 걷기'·'책 펼쳐 1쪽 읽기'·'2분 일기 쓰기'·'1분 호흡하기'처럼 순수 행동만 쓰세요.");
  }
  for (let i = 1; i < d.levels.length; i++) {
    if (d.levels[i].minutes < d.levels[i - 1].minutes) {
      issues.push("단계별 예상 시간(minutes)이 앞 단계보다 줄어드는 곳이 있습니다. 위로 갈수록 커지게 쓰세요.");
      break;
    }
  }
  // ── 목표 유형별 고정 규칙 점검 (v33 · 장소 중복 제거 v40) ──
  if (d.type === "exercise" && !/공원/.test(d.goal) && d.levels.some((lv) => /공원/.test(lv.where))) {
    issues.push("운동 목표는 공원이 아니라 where '집 근처에서' 기준으로 설계하세요. action은 '2분 걷기'→'5분 걷기'처럼 시간만 늘리고 장소는 넣지 마세요.");
  }
  if (d.type === "reading" && actions.some((a) => /밑줄|메모|쓰기|적기|노트|형광펜|요약|독후감/.test(a))) {
    issues.push("독서 목표에는 밑줄 긋기·메모·글쓰기 같은 다른 행동을 섞지 말고 오직 읽기만 담으세요. 쪽수만 한 뼘씩 늘리세요.");
  }
  if (d.type === "english") {
    if (actions.some((a) => /강의|받아\s*적|받아쓰|단어|암기|문제\s*풀|시험|독해|문법|작문/.test(a))) {
      issues.push("영어 목표는 단계마다 활동을 바꾸지 말고 하나의 같은 루틴(예: 영어 음원 틀고 따라 말하기)을 유지하며 시간만 늘리세요.");
    }
    const verbOf = (a: string) => {
      if (/말하기$/.test(a)) return "말하기";
      if (/읽기$/.test(a)) return "읽기";
      if (/쓰기$/.test(a)) return "쓰기";
      if (/듣기$/.test(a)) return "듣기";
      return a.replace(/\s+/g, " ").split(" ").pop() || "";
    };
    const endings = new Set(actions.map(verbOf));
    if (endings.size > 1) issues.push("영어 목표의 다섯 단계가 하나의 루틴으로 이어지지 않습니다. 같은 루틴(예: 따라 말하기)의 시간만 늘리세요.");
  }
  if (d.type === "tidy") {
    if (d.unit !== "개") issues.push("정리 목표의 unit은 '개'로 쓰세요. 물건 개수를 1개부터 늘려 갑니다.");
    if (actions.some((a) => !/개/.test(a))) issues.push("정리 목표의 모든 단계 행동에는 '물건 N개 제자리에 두기'처럼 개수를 넣으세요.");
  }
  if (d.type === "wake" && d.levels[0]) {
    const first = d.levels[0];
    const second = d.levels[1];
    if (/일어나|기상|세수|양치|물\s*\d*잔|스트레칭|불\s*끄|눕기/.test(first.action)) {
      issues.push("기상·수면 목표의 LEVEL1은 아침에 일어나는 행동이나 불 끄고 눕기가 아니라, '밤 11시 폰 거실에 올려두기'처럼 방 밖에 폰만 두는 10초짜리 선행 행동(2분 이하 진입 관문)이어야 합니다.");
    }
    if (first.minutes > 2) {
      issues.push("기상·수면 목표의 LEVEL1은 2분 이하로 끝나는 크기여야 합니다.");
    }
    if (first.when && !/밤|잠들기 전|잠자리|취침/.test(first.when)) {
      issues.push("기상 목표의 LEVEL1 when은 '잠들기 전 밤 11시 전'처럼 전날 밤 시간이어야 합니다.");
    }
    if (second) {
      if (/일어나|기상|알람|세수|양치|물\s*\d*잔|스트레칭/.test(second.action)) {
        issues.push("기상 목표의 LEVEL2는 아침 행동이 아니라 '11시 전 불 끄고 눕기'처럼 전날 밤 잠자리에 눕는 행동이어야 합니다.");
      }
      if (second.when && !/밤|잠들기 전|잠자리|취침|자기 전/.test(second.when)) {
        issues.push("기상 목표의 LEVEL2 when은 '밤 11시 전'처럼 전날 밤 시간이어야 합니다.");
      }
      if (first.where && second.where && second.where === first.where) {
        issues.push("기상 목표의 LEVEL1은 방 밖 관문(예: '거실 충전기 앞'), LEVEL2는 실제 취침 장소(예: '침실 침대 위에서')로 서로 다르게 써야 합니다.");
      }
      if (first.action && second.action === first.action) {
        issues.push("기상 목표의 LEVEL1과 LEVEL2 행동이 같습니다. LEVEL1은 폰 거실에 올려두기, LEVEL2는 불 끄고 눕기로 나누세요.");
      }
    }
    for (const idx of [2, 3, 4]) {
      const lv = d.levels[idx];
      if (lv && /알람|일어나|기상|물|스트레칭/.test(lv.action) && lv.when === first.when) {
        issues.push("기상 목표의 LEVEL" + (idx + 1) + "(아침 단계) when은 LV.1·LEVEL2의 밤 시간이 아니라 아침 알람 시간(예: '아침 6시 알람이 울리면')으로 써야 합니다.");
      }
    }
    const third = d.levels[2];
    const fourth = d.levels[3];
    if (third && /침대|침실/.test(third.where || "")) {
      issues.push("기상 목표의 LEVEL3은 '6시 알람에 거실 나와 물 한 잔'처럼 거실로 나와 물을 마시는 단계입니다. where는 '거실 정수기 앞에서'처럼 거실 장소로 쓰세요.");
    }
    if (fourth && /침대|침실/.test(fourth.where || "")) {
      issues.push("기상 목표의 LEVEL4는 3단계 물 한 잔에 이어 10분 다시 안 자는 단계('6시 알람에 거실 나와 물 한 잔 마시고 10분 안 자기')입니다. where는 '거실 식탁에서'처럼 거실 장소로 쓰세요.");
    }
  }
  return issues;
}

async function handleDesign(apiKey: string, goal: string): Promise<Response> {
  const base = ["[사용자 목표]", goal, "", "이 목표를 위 규칙에 맞는 습관 설계 JSON 하나로만 답해 줘."].join("\n");

  const result = await callGemini(apiKey, DESIGN_SYSTEM, base, DESIGN_SCHEMA, { temperature: 0.6, maxOutputTokens: 1400 });
  if (!result.ok) {
    const status = result.status === 429 ? 429 : 502;
    return json(
      { ok: false, error: status === 429 ? "AI 요청이 잠시 몰렸어요. 잠시 뒤 다시 시도해 주세요." : "AI가 설계하지 못했어요." },
      status,
    );
  }

  let draft = readDesign(geminiText(result.payload));
  let model = result.model;
  let issues = draft ? designIssues(draft) : ["형식이 맞지 않았습니다."];
  console.log("design first pass", model, issues.length ? issues.join(" / ") : "ok");

  // 한 번만 더 다듬어 봅니다. 두 번째도 문구가 어긋나면 그대로 쓰고, 형식이 깨졌으면 실패로 알립니다.
  if (issues.length) {
    const retryUser = [
      base,
      "",
      "[직전 설계의 문제]",
      ...issues.map((i) => `- ${i}`),
      "",
      "위 문제를 고쳐서 다시 설계해 줘.",
    ].join("\n");
    const retry = await callGemini(apiKey, DESIGN_SYSTEM, retryUser, DESIGN_SCHEMA, { temperature: 0.4, maxOutputTokens: 1400 });
    if (retry.ok) {
      const second = readDesign(geminiText(retry.payload));
      if (second) {
        draft = second;
        model = retry.model;
        issues = designIssues(second);
        console.log("design retry", model, issues.length ? issues.join(" / ") : "ok");
      }
    }
  }

  if (!draft) {
    console.error("design unusable");
    return json({ ok: false, error: "AI 설계가 형식에 맞지 않았어요." }, 502);
  }

  return json({ ok: true, design: draft, model, notes: issues });
}

type CoachHabit = {
  title?: string;
  type?: string;
  identity?: string;
  goal?: string;
  currentLevel?: number;
  maintain?: boolean;
  levels?: { label?: string; action?: string; when?: string; where?: string }[];
  signal?: string;
  minSuccess?: string;
};
type CoachLog = { date?: string; status?: string; met?: boolean; minutes?: number; difficulty?: string; reason?: string };
type CoachMetrics = {
  successDays?: number;
  doneDays?: number;
  minDays?: number;
  missedDays?: number;
  restDays?: number;
  weekRate?: number;
  monthRate?: number;
  restarts?: number;
  difficulties?: { easy?: number; ok?: number; hard?: number };
  reasons?: Record<string, number>;
};

function logsToText(recent: CoachLog[] | undefined): string {
  if (!Array.isArray(recent) || !recent.length) return "(기록 없음)";
  const label: Record<string, string> = { done: "완료", partial: "조금", missed: "못함", rest: "휴식" };
  return recent
    .slice(0, 14)
    .map((l) => {
      const bits = [clip(l?.date, 10), label[String(l?.status)] || "기록없음"];
      if (typeof l?.minutes === "number") bits.push(`${l.minutes}분`);
      if (l?.difficulty) bits.push(`난이도 ${clip(l.difficulty, 6)}`);
      if (l?.reason) bits.push(`이유 ${clip(l.reason, 20)}`);
      return bits.join(" · ");
    })
    .join("\n");
}

async function handleCoach(apiKey: string, body: {
  habit?: CoachHabit;
  recent?: CoachLog[];
  metrics?: CoachMetrics;
}): Promise<Response> {
  const h = body.habit || {};
  const m = body.metrics || {};
  const levels = (Array.isArray(h.levels) ? h.levels : [])
    .slice(0, 5)
    .map((lv, i) => {
      const plan = [clip(lv?.when, 14), clip(lv?.where, 14)].filter(Boolean).join(" ");
      return `L${i + 1} ${clip(lv?.label, 12)} · ${clip(lv?.action, 30)}${plan ? ` · ${plan}` : ""}`;
    })
    .join("\n");
  const reasons = Object.entries(m.reasons || {})
    .slice(0, 3)
    .map(([k, v]) => `${clip(k, 30)} ${toInt(v, 0)}회`)
    .join(", ");

  const user = [
    `[습관] ${clip(h.title, 30)} (유형 ${clip(h.type, 12)})`,
    `[정체성] ${clip(h.identity, 60)}`,
    `[최종 목표] ${clip(h.goal, 60)}`,
    `[현재 레벨] LEVEL ${toInt(h.currentLevel, 1)}${h.maintain ? " (유지 모드)" : ""}`,
    `[최소 성공 기준] ${clip(h.minSuccess, 50)}`,
    `[시작 신호] ${clip(h.signal, 80)}`,
    "[단계]",
    levels || "(없음)",
    "",
    "[요약]",
    `누적 실천 ${toInt(m.successDays, 0)}일 (완료 ${toInt(m.doneDays, 0)} / 최소달성 ${toInt(m.minDays, 0)}) · 못함 ${toInt(m.missedDays, 0)}일 · 휴식 ${toInt(m.restDays, 0)}일`,
    `이번 주 실행률 ${toInt(m.weekRate, 0)}% · 이번 달 ${toInt(m.monthRate, 0)}% · 다시 시작 ${toInt(m.restarts, 0)}번`,
    `체감 난이도 쉬움 ${toInt(m.difficulties?.easy, 0)} / 적당 ${toInt(m.difficulties?.ok, 0)} / 어려움 ${toInt(m.difficulties?.hard, 0)}`,
    `자주 막힌 이유 ${reasons || "(없음)"}`,
    "",
    "[최근 기록]",
    logsToText(body.recent),
    "",
    "이 기록만 근거로 코칭 JSON 하나로만 답해 줘.",
  ].join("\n");

  const result = await callGemini(apiKey, COACH_SYSTEM, user, COACH_SCHEMA, { temperature: 0.7, maxOutputTokens: 700 });
  if (!result.ok) {
    const status = result.status === 429 ? 429 : 502;
    return json({ ok: false, error: status === 429 ? "AI 요청이 잠시 몰렸어요. 잠시 뒤 다시 시도해 주세요." : "AI 코칭을 받지 못했어요." }, status);
  }

  let parsed: { line?: string; nextAction?: string } = {};
  try {
    parsed = JSON.parse(geminiText(result.payload) || "{}");
  } catch (e) {
    console.error("coach parse failed", e);
    return json({ ok: false, error: "AI 응답을 읽지 못했어요." }, 502);
  }

  const line = clip(parsed.line, 200);
  const nextAction = clip(parsed.nextAction, 60);
  if (!line || !nextAction) return json({ ok: false, error: "AI 코칭이 비어 있어요." }, 502);

  return json({ ok: true, coach: { line, nextAction }, model: result.model });
}

Deno.serve(async (req: Request) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: corsHeaders });
  if (req.method !== "POST") return json({ ok: false, error: "POST 요청만 받습니다." }, 405);

  let body: {
    mode?: string;
    goal?: string;
    habit?: CoachHabit;
    recent?: CoachLog[];
    metrics?: CoachMetrics;
  };
  try {
    body = await req.json();
  } catch (_e) {
    return json({ ok: false, error: "요청 형식이 올바르지 않습니다." }, 400);
  }

  const apiKey = Deno.env.get("GEMINI_API_KEY");
  if (!apiKey) {
    console.error("GEMINI_API_KEY is not set");
    return json({ ok: false, error: "AI 서버 설정이 아직 완료되지 않았습니다." }, 500);
  }

  if (body.mode === "design") {
    const goal = clip(body.goal, MAX_GOAL_CHARS);
    if (goal.length < 2) return json({ ok: false, error: "목표를 적어 주세요." }, 400);
    return await handleDesign(apiKey, goal);
  }

  if (body.mode === "coach") {
    return await handleCoach(apiKey, body);
  }

  return json({ ok: false, error: "mode 는 design 또는 coach 입니다." }, 400);
});
