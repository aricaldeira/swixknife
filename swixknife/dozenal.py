
__all__ = (
    'Dozenal',
    'DozenalInteger',
    'DozenalFraction',
)


from decimal import Decimal, localcontext, getcontext
from fractions import Fraction as DecimalFraction

from typing import TypeVar
import numbers as _numbers

Self = TypeVar('Self', bound='Dozenal')
IntegerSelf = TypeVar('IntegerSelf', bound='DozenalInteger')
FractionSelf = TypeVar('FractionSelf', bound='DozenalFraction')

Sezimal = TypeVar('Sezimal', bound='Sezimal')
SezimalInteger = TypeVar('SezimalInteger', bound='SezimalInteger')
SezimalFraction = TypeVar('SezimalFraction', bound='SezimalFraction')

from .base import validate_clean_dozenal, \
    decimal_to_dozenal, dozenal_to_decimal, \
    dozenal_format, decimal_format, sezimal_to_dozenal, \
    sezimal_context
from .base._radix import DOZENAL_DIGITS as _RADIX, divide_half_even as _divide_half_even


getcontext().prec = sezimal_context.decimal_precision + 1

from . import _sezimal_maps


class Dozenal:
    __slots__ = ['_value', '_sign', '_integer', '_fraction', '_precision', '_digits', 'reciprocal']

    def __init__(self, number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Self | IntegerSelf | FractionSelf) -> Self:
        original_decimal = None

        if type(number) == Decimal:
            original_decimal = number
            number = decimal_to_dozenal(str(number))

        elif type(number).__name__ in ('Sezimal', 'SezimalInteger'):
            number = sezimal_to_dozenal(str(number))

        elif type(number).__name__ == 'SezimalFraction':
            number = sezimal_to_dozenal(str(number.sezimal))

        elif type(number).__name__ == 'DozenalFraction':
            number = number.dozenal

        elif type(number) == str and ('/' in number or '⁄' in number or '÷' in number):
            number = DozenalFraction(number).dozenal

        cleaned_number = validate_clean_dozenal(number)

        if cleaned_number[0] == '-':
            cleaned_number = cleaned_number[1:]
            self._sign = -1
        else:
            self._sign = 1

        if '.' in cleaned_number:
            self._integer = cleaned_number.split('.')[0].lstrip('0') or '0'
            self._fraction = cleaned_number.split('.')[1]
        else:
            self._integer = cleaned_number.lstrip('0') or '0'
            self._fraction = ''

        self._precision = len(self._fraction)
        self._digits = list(self._integer + self._fraction)

        self._value = original_decimal

    def __str__(self) -> str:
        if self._sign == -1:
            res = '-' + self._integer
        else:
            res = self._integer

        if self._precision:
            res += '.'
            res += self._fraction

        return res

    def __repr__(self) -> str:
        if not self._fraction:
            return f"Dozenal('{self.formatted_number}') == Decimal('{decimal_format(self.decimal, decimal_places=0)}')"
        else:
            return f"Dozenal('{self.formatted_number}') == Decimal('{decimal_format(self.decimal, decimal_places=sezimal_context.decimal_precision)}')"

    @property
    def formatted_number(self) -> str:
        return dozenal_format(str(self), dozenal_places=Decimal(self._precision))

    @property
    def decimal(self) -> Decimal:
        #
        # Converts to decimal only when needed
        #
        if self._value is None:
            dec = self._integer

            if self._fraction:
                dec += '.' + self._fraction

            dec = dozenal_to_decimal(dec)

            if self._sign < 0:
                dec = '-' + dec

            self._value = Decimal(dec)

        return self._value

    @property
    def decimal_formatted_number(self) -> str:
        if not self._fraction:
            return decimal_format(str(self.decimal), decimal_places=0)
        else:
            return decimal_format(str(self.decimal), decimal_places=sezimal_context.decimal_precision)

    # @property
    # def sezimal(self) -> str:
    #     if not self._fraction:
    #         return dozenal_format(self, dozenal_places=0, group_separator='')
    #     else:
    #         return dozenal_format(self, group_separator='')
    #
    # @property
    # def dozenal_formatted_number(self) -> str:
    #     if not self._fraction:
    #         return dozenal_format(self, dozenal_places=0)
    #     else:
    #         return dozenal_format(self)

    def __int__(self) -> int:
        return int(dozenal_to_decimal(self._integer)) * self._sign

    def __trunc__(self) -> IntegerSelf:
        return DozenalInteger(self._integer) * self._sign

    def __float__(self) -> float:
        return float(dozenal_to_decimal(str(self)))

    def __decimal__(self) -> Decimal:
        return self.decimal

    def __compare__(self, other_number: Self) -> IntegerSelf:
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

    def __eq__(self, other_number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Self | IntegerSelf | FractionSelf) -> bool:
        if type(other_number) != Dozenal:
            other_number = Dozenal(other_number)

        return self.__compare__(other_number) == 0

    def __ne__(self, other_number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Self | IntegerSelf | FractionSelf) -> bool:
        return not self.__eq__(other_number)

    def __lt__(self, other_number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Self | IntegerSelf | FractionSelf) -> bool:
        if type(other_number) != Dozenal:
            other_number = Dozenal(other_number)

        return self.__compare__(other_number) < 0

    def __ge__(self, other_number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Self | IntegerSelf | FractionSelf) -> bool:
        return not self.__lt__(other_number)

    def __gt__(self, other_number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Self | IntegerSelf | FractionSelf) -> bool:
        if type(other_number) != Dozenal:
            other_number = Dozenal(other_number)

        return self.__compare__(other_number) > 0

    def __le__(self, other_number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Self | IntegerSelf | FractionSelf) -> bool:
        return not self.__gt__(other_number)

    def __hash__(self):
        return self.decimal.__hash__()

    def __bool__(self) -> bool:
        return not self == 0

    def __pos__(self) -> Self:
        return Dozenal(self)

    def __neg__(self) -> Self:
        return Dozenal(self * -1)

    def __abs__(self) -> Self:
        if self._sign == 1:
            return Dozenal(self)

        return Dozenal(self * -1)

    def __is_zero(self) -> bool:
        return self._integer == '0' and not self._fraction.strip('0')

    def __scaled(self) -> int:
        #
        # The absolute value as an integer, without the dozenal point:
        # value = scaled / 12 ** precision
        #
        return _RADIX.digits_to_integer(self._integer + self._fraction)

    @staticmethod
    def __from_parts(sign: int, integer: str, fraction: str) -> Self:
        res = object.__new__(Dozenal)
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

        return Dozenal.__from_parts(-1 if scaled < 0 else 1, integer, fraction)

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
            other_scaled *= 12 ** (precision - other_number._precision)

        elif precision < other_number._precision:
            scaled *= 12 ** (other_number._precision - precision)
            precision = other_number._precision

        return self.__from_scaled(scaled + other_scaled, precision)

    def __add__(self, other_number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Self | IntegerSelf | FractionSelf) -> Self:
        if type(other_number) != Dozenal:
            other_number = Dozenal(other_number)

        return self.__addition(other_number, other_number._sign)

    def __radd__(self, other_number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Self | IntegerSelf | FractionSelf) -> Self:
        if type(other_number) != Dozenal:
            other_number = Dozenal(other_number)

        return other_number.__add__(self)

    def __sub__(self, other_number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Self | IntegerSelf | FractionSelf) -> Self:
        if type(other_number) != Dozenal:
            other_number = Dozenal(other_number)

        return self.__addition(other_number, -other_number._sign)

    def __rsub__(self, other_number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Self | IntegerSelf | FractionSelf) -> Self:
        if type(other_number) != Dozenal:
            other_number = Dozenal(other_number)

        return other_number.__sub__(self)

    def __round__(self, precision: IntegerSelf = sezimal_context.dozenal_precision) -> Self:
        precision = DozenalInteger(precision)

        return self.__rounded(int(precision))

    def __rounded(self, precision: int) -> Self:
        #
        # Rounds half to even
        #
        if self._precision <= precision:
            return self

        scaled = _divide_half_even(self.__scaled(), 12 ** (self._precision - precision))

        if precision < 0:
            scaled *= 12 ** -precision
            precision = 0

        if self._sign == -1:
            if not scaled:
                return Dozenal(0)

            scaled = -scaled

        return self.__from_scaled(scaled, precision)

    def trunc(self, precision: IntegerSelf = sezimal_context.dozenal_precision) -> Self:
        if precision is None:
            precision = 0

        precision = DozenalInteger(precision)

        if self._precision <= int(precision):
            return self

        to_round = self._integer + '.' + self._fraction[:int(precision)]

        if self._sign == -1:
            to_round = '-' + to_round

        return Dozenal(to_round)

    def is_integer(self) -> bool:
        return self == self.trunc(0)

    def _mult_div_finalizing(self, tolerance: int = None) -> Self:
        precision = sezimal_context.dozenal_precision_decimal
        res = self.__rounded(precision)

        if res._precision != precision or tolerance == 0:
            return res

        scaled = res.__scaled()

        #
        # Results of functions calculated in decimal
        # have the precision of the decimal context
        #
        if tolerance is None:
            tolerance = 12 + scaled // 10 ** (sezimal_context.decimal_precision - 1)

        settled = _RADIX.settle(scaled, precision, tolerance)

        if settled == scaled:
            return res

        return self.__from_scaled(settled * res._sign, precision)

    def __uncertainty(self) -> int:
        #
        # Only numbers using exactly the whole precision may have been rounded before;
        # considers that their last place is unknown
        #
        if self._precision == sezimal_context.dozenal_precision_decimal:
            return 12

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
            uncertainty += (_RADIX.digits_to_integer(quotient._integer) + 1) * 12

        if not uncertainty:
            return 0

        return uncertainty * 12 ** other_number._precision // other_number.__scaled() + 1

    def __multiplication(self, other_number: Self) -> Self:
        if self.__is_zero() or other_number.__is_zero():
            return self.__from_parts(1, '0', '')

        if other_number._integer == '1' and not other_number._fraction.strip('0'):
            return self.__from_parts(self._sign * other_number._sign, self._integer, self._fraction)

        scaled = self.__scaled() * other_number.__scaled()
        scaled *= self._sign * other_number._sign

        return self.__from_scaled(scaled, self._precision + other_number._precision)

    def __mul__(self, other_number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Self | IntegerSelf | FractionSelf) -> Self:
        if type(other_number) != Dozenal:
            other_number = Dozenal(other_number)

        tolerance = self.__multiplication_tolerance(other_number)

        return self.__multiplication(other_number)._mult_div_finalizing(tolerance)

    def __rmul__(self, other_number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Self | IntegerSelf | FractionSelf) -> Self:
        if type(other_number) != Dozenal:
            other_number = Dozenal(other_number)

        return other_number.__mul__(self)

    def new_division(self, dividend: Self, divisor: Self) -> tuple[Self]:
        if dividend < divisor:
            return Dozenal(0), dividend

        quotient = Dozenal('0')
        remainder = Dozenal(dividend._digits[0])

        for i in range(1, len(dividend._digits)):
            remainder *= 10
            remainder += Dozenal(dividend._digits[i])

            factor = Dozenal(0)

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

        scale = 12 ** other_number._precision
        divisor = other_number.__scaled()
        precision = sezimal_context.dozenal_precision_decimal

        #
        # When the reciprocal is exact, there’s no need
        # to go up to the maximum precision
        #
        places = _RADIX.reciprocal_places(scale, divisor)

        if places is not None:
            precision = min(precision, self._precision + places)

        #
        # An exact integer division, rounded only once, in base 12
        #
        numerator = self.__scaled() * scale * 12 ** precision
        denominator = divisor * 12 ** self._precision
        scaled = _divide_half_even(numerator, denominator)

        if self._sign != other_number._sign:
            if not scaled:
                return self.__from_parts(1, '0', '')

            scaled = -scaled

        return self.__from_scaled(scaled, precision)

    def __truediv__(self, other_number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Self | IntegerSelf | FractionSelf) -> Self:
        #
        # Some units have their own precalculated reciprocal
        #
        if hasattr(other_number, 'reciprocal'):
            return self * other_number.reciprocal

        if type(other_number) != Dozenal:
            other_number = Dozenal(other_number)

        if other_number.__is_zero():
            raise ZeroDivisionError('Division by zero')

        #
        # Keeps the fraction whenever the reciprocal is exact
        #
        if type(self) == DozenalFraction:
            if self.__is_zero():
                return self * other_number

            scale = 12 ** other_number._precision
            divisor = other_number.__scaled()
            places = _RADIX.reciprocal_places(scale, divisor)

            if places is not None:
                reciprocal = other_number._sign * scale * 12 ** places // divisor
                return self * self.__from_scaled(reciprocal, places)

        quotient = self.__division(other_number)
        tolerance = self.__division_tolerance(other_number, quotient)

        return quotient._mult_div_finalizing(tolerance)

    def __rtruediv__(self, other_number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Self | IntegerSelf | FractionSelf) -> Self:
        if type(other_number) != Dozenal:
            other_number = Dozenal(other_number)

        return other_number.__truediv__(self)

    def __divmod__(self, other_number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Self | IntegerSelf | FractionSelf) -> tuple[Self]:
        if type(other_number) != Dozenal:
            other_number = Dozenal(other_number)

        #
        # Uses only the integer part of both numbers;
        # the quotient is floored, and the remainder has the sign of the divisor
        #
        dividend = _RADIX.digits_to_integer(self._integer) * self._sign
        divisor = _RADIX.digits_to_integer(other_number._integer) * other_number._sign

        if divisor == 0:
            raise ZeroDivisionError('Division by zero')

        quotient, remainder = divmod(dividend, divisor)

        return self.__from_scaled(quotient, 0), self.__from_scaled(remainder, 0)

    def __floordiv__(self, other_number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Self | IntegerSelf | FractionSelf) -> Self:
        quotient, remainder = self.__divmod__(other_number)
        return quotient

    def __rfloordiv__(self, other_number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Self | IntegerSelf | FractionSelf) -> Self:
        if type(other_number) != Dozenal:
            other_number = Dozenal(other_number)

        return other_number.__floordiv__(self)

    def __mod__(self, other_number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Self | IntegerSelf | FractionSelf) -> Self:
        quotient, remainder = self.__divmod__(other_number)
        return remainder

    def __rmod__(self, other_number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Self | IntegerSelf | FractionSelf) -> Self:
        if type(other_number) != Dozenal:
            other_number = Dozenal(other_number)

        return other_number.__mod__(self)

    def factorial(self) -> Self:
        if self == 0 or self == 1:
            return Dozenal(1)

        if self == 2:
            return Dozenal(2)

        integer = Dozenal(self._integer)
        next_integer = integer - 1

        return integer * next_integer.factorial()

    def calculus_exp(self) -> Self:
        result = Dozenal(1)
        term = Dozenal(1)
        i = Dozenal(1)

        while term > 0:
            term *= self * (Dozenal(1) / i)
            result += term
            i += 1

        return result

    def exp(self) -> Self:
        result = self.decimal.exp()
        result = Dozenal(result)
        return result._mult_div_finalizing()

    # def calculus_ln(self) -> Self:
    #     result = Dozenal(0)
    #
    #     if str(self) in LOGARITHM_TABLE:
    #         return Dozenal(LOGARITHM_TABLE[str(self)])._mult_div_finalizing()
    #
    #     term = (self - 1) * (Dozenal(1) / self)
    #
    #     i = Dozenal(1)
    #
    #     while i <= 200:
    #         result += (term ** i) * (Dozenal(1) / i)
    #         i += 1
    #
    #     return result

    def ln(self) -> Self:
        result = self.decimal.ln()
        result = Dozenal(result)
        return result._mult_div_finalizing()

    def __calculus_power(self, other_number: Self) -> Self:
        if other_number == 0:
            return Dozenal(1)

        if self == 0:
            return Dozenal(0)

        if other_number < 0:
            return Dozenal(1) / self.__power(other_number * -1)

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
            return Dozenal(1)

        #
        # When the exponent is an integer,
        # avoid loosing precision in the decimal conversion,
        #
        if other_number.is_integer():
            result = self

            negative = other_number < 0

            if negative:
                other_number *= -1

            while other_number > 1:
                result *= self
                other_number -= 1

            if negative:
                return 1 / result

            return result

        result = self.decimal ** other_number.decimal
        result = Dozenal(result)
        return result._mult_div_finalizing()

    def __pow__(self, other_number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Self | IntegerSelf | FractionSelf) -> Self:
        if type(other_number) != Dozenal:
            other_number = Dozenal(other_number)

        return self.__power(other_number)

    def __rpow__(self, other_number: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction | Self | IntegerSelf | FractionSelf) -> Self:
        if type(other_number) != Dozenal:
            other_number = Dozenal(other_number)

        return other_number.__pow__(self)

    def log(self) -> Self:
        with localcontext() as context:
            context.prec = sezimal_context.decimal_precision + 3
            result = self.decimal.ln() / Decimal(12).ln()
            result = Dozenal(result)

        return result._mult_div_finalizing()

    def log2(self) -> Self:
        with localcontext() as context:
            context.prec = sezimal_context.decimal_precision + 3
            result = self.decimal.ln() / Decimal(2).ln()
            result = Dozenal(result)

        return result._mult_div_finalizing()

    def log_dek(self) -> Self:
        with localcontext() as context:
            context.prec = sezimal_context.decimal_precision + 3
            result = self.decimal.ln() / Decimal(10).ln()
            result = Dozenal(result)

        return result._mult_div_finalizing()

    loga = log_dek

    def sqrt(self) -> Self:
        if self._sign == -1 and not self.__is_zero():
            return self ** Dozenal('0.6')

        root, places = _RADIX.square_root(
            self.__scaled(), self._precision, sezimal_context.dozenal_precision_decimal
        )

        return self.__from_scaled(root, places)

    def _find_gcd(self, numerator: Self, denominator: Self) -> Self:
        if denominator == 0:
            return numerator

        return self._find_gcd(denominator, numerator % denominator)

    def as_integer_ratio(self) -> tuple[IntegerSelf, IntegerSelf]:
        if self.is_integer():
            return DozenalInteger(self), DozenalInteger(1)

        numerator = Dozenal(self._integer + self._fraction)
        denominator = Dozenal(f'1e+{DozenalInteger(Decimal(self._precision))}')

        gcd = self._find_gcd(numerator, denominator)
        numerator //= gcd
        denominator //= gcd

        return DozenalInteger(numerator), DozenalInteger(denominator)


