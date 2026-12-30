

from typing import TypeVar

Sezimal = TypeVar('Sezimal', bound='Sezimal')
Decimal = TypeVar('Decimal', bound='Decimal')

from .validation import validate_clean_sezimal, validate_clean_niftimal
from .digit_conversion import default_niftimal_to_sezimal_digits, default_to_sezimal_digits


COMPRESS = {
    '00': '0', '01': '1', '02': '2', '03': '3', '04': '4', '05': '5',
    '10': '6', '11': '7', '12': '8', '13': '9', '14': 'A', '15': 'B',
    '20': 'C', '21': 'D', '22': 'E', '23': 'F', '24': 'G', '25': 'H',
    '30': 'I', '31': 'J', '32': 'K', '33': 'L', '34': 'M', '35': 'N',
    '40': 'O', '41': 'P', '42': 'Q', '43': 'R', '44': 'S', '45': 'T',
    '50': 'U', '51': 'V', '52': 'W', '53': 'X', '54': 'Y', '55': 'Z',
}

DECOMPRESS = {
    '0': '00', '1': '01', '2': '02', '3': '03', '4': '04', '5': '05',
    '6': '10', '7': '11', '8': '12', '9': '13', 'A': '14', 'B': '15',
    'C': '20', 'D': '21', 'E': '22', 'F': '23', 'G': '24', 'H': '25',
    'I': '30', 'J': '31', 'K': '32', 'L': '33', 'M': '34', 'N': '35',
    'O': '40', 'P': '41', 'Q': '42', 'R': '43', 'S': '44', 'T': '45',
    'U': '50', 'V': '51', 'W': '52', 'X': '53', 'Y': '54', 'Z': '55',
}


def sezimal_to_niftimal(number: int | float | str | Decimal | Sezimal, sezimal_digits: bool = False) -> str:
    number = validate_clean_sezimal(number)

    negative = False

    if number.startswith('-'):
        negative = True
        number = number[1:]

    if '.' in number:
        integer, fraction = number.split('.')
    else:
        integer, fraction = number, ''

    if len(integer) % 2:
        integer = '0' + integer

    niftimal_number = ''.join([COMPRESS[integer[i:i + 2]] for i in range(0, len(integer), 2)])

    if fraction:
        if len(fraction) % 2:
            fraction += '0'

        niftimal_number += '.'
        niftimal_number += ''.join([COMPRESS[fraction[i:i + 2]] for i in range(0, len(fraction), 2)])

    if sezimal_digits:
        niftimal_number = default_niftimal_to_sezimal_digits(niftimal_number)

    if negative:
        niftimal_number = '-' + niftimal_number

    return niftimal_number


def niftimal_to_sezimal(number: str, sezimal_digits: bool = False) -> str:
    number = validate_clean_niftimal(number)

    negative = number.startswith('-')

    if negative:
        number = number[1:]

    integer, _, fraction = number.partition('.')

    sezimal_number = ''.join([DECOMPRESS[digit] for digit in integer])

    if fraction:
        sezimal_number += '.'
        sezimal_number += ''.join([DECOMPRESS[digit] for digit in fraction])

    if negative:
        sezimal_number = '-' + sezimal_number

    sezimal_number = validate_clean_sezimal(sezimal_number)

    if sezimal_digits:
        sezimal_number = default_to_sezimal_digits(sezimal_number)

    return sezimal_number
