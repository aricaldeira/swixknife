

import time as _time
import datetime as _datetime
from zoneinfo import ZoneInfo
import re
from functools import lru_cache


try:
    import tzlocal
except:
    tzlocal = None

from decimal import Decimal

from ..base import sezimal_context
from ..sezimal import Sezimal, SezimalInteger, SezimalFraction
from ..units import decimal_to_sezimal_unit
from ..functions import floor, ceil
from .gregorian_functions import gregorian_year_month_day_to_ordinal_date


VALID_DATE_STRING = re.compile(r'^[+-−]?[0-5]{6}-[0-5]{2}-[0-5]{2}$|^[+-−]?[0-5]{3}_[0-5]{3}-[0-5]{2}-[0-5]{2}$|^[+-−]?[0-5]{2}_[0-5]{4}-[0-5]{2}-[0-5]{2}$')
VALID_TIME_STRING = re.compile(r'^[0-5]{2}:[0-5]{2}:[0-5]{2}(\.[0-5]{0,12})?( .*)?$')
VALID_PARTIAL_TIME_STRING = re.compile(r'^[0-5]{2}:[0-5]{2}$')
VALID_DATE_TIME_STRING = re.compile(r'^[+-−]?[0-5]{6}-[0-5]{2}-[0-5]{2}[ T][0-5]{2}:[0-5]{2}:[0-5]{2}(\.[0-5]{0,12})?( .*)?$|^[+-−]?[0-5]{3}_[0-5]{3}-[0-5]{2}-[0-5]{2}[ T][0-5]{2}:[0-5]{2}:[0-5]{2}(\.[0-5]{0,12})?( .*)?$|^[+-−]?[0-5]{2}_[0-5]{4}-[0-5]{2}-[0-5]{2}[ T][0-5]{2}:[0-5]{2}:[0-5]{2}(\.[0-5]{0,12})?( .*)?$')
VALID_DATE_PARTIAL_TIME_STRING = re.compile(r'^[+-−]?[0-5]{6}-[0-5]{2}-[0-5]{2}[ T][0-5]{2}:[0-5]{2}$|^[+-−]?[0-5]{3}_[0-5]{3}-[0-5]{2}-[0-5]{2}[ T][0-5]{2}:[0-5]{2}$|^[+-−]?[0-5]{2}_[0-5]{4}-[0-5]{2}-[0-5]{2}[ T][0-5]{2}:[0-5]{2}$')

#
# Some expressions to validate holidays and events
# using other calendars
#
VALID_MONTH_DAY_STRING = re.compile(r'^[0-5]{2}-[0-5]{2}$')
VALID_DATE_OTHER_CALENDAR_STRING = re.compile(r'^SEZ[+-−]?[0-5]{6}-[0-5]{2}-[0-5]{2}((\-|\+|\±)(MON|TUE|WED|THU|FRI|SAT|SUN)(\_[0-5]{1,2})?)?$|^SEZ[+-−]?[0-5]{3}_[0-5]{3}-[0-5]{2}-[0-5]{2}((\-|\+|\±)(MON|TUE|WED|THU|FRI|SAT|SUN)(\_[0-5]{1,2})?)?$|^SEZ[+-−]?[0-5]{2}_[0-5]{4}-[0-5]{2}-[0-5]{2}((\-|\+|\±)(MON|TUE|WED|THU|FRI|SAT|SUN)(\_[0-5]{1,2})?)?$|^(SYM|ISO|GRE|JUL|HEB|JEW|ISR|HIJ|IRN|IND|LUN|CHR|ORT)[+-−]?[0-9]{4,5}-[0-9]{2}-[0-9]{2}((\-|\+|\±)(MON|TUE|WED|THU|FRI|SAT|SUN)(\_[0-9]{1,2})?)?$')
VALID_MONTH_DAY_OTHER_CALENDAR_STRING = re.compile(r'^SEZ[+-−][0-5]{2}-[0-5]{2}((\-|\+|\±)(MON|TUE|WED|THU|FRI|SAT|SUN)(\_[0-5]{1,2})?)?$|^(SYM|ISO|GRE|JUL|HEB|JEW|ISR|HIJ|IRN|IND|LUN|CHR|ORT)[+-−][0-9]{2}-[0-9]{2}((\-|\+|\±)(MON|TUE|WED|THU|FRI|SAT|SUN)(\_[0-9]{1,2})?)?$')
VALID_EASTER_DATE_STRING = re.compile(r'(SEZ[+-−])?(EASTER|PESACH|PASCHA|PASKHA)([+-][0-5]{1,4})?|((SYM|ISO|GRE|JUL|HEB|JEW|CHR|ORT)[+-−])?(EASTER|PESACH|PASCHA|PASKHA)([+-][0-9]{1,4})?')

