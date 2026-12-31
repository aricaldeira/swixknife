
import pathlib
import urllib

TEMPLATE_PATH = pathlib.Path(__file__).parent.resolve().joinpath('template')
CALCULATOR_TEMPLATE_PATH = TEMPLATE_PATH.joinpath('calculator')


import os
import re
import json
from io import StringIO

from flask import send_file, Response, request, jsonify, render_template_string
from swixknife.localization import sezimal_locale
from swixknife.calculator import SezimalCalculator
from swixknife import Sezimal, SezimalFraction

from main import app, sitemapper
import main
from  locale_detection import browser_preferred_locale


UNIT_SIMPLIFIED_SYMBOL = {
    'tap': '\N{NNBSP}°S',
    'p/n': '󱹹 (p/n)',
    'p/a': '󱹹 (p/a)',
    'p/sa': '󱹻 (p/sa)',
    'p/na': '󱹼 (p/na)',
    'p/x': '󱹽 (p/x)',
    'p/sx': '󱹾 (p/sx)',
    'p/nx': '󱹿 (p/nx)',
    'p/ax': '󱺀 (p/ax)',
    'p/sax': '󱺁 (p/sax)',
    'p/nax': '󱺂 (p/nax)',
    'p/Dx': '󱺃 (p/Dx)',
    'p/Tx': '󱺄 (p/Tx)',
    'p/Cx': '󱺅 (p/Cx)',
    'p/Px': '󱺆 (p/Px)',
    'p/Xx': '󱺇 (p/Xx)',
    'espn': '\N{NNBSP}espn (󱹰)',
    'dspn': '\N{NNBSP}dspn (󱹱)',
    'tspn': '\N{NNBSP}tspn (󱹲)',
    'cspn': '\N{NNBSP}cspn (󱹳)',
    'pspn': '\N{NNBSP}pspn (󱹴)',
    'xspn': '\N{NNBSP}xspn (󱹵)',
    'xespn': '\N{NNBSP}xespn (󱹶)',
    'xdspn': '\N{NNBSP}xdspn (󱹷)',
}


@sitemapper.include(lastmod='2024-09-11', changefreq='weekly', priority=1)
@app.route('/calculator')
def api_calculator() -> Response:
    main.log_access('/calculator')

    text = open(TEMPLATE_PATH.joinpath('calculator.html'), 'r').read()
    templates = _get_calculator_templates()
    local_variables = locals()
    local_variables.update(templates)

    if 'sezimal' in request.cookies:
        locale = _prepare_locale_from_cookie()
    else:
        locale = sezimal_locale()

    local_variables['locale'] = locale

    text = eval(f'f"""{text}"""', globals(), local_variables)
    text = render_template_string(text, locale=locale)
    return Response(text, mimetype='text/html')


@app.route('/static/css/calculator.css')
def api_calculator_style() -> Response:
    return send_file('static/css/calculator.css', mimetype='text/css', as_attachment=False)


#
# Pressing the same key again cycles between related operators and functions:
# key: ((current ending, replacement), ...)
#
_KEY_CYCLES = {
    '*': ((' * ', ' ! '), (' ! ', ' * ')),
    '^': (
        (' ^ ', '\u200b²'),
        ('\u200b²', 'sqrt('),
        ('sqrt(', '\u200b³'),
        ('\u200b³', 'cbrt('),
        ('cbrt(', ' ^ 1⁄'),
        (' ^ 1⁄', ' ^ '),
    ),
    '/': ((' / ', '⁄'), ('⁄', ' mod '), (' mod ', ' / ')),
    '%': (('% ', '‰ '), ('‰ ', '% ')),
    '󱹱': (('󱹱 ', '󱹲 '), ('󱹲 ', '󱹱 ')),
    'τ': (('τ', 'π'), ('π', 'τ')),
    'π': (('π', 'τ'), ('τ', 'π')),
    'e': (('e', 'ln('), ('ln(', 'lsez('), ('lsez(', 'ldec('), ('ldec(', 'e')),
    'ln(': (('ln(', 'e'), ('e', 'lsez('), ('lsez(', 'ldec('), ('ldec(', 'ln(')),
    'lsez(': (('lsez(', 'ldec('), ('ldec(', 'lsez(')),
    'ldec(': (('ldec(', 'lsez('), ('lsez(', 'ldec(')),
    'SIN(': (('asin(', 'CSC('), ('SIN(', 'asin('), ('acsc(', 'SIN('), ('CSC(', 'acsc(')),
    'COS(': (('acos(', 'SEC('), ('COS(', 'acos('), ('asec(', 'COS('), ('SEC(', 'asec(')),
    'TAN(': (('atan(', 'COT('), ('TAN(', 'atan('), ('acot(', 'TAN('), ('COT(', 'acot(')),
}

