/**
 * ============================================================================
 * BUGANVILLA TOURS E.I.R.L. - JAVASCRIPT APPLICATION CONTROLLER
 * Architecture: SPA Router, Multi-Currency Engine, OTP Security & Backend API
 * ============================================================================
 */

const API_BASE = (window.location.protocol === 'file:' || ['5500', '3000', '8080'].includes(window.location.port))
  ? 'http://127.0.0.1:5050/api'
  : '/api';

const COMPANY = {
  name: 'Buganvilla Tours E.I.R.L.',
  phone: '+51 956 623 396',
  whatsappRaw: '51956623396',
  email: 'reservas@buganvillatours.com.pe',
  ruc: '20534892019',
  dircetur: 'DIRCETUR Nº 042-2018-GR-ICA'
};

/* ==========================================================================
   ZONA HORARIA OFICIAL: LIMA, PERÚ (America/Lima · UTC-5)
   ========================================================================== */
function getLimaTodayISO() {
  try {
    return new Intl.DateTimeFormat('en-CA', {
      timeZone: 'America/Lima',
      year: 'numeric',
      month: '2-digit',
      day: '2-digit'
    }).format(new Date());
  } catch (_) {
    const d = new Date(Date.now() - 5 * 60 * 60 * 1000);
    return d.toISOString().split('T')[0];
  }
}

function getLimaTomorrowISO() {
  const [y, m, d] = getLimaTodayISO().split('-').map(Number);
  const next = new Date(Date.UTC(y, m - 1, d + 1));
  return next.toISOString().split('T')[0];
}

function formatLimaDateTimeNow() {
  try {
    return new Intl.DateTimeFormat('es-PE', {
      timeZone: 'America/Lima',
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
      hour12: false
    }).format(new Date());
  } catch (_) {
    return getLimaTodayISO();
  }
}

function formatLimaDate(isoStr) {
  if (!isoStr) return '--';
  const str = String(isoStr).trim();
  const datePart = str.split('T')[0].split(' ')[0];
  const m = datePart.match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (m) return `${m[3]}/${m[2]}/${m[1]}`;
  return datePart;
}

function formatLimaDateTime(isoStr) {
  if (!isoStr) return '--';
  const str = String(isoStr).trim();
  const [dPart, tPart] = str.replace(' ', 'T').split('T');
  const dFmt = formatLimaDate(dPart);
  if (tPart) {
    const hhmm = tPart.slice(0, 5);
    return `${dFmt} ${hhmm}`;
  }
  return dFmt;
}

/* ==========================================================================
   MULTI-CURRENCY ENGINE (SOLES S/., DÓLARES $, EUROS €)
   ========================================================================== */
const CURRENCIES = {
  PEN: { code: 'PEN', symbol: 'S/.', name: 'Soles (S/.)', flag: 'S/.', rate: 1.0 },
  USD: { code: 'USD', symbol: '$', name: 'Dólares ($)', flag: '$', rate: 0.2667 },
  EUR: { code: 'EUR', symbol: '€', name: 'Euros (€)', flag: '€', rate: 0.2469 }
};

let currentCurrency = localStorage.getItem('buganvilla_currency') || 'PEN';

function convertToCurrency(amountInPen, code = null) {
  const cur = CURRENCIES[code || currentCurrency] || CURRENCIES.PEN;
  const twoDec = Math.round(Number(amountInPen) * cur.rate * 100) / 100;
  return Math.ceil(twoDec);
}

function formatMoney(amountInPen, code = null) {
  const cur = CURRENCIES[code || currentCurrency] || CURRENCIES.PEN;
  const converted = convertToCurrency(amountInPen, code);
  return `${cur.symbol} ${converted.toFixed(2)}`;
}

function closeUserDropdown() {
  const userDrop = document.getElementById('userDropdown');
  if (userDrop) userDrop.classList.remove('show');
}

function closeAllHeaderDropdowns() {
  const curDrop = document.getElementById('currencyDropdown');
  if (curDrop) curDrop.classList.remove('show');
  const langDrop = document.getElementById('langDropdown');
  if (langDrop) langDrop.classList.remove('show');
  closeUserDropdown();
}

function toggleCurrencyDropdown(e) {
  if (e) e.stopPropagation();
  const dropdown = document.getElementById('currencyDropdown');
  if (!dropdown) return;
  const willOpen = !dropdown.classList.contains('show');
  closeAllHeaderDropdowns();
  if (willOpen) dropdown.classList.add('show');
}

function setCurrency(code, e) {
  if (e) e.stopPropagation();
  if (!CURRENCIES[code]) return;
  currentCurrency = code;
  localStorage.setItem('buganvilla_currency', code);

  // Update header pill
  const cur = CURRENCIES[code];
  const flagEl = document.getElementById('curFlag');
  const labelEl = document.getElementById('curLabel');
  if (flagEl) flagEl.textContent = cur.flag;
  if (labelEl) labelEl.textContent = cur.name;

  // Update active state in dropdown
  document.querySelectorAll('.currency-dropdown-opt').forEach(btn => {
    btn.classList.toggle('active', btn.getAttribute('data-cur') === code);
  });

  const dropdown = document.getElementById('currencyDropdown');
  if (dropdown) dropdown.classList.remove('show');

  // Re-render package cards and wizard pricing if open
  renderHomePackages();
  renderPlanDrawer();
  if (bookingWizard.package) {
    recalculateTotal();
    if (document.getElementById('step-3')?.style.display !== 'none') {
      renderSummaryStep();
    }
  }
}

window.addEventListener('click', () => {
  closeAllHeaderDropdowns();
});

window.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') closeAllHeaderDropdowns();
});

/* ==========================================================================
   OFFICIAL TOUR PACKAGES (AUTHENTIC ICA DESTINATIONS - NO MACHU PICCHU)
   ========================================================================== */
const DEFAULT_PACKAGES = [
  {
    id: 1,
    name: "Aventura en Huacachina: Tubulares & Sandboarding",
    category: "aventura",
    description: "Adrenalina pura en carros tubulares por las dunas gigantes y práctica de sandboarding guiado al atardecer en el oasis.",
    price: 85,
    duration: "Medio Día",
    image: "https://thumb.wikimedia.org/wikipedia/commons/thumb/9/9d/Dune_Buggy_at_Huacachina_%287136152157%29.jpg/960px-Dune_Buggy_at_Huacachina_%287136152157%29.jpg",
    highlights: ["Tubulares con chofer certificado DIRCETUR", "Tablas profesionales para sandboarding", "Parada panorámica para fotos del sunset"]
  },
  {
    id: 2,
    name: "Islas Ballestas & Reserva Nacional de Paracas",
    category: "naturaleza",
    description: "Excursión marina en deslizador a las islas para ver lobos de mar, pingüinos y el geoglifo El Candelabro, más playas rojas.",
    price: 135,
    duration: "Full Day",
    image: "https://thumb.wikimedia.org/wikipedia/commons/thumb/3/3d/Islas_Ballestas_2.JPG/960px-Islas_Ballestas_2.JPG",
    highlights: ["Deslizador moderno con chalecos salvavidas", "Avistamiento de lobos marinos y aves guaneras", "Recorrido por la Reserva de Paracas"]
  },
  {
    id: 3,
    name: "Sobrevuelo Clásico a las Enigmáticas Líneas de Nasca",
    category: "cultura",
    description: "Vista aérea de los misteriosos geoglifos milenarios (El Colibrí, El Mono, El Astronauta) en avionetas Cessna con ventana individual.",
    price: 390,
    duration: "Full Day",
    image: "https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d1/Nazca_Lines_Hummingbird_%28cropped%29.jpg/960px-Nazca_Lines_Hummingbird_%28cropped%29.jpg",
    highlights: ["Avionetas Cessna con ventana individual", "Pilotos bilingües con amplia experiencia", "Certificado oficial de sobrevuelo"]
  },
  {
    id: 4,
    name: "Glamping Exclusivo en Dunas de Huacachina",
    category: "aventura",
    description: "Campamento de lujo bajo el cielo estrellado del desierto iqueño con domo privado, fogata y cena parrillera gourmet.",
    price: 580,
    duration: "2 Días / 1 Noche",
    image: "https://thumb.wikimedia.org/wikipedia/commons/thumb/3/3d/View_from_Honeymoon_Desert_Tent_..._%2850950160223%29.jpg/960px-View_from_Honeymoon_Desert_Tent_..._%2850950160223%29.jpg",
    highlights: ["Domo de lujo con cama confortable y luz", "Cena parrillera con maridaje de vino iqueño", "Desayuno buffet al amanecer en las dunas"]
  },
  {
    id: 5,
    name: "Ruta del Pisco & Bodegas Tradicionales Iqueñas",
    category: "cultura",
    description: "Recorrido vitivinícola tradicional en Ica con cata guiada de piscos de uvas quebranta, italia y visita a falcas de cobre.",
    price: 110,
    duration: "1 Día",
    image: "https://thumb.wikimedia.org/wikipedia/commons/thumb/d/db/Bodega_El_Catador_%287521862384%29.jpg/960px-Bodega_El_Catador_%287521862384%29.jpg",
    highlights: ["Degustación guiada de piscos y vinos premiados", "Historia de la destilación tradicional en Ica", "Almuerzo típico campestre criollo"]
  },
  {
    id: 6,
    name: "Expedición 4x4 al Cañón de los Perdidos",
    category: "naturaleza",
    description: "Aventura todoterreno hacia el cañón milenario en el desierto de Ocucaje. Paisajes paleontológicos y fósiles únicos.",
    price: 190,
    duration: "Full Day",
    image: "https://thumb.wikimedia.org/wikipedia/commons/thumb/6/6b/Ca%C3%B1%C3%B3n_de_los_Perdidos.jpg/960px-Ca%C3%B1%C3%B3n_de_los_Perdidos.jpg",
    highlights: ["Camionetas 4x4 acondicionadas para desierto", "Trekking moderado por el fondo del cañón", "Guía paleontológico certificado"]
  },
  {
    id: 7,
    name: "Místico Cachiche: Brujas, Palmera de 7 Cabezas & Luren",
    category: "cultura",
    description: "Recorrido de leyendas por el místico pueblo de las brujas, la Palmera de las Siete Cabezas y el Santuario del Señor de Luren.",
    price: 75,
    duration: "Medio Día",
    image: "https://thumb.wikimedia.org/wikipedia/commons/thumb/7/73/ESTATUA_DE_LA_BRUJA_DE_CACHICHE.jpg/960px-ESTATUA_DE_LA_BRUJA_DE_CACHICHE.jpg",
    highlights: ["Monumento a la Bruja Julia Hernández Pecho", "Visita al enigmático tronco de 7 cabezas", "Guía conocedor del folklore iqueño"]
  },
  {
    id: 8,
    name: "Combo Completo Paracas + Huacachina en 1 Día",
    category: "aventura",
    description: "El tour más solicitado: Islas Ballestas por la mañana en Paracas y tubulares con sandboarding al atardecer en Huacachina.",
    price: 195,
    duration: "Full Day",
    image: "https://thumb.wikimedia.org/wikipedia/commons/thumb/6/62/Playa_Roja_-_Paracas_National_Reserve%2C_Ica.jpg/960px-Playa_Roja_-_Paracas_National_Reserve%2C_Ica.jpg",
    highlights: ["Traslados privados Paracas - Ica incluidos", "Todas las tasas turísticas y chalecos cubiertos", "Sunset asegurado en las dunas doradas"]
  }
];

let livePackages = [...DEFAULT_PACKAGES];

function getStoredPackages() {
  return livePackages;
}

/* ==========================================================================
   SECURITY HELPERS: XSS SANITIZATION, CSRF & AUTH FETCH, IDLE TIMEOUT
   ========================================================================== */
