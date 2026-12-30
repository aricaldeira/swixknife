

__all__ = ('SezimalWeather',)

from typing import TypeVar

Self = TypeVar('Self', bound='SezimalWeather')
ZoneInfo = TypeVar('ZoneInfo', bound='ZoneInfo')

import os
import logging

from ..sezimal import Sezimal, SezimalInteger
from ..date_time import SezimalDate, SezimalTime, SezimalDateTime
from ..localization import sezimal_locale, DEFAULT_LOCALE, SezimalLocale
from ..user_preferences import user_preferences
from ..json import json


_logger = logging.getLogger(__name__)

#
# When the weather service fails, the last reading is still shown for this long
#
_LAST_READING_MAX_SECONDS = 3 * 60 * 60


class SezimalWeather:
    def __new__(
        cls,
        locale: str | SezimalLocale = None,
        time_zone: str | ZoneInfo = None,
        use_last_reading: bool = False,
    ) -> Self:
        self = object.__new__(cls)

        if locale:
            if isinstance(locale, str):
                locale = sezimal_locale(locale)
        else:
            locale = DEFAULT_LOCALE

        self.locale = locale
        self.time_zone = time_zone or locale.DEFAULT_TIME_ZONE
        self._reference_date_time = None
        self._sunrise_date_time = None
        self._sunset_date_time = None
        self._wind_speed = SezimalInteger(0)
        self._wind_gust = SezimalInteger(0)
        self._wind_direction = Sezimal(0)
        self._humidity = SezimalInteger(0)
        self._pressure = SezimalInteger(0)
        self._pressure_sea_level = SezimalInteger(0)
        self._temperature = SezimalInteger(0)
        self._temperature_sensation = SezimalInteger(0)
        self._temperature_maximum = SezimalInteger(0)
        self._temperature_minimum = SezimalInteger(0)
        self._clouds = SezimalInteger(0)
        self._visibility = SezimalInteger(0)
        self._air_quality = None
        self._emoji = ''
        self._use_last_reading = use_last_reading

        return self

    @property
    def reference_date_time(self) -> SezimalDateTime:
        return self._reference_date_time

    @property
    def reference_date_time_formatted(self) -> str:
        return self._reference_date_time.format(locale=self.locale)

    @property
    def sunrise_date_time(self) -> SezimalDateTime:
        return self._sunrise_date_time

    @property
    def sunrise_date_time_formatted(self) -> str:
        return self._sunrise_date_time.format(self.locale.TIME_FORMAT, locale=self.locale)

    @property
    def sunset_date_time(self) -> SezimalDateTime:
        return self._sunset_date_time

    @property
    def sunrise(self) -> SezimalDateTime:
        return self._sunrise_date_time

    @property
    def sunset(self) -> SezimalDateTime:
        return self._sunset_date_time

    @property
    def sunset_date_time_formatted(self) -> str:
        return self._sunset_date_time.format(self.locale.TIME_FORMAT, locale=self.locale)

    @property
    def wind_speed(self) -> SezimalInteger:
        return self._wind_speed

    @property
    def wind_speed_formatted(self) -> str:
        return self.locale.format_number(self._wind_speed, sezimal_places=1, suffix='veg')

    @property
    def wind_gust(self) -> SezimalInteger:
        return self._wind_gust

    @property
    def wind_gust_formatted(self) -> str:
        return self.locale.format_number(self._wind_gust, sezimal_places=1, suffix='veg')

    @property
    def wind_direction(self) -> Sezimal:
        return self._wind_direction

    @property
    def humidity(self) -> SezimalInteger:
        return self._humidity

    @property
    def humidity_formatted(self) -> str:
        return self.locale.format_number(self._humidity, sezimal_places=0, suffix='󱹱')

    @property
    def pressure(self) -> SezimalInteger:
        return self._pressure

    @property
    def pressure_formatted(self) -> str:
        return self.locale.format_number(self._pressure, sezimal_places=3, suffix='vay')

    @property
    def pressure_sea_level(self) -> SezimalInteger:
        return self._pressure_sea_level

    @property
    def pressure_sea_level_formatted(self) -> str:
        return self.locale.format_number(self._pressure_sea_level, sezimal_places=3, suffix='vay')

    @property
    def temperature(self) -> SezimalInteger:
        return self._temperature

    @property
    def temperature_formatted(self) -> str:
        return self.locale.format_number(self._temperature, sezimal_places=0, suffix='°S')

    @property
    def temperature_sensation(self) -> SezimalInteger:
        return self._temperature_sensation

    @property
    def temperature_sensation_formatted(self) -> str:
        return self.locale.format_number(self._temperature_sensation, sezimal_places=0, suffix='°S')

    @property
    def temperature_maximum(self) -> SezimalInteger:
        return self._temperature_maximum

    @property
    def temperature_maximum_formatted(self) -> str:
        return self.locale.format_number(self._temperature_maximum, sezimal_places=0, suffix='°S')

    @property
    def temperature_minimum(self) -> SezimalInteger:
        return self._temperature_minimum

    @property
    def temperature_minimum_formatted(self) -> str:
        return self.locale.format_number(self._temperature_minimum, sezimal_places=0, suffix='°S')

    @property
    def clouds(self) -> SezimalInteger:
        return self._clouds

    @property
    def clouds_formatted(self) -> str:
        return self.locale.format_number(self._clouds, sezimal_places=0, suffix='‰')

    @property
    def visibility(self) -> SezimalInteger:
        return self._visibility

    @property
    def visibility_formatted(self) -> str:
        if self._visibility < 1:
            return self.locale.format_number(self._visibility, sezimal_places=3, suffix='Xpad')
        else:
            return self.locale.format_number(self._visibility, sezimal_places=0, suffix='Xpad')

    def get_openweathermap_conditions(self, api_key: str = None, latitude: float = None, longitude: float = None) -> bool:
        """Returns False when there’s neither a current nor a recent reading"""
        from .open_weather_map import get_weather_conditions, fill_sezimal_weather

        if not (api_key and latitude and longitude):
            up = user_preferences(self.locale)

            if (not api_key) and 'OPENWEATHERMAP_API_KEY' in up:
                api_key = up['OPENWEATHERMAP_API_KEY']

            if (not latitude) and 'WEATHER_LATITUDE' in up:
                latitude = up['WEATHER_LATITUDE']

            if (not longitude) and 'WEATHER_LONGITUDE' in up:
                longitude = up['WEATHER_LONGITUDE']

        if self._use_last_reading \
            and self._get_last_reading('open_weather_map', fill_sezimal_weather, latitude, longitude):
            return True

        try:
            conditions = get_weather_conditions(
                api_key=api_key, latitude=latitude, longitude=longitude,
                time_zone=self.time_zone,
            )
        except ValueError as error:
            _logger.warning(error)
            return self._get_last_reading(
                'open_weather_map', fill_sezimal_weather, latitude, longitude,
                max_seconds=_LAST_READING_MAX_SECONDS,
            )

        fill_sezimal_weather(self, conditions)

        return True

    def get_weatherapi_conditions(self, api_key: str = None, location: str = None, latitude: float = None, longitude: float = None):
        from .weather_api import get_weather_conditions, fill_sezimal_weather

        if self._use_last_reading \
            and self._get_last_reading('weather_api', fill_sezimal_weather, latitude, longitude):
            return

        lang = self.lang

        if lang == 'bz':
            lang = 'pt'

        if not (api_key and (location or (latitude and longitude))):
            up = user_preferences(self.locale)

            if (not api_key) and 'WEATHER_API_KEY' in up:
                api_key = up['WEATHER_API_KEY']

            if (not latitude) and 'WEATHER_LATITUDE' in up:
                latitude = up['WEATHER_LATITUDE']

            if (not longitude) and 'WEATHER_LONGITUDE' in up:
                longitude = up['WEATHER_LONGITUDE']

            if (not location) and 'WEATHER_LOCATION' in up:
                location = up['WEATHER_LOCATION']

        try:
            conditions = get_weather_conditions(
                api_key=api_key, location=location, latitude=latitude, longitude=longitude,
                language=lang, time_zone=self.time_zone,
            )

            fill_sezimal_weather(self, conditions)
        except:
            self._get_last_reading('weather_api', fill_sezimal_weather, latitude, longitude)

    def _get_last_reading(self, api_type: str, fill_sezimal_weather, latitude, longitude, max_seconds: int = None) -> bool:
        file_name = os.path.expanduser(
            f'~/.sezimal/weather__{str(latitude).replace('.', '_')}__{str(longitude).replace('.', '_')}.json'
        )

        if not os.path.isfile(file_name):
            return False

        try:
            with open(file_name, 'r') as file:
                last_reading = json.loads(file.read())
        except ValueError:
            return False

        if not 'api_type' in last_reading:
            return False

        if last_reading['api_type'] != api_type:
            return False

        #
        # Files from older versions may have an error message, instead of a reading
        #
        if api_type == 'open_weather_map' and 'main' not in last_reading:
            return False

        if max_seconds is not None:
            age = SezimalDateTime.now('UTC').iso_date_time - SezimalDateTime(str(last_reading['dt'])).iso_date_time

            if age.total_seconds() > max_seconds:
                return False

        fill_sezimal_weather(self, last_reading)

        return True
