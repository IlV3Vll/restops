// 재고 수정 폼: 카테고리 → 품목 선택 → 수량(직접 입력 / ±1 / ±10) → 공통 확인창(confirm.js) → 서버 전송
(function () {
    const form = document.getElementById('stock-adjust-form');
    if (!form) return;

    const category = document.getElementById('stock-category');
    const item = document.getElementById('stock-item');
    const currentText = document.getElementById('stock-current');
    const input = document.getElementById('stock-new');
    const apply = document.getElementById('stock-apply');
    const expected = document.getElementById('stock-expected');
    const max = Number(form.dataset.max);

    const placeholder = item.querySelector('option[value=""]');
    const allOptions = Array.from(item.options).filter(function (o) { return o.value !== ''; });

    function parseQuantity(text) {  // 서버 검증과 같은 규칙: 0 이상 max 이하의 정수
        const value = String(text).trim();
        if (!/^\d{1,10}$/.test(value)) return null;
        const n = Number(value);
        return n <= max ? n : null;
    }

    function selected() { return item.value ? item.selectedOptions[0] : null; }

    // 카테고리에 맞는 품목만 보여 준다 (선택돼 있던 품목이 목록에 남아 있으면 유지)
    function renderItems() {
        const wanted = category.value;
        const keep = item.value;
        const visible = allOptions.filter(function (o) { return !wanted || o.dataset.category === wanted; });
        item.replaceChildren(placeholder, ...visible);
        item.value = visible.some(function (o) { return o.value === keep; }) ? keep : '';
        onItemChange();
    }

    function onItemChange() {
        const opt = selected();
        if (opt) {
            const current = opt.dataset.current;
            currentText.textContent = current + opt.dataset.unit;
            expected.value = current;
            input.disabled = false;
            input.value = current;
        } else {
            currentText.textContent = '-';
            expected.value = '';
            input.disabled = true;
            input.value = '';
        }
        refresh();
    }

    // 바꿀 수 있는 상태면 '변경' 을 켜고, 공통 확인창에 보여 줄 문구를 data-confirm 에 넣어 둔다
    function refresh() {
        const opt = selected();
        const value = parseQuantity(input.value);
        const current = opt ? Number(opt.dataset.current) : null;
        const changeable = opt !== null && value !== null && value !== current;
        apply.disabled = !changeable;
        if (changeable) {
            const diff = value - current;
            const unit = opt.dataset.unit;
            form.dataset.confirm = opt.dataset.name + ': ' + current + unit + ' → ' + value + unit +
                ' (' + (diff > 0 ? '+' : '') + diff + ') 로 바꿀까요?';
        } else {
            form.dataset.confirm = '';
        }
    }

    category.addEventListener('change', renderItems);
    item.addEventListener('change', onItemChange);
    input.addEventListener('input', refresh);

    form.querySelectorAll('[data-delta]').forEach(function (button) {
        button.addEventListener('click', function () {
            const opt = selected();
            if (!opt) return;
            const parsed = parseQuantity(input.value);
            const base = parsed === null ? Number(opt.dataset.current) : parsed;
            input.value = Math.min(Math.max(base + Number(button.dataset.delta), 0), max);
            refresh();
        });
    });

    // 표의 '수정' 버튼: 그 품목을 폼에 채우고 수량 입력으로 이동
    document.querySelectorAll('[data-edit]').forEach(function (button) {
        button.addEventListener('click', function () {
            const opt = allOptions.find(function (o) { return o.value === button.dataset.edit; });
            if (!opt) return;
            category.value = opt.dataset.category;
            renderItems();
            item.value = opt.value;
            onItemChange();
            form.scrollIntoView({ behavior: 'smooth', block: 'center' });
            input.focus();
            input.select();
        });
    });

    renderItems();
})();