function escapeHtml(str) {
  if (str === null || str === undefined) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function getCookie(name) {
  if (!document.cookie) return '';
  const prefix = name + '=';
  const parts = document.cookie.split('; ');
  for (let i = 0; i < parts.length; i++) {
    if (parts[i].startsWith(prefix)) {
      try {
        return decodeURIComponent(parts[i].slice(prefix.length));
      } catch (_) {
        return parts[i].slice(prefix.length);
      }
    }
  }
  return '';
}

async function parseResponseJson(res) {
  const text = await res.text();
  if (!text) {
    return {
      success: false,
      error: 'No recibimos respuesta en este momento. Inténtalo nuevamente en unos segundos.'
    };
  }
  try {
    return JSON.parse(text);
  } catch (_) {
    return {
      success: false,
      error: 'Ocurrió un inconveniente al procesar tu solicitud. Inténtalo nuevamente.'
    };
  }
}

async function apiFetch(endpoint, options = {}) {
  const headers = Object.assign({ 'Content-Type': 'application/json' }, options.headers || {});
  const token = getAuthToken();
  if (token && !headers['Authorization']) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  const csrf = getCookie('buganvilla_csrf_token');
  if (csrf && options.method && !['GET', 'HEAD', 'OPTIONS'].includes(options.method.toUpperCase())) {
    headers['X-CSRF-Token'] = csrf;
  }

  const isFileOrigin = window.location.protocol === 'file:';
  let res;
  try {
    res = await fetch(`${API_BASE}${endpoint}`, {
      ...options,
      headers,
      credentials: isFileOrigin ? 'omit' : 'same-origin'
    });
  } catch (networkErr) {
    throw new Error('No se pudo conectar en este momento. Verifica tu conexión a internet e inténtalo nuevamente.');
  }

  if (res.status === 401 && !options.skipAuthRedirect) {
    let errData = {};
    try { errData = await parseResponseJson(res.clone()); } catch (_) {}
    if (errData.code === 'SESSION_IDLE_TIMEOUT' || errData.code === 'SESSION_REVOKED' || errData.code === 'TOKEN_EXPIRED') {
      stopIdleMonitor();
      setCurrentUser(null);
      alert(errData.error || 'Tu sesión expiró por seguridad. Inicia sesión nuevamente.');
      navigate('login');
    }
  }
  return res;
}

const IDLE_ROLE_FALLBACK_MIN = { admin: 15, operador: 15, cliente: 15 };
let idleTimeoutTimer = null;
let idleWarningInterval = null;
let idleSecondsRemaining = 0;
let currentIdleLimitSec = 900;
let lastActivitySyncAt = 0;
let idleListenersAttached = false;

function startIdleMonitor(timeoutMinutes = null) {
  stopIdleMonitor();
  const user = getCurrentUser();
  if (!user) return;

  const mins = Number(timeoutMinutes || localStorage.getItem('buganvilla_idle_min') || IDLE_ROLE_FALLBACK_MIN[user.role] || 10);
  localStorage.setItem('buganvilla_idle_min', String(mins));
  currentIdleLimitSec = Math.max(60, mins * 60);
  resetIdleCountdown();

  if (!idleListenersAttached) {
    ['mousemove', 'keydown', 'click', 'scroll', 'touchstart'].forEach(evt => {
      window.addEventListener(evt, handleUserActivity, { passive: true });
    });
    idleListenersAttached = true;
  }

  idleTimeoutTimer = setInterval(() => {
    if (!getCurrentUser()) {
      stopIdleMonitor();
      return;
    }
    idleSecondsRemaining -= 1;

    if (idleSecondsRemaining <= 60 && idleSecondsRemaining > 0) {
      const warnModal = document.getElementById('idleWarningModal');
      const countdownEl = document.getElementById('idleCountdownText');
      if (countdownEl) countdownEl.innerText = `${idleSecondsRemaining}s`;
      if (warnModal && !warnModal.classList.contains('show')) {
        warnModal.classList.add('show');
      }
    }

    if (idleSecondsRemaining <= 0) {
      logout('idle');
    }
  }, 1000);
}

function handleUserActivity() {
  if (!getCurrentUser()) return;
  const now = Date.now();
  if (now - lastActivitySyncAt < 3000) return;
  lastActivitySyncAt = now;

  const warnModal = document.getElementById('idleWarningModal');
  if (warnModal && warnModal.classList.contains('show')) {
    return; // Require explicit button click if warning is already shown
  }
  resetIdleCountdown();
}

function resetIdleCountdown() {
  idleSecondsRemaining = currentIdleLimitSec;
}

async function keepSessionAlive() {
  const warnModal = document.getElementById('idleWarningModal');
  if (warnModal) warnModal.classList.remove('show');
  resetIdleCountdown();
  try {
    const res = await apiFetch('/auth/session-status', { method: 'GET' });
    if (res.ok) {
      const data = await res.json();
      if (data.data?.idle_timeout_minutes) {
        currentIdleLimitSec = data.data.idle_timeout_minutes * 60;
        resetIdleCountdown();
      }
    }
  } catch (_) {}
}

function stopIdleMonitor() {
  if (idleTimeoutTimer) {
    clearInterval(idleTimeoutTimer);
    idleTimeoutTimer = null;
  }
  if (idleWarningInterval) {
    clearInterval(idleWarningInterval);
    idleWarningInterval = null;
  }
  const warnModal = document.getElementById('idleWarningModal');
  if (warnModal) warnModal.classList.remove('show');
}

function getCurrentUser() {
  const u = localStorage.getItem('buganvilla_user');
  try {
    return u ? JSON.parse(u) : null;
  } catch {
    return null;
  }
}

function getAuthToken() {
  return localStorage.getItem('buganvilla_token') || '';
}

function setCurrentUser(u, token = null, idleTimeoutMinutes = null) {
  if (u) {
    localStorage.setItem('buganvilla_user', JSON.stringify(u));
    if (token) localStorage.setItem('buganvilla_token', token);
    if (idleTimeoutMinutes) {
      localStorage.setItem('buganvilla_idle_min', String(idleTimeoutMinutes));
    }
    startIdleMonitor(idleTimeoutMinutes);
  } else {
    localStorage.removeItem('buganvilla_user');
    localStorage.removeItem('buganvilla_token');
    localStorage.removeItem('buganvilla_idle_min');
    stopIdleMonitor();
  }
  updateNavAuthUI();
}

/* ==========================================================================
   ROUTING SYSTEM (SPA)
   ========================================================================== */
function showInlineBanner(id, message, type = 'error') {
  const el = document.getElementById(id);
  if (!el) return;
  if (!message) {
    el.style.display = 'none';
    el.textContent = '';
    el.className = 'inline-feedback';
    return;
  }
  el.className = `inline-feedback ${type}`;
  el.textContent = message;
  el.style.display = 'block';
}

function navigate(rawRoute) {
  closeAllHeaderDropdowns();
  const [viewName, queryStr] = String(rawRoute || 'home').split('?');
  const views = document.querySelectorAll('.app-view');
  views.forEach(v => v.classList.remove('active'));

  const targetView = document.getElementById(`view-${viewName}`);
  if (targetView) {
    targetView.classList.add('active');
    const targetHash = queryStr ? `#${viewName}?${queryStr}` : `#${viewName}`;
    if (window.location.hash !== targetHash) {
      window.location.hash = targetHash;
    }
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  // Update active state in nav menu
  document.querySelectorAll('.nav-menu .nav-link').forEach(link => {
    link.classList.remove('active');
  });
  const homeLink = document.querySelector('.nav-menu a[href="#home"]');
  if (viewName === 'home' && homeLink) homeLink.classList.add('active');

  if (viewName === 'home') {
    renderHomePackages('all');
  } else if (viewName === 'client-dashboard') {
    const user = getCurrentUser();
    if (user && user.role === 'admin') {
      navigate('admin-dashboard');
      return;
    }
    initClientDashboard();
  } else if (viewName === 'admin-dashboard') {
    const user = getCurrentUser();
    if (!user || user.role !== 'admin') {
      navigate('home');
      return;
    }
    initAdminDashboard();
  } else if (viewName === 'reset-password') {
    const params = new URLSearchParams(queryStr || '');
    const tok = params.get('token') || '';
    const rpTok = document.getElementById('rpTokenInput');
    if (rpTok) rpTok.value = tok;
    showInlineBanner('rpStatusBanner', tok ? '' : 'Enlace inválido o incompleto. Solicita uno nuevo.');
  } else if (viewName === 'login') {
    showInlineBanner('loginStatusBanner', '');
    showInlineBanner('registerStatusBanner', '');
  }
}

window.addEventListener('hashchange', () => {
  const hash = window.location.hash.replace('#', '') || 'home';
  navigate(hash);
});

function scrollToSection(sectionId) {
  navigate('home');
  setTimeout(() => {
    const el = document.getElementById(sectionId);
    if (el) el.scrollIntoView({ behavior: 'smooth' });
  }, 100);
}

/* ==========================================================================
   AUTH & USER MANAGEMENT
   ========================================================================== */
let pendingRegisterEmail = null;
let pendingOtpMode = 'verify'; // 'verify', '2fa', or 'cred_change'
let pending2faChallengeToken = null;
let pendingCredChangeChallengeToken = null;

function updateNavAuthUI() {
  const user = getCurrentUser();
  const guestBox = document.getElementById('navGuestBox');
  const userBox = document.getElementById('navUserBox');
  const adminLink = document.getElementById('userMenuAdminLink');
  const clientLink = document.getElementById('userMenuClientLink');

  if (user) {
    const isAdmin = user.role === 'admin';
    if (guestBox) guestBox.style.display = 'none';
    if (userBox) userBox.style.display = 'block';
    if (adminLink) adminLink.style.display = isAdmin ? 'flex' : 'none';
    if (clientLink) clientLink.style.display = isAdmin ? 'none' : 'flex';

    const nameEl = document.getElementById('navUserName');
    if (nameEl) nameEl.innerText = user.name ? user.name.split(' ')[0] : 'Viajero';
    renderUserAvatar(user.avatar_url, user.name);
    applyUserTheme(user.theme_preference || localStorage.getItem('buganvilla_theme') || 'light');
  } else {
    if (guestBox) guestBox.style.display = 'block';
    if (userBox) userBox.style.display = 'none';
    if (adminLink) adminLink.style.display = 'none';
    if (clientLink) clientLink.style.display = 'none';
  }
}

let pendingAvatarDataUrl = null;
let selectedThemePreference = localStorage.getItem('buganvilla_theme') || 'light';

function applyUserTheme(theme) {
  const mode = (theme === 'dark') ? 'dark' : 'light';
  selectedThemePreference = mode;
  localStorage.setItem('buganvilla_theme', mode);
  document.body.classList.toggle('theme-dark', mode === 'dark');

  const btnLight = document.getElementById('btnThemeLight');
  const btnDark = document.getElementById('btnThemeDark');
  if (btnLight) btnLight.classList.toggle('active', mode === 'light');
  if (btnDark) btnDark.classList.toggle('active', mode === 'dark');

  const aLight = document.getElementById('btnAdminThemeLight');
  const aDark = document.getElementById('btnAdminThemeDark');
  if (aLight) aLight.classList.toggle('active', mode === 'light');
  if (aDark) aDark.classList.toggle('active', mode === 'dark');
}

function selectThemePreference(theme) {
  applyUserTheme(theme);
}

function renderUserAvatar(avatarUrl, name) {
  const initial = (name || 'U').trim().charAt(0).toUpperCase();
  const targets = ['navAvatarLetter', 'cSideAvatar', 'pAvatarPreview', 'aSideAvatar', 'aAvatarPreview'];
  targets.forEach(id => {
    const el = document.getElementById(id);
    if (!el) return;
    if (avatarUrl) {
      el.innerText = '';
      el.style.backgroundImage = `url("${avatarUrl.replace(/"/g, '%22')}")`;
    } else {
      el.style.backgroundImage = 'none';
      el.innerText = initial;
    }
  });
}

function handleAvatarFileChange(event) {
  const file = event.target?.files?.[0];
  if (!file) return;
  if (!file.type.startsWith('image/')) {
    alert('Por favor selecciona una imagen válida (JPG o PNG).');
    return;
  }

  const reader = new FileReader();
  reader.onload = function(loadEvt) {
    const img = new Image();
    img.onload = function() {
      const size = 200;
      const canvas = document.createElement('canvas');
      canvas.width = size;
      canvas.height = size;
      const ctx = canvas.getContext('2d');

      const minDim = Math.min(img.width, img.height);
      const sx = (img.width - minDim) / 2;
      const sy = (img.height - minDim) / 2;
      ctx.drawImage(img, sx, sy, minDim, minDim, 0, 0, size, size);

      pendingAvatarDataUrl = canvas.toDataURL('image/jpeg', 0.82);
      const user = getCurrentUser();
      renderUserAvatar(pendingAvatarDataUrl, user?.name);
    };
    img.src = loadEvt.target.result;
  };
  reader.readAsDataURL(file);
}

function removeAvatarPhoto() {
  pendingAvatarDataUrl = '';
  const fileInput = document.getElementById('pAvatarFile');
  if (fileInput) fileInput.value = '';
  const user = getCurrentUser();
  renderUserAvatar('', user?.name);
}

function toggleUserDropdown(e) {
  if (e) e.stopPropagation();
  const d = document.getElementById('userDropdown');
  if (!d) return;
  const willOpen = !d.classList.contains('show');
  closeAllHeaderDropdowns();
  if (willOpen) d.classList.add('show');
}

function switchAuthTab(type) {
  const tabLogin = document.getElementById('tabBtnLogin');
  const tabReg = document.getElementById('tabBtnRegister');
  const formLogin = document.getElementById('formLogin');
  const formReg = document.getElementById('formRegister');

  if (tabLogin) tabLogin.classList.toggle('active', type === 'login');
  if (tabReg) tabReg.classList.toggle('active', type === 'register');
  if (formLogin) formLogin.style.display = type === 'login' ? 'block' : 'none';
  if (formReg) formReg.style.display = type === 'register' ? 'block' : 'none';
}

async function handleLoginSubmit(e) {
  e.preventDefault();
  showInlineBanner('loginStatusBanner', '');
  const email = document.getElementById('loginEmail').value.trim();
  const password = document.getElementById('loginPass')?.value || '';
  const honeypot = document.getElementById('loginHoneypot')?.value || '';
  const submitBtn = e.target.querySelector('button[type="submit"]');

  if (submitBtn) {
    submitBtn.disabled = true;
    submitBtn.innerText = 'Verificando credenciales...';
  }

  try {
    const res = await apiFetch('/auth/login', {
      method: 'POST',
      skipAuthRedirect: true,
      body: JSON.stringify({ email, password, website_url: honeypot })
    });
    const data = await parseResponseJson(res);

    if (!res.ok) {
      if (data.requires_verification) {
        pendingRegisterEmail = email;
        openOtpModal(email, 'verify');
        return;
      }
      throw new Error(data.error || 'Credenciales inválidas');
    }

    const payload = data.data || data;
    if (data.requires_2fa || payload.requires_2fa) {
      pendingRegisterEmail = email;
      pending2faChallengeToken = payload.challenge_token;
      openOtpModal(email, '2fa', payload.simulated_code || null);
      return;
    }

    setCurrentUser(payload.user, payload.token, payload.idle_timeout_minutes);
    e.target.reset();
    navigate(payload.user?.role === 'admin' ? 'admin-dashboard' : 'home');
  } catch (err) {
    showInlineBanner('loginStatusBanner', err.message, 'error');
  } finally {
    if (submitBtn) {
      submitBtn.disabled = false;
      submitBtn.innerText = 'Ingresar al Portal';
    }
  }
}

async function handleRegisterSubmit(e) {
  e.preventDefault();
  showInlineBanner('registerStatusBanner', '');
  const name = document.getElementById('regName').value.trim();
  const email = document.getElementById('regEmail').value.trim();
  const phone = document.getElementById('regPhone').value.trim();
  const password = document.getElementById('regPass')?.value || '';
  const honeypot = document.getElementById('regHoneypot')?.value || '';
  const submitBtn = e.target.querySelector('button[type="submit"]');

  if (submitBtn) {
    submitBtn.disabled = true;
    submitBtn.innerText = 'Registrando...';
  }

  try {
    const res = await apiFetch('/auth/register', {
      method: 'POST',
      skipAuthRedirect: true,
      body: JSON.stringify({ name, email, phone, password, website_url: honeypot })
    });
    const data = await parseResponseJson(res);

    if (!res.ok) {
      throw new Error(data.error || 'Error al crear la cuenta');
    }

    pendingRegisterEmail = email;
    e.target.reset();
    openOtpModal(email, 'verify');
  } catch (err) {
    showInlineBanner('registerStatusBanner', err.message, 'error');
  } finally {
    if (submitBtn) {
      submitBtn.disabled = false;
      submitBtn.innerText = 'Crear Mi Cuenta';
    }
  }
}

function openOtpModal(email, mode = 'verify', simulatedCode = null) {
  pendingRegisterEmail = email;
  pendingOtpMode = mode;
  showInlineBanner('otpStatusBanner', '');
  const modal = document.getElementById('otpModal');
  const titleEl = document.getElementById('otpModalTitle');
  const descEl = document.getElementById('otpModalDesc');
  const btnEl = document.getElementById('btnConfirmOtp');

  if (titleEl) {
    if (mode === '2fa') titleEl.innerText = 'Verificación en 2 Pasos';
    else if (mode === 'cred_change') titleEl.innerText = 'Confirmar Cambio de Seguridad';
    else titleEl.innerText = 'Verifica tu Correo Electrónico';
  }
  if (descEl) {
    if (mode === '2fa' && simulatedCode) {
      descEl.innerHTML = `Verificación de acceso para administrador:<br><strong id="otpEmailTarget" style="color: var(--text-main);">${escapeHtml(email)}</strong>`;
    } else if (mode === '2fa') {
      descEl.innerHTML = `Por tu seguridad, ingresa el código de 6 dígitos enviado a:<br><strong id="otpEmailTarget" style="color: var(--text-main);">${escapeHtml(email)}</strong>`;
    } else if (mode === 'cred_change') {
      descEl.innerHTML = `Como medida de protección, ingresa el código de 6 dígitos enviado a tu correo registrado:<br><strong id="otpEmailTarget" style="color: var(--text-main);">${escapeHtml(email)}</strong>`;
    } else {
      descEl.innerHTML = `Ingresa el código de 6 dígitos que enviamos a:<br><strong id="otpEmailTarget" style="color: var(--text-main);">${escapeHtml(email)}</strong>`;
    }
  }
  if (btnEl) {
    if (mode === '2fa') btnEl.innerText = 'Confirmar Acceso';
    else if (mode === 'cred_change') btnEl.innerText = 'Confirmar Cambio';
    else btnEl.innerText = 'Verificar y Activar Cuenta';
  }

  document.querySelectorAll('.otp-digit').forEach(inp => { inp.value = ''; });
  if (simulatedCode) {
    showInlineBanner('otpStatusBanner', `Código de acceso simulado: ${simulatedCode}`, 'info');
  }
  if (modal) modal.classList.add('show');
  const firstInp = document.querySelector('.otp-digit');
  if (firstInp) firstInp.focus();
}

function closeOtpModal() {
  const modal = document.getElementById('otpModal');
  if (modal) modal.classList.remove('show');
  showInlineBanner('otpStatusBanner', '');
}

function handleOtpInput(input, index) {
  const val = input.value.replace(/[^0-9]/g, '');
  input.value = val ? val[val.length - 1] : '';

  const inputs = document.querySelectorAll('.otp-digit');
  if (input.value && index < inputs.length - 1) {
    inputs[index + 1].focus();
  }

  const fullCode = Array.from(inputs).map(i => i.value).join('');
  if (fullCode.length === 6) {
    submitOtpCode();
  }
}

function handleOtpKey(e, index) {
  const inputs = document.querySelectorAll('.otp-digit');
  if (e.key === 'Backspace' && !inputs[index].value && index > 0) {
    inputs[index - 1].focus();
  }
}

async function submitOtpCode() {
  showInlineBanner('otpStatusBanner', '');
  const inputs = document.querySelectorAll('.otp-digit');
  const code = Array.from(inputs).map(i => i.value).join('');
  if (code.length !== 6) {
    showInlineBanner('otpStatusBanner', 'Ingresa el código completo de 6 dígitos.', 'error');
    return;
  }

  const btn = document.getElementById('btnConfirmOtp');
  if (btn) {
    btn.disabled = true;
    btn.innerText = 'Validando...';
  }

  try {
    let endpoint = '/auth/verify-code';
    let bodyPayload = { email: pendingRegisterEmail, code: code };

    if (pendingOtpMode === '2fa') {
      endpoint = '/auth/verify-2fa';
      bodyPayload = { challenge_token: pending2faChallengeToken, code: code };
    } else if (pendingOtpMode === 'cred_change') {
      endpoint = '/auth/confirm-credential-change';
      bodyPayload = { challenge_token: pendingCredChangeChallengeToken, code: code };
    }

    const res = await apiFetch(endpoint, {
      method: 'POST',
      skipAuthRedirect: true,
      body: JSON.stringify(bodyPayload)
    });
    const data = await parseResponseJson(res);

    if (!res.ok) {
      throw new Error(data.error || 'Código incorrecto o expirado');
    }

    if (pendingOtpMode === 'cred_change') {
      pendingCredChangeChallengeToken = null;
      const updatedUser = data.data;
      setCurrentUser(updatedUser, data.token || getAuthToken(), data.idle_timeout_minutes);
      populateProfileFields(updatedUser);
      const secCur = document.getElementById('secCurrentPass');
      const secNew = document.getElementById('secNewPass');
      const secConf = document.getElementById('secConfirmPass');
      if (secCur) secCur.value = '';
      if (secNew) secNew.value = '';
      if (secConf) secConf.value = '';
      closeOtpModal();
      showInlineBanner('credStatusBanner', 'Correo / contraseña actualizados con verificación segura.', 'success');
      return;
    }

    const payload = data.data || data;
    pending2faChallengeToken = null;
    setCurrentUser(payload.user, payload.token, payload.idle_timeout_minutes);
    closeOtpModal();
    navigate(payload.user?.role === 'admin' ? 'admin-dashboard' : 'home');
  } catch (err) {
    showInlineBanner('otpStatusBanner', err.message, 'error');
  } finally {
    if (btn) {
      btn.disabled = false;
      if (pendingOtpMode === '2fa') btn.innerText = 'Confirmar Acceso';
      else if (pendingOtpMode === 'cred_change') btn.innerText = 'Confirmar Cambio';
      else btn.innerText = 'Verificar y Activar Cuenta';
    }
  }
}

async function resendOtpCode() {
  if (!pendingRegisterEmail) return;
  showInlineBanner('otpStatusBanner', '');
  try {
    const res = await apiFetch('/auth/resend-code', {
      method: 'POST',
      skipAuthRedirect: true,
      body: JSON.stringify({
        email: pendingRegisterEmail,
        purpose: pendingOtpMode === 'cred_change' ? 'credential_change' : pendingOtpMode
      })
    });
    const data = await parseResponseJson(res);
    if (!res.ok) throw new Error(data.error || 'No se pudo reenviar el código');
    if (data.simulated_code) {
      showInlineBanner('otpStatusBanner', `Nuevo código simulado: ${data.simulated_code}`, 'info');
    } else {
      showInlineBanner('otpStatusBanner', 'Nuevo código enviado a tu correo.', 'success');
    }
  } catch (err) {
    showInlineBanner('otpStatusBanner', err.message, 'error');
  }
}

function openForgotPasswordModal() {
  showInlineBanner('fpStatusBanner', '');
  const loginEm = document.getElementById('loginEmail')?.value.trim() || '';
  const fpEm = document.getElementById('fpEmail');
  if (fpEm && loginEm) fpEm.value = loginEm;
  const modal = document.getElementById('forgotPasswordModal');
  if (modal) modal.classList.add('show');
}

function closeForgotPasswordModal() {
  const modal = document.getElementById('forgotPasswordModal');
  if (modal) modal.classList.remove('show');
}

async function handleForgotPasswordSubmit(e) {
  e.preventDefault();
  showInlineBanner('fpStatusBanner', '');
  const email = document.getElementById('fpEmail')?.value.trim();
  const honeypot = document.getElementById('fpHoneypot')?.value || '';
  const btn = document.getElementById('btnSendResetLink');
  if (btn) {
    btn.disabled = true;
    btn.innerText = 'Enviando enlace...';
  }
  try {
    const res = await apiFetch('/auth/forgot-password', {
      method: 'POST',
      skipAuthRedirect: true,
      body: JSON.stringify({ email, website_url: honeypot })
    });
    const data = await parseResponseJson(res);
    if (!res.ok) throw new Error(data.error || 'No se pudo enviar el enlace');
    showInlineBanner('fpStatusBanner', data.message || 'Revisa tu correo para abrir el enlace de recuperación.', 'success');
  } catch (err) {
    showInlineBanner('fpStatusBanner', err.message, 'error');
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerText = 'Enviar Enlace al Correo';
    }
  }
}

async function handleResetPasswordSubmit(e) {
  e.preventDefault();
  showInlineBanner('rpStatusBanner', '');
  const token = document.getElementById('rpTokenInput')?.value.trim() || '';
  const newPass = document.getElementById('rpNewPass')?.value || '';
  const confirmPass = document.getElementById('rpConfirmPass')?.value || '';

  if (!token) {
    showInlineBanner('rpStatusBanner', 'El enlace de recuperación está incompleto o venció. Solicita uno nuevo.', 'error');
    return;
  }
  if (newPass !== confirmPass) {
    showInlineBanner('rpStatusBanner', 'Las contraseñas no coinciden.', 'error');
    return;
  }

  const submitBtn = e.target.querySelector('button[type="submit"]');
  if (submitBtn) {
    submitBtn.disabled = true;
    submitBtn.innerText = 'Actualizando contraseña...';
  }

  try {
    const res = await apiFetch('/auth/reset-password', {
      method: 'POST',
      skipAuthRedirect: true,
      body: JSON.stringify({ token, new_password: newPass })
    });
    const data = await parseResponseJson(res);
    if (!res.ok) throw new Error(data.error || 'No se pudo restablecer la contraseña');

    e.target.reset();
    navigate('login');
    showInlineBanner('loginStatusBanner', data.message || 'Contraseña actualizada. Ya puedes iniciar sesión.', 'success');
  } catch (err) {
    showInlineBanner('rpStatusBanner', err.message, 'error');
  } finally {
    if (submitBtn) {
      submitBtn.disabled = false;
      submitBtn.innerText = 'Guardar Nueva Contraseña';
    }
  }
}

async function logout(reason = 'manual') {
  closeAllHeaderDropdowns();
  showInlineBanner('clientBookingsBanner', '');
  showInlineBanner('clientFullBookingsBanner', '');
  try {
    if (getAuthToken() || getCurrentUser()) {
      await apiFetch('/auth/logout', { method: 'POST', skipAuthRedirect: true });
    }
  } catch (_) {}
  stopIdleMonitor();
  setCurrentUser(null);
  if (reason === 'idle') {
    alert('Tu sesión se cerró automáticamente por inactividad para proteger tu cuenta.');
    navigate('login');
  } else {
    navigate('home');
  }
}

function toggleMobileNav() {
  const drawer = document.getElementById('mobileDrawer');
  const overlay = document.getElementById('mobileOverlay');
  if (drawer) drawer.classList.toggle('active');
  if (overlay) overlay.classList.toggle('active');
}

/* ==========================================================================
   HOME PACKAGES RENDER (WITH LIVE API & MULTI-CURRENCY)
   ========================================================================== */
async function loadLivePackages() {
  try {
    const res = await fetch(`${API_BASE}/tours?currency=${currentCurrency}`);
    if (res.ok) {
      const data = await res.json();
      if (data.data && data.data.length > 0) {
        livePackages = data.data.map(p => ({
          id: p.id,
          name: p.name,
          category: p.category,
          description: p.description,
          price: p.price_pen || p.price,
          duration: p.duration || 'Medio Día',
          image: p.image_url,
          highlights: p.highlights || ['Transporte turístico seguro', 'Guía oficial DIRCETUR', 'Tickets de ingreso']
        }));
      }
    }
  } catch (e) {
    console.warn('Conectando con paquetes locales de contingencia:', e.message);
  }
}

function selectDestinationAndFilter(destKey) {
  filterHomePackages(destKey);
  scrollToSection('paquetes');
}

function paxStep(delta) {
  const input = document.getElementById('wPaxInput');
  if (!input) return;
  let val = (parseInt(input.value, 10) || 2) + delta;
  if (val < 1) val = 1;
  if (val > 25) val = 25;
  input.value = val;
  recalculateTotal();
}

function filterHomePackages(filterKey, btn) {
  if (btn) {
    document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
  } else {
    document.querySelectorAll('.filter-btn').forEach(b => {
      const attr = b.getAttribute('onclick') || '';
      if (filterKey === 'all') {
        b.classList.toggle('active', attr.includes("'all'"));
      } else if (filterKey === 'huacachina') {
        b.classList.toggle('active', attr.includes("'aventura'"));
      } else if (filterKey === 'paracas') {
        b.classList.toggle('active', attr.includes("'naturaleza'"));
      } else if (filterKey === 'nasca' || filterKey === 'ica') {
        b.classList.toggle('active', attr.includes("'cultura'"));
      } else {
        b.classList.toggle('active', attr.includes("'" + filterKey + "'"));
      }
    });
  }
  renderHomePackages(filterKey);
}

function renderHomePackages(filterKey = 'all') {
  const container = document.getElementById('homePackagesContainer');
  if (!container) return;

  const pkgs = getStoredPackages();
  let filtered = pkgs;

  if (filterKey && filterKey !== 'all') {
    const key = filterKey.toLowerCase();
    filtered = pkgs.filter(p => {
      if (p.category === key) return true;
      const text = `${p.name} ${p.description}`.toLowerCase();
      if (key === 'huacachina') return text.includes('huacachina');
      if (key === 'paracas') return text.includes('paracas') || text.includes('ballestas');
      if (key === 'nasca' || key === 'nazca') return text.includes('nasca') || text.includes('nazca');
      if (key === 'ica') return text.includes('ica') || text.includes('pisco') || text.includes('cachiche') || text.includes('cañón') || text.includes('canon');
      return text.includes(key);
    });
  }

  const wishlist = getWishlist();

  if (filtered.length === 0) {
    container.innerHTML = `
      <div style="grid-column: 1 / -1; text-align: center; padding: 48px 20px; color: var(--text-muted);">
        <p style="font-size: 1.1rem; margin-bottom: 14px;">No encontramos paquetes para este filtro en Ica.</p>
        <button class="btn btn-outline btn-sm" onclick="filterHomePackages('all')">Ver todos los paquetes</button>
      </div>
    `;
    return;
  }

  container.innerHTML = filtered.map(rawPkg => {
    const pkg = typeof translatePackageData === 'function' ? translatePackageData(rawPkg) : rawPkg;
    const formattedPrice = formatMoney(pkg.price);
    const curCode = currentCurrency;
    const isSaved = wishlist.includes(pkg.id);
    const trDaily = typeof t === 'function' ? t('Salidas Diarias') : 'Salidas Diarias';
    const trRate = typeof t === 'function' ? t('Tarifa por persona') : 'Tarifa por persona';
    const trBook = typeof t === 'function' ? t('Reservar') : 'Reservar';

    return `
      <div class="pkg-card reveal-up">
        <div class="pkg-img-wrap">
          <img src="${escapeHtml(pkg.image)}" alt="${escapeHtml(pkg.name)}" class="pkg-img" loading="lazy" referrerpolicy="no-referrer">
          <div class="pkg-badge-float">${escapeHtml((pkg.category || 'tour').toUpperCase())}</div>
          <button class="pkg-bookmark-btn ${isSaved ? 'active' : ''}" onclick="toggleWishlist(${Number(pkg.id)}, event)" title="${isSaved ? 'Quitar de Mi Viaje' : 'Guardar en Mi Viaje'}" aria-label="Guardar en Mi Viaje">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="${isSaved ? '#E2C275' : 'none'}" stroke="${isSaved ? '#E2C275' : 'currentColor'}" stroke-width="2"><path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/></svg>
          </button>
        </div>
        <div class="pkg-body">
          <div class="pkg-meta-row">
            <span>${escapeHtml(pkg.duration)}</span>
            <span>•</span>
            <span style="color: var(--accent-teal); font-weight: 600;">${escapeHtml(trDaily)}</span>
          </div>
          <h3 class="pkg-title">${escapeHtml(pkg.name)}</h3>
          <p class="pkg-desc">${escapeHtml(pkg.description)}</p>
          
          <ul class="pkg-features">
            ${(pkg.highlights || []).map(h => `
              <li class="pkg-feature-item">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><path d="M9 16.2L4.8 12l-1.4 1.4L9 19 21 7l-1.4-1.4L9 16.2z"/></svg>
                <span>${escapeHtml(h)}</span>
              </li>
            `).join('')}
          </ul>

          <div class="pkg-footer-row">
            <div class="pkg-price-box">
              <span class="pkg-price-label">${escapeHtml(trRate)}</span>
              <div class="pkg-price-soles">
                ${escapeHtml(formattedPrice)} <span>${escapeHtml(curCode)}</span>
              </div>
            </div>
            <button class="btn btn-primary btn-sm btn-glow" onclick="startBookingFlow(${Number(pkg.id)})">
              ${escapeHtml(trBook)}
              <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor"><path d="M5 13h11.86l-5.43 5.43 1.42 1.42L21.71 12l-8.86-7.85-1.42 1.42L16.86 11H5v2z"/></svg>
            </button>
          </div>
        </div>
      </div>
    `;
  }).join('');

  initScrollReveal();
}

/* ==========================================================================
   MI VIAJE / WISHLIST SYSTEM (GABO 65% + BUGANVILLA)
   ========================================================================== */
function getWishlist() {
  try {
    const raw = localStorage.getItem('bgv_wishlist');
    return raw ? JSON.parse(raw) : [];
  } catch (e) {
    return [];
  }
}

function saveWishlist(list) {
  try {
    localStorage.setItem('bgv_wishlist', JSON.stringify(list));
  } catch (e) {}
}

function updateWishlistBadge() {
  const list = getWishlist();
  const badges = document.querySelectorAll('#planCount, .count-badge');
  badges.forEach(b => {
    b.textContent = list.length;
    b.classList.remove('bump');
    void b.offsetWidth;
    b.classList.add('bump');
  });
}

function toggleWishlist(pkgId, event) {
  if (event) {
    event.stopPropagation();
    event.preventDefault();
  }
  let list = getWishlist();
  const idx = list.indexOf(pkgId);
  if (idx > -1) {
    list.splice(idx, 1);
  } else {
    list.push(pkgId);
  }
  saveWishlist(list);
  updateWishlistBadge();
  renderHomePackages();
  renderPlanDrawer();
}

function togglePlanDrawer() {
  const drawer = document.getElementById('planDrawer');
  const overlay = document.getElementById('planOverlay');
  if (!drawer || !overlay) return;
  const isOpen = drawer.classList.contains('open');
  if (isOpen) {
    drawer.classList.remove('open');
    overlay.classList.remove('open');
    document.body.style.overflow = '';
  } else {
    renderPlanDrawer();
    drawer.classList.add('open');
    overlay.classList.add('open');
    document.body.style.overflow = 'hidden';
  }
}

function clearWishlist() {
  saveWishlist([]);
  updateWishlistBadge();
  renderHomePackages();
  renderPlanDrawer();
}

function renderPlanDrawer() {
  const container = document.getElementById('planDrawerContent');
  const totalEl = document.getElementById('planTotalAmount');
  const countEl = document.getElementById('planDrawerCount');
  const reserveBtn = document.getElementById('planReserveBtn');
  if (!container) return;

  const list = getWishlist();
  const allPkgs = getStoredPackages();
  const savedPkgs = allPkgs.filter(p => list.includes(p.id));

  if (countEl) countEl.textContent = `(${savedPkgs.length})`;

  if (savedPkgs.length === 0) {
    container.innerHTML = `
      <div class="plan-empty">
        <svg class="plan-empty-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/></svg>
        <h4 style="font-family: var(--font-display); font-size: 1.15rem; color: var(--text-main); margin-bottom: 6px;">Tu viaje está vacío</h4>
        <p style="font-size: 0.88rem; color: var(--text-muted); line-height: 1.45;">Haz clic en el icono de guardar en los paquetes turísticos que más te interesen para armar tu recorrido ideal por Ica.</p>
      </div>
    `;
    if (totalEl) totalEl.textContent = `${formatMoney(0)} ${currentCurrency}`;
    if (reserveBtn) {
      reserveBtn.disabled = true;
      reserveBtn.style.opacity = '0.5';
    }
    return;
  }

  let totalPen = 0;
  container.innerHTML = savedPkgs.map(pkg => {
    totalPen += pkg.price;
    const formatted = formatMoney(pkg.price);
    return `
      <div class="plan-item">
        <img src="${pkg.image}" alt="${pkg.name}" class="plan-item-img" loading="lazy">
        <div class="plan-item-info">
          <div class="plan-item-title">${pkg.name}</div>
          <div class="plan-item-meta">${pkg.duration} · Salida Diaria</div>
          <div class="plan-item-price">${formatted} <small>${currentCurrency}</small></div>
        </div>
        <div class="plan-item-actions">
          <button class="btn btn-primary btn-sm" onclick="togglePlanDrawer(); startBookingFlow(${pkg.id});" style="padding: 6px 12px; font-size: 0.78rem;">
            Reservar
          </button>
          <button class="plan-item-del" onclick="toggleWishlist(${pkg.id})" title="Quitar">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><path d="M6 19c0 1.1.9 2 2 2h8c1.1 0 2-.9 2-2V7H6v12zM19 4h-3.5l-1-1h-5l-1 1H5v2h14V4z"/></svg>
            Quitar
          </button>
        </div>
      </div>
    `;
  }).join('');

  if (totalEl) totalEl.textContent = `${formatMoney(totalPen)} ${currentCurrency}`;

  if (reserveBtn) {
    reserveBtn.disabled = false;
    reserveBtn.style.opacity = '1';
  }
}

function bookFirstWishlistItem() {
  const list = getWishlist();
  const allPkgs = getStoredPackages();
  const first = allPkgs.find(p => list.includes(p.id));
  if (!first) return;
  togglePlanDrawer();
  startBookingFlow(first.id);
}

/* ==========================================================================
   02 · HERO BOOKING BAR / PLANIFICADOR (GABO FUSION)
   ========================================================================== */
function filterFromBookBar(event) {
  if (event) event.preventDefault();
  const destSelect = document.getElementById('bookBarDest');
  const dateInput = document.getElementById('bookBarDate');
  const paxSelect = document.getElementById('bookBarPax');

  const destVal = destSelect ? destSelect.value : 'all';
  const paxVal = paxSelect ? parseInt(paxSelect.value, 10) : 2;

  bookingState.travelers = paxVal;
  filterHomePackages(destVal);
  scrollToSection('paquetes');
}

/* ==========================================================================
   LIVE CLOCK & STAT COUNTER ANIMATION
   ========================================================================== */
function updateHeroClock() {
  const clockEl = document.getElementById('heroLimaClock');
  if (!clockEl) return;
  try {
    const now = new Date();
    const options = { timeZone: 'America/Lima', hour: '2-digit', minute: '2-digit', hour12: false };
    const timeStr = new Intl.DateTimeFormat([], options).format(now);
    clockEl.textContent = timeStr;
  } catch (e) {
    const d = new Date();
    clockEl.textContent = `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
  }
}
setInterval(updateHeroClock, 1000);
updateHeroClock();

function initStatCounters() {
  const stats = document.querySelectorAll('.stat-num[data-target]');
  if (!stats.length || !('IntersectionObserver' in window)) return;

  const observer = new IntersectionObserver((entries, obs) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        const el = entry.target;
        const target = parseInt(el.getAttribute('data-target'), 10);
        const from = parseInt(el.getAttribute('data-from') || '0', 10);
        const suffix = el.getAttribute('data-suffix') || '';
        const duration = 1400;
        const startTime = performance.now();

        function animate(now) {
          const elapsed = now - startTime;
          const progress = Math.min(elapsed / duration, 1);
          const ease = 1 - Math.pow(1 - progress, 3);
          const current = Math.floor(from + (target - from) * ease);
          el.textContent = current + suffix;
          if (progress < 1) {
            requestAnimationFrame(animate);
          } else {
            el.textContent = target + suffix;
          }
        }
        requestAnimationFrame(animate);
        obs.unobserve(el);
      }
    });
  }, { threshold: 0.25 });

  stats.forEach(s => observer.observe(s));
}

/* ==========================================================================
   07 · SCROLL PROGRESS LINE (GABO +10% FUSION)
   ========================================================================== */
function initScrollProgress() {
  const bar = document.querySelector('.scroll-progress-bar');
  if (!bar) return;

  function update() {
    const scrollHeight = document.documentElement.scrollHeight - window.innerHeight;
    const progress = scrollHeight > 0 ? window.scrollY / scrollHeight : 0;
    bar.style.transform = `scaleX(${Math.min(Math.max(progress, 0), 1)})`;
  }

  window.addEventListener('scroll', update, { passive: true });
  update();
}

/* ==========================================================================
   08 · LIGHTWEIGHT SCROLL REVEAL (GPU ACCELERATED - NO JANK)
   ========================================================================== */
function initScrollReveal() {
  const elements = document.querySelectorAll('.reveal-up:not(.is-visible)');
  if (!elements.length) return;

  if (!('IntersectionObserver' in window)) {
    elements.forEach(el => el.classList.add('is-visible'));
    return;
  }

  const observer = new IntersectionObserver((entries, obs) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add('is-visible');
        obs.unobserve(entry.target);
      }
    });
  }, { threshold: 0.08, rootMargin: '0px 0px -20px 0px' });

  elements.forEach(el => observer.observe(el));
}

/* ==========================================================================
   09 · HERO TERRITORY BACKGROUND CAROUSEL (10s AUTO + CLICK SWITCH)
   ========================================================================== */
const HERO_DEST_ORDER = ['huacachina', 'paracas', 'nasca', 'ica'];
let activeHeroDestIndex = 0;
let heroCarouselTimer = null;

function resetHeroCarouselTimer() {
  if (heroCarouselTimer) clearInterval(heroCarouselTimer);
  heroCarouselTimer = setInterval(() => {
    const nextIdx = (activeHeroDestIndex + 1) % HERO_DEST_ORDER.length;
    selectHeroTerritory(HERO_DEST_ORDER[nextIdx], false);
  }, 10000);
}

function selectHeroTerritory(destKey, restartTimer = true) {
  const idx = HERO_DEST_ORDER.indexOf(destKey);
  if (idx !== -1) activeHeroDestIndex = idx;

  document.querySelectorAll('.hero-dest-btn').forEach(btn => {
    const isMatch = btn.getAttribute('data-dest') === destKey;
    btn.classList.toggle('active', isMatch);
    const bar = btn.querySelector('.hero-dest-bar');
    if (bar && isMatch) {
      bar.style.animation = 'none';
      void bar.offsetWidth;
      bar.style.animation = '';
    }
  });

  document.querySelectorAll('.hero-bg-slide').forEach(slide => {
    slide.classList.toggle('active', slide.getAttribute('data-dest') === destKey);
  });

  const destSelect = document.getElementById('bookBarDest');
  if (destSelect) {
    destSelect.value = destKey;
  }

  if (restartTimer) {
    resetHeroCarouselTimer();
  }
}

function initHeroCarousel() {
  selectHeroTerritory(HERO_DEST_ORDER[0], true);
}

/* ==========================================================================
   10 · TESTIMONIAL QUOTES CAROUSEL (GABO +10% FUSION)
   ========================================================================== */
const TESTIMONIAL_QUOTES = [
  {
    quote: "El atardecer sobre las dunas de <i>Huacachina</i> y el recorrido en tubulares fue la experiencia más emocionante de nuestro viaje por el Perú. La puntualidad y calidez de Buganvilla Tours superaron todas nuestras expectativas.",
    author: "Familia Valdivia Morales",
    tag: "Viajeros desde Lima · Tour Huacachina & Sandboard"
  },
  {
    quote: "Ver los lobos marinos y pingüinos en las <i>Islas Ballestas</i> con una embarcación impecable y chalecos certificados nos dio total tranquilidad. Sus 24 años de experiencia se notan en cada detalle del servicio.",
    author: "Claire & Thomas Dubois",
    tag: "Turistas de Francia · Tour Paracas & Reserva Nacional"
  },
  {
    quote: "El sobrevuelo a las <i>Líneas de Nasca</i> fue sencillamente impresionante. Todo el trámite en el aeródromo fue coordinado por Buganvilla de forma ágil, profesional y transparente.",
    author: "Carlos E. Benavides",
    tag: "Viajero Corporativo · Sobrevuelo Nasca & Ruta del Pisco"
  }
];

let activeQuoteIndex = 0;
let quoteAutoTimer = null;

function renderQuote(index) {
  const quoteTextEl = document.getElementById('quoteText');
  const quoteAuthorEl = document.getElementById('quoteAuthor');
  const quoteTagEl = document.getElementById('quoteTag');
  const dotsContainer = document.getElementById('quoteDots');
  if (!quoteTextEl || !quoteAuthorEl || !quoteTagEl) return;

  const listSrc = typeof translateQuoteList === 'function' ? translateQuoteList(TESTIMONIAL_QUOTES) : TESTIMONIAL_QUOTES;
  activeQuoteIndex = (index + listSrc.length) % listSrc.length;
  const item = listSrc[activeQuoteIndex];

  quoteTextEl.style.opacity = '0';
  setTimeout(() => {
    quoteTextEl.innerHTML = `"${item.quote}"`;
    quoteAuthorEl.textContent = item.author;
    quoteTagEl.textContent = item.tag;
    quoteTextEl.style.opacity = '1';
  }, 200);

  if (dotsContainer) {
    dotsContainer.innerHTML = TESTIMONIAL_QUOTES.map((_, i) => `
      <span class="quote-dot ${i === activeQuoteIndex ? 'active' : ''}" onclick="selectQuote(${i})"></span>
    `).join('');
  }
}

function nextQuote() {
  renderQuote(activeQuoteIndex + 1);
  resetQuoteTimer();
}

function prevQuote() {
  renderQuote(activeQuoteIndex - 1);
  resetQuoteTimer();
}

function selectQuote(i) {
  renderQuote(i);
  resetQuoteTimer();
}

function resetQuoteTimer() {
  if (quoteAutoTimer) clearInterval(quoteAutoTimer);
  quoteAutoTimer = setInterval(() => {
    renderQuote(activeQuoteIndex + 1);
  }, 7500);
}

function initQuotesCarousel() {
  renderQuote(0);
  resetQuoteTimer();
}

function toggleFaq(btn) {
  const item = btn.closest('.faq-item');
  if (item) item.classList.toggle('open');
}

async function handleContactSubmit(e) {
  e.preventDefault();
  const name = document.getElementById('cName')?.value.trim();
  const email = document.getElementById('cEmail')?.value.trim();
  const phone = document.getElementById('cPhone')?.value.trim() || '';
  const message = (document.getElementById('cMsg') || document.getElementById('cMessage'))?.value.trim() || '';
  const honeypot = document.getElementById('contactHoneypot')?.value || '';

  try {
    const res = await apiFetch('/contact', {
      method: 'POST',
      skipAuthRedirect: true,
      body: JSON.stringify({ name, email, phone, message, website_url: honeypot })
    });
    const data = await parseResponseJson(res);
    if (!res.ok) {
      throw new Error(data.error || 'No se pudo enviar el mensaje.');
    }
    alert(`¡Gracias ${name}! Tu solicitud ha sido enviada a reservas@buganvillatours.com.pe. Un asesor se comunicará contigo por correo electrónico en breve.`);
    e.target.reset();
  } catch (err) {
    alert(err.message || 'Ocurrió un error al enviar tu consulta.');
  }
}

/* ==========================================================================
   WIZARD DE RESERVA Y PASARELA DE PAGO (DEDICADA EN PESTAÑA VIEW-BOOKING)
   ========================================================================== */
let bookingWizard = {
  package: null,
  date: '',
  pax: 2,
  notes: '',
  titular: { name: '', doc: '', phone: '', email: '' },
  method: 'yape',
  totalPen: 0,
  accessToken: ''
};

let isBookingPaymentSubmitting = false;

function startBookingFlow(pkgId) {
  const pkgs = getStoredPackages();
  const p = pkgs.find(item => item.id === Number(pkgId)) || pkgs[0];

  bookingWizard.package = p;
  bookingWizard.pax = 2;
  bookingWizard.method = 'yape';
  bookingWizard.accessToken = '';
  isBookingPaymentSubmitting = false;

  const yapeInp = document.getElementById('yapeTokenInput');
  const plinInp = document.getElementById('plinTokenInput');
  if (yapeInp) yapeInp.value = '';
  if (plinInp) plinInp.value = '';
  const procBox = document.getElementById('payProcessingBox');
  if (procBox) procBox.style.display = 'none';
  selectPayMethod('yape');

  const dateStr = getLimaTomorrowISO();
  bookingWizard.date = dateStr;

  const dateInput = document.getElementById('wDateInput');
  if (dateInput) {
    dateInput.value = dateStr;
    dateInput.min = getLimaTodayISO();
  }

  const paxInput = document.getElementById('wPaxInput');
  if (paxInput) paxInput.value = 2;

  const titleEl = document.getElementById('wPkgTitle');
  if (titleEl) titleEl.innerText = p.name;

  const descEl = document.getElementById('wPkgDesc');
  if (descEl) descEl.innerText = p.description;

  const breadcrumbEl = document.getElementById('wBreadcrumbTitle');
  if (breadcrumbEl) breadcrumbEl.innerText = p.name;

  const heroImg = document.getElementById('wPkgHeroImg');
  if (heroImg) {
    heroImg.src = p.image;
    heroImg.onerror = function() {
      this.src = 'https://thumb.wikimedia.org/wikipedia/commons/thumb/4/4c/Oasis_de_Huacachina%2C_Ica%2C_Per%C3%BA%2C_2015-07-29%2C_DD_23.JPG/960px-Oasis_de_Huacachina%2C_Ica%2C_Per%C3%BA%2C_2015-07-29%2C_DD_23.JPG';
    };
  }

  const badgeEl = document.getElementById('wPkgBadge');
  if (badgeEl) badgeEl.innerText = (p.category || 'TOUR').toUpperCase();

  const durationEl = document.getElementById('wPkgDuration');
  if (durationEl) durationEl.innerText = p.duration || 'Medio Día';

  const user = getCurrentUser();
  if (user) {
    const nameInput = document.getElementById('wTitularName');
    const emailInput = document.getElementById('wTitularEmail');
    const phoneInput = document.getElementById('wTitularPhone');
    if (nameInput) nameInput.value = user.name || '';
    if (emailInput) emailInput.value = user.email || '';
    if (phoneInput) phoneInput.value = user.phone || '';
  }

  recalculateTotal();
  goToStep(1);
  navigate('booking');
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

function recalculateTotal() {
  if (!bookingWizard.package) return;
  const pax = parseInt(document.getElementById('wPaxInput')?.value || '2', 10) || 1;
  bookingWizard.pax = pax;
  bookingWizard.totalPen = bookingWizard.package.price * pax;

  const formattedTotal = formatMoney(bookingWizard.totalPen);
  const formattedUnit = formatMoney(bookingWizard.package.price);

  const subtotalLive = document.getElementById('wSubtotalLive');
  if (subtotalLive) {
    subtotalLive.innerText = `${pax} ${pax === 1 ? 'persona' : 'personas'} · ${formattedTotal}`;
  }

  const yapeDisplay = document.getElementById('wYapeAmountDisplay');
  if (yapeDisplay) {
    if (currentCurrency === 'PEN') {
      yapeDisplay.innerText = formattedTotal;
    } else {
      yapeDisplay.innerText = `${formattedTotal} (Equiv: S/. ${bookingWizard.totalPen}.00)`;
    }
  }

  const pkgPriceDisplay = document.getElementById('wPkgPrice');
  if (pkgPriceDisplay) {
    pkgPriceDisplay.innerText = `${formattedUnit} por persona`;
  }
}

function goToStep(stepNum) {
  if (stepNum === 2) {
    const dateInput = document.getElementById('wDateInput');
    if (dateInput && !dateInput.value) {
      alert('Por favor selecciona la fecha programada para tu salida.');
      dateInput.focus();
      return;
    }
    bookingWizard.date = dateInput.value;
    bookingWizard.notes = document.getElementById('wNotesInput')?.value.trim() || '';
  }

  for (let i = 1; i <= 5; i++) {
    const box = document.getElementById(`step-${i}`);
    const node = document.getElementById(`wnode-${i}`);
    if (box) box.style.display = (i === stepNum) ? 'block' : 'none';
    if (node) {
      node.classList.toggle('active', i === stepNum);
      node.classList.toggle('completed', i < stepNum);
    }
  }

  if (stepNum === 3) {
    renderSummaryStep();
  } else if (stepNum === 4) {
    const procBox = document.getElementById('payProcessingBox');
    if (procBox) procBox.style.display = 'none';
    selectPayMethod(bookingWizard.method || 'yape');
  }
  const container = document.querySelector('.wizard-container');
  if (container) {
    container.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
}

function handleStep2Submit(e) {
  e.preventDefault();
  bookingWizard.titular.name = document.getElementById('wTitularName').value.trim();
  bookingWizard.titular.doc = document.getElementById('wTitularDoc').value.trim();
  bookingWizard.titular.phone = document.getElementById('wTitularPhone').value.trim();
  bookingWizard.titular.email = document.getElementById('wTitularEmail').value.trim();
  bookingWizard.notes = document.getElementById('wNotesInput')?.value.trim() || '';

  goToStep(3);
}

function renderSummaryStep() {
  recalculateTotal();
  const p = bookingWizard.package;
  const t = bookingWizard.titular;
  const box = document.getElementById('wSummaryBox');
  if (!box || !p) return;

  const formattedUnit = formatMoney(p.price);
  const formattedTotal = formatMoney(bookingWizard.totalPen);

  box.innerHTML = `
    <div style="display: flex; gap: 16px; align-items: center; margin-bottom: 20px; padding-bottom: 16px; border-bottom: 1px solid var(--border-light);">
      <img src="${escapeHtml(p.image)}" alt="${escapeHtml(p.name)}" style="width: 72px; height: 54px; object-fit: cover; border-radius: var(--radius-sm);" onerror="this.src='https://thumb.wikimedia.org/wikipedia/commons/thumb/4/4c/Oasis_de_Huacachina%2C_Ica%2C_Per%C3%BA%2C_2015-07-29%2C_DD_23.JPG/960px-Oasis_de_Huacachina%2C_Ica%2C_Per%C3%BA%2C_2015-07-29%2C_DD_23.JPG'">
      <div>
        <h4 style="font-size: 1.15rem; color: var(--primary); margin-bottom: 2px;">${escapeHtml(p.name)}</h4>
        <p style="font-size: 0.85rem; color: var(--text-dim); margin: 0;">Duración: ${escapeHtml(p.duration)} · Operado por Buganvilla Tours EIRL</p>
      </div>
    </div>

    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 20px;">
      <div><span style="font-size: 0.82rem; color: var(--text-dim);">Fecha Seleccionada:</span><br><strong>${escapeHtml(bookingWizard.date)}</strong></div>
      <div><span style="font-size: 0.82rem; color: var(--text-dim);">Cantidad de Viajeros:</span><br><strong>${Number(bookingWizard.pax)} ${bookingWizard.pax === 1 ? 'Persona' : 'Personas'}</strong></div>
      <div><span style="font-size: 0.82rem; color: var(--text-dim);">Titular de Reserva:</span><br><strong>${escapeHtml(t.name)} (Doc: ${escapeHtml(t.doc)})</strong></div>
      <div><span style="font-size: 0.82rem; color: var(--text-dim);">Teléfono de Contacto:</span><br><strong>${escapeHtml(t.phone)}</strong></div>
    </div>

    <div style="background: var(--sand-50); padding: 18px; border-radius: var(--radius-sm); border: 1px solid var(--border-light);">
      <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
        <span>Tarifa oficial (${Number(bookingWizard.pax)} x ${escapeHtml(formattedUnit)}):</span>
        <strong>${escapeHtml(formattedTotal)}</strong>
      </div>
      <div style="display: flex; justify-content: space-between; margin-bottom: 8px; font-size: 0.88rem;">
        <span>Impuestos y tasas turísticas DIRCETUR:</span>
        <span style="color: var(--accent-teal); font-weight: 600;">Incluidos</span>
      </div>
      <div style="display: flex; justify-content: space-between; margin-bottom: 8px; font-size: 0.88rem;">
        <span>Seguro de accidentes SOAT turístico:</span>
        <span style="color: var(--accent-teal); font-weight: 600;">100% Cobertura</span>
      </div>
      <hr style="border: 0; border-top: 1px solid var(--border-light); margin: 10px 0;">
      <div style="display: flex; justify-content: space-between; font-size: 1.35rem; font-weight: 800; color: var(--primary);">
        <span>Total a Pagar (${escapeHtml(currentCurrency)}):</span>
        <span>${escapeHtml(formattedTotal)}</span>
      </div>
    </div>
  `;
}

function selectPayMethod(method) {
  bookingWizard.method = method;
  document.querySelectorAll('.pay-method-tab').forEach(t => t.classList.remove('active'));

  ['payBoxYape', 'payBoxCard', 'payBoxBank', 'payBoxPlin', 'payBoxPaypal'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.style.display = 'none';
  });

  if (method === 'yape') {
    document.getElementById('tabPayYape')?.classList.add('active');
    const b = document.getElementById('payBoxYape');
    if (b) b.style.display = 'grid';
  } else if (method === 'card') {
    document.getElementById('tabPayCard')?.classList.add('active');
    const b = document.getElementById('payBoxCard');
    if (b) b.style.display = 'block';
  } else if (method === 'bank') {
    document.getElementById('tabPayBank')?.classList.add('active');
    const b = document.getElementById('payBoxBank');
    if (b) b.style.display = 'block';
  } else if (method === 'plin') {
    document.getElementById('tabPayPlin')?.classList.add('active');
    const b = document.getElementById('payBoxPlin');
    if (b) b.style.display = 'block';
  } else if (method === 'paypal') {
    document.getElementById('tabPayPaypal')?.classList.add('active');
    const b = document.getElementById('payBoxPaypal');
    if (b) b.style.display = 'block';
  }
}

async function processPayment(methodTitle) {
  if (isBookingPaymentSubmitting) return;

  let approvalCode = 'SIM-849201';
  if (methodTitle === 'Yape') {
    const token = document.getElementById('yapeTokenInput')?.value.trim() || '';
    if (!/^\d{3}$/.test(token)) {
      alert('Por favor ingresa el código de seguridad de Yape (3 dígitos numéricos).');
      return;
    }
    approvalCode = token;
  } else if (methodTitle === 'Plin') {
    const token = document.getElementById('plinTokenInput')?.value.trim();
    if (!token || token.length < 4) {
      alert('Por favor ingresa el número de constancia o comprobante Plin (mínimo 4 dígitos).');
      return;
    }
    approvalCode = token;
  }

  isBookingPaymentSubmitting = true;
  ['payBoxYape', 'payBoxCard', 'payBoxBank', 'payBoxPlin', 'payBoxPaypal'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.style.display = 'none';
  });
  const procBox = document.getElementById('payProcessingBox');
  if (procBox) procBox.style.display = 'block';

  let bookingRef = '';
  let finalTotalFormatted = formatMoney(bookingWizard.totalPen);

  let receiptEmailed = false;
  let receiptEmailTarget = bookingWizard.titular.email || '';
  let receiptIssueDate = formatLimaDateTimeNow();

  try {
    const bookingPayload = {
      package_id: bookingWizard.package.id,
      booking_date: bookingWizard.date,
      travelers: bookingWizard.pax,
      titular_name: bookingWizard.titular.name,
      titular_doc: bookingWizard.titular.doc,
      titular_phone: bookingWizard.titular.phone,
      titular_email: bookingWizard.titular.email,
      hotel_pickup: bookingWizard.notes || 'Plaza de Armas / Hotel en Ica',
      notes: bookingWizard.notes,
      currency: currentCurrency
    };

    const bRes = await apiFetch('/bookings', {
      method: 'POST',
      body: JSON.stringify(bookingPayload)
    });
    const bData = await parseResponseJson(bRes);
    if (!bRes.ok) {
      throw new Error(bData.error || 'No se pudo registrar la reserva.');
    }

    const bObj = bData.data || bData;
    bookingRef = bObj.reference_code;
    bookingWizard.accessToken = bObj.access_token || '';
    if (bObj.total_formatted) finalTotalFormatted = bObj.total_formatted;

    const pRes = await apiFetch('/payments/process', {
      method: 'POST',
      headers: bookingWizard.accessToken ? { 'X-Booking-Token': bookingWizard.accessToken } : {},
      body: JSON.stringify({
        reference_code: bookingRef,
        access_token: bookingWizard.accessToken,
        method: methodTitle.toLowerCase().replace(/\s+/g, '_'),
        currency: currentCurrency,
        approval_code: approvalCode,
        operation_code: approvalCode
      })
    });
    const pData = await parseResponseJson(pRes);
    if (!pRes.ok) {
      throw new Error(pData.error || 'No se pudo confirmar el pago.');
    }

    receiptEmailed = Boolean(pData.receipt_emailed);
    if (pData.receipt_email_target) receiptEmailTarget = pData.receipt_email_target;
    if (pData.voucher?.issue_date) receiptIssueDate = pData.voucher.issue_date;

    setTimeout(() => {
      if (procBox) procBox.style.display = 'none';

      document.getElementById('vCode').innerText = bookingRef;
      const issueEl = document.getElementById('vIssueDate');
      if (issueEl) issueEl.innerText = receiptIssueDate;
      document.getElementById('vName').innerText = bookingWizard.titular.name;
      document.getElementById('vPackage').innerText = bookingWizard.package.name;
      document.getElementById('vDate').innerText = formatLimaDate(bookingWizard.date);
      document.getElementById('vMethod').innerText = `${methodTitle} (${currentCurrency})`;
      document.getElementById('vTotal').innerText = finalTotalFormatted;

      const emailNoticeEl = document.getElementById('vEmailNotice');
      const emailTargetEl = document.getElementById('vEmailTarget');
      if (emailNoticeEl && emailTargetEl) {
        if (receiptEmailed && receiptEmailTarget) {
          emailTargetEl.innerText = receiptEmailTarget;
          emailNoticeEl.style.display = 'inline-flex';
        } else {
          emailNoticeEl.style.display = 'none';
        }
      }

      isBookingPaymentSubmitting = false;
      goToStep(5);
    }, 650);
  } catch (err) {
    if (procBox) procBox.style.display = 'none';
    selectPayMethod(bookingWizard.method || 'yape');
    isBookingPaymentSubmitting = false;
    alert(err.message || 'Ocurrió un error al procesar tu pago. Inténtalo nuevamente.');
  }
}

function downloadVoucher() {
  window.print();
}

/* ==========================================================================
   CLIENT DASHBOARD ("MIS RESERVAS" & PERFIL)
   ========================================================================== */
let clientBookingsMap = {};
let pendingDeleteRefCode = null;
let pendingDeleteAction = 'cancel'; // 'cancel' or 'delete'

function switchClientView(tabKey) {
  ['home', 'bookings', 'profile'].forEach(k => {
    const el = document.getElementById(`cTab-${k}`);
    const btn = document.getElementById(`cBtn-${k}`);
    if (el) el.style.display = (k === tabKey) ? 'block' : 'none';
    if (btn) btn.classList.toggle('active', k === tabKey);
  });

  if (tabKey === 'profile') {
    refreshClientProfileData();
  }
}

async function initClientDashboard() {
  const user = getCurrentUser();
  if (!user) {
    navigate('login');
    return;
  }

  const sideName = document.getElementById('cSideName');
  const greetingName = document.getElementById('clientGreetingName');
  if (sideName) sideName.innerText = user.name || 'Cliente';
  if (greetingName) greetingName.innerText = user.name ? user.name.split(' ')[0] : 'Viajero';

  pendingAvatarDataUrl = null;
  renderUserAvatar(user.avatar_url, user.name);
  applyUserTheme(user.theme_preference || localStorage.getItem('buganvilla_theme') || 'light');
  populateProfileFields(user);

  const container = document.getElementById('clientBookingsTable') || document.getElementById('clientBookingsTableBody');
  const fullContainer = document.getElementById('clientFullBookingsTable');
  if (container) {
    container.innerHTML = `<tr><td colspan="7" style="text-align: center; padding: 24px;">Cargando tus reservas...</td></tr>`;
  }

  try {
    const res = await apiFetch('/bookings/my-bookings', { method: 'GET' });
    if (!res.ok) throw new Error('No autorizado');
    const data = await parseResponseJson(res);
    const list = data.data || [];

    clientBookingsMap = {};
    list.forEach(b => {
      clientBookingsMap[b.reference_code] = b;
    });

    const kpiUp = document.getElementById('cKpiUpcoming');
    const kpiDone = document.getElementById('cKpiCompleted');
    if (kpiUp) kpiUp.innerText = String(list.filter(b => b.status === 'confirmada' || b.status === 'pendiente').length);
    if (kpiDone) kpiDone.innerText = String(list.filter(b => b.status === 'completada').length);

    if (list.length === 0) {
      const emptyHtml = `<tr><td colspan="7" style="text-align: center; padding: 32px; color: var(--text-dim);">No tienes reservas registradas aún. <a href="#home" onclick="navigate('home')" style="color: var(--primary); font-weight: 700;">Ver Paquetes</a></td></tr>`;
      if (container) container.innerHTML = emptyHtml;
      if (fullContainer) fullContainer.innerHTML = emptyHtml;
      return;
    }

    const rowsHtml = list.map(b => {
      const st = (b.status || 'pendiente').toLowerCase();
      let badgeCls = 'badge-gold';
      let badgeText = 'Pendiente';
      if (st === 'confirmada') { badgeCls = 'badge-teal'; badgeText = 'Confirmada'; }
      else if (st === 'completada') { badgeCls = 'badge-primary'; badgeText = 'Completada'; }
      else if (st === 'cancelada') { badgeCls = 'badge-danger'; badgeText = 'Cancelada'; }

      const pkgTitle = escapeHtml(b.package_name || b.package?.name || 'Tour en Ica');
      const totalAmount = escapeHtml(b.total_formatted || formatMoney(b.total_amount_pen || b.total_amount || 0, b.currency));
      const refSafe = escapeHtml(b.reference_code);

      const tr = (s) => (typeof t === 'function' ? t(s) : s);
      let actionsHtml = '';
      if (st === 'cancelada') {
        actionsHtml = `
          <button type="button" class="btn-booking-delete" onclick="openDeleteBookingModal('${refSafe}', 'delete')">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="currentColor"><path d="M6 19c0 1.1.9 2 2 2h8c1.1 0 2-.9 2-2V7H6v12zM19 4h-3.5l-1-1h-5l-1 1H5v2h14V4z"/></svg>
            ${escapeHtml(tr('Eliminar'))}
          </button>
        `;
      } else if (st === 'completada') {
        actionsHtml = `<span style="font-size: 0.78rem; color: var(--text-dim); font-weight: 600;">${escapeHtml(tr('Finalizada'))}</span>`;
      } else {
        actionsHtml = `
          <button type="button" class="btn-booking-edit" onclick="openEditBookingModal('${refSafe}')">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="currentColor"><path d="M3 17.25V21h3.75L17.81 9.94l-3.75-3.75L3 17.25zM20.71 7.04a.996.996 0 0 0 0-1.41l-2.34-2.34a.996.996 0 0 0-1.41 0l-1.83 1.83 3.75 3.75 1.83-1.83z"/></svg>
            ${escapeHtml(tr('Editar'))}
          </button>
          <button type="button" class="btn-booking-delete" onclick="openDeleteBookingModal('${refSafe}', 'cancel')">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2C6.47 2 2 6.47 2 12s4.47 10 10 10 10-4.47 10-10S17.53 2 12 2zm5 13.59L15.59 17 12 13.41 8.41 17 7 15.59 10.59 12 7 8.41 8.41 7 12 10.59 15.59 7 17 8.41 13.41 12 17 15.59z"/></svg>
            ${escapeHtml(tr('Cancelar'))}
          </button>
        `;
      }

      return `
        <tr>
          <td><strong style="color: var(--primary);">${refSafe}</strong></td>
          <td>${pkgTitle}</td>
          <td>${escapeHtml(formatLimaDate(b.booking_date))}</td>
          <td>${Number(b.travelers) || 1}</td>
          <td><strong>${totalAmount}</strong></td>
          <td><span class="badge ${badgeCls}">${escapeHtml(tr(badgeText))}</span></td>
          <td style="text-align: right;">
            <div class="booking-actions-row">
              ${actionsHtml}
            </div>
          </td>
        </tr>
      `;
    }).join('');

    if (container) container.innerHTML = rowsHtml;
    if (fullContainer) fullContainer.innerHTML = rowsHtml;
  } catch (err) {
    if (container) {
      container.innerHTML = `<tr><td colspan="7" style="text-align: center; padding: 24px; color: var(--text-dim);">Inicia sesión nuevamente para ver tus reservas.</td></tr>`;
    }
  }
}

function openEditBookingModal(refCode) {
  const b = clientBookingsMap[refCode];
  if (!b) return;
  showInlineBanner('ebStatusBanner', '');

  const pkgSelect = document.getElementById('ebPackage');
  if (pkgSelect) {
    const pkgs = getStoredPackages();
    pkgSelect.innerHTML = pkgs.map(p => `<option value="${Number(p.id)}">${escapeHtml(p.name)} (${escapeHtml(formatMoney(p.price, b.currency || 'PEN'))})</option>`).join('');
    pkgSelect.value = String(b.package_id || pkgs[0]?.id || 1);
  }

  document.getElementById('ebReferenceCode').value = b.reference_code;
  document.getElementById('ebRefBadge').innerText = b.reference_code;
  const dateInp = document.getElementById('ebDate');
  dateInp.value = b.booking_date || '';
  dateInp.min = getLimaTodayISO();

  document.getElementById('ebTravelers').value = b.travelers || 1;
  document.getElementById('ebCurrency').value = b.currency || 'PEN';
  document.getElementById('ebTitularName').value = b.titular_name || '';
  document.getElementById('ebTitularDoc').value = b.titular_doc || '';
  document.getElementById('ebTitularPhone').value = b.titular_phone || '';
  document.getElementById('ebTitularEmail').value = b.titular_email || '';
  document.getElementById('ebHotelPickup').value = b.hotel_pickup || '';
  document.getElementById('ebNotes').value = b.notes || '';

  updateEditBookingTotalPreview();
  const modal = document.getElementById('editBookingModal');
  if (modal) modal.classList.add('show');
}

function updateEditBookingTotalPreview() {
  const pkgId = Number(document.getElementById('ebPackage')?.value || 1);
  const travelers = Math.max(1, parseInt(document.getElementById('ebTravelers')?.value || '1', 10));
  const curCode = document.getElementById('ebCurrency')?.value || 'PEN';
  const pkg = getStoredPackages().find(p => Number(p.id) === pkgId);
  const totalPen = (pkg ? Number(pkg.price) : 0) * travelers;
  const prevEl = document.getElementById('ebTotalPreview');
  if (prevEl) {
    prevEl.innerText = formatMoney(totalPen, curCode);
  }
}

function closeEditBookingModal() {
  const modal = document.getElementById('editBookingModal');
  if (modal) modal.classList.remove('show');
}

async function handleEditBookingSubmit(e) {
  e.preventDefault();
  showInlineBanner('ebStatusBanner', '');
  const refCode = document.getElementById('ebReferenceCode').value.trim();
  const btn = document.getElementById('btnSaveEditBooking');
  if (btn) {
    btn.disabled = true;
    btn.innerText = 'Guardando...';
  }

  try {
    const payload = {
      package_id: Number(document.getElementById('ebPackage').value),
      booking_date: document.getElementById('ebDate').value,
      travelers: parseInt(document.getElementById('ebTravelers').value, 10),
      currency: document.getElementById('ebCurrency').value,
      titular_name: document.getElementById('ebTitularName').value.trim(),
      titular_doc: document.getElementById('ebTitularDoc').value.trim(),
      titular_phone: document.getElementById('ebTitularPhone').value.trim(),
      titular_email: document.getElementById('ebTitularEmail').value.trim(),
      hotel_pickup: document.getElementById('ebHotelPickup').value.trim(),
      notes: document.getElementById('ebNotes').value.trim()
    };

    const res = await apiFetch(`/bookings/${encodeURIComponent(refCode)}`, {
      method: 'PUT',
      body: JSON.stringify(payload)
    });
    const data = await parseResponseJson(res);
    if (!res.ok) throw new Error(data.error || 'No se pudo actualizar la reserva');

    closeEditBookingModal();
    const adminView = document.getElementById('view-admin-dashboard');
    if (adminView && adminView.classList.contains('active')) {
      await Promise.all([loadAdminBookings(), loadAdminOverview()]);
    } else {
      await initClientDashboard();
    }
  } catch (err) {
    showInlineBanner('ebStatusBanner', err.message, 'error');
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerText = 'Guardar Cambios';
    }
  }
}

function openDeleteBookingModal(refCode, actionMode = 'cancel') {
  const b = clientBookingsMap[refCode];
  pendingDeleteRefCode = refCode;
  pendingDeleteAction = actionMode;
  const codeEl = document.getElementById('dbCodeLabel');
  const pkgEl = document.getElementById('dbPkgLabel');
  const descEl = document.getElementById('dbDescLabel');
  const modal = document.getElementById('deleteBookingModal');
  const titleEl = modal?.querySelector('h3');
  const btn = document.getElementById('btnConfirmDeleteBooking');
  const safePkg = escapeHtml(b?.package_name || 'Tour Buganvilla');
  const safeCode = escapeHtml(refCode);

  if (descEl) {
    if (actionMode === 'cancel') {
      descEl.innerHTML = `¿Seguro que deseas cancelar tu reserva <strong id="dbCodeLabel">${safeCode}</strong> (<span id="dbPkgLabel">${safePkg}</span>)? Te enviaremos un correo confirmando la cancelación.`;
    } else {
      descEl.innerHTML = `¿Seguro que deseas eliminar permanentemente la reserva <strong id="dbCodeLabel">${safeCode}</strong> (<span id="dbPkgLabel">${safePkg}</span>)? Esta acción no se puede deshacer.`;
    }
  } else {
    if (codeEl) codeEl.innerText = refCode;
    if (pkgEl) pkgEl.innerText = b?.package_name || 'Tour Buganvilla';
  }

  if (titleEl) {
    titleEl.innerText = actionMode === 'cancel' ? 'Cancelar Reserva' : 'Eliminar Reserva';
  }
  if (btn) {
    btn.innerText = actionMode === 'cancel' ? 'Sí, Cancelar Reserva' : 'Sí, Eliminar Reserva';
  }
  if (modal) modal.classList.add('show');
}

function closeDeleteBookingModal() {
  pendingDeleteRefCode = null;
  const modal = document.getElementById('deleteBookingModal');
  if (modal) modal.classList.remove('show');
}

async function confirmDeleteBooking() {
  if (!pendingDeleteRefCode) return;
  const ref = pendingDeleteRefCode;
  const action = pendingDeleteAction;
  const btn = document.getElementById('btnConfirmDeleteBooking');
  if (btn) {
    btn.disabled = true;
    btn.innerText = action === 'cancel' ? 'Cancelando...' : 'Eliminando...';
  }
  try {
    const endpoint = action === 'cancel'
      ? `/bookings/${encodeURIComponent(ref)}/cancel`
      : `/bookings/${encodeURIComponent(ref)}`;
    const method = action === 'cancel' ? 'POST' : 'DELETE';
    const res = await apiFetch(endpoint, { method });
    const data = await parseResponseJson(res);
    if (!res.ok) throw new Error(data.error || 'No se pudo procesar la reserva');

    closeDeleteBookingModal();
    await initClientDashboard();

    if (action === 'cancel') {
      const target = data.data?.cancellation_email_target;
      const emailed = Boolean(data.data?.cancellation_emailed);
      const msg = emailed && target
        ? `Reserva ${ref} cancelada. Enviamos la confirmación por correo a ${target}.`
        : `Reserva ${ref} cancelada correctamente.`;
      showInlineBanner('clientBookingsBanner', msg, 'success');
      showInlineBanner('clientFullBookingsBanner', msg, 'success');
    } else {
      const msg = `Reserva ${ref} eliminada de tu historial.`;
      showInlineBanner('clientBookingsBanner', msg, 'success');
      showInlineBanner('clientFullBookingsBanner', msg, 'success');
    }
  } catch (err) {
    closeDeleteBookingModal();
    alert(err.message || 'No se pudo procesar la reserva.');
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerText = action === 'cancel' ? 'Sí, Cancelar Reserva' : 'Sí, Eliminar Reserva';
    }
  }
}

function populateProfileFields(user) {
  if (!user) return;
  const pName = document.getElementById('pName');
  const pPhone = document.getElementById('pPhone');
  const pDocType = document.getElementById('pDocType');
  const pDocNumber = document.getElementById('pDocNumber');
  const p2fa = document.getElementById('pTwoFactorToggle');
  const secEmail = document.getElementById('secEmail');

  if (pName) pName.value = user.name || '';
  if (pPhone) pPhone.value = user.phone || '';
  if (pDocType) pDocType.value = user.document_type || 'DNI';
  if (pDocNumber) pDocNumber.value = user.document_number || '';
  if (p2fa) p2fa.checked = Boolean(user.two_factor_enabled);
  if (secEmail) secEmail.value = user.email || '';
}

async function refreshClientProfileData() {
  try {
    const res = await apiFetch('/auth/profile', { method: 'GET' });
    if (res.ok) {
      const pData = (await parseResponseJson(res)).data;
      if (pData) {
        setCurrentUser(pData, getAuthToken());
        populateProfileFields(pData);
        renderUserAvatar(pData.avatar_url, pData.name);
        applyUserTheme(pData.theme_preference || 'light');
      }
    }
  } catch (_) {}
}

async function handleSaveProfile(e) {
  e.preventDefault();
  showInlineBanner('profileStatusBanner', '');
  const name = document.getElementById('pName')?.value.trim();
  const phone = document.getElementById('pPhone')?.value.trim();
  const document_type = document.getElementById('pDocType')?.value || 'DNI';
  const document_number = document.getElementById('pDocNumber')?.value.trim() || '';

  const payload = {
    name,
    phone,
    document_type,
    document_number,
    theme_preference: selectedThemePreference
  };
  if (pendingAvatarDataUrl !== null) {
    payload.avatar_url = pendingAvatarDataUrl;
  }

  try {
    const res = await apiFetch('/auth/profile', {
      method: 'PUT',
      body: JSON.stringify(payload)
    });
    const data = await parseResponseJson(res);
    if (!res.ok) throw new Error(data.error || 'No se pudo actualizar el perfil');
    const updatedUser = data.data;
    pendingAvatarDataUrl = null;
    setCurrentUser(updatedUser, getAuthToken());
    populateProfileFields(updatedUser);
    renderUserAvatar(updatedUser.avatar_url, updatedUser.name);
    applyUserTheme(updatedUser.theme_preference);
    showInlineBanner('profileStatusBanner', 'Perfil y preferencias guardados correctamente.', 'success');
  } catch (err) {
    showInlineBanner('profileStatusBanner', err.message, 'error');
  }
}

async function handleToggle2FA(enabled) {
  showInlineBanner('credStatusBanner', '');
  try {
    const res = await apiFetch('/auth/security-settings', {
      method: 'PUT',
      body: JSON.stringify({ two_factor_enabled: Boolean(enabled) })
    });
    const data = await parseResponseJson(res);
    if (!res.ok) throw new Error(data.error || 'Error al actualizar verificación en 2 pasos');
    const u = data.data;
    setCurrentUser(u, getAuthToken());
    populateProfileFields(u);
    showInlineBanner('credStatusBanner', `Verificación en 2 pasos por correo ${enabled ? 'activada' : 'desactivada'}.`, 'success');
  } catch (err) {
    showInlineBanner('credStatusBanner', err.message, 'error');
  }
}

async function handleUpdateCredentials(e) {
  e.preventDefault();
  showInlineBanner('credStatusBanner', '');
  const newEmail = document.getElementById('secEmail')?.value.trim();
  const currentPassword = document.getElementById('secCurrentPass')?.value || '';
  const newPassword = document.getElementById('secNewPass')?.value || '';
  const confirmPassword = document.getElementById('secConfirmPass')?.value || '';

  if (newPassword && newPassword !== confirmPassword) {
    showInlineBanner('credStatusBanner', 'La nueva contraseña y su confirmación no coinciden.', 'error');
    return;
  }

  try {
    const res = await apiFetch('/auth/security-settings', {
      method: 'PUT',
      body: JSON.stringify({
        new_email: newEmail,
        current_password: currentPassword,
        new_password: newPassword
      })
    });
    const data = await parseResponseJson(res);
    if (!res.ok) throw new Error(data.error || 'No se pudo solicitar el cambio');

    if (data.requires_otp) {
      const payload = data.data || data;
      pendingCredChangeChallengeToken = payload.challenge_token;
      openOtpModal(payload.email || getCurrentUser()?.email, 'cred_change');
      return;
    }

    const updatedUser = data.data;
    setCurrentUser(updatedUser, getAuthToken());
    populateProfileFields(updatedUser);
    showInlineBanner('credStatusBanner', 'Configuración actualizada correctamente.', 'success');
  } catch (err) {
    showInlineBanner('credStatusBanner', err.message, 'error');
  }
}

/* ==========================================================================
   PUBLIC SITE CONTENT (CONTROLLED BY ADMIN CMS)
   ========================================================================== */
let currentSiteContent = {};

function sanitizeHeroTitleHtml(raw) {
  const escaped = escapeHtml(raw || '');
  return escaped.replace(/&lt;i&gt;/gi, '<i>').replace(/&lt;\/i&gt;/gi, '</i>');
}

function applySiteContent(cfg) {
  if (!cfg || typeof cfg !== 'object') return;
  currentSiteContent = cfg;

  const promoBar = document.getElementById('sitePromoBar');
  const promoText = document.getElementById('sitePromoText');
  if (promoBar) {
    const enabled = String(cfg.promo_banner_enabled) === 'true';
    promoBar.style.display = enabled ? 'block' : 'none';
    if (promoText && cfg.promo_banner_text) promoText.textContent = cfg.promo_banner_text;
  }

  const hTitle = document.getElementById('pubHeroTitle');
  if (hTitle && cfg.hero_title) hTitle.innerHTML = sanitizeHeroTitleHtml(cfg.hero_title);

  const hSub = document.getElementById('pubHeroSubtitle');
  if (hSub && cfg.hero_subtitle) hSub.textContent = cfg.hero_subtitle;

  const cta1 = document.getElementById('pubHeroCtaPrimary');
  if (cta1 && cfg.hero_cta_primary) cta1.textContent = cfg.hero_cta_primary;

  const cta2 = document.getElementById('pubHeroCtaSecondary');
  if (cta2 && cfg.hero_cta_secondary) cta2.textContent = cfg.hero_cta_secondary;

  const sectionToggles = {
    experiencias: cfg.show_section_experiencias,
    destinos: cfg.show_section_destinos,
    paquetes: cfg.show_section_paquetes,
    institucional: cfg.show_section_institucional,
    contacto: cfg.show_section_contacto,
  };
  Object.entries(sectionToggles).forEach(([secId, val]) => {
    const el = document.getElementById(secId);
    if (el && val !== undefined) {
      el.style.display = String(val) === 'false' ? 'none' : '';
    }
  });

  const waFloat = document.getElementById('whatsappFloatBtn');
  if (waFloat) {
    if (cfg.show_whatsapp_float !== undefined) {
      waFloat.style.display = String(cfg.show_whatsapp_float) === 'false' ? 'none' : 'flex';
    }
    if (cfg.company_whatsapp_raw) {
      COMPANY.whatsappRaw = cfg.company_whatsapp_raw;
      waFloat.href = `https://wa.me/${encodeURIComponent(cfg.company_whatsapp_raw)}?text=Hola%20Buganvilla%20Tours,%20deseo%20informaci%C3%B3n%20sobre%20los%20paquetes%20en%20Ica`;
    }
  }

  const addrEl = document.getElementById('pubContactAddress');
  if (addrEl && cfg.company_address) addrEl.textContent = cfg.company_address;

  const phoneEl = document.getElementById('pubContactPhone');
  if (phoneEl && cfg.company_phone) phoneEl.textContent = cfg.company_phone;

  const emailEl = document.getElementById('pubContactEmail');
  if (emailEl && cfg.company_email) emailEl.textContent = cfg.company_email;

  const yapeEl = document.getElementById('pubYapeNumber');
  if (yapeEl && cfg.yape_number) yapeEl.textContent = cfg.yape_number;

  const misionEl = document.getElementById('pubMisionText');
  if (misionEl && cfg.company_mision) misionEl.textContent = `"${cfg.company_mision}"`;

  const visionEl = document.getElementById('pubVisionText');
  if (visionEl && cfg.company_vision) visionEl.textContent = `"${cfg.company_vision}"`;
}

