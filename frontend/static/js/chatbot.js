(function () {
    const BASE_API = (typeof API_URL !== 'undefined') ? API_URL : 'http://127.0.0.1:8000/api';
    const langNow = () => (typeof getLang === 'function' ? getLang() : (localStorage.getItem('language') || 'en'));

    const UI_TEXT = {
        en: { title: '💬 Seric AI Assistant', placeholder: 'Ask a sericulture question...', send: 'Send', close: '✕', error: 'Error connecting to offline assistant.' },
        kn: { title: '💬 ಸೆರಿಕ್ AI ಸಹಾಯಕ', placeholder: 'ರೇಷ್ಮೆ ಕೃಷಿ ಪ್ರಶ್ನೆ ಕೇಳಿ...', send: 'ಕಳುಹಿಸಿ', close: '✕', error: 'ಆಫ್‌ಲೈನ್ ಸಹಾಯಕರಿಗೆ ಸಂಪರ್ಕಿಸಲು ದೋಷ.' },
        hi: { title: '💬 सेरिक AI सहायक', placeholder: 'रेशमकीट पालन प्रश्न पूछें...', send: 'भेजें', close: '✕', error: 'ऑफ़लाइन सहायक से जुड़ने में त्रुटि।' },
    };

    const txt = (k) => (UI_TEXT[langNow()] || UI_TEXT.en)[k] || UI_TEXT.en[k];
    const esc = (s) => String(s ?? '').replace(/[&<>"']/g,
        (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

    const btn = document.createElement('button');
    btn.id = 'seric-chatbot-fab';
    btn.type = 'button';
    btn.textContent = '💬';
    btn.style.cssText = 'position:fixed;bottom:22px;right:22px;width:54px;height:54px;border-radius:50%;border:none;background:#2d7a1f;color:#fff;font-size:24px;cursor:pointer;box-shadow:0 4px 14px rgba(0,0,0,0.25);z-index:9998;';

    const panel = document.createElement('div');
    panel.id = 'seric-chatbot-panel';
    panel.style.cssText = 'display:none;position:fixed;bottom:86px;right:22px;width:340px;max-width:92vw;height:440px;background:#fff;border-radius:14px;box-shadow:0 8px 28px rgba(0,0,0,0.22);z-index:9999;flex-direction:column;overflow:hidden;border:1px solid #ddd;';
    panel.innerHTML = `
        <div style="background:#1a4a0f;color:#fff;padding:12px 14px;display:flex;justify-content:space-between;align-items:center;font-weight:600;">
            <span id="sc-title">${esc(txt('title'))}</span>
            <button id="sc-close" type="button" style="background:none;border:none;color:#fff;font-size:16px;cursor:pointer;">${esc(txt('close'))}</button>
        </div>
        <div id="sc-chips" style="padding:8px 10px;border-bottom:1px solid #eee;display:flex;gap:6px;overflow-x:auto;background:#fafafa;"></div>
        <div id="sc-messages" style="flex:1;padding:10px;overflow-y:auto;font-size:13px;line-height:1.5;"></div>
        <div style="padding:8px;border-top:1px solid #eee;display:flex;gap:6px;">
            <input id="sc-input" type="text" placeholder="${esc(txt('placeholder'))}" style="flex:1;padding:8px 10px;border:1px solid #ccc;border-radius:8px;font-size:13px;" />
            <button id="sc-send" type="button" style="background:#2d7a1f;color:#fff;border:none;border-radius:8px;padding:8px 14px;cursor:pointer;font-size:13px;font-weight:600;">${esc(txt('send'))}</button>
        </div>`;

    document.body.appendChild(btn);
    document.body.appendChild(panel);

    const msgBox = panel.querySelector('#sc-messages');
    const chipsBox = panel.querySelector('#sc-chips');
    const input = panel.querySelector('#sc-input');

    function appendMsg(who, text) {
        const div = document.createElement('div');
        div.style.cssText = who === 'user'
            ? 'margin:6px 0;text-align:right;'
            : 'margin:6px 0;text-align:left;';
        const bubble = document.createElement('span');
        bubble.style.cssText = who === 'user'
            ? 'display:inline-block;background:#2d7a1f;color:#fff;padding:7px 11px;border-radius:10px;max-width:85%;'
            : 'display:inline-block;background:#f1f3f4;color:#222;padding:7px 11px;border-radius:10px;max-width:85%;';
        bubble.textContent = text;
        div.appendChild(bubble);
        msgBox.appendChild(div);
        msgBox.scrollTop = msgBox.scrollHeight;
    }

    async function loadChips() {
        try {
            const res = await fetch(`${BASE_API}/chatbot/questions/?lang=${encodeURIComponent(langNow())}`);
            const data = await res.json();
            const qs = data.questions || [];
            chipsBox.innerHTML = qs.slice(0, 5).map((q) =>
                `<button type="button" class="sc-chip" style="white-space:nowrap;border:1px solid #c8e6c9;background:#eef6ec;color:#1a4a0f;border-radius:12px;padding:4px 9px;font-size:11px;cursor:pointer;">${esc(q.question)}</button>`
            ).join('');
            chipsBox.querySelectorAll('.sc-chip').forEach((c) => {
                c.onclick = () => sendQuestion(c.textContent);
            });
        } catch (e) { /* ignore offline chip error */ }
    }

    async function sendQuestion(qText) {
        const q = (qText !== undefined ? qText : input.value).trim();
        if (!q) return;
        if (qText === undefined) input.value = '';
        appendMsg('user', q);
        try {
            const res = await fetch(`${BASE_API}/chatbot/ask/`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: q, lang: langNow() }),
            });
            const data = await res.json();
            appendMsg('bot', data.answer || '');
            if (!data.matched && Array.isArray(data.suggestions) && data.suggestions.length) {
                chipsBox.innerHTML = data.suggestions.map((s) =>
                    `<button type="button" class="sc-chip" style="white-space:nowrap;border:1px solid #ffeeba;background:#fff8e1;color:#856404;border-radius:12px;padding:4px 9px;font-size:11px;cursor:pointer;">${esc(s)}</button>`
                ).join('');
                chipsBox.querySelectorAll('.sc-chip').forEach((c) => {
                    c.onclick = () => sendQuestion(c.textContent);
                });
            }
        } catch (e) {
            appendMsg('bot', (typeof t === 'function' ? t('chatbot_error') : txt('error')));
        }
    }

    btn.onclick = () => {
        const open = panel.style.display === 'flex';
        panel.style.display = open ? 'none' : 'flex';
        if (!open && !chipsBox.children.length) loadChips();
    };
    panel.querySelector('#sc-close').onclick = () => { panel.style.display = 'none'; };
    panel.querySelector('#sc-send').onclick = () => sendQuestion();
    input.addEventListener('keydown', (e) => { if (e.key === 'Enter') sendQuestion(); });
})();
