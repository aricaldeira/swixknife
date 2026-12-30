#
# DAY COUNT CALENDAR - DCC
#
# Year starts roughly at the week of the March Equinox
#

from ..sezimal import Sezimal, SezimalInteger, SezimalFraction
from .sezimal_functions import _to_int


#
# The leap epoch is corresponding to dates:
#
# DCC+212_014-00-00 00:00:00:00 NT
#
# ISO+1738-03-20 03:13:45 UTC
# SYM+212_014-03-30 04:50:21:30 UTC
# rata die 21_333_305.045_021_30 634_505.134_548_6..1_d
# julian day 122_255_025.345_021_30 = 2_355_929.634_548_6..1_d
#
# LEAP_EPOCH_TIME = Sezimal('21_333_305.045_021_30')  # 634_505.134_548_6..1_d
# LEAP_EPOCH_TIME = Sezimal('21_333_305.1')  # 634_505.1..6_d
LEAP_EPOCH_TIME = Sezimal('21_333_305')  # 634_505.134_548_6..1_d
LEAP_EPOCH = Sezimal('21_333_305')  # 634_505.134_548_6..1_d

#
# The Holocene epoch adjusts the year counting
#
HOLOCENE_EPOCH = SezimalInteger('212_014')  # 17_506_d

#
# Considering the Holocene epoch,
# the actual epoch of the calendar is:
#
# DCC+000_000-00-00
#
# ISO −15_552-03-25
# SYM−000_000-03-25
# rata die -321_430_432 -5_680_532_d
# julian day -220_505_111.3 = -3_959_107.5_d
#

# CYCLE_YEAR_AJUST = SezimalInteger('200_000')  # 15_552_d
# CYCLE_FACTOR = SezimalInteger('420')  # 156_d
CYCLE_FACTOR = SezimalInteger('504')  # 184_d

YEARS_IN_FULL_CYCLE = SezimalInteger('1205')  # 293_d
SHORT_YEARS_IN_FULL_CYCLE = SezimalInteger('101')  # 37_d
DAYS_IN_FULL_CYCLE = SezimalInteger('2_143_240')  # 107_016_d

YEARS_IN_SUB_CYCLE = SezimalInteger('235')  # 95_d
DAYS_IN_SUB_CYCLE = SezimalInteger('424_350')  # 34_698_d

YEARS_IN_CYCLE = SezimalInteger('12')  # 8_d
DAYS_IN_CYCLE = SezimalInteger('21_310')  # 2922_d

DAYS_IN_LONG_YEAR = SezimalInteger('1410')  # 366_d
DAYS_IN_SHORT_YEAR = SezimalInteger('1400')  # 360_d


#
# The calculations are done with Python’s integers, with their actual values
#
_LEAP_EPOCH = int(LEAP_EPOCH)
_HOLOCENE_EPOCH = int(HOLOCENE_EPOCH)


def is_unleap(year: SezimalInteger) -> bool:
    return (37 * int(SezimalInteger(year)) + 184) % 293 < 37


def is_long_year(year: SezimalInteger) -> bool:
    return not is_unleap(year)


def is_short_year(year: SezimalInteger) -> bool:
    return is_unleap(year)


def _ordinal_to_year_and_day_in_year(ordinal_date: int) -> tuple[int, int]:
    full_cycles, days = divmod(ordinal_date - _LEAP_EPOCH, 107_016)
    sub_cycles, days = divmod(days, 34_698)
    cycles, days = divmod(days, 2_922)

    year = full_cycles * 293 + sub_cycles * 95 + cycles * 8

    #
    # The first year of each cycle is always short,
    # the remaining years are always long
    #
    if days >= 360:
        long_years, days = divmod(days - 360, 366)
        year += 1 + long_years

    return year + _HOLOCENE_EPOCH, days


def _year_to_ordinal_first_day(year: int) -> int:
    full_cycles, years = divmod(year - _HOLOCENE_EPOCH, 293)
    sub_cycles, years = divmod(years, 95)
    cycles, years = divmod(years, 8)

    ordinal_date = full_cycles * 107_016 + sub_cycles * 34_698 + cycles * 2_922

    #
    # The first year of the cycle is always short
    #
    if years:
        ordinal_date += 360 + (years - 1) * 366

    return ordinal_date + _LEAP_EPOCH


def ordinal_date_to_year_month_day(ordinal_date: SezimalInteger | Sezimal) -> (SezimalInteger, SezimalInteger, SezimalInteger, SezimalInteger, SezimalInteger, SezimalInteger):
    #
    # The time of the day makes no difference
    #
    year, day_in_year = _ordinal_to_year_and_day_in_year(_to_int(ordinal_date))
    month, day = divmod(day_in_year, 36)

    return (
        SezimalInteger._from_int(year),
        Sezimal._from_scaled(month),
        Sezimal._from_scaled(day),
        SezimalInteger._from_int(day_in_year),
        Sezimal._from_scaled(day_in_year // 6),
        Sezimal._from_scaled(day % 6),
    )


def year_month_day_to_ordinal_date(year, month, day) -> SezimalInteger | Sezimal:
    ordinal_date = _year_to_ordinal_first_day(int(SezimalInteger(year)))
    ordinal_date += int(SezimalInteger(month)) * 36

    return Sezimal._from_scaled(ordinal_date) + day


def year_week_weekday_to_ordinal_date(year, week, weekday) -> SezimalInteger:
    ordinal_date = _year_to_ordinal_first_day(int(SezimalInteger(year)))
    ordinal_date += int(SezimalInteger(week)) * 6
    ordinal_date += int(SezimalInteger(weekday))

    return SezimalInteger._from_int(ordinal_date)


def mean_tropical_year(date):
    century = date.julian_day - Sezimal('124_313_424.3')
    century /= Sezimal('441_033')
    century = SezimalFraction(century)
    mty = SezimalFraction('1_300_354_300_031_234_215 / 520_000_000_000_000')
    mty -= century * SezimalFraction('142_003_005_341 / 1_000_000_000_000_000_000')
    mty -= (century ** 2) * SezimalFraction('310_131 / 200_000_000_000_000_000')
    mty += (century ** 3) * SezimalFraction('1311 / 2_400_000_000_000_000')
    return mty
