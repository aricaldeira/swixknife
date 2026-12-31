
function copy_to_clipboard(element) {
    let value = element.innerHTML;

    value = value.
        replace('<math>', '').
        replace('</math>', '').
        replace('<mfrac>', '').
        replace('</mfrac>', '').
        replace('</mn><mn>', '⁄').
        replace('<mn>', '').
        replace('</mn>', '')

    navigator.clipboard.writeText(value);
};

const ALLOWED_SEZIMAL_CHARACTERS = [
    '0', '1', '2', '3', '4', '5',
    '󱸀', '󱸁', '󱸂', '󱸃', '󱸄', '󱸅',
    ',', '„', '.', '‥', '󱹮', '󱹯',
    '_', '+', '-', '*', '/', '⁄', '(', ')',
    '󱹱', '󱹲', '󱹶', '󱹷',
];

const ALLOWED_DECIMAL_CHARACTERS = [
    '0', '1', '2', '3', '4', '5', '6', '7', '8', '9',
    '󱸀', '󱸁', '󱸂', '󱸃', '󱸄', '󱸅',
    ',', '„', '.', '‥', '󱹮', '󱹯',
    '_', '+', '-', '*', '/', '⁄', '(', ')',
    '%', '‰',
];

document.addEventListener('paste', event => {
    const clipboard_data = event.clipboardData || window.clipboardData;
    let pasted_text = clipboard_data.getData('text/plain');
    let cleaned_text = '';

    if (pasted_text.includes('.') && pasted_text.includes(',')) {
        if (pasted_text.lastIndexOf('.') < pasted_text.lastIndexOf(',')) {
            pasted_text = pasted_text.replaceAll('.', '_');
        } else {
            pasted_text = pasted_text.replaceAll(',', '_');
        };
    };

    pasted_text = pasted_text
        .replaceAll('^', '**')
        .replaceAll(',', '.')
        .replaceAll('„', '..')
        .replaceAll('‥', '..')
        .replaceAll('×', '*')
        .replaceAll('÷', '/')
        .replaceAll('−', '-')
        .replaceAll('󱹬', '_')
        .replaceAll('󱹭', '_')
        .replaceAll('󱹮', '.')
        .replaceAll('󱹯', '..');

    if (localStorage.getItem('sezimal-calculator-base') == 14) {
        [...pasted_text].forEach(c => {
            if (ALLOWED_DECIMAL_CHARACTERS.includes(c)) {
                cleaned_text = cleaned_text + c;
            };
        });
    } else {
        [...pasted_text].forEach(c => {
            if (ALLOWED_SEZIMAL_CHARACTERS.includes(c)) {
                cleaned_text = cleaned_text + c;
            };
        });
    };

    update_calculation('', cleaned_text);
});
