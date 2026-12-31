
__all__ = (
    'Sezimal',
    'SezimalInteger',
    'SezimalFraction',
    'SezimalDecimalUnit',
)


from decimal import Decimal, localcontext, getcontext
from fractions import Fraction as DecimalFraction

from typing import TypeVar
import numbers as _numbers

Self = TypeVar('Self', bound='Sezimal')
IntegerSelf = TypeVar('IntegerSelf', bound='SezimalInteger')
FractionSelf = TypeVar('FractionSelf', bound='SezimalFraction')
DecimalUnitSelf = TypeVar('DecimalUnitSelf', bound='SezimalDecimalUnit')

Dozenal = TypeVar('Dozenal', bound='Dozenal')
DozenalInteger = TypeVar('DozenalInteger', bound='DozenalInteger')
DozenalFraction = TypeVar('DozenalFraction', bound='DozenalFraction')

from .base import validate_clean_sezimal, \
    decimal_to_sezimal, sezimal_to_decimal, \
    sezimal_format, decimal_format, \
    sezimal_to_dozenal, dozenal_format, \
    sezimal_to_niftimal, niftimal_format, \
    dozenal_to_sezimal, \
    sezimal_context
from .base._radix import SEZIMAL as _RADIX, divide_half_even as _divide_half_even


getcontext().prec = sezimal_context.decimal_precision + 1

#
# Operations maps/tables
#
from . import _sezimal_maps, _sezimal_reciprocal_map

_RECIPROCAL_MAP = _sezimal_reciprocal_map.RECIPROCAL_MAP
# _RECIPROCAL_MAP = {}
_FACTORIAL = _sezimal_maps.FACTORIAL
_EXP = {}
_LN = {}


