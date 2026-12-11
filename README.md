![version_badge](https://img.shields.io/badge/minimum%20HA%20version-2025.4-red)

# Yandex weather data provider for Home Assistant

This custom integration is providing weather component and set of sensors based on data from [yandex pogoda](https://yandex.ru/pogoda/b2b/smarthome) service.

## Important

Currently Yandex provides free keys for Home Assistant for new users here: https://yandex.ru/pogoda/b2b/smarthome

## Installation

### HACS

1. Install Home Assistant Community Store(HACS) on your Home Assistant
2. Start typing "Pogoda" in HACS search field
3. Select: Yandex Pogoda
4. Press "Download" button
5. Restart Home Assistant

## Configuration

1. Go to Yandex [smarthome page](https://yandex.ru/pogoda/b2b/smarthome)
2. Get free Yandex.Weather.API key
3. It may require up to 5 minutes for Yandex to activate new key.
4. Save API key
5. Go to Home Assistant settings
   - Integrations
   - Add
   - Start typing "Yandex Pogoda" _(clean browser cache if nothing found)_
   - Add integration
   - Put API key into API key field

## Usage

### Weather

- attribute forecast icons with Yandex forecast weather state images
- temperature, wind speed and other unit may be customized
- Forecasts are available hourly, twice daily (night and day), and daily.
  Select `daily` in a weather forecast card to show one entry per date.
  For every date Yandex provides, the card uses the daytime condition and the
  highest and lowest temperatures across the night and day periods.

  If Home Assistant also has a Met.no weather entity for the same coordinates,
  the daily forecast continues with the later dates
  available from the Norwegian Meteorological Institute (MET Norway). For
  example, if Yandex covers today and tomorrow, MET Norway supplies day three
  onward. The integration uses that entity's daily forecast automatically,
  with no additional API key. When Met.no is unavailable, the card shows the
  available Yandex dates. [Met.no setup guide](https://www.home-assistant.io/integrations/met/)

#### attributes

- native Yandex.Weather pictures for weather condition

#### Show Yandex icons on a dashboard

Home Assistant groups light snow, snow and snowfall under the `snowy` condition.
To see Yandex's original icons for the current weather and the next forecast
hour, add a built-in Markdown card and paste the YAML below into its code
editor. Replace the entity ID with yours.

```yaml
type: markdown
title: Yandex weather
content: |
  {% set entity = 'weather.yandex_pogoda' %}
  {% set current = state_attr(entity, 'entity_picture') %}
  {% if current %}
  Now · ![Current weather]({{ current }})
  {% endif %}

  {% set hours = state_attr(entity, 'forecast_hourly') or [] %}
  {% set icons = state_attr(entity, 'forecast_hourly_icons') or [] %}
  {% for hour in hours %}
    {% set index = loop.index0 %}
    {% if as_timestamp(hour.get('datetime'), 0) >= as_timestamp(now()) %}
      {% if index < icons | length and icons[index] %}
  {{ as_local(as_datetime(hour.datetime)).strftime('%H:%M') }} · ![Hourly forecast]({{ icons[index] }})
      {% endif %}
      {% break %}
    {% endif %}
  {% endfor %}
```

Each forecast icon has the same index as its hourly forecast entry. If the
provider has no icon for the next hour, the card omits that row.

### Sensors

- `Condition HomeAssistant` -- Current HomeAssistant weather [condition](https://www.home-assistant.io/integrations/weather/#condition-mapping).
- `Condition Yandex` -- Current Yandex.Weather.API [condition](https://yandex.ru/dev/weather/doc/ru/concepts/spectaql#values2).
- `Current precipitation` -- Binary sensor for automations. It is on when the latest
  report indicates rain, snow, sleet or hail, and off for clear or cloudy skies.
  A thunderstorm without an explicit precipitation report, a missing condition,
  or an unrecognized condition gives an unknown state. The sensor updates with
  the integration's regular weather request and becomes unavailable when the
  coordinator reports a failed update.
- `Data update time` -- when weather data was updated.
- `Feels like temperature` -- shows how comfortable the weather conditions are, taking into account humidity, wind strength and other weather factors.
- `Minimal forecast temperature` -- minimal temperature for all forecast periods.
- `Precipitation probability` -- Current chance of precipitation (0–100%). Hourly and twice-daily forecasts report the same percentage as `precipitation_probability`.
- `Temperature` -- The temperature value in the shade at a height of 2 meters from the ground surface.
- `UV index` -- Current ultraviolet index. The weather entity and its hourly forecasts also report `uv_index`, including values above 11.
- `Wind bearing` -- The angle of the wind direction.
- `Wind gust` -- The speed of wind gusts.
- `Wind speed` -- Wind speed at a height of 10 meters from the ground surface.

Some sensors are disabled by default.

### Skip watering when precipitation is forecast

Add these two actions immediately before the action that starts your irrigation.
Replace `weather.yandex_pogoda` with your weather entity in both actions.
Watering proceeds only when the current condition and each of the next three
whole-hour forecasts are dry. A missing hour, an unavailable entity or an
unknown condition stops the sequence. Change `hours` to adjust the window.

```yaml
- action: weather.get_forecasts
  target:
    entity_id: weather.yandex_pogoda
  data:
    type: hourly
  response_variable: hourly
- condition: template
  value_template: >-
    {% set entity = 'weather.yandex_pogoda' %}
    {% set hours = 3 %}
    {% set dry = ['sunny', 'clear-night', 'partlycloudy', 'cloudy'] %}
    {% set check = namespace(times=[], ok=states(entity) in dry) %}
    {% for period in hourly.get(entity, {}).get('forecast') or [] %}
      {% if period.get('condition') in dry %}
        {% set check.times = check.times + [as_timestamp(period.get('datetime'), 0)] %}
      {% endif %}
    {% endfor %}
    {% set start = as_timestamp(now().replace(minute=0, second=0, microsecond=0)) %}
    {% for offset in range(1, hours + 1) %}
      {% if start + 3600 * offset not in check.times %}
        {% set check.ok = false %}
      {% endif %}
    {% endfor %}
    {{ check.ok }}
```

The action reads the integration's cached hourly forecast. It uses the condition
reported for each hour, so a shower between forecast times can still be missed.

### Events

- integration will fire events on weather condition changes. This events may be used for triggering automatizations.