async function loadPublicSiteContent() {
  try {
    const res = await fetch(`${API_BASE}/info/site-content`);
    if (res.ok) {
      const data = await res.json();
      if (data.data) applySiteContent(data.data);
    }
  } catch (_) {}
}

/* ==========================================================================
   LIVE DESTINATIONS LOADER (CONTROLLED BY ADMIN DESTINATIONS TAB)
   ========================================================================== */
let liveDestinations = [];

function renderHomeDestinations() {
  const grid = document.getElementById('homeDestinationsGrid');
  if (!grid || !liveDestinations.length) return;
  const ctaTxt = typeof t === 'function' ? t('Explorar paquetes →') : 'Explorar paquetes →';

  grid.innerHTML = liveDestinations.map((rawDest, idx) => {
    const d = typeof translateDestinationData === 'function' ? translateDestinationData(rawDest) : rawDest;
    const delayCls = `delay-${(idx % 3) + 1}`;
    const fk = escapeHtml(d.filter_key || 'all');
    const imgSafe = escapeHtml(d.image_url || 'frontend/images/hero-huacachina.jpg');
    return `
      <div class="dest-card reveal-up is-visible ${delayCls}" onclick="selectDestinationAndFilter('${fk}')">
        <div class="dest-card-bg" style="background-image: url('${imgSafe}');"></div>
        <div class="dest-card-overlay">
          <span class="dest-tag">${escapeHtml(d.tag || 'Ica · Perú')}</span>
          <h3 class="dest-name">${escapeHtml(d.name)}</h3>
          <p class="dest-desc">${escapeHtml(d.description)}</p>
          <div class="dest-action-pill">
            <span>${escapeHtml(ctaTxt)}</span>
          </div>
        </div>
      </div>
    `;
  }).join('');
}

