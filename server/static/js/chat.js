// 챗봇 위젯: 질문 전송, 답변/이동 링크 표시, 페이지를 이동해도 대화 유지(sessionStorage)
(function () {
    const root = document.getElementById('chat-widget');
    if (!root) return;

    const endpoint = root.dataset.endpoint;
    const toggle = document.getElementById('chat-toggle');
    const panel = document.getElementById('chat-panel');
    const closeBtn = document.getElementById('chat-close');
    const log = document.getElementById('chat-log');
    const form = document.getElementById('chat-form');
    const input = document.getElementById('chat-input');
    const submitBtn = form.querySelector('button[type="submit"]');

    const STORE_KEY = 'restaurant-chat-v1';
    const HISTORY_LIMIT = 6;
    const WELCOME = '안녕하세요! 페이지 안내나 매출·주문·재고 같은 숫자 질문을 해 보세요.';

    // ── 상태 저장 (브라우저 저장소가 막혀 있어도 동작하도록 try/catch) ──
    function load() {
        try { return JSON.parse(sessionStorage.getItem(STORE_KEY)) || null; } catch (e) { return null; }
    }
    function save() {
        try { sessionStorage.setItem(STORE_KEY, JSON.stringify(state)); } catch (e) { /* 무시 */ }
    }
    const state = load() || { open: false, messages: [] };

    // ── 렌더링: 모든 텍스트는 textContent 로만 넣는다 (XSS 방지) ──
    function bubble(message) {
        const el = document.createElement('div');
        el.className = 'chat-msg chat-' + message.role + (message.error ? ' chat-error' : '');

        const text = document.createElement('div');
        text.textContent = message.content;
        el.appendChild(text);

        (message.links || []).forEach(function (link) {
            // 서버가 만든 사이트 내부 경로만 허용
            if (typeof link.url !== 'string' || !link.url.startsWith('/') || link.url.startsWith('//')) return;
            const a = document.createElement('a');
            a.className = 'chat-link';
            a.href = link.url;
            a.textContent = (link.label || '이동') + ' →';
            el.appendChild(a);
        });
        return el;
    }

    function render() {
        log.replaceChildren();
        log.appendChild(bubble({ role: 'assistant', content: WELCOME }));
        state.messages.forEach(function (m) { log.appendChild(bubble(m)); });
        log.scrollTop = log.scrollHeight;
    }

    function setOpen(open) {
        state.open = open;
        panel.hidden = !open;
        toggle.setAttribute('aria-expanded', String(open));
        if (open) { input.focus(); log.scrollTop = log.scrollHeight; }
        save();
    }

    function setBusy(busy) {
        input.disabled = busy;
        submitBtn.disabled = busy;
    }

    // ── 전송 ──
    async function send(text) {
        state.messages.push({ role: 'user', content: text });
        const history = state.messages
            .slice(0, -1)
            .filter(function (m) { return !m.error; })
            .slice(-HISTORY_LIMIT)
            .map(function (m) { return { role: m.role, content: m.content }; });
        render();

        const pending = bubble({ role: 'assistant', content: '조회하는 중…' });
        pending.classList.add('chat-pending');
        log.appendChild(pending);
        log.scrollTop = log.scrollHeight;
        setBusy(true);

        try {
            const res = await fetch(endpoint, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: text, history: history }),
            });
            const data = await res.json().catch(function () { return {}; });
            if (!res.ok) throw new Error(data.error || '요청을 처리하지 못했습니다.');
            state.messages.push({ role: 'assistant', content: data.message, links: data.links || [] });
        } catch (e) {
            const msg = (e instanceof TypeError) ? '서버에 연결하지 못했습니다.' : e.message;
            state.messages.push({ role: 'assistant', content: msg, error: true });
        } finally {
            setBusy(false);
            save();
            render();
            input.focus();
        }
    }

    form.addEventListener('submit', function (event) {
        event.preventDefault();
        const text = input.value.trim();
        if (!text) return;
        input.value = '';
        send(text);
    });
    toggle.addEventListener('click', function () { setOpen(panel.hidden); });
    closeBtn.addEventListener('click', function () { setOpen(false); });

    render();
    setOpen(state.open);
})();
