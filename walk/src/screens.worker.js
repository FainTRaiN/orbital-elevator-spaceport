/** Draws the station displays off the main thread: filling this much text takes longer than a frame has to spare. */
const F = '"Malgun Gothic", "Apple SD Gothic Neo", "Noto Sans KR", sans-serif';
const INK = '#dff1ff', DIM = '#6f8ea8', CY = '#4cc6ff', AM = '#ffb155', GR = '#5dffa0', BG = '#050a12';
const pad = (n) => String(n).padStart(2, '0');

const FLIGHTS = [
  ['E1', '메리디안', '달 게이트웨이', 0, '탑승 중', GR], ['E2', '오로라', '화성 궤도', 96, '정시', INK], ['B1', '아리랑', '저궤도 환승역', 14, '탑승 준비', AM], ['B2', '한라산', '라그랑주 L2', 41, '정시', INK],
  ['A04', '셔틀 27편', '제2 궤도 엘리베이터', 9, '탑승 중', GR], ['A11', '셔틀 31편', '고도 조정 작업장', 22, '정시', INK], ['D07', '셔틀 08편', '달 남극 기지', 53, '정시', INK], ['R1', '발사 레일', '소행성대 화물', 67, '충전 중', AM],
];

function text(c, s, x, y, size, col = INK, align = 'left', weight = 600) { c.font = `${weight} ${size}px ${F}`; c.fillStyle = col; c.textAlign = align; c.textBaseline = 'middle'; c.fillText(s, x, y); }
function frame(c, w, h, t) { const g = c.createLinearGradient(0, 0, 0, h); g.addColorStop(0, '#07111d'); g.addColorStop(1, BG); c.fillStyle = g; c.fillRect(0, 0, w, h); c.strokeStyle = 'rgba(76,198,255,.10)'; c.lineWidth = 1; for (let x = (t * 6) % 48; x < w; x += 48) { c.beginPath(); c.moveTo(x, 0); c.lineTo(x, h); c.stroke(); } }

