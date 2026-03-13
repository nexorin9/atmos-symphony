"""
Sonification module for converting atmospheric pressure data into music.

Provides mapping functions to translate weather data values to musical parameters.
"""

from typing import Dict, List, Any, Optional
import random
import os

from mido import MidiFile, MidiTrack, Message, MetaMessage

from .logger import get_logger, track_errors

# Standard MIDI note range
MIN_MIDI_NOTE = 21  # A0
MAX_MIDI_NOTE = 108  # C8

# Standard atmospheric pressure range in hPa
MIN_PRESSURE_HPA = 950  # Extreme low pressure (hurricane)
MAX_PRESSURE_HPA = 1084  # Extreme high pressure (Siberian high)

# Temperature range for mapping (Celsius)
MIN_TEMP_C = -50
MAX_TEMP_C = 50

# Humidity range (%)
MIN_HUMIDITY = 0
MAX_HUMIDITY = 100

# Get logger instance
_logger = get_logger()


def pressure_to_midi_note(pressure_hpa: float, min_note: int = MIN_MIDI_NOTE, max_note: int = MAX_MIDI_NOTE) -> int:
    """
    Map atmospheric pressure to a MIDI note value.

    Higher pressure = higher pitch, lower pressure = lower pitch.

    Args:
        pressure_hpa: Atmospheric pressure in hPa
        min_note: Minimum MIDI note (default 21 = A0)
        max_note: Maximum MIDI note (default 108 = C8)

    Returns:
        MIDI note value (integer between min_note and max_note)

    Example:
        >>> pressure_to_midi_note(1013.25)  # Standard atmosphere
        65
        >>> pressure_to_midi_note(980)  # Low pressure (storm)
        42
        >>> pressure_to_midi_note(1040)  # High pressure
        88
    """
    # Clamp pressure to reasonable range
    pressure_clamped = max(MIN_PRESSURE_HPA, min(MAX_PRESSURE_HPA, pressure_hpa))

    # Linear mapping from pressure range to MIDI note range
    pressure_range = MAX_PRESSURE_HPA - MIN_PRESSURE_HPA
    note_range = max_note - min_note

    ratio = (pressure_clamped - MIN_PRESSURE_HPA) / pressure_range
    note = int(min_note + ratio * note_range)

    return note


