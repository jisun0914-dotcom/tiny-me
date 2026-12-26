/* 아침나무 — static content: habit archetypes, reasons, evening checklists, i18n */
window.TM_DATA = (function () {
  var TYPES = {
    english: {
      key: 'english',
      label: '영어 공부',
      ruleTitle: '영어 공부',
      tree: '배움의 나무',
      tone: '#6E8A6B',
      leafTone: '#8CA487',
      identity: '나는 매일 영어를 공부하는 사람이다',
      unit: '분',
      base: [2, 5, 10, 20, 30],
      actions: [
        '영어 음원 틀고 2분 따라 말하기',
        '영어 음원 틀고 5분 따라 말하기',
        '영어 음원 틀고 10분 따라 말하기',
        '영어 음원 틀고 20분 따라 말하기',
        '영어 음원 틀고 30분 따라 말하기'
      ],
      whens: ['아침 6시 기상 직후', '아침 6시 기상 직후', '아침 6시 기상 직후', '아침 6시 기상 직후', '주말 오전 9시'],
      wheres: ['내 방 책상에서', '내 방 책상에서', '내 방 책상에서', '내 방 책상에서', '조용한 카페에서'],
      signal: '아침 알람이 울리고 세수한 뒤, 책상에 앉으면',
      environment: '책상 위에 영어 교재와 이어폰을 올려두기',
      envs: ['책상 위에 교재와 이어폰 올려두기', '휴대폰 첫 화면에 영어 앱 놓기', '거울 옆에 영어 문장 한 줄 붙이기'],
      minSuccess: '영어 음원 틀고 2분 따라 말하기',
      prep: ['영어 교재 펼쳐 두기', '이어폰 충전해 두기', '내일 아침 알람 시간 확인하기']
    },
    reading: {
      key: 'reading',
      label: '독서',
      ruleTitle: '매일 책 읽기',
      tree: '지혜의 나무',
      tone: '#5F7D6C',
      leafTone: '#7F9A88',
      identity: '나는 매일 책을 읽는 사람이다',
      unit: '페이지',
      base: [1, 3, 10, 15, 20],
      /* v20261219-40: 장소는 '어디서'(where) 칸에만 적으므로 행동(action)에는 장소를 넣지 않습니다. */
      actions: [
        '책 펼쳐 1쪽 읽기',
        '책 펼쳐 3쪽 읽기',
        '책 펼쳐 10쪽 읽기',
        '책 펼쳐 15쪽 읽기',
        '책 펼쳐 20쪽 읽기'
      ],
      whens: ['잠들기 전 밤 10시', '잠들기 전 밤 10시', '잠들기 전 밤 10시', '잠들기 전 밤 10시', '주말 오전 10시'],
      wheres: ['침대 옆 협탁에서', '침대 옆 협탁에서', '침대 옆 협탁에서', '침대 옆 협탁에서', '조용한 카페에서'],
      signal: '잠들기 전 침대에 눕기 전, 책을 펼치면',
      environment: '베개 옆에 읽을 책을 엎어 두기',
      envs: ['베개 옆에 읽을 책 엎어 두기', '거실 소파 위에 책 한 권 놓아 두기', '휴대폰 거치대 옆에 책 두기'],
      minSuccess: '책 펼쳐 1쪽 읽기',
      prep: ['읽을 책 베개 옆에 두기', '스탠드 불빛 준비하기', '내일 읽을 페이지 표시하기']
    },
    exercise: {
      key: 'exercise',
      label: '운동',
      ruleTitle: '매일 운동하기',
      tree: '건강의 나무',
      tone: '#7A8C5E',
      leafTone: '#96A67A',
      identity: '나는 매일 몸을 움직이는 사람이다',
      unit: '분',
      base: [2, 5, 10, 20, 30],
      actions: [
        '2분 걷기',
        '5분 걷기',
        '10분 걷기',
        '20분 걷기',
        '30분 걷기'
      ],
      whens: ['저녁 식사 후', '저녁 식사 후', '저녁 식사 후', '저녁 식사 후', '주말 오전 9시'],
      wheres: ['집 근처에서', '집 근처에서', '집 근처에서', '집 근처에서', '집 근처에서'],
      signal: '저녁 식사를 마치고 현관에서 운동화를 신으면',
      environment: '운동화와 운동복을 현관에 꺼내 두기',
      envs: ['현관에 운동화와 운동복 꺼내 두기', '거실 바닥에 요가 매트 펼쳐 두기', '눈에 보이는 곳에 물병 채워 두기'],
      minSuccess: '2분 걷기',
      prep: ['운동복 꺼내 두기', '운동화 현관에 두기', '물병 채워 두기']
    },
    saving: {
      key: 'saving',
      label: '저축',
      ruleTitle: '매일 저축하기',
      tree: '풍요의 나무',
      tone: '#8C8A5F',
      leafTone: '#A7A479',
      identity: '나는 매일 미래를 준비하는 사람이다',
      unit: '원',
      // 금액은 모두 '오늘 하루' 기준. 월간 목표는 30으로 나눠 하루 금액으로 바꾼다.
      base: [1000, 3000, 10000, 30000],
      mins: [2, 5, 10, 15, 20],
      actions: [
        '하루 1,000원 저축하기',
        '하루 3,000원 저축하기',
        '하루 10,000원 저축하기',
        '하루 30,000원 저축하기',
        '하루 67,000원 저축하기'
      ],
      whens: ['아침 커피 마신 직후', '아침 커피 마신 직후', '아침 커피 마신 직후', '아침 커피 마신 직후', '매일 아침 9시'],
      wheres: ['주방 식탁에서', '주방 식탁에서', '주방 식탁에서', '주방 식탁에서', '휴대폰 금융 앱에서'],
      signal: '아침 커피를 마시며 금융 앱을 열면',
      environment: '금융 앱을 첫 화면에 두기',
      envs: ['금융 앱을 휴대폰 첫 화면에 두기', '지갑에 오늘 쓸 현금만 넣어 두기', '식탁 위에 가계부 노트 놓아 두기'],
      minSuccess: '하루 1,000원 저축하기',
      prep: ['내일 쓸 돈 한도 정해 두기', '금융 앱 알림 켜 두기', '통장 잔액 확인하기']
    },
    diet: {
      key: 'diet',
      label: '체중 관리',
      ruleTitle: '체중 관리',
      tree: '건강의 나무',
      tone: '#6F8B6C',
      leafTone: '#8DA98A',
      identity: '나는 가벼운 몸을 만드는 사람이다',
      unit: '분',
      base: [1, 5, 15, 30, 45],
      actions: [
        '식후 1분 걷기',
        '식후 5분 걷기',
        '식후 15분 걷기',
        '식후 30분 걷기',
        '식후 45분 걷기'
      ],
      whens: ['아침 7시 기상 직후', '아침 7시 기상 직후', '아침 7시 기상 직후', '아침 7시 기상 직후', '매일 저녁 7시'],
      wheres: ['욕실 체중계 앞에서', '욕실 체중계 앞에서', '욕실 체중계 앞에서', '욕실 체중계 앞에서', '동네 공원에서'],
      signal: '아침에 일어나 화장실에서 체중계에 올라가면',
      environment: '체중계를 욕실 눈에 띄는 자리에 두고, 간식은 보이지 않는 곳에 넣어 두기',
      envs: ['욕실 체중계를 눈에 띄는 곳에 두기', '간식은 보이지 않는 곳에 넣어 두기', '식탁 위에 물병과 채소 접시 두기'],
      minSuccess: '식후 1분 걷기',
      prep: ['내일 아침 메뉴 정해 두기', '물병 채워 냉장고 앞에 두기', '운동화 현관에 꺼내 두기']
    },
    wake: {
      key: 'wake',
      label: '기상·수면',
      ruleTitle: '일찍 일어난다',
      tree: '하루의 나무',
      tone: '#8A8460',
      leafTone: '#A8A17C',
      identity: '나는 매일 아침을 여는 사람이다',
      unit: '분',
      base: [2, 5, 10, 15, 20, 30],
      /* v20261226-50: '기본 베이스를 동일하게 두고 시간만 당긴다' — 기상은 10분 간격 6단계입니다.
         행동은 6단계 모두 '알람에 거실 나와 물 한 잔 마시고 기상' 하나로 같고,
         알람 시각만 목표 기상 시각(여기서는 오전 6시)에서 6시 50분 → 6시 40분 → 6시 30분 → 6시 20분 → 6시 10분 → 6시로 당겨집니다.
         전날 밤 '11시 전에 잠들기 · 핸드폰 멀리 두기'는 3/3 환경 세팅(envs)·전날 밤 준비(prep) 예시로 옮겼습니다.
         로컬 템플릿은 store.js wakeActions(goalText)가 목표 시각에서 같은 사다리(50·40·30·20·10·0분 뒤 → 목표 시각·6단계)를 만듭니다. */
      actions: [
        '6시 50분 알람에 거실 나와 물 한 잔 마시고 기상',
        '6시 40분 알람에 거실 나와 물 한 잔 마시고 기상',
        '6시 30분 알람에 거실 나와 물 한 잔 마시고 기상',
        '6시 20분 알람에 거실 나와 물 한 잔 마시고 기상',
        '6시 10분 알람에 거실 나와 물 한 잔 마시고 기상',
        '6시 알람에 거실 나와 물 한 잔 마시고 기상'
      ],
      whens: ['아침 6시 50분 알람이 울리면', '아침 6시 40분 알람이 울리면', '아침 6시 30분 알람이 울리면', '아침 6시 20분 알람이 울리면', '아침 6시 10분 알람이 울리면', '아침 6시 알람이 울리면'],
      wheres: ['거실 정수기 앞에서', '거실 정수기 앞에서', '거실 정수기 앞에서', '거실 정수기 앞에서', '거실 정수기 앞에서', '거실 정수기 앞에서'],
      signal: '아침 알람이 울려 침대에서 나오면',
      environment: '11시 전에 잠들고 핸드폰은 멀리 두기',
      envs: ['11시 전에 잠들기', '핸드폰 멀리 두기', '아침에 마실 물컵을 거실 정수기 옆에 두기'],
      minSuccess: '6시 50분 알람에 거실 나와 물 한 잔 마시고 기상',
      prep: ['11시 전에 잠들기', '핸드폰 멀리 두기', '아침에 마실 물컵 준비해 두기']
    },
    water: {
      key: 'water',
      label: '물 마시기',
      ruleTitle: '물 마시기',
      tree: '활력의 나무',
      tone: '#5F8890',
      leafTone: '#7FA6AD',
      identity: '나는 매일 물을 마시는 사람이다',
      unit: '잔',
      base: [1, 2, 4, 6, 8],
      mins: [1, 2, 3, 4, 5],
      actions: [
        '물 1잔 마시기',
        '물 2잔 마시기',
        '물 4잔 마시기',
        '물 6잔 마시기',
        '물 8잔 마시기'
      ],
      whens: ['아침 기상 직후', '아침 기상 직후', '아침 기상 직후', '아침 기상 직후', '매 시간 정각마다'],
      wheres: ['주방 싱크대 앞에서', '주방 싱크대 앞에서', '주방 싱크대 앞에서', '주방 싱크대 앞에서', '집·사무실 물병에서'],
      signal: '아침 세수하고 주방에 들어서면',
      environment: '물병을 책상 위 눈에 보이는 자리에 두기',
      envs: ['책상 위 눈에 보이는 곳에 물병 두기', '휴대폰에 물 마실 알림 맞춰 두기', '자주 지나는 곳에 컵 하나 놓아 두기'],
      minSuccess: '물 1잔 마시기',
      prep: ['물병 씻어 물 채워 두기', '책상 위 물병 자리 정하기', '휴대폰에 물 마실 알림 맞춰 두기']
    },
    writing: {
      key: 'writing',
      label: '글쓰기·기록',
      ruleTitle: '글쓰기·기록',
      tree: '기록의 나무',
      tone: '#6F7B8C',
      leafTone: '#8C97A6',
      identity: '나는 매일 기록하는 사람이다',
      unit: '분',
      base: [1, 3, 10, 20, 30],
      actions: [
        '노트 펼쳐 1분 일기 쓰기',
        '노트 펼쳐 3분 일기 쓰기',
        '노트 펼쳐 10분 일기 쓰기',
        '노트 펼쳐 20분 일기 쓰기',
        '노트 펼쳐 30분 일기 쓰기'
      ],
      whens: ['잠자리에 들기 전 밤 10시', '잠자리에 들기 전 밤 10시', '잠자리에 들기 전 밤 10시', '잠자리에 들기 전 밤 10시', '주말 오전 10시'],
      wheres: ['침대 옆 협탁에서', '침대 옆 협탁에서', '침대 옆 협탁에서', '침대 옆 협탁에서', '도서관 열람실에서'],
      signal: '잠자리에 들기 전 노트를 펼치면',
      environment: '책상 위에 노트와 펜을 펼쳐 두기',
      envs: ['책상 위에 노트와 펜 펼쳐 두기', '베개 옆에 메모지와 펜 놓아 두기', '휴대폰 메모 앱을 첫 화면에 두기'],
      minSuccess: '노트 펼쳐 1분 일기 쓰기',
      prep: ['노트와 펜 펼쳐 두기', '내일 쓸 주제 한 줄 적어 두기', '휴대폰 무음으로 두기']
    },
    tidy: {
      key: 'tidy',
      label: '정리·청소',
      ruleTitle: '정리·청소',
      tree: '정돈의 나무',
      tone: '#877B6C',
      leafTone: '#A3988B',
      identity: '나는 매일 가볍게 정돈하는 사람이다',
      unit: '개',
      base: [1, 3, 5, 10, 15],
      mins: [2, 3, 5, 8, 10],
      actions: [
        '보이는 물건 1개 제자리에 두기',
        '보이는 물건 3개 제자리에 두기',
        '보이는 물건 5개 제자리에 두기',
        '보이는 물건 10개 제자리에 두기',
        '보이는 물건 15개 제자리에 두기'
      ],
      whens: ['저녁 설거지 마친 직후', '저녁 설거지 마친 직후', '저녁 설거지 마친 직후', '저녁 설거지 마친 직후', '주말 오전 10시'],
      wheres: ['집 안에서', '집 안에서', '집 안에서', '집 안에서', '집 안에서'],
      signal: '저녁 설거지를 마치고 주방에 서면',
      environment: '버릴 봉투와 정리 바구니를 한 곳에 두기',
      envs: ['버릴 봉투와 정리 바구니 한 곳에 두기', '물건 쌓이는 자리에 바구니 하나 두기', '현관에 신발 정리 자리 표시해 두기'],
      minSuccess: '보이는 물건 1개 제자리에 두기',
      prep: ['버릴 봉투 꺼내 두기', '정리할 바구니 하나 꺼내 두기', '내일 치울 물건 표시해 두기']
    },
    meditation: {
      key: 'meditation',
      label: '명상',
      ruleTitle: '명상',
      tree: '평온의 나무',
      tone: '#66807A',
      leafTone: '#829B95',
      identity: '나는 매일 마음을 돌보는 사람이다',
      unit: '분',
      base: [1, 2, 5, 10, 15],
      actions: [
        '호흡 세며 1분 명상하기',
        '호흡 세며 2분 명상하기',
        '호흡 세며 5분 명상하기',
        '호흡 세며 10분 명상하기',
        '호흡 세며 15분 명상하기'
      ],
      whens: ['아침 기상 후 물 한 잔 마시고', '아침 기상 후 물 한 잔 마시고', '아침 기상 후 물 한 잔 마시고', '아침 기상 후 물 한 잔 마시고', '주말 오전 8시'],
      wheres: ['거실 소파에 앉아서', '거실 소파에 앉아서', '거실 소파에 앉아서', '거실 소파에 앉아서', '조용한 공원 벤치에서'],
      signal: '아침 물 한 잔을 마신 뒤 소파에 앉으면',
      environment: '소파 위에 방석과 타이머를 두기',
      envs: ['거실 소파 위에 방석과 타이머 두기', '휴대폰 무음 모드를 미리 맞춰 두기', '창가 조용한 자리에 방석 놓아 두기'],
      minSuccess: '호흡 세며 1분 명상하기',
      prep: ['방석 자리 정리하기', '타이머 5분 맞춰 두기', '휴대폰 무음으로 두기']
    },
    growth: {
      key: 'growth',
      label: '자기 성장',
      ruleTitle: '자기 성장',
      tree: '성장의 나무',
      tone: '#708060',
      leafTone: '#8D9C7B',
      identity: '나는 매일 조금씩 성장하는 사람이다',
      unit: '분',
      base: [1, 2, 5, 10, 15],
      actions: [
        '노트 펼쳐 1분 배움 기록하기',
        '노트 펼쳐 2분 배움 기록하기',
        '노트 펼쳐 5분 배움 기록하기',
        '노트 펼쳐 10분 배움 기록하기',
        '노트 펼쳐 15분 배움 기록하기'
      ],
      whens: ['하루 마무리 저녁 9시', '하루 마무리 저녁 9시', '하루 마무리 저녁 9시', '하루 마무리 저녁 9시', '일요일 저녁 8시'],
      wheres: ['집 책상에서', '집 책상에서', '집 책상에서', '집 책상에서', '집 책상에서'],
      signal: '하루를 마무리하며 휴대폰을 내려놓으면',
      environment: '책상 위에 노트와 펜을 펼쳐 두기',
      envs: ['책상 위에 노트와 펜 펼쳐 두기', '배움 기록 앱을 첫 화면에 두기', '잠들기 전 자리에 회고 노트 두기'],
      minSuccess: '노트 펼쳐 1분 배움 기록하기',
      prep: ['노트와 펜 펼쳐 두기', '내일 할 일 한 줄 적어 두기', '휴대폰 충전 자리 옮겨 두기']
    }
  };

  /* 6 palettes — 습관을 바꾸면 화면 전체(배경 틴트·상단·활성 칩·카드 글로우·버튼·진행 바)가
     한눈에 달라지도록, 배경은 연한 틴트 + 포인트는 진하게 짝을 맞췄습니다. */
  var THEMES = [
    {
      key: 'sage', name: '세이지 그린',
      vars: { '--sage': '#3E6B45', '--sage-deep': '#28482D', '--sage-soft': '#E1EEDC', '--sage-line': '#C8DCC2', '--butter': '#E4CE8E', '--butter-soft': '#F6EDD5', '--ivory': '#F2F7EE', '--paper': '#FCFEFA', '--glow': '#FBFDF6', '--halo': 'rgba(62,107,69,.16)', '--line': '#D7E4CF', '--line-soft': '#E8F0E2', '--page-bg': '#E5EEDF', '--tabbar': 'rgba(242,247,238,.95)' }
    },
    {
      key: 'sand', name: '더스티 로즈',
      vars: { '--sage': '#A8566A', '--sage-deep': '#7B3A4B', '--sage-soft': '#FADDE3', '--sage-line': '#F0C3CD', '--butter': '#E3C79A', '--butter-soft': '#F9EEDB', '--ivory': '#FDF0F2', '--paper': '#FFFBFB', '--glow': '#FFF8F9', '--halo': 'rgba(168,86,106,.15)', '--line': '#F0D6DC', '--line-soft': '#F9E7EB', '--page-bg': '#F6DFE3', '--tabbar': 'rgba(253,240,242,.95)' }
    },
    {
      /* 붉은·핑크 계열(더스티 로즈)과 겹치지 않도록 코랄을 빼고 중성 차콜 모노톤으로.
         키('clay')는 저장된 습관 데이터 호환을 위해 그대로 둡니다. */
      key: 'clay', name: '차콜 그레이',
      vars: { '--sage': '#3A3D42', '--sage-deep': '#23262B', '--sage-soft': '#E6E9EE', '--sage-line': '#D0D5DD', '--butter': '#AEB6C2', '--butter-soft': '#EAEDF2', '--ivory': '#F4F6F9', '--paper': '#FDFDFE', '--glow': '#FAFBFD', '--halo': 'rgba(58,61,66,.15)', '--line': '#DCE0E7', '--line-soft': '#EBEEF3', '--page-bg': '#F0F2F5', '--tabbar': 'rgba(244,246,249,.95)' }
    },
    {
      key: 'mist', name: '오션 블루',
      vars: { '--sage': '#2F6488', '--sage-deep': '#1E4763', '--sage-soft': '#DCEAF5', '--sage-line': '#BDD7EA', '--butter': '#E0C87F', '--butter-soft': '#F6EFD8', '--ivory': '#EDF4FA', '--paper': '#FAFDFF', '--glow': '#F7FBFE', '--halo': 'rgba(47,100,136,.17)', '--line': '#D1E1EE', '--line-soft': '#E5EFF7', '--page-bg': '#DDE9F4', '--tabbar': 'rgba(237,244,250,.95)' }
    },
    {
      key: 'lavender', name: '라벤더 모브',
      vars: { '--sage': '#6E4E9B', '--sage-deep': '#4C3472', '--sage-soft': '#EBE2F7', '--sage-line': '#D6C7EB', '--butter': '#E7C3A6', '--butter-soft': '#F9EBDD', '--ivory': '#F4F0FB', '--paper': '#FDFBFF', '--glow': '#FBF8FF', '--halo': 'rgba(110,78,155,.17)', '--line': '#DED3EE', '--line-soft': '#EDE7F7', '--page-bg': '#E8E1F4', '--tabbar': 'rgba(244,240,251,.95)' }
    },
    {
      key: 'olive', name: '웜 앰버',
      vars: { '--sage': '#8A6B16', '--sage-deep': '#614A0C', '--sage-soft': '#F6ECCB', '--sage-line': '#E7D6A4', '--butter': '#C98A2E', '--butter-soft': '#F8E7C3', '--ivory': '#FBF6E4', '--paper': '#FFFDF4', '--glow': '#FEFBF0', '--halo': 'rgba(154,123,34,.17)', '--line': '#EAE0BF', '--line-soft': '#F5EDD6', '--page-bg': '#F2EACF', '--tabbar': 'rgba(251,246,228,.95)' }
    }
  ];

  /* v20261226-51: 기상 알람 특화 앱 — 온보딩 1/3 목표 칩은 기상 목표만 남깁니다.
     v20261226-53: 칩 문구를 짧게 — '아침 6시' ~ '아침 8시' (시각 파싱은 '아침 N시 [M분]' 그대로 읽습니다). */
  var CHIPS = [
    '아침 6시',
    '아침 6시 30분',
    '아침 7시',
    '아침 7시 30분',
    '아침 8시'
  ];

  var REASONS = [
    { key: 'oversleep', label: '늦잠을 잤어요.', solution: '시작 신호를 알람 직후로 옮기고, 전날 밤에 교재와 옷을 미리 꺼내 두세요. 아침의 결정을 하나 줄이는 것이 가장 확실한 방법이에요.' },
    { key: 'time', label: '시간이 부족했어요.', solution: '시간이 없는 날을 위해 「최소 성공 기준 (1단계)」만 지키는 날을 정해 두세요. 2분은 이동 중에도 가능합니다. 크기를 줄이는 건 실패가 아니라 전략이에요.' },
    { key: 'forgot', label: '깜빡했어요.', solution: '기억에 맡기지 말고 눈에 보이게 만드세요. 전날 밤 준비 체크리스트에 준비물을 올리고, 시작 신호를 이미 하던 행동에 붙여 보세요.' },
    { key: 'hard', label: '너무 어려웠어요.', solution: '어려움이 두 번 이상 반복되면 크기가 큰 신호예요. 한 단계 낮춰서 「해낼 수 있는 크기」로 돌아가면 리듬이 다시 살아납니다.' },
    { key: 'will', label: '의욕이 없었어요.', solution: '의욕은 시작한 뒤에 따라옵니다. 오늘은 결과가 아니라 「2분만 앉기」를 목표로 삼아 보세요. 시작만 하면 대부분 그대로 이어집니다.' },
    { key: 'sick', label: '몸이 좋지 않았어요.', solution: '쉬는 것도 계획의 일부예요. 오늘은 휴식으로 기록하고, 내일은 최소 성공 기준 (1단계)만 채워 리듬을 끊지 않으면 됩니다.' },
    { key: 'etc', label: '기타 (직접 입력)', solution: '적어 주신 이유를 기준으로 크기와 신호를 다시 맞춰 볼게요. 한 번의 빗나감은 데이터일 뿐, 평가가 아닙니다.' }
  ];

  var REASON_SOLUTION_ETC = '그 이유가 반복된다면, 하루 중 가장 여유로운 시간대로 시작 신호를 옮기고 습관 크기를 한 단계 낮춰 보세요. 작게라도 다시 시작하는 쪽이 계획을 지키는 것보다 오래갑니다.';

  var DIFFICULTY = [
    { key: 'easy', label: '아주 쉬웠어요.', short: '가뿐해요', desc: '여유가 있었어요' },
    { key: 'ok', label: '적당했어요.', short: '딱 좋아요', desc: '딱 맞는 크기였어요' },
    { key: 'hard', label: '조금 어려웠어요.', short: '좀 버거워요', desc: '다음엔 조절이 필요해요' }
  ];

  var STAGE_NAMES = ['씨앗', '새싹', '어린나무', '큰 나무', '꽃나무', '아침나무'];

  /* 열매 기부 테마 — 실제 송금이 아니라 앱 안에서 남기는 기부 약속입니다. */
  var DONATION_THEMES = [
    { key: 'tree', label: '나무 심기', line: '숲에 나무 한 그루' },
    { key: 'learn', label: '아이들 배움', line: '아이 책 한 권' },
    { key: 'meal', label: '따뜻한 한 끼', line: '따뜻한 식사 한 끼' }
  ];

  var I18N = {
    ko: {
      today: '오늘', growth: '성장', coach: 'AI 코치', group: '모임',
      settings: '설정', close: '닫기', save: '저장', cancel: '취소',
      todayLabel: '오늘의 작은 행동', expected: '예상', days: '일', thisWeek: '이번 주',
      done: '완료했어요!', partial: '조금만 했어요.', missed: '오늘은 못 했어요.',
      questClear: '작은 성공 클리어!', questStart: '🌱 습관 시작!', quest: '습관',
      finalGoal: '최종 목표', identity: '내가 되고 싶은 사람', slogan: '작은 행동이 만드는 새로운 나.',
      garden: '나의 성장 정원', records: '성장 기록', report: '이번 주 리포트',
      evening: '전날 밤 준비', eveningTitle: '내일의 작은 성공을 준비해요.',
      addHabit: '새 습관', edit: '수정', delete: '삭제',
      level: '단계'
    },
    en: {
      today: 'Today', growth: 'Growth', coach: 'AI Coach', group: 'Group',
      settings: 'Settings', close: 'Close', save: 'Save', cancel: 'Cancel',
      todayLabel: "Today's tiny action", expected: 'About', days: 'days', thisWeek: 'This week',
      done: 'Done!', partial: 'Just a little.', missed: 'Not today.',
      questClear: 'Clear the small win!', questStart: '🌱 Start habit!', quest: 'Habit',
      finalGoal: 'Final goal', identity: 'Who I want to be', slogan: 'Small actions make a new me.',
      garden: 'My growth garden', records: 'Growth record', report: 'Weekly report',
      evening: 'Night before', eveningTitle: "Let's prepare tomorrow's small win.",
      addHabit: 'New habit', edit: 'Edit', delete: 'Delete',
      level: 'Level'
    }
  };

  return {
    APP: { name: '아침나무', slogan: '작은 행동이 만드는 새로운 나.', motto: '66일간 아침나무 키우기', version: '20261226-53' },
    TYPES: TYPES,
    THEMES: THEMES,
    CHIPS: CHIPS,
    DONATION_THEMES: DONATION_THEMES,
    REASONS: REASONS,
    REASON_SOLUTION_ETC: REASON_SOLUTION_ETC,
    DIFFICULTY: DIFFICULTY,
    STAGE_NAMES: STAGE_NAMES,
    I18N: I18N
  };
})();
