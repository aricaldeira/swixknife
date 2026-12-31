
const per_symbols = ['%', '‰', '󱹰', '󱹱', '󱹲'];

function button_click(button) {
    update_calculation(button.value);
};

/*
 * Each calculation depends on the expression returned by the previous one,
 * so only one request runs at a time; whatever is pressed in the meantime
 * waits in the queue, and goes all together in the next request
 */
const REQUEST_TIMEOUT = 15000;
const REQUEST_ATTEMPTS = 3;
let calculation_queue = [];
let calculation_running = false;
let angle_result = null;

function update_calculation(value = '', expression = null) {
    calculation_queue.push({
        value: value,
        expression: expression,
        base: localStorage.getItem('sezimal-calculator-base'),
    });

    process_calculation_queue();
};

async function process_calculation_queue() {
    if (calculation_running) {
        return;
    };

    calculation_running = true;

    try {
        while (calculation_queue.length > 0) {
            const first = calculation_queue.shift();
            let values = [first.value];

            while ((calculation_queue.length > 0)
                && (calculation_queue[0].base == first.base)
                && (calculation_queue[0].expression === null)) {
                values.push(calculation_queue.shift().value);
            };

            values = values.filter((value) => value != '');

            await send_calculation(values, first.expression, first.base);
            document.getElementById('displays').classList.remove('calculation-failed');
        };
    } catch (error) {
        /*
         * Without the lost keys, the ones still waiting
         * would result in a different number
         */
        calculation_queue = [];
        document.getElementById('displays').classList.add('calculation-failed');
        console.error('Calculation failed', error);
    } finally {
        calculation_running = false;
    };
};

async function request_calculation(dados) {
    for (let attempt = 1; ; attempt++) {
        const controller = new AbortController();
        const timer = setTimeout(() => controller.abort(), REQUEST_TIMEOUT);

        try {
            const response = await fetch('/calculator/process', {
                method: 'post',
                body: JSON.stringify(dados),
                headers: {
                    'Accept': 'application/json; charset=UTF-8',
                    'Content-Type': 'application/json; charset=UTF-8'
                },
                signal: controller.signal,
            });

            if (!response.ok) {
                throw new Error(`HTTP status ${response.status}`);
            };

            return await response.json();
        } catch (error) {
            if (attempt >= REQUEST_ATTEMPTS) {
                throw error;
            };

            await new Promise((resolve) => setTimeout(resolve, 300 * attempt));
        } finally {
            clearTimeout(timer);
        };
    };
};

