

__all__ = ('SezimalCalculator',)

import ast
import math
from contextlib import contextmanager
from decimal import Decimal, localcontext
from fractions import Fraction as DecimalFraction

from ..sezimal import Sezimal, SezimalInteger, SezimalFraction, \
    SezimalDecimalUnit
from ..base import default_to_sezimal_digits, validate_clean_decimal, \
    sezimal_format, decimal_format, niftimal_format, sezimal_context
from ..base.formatting import PER_SYMBOLS
from ..exponents import sezimal_exponent_to_decimal_exponent, \
    decimal_exponent_to_sezimal_exponent
from ..units import sezimal_to_decimal_unit, decimal_to_sezimal_unit, \
    sezimal_to_sezimal_unit
from ..exponents import sezimal_exponent_to_factor, sezimal_symbol_to_exponent
from ..text import sezimal_spellout
from ..functions.trigonometry import *
from ..localization import SezimalLocale, sezimal_locale

from .operations import *


#
# Precision used for the calculations in base ten,
# the results are rounded to the number of places chosen
#
_DECIMAL_CALCULATION_PRECISION = 400

#
# Maximum number of (sezimal) digits of a result, bigger numbers
# would take too long to be calculated and displayed
#
_MAXIMUM_DIGITS = 10_000


_INVERSE_TRIGONOMETRIC_METHODS = tuple(
    prefix + name
    for name in ('sin', 'csc', 'cos', 'sec', 'tan', 'cot')
    for prefix in ('arc', 'a')
)


class _SafeOperations(ast.NodeTransformer):
    """
    Replaces the operations that need special care with the calculator’s methods
    """
    def visit_BinOp(self, node):
        self.generic_visit(node)

        if isinstance(node.op, ast.Pow):
            return self._call('_power', node.left, node.right)
        elif isinstance(node.op, ast.Mod):
            return self._call('_modulo', node.left, node.right)

        return node

    def visit_Call(self, node):
        self.generic_visit(node)

        if isinstance(node.func, ast.Attribute):
            if node.func.attr == 'factorial':
                return self._call('_factorial', node.func.value)
            elif node.func.attr == 'per':
                return self._call('_per', node.func.value, *node.args)

        return node

    def _call(self, method, *args):
        return ast.Call(
            func=ast.Attribute(value=ast.Name(id='self', ctx=ast.Load()), attr=method, ctx=ast.Load()),
            args=list(args),
            keywords=[],
        )