#
# “↊” isn’t valid on Python names, but this one is still
# available by getattr(number, 'log↊')()
#
setattr(Dozenal, 'log↊', Dozenal.log_dek)


class DozenalInteger(Dozenal):
    __slots__ = ['_value', '_sign', '_integer', '_fraction', '_precision', '_digits']

    def __init__(self, number: str | int | float | Decimal | Sezimal | SezimalInteger | Self | IntegerSelf) -> Self:
        original_decimal = None

        if type(number) == Decimal:
            original_decimal = number
            number = decimal_to_dozenal(str(number))

        elif type(number).__name__ in ('Sezimal', 'SezimalInteger'):
            number = sezimal_to_dozenal(str(number))

        elif type(number).__name__ == 'SezimalFraction':
            number = sezimal_to_dozenal(str(number.sezimal))

        elif type(number).__name__ == 'DozenalFraction':
            number = number.dozenal

        elif type(number) == str and ('/' in number or '⁄' in number or '÷' in number):
            number = DozenalFraction(number).dozenal

        cleaned_number = validate_clean_dozenal(number)

        if cleaned_number[0] == '-':
            cleaned_number = cleaned_number[1:]
            self._sign = -1
        else:
            self._sign = 1

        if '.' in cleaned_number:
            self._integer = cleaned_number.split('.')[0].lstrip('0') or '0'
            # self._fraction = cleaned_number.split('.')[1]
            self._fraction = ''
        else:
            self._integer = cleaned_number.lstrip('0') or '0'
            self._fraction = ''

        self._precision = len(self._fraction)
        self._digits = list(self._integer + self._fraction)

        if self._precision:
            raise ValueError(f'The number {number} has an invalid format for a sezimal integer number')

        #
        # Converts and stores as decimal
        #
        if original_decimal is None:
            dec = dozenal_to_decimal(self._integer)

            if self._sign == -1:
                dec = '-' + dec

            if '.' in dec:
                dec = dec.split('.')[0]

            self._value = Decimal(dec)

        else:
            self._value = original_decimal

    def __repr__(self) -> str:
        return super().__repr__().replace('Dozenal', 'DozenalInteger')

    def __index__(self):
        return _RADIX.digits_to_integer(self._integer) * self._sign