async function send_calculation(values, expression, base) {
    let dados = {};
    let sezimal_prefix = localStorage.getItem('sezimal-calculator-prefix');
    let sezimal_unit = localStorage.getItem('sezimal-calculator-unit');
    let decimal_prefix = localStorage.getItem('sezimal-calculator-decimal-prefix');
    let decimal_unit = localStorage.getItem('sezimal-calculator-decimal-unit');

    let sezimal_angle_prefix = localStorage.getItem('sezimal-calculator-angle-prefix');
    let sezimal_angle_unit = localStorage.getItem('sezimal-calculator-angle-unit');
    let decimal_angle_prefix = localStorage.getItem('sezimal-calculator-decimal-angle-prefix');
    let decimal_angle_unit = localStorage.getItem('sezimal-calculator-decimal-angle-unit');

    if ((sezimal_prefix == '-') || (sezimal_prefix == null)) {
        sezimal_prefix = '';
    };
    if ((decimal_prefix == '-') || (decimal_prefix == null)) {
        decimal_prefix = '';
    };
    if ((sezimal_angle_prefix == '-') || (sezimal_angle_prefix == null)) {
        sezimal_angle_prefix = '';
    };
    if ((decimal_angle_prefix == '-') || (decimal_angle_prefix == null)) {
        decimal_angle_prefix = '';
    };

    // if (localStorage.getItem(`sezimal-translation-${sezimal_unit}`) != null) {
    //     sezimal_unit = localStorage.getItem(`sezimal-translation-${sezimal_unit}`);
    // };
    // if (localStorage.getItem(`sezimal-translation-${decimal_unit}`) != null) {
    //     decimal_unit = localStorage.getItem(`sezimal-translation-${decimal_unit}`);
    // };

    dados = {
        locale: localStorage.getItem('sezimal-calculator-locale'),
        currency_mode: localStorage.getItem('sezimal-calculator-currency-mode'),
        places: localStorage.getItem('sezimal-calculator-sezimal-places'),
        base: base,
        sezimal_digits: localStorage.getItem('sezimal-calculator-sezimal-digits'),
        sezimal_punctuation: localStorage.getItem('sezimal-calculator-sezimal-punctuation'),
        grouping: localStorage.getItem('sezimal-calculator-grouping'),
        spellout: localStorage.getItem('sezimal-calculator-spellout'),
        sezimal_unit: sezimal_prefix + sezimal_unit,
        decimal_unit: decimal_prefix + decimal_unit,
        sezimal_angle_unit: sezimal_angle_prefix + sezimal_angle_unit,
        decimal_angle_unit: decimal_angle_prefix + decimal_angle_unit,
        niftimal: localStorage.getItem('sezimal-calculator-niftimal'),
        expression: document.getElementById('expression').innerHTML,
        values: values,
        angle_result: expression === null ? angle_result : null,
    };

    if (expression !== null) {
        dados.expression = expression;
    } else if (base == 14) {
        dados.expression = document.getElementById('decimal_expression').innerHTML;
    };

    const result = await request_calculation(dados);

    angle_result = result.angle_result;

    /*
     * The result of an inverse trigonometric function is shown in the angle units
     */
    if (angle_result !== null) {
        sezimal_prefix = sezimal_angle_prefix;
        sezimal_unit = sezimal_angle_unit;
        decimal_prefix = decimal_angle_prefix;
        decimal_unit = decimal_angle_unit;
    };

    document.getElementById('expression').innerHTML = result.expression;
    document.getElementById('decimal_expression').innerHTML = result.decimal_expression;

    localStorage.setItem('sezimal-calculator-sezimal-separator', result.separator);

    if (result.sezimal_punctuation) {
        if (result.currency_mode) {
            document.getElementById('button-sezimal-separator').innerHTML = '󱹶';
        } else {
            document.getElementById('button-sezimal-separator').innerHTML = '󱹮';
        }
    } else {
        if (result.currency_mode) {
            document.getElementById('button-sezimal-separator').innerHTML = result.currency_separator;
        } else {
            document.getElementById('button-sezimal-separator').innerHTML = result.separator;
        }
    };
    update_sezimal_places(false);

    document.getElementById('button-decimal-separator').innerHTML = result.separator;

    localStorage.setItem('sezimal-calculator-group-separator', result.group_separator);
    update_grouping(false);

    localStorage.setItem('sezimal-calculator-currency-unit-symbol', result.currency_unit_symbol);
    update_currency_mode(false);

    if (result.show_spellout) {
        document.getElementById('spellout').innerHTML = result.spellout;
        document.getElementById('spellout_display').hidden = false;
    } else {
        document.getElementById('spellout_display').hidden = true;
    };

    if (localStorage.getItem('sezimal-calculator-base') == 14) {
        set_display_value(result.display, sezimal_prefix + sezimal_unit, 'display_number', 32);
        set_display_value(result.niftimal_display, sezimal_prefix + sezimal_unit, 'niftimal_display_number', 15);
        set_display_value(result.decimal_display, decimal_prefix + decimal_unit, 'decimal_display_number', 56);
    } else {
        set_display_value(result.display, sezimal_prefix + sezimal_unit, 'display_number', 56);
        set_display_value(result.niftimal_display, sezimal_prefix + sezimal_unit, 'niftimal_display_number', 24);
        set_display_value(result.decimal_display, decimal_prefix + decimal_unit, 'decimal_display_number', 32);
    }
};

function set_display_value(value, unit, display_number_name, font_size) {
    const value_size = Array.from(
        value.
            replaceAll('<math>', '').
            replaceAll('</math>', '').
            replaceAll('<mfrac>', '').
            replaceAll('</mfrac>', '').
            replaceAll('<mn>', '').
            replaceAll('</mn>', '').
            replaceAll('<span class="constant">', '').
            replaceAll('</span>', '')
    ).length;
    var number = document.getElementById(display_number_name);

    number.style.fontSize = font_size.toString() + 'px';

    if (unit != '') {
        if (per_symbols.includes(unit)) {
            number.innerHTML = translate_display(value) + unit;
        } else {
            number.innerHTML = translate_display(value) + '&zwnj; ' + translate_display(unit);
        };
    } else {
        number.innerHTML = translate_display(value);
    };

    if ((font_size == 56) || (font_size == 32)) {
        const width = number.getBoundingClientRect().width;
        font_size = parseFloat(window.getComputedStyle(number).fontSize) * 0.63;
        var max_characters = Math.round(width / font_size, 0);

        while (value_size > max_characters) {
            font_size = (font_size / 0.63) * 0.9;
            number.style.fontSize = font_size.toString() + 'px';
            font_size = font_size * 0.63;
            max_characters = Math.round(width / font_size, 0);
        };
    };
};
