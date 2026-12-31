
__all__ = (
    'sin', 'arcsin', 'asin', 'csc', 'arccsc', 'acsc',
    'cos', 'arccos', 'acos', 'sec', 'arcsec', 'asec',
    'tan', 'arctan', 'atan', 'cot', 'arccot', 'acot',
    'sinh', 'arcsinh', 'asinh', 'csch', 'arccsch', 'acsch',
    'cosh', 'arccosh', 'acosh', 'sech', 'arcsech', 'asech',
    'tanh', 'arctanh', 'atanh', 'coth', 'arccoth', 'acoth',
)

from typing import TypeVar

Dozenal = TypeVar('Dozenal', bound='Dozenal')
DozenalInteger = TypeVar('DozenalInteger', bound='DozenalInteger')
DozenalFraction = TypeVar('DozenalFraction', bound='DozenalFraction')
SympyRational = TypeVar('SympyRational', bound='Rational')


try:
    import sympy
except:
    sympy = None
    import math

from decimal import Decimal

from ..base import decimal_to_sezimal
from ..sezimal import Sezimal, SezimalInteger, SezimalFraction
from ..constants import *
from ..base import sezimal_context
from ..units import sezimal_to_sezimal_unit, decimal_to_sezimal_unit, sezimal_to_decimal_unit


def _angle_to_mandala_fraction(angle, unit: str = 'mdl') -> SezimalFraction | SympyRational:
    if not unit:
        unit = 'mdl'

    if unit.endswith('mdl'):
        angle = sezimal_to_sezimal_unit(angle, unit, 'mdl', return_fraction=True)
    else:
        angle = decimal_to_sezimal_unit(angle, unit, 'mdl', return_fraction=True)

    if sympy:
        num = sympy.Integer(str(angle.numerator.decimal))
        den = sympy.Integer(str(angle.denominator.decimal))
        return sympy.Rational(num, den)

    return angle


def _sympy_to_sezimal(result) -> Sezimal:
    res = str(result.evalf(n=sezimal_context.decimal_precision + 4))
    return Sezimal(decimal_to_sezimal(res, sezimal_precision=sezimal_context.sezimal_precision))


def _float_to_sezimal(result: float) -> Sezimal:
    return round(
        Sezimal(Decimal(str(result)), _internal=True),
        sezimal_context.sezimal_precision,
    )


def _inverse_function(function_name: str, ratio, unit: str = 'mdl') -> Sezimal:
    """
    The argument of an inverse function is a pure number, not an angle;
    the unit applies to the resulting angle
    """
    if not unit:
        unit = 'mdl'

    if type(ratio) != Decimal:
        if not isinstance(ratio, Sezimal):
            ratio = Sezimal(ratio)

        ratio = ratio.decimal

    if sympy:
        angle = getattr(sympy, function_name)(sympy.Rational(str(ratio))) / (sympy.pi * 2)

        #
        # Sympy can’t always tell symbolically if the result is a real number
        #
        if not angle.evalf(n=sezimal_context.decimal_precision + 4).is_real:
            raise ValueError(f'The function {function_name} is not defined for {ratio}')

        angle = _sympy_to_sezimal(angle)

    else:
        if function_name in ('acsc', 'asec', 'acot'):
            if ratio == 0 and function_name == 'acot':
                angle = math.pi / 2
            else:
                angle = getattr(math, {'acsc': 'asin', 'asec': 'acos', 'acot': 'atan'}[function_name])(1 / ratio)
        else:
            angle = getattr(math, function_name)(ratio)

        angle = _float_to_sezimal(angle / math.tau)

    if unit == 'mdl':
        return angle

    if unit.endswith('mdl'):
        return sezimal_to_sezimal_unit(angle, 'mdl', unit)

    return sezimal_to_decimal_unit(angle, 'mdl', unit)


def sin(
    angle: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
    unit: str = 'mdl',
) -> Sezimal:
    angle = _angle_to_mandala_fraction(angle, unit)

    if sympy:
        result = _sympy_to_sezimal(sympy.sin(angle * (sympy.pi * 2)))
    else:
        result = _sympy_to_sezimal(math.sin(angle.decimal))

    return result


def arcsin(
    ratio: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
    unit: str = 'mdl',
) -> Sezimal:
    return _inverse_function('asin', ratio, unit)


asin = arcsin


def csc(
    angle: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
    unit: str = 'mdl',
) -> Sezimal:
    angle = _angle_to_mandala_fraction(angle, unit)

    if sympy:
        result = _sympy_to_sezimal(sympy.csc(angle * (sympy.pi * 2)))
    else:
        result = _sympy_to_sezimal(math.csc(angle.decimal))

    return result


def arccsc(
    ratio: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
    unit: str = 'mdl',
) -> Sezimal:
    return _inverse_function('acsc', ratio, unit)


acsc = arccsc


def cos(
    angle: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
    unit: str = 'mdl',
) -> Sezimal:
    angle = _angle_to_mandala_fraction(angle, unit)

    if sympy:
        result = _sympy_to_sezimal(sympy.cos(angle * (sympy.pi * 2)))
    else:
        result = _sympy_to_sezimal(math.cos(angle.decimal))

    return result


def arccos(
    ratio: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
    unit: str = 'mdl',
) -> Sezimal:
    return _inverse_function('acos', ratio, unit)


acos = arccos


def sec(
    angle: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
    unit: str = 'mdl',
) -> Sezimal:
    angle = _angle_to_mandala_fraction(angle, unit)

    if sympy:
        result = _sympy_to_sezimal(sympy.sec(angle * (sympy.pi * 2)))
    else:
        result = _sympy_to_sezimal(math.sec(angle.decimal))

    return result