const DRAW = {
  board(c, w, h, t, now) {
    frame(c, w, h, t); c.fillStyle = 'rgba(76,198,255,.10)'; c.fillRect(0, 0, w, 86); text(c, '출발', 34, 45, 46); text(c, 'DEPARTURES', 150, 49, 24, CY); text(c, `${pad(now.getHours())}:${pad(now.getMinutes())}:${pad(now.getSeconds())}`, w - 34, 45, 44, INK, 'right', 700);
    const X = [34, 210, 470, 1010, w - 34]; ['탑승구', '편명', '행선지', '출발', '상태'].forEach((s, i) => text(c, s, X[i], 112, 22, DIM, i === 4 ? 'right' : 'left', 500));
    FLIGHTS.forEach((f, i) => { const y = 158 + i * 47, d = new Date(now.getTime() + (f[3] + 7) * 60000); if (i % 2 === 0) { c.fillStyle = 'rgba(120,180,230,.055)'; c.fillRect(20, y - 23, w - 40, 46); } const blink = f[4] === '탑승 중' && Math.floor(t * 1.2) % 2 === 0; text(c, f[0], X[0], y, 32, AM, 'left', 700); text(c, f[1], X[1], y, 30); text(c, f[2], X[2], y, 30); text(c, `${pad(d.getHours())}:${pad(d.getMinutes())}`, X[3], y, 32, INK, 'left', 700); text(c, f[4], X[4], y, 30, blink ? '#fff' : f[5], 'right'); });
  },
  gates(c, w, h, t, now) {
    frame(c, w, h, t); text(c, '여객 부두 E', w / 2, 60, 52, INK, 'center', 700); text(c, `${pad(now.getHours())}:${pad(now.getMinutes())}`, w - 40, 60, 46, CY, 'right', 700);
    [[w * .75, 'E1', '메리디안호', '달 게이트웨이', '탑승 중', GR, '→'], [w * .25, 'E2', '오로라호', '화성 궤도 · 138일', '18:20 출발', AM, '←']].forEach(([x, g, n, d, s, col, a]) => { c.fillStyle = 'rgba(76,198,255,.07)'; c.fillRect(x - w * .22, 108, w * .44, h - 136); text(c, `${a} ${g}`, x, 172, 84, col, 'center', 800); text(c, n, x, 250, 44, INK, 'center'); text(c, d, x, 304, 32, DIM, 'center'); text(c, s, x, 356, 36, col, 'center'); });
  },
  film(c, w, h, t) {
    frame(c, w, h, t); const k = Math.floor(t / 9) % 3, f = Math.min(1, (t % 9) / 1.2, (9 - t % 9) / 1.2); c.globalAlpha = f; const S = [['인류가 놓은 가장 긴 다리', '적도에서 정지궤도까지 35,786 km'], ['지구에 단 두 개', '이 역은 그 첫 번째의 끝입니다'], ['사람이 상상하고, AI가 지었습니다', '제1우주공항 · ORBITAL ELEVATOR 01']][k]; c.strokeStyle = CY; c.lineWidth = 3; const cx = w / 2, y0 = h * .80;
    if (k === 0) { c.beginPath(); c.arc(cx, h * 1.62, h * .92, Math.PI * 1.22, Math.PI * 1.78); c.stroke(); c.beginPath(); c.moveTo(cx, h * .70); c.lineTo(cx, h * .10); c.stroke(); const q = h * (.70 - .58 * ((t * .16) % 1)); c.fillStyle = AM; c.fillRect(cx - 7, q, 14, 22); }
    else if (k === 1) { c.beginPath(); c.arc(cx, h * .34, h * .16, 0, 7); c.stroke(); for (const a of [-1.2, 1.4]) { c.beginPath(); c.moveTo(cx + Math.cos(a) * h * .16, h * .34 + Math.sin(a) * h * .16); c.lineTo(cx + Math.cos(a) * h * .30, h * .34 + Math.sin(a) * h * .30); c.stroke(); c.beginPath(); c.arc(cx + Math.cos(a) * h * .30, h * .34 + Math.sin(a) * h * .30, 8, 0, 7); c.fillStyle = AM; c.fill(); } }
    else { for (let i = 0; i < 3; i++) { c.beginPath(); c.ellipse(cx, h * .34, h * .24, h * (.06 + .06 * i) * (1 + .3 * Math.sin(t + i)), t * .4 + i, 0, 7); c.stroke(); } c.beginPath(); c.arc(cx, h * .34, h * .07, 0, 7); c.fillStyle = CY; c.fill(); }
    text(c, S[0], cx, y0 - 26, 58, INK, 'center', 700); text(c, S[1], cx, y0 + 40, 32, DIM, 'center'); c.globalAlpha = 1;
  },
  car(c, w, h, t) { frame(c, w, h, t); text(c, '승강차 01', 40, 52, 40, INK, 'left', 700); text(c, '제1우주공항 도착', w - 40, 52, 34, GR, 'right'); c.strokeStyle = 'rgba(255,255,255,.18)'; c.lineWidth = 8; c.beginPath(); c.moveTo(60, 190); c.lineTo(w - 60, 190); c.stroke(); c.strokeStyle = CY; c.beginPath(); c.moveTo(60, 190); c.lineTo(w - 60, 190); c.stroke(); [['지상', 0], ['저궤도 400 km', .16], ['중간역 17,900 km', .5], ['정지궤도 35,786 km', 1]].forEach(([s, u]) => { const x = 60 + (w - 120) * u; c.fillStyle = u === 1 ? GR : INK; c.beginPath(); c.arc(x, 190, 11, 0, 7); c.fill(); text(c, s, x, 238, 24, u === 1 ? GR : DIM, u === 0 ? 'left' : u === 1 ? 'right' : 'center'); }); text(c, '운행 시간 5일 4시간  ·  평균 시속 290 km', w / 2, 312, 30, DIM, 'center'); },
  scale(c, w, h, t) {
    frame(c, w, h, t); text(c, '정지궤도의 높이', 40, 56, 46, INK, 'left', 700); text(c, '지구와 역의 거리를 실제 비율로 그렸습니다', 40, 104, 26, DIM); const R = h * .20, cx = 70 + R, cy = h * .60, S = (w - 60 - cx) / (6378 + 35786), r = 6378 * S; const g = c.createRadialGradient(cx - r * .35, cy - r * .3, r * .1, cx, cy, r); g.addColorStop(0, '#5aa7e6'); g.addColorStop(.6, '#1d5fa8'); g.addColorStop(1, '#061a36'); c.fillStyle = g; c.beginPath(); c.arc(cx, cy, r, 0, 7); c.fill(); c.strokeStyle = CY; c.lineWidth = 3; c.beginPath(); c.moveTo(cx + r, cy); c.lineTo(w - 60, cy); c.stroke();
    [[400, '국제우주정거장 400 km', -1], [20200, '위성 항법 20,200 km', -1], [35786, '제1우주공항 35,786 km', 1]].forEach(([km, s, d]) => { const x = cx + (6378 + km) * S; c.fillStyle = km > 30000 ? AM : INK; c.beginPath(); c.arc(x, cy, km > 30000 ? 10 : 5, 0, 7); c.fill(); c.strokeStyle = 'rgba(200,230,255,.35)'; c.lineWidth = 1.5; c.beginPath(); c.moveTo(x, cy); c.lineTo(x, cy + d * 70); c.stroke(); text(c, s, km > 30000 ? x : x + 8, cy + d * 92, 26, km > 30000 ? AM : INK, km > 30000 ? 'right' : 'left'); }); const u = (t * .05) % 1; c.fillStyle = GR; c.fillRect(cx + r + (w - 60 - cx - r) * u - 8, cy - 5, 16, 10);
  },
  hangar(c, w, h, t) { frame(c, w, h, t); text(c, '격납고 10 · 셔틀 정비', 40, 54, 42, INK, 'left', 700); text(c, '재출발까지 02:14', w - 40, 54, 36, AM, 'right'); [['외피 점검', .92, GR], ['기관 세척', .66, CY], ['연료 주입', .38, AM], ['승무원 확인', .12, DIM]].forEach(([s, v, col], i) => { const y = 132 + i * 74, k = Math.min(1, v + .015 * Math.sin(t * .7 + i)); text(c, s, 40, y, 30); c.fillStyle = 'rgba(255,255,255,.09)'; c.fillRect(270, y - 13, w - 440, 26); c.fillStyle = col; c.fillRect(270, y - 13, (w - 440) * k, 26); text(c, `${Math.round(k * 100)}%`, w - 40, y, 32, INK, 'right', 700); }); },
  core(c, w, h, t) { frame(c, w, h, t); text(c, 'AI 코어 상태', 34, 48, 38, INK, 'left', 700); text(c, '안정', w - 34, 48, 38, GR, 'right', 700); [['테더 장력', '균형', 1.1], ['돌보는 사람', '41,206명', 1.7], ['운항 중인 배', '312척', 2.3]].forEach(([a, b, f], i) => { const y = 112 + i * 84; text(c, a, 34, y, 27, DIM); text(c, b, w - 34, y, 30, INK, 'right'); c.strokeStyle = CY; c.lineWidth = 2.5; c.beginPath(); for (let x = 0; x <= w - 68; x += 6) { const v = Math.sin(x * .03 * f + t * 2.2) * Math.sin(x * .011 + t * .7 + i) * 15; x ? c.lineTo(34 + x, y + 38 + v) : c.moveTo(34 + x, y + 38 + v); } c.stroke(); }); },
};

const sheets = [];
onmessage = ({ data: { id, kind, w, h, t } }) => {
  const c = (sheets[id] ??= new OffscreenCanvas(w, h).getContext('2d', { willReadFrequently: true })); DRAW[kind](c, w, h, t, new Date()); const px = new Uint8Array(c.getImageData(0, 0, w, h).data.buffer); postMessage({ id, px }, [px.buffer]);
};