class SezimalCalculator:
    def __init__(self, expression: str = '0', locale: str | SezimalLocale = None):
        self.sezimal_digits = False
        self.sezimal_punctuation = True
        self.regularized_digits = True
        self.regularized_letter_digits = False
        self.decimal = False
        self.precision = 3
        self.locale = locale
        self.grouping_digits = 3
        self.suffix = ''
        self.decimal_suffix = ''
        self.factor = Sezimal(1)
        self.unit = ''
        self.decimal_unit = ''
        self.unit_as_fraction = False
        self.angle = 'mdl'
        self.decimal_angle = 'tau_rad'
        self.angle_as_fraction = False
        self.debug = False
        self.currency_mode = False
        self.angle_result = None
        self.expression = expression

    @property
    def expression(self):
        return self._expression

    @expression.setter
    def expression(self, text: str):
        self.angle_result = None
        self._expression = text.replace('E', 'e')
        self._expression = self._expression.replace('pi', 'π').replace('PI', 'π')
        self._expression = self._expression.replace('tau', 'τ').replace('TAU', 'τ')
        self._expression = self._expression.replace('phi', 'φ').replace('PHI', 'φ')
        self._expression = self._expression.replace('sqrt_2', '√2').replace('SQRT_2', '√2')
        self._expression = self._expression.replace('\u200b', '')
        self._expression = self._expression.replace('SeC', 'SEC')

        if self.debug:
            self._prepare_expression()
        else:
            try:
                with self._calculation_context():
                    self._prepare_expression()

                self.error = False
            except Exception:
                self._set_error()

    @contextmanager
    def _calculation_context(self):
        """
        The precision settings are global (sezimal) and per thread (decimal),
        so they’re always explicitly set, and restored at the end
        """
        with sezimal_context.preserved(), localcontext() as context:
            if self.decimal:
                context.prec = _DECIMAL_CALCULATION_PRECISION
            else:
                context.prec = sezimal_context.decimal_precision + 1

            yield

    @property
    def sezimal_expression(self):
        return self._sezimal_expression

    @property
    def decimal_expression(self):
        return self._decimal_expression

    @property
    def decimal(self):
        return self._decimal

    @decimal.setter
    def decimal(self, decimal: bool = False):
        self._decimal = decimal

    @property
    def precision(self):
        if self.decimal:
            return self._decimal_precision

        return self._sezimal_precision

    @precision.setter
    def precision(self, precision: int | str | Decimal | Sezimal | SezimalInteger):
        precision = SezimalInteger(precision)

        if self.decimal:
            self._decimal_precision = precision
            self._sezimal_precision = decimal_exponent_to_sezimal_exponent(precision * -1) * -1

        else:
            self._sezimal_precision = precision
            self._decimal_precision = sezimal_exponent_to_decimal_exponent(precision * -1) * -1

    @property
    def locale(self):
        return self._locale

    @locale.setter
    def locale(self, locale: str | SezimalLocale = None):
        self._locale = sezimal_locale(locale)

    @property
    def display(self):
        if self.sezimal_digits:
            res = default_to_sezimal_digits(self._display)
        else:
            res = self._display

        if self.locale and self.locale.RTL:
            return '\N{RLO}' + res + '\N{PDF}'

        return res

    @property
    def decimal_display(self):
        res = self._decimal_display

        if self.locale and self.locale.RTL:
            return '\N{RLO}' + res + '\N{PDF}'

        return res

    @property
    def niftimal_display(self):
        return self._niftimal_display

    @property
    def spellout(self):
        if self.locale:
            lang = self.locale.LANGUAGE_TAG
        else:
            lang = 'en'

        if self.grouping_digits == 4:
            lang = 'en_misali'

        expression = self._sezimal_expression.replace('_', '')

        if expression.endswith(' ^ 2'):
            expression = expression[0:-3] + '²'
        elif expression.endswith(' ^ 3'):
            expression = expression[0:-3] + '³'

        expression = expression.replace(' ^ 2 ',' ² ')
        expression = expression.replace(' ^ 3 ',' ³ ')

        spellout = ''

        for part in expression.split(' '):
            if not part:
                continue

            if self.unit and part.replace('.', '').isdigit():
                spellout += sezimal_spellout(f'SH-{self.unit} {part}', lang, self.sezimal_punctuation) + ' '
            elif self.unit and part.replace('/', '').replace('⁄', '').isdigit():
                spellout += sezimal_spellout(f'SH-{self.unit} {part}', lang, self.sezimal_punctuation) + ' '
            else:
                if self.currency_mode:
                    try:
                        part = SezimalDecimalUnit(part)
                        spellout += sezimal_spellout(part.unit, lang, self.sezimal_punctuation) + '; '
                        spellout += sezimal_spellout(part.subunit, lang, self.sezimal_punctuation) + ' '
                        continue
                    except:
                        pass

                spellout += sezimal_spellout(part, lang, self.sezimal_punctuation) + ' '

        return spellout.strip()

    def _determine_precision(self, number: str, max_precision: SezimalInteger, result: bool = False) -> SezimalInteger:
        number = str(number)

        if '.' in number and number[-1] != '.':
            precision = SezimalInteger(Decimal(len(number.split('.')[1])))

            if result:
                while number and number.endswith('0'):
                    precision -= 1
                    number = number[:-1]

        elif ';' in number and number[-1] != ';':
            precision = SezimalInteger(Decimal(len(number.split(';')[1])))

            if result:
                while number and number.endswith('0'):
                    precision -= 1
                    number = number[:-1]

        else:
            precision = SezimalInteger(0)

        return min(precision, max_precision)

    def _format_sezimal(self, number, display: bool = False, part: str = '', keep_original_aspect=True):
        if part and type(part) == str and '⁄' in part:
            numerator, denominator = part.split('⁄')

            numerator = self._format_sezimal(numerator, display, numerator, keep_original_aspect)

            if denominator:
                denominator = self._format_sezimal(denominator, display, denominator, keep_original_aspect)

                if display and denominator == '1':
                    return numerator

                return numerator + '⁄' + denominator

            return numerator + '⁄'

        elif type(number) == SezimalFraction:
            numerator, denominator = number.numerator, number.denominator
            numerator = self._format_sezimal(numerator, display, numerator, keep_original_aspect)
            denominator = self._format_sezimal(denominator, display, numerator, keep_original_aspect)

            if display and denominator == '1':
                return numerator

            return numerator + '⁄' + denominator

        precision = self._determine_precision(number, self._sezimal_precision)
        recurring_digits_notation = '..' in part if type(part) == str else False

        params = {
            'sezimal_places': precision,
            'sezimal_digits': self.sezimal_digits,
            'sezimal_punctuation': self.sezimal_punctuation,
            'recurring_digits_notation': recurring_digits_notation,
            'keep_original_aspect': keep_original_aspect,
            'grouping_digits': self.grouping_digits,
        }

        if display:
            params['use_fraction_group_separator'] = True
            params['suffix'] = self.suffix
        else:
            params['sezimal_separator'] = '.'
            params['group_separator'] = '_'
            params['fraction_group_separator'] = '_'
            params['sezimal_digits'] = False
            params['sezimal_punctuation'] = False
            params['typographical_negative'] = False

        if not keep_original_aspect:
            if not recurring_digits_notation:
                number = round(number, precision)

        if display:
            if self.currency_mode and type(number) == SezimalDecimalUnit:
                del params['sezimal_places']
                return self.locale.format_currency(number, **params)

            return self.locale.format_number(number, **params)

        if self.currency_mode and type(number) == SezimalDecimalUnit:
            del params['sezimal_places']
            res = sezimal_format(number.unit, **params)

            if part and part[-1] == ';':
                res += ';'
            elif number.subunit:
                res += ';' + sezimal_format(number.subunit, **params)

            return res

        return sezimal_format(number, **params)

    def _format_decimal(self, number, display: bool = False, part: str = '', keep_original_aspect: bool = True):
        if (part and (type(part) == str and '⁄' in part)) or (type(number) == SezimalFraction):
            if type(number) == SezimalFraction:
                numerator = number.numerator.decimal
                denominator = number.denominator.decimal
            else:
                numerator, denominator = part.split('⁄')

            numerator = self._format_decimal(numerator, display, numerator, keep_original_aspect)

            if denominator:
                denominator = self._format_decimal(denominator, display, denominator, keep_original_aspect)

                if display and denominator == '1':
                    return numerator

                return numerator + '⁄' + denominator

            return numerator + '⁄'

        elif not part and type(number) == DecimalFraction:
            numerator, denominator = number.numerator, number.denominator
            numerator = Decimal(numerator)
            denominator = Decimal(denominator)
            numerator = self._format_decimal(numerator, display, numerator, keep_original_aspect)
            denominator = self._format_decimal(denominator, display, numerator, keep_original_aspect)

            if display and denominator == '1':
                return numerator

            return numerator + '⁄' + denominator

        if type(number) == Decimal and keep_original_aspect:
            #
            # Avoids the exponents, as in 0E-10
            #
            number = format(number, 'f')

        precision = self._determine_precision(number, self._decimal_precision)
        recurring_digits_notation = '..' in part if type(part) == str else False

        params = {
            'decimal_places': precision,
            'recurring_digits_notation': recurring_digits_notation,
            'keep_original_aspect': keep_original_aspect,
        }

        if display:
            params['use_fraction_group_separator'] = True
            params['suffix'] = self.decimal_suffix
        else:
            params['decimal_separator'] = '.'
            params['group_separator'] = '_'
            params['fraction_group_separator'] = '_'
            params['typographical_negative'] = False

        if not keep_original_aspect:
            if not recurring_digits_notation:
                number = round(number, precision.decimal)

        if display:
            return self.locale.format_decimal_number(number, **params)

        return decimal_format(number, **params)

    def _format_niftimal(self, number, part: str = ''):
        if part and type(part) == str and '⁄' in part:
            numerator, denominator = part.split('⁄')

            numerator = self._format_niftimal(Sezimal(numerator), numerator)

            if denominator:
                denominator = self._format_niftimal(Sezimal(denominator), denominator)

                if denominator == '1':
                    return numerator

                return numerator + '⁄' + denominator

            return numerator + '⁄'

        elif not part and type(number) == SezimalFraction:
            numerator, denominator = number.numerator, number.denominator
            numerator = self._format_niftimal(numerator, str(numerator))
            denominator = self._format_niftimal(denominator, str(numerator))

            if denominator == '1':
                return numerator

            return numerator + '⁄' + denominator

        precision = self._determine_precision(number, self._sezimal_precision)
        recurring_digits_notation = '..' in part if type(part) == str else False

        params = {
            'niftimal_places': precision // 2 if precision % 2 == 0 else (precision // 2) + 1,
            'sezimal_digits': self.sezimal_digits,
            'sezimal_punctuation': self.sezimal_punctuation,
            'recurring_digits_notation': recurring_digits_notation,
            'use_fraction_group_separator': True,
            'suffix': self.suffix,
            'regularized_digits': self.regularized_digits,
            'regularized_letter_digits': self.regularized_letter_digits,
            # 'niftimal_separator': '󱹮',
            # 'group_separator': ' ',
            # 'fraction_group_separator': ' ',
            'grouping_digits': 2 if self.grouping_digits == 4 else 3,
        }

        if type(number) == str:
            number = Sezimal(number)

        return self.locale.format_niftimal_number(number, **params)
        # return niftimal_format(number, **params)

    def _apply_sezimal_or_recurring_mark(self, display: str, separator: str, suffix: str) -> str:
        if suffix in PER_SYMBOLS:
            display = display[0:len(suffix) * -1]
        elif suffix:
            display = display[0:(len(suffix) + 1) * -1]

        display += separator

        if suffix in PER_SYMBOLS:
            display += suffix
        elif suffix:
            display += '\u202f' + suffix

        return display

    def _prepare_expression(self):
        if not self.expression:
            self._display = ''
            self._decimal_display = ''
            self._niftimal_display = ''
            self._prepared_expression = ''
            self._sezimal_expression = ''
            self._decimal_expression = ''
            return

        #
        # Zero is zero in all the units, except for the temperature scales
        #
        if self.expression == '0' and not (self.decimal_unit and self.unit.endswith(('gtk', 'tap'))):
            if self.sezimal_digits:
                self._display = '󱸀'
                self._niftimal_display = '󱸀'
            else:
                self._display = '0'
                self._niftimal_display = '0'

            self._decimal_display = '0'

            if self.decimal:
                self._prepared_expression = "Decimal('0')"
            else:
                self._prepared_expression = "Sezimal('0')"

            self._sezimal_expression = "0"
            self._decimal_expression = "0"

            return

        exp = self.expression

        #
        # Replace operators first
        #
        for o in _OPERATOR:
            text = _OPERATOR[o]
            exp = exp.replace(o, text)

        #
        # One item for each parenthesis still opened:
        # 'angle', the argument is an angle;
        # 'ratio', the argument of an inverse trigonometric function,
        # or of a hyperbolic function, a pure number;
        # '', plain parenthesis
        #
        parentheses = []

        prepared_expression = ''
        display = ''
        decimal_display = ''
        niftimal_display = ''
        sezimal_expression = ''
        decimal_expression = ''

        parts = exp.split()

        if parts and parts[-1] == '__PLUS_MINUS__':
            parts = self._invert_sign(parts[:-1])

        previous_part = ''
        before_sign = None

        for part in parts:
            part = part.strip()

            if not part:
                continue

            if part in _IN_PREPARED_EXPRESSION_OPERATION:
                if part == '__SUBTRACT__' and not self._is_operand_end(previous_part):
                    #
                    # It’s the sign of the next number
                    #
                    before_sign = (display, niftimal_display, sezimal_expression, decimal_display, decimal_expression)
                else:
                    before_sign = None

                if part in _PER_OPERATIONS and (self.decimal or not self.currency_mode):
                    #
                    # 5% applies to the number before it only, so that 100 ÷ 5% = 2000
                    #
                    prepared_expression += '.per(' + _IN_PREPARED_EXPRESSION_OPERATION[part][1:] + ')'
                else:
                    prepared_expression += _IN_PREPARED_EXPRESSION_OPERATION[part]

                if part in _PER_OPERATIONS:
                    sezimal_expression += f'{_NICE_OPERATION[part]} '
                    decimal_expression += f'{_NICE_OPERATION[part]} '
                elif part in _NO_SPACE_OPERATIONS:
                    sezimal_expression += f'{_IN_EXPRESSION_OPERATION[part]}'
                    decimal_expression += f'{_IN_EXPRESSION_OPERATION[part]}'
                else:
                    sezimal_expression += f' {_IN_EXPRESSION_OPERATION[part]} '
                    decimal_expression += f' {_IN_EXPRESSION_OPERATION[part]} '

                #
                # Deals with negative numbers
                #
                if part == '__SUBTRACT__':
                    if previous_part == '':
                        display += ' −'
                        decimal_display += ' −'
                        niftimal_display += ' −'

                    elif previous_part in _IN_PREPARED_EXPRESSION_OPERATION:
                        if previous_part.strip() in _PER_OPERATIONS:
                            display += _NICE_OPERATION[part]
                            decimal_display += _NICE_OPERATION[part]
                            niftimal_display += _NICE_OPERATION[part]
                        else:
                            display += ' −'
                            decimal_display += ' −'
                            niftimal_display += ' −'

                    else:
                        display += _NICE_OPERATION[part]
                        decimal_display += _NICE_OPERATION[part]
                        niftimal_display += _NICE_OPERATION[part]

                else:
                    display += _NICE_OPERATION[part]
                    decimal_display += _NICE_OPERATION[part]
                    niftimal_display += _NICE_OPERATION[part]

                previous_part = part

                if self.decimal:
                    for symbol, expression_text, niftimal_text, sd_niftimal_text in _PER_OPERATIONS_DECIMAL_TO_SEZIMAL:
                        display_text = expression_text.replace('/', '÷')
                        display_text = display_text.replace('_', self.locale.GROUP_SEPARATOR)

                        display = display.replace(symbol, display_text)
                        sezimal_expression = sezimal_expression.replace(symbol, expression_text)

                        if self.sezimal_digits:
                            niftimal_display = niftimal_display.replace(symbol, sd_niftimal_text)
                        else:
                            niftimal_display = niftimal_display.replace(symbol, niftimal_text)

                else:
                    for symbol, expression_text in _PER_OPERATIONS_SEZIMAL_TO_DECIMAL:
                        display_text = expression_text.replace('/', '÷')
                        display_text = display_text.replace('_', self.locale.GROUP_SEPARATOR)

                        decimal_display = decimal_display.replace(symbol, display_text)
                        decimal_expression = decimal_expression.replace(symbol, expression_text)

                if part in _INVERSE_TRIGONOMETRIC_FUNCTION or part in _HYPERBOLIC_FUNCTION:
                    parentheses.append('ratio')
                elif part in _TRIGONOMETRIC_FUNCTION:
                    parentheses.append('angle')
                elif part == '__LEFT_PARENTHESIS__':
                    parentheses.append('')
                elif part == '__RIGHT_PARENTHESIS__' and parentheses:
                    parentheses.pop()

                continue

            if part == '.' or part == ';':
                continue

            previous_part = part

            #
            # The innermost trigonometric function defines what the number is
            #
            argument = next((item for item in reversed(parentheses) if item), '')

            negative = before_sign is not None
            texts_before_sign = before_sign
            before_sign = None

            if part in _CONSTANTS:
                prepared_expression += part
                display += part
                decimal_display += part
                niftimal_display += part
                sezimal_expression += part
                decimal_expression += part

            elif self.decimal:
                if '⁄' in part:
                    if part.endswith('⁄'):
                        number = Decimal(part[:-1])
                        prepared_expression += f"Decimal('{number}')"
                    else:
                        num, den = part.split('⁄')
                        number = Decimal(num) / Decimal(den)
                        prepared_expression += f"Decimal('{number}')"
                elif part.endswith('..'):
                    number = Decimal(validate_clean_decimal(part[:-2]))
                    prepared_expression += f"Decimal('{number}')"
                elif part.endswith('.'):
                    number = Decimal(validate_clean_decimal(part[:-1]))
                    prepared_expression += f"Decimal('{number}')"
                elif part.endswith(';'):
                    number = Decimal(validate_clean_decimal(part[:-1]))
                    prepared_expression += f"Decimal('{number}')"
                else:
                    number = Decimal(validate_clean_decimal(part))
                    prepared_expression += f"Decimal('{number}')"

                decimal_display += self._format_decimal(part, display=True, part=part)
                decimal_expression += self._format_decimal(part, part=part)

                if argument == 'angle' and self.angle and self.decimal_angle:
                    number = self._from_mandala(
                        self._to_mandala(number, self.decimal_angle),
                        self.angle,
                        return_fraction=self.angle_as_fraction,
                    )

                    if not self.angle_as_fraction:
                        number = round(number, self._sezimal_precision)

                elif self.unit and self.decimal_unit and argument != 'ratio':
                    #
                    # The sign has to be converted together with the number:
                    # −40 °C isn’t the opposite of 40 °C in the other scales
                    #
                    if negative:
                        number = -number

                    number = decimal_to_sezimal_unit(number, self.decimal_unit, self.unit, return_fraction=self.unit_as_fraction)

                    if negative:
                        if number < 0:
                            number = number * -1
                        else:
                            display, niftimal_display, sezimal_expression = texts_before_sign[:3]

                    if not self.unit_as_fraction:
                        number = round(number, self._sezimal_precision)

                elif self.currency_mode:
                    number = SezimalDecimalUnit(number)

                elif self.factor:
                    number *= self.factor
                    number = round(number, self._sezimal_precision)

                else:
                    number = Sezimal(number)

                display += self._format_sezimal(number, display=True)
                niftimal_display += self._format_niftimal(number)
                sezimal_expression += self._format_sezimal(number)

            else:
                cleaned_part = part

                if '⁄' in part:
                    if part.endswith('⁄'):
                        cleaned_part = part[:-1]
                        number = Sezimal(part[:-1])
                        prepared_expression += f"Sezimal('{number}')"
                    else:
                        number = SezimalFraction(part)
                        prepared_expression += f"SezimalFraction('{number}')"
                elif part.endswith('..'):
                    cleaned_part = part[:-2]
                    number = Sezimal(part[:-2])
                    prepared_expression += f"Sezimal('{number}')"
                elif part.endswith('.'):
                    cleaned_part = part[:-1]
                    number = Sezimal(part[:-1])
                    prepared_expression += f"Sezimal('{number}')"
                elif self.currency_mode:
                    number = SezimalDecimalUnit(part)

                    if part[-1] == ';':
                        prepared_expression += f"SezimalDecimalUnit('{number};')"
                    else:
                        prepared_expression += f"SezimalDecimalUnit('{number}')"

                    cleaned_part = str(number.sezimal)
                else:
                    number = Sezimal(part)
                    prepared_expression += f"Sezimal('{number}')"

                if self.currency_mode:
                    display += self._format_sezimal(number, display=True, part=part)
                    niftimal_display += self._format_niftimal(cleaned_part, part=part)
                    sezimal_expression += self._format_sezimal(number, part=part)
                else:
                    display += self._format_sezimal(part, display=True, part=part)
                    niftimal_display += self._format_niftimal(cleaned_part, part=part)
                    sezimal_expression += self._format_sezimal(part, part=part)

                if argument == 'angle' and self.angle and self.decimal_angle:
                    number = self._from_mandala(
                        self._to_mandala(number, self.angle),
                        self.decimal_angle,
                        return_fraction=self.angle_as_fraction,
                    )

                    if not self.angle_as_fraction:
                        number = round(number.decimal, int(self._decimal_precision))

                elif self.unit and self.decimal_unit and argument != 'ratio':
                    if negative:
                        number = number * -1

                    number = sezimal_to_decimal_unit(number, self.unit, self.decimal_unit, return_fraction=self.unit_as_fraction)

                    if negative:
                        if number < 0:
                            number = number * -1
                        else:
                            decimal_display, decimal_expression = texts_before_sign[3:]

                    if not self.unit_as_fraction:
                        try:
                            number = round(number.decimal, int(self._decimal_precision))
                        except:
                            number = number.decimal

                elif self.currency_mode:
                    number = number.decimal

                elif self.factor:
                    number /= self.factor

                    try:
                        number = round(number.decimal, int(self._decimal_precision))
                    except:
                        number = number.decimal

                else:
                    number = number.decimal

                decimal_display += self._format_decimal(number, display=True)
                decimal_expression += self._format_decimal(number)

        prepared_expression += ')' * len(parentheses)

        if self.sezimal_digits:
            display = display.replace('lbin', 'log󱹊')
            display = display.replace('lsez', 'log󱹉󱹈')
            display = display.replace('ldec', 'log󱹉󱹌')
        else:
            display = display.replace('lbin', 'log₂')
            display = display.replace('lsez', 'log₁₀')
            display = display.replace('ldec', 'log₁₄')

        display = display.replace('ln', 'logₑ')
        display = display.replace('sqrt', '√')
        display = display.replace('cbrt', '∛')

        decimal_display = decimal_display.replace('lbin', 'log₂')
        decimal_display = decimal_display.replace('ln', 'logₑ')
        decimal_display = decimal_display.replace('lsez', 'log₆')
        decimal_display = decimal_display.replace('ldec', 'log₁₀')
        decimal_display = decimal_display.replace('sqrt', '√')
        decimal_display = decimal_display.replace('cbrt', '∛')

        self._prepared_expression = prepared_expression
        self._display = display
        self._decimal_display = decimal_display
        self._niftimal_display = niftimal_display

        sezimal_expression = sezimal_expression.replace('**', '^')
        decimal_expression = decimal_expression.replace('**', '^')
        sezimal_expression = sezimal_expression.replace('* *', '^')
        decimal_expression = decimal_expression.replace('* *', '^')

        self._sezimal_expression = sezimal_expression
        self._decimal_expression = decimal_expression

        if self.decimal:
            self._expression = self._decimal_expression
        else:
            self._expression = self._sezimal_expression

    def eval_expression(self):
        if not self.expression:
            return

        if self.debug:
            self._eval_prepared_expression()
            return

        try:
            self._eval_prepared_expression()
        except Exception:
            self._set_error()

    def _eval_prepared_expression(self):
        with self._calculation_context():
            tree = ast.parse(self._prepared_expression, mode='eval')
            is_angle = self._is_angle(tree.body)
            tree = ast.fix_missing_locations(_SafeOperations().visit(tree))

            names = {
                '__builtins__': {},
                'self': self,
                'Decimal': Decimal,
                'Sezimal': Sezimal,
                'SezimalFraction': SezimalFraction,
                'SezimalDecimalUnit': SezimalDecimalUnit,
            }

            if self.decimal:
                names.update(_DECIMAL_CONSTANTS)
            else:
                names.update({'e': e, 'π': π, 'τ': τ, 'φ': φ})

            response = eval(compile(tree, '<calculator>', 'eval'), names)

            if is_angle and self.angle and self.decimal_angle:
                self.show_angle(
                    self._to_mandala(response, self.decimal_angle if self.decimal else self.angle).simplify()
                )
                return

            if self.decimal:
                if type(response) != Decimal:
                    response = response.decimal

                response = round(response, int(self._decimal_precision))
                expression = self._format_decimal(response)
            else:
                if type(response) != SezimalFraction:
                    response = round(response, self._sezimal_precision)

                expression = self._format_sezimal(response)

        self.expression = expression

    def show_angle(self, angle: SezimalFraction):
        """
        Shows an angle, given in mandalas, in both of the chosen angle units
        """
        with self._calculation_context():
            sezimal_angle = round(Sezimal(self._from_mandala(angle, self.angle)), self._sezimal_precision)
            decimal_angle = self._from_mandala(angle, self.decimal_angle).decimal
            decimal_angle = round(decimal_angle, int(self._decimal_precision))

            sezimal_expression = self._format_sezimal(sezimal_angle)
            decimal_expression = self._format_decimal(decimal_angle)

        #
        # The angle units replace the measure units
        #
        self.unit = ''
        self.decimal_unit = ''

        decimal = self.decimal

        self.decimal = False
        self.expression = sezimal_expression
        display, niftimal_display = self._display, self._niftimal_display

        self.decimal = True
        self.expression = decimal_expression

        self.decimal = decimal
        self._display = display
        self._niftimal_display = niftimal_display
        self._sezimal_expression = sezimal_expression
        self._expression = decimal_expression if decimal else sezimal_expression
        self.angle_result = angle

    def _is_angle(self, node) -> bool:
        """
        Inverse trigonometric functions result in angles; so do
        the sum of angles and the multiples of an angle
        """
        if isinstance(node, ast.UnaryOp):
            return self._is_angle(node.operand)

        if isinstance(node, ast.BinOp):
            left, right = self._is_angle(node.left), self._is_angle(node.right)

            if isinstance(node.op, (ast.Add, ast.Sub)):
                return left or right
            elif isinstance(node.op, ast.Mult):
                return left != right
            elif isinstance(node.op, (ast.Div, ast.Mod)):
                return left and not right

            return False

        return isinstance(node, ast.Call) \
            and isinstance(node.func, ast.Attribute) \
            and node.func.attr in _INVERSE_TRIGONOMETRIC_METHODS

    def _split_angle_unit(self, unit: str) -> tuple[SezimalFraction | int, str]:
        #
        # In the sezimal side, all the units use sezimal prefixes,
        # including the ones that aren’t Shastadari units: drad is a ditiradian,
        # not a deciradian
        #
        if unit is self.angle and not unit.endswith('mdl'):
            for name in ('tau_rad', 'pi_rad', 'arcmin', 'arcsec', 'turn', 'rad', 'deg', 'gon'):
                if unit == name:
                    break

                if unit.endswith(name):
                    prefix = unit[:-len(name)]
                    return sezimal_exponent_to_factor(sezimal_symbol_to_exponent(prefix), True), name

        return 1, unit

    def _to_mandala(self, angle, unit: str) -> SezimalFraction:
        factor, unit = self._split_angle_unit(unit)

        if factor != 1:
            if type(angle) == Decimal:
                angle = SezimalFraction(angle)
            elif type(angle) != SezimalFraction:
                angle = SezimalFraction(*angle.as_integer_ratio())

            angle *= factor

        if unit.endswith('mdl'):
            return sezimal_to_sezimal_unit(angle, unit, 'mdl', return_fraction=True)

        return decimal_to_sezimal_unit(angle, unit, 'mdl', return_fraction=True)

    def _from_mandala(self, angle, unit: str, return_fraction: bool = True):
        factor, unit = self._split_angle_unit(unit)

        if unit.endswith('mdl'):
            angle = sezimal_to_sezimal_unit(angle, 'mdl', unit, return_fraction=True)
        else:
            angle = sezimal_to_decimal_unit(angle, 'mdl', unit, return_fraction=True)

        if factor != 1:
            angle = (angle / factor).simplify()

        if return_fraction:
            return angle

        return round(Sezimal(angle), sezimal_context.precision)

    def _trigonometric(self, function, angle):
        res = function(self._to_mandala(angle, self.decimal_angle if self.decimal else self.angle), 'mdl')
        return res.decimal if self.decimal else res

    def _inverse_trigonometric(self, function, ratio):
        res = self._from_mandala(function(ratio, 'mdl'), self.decimal_angle if self.decimal else self.angle)
        return res.decimal if self.decimal else Sezimal(res)

    def _hyperbolic(self, function, number):
        #
        # sinh and cosh have about |x| / ln(6) digits
        #
        if function in (sinh, cosh, csch, sech):
            size = abs(number if type(number) == Decimal else number.decimal)

            if size / Decimal(6).ln() > _MAXIMUM_DIGITS:
                if function in (sinh, cosh):
                    raise OverflowError('The result is too big')

                return Decimal(0) if self.decimal else Sezimal(0)

        res = function(number)
        return res.decimal if self.decimal else res

    def _is_operand_end(self, part: str) -> bool:
        """
        After an operand, + and − are operations; otherwise, they’re signs
        """
        return bool(part) and (
            part not in _IN_PREPARED_EXPRESSION_OPERATION
            or part in ('__RIGHT_PARENTHESIS__', '__SQUARE__', '__CUBE__', '__FACTORIAL__')
            or part in _PER_OPERATIONS
        )

    def _invert_sign(self, parts: list[str]) -> list[str]:
        #
        # Only numbers and constants have their sign inverted
        #
        if (not parts) or parts[-1] in _IN_PREPARED_EXPRESSION_OPERATION:
            return parts

        number = parts[-1]

        if len(parts) >= 2 and parts[-2] in ('__SUBTRACT__', '__ADD__'):
            #
            # Is it an operation between two numbers, or only a sign?
            #
            binary = len(parts) >= 3 and self._is_operand_end(parts[-3])

            if parts[-2] == '__SUBTRACT__':
                return parts[:-2] + (['__ADD__'] if binary else []) + [number]

            if binary:
                return parts[:-2] + ['__SUBTRACT__', number]

        return parts[:-1] + ['__SUBTRACT__', number]

    def _power(self, base, exponent):
        if isinstance(base, Sezimal) and not isinstance(base, SezimalDecimalUnit):
            size = abs(base.decimal)

            if size not in (0, 1):
                digits = abs(float(size.ln() * exponent.decimal)) / math.log(6)

                if digits > _MAXIMUM_DIGITS:
                    raise OverflowError('The result is too big')

        return base ** exponent

    def _modulo(self, dividend, divisor):
        if type(dividend) == Decimal:
            return dividend % divisor

        if isinstance(dividend, SezimalDecimalUnit) or (dividend.is_integer() and divisor.is_integer()):
            return dividend % divisor

        #
        # Sezimal’s modulo considers only the integer part of the numbers
        #
        return dividend - (divisor * (dividend / divisor).trunc(0))

    def _factorial(self, number):
        decimal = number if type(number) == Decimal else number.decimal

        if decimal < 0 or decimal != int(decimal):
            raise ValueError('The factorial is only defined for natural numbers')

        if math.lgamma(int(decimal) + 1) / math.log(6) > _MAXIMUM_DIGITS:
            raise OverflowError('The result is too big')

        if type(number) == Decimal:
            return Decimal(math.factorial(int(number)))

        #
        # An int would have its digits taken as sezimal digits
        #
        return SezimalInteger(Decimal(math.factorial(int(decimal))))

    def _per(self, number, divisor):
        if type(number) == Decimal:
            return number / divisor.decimal

        return number / divisor

    def _set_error(self):
        self.expression = ''
        self.error = True

        if self.locale:
            self._display = self.locale.upper(self.locale.ERROR)
            self._decimal_display = self.locale.upper(self.locale.ERROR)
            self._niftimal_display = self.locale.upper(self.locale.ERROR)
        else:
            self._display = 'ERROR'
            self._decimal_display = 'ERROR'
            self._niftimal_display = 'ERROR'

    def ln(self, number):
        return number.ln()


    def lsez(self, number):
        if type(number) == Decimal:
            return number.ln() / Decimal(6).ln()

        return number.log()


    def ldec(self, number):
        if type(number) == Decimal:
            return number.log()

        return number.log14()


    def sqrt(self, number):
        return number.sqrt()


    def cbrt(self, number):
        if type(number) == Decimal:
            res = abs(number) ** (Decimal(1) / 3)
            return -res if number < 0 else res

        if number < 0:
            return (number * -1).cbrt() * -1

        return number.cbrt()

    #
    # Trigonometric functions,
    # dealing with different angle units
    #
    def SIN(self, number):
        return self._trigonometric(sin, number)


    def arcsin(self, number):
        return self._inverse_trigonometric(arcsin, number)


    def asin(self, number):
        return self._inverse_trigonometric(asin, number)


    def CSC(self, number):
        return self._trigonometric(csc, number)


    def arccsc(self, number):
        return self._inverse_trigonometric(arccsc, number)


    def acsc(self, number):
        return self._inverse_trigonometric(acsc, number)


    def COS(self, number):
        return self._trigonometric(cos, number)


    def arccos(self, number):
        return self._inverse_trigonometric(arccos, number)


    def acos(self, number):
        return self._inverse_trigonometric(acos, number)


    def SEC(self, number):
        return self._trigonometric(sec, number)


    def arcsec(self, number):
        return self._inverse_trigonometric(arcsec, number)


    def asec(self, number):
        return self._inverse_trigonometric(asec, number)


    def TAN(self, number):
        return self._trigonometric(tan, number)


    def arctan(self, number):
        return self._inverse_trigonometric(arctan, number)


    def atan(self, number):
        return self._inverse_trigonometric(atan, number)


    def COT(self, number):
        return self._trigonometric(cot, number)


    def arccot(self, number):
        return self._inverse_trigonometric(arccot, number)


    def acot(self, number):
        return self._inverse_trigonometric(acot, number)


    def SINH(self, number):
        return self._hyperbolic(sinh, number)


    def arcsinh(self, number):
        return self._hyperbolic(arcsinh, number)


    def asinh(self, number):
        return self._hyperbolic(asinh, number)


    def CSCH(self, number):
        return self._hyperbolic(csch, number)


    def arccsch(self, number):
        return self._hyperbolic(arccsch, number)


    def acsch(self, number):
        return self._hyperbolic(acsch, number)


    def COSH(self, number):
        return self._hyperbolic(cosh, number)


    def arccosh(self, number):
        return self._hyperbolic(arccosh, number)


    def acosh(self, number):
        return self._hyperbolic(acosh, number)


    def SECH(self, number):
        return self._hyperbolic(sech, number)


    def arcsech(self, number):
        return self._hyperbolic(arcsech, number)


    def asech(self, number):
        return self._hyperbolic(asech, number)


    def TANH(self, number):
        return self._hyperbolic(tanh, number)


    def arctanh(self, number):
        return self._hyperbolic(arctanh, number)


    def atanh(self, number):
        return self._hyperbolic(atanh, number)


    def COTH(self, number):
        return self._hyperbolic(coth, number)


    def arccoth(self, number):
        return self._hyperbolic(arccoth, number)


    def acoth(self, number):
        return self._hyperbolic(acoth, number)