class Sezimal:
    __slots__ = ['_value', '_sign', '_integer', '_fraction', '_precision', '_digits', 'reciprocal']

    def __init__(self, number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction, _internal: bool = False) -> Self:
        original_decimal = None

        #
        # The most common types, already validated
        #
        if type(number) in (Sezimal, SezimalInteger):
            self._sign = number._sign
            self._integer = number._integer
            self._fraction = number._fraction
            self._precision = number._precision
            self._digits = list(number._digits)
            self._value = None
            return

        if type(number) == int:
            cleaned_number = validate_clean_sezimal(number)

        elif type(number) == Decimal:
            original_decimal = number
            cleaned_number = decimal_to_sezimal(str(number))

        elif type(number).__name__ == 'SezimalDecimalUnit':
            original_decimal = number.decimal
            cleaned_number = decimal_to_sezimal(str(number.decimal))

        elif type(number).__name__ == 'SezimalFraction':
            cleaned_number = str(number.sezimal)

        elif type(number).__name__ in ('Dozenal', 'DozenalInteger'):
            cleaned_number = dozenal_to_sezimal(str(number))

        elif type(number).__name__ == 'DozenalFraction':
            cleaned_number = dozenal_to_sezimal(str(number.dozenal))

        elif type(number) == str and ('/' in number or '⁄' in number or '÷' in number):
            cleaned_number = str(SezimalFraction(number).sezimal)

        elif type(number) == str and ';' in number:
            cleaned_number = str(SezimalDecimalUnit(number).sezimal)

        else:
            if _internal:
                cleaned_number = str(number)
            else:
                cleaned_number = validate_clean_sezimal(number)

        if cleaned_number[0] == '-':
            cleaned_number = cleaned_number[1:]
            self._sign = -1
        else:
            self._sign = 1

        if '.' in cleaned_number:
            self._integer = str(int(cleaned_number.split('.')[0]))
            self._fraction = cleaned_number.split('.')[1]
        else:
            self._integer = str(int(cleaned_number))
            self._fraction = ''

        self._precision = len(self._fraction)
        self._digits = list(self._integer + self._fraction)
        self._value = original_decimal

    def __str__(self) -> str:
        if self._sign == -1 and self._integer[0] != '-':
            res = '-' + self._integer
        else:
            res = self._integer

        if self._precision:
            res += '.'
            res += self._fraction

        return res

    def __repr__(self) -> str:
        if not self._fraction:
            return f"Sezimal('{self.formatted_number}') == Decimal('{decimal_format(self.decimal, decimal_places=0)}')"
        else:
            return f"Sezimal('{self.formatted_number}') == Decimal('{decimal_format(self.decimal, decimal_places=sezimal_context.decimal_precision)}')"

    @property
    def formatted_number(self) -> str:
        return sezimal_format(
            str(self),
            sezimal_places=decimal_to_sezimal(self._precision),
            sezimal_digits=sezimal_context.sezimal_digits,
            sezimal_punctuation=sezimal_context.sezimal_punctuation,
        )

    @property
    def decimal(self) -> Decimal:
        if self._value is None:
            if not self._fraction and self._integer != '0':
                self._value = Decimal(_RADIX.digits_to_integer(self._integer) * self._sign)
                return self._value

            dec = sezimal_to_decimal(self._integer + '.' + self._fraction)

            if self._sign < 0 and dec[0] != '-':
                dec = '-' + dec

            self._value = Decimal(dec)

        return self._value

    @property
    def decimal_formatted_number(self) -> str:
        if not self._fraction:
            return decimal_format(str(self._value), decimal_places=0)
        else:
            return decimal_format(str(self._value), decimal_places=sezimal_context.decimal_precision)

    @property
    def dozenal(self) -> str:
        if not self._fraction:
            return dozenal_format(self, dozenal_places=0, group_separator='')
        else:
            return dozenal_format(self, group_separator='')

    @property
    def dozenal_formatted_number(self) -> str:
        if not self._fraction:
            return dozenal_format(self, dozenal_places=0)
        else:
            return dozenal_format(self)

    @property
    def niftimal(self) -> str:
        if not self._fraction:
            return niftimal_format(self, niftimal_places=0, group_separator='')
        else:
            niftimal_places = len(self._fraction) // 2

            if len(self._fraction) % 2 > 0:
                niftimal_places += 1

            return niftimal_format(
                self,
                niftimal_places=Decimal(niftimal_places),
                group_separator='',
                fraction_group_separator='',
            )

    @property
    def niftimal_formatted_number(self) -> str:
        if not self._fraction:
            return niftimal_format(self, niftimal_places=0)
        else:
            niftimal_places = len(self._fraction) // 2

            if len(self._fraction) % 2 > 0:
                niftimal_places += 1

            return niftimal_format(self, niftimal_places=Decimal(niftimal_places))

    @property
    def niftimal_alpha(self) -> str:
        if not self._fraction:
            return niftimal_format(self, niftimal_places=0, group_separator='', regularized_digits=False)
        else:
            niftimal_places = len(self._fraction) // 2

            if len(self._fraction) % 2 > 0:
                niftimal_places += 1

            return niftimal_format(
                self,
                niftimal_places=Decimal(niftimal_places),
                group_separator='',
                fraction_group_separator='',
                regularized_digits=False,
            )

    @property
    def niftimal_alpha_formatted_number(self) -> str:
        if not self._fraction:
            return niftimal_format(self, niftimal_places=0, regularized_digits=False)
        else:
            niftimal_places = len(self._fraction) // 2

            if len(self._fraction) % 2 > 0:
                niftimal_places += 1

            return niftimal_format(self, niftimal_places=Decimal(niftimal_places), regularized_digits=False)

    def __int__(self) -> int:
        return _RADIX.digits_to_integer(self._integer) * self._sign

    def __trunc__(self) -> IntegerSelf:
        return SezimalInteger(self._integer) * self._sign

    def __float__(self) -> float:
        return float(sezimal_to_decimal(str(self)))

    def __decimal__(self) -> Decimal:
        return self._value

    def __compare__(self, other_number: Self) -> IntegerSelf:
        if isinstance(other_number, Decimal):
            other_number = Sezimal(other_number)

        if type(other_number) not in (Sezimal, SezimalInteger, SezimalFraction):
            try:
                other_number = Sezimal(other_number)
            except:
                other_number = Sezimal(Decimal(other_number or 0))

        #
        # If the sign of both numbers are not equal,
        # they can be compared only by their sign, unless
        # it is 0 and -0
        #
        if self._sign != other_number._sign:
            if self.__is_zero() and other_number.__is_zero():
                return 0

            return self._sign

        #
        # The signs are the same, let’s check the numbers;
        # integers have no leading zeroes, so the longer one is the greater one,
        # and digits with the same length have the same order as the numbers
        #
        this = (len(self._integer), self._integer, self._fraction.rstrip('0'))
        other = (len(other_number._integer), other_number._integer, other_number._fraction.rstrip('0'))

        if this == other:
            return 0

        return self._sign if this > other else -self._sign

    def __eq__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> bool:
        return self.__compare__(other_number) == 0

    def __ne__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> bool:
        return not self.__eq__(other_number)

    def __lt__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> bool:
        return self.__compare__(other_number) < 0

    def __ge__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> bool:
        return not self.__lt__(other_number)

    def __gt__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> bool:
        return self.__compare__(other_number) > 0

    def __le__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> bool:
        return not self.__gt__(other_number)

    def __hash__(self):
        return self.decimal.__hash__()

    def __bool__(self) -> bool:
        return not self == 0

    def __pos__(self) -> Self:
        return Sezimal(self)

    def __neg__(self) -> Self:
        return Sezimal(self * -1)

    def __abs__(self) -> Self:
        if self._sign == 1:
            return Sezimal(self)

        return Sezimal(self * -1)

    def __is_zero(self) -> bool:
        return self._integer == '0' and not self._fraction.strip('0')

    def __scaled(self) -> int:
        #
        # The absolute value as an integer, without the sezimal point:
        # value = scaled / 6 ** precision
        #
        return _RADIX.digits_to_integer(self._integer + self._fraction)

    @staticmethod
    def __from_parts(sign: int, integer: str, fraction: str) -> Self:
        res = object.__new__(Sezimal)
        res._sign = sign
        res._integer = integer
        res._fraction = fraction
        res._precision = len(fraction)
        res._digits = list(integer + fraction)
        res._value = None
        return res

    @staticmethod
    def __from_scaled(scaled: int, precision: int) -> Self:
        integer, fraction = _RADIX.split_scaled(abs(scaled), precision)

        return Sezimal.__from_parts(-1 if scaled < 0 else 1, integer, fraction)

    @staticmethod
    def _from_scaled(scaled: int, precision: int = 0) -> Self:
        #
        # For internal use; value = scaled / 6 ** precision, being both
        # Python’s integers, with their actual value
        #
        return Sezimal.__from_scaled(scaled, precision)

    def __addition(self, other_number: Self, other_sign: int) -> Self:
        #
        # Adds two values, being other_sign the sign to be considered
        # for the other number, so that it also deals with the subtraction
        #
        if other_number.__is_zero():
            sign = 1 if self.__is_zero() else self._sign
            return self.__from_parts(sign, self._integer, self._fraction)

        scaled = self.__scaled() * self._sign
        other_scaled = other_number.__scaled() * other_sign
        precision = self._precision

        #
        # Normalizes the fractional part between the two values
        #
        if precision > other_number._precision:
            other_scaled *= 6 ** (precision - other_number._precision)

        elif precision < other_number._precision:
            scaled *= 6 ** (other_number._precision - precision)
            precision = other_number._precision

        return self.__from_scaled(scaled + other_scaled, precision)

    def __add__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> Self:
        if type(other_number).__name__ in ('SezimalDecimalUnit', 'DozenalDecimalUnit'):
            return other_number.__radd__(self)

        if type(other_number) not in (Sezimal, SezimalInteger):
            other_number = Sezimal(other_number)

        return self.__addition(other_number, other_number._sign)

    def __radd__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> Self:
        if type(other_number).__name__ in ('SezimalDecimalUnit', 'DozenalDecimalUnit'):
            return other_number.__add__(self)

        if type(other_number) != Sezimal:
            other_number = Sezimal(other_number)

        return other_number.__add__(self)

    def __sub__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> Self:
        if type(other_number).__name__ in ('SezimalDecimalUnit', 'DozenalDecimalUnit'):
            return other_number.__rsub__(self)

        if type(other_number) not in (Sezimal, SezimalInteger):
            other_number = Sezimal(other_number)

        return self.__addition(other_number, -other_number._sign)

    def __rsub__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> Self:
        if type(other_number).__name__ in ('SezimalDecimalUnit', 'DozenalDecimalUnit'):
            return other_number.__sub__(self)

        if type(other_number) != Sezimal:
            other_number = Sezimal(other_number)

        return other_number.__sub__(self)


    def __round__(self, precision: IntegerSelf = sezimal_context.sezimal_precision) -> Self:
        precision = SezimalInteger(precision)

        return self.__rounded(int(precision))

    def __rounded(self, precision: int) -> Self:
        #
        # Rounds half to even
        #
        if self._precision <= precision:
            return self

        scaled = _divide_half_even(self.__scaled(), 6 ** (self._precision - precision))

        if precision < 0:
            scaled *= 6 ** -precision
            precision = 0

        if self._sign == -1:
            if not scaled:
                return Sezimal(0, _internal=True)

            scaled = -scaled

        return self.__from_scaled(scaled, precision)

    def trunc(self, precision: IntegerSelf = sezimal_context.sezimal_precision) -> Self:
        if precision is None:
            precision = 0

        precision = SezimalInteger(precision)

        if self._precision <= int(precision):
            return self

        to_round = self._integer + '.' + self._fraction[:int(precision)]

        if self._sign == -1:
            to_round = '-' + to_round

        return Sezimal(to_round, _internal=True)

    def is_integer(self) -> bool:
        return self == self.trunc(0)

    def _mult_div_finalizing(self, tolerance: int = None) -> Self:
        precision = sezimal_context.sezimal_precision_decimal
        res = self.__rounded(precision)

        if res._precision != precision or tolerance == 0:
            return res

        scaled = res.__scaled()

        #
        # Results of functions calculated in decimal
        # have the precision of the decimal context
        #
        if tolerance is None:
            tolerance = 6 + scaled // 10 ** (sezimal_context.decimal_precision - 1)

        settled = _RADIX.settle(scaled, precision, tolerance)

        if settled == scaled:
            return res

        return self.__from_scaled(settled * res._sign, precision)

    def __uncertainty(self) -> int:
        #
        # Only numbers using exactly the whole precision may have been rounded before;
        # considers that their last place is unknown
        #
        if self._precision == sezimal_context.sezimal_precision_decimal:
            return 6

        return 0

    def __multiplication_tolerance(self, other_number: Self) -> int:
        tolerance = 0

        for number, uncertainty in (
            (self, other_number.__uncertainty()),
            (other_number, self.__uncertainty()),
        ):
            if uncertainty:
                tolerance += (_RADIX.digits_to_integer(number._integer) + 1) * uncertainty

        return tolerance

    def __division_tolerance(self, other_number: Self, quotient: Self) -> int:
        #
        # In units of the last place:
        # (dividend’s uncertainty + quotient × divisor’s uncertainty) / divisor
        #
        uncertainty = self.__uncertainty()

        if other_number.__uncertainty():
            uncertainty += (_RADIX.digits_to_integer(quotient._integer) + 1) * 6

        if not uncertainty:
            return 0

        return uncertainty * 6 ** other_number._precision // other_number.__scaled() + 1

    def __multiplication(self, other_number: Self) -> Self:
        if self.__is_zero() or other_number.__is_zero():
            return self.__from_parts(1, '0', '')

        if other_number._integer == '1' and not other_number._fraction.strip('0'):
            return self.__from_parts(self._sign * other_number._sign, self._integer, self._fraction)

        scaled = self.__scaled() * other_number.__scaled()
        scaled *= self._sign * other_number._sign

        return self.__from_scaled(scaled, self._precision + other_number._precision)

    def __mul__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> Self:
        if type(other_number).__name__ in ('SezimalDecimalUnit', 'DozenalDecimalUnit'):
            return other_number.__rmul__(self)

        if type(other_number) != Sezimal:
            other_number = Sezimal(other_number)

        tolerance = self.__multiplication_tolerance(other_number)

        return self.__multiplication(other_number)._mult_div_finalizing(tolerance)

    def __rmul__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> Self:
        if type(other_number).__name__ in ('SezimalDecimalUnit', 'DozenalDecimalUnit'):
            return other_number.__mul__(self)

        if type(other_number) != Sezimal:
            other_number = Sezimal(other_number)

        return other_number.__mul__(self)


    def new_division(self, dividend: Self, divisor: Self) -> tuple[Self]:
        if dividend < divisor:
            return Sezimal(0, _internal=True), dividend

        quotient = Sezimal('0', _internal=True)
        remainder = Sezimal(dividend._digits[0], _internal=True)

        for i in range(1, len(dividend._digits)):
            remainder *= 10
            remainder += Sezimal(dividend._digits[i], _internal=True)

            factor = Sezimal(0, _internal=True)

            while (divisor * (factor + 1)) < remainder:
                factor += 1

            quotient *= 10
            quotient += factor
            remainder -= divisor * factor

        return quotient, remainder

        # # Convert quotient and remainder to strings
        # remainder_str = ''
        # while remainder:
        #     remainder_str += str(remainder % base)
        #     remainder //= base
        #
        # # Return quotient and remainder as strings
        # return quotient_str, int(remainder_str[::-1])

    def __division(self, other_number: Self) -> Self:
        if self.__is_zero():
            return self.__from_parts(1, '0', '')

        scale = 6 ** other_number._precision
        divisor = other_number.__scaled()
        precision = sezimal_context.sezimal_precision_decimal

        #
        # When the reciprocal is exact, there’s no need
        # to go up to the maximum precision
        #
        places = _RADIX.reciprocal_places(scale, divisor)

        if places is not None:
            precision = min(precision, self._precision + places)

        #
        # An exact integer division, rounded only once, in base 6
        #
        numerator = self.__scaled() * scale * 6 ** precision
        denominator = divisor * 6 ** self._precision
        scaled = _divide_half_even(numerator, denominator)

        if self._sign != other_number._sign:
            if not scaled:
                return self.__from_parts(1, '0', '')

            scaled = -scaled

        return self.__from_scaled(scaled, precision)

    def __truediv__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> Self:
        #
        # Some units have their own precalculated reciprocal
        #
        if hasattr(other_number, 'reciprocal'):
            return self * other_number.reciprocal

        if type(other_number).__name__ in ('SezimalDecimalUnit', 'DozenalDecimalUnit'):
            return other_number.__rtruediv__(self)

        if type(other_number) != Sezimal:
            other_number = Sezimal(other_number)

        if other_number.__is_zero():
            raise ZeroDivisionError('Division by zero')

        if sezimal_context.fractions_use_decimal:
            return self * self.__decimal_reciprocal(other_number)

        #
        # Keeps the fraction whenever the reciprocal is exact
        #
        if type(self) == SezimalFraction:
            if self.__is_zero():
                return self * other_number

            scale = 6 ** other_number._precision
            divisor = other_number.__scaled()
            places = _RADIX.reciprocal_places(scale, divisor)

            if places is not None:
                reciprocal = other_number._sign * scale * 6 ** places // divisor
                return self * self.__from_scaled(reciprocal, places)

        quotient = self.__division(other_number)
        tolerance = self.__division_tolerance(other_number, quotient)

        return quotient._mult_div_finalizing(tolerance)

    @sezimal_context.preserved()
    def __decimal_reciprocal(self, other_number: Self) -> Self:
        if other_number == 1 or other_number == -1:
            return other_number

        using_ultra_precision = sezimal_context.using_ultra_precision
        precision = sezimal_context.precision

        if not using_ultra_precision:
            sezimal_context.use_ultra_precision()

        res = round(Sezimal(Decimal(1) / other_number.decimal), precision)

        if not using_ultra_precision:
            sezimal_context.back_to_regular_precision()

        return res

    def __rtruediv__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> Self:
        if type(other_number).__name__ in ('SezimalDecimalUnit', 'DozenalDecimalUnit'):
            return other_number.__truediv__(self)

        if type(other_number) != Sezimal:
            other_number = Sezimal(other_number)

        return other_number.__truediv__(self)

    def __divmod__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> tuple[Self]:
        if type(other_number) != Sezimal:
            other_number = Sezimal(other_number)

        #
        # Uses only the integer part of both numbers;
        # the quotient is truncated, and the remainder has the sign of the dividend
        #
        divisor = _RADIX.digits_to_integer(other_number._integer)

        if divisor == 0:
            raise ZeroDivisionError('Division by zero')

        quotient, remainder = divmod(_RADIX.digits_to_integer(self._integer), divisor)

        quotient *= self._sign * other_number._sign
        remainder *= self._sign

        return self.__from_scaled(quotient, 0), self.__from_scaled(remainder, 0)

    def __floordiv__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> Self:
        if type(other_number).__name__ in ('SezimalDecimalUnit', 'DozenalDecimalUnit'):
            return other_number.__rfloordiv__(self)

        quotient, remainder = self.__divmod__(other_number)
        return quotient

    def __rfloordiv__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> Self:
        if type(other_number).__name__ in ('SezimalDecimalUnit', 'DozenalDecimalUnit'):
            return other_number.__floordiv__(self)

        if type(other_number) != Sezimal:
            other_number = Sezimal(other_number)

        return other_number.__floordiv__(self)

    def __mod__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> Self:
        quotient, remainder = self.__divmod__(other_number)
        return remainder

    def __rmod__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> Self:
        if type(other_number) != Sezimal:
            other_number = Sezimal(other_number)

        return other_number.__mod__(self)

    def factorial(self) -> IntegerSelf:
        if self == 0 or self == 1:
            return SezimalInteger(1)

        if self == 2:
            return SezimalInteger(2)

        integer = SezimalInteger(self._integer)

        if integer in _FACTORIAL:
            return _FACTORIAL[integer]

        if str(integer) in _FACTORIAL:
            _FACTORIAL[integer] = SezimalInteger(_FACTORIAL[str(integer)])
            del _FACTORIAL[str(integer)]
            return _FACTORIAL[integer]

        next_integer = integer - 1

        _FACTORIAL[integer] = SezimalInteger(integer * next_integer.factorial())

        return _FACTORIAL[integer]

    @sezimal_context.preserved()
    def calculus_exp(self) -> Self:
        sezimal_context.sezimal_precision_decimal += 4

        result = Sezimal(1, _internal=True)

        for i in range(1, sezimal_context.sezimal_precision_decimal + 1):
            i = SezimalInteger(Decimal(i))
            result += (self ** i) / i.factorial()

        sezimal_context.sezimal_precision_decimal -= 4

        return result._mult_div_finalizing()

    @sezimal_context.preserved()
    def exp(self) -> Self:
        with localcontext() as context:
            context.prec = sezimal_context.decimal_precision + 3
            sezimal_context.sezimal_precision_decimal += 4
            result = self.decimal.exp()
            result = Sezimal(result)
            sezimal_context.sezimal_precision_decimal -= 4

        return result._mult_div_finalizing()

    # def calculus_ln(self) -> Self:
    #     result = Sezimal(0)
    #
    #     if str(self) in LOGARITHM_TABLE:
    #         return Sezimal(LOGARITHM_TABLE[str(self)])._mult_div_finalizing()
    #
    #     term = (self - 1) * (Sezimal(1) / self)
    #
    #     i = Sezimal(1)
    #
    #     while i <= 200:
    #         result += (term ** i) * (Sezimal(1) / i)
    #         i += 1
    #
    #     return result

    @sezimal_context.preserved()
    def ln(self) -> Self:
        with localcontext() as context:
            context.prec = sezimal_context.decimal_precision + 3
            sezimal_context.sezimal_precision_decimal += 4
            result = self.decimal.ln()
            result = Sezimal(result)
            sezimal_context.sezimal_precision_decimal -= 4

        return result._mult_div_finalizing()

    def __calculus_power(self, other_number: Self) -> Self:
        if other_number == 0:
            return Sezimal(1, _internal=True)

        if self == 0:
            return Sezimal(0, _internal=True)

        if other_number < 0:
            return Sezimal(1, _internal=True) / self.__power(other_number * -1)

        if other_number.is_integer():
            result = self

            while other_number > 1:
                result *= self
                other_number -= 1

        else:
            result = self.ln() * other_number
            result = result.exp()

        return result

    def __power(self, other_number: Self) -> Self:
        if other_number == 0:
            return SezimalInteger(1, _internal=True)

        #
        # When the exponent is an integer,
        # avoid loosing precision in the decimal conversion,
        #
        if other_number.is_integer():
            negative = other_number < 0
            exponent = abs(int(other_number.decimal))

            #
            # Exponentiation by squaring
            #
            result = None
            square = self

            while exponent:
                if exponent % 2:
                    result = square if result is None else result * square

                exponent //= 2

                if exponent:
                    square *= square

            if negative:
                return 1 / result

            return result

        result = self.decimal ** other_number.decimal
        result = Sezimal(result)
        return result._mult_div_finalizing()

    def __pow__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> Self:
        if type(other_number) != Sezimal:
            other_number = Sezimal(other_number)

        return self.__power(other_number)

    def __rpow__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> Self:
        if type(other_number) != Sezimal:
            other_number = Sezimal(other_number)

        return other_number.__pow__(self)

    @sezimal_context.preserved()
    def log(self) -> Self:
        with localcontext() as context:
            context.prec = sezimal_context.decimal_precision + 3
            sezimal_context.sezimal_precision_decimal += 4
            result = self.decimal.ln() / Decimal(6).ln()
            result = Sezimal(result)
            sezimal_context.sezimal_precision_decimal -= 4

        return result._mult_div_finalizing()

    @sezimal_context.preserved()
    def log2(self) -> Self:
        with localcontext() as context:
            context.prec = sezimal_context.decimal_precision + 3
            sezimal_context.sezimal_precision_decimal += 4
            result = self.decimal.ln() / Decimal(2).ln()
            result = Sezimal(result)
            sezimal_context.sezimal_precision_decimal -= 4

        return result._mult_div_finalizing()

    @sezimal_context.preserved()
    def log14(self) -> Self:
        with localcontext() as context:
            context.prec = sezimal_context.decimal_precision + 3
            sezimal_context.sezimal_precision_decimal += 4
            result = self.decimal.ln() / Decimal(10).ln()
            result = Sezimal(result)
            sezimal_context.sezimal_precision_decimal -= 4

        return result._mult_div_finalizing()

    def sqrt(self) -> Self:
        if type(self) == SezimalFraction:
            num = self.numerator.sqrt()
            den = self.denominator.sqrt()

            if num == SezimalInteger(num) \
                and den == SezimalInteger(den):
                return SezimalFraction(num, den).simplify()

        if self._sign == -1 and not self.__is_zero():
            return self ** Sezimal('0.3')

        root, places = _RADIX.square_root(
            self.__scaled(), self._precision, sezimal_context.sezimal_precision_decimal
        )

        return self.__from_scaled(root, places)

    def cbrt(self) -> Self:
        if type(self) == SezimalFraction:
            num = self.numerator ** Sezimal('0.2')
            den = self.denominator ** Sezimal('0.2')

            if num == SezimalInteger(num) \
                and den == SezimalInteger(den):
                return SezimalFraction(num, den).simplify()

        return self ** Sezimal('0.2')

    def _find_gcd(self, numerator: Self, denominator: Self) -> Self:
        if denominator == 0:
            return numerator

        return self._find_gcd(denominator, numerator % denominator)

    def as_integer_ratio(self) -> tuple[IntegerSelf, IntegerSelf]:
        if self.is_integer():
            return SezimalInteger(self), SezimalInteger(1)

        numerator = SezimalInteger(self._integer + self._fraction, _internal=True)

        if self._sign == -1:
            numerator = SezimalInteger(numerator * -1)

        denominator = SezimalInteger(f'1e+{SezimalInteger(Decimal(self._precision))}')

        # gcd = self._find_gcd(numerator, denominator)
        # numerator //= gcd
        # denominator //= gcd

        return numerator, denominator

    def _isnan(self):
        return False

    def _isinfinity(self):
        return False

    def quantize(self, value, *args, **kwargs):
        try:
            precision = Sezimal(value.log10()) * -1
            res = round(self, precision)
        except:
            res = self

        return res


