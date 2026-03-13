"""
Weather API client wrapper for Open-Meteo API.

Provides methods to fetch atmospheric pressure and related weather data.
"""

import requests
from typing import Dict, List, Any

from .logger import get_logger, track_errors
from .cache import weather_cache, get_cached_weather, set_cached_weather


class WeatherClient:
    """Client for fetching weather data from Open-Meteo API."""

    BASE_URL = "https://api.open-meteo.com/v1"

    def __init__(self):
        """Initialize the WeatherClient."""
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/json"
        })
        self.logger = get_logger()

    @track_errors("api.WeatherClient")
    def fetch_weather(
        self,
        latitude: float,
        longitude: float,
        start_date: str,
        end_date: str
    ) -> Dict[str, Any]:
        """
        Fetch weather data for a location and date range.

        Args:
            latitude: Latitude of the location
            longitude: Longitude of the location
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format

        Returns:
            Dictionary containing normalized weather data

        Raises:
            requests.exceptions.RequestException: If API request fails
            ValueError: If response data is invalid
        """
        self.logger.info(
            module="api.WeatherClient",
            message="fetch_weather_start",
            extra={
                "latitude": latitude,
                "longitude": longitude,
                "start_date": start_date,
                "end_date": end_date
            }
        )

        # Check cache first
        cached_data = get_cached_weather(latitude, longitude, start_date, end_date)
        if cached_data is not None:
            self.logger.info(
                module="api.WeatherClient",
                message="cache_hit",
                extra={
                    "latitude": latitude,
                    "longitude": longitude,
                    "start_date": start_date,
                    "end_date": end_date
                }
            )
            return cached_data

        # Open-Meteo parameters for pressure and related weather data
        weather_params = {
            "latitude": latitude,
            "longitude": longitude,
            "start_date": start_date,
            "end_date": end_date,
            "hourly": "pressure_msl,temperature_2m,relative_humidity_2m,wind_speed_10m",
            "timezone": "auto"
        }

        try:
            self.logger.debug(
                module="api.WeatherClient",
                message="api_request",
                extra={"url": f"{self.BASE_URL}/forecast", "params": weather_params}
            )
            response = self.session.get(
                f"{self.BASE_URL}/forecast",
                params=weather_params,
                timeout=30
            )
            response.raise_for_status()
        except requests.exceptions.Timeout:
            self.logger.error(
                module="api.WeatherClient",
                message="api_timeout",
                error_type="Timeout",
                extra={"latitude": latitude, "longitude": longitude}
            )
            raise requests.exceptions.Timeout(
                "Request to Open-Meteo API timed out"
            )
        except requests.exceptions.RequestException as e:
            self.logger.error(
                module="api.WeatherClient",
                message="api_request_error",
                error_type="RequestError",
                exception=e,
                extra={"latitude": latitude, "longitude": longitude}
            )
            raise requests.exceptions.RequestException(
                f"API request failed: {e}"
            )

        try:
            data = response.json()
        except ValueError as e:
            self.logger.error(
                module="api.WeatherClient",
                message="invalid_json",
                error_type="JSONError",
                exception=e
            )
            raise ValueError(f"Invalid JSON response: {e}")

        result = self._normalize_response(data)

        # Store result in cache
        set_cached_weather(latitude, longitude, start_date, end_date, result)

        self.logger.info(
            module="api.WeatherClient",
            message="fetch_weather_complete",
            extra={
                "data_points": len(result.get("hourly", {}).get("pressure_msl", [])),
                "pressure_range": self._get_pressure_range(result)
            }
        )

        return result

    def _normalize_response(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize the API response to a consistent format.

        Args:
            data: Raw API response data

        Returns:
            Normalized dictionary with weather data
        """
        hourly = data.get("hourly", {})

        # Extract hourly data
        pressure_msl = hourly.get("pressure_msl", [])
        temperature_2m = hourly.get("temperature_2m", [])
        relative_humidity_2m = hourly.get("relative_humidity_2m", [])
        wind_speed_10m = hourly.get("wind_speed_10m", [])
        times = hourly.get("time", [])

        # Extract daily data if available
        daily_temps = {}
        if "daily" in data:
            daily = data["daily"]
            if "temperature_2m_max" in daily:
                daily_temps["max"] = daily["temperature_2m_max"]
            if "temperature_2m_min" in daily:
                daily_temps["min"] = daily["temperature_2m_min"]

        return {
            "location": {
                "latitude": data.get("latitude"),
                "longitude": data.get("longitude")
            },
            "elevation": data.get("elevation"),
            "hourly": {
                "pressure_msl": pressure_msl,
                "temperature_2m": temperature_2m,
                "relative_humidity_2m": relative_humidity_2m,
                "wind_speed_10m": wind_speed_10m,
                "times": times
            },
            "daily": daily_temps,
            "units": {
                "pressure": "hPa",
                "temperature": "Celsius",
                "wind_speed": "km/h"
            }
        }

    def _get_pressure_range(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Get pressure range from weather data.

        Args:
            data: Weather data dictionary

        Returns:
            Dictionary with min and max pressure values
        """
        pressure = data.get("hourly", {}).get("pressure_msl", [])
        if not pressure:
            return {"min": None, "max": None}
        return {"min": min(pressure), "max": max(pressure)}


def get_pressure_trend(pressure_data: List[float]) -> str:
    """
    Determine the pressure trend from a list of pressure values.

    Args:
        pressure_data: List of pressure hPa values

    Returns:
        String describing the trend: 'rising', 'falling', 'stable', or 'variable'
    """
    if not pressure_data or len(pressure_data) < 2:
        return "stable"

    # Compare first and second half of the data
    mid = len(pressure_data) // 2
    first_half = pressure_data[:mid]
    second_half = pressure_data[mid:]

    first_avg = sum(first_half) / len(first_half)
    second_avg = sum(second_half) / len(second_half)

    # Calculate difference percentage
    diff_percent = (second_avg - first_avg) / first_avg * 100

    if diff_percent > 0.5:
        return "rising"
    elif diff_percent < -0.5:
        return "falling"
    else:
        return "stable"
