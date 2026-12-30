

__all__ = ('get_weather_conditions', 'fill_sezimal_weather')


from typing import TypeVar

ZoneInfo = TypeVar('ZoneInfo', bound='ZoneInfo')


from decimal import Decimal
from ..sezimal import SezimalInteger, Sezimal, SezimalFraction
from ..date_time import SezimalDateTime
from ..units import decimal_to_sezimal_unit
from ..json import json
from .weather import SezimalWeather

import os
import requests


_TIMEOUT = 10  # seconds


def _get_observation(service: str, api_key: str, latitude: float, longitude: float) -> dict:
    #
    # The errors can’t show the original exception, because it has the url, with the api key
    #
    try:
        req = requests.get(
            f'https://api.openweathermap.org/data/2.5/{service}',
            params={'lat': latitude, 'lon': longitude, 'appid': api_key},
            timeout=_TIMEOUT,
        )
        observation = json.loads(req.text)
    except requests.RequestException as error:
        raise ValueError(f'OpenWeatherMap not available: {type(error).__name__}') from None
    except ValueError:
        raise ValueError(f'OpenWeatherMap sent an invalid answer: status {req.status_code}') from None

    if req.status_code != 200:
        message = observation.get('message', '') if isinstance(observation, dict) else ''
        raise ValueError(f'OpenWeatherMap error {req.status_code}: {message}')

    return observation


def _convert(values: dict, name: str, from_unit: str, to_unit: str):
    #
    # Not all the measurements are always present
    #
    if values.get(name) is None:
        return

    values[name] = decimal_to_sezimal_unit(
        SezimalFraction(Decimal(str(values[name])) * 100, 244),
        from_unit, to_unit,
    )


def get_weather_conditions(api_key: str, latitude: float = None, longitude: float = None, time_zone: ZoneInfo | str = None) -> dict:
    observation = _get_observation('weather', api_key, latitude, longitude)

    if 'main' not in observation:
        raise ValueError('OpenWeatherMap sent an answer without the weather conditions')

    for name in ('temp', 'feels_like', 'temp_min', 'temp_max'):
        _convert(observation['main'], name, 'K', 'tap')

    for name in ('pressure', 'sea_level', 'grnd_level'):
        _convert(observation['main'], name, 'hPa', 'pdn')

    _convert(observation['main'], 'humidity', '%', 'dspn')

    if 'visibility' in observation:
        observation['visibility'] = decimal_to_sezimal_unit(
            SezimalFraction(
                Decimal(str(observation['visibility'])),
                1,
            ),
            'm', 'Xpad',
        )

    if 'wind' in observation:
        _convert(observation['wind'], 'speed', 'm/s', 'veg')
        _convert(observation['wind'], 'gust', 'm/s', 'veg')
        _convert(observation['wind'], 'deg', 'deg', 'dmdl')

    if 'dt' in observation:
        observation['dt'] = SezimalDateTime.from_timestamp(
            observation['dt'],
            'UTC',
        )

    if 'sys' in observation:
        for name in ('sunrise', 'sunset'):
            if observation['sys'].get(name):
                observation['sys'][name] = SezimalDateTime.from_timestamp(
                    observation['sys'][name],
                    'UTC',
                )
            else:
                observation['sys'][name] = None

    #
    # The weather is still useful without the air quality
    #
    try:
        polution = get_polution(api_key, latitude, longitude)
    except ValueError:
        polution = None

    if polution:
        for name in ['co', 'no', 'no2', 'o3', 'so2', 'pm2_5', 'pm10', 'nh3']:
            _convert(polution['components'], name, 'µg/m³', 'dtgnt')

    observation['polution'] = polution
    #
    # Save this reading for future reference
    #
    observation['api_type'] = 'open_weather_map'
    filename = os.path.expanduser(f'~/.sezimal/weather__{str(latitude).replace('.', '_')}__{str(longitude).replace('.', '_')}.json')
    os.makedirs(os.path.dirname(filename), exist_ok=True)

    with open(filename, 'w') as file:
        file.write(json.dumps(observation))

    return observation