class SezimalInteger(Sezimal):
    __slots__ = ['_value', '_sign', '_integer', '_fraction', '_precision', '_digits']

    def __init__(
            self,
            number: str | int | float | Decimal | Self | IntegerSelf | Dozenal | DozenalInteger,
            _internal: bool = False
        ) -> Self:
        super().__init__(number, _internal=_internal)

        original_decimal = None

        if type(number) == Decimal:
            original_decimal = Decimal(int(number))

        self._fraction = ''
        self._precision = 0
        self._digits = list(self._integer)
        self._value = original_decimal

    @staticmethod
    def _from_int(number: int) -> IntegerSelf:
        #
        # For internal use; the number has its actual value,
        # it isn’t read as sezimal digits
        #
        res = object.__new__(SezimalInteger)
        res._sign = -1 if number < 0 else 1
        res._integer = _RADIX.integer_to_digits(abs(number))
        res._fraction = ''
        res._precision = 0
        res._digits = list(res._integer)
        res._value = None
        return res

    def __repr__(self) -> str:
        return super().__repr__().replace('Sezimal', 'SezimalInteger')

    def __index__(self):
        return _RADIX.digits_to_integer(self._integer) * self._sign


class SezimalFraction(Sezimal):
    __slots__ = ['_value', '_sign', '_integer', '_fraction', '_precision', '_digits', '_numerator', '_denominator', '_sezimal', '_precalculated_value', '_precalculated_reciprocal']

    def __init__(self, numerator: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction, denominator: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction = None, _precalculated_value: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction = None, _precalculated_reciprocal: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction = None) -> Self:
        if type(numerator) == str:
            if '/' in numerator:
                numerator, denominator = numerator.split('/')
            elif '⁄' in numerator:
                numerator, denominator = numerator.split('⁄')
            elif '÷' in numerator:
                numerator, denominator = numerator.split('÷')

        elif type(numerator) == Decimal:
            if denominator is None:
                n, d = numerator.as_integer_ratio()
                numerator = decimal_to_sezimal(str(n))
                denominator = decimal_to_sezimal(str(d))

            else:
                numerator = decimal_to_sezimal(str(numerator))

        cleaned_numerator = validate_clean_sezimal(numerator)

        if denominator is None:
            numerator = Sezimal(cleaned_numerator)
            _precalculated_value = numerator
            numerator, denominator = numerator.as_integer_ratio()
            cleaned_numerator = str(numerator)
            cleaned_denominator = str(denominator)

        elif type(denominator) == Decimal:
            denominator = decimal_to_sezimal(str(denominator))
            cleaned_denominator = validate_clean_sezimal(denominator)

        else:
            cleaned_denominator = validate_clean_sezimal(denominator)

        old_precision = sezimal_context.sezimal_precision

        if sezimal_context.fractions_precision:
            sezimal_context.sezimal_precision = sezimal_context.fractions_precision

        # self._numerator, self._denominator = \
        #     self.__simplify(
        #         Sezimal(cleaned_numerator),
        #         Sezimal(cleaned_denominator),
        #     )
        self._numerator, self._denominator = \
            Sezimal(cleaned_numerator), \
            Sezimal(cleaned_denominator)

        if _precalculated_value is not None:
            self._sezimal = Sezimal(_precalculated_value)
        elif sezimal_context.fractions_use_decimal:
            self._sezimal = Sezimal(self._numerator.decimal / self._denominator.decimal)
        else:
            self._sezimal = self._numerator / self._denominator

        if old_precision != sezimal_context.sezimal_precision:
            self._sezimal = round(self._sezimal, old_precision)
            sezimal_context.sezimal_precision = old_precision

        self._precalculated_value = _precalculated_value
        self._precalculated_reciprocal = _precalculated_reciprocal

        super().__init__(self._sezimal)

    @property
    def numerator(self):
        return self._numerator

    @property
    def denominator(self):
        return self._denominator

    @property
    def sezimal(self) -> Sezimal:
        return self._sezimal

    @property
    def decimal(self) -> Decimal:
        return self._numerator.decimal / self._denominator.decimal

    @property
    def reciprocal(self) -> FractionSelf:
        return SezimalFraction(self._denominator, self._numerator, self._precalculated_reciprocal, self._precalculated_value)

    @reciprocal.setter
    def reciprocal(self, value):
        pass

    def __str__(self) -> str:
        res = ''

        if self._numerator and self._numerator._sign != self._denominator._sign:
            res = '-'

        res += str(self._numerator).lstrip('-')
        res += ' / '
        res += str(self._denominator).lstrip('-')

        return res

    @property
    def formatted_number(self):
        return f'{self._numerator.formatted_number} / {self._denominator.formatted_number}'

    @property
    def decimal_formatted_number(self):
        return f'{self._numerator.decimal_formatted_number} / {self._denominator.decimal_formatted_number}'

    def __repr__(self) -> str:
        return f"SezimalFraction('{self.formatted_number}') == {self._sezimal.__repr__()}"

    def as_integer_ratio(self) -> tuple[IntegerSelf, IntegerSelf]:
        return self._numerator, self._denominator

    def as_decimal_integer_ratio(self) -> tuple[Decimal, Decimal]:
        return int(self._numerator.decimal), int(self._denominator.decimal)

    def as_decimal_ratio(self) -> tuple[Decimal, Decimal]:
        return self._numerator.decimal, self._denominator.decimal

    def __mul__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> FractionSelf | Self:
        if type(other_number) == SezimalFraction:
            numerator = self.numerator * other_number.numerator
            denominator = self.denominator * other_number.denominator
            numerator, denominator = self.__simplify(numerator, denominator)
            return SezimalFraction(numerator, denominator)

        if type(other_number) != Sezimal:
            other_number = Sezimal(other_number)

        numerator = self.numerator * other_number

        if numerator._fraction == '':
            numerator = self.numerator * other_number
            denominator = self.denominator
            numerator, denominator = self.__simplify(numerator, denominator)
            return SezimalFraction(numerator, denominator)

        return super().__mul__(other_number)

    def __rmul__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> FractionSelf | Self:
        if type(other_number) == SezimalFraction:
            numerator = self.numerator * other_number.numerator
            denominator = self.denominator * other_number.denominator
            numerator, denominator = self.__simplify(numerator, denominator)
            return SezimalFraction(numerator, denominator)

        if type(other_number) != Sezimal:
            other_number = Sezimal(other_number)

        numerator = self.numerator * other_number

        if numerator._fraction == '':
            denominator = self.denominator
            numerator, denominator = self.__simplify(numerator, denominator)
            return SezimalFraction(numerator, denominator)

        return super().__rmul__(other_number)

    def __truediv__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> FractionSelf | Self:
        if type(other_number) == SezimalFraction:
            numerator = self.numerator * other_number.denominator
            denominator = self.denominator * other_number.numerator
            numerator, denominator = self.__simplify(numerator, denominator)
            return SezimalFraction(numerator, denominator)

        if type(other_number) != Sezimal:
            other_number = Sezimal(other_number)

        if other_number._fraction == '':
            numerator = self.numerator
            denominator = self.denominator * other_number
            numerator, denominator = self.__simplify(numerator, denominator)
            return SezimalFraction(numerator, denominator)

        return super().__truediv__(other_number)

    def __rtruediv__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> FractionSelf | Self:
        if type(other_number) == SezimalFraction:
            numerator = self.numerator * other_number.denominator
            denominator = self.denominator * other_number.numerator
            numerator, denominator = self.__simplify(numerator, denominator)
            return SezimalFraction(numerator, denominator)

        if type(other_number) != Sezimal:
            other_number = Sezimal(other_number)

        if other_number._fraction == '':
            numerator = self.numerator
            denominator = self.denominator * other_number
            numerator, denominator = self.__simplify(numerator, denominator)
            return SezimalFraction(denominator, numerator)

        return super().__rtruediv__(other_number)

    def __pow__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> FractionSelf | Self:
        if type(other_number) != Sezimal:
            other_number = Sezimal(other_number)

        if other_number._fraction == '':
            numerator = self.numerator ** other_number
            denominator = self.denominator ** other_number
            numerator, denominator = self.__simplify(numerator, denominator)
            return SezimalFraction(numerator, denominator)

        return super().__pow__(other_number)

    def __add__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> FractionSelf | Self:
        if type(other_number) == SezimalFraction:
            if self.denominator == other_number.denominator:
                numerator = self.numerator + other_number.numerator
                numerator, denominator = self.__simplify(numerator, self.denominator)
                return SezimalFraction(numerator, denominator)

            numerator = self.numerator * other_number.denominator
            numerator += other_number.numerator * self.denominator
            denominator = self.denominator * other_number.denominator
            numerator, denominator = self.__simplify(numerator, denominator)
            return SezimalFraction(numerator, denominator)

        if type(other_number) != Sezimal:
            other_number = Sezimal(other_number)

        if other_number._fraction == '':
            numerator = self.numerator
            numerator += other_number * self.denominator
            numerator, denominator = self.__simplify(numerator, self.denominator)
            return SezimalFraction(numerator, denominator)

        return super().__add__(other_number)

    def __radd__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> FractionSelf | Self:
        if type(other_number) == SezimalFraction:
            if self.denominator == other_number.denominator:
                numerator = self.numerator + other_number.numerator
                numerator, denominator = self.__simplify(numerator, self.denominator)
                return SezimalFraction(numerator, denominator)

            numerator = self.numerator * other_number.denominator
            numerator += other_number.numerator * self.denominator
            denominator = self.denominator * other_number.denominator
            numerator, denominator = self.__simplify(numerator, denominator)
            return SezimalFraction(numerator, denominator)

        if type(other_number) != Sezimal:
            other_number = Sezimal(other_number)

        if other_number._fraction == '':
            numerator = self.numerator
            numerator += other_number * self.denominator
            numerator, denominator = self.__simplify(numerator, self.denominator)
            return SezimalFraction(numerator, denominator)

        return super().__radd__(other_number)

    def __sub__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> FractionSelf | Self:
        if type(other_number) == SezimalFraction:
            if self.denominator == other_number.denominator:
                numerator = self.numerator - other_number.numerator
                numerator, denominator = self.__simplify(numerator, self.denominator)
                return SezimalFraction(numerator, denominator)

            numerator = self.numerator * other_number.denominator
            numerator -= other_number.numerator * self.denominator
            denominator = self.denominator * other_number.denominator
            numerator, denominator = self.__simplify(numerator, denominator)
            return SezimalFraction(numerator, denominator)

        if type(other_number) != Sezimal:
            other_number = Sezimal(other_number)

        if other_number._fraction == '':
            numerator = self.numerator
            numerator -= other_number * self.denominator
            numerator, denominator = self.__simplify(numerator, self.denominator)
            return SezimalFraction(numerator, denominator)

        return super().__sub__(other_number)

    def __rsub__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> FractionSelf | Self:
        if type(other_number) == SezimalFraction:
            if self.denominator == other_number.denominator:
                numerator = other_number.numerator - self.numerator
                numerator, denominator = self.__simplify(numerator, self.denominator)
                return SezimalFraction(numerator, denominator)

            numerator = other_number.numerator * self.denominator
            numerator -= self.numerator * other_number.denominator
            denominator = self.denominator * other_number.denominator
            numerator, denominator = self.__simplify(numerator, denominator)
            return SezimalFraction(numerator, denominator)

        if type(other_number) != Sezimal:
            other_number = Sezimal(other_number)

        if other_number._fraction == '':
            numerator = other_number * self.denominator
            numerator -= self.numerator
            numerator, denominator = self.__simplify(numerator, self.denominator)
            return SezimalFraction(numerator, denominator)

        return super().__rsub__(other_number)

    @property
    def decimal_fraction(self):
        return DecimalFraction(*self.as_decimal_integer_ratio())

    def simplify(self, precision=None) -> FractionSelf:
        num, den = self.__simplify(self.numerator, self.denominator, force=True, precision=precision)

        if num == self.numerator and den == self.denominator:
            return self

        return SezimalFraction(num, den)

    def __simplify(self, num, den, force: bool = False, precision = None):
        if (not sezimal_context.fractions_simplify) and (not force):
            return num, den

        using_ultra_precision = sezimal_context.using_ultra_precision
        precision = sezimal_context.precision

        if not using_ultra_precision:
            sezimal_context.use_ultra_precision()

        with localcontext() as context:
            context.prec = sezimal_context.decimal_precision

            while True:
                x = num.decimal
                y = den.decimal

                while y:
                    try:
                        x, y = y, x % y
                    except:
                        break

                x = abs(x)

                if x == 1 or x == 0:
                    break

                num = SezimalInteger(num.decimal / x)
                den = SezimalInteger(den.decimal / x)

        if not using_ultra_precision:
            sezimal_context.back_to_regular_precision()

        return num, den

        # if precision:
        #     precision = int(SezimalInteger(precision).decimal)
        # else:
        #     precision = getcontext().prec + 10
        #
        # with localcontext() as context:
        #     if precision < 16:
        #         context.prec = 16
        #     else:
        #         context.prec = precision
        #
        #     num = num.decimal
        #     den = den.decimal
        #
        #     for factor in _sezimal_maps._PRIMES:
        #         factor = Decimal(factor)
        #
        #         if factor > min(abs(num), abs(den)):
        #             break
        #
        #         while True:
        #             num_test = num / factor
        #
        #             if num_test != int(num_test):
        #                 break
        #
        #             den_test = den / factor
        #
        #             if den_test != int(den_test):
        #                 break
        #
        #             num = num_test
        #             den = den_test

        return SezimalInteger(num), SezimalInteger(den)