class DozenalFraction(Dozenal):
    __slots__ = ['_value', '_sign', '_integer', '_fraction', '_precision', '_digits', '_numerator', '_denominator', '_dozenal', '_precalculated_value', '_precalculated_reciprocal']

    def __init__(self, numerator: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | Sezimal | SezimalInteger | SezimalFraction, denominator: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | Sezimal | SezimalInteger | SezimalFraction = None, _precalculated_value: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | Sezimal | SezimalInteger | SezimalFraction = None, _precalculated_reciprocal: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | Sezimal | SezimalInteger | SezimalFraction = None) -> Self:
        if type(numerator) == str:
            if '/' in numerator:
                numerator, denominator = numerator.split('/')
            elif '⁄' in numerator:
                numerator, denominator = numerator.split('⁄')
            elif '÷' in numerator:
                numerator, denominator = numerator.split('÷')

        elif type(numerator).__name__ == 'Decimal':
            numerator = decimal_to_dozenal(str(numerator))

        elif type(numerator).__name__ in ('Sezimal', 'SezimalInteger'):
            numerator = decimal_to_dozenal(str(numerator.decimal))

        elif type(numerator).__name__ == 'SezimalFraction':
            denominator = decimal_to_dozenal(str(numerator.denominator.decimal))
            numerator = decimal_to_dozenal(str(numerator.numerator.decimal))

        cleaned_numerator = validate_clean_dozenal(numerator)

        if denominator is None:
            numerator = Dozenal(cleaned_numerator)
            numerator, denominator = numerator.as_integer_ratio()
            cleaned_numerator = str(numerator)
            cleaned_denominator = str(denominator)

        elif type(denominator) == Decimal:
            denominator = decimal_to_dozenal(str(denominator))
            cleaned_denominator = validate_clean_dozenal(denominator)

        else:
            cleaned_denominator = validate_clean_dozenal(denominator)

        # self._numerator, self._denominator = \
        #     self.__simplify(
        #         Dozenal(cleaned_numerator),
        #         Dozenal(cleaned_denominator),
        #     )
        self._numerator, self._denominator = \
                Dozenal(cleaned_numerator), \
                Dozenal(cleaned_denominator)

        if _precalculated_value is not None:
            self._dozenal = Dozenal(_precalculated_value)
        elif sezimal_context.fractions_use_decimal:
            self._dozenal = Dozenal(self._numerator.decimal / self._denominator.decimal)
        else:
            self._dozenal = self._numerator / self._denominator

        self._precalculated_value = _precalculated_value
        self._precalculated_reciprocal = _precalculated_reciprocal

        super().__init__(self._dozenal)

    @property
    def numerator(self):
        return self._numerator

    @property
    def denominator(self):
        return self._denominator

    @property
    def dozenal(self):
        return self._dozenal

    @property
    def decimal(self) -> Decimal:
        return self._numerator.decimal / self._denominator.decimal

    @property
    def reciprocal(self) -> FractionSelf:
        return DozenalFraction(self._denominator, self._numerator, self._precalculated_reciprocal, self._precalculated_value)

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
        return f"DozenalFraction('{self.formatted_number}') == {self._dozenal.__repr__()}"

    def as_integer_ratio(self) -> tuple[IntegerSelf, IntegerSelf]:
        return self._numerator, self._denominator

    def as_decimal_integer_ratio(self) -> tuple[Decimal, Decimal]:
        return int(self._numerator.decimal), int(self._denominator.decimal)

    def as_decimal_ratio(self) -> tuple[Decimal, Decimal]:
        return self._numerator.decimal, self._denominator.decimal

    def __mul__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | Sezimal | SezimalInteger | SezimalFraction) -> FractionSelf | Self:
        if type(other_number) == DozenalFraction:
            numerator = self.numerator * other_number.numerator
            denominator = self.denominator * other_number.denominator
            numerator, denominator = self.__simplify(numerator, denominator)
            return DozenalFraction(numerator, denominator)

        if type(other_number) != Dozenal:
            other_number = Dozenal(other_number)

        numerator = self.numerator * other_number

        if numerator._fraction == '':
            numerator = self.numerator * other_number
            denominator = self.denominator
            numerator, denominator = self.__simplify(numerator, denominator)
            return DozenalFraction(numerator, denominator)

        return super().__mul__(other_number)

    def __rmul__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | Sezimal | SezimalInteger | SezimalFraction) -> FractionSelf | Self:
        if type(other_number) == SezimalFraction:
            numerator = self.numerator * other_number.numerator
            denominator = self.denominator * other_number.denominator
            numerator, denominator = self.__simplify(numerator, denominator)
            return DozenalFraction(numerator, denominator)

        if type(other_number) != Dozenal:
            other_number = Dozenal(other_number)

        numerator = self.numerator * other_number

        if numerator._fraction == '':
            numerator = self.numerator * other_number
            denominator = self.denominator
            numerator, denominator = self.__simplify(numerator, denominator)
            return DozenalFraction(numerator, denominator)

        return super().__rmul__(other_number)

    def __truediv__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | Sezimal | SezimalInteger | SezimalFraction) -> FractionSelf | Self:
        if type(other_number) == DozenalFraction:
            numerator = self.numerator * other_number.denominator
            denominator = self.denominator * other_number.numerator
            numerator, denominator = self.__simplify(numerator, denominator)
            return DozenalFraction(numerator, denominator)

        if type(other_number) != Dozenal:
            other_number = Dozenal(other_number)

        if other_number._fraction == '':
            numerator = self.numerator
            denominator = self.denominator * other_number
            numerator, denominator = self.__simplify(numerator, denominator)
            return DozenalFraction(numerator, denominator)

        return super().__truediv__(other_number)

    def __rtruediv__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | Sezimal | SezimalInteger | SezimalFraction) -> FractionSelf | Self:
        if type(other_number) == DozenalFraction:
            numerator = self.numerator * other_number.denominator
            denominator = self.denominator * other_number.numerator
            numerator, denominator = self.__simplify(numerator, denominator)
            return SezimalFraction(numerator, denominator)

        if type(other_number) != Dozenal:
            other_number = Dozenal(other_number)

        if other_number._fraction == '':
            numerator = self.numerator
            denominator = self.denominator * other_number
            numerator, denominator = self.__simplify(numerator, denominator)
            return DozenalFraction(denominator, numerator)

        return super().__rtruediv__(other_number)

    def __pow__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | Sezimal | SezimalInteger | SezimalFraction) -> FractionSelf | Self:
        if type(other_number) != Dozenal:
            other_number = Dozenal(other_number)

        if other_number._fraction == '':
            numerator = self.numerator ** other_number
            denominator = self.denominator ** other_number
            numerator, denominator = self.__simplify(numerator, denominator)
            return DozenalFraction(numerator, denominator)

        return super().__pow__(other_number)

    def __add__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | Sezimal | SezimalInteger | SezimalFraction) -> FractionSelf | Self:
        if type(other_number) == DozenalFraction:
            if self.denominator == other_number.denominator:
                numerator = self.numerator + other_number.numerator
                numerator, denominator = self.__simplify(numerator, self.denominator)
                return DozenalFraction(numerator, denominator)

            numerator = self.numerator * other_number.denominator
            numerator += other_number.numerator * self.denominator
            denominator = self.denominator * other_number.denominator
            numerator, denominator = self.__simplify(numerator, denominator)
            return DozenalFraction(numerator, denominator)

        if type(other_number) != Dozenal:
            other_number = Dozenal(other_number)

        if other_number._fraction == '':
            numerator = self.numerator
            numerator += other_number * self.denominator
            numerator, denominator = self.__simplify(numerator, self.denominator)
            return DozenalFraction(numerator, denominator)

        return super().__add__(other_number)

    def __radd__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | Sezimal | SezimalInteger | SezimalFraction) -> FractionSelf | Self:
        if type(other_number) == DozenalFraction:
            if self.denominator == other_number.denominator:
                numerator = self.numerator + other_number.numerator
                numerator, denominator = self.__simplify(numerator, self.denominator)
                return DozenalFraction(numerator, denominator)

            numerator = self.numerator * other_number.denominator
            numerator += other_number.numerator * self.denominator
            denominator = self.denominator * other_number.denominator
            numerator, denominator = self.__simplify(numerator, denominator)
            return DozenalFraction(numerator, denominator)

        if type(other_number) != Dozenal:
            other_number = Dozenal(other_number)

        if other_number._fraction == '':
            numerator = self.numerator
            numerator += other_number * self.denominator
            numerator, denominator = self.__simplify(numerator, self.denominator)
            return DozenalFraction(numerator, denominator)

        return super().__radd__(other_number)

    def __sub__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | Sezimal | SezimalInteger | SezimalFraction) -> FractionSelf | Self:
        if type(other_number) == DozenalFraction:
            if self.denominator == other_number.denominator:
                numerator = self.numerator - other_number.numerator
                numerator, denominator = self.__simplify(numerator, self.denominator)
                return DozenalFraction(numerator, denominator)

            numerator = self.numerator * other_number.denominator
            numerator -= other_number.numerator * self.denominator
            denominator = self.denominator * other_number.denominator
            numerator, denominator = self.__simplify(numerator, denominator)
            return DozenalFraction(numerator, denominator)

        if type(other_number) != Dozenal:
            other_number = Dozenal(other_number)

        if other_number._fraction == '':
            numerator = self.numerator
            numerator -= other_number * self.denominator
            numerator, denominator = self.__simplify(numerator, self.denominator)
            return DozenalFraction(numerator, denominator)

        return super().__sub__(other_number)

    def __rsub__(self, other_number: str | int | float | Decimal | Self | IntegerSelf | FractionSelf | Sezimal | SezimalInteger | SezimalFraction) -> FractionSelf | Self:
        if type(other_number) == DozenalFraction:
            if self.denominator == other_number.denominator:
                numerator = other_number.numerator - self.numerator
                numerator, denominator = self.__simplify(numerator, self.denominator)
                return DozenalFraction(numerator, denominator)

            numerator = other_number.numerator * self.denominator
            numerator -= self.numerator * other_number.denominator
            denominator = self.denominator * other_number.denominator
            numerator, denominator = self.__simplify(numerator, denominator)
            return DozenalFraction(numerator, denominator)

        if type(other_number) != Dozenal:
            other_number = Dozenal(other_number)

        if other_number._fraction == '':
            numerator = other_number * self.denominator
            numerator -= self.numerator
            numerator, denominator = self.__simplify(numerator, self.denominator)
            return DozenalFraction(numerator, denominator)

        return super().__rsub__(other_number)

    @property
    def decimal_fraction(self):
        return DecimalFraction(*self.as_decimal_integer_ratio())

    def simplify(self) -> FractionSelf:
        num, den = self.__simplify(self.numerator, self.denominator, force=True)

        if num == self.numerator and den == self.denominator:
            return self

        return DozenalFraction(num, den)

    def __simplify(self, num, den, force: bool = False):
        if (not sezimal_context.fractions_simplify) and (not force):
            return num, den

        with localcontext() as context:
            if context.prec < 16:
                context.prec = 16
            else:
                context.prec += 10

            num = num.decimal
            den = den.decimal

            for factor in _sezimal_maps._PRIMES:
                factor = Decimal(factor)

                if factor > min(abs(num), abs(den)):
                    break

                while True:
                    num_test = num / factor

                    if num_test != int(num_test):
                        break

                    den_test = den / factor

                    if den_test != int(den_test):
                        break

                    num = num_test
                    den = den_test

        return DozenalInteger(num), DozenalInteger(den)


_numbers.Number.register(Dozenal)
_numbers.Integral.register(Dozenal)
_numbers.Rational.register(Dozenal)

_numbers.Number.register(DozenalInteger)
_numbers.Integral.register(DozenalInteger)

_numbers.Number.register(DozenalFraction)
_numbers.Integral.register(DozenalFraction)
