
from typing import TypeVar

Dozenal = TypeVar('Dozenal', bound='Dozenal')
DozenalInteger = TypeVar('DozenalInteger', bound='DozenalInteger')
DozenalFraction = TypeVar('DozenalFraction', bound='DozenalFraction')

from decimal import Decimal, getcontext

from .validation import validate_clean_decimal
from .digit_conversion import dozenal_letters_to_digits
from .context import sezimal_context
from ._radix import DOZENAL


def decimal_to_dozenal(number: int | float | Decimal | str | Dozenal | DozenalInteger | DozenalFraction, dozenal_precision: int | str | DozenalInteger = None) -> str:
    if type(number).__name__ in ('Dozenal', 'DozenalInteger', 'DozenalFraction'):
        return str(number)

    number = validate_clean_decimal(str(number))

    if dozenal_precision is None:
        dozenal_precision = sezimal_context.dozenal_precision_decimal

    if number.startswith('-'):
        negative = True
        number = number[1:]
    else:
        negative = False

    if '.' in number:
        integer, fraction = number.split('.')
    else:
        integer = number
        fraction = ''

    dozenal_integer, dozenal_fraction = _decimal_fraction_to_dozenal(fraction, dozenal_precision)

    dozenal = _decimal_integer_to_dozenal(int(integer) + int(dozenal_integer))

    if dozenal_fraction:
        dozenal += '.' + dozenal_fraction

    if negative:
        dozenal = '-' + dozenal

    dozenal = dozenal_letters_to_digits(dozenal)

    return dozenal


def _decimal_integer_to_dozenal(integer: int | str) -> str:
    return DOZENAL.integer_to_digits(int(integer))


def _decimal_fraction_to_dozenal(fraction: str | Decimal, dozenal_precision: int = None) -> tuple[str, str]:
    if not fraction:
        return '0', ''

    if dozenal_precision is None:
        dozenal_precision = getcontext().prec

    return DOZENAL.decimal_fraction_to_digits(
        str(fraction), dozenal_precision, snap=(dozenal_precision // 2) + 1
    )


def _decimal_exponent_to_dozenal(exponent: int) -> int:
    if exponent == 0:
        return 0

    exponent_ten = Decimal(10) ** exponent

    if exponent > 0:
        start = ((exponent // 3) * 4) + 4
        finish = 1
        step = -1
    else:
        start = ((exponent // 3) * 4) - 4
        finish = -1
        step = 1

    for i in range(start, finish, step):
        exponent_twelve = Decimal(12) ** i

        if exponent > 0:
            if exponent_twelve <= exponent_ten:
                return i + 1

        else:
            if exponent_twelve >= exponent_ten:
                return i - 1

    return 0