async function loadLiveDestinations() {
  const grid = document.getElementById('homeDestinationsGrid');
  if (!grid) return;
  try {
    const res = await fetch(`${API_BASE}/tours/destinations`);
    if (!res.ok) return;
    const data = await res.json();
    const list = data.data || [];
    if (!list.length) return;
    liveDestinations = list;
    renderHomeDestinations();
  } catch (_) {}
}

/* ==========================================================================
   ADMIN DASHBOARD CONTROLLER (RBAC PROTECTED + 15 MIN IDLE TIMEOUT)
   ========================================================================== */
let adminPackagesMap = {};
let adminDestinationsMap = {};
let adminAllBookingsCache = [];
let activeAdminBookingFilter = 'all';

function _bookingStatusBadgeHtml(status) {
  const st = (status || 'pendiente').toLowerCase();
  if (st === 'confirmada') return `<span class="badge badge-teal">Confirmada</span>`;
  if (st === 'completada') return `<span class="badge badge-primary">Completada</span>`;
  if (st === 'cancelada') return `<span class="badge badge-danger">Cancelada</span>`;
  return `<span class="badge badge-gold">Pendiente</span>`;
}

function switchAdminView(tabKey) {
  ['kpis', 'reservas', 'paquetes', 'destinos', 'usuarios', 'perfil'].forEach(k => {
    const el = document.getElementById(`aTab-${k}`);
    const btn = document.getElementById(`aBtn-${k}`);
    if (el) el.style.display = (k === tabKey) ? 'block' : 'none';
    if (btn) btn.classList.toggle('active', k === tabKey);
  });

  if (tabKey === 'kpis') loadAdminOverview();
  else if (tabKey === 'reservas') loadAdminBookings();
  else if (tabKey === 'paquetes') loadAdminPackages();
  else if (tabKey === 'destinos') loadAdminDestinations();
  else if (tabKey === 'usuarios') loadAdminUsersAndMessages();
  else if (tabKey === 'perfil') populateAdminProfile();
}