#
# These are erased as a whole by the backspace
#
_BACKSPACE_WHOLE = re.compile(r'(arc[a-z]{3}h?\(|a[a-z]{3}h?\(|[A-Z]{3}H?\(|ln\(|lsez\(|ldec\(|lbin\(|sqrt\(?|cbrt\(?|mod|\u200b?[²³]|.)\s*$', re.DOTALL)


def _apply_key(expression: str, value: str, decimal: bool, currency_mode: bool) -> str:
    """
    Returns the new expression after a key is pressed
    """
    if not value:
        return expression

    if value == 'C':
        return '0'

    if value == '⌫':
        return _BACKSPACE_WHOLE.sub('', expression.rstrip(), count=1).rstrip() or '0'

    if value == '.':
        separator = ';' if currency_mode and not decimal else '.'
        number = re.search(r'[0-9_.;]*$', expression).group(0)

        if separator == ';':
            if ';' in number:
                return expression

        elif '..' in number:
            return expression

        elif '.' in number and not number.endswith('.'):
            #
            # Starts the recurring digits
            #
            return expression + '..'

        return expression + ('' if number else '0') + separator

    for ending, replacement in _KEY_CYCLES.get(value, ()):
        if expression.endswith(ending):
            return expression[:-len(ending)] + replacement

    if expression in ('', '0'):
        if value in ('±', '00'):
            return '0'

        #
        # Numbers, constants, functions and the negative sign replace the zero,
        # the other operators use it
        #
        if value in ('+', '*', '/', '^', '%', '󱹱', ')'):
            return '0' + value

        return value

    return expression + value


