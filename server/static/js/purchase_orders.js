// 발주 등록 폼: 품목 행 추가/삭제
function addRow() {
    const container = document.getElementById('items-container');
    const row = document.createElement('div');
    row.className = 'form-group item-row';
    row.innerHTML = `
        <input type="number" name="ingredient_id[]" placeholder="식자재 ID" required>
        <input type="number" name="quantity[]" placeholder="수량" min="1" required>
        <input type="number" step="0.01" name="unit_price[]" placeholder="단가 (원)" min="0" required>
        <button type="button" class="btn btn-sm" onclick="removeRow(this)">삭제</button>
    `;
    container.appendChild(row);
}

function removeRow(btn) {
    const rows = document.querySelectorAll('.item-row');
    if (rows.length > 1) {
        btn.parentElement.remove();
    } else {
        alert('최소 1개의 발주 품목이 필요합니다.');
    }
}