def arcsec(
    ratio: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
    unit: str = 'mdl',
) -> Sezimal:
    return _inverse_function('asec', ratio, unit)


asec = arcsec


def tan(
    angle: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
    unit: str = 'mdl',
) -> Sezimal:
    angle = _angle_to_mandala_fraction(angle, unit)

    if sympy:
        result = _sympy_to_sezimal(sympy.tan(angle * (sympy.pi * 2)))
    else:
        result = _sympy_to_sezimal(math.tan(angle.decimal))

    return result


def arctan(
    ratio: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
    unit: str = 'mdl',
) -> Sezimal:
    return _inverse_function('atan', ratio, unit)


atan = arctan


def cot(
    angle: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
    unit: str = 'mdl',
) -> Sezimal:
    angle = _angle_to_mandala_fraction(angle, unit)

    if sympy:
        result = _sympy_to_sezimal(sympy.cot(angle * (sympy.pi * 2)))
    else:
        result = _sympy_to_sezimal(math.cot(angle.decimal))

    return result


def arccot(
    ratio: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
    unit: str = 'mdl',
) -> Sezimal:
    return _inverse_function('acot', ratio, unit)


acot = arccot


def sinh(
    angle: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
    unit: str = 'mdl',
) -> Sezimal:
    angle = _angle_to_mandala_fraction(angle, unit)

    if sympy:
        result = _sympy_to_sezimal(sympy.sinh(angle * (sympy.pi * 2)))
    else:
        result = _sympy_to_sezimal(math.sinh(angle.decimal))

    return result


def arcsinh(
    angle: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
    unit: str = 'mdl',
) -> Sezimal:
    angle = _angle_to_mandala_fraction(angle, unit)

    if sympy:
        result = _sympy_to_sezimal(sympy.asinh(angle * (sympy.pi * 2)))
    else:
        result = _sympy_to_sezimal(math.arcsinh(angle.decimal))

    return result


asinh = arcsinh


def csch(
    angle: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
    unit: str = 'mdl',
) -> Sezimal:
    angle = _angle_to_mandala_fraction(angle, unit)

    if sympy:
        result = _sympy_to_sezimal(sympy.csch(angle * (sympy.pi * 2)))
    else:
        result = _sympy_to_sezimal(math.csch(angle.decimal))

    return result


def arccsch(
    angle: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
    unit: str = 'mdl',
) -> Sezimal:
    angle = _angle_to_mandala_fraction(angle, unit)

    if sympy:
        result = _sympy_to_sezimal(sympy.acsch(angle * (sympy.pi * 2)))
    else:
        result = _sympy_to_sezimal(math.arccsch(angle.decimal))

    return result


acsch = arccsch


def cosh(
    angle: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
    unit: str = 'mdl',
) -> Sezimal:
    angle = _angle_to_mandala_fraction(angle, unit)

    if sympy:
        result = _sympy_to_sezimal(sympy.cosh(angle * (sympy.pi * 2)))
    else:
        result = _sympy_to_sezimal(math.cosh(angle.decimal))

    return result


def arccosh(
    angle: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
    unit: str = 'mdl',
) -> Sezimal:
    angle = _angle_to_mandala_fraction(angle, unit)

    if sympy:
        result = _sympy_to_sezimal(sympy.acosh(angle * (sympy.pi * 2)))
    else:
        result = _sympy_to_sezimal(math.arccosh(angle.decimal))

    return result


acosh = arccosh


def sech(
    angle: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
    unit: str = 'mdl',
) -> Sezimal:
    angle = _angle_to_mandala_fraction(angle, unit)

    if sympy:
        result = _sympy_to_sezimal(sympy.sech(angle * (sympy.pi * 2)))
    else:
        result = _sympy_to_sezimal(math.sech(angle.decimal))

    return result


def arcsech(
    angle: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
    unit: str = 'mdl',
) -> Sezimal:
    angle = _angle_to_mandala_fraction(angle, unit)

    if sympy:
        result = _sympy_to_sezimal(sympy.asech(angle * (sympy.pi * 2)))
    else:
        result = _sympy_to_sezimal(math.arcsech(angle.decimal))

    return result


asech = arcsech


def tanh(
    angle: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
    unit: str = 'mdl',
) -> Sezimal:
    angle = _angle_to_mandala_fraction(angle, unit)

    if sympy:
        result = _sympy_to_sezimal(sympy.tanh(angle * (sympy.pi * 2)))
    else:
        result = _sympy_to_sezimal(math.tanh(angle.decimal))

    return result


def arctanh(
    angle: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
    unit: str = 'mdl',
) -> Sezimal:
    angle = _angle_to_mandala_fraction(angle, unit)

    if sympy:
        result = _sympy_to_sezimal(sympy.atanh(angle * (sympy.pi * 2)))
    else:
        result = _sympy_to_sezimal(math.arctanh(angle.decimal))

    return result


atanh = arctanh


def coth(
    angle: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
    unit: str = 'mdl',
) -> Sezimal:
    angle = _angle_to_mandala_fraction(angle, unit)

    if sympy:
        result = _sympy_to_sezimal(sympy.coth(angle * (sympy.pi * 2)))
    else:
        result = _sympy_to_sezimal(math.coth(angle.decimal))

    return result


def arccoth(
    angle: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
    unit: str = 'mdl',
) -> Sezimal:
    angle = _angle_to_mandala_fraction(angle, unit)

    if sympy:
        result = _sympy_to_sezimal(sympy.acoth(angle * (sympy.pi * 2)))
    else:
        result = _sympy_to_sezimal(math.arccoth(angle.decimal))

    return result


acoth = arccoth