@app.route('/calculator/process', methods=['POST'])
def api_calculator_process() -> dict:
    dados = json.loads(request.data.decode('utf-8'))
    dados['base'] = int(dados['base'])
    dados['places'] = int(dados['places'])
    dados['grouping'] = int(dados['grouping'])
    dados['sezimal_digits'] = dados['sezimal_digits'] == 'true'
    dados['sezimal_punctuation'] = dados['sezimal_punctuation'] == 'true'
    dados['spellout'] = dados['spellout'] == 'true'
    dados['currency_mode'] = dados['currency_mode'] == 'true'

    calculator = SezimalCalculator()
    calculator.locale = dados['locale']
    calculator.grouping_digits = dados['grouping']
    calculator.currency_mode = dados['currency_mode']
    calculator.decimal = False
    calculator.precision = dados['places']
    calculator.decimal = dados['base'] == 14
    calculator.sezimal_digits = dados['sezimal_digits']
    calculator.sezimal_punctuation = dados['sezimal_punctuation']
    calculator.regularized_digits = dados['niftimal'] != 'Z' and dados['niftimal'] != 'z'
    calculator.regularized_letter_digits = dados['niftimal'] == 'z'
    calculator.unit = dados['sezimal_unit']
    # calculator.suffix = dados['sezimal_unit']
    calculator.decimal_unit = dados['decimal_unit']
    # calculator.decimal_suffix = dados['decimal_unit']
    calculator.unit_as_fraction = False
    calculator.angle = dados['sezimal_angle_unit']
    calculator.decimal_angle = dados['decimal_angle_unit']
    calculator.angle_as_fraction = calculator.angle == 'mdl'
    # calculator.angle_as_fraction = False

    if calculator.decimal_unit.endswith('turn') \
        or calculator.decimal_unit.startswith('tau_') \
        or calculator.decimal_unit.startswith('pi_'):
        calculator.unit_as_fraction = True

    # calculator.debug = True

    #
    # The keys pressed while the previous request was being processed
    # come all together, in the order they were pressed
    #
    values = dados.get('values') or [dados.get('value', '')]

    #
    # Only refreshing the display, or repeating the equals sign,
    # an angle is still an angle
    #
    if dados.get('angle_result') and all(value in ('', '=') for value in values):
        calculator.show_angle(SezimalFraction(dados['angle_result']))
        values = []

    expression = dados['expression']

    for value in values:
        if value == '=':
            calculator.expression = expression
            calculator.eval_expression()
        else:
            calculator.expression = _apply_key(expression, value, calculator.decimal, dados['currency_mode'])

        expression = calculator.expression

    display = calculator.display

    if dados['niftimal'] == '-':
        niftimal_display = ''
    else:
        niftimal_display = calculator.niftimal_display

    if calculator.sezimal_digits:
        display = display.replace(calculator.locale.SEZIMAL_SEPARATOR, '󱹮')
        display = display.replace('󱹮󱹮', '󱹯')
        display = display.replace(calculator.locale.GROUP_SEPARATOR, '󱹭')
        display = display.replace(calculator.locale.FRACTION_GROUP_SEPARATOR, '󱹭')

        niftimal_display = niftimal_display.replace(calculator.locale.SEZIMAL_SEPARATOR, '󱹮')
        niftimal_display = niftimal_display.replace('󱹮󱹮', '󱹯')
        niftimal_display = niftimal_display.replace(calculator.locale.GROUP_SEPARATOR, '󱹭')
        niftimal_display = niftimal_display.replace(calculator.locale.FRACTION_GROUP_SEPARATOR, '󱹭')

    else:
        display = display.replace(',,', '„').replace('..', '‥')
        niftimal_display = niftimal_display.replace(',,', '„')

    decimal_display = calculator.decimal_display.replace(',,', '„').replace('..', '‥')

    display = display.replace('ₑ', '<sub class="constant">𝑒</sub>')
    niftimal_display = niftimal_display.replace('ₑ', '<sub class="constant">𝑒</sub>')
    decimal_display = decimal_display.replace('ₑ', '<sub class="constant">𝑒</sub>')

    display = display.replace('e', '<span class="constant">𝑒</span>')
    niftimal_display = niftimal_display.replace('e', '<span class="constant">𝑒</span>')
    decimal_display = decimal_display.replace('e', '<span class="constant">𝑒</span>')

    for c in ('τ', 'π', 'φ'):
        display = display.replace(c, f'<span class="constant">{c}</span>')
        niftimal_display = niftimal_display.replace(c, f'<span class="constant">{c}</span>')
        decimal_display = decimal_display.replace(c, f'<span class="constant">{c}</span>')

    #
    # Chrome doesn’t play nice with the fraction slash,
    # so we convert it to mathml
    #
    # if 'Chrome' in request.headers.get('User-Agent', ''):
    #     display = _fraction_to_mathml(display)
    #     niftimal_display = _fraction_to_mathml(niftimal_display)
    #     decimal_display = _fraction_to_mathml(decimal_display)

    resposta = {
        'expression': calculator.sezimal_expression,
        'decimal_expression': calculator.decimal_expression,
        'display': display,
        'decimal_display': decimal_display,
        'niftimal_display': niftimal_display,
        'angle_result': str(calculator.angle_result) if calculator.angle_result is not None else None,
        'show_spellout': False,
        'spellout': '',
        'separator': calculator.locale.SEZIMAL_SEPARATOR,
        'group_separator': calculator.locale.GROUP_SEPARATOR,
        'digits': calculator.locale.DIGITS,
        'sezimal_digits': calculator.sezimal_digits,
        'currency_separator': calculator.locale.CURRENCY_SEPARATOR,
        'currency_unit_symbol': calculator.locale.CURRENCY_UNIT_SYMBOL,
    }

    if not calculator.error:
        # if dados['sezimal_unit']:
        #     if dados['sezimal_unit'] in UNIT_SIMPLIFIED_SYMBOL:
        #         resposta['display'] += UNIT_SIMPLIFIED_SYMBOL[dados['sezimal_unit']]
        #     else:
        #         resposta['display'] += '\N{NNBSP}' + dados['sezimal_unit']
        #
        # if dados['decimal_unit']:
        #     if dados['decimal_unit'] in '%‰‱':
        #         resposta['decimal_display'] += dados['decimal_unit']
        #     elif dados['decimal_unit'][0] in ('π', 'τ') \
        #         or 'pi_' in dados['decimal_unit'] \
        #         or 'tau_' in dados['decimal_unit']:
        #         resposta['decimal_display'] += '\N{ZWSP}' + dados['decimal_unit']
        #     else:
        #         resposta['decimal_display'] += '\N{NNBSP}' + dados['decimal_unit']

        if dados['spellout']:
            resposta['show_spellout'] = True
            resposta['spellout'] = calculator.spellout

    return jsonify(resposta)


_TRANSLATIONS = {
    'ar': 'حاسبة',
    'bz': 'Kawkuladora',
    'ca': 'Calculadora',
    'de': 'Taschenrechner',
    'el': 'Αριθμομηχανή',
    'eo': 'Kalkulilo',
    'es': 'Calculadora',
    'fa': 'حساب',
    'fr': 'Calculatrice',
    'ga': 'Áireamhán',
    'gl': 'Calculadora',
    'gn': 'Calculadora',
    'he': 'מחשבון',
    'hi': 'कैलकुलेटर',
    'hu': 'Számológép',
    'id': 'Kalkulator',
    'it': 'Calcolatrice',
    'ja': '電卓',
    'ko': '계산자',
    'nl': 'Rekenmachine',
    'pl': 'Kalkulator',
    'pt': 'Calculadora',
    'ro': 'Calculator',
    'ru': 'Калькулятор',
    'sw': 'Kikokotozi',
    'tr': 'Hesap',
    'uk': 'Калькулятор',
    'vi': 'Máy tính',
    'yo': 'Ẹrọ iṣiro',
    'zh': '計算機',
    'zh_CN': '计算器',
}


