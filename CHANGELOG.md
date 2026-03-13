# Change Log

All notable changes to Atmos Symphony will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-03-14

### Added
- Initial release of Atmos Symphony
- Web application for converting atmospheric pressure data to MIDI music
- Open-Meteo API integration for weather data
- 10 musical scales: pentatonic, major, minor, dorian, phrygian, lydian, mixolydian, locrian, chromatic, whole tone
- Customizable octave range (2-7)
- Tempo configuration (40-200 BPM)
- HTML5 canvas-based visualization of pressure and temperature
- Sample data endpoint for quick testing
- Comprehensive error logging with telemetry
- Responsive web interface with mobile support

### Features
- **Sonification Engine**: Maps pressure → pitch, temperature → velocity, humidity → duration
- **API Endpoints**: `/api/sonify` (POST), `/api/sample` (GET), `/api/download/{filename}` (GET)
- **Web Interface**: Fully responsive form with loading states and error handling
- **MIDI Generation**: Custom MIDI file generator using mido library
- **Configuration System**: Centralized config.py with dataclasses

### Technical Details
- Python 3.10+ runtime
- FastAPI web framework
- Open-Meteo Forecast API for weather data
- mido library for MIDI generation
- HTML5 Canvas for chart visualization

### Changed
- None (initial release)

### Fixed
- None (initial release)

### Removed
- None (initial release)

## Versioning Scheme

Atmos Symphony uses Semantic Versioning with format `MAJOR.MINOR.PATCH`:

- **MAJOR**: Breaking changes (rarely used in early versions)
- **MINOR**: New features (backward compatible)
- **PATCH**: Bug fixes (backward compatible)

### Version Badge

```
[![Version](https://img.shields.io/badge/version-0.1.0-blue.svg)](https://github.com/yourusername/atmos-symphony/releases)
```

---

## Release Notes for v0.1.0

This is the initial release of Atmos Symphony, a unique project that transforms atmospheric pressure data into musical compositions.

### What is Atmos Symphony?

Atmos Symphony is an experimental sonification project that:
- Fetches real atmospheric pressure data from Open-Meteo API
- Maps weather parameters to musical notes
- Generates downloadable MIDI files for playback in any DAW
- Provides a web interface for easy interaction

### Known Limitations

- Free tier API has date range limitations (approximately last 3 months)
- Sample data files must be generated before first use
- MIDI playback requires external DAW or MIDI player

### Future Enhancements

- Additional weather data sources
- More sophisticated sonification algorithms
- Batch processing of multiple locations
- Shareable public soundscapes
- Mobile app interface

---

*For support or questions, please open an issue on GitHub.*