#
# SPM time offset
#
SPM_OFFSET_AGRIMAS = Sezimal('10_534.3') # 1498.5_dec → 2775_dec seconds

#
# ISO Epoch
#
ISO_EPOCH = SezimalInteger('1')
ISO_EPOCH_JULIAN_DAY = Sezimal('100_521_320.3')  # 1_721_424.5_dec → 00-12-31_dec GREGORIAN

#
# Using the same Epoch as the ISO calendar,
# the implementation matches the Symmetry454 Calendar
# as created by Dr. Irv Bromberg
#
# EPOCH = ISO_EPOCH
# EPOCH_JULIAN_DAY = ISO_EPOCH_JULIAN_DAY
# ISO_YEAR_DIFF = 0
# ISO_HOLOCENE_YEAR_DIFF = 0

#
# Holocene Epoch
#
# Julian day -105_215_450.3 → -1_930_998.5_dec → -9_999-01-02_dec ISO
#
# The one day difference (actually it should be -9_999-01-01_dec ISO)
# compensates the fact that the ordinal date / Rada Die starts
# with 1, not zero
#
# EPOCH = SezimalInteger('-210_141_212')  # -3_652_424_dec
# EPOCH_JULIAN_DAY = Sezimal('-105_215_450.3')  # -1_930_998.5_dec
# ISO_YEAR_DIFF = SezimalInteger('114_144')  # 10_000_dec
# ISO_HOLOCENE_YEAR_DIFF = SezimalInteger('114_144')  # 10_000_dec

#
# Sezimal Holocene Epoch
#
# Julian day -220_511_131.3 → -3_959_551.5_dec → -15_553-01-06_dec ISO
#
# The one day difference (actually it should be -15_553-01-05_dec ISO)
# compensates the fact that the ordinal date / Rada Die starts
# with 1, not zero
#
EPOCH = SezimalInteger('-321_425_235')  # -5_680_976_dec
EPOCH_JULIAN_DAY = Sezimal('-220_503_514.3')  # -3_959_550.5_dec
ISO_YEAR_DIFF = SezimalInteger('200_000')  # 15_552_dec
ISO_HOLOCENE_YEAR_DIFF = SezimalInteger('114_144')  # 10_000_dec


#
# The epoch defined on the comments just below
# lines Sezimal year 0 with the year, on the Holocene Era,
# where the Perihelion coincides with the Northern Hemisphere
# Summer Solstice
#
# EPOCH = SezimalInteger('-202_510_230')  # -3_492_810_dec
# EPOCH_JULIAN_DAY = Sezimal('-101_544_505.3')  # -1_771_385.5_dec
# ISO_YEAR_DIFF = SezimalInteger('112_135')  # 9_563_dec
# ISO_HOLOCENE_YEAR_DIFF = SezimalInteger('112_135')  # 9_563_dec
#
# The epoch defined on the comments just below
# lines Sezimal year __1__ with the year, on the Holocene Era,
# where the Perihelion coincides with the Northern Hemisphere
# Summer Solstice
#
# EPOCH = SezimalInteger('-202_512_034')  # -3_493_174_dec
# EPOCH_JULIAN_DAY = Sezimal('-101_550_313.3')  # -1_771_749.5_dec
# ISO_YEAR_DIFF = SezimalInteger('112_134')  # 9_562_dec
# ISO_HOLOCENE_YEAR_DIFF = SezimalInteger('112_134')  # 9_562_dec
#