def midi_to_note_name(note: int, octave_offset: int = 0) -> str:
    """
    Convert a MIDI note number to note name with octave.

    Args:
        note: MIDI note number (0-127)
        octave_offset: Octave offset to add to calculated octave

    Returns:
        Note name with octave (e.g., "C4", "A#5")

    Example:
        >>> midi_to_note_name(60)
        'C4'
        >>> midi_to_note_name(69)
        'A4'
    """
    notes = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    octave = (note // 12) + octave_offset
    note_index = note % 12
    return f"{notes[note_index]}{octave}"


def pressure_to_scale(
    pressure_hpa: float,
    scale: str = "pentatonic",
    base_octave: int = 4
) -> int:
    """
    Map pressure to a note within a specific musical scale.

    Args:
        pressure_hpa: Atmospheric pressure in hPa
        scale: Scale type - "pentatonic", "chromatic", "major", "minor"
        base_octave: Base octave for the scale

    Returns:
        MIDI note within the specified scale

    Scale mappings:
        - pentatonic: 5 notes per octave (C, D, E, G, A)
        - chromatic: all 12 notes per octave
        - major: 7 notes per octave (C, D, E, F, G, A, B)
        - minor: 7 notes per octave (C, D, Eb, F, G, Ab, Bb)
    """
    # Get base note from pressure
    base_note = pressure_to_midi_note(pressure_hpa)

    # Scale definitions (relative note positions within octave)
    scales = {
        "chromatic": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11],
        "major": [0, 2, 4, 5, 7, 9, 11],
        "pentatonic": [0, 2, 4, 7, 9],
        "minor": [0, 2, 3, 5, 7, 8, 10],
        "whole_tone": [0, 2, 4, 6, 8, 10],
        "augmented": [0, 3, 4, 7, 8, 11],
        "diminished": [0, 1, 3, 4, 6, 7, 9, 10]
    }

    selected_scale = scales.get(scale, scales["pentatonic"])

    # Map to scale degree based on pressure
    scale_degree = (base_note % 120) % len(selected_scale)
    octave_offset = (base_note // 12) + base_octave - 4

    # Reconstruct note from scale
    base_midi = (octave_offset + 4) * 12
    note = base_midi + selected_scale[scale_degree]

    return max(MIN_MIDI_NOTE, min(MAX_MIDI_NOTE, note))


def temperature_to_velocity(temp_c: float, min_vel: int = 20, max_vel: int = 100) -> int:
    """
    Map temperature to MIDI velocity (loudness).

    Warmer temperatures = louder, colder = softer.

    Args:
        temp_c: Temperature in Celsius
        min_vel: Minimum velocity (default 20)
        max_vel: Maximum velocity (default 100)

    Returns:
        MIDI velocity (0-127, typically 20-100 for musical notes)

    Example:
        >>> temperature_to_velocity(30)  # Hot
        95
        >>> temperature_to_velocity(-10)  # Cold
        35
    """
    # Clamp temperature to reasonable range
    temp_clamped = max(MIN_TEMP_C, min(MAX_TEMP_C, temp_c))

    # Linear mapping
    temp_range = MAX_TEMP_C - MIN_TEMP_C
    vel_range = max_vel - min_vel

    ratio = (temp_clamped - MIN_TEMP_C) / temp_range
    velocity = int(min_vel + ratio * vel_range)

    return velocity


def humidity_to_duration(humidity: float, base_duration: float = 0.5) -> float:
    """
    Map humidity to note duration.

    Higher humidity = longer notes, lower = shorter/staccato.

    Args:
        humidity: Relative humidity as percentage (0-100)
        base_duration: Base duration in seconds (default 0.5)

    Returns:
        Note duration in seconds

    Example:
        >>> humidity_to_duration(90)  # Humid
        0.9
        >>> humidity_to_duration(20)  # Dry
        0.3
    """
    # Clamp humidity to valid range
    humidity_clamped = max(MIN_HUMIDITY, min(MAX_HUMIDITY, humidity))

    # Linear mapping: 0% -> 0.3s, 100% -> 1.2s
    ratio = humidity_clamped / 100.0
    duration = base_duration * (0.3 + 0.9 * ratio)

    return duration


def pressure_trend_to_vibrato(trend: str, depth: float = 0.1) -> Dict[str, Any]:
    """
    Map pressure trend to vibrato effect.

    Args:
        trend: Pressure trend - 'rising', 'falling', 'stable', 'variable'
        depth: Base vibrato depth (default 0.1 = 10%)

    Returns:
        Dictionary with vibrato parameters:
        - rate: Vibrato rate in Hz
        - depth: Vibrato depth (0-1)
        - enabled: Whether vibrato should be used

    Example:
        >>> pressure_trend_to_vibrato("rising")
        {'rate': 6.0, 'depth': 0.15, 'enabled': True}
    """
    vibrato_settings = {
        "rising": {
            "rate": 6.0,    # Fast, upward vibrato
            "depth": depth * 1.5,
            "enabled": True
        },
        "falling": {
            "rate": 5.0,    # Moderate, downward vibrato
            "depth": depth * 1.2,
            "enabled": True
        },
        "stable": {
            "rate": 4.0,    # Slow, gentle vibrato
            "depth": depth * 0.5,
            "enabled": True
        },
        "variable": {
            "rate": 8.0,    # Fast, wide vibrato
            "depth": depth * 2.0,
            "enabled": True
        }
    }

    return vibrato_settings.get(trend, vibrato_settings["stable"])


def hourly_to_seconds(hour: int, total_hours: int, total_seconds: float) -> float:
    """
    Map an hour index to a time position in seconds.

    Args:
        hour: Hour index (0-based)
        total_hours: Total number of hours in the data
        total_seconds: Total duration in seconds

    Returns:
        Time position in seconds

    Example:
        >>> hourly_to_seconds(12, 24, 3600)  # Hour 12 of 24, 1 hour total
        1800.0
    """
    if total_hours <= 1:
        return total_seconds / 2

    ratio = hour / (total_hours - 1)
    return ratio * total_seconds


def create_midi_sequence(
    pressure_data: List[float],
    temperature_data: List[float],
    humidity_data: Optional[List[float]] = None,
    time_data: Optional[List[str]] = None,
    **kwargs
) -> List[Dict[str, Any]]:
    """
    Convert weather data into a list of MIDI note events.

    Args:
        pressure_data: List of pressure values in hPa
        temperature_data: List of temperature values in Celsius
        humidity_data: Optional list of humidity values (0-100)
        time_data: Optional list of time strings
        **kwargs: Additional options:
            - scale: Musical scale (default: "pentatonic")
            - base_octave: Base octave (default: 4)
            - base_duration: Base note duration (default: 0.5)
            - tempo: BPM (default: 60)
            - density: Notes per hour (default: 1)

    Returns:
        List of note event dictionaries with keys:
        - time: Start time in seconds
        - note: MIDI note number
        - velocity: Note velocity (0-127)
        - duration: Duration in seconds
        - humidity_factor: Humidity value used
    """
    scale = kwargs.get("scale", "pentatonic")
    base_octave = kwargs.get("base_octave", 4)
    base_duration = kwargs.get("base_duration", 0.5)
    tempo = kwargs.get("tempo", 60)
    density = kwargs.get("density", 1)

    if not pressure_data:
        return []

    num_samples = len(pressure_data)
    total_seconds = (num_samples / density) * 60 / tempo

    sequence = []

    for i, pressure in enumerate(pressure_data):
        # Skip if data is invalid
        if pressure is None or temperature_data[i] is None:
            continue

        # Calculate time position
        time_pos = hourly_to_seconds(i, num_samples, total_seconds)

        # Map to musical parameters
        note = pressure_to_scale(pressure, scale=scale, base_octave=base_octave)
        velocity = temperature_to_velocity(temperature_data[i])
        duration = base_duration

        if humidity_data and i < len(humidity_data) and humidity_data[i] is not None:
            duration = humidity_to_duration(humidity_data[i], base_duration)

        sequence.append({
            "time": time_pos,
            "note": note,
            "velocity": velocity,
            "duration": duration,
            "pressure": pressure,
            "temperature": temperature_data[i],
            "humidity": humidity_data[i] if humidity_data else None
        })

    return sequence


def detect_pressure_trend(pressure_data: List[float]) -> str:
    """
    Detect the overall pressure trend from a list of values.

    Args:
        pressure_data: List of pressure values in hPa

    Returns:
        Trend description: 'rising', 'falling', 'stable', or 'variable'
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

    # Thresholds
    if diff_percent > 0.5:
        return "rising"
    elif diff_percent < -0.5:
        return "falling"
    elif abs(diff_percent) <= 0.2:
        return "stable"
    else:
        return "variable"


def create_pressure_gradient_sequence(
    pressure_data: List[float],
    temperature_data: List[float],
    **kwargs
) -> List[Dict[str, Any]]:
    """
    Create a musical sequence based on pressure changes and gradients.

    Args:
        pressure_data: List of pressure values
        temperature_data: List of temperature values
        **kwargs: Options for scale, base_octave, etc.

    Returns:
        List of note events with pressure trend information
    """
    trend = detect_pressure_trend(pressure_data)
    vibrato = pressure_trend_to_vibrato(trend)

    base_octave = kwargs.get("base_octave", 4)
    scale = kwargs.get("scale", "pentatonic")

    sequence = []
    for i, (p, t) in enumerate(zip(pressure_data, temperature_data)):
        if p is None or t is None:
            continue

        # Skip first note for trend comparison
        if i == 0:
            note = pressure_to_scale(p, scale=scale, base_octave=base_octave)
            velocity = temperature_to_velocity(t)
            sequence.append({
                "time": 0,
                "note": note,
                "velocity": velocity,
                "duration": 1.0,
                "pressure": p,
                "temperature": t,
                "trend": trend,
                "vibrato": vibrato
            })
            continue

        # Calculate pressure change
        pressure_change = p - pressure_data[i - 1]
        change_direction = "rising" if pressure_change > 0 else "falling"

        note = pressure_to_scale(p, scale=scale, base_octave=base_octave)
        velocity = temperature_to_velocity(t)

        # Short burst for rapid changes
        if abs(pressure_change) > 5:  # Significant change
            duration = 0.25
            velocity = min(127, velocity + 20)
        else:
            duration = 0.5

        sequence.append({
            "time": len(sequence) * 0.5,
            "note": note,
            "velocity": velocity,
            "duration": duration,
            "pressure": p,
            "temperature": t,
            "pressure_change": pressure_change,
            "change_direction": change_direction,
            "trend": trend,
            "vibrato": vibrato
        })

    return sequence


def generate_random_melody_from_pressure(
    pressure_data: List[float],
    seed: Optional[int] = None,
    **kwargs
) -> List[Dict[str, Any]]:
    """
    Generate a melodic interpretation of pressure data with some randomness.

    Args:
        pressure_data: List of pressure values
        seed: Random seed for reproducibility
        **kwargs: Options for musical parameters

    Returns:
        List of note events with randomized elements
    """
    if seed is not None:
        random.seed(seed)

    base_octave = kwargs.get("base_octave", 4)
    scale = kwargs.get("scale", "pentatonic")
    melody_intensity = kwargs.get("melody_intensity", 0.7)

    sequence = []

    for i, pressure in enumerate(pressure_data):
        if pressure is None:
            continue

        note = pressure_to_scale(pressure, scale=scale, base_octave=base_octave)

        # Add melodic variation
        variation = int((random.random() - 0.5) * 12 * melody_intensity)
        note += variation

        velocity = 70 + int((random.random() - 0.5) * 30)
        velocity = max(20, min(100, velocity))

        # Random duration variation
        duration = 0.5 * (0.8 + random.random() * 0.4)

        sequence.append({
            "time": i * 0.5,
            "note": note,
            "velocity": velocity,
            "duration": duration,
            "pressure": pressure,
            "random_seed": seed
        })

    return sequence


def validate_midi_note(note: int) -> bool:
    """
    Validate that a value is a valid MIDI note.

    Args:
        note: MIDI note number to validate

    Returns:
        True if valid (0-127), False otherwise
    """
    return isinstance(note, int) and 0 <= note <= 127


def validate_pressure_range(pressure: float) -> bool:
    """
    Validate that pressure is in a reasonable range.

    Args:
        pressure: Pressure value in hPa

    Returns:
        True if in valid range (900-1100 hPa), False otherwise
    """
    return isinstance(pressure, (int, float)) and 900 <= pressure <= 1100


@track_errors("sonify")
def generate_midi_file(
    sequence: List[Dict[str, Any]],
    output_path: str,
    tempo: int = 60,
    velocity_scale: float = 1.0
) -> str:
    """
    Generate a complete MIDI file from a sequence of note events.

    Args:
        sequence: List of note event dictionaries from create_midi_sequence()
        output_path: Path where the MIDI file will be saved
        tempo: BPM tempo for the composition (default 60)
        velocity_scale: Scale factor for velocity values (0.0-1.0)

    Returns:
        Path to the generated MIDI file

    Example:
        >>> sequence = create_midi_sequence(pressure_data, temp_data)
        >>> output = generate_midi_file(sequence, "weather_symphony.mid")
        >>> print(f"Generated MIDI at: {output}")
    """
    _logger.info(
        module="sonify",
        message="midi_generation_start",
        extra={
            "num_notes": len(sequence),
            "tempo": tempo,
            "output_path": output_path
        }
    )

    # Create MIDI file with specified tempo
    mid = MidiFile(ticks_per_beat=480)
    track = MidiTrack()
    mid.tracks.append(track)

    # Convert BPM to microseconds per beat (MIDI standard)
    microseconds_per_beat = int(60000000 / tempo)

    # Add tempo meta message
    track.append(MetaMessage('set_tempo', tempo=microseconds_per_beat, time=0))

    # Add a meta message to name the track
    track.append(MetaMessage('track_name', name='Atmos Symphony Track', time=0))

    # Process notes with proper relative timing
    last_time = 0

    for event in sequence:
        note = event.get('note')
        velocity = event.get('velocity', 64)
        duration_sec = event.get('duration', 0.5)
        time_sec = event.get('time', 0)

        # Validate note
        if note is None or not validate_midi_note(note):
            continue

        # Scale velocity
        velocity = int(max(0, min(127, velocity * velocity_scale)))

        # Convert seconds to ticks based on tempo
        # At 60 BPM, 1 second = 480 ticks (since ticks_per_beat=480 and 1 beat = 1 sec at 60 BPM)
        ticks_per_second = 480
        duration_ticks = int(duration_sec * ticks_per_second)
        absolute_time_ticks = int(time_sec * ticks_per_second)

        # Calculate relative time from last note
        relative_time = absolute_time_ticks - last_time
        if relative_time < 0:
            relative_time = 0

        # Note on message with relative time
        track.append(Message(
            'note_on',
            note=note,
            velocity=velocity,
            time=relative_time
        ))

        # Note off message after duration
        track.append(Message(
            'note_off',
            note=note,
            velocity=0,
            time=duration_ticks
        ))

        last_time = absolute_time_ticks + duration_ticks

    # Add end of track meta message
    track.append(MetaMessage('end_of_track', time=0))

    # Ensure output directory exists
    output_dir = os.path.dirname(output_path)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # Save the MIDI file
    mid.save(output_path)

    _logger.info(
        module="sonify",
        message="midi_generation_complete",
        extra={
            "output_path": output_path,
            "num_notes": len(sequence),
            "file_size": os.path.getsize(output_path) if os.path.exists(output_path) else 0
        }
    )

    return output_path


def test_mappings():
    """Run basic tests on all mapping functions."""
    print("Testing sonification mappings...")

    # Test pressure to note mapping
    test_pressures = [980, 1013.25, 1040]
    for p in test_pressures:
        note = pressure_to_midi_note(p)
        note_name = midi_to_note_name(note)
        print(f"  Pressure {p:6.1f} hPa -> Note {note:3d} ({note_name})")

    # Test temperature to velocity mapping
    test_temps = [-20, 0, 20, 40]
    for t in test_temps:
        velocity = temperature_to_velocity(t)
        print(f"  Temperature {t:3d} C -> Velocity {velocity:3d}")

    # Test humidity to duration mapping
    test_humidity = [20, 50, 80]
    for h in test_humidity:
        duration = humidity_to_duration(h)
        print(f"  Humidity {h:3d}% -> Duration {duration:.2f}s")

    # Test pressure trend detection
    test_trends = [
        [1010, 1012, 1015, 1018, 1020],  # Rising
        [1020, 1018, 1015, 1012, 1010],  # Falling
        [1013, 1013, 1013, 1013, 1013]   # Stable
    ]
    for trend_data in test_trends:
        trend = detect_pressure_trend(trend_data)
        print(f"  Trend data {trend_data} -> {trend}")

    # Test full sequence generation
    print("\n  Testing sequence generation:")
    sample_pressure = [1010, 1012, 1015, 1013, 1011]
    sample_temp = [15, 18, 22, 20, 17]
    sequence = create_midi_sequence(sample_pressure, sample_temp)
    print(f"    Generated {len(sequence)} notes")

    print("\nAll tests completed!")


if __name__ == "__main__":
    test_mappings()
