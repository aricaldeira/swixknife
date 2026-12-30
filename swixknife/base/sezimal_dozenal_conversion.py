
from typing import TypeVar

Sezimal = TypeVar('Sezimal', bound='Sezimal')
SezimalInteger = TypeVar('SezimalInteger', bound='SezimalInteger')
SezimalFraction = TypeVar('SezimalFraction', bound='SezimalFraction')


from decimal import Decimal, getcontext

from .validation import validate_clean_sezimal, validate_clean_dozenal, validate_clean_decimal
from .sezimal_decimal_conversion import sezimal_to_decimal
from .decimal_sezimal_conversion import decimal_to_sezimal
from .context import sezimal_context
from ._radix import DOZENAL_DIGITS as _DOZENAL


DOZENAL_DIGITS = '0123456789↊↋'


def sezimal_to_dozenal(number: int | float | Decimal | str | Sezimal | SezimalInteger | SezimalFraction, dozenal_precision: int = None) -> str:
    if type(number) == Decimal:
        number = validate_clean_decimal(str(number))
        exact = False
    elif type(number).__name__ in ('Sezimal', 'SezimalInteger', 'SezimalFraction'):
        #
        # These may hold a decimal value more precise than their digits
        #
        number = sezimal_to_decimal(number)
        exact = False
    else:
        number = validate_clean_sezimal(str(number))
        exact = True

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

    if exact:
        dozenal_integer = _DOZENAL.integer_to_digits(int(integer, 6))
        dozenal_fraction = _sezimal_fraction_to_dozenal(fraction, dozenal_precision)
    else:
        dozenal_integer = _decimal_integer_to_dozenal(integer)
        dozenal_fraction = _decimal_fraction_to_dozenal(fraction, dozenal_precision)

    dozenal = dozenal_integer

    if dozenal_fraction:
        dozenal += '.' + dozenal_fraction

    if negative:
        dozenal = '-' + dozenal

    return dozenal


def _sezimal_fraction_to_dozenal(fraction: str, dozenal_precision: int) -> str:
    if not fraction:
        return ''

    #
    # Every sezimal fraction is finite in dozenal,
    # so there’s no need to go through a rounded decimal
    #
    fraction = fraction[:4_000]
    quotient = int(fraction, 6) * 12 ** dozenal_precision // 6 ** len(fraction)

    return _DOZENAL.integer_to_digits(quotient).zfill(dozenal_precision).rstrip('0') or '0'


def _decimal_integer_to_dozenal(integer: str | int) -> str:
    if not integer:
        return ''

    return _DOZENAL.integer_to_digits(int(integer))


def _decimal_fraction_to_dozenal(fraction: str | Decimal, dozenal_precision: int = None) -> str:
    if not fraction:
        return ''

    if dozenal_precision is None:
        dozenal_precision = 36

    return _DOZENAL.decimal_fraction_to_digits(str(fraction), dozenal_precision)[1]


def dozenal_to_sezimal(number: str, sezimal_precision: int = None) -> str:
    number = validate_clean_dozenal(str(number))

    number = number.replace('↊', 'A').replace('↋', 'B')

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

    decimal_integer = str(int(integer, 12))
    decimal_fraction = _dozenal_fraction_to_decimal(fraction, 36)

    decimal = decimal_integer

    if decimal_fraction:
        decimal += '.' + decimal_fraction

    if negative:
        decimal = '-' + decimal

    sezimal = decimal_to_sezimal(decimal, sezimal_precision)

    return sezimal


def _dozenal_fraction_to_decimal(fraction: str, decimal_precision: int = None) -> str:
    if not fraction:
        return ''

    if decimal_precision is None:
        decimal_precision = getcontext().prec

    #
    # Exact integer division, truncated at the precision
    #
    fraction = fraction[:3_500]
    quotient = int(fraction, 12) * 10 ** decimal_precision // 12 ** len(fraction)

    return str(quotient).zfill(decimal_precision).rstrip('0') or '0'
