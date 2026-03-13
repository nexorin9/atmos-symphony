#!/usr/bin/env python
"""
Demo Script for Atmos Symphony

A standalone script that demonstrates the project features without running the web server.
Generates MIDI files from weather data and displays summary statistics.

Usage:
    python demo.py --location "New York City" --days 7
    python demo.py --lat 40.7128 --lon -74.0060 --days 3
    python demo.py --location "London" --scale minor --tempo 120
"""

import argparse
import sys
from datetime import date, timedelta
from pathlib import Path

# Add project root to path for imports
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))  # noqa: E402

from src.api import WeatherClient  # noqa: E402
from src.sonify import create_midi_sequence, generate_midi_file, detect_pressure_trend  # noqa: E402


def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Atmos Symphony Demo - Generate weather symphonies from command line",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python demo.py --location "New York City" -d 7
  python demo.py --lat 40.7128 --lon -74.0060 -d 3
  python demo.py --location "London" --scale minor --tempo 120
  python demo.py --lat 51.5074 --lon -0.1278 --output my_symphony.mid
        """
    )

    # Location specification
    location_group = parser.add_argument_group("Location Specification")
    location_group.add_argument(
        "-l", "--location",
        type=str,
        help="Predefined location (NYC, London, Tokyo, Sydney)"
    )
    location_group.add_argument(
        "--lat", type=float, help="Latitude (required if --location not used)"
    )
    location_group.add_argument(
        "--lon", type=float, help="Longitude (required if --location not used)"
    )

    # Time range
    parser.add_argument(
        "-d", "--days", type=int, default=7,
        help="Number of days of weather data (default: 7)"
    )
    parser.add_argument(
        "--start-date", type=str,
        help="Start date (YYYY-MM-DD format, defaults to days ago)"
    )

    # Musical parameters
    parser.add_argument(
        "-s", "--scale", type=str, default="pentatonic",
        choices=["pentatonic", "major", "minor", "dorian", "phrygian", "lydian",
                 "mixolydian", "locrian", "chromatic", "whole_tone"],
        help="Musical scale (default: pentatonic)"
    )
    parser.add_argument(
        "-o", "--octave", type=int, default=4,
        choices=range(2, 8),
        help="Base octave (2-7, default: 4)"
    )
    parser.add_argument(
        "-t", "--tempo", type=int, default=60,
        choices=range(40, 201),
        help="Tempo in BPM (40-200, default: 60)"
    )

    # Output
    parser.add_argument(
        "-O", "--output", type=str,
        help="Output MIDI file path (default: output/sonification_YYYYMMDD.mid)"
    )

    # Options
    parser.add_argument(
        "-q", "--quiet", action="store_true",
        help="Suppress output messages"
    )
    parser.add_argument(
        "--list-locations", action="store_true",
        help="Show available predefined locations"
    )

    return parser.parse_args()


def get_location_coordinates(location_name: str):
    """Get coordinates for a predefined location."""
    locations = {
        "nyc": (40.7128, -74.0060),
        "new york": (40.7128, -74.0060),
        "new york city": (40.7128, -74.0060),
        "london": (51.5074, -0.1278),
        "paris": (48.8566, 2.3522),
        "tokyo": (35.6762, 139.6503),
        "san francisco": (37.7749, -122.4194),
        "reykjavik": (64.1466, -21.9426),
        "singapore": (1.3521, 103.8198),
        "death valley": (36.5323, -117.0469),
    }

    location_lower = location_name.lower().strip()
    if location_lower in locations:
        return locations[location_lower]

    return None


def print_locations():
    """Print predefined locations."""
    print("\nPredefined Locations:")
    print("-" * 40)
    locations = {
        "NYC": (40.7128, -74.0060),
        "London": (51.5074, -0.1278),
        "Paris": (48.8566, 2.3522),
        "Tokyo": (35.6762, 139.6503),
        "Sydney": (-33.8688, 151.2093),
        "San Francisco": (37.7749, -122.4194),
        "Reykjavik": (64.1466, -21.9426),
        "Singapore": (1.3521, 103.8198),
        "Death Valley": (36.5323, -117.0469),
    }
    for name, (lat, lon) in locations.items():
        print(f"  {name:20} Lat: {lat:7.4f}  Lon: {lon:7.4f}")
    print()


def main():
    """Main demo function."""
    args = parse_arguments()

    # List locations
    if args.list_locations:
        print_locations()
        return 0

    # Validate arguments
    if args.location:
        coords = get_location_coordinates(args.location)
        if coords:
            latitude, longitude = coords
        else:
            print(f"Error: Unknown location '{args.location}'")
            print("Use --list-locations to see available locations.")
            return 1
    else:
        if args.lat is None or args.lon is None:
            print("Error: Must specify either --location or --lat and --lon")
            return 1
        latitude, longitude = args.lat, args.lon

    # Validate coordinates
    if not (-90 <= latitude <= 90):
        print(f"Error: Latitude must be between -90 and 90, got {latitude}")
        return 1
    if not (-180 <= longitude <= 180):
        print(f"Error: Longitude must be between -180 and 180, got {longitude}")
        return 1

    # Calculate date range
    if args.start_date:
        try:
            start_date = date.fromisoformat(args.start_date)
        except ValueError:
            print(f"Error: Invalid date format '{args.start_date}'. Use YYYY-MM-DD.")
            return 1
    else:
        start_date = date.today() - timedelta(days=args.days)

    end_date = start_date + timedelta(days=args.days - 1)

    # Generate output filename
    if args.output:
        output_path = Path(args.output)
    else:
        output_dir = project_root / "output"
        output_dir.mkdir(exist_ok=True)
        output_path = output_dir / f"sonification_{date.today().strftime('%Y%m%d')}.mid"

    # Configuration summary
    if not args.quiet:
        print("\n" + "=" * 60)
        print("Atmos Symphony - Demo")
        print("=" * 60)
        print(f"\nLocation: ({latitude:.4f}, {longitude:.4f})")
        print(f"Date Range: {start_date} to {end_date}")
        print(f"Days of Data: {args.days}")
        print("\nMusical Settings:")
        print(f"  Scale:  {args.scale}")
        print(f"  Octave: {args.octave}")
        print(f"  Tempo:  {args.tempo} BPM")
        print(f"  Output: {output_path}")

    # Initialize weather client
    if not args.quiet:
        print("\nFetching weather data from Open-Meteo API...")
    weather_client = WeatherClient()

    try:
        # Fetch weather data
        weather_data = weather_client.fetch_weather(
            latitude=latitude,
            longitude=longitude,
            start_date=start_date.isoformat(),
            end_date=end_date.isoformat()
        )

    except Exception as e:
        print(f"Error fetching weather data: {e}")
        return 1

    # Extract data
    hourly = weather_data.get("hourly", {})
    pressure_data = hourly.get("pressure_msl", [])
    temperature_data = hourly.get("temperature_2m", [])
    humidity_data = hourly.get("relative_humidity_2m", [])

    if not pressure_data:
        print("Error: No pressure data available for this location/date range.")
        print("Note: Free API only allows dates within approximately the last 3 months.")
        return 1

    # Generate MIDI sequence
    if not args.quiet:
        print(f"Generating MIDI sequence with {len(pressure_data)} data points...")

    sequence = create_midi_sequence(
        pressure_data=pressure_data,
        temperature_data=temperature_data,
        humidity_data=humidity_data if any(humidity_data) else None,
        scale=args.scale,
        base_octave=args.octave
    )

    if not sequence:
        print("Error: Failed to create MIDI sequence.")
        return 1

    # Generate MIDI file
    try:
        generate_midi_file(sequence, str(output_path), tempo=args.tempo)
    except Exception as e:
        print(f"Error generating MIDI file: {e}")
        return 1

    # Calculate statistics
    pressure_trend = detect_pressure_trend(pressure_data)
    min_pressure = min(pressure_data)
    max_pressure = max(pressure_data)

    # Output summary
    if not args.quiet:
        print("\n" + "=" * 60)
        print("SONIFICATION COMPLETE!")
        print("=" * 60)
        print(f"\nMIDI File: {output_path}")
        print(f"File Size: {output_path.stat().st_size} bytes")
        print("\nWeather Data Summary:")
        print(f"  Pressure Range:  {min_pressure:.2f} - {max_pressure:.2f} hPa")
        print(f"  Pressure Trend:  {pressure_trend}")
        print(f"  Temperature Range: {min(temperature_data):.1f} - {max(temperature_data):.1f} C")
        print("\nComposition Summary:")
        print(f"  Notes Generated: {len(sequence)}")
        print(f"  Scale: {args.scale}")
        print(f"  Base Octave: {args.octave}")
        print(f"  Tempo: {args.tempo} BPM")
        print(f"\nDuration: ~{len(sequence) * 1.5 / args.tempo:.1f} minutes estimated")
        print("\nTo play the MIDI file:")
        print("  - Import into any DAW (Ableton Live, FL Studio, etc.)")
        print("  - Use a MIDI player like Windows Media Player")
        print("  - Convert to MP3/WAV for sharing")

    return 0


if __name__ == "__main__":
    sys.exit(main())
