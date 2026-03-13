# Atmos Symphony

A web application that converts atmospheric pressure data into musical compositions using intelligent sonification.

**Version 0.1.0** - Initial Release

[![Python Version](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Open-Meteo](https://img.shields.io/badge/data-Open--Meteo-70b9b4.svg)](https://open-meteo.com/)
[![Docker](https://img.shields.io/badge/docker-available-blue.svg)](https://hub.docker.com/)
[![Version](https://img.shields.io/badge/version-0.1.0-blue.svg)](https://github.com/yourusername/atmos-symphony/releases)

## Overview

Atmos Symphony transforms weather data into music. Users can select any location and time range to generate unique "weather symphonies" as downloadable MIDI files. The sonification process maps atmospheric pressure to musical notes, temperature to velocity (loudness), and humidity to note duration.

### How It Works

1. **Fetch Weather Data**: Uses Open-Meteo API to get atmospheric pressure and related weather data
2. **Sonify**: Maps pressure → pitch, temperature → volume, humidity → note duration
3. **Generate MIDI**: Creates a playable MIDI file with the musical composition
4. **Download**: Get your weather symphony as a .mid file

## Features

- **Global Weather Data**: Uses Open-Meteo API to fetch real atmospheric pressure data
- **Intelligent Sonification**: Converts pressure, temperature, and humidity to musical parameters
- **10 Musical Scales**: Pentatonic, major, minor, dorian, phrygian, lydian, mixolydian, locrian, chromatic, whole tone
- **Customizable Octave**: Select base octave (2-7) for the melody
- **MIDI Generation**: Downloads complete MIDI files that can be played in any DAW
- **Web Interface**: Simple and intuitive form-based interface
- **Sample Mode**: Generate sample data for quick testing without API calls

## Installation

### Standard Installation

```bash
cd atmos-symphony
pip install -r requirements.txt
cp .env.example .env
# Fill in your .env file if needed
uvicorn app:app --reload
```

**Version**: 0.1.0 (Stable)

### Docker Installation

```bash
# Build and run with docker-compose
docker-compose up -d

# Or build and run manually
docker build -t atmos-symphony .
docker run -p 8000:8000 atmos-symphony
```

### Requirements

- Python 3.10+
- requests
- mido
- fastapi
- uvicorn
- python-multipart

## Usage

### Web Interface

1. Open http://localhost:8000 in your browser
2. Enter latitude and longitude (e.g., 40.7128, -74.0060 for New York City)
3. Select a date range
4. Choose a musical scale (recommended: pentatonic for beginner-friendly harmonies)
5. Select base octave for the melody
6. Click "Generate Symphony"
7. Download your weather symphony as a MIDI file

### Command Line Demo

Run the demo script to generate a symphony without starting the web server:

```bash
python demo.py --location "New York City" --days 7
```

## Mapping Strategy

| Weather Parameter | Musical Parameter | Range | Effect |
|-------------------|-------------------|-------|-------|
| Pressure (hPa)    | Pitch (MIDI note) | 950-1084 hPa → C2-C6 | Higher pressure = higher pitch |
| Temperature (°C)  | Velocity          | -20 to +40 °C → 20-127 | Warmer = louder |
| Humidity (%)      | Note Duration     | 0-100% → 100-800ms | More humid = longer notes |
| Pressure Trend    | Vibrato/Effect    | Rising/Falling/Stable | Changing pressure adds expression |

### Presets

| Location | Pressure Pattern | Musical Character |
|----------|------------------|-------------------|
| New York City | Variable | Dynamic, expressive |
| Tropical Coast | Stable, high | Calm, melancholic |
| Mountain Region | Low, fluctuating | Presto, suspenseful |

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Web interface |
| `/health` | GET | Health check |
| `/api/sonify` | POST | Generate MIDI from weather data |
| `/api/sample` | GET | Get pre-generated sample MIDI file |
| `/api/download/{filename}` | GET | Download a MIDI file |

### POST /api/sonify Request

```json
{
  "latitude": 40.7128,
  "longitude": -74.0060,
  "start_date": "2024-01-01",
  "end_date": "2024-01-07",
  "scale": "pentatonic",
  "base_octave": 4
}
```

## Configuration

Edit `config.py` to customize:

- **Mapping parameters**: pressure/temperature/humidity ranges
- **API settings**: timeout, retry attempts
- **Server settings**: host, port, debug mode
- **Default scale**: change from pentatonic to any supported scale
- **Default octave**: change base octave range

## Project Structure

```
atmos-symphony/
├── app.py              # FastAPI application entry point
├── config.py           # Configuration and mapping functions
├── src/
│   ├── __init__.py
│   ├── api.py          # Weather API client
│   └── sonify.py       # Sonification logic and MIDI generation
├── templates/
│   └── index.html      # Web interface
├── static/
│   ├── style.css       # CSS styles
│   └── script.js       # Client-side JavaScript
├── sample_data/        # Pre-generated sample MIDI files
├── output/             # Generated MIDI files (runtime)
├── Dockerfile          # Docker configuration
├── docker-compose.yml  # Docker Compose configuration
└── requirements.txt    # Python dependencies

```

## API Documentation

Once the server is running, visit `/docs` for interactive API documentation (e.g., http://localhost:8000/docs).

## Docker

When running in Docker:

- Application available at http://localhost:8000
- Volumes mounted: `output/`, `logs/`, `sample_data/`
- Logs accessible via `docker logs atmos-symphony`
- Restart policy: `unless-stopped` (auto-restart on failure)

### Docker Compose Commands

```bash
# Start in background
docker-compose up -d

# View logs
docker-compose logs -f

# Stop
docker-compose down

# Rebuild after code changes
docker-compose build && docker-compose up -d
```

## Examples

### Interesting Weather Patterns to Sonify

1. **Hurricane Pressure Drop**: Low pressure = low notes, rapid changes = fast rhythm
2. **High Pressure System**: Stable high pressure = steady, higher pitched melody
3. **Frontal passage**: Sharp pressure changes = dramatic musical shifts
4. **Seasonal Changes**: Compare summer (high pressure) vs winter (variable pressure)

## License

MIT License - See [LICENSE](LICENSE) for details.

## Acknowledgments

- Weather data provided by [Open-Meteo](https://open-meteo.com/)
- MIDI generation powered by [mido](https://mido.readthedocs.io/)

## Author

Generated by ChaosForge Agent

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