async function initAdminDashboard() {
  const user = getCurrentUser();
  if (!user || user.role !== 'admin') {
    navigate('home');
    return;
  }
  const nameEl = document.getElementById('aSideName');
  if (nameEl) nameEl.innerText = user.name || 'Administración';
  renderUserAvatar(user.avatar_url, user.name || 'A');
  applyUserTheme(user.theme_preference || localStorage.getItem('buganvilla_theme') || 'light');

  switchAdminView('kpis');
}

async function loadAdminOverview() {
  const clockEl = document.getElementById('admLimaClock');
  if (clockEl) clockEl.innerText = formatLimaDateTimeNow();

  try {
    const res = await apiFetch('/admin/overview', { method: 'GET' });
    if (!res.ok) return;
    const d = (await parseResponseJson(res)).data || {};

    const revEl = document.getElementById('admKpiRevenue');
    const bkEl = document.getElementById('admKpiBookings');
    const usrEl = document.getElementById('admKpiUsers');
    const trEl = document.getElementById('admKpiTours');
    const msgBadge = document.getElementById('admKpiMessagesBadge');

    if (revEl) revEl.innerText = `S/. ${Number(d.confirmed_revenue_pen || 0).toLocaleString('es-PE', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
    if (bkEl) bkEl.innerText = String(d.active_bookings || 0);
    if (usrEl) usrEl.innerText = String(d.total_users || 0);
    if (trEl) trEl.innerText = `${d.active_tours || 0} Tours · ${d.active_destinations || 0} Dest.`;
    if (msgBadge) msgBadge.innerText = `${d.unread_messages || 0} consultas nuevas`;

    // Interactive status summary chips
    const chipsEl = document.getElementById('admStatusSummaryChips');
    if (chipsEl) {
      const sc = d.status_counts || {};
      const items = [
        { key: 'confirmada', label: 'Confirmadas', count: sc.confirmada || 0, cls: 'badge-teal' },
        { key: 'pendiente', label: 'Pendientes', count: sc.pendiente || 0, cls: 'badge-gold' },
        { key: 'completada', label: 'Completadas', count: sc.completada || 0, cls: 'badge-primary' },
        { key: 'cancelada', label: 'Canceladas', count: sc.cancelada || 0, cls: 'badge-danger' },
      ];
      chipsEl.innerHTML = items.map(it => `
        <button type="button" class="adm-status-chip" onclick="jumpToAdminBookingsFilter('${it.key}')">
          <span class="badge ${it.cls}">${it.label}</span>
          <strong>${it.count}</strong>
        </button>
      `).join('');
    }

    // Monthly revenue bars
    const chartEl = document.getElementById('admMonthlyChart');
    if (chartEl) {
      const series = d.monthly_revenue || [];
      if (!series.length) {
        chartEl.innerHTML = `<div style="width: 100%; text-align: center; color: var(--text-dim); align-self: center;">Aún no hay ingresos confirmados registrados.</div>`;
      } else {
        const maxVal = Math.max(...series.map(s => Number(s.total_pen) || 1), 1);
        chartEl.innerHTML = series.map((s, idx) => {
          const pct = Math.max(14, Math.round((Number(s.total_pen) / maxVal) * 100));
          const isLast = idx === series.length - 1;
          return `
            <div style="flex: 1; display: flex; flex-direction: column; align-items: center; gap: 8px; height: 100%; justify-content: flex-end;" title="${escapeHtml(s.month)}: S/. ${Number(s.total_pen).toFixed(2)}">
              <small style="font-size: 0.72rem; font-weight: 700; color: var(--text-muted);">S/. ${Number(s.total_pen).toFixed(0)}</small>
              <div style="width: 100%; max-width: 64px; background: ${isLast ? 'var(--primary)' : 'var(--primary-soft)'}; height: ${pct}%; border-radius: 8px 8px 4px 4px; transition: height 0.4s ease;"></div>
              <span style="font-size: 0.75rem; font-weight: ${isLast ? '700' : '500'}; color: ${isLast ? 'var(--primary)' : 'var(--text-dim)'};">${escapeHtml(s.month)}</span>
            </div>
          `;
        }).join('');
      }
    }

    // Payment methods breakdown
    const payEl = document.getElementById('admPaymentBreakdown');
    if (payEl) {
      const pb = d.payment_breakdown || [];
      if (!pb.length) {
        payEl.innerHTML = `<div style="color: var(--text-dim); font-size: 0.88rem;">Aún no hay pagos registrados.</div>`;
      } else {
        payEl.innerHTML = pb.map(item => `
          <div>
            <div style="display: flex; justify-content: space-between; font-size: 0.84rem; margin-bottom: 5px;">
              <strong>${escapeHtml(item.method)}</strong>
              <span style="color: var(--text-muted);">${item.count} pago(s) · <strong>${item.pct}%</strong></span>
            </div>
            <div style="height: 8px; background: var(--bg-subtle); border-radius: 999px; overflow: hidden;">
              <div style="height: 100%; width: ${Math.max(6, item.pct)}%; background: linear-gradient(90deg, var(--primary), var(--accent-gold)); border-radius: 999px;"></div>
            </div>
          </div>
        `).join('');
      }
    }

    // Recent bookings preview
    const recentBody = document.getElementById('admRecentBookingsBody');
    if (recentBody) {
      const recent = d.recent_bookings || [];
      if (!recent.length) {
        recentBody.innerHTML = `<tr><td colspan="6" style="text-align: center; padding: 20px; color: var(--text-dim);">No hay reservas registradas todavía.</td></tr>`;
      } else {
        recentBody.innerHTML = recent.map(b => `
          <tr>
            <td><strong style="color: var(--primary);">${escapeHtml(b.reference_code)}</strong></td>
            <td>${escapeHtml(b.titular_name)}</td>
            <td>${escapeHtml(b.package_name || 'Tour')}</td>
            <td>${escapeHtml(formatLimaDate(b.booking_date))}</td>
            <td><strong>${escapeHtml(b.total_formatted || '')}</strong></td>
            <td>${_bookingStatusBadgeHtml(b.status)}</td>
          </tr>
        `).join('');
      }
    }
  } catch (_) {}
}

function jumpToAdminBookingsFilter(statusKey) {
  activeAdminBookingFilter = statusKey;
  switchAdminView('reservas');
}

function filterAdminBookings(statusKey) {
  activeAdminBookingFilter = statusKey;
  document.querySelectorAll('#adminBookingFilters .filter-btn').forEach(btn => {
    btn.classList.toggle('active', btn.getAttribute('data-bfilter') === statusKey);
  });
  renderAdminBookingsTable();
}

function renderAdminBookingsTable() {
  const tbody = document.getElementById('adminBookingsTable');
  if (!tbody) return;
  const filtered = activeAdminBookingFilter === 'all'
    ? adminAllBookingsCache
    : adminAllBookingsCache.filter(b => (b.status || '').toLowerCase() === activeAdminBookingFilter);

  if (!filtered.length) {
    tbody.innerHTML = `<tr><td colspan="7" style="text-align: center; padding: 28px; color: var(--text-dim);">No hay reservas en esta categoría.</td></tr>`;
    return;
  }

  tbody.innerHTML = filtered.map(b => `
    <tr>
      <td><strong style="color: var(--primary);">${escapeHtml(b.reference_code)}</strong></td>
      <td>
        <div style="font-weight: 700;">${escapeHtml(b.titular_name)}</div>
        <small style="color: var(--text-dim);">${escapeHtml(b.titular_email)}</small>
      </td>
      <td>${escapeHtml(b.package_name || 'Tour')}</td>
      <td>${escapeHtml(formatLimaDate(b.booking_date))}</td>
      <td>${Number(b.travelers) || 1}</td>
      <td><strong>${escapeHtml(b.total_formatted || '')}</strong></td>
      <td>${_bookingStatusBadgeHtml(b.status)}</td>
    </tr>
  `).join('');
}

async function loadAdminBookings() {
  const tbody = document.getElementById('adminBookingsTable');
  if (!tbody) return;
  tbody.innerHTML = `<tr><td colspan="7" style="text-align: center; padding: 24px;">Cargando reservas...</td></tr>`;
  try {
    const res = await apiFetch('/admin/bookings', { method: 'GET' });
    if (!res.ok) throw new Error('Sin permisos');
    adminAllBookingsCache = (await parseResponseJson(res)).data || [];
    document.querySelectorAll('#adminBookingFilters .filter-btn').forEach(btn => {
      btn.classList.toggle('active', btn.getAttribute('data-bfilter') === activeAdminBookingFilter);
    });
    renderAdminBookingsTable();
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="7" style="text-align: center; padding: 24px; color: var(--text-dim);">No se pudieron cargar las reservas.</td></tr>`;
  }
}