#
# For compatibility with Python’s original date and datetime,
# MAXYEAR has to be 1 year less, because:
#
# 314_143-20-55 (25_551-12-35_dec) SEZIMAL → 10_000-01-02_dec GREGORIAN → 210_135_405 (3_652_061_dec) ORDINAL
# 314_143-20-54 (25_551-12-34_dec) SEZIMAL → 10_000-01-01_dec GREGORIAN → 210_135_404 (3_652_060_dec) ORDINAL
#
# This is the actual maximum Python date
# 314_143-20-53 (25_551-12-33_dec) SEZIMAL →  9_999-12-31_dec GREGORIAN → 210_135_403 (3_652_059_dec) ORDINAL
#
# So we use the maximum full year we can use
# 314_142-20-44 (25_550-12-28_dec) SEZIMAL → 9_998-12-27_dec GREGORIAN → 210_133_550 (3_651_690_dec) ORDINAL
#
MIN_ISO_YEAR = ISO_YEAR_DIFF + SezimalInteger('1')
MAX_ISO_YEAR = SezimalInteger('232_332')
MINYEAR = SezimalInteger('1')
MAXYEAR = MAX_ISO_YEAR - SezimalInteger('1')
MAXORDINAL = SezimalInteger('210_133_550')


CYCLE_MEAN_YEAR = Sezimal('1_405') + (Sezimal('155') / Sezimal('1_205'))  # 365_dec + (71_dec / 293_dec)

#
# 131_230-01-04 SEZIMAL → 1_970-01-01_dec GREGORIAN → 23_225_243 (719_163_dec)
#
POSIX_EPOCH = SezimalInteger('23_225_243')
POSIX_JULIAN_DATE = Sezimal('124_151_003.3')

_LEAP_FACTOR = SezimalInteger('402')  # 146_dec
# _LEAP_FACTOR = SezimalInteger('1_005')  # 221_dec

#
# -1 is just a placeholder, so we don’t need to worry about month number 0
#
DAYS_IN_MONTH = [
    SezimalInteger('-1'),
    SezimalInteger('44'),
    SezimalInteger('55'),
    SezimalInteger('44'),
    SezimalInteger('44'),
    SezimalInteger('55'),
    SezimalInteger('44'),
    SezimalInteger('44'),
    SezimalInteger('55'),
    SezimalInteger('44'),
    SezimalInteger('44'),
    SezimalInteger('55'),
    SezimalInteger('44'),
]
DAYS_BEFORE_MONTH = [SezimalInteger('-1')]

days_before_month = SezimalInteger('0')

for days_in_month in DAYS_IN_MONTH[1:]:
    DAYS_BEFORE_MONTH.append(days_before_month)
    days_before_month += days_in_month

del days_before_month, days_in_month


#
# All the calculations below are done with Python’s integers, with their actual
# values, and converted to SezimalInteger only at the end
#
_ISO_YEAR_DIFF = int(ISO_YEAR_DIFF)
_DAYS_IN_MONTH = tuple(int(days) for days in DAYS_IN_MONTH)
_DAYS_BEFORE_MONTH = tuple(int(days) for days in DAYS_BEFORE_MONTH)


def _to_int(number: Sezimal | SezimalInteger) -> int:
    #
    # The largest integer, not greater than the number
    #
    if type(number) not in (Sezimal, SezimalInteger):
        number = Sezimal(number)

    integer = int(number)

    if number._sign < 0 and number._fraction.strip('0'):
        integer -= 1

    return integer


def _is_leap(year: int) -> bool:
    if year <= 0:
        year = abs(year) + 1

    return (52 * year + 146) % 293 < 52


