#!/usr/bin/python3
# -*- coding: utf-8 -*-
#
# SezimalCalendar - The Symmetry454 Calendar, with Holocene Epoch and Sezimal in Python
#
# Copyright (C) 2023–
# Copyright (C) Ari Caldeira <aricaldeira at gmail.com>
#
# Original calendar documentation is Public Domain by it’s author:
# http://individual.utoronto.ca/kalendis/symmetry.htm
#

__all__ = ('SezimalTime', 'tz_agrimas_offset', 'system_time_zone')

from typing import TypeVar

Self = TypeVar('Self', bound='SezimalTime')

import datetime as _datetime
from zoneinfo import ZoneInfo

from decimal import Decimal

from ..sezimal import Sezimal, SezimalInteger
from ..dozenal import Dozenal, DozenalInteger
from ..units import sezimal_to_decimal_unit
from ..base import sezimal_format, sezimal_to_niftimal, default_to_sezimal_digits, \
    default_niftimal_to_sezimal_digits, default_niftimal_to_regularized_digits, \
    default_niftimal_to_niftimal_digits, \
    sezimal_to_dozenal, niftimal_to_sezimal, dozenal_to_sezimal, \
    decimal_to_sezimal
from ..base._radix import divide_half_even as _divide_half_even
from ..localization import sezimal_locale, DEFAULT_LOCALE, SezimalLocale
from .sezimal_functions import *
from .format_tokens import TIME_NUMBER_FORMAT_TOKENS, \
    TIME_ZONE_OFFSET_FORMAT_TOKENS, ISO_TIME_NUMBER_FORMAT_TOKENS, \
    DAY_FRACTION_FORMAT_TOKEN


#
# The smallest unit is the shaditiboda with 12 (sezimal: 20) places
# after the agrima
#
_UNIT_PLACES = 12
_UNITS_IN_DAY = 6 ** 18
_MICROSECONDS_IN_DAY = 86_400_000_000