async function loadAdminPackages() {
  const tbody = document.getElementById('adminPackagesTable');
  if (!tbody) return;
  tbody.innerHTML = `<tr><td colspan="7" style="text-align: center; padding: 24px;">Cargando paquetes...</td></tr>`;
  try {
    const res = await apiFetch('/admin/packages', { method: 'GET' });
    if (!res.ok) throw new Error('Sin permisos');
    const list = (await parseResponseJson(res)).data || [];
    adminPackagesMap = {};
    list.forEach(p => { adminPackagesMap[p.id] = p; });

    tbody.innerHTML = list.map(p => `
      <tr>
        <td>#${Number(p.id)}</td>
        <td>
          <div style="font-weight: 700;">${escapeHtml(p.name)}</div>
          <small style="color: var(--text-dim);">Cupo máx: ${Number(p.max_capacity || 20)} pax</small>
        </td>
        <td><span class="badge badge-primary">${escapeHtml(p.category)}</span></td>
        <td>${escapeHtml(p.duration)}</td>
        <td><strong>S/. ${Number(p.price_pen || p.price).toFixed(2)}</strong></td>
        <td>
          <span class="badge ${p.is_active ? 'badge-teal' : 'badge-gold'}">${p.is_active ? 'Visible' : 'Oculto'}</span>
        </td>
        <td style="text-align: right;">
          <div class="booking-actions-row">
            <button type="button" class="btn-booking-edit" onclick="openAdminPackageModal(${Number(p.id)})">Editar</button>
            <button type="button" class="btn-booking-edit" onclick="toggleAdminPackageActive(${Number(p.id)}, ${p.is_active ? 'false' : 'true'})">${p.is_active ? 'Ocultar' : 'Publicar'}</button>
            <button type="button" class="btn-booking-delete" onclick="deleteAdminPackage(${Number(p.id)})">Eliminar</button>
          </div>
        </td>
      </tr>
    `).join('');
  } catch (_) {
    tbody.innerHTML = `<tr><td colspan="7" style="text-align: center; padding: 24px; color: var(--text-dim);">No se pudieron cargar los paquetes.</td></tr>`;
  }
}

