"""
Atmos Symphony Caching Module

Provides file-based caching for weather data to avoid redundant API calls.
Uses simple JSON files for storage with automatic expiration.
"""

import json
import hashlib
from datetime import datetime, timedelta
from typing import Dict, Optional, Any
from pathlib import Path

from config import config


class WeatherCache:
    """File-based cache for weather data."""

    def __init__(self, cache_dir: str = None):
        """
        Initialize the weather cache.

        Args:
            cache_dir: Directory to store cache files. Uses config if not specified.
        """
        if cache_dir is None:
            cache_dir = config.files.output_dir
        self.cache_dir = Path(cache_dir) / "cache"
        self.cache_dir.mkdir(exist_ok=True)

        # Default cache expiration: 1 hour for weather data
        self.default_ttl = timedelta(hours=1)

    def _generate_cache_key(self, latitude: float, longitude: float,
                           start_date: str, end_date: str) -> str:
        """
        Generate a unique cache key from parameters.

        Args:
            latitude: Location latitude
            longitude: Location longitude
            start_date: Start date string (YYYY-MM-DD)
            end_date: End date string (YYYY-MM-DD)

        Returns:
            Hex string hash for cache key
        """
        key_data = f"{latitude}:{longitude}:{start_date}:{end_date}"
        return hashlib.md5(key_data.encode()).hexdigest()

    def _get_cache_file_path(self, cache_key: str) -> Path:
        """Get the full path to a cache file."""
        return self.cache_dir / f"{cache_key}.json"

    def _is_cache_expired(self, cache_file: Path) -> bool:
        """Check if a cache file has expired based on TTL."""
        if not cache_file.exists():
            return True

        try:
            with open(cache_file, 'r') as f:
                data = json.load(f)

            created_at = datetime.fromisoformat(data.get('created_at', ''))
            expires_at = created_at + self.default_ttl
            return datetime.now() > expires_at
        except (json.JSONDecodeError, ValueError):
            return True

    def get(self, latitude: float, longitude: float,
            start_date: str, end_date: str) -> Optional[Dict[str, Any]]:
        """
        Get cached weather data if available and not expired.

        Args:
            latitude: Location latitude
            longitude: Location longitude
            start_date: Start date string (YYYY-MM-DD)
            end_date: End date string (YYYY-MM-DD)

        Returns:
            Cached weather data dict or None if not found/expired
        """
        cache_key = self._generate_cache_key(latitude, longitude, start_date, end_date)
        cache_file = self._get_cache_file_path(cache_key)

        if not cache_file.exists():
            return None

        if self._is_cache_expired(cache_file):
            return None

        try:
            with open(cache_file, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return None

    def set(self, latitude: float, longitude: float,
            start_date: str, end_date: str, data: Dict[str, Any]) -> bool:
        """
        Store weather data in cache.

        Args:
            latitude: Location latitude
            longitude: Location longitude
            start_date: Start date string (YYYY-MM-DD)
            end_date: End date string (YYYY-MM-DD)
            data: Weather data dictionary to cache

        Returns:
            True if successful
        """
        cache_key = self._generate_cache_key(latitude, longitude, start_date, end_date)
        cache_file = self._get_cache_file_path(cache_key)

        # Add metadata
        cache_data = {
            'created_at': datetime.now().isoformat(),
            'expires_at': (datetime.now() + self.default_ttl).isoformat(),
            'data': data
        }

        try:
            with open(cache_file, 'w') as f:
                json.dump(cache_data, f, indent=2)
            return True
        except IOError:
            return False

    def delete(self, latitude: float, longitude: float,
               start_date: str, end_date: str) -> bool:
        """
        Delete a specific cache entry.

        Args:
            latitude: Location latitude
            longitude: Location longitude
            start_date: Start date string (YYYY-MM-DD)
            end_date: End date string (YYYY-MM-DD)

        Returns:
            True if file was deleted
        """
        cache_key = self._generate_cache_key(latitude, longitude, start_date, end_date)
        cache_file = self._get_cache_file_path(cache_key)

        if cache_file.exists():
            cache_file.unlink()
            return True
        return False

    def clear_expired(self) -> int:
        """
        Clear all expired cache entries.

        Returns:
            Number of entries deleted
        """
        deleted_count = 0

        for cache_file in self.cache_dir.glob("*.json"):
            if self._is_cache_expired(cache_file):
                cache_file.unlink()
                deleted_count += 1

        return deleted_count

    def clear_all(self) -> int:
        """
        Clear all cache entries.

        Returns:
            Number of entries deleted
        """
        deleted_count = 0

        for cache_file in self.cache_dir.glob("*.json"):
            cache_file.unlink()
            deleted_count += 1

        return deleted_count

    def get_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics.

        Returns:
            Dictionary with cache stats
        """
        cache_files = list(self.cache_dir.glob("*.json"))
        total_size = sum(f.stat().st_size for f in cache_files)

        return {
            'total_entries': len(cache_files),
            'total_size_bytes': total_size,
            'cache_dir': str(self.cache_dir)
        }


# Global cache instance
weather_cache = WeatherCache()


def get_cached_weather(latitude: float, longitude: float,
                       start_date: str, end_date: str) -> Optional[Dict[str, Any]]:
    """
    Convenience function to get cached weather data.

    Args:
        latitude: Location latitude
        longitude: Location longitude
        start_date: Start date string (YYYY-MM-DD)
        end_date: End date string (YYYY-MM-DD)

    Returns:
        Cached weather data or None
    """
    return weather_cache.get(latitude, longitude, start_date, end_date)


def set_cached_weather(latitude: float, longitude: float,
                       start_date: str, end_date: str,
                       data: Dict[str, Any]) -> bool:
    """
    Convenience function to cache weather data.

    Args:
        latitude: Location latitude
        longitude: Location longitude
        start_date: Start date string (YYYY-MM-DD)
        end_date: End date string (YYYY-MM-DD)
        data: Weather data to cache

    Returns:
        True if successful
    """
    return weather_cache.set(latitude, longitude, start_date, end_date, data)


def clear_weather_cache() -> int:
    """
    Convenience function to clear all weather cache entries.

    Returns:
        Number of entries deleted
    """
    return weather_cache.clear_all()


if __name__ == "__main__":
    # Demo: Test cache functionality
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))

    print("Weather Cache Demo")
    print("=" * 40)

    # Test cache
    test_key = weather_cache._generate_cache_key(40.7128, -74.0060, "2026-03-01", "2026-03-07")
    print(f"Cache key for NYC: {test_key}")

    test_data = {
        "latitude": 40.7128,
        "longitude": -74.0060,
        "temperature": [5.0, 6.5, 7.2],
        "pressure": [1013.0, 1014.5, 1015.0]
    }

    if set_cached_weather(40.7128, -74.0060, "2026-03-01", "2026-03-07", test_data):
        print("Cache set: SUCCESS")

    retrieved = get_cached_weather(40.7128, -74.0060, "2026-03-01", "2026-03-07")
    if retrieved:
        print(f"Cache get: SUCCESS - Temperature range: {min(retrieved['data']['temperature'])} to {max(retrieved['data']['temperature'])}")

    stats = weather_cache.get_stats()
    print(f"Cache stats: {stats['total_entries']} entries, {stats['total_size_bytes']} bytes")
