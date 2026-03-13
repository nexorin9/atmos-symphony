"""
Atmos Symphony - Convert atmospheric pressure data into musical compositions.

This is the main FastAPI application entry point.
It provides endpoints for sonifying weather data into MIDI files.
"""

import os
import tempfile
import requests
import traceback
import datetime

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional

from src.api import WeatherClient
from src.sonify import (
    create_midi_sequence,
    generate_midi_file,
    detect_pressure_trend
)
from src.logger import get_logger, track_errors, log_endpoint

# Initialize logger
_logger = get_logger()

app = FastAPI(title="Atmos Symphony API")

# Sample data cache directory
SAMPLE_DATA_DIR = os.path.join(os.path.dirname(__file__), "sample_data")
os.makedirs(SAMPLE_DATA_DIR, exist_ok=True)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Templates
templates = Jinja2Templates(directory="templates")

# Weather client instance
weather_client = WeatherClient()


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Middleware to log all requests and responses."""
    logger = get_logger()

    # Get user agent
    user_agent = request.headers.get("user-agent", "Unknown")

    # Log request start
    logger.debug(
        "request_start",
        module="app",
        endpoint=f"{request.method} {request.url.path}",
        user_agent=user_agent
    )

    try:
        response = await call_next(request)

        # Log successful response
        if response.status_code >= 400:
            logger.warning(
                "response_error",
                module="app",
                endpoint=f"{request.method} {request.url.path}",
                status_code=response.status_code,
                user_agent=user_agent
            )
        else:
            logger.debug(
                "response_complete",
                module="app",
                endpoint=f"{request.method} {request.url.path}",
                status_code=response.status_code,
                user_agent=user_agent
            )

        return response

    except Exception as e:
        # Log exception
        logger.error(
            "unhandled_exception",
            module="app",
            endpoint=f"{request.method} {request.url.path}",
            error_type=type(e).__name__,
            exception=e,
            user_agent=user_agent,
            extra={"traceback": traceback.format_exc()}
        )
        raise


class SonifyRequest(BaseModel):
    """Request model for sonification endpoint."""
    latitude: float = Field(..., ge=-90, le=90, description="Latitude of the location")
    longitude: float = Field(..., ge=-180, le=180, description="Longitude of the location")
    start_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$", description="Start date in YYYY-MM-DD format")
    end_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$", description="End date in YYYY-MM-DD format")
    scale: Optional[str] = Field(default="pentatonic", description="Musical scale to use")
    base_octave: Optional[int] = Field(default=4, ge=0, le=8, description="Base octave for the melody")
    tempo: Optional[int] = Field(default=60, ge=40, le=200, description="Tempo in BPM (beats per minute)")


class SonifyResponse(BaseModel):
    """Response model for sonification endpoint."""
    success: bool
    message: str
    file_path: Optional[str] = None
    file_name: Optional[str] = None
    data_summary: Optional[Dict[str, Any]] = None


@app.get("/", response_class=HTMLResponse)
async def read_root(request):
    """Serve the main web interface."""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok"}


@app.get("/api/stats")
async def get_stats():
    """
    Get logging and usage statistics.

    Returns:
        Statistics about requests, errors, and system stats
    """
    logger = get_logger()
    stats = logger.get_stats()

    return {
        "success": True,
        "stats": stats
    }


@track_errors("app")
def generate_sample_data():
    """
    Generate a sample MIDI file using default location (New York City)
    and a recent date range (last 7 days).
    """
    logger = get_logger()

    # Default to NYC
    default_latitude = 40.7128
    default_longitude = -74.0060

    # Calculate date range (last 7 days)
    end_date = datetime.date.today()
    start_date = end_date - datetime.timedelta(days=7)

    logger.info(
        "generate_sample_start",
        module="app",
        extra={
            "location": f"({default_latitude}, {default_longitude})",
            "date_range": f"{start_date.isoformat()} to {end_date.isoformat()}"
        }
    )

    try:
        # Fetch weather data
        logger.info("fetching_weather_data", module="app")
        weather_data = weather_client.fetch_weather(
            latitude=default_latitude,
            longitude=default_longitude,
            start_date=start_date.isoformat(),
            end_date=end_date.isoformat()
        )

        # Extract hourly data
        hourly = weather_data.get("hourly", {})
        pressure_data = hourly.get("pressure_msl", [])
        temperature_data = hourly.get("temperature_2m", [])
        humidity_data = hourly.get("relative_humidity_2m", [])

        logger.info(
            "weather_data_received",
            module="app",
            extra={
                "pressure_count": len(pressure_data),
                "temp_count": len(temperature_data),
                "humidity_count": len(humidity_data)
            }
        )

        if not pressure_data:
            logger.warning(
                "no_pressure_data",
                module="app",
                error_type="NoDataError"
            )
            return None, "No pressure data available"

        # Create MIDI sequence
        sequence = create_midi_sequence(
            pressure_data=pressure_data,
            temperature_data=temperature_data,
            humidity_data=humidity_data if any(humidity_data) else None,
            scale="pentatonic",
            base_octave=4
        )

        if not sequence:
            logger.error(
                "midi_sequence_creation_failed",
                module="app",
                error_type="SequenceError"
            )
            return None, "Failed to create MIDI sequence"

        # Generate MIDI file in sample data directory
        sample_file_path = os.path.join(SAMPLE_DATA_DIR, "sample_symphony.mid")
        generate_midi_file(sequence, sample_file_path)

        # Calculate summary
        pressure_trend = detect_pressure_trend(pressure_data)
        summary = {
            "location": {
                "latitude": weather_data.get("location", {}).get("latitude"),
                "longitude": weather_data.get("location", {}).get("longitude")
            },
            "date_range": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat()
            },
            "data_points": len(pressure_data),
            "notes_generated": len(sequence),
            "pressure_range": {
                "min": round(min(pressure_data), 2),
                "max": round(max(pressure_data), 2)
            },
            "pressure_trend": pressure_trend
        }

        logger.info(
            "sample_generated",
            module="app",
            extra={
                "file_path": sample_file_path,
                "notes": len(sequence),
                "trend": pressure_trend
            }
        )

        return sample_file_path, summary

    except Exception as e:
        logger.error(
            "sample_generation_failed",
            module="app",
            error_type=type(e).__name__,
            exception=e
        )
        return None, f"Generation failed: {e}"


@app.get("/api/preview")
@log_endpoint("api/preview")
async def get_preview_data(
    latitude: float,
    longitude: float,
    start_date: str,
    end_date: str,
    request: Request
):
    """
    Get weather data preview for visualization without generating MIDI.

    This endpoint returns pressure and temperature data that can be used
    to display charts without generating a full MIDI file.

    Args:
        latitude: Latitude of the location
        longitude: Longitude of the location
        start_date: Start date in YYYY-MM-DD format
        end_date: End date in YYYY-MM-DD format

    Returns:
        JSON with pressure and temperature data arrays
    """
    logger = get_logger()
    user_agent = request.headers.get("user-agent", "Unknown")

    try:
        logger.info(
            "preview_request",
            module="api",
            endpoint="/api/preview",
            user_agent=user_agent,
            extra={
                "latitude": latitude,
                "longitude": longitude,
                "start_date": start_date,
                "end_date": end_date
            }
        )

        weather_data = weather_client.fetch_weather(
            latitude=latitude,
            longitude=longitude,
            start_date=start_date,
            end_date=end_date
        )

        hourly = weather_data.get("hourly", {})
        times = hourly.get("times", [])
        pressure = hourly.get("pressure_msl", [])
        temperature = hourly.get("temperature_2m", [])
        humidity = hourly.get("relative_humidity_2m", [])

        logger.info(
            "preview_response",
            module="api",
            endpoint="/api/preview",
            user_agent=user_agent,
            extra={
                "data_points": len(times) if times else 0,
                "pressure_range": {
                    "min": min(pressure) if pressure else None,
                    "max": max(pressure) if pressure else None
                }
            }
        )

        return {
            "success": True,
            "location": weather_data.get("location", {}),
            "elevation": weather_data.get("elevation"),
            "data": {
                "times": times,
                "pressure": pressure,
                "temperature": temperature,
                "humidity": humidity
            },
            "summary": {
                "pressure_min": round(min(pressure), 2) if pressure else None,
                "pressure_max": round(max(pressure), 2) if pressure else None,
                "temp_min": round(min(temperature), 1) if temperature else None,
                "temp_max": round(max(temperature), 1) if temperature else None
            }
        }

    except requests.exceptions.Timeout:
        logger.error(
            "api_timeout",
            module="api",
            endpoint="/api/preview",
            error_type="Timeout",
            user_agent=user_agent,
            extra={"latitude": latitude, "longitude": longitude}
        )
        raise HTTPException(
            status_code=504,
            detail="Request to weather API timed out. Please try again."
        )
    except requests.exceptions.RequestException as e:
        logger.error(
            "api_request_error",
            module="api",
            endpoint="/api/preview",
            error_type="RequestError",
            exception=e,
            user_agent=user_agent,
            extra={"latitude": latitude, "longitude": longitude}
        )
        raise HTTPException(status_code=502, detail=f"Failed to fetch weather data: {e}")
    except Exception as e:
        logger.error(
            "internal_error",
            module="api",
            endpoint="/api/preview",
            error_type=type(e).__name__,
            exception=e,
            user_agent=user_agent
        )
        raise HTTPException(status_code=500, detail=f"Internal error: {e}")


@app.post("/api/sonify", response_model=SonifyResponse)
@log_endpoint("api/sonify")
async def sonify_weather(request: SonifyRequest, request_obj: Request):
    """
    Convert atmospheric pressure data into a MIDI musical composition.

    This endpoint fetches weather data from the Open-Meteo API,
    maps the pressure data to musical parameters, and generates
    a downloadable MIDI file.

    Args:
        request: SonifyRequest containing location, date range, and optional musical settings
        request_obj: Original request for accessing headers

    Returns:
        JSONResponse with download link and metadata

    Raises:
        HTTPException: If weather data fetching or MIDI generation fails
    """
    logger = get_logger()
    user_agent = request_obj.headers.get("user-agent", "Unknown")

    try:
        # Log request start
        logger.info(
            "sonify_start",
            module="api",
            endpoint="/api/sonify",
            user_agent=user_agent,
            extra={
                "latitude": request.latitude,
                "longitude": request.longitude,
                "scale": request.scale,
                "tempo": request.tempo
            }
        )

        # Fetch weather data
        weather_data = weather_client.fetch_weather(
            latitude=request.latitude,
            longitude=request.longitude,
            start_date=request.start_date,
            end_date=request.end_date
        )

        # Extract hourly data
        hourly = weather_data.get("hourly", {})
        pressure_data = hourly.get("pressure_msl", [])
        temperature_data = hourly.get("temperature_2m", [])
        humidity_data = hourly.get("relative_humidity_2m", [])

        logger.info(
            "weather_data_received",
            module="api",
            endpoint="/api/sonify",
            extra={
                "pressure_count": len(pressure_data),
                "temp_count": len(temperature_data)
            }
        )

        if not pressure_data:
            logger.warning(
                "no_pressure_data",
                module="api",
                endpoint="/api/sonify",
                error_type="NoDataError",
                extra={"latitude": request.latitude, "longitude": request.longitude}
            )
            raise HTTPException(
                status_code=400,
                detail="No pressure data available for the selected location and date range"
            )

        # Create MIDI sequence from weather data
        sequence = create_midi_sequence(
            pressure_data=pressure_data,
            temperature_data=temperature_data,
            humidity_data=humidity_data if any(humidity_data) else None,
            scale=request.scale,
            base_octave=request.base_octave
        )

        if not sequence:
            logger.error(
                "midi_sequence_failed",
                module="api",
                endpoint="/api/sonify",
                error_type="SequenceError"
            )
            raise HTTPException(
                status_code=400,
                detail="Failed to create MIDI sequence from weather data"
            )

        # Generate MIDI file with user-specified tempo
        with tempfile.NamedTemporaryFile(mode='wb', suffix='.mid', delete=False) as tmp_file:
            output_path = tmp_file.name

        try:
            generate_midi_file(sequence, output_path, tempo=request.tempo)
        except Exception as e:
            logger.error(
                "midi_generation_failed",
                module="api",
                endpoint="/api/sonify",
                error_type="MIDIError",
                exception=e
            )
            raise HTTPException(status_code=500, detail=f"MIDI generation failed: {e}")

        # Calculate data summary for response
        pressure_trend = detect_pressure_trend(pressure_data)
        data_summary = {
            "location": {
                "latitude": weather_data.get("location", {}).get("latitude"),
                "longitude": weather_data.get("location", {}).get("longitude")
            },
            "date_range": {
                "start": request.start_date,
                "end": request.end_date
            },
            "data_points": len(pressure_data),
            "pressure_range": {
                "min": round(min(pressure_data), 2),
                "max": round(max(pressure_data), 2)
            },
            "pressure_trend": pressure_trend,
            "notes_generated": len(sequence),
            "scale": request.scale
        }

        # Log successful generation
        logger.info(
            "sonify_complete",
            module="api",
            endpoint="/api/sonify",
            user_agent=user_agent,
            extra={
                "notes": len(sequence),
                "pressure_trend": pressure_trend,
                "scale": request.scale
            }
        )

        return SonifyResponse(
            success=True,
            message="MIDI file generated successfully",
            file_name=os.path.basename(output_path),
            data_summary=data_summary
        )

    except requests.exceptions.Timeout:
        logger.error(
            "api_timeout",
            module="api",
            endpoint="/api/sonify",
            error_type="Timeout",
            user_agent=user_agent,
            extra={"latitude": request.latitude, "longitude": request.longitude}
        )
        raise HTTPException(
            status_code=504,
            detail="Request to weather API timed out. Please try again."
        )
    except requests.exceptions.RequestException as e:
        logger.error(
            "api_request_error",
            module="api",
            endpoint="/api/sonify",
            error_type="RequestError",
            exception=e,
            user_agent=user_agent
        )
        raise HTTPException(
            status_code=502,
            detail=f"Failed to fetch weather data: {e}"
        )
    except ValueError as e:
        logger.error(
            "validation_error",
            module="api",
            endpoint="/api/sonify",
            error_type="ValidationError",
            exception=e
        )
        raise HTTPException(
            status_code=400,
            detail=f"Invalid request parameters: {e}"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "internal_error",
            module="api",
            endpoint="/api/sonify",
            error_type=type(e).__name__,
            exception=e,
            user_agent=user_agent,
            extra={"traceback": traceback.format_exc()}
        )
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {e}"
        )


@app.get("/api/sample")
async def get_sample_data():
    """
    Get a pre-generated sample MIDI file for quick testing.

    This endpoint generates a sample symphony using default location
    (New York City) and recent date range, then serves the file.

    Returns:
        FileResponse for the sample MIDI file
    """
    sample_file_path = os.path.join(SAMPLE_DATA_DIR, "sample_symphony.mid")

    # Check if sample already exists
    if not os.path.exists(sample_file_path):
        # Generate sample data
        file_path, message = generate_sample_data()

        if file_path is None:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to generate sample data: {message}"
            )

    # Verify file exists (might have been generated in previous call)
    if not os.path.exists(sample_file_path):
        raise HTTPException(
            status_code=500,
            detail="Sample file not found after generation attempt"
        )

    return FileResponse(
        path=sample_file_path,
        filename="sample_symphony.mid",
        media_type='application/octet-stream',
        headers={
            "Content-Disposition": "attachment; filename=sample_symphony.mid"
        }
    )


@app.get("/api/download/{filename}")
async def download_midi(filename: str):
    """
    Download a generated MIDI file.

    Args:
        filename: Name of the MIDI file to download

    Returns:
        FileResponse for the MIDI file
    """
    # Construct path (in temp directory or a known output directory)
    output_dir = tempfile.gettempdir()
    file_path = os.path.join(output_dir, filename)

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="MIDI file not found")

    return FileResponse(
        path=file_path,
        filename=filename,
        media_type='application/octet-stream',
        headers={
            "Content-Disposition": f"attachment; filename={filename}"
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