function openAdminPackageModal(pkgId = null) {
  showInlineBanner('apStatusBanner', '');
  const p = pkgId ? adminPackagesMap[pkgId] : null;
  document.getElementById('apModalTitle').innerText = p ? `Editar Paquete #${p.id}` : 'Nuevo Paquete Turístico';
  document.getElementById('apId').value = p ? String(p.id) : '';
  document.getElementById('apName').value = p ? (p.name || '') : '';
  document.getElementById('apCategory').value = p ? (p.category || 'aventura') : 'aventura';
  document.getElementById('apDuration').value = p ? (p.duration || '') : 'Full Day (8 hrs)';
  document.getElementById('apPrice').value = p ? (p.price_pen || p.price || '') : '';
  document.getElementById('apCapacity').value = p ? (p.max_capacity || 20) : 20;
  document.getElementById('apImageUrl').value = p ? (p.image_url || '') : 'frontend/images/hero-huacachina.jpg';
  document.getElementById('apDescription').value = p ? (p.description || '') : '';
  document.getElementById('apHighlights').value = p && Array.isArray(p.highlights) ? p.highlights.join('\n') : '';
  document.getElementById('apIsActive').checked = p ? Boolean(p.is_active) : true;

  document.getElementById('adminPackageModal')?.classList.add('show');
}

function closeAdminPackageModal() {
  document.getElementById('adminPackageModal')?.classList.remove('show');
}

async function handleAdminPackageSubmit(e) {
  e.preventDefault();
  showInlineBanner('apStatusBanner', '');
  const pkgId = document.getElementById('apId').value.trim();
  const btn = document.getElementById('btnSaveAdminPackage');
  if (btn) { btn.disabled = true; btn.innerText = 'Guardando...'; }

  const payload = {
    name: document.getElementById('apName').value.trim(),
    category: document.getElementById('apCategory').value,
    duration: document.getElementById('apDuration').value.trim(),
    price: Number(document.getElementById('apPrice').value),
    max_capacity: parseInt(document.getElementById('apCapacity').value, 10) || 20,
    image_url: document.getElementById('apImageUrl').value.trim(),
    description: document.getElementById('apDescription').value.trim(),
    highlights: document.getElementById('apHighlights').value,
    is_active: document.getElementById('apIsActive').checked
  };

  try {
    const endpoint = pkgId ? `/admin/packages/${pkgId}` : '/admin/packages';
    const method = pkgId ? 'PUT' : 'POST';
    const res = await apiFetch(endpoint, { method, body: JSON.stringify(payload) });
    const data = await parseResponseJson(res);
    if (!res.ok) throw new Error(data.error || 'No se pudo guardar el paquete');

    closeAdminPackageModal();
    await loadAdminPackages();
    await loadLivePackages();
    renderHomePackages('all');
    showInlineBanner('adminPackagesStatus', data.message || 'Paquete guardado correctamente.', 'success');
  } catch (err) {
    showInlineBanner('apStatusBanner', err.message, 'error');
  } finally {
    if (btn) { btn.disabled = false; btn.innerText = 'Guardar Cambios'; }
  }
}

async function toggleAdminPackageActive(pkgId, active) {
  showInlineBanner('adminPackagesStatus', '');
  try {
    const res = await apiFetch(`/admin/packages/${pkgId}`, {
      method: 'PUT',
      body: JSON.stringify({ is_active: Boolean(active) })
    });
    if (!res.ok) throw new Error('No se pudo cambiar la visibilidad');
    await loadAdminPackages();
    await loadLivePackages();
    renderHomePackages('all');
    showInlineBanner('adminPackagesStatus', `Paquete ${active ? 'publicado' : 'ocultado'} en la página pública.`, 'success');
  } catch (err) {
    showInlineBanner('adminPackagesStatus', err.message, 'error');
  }
}

async function deleteAdminPackage(pkgId) {
  showInlineBanner('adminPackagesStatus', '');
  try {
    const res = await apiFetch(`/admin/packages/${pkgId}`, { method: 'DELETE' });
    const data = await parseResponseJson(res);
    if (!res.ok) throw new Error(data.error || 'No se pudo eliminar el paquete');
    await loadAdminPackages();
    await loadLivePackages();
    renderHomePackages('all');
    showInlineBanner('adminPackagesStatus', data.message || 'Paquete actualizado.', 'success');
  } catch (err) {
    showInlineBanner('adminPackagesStatus', err.message, 'error');
  }
}

async function loadAdminDestinations() {
  const tbody = document.getElementById('adminDestinationsTable');
  if (!tbody) return;
  tbody.innerHTML = `<tr><td colspan="5" style="text-align: center; padding: 24px;">Cargando destinos...</td></tr>`;
  try {
    const res = await apiFetch('/admin/destinations', { method: 'GET' });
    if (!res.ok) throw new Error('Sin permisos');
    const list = (await parseResponseJson(res)).data || [];
    adminDestinationsMap = {};
    list.forEach(d => { adminDestinationsMap[d.id] = d; });

    tbody.innerHTML = list.map(d => `
      <tr>
        <td>
          <div style="font-weight: 700;">${escapeHtml(d.name)}</div>
          <small style="color: var(--text-dim);">${escapeHtml((d.description || '').slice(0, 75))}...</small>
        </td>
        <td><span class="badge badge-primary">${escapeHtml(d.tag)}</span></td>
        <td>${escapeHtml(d.filter_key)}</td>
        <td><span class="badge ${d.is_active ? 'badge-teal' : 'badge-gold'}">${d.is_active ? 'Visible' : 'Oculto'}</span></td>
        <td style="text-align: right;">
          <div class="booking-actions-row">
            <button type="button" class="btn-booking-edit" onclick="openAdminDestinationModal(${Number(d.id)})">Editar</button>
            <button type="button" class="btn-booking-edit" onclick="toggleAdminDestinationActive(${Number(d.id)}, ${d.is_active ? 'false' : 'true'})">${d.is_active ? 'Ocultar' : 'Publicar'}</button>
            <button type="button" class="btn-booking-delete" onclick="deleteAdminDestination(${Number(d.id)})">Eliminar</button>
          </div>
        </td>
      </tr>
    `).join('');
  } catch (_) {
    tbody.innerHTML = `<tr><td colspan="5" style="text-align: center; padding: 24px; color: var(--text-dim);">No se pudieron cargar los destinos.</td></tr>`;
  }
}

