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

__all__ = ('SezimalDateTime',)

from typing import TypeVar

Self = TypeVar('Self', bound='SezimalDate')

import datetime as _datetime
import time as _time
from zoneinfo import ZoneInfo

from decimal import Decimal

from .date import SezimalDate
from ..units import sezimal_to_decimal_unit
from .time import SezimalTime
from ..sezimal import Sezimal, SezimalInteger, SezimalFraction
from ..localization import sezimal_locale, DEFAULT_LOCALE, SezimalLocale
from .sezimal_functions import *
from .time import _UNITS_IN_DAY, _MICROSECONDS_IN_DAY, _divide_half_even


class SezimalDateTime:
    __slots__ = '_date', '_time', '_iso_date_time'

    def __new__(
        cls,
        year: str | int | float | Decimal | Sezimal | SezimalInteger | _datetime.date | _datetime.datetime | SezimalDate,
        month: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        day: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        uta: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalTime = None,
        posha: str | int | float | Decimal | Sezimal | SezimalInteger = 0,
        agrima: str | int | float | Decimal | Sezimal | SezimalInteger = 0,
        anuga: str | int | float | Decimal | Sezimal | SezimalInteger = 0,
        boda: str | int | float | Decimal | Sezimal | SezimalInteger = 0,
        shaditiboda: str | int | float | Decimal | Sezimal | SezimalInteger = 0,
        time_zone: str | ZoneInfo = None,
        ) -> Self:
        if isinstance(year, SezimalDateTime):
            if uta is None and not (posha or agrima or anuga or boda or shaditiboda):
                #
                # The same moment, on the time zone asked for, if any
                #
                if time_zone and str(time_zone) != str(year.time_zone):
                    return year.at_time_zone(time_zone)

                self = object.__new__(cls)
                self._date = year._date
                self._time = year._time
                self._iso_date_time = year._iso_date_time

                return self

            #
            # Only the date, with the time informed
            #
            year = year.date

        if uta is None:
            uta = 0

        self = object.__new__(cls)

        if type(year) == SezimalDate:
            self._date = year
        elif type(year) == _datetime.date:
            self._date = SezimalDate(year)
        elif type(year) == _datetime.datetime:
            if year.tzinfo:
                time_zone = str(year.tzinfo)

                #
                # ZoneInfo doesn’t work well
                # with purelly numeric offset time zones:
                # UTC[+-]9999
                # So we try to convert them to Etc/GMT[+-] with a simplified offset
                #
                # if 'Natural/' in time_zone:
                #     if 'UTC+' in time_zone:
                #         time_zone = time_zone.replace('UTC+', 'Etc/GMT+')[0:10]
                #         time_zone = time_zone.replace('+0', '+')
                #
                #     elif 'UTC-' in time_zone:
                #         time_zone = time_zone.replace('UTC-', 'Etc/GMT-')[0:10]
                #         time_zone = time_zone.replace('-0', '-')

                return cls.from_timestamp(year.timestamp(), time_zone=time_zone)

            return cls.from_timestamp(year.timestamp(), time_zone)

        elif type(year) == str:
            if VALID_DATE_TIME_STRING.match(year):
                year, uta, *suffix = re.sub(r'^([^ T]+)T', r'\1 ', year.strip()).split(' ')

                if suffix:
                    #
                    # A time zone name on the string has precedence;
                    # an offset can’t identify a time zone, except for UTC
                    #
                    if suffix[0][:1] not in ('+', '-'):
                        time_zone = suffix[0]
                    elif not time_zone:
                        time_zone = SezimalTime._time_zone_from_suffix(suffix[0])

                date = SezimalDate(year)
                time = SezimalTime(uta, time_zone=time_zone)
                return cls.combine(date, time, time_zone)

            elif VALID_DATE_PARTIAL_TIME_STRING.match(year):
                year, uta = re.sub(r'^([^ T]+)T', r'\1 ', year.strip()).split(' ')
                date = SezimalDate(year)
                time = SezimalTime(uta, time_zone=time_zone)
                return cls.combine(date, time, time_zone)

            elif VALID_DATE_STRING.match(year):
                self._date = SezimalDate(year)

            else:
                self._date = SezimalDate(year=year, month=month, day=day)

        else:
            self._date = SezimalDate(year=year, month=month, day=day)

        if type(uta) == SezimalTime:
            self._time = uta
            time_zone = self._time.time_zone
        else:
            self._time = SezimalTime(uta=uta, posha=posha, agrima=agrima, anuga=anuga, boda=boda, shaditiboda=shaditiboda, day=0, time_zone=time_zone)

        if type(self._date.gregorian_date) == _datetime.date:
            #
            # The time zone offset has to be the one in effect on this date
            #
            self._time = self._time._with_base_gregorian_date(
                _datetime.datetime.combine(self._date.gregorian_date, self._time.iso_time.replace(tzinfo=None))
            )

            if time_zone:
                self._iso_date_time = _datetime.datetime.combine(self._date.gregorian_date, self._time.iso_time, ZoneInfo(self.time_zone))
            else:
                self._iso_date_time = _datetime.datetime.combine(self._date.gregorian_date, self._time.iso_time)

        else:
            self._iso_date_time = (
                self._date.gregorian_year,
                self._date.gregorian_month,
                self._date.gregorian_day,
                self._time.iso_hour,
                self._time.iso_minute,
                self._time.iso_second,
                self._time.iso_microsecond,
                self._time._iso_time.tzinfo,
            )

        return self

    def __repr__(self) -> str:
        return f'{self.__class__.__qualname__}(year={self.year.formatted_number}, month={self.month}, day={self.day}, uta={self.uta}, posha={self.posha}, agrima={self.agrima}, anuga={self.anuga}, boda={self.boda}, shaditiboda={self.shaditiboda}, time_zone={self.time_zone})'

    @property
    def gregorian_date(self):
        return self._date._gregorian_date

    def ctime(self):
        return self._date.ctime()

    def __format__(self, fmt):
        if not isinstance(fmt, str):
            raise TypeError("must be str, not %s" % type(fmt).__name__)
        if len(fmt) != 0:
            return self.format(fmt)
        return str(self)

    def isoformat(self) -> str:
        return self.format(f'#y-#m-#d #u:#p:#a.#n#b#x #T')

    __str__ = isoformat

    @property
    def year(self) -> SezimalInteger:
        return self._date._year

    @property
    def month(self) -> SezimalInteger:
        return self._date._month

    @property
    def day(self) -> SezimalInteger:
        return self._date._day

    @property
    def is_leap(self) -> bool:
        return self._date.is_leap

    @property
    def is_long_month(self) -> bool:
        return self._date.is_long_month

    @property
    def weekday(self) -> SezimalInteger:
        return self._date._weekday

    @property
    def week_in_month(self) -> SezimalInteger:
        return self._date.week_in_month

    @property
    def day_in_year(self) -> SezimalInteger:
        return self._date._day_in_year

    @property
    def week_in_year(self) -> SezimalInteger:
        return self._date._week_in_year

    @property
    def quarter(self) -> SezimalInteger:
        return self._date._quarter

    @property
    def day_in_quarter(self) -> SezimalInteger:
        return self._date._day_in_quarter

    @property
    def week_in_quarter(self) -> SezimalInteger:
        return self._date._week_in_quarter

    @property
    def month_in_quarter(self) -> SezimalInteger:
        return self._date._month_in_quarter

    @property
    def weekday_name(self) -> str:
        return self._date.weekday_name

    @property
    def weekday_abbreviated_name(self) -> str:
        return self._date.weekday_abbreviated_name

    @property
    def month_name(self) -> str:
        return self._date.month_name

    @property
    def month_abbreviated_name(self) -> str:
        return self._date.month_abbreviated_name

    @property
    def era_name(self) -> str:
        return self._date.era_name

    @property
    def day_ordinal_suffix(self) -> str:
        return self._date.day_ordinal_suffix

    @property
    def gregorian_year(self) -> int:
        return self._date.gregorian_year

    @property
    def gregorian_month(self) -> int:
        return self._date.gregorian_month

    @property
    def gregorian_day(self) -> int:
        return self._date.gregorian_day

    @property
    def gregorian_is_leap(self) -> bool:
        return self._date.gregorian_is_leap

    @property
    def gregorian_day_in_year(self) -> int:
        return self._date.gregorian_day_in_year

    @property
    def gregorian_week_in_year(self) -> int:
        return self._date.gregorian_week_in_year

    @property
    def gregorian_total_days_in_year(self) -> int:
        return self._date.gregorian_total_days_in_year

    @property
    def gregorian_isoformat(self) -> str:
        return self._date.gregorian_isoformat

    @property
    def gregorian_holocene_date(self):
        return self._date.gregorian_holocene_date

    @property
    def gregorian_holocene_year(self) -> int:
        return self._date.gregorian_holocene_year

    @property
    def gregorian_holocene_month(self) -> int:
        return self._date.gregorian_holocene_month

    @property
    def gregorian_holocene_day(self) -> int:
        return self._date.gregorian_holocene_day

    @property
    def gregorian_holocene_isoformat(self) -> str:
        return self._date.gregorian_holocene_isoformat

    @property
    def symmetric_date(self):
        return self._date.symmetric_date

    @property
    def symmetric_year(self) -> int:
        return self._date.symmetric_year

    @property
    def symmetric_month(self) -> int:
        return self._date.symmetric_month

    @property
    def symmetric_day(self) -> int:
        return self._date.symmetric_day

    @property
    def symmetric_isoformat(self) -> str:
        return self._date.symmetric_isoformat

    @property
    def symmetric_holocene_date(self):
        return self._date.symmetric_holocene_date

    @property
    def symmetric_holocene_year(self) -> int:
        return self._date.symmetric_holocene_year

    @property
    def symmetric_holocene_month(self) -> int:
        return self._date.symmetric_holocene_month

    @property
    def symmetric_holocene_day(self) -> int:
        return self._date.symmetric_holocene_day

    @property
    def symmetric_holocene_isoformat(self) -> str:
        return self._date.symmetric_holocene_isoformat

    @property
    def timetuple(self):
        return self._date.timetuple

    def toordinal(self) -> SezimalInteger:
        return self._date.toordinal()

    @property
    def ordinal_date(self) -> SezimalInteger:
        return self._date.ordinal_date

    @property
    def isocalendar(self):
        return self._date.isocalendar()

    @property
    def julian_day(self) -> Sezimal:
        if self.time_zone == 'UTC':
            return self.as_days + ISO_EPOCH_JULIAN_DAY

        return self.at_time_zone('UTC').as_days + ISO_EPOCH_JULIAN_DAY

    @property
    def mars_sol(self) -> Sezimal:
        if self.time_zone == 'UTC':
            return mars_sol(self.julian_day)

        return mars_sol(self.at_time_zone('UTC').julian_day)

    @property
    def uta(self) -> SezimalInteger:
        return self._time.uta

    @property
    def posha(self) -> SezimalInteger:
        return self._time.posha

    @property
    def agrima(self) -> SezimalInteger:
        return self._time.agrima

    @property
    def anuga(self) -> SezimalInteger:
        return self._time.anuga

    @property
    def boda(self) -> SezimalInteger:
        return self._time.boda

    @property
    def shaditiboda(self) -> Sezimal:
        return self._time.shaditiboda

    @property
    def time_zone(self) -> str:
        return self._time.time_zone

    @property
    def is_dst(self) -> bool:
        return self._time.is_dst

    @property
    def iso_time(self):
        return self._time.iso_time

    @property
    def iso_hour(self) -> int:
        return self._time.iso_hour

    @property
    def iso_minute(self) -> int:
        return self._time.iso_minute

    @property
    def iso_second(self) -> int:
        return self._time.iso_second

    @property
    def iso_microsecond(self) -> int:
        return self._time.iso_microsecond

    @property
    def as_agrimas(self) -> Sezimal:
        return self._date.as_agrimas + self._time.as_agrimas

    @property
    def as_seconds(self) -> Decimal:
        return self._date.as_seconds + self._time.as_seconds

    def format(self, fmt: str = None, locale: str | SezimalLocale = None) -> str:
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
            fmt = locale.DATE_TIME_FORMAT

        fmt = fmt.replace('##', '_|_HASHTAG_|_')
        fmt = fmt.replace('%%', '_|_PERCENT_|_')

        fmt = self._date.format(fmt, locale=locale, skip_strftime=True, time_zone=self.time_zone)
        fmt = self._time.format(fmt, locale=locale, skip_strftime=True)

        if type(self.iso_date_time) != tuple and '%' in fmt:
            fmt = self.iso_date_time.strftime(fmt)

        fmt = fmt.replace('_|_HASHTAG_|_', '#')
        fmt = fmt.replace('_|_PERCENT_|_', '%')

        return fmt

    @classmethod
    def now(cls, time_zone: str = None) -> Self:
        if not time_zone:
            time_zone = system_time_zone()

        t = _datetime.datetime.now(tz=ZoneInfo(time_zone))

        return cls(t, time_zone=time_zone)

    @classmethod
    def today(cls) -> Self:
        today = SezimalDate.today()
        return cls(year=today)

    @property
    def timestamp(self) -> float:
        #
        # POSIX timestamps are always UTC; time zone offsets are whole seconds
        #
        offset = sezimal_to_decimal_unit(self._time._time_zone_offset, 'agm', 's').decimal

        timestamp = Decimal(self._date.timestamp)
        timestamp += self._time.as_seconds
        timestamp -= round(offset)
        return float(timestamp)

    @classmethod
    def from_timestamp(cls, timestamp: int | float | Decimal | Sezimal | SezimalInteger, time_zone: str | ZoneInfo = None) -> Self:
        if type(timestamp) in (Sezimal, SezimalInteger):
            timestamp = timestamp.decimal

        if not time_zone:
            time_zone = system_time_zone()

        time_zone = str(time_zone)

        base_date = _datetime.datetime.fromtimestamp(float(timestamp), ZoneInfo('UTC')).astimezone(ZoneInfo(time_zone))
        seconds = (base_date.hour * 60 + base_date.minute) * 60 + base_date.second
        microseconds = seconds * 1_000_000 + base_date.microsecond
        units = _divide_half_even(microseconds * _UNITS_IN_DAY, _MICROSECONDS_IN_DAY)

        date = SezimalDate._from_ordinal_int(base_date.toordinal())
        time = SezimalTime._from_units(units, time_zone, base_date.replace(tzinfo=None))

        return cls(year=date, uta=time, time_zone=time_zone)

    @property
    def iso_date_time(self):
        return self._iso_date_time

    @property
    def date(self) -> SezimalDate:
        return self._date

    @property
    def time(self) -> SezimalTime:
        return self._time

    @property
    def list_weeks_in_month(self) -> [SezimalInteger]:
        return self.date.list_weeks_in_month

    def at_time_zone(self, time_zone: str | ZoneInfo = 'UTC') -> Self:
        if not time_zone:
            time_zone = 'UTC'

        if self.time_zone == str(time_zone):
            return self

        #
        # The offset has to be the one in effect at this moment on the new time zone
        #
        if type(self._iso_date_time) == _datetime.datetime and not self.time.day:
            try:
                return self._at_time_zone(str(time_zone))
            except (OverflowError, ValueError):
                pass

        if type(self._iso_date_time) == tuple and not self.time.day:
            #
            # Dates that Python doesn’t support, before year 1 or after 9_999
            #
            time_zone = str(time_zone)
            offset = SezimalTime._from_units(0, time_zone)._time_zone_offset
            offset = int(round(offset * SezimalInteger('1_000_000_000_000'), 0))
            days, units = divmod(self._utc_units + offset, _UNITS_IN_DAY)

            return self.combine(
                SezimalDate._from_ordinal_int(days),
                SezimalTime._from_units(units, time_zone),
                time_zone,
            )

        utc_agrimas = self.as_agrimas - self.time._time_zone_offset # - self._dst_offset

        if self.time.day:
            utc_agrimas -= Sezimal('1_000_000') * self.time.day

        base_date = None

        if type(self._iso_date_time) == _datetime.datetime:
            try:
                base_date = self._iso_date_time.astimezone(ZoneInfo(str(time_zone))).replace(tzinfo=None)
            except OverflowError:
                pass

        tz_offset, dst_offset = tz_agrimas_offset(time_zone, base_date)
        tz_agrimas = utc_agrimas + tz_offset # + dst_offset
        tz_days = tz_agrimas / 1_000_000
        res = SezimalDateTime.from_days(days=tz_days, time_zone=time_zone)

        if base_date is not None and base_date.fold:
            res = self.combine(res.date, res.time._with_base_gregorian_date(base_date), time_zone)

        return res

    def _at_time_zone(self, time_zone: str) -> Self:
        base_date = self._iso_date_time.astimezone(ZoneInfo(time_zone))

        #
        # 1 second = 27/50 agrimas (both decimal)
        #
        offset = base_date.utcoffset() - self._iso_date_time.utcoffset()
        offset = offset.days * 86_400 + offset.seconds
        units = self._time._units + _divide_half_even(offset * _UNITS_IN_DAY, 86_400)

        days, units = divmod(units, _UNITS_IN_DAY)
        date = SezimalDate._from_ordinal_int(int(self._date._ordinal_date) + days)
        time = SezimalTime._from_units(units, time_zone, base_date.replace(tzinfo=None))

        return self.combine(date, time, time_zone)

    @classmethod
    def combine(cls, date: SezimalDate, time: SezimalTime, time_zone: str | ZoneInfo = None) -> Self:
        return cls(year=date, uta=time, time_zone=time_zone)

    @property
    def as_days(self) -> Sezimal:
        if self._date.as_days < 0:
            return self._date.as_days - self._time.as_days
        else:
            return self._date.as_days + self._time.as_days

    # Comparisons with other dates and times

    @property
    def _utc_units(self) -> int:
        #
        # The exact moment, no matter the time zone, in units of 0.000_000_000_001 agrima (sezimal)
        #
        offset = int(round(self._time._time_zone_offset * SezimalInteger('1_000_000_000_000'), 0))

        return int(self._date._ordinal_date) * _UNITS_IN_DAY + self._time._units - offset

    def _cmp(self, other: str | _datetime.date | _datetime.datetime | SezimalDate | Self) -> int:
        """
        Returns -1, 0 or 1, or NotImplemented when they can’t be compared;

        Two SezimalDateTime are equal when they are the same moment, even on different time zones;
        against only a date, only the dates are compared
        """
        if type(other) in (SezimalDate, _datetime.date):
            this_value = int(self._date._ordinal_date)
            other_value = int(SezimalDate(other)._ordinal_date)

        elif isinstance(other, (SezimalDateTime, _datetime.datetime, str)):
            if not isinstance(other, SezimalDateTime):
                other = SezimalDateTime(other, time_zone=self.time_zone)

            this_value = self._utc_units
            other_value = other._utc_units

        else:
            return NotImplemented

        return (this_value > other_value) - (this_value < other_value)

    def __eq__(self, other: str | _datetime.date | _datetime.datetime | SezimalDate | Self) -> bool:
        res = self._cmp(other)
        return res if res is NotImplemented else res == 0

    def __le__(self, other: str | _datetime.date | _datetime.datetime | SezimalDate | Self) -> bool:
        res = self._cmp(other)
        return res if res is NotImplemented else res <= 0

    def __lt__(self, other: str | _datetime.date | _datetime.datetime | SezimalDate | Self) -> bool:
        res = self._cmp(other)
        return res if res is NotImplemented else res < 0

    def __ge__(self, other: str | _datetime.date | _datetime.datetime | SezimalDate | Self) -> bool:
        res = self._cmp(other)
        return res if res is NotImplemented else res >= 0

    def __gt__(self, other: str | _datetime.date | _datetime.datetime | SezimalDate | Self) -> bool:
        res = self._cmp(other)
        return res if res is NotImplemented else res > 0

    def __hash__(self) -> int:
        return hash(self._utc_units)

    @classmethod
    def from_days(cls, days: Sezimal, time_zone: str | ZoneInfo = None) -> Self:
        date = SezimalDate.from_days(days)
        days = abs(days)
        days -= SezimalInteger(days)
        time = SezimalTime.from_days(days, time_zone)
        return cls.combine(date, time, time_zone)

    def replace(self,
        year: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        month: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        day: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        uta: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        posha: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        agrima: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        anuga: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        boda: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        shaditiboda: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        time_zone: str | ZoneInfo = None,
    ) -> Self:
        date = self._date.replace(year, month, day)
        time = self._time.replace(uta, posha, agrima, anuga, boda, shaditiboda, time_zone=time_zone)
        return type(self).combine(date, time, time.time_zone)

    @classmethod
    def from_julian_date(cls, julian_date: str | int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction, time_zone: str | ZoneInfo = None) -> Self:
        julian_date = Sezimal(julian_date)
        ordinal_date = julian_date - ISO_EPOCH_JULIAN_DAY
        return cls.from_days(ordinal_date, time_zone)

    def previous(self,
        days: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        weeks: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        months: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        quarters: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        years: str | int | float | Decimal | Sezimal | SezimalInteger = None,
    ) -> Self:
        date = self._date.previous(days, weeks, months, quarters, years)
        return self.combine(date, self._time, self.time_zone)

    def next(self,
        days: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        weeks: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        months: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        quarters: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        years: str | int | float | Decimal | Sezimal | SezimalInteger = None,
    ) -> Self:
        date = self._date.next(days, weeks, months, quarters, years)
        return self.combine(date, self._time, self.time_zone)

    def gregorian_previous(self,
        days: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        weeks: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        months: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        quarters: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        years: str | int | float | Decimal | Sezimal | SezimalInteger = None,
    ) -> Self:
        date = self._date.gregorian_previous(days, weeks, months, quarters, years)
        return self.combine(date, self._time, self.time_zone)

    def gregorian_next(self,
        days: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        weeks: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        months: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        quarters: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        years: str | int | float | Decimal | Sezimal | SezimalInteger = None,
    ) -> Self:
        date = self._date.gregorian_next(days, weeks, months, quarters, years)
        return self.combine(date, self._time, self.time_zone)

    @property
    def week_proportion_ellapsed(self) -> Sezimal:
        return self.date.week_proportion_ellapsed

    @property
    def month_proportion_ellapsed(self) -> Sezimal:
        return self.date.month_proportion_ellapsed

    @property
    def quarter_proportion_ellapsed(self) -> Sezimal:
        return self.date.quarter_proportion_ellapsed

    @property
    def year_proportion_ellapsed(self) -> Sezimal:
        return self.date.year_proportion_ellapsed

    def hebrew_date(self, locale: SezimalLocale = None, number: bool = True, short: bool = False):
        return self._date.hebrew_date(locale, number, short)

    def hijri_date(self, locale: SezimalLocale = None, number: bool = True, short: bool = False):
        return self._date.hijri_date(locale, number, short)

    @property
    def dcc_date(self) -> (SezimalInteger, SezimalInteger, SezimalInteger):
        return self._date.dcc_date

    @property
    def dcc_year(self) -> SezimalInteger:
        return self._date.dcc_year

    @property
    def dcc_month(self) -> SezimalInteger:
        return self._date.dcc_month

    @property
    def dcc_week(self) -> SezimalInteger:
        return self._date.dcc_week

    @property
    def dcc_day(self) -> SezimalInteger:
        return self._date.dcc_day

    @property
    def dcc_day_in_year(self) -> SezimalInteger:
        return self._date.dcc_day_in_year

    @property
    def dcc_week_in_year(self) -> SezimalInteger:
        return self._date.dcc_week_in_year

    @property
    def dcc_list_weeks_in_month(self) -> [SezimalInteger]:
        return self._date.dcc_list_weeks_in_month

    @property
    def dcc_weekday(self) -> SezimalInteger:
        return self._date.dcc_weekday

    @property
    def dcc_is_short_year(self) -> bool:
        return self._date.dcc_is_short_year

    @property
    def dcc_is_long_year(self) -> bool:
        return self._date.dcc_is_long_year

    @property
    def dcc_term(self) -> SezimalInteger:
        return self._date.dcc_term

    @property
    def dcc_day_in_term(self) -> SezimalInteger:
        return self._date.dcc_day_in_term

    @property
    def dcc_week_in_term(self) -> SezimalInteger:
        return self._date.dcc_week_in_term

    @property
    def dcc_month_in_term(self) -> SezimalInteger:
        return self._date.dcc_month_in_term

    @property
    def dcc_total_days_in_year(self):
        return self._date.dcc_total_days_in_year

    @property
    def dcc_total_days_in_term(self):
        return self._date.dcc_total_days_in_term

    @property
    def dcc_total_days_in_month(self):
        return self._date.dcc_total_days_in_month

    @property
    def dcc_total_days_in_week(self):
        return self._date.dcc_total_days_in_week

    @property
    def dcc_total_weeks_in_year(self):
        return self._date.dcc_total_weeks_in_year

    @property
    def dcc_total_weeks_in_term(self):
        return self._date.dcc_total_weeks_in_term

    @property
    def dcc_total_weeks_in_month(self):
        return self._date.dcc_total_weeks_in_month

    @property
    def dcc_total_months_in_year(self):
        return self._date.dcc_total_months_in_year

    @property
    def dcc_total_months_in_term(self):
        return self._date.dcc_total_months_in_term

    @property
    def dcc_total_terms_in_year(self):
        return self._date.dcc_total_terms_in_year

    @property
    def dcc_week_proportion_ellapsed(self) -> Sezimal:
        return self._date.dcc_week_proportion_ellapsed

    @property
    def dcc_month_proportion_ellapsed(self) -> Sezimal:
        return self._date.dcc_month_proportion_ellapsed

    @property
    def dcc_term_proportion_ellapsed(self) -> Sezimal:
        return self._date.dcc_term_proportion_ellapsed

    @property
    def dcc_year_proportion_ellapsed(self) -> Sezimal:
        return self._date.dcc_year_proportion_ellapsed

    def dcc_previous(self,
        days: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        weeks: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        months: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        terms: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        years: str | int | float | Decimal | Sezimal | SezimalInteger = None,
    ) -> Self:
        date = self._date.dcc_previous(days, weeks, months, terms, years)
        return self.combine(date, self._time, self.time_zone)

    def dcc_next(self,
        days: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        weeks: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        months: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        terms: str | int | float | Decimal | Sezimal | SezimalInteger = None,
        years: str | int | float | Decimal | Sezimal | SezimalInteger = None,
    ) -> Self:
        date = self._date.dcc_next(days, weeks, months, terms, years)
        return self.combine(date, self._time, self.time_zone)
