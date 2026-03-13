"""
Atmos Symphony Configuration

Centralized configuration for the Atmos Symphony application.
Provides default values for weather API, musical mappings, and server settings.
"""

import os
from dataclasses import dataclass
from typing import Dict
from functools import lru_cache


@dataclass
class MappingConfig:
    """Configuration for weather-to-music mapping parameters."""
    # Pressure to MIDI note mapping
    pressure_min: float = 950.0  # Minimum expected pressure (hPa)
    pressure_max: float = 1084.0  # Maximum expected pressure (hPa)
    note_min: int = 21  # A0 (lowest piano note)
    note_max: int = 108  # C8 (highest piano note)

    # Temperature to velocity mapping
    temp_min: float = -20.0  # Minimum temperature (C)
    temp_max: float = 40.0   # Maximum temperature (C)
    velocity_min: int = 20   # Softest note (MIDI velocity)
    velocity_max: int = 127  # Loudest note (MIDI velocity)

    # Humidity to duration mapping
    humidity_min: int = 0    # Minimum humidity (%)
    humidity_max: int = 100  # Maximum humidity (%)
    duration_min_ms: int = 100  # Shortest note duration (ms)
    duration_max_ms: int = 800  # Longest note duration (ms)

    # Default octave range for melody
    default_base_octave: int = 4
    min_octave: int = 2
    max_octave: int = 7

    # Default pressure to note scaling
    default_scale: str = "pentatonic"  # Options: pentatonic, major, minor, dorian, phrygian, lydian, mixolydian, locrian, chromatic, whole_tone


@dataclass
class APIConfig:
    """Configuration for the Open-Meteo API."""
    base_url: str = "https://api.open-meteo.com/v1/forecast"
    timeout_seconds: int = 30
    retry_attempts: int = 2
    retry_delay_seconds: int = 2

    # Weather parameters to request
    weather_parameters: list = None

    def __post_init__(self):
        if self.weather_parameters is None:
            self.weather_parameters = [
                "pressure_msl",        # Mean sea level pressure
                "temperature_2m",      # 2m temperature
                "relative_humidity_2m", # 2m relative humidity
                "dew_point_2m",        # 2m dew point
                "wind_speed_10m",      # 10m wind speed
                "precipitation"        # Total precipitation
            ]


@dataclass
class ServerConfig:
    """Configuration for the FastAPI server."""
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False
    reload: bool = False  # Auto-reload for development

    # CORS settings
    cors_origins: list = None

    def __post_init__(self):
        if self.cors_origins is None:
            self.cors_origins = [
                "http://localhost:8000",
                "http://127.0.0.1:8000",
                "http://localhost:3000",
                "http://localhost:5173"
            ]


@dataclass
class FileConfig:
    """Configuration for file handling."""
    output_dir: str = "output"
    sample_data_dir: str = "sample_data"
    log_dir: str = "logs"

    # Logging configuration
    enable_telemetry: bool = True
    log_level: str = "INFO"  # DEBUG, INFO, WARNING, ERROR, CRITICAL
    log_max_file_size: int = 10 * 1024 * 1024  # 10 MB
    log_backup_count: int = 5

    # Default MIDI settings
    midi_ticks_per_beat: int = 480
    midi_tempo: int = 60  # BPM

    def __post_init__(self):
        # Ensure directories exist
        os.makedirs(self.output_dir, exist_ok=True)
        os.makedirs(self.sample_data_dir, exist_ok=True)
        os.makedirs(self.log_dir, exist_ok=True)


@dataclass
class Config:
    """Main configuration class combining all sub-configs."""
    mapping: MappingConfig = None
    api: APIConfig = None
    server: ServerConfig = None
    files: FileConfig = None

    def __post_init__(self):
        if self.mapping is None:
            self.mapping = MappingConfig()
        if self.api is None:
            self.api = APIConfig()
        if self.server is None:
            self.server = ServerConfig()
        if self.files is None:
            self.files = FileConfig()

    @classmethod
    @lru_cache(maxsize=1)
    def get_config(cls) -> 'Config':
        """Get singleton config instance (cached)."""
        return cls()


# Default configuration instance
config = Config.get_config()


def get_mapping_config() -> MappingConfig:
    """Get mapping configuration."""
    return config.mapping


def get_api_config() -> APIConfig:
    """Get API configuration."""
    return config.api


def get_server_config() -> ServerConfig:
    """Get server configuration."""
    return config.server


