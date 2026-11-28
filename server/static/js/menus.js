// 메뉴 등록 폼: 레시피 줄 추가/삭제 (JS 가 없어도 첫 줄만으로 등록할 수 있다)
(function () {
    const rows = document.getElementById('recipe-rows');
    const template = document.getElementById('recipe-row-template');
    const addButton = document.getElementById('add-recipe-row');
    if (!rows || !template || !addButton) return;

    const MAX_ROWS = 30;  // 서버 검증(MAX_RECIPE_LINES)과 같은 값

    addButton.addEventListener('click', function () {
        if (rows.querySelectorAll('.recipe-row').length >= MAX_ROWS) return;
        rows.appendChild(template.content.firstElementChild.cloneNode(true));
    });

    rows.addEventListener('click', function (event) {
        const button = event.target.closest('[data-remove-recipe-row]');
        if (!button) return;
        const row = button.closest('.recipe-row');
        if (rows.querySelectorAll('.recipe-row').length > 1) {
            row.remove();
        } else {  // 마지막 줄은 지우지 않고 비운다 (빈 줄은 서버가 건너뜀)
            row.querySelectorAll('select, input').forEach(function (el) { el.value = ''; });
        }
    });
})();