@sitemapper.include(lastmod='2024-09-11', changefreq='weekly', priority=0.8)
@app.route('/calculator/manifest.webmanifest')
def calculator_manifest() -> str:
    text = open('template/manifest_calculator.json').read()

    pl = browser_preferred_locale()

    if '_' in pl:
        lang = pl.split('_')[0]
    elif '-' in pl:
        lang = pl.split('-')[0]
    else:
        lang = pl

    if lang in _TRANSLATIONS:
        if pl in _TRANSLATIONS:
            text = text.replace('"Sezimal Calculator"', f'"{_TRANSLATIONS[pl]}"')
        else:
            text = text.replace('"Sezimal Calculator"', f'"{_TRANSLATIONS[lang]}"')

    if 'pt-' in pl or pl == 'pt':
        text = text.replace('"Sezimal calculator, base and units converter"', '"Calculadora sezimal, conversão de base numérica e unidades de medida"')
    elif 'bz-' in pl or pl == 'bz':
        text = text.replace('"Sezimal calculator, base and units converter"', '"Kawkuladora sezimaw, konversawn di bazi numérika i unidadis di medida"')

    return text


def _fraction_to_mathml(display):
    if '⁄' not in display:
        return display

    PARTS_OF_FRACTION = '0123456789󱸀󱸁󱸂󱸃󱸄󱸅󱹮,.󱹯󱹭„‥ 󱹬\N{ZWJ}'

    while len(display.split('⁄', 1)) == 2:
        parts = display.split('⁄', 1)

        #
        # Check if there’s a space or parentheses in either part
        #
        if ' ' not in parts[0] and '(' not in parts[0]:
            display = '<math><mfrac><mn>' + parts[0]
        #
        # There are either spaces or parentheses in the first term,
        # we have to find which is closer to the number
        #
        else:
            subparts_space = parts[0].split(' ')
            subparts_parentheses = parts[0].split('(')

            if len(subparts_space[-1]) < len(subparts_parentheses[-1]):
                display = ' '.join(subparts_space[:-1]) + '<math><mfrac><mn>' + subparts_space[-1]
            else:
                display = ' '.join(subparts_parentheses[:-1]) + '<math><mfrac><mn>' + subparts_parentheses[-1]

        display += '</mn><mn>'

        if ' ' not in parts[1] and '(' not in parts[1]:
            display += parts[1] + '</mn></mfrac></math>'
        #
        # There are either spaces or parentheses in the first term,
        # we have to find which is closer to the number
        #
        else:
            subparts_space = parts[1].split(' ')
            subparts_parentheses = parts[1].split('(')

            if len(subparts_space[0]) < len(subparts_parentheses[0]):
                display += subparts_space[0] + '</mn></mfrac></math>' + ' '.join(subparts_space[1:])
            else:
                display += subparts_parentheses[0] + '</mn></mfrac></math>' + ' '.join(subparts_parentheses[1:])

    return display


def _get_calculator_templates() -> dict:
    templates = {}

    for file_name in os.listdir(CALCULATOR_TEMPLATE_PATH):
        if '.html' not in file_name:
            continue

        templates[file_name.replace('.html', '').replace('-', '_')] = open(CALCULATOR_TEMPLATE_PATH.joinpath(file_name), 'r').read()

    return templates

def _prepare_locale_from_cookie():
    cookie = urllib.parse.unquote(request.cookies['sezimal'])
    locale = 'iso'

    try:
        base, format_token, locale, time_zone, hour_format, hemisphere, theme, mobile, show_holiday, show_seconds, calendar_displayed, locale_first_weekday, local_time_zone, show_based_time = cookie.split('|')

    except:
        try:
            base, format_token, locale, time_zone, hour_format, hemisphere, theme, mobile, show_holiday, show_seconds, calendar_displayed, locale_first_weekday, local_time_zone = cookie.split('|')

        except:
            try:
                base, format_token, locale, time_zone, hour_format, hemisphere, theme, mobile, show_holiday, show_seconds, calendar_displayed, locale_first_weekday = cookie.split('|')
            except:
                try:
                    base, format_token, locale, time_zone, hour_format, hemisphere, theme, mobile, show_holiday, show_seconds, calendar_displayed = cookie.split('|')
                except:
                    try:
                        base, format_token, locale, time_zone, hour_format, hemisphere, theme, mobile, show_holiday = cookie.split('|')
                    except:
                        base, format_token, locale, time_zone, hour_format, hemisphere, theme, mobile = cookie.split('|')
                        show_holiday = 'ISO_SEZ_SYM'

    return sezimal_locale(locale)
