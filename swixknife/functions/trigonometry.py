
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


def _hyperbolic_function(function_name: str, number) -> Sezimal:
    """
    The arguments and the results of the hyperbolic functions, and of their
    inverses, are pure numbers, so there are no angle units involved
    """
    if type(number) != Decimal:
        if not isinstance(number, Sezimal):
            number = Sezimal(number)

        number = number.decimal

    precision = sezimal_context.decimal_precision + 4

    if sympy:
        result = getattr(sympy, function_name)(sympy.Rational(str(number)))
        approximation = result.evalf(n=precision)

        #
        # Not real, or infinite
        #
        if not (approximation.is_real and approximation.is_finite):
            raise ValueError(f'The function {function_name} is not defined for {number}')

        #
        # The precision is for the decimal places,
        # so the digits of the integer part have to be added
        #
        integer_digits = max(Decimal(str(approximation)).adjusted() + 1, 0)
        result = str(result.evalf(n=precision + integer_digits))

        return Sezimal(decimal_to_sezimal(result, sezimal_precision=sezimal_context.sezimal_precision))

    number = float(number)

    if function_name in ('csch', 'sech', 'coth'):
        result = 1 / getattr(math, {'csch': 'sinh', 'sech': 'cosh', 'coth': 'tanh'}[function_name])(number)
    elif function_name in ('acsch', 'asech', 'acoth'):
        result = getattr(math, {'acsch': 'asinh', 'asech': 'acosh', 'acoth': 'atanh'}[function_name])(1 / number)
    else:
        result = getattr(math, function_name)(number)

    return _float_to_sezimal(result)


def sinh(
    number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
) -> Sezimal:
    return _hyperbolic_function('sinh', number)


def arcsinh(
    number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
) -> Sezimal:
    return _hyperbolic_function('asinh', number)


asinh = arcsinh


def csch(
    number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
) -> Sezimal:
    return _hyperbolic_function('csch', number)


def arccsch(
    number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
) -> Sezimal:
    return _hyperbolic_function('acsch', number)


acsch = arccsch


def cosh(
    number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
) -> Sezimal:
    return _hyperbolic_function('cosh', number)


def arccosh(
    number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
) -> Sezimal:
    return _hyperbolic_function('acosh', number)


acosh = arccosh


def sech(
    number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
) -> Sezimal:
    return _hyperbolic_function('sech', number)


def arcsech(
    number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
) -> Sezimal:
    return _hyperbolic_function('asech', number)


asech = arcsech


def tanh(
    number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
) -> Sezimal:
    return _hyperbolic_function('tanh', number)


def arctanh(
    number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
) -> Sezimal:
    return _hyperbolic_function('atanh', number)


atanh = arctanh


def coth(
    number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
) -> Sezimal:
    return _hyperbolic_function('coth', number)


def arccoth(
    number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Dozenal | DozenalInteger | DozenalFraction,
) -> Sezimal:
    return _hyperbolic_function('acoth', number)


acoth = arccoth