class SezimalDecimalUnit(Sezimal):
    __slots__ = ['_value', '_sign', '_integer', '_fraction', '_precision',
                 '_digits', '_unit', '_subunit', '_decimal_precision',
                 '_sezimal_precision', '_unit_symbol', '_subunit_symbol']

    def __init__(
        self,
        unit: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction,
        subunit: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction = None,
        decimal_precision: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction = 2,
        unit_symbol: str = '',
        subunit_symbol: str = '',
    ) -> Self:
        self._unit_symbol = unit_symbol
        self._subunit_symbol = subunit_symbol

        if type(unit) == str and ';' in unit:
            parts = unit.split(';')

            if len(parts) == 2:
                unit, subunit = parts
            else:
                unit, subunit, decimal_precision = parts

            unit = unit or '0'
            subunit = subunit or '0'

        elif type(unit) == Decimal:
            if '.' in str(unit):
                unit, subunit = str(unit).split('.')
                unit = decimal_to_sezimal(unit)

                if decimal_precision:
                    decimal_precision = SezimalInteger(decimal_precision)
                    subunit = decimal_to_sezimal(subunit.ljust(int(decimal_precision), '0'))
                else:
                    subunit = decimal_to_sezimal(subunit)

            else:
                unit = decimal_to_sezimal(str(unit))

        self._decimal_precision = SezimalInteger(decimal_precision)
        self._sezimal_precision = SezimalInteger(Decimal(len(str(SezimalInteger(14) ** self._decimal_precision))))

        cleaned_unit = validate_clean_sezimal(unit)

        if subunit is None:
            unit = round(Sezimal(cleaned_unit).decimal, int(self._decimal_precision))

            if '.' in str(unit):
                unit, subunit = str(unit).split('.')
                unit = decimal_to_sezimal(unit)
                subunit = decimal_to_sezimal(subunit)
            else:
                unit = decimal_to_sezimal(str(unit))

            cleaned_unit = str(unit)
            cleaned_subunit = str(subunit)

        elif type(subunit) == Decimal:
            subunit = decimal_to_sezimal(str(subunit))
            cleaned_subunit = validate_clean_sezimal(subunit)

        else:
            cleaned_subunit = validate_clean_sezimal(subunit)

        unit = sezimal_to_decimal(unit)
        subunit = sezimal_to_decimal(subunit)
        decimal = round(Decimal(unit) + (Decimal(subunit) / Decimal(f'1e{int(decimal_precision)}')), int(decimal_precision))

        if '.' in str(decimal):
            unit, subunit = str(decimal).split('.')
        else:
            unit = str(decimal)
            subunit = '0'

        unit = decimal_to_sezimal(unit, 0)
        subunit = decimal_to_sezimal(subunit or '0', 0)

        self._unit = SezimalInteger(unit)
        self._subunit = SezimalInteger(subunit or '0')

        super().__init__(decimal)

    @property
    def unit(self):
        return self._unit

    @property
    def subunit(self):
        return self._subunit

    @property
    def decimal_precision(self):
        return self._decimal_precision

    @property
    def unit_symbol(self):
        return self._unit_symbol

    @property
    def subunit_symbol(self):
        return self._subunit_symbol

    @property
    def sezimal(self) -> Sezimal:
        return Sezimal(self._value)

    def __str__(self) -> str:
        if self._sign == -1 and str(self._unit)[0] != '-':
            res = '-'
        else:
            res = ''

        res += self._unit.formatted_number

        if self._subunit or self._decimal_precision != 2:
            res += ';'
            res += self._subunit.formatted_number

            if self._decimal_precision != 2:
                res += ';'
                res += self._decimal_precision.formatted_number

        return res

    @property
    def formatted_number(self):
        return self.__str__()

    @property
    def formatted_hundreth(self):
        integer = sezimal_format(self._integer, sezimal_places=0)
        fixed_part = self._fraction[0:2].zfill(2)
        recurring_part = self._fraction[2:7].zfill(5)
        recurring_part = recurring_part[0:2] + '_' + recurring_part[2:]
        return integer + '.' + fixed_part + '..' + recurring_part

    @property
    def decimal_formatted_number(self):
        if self._subunit or self._decimal_precision:
            return f'{self._unit.decimal_formatted_number}.{self._subunit.decimal_formatted_number.zfill(self._decimal_precision)}'
        else:
            return f'{self._unit.decimal_formatted_number}'

    def __repr__(self) -> str:
        res = f"'{self}'"

        if self._unit_symbol:
            res += f", unit_symbol='{self._unit_symbol}'"

        if self._subunit_symbol:
            res += f", subunit_symbol='{self._subunit_symbol}'"

        return f"SezimalDecimalUnit({res}) == Decimal('{self.decimal_formatted_number}')"

    def __mul__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> FractionSelf | Self:
        if type(other_number) != SezimalDecimalUnit:
            other_number = SezimalDecimalUnit(
                other_number,
                decimal_precision=self._decimal_precision,
                unit_symbol=self._unit_symbol,
                subunit_symbol=self._subunit_symbol,
            )

        return SezimalDecimalUnit(
            round(self.decimal * other_number.decimal, int(self._decimal_precision)),
            decimal_precision=self._decimal_precision,
            unit_symbol=self._unit_symbol,
            subunit_symbol=self._subunit_symbol,
        )

    def __rmul__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> FractionSelf | Self:
        if type(other_number) != SezimalDecimalUnit:
            other_number = SezimalDecimalUnit(
                other_number,
                decimal_precision=self._decimal_precision,
                unit_symbol=self._unit_symbol,
                subunit_symbol=self._subunit_symbol,
            )

        return SezimalDecimalUnit(
            round(self.decimal * other_number.decimal, int(self._decimal_precision)),
            decimal_precision=self._decimal_precision,
            unit_symbol=self._unit_symbol,
            subunit_symbol=self._subunit_symbol,
        )

    def __truediv__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> FractionSelf | Self:
        if type(other_number) != SezimalDecimalUnit:
            other_number = SezimalDecimalUnit(
                other_number,
                decimal_precision=self._decimal_precision,
                unit_symbol=self._unit_symbol,
                subunit_symbol=self._subunit_symbol,
            )

        return SezimalDecimalUnit(
            round(self.decimal / other_number.decimal, int(self._decimal_precision)),
            decimal_precision=self._decimal_precision,
            unit_symbol=self._unit_symbol,
            subunit_symbol=self._subunit_symbol,
        )

    def __rtruediv__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> FractionSelf | Self:
        if type(other_number) != SezimalDecimalUnit:
            other_number = SezimalDecimalUnit(
                other_number,
                decimal_precision=self._decimal_precision,
                unit_symbol=self._unit_symbol,
                subunit_symbol=self._subunit_symbol,
            )

        return SezimalDecimalUnit(
            round(other_number.decimal / self.decimal, int(self._decimal_precision)),
            decimal_precision=self._decimal_precision,
            unit_symbol=self._unit_symbol,
            subunit_symbol=self._subunit_symbol,
        )

    def __pow__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> FractionSelf | Self:
        if type(other_number) != SezimalDecimalUnit:
            other_number = SezimalDecimalUnit(
                other_number,
                decimal_precision=self._decimal_precision,
                unit_symbol=self._unit_symbol,
                subunit_symbol=self._subunit_symbol,
            )

        return SezimalDecimalUnit(
            round(self.decimal ** other_number.decimal, int(self._decimal_precision)),
            decimal_precision=self._decimal_precision,
            unit_symbol=self._unit_symbol,
            subunit_symbol=self._subunit_symbol,
        )

    def __add__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> FractionSelf | Self:
        if type(other_number) != SezimalDecimalUnit:
            other_number = SezimalDecimalUnit(
                other_number,
                decimal_precision=self._decimal_precision,
                unit_symbol=self._unit_symbol,
                subunit_symbol=self._subunit_symbol,
            )

        return SezimalDecimalUnit(
            round(self.decimal + other_number.decimal, int(self._decimal_precision)),
            decimal_precision=self._decimal_precision,
            unit_symbol=self._unit_symbol,
            subunit_symbol=self._subunit_symbol,
        )

    def __radd__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> FractionSelf | Self:
        if type(other_number) != SezimalDecimalUnit:
            other_number = SezimalDecimalUnit(
                other_number,
                decimal_precision=self._decimal_precision,
                unit_symbol=self._unit_symbol,
                subunit_symbol=self._subunit_symbol,
            )

        return SezimalDecimalUnit(
            round(self.decimal + other_number.decimal, int(self._decimal_precision)),
            decimal_precision=self._decimal_precision,
            unit_symbol=self._unit_symbol,
            subunit_symbol=self._subunit_symbol,
        )

    def __sub__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> FractionSelf | Self:
        if type(other_number) != SezimalDecimalUnit:
            other_number = SezimalDecimalUnit(
                other_number,
                decimal_precision=self._decimal_precision,
                unit_symbol=self._unit_symbol,
                subunit_symbol=self._subunit_symbol,
            )

        return SezimalDecimalUnit(
            round(self.decimal - other_number.decimal, int(self._decimal_precision)),
            decimal_precision=self._decimal_precision,
            unit_symbol=self._unit_symbol,
            subunit_symbol=self._subunit_symbol,
        )

    def __rsub__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | DecimalUnitSelf | Dozenal | DozenalInteger | DozenalFraction) -> FractionSelf | Self:
        if type(other_number) != SezimalDecimalUnit:
            other_number = SezimalDecimalUnit(
                other_number,
                decimal_precision=self._decimal_precision,
                unit_symbol=self._unit_symbol,
                subunit_symbol=self._subunit_symbol,
            )

        return SezimalDecimalUnit(
            round(other_number.decimal - self.decimal, int(self._decimal_precision)),
            decimal_precision=self._decimal_precision,
            unit_symbol=self._unit_symbol,
            subunit_symbol=self._subunit_symbol,
        )


_numbers.Number.register(Sezimal)
_numbers.Integral.register(Sezimal)
_numbers.Rational.register(Sezimal)

_numbers.Number.register(SezimalInteger)
_numbers.Integral.register(SezimalInteger)

_numbers.Number.register(SezimalFraction)
_numbers.Integral.register(SezimalFraction)

_numbers.Number.register(SezimalDecimalUnit)
_numbers.Integral.register(SezimalDecimalUnit)
_numbers.Rational.register(SezimalDecimalUnit)
