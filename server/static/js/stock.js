// 재고 수량 조정: 직접 입력 / ±1 / ±10 → '변경' → "정말 바꿀까요?" 확인·취소 → 서버로 전송
// 이 스크립트가 실행되어야만 조정 열이 보인다 (확인 단계 없이 바로 전송되는 일이 없도록).
(function () {
    document.documentElement.classList.add('stock-js');

    function parseQuantity(text, max) {
        const value = String(text).trim();
        if (!/^\d{1,10}$/.test(value)) return null;
        const n = Number(value);
        return n <= max ? n : null;
    }

    document.querySelectorAll('[data-stock-row]').forEach(function (row) {
        const current = Number(row.dataset.current);
        const max = Number(row.dataset.max);
        const controls = row.querySelector('.stock-controls');
        const input = row.querySelector('.stock-input');
        const apply = row.querySelector('[data-apply]');
        const confirmForm = row.querySelector('.stock-confirm');
        const confirmText = row.querySelector('.stock-confirm-text');
        const newField = confirmForm.querySelector('input[name="new_quantity"]');

        function draft() { return parseQuantity(input.value, max); }

        function refresh() {
            const value = draft();
            apply.disabled = value === null || value === current;
        }

        function reset() {  // 취소: 입력값을 현재 수량으로 되돌리고 확인 창을 닫는다
            input.value = current;
            confirmForm.hidden = true;
            controls.hidden = false;
            refresh();
        }

        row.querySelectorAll('[data-delta]').forEach(function (button) {
            button.addEventListener('click', function () {
                const base = draft() === null ? current : draft();
                const next = Math.min(Math.max(base + Number(button.dataset.delta), 0), max);
                input.value = next;
                refresh();
            });
        });

        input.addEventListener('input', refresh);
        input.addEventListener('keydown', function (event) {
            if (event.key === 'Enter') { event.preventDefault(); if (!apply.disabled) apply.click(); }
            if (event.key === 'Escape') { reset(); }
        });

        apply.addEventListener('click', function () {
            const value = draft();
            if (value === null || value === current) return;
            const diff = value - current;
            newField.value = value;
            // textContent 만 사용 (식자재 이름이 HTML 로 해석되지 않도록)
            confirmText.textContent = row.dataset.name + ': ' + current + row.dataset.unit +
                ' → ' + value + row.dataset.unit + ' (' + (diff > 0 ? '+' : '') + diff + ') 로 바꿀까요?';
            controls.hidden = true;
            confirmForm.hidden = false;
            confirmForm.querySelector('button[type="submit"]').focus();
        });

        row.querySelector('[data-cancel]').addEventListener('click', reset);
        confirmForm.addEventListener('keydown', function (event) { if (event.key === 'Escape') reset(); });
    });
})();
