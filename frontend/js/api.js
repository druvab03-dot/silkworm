const API_URL = 'http://127.0.0.1:8000/api';

const getToken = () => localStorage.getItem('access_token');

const authHeaders = () => ({
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${getToken()}`
});

async function loginAPI(username, password) {
    const res = await fetch(`${API_URL}/accounts/login/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password })
    });
    return res.json();
}

async function registerAPI(data) {
    const res = await fetch(`${API_URL}/accounts/register/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
    });
    return res.json();
}

async function detectDiseaseAPI(imageFile) {
    const formData = new FormData();
    formData.append('image', imageFile);
    const res = await fetch(`${API_URL}/disease/detect/`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${getToken()}` },
        body: formData
    });
    return res.json();
}

async function detectDiseaseV2API(imageFile, lang) {
    const formData = new FormData();
    formData.append('image', imageFile);
    if (lang) formData.append('lang', lang);
    const res = await fetch(`${API_URL}/disease/detect-v2/`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${getToken()}` },
        body: formData
    });
    const data = await res.json();
    return { ok: res.ok, status: res.status, data: data };
}

async function refineDiseaseAPI(reportId, symptoms, lang) {
    const res = await fetch(`${API_URL}/disease/refine/`, {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify({ report_id: reportId, symptoms: symptoms, lang: lang })
    });
    const data = await res.json();
    return { ok: res.ok, status: res.status, data: data };
}

async function getDiseaseHistoryAPI() {
    const res = await fetch(`${API_URL}/disease/history/`, { headers: authHeaders() });
    return res.json();
}

async function getFarmDashboardAPI() {
    const res = await fetch(`${API_URL}/farm/dashboard/`, { headers: authHeaders() });
    return res.json();
}

async function getSchedulesAPI() {
    const res = await fetch(`${API_URL}/farm/schedules/`, { headers: authHeaders() });
    return res.json();
}

async function createScheduleAPI(data) {
    const res = await fetch(`${API_URL}/farm/schedules/`, {
        method: 'POST',
        headers: authHeaders(),
        body: JSON.stringify(data)
    });
    return res.json();
}

async function updateStageAPI(id, stage) {
    const res = await fetch(`${API_URL}/farm/schedules/${id}/update-stage/`, {
        method: 'PATCH',
        headers: authHeaders(),
        body: JSON.stringify({ current_stage: stage })
    });
    return res.json();
}

async function deleteScheduleAPI(id) {
    const res = await fetch(`${API_URL}/farm/schedules/${id}/`, {
        method: 'DELETE',
        headers: authHeaders()
    });
    if (res.status === 204) return { success: true };
    return res.json();
}

async function getTreatmentsAPI() {
    const res = await fetch(`${API_URL}/treatment/`, { headers: authHeaders() });
    return res.json();
}

function checkLogin() {
    if (!localStorage.getItem('access_token')) {
        window.location.href = 'index.html';
    }
}

function handleLogout() {
    localStorage.clear();
    window.location.href = 'index.html';
}


// ── Market prices ───────────────────────────────────────────
// Returns { status, data }. A 401 (expired login) sends the user back to the login page.
async function marketFetch(path, options = {}) {
    const res = await fetch(`${API_URL}/market/${path}`, { headers: authHeaders(), ...options });
    if (res.status === 401) { handleLogout(); return { status: 401, data: null }; }
    const data = res.status === 204 ? null : await res.json();
    return { status: res.status, data };
}

const getMarketsAPI      = () => marketFetch('markets/');
const getTodayPricesAPI  = (type) => marketFetch(`today/?type=${encodeURIComponent(type)}`);
const getPriceHistoryAPI = (type, days, marketId) =>
    marketFetch(`history/?type=${encodeURIComponent(type)}&days=${encodeURIComponent(days)}` +
                (marketId ? `&market_id=${encodeURIComponent(marketId)}` : ''));
const getPriceAlertsAPI  = () => marketFetch('alerts/');
const createPriceAlertAPI = (targetPrice, cocoonType) =>
    marketFetch('alerts/', { method: 'POST', body: JSON.stringify({ target_price: targetPrice, cocoon_type: cocoonType }) });
const deletePriceAlertAPI = (id) => marketFetch(`alerts/${id}/`, { method: 'DELETE' });

const getHarvestAdvisoryAPI = () => marketFetch('harvest-advisory/');

async function getHarvestAdviceV2API(lang) {
    const q = lang ? `?lang=${encodeURIComponent(lang)}` : '';
    const res = await fetch(`${API_URL}/farm/harvest-advice-v2/${q}`, { headers: authHeaders() });
    if (res.status === 401) { handleLogout(); return { status: 401, data: null }; }
    const data = await res.json();
    return { status: res.status, data };
}

const getPriceForecastAPI = (type, marketId, lang) =>
    marketFetch(`forecast/?cocoon_type=${encodeURIComponent(type)}` +
                (marketId ? `&market_id=${encodeURIComponent(marketId)}` : '') +
                (lang ? `&lang=${encodeURIComponent(lang)}` : ''));

async function getOutbreakSummaryAPI(lang) {
    const q = lang ? `?lang=${encodeURIComponent(lang)}` : '';
    const res = await fetch(`${API_URL}/disease/outbreak-summary/${q}`, { headers: authHeaders() });
    if (res.status === 401) { handleLogout(); return { status: 401, data: null }; }
    const data = await res.json();
    return { status: res.status, data };
}

async function getRearingGuideV2API(stage, batchStartDate, lang) {
    const params = new URLSearchParams();
    if (stage) params.set('stage', stage);
    if (batchStartDate) params.set('batch_start_date', batchStartDate);
    if (lang) params.set('lang', lang);
    const res = await fetch(`${API_URL}/farm/rearing-guide/?${params.toString()}`);
    const data = await res.json();
    return { status: res.status, data };
}