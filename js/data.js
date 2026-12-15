/* TINY ME — static content: habit archetypes, reasons, evening checklists, i18n */
window.TM_DATA = (function () {
  var TYPES = {
    english: {
      key: 'english',
      label: '영어 공부',
      tree: '배움의 나무',
      tone: '#6E8A6B',
      leafTone: '#8CA487',
      identity: '나는 매일 영어를 공부하는 사람이다.',
      unit: '분',
      base: [2, 5, 15, 30, 60],
      actions: [
        '영어 문장 1개 소리 내어 읽기',
        '영어 문장 3개 따라 말하기',
        '짧은 영어 음성 1개 듣고 따라 말하기',
        '교재 1페이지 집중해서 공부하기',
        '1시간 집중해서 공부하기'
      ],
      signal: '아침 알람이 울리고 세수한 뒤, 책상에 앉으면',
      environment: '책상 위에 영어 교재와 이어폰을 올려두기',
      minSuccess: '2분이라도 소리 내어 영어 문장 1개 읽기',
      prep: ['영어 교재 펼쳐 두기', '이어폰 충전해 두기', '내일 아침 알람 시간 확인하기']
    },
    reading: {
      key: 'reading',
      label: '독서',
      tree: '지혜의 나무',
      tone: '#5F7D6C',
      leafTone: '#7F9A88',
      identity: '나는 매일 책을 읽는 사람이다.',
      unit: '페이지',
      base: [1, 2, 5, 10, 30],
      actions: [
        '한 페이지 소리 내어 읽기',
        '두 페이지 읽고 한 문장 적기',
        '5페이지 읽기',
        '10페이지 읽고 한 줄 메모하기',
        '30페이지 읽고 생각 한 단락 쓰기'
      ],
      signal: '잠들기 전 침대에 눕기 전, 책을 펼치면',
      environment: '베개 옆에 읽을 책을 엎어 두기',
      minSuccess: '한 페이지라도 펼쳐 읽기',
      prep: ['읽을 책 베개 옆에 두기', '스탠드 불빛 준비하기', '내일 읽을 페이지 표시하기']
    },
    exercise: {
      key: 'exercise',
      label: '운동',
      tree: '건강의 나무',
      tone: '#7A8C5E',
      leafTone: '#96A67A',
      identity: '나는 매일 몸을 움직이는 사람이다.',
      unit: '분',
      base: [2, 5, 15, 30, 60],
      actions: [
        '가볍게 스트레칭 2분',
        '빠르게 걷기 5분',
        '운동 15분',
        '운동 30분',
        '운동 1시간'
      ],
      signal: '출근 준비를 마치고 현관에서 운동화를 신으면',
      environment: '운동화와 운동복을 현관에 꺼내 두기',
      minSuccess: '운동복 입고 1분 스트레칭하기',
      prep: ['운동복 꺼내 두기', '운동화 현관에 두기', '물병 채워 두기']
    },
    saving: {
      key: 'saving',
      label: '저축',
      tree: '풍요의 나무',
      tone: '#8C8A5F',
      leafTone: '#A7A479',
      identity: '나는 매일 미래를 위해 저축하는 사람이다.',
      unit: '원',
      base: [1000, 3000, 5000, 10000, 30000],
      actions: [
        '1,000원 저축 계좌로 옮기기',
        '3,000원 옮기기',
        '5,000원 옮기기',
        '10,000원 옮기기',
        '30,000원 옮기고 가계 확인하기'
      ],
      signal: '아침 커피를 마시며 금융 앱을 열면',
      environment: '금융 앱을 첫 화면에 두기',
      minSuccess: '1,000원이라도 저축 계좌로 옮기기',
      prep: ['내일 옮길 금액 정해 두기', '금융 앱 알림 켜 두기', '통장 잔액 확인하기']
    },
    meditation: {
      key: 'meditation',
      label: '명상',
      tree: '평온의 나무',
      tone: '#66807A',
      leafTone: '#829B95',
      identity: '나는 매일 마음을 돌보는 사람이다.',
      unit: '분',
      base: [1, 2, 5, 10, 15],
      actions: [
        '눈 감고 호흡 세기 1분',
        '호흡에 집중하기 2분',
        '명상 5분',
        '명상 10분',
        '명상 15분'
      ],
      signal: '아침 물 한 잔을 마신 뒤 소파에 앉으면',
      environment: '소파 위에 방석과 타이머를 두기',
      minSuccess: '1분간 눈 감고 호흡 세기',
      prep: ['방석 자리 정리하기', '타이머 5분 맞춰 두기', '휴대폰 무음으로 두기']
    },
    growth: {
      key: 'growth',
      label: '자기 성장',
      tree: '성장의 나무',
      tone: '#708060',
      leafTone: '#8D9C7B',
      identity: '나는 매일 조금씩 성장하는 사람이다.',
      unit: '분',
      base: [1, 2, 5, 10, 15],
      actions: [
        '1분 동안 오늘 할 일 한 가지 적기',
        '2분 동안 배운 것 한 줄 정리하기',
        '5분 집중해서 연습하기',
        '10분 배움을 기록하기',
        '15분 회고하고 내일 계획 세우기'
      ],
      signal: '하루를 마무리하며 휴대폰을 내려놓으면',
      environment: '책상 위에 노트와 펜을 펼쳐 두기',
      minSuccess: '1분이라도 오늘 할 일 한 가지 적기',
      prep: ['노트와 펜 펼쳐 두기', '내일 할 일 한 줄 적어 두기', '휴대폰 충전 자리 옮겨 두기']
    }
  };

  var CHIPS = [
    '매일 아침 6시 영어 공부 1시간',
    '매일 책 30페이지 읽기',
    '매일 1시간 운동하기',
    '매일 10분 명상하기',
    '매일 5,000원 저축하기'
  ];

  var REASONS = [
    { key: 'oversleep', label: '늦잠을 잤어요.', solution: '시작 신호를 알람 직후로 옮기고, 전날 밤에 교재와 옷을 미리 꺼내 두세요. 아침의 결정을 하나 줄이는 것이 가장 확실한 방법이에요.' },
    { key: 'time', label: '시간이 부족했어요.', solution: '시간이 없는 날을 위해 「최소 성공 기준」만 지키는 날을 정해 두세요. 2분은 이동 중에도 가능합니다. 크기를 줄이는 건 실패가 아니라 전략이에요.' },
    { key: 'forgot', label: '깜빡했어요.', solution: '기억에 맡기지 말고 눈에 보이게 만드세요. 전날 밤 준비 체크리스트에 준비물을 올리고, 시작 신호를 이미 하던 행동에 붙여 보세요.' },
    { key: 'hard', label: '너무 어려웠어요.', solution: '어려움이 두 번 이상 반복되면 크기가 큰 신호예요. 한 단계 낮춰서 「해낼 수 있는 크기」로 돌아가면 리듬이 다시 살아납니다.' },
    { key: 'will', label: '의욕이 없었어요.', solution: '의욕은 시작한 뒤에 따라옵니다. 오늘은 결과가 아니라 「2분만 앉기」를 목표로 삼아 보세요. 시작만 하면 대부분 그대로 이어집니다.' },
    { key: 'sick', label: '몸이 좋지 않았어요.', solution: '쉬는 것도 계획의 일부예요. 오늘은 휴식으로 기록하고, 내일은 최소 성공 기준만 채워 리듬을 끊지 않으면 됩니다.' },
    { key: 'etc', label: '기타 (직접 입력)', solution: '적어 주신 이유를 기준으로 크기와 신호를 다시 맞춰 볼게요. 한 번의 빗나감은 데이터일 뿐, 평가가 아닙니다.' }
  ];

  var REASON_SOLUTION_ETC = '그 이유가 반복된다면, 하루 중 가장 여유로운 시간대로 시작 신호를 옮기고 습관 크기를 한 단계 낮춰 보세요. 작게라도 다시 시작하는 쪽이 계획을 지키는 것보다 오래갑니다.';

  var DIFFICULTY = [
    { key: 'easy', label: '아주 쉬웠어요.', desc: '여유가 있었어요' },
    { key: 'ok', label: '적당했어요.', desc: '딱 맞는 크기였어요' },
    { key: 'hard', label: '조금 어려웠어요.', desc: '다음엔 조절이 필요해요' }
  ];

  var STAGE_NAMES = ['씨앗', '새싹', '어린나무', '큰 나무', '꽃과 열매'];

  var I18N = {
    ko: {
      today: '오늘', growth: '성장', coach: 'AI 코치',
      settings: '설정', close: '닫기', save: '저장', cancel: '취소',
      todayLabel: '오늘의 작은 행동', expected: '예상', days: '일', thisWeek: '이번 주',
      done: '완료했어요!', partial: '조금만 했어요.', missed: '오늘은 못 했어요.',
      finalGoal: '최종 목표', identity: '나의 정체성', slogan: '작은 행동이 만드는 새로운 나.',
      garden: '나의 성장 정원', records: '성장 기록', report: '이번 주 리포트',
      evening: '전날 밤 준비', eveningTitle: '내일의 작은 성공을 준비해요.',
      addHabit: '새 습관', edit: '수정', delete: '삭제',
      level: 'LEVEL'
    },
    en: {
      today: 'Today', growth: 'Growth', coach: 'AI Coach',
      settings: 'Settings', close: 'Close', save: 'Save', cancel: 'Cancel',
      todayLabel: "Today's tiny action", expected: 'About', days: 'days', thisWeek: 'This week',
      done: 'Done!', partial: 'Just a little.', missed: 'Not today.',
      finalGoal: 'Final goal', identity: 'My identity', slogan: 'Small actions make a new me.',
      garden: 'My growth garden', records: 'Growth record', report: 'Weekly report',
      evening: 'Night before', eveningTitle: "Let's prepare tomorrow's small win.",
      addHabit: 'New habit', edit: 'Edit', delete: 'Delete',
      level: 'Level'
    }
  };

  return {
    APP: { name: '습관정원', slogan: '작은 행동이 만드는 새로운 나.', version: '20261216-01' },
    TYPES: TYPES,
    CHIPS: CHIPS,
    REASONS: REASONS,
    REASON_SOLUTION_ETC: REASON_SOLUTION_ETC,
    DIFFICULTY: DIFFICULTY,
    STAGE_NAMES: STAGE_NAMES,
    I18N: I18N
  };
})();