class SezimalTime:
    __slots__ = '_uta', '_posha', '_agrima', '_anuga', '_boda', '_shaditiboda', '_day', '_time_zone', '_total_agrimas', '_iso_time', '_offsets', '_base_gregorian_date'

    def __new__(
        cls,
        uta: str | int | float | Decimal | Sezimal | SezimalInteger | _datetime.time | _datetime.datetime = 0,
        posha: str | int | float | Decimal | Sezimal | SezimalInteger = 0,
        agrima: str | int | float | Decimal | Sezimal | SezimalInteger = 0,
        anuga: str | int | float | Decimal | Sezimal | SezimalInteger = 0,
        boda: str | int | float | Decimal | Sezimal | SezimalInteger = 0,
        shaditiboda: str | int | float | Decimal | Sezimal | SezimalInteger = 0,
        day: str | int | float | Decimal | Sezimal | SezimalInteger = 0,
        time_zone: str | ZoneInfo = None,
        base_gregorian_date: str | _datetime.datetime | _datetime.date = None,
    ) -> Self:
        if type(uta) == str:
            if ' ' in uta and VALID_TIME_STRING.match(uta):
                uta, suffix = uta.split(' ', 1)
                time_zone = time_zone or cls._time_zone_from_suffix(suffix)

            if VALID_TIME_STRING.match(uta):
                uta, posha, agrima = uta.split(':')
            elif VALID_PARTIAL_TIME_STRING.match(uta):
                uta, posha = uta.split(':')

        elif type(uta) in (_datetime.time, _datetime.datetime):
            seconds = Decimal(str(uta.hour)) * 60 * 60
            seconds += Decimal(str(uta.minute)) * 60
            seconds += Decimal(str(uta.second))
            seconds += Decimal(str(uta.microsecond)) / 1_000_000
            days = seconds / 86400
            time_zone = time_zone or uta.tzinfo

            if base_gregorian_date is None and type(uta) == _datetime.datetime:
                base_gregorian_date = uta.replace(tzinfo=None)

            return cls.from_days(days, time_zone, base_gregorian_date)

        #
        # Rounds to the smallest unit before splitting the units,
        # so that the rounding is carried over to the larger ones
        #
        parts = []
        places = 0

        for value, exponent in (
            (day, 6), (uta, 4), (posha, 2), (agrima, 0),
            (anuga, -2), (boda, -4), (shaditiboda, -12),
        ):
            if type(value) == int and value == 0:
                continue

            value = Sezimal(value)
            scaled = int(value._integer + value._fraction, 6) * value._sign
            exponent += _UNIT_PLACES - value._precision
            parts.append((scaled, exponent))
            places = max(places, -exponent)

        units = sum(scaled * 6 ** (exponent + places) for scaled, exponent in parts)

        return cls._from_units(
            _divide_half_even(units, 6 ** places),
            time_zone, base_gregorian_date,
        )

    @classmethod
    def _from_units(cls, units: int, time_zone: str | ZoneInfo = None, base_gregorian_date: str | _datetime.datetime | _datetime.date = None) -> Self:
        #
        # The units are the smallest ones, 1 day = 6 ** 18 units,
        # as a Python’s integer, with its actual value
        #
        self = object.__new__(cls)

        day, day_units = divmod(units, _UNITS_IN_DAY)
        time, shaditiboda = divmod(day_units, 6 ** 8)
        time, boda = divmod(time, 36)
        time, anuga = divmod(time, 36)
        time, agrima = divmod(time, 36)
        uta, posha = divmod(time, 36)

        self._day = SezimalInteger._from_int(day)
        self._uta = SezimalInteger._from_int(uta)
        self._posha = SezimalInteger._from_int(posha)
        self._agrima = SezimalInteger._from_int(agrima)
        self._anuga = SezimalInteger._from_int(anuga)
        self._boda = SezimalInteger._from_int(boda)
        self._shaditiboda = Sezimal._from_scaled(shaditiboda)

        #
        # Only the places actually used
        #
        places = _UNIT_PLACES if shaditiboda else 4 if boda else 2 if anuga else 0

        self._total_agrimas = Sezimal._from_scaled(units // 6 ** (_UNIT_PLACES - places), places)

        if not time_zone:
            time_zone = system_time_zone()
        elif type(time_zone) == ZoneInfo:
            time_zone = str(time_zone)

        self._time_zone = time_zone

        #
        # Rounds to the nearest microsecond, without going over to the next day
        #
        total_microsseconds = min(
            _divide_half_even(day_units * _MICROSECONDS_IN_DAY, _UNITS_IN_DAY),
            _MICROSECONDS_IN_DAY - 1,
        )

        total_seconds, microssecond = divmod(total_microsseconds, 1_000_000)
        total_minutes, second = divmod(total_seconds, 60)
        hour, minute = divmod(total_minutes, 60)

        self._iso_time = _datetime.time(hour, minute, second, microssecond, tzinfo=ZoneInfo(time_zone))
        self._set_base_gregorian_date(base_gregorian_date)

        return self

    @property
    def _units(self) -> int:
        total = self._total_agrimas
        units = int(total._integer + total._fraction, 6) * total._sign

        return units * 6 ** (_UNIT_PLACES - total._precision)

    @staticmethod
    def _time_zone_from_suffix(suffix: str) -> str:
        name = suffix.split()[0] if suffix.strip() else ''

        if not name:
            return None

        if name[0] in '+-':
            if name[1:].replace(':', '').strip('0') == '':
                return 'UTC'

            raise ValueError(f'The offset {name} does not identify a time zone; please inform the time_zone argument')

        return name

    def _set_base_gregorian_date(self, base_gregorian_date: str | _datetime.datetime | _datetime.date = None):
        #
        # The base date determines which offset applies, regarding DST;
        # without it, the current offset is used
        #
        if base_gregorian_date is not None and not isinstance(base_gregorian_date, _datetime.datetime):
            base_gregorian_date = _datetime.datetime.combine(
                _datetime.date.fromisoformat(str(base_gregorian_date)),
                self._iso_time.replace(tzinfo=None),
            )

        self._base_gregorian_date = base_gregorian_date
        self._offsets = None

        if base_gregorian_date is None:
            self._offsets = tz_agrimas_offset(self._time_zone)

        if base_gregorian_date is not None:
            self._iso_time = self._iso_time.replace(fold=base_gregorian_date.fold)

    #
    # The offsets are only calculated when needed
    #
    @property
    def _time_zone_offset(self) -> Sezimal:
        if self._offsets is None:
            self._offsets = tz_agrimas_offset(self._time_zone, self._base_gregorian_date)

        return self._offsets[0]

    @property
    def _dst_offset(self) -> Sezimal:
        if self._offsets is None:
            self._offsets = tz_agrimas_offset(self._time_zone, self._base_gregorian_date)

        return self._offsets[1]

    @property
    def _time_zone_spm_offset(self) -> Sezimal:
        return self._time_zone_offset - SPM_OFFSET_AGRIMAS

    @property
    def _dst_spm_offset(self) -> Sezimal:
        return self._dst_offset - SPM_OFFSET_AGRIMAS

    def _with_base_gregorian_date(self, base_gregorian_date: _datetime.datetime) -> Self:
        if self._base_gregorian_date is not None \
            and self._base_gregorian_date == base_gregorian_date \
            and self._base_gregorian_date.fold == base_gregorian_date.fold:
            return self

        res = object.__new__(type(self))

        for slot in SezimalTime.__slots__:
            setattr(res, slot, getattr(self, slot))

        res._set_base_gregorian_date(base_gregorian_date)

        return res

    @property
    def day(self) -> SezimalInteger:
        return self._day

    @property
    def uta(self) -> SezimalInteger:
        return self._uta

    @property
    def posha(self) -> SezimalInteger:
        return self._posha

    @property
    def agrima(self) -> SezimalInteger:
        return self._agrima

    @property
    def anuga(self) -> SezimalInteger:
        return self._anuga

    @property
    def boda(self) -> SezimalInteger:
        return self._boda

    @property
    def shaditiboda(self) -> Sezimal:
        return self._shaditiboda

    @property
    def time_zone(self) -> str:
        return self._time_zone

    @property
    def is_dst(self) -> bool:
        return self._dst_offset != 0

    @property
    def iso_time(self):
        return self._iso_time

    @property
    def iso_hour(self) -> int:
        return self._iso_time.hour

    @property
    def iso_minute(self) -> int:
        return self._iso_time.minute

    @property
    def iso_second(self) -> int:
        return self._iso_time.second

    @property
    def iso_microsecond(self) -> int:
        return self._iso_time.microsecond

    @property
    def as_agrimas(self) -> Sezimal:
        return self._total_agrimas

    @property
    def as_seconds(self) -> Decimal:
        seconds = sezimal_to_decimal_unit(self.as_agrimas, 'agm', 's')
        return seconds.decimal

    def __repr__(self) -> str:
        return f"SezimalTime(uta={self.uta}, posha={self.posha}, agrima={self.agrima}, anuga={self.anuga}, boda={self.boda}, shaditiboda={self.shaditiboda}, day={self.day}, time_zone={self.time_zone}) - {self.iso_time.__repr__()}"

    def __str__(self) -> str:
        res = self.format(f'#*d #u:#p:#a.#n#b#x #t #V')
        return res.strip()

    @classmethod
    def now(cls, time_zone: str = None) -> Self:
        if not time_zone:
            time_zone = system_time_zone()

        t = _datetime.datetime.now(ZoneInfo(time_zone))

        return cls(t, time_zone=time_zone)

    def at_time_zone(self, time_zone: str = 'UTC') -> Self:
        if not time_zone:
            time_zone = 'UTC'

        if self.time_zone == time_zone:
            return self

        utc_agrimas = self.as_agrimas - self._time_zone_offset # - self._dst_offset
        base_date = self._base_gregorian_date

        if base_date is not None:
            base_date = base_date.replace(tzinfo=ZoneInfo(self.time_zone))
            base_date = base_date.astimezone(ZoneInfo(str(time_zone))).replace(tzinfo=None)

        tz_offset, dst_offset = tz_agrimas_offset(time_zone, base_date)
        tz_agrimas = utc_agrimas + tz_offset # + dst_offset

        return SezimalTime(agrima=tz_agrimas, time_zone=time_zone, base_gregorian_date=base_date)

    def _apply_number_format(self, token: str, value_name: str, size: int | SezimalInteger = None, locale: SezimalLocale = None, from_decimal: bool = False) -> str:
        value = getattr(self, value_name, 0)

        if from_decimal:
            value = Decimal(str(value))

        if '*' in token and (not value):
            return ''

        if '99' in token:
            decimal_time = self.decimal_time

            if token in ('#99u', '#99?u'):
                value = decimal_time[0]
            elif token in ('#99p', '#99?p'):
                value = decimal_time[1]
            elif token in ('#99a', '#99?a'):
                value = decimal_time[2]

            if size and '-' not in token:
                value = value.zfill(int(SezimalInteger(size)))

            if '?' in token:
                value = locale.digit_replace(value)

        elif '↋↋' in token:
            dozenal_time = self.dozenal_time

            if token in ('#↋↋u', '#↋↋?u'):
                value = dozenal_time[0]
            elif token in ('#↋↋p', '#↋↋?p'):
                value = dozenal_time[1]
            elif token in ('#↋↋a', '#↋↋?a'):
                value = dozenal_time[2]

            if size and '-' not in token:
                value = value.zfill(int(SezimalInteger(size)))

            if '?' in token:
                value = locale.digit_replace(value)

        elif '@' in token or 'Z' in token:
            if from_decimal:
                value = SezimalInteger(value)

            value = str(value)

            if size and '-' not in token:
                value = value.zfill(int(SezimalInteger(size)))

            value = sezimal_to_niftimal(value)

            if '!' in token:
                value = default_niftimal_to_niftimal_digits(value)
            elif '@' in token:
                value = default_niftimal_to_regularized_digits(value)

        else:
            if '5' in token:
                value = str(SezimalInteger(value))
            elif '9' in token:
                value = str(int(value.decimal))
            elif '↋' in token:
                value = str(DozenalInteger(value))
            else:
                value = str(value)

            if size and '-' not in token:
                value = value.zfill(int(SezimalInteger(size)))

            if '!' in token:
                value = default_to_sezimal_digits(value)

            elif '?' in token:
                value = locale.digit_replace(value)

        if locale and locale.RTL:
            value = '\N{LRI}' + value + '\N{PDI}'

        return value

    def format(self, fmt: str = None, locale: str | SezimalLocale = None, skip_strftime: bool = False) -> str:
        if not fmt:
            return fmt

        fmt = fmt.replace('##', '__HASHTAG__')

        if locale:
            if isinstance(locale, SezimalLocale):
                lang = locale.LANG
            else:
                lang = locale
                locale = sezimal_locale(lang)

        else:
            locale = DEFAULT_LOCALE
            lang = locale.LANG

        if not fmt:
            fmt = locale.TIME_FORMAT

        position = -1

        while (position := TIME_NUMBER_FORMAT_TOKENS.next_on(fmt, position)) is not None:
            regex, token, base, zero, character, value_name, \
                size, size_niftimal, size_decimal = TIME_NUMBER_FORMAT_TOKENS[position]

            if base in ['@', '@!', 'Z']:
                value = self._apply_number_format(token, value_name, size_niftimal, locale)
            elif base in ['9', '9?', '↋', '↋?', '99', '↋↋', '99?', '↋↋?']:
                value = self._apply_number_format(token, value_name, size_decimal, locale)
            else:
                value = self._apply_number_format(token, value_name, size, locale)

            if locale and locale.RTL:
                value = '\N{LRI}' + value + '\N{PDI}'

            fmt = regex.sub(value, fmt)

        has_offset = '#' in fmt and ('t' in fmt or 'ß' in fmt)

        for regex, token, base, colon in TIME_ZONE_OFFSET_FORMAT_TOKENS:
            if not has_offset:
                break

            if not regex.findall(fmt):
                continue

            tz_is_spm = 'SPM' in self.time_zone or 'Sezimal' in self.time_zone or 'Dozenal' in self.time_zone

            if 'ß' in fmt:
                if self._time_zone_spm_offset == 0:
                    sign = '+'
                    uta = '00'
                    posha = '00'
                    agrima = '00'
                    anuga = '00'

                else:
                    if self._time_zone_spm_offset > 0:
                        sign = '+'
                    else:
                        sign = '-'

                    uta = str(SezimalInteger(abs(self._time_zone_spm_offset / 10000))).zfill(4)[-2:]
                    posha = str(SezimalInteger(abs(self._time_zone_spm_offset / 100))).zfill(4)[-2:]
                    agrima = str(SezimalInteger(round(self._time_zone_spm_offset, 0))).zfill(6)[-2:]
                    anuga = str(SezimalInteger(round(self._time_zone_spm_offset * 100, 0))).zfill(8)[-2:]

            else:
                if self._time_zone_offset == 0:
                    sign = '+'
                    uta = '00'
                    posha = '00'
                    agrima = '00'
                    anuga = '00'

                else:
                    if self._time_zone_offset > 0:
                        sign = '+'
                    else:
                        sign = '-'

                    uta = str(SezimalInteger(abs(self._time_zone_offset / 10000))).zfill(4)[-2:]
                    posha = str(SezimalInteger(abs(self._time_zone_offset / 100))).zfill(4)[-2:]
                    agrima = str(SezimalInteger(round(self._time_zone_offset, 0))).zfill(6)[-2:]
                    anuga = str(SezimalInteger(round(self._time_zone_offset * 100, 0))).zfill(8)[-2:]

            if '@' in base or 'Z' in base:
                uta = locale.format_niftimal_number(
                    SezimalInteger(uta),
                    niftimal_places=0,
                    sezimal_digits='!' in base,
                    regularized_digits='@' in base,
                )
                posha = locale.format_niftimal_number(
                    SezimalInteger(posha),
                    niftimal_places=0,
                    sezimal_digits='!' in base,
                    regularized_digits='@' in base,
                )
                agrima = locale.format_niftimal_number(
                    SezimalInteger(agrima),
                    niftimal_places=0,
                    sezimal_digits='!' in base,
                    regularized_digits='@' in base,
                )
                anuga = locale.format_niftimal_number(
                    SezimalInteger(anuga),
                    niftimal_places=0,
                    sezimal_digits='!' in base,
                    regularized_digits='@' in base,
                )

            # elif '9' in base and '99' not in base:
            #     uta = locale.format_decimal_number(
            #         SezimalInteger(uta),
            #         decimal_places=0,
            #     ).zfill(2)
            #     posha = locale.format_decimal_number(
            #         SezimalInteger(posha),
            #         decimal_places=0,
            #     ).zfill(2)
            #     agrima = locale.format_decimal_number(
            #         SezimalInteger(agrima),
            #         decimal_places=0,
            #     ).zfill(2)
            #     anuga = locale.format_decimal_number(
            #         SezimalInteger(anuga),
            #         decimal_places=0,
            #     ).zfill(2)
            #
            # elif '↋' in base and '↋↋' not in base:
            #     uta = locale.format_dozenal_number(
            #         SezimalInteger(uta),
            #         dozenal_places=0,
            #     ).zfill(2)
            #     posha = locale.format_dozenal_number(
            #         SezimalInteger(posha),
            #         dozenal_places=0,
            #     ).zfill(2)
            #     agrima = locale.format_dozenal_number(
            #         SezimalInteger(agrima),
            #         dozenal_places=0,
            #     ).zfill(2)
            #     anuga = locale.format_dozenal_number(
            #         SezimalInteger(anuga),
            #         dozenal_places=0,
            #     ).zfill(2)

            # elif '99' in base:
            elif '9' in base:
                decimal_time = str(
                    round(Sezimal(f'0.{uta}{posha}{agrima}{anuga}').decimal, 8)
                ).split('.')[1]
                uta = decimal_time[0:2]
                posha = decimal_time[2:4]
                agrima = decimal_time[4:6]
                anuga = decimal_time[6:8]

            # elif '↋↋' in base:
            elif '↋' in base:
                dozenal_time = str(
                    round(Dozenal(Sezimal(f'0.{uta}{posha}{agrima}{anuga}')), 8)
                ).split('.')[1]
                uta = dozenal_time[0:2]
                posha = dozenal_time[2:4]
                agrima = dozenal_time[4:6]
                anuga = dozenal_time[6:8]

            text = f'{sign}{uta}{colon}{posha}'

            if agrima != '00':
                text += f'{colon}{agrima}'

            if anuga != '00':
                text += f'{colon}{anuga}'

            if '!' in token:
                text = default_to_sezimal_digits(text)

            elif '?' in token:
                text = locale.digit_replace(text)

            if locale and locale.RTL:
                text = '\N{LRI}' + text + '\N{PDI}'

            fmt = regex.sub(text, fmt)

        #
        # Locale’s time separator
        #
        if '#:' in fmt:
            if locale:
                fmt = fmt.replace('#:', locale.TIME_SEPARATOR)
            else:
                fmt = fmt.replace('#:', ':')

        if '#T' in fmt:
            fmt = fmt.replace('#T', self.time_zone)

        if '#&V' in fmt:
            fmt = fmt.replace('#&V', locale.DST_NAME if self.is_dst else '')

        if '#&-V' in fmt:
            fmt = fmt.replace('#&-V', ' ' + locale.DST_NAME if self.is_dst else '')

        if '#V' in fmt:
            fmt = fmt.replace('#V', locale.DST_SHORT_NAME if self.is_dst else '')

        if '#-V' in fmt:
            fmt = fmt.replace('#-V', ' ' + locale.DST_SHORT_NAME if self.is_dst else '')

        if '#@V' in fmt:
            fmt = fmt.replace('#@V', locale.DST_EMOJI if self.is_dst else '')

        if '#@-V' in fmt:
            fmt = fmt.replace('#@-V', ' ' + locale.DST_EMOJI if self.is_dst else '')

        for base, integer, fraction in DAY_FRACTION_FORMAT_TOKEN.findall(fmt):
            regex = re.compile(fr'#{base}{integer}\.{fraction}fD')

            as_days = self.as_days

            while as_days < 0:
                as_days += 1

            while as_days >= 1:
                as_days -= 1

            if base in ['@', '@!', 'Z', 'Z?']:
                integer = SezimalInteger(niftimal_to_sezimal(integer))
                fraction = SezimalInteger(niftimal_to_sezimal(fraction))

                text = locale.format_niftimal_number(
                    as_days * (SezimalInteger('100') ** integer),
                    niftimal_places=fraction,
                    sezimal_digits='!' in base,
                    sezimal_punctuation='!' in base,
                    regularized_digits='@' in base,
                )

            elif base in ['9', '9?']:
                integer = SezimalInteger(decimal_to_sezimal(integer))
                fraction = SezimalInteger(decimal_to_sezimal(fraction))

                as_days *= SezimalInteger('14') ** integer
                as_days = round(as_days.decimal, int(fraction))

                text = locale.format_decimal_number(
                    as_days,
                    decimal_places=fraction,
                    native_digits='?' in base
                )

            elif base in ['↋', '↋?']:
                integer = SezimalInteger(dozenal_to_sezimal(integer))
                fraction = SezimalInteger(dozenal_to_sezimal(fraction))

                as_days *= SezimalInteger('20') ** integer
                as_days = round(Dozenal(as_days), int(fraction))

                text = locale.format_dozenal_number(
                    as_days,
                    dozenal_places=fraction,
                    native_digits='?' in base
                )

            else:
                integer = SezimalInteger(integer)
                fraction = SezimalInteger(fraction)

                as_days *= SezimalInteger('10') ** integer
                as_days = round(as_days, int(fraction))

                text = locale.format_number(
                    as_days,
                    sezimal_places=fraction,
                    sezimal_digits='!' in base,
                    sezimal_punctuation='!' in base,
                    native_digits='?' in base
                )

            fmt = regex.sub(text, fmt)

        fmt = fmt.replace('__HASHTAG__', '#')

        #
        # Some very basic formatting for ISO time
        #
        if '%' in fmt:
            fmt = fmt.replace('%%', '___PERCENT___')

            position = -1

            while (position := ISO_TIME_NUMBER_FORMAT_TOKENS.next_on(fmt, position)) is not None:
                regex, token, base, zero, character, value_name, \
                    size_decimal, size_niftimal, size_sezimal = ISO_TIME_NUMBER_FORMAT_TOKENS[position]

                if base in ['@', '@!', 'Z']:
                    value = self._apply_number_format(token, value_name, size_niftimal, locale, from_decimal=True)
                elif base in ['', '?', '↋', '↋?']:
                    value = self._apply_number_format(token, value_name, size_decimal, locale, from_decimal=True)
                else:
                    value = self._apply_number_format(token, value_name, size_sezimal, locale, from_decimal=True)

                if locale and locale.RTL:
                    value = '\N{LRI}' + value + '\N{PDI}'

                fmt = regex.sub(value, fmt)

            if '%z' in fmt or '%5z' in fmt or '%↋z' in fmt \
                or '%:z' in fmt or '%5:z' in fmt or '%↋:z' in fmt \
                or '%ß' in fmt or '%5ß' in fmt or '%↋ß' in fmt \
                or '%:ß' in fmt or '%5:ß' in fmt or '%↋:ß' in fmt:

                if 'z' in fmt and self._time_zone_offset == 0:
                    if locale and locale.RTL:
                        fmt = fmt.replace('%z', '\N{LRI}+0000\N{PDI}')
                        fmt = fmt.replace('%5z', '\N{LRI}+0000\N{PDI}')
                        fmt = fmt.replace('%↋z', '\N{LRI}+0000\N{PDI}')
                        fmt = fmt.replace('%:z', '\N{LRI}+00:00\N{PDI}')
                        fmt = fmt.replace('%:5z', '\N{LRI}+00:00\N{PDI}')
                        fmt = fmt.replace('%:↋z', '\N{LRI}+00:00\N{PDI}')
                    else:
                        fmt = fmt.replace('%z', '+0000')
                        fmt = fmt.replace('%5z', '+0000')
                        fmt = fmt.replace('%↋z', '+0000')
                        fmt = fmt.replace('%:z', '+00:00')
                        fmt = fmt.replace('%5:z', '+00:00')
                        fmt = fmt.replace('%↋:z', '+00:00')

                elif 'ß' in fmt and self._time_zone_spm_offset == 0:
                    if locale and locale.RTL:
                        fmt = fmt.replace('%ß', '\N{LRI}+0000\N{PDI}')
                        fmt = fmt.replace('%5ß', '\N{LRI}+0000\N{PDI}')
                        fmt = fmt.replace('%↋ß', '\N{LRI}+0000\N{PDI}')
                        fmt = fmt.replace('%:ß', '\N{LRI}+00:00\N{PDI}')
                        fmt = fmt.replace('%:5ß', '\N{LRI}+00:00\N{PDI}')
                        fmt = fmt.replace('%:↋ß', '\N{LRI}+00:00\N{PDI}')
                    else:
                        fmt = fmt.replace('%ß', '+0000')
                        fmt = fmt.replace('%5ß', '+0000')
                        fmt = fmt.replace('%↋ß', '+0000')
                        fmt = fmt.replace('%:ß', '+00:00')
                        fmt = fmt.replace('%5:ß', '+00:00')
                        fmt = fmt.replace('%↋:ß', '+00:00')

                else:
                    if 'z' in fmt:
                        tzo = (abs(self._time_zone_offset) / 1_000_000).decimal

                        if self._time_zone_offset >= 0:
                            text = '+'
                        else:
                            text = '-'
                    else:
                        tzo = (abs(self._time_zone_spm_offset) / 1_000_000).decimal

                        if self._time_zone_spm_offset >= 0:
                            text = '+'
                        else:
                            text = '-'

                    tzo_minute, tzo_second = divmod(int(round(tzo * 86_400)), 60)
                    tzo_hour, tzo_minute = divmod(tzo_minute, 60)

                    if '%5' in fmt:
                        text += str(SezimalInteger(Decimal(tzo_hour))).zfill(2)

                        if ':' in fmt:
                            text += ':'

                        text += str(SezimalInteger(Decimal(tzo_minute))).zfill(3)

                        if tzo_second > 0:
                            if ':' in fmt:
                                text += ':'

                            text += str(SezimalInteger(Decimal(tzo_second))).zfill(3)

                        if locale and locale.RTL:
                            text = '\N{LRI}' + text + '\N{PDI}'

                        if 'z' in fmt:
                            if ':' in fmt:
                                fmt = fmt.replace('%5:z', text)
                            else:
                                fmt = fmt.replace('%5z', text)
                        else:
                            if ':' in fmt:
                                fmt = fmt.replace('%5:ß', text)
                            else:
                                fmt = fmt.replace('%5ß', text)

                    elif '%↋' in fmt:
                        text += str(DozenalInteger(Decimal(tzo_hour))).zfill(2)

                        if ':' in fmt:
                            text += ':'

                        text += str(DozenalInteger(Decimal(tzo_minute))).zfill(2)

                        if tzo_second > 0:
                            if ':' in fmt:
                                text += ':'

                            text += str(DozenalInteger(Decimal(tzo_second))).zfill(2)

                        if locale and locale.RTL:
                            text = '\N{LRI}' + text + '\N{PDI}'

                        if 'z' in fmt:
                            if ':' in fmt:
                                fmt = fmt.replace('%↋:z', text)
                            else:
                                fmt = fmt.replace('%↋z', text)
                        else:
                            if ':' in fmt:
                                fmt = fmt.replace('%↋:ß', text)
                            else:
                                fmt = fmt.replace('%↋ß', text)

                    else:
                        text += str(tzo_hour).zfill(2)

                        if ':' in fmt:
                            text += ':'

                        text += str(tzo_minute).zfill(2)

                        if tzo_second > 0:
                            if ':' in fmt:
                                text += ':'

                            text += str(tzo_second).zfill(2)

                        if locale and locale.RTL:
                            text = '\N{LRI}' + text + '\N{PDI}'

                        if 'z' in fmt:
                            if ':' in fmt:
                                fmt = fmt.replace('%:z', text)
                            else:
                                fmt = fmt.replace('%z', text)
                        else:
                            if ':' in fmt:
                                fmt = fmt.replace('%:ß', text)
                            else:
                                fmt = fmt.replace('%ß', text)

            if '%Z' in fmt:
                fmt = fmt.replace('%Z', self.time_zone)

            if '%P' in fmt:
                if self.uta < 30:
                    fmt = fmt.replace('%P', locale.lower(locale.AM))
                else:
                    fmt = fmt.replace('%P', locale.lower(locale.PM))

            if '%p' in fmt:
                if self.uta < 30:
                    fmt = fmt.replace('%p', locale.upper(locale.AM))
                else:
                    fmt = fmt.replace('%p', locale.upper(locale.PM))

            fmt = fmt.replace('___PERCENT___', '%')

        if skip_strftime:
            return fmt

        return self.iso_time.strftime(fmt)

    def strftime(self, fmt: str) -> str:
        return self.format(fmt)

    @property
    def julian_day(self) -> Sezimal:
        total_agrimas = self.as_agrimas

        if self.time_zone:
            total_agrimas -= self._time_zone_offset # + self._dst_offset

        jd = total_agrimas / 1_000_000

        return jd

    @property
    def mars_sol(self) -> Sezimal:
        return mars_sol(self.julian_day)

    @property
    def as_days(self) -> Sezimal:
        return self.as_agrimas / 1_000_000

    @classmethod
    def from_days(cls, days: Sezimal, time_zone: str | ZoneInfo = None, base_gregorian_date: str | _datetime.datetime | _datetime.date = None) -> Self:
        agrimas = Sezimal(days) * 1_000_000
        return cls(agrima=agrimas, time_zone=time_zone, base_gregorian_date=base_gregorian_date)

    @classmethod
    def from_hour_minute_second(cls, hour: int | Decimal = 0, minute: int | Decimal = 0, second: int | Decimal = 0, time_zone: str | ZoneInfo = None) -> Self:
        days = Decimal(str(hour)) / 24
        days += Decimal(str(minute)) / 60 / 24
        days += Decimal(str(second)) / 60 / 60 / 24
        return cls.from_days(days, time_zone)

    def replace(self,
        uta: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        posha: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        agrima: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        anuga: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        boda: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        shaditiboda: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        day: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        time_zone: str | ZoneInfo = None,
    ) -> Self:
        if uta is None:
            uta = self._uta

        if posha is None:
            posha = self._posha

        if agrima is None:
            agrima = self._agrima

        if anuga is None:
            anuga = self._anuga

        if boda is None:
            boda = self._boda

        if shaditiboda is None:
            shaditiboda = self._shaditiboda

        if day is None:
            day = self._day

        if time_zone is None:
            time_zone = self._time_zone

        base_date = self._base_gregorian_date

        if base_date is not None:
            base_date = base_date.date()

        return type(self)(uta, posha, agrima, anuga, boda, shaditiboda, day, time_zone, base_date)

    @property
    def _day_fraction(self) -> Decimal:
        return (self.as_days - self.day).decimal

    @property
    def dozenal_time(self) -> tuple[str, str, str]:
        dt = sezimal_to_dozenal(Decimal(f'{self._day_fraction:f}')).partition('.')[2][:6].ljust(6, '0')

        dozenal_uta = dt[0:2]
        dozenal_posha = dt[2:4]
        dozenal_agrima = dt[4:6]

        return dozenal_uta, dozenal_posha, dozenal_agrima

    @property
    def decimal_time(self) -> tuple[str, str, str]:
        dt = f'{self._day_fraction:f}'.partition('.')[2][:6].ljust(6, '0')

        decimal_uta = dt[0:2]
        decimal_posha = dt[2:4]
        decimal_agrima = dt[4:6]

        return decimal_uta, decimal_posha, decimal_agrima
