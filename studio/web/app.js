const stockEffects = [
  'Off', 'Wave', 'Colour Cloud', 'Vortex', 'Mix Colour', 'Breathe',
  'Light', 'Slowly Off', 'Stone', 'Laser', 'Starry', 'Flowers Open',
  'Traverse', 'Wave Bar', 'Meteor', 'Rain', 'Scan', 'Trigger Colour',
  'Center Spread'
];

const githubDigits = {
  '0': ['111', '101', '101', '101', '111'],
  '1': ['010', '110', '010', '010', '111'],
  '2': ['111', '001', '111', '100', '111'],
  '3': ['111', '001', '111', '001', '111'],
  '4': ['101', '101', '111', '001', '001'],
  '5': ['111', '100', '111', '001', '111'],
  '6': ['111', '100', '111', '101', '111'],
  '7': ['111', '001', '010', '010', '010'],
  '8': ['111', '101', '111', '101', '111'],
  '9': ['111', '101', '111', '001', '111']
};

const githubDisplayRows = [
  [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
  [16, 17, 18, 19, 20, 21, 22, 23, 24, 25],
  [31, 32, 33, 34, 35, 36, 37, 38, 39, 40],
  [45, 46, 47, 48, 49, 50, 51, 52, 53, 54],
  [61, 62, 63, 64, 65, 66, 67, 68, 69, 70]
];


const githubWeekRows = [
  [1, 2, 3, 4, 5, 6, 7],
  [16, 17, 18, 19, 20, 21, 22],
  [31, 32, 33, 34, 35, 36, 37],
  [45, 46, 47, 48, 49, 50, 51],
  [61, 62, 63, 64, 65, 66, 67]
];
const githubWeekdayLabels = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс'];

const keyboardRows = [
  [
    key('Esc', 0), key('F1', 1), key('F2', 2), key('F3', 3), key('F4', 4),
    key('F5', 5), key('F6', 6), key('F7', 7), key('F8', 8), key('F9', 9),
    key('F10', 10), key('F11', 11), key('F12', 12), key('Del', 13), key('Home', 14)
  ],
  [
    key('`', 15), key('1', 16), key('2', 17), key('3', 18), key('4', 19),
    key('5', 20), key('6', 21), key('7', 22), key('8', 23), key('9', 24),
    key('0', 25), key('-', 26), key('=', 27), key('Backspace', 28, 2), key('End', 29)
  ],
  [
    key('Tab', 30, 1.5), key('Q', 31), key('W', 32), key('E', 33), key('R', 34),
    key('T', 35), key('Y', 36), key('U', 37), key('I', 38), key('O', 39),
    key('P', 40), key('[', 41), key(']', 42), key('\\', 43, 1.5)
  ],
  [
    key('Caps', 44, 1.8), key('A', 45), key('S', 46), key('D', 47), key('F', 48),
    key('G', 49), key('H', 50), key('J', 51), key('K', 52), key('L', 53),
    key(';', 54), key("'", 55), key('Enter', 56, 2.2), key('PgUp', 57), key('PgDn', 58)
  ],
  [
    key('Shift', 59, 2.3), key('Z', 61), key('X', 62), key('C', 63), key('V', 64),
    key('B', 65), key('N', 66), key('M', 67), key(',', 68), key('.', 69),
    key('/', 70), key('Shift', 71, 2.4), key('↑', 72)
  ],
  [
    key('Ctrl', 73, 1.3), key('Cmd', 74, 1.3), key('Opt', 75, 1.3),
    key('Space', 76, 6), key('Cmd', 77, 1.3), key('Fn', 78, 1.3),
    key('Ctrl', 79, 1.3), key('←', 80), key('↓', 81), key('→', 82)
  ]
];

function key(label, position, width = 1) {
  return { label, position, width };
}

const state = {
  mode: null,
  capabilities: {},
  color: '#7C3AED',
  brightness: 7,
  effect: 1,
  speed: 2,
  powered: true,
  osMode: 'macos',
  githubLive: false,
  paint: {},
  animation: null
};

const $ = selector => document.querySelector(selector);
const $$ = selector => [...document.querySelectorAll(selector)];

function toast(message) {
  const element = $('#toast');
  element.textContent = message;
  element.classList.add('show');
  clearTimeout(element.timer);
  element.timer = setTimeout(() => element.classList.remove('show'), 2800);
}

function buildKeyboard(selector, editable = false) {
  const keyboard = $(selector);
  keyboard.innerHTML = '';
  keyboardRows.forEach(rowDefinition => {
    const row = document.createElement('div');
    row.className = 'key-row';
    rowDefinition.forEach(definition => {
      const element = document.createElement('div');
      element.className = 'key';
      element.textContent = definition.label;
      element.dataset.position = definition.position;
      element.style.flexGrow = definition.width;
      element.style.flexBasis = `${definition.width * 42}px`;
      if (editable) {
        element.addEventListener('pointerdown', event => {
          event.preventDefault();
          paintKey(element);
        });
        element.addEventListener('pointerenter', event => {
          if (event.buttons) paintKey(element);
        });
      }
      row.appendChild(element);
    });
    keyboard.appendChild(row);
  });
}

function paintKey(element, color = $('#paintColor').value) {
  element.style.background = color;
  state.paint[element.dataset.position] = color;
}

function renderEffects() {
  const container = $('#effects');
  container.innerHTML = '';
  stockEffects.forEach((name, index) => {
    const button = document.createElement('button');
    button.className = `effect${index === state.effect ? ' active' : ''}`;
    button.textContent = `${index}. ${name}`;
    button.onclick = () => {
      state.effect = index;
      renderEffects();
      updateDevicePreview();
      $('#effectLabel').textContent = name;
    };
    container.appendChild(button);
  });
}

function updateDevicePreview() {
  const color = state.effect === 0 && state.mode === 'stock' ? '#20232a' : state.color;
  $$('#deviceKeyboard .key').forEach((element, index) => {
    element.style.background = color;
    element.style.opacity = String(0.28 + state.brightness / (state.mode === 'zmk' ? 340 : 13));
    element.style.filter = 'none';
    if (state.mode === 'stock' && [1, 2, 3, 4, 9, 10, 14, 15, 16].includes(state.effect)) {
      element.style.filter = `hue-rotate(${index * 11}deg)`;
    }
  });
}

async function api(path, data) {
  const response = await fetch(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || 'Request failed');
  return result;
}

function updateOsModeUi(mode, enabled = true) {
  state.osMode = mode === 'windows' ? 'windows' : 'macos';
  const mac = $('#modeMac');
  const windows = $('#modeWindows');
  mac.classList.toggle('active', state.osMode === 'macos');
  windows.classList.toggle('active', state.osMode === 'windows');
  mac.disabled = !enabled;
  windows.disabled = !enabled;
  $('#osModeStatus').textContent = state.osMode === 'macos'
    ? 'macOS · Command / Option'
    : 'Windows · Win / Alt';
}

async function setOsMode(mode) {
  const mac = $('#modeMac');
  const windows = $('#modeWindows');
  mac.disabled = true;
  windows.disabled = true;
  try {
    const result = await api('/api/os-mode', { mode });
    updateOsModeUi(result.mode, true);
    toast(result.mode === 'macos' ? 'macOS mode enabled' : 'Windows mode enabled');
  } catch (error) {
    updateOsModeUi(state.osMode, true);
    toast(error.message);
  }
}

function setFirmwareUi(mode, capabilities) {
  state.mode = mode;
  state.capabilities = capabilities;
  const zmk = mode === 'zmk';
  $$('.stock-only').forEach(element => element.classList.toggle('hidden', zmk));
  $$('.zmk-only').forEach(element => element.classList.toggle('hidden', !zmk));
  $('#firmwareMode').textContent = zmk ? 'Open ZMK · direct framebuffer' : 'Stock VIA firmware';

  const brightness = $('#brightness');
  brightness.max = zmk ? '255' : '9';
  if (zmk && Number(brightness.value) <= 9) brightness.value = '200';
  state.brightness = Number(brightness.value);
  $('#brightnessValue').textContent = state.brightness;

  const notice = $('#canvasNotice');
  if (capabilities.perKeyHardware) {
    notice.className = 'notice success';
    notice.innerHTML = '<b>Hardware mode ready</b><span>Every painted key is sent to the open firmware framebuffer.</span>';
    $('#sendCanvas').disabled = false;
    $('#playAnimation').disabled = false;
  } else {
    notice.className = 'notice warning';
    notice.innerHTML = '<b>Stock firmware</b><span>Painting is saved locally. Open firmware is required before sending individual keys.</span>';
    $('#sendCanvas').disabled = true;
    $('#playAnimation').disabled = true;
  }
}

async function loadStatus() {
  try {
    const response = await fetch('/api/status');
    const result = await response.json();
    if (!result.ok) throw new Error(result.error);
    setFirmwareUi(result.mode, result.capabilities);
    updateOsModeUi(result.device.osMode || 'macos', result.mode === 'zmk' && Boolean(result.capabilities.hostOSMode));
    $('#dot').style.background = '#22c55e';
    $('#connection').textContent = result.mode === 'zmk'
      ? `Connected · Open ZMK · ${result.device.keys} positions`
      : `Connected · VIA ${result.device.protocol}`;

    if (result.mode === 'stock') {
      state.brightness = result.device.brightness;
      state.speed = result.device.speed;
      state.effect = result.device.effect;
      $('#brightness').value = state.brightness;
      $('#speed').value = state.speed;
      $('#brightnessValue').textContent = state.brightness;
      $('#speedValue').textContent = state.speed;
      renderEffects();
    }
    updateDevicePreview();
  } catch (error) {
    setFirmwareUi('stock', {
      perKeyHardware: false,
      customFrameStreaming: false
    });
    $('#dot').style.background = '#ef4444';
    $('#connection').textContent = 'Keyboard unavailable';
    $('#firmwareMode').textContent = 'Receiver found, keyboard not responding';
    $('#applyGlobal').disabled = true;
    $('#power').disabled = true;
    $('#canvasNotice').className = 'notice warning';
    $('#canvasNotice').innerHTML = '<b>Keyboard unavailable</b><span>Wake the keyboard or switch it to wired mode, then reload the page.</span>';
    toast(error.message);
  }
}

function syncColor(value) {
  state.color = value.toUpperCase();
  $('#color').value = value;
  $('#hex').value = state.color;
  updateDevicePreview();
}

function githubLitPositions(count) {
  const shown = Math.max(0, Math.min(99, Number(count) || 0));
  const text = String(shown);
  const offsets = text.length === 1 ? [3] : [1, 6];
  const lit = new Set();
  [...text].forEach((digit, digitIndex) => {
    githubDigits[digit].forEach((pattern, rowIndex) => {
      [...pattern].forEach((enabled, columnIndex) => {
        if (enabled === '1') lit.add(githubDisplayRows[rowIndex][offsets[digitIndex] + columnIndex]);
      });
    });
  });
  return lit;
}

function renderGithubPreview(count) {
  const lit = githubLitPositions(count);
  $$('#githubKeyboard .key').forEach(element => {
    const position = Number(element.dataset.position);
    element.style.background = lit.has(position) ? '#39d353' : '#111319';
  });
  if (Number(count) > 99) {
    const overflow = $('#githubKeyboard .key[data-position="14"]');
    if (overflow) overflow.style.background = '#ffb830';
  }
  $('#githubPreviewLabel').textContent = `${Number(count) || 0} commits today`;
}

const githubLevelColors = {
  NONE: '#090A0D',
  FIRST_QUARTILE: '#002AB4',
  SECOND_QUARTILE: '#0096FF',
  THIRD_QUARTILE: '#FFBE00',
  FOURTH_QUARTILE: '#FFFFFF'
};

function githubFiveWeekGrid(days) {
  if (!Array.isArray(days) || !days.length) return [];
  const sorted = [...days].filter(day => day?.date).sort((a, b) => a.date.localeCompare(b.date));
  if (!sorted.length) return [];
  const byDate = new Map(sorted.map(day => [day.date, day]));
  const latest = new Date(`${sorted.at(-1).date}T12:00:00`);
  const mondayIndex = (latest.getDay() + 6) % 7;
  const start = new Date(latest);
  start.setDate(latest.getDate() - mondayIndex - 28);

  return Array.from({ length: 35 }, (_, index) => {
    const current = new Date(start);
    current.setDate(start.getDate() + index);
    const date = [
      current.getFullYear(),
      String(current.getMonth() + 1).padStart(2, '0'),
      String(current.getDate()).padStart(2, '0')
    ].join('-');
    return byDate.get(date) || {
      date,
      count: 0,
      level: 'NONE',
      future: current > latest
    };
  });
}

function formatShortDate(raw) {
  return new Date(`${raw}T12:00:00`).toLocaleDateString([], { day: 'numeric', month: 'short' });
}

function renderGithubHeatmapPreview(days) {
  const visible = githubFiveWeekGrid(days);
  const byPosition = new Map();
  visible.forEach((day, index) => {
    const week = Math.floor(index / 7);
    const weekday = index % 7;
    byPosition.set(githubWeekRows[week][weekday], { day, week, weekday });
  });

  $$('#githubKeyboard .key').forEach(element => {
    const mapped = byPosition.get(Number(element.dataset.position));
    element.classList.toggle('github-day-key', Boolean(mapped));
    element.classList.toggle('github-future-key', Boolean(mapped?.day.future));
    if (!mapped) {
      element.style.background = '#090A0D';
      element.style.opacity = '0.2';
      element.title = 'Not used in the five-week calendar';
      delete element.dataset.weekday;
      return;
    }
    element.style.background = githubLevelColors[mapped.day.level || 'NONE'];
    element.style.opacity = mapped.day.future ? '0.22' : '1';
    element.dataset.weekday = githubWeekdayLabels[mapped.weekday];
    element.title = `${githubWeekdayLabels[mapped.weekday]} ${mapped.day.date}: ${mapped.day.count} contribution${mapped.day.count === 1 ? '' : 's'}${mapped.day.future ? ' · future day' : ''}`;
  });

  const guide = $('#githubWeekGuide');
  guide.innerHTML = '';
  for (let week = 0; week < 5; week += 1) {
    const first = visible[week * 7];
    const last = visible[week * 7 + 6];
    if (!first || !last) continue;
    const row = document.createElement('div');
    row.className = `github-week-guide-row${week === 4 ? ' current' : ''}`;
    row.innerHTML = `<b>Ряд ${week + 1}${week === 4 ? ' · текущая' : ''}</b><span>${formatShortDate(first.date)} — ${formatShortDate(last.date)}</span>`;
    guide.appendChild(row);
  }

  if (visible.length) {
    $('#githubPreviewLabel').textContent = `5 weeks · ${visible[0].date} → ${visible.at(-1).date}`;
  }
}


function renderGithubCalendar(days) {
  const calendar = $('#githubCalendar');
  const months = $('#githubMonths');
  calendar.innerHTML = '';
  months.innerHTML = '';
  if (!Array.isArray(days) || !days.length) return;

  const firstDate = new Date(`${days[0].date}T12:00:00`);
  const firstSunday = new Date(firstDate);
  firstSunday.setDate(firstDate.getDate() - firstDate.getDay());
  let maxWeek = 0;
  const monthStarts = [];
  let lastMonth = -1;

  days.forEach(day => {
    const date = new Date(`${day.date}T12:00:00`);
    const week = Math.floor((date - firstSunday) / 604800000);
    const weekday = date.getDay();
    maxWeek = Math.max(maxWeek, week);
    const cell = document.createElement('button');
    cell.type = 'button';
    cell.className = 'github-day';
    cell.style.gridColumn = String(week + 1);
    cell.style.gridRow = String(weekday + 1);
    cell.style.background = githubLevelColors[day.level] || githubLevelColors.NONE;
    cell.title = `${day.date}: ${day.count} contribution${day.count === 1 ? '' : 's'}`;
    cell.setAttribute('aria-label', cell.title);
    calendar.appendChild(cell);

    if (date.getMonth() !== lastMonth && date.getDate() <= 7) {
      monthStarts.push({ week, label: date.toLocaleString([], { month: 'short' }) });
      lastMonth = date.getMonth();
    }
  });

  calendar.style.setProperty('--github-weeks', String(maxWeek + 1));
  months.style.setProperty('--github-weeks', String(maxWeek + 1));
  monthStarts.forEach(({ week, label }) => {
    const month = document.createElement('span');
    month.textContent = label;
    month.style.gridColumn = `${week + 1} / span 4`;
    months.appendChild(month);
  });
}

function renderGithubStatus(result) {
  const configured = Boolean(result.configured);
  state.githubLive = Boolean(result.live);
  const count = result.commitsToday;
  $('#githubCount').textContent = Number.isFinite(Number(count)) ? Number(count) : '—';
  $('#githubAccount').textContent = result.username ? `@${result.username}` : (configured ? 'Token configured' : 'Waiting for .env');
  const hardwareReady = configured && state.mode === 'zmk';
  $('#githubShow').disabled = !hardwareReady;
  $('#githubHeatmap').disabled = !hardwareReady;
  $('#githubLive').disabled = !hardwareReady || state.githubLive;
  $('#githubYear').disabled = !hardwareReady || state.githubLive;
  $('#githubStop').disabled = !state.githubLive;
  $('#githubLive').textContent = state.githubLive && result.displayMode === 'heatmap' ? 'Heatmap sync active' : 'Keep heatmap synced';
  $('#githubYear').textContent = state.githubLive && result.displayMode === 'year' ? 'Year playback active' : 'Play full year';

  const notice = $('#githubNotice');
  if (!configured) {
    notice.className = 'notice warning';
    notice.innerHTML = '<b>GitHub token not configured</b><span>Paste GITHUB_TOKEN into the local .env file, save it, then press Refresh.</span>';
  } else if (result.error) {
    notice.className = 'notice warning';
    notice.innerHTML = `<b>GitHub error</b><span>${escapeHtml(result.error)}</span>`;
  } else {
    notice.className = 'notice success';
    notice.innerHTML = `<b>${state.githubLive ? 'Live commit meter active' : 'GitHub connected'}</b><span>${result.pollSeconds || 300}s refresh interval · token stays local.</span>`;
  }

  if (result.updatedAt) {
    const updated = new Date(result.updatedAt).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    $('#githubMeta').textContent = `Updated ${updated}${result.rateRemaining == null ? '' : ` · API remaining ${result.rateRemaining}`}`;
  } else {
    $('#githubMeta').textContent = 'The token is read only by the local Python server and is never sent to the browser.';
  }
  if (count != null) renderGithubPreview(count);
  if (result.yearContributions != null) {
    $('#githubYearTotal').textContent = `${result.yearContributions} contributions in the last year`;
  }
  if (Array.isArray(result.days)) {
    renderGithubCalendar(result.days);
    renderGithubHeatmapPreview(result.days);
  }
}

async function loadGithubStatus(refresh = false) {
  try {
    const result = refresh
      ? await api('/api/github/refresh', {})
      : await fetch('/api/github/status').then(response => response.json());
    if (!result.ok) throw new Error(result.error || 'GitHub status failed');
    renderGithubStatus(result);
  } catch (error) {
    renderGithubStatus({ configured: true, error: error.message, live: false });
    toast(error.message);
  }
}

function setupTabs() {
  $$('.tab').forEach(button => {
    button.onclick = () => {
      $$('.tab,.panel').forEach(element => element.classList.remove('active'));
      button.classList.add('active');
      $(`#${button.dataset.tab}`).classList.add('active');
      if (button.dataset.tab === 'firmware') loadPreflight();
      if (button.dataset.tab === 'integrations') loadGithubStatus();
    };
  });
}

function hsl(hue, saturation = 90, lightness = 55) {
  return `hsl(${hue} ${saturation}% ${lightness}%)`;
}

function previewAnimation(type) {
  cancelAnimationFrame(state.animation);
  const keys = $$('#animationKeyboard .key');
  const base = $('#animColor').value;
  const speed = Number($('#animSpeed').value);
  const intensity = Number($('#animIntensity').value) / 100;
  const started = performance.now();

  function frame(timestamp) {
    const elapsed = timestamp - started;
    const phase = elapsed * speed / 900;
    keys.forEach((element, index) => {
      const position = Number(element.dataset.position);
      const x = index % 15;
      const y = Math.floor(index / 15);
      let background = '#111319';
      if (type === 'rainbow') background = hsl((position * 8 + phase * 50) % 360, 95, 50 * intensity);
      if (type === 'wave') background = `color-mix(in srgb, ${base} ${(10 + 80 * ((Math.sin(phase - x * .55 - y * .35) + 1) / 2)) * intensity}%, #111)`;
      if (type === 'pulse') background = `color-mix(in srgb, ${base} ${(18 + 75 * ((Math.sin(phase) + 1) / 2)) * intensity}%, #111)`;
      if (type === 'scanner') background = Math.abs((phase * 2.5) % 15 - x) < 1.4 ? base : '#111319';
      if (type === 'sparkle') background = Math.random() > .93 ? base : '#111319';
      if (type === 'rain') background = Math.sin(phase * 2 + y * 1.6 + x * .9) > .76 ? base : '#0d1114';
      if (type === 'fire') background = hsl(8 + Math.random() * 28, 100, (18 + (5 - y) * 7) * intensity);
      if (type === 'spiral') background = hsl((Math.atan2(y - 2.5, x - 7) * 57.3 + phase * 45 + 360) % 360, 90, 48 * intensity);
      element.style.background = background;
    });
    state.animation = requestAnimationFrame(frame);
  }
  state.animation = requestAnimationFrame(frame);
}

function configureAnimationControls(type) {
  $('#animColor').disabled = false;
  $('#animSpeed').disabled = false;
  $('#animSpeedValue').textContent = $('#animSpeed').value;
  $('#animationStatus').textContent = `${type} preview is ready.`;
}


function profiles() {
  return JSON.parse(localStorage.getItem('rainy75Profiles') || '[]');
}

function renderProfiles() {
  const container = $('#profileList');
  const items = profiles();
  container.innerHTML = items.length ? '' : '<span class="muted">No profiles yet.</span>';
  items.forEach((profile, index) => {
    const row = document.createElement('div');
    row.className = 'profile';
    row.innerHTML = `<div><b>${escapeHtml(profile.name)}</b><small>${stockEffects[profile.effect] || 'Solid'} · ${profile.color}</small></div><div class="profile-actions"><button class="ghost apply">Apply</button><button class="ghost remove">×</button></div>`;
    row.querySelector('.apply').onclick = async () => {
      Object.assign(state, profile);
      syncColor(profile.color);
      $('#brightness').value = profile.brightness;
      $('#speed').value = profile.speed;
      $('#brightnessValue').textContent = profile.brightness;
      $('#speedValue').textContent = profile.speed;
      renderEffects();
      try {
        await api('/api/global', profile);
        toast('Profile applied');
      } catch (error) {
        toast(error.message);
      }
    };
    row.querySelector('.remove').onclick = () => {
      const all = profiles();
      all.splice(index, 1);
      localStorage.setItem('rainy75Profiles', JSON.stringify(all));
      renderProfiles();
    };
    container.appendChild(row);
  });
}

function escapeHtml(value) {
  const element = document.createElement('div');
  element.textContent = value;
  return element.innerHTML;
}

function checkRow(label, value, detail = '') {
  return `<div class="check"><span class="check-icon ${value ? 'ok' : 'no'}">${value ? '✓' : '×'}</span><div><b>${label}</b>${detail ? `<small>${detail}</small>` : ''}</div></div>`;
}

async function loadPreflight() {
  const container = $('#preflight');
  container.innerHTML = '<span class="muted">Checking…</span>';
  try {
    const response = await fetch('/api/firmware/preflight');
    const result = await response.json();
    const p = result.preflight;
    container.innerHTML = [
      checkRow('Firmware source', p.source, `${p.branch || 'unknown'} · ${p.commit || 'no commit'}`),
      checkRow('Stock recovery image', p.stockBackup, p.stockBackup ? `${p.stockBackupBytes.toLocaleString()} bytes · ${p.stockBackupSha256.slice(0, 12)}…` : 'missing'),
      checkRow('ANSI firmware package', p.ansiBuild, p.ansiBuild ? `${p.ansiBuildSha256.slice(0, 12)}…` : 'not built yet'),
      checkRow('ISO firmware package', p.isoBuild, p.isoBuild ? `${p.isoBuildSha256.slice(0, 12)}…` : 'not built yet'),
      checkRow('OTA bridge image', p.bridgeBuild, p.bridgeBuild ? 'at least one verified bridge is ready' : 'not built yet'),
      checkRow('Docker build environment', p.dockerReady, p.dockerReady ? 'running' : 'not available'),
      checkRow('Keyboard in wired stock mode', p.usbMode === 'stock-wired', p.usbMode),
      checkRow('Flash gate', p.safeToFlash, p.safeToFlash ? 'all mandatory checks passed' : 'blocked until every required check passes')
    ].join('');
  } catch (error) {
    container.innerHTML = `<span class="muted">${escapeHtml(error.message)}</span>`;
  }
}

function init() {
  buildKeyboard('#deviceKeyboard');
  buildKeyboard('#canvasKeyboard', true);
  buildKeyboard('#animationKeyboard');
  buildKeyboard('#githubKeyboard');
  renderEffects();
  setupTabs();
  renderProfiles();
  loadStatus();
  loadGithubStatus();

  $('#color').oninput = event => syncColor(event.target.value);
  $('#hex').onchange = event => {
    if (/^#[0-9a-f]{6}$/i.test(event.target.value)) syncColor(event.target.value);
    else toast('Use #RRGGBB');
  };

  $('#brightness').oninput = event => {
    state.brightness = Number(event.target.value);
    $('#brightnessValue').textContent = state.brightness;
    updateDevicePreview();
  };
  $('#speed').oninput = event => {
    state.speed = Number(event.target.value);
    $('#speedValue').textContent = state.speed;
  };

  $('#applyGlobal').onclick = async () => {
    try {
      await api('/api/global', state);
      toast('Applied to Rainy75');
    } catch (error) {
      toast(error.message);
    }
  };

  $('#modeMac').onclick = () => setOsMode('macos');
  $('#modeWindows').onclick = () => setOsMode('windows');

  $('#power').onclick = async () => {
    state.powered = !state.powered;
    try {
      await api('/api/power', { on: state.powered });
      $('#power').textContent = state.powered ? 'Turn off' : 'Turn on';
      toast(state.powered ? 'RGB on' : 'RGB off');
    } catch (error) {
      state.powered = !state.powered;
      toast(error.message);
    }
  };

  $('#fill').onclick = () => $$('#canvasKeyboard .key').forEach(element => paintKey(element));
  $('#clear').onclick = () => $$('#canvasKeyboard .key').forEach(element => paintKey(element, '#000000'));
  $('#randomize').onclick = () => $$('#canvasKeyboard .key').forEach(element => paintKey(element, hsl(Math.random() * 360)));
  $('#gradient').onclick = () => $$('#canvasKeyboard .key').forEach((element, index) => paintKey(element, hsl(index * 5.5)));

  $('#sendCanvas').onclick = async () => {
    localStorage.setItem('rainy75Canvas', JSON.stringify(state.paint));
    try {
      await api('/api/per-key', { keys: state.paint });
      toast('Per-key design sent');
    } catch (error) {
      toast(error.message);
    }
  };

  $('#animSpeed').oninput = event => {
    $('#animSpeedValue').textContent = event.target.value;
    previewAnimation($('#animationType').value);
  };
  $('#animIntensity').oninput = event => {
    $('#animIntensityValue').textContent = `${event.target.value}%`;
    previewAnimation($('#animationType').value);
  };
  $('#animationType').onchange = event => { configureAnimationControls(event.target.value); previewAnimation(event.target.value); };
  $('#animColor').oninput = () => previewAnimation($('#animationType').value);

  $('#playAnimation').onclick = async () => {
    const payload = {
      kind: $('#animationType').value,
      color: $('#animColor').value,
      speed: Number($('#animSpeed').value),
      intensity: Number($('#animIntensity').value) / 100
    };
    previewAnimation(payload.kind);
    try {
      await api('/api/animation/start', payload);
      $('#animationStatus').textContent = `${payload.kind} is streaming to the keyboard.`;
      toast('Animation started');
    } catch (error) {
      toast(error.message);
    }
  };

  $('#stopAnimation').onclick = async () => {
    cancelAnimationFrame(state.animation);
    try {
      await api('/api/animation/stop', { restore: true });
      $('#animationStatus').textContent = 'Animation stopped; onboard effect restored.';
    } catch (error) {
      toast(error.message);
    }
  };

  $('#saveProfile').onclick = () => {
    const name = $('#profileName').value.trim() || `Profile ${profiles().length + 1}`;
    const all = profiles();
    all.push({
      name,
      color: state.color,
      brightness: state.brightness,
      effect: state.effect,
      speed: state.speed
    });
    localStorage.setItem('rainy75Profiles', JSON.stringify(all));
    $('#profileName').value = '';
    renderProfiles();
    toast('Profile saved');
  };

  $('#githubRefresh').onclick = () => loadGithubStatus(true);
  $('#githubShow').onclick = async () => {
    try {
      const result = await api('/api/github/display', { live: false, view: 'count' });
      renderGithubStatus(result);
      toast('Today count shown on keyboard');
    } catch (error) {
      toast(error.message);
    }
  };
  $('#githubHeatmap').onclick = async () => {
    try {
      const result = await api('/api/github/display', { live: false, view: 'heatmap' });
      renderGithubStatus(result);
      toast('Latest 5 calendar weeks shown on keyboard');
    } catch (error) {
      toast(error.message);
    }
  };
  $('#githubLive').onclick = async () => {
    try {
      const result = await api('/api/github/display', { live: true, view: 'heatmap' });
      renderGithubStatus(result);
      toast('GitHub heatmap sync started');
    } catch (error) {
      toast(error.message);
      loadGithubStatus();
    }
  };
  $('#githubYear').onclick = async () => {
    try {
      const result = await api('/api/github/display', { live: true, view: 'year' });
      renderGithubStatus(result);
      toast('Full-year playback started');
    } catch (error) {
      toast(error.message);
      loadGithubStatus();
    }
  };
  $('#githubStop').onclick = async () => {
    try {
      const result = await api('/api/github/stop', { restore: true });
      renderGithubStatus(result);
      toast('GitHub live sync stopped');
    } catch (error) {
      toast(error.message);
    }
  };

  $('#refreshPreflight').onclick = loadPreflight;

  const saved = JSON.parse(localStorage.getItem('rainy75Canvas') || '{}');
  Object.entries(saved).forEach(([position, color]) => {
    const element = $(`#canvasKeyboard .key[data-position="${position}"]`);
    if (element) paintKey(element, color);
  });
  configureAnimationControls('wave');
  previewAnimation('wave');
}

init();
