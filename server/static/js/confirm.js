// 공통 확인창 + JS 전용 요소 표시
//
// 사용법 (HTML 만 쓰면 된다):
//   <form method="POST" action="..." data-confirm="정말 삭제할까요?"
//         data-confirm-title="메뉴 삭제" data-confirm-ok="삭제" data-confirm-danger>
// 제출하면 확인창이 뜨고 '확인'을 눌렀을 때만 서버로 전송된다.
// 문구가 입력값에 따라 달라지면 스크립트가 data-confirm 을 바꿔 두면 된다 (재고 수정 화면).
// 문구는 textContent 로만 넣는다 (메뉴·식자재 이름이 HTML 로 해석되지 않도록).
(function () {
    // 확인창은 JS 로만 동작하므로, 확인이 필요한 조작(삭제·재고 수정)은 JS 가 켜졌을 때만 보여 준다.
    document.querySelectorAll('[data-js-only]').forEach(function (el) { el.hidden = false; });

    // 화면 가운데 안내(flash)는 몇 초 뒤 저절로 사라지고(CSS), 클릭하면 바로 닫힌다.
    document.querySelectorAll('.flash-layer .alert').forEach(function (el) {
        el.addEventListener('click', function () { el.remove(); });
    });

    const dialog = document.getElementById('confirm-dialog');
    if (!dialog) return;
    const title = document.getElementById('confirm-title');
    const message = document.getElementById('confirm-message');
    const ok = document.getElementById('confirm-ok');

    // 확인창을 띄우고 '확인' 여부를 Promise<boolean> 으로 돌려준다.
    function ask(text, options) {
        options = options || {};
        if (typeof dialog.showModal !== 'function') {  // 오래된 브라우저: 기본 확인창으로 대체
            return Promise.resolve(window.confirm(text));
        }
        title.textContent = options.title || '확인';
        message.textContent = text;
        ok.textContent = options.okLabel || '확인';
        ok.classList.toggle('btn-danger', !!options.danger);
        ok.classList.toggle('btn-primary', !options.danger);
        return new Promise(function (resolve) {
            dialog.addEventListener('close', function () { resolve(dialog.returnValue === 'ok'); }, { once: true });
            dialog.returnValue = '';
            dialog.showModal();
        });
    }
    window.RestOps = Object.assign(window.RestOps || {}, { confirm: ask });

    document.addEventListener('submit', function (event) {
        const form = event.target;
        if (!(form instanceof HTMLFormElement) || !form.dataset.confirm || form.dataset.confirmed === '1') return;
        event.preventDefault();
        ask(form.dataset.confirm, {
            title: form.dataset.confirmTitle,
            okLabel: form.dataset.confirmOk,
            danger: 'confirmDanger' in form.dataset,
        }).then(function (accepted) {
            if (!accepted) return;
            form.dataset.confirmed = '1';  // 이번 제출은 확인을 거쳤으므로 다시 묻지 않는다
            form.submit();
        });
    });
})();