def get_file_config() -> FileConfig:
    """Get file handling configuration."""
    return config.files


# Scale definitions for musical scales
SCALES: Dict[str, list] = {
    "pentatonic": [0, 2, 4, 7, 9],       # Major pentatonic
    "major": [0, 2, 4, 5, 7, 9, 11],     # Major scale
    "minor": [0, 2, 3, 5, 7, 8, 10],     # Natural minor
    "dorian": [0, 2, 3, 5, 7, 9, 10],    # Dorian mode
    "phrygian": [0, 1, 3, 5, 7, 8, 10],  # Phrygian mode
    "lydian": [0, 2, 4, 6, 7, 9, 11],    # Lydian mode
    "mixolydian": [0, 2, 4, 5, 7, 9, 10], # Mixolydian mode
    "locrian": [0, 1, 3, 5, 6, 8, 10],   # Locrian mode
    "chromatic": list(range(12)),          # All 12 notes
    "whole_tone": [0, 2, 4, 6, 8, 10],    # Whole tone scale
}


def get_scale_notes(scale_name: str, base_octave: int = 4) -> list:
    """
    Get MIDI notes for a musical scale at a given octave.

    Args:
        scale_name: Name of the scale (see SCALES dict)
        base_octave: Base octave (2-7)

    Returns:
        List of MIDI note numbers for the scale
    """
    if scale_name not in SCALES:
        scale_name = "pentatonic"

    base_note = 12 * (base_octave + 1)  # MIDI note for C in specified octave
    intervals = SCALES[scale_name]

    return [base_note + interval for interval in intervals]


def pressure_to_note_in_scale(pressure_hPa: float, scale_name: str = "pentatonic",
                               base_octave: int = 4,
                               min_note: int = 21, max_note: int = 108) -> int:
    """
    Convert pressure to a MIDI note within a musical scale.

    Args:
        pressure_hPa: Atmospheric pressure in hPa
        scale_name: Name of the musical scale
        base_octave: Base octave for the scale
        min_note: Minimum allowed MIDI note
        max_note: Maximum allowed MIDI note

    Returns:
        MIDI note number constrained to the scale
    """
    mapping = get_mapping_config()

    # Normalize pressure to 0-1 range
    normalized = (pressure_hPa - mapping.pressure_min) / \
                 (mapping.pressure_max - mapping.pressure_min)
    normalized = max(0, min(1, normalized))  # Clamp to [0, 1]

    # Map to note range
    range_size = max_note - min_note
    note_offset = int(normalized * range_size)
    note = min_note + note_offset

    # Constrain to scale
    scale_notes = get_scale_notes(scale_name, base_octave)
    if not scale_notes:
        scale_notes = get_scale_notes("pentatonic", base_octave)

    # Find closest note in scale
    closest = min(scale_notes, key=lambda x: abs(x - note))

    # Ensure within bounds
    return max(min_note, min(max_note, closest))


if __name__ == "__main__":
    # Demo: Print configuration
    print("Atmos Symphony Configuration")
    print("=" * 40)

    print("\nMapping Configuration:")
    print(f"  Pressure range: {config.mapping.pressure_min}-{config.mapping.pressure_max} hPa")
    print(f"  Note range: {config.mapping.note_min}-{config.mapping.note_max}")
    print(f"  Default scale: {config.mapping.default_scale}")
    print(f"  Default octave: {config.mapping.default_base_octave}")

    print("\nAPI Configuration:")
    print(f"  Base URL: {config.api.base_url}")
    print(f"  Timeout: {config.api.timeout_seconds}s")
    print(f"  Parameters: {', '.join(config.api.weather_parameters)}")

    print("\nServer Configuration:")
    print(f"  Host: {config.server.host}:{config.server.port}")
    print(f"  Debug: {config.server.debug}")
    print(f"  Reload: {config.server.reload}")

    print("\nFile Configuration:")
    print(f"  Output dir: {config.files.output_dir}")
    print(f"  Sample data dir: {config.files.sample_data_dir}")
    print(f"  MIDI ticks/beat: {config.files.midi_ticks_per_beat}")
    print(f"  Default tempo: {config.files.midi_tempo} BPM")

    print("\nAvailable Scales:")
    for scale in SCALES.keys():
        notes = get_scale_notes(scale)
        print(f"  {scale}: {notes[:7]}{'...' if len(notes) > 7 else ''}")