def is_leap(year):
    return _is_leap(_to_int(year))


def _days_before_year(year: int) -> int:
    "year -> number of days before January 1st of year."
    year -= 1

    return 364 * year + 7 * ((52 * year + 146) // 293)


def _validate_month_day(year: int, month: int, day: int):
    assert 1 <= month <= 12, f'month must be in 1..20: {SezimalInteger._from_int(month)}'

    days_in_month = 35 if month == 12 and _is_leap(year) else _DAYS_IN_MONTH[month]

    assert 1 <= day <= days_in_month, \
        f'day must be in 1..{SezimalInteger._from_int(days_in_month)}: {SezimalInteger._from_int(day)}, ' \
        f'month {SezimalInteger._from_int(month)}, year {SezimalInteger._from_int(year + _ISO_YEAR_DIFF)}'


def year_month_day_to_ordinal(year, month, day):
    "year, month, day -> ordinal, considering 01-Jan-0001 as day 1."
    year = _to_int(year) - _ISO_YEAR_DIFF
    month = _to_int(month)
    day = _to_int(day)

    _validate_month_day(year, month, day)

    return SezimalInteger._from_int(_days_before_year(year) + _DAYS_BEFORE_MONTH[month] + day)


def _day_in_year_fields(day_in_year: int) -> tuple[int, int, int, int, int, int, int]:
    "day in year -> month, day, week in year, quarter, day in quarter, week in quarter, month in quarter"
    week_in_year = (day_in_year + 6) // 7
    quarter = (4 * week_in_year + 52) // 53
    day_in_quarter = day_in_year - 91 * (quarter - 1)
    week_in_quarter = (day_in_quarter + 6) // 7
    month_in_quarter = (2 * week_in_quarter + 8) // 9

    #
    # The leap week is still on the last month
    #
    month = min(3 * (quarter - 1) + month_in_quarter, 12)
    day = day_in_year - _DAYS_BEFORE_MONTH[month]

    return month, day, week_in_year, quarter, day_in_quarter, week_in_quarter, month_in_quarter


def _ordinal_to_year_and_day_in_year(ordinal_date: int) -> tuple[int, int]:
    #
    # First, we estimate the year corresponding to the ordinal date,
    # considering the mean year: 107_016 days in 293 years
    #
    year = -((1 - ordinal_date) * 293 // 107_016)

    #
    # The start of the year is either on that year, or on one next to it
    #
    while _days_before_year(year) >= ordinal_date:
        year -= 1

    while _days_before_year(year + 1) < ordinal_date:
        year += 1

    return year, ordinal_date - _days_before_year(year)


def ordinal_to_year_month_day(ordinal_date):
    year, day_in_year = _ordinal_to_year_and_day_in_year(_to_int(ordinal_date))
    month, day, *fields = _day_in_year_fields(day_in_year)

    return Sezimal._from_scaled(year + _ISO_YEAR_DIFF), *(
        SezimalInteger._from_int(field) for field in (month, day, day_in_year, *fields)
    )


def check_date_fields(year, month, day):
    # if not MINYEAR <= year <= MAXYEAR:
    #     raise ValueError(f'Year must be in {MINYEAR}..{MAXYEAR}', year)

    if not 1 <= _to_int(month) <= 12:
        raise ValueError('Month must be in 1..20', month)

    days_in_month = _DAYS_IN_MONTH[_to_int(month)]

    if _to_int(month) == 12 and _is_leap(_to_int(year) - _ISO_YEAR_DIFF):
        days_in_month = 35

    if not 1 <= _to_int(day) <= days_in_month:
        raise ValueError(f'Day must be in 1..{SezimalInteger._from_int(days_in_month)} for month {year}-{str(month).zfill(2)}', day)

    return year - ISO_YEAR_DIFF, month, day


def system_time_zone():
    if tzlocal:
        return tzlocal.get_localzone_name()

    diff = int(_time.strftime('%z')) // 100

    if diff == 0:
        return 'UTC'

    if diff > 0:
        return 'Etc/GMT-' + str(diff)

    return 'Etc/GMT+' + str(diff * -1)


@lru_cache(maxsize=1_000)
def _offset_seconds_to_agrimas(seconds: int, precision: int) -> Sezimal:
    #
    # Time zones have just a few hundred different offsets among all of them;
    # the precision is here because the result depends on it
    #
    return decimal_to_sezimal_unit(Decimal(seconds), 's', 'agm')


@lru_cache(maxsize=1_000)
def _offset_seconds_to_days(seconds: int, precision: int) -> Sezimal:
    return _offset_seconds_to_agrimas(seconds, precision) / 1_000_000


def date_time_to_agrima(date_time: _datetime.datetime | _datetime.time):
    total_seconds = Decimal(str(date_time.hour)) * 60 * 60
    total_seconds += Decimal(str(date_time.minute)) * 60
    total_seconds += Decimal(str(date_time.second))
    total_seconds += Decimal(str(date_time.microsecond)) / 1_000_000
    total_agrimas = decimal_to_sezimal_unit(total_seconds, 's', 'agm')
    return total_agrimas


def timestamp_to_ordinal_date_and_agrima(timestamp: int | float | Decimal | Sezimal | SezimalInteger | SezimalFraction, time_zone: str | ZoneInfo = None) -> Sezimal:
    if type(timestamp) in (Sezimal, SezimalInteger, SezimalFraction):
        timestamp = timestamp.decimal

    if not time_zone:
        time_zone = system_time_zone()

    if not isinstance(time_zone, ZoneInfo):
        time_zone = ZoneInfo(time_zone)

    dt = _datetime.datetime.fromtimestamp(float(timestamp), ZoneInfo('UTC')).astimezone(time_zone)
    ordinal_date = Decimal(dt.toordinal())
    agrimas = date_time_to_agrima(dt)

    # tz_offset, dst_offset = tz_agrimas_offset(time_zone, base_date=dt.date())
    #
    # agrimas += tz_offset

    return ordinal_date, agrimas


def _tz_seconds_offset(time_zone: str | ZoneInfo = 'UTC', base_gregorian_date: str | _datetime.datetime | _datetime.date = None) -> tuple[int, int]:
    if not isinstance(time_zone, ZoneInfo):
        time_zone = ZoneInfo(time_zone or system_time_zone())

    if base_gregorian_date is not None:
        #
        # The base date is a wall clock date on the time zone itself;
        # when there’s no time, assumes noon
        #
        if isinstance(base_gregorian_date, _datetime.datetime):
            dt_tz = base_gregorian_date
        else:
            #
            # Python’s dates only go from year 1 to 9_999; before and after that,
            # considers the first, or the last, offset of the time zone
            #
            if str(base_gregorian_date)[0] == '-' or str(base_gregorian_date)[:4] == '0000':
                base_gregorian_date = '0001-01-02'
            elif str(base_gregorian_date)[0] == '+':
                base_gregorian_date = '9999-12-30'

            dt_tz = _datetime.datetime.fromisoformat(f'{base_gregorian_date}T12:00:00')

        if dt_tz.tzinfo is None:
            dt_tz = dt_tz.replace(tzinfo=time_zone)
        else:
            dt_tz = dt_tz.astimezone(time_zone)
    else:
        dt_tz = _datetime.datetime.now(time_zone)

    offset = dt_tz.utcoffset()
    offset_dst = dt_tz.dst()

    return offset.days * 86_400 + offset.seconds, offset_dst.days * 86_400 + offset_dst.seconds


def tz_agrimas_offset(time_zone: str | ZoneInfo = 'UTC', base_gregorian_date: str | _datetime.datetime | _datetime.date = None, from_spm: bool = False):
    if from_spm:
        total_agrimas, total_agrimas_dst = tz_agrimas_offset(
            time_zone, base_gregorian_date, from_spm=False
        )
        return total_agrimas - SPM_OFFSET_AGRIMAS, total_agrimas_dst - SPM_OFFSET_AGRIMAS

    if time_zone == 'UTC':
        return Sezimal('0'), Sezimal('0')

    offset, offset_dst = _tz_seconds_offset(time_zone, base_gregorian_date)
    precision = sezimal_context.sezimal_precision

    return _offset_seconds_to_agrimas(offset, precision), _offset_seconds_to_agrimas(offset_dst, precision)


def tz_days_offset(time_zone: str | ZoneInfo = 'UTC', base_gregorian_date: str | _datetime.datetime | _datetime.date = None, from_spm: bool = False):
    if from_spm or time_zone == 'UTC':
        total_agrimas, total_agrimas_dst = tz_agrimas_offset(time_zone, base_gregorian_date, from_spm=from_spm)

        return total_agrimas / 1_000_000, total_agrimas_dst / 1_000_000

    offset, offset_dst = _tz_seconds_offset(time_zone, base_gregorian_date)
    precision = sezimal_context.sezimal_precision

    return _offset_seconds_to_days(offset, precision), _offset_seconds_to_days(offset_dst, precision)


def mars_sol(julian_day: Sezimal) -> Sezimal:
    #
    # Ref. https://en.wikipedia.org/wiki/Timekeeping_on_Mars#Mars_Sol_Date
    #
    # MARS_SOL_EPOCH = 2_405_522.002_877_9_dec
    # This is 130_550-01-01 30:03:12.520_354_244_205(014_402_545_442_033_201_055_341_404_131)
    # Equivalent to Gregorian/ISO 1873-12-29 12:03:36.466559
    #
    # MARS_SOL_EPOCH = Sezimal('123_320_402.000_312_520_354_244_205_014_402_545_442_033_201_055_341_404_131')
    # MARS_SOL_EPOCH = Sezimal('123_320_402.000_312_520_354_244_205_014_402_545_442_033_201_055_341_404_131')
    MARS_SOL_EPOCH = SezimalFraction('41_325_224_024_251_343 / 255_100_052')

    #
    # Julian day 131_315-01-01 30:00:00 = 2000-01-01 12:00:00_dec
    #
    JULIAN_DATE_131_315 = Sezimal('124_313_425')

    #
    # 37_dec seconds + 32.184_dec seconds
    # in 86_400_dec seconds in a day
    #
    # TAI_UTC_OFFSET = (Decimal('37') + Decimal('32.184')) / Decimal('86_400')
    TAI_UTC_OFFSET = SezimalFraction('5001 / 44_534_000')

    #
    # Length of Mars sol in shaditibodas = 1_005_534_344_243_221_121 ~ 88_775.244_dec seconds
    # Lenght of Earth day in shaditibodas = 1_000_000_000_122_215_525 ~ 86_400.002_dec seconds
    #
    # MARS_SOL_IN_DAYS = SezimalFraction('1_005_534_344_243_221_121', '1_000_000_000_122_215_525')
    # MARS_SOL_IN_DAYS = Sezimal(Decimal('1.027_491_252'))
    MARS_SOL_IN_DAYS = SezimalFraction('41_253_401_553 / 40_450_211_224')

    #
    # Formula from:
    # http://marsclock.com/
    #
    julian_day = SezimalFraction(julian_day) + TAI_UTC_OFFSET - JULIAN_DATE_131_315
    # sol = julian_day - SezimalFraction(4.3)
    sol = julian_day - SezimalFraction('13 / 2')
    sol /= MARS_SOL_IN_DAYS
    sol += Sezimal('543_220')  # 44_796_dec
    # sol -= Decimal('0.000_96')  # adjustment from Mars24
    # sol -= SezimalFraction('3 / 22_245')  # adjustment from Mars24

    #
    # For reference:
    # 1 Mars sol = SezimalFraction('25_341_305 / 25_051_412') Earth day
    # 1 sol = 1.005_534_344_243_221_121 day
    #

    return sol

#
# Leap seconds to TAI “time zone”
# Date in Python ordinal date, seconds to add
#
sezimal_context.use_ultra_precision()

_TAI_LEAP_SECONDS = {
    736_330: Sezimal('31.5..514_02'),     # 213200-20-44 - ISO-2017-01-01 - 37 s
    735_780: Sezimal('31.2..35_01'),      # 213155-11-03 - ISO-2015-07-01 - 36 s
    734_685: Sezimal('30.5..2'),          # 213152-10-44 - ISO-2012-07-01 - 35 s
    733_408: Sezimal('30..205_43'),       # 213145-01-04 - ISO-2009-01-01 - 34 s
    732_312: Sezimal('25.4..530_41'),     # 213141-20-44 - ISO-2006-01-01 - 33 s
    729_755: Sezimal('25..140_25'),       # 213130-20-53 - ISO-1999-01-01 - 32 s
    729_206: Sezimal('24.4..235_01'),     # 213125-11-02 - ISO-1997-07-01 - 31 s
    728_659: Sezimal('24..1'),            # 213124-01-01 - ISO-1996-01-01 - 30 s
    728_110: Sezimal('23.3..543_20...'),  # 213122-10-42 - ISO-1994-07-01 - 29 s
    727_745: Sezimal('23..041_53'),       # 213121-10-41 - ISO-1993-07-01 - 28 s
    727_380: Sezimal('22.3..251_40...'),  # 213120-11-03 - ISO-1992-07-01 - 27 s
    726_833: Sezimal('22..012_35'),       # 213115-01-02 - ISO-1991-01-01 - 26 s
    726_468: Sezimal('21.3'),             # 213114-01-01 - ISO-1990-01-01 - 25 s
    725_737: Sezimal('20..543_20'),       # 213111-20-53 - ISO-1988-01-01 - 24 s
    724_823: Sezimal('20.2..304_15'),     # 213105-11-01 - ISO-1985-07-01 - 23 s
    724_092: Sezimal('15.5..140_25'),     # 213103-10-42 - ISO-1983-07-01 - 22 s
    723_727: Sezimal('15.2..012_35'),     # 213102-10-41 - ISO-1982-07-01 - 21 s
    723_362: Sezimal('14..4'),            # 213101-11-03 - ISO-1981-07-01 - 20 s
    722_815: Sezimal('14.1..320_54'),     # 213100-01-02 - ISO-1980-01-01 - 19 s
    722_450: Sezimal('13..415_30...'),    # 213055-01-01 - ISO-1979-01-01 - 18 s
    722_085: Sezimal('13.1..025_14'),     # 213053-20-44 - ISO-1978-01-01 - 17 s
    721_720: Sezimal('12..350_12'),       # 213052-20-43 - ISO-1977-01-01 - 16 s
    721_354: Sezimal('12.0..3'),          # 213051-20-52 - ISO-1976-01-01 - 15 s
    720_989: Sezimal('11..320_54'),       # 213051-01-03 - ISO-1975-01-01 - 14 s
    720_624: Sezimal('11.0..041_53'),     # 213050-01-02 - ISO-1974-01-01 - 13 s
    720_259: Sezimal('10..251_40...'),    # 213045-01-01 - ISO-1973-01-01 - 12 s
    720_075:  Sezimal('5.5..350_12'),     # 213044-10-43 - ISO-1972-07-01 - 11 s
    719_893:  Sezimal('5..2'),            # 213043-20-43 - ISO-1972-01-01 - 10 s
}

sezimal_context.back_to_regular_precision()


def _tai_offset(base_gregorian_date: _datetime.datetime | _datetime.date) -> SezimalInteger:
    ordinal_date = base_gregorian_date.toordinal()

    for od in _TAI_LEAP_SECONDS:
        if ordinal_date >= od:
            return _TAI_LEAP_SECONDS[od], Sezimal(0)

    return Sezimal(0), Sezimal(0)