def fill_sezimal_weather(weather: SezimalWeather, conditions: dict):
    if 'dt' in conditions:
        #
        # From the text, because SezimalDateTime keeps only the date from another SezimalDateTime
        #
        weather._reference_date_time = SezimalDateTime(str(conditions['dt'])).at_time_zone(weather.time_zone)

    if conditions.get('weather'):
        weather._emoji = _EMOJI.get(conditions['weather'][0]['id'], '')

    if 'temp' in conditions['main']:
        weather._temperature = Sezimal(conditions['main']['temp'])

    if 'feels_like' in conditions['main']:
        weather._temperature_sensation = Sezimal(conditions['main']['feels_like'])

    if 'temp_max' in conditions['main']:
        weather._temperature_maximum = Sezimal(conditions['main']['temp_max'])

    if 'temp_min' in conditions['main']:
        weather._temperature_minimum = Sezimal(conditions['main']['temp_min'])

    if 'wind' in conditions:
        wind = conditions['wind']

        if 'speed' in wind:
            weather._wind_speed = Sezimal(wind['speed'])

        if 'gust' in wind:
            weather._wind_gust = Sezimal(wind['gust'])

        if 'deg' in wind:
            weather._wind_direction = Sezimal(wind['deg'])

    if 'humidity' in conditions['main']:
        weather._humidity = Sezimal(conditions['main']['humidity'])

    if 'visibility' in conditions:
        weather._visibility = Sezimal(conditions['visibility'])

    if 'grnd_level' in conditions['main']:
        weather._pressure = Sezimal(conditions['main']['grnd_level'])
    elif 'pressure' in conditions['main']:
        weather._pressure = Sezimal(conditions['main']['pressure'])

    if 'sea_level' in conditions['main']:
        weather._pressure_sea_level = Sezimal(conditions['main']['sea_level'])

    if 'sys' in conditions:
        for name in ('sunrise', 'sunset'):
            if conditions['sys'].get(name):
                date_time = SezimalDateTime(str(conditions['sys'][name])).at_time_zone(weather.time_zone)
                setattr(weather, f'_{name}_date_time', date_time)

        #
        # Clear sky at night, shows the moon
        #
        if weather.reference_date_time and weather.sunrise and weather.sunset \
            and weather._emoji == _EMOJI[800] \
            and not (
                weather.sunrise.iso_date_time
                <= weather.reference_date_time.iso_date_time
                <= weather.sunset.iso_date_time
            ):
            weather._emoji = weather.reference_date_time.format('#@~' + weather.locale.DEFAULT_HEMISPHERE + 'L', weather.locale)

    if conditions.get('polution'):
        polution = conditions['polution']

        weather._air_quality = polution['main']['aqi']


def get_polution(api_key: str, latitude: float = None, longitude: float = None) -> dict:
    observation = _get_observation('air_pollution', api_key, latitude, longitude)

    if not observation.get('list'):
        return

    observation = observation['list'][0]

    return observation


