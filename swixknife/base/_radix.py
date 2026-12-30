
#
# Exact conversions between integers and digits in other bases,
# using a table to deal with many digits at a time
#

import math
from itertools import product


class Radix:
    __slots__ = 'base', 'digits', '_size', '_chunk', '_table'

    def __init__(self, digits: str, size: int):
        self.base = len(digits)
        self.digits = digits
        self._size = size
        self._chunk = self.base ** size
        self._table = tuple(map(''.join, product(digits, repeat=size)))

    def integer_to_digits(self, integer: int) -> str:
        chunk = self._chunk
        table = self._table

        if integer < chunk:
            return table[integer].lstrip('0') or '0'

        parts = []

        while integer:
            integer, rest = divmod(integer, chunk)
            parts.append(table[rest])

        parts.reverse()

        return ''.join(parts).lstrip('0')

    def digits_to_integer(self, digits: str) -> int:
        size = len(digits)

        #
        # Python limits how many digits int() accepts at once
        #
        if size <= 4_000:
            return int(digits, self.base)

        half = size // 2

        return self.digits_to_integer(digits[:-half]) * self.base ** half + self.digits_to_integer(digits[-half:])

    def decimal_fraction_to_digits(self, fraction: str, precision: int, snap: int = None) -> tuple[str, str]:
        #
        # Converts the decimal digits after the point, truncating at the precision;
        #
        # When informed, “snap” is how many decimal 9s, right after the point,
        # are considered to be the next digit, so that approximations
        # like 0.333_333_333_333_333 become 0.2 (sezimal) or 0.4 (dozenal)
        #
        fraction = fraction[:4_000]
        size = len(fraction)
        numerator = int(fraction or '0')
        base = self.base
        guard = 0

        if snap is not None and size >= snap:
            guard = int(snap / math.log10(base))

        scale = 10 ** size
        converted = self.integer_to_digits(numerator * base ** (precision + guard) // scale)
        converted = converted.zfill(precision + guard)

        #
        # A value can only be that close to the next digit
        # when there’s a long sequence of the last digit of the base
        #
        if guard and self.digits[-1] * guard in converted:
            limit = scale - 10 ** (size - snap)
            converted = ''

            for i in range(precision):
                digit, numerator = divmod(numerator * base, scale)

                if numerator >= limit:
                    digit += 1
                    numerator = 0

                if digit == base:
                    return '1', converted.rstrip('0') or '0'

                converted += self.digits[digit]

                if not numerator:
                    break

        return '0', converted[:precision].rstrip('0') or '0'


SEZIMAL = Radix('012345', 4)
DOZENAL = Radix('0123456789AB', 3)
DOZENAL_DIGITS = Radix('0123456789↊↋', 3)