function openAdminDestinationModal(destId = null) {
  showInlineBanner('adStatusBanner', '');
  const d = destId ? adminDestinationsMap[destId] : null;
  document.getElementById('adModalTitle').innerText = d ? `Editar Destino` : 'Nuevo Destino Turístico';
  document.getElementById('adId').value = d ? String(d.id) : '';
  document.getElementById('adName').value = d ? (d.name || '') : '';
  document.getElementById('adTag').value = d ? (d.tag || '') : 'Ica · Perú';
  document.getElementById('adFilterKey').value = d ? (d.filter_key || 'all') : 'all';
  document.getElementById('adImageUrl').value = d ? (d.image_url || '') : 'frontend/images/paracas-playa-roja.jpg';
  document.getElementById('adDescription').value = d ? (d.description || '') : '';
  document.getElementById('adIsActive').checked = d ? Boolean(d.is_active) : true;
  document.getElementById('adminDestinationModal')?.classList.add('show');
}

function closeAdminDestinationModal() {
  document.getElementById('adminDestinationModal')?.classList.remove('show');
}

async function handleAdminDestinationSubmit(e) {
  e.preventDefault();
  showInlineBanner('adStatusBanner', '');
  const destId = document.getElementById('adId').value.trim();
  const btn = document.getElementById('btnSaveAdminDestination');
  if (btn) { btn.disabled = true; btn.innerText = 'Guardando...'; }

  const payload = {
    name: document.getElementById('adName').value.trim(),
    tag: document.getElementById('adTag').value.trim(),
    filter_key: document.getElementById('adFilterKey').value,
    image_url: document.getElementById('adImageUrl').value.trim(),
    description: document.getElementById('adDescription').value.trim(),
    is_active: document.getElementById('adIsActive').checked
  };

  try {
    const endpoint = destId ? `/admin/destinations/${destId}` : '/admin/destinations';
    const method = destId ? 'PUT' : 'POST';
    const res = await apiFetch(endpoint, { method, body: JSON.stringify(payload) });
    const data = await parseResponseJson(res);
    if (!res.ok) throw new Error(data.error || 'No se pudo guardar el destino');

    closeAdminDestinationModal();
    await loadAdminDestinations();
    await loadLiveDestinations();
    showInlineBanner('adminDestinationsStatus', data.message || 'Destino guardado correctamente.', 'success');
  } catch (err) {
    showInlineBanner('adStatusBanner', err.message, 'error');
  } finally {
    if (btn) { btn.disabled = false; btn.innerText = 'Guardar Cambios'; }
  }
}

async function toggleAdminDestinationActive(destId, active) {
  showInlineBanner('adminDestinationsStatus', '');
  try {
    const res = await apiFetch(`/admin/destinations/${destId}`, {
      method: 'PUT',
      body: JSON.stringify({ is_active: Boolean(active) })
    });
    if (!res.ok) throw new Error('No se pudo cambiar la visibilidad');
    await loadAdminDestinations();
    await loadLiveDestinations();
    showInlineBanner('adminDestinationsStatus', `Destino ${active ? 'publicado' : 'ocultado'} en la página principal.`, 'success');
  } catch (err) {
    showInlineBanner('adminDestinationsStatus', err.message, 'error');
  }
}

async function deleteAdminDestination(destId) {
  showInlineBanner('adminDestinationsStatus', '');
  try {
    const res = await apiFetch(`/admin/destinations/${destId}`, { method: 'DELETE' });
    const data = await parseResponseJson(res);
    if (!res.ok) throw new Error(data.error || 'No se pudo eliminar el destino');
    await loadAdminDestinations();
    await loadLiveDestinations();
    showInlineBanner('adminDestinationsStatus', data.message || 'Destino eliminado.', 'success');
  } catch (err) {
    showInlineBanner('adminDestinationsStatus', err.message, 'error');
  }
}

async function populateAdminProfile() {
  try {
    const res = await apiFetch('/auth/profile', { method: 'GET' });
    if (res.ok) {
      const u = (await parseResponseJson(res)).data;
      if (u) setCurrentUser(u, getAuthToken());
    }
  } catch (_) {}

  const user = getCurrentUser();
  if (!user) return;
  pendingAvatarDataUrl = null;
  renderUserAvatar(user.avatar_url, user.name || 'A');
  applyUserTheme(user.theme_preference || localStorage.getItem('buganvilla_theme') || 'light');

  const n = document.getElementById('apProfName');
  const p = document.getElementById('apProfPhone');
  const dt = document.getElementById('apProfDocType');
  const dn = document.getElementById('apProfDocNumber');
  const em = document.getElementById('aSecEmail');
  const ll = document.getElementById('admLastLoginText');

  if (n) n.value = user.name || '';
  if (p) p.value = user.phone || '';
  if (dt) dt.value = user.document_type || 'DNI';
  if (dn) dn.value = user.document_number || '';
  if (em) em.value = user.email || '';
  if (ll) ll.innerText = user.last_login_at ? `${formatLimaDateTime(user.last_login_at)} (Lima)` : formatLimaDateTimeNow();
}

async function handleSaveAdminProfile(e) {
  e.preventDefault();
  showInlineBanner('adminProfileStatus', '');
  const payload = {
    name: document.getElementById('apProfName')?.value.trim(),
    phone: document.getElementById('apProfPhone')?.value.trim(),
    document_type: document.getElementById('apProfDocType')?.value || 'DNI',
    document_number: document.getElementById('apProfDocNumber')?.value.trim() || '',
    theme_preference: selectedThemePreference
  };
  if (pendingAvatarDataUrl !== null) payload.avatar_url = pendingAvatarDataUrl;

  try {
    const res = await apiFetch('/auth/profile', { method: 'PUT', body: JSON.stringify(payload) });
    const data = await parseResponseJson(res);
    if (!res.ok) throw new Error(data.error || 'No se pudo actualizar el perfil');
    const updatedUser = data.data;
    pendingAvatarDataUrl = null;
    setCurrentUser(updatedUser, getAuthToken());
    const nameEl = document.getElementById('aSideName');
    if (nameEl) nameEl.innerText = updatedUser.name || 'Administración';
    renderUserAvatar(updatedUser.avatar_url, updatedUser.name);
    applyUserTheme(updatedUser.theme_preference);
    showInlineBanner('adminProfileStatus', 'Perfil administrativo actualizado correctamente.', 'success');
  } catch (err) {
    showInlineBanner('adminProfileStatus', err.message, 'error');
  }
}

async function handleUpdateAdminCredentials(e) {
  e.preventDefault();
  showInlineBanner('adminCredStatus', '');
  const newEmail = document.getElementById('aSecEmail')?.value.trim();
  const currentPassword = document.getElementById('aSecCurrentPass')?.value || '';
  const newPassword = document.getElementById('aSecNewPass')?.value || '';
  const confirmPassword = document.getElementById('aSecConfirmPass')?.value || '';

  if (newPassword && newPassword !== confirmPassword) {
    showInlineBanner('adminCredStatus', 'La nueva contraseña y su confirmación no coinciden.', 'error');
    return;
  }

  try {
    const res = await apiFetch('/auth/security-settings', {
      method: 'PUT',
      body: JSON.stringify({
        new_email: newEmail,
        current_password: currentPassword,
        new_password: newPassword
      })
    });
    const data = await parseResponseJson(res);
    if (!res.ok) throw new Error(data.error || 'No se pudo solicitar el cambio');

    if (data.requires_otp) {
      const payload = data.data || data;
      pendingCredChangeChallengeToken = payload.challenge_token;
      openOtpModal(payload.email || getCurrentUser()?.email, 'cred_change', payload.simulated_code || null);
      return;
    }

    const updatedUser = data.data;
    setCurrentUser(updatedUser, getAuthToken());
    showInlineBanner('adminCredStatus', 'Credenciales actualizadas correctamente.', 'success');
  } catch (err) {
    showInlineBanner('adminCredStatus', err.message, 'error');
  }
}

function toggleNewAdminBox() {
  const box = document.getElementById('newAdminCollapseBox');
  const chev = document.getElementById('newAdminChevron');
  if (!box) return;
  const isOpen = box.style.display === 'block';
  box.style.display = isOpen ? 'none' : 'block';
  if (chev) chev.style.transform = isOpen ? 'rotate(0deg)' : 'rotate(180deg)';
}

async function handleCreateNewAdmin(e) {
  e.preventDefault();
  showInlineBanner('newAdminStatusBanner', '');
  const btn = document.getElementById('btnCreateNewAdmin');
  if (btn) { btn.disabled = true; btn.innerText = 'Creando...'; }

  const payload = {
    name: document.getElementById('newAdmName')?.value.trim(),
    email: document.getElementById('newAdmEmail')?.value.trim(),
    phone: document.getElementById('newAdmPhone')?.value.trim() || '',
    password: document.getElementById('newAdmPass')?.value || ''
  };

  try {
    const res = await apiFetch('/admin/admins', {
      method: 'POST',
      body: JSON.stringify(payload)
    });
    const data = await parseResponseJson(res);
    if (!res.ok) throw new Error(data.error || 'No se pudo crear el perfil de administrador');
    e.target.reset();
    showInlineBanner('newAdminStatusBanner', data.message || 'Nuevo administrador agregado correctamente.', 'success');
    loadAdminOverview();
  } catch (err) {
    showInlineBanner('newAdminStatusBanner', err.message, 'error');
  } finally {
    if (btn) { btn.disabled = false; btn.innerText = 'Agregar Administrador'; }
  }
}

async function logoutAllDevices() {
  try {
    await apiFetch('/auth/logout-all', { method: 'POST', skipAuthRedirect: true });
  } catch (_) {}
  stopIdleMonitor();
  setCurrentUser(null);
  navigate('login');
}

async function loadAdminUsersAndMessages() {
  const tbody = document.getElementById('adminUsersTable');
  const msgBox = document.getElementById('adminMessagesList');
  const me = getCurrentUser();

  if (tbody) {
    try {
      const res = await apiFetch('/admin/users', { method: 'GET' });
      const users = res.ok ? ((await parseResponseJson(res)).data || []) : [];
      tbody.innerHTML = users.map(u => {
        const isSelf = me && Number(me.id) === Number(u.id);
        const dateStr = formatLimaDate(u.created_at);
        return `
          <tr>
            <td><strong>${escapeHtml(u.name)}</strong></td>
            <td>${escapeHtml(u.email)}</td>
            <td>${escapeHtml(u.phone || '--')}</td>
            <td>
              <span class="badge ${u.role === 'admin' ? 'badge-primary' : 'badge-teal'}">${u.role === 'admin' ? 'Administrador' : 'Cliente'}</span>
            </td>
            <td>
              <button type="button" class="${u.is_active ? 'btn-booking-edit' : 'btn-booking-delete'}" ${isSelf ? 'disabled' : ''} onclick="handleAdminUserUpdate(${Number(u.id)}, { is_active: ${u.is_active ? 'false' : 'true'} })">
                ${u.is_active ? 'Activa' : 'Suspendida'}
              </button>
            </td>
            <td>${escapeHtml(dateStr)}</td>
          </tr>
        `;
      }).join('');
    } catch (_) {}
  }

  if (msgBox) {
    try {
      const mRes = await apiFetch('/admin/messages', { method: 'GET' });
      const msgs = mRes.ok ? ((await parseResponseJson(mRes)).data || []) : [];
      if (!msgs.length) {
        msgBox.innerHTML = `<p style="color: var(--text-dim); font-size: 0.9rem;">No hay mensajes recibidos todavía.</p>`;
      } else {
        msgBox.innerHTML = msgs.map(m => `
          <div class="admin-msg-card">
            <div>
              <div style="font-weight: 700; margin-bottom: 2px;">${escapeHtml(m.name)} · <span style="color: var(--primary);">${escapeHtml(m.email)}</span></div>
              <div style="font-size: 0.8rem; color: var(--text-dim); margin-bottom: 6px;">Tel: ${escapeHtml(m.phone || '--')} · ${escapeHtml(formatLimaDate(m.created_at))}</div>
              <p style="font-size: 0.88rem; margin: 0;">${escapeHtml(m.message)}</p>
            </div>
            <div>
              ${m.status === 'atendido'
                ? `<span class="badge badge-teal">Atendido</span>`
                : `<button type="button" class="btn-booking-edit" onclick="markAdminMessageAttended(${Number(m.id)})">Marcar Atendido</button>`}
            </div>
          </div>
        `).join('');
      }
    } catch (_) {}
  }
}

async function handleAdminUserUpdate(userId, patchObj) {
  showInlineBanner('adminUsersStatus', '');
  try {
    const res = await apiFetch(`/admin/users/${userId}`, {
      method: 'PATCH',
      body: JSON.stringify(patchObj)
    });
    const data = await parseResponseJson(res);
    if (!res.ok) throw new Error(data.error || 'No se pudo actualizar el usuario');
    showInlineBanner('adminUsersStatus', data.message || 'Usuario actualizado.', 'success');
    loadAdminUsersAndMessages();
  } catch (err) {
    showInlineBanner('adminUsersStatus', err.message, 'error');
    loadAdminUsersAndMessages();
  }
}

async function markAdminMessageAttended(msgId) {
  try {
    await apiFetch(`/admin/messages/${msgId}`, {
      method: 'PATCH',
      body: JSON.stringify({ status: 'atendido' })
    });
    loadAdminUsersAndMessages();
    loadAdminOverview();
  } catch (_) {}
}

/* ==========================================================================
   PASSWORD SHOW / HIDE ICON TOGGLE
   ========================================================================== */
const EYE_ICON_SVG = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>';
const EYE_OFF_ICON_SVG = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/></svg>';

function initPasswordToggles() {
  document.querySelectorAll('input[type="password"]').forEach(input => {
    if (input.maxLength === 4 || input.dataset.pwdReady === '1') return;
    input.dataset.pwdReady = '1';

    const wrap = document.createElement('div');
    wrap.className = 'password-input-wrap';
    input.parentNode.insertBefore(wrap, input);
    wrap.appendChild(input);

    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'password-toggle-btn';
    btn.setAttribute('aria-label', 'Mostrar u ocultar contraseña');
    btn.setAttribute('aria-pressed', 'false');
    btn.tabIndex = -1;
    btn.innerHTML = EYE_ICON_SVG;

    btn.addEventListener('click', () => {
      const showing = input.type === 'text';
      input.type = showing ? 'password' : 'text';
      btn.innerHTML = showing ? EYE_ICON_SVG : EYE_OFF_ICON_SVG;
      btn.setAttribute('aria-pressed', showing ? 'false' : 'true');
      input.focus();
    });

    wrap.appendChild(btn);
  });
}

/* ==========================================================================
   INITIALIZATION ON DOM READY
   ========================================================================== */
document.addEventListener('DOMContentLoaded', async () => {
  // Apply saved theme immediately
  const savedTheme = getCurrentUser()?.theme_preference || localStorage.getItem('buganvilla_theme') || 'light';
  applyUserTheme(savedTheme);

  initPasswordToggles();

  // Sync currency UI
  const cur = CURRENCIES[currentCurrency] || CURRENCIES.PEN;
  const flagEl = document.getElementById('curFlag');
  const labelEl = document.getElementById('curLabel');
  if (flagEl) flagEl.textContent = cur.flag;
  if (labelEl) labelEl.textContent = cur.name;

  updateNavAuthUI();
  updateWishlistBadge();
  updateHeroClock();
  initStatCounters();
  initScrollProgress();
  initScrollReveal();
  initHeroCarousel();
  initQuotesCarousel();

  // Verify active backend session & start role-based idle timer if logged in
  if (getCurrentUser() && getAuthToken()) {
    try {
      const sRes = await apiFetch('/auth/session-status', { method: 'GET', skipAuthRedirect: true });
      if (sRes.ok) {
        const sData = (await sRes.json()).data;
        startIdleMonitor(sData?.idle_timeout_minutes);
      } else {
        setCurrentUser(null);
      }
    } catch (_) {
      startIdleMonitor();
    }
  }

  await Promise.all([loadLivePackages(), loadLiveDestinations()]);
  if (typeof applyPageTranslations === 'function') {
    applyPageTranslations(localStorage.getItem('buganvilla_lang') || 'es');
    renderHomePackages();
    renderHomeDestinations();
    renderQuote(activeQuoteIndex);
  }

  const hash = window.location.hash.replace('#', '') || 'home';
  navigate(hash);
});