_EMOJI = {
    # Group 2xx: Thunderstorm
    # 200 	Thunderstorm 	thunderstorm with light rain 	11d
    # 201 	Thunderstorm 	thunderstorm with rain 	11d
    # 202 	Thunderstorm 	thunderstorm with heavy rain 	11d
    # 210 	Thunderstorm 	light thunderstorm 	11d
    # 211 	Thunderstorm 	thunderstorm 	11d
    # 212 	Thunderstorm 	heavy thunderstorm 	11d
    # 221 	Thunderstorm 	ragged thunderstorm 	11d
    # 230 	Thunderstorm 	thunderstorm with light drizzle 	11d
    # 231 	Thunderstorm 	thunderstorm with drizzle 	11d
    # 232 	Thunderstorm 	thunderstorm with heavy drizzle 	11d
    200: '⛈\ufe0f️',
    201: '⛈\ufe0f️🌨\ufe0f️',
    202: '⛈\ufe0f️🌨\ufe0f️🌨\ufe0f️',
    210: '🌩\ufe0f️',
    211: '🌩\ufe0f️',
    212: '🌩\ufe0f️🌩\ufe0f️',
    221: '🌩\ufe0f️🌩\ufe0f️🌩\ufe0f️',
    230: '⛈\ufe0f️',
    231: '⛈\ufe0f️🌨\ufe0f️',
    232: '⛈\ufe0f️🌨\ufe0f️🌨\ufe0f️',

    # Group 3xx: Drizzle
    # 300 	Drizzle 	light intensity drizzle 	09d
    # 301 	Drizzle 	drizzle 	09d
    # 302 	Drizzle 	heavy intensity drizzle 	09d
    # 310 	Drizzle 	light intensity drizzle rain 	09d
    # 311 	Drizzle 	drizzle rain 	09d
    # 312 	Drizzle 	heavy intensity drizzle rain 	09d
    # 313 	Drizzle 	shower rain and drizzle 	09d
    # 314 	Drizzle 	heavy shower rain and drizzle 	09d
    # 321 	Drizzle 	shower drizzle 	09d
    300: '☔\ufe0f️',
    301: '☔\ufe0f️',
    302: '☔\ufe0f️☔\ufe0f️',
    310: '☔\ufe0f️',
    311: '☔\ufe0f️',
    312: '☔\ufe0f️☔\ufe0f️',
    313: '☔\ufe0f️☔\ufe0f️☔\ufe0f️',
    314: '☔\ufe0f️☔\ufe0f️☔\ufe0f️',
    321: '☔\ufe0f️☔\ufe0f️☔\ufe0f️',

    # Group 5xx: Rain
    # 500 	Rain 	light rain 	10d
    # 501 	Rain 	moderate rain 	10d
    # 502 	Rain 	heavy intensity rain 	10d
    # 503 	Rain 	very heavy rain 	10d
    # 504 	Rain 	extreme rain 	10d
    # 511 	Rain 	freezing rain 	13d
    # 520 	Rain 	light intensity shower rain 	09d
    # 521 	Rain 	shower rain 	09d
    # 522 	Rain 	heavy intensity shower rain 	09d
    # 531 	Rain 	ragged shower rain 	09d
    500: '🌦\ufe0f️',
    501: '🌧\ufe0f️',
    502: '🌧\ufe0f️🌧\ufe0f️',
    503: '🌧\ufe0f️🌧\ufe0f️🌧\ufe0f️',
    504: '🌧\ufe0f️🪣\ufe0f️',
    511: '🌧\ufe0f️🧊\ufe0f️',
    520: '🌧\ufe0f️',
    521: '🌧\ufe0f️',
    522: '🌧\ufe0f️🌧\ufe0f️',
    531: '🌧\ufe0f️🌧\ufe0f️🌧\ufe0f️',

    # Group 6xx: Snow
    # 600 	Snow 	light snow 	13d
    # 601 	Snow 	snow 	13d
    # 602 	Snow 	heavy snow 	13d
    # 611 	Snow 	sleet 	13d
    # 612 	Snow 	light shower sleet 	13d
    # 613 	Snow 	shower sleet 	13d
    # 615 	Snow 	light rain and snow 	13d
    # 616 	Snow 	rain and snow 	13d
    # 620 	Snow 	light shower snow 	13d
    # 621 	Snow 	shower snow 	13d
    # 622 	Snow 	heavy shower snow 	13d
    600: '🌨️\ufe0f️',
    601: '🌨️\ufe0f️',
    602: '🌨️\ufe0f️🌨️\ufe0f️',
    611: '🌨️\ufe0f️🧊\ufe0f️💧\ufe0f️',
    612: '🌨️\ufe0f️🧊\ufe0f️💧\ufe0f️',
    613: '🌨️\ufe0f️🧊\ufe0f️💧\ufe0f️',
    615: '🌧\ufe0f️🌨️\ufe0f️',
    616: '🌧\ufe0f️🌨️\ufe0f️',
    620: '🌧\ufe0f️🌨️\ufe0f️',
    621: '🌧\ufe0f️🌨️\ufe0f️',
    622: '🌧\ufe0f️🌨️\ufe0f️🌨️\ufe0f️',

    # Group 7xx: Atmosphere
    # 701 	Mist 	mist 	50d
    # 711 	Smoke 	smoke 	50d
    # 721 	Haze 	haze 	50d
    # 731 	Dust 	sand/dust whirls 	50d
    # 741 	Fog 	fog 	50d
    # 751 	Sand 	sand 	50d
    # 761 	Dust 	dust 	50d
    # 762 	Ash 	volcanic ash 	50d
    # 771 	Squall 	squalls 	50d
    # 781 	Tornado 	tornado 	50d
    701: '😶‍🌫️\ufe0f️',
    711: '😶‍🌫️\ufe0f️',
    721: '😶‍🌫️\ufe0f️',
    731: '💨\ufe0f️🏜️\ufe0f️',
    741: '😶‍🌫️\ufe0f️',
    751: '🏜️\ufe0f️',
    761: '😶‍🌫️\ufe0f️',
    762: '🌋\ufe0f️',
    771: '🌬\ufe0f️',
    781: '🌪\ufe0f️',

    # Group 800: Clear
    # 800 	Clear 	clear sky 	01d
    800: '☀\ufe0f️',

    # Group 80x: Clouds
    # 801 	Clouds 	few clouds: 11-25% 	02d
    # 802 	Clouds 	scattered clouds: 25-50% 	03d
    # 803 	Clouds 	broken clouds: 51-84% 	04d
    # 804 	Clouds 	overcast clouds: 85-100% 	04d
    801: '🌥\ufe0f️',
    802: '☁\ufe0f️',
    803: '☁\ufe0f️☁\ufe0f️',
    804: '☁\ufe0f️☁\ufe0f️☁\ufe0f️',
}
