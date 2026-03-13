/**
 * Atmos Symphony - Client-side JavaScript
 * Handles form submission, API calls, and UI feedback
 */

// State management
const AppState = {
    isGenerating: false,
    lastResult: null
};

// DOM Elements
const DOM = {
    form: document.getElementById('sonifyForm'),
    submitBtn: document.getElementById('submitBtn'),
    sampleBtn: document.getElementById('sampleBtn'),
    resultSection: document.getElementById('resultSection'),
    resultSummary: document.getElementById('resultSummary'),
    downloadLink: document.getElementById('downloadLink'),
    newBtn: document.getElementById('newBtn'),
    statusMessage: document.getElementById('statusMessage'),
    visualizationSection: document.getElementById('visualizationSection'),
    chartCanvas: document.getElementById('weatherChart'),
    playBtn: document.getElementById('playBtn'),
    currentTime: document.getElementById('currentTime'),
    chartDuration: document.getElementById('chartDuration'),
    inputs: {
        latitude: document.getElementById('latitude'),
        longitude: document.getElementById('longitude'),
        startDate: document.getElementById('startDate'),
        endDate: document.getElementById('endDate'),
        scale: document.getElementById('scale'),
        baseOctave: document.getElementById('baseOctave'),
        tempo: document.getElementById('tempo')
    },
    errorMessages: {
        latitude: document.querySelector('[data-field="latitude"]'),
        longitude: document.querySelector('[data-field="longitude"]'),
        start_date: document.querySelector('[data-field="start_date"]'),
        end_date: document.querySelector('[data-field="end_date"]')
    }
};

/**
 * Show loading state
 */
function showLoading() {
    AppState.isGenerating = true;
    DOM.submitBtn.disabled = true;
    DOM.sampleBtn.disabled = true;

    DOM.statusMessage.className = 'status-message loading';
    DOM.statusMessage.innerHTML = `
        <div class="spinner blue"></div>
        <span>Fetching weather data and generating your symphony...</span>
    `;

    DOM.resultSection.style.display = 'none';
    DOM.visualizationSection.style.display = 'none';
}

/**
 * Show error message
 */
function showError(message) {
    AppState.isGenerating = false;
    DOM.submitBtn.disabled = false;
    DOM.sampleBtn.disabled = false;

    DOM.statusMessage.className = 'status-message error';
    DOM.statusMessage.innerHTML = `
        <svg class="toast-icon" xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <circle cx="12" cy="12" r="10"/>
            <line x1="12" y1="8" x2="12" y2="12"/>
            <line x1="12" y1="16" x2="12.01" y2="16"/>
        </svg>
        <span>${message}</span>
    `;

    showToast(message, 'error');
}

/**
 * Show success state
 */
function showSuccess(summary, midiFileName) {
    AppState.isGenerating = false;
    AppState.lastResult = {
        summary,
        midiFileName
    };

    DOM.submitBtn.disabled = false;
    DOM.sampleBtn.disabled = false;

    DOM.statusMessage.className = 'status-message success';
    DOM.statusMessage.innerHTML = `
        <svg class="toast-icon" xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/>
            <polyline points="22 4 12 14.01 9 11.01"/>
        </svg>
        <span>Symphony generated successfully!</span>
    `;

    // Show result section
    DOM.resultSummary.textContent = summary;
    DOM.downloadLink.href = `/api/download/${midiFileName}`;
    DOM.resultSection.style.display = 'block';

    // Show visualization
    DOM.visualizationSection.style.display = 'block';
    DOM.playBtn.disabled = false;

    showToast('Symphony ready for download!', 'success');
}

/**
 * Toast notification helper
 */
function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `
        <svg class="toast-icon" xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <circle cx="12" cy="12" r="10"/>
            <line x1="12" y1="8" x2="12" y2="12"/>
            <line x1="12" y1="16" x2="12.01" y2="16"/>
        </svg>
        <span>${message}</span>
    `;

    document.body.appendChild(toast);

    // Trigger reflow for animation
    void toast.offsetWidth;
    toast.classList.add('show');

    // Auto remove after 3 seconds
    setTimeout(() => {
        toast.classList.remove('show');
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

/**
 * Clear form errors
 */
function clearErrors() {
    Object.values(DOM.errorMessages).forEach(el => {
        el.textContent = '';
    });
}

/**
 * Validate form inputs
 */
function validateForm() {
    clearErrors();
    let isValid = true;

    const lat = parseFloat(DOM.inputs.latitude.value);
    const lon = parseFloat(DOM.inputs.longitude.value);
    const start = DOM.inputs.startDate.value;
    const end = DOM.inputs.endDate.value;

    // Validate latitude
    if (isNaN(lat) || lat < -90 || lat > 90) {
        DOM.errorMessages.latitude.textContent = 'Latitude must be between -90 and 90';
        isValid = false;
    }

    // Validate longitude
    if (isNaN(lon) || lon < -180 || lon > 180) {
        DOM.errorMessages.longitude.textContent = 'Longitude must be between -180 and 180';
        isValid = false;
    }

    // Validate start date
    if (!start) {
        DOM.errorMessages.start_date.textContent = 'Please select a start date';
        isValid = false;
    }

    // Validate end date
    if (!end) {
        DOM.errorMessages.end_date.textContent = 'Please select an end date';
        isValid = false;
    }

    // Validate date range
    if (start && end && new Date(start) > new Date(end)) {
        DOM.errorMessages.end_date.textContent = 'End date must be after start date';
        isValid = false;
    }

    return isValid;
}

/**
 * Get form data
 */
function getFormData() {
    return {
        latitude: parseFloat(DOM.inputs.latitude.value),
        longitude: parseFloat(DOM.inputs.longitude.value),
        start_date: DOM.inputs.startDate.value,
        end_date: DOM.inputs.endDate.value,
        scale: DOM.inputs.scale.value,
        base_octave: parseInt(DOM.inputs.baseOctave.value),
        tempo: parseInt(DOM.inputs.tempo.value)
    };
}

/**
 * Handle form submission
 */
async function handleSubmit(event) {
    event.preventDefault();

    if (!validateForm()) {
        return;
    }

    showLoading();

    try {
        const response = await fetch('/api/sonify', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(getFormData())
        });

        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            throw new Error(errorData.detail || `API Error: ${response.status}`);
        }

        const data = await response.json();

        if (data.success) {
            showSuccess(
                `Location: ${data.data_summary?.location?.latitude.toFixed(4)}, ${data.data_summary?.location?.longitude.toFixed(4)}\n` +
                `Date range: ${data.data_summary?.date_range?.start} to ${data.data_summary?.date_range?.end}\n` +
                `Data points: ${data.data_summary?.data_points || 0}\n` +
                `Pressure range: ${data.data_summary?.pressure_range?.min} - ${data.data_summary?.pressure_range?.max} hPa\n` +
                `MIDI notes: ${data.data_summary?.notes_generated || 0}\n` +
                `Scale: ${data.data_summary?.scale}`,
                data.file_name
            );
        } else {
            throw new Error(data.message || 'Failed to generate symphony');
        }
    } catch (error) {
        showError(error.message || 'An unexpected error occurred. Please try again.');
    }
}

/**
 * Handle sample data request
 */
async function handleSampleData(event) {
    event.preventDefault();

    showLoading();

    try {
        const response = await fetch('/api/sample', {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json'
            }
        });

        if (!response.ok) {
            // If sample endpoint doesn't exist, generate with default location (NYC)
            console.log('Sample endpoint not found, generating with NYC defaults...');

            const defaultData = {
                latitude: 40.7128,
                longitude: -74.0060,
                start_date: getRelativeDate(-7),
                end_date: getRelativeDate(0),
                scale: DOM.inputs.scale.value,
                base_octave: parseInt(DOM.inputs.baseOctave.value)
            };

            const sonifyResponse = await fetch('/api/sonify', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(defaultData)
            });

            if (!sonifyResponse.ok) {
                const errorData = await sonifyResponse.json().catch(() => ({}));
                throw new Error(errorData.detail || `API Error: ${sonifyResponse.status}`);
            }

            const data = await sonifyResponse.json();

            if (data.success) {
                showSuccess(
                    `Sample Data (New York City)\n` +
                    `Date range: ${data.data_summary?.date_range?.start} to ${data.data_summary?.date_range?.end}\n` +
                    `Data points: ${data.data_summary?.data_points || 0}\n` +
                    `MIDI notes: ${data.data_summary?.notes_generated || 0}`,
                    data.file_name
                );
                // Load preview data for visualization
                await loadPreviewData(defaultData.latitude, defaultData.longitude, defaultData.start_date, defaultData.end_date);
            } else {
                throw new Error(data.message || 'Failed to generate sample');
            }
            return;
        }

        const data = await response.json();

        if (data.success) {
            showSuccess(
                `Sample Data (New York City)\n` +
                `Date range: ${data.data_summary?.date_range?.start} to ${data.data_summary?.date_range?.end}\n` +
                `MIDI notes: ${data.data_summary?.notes_generated || 0}`,
                data.file_name
            );
        } else {
            throw new Error(data.message || 'Failed to load sample');
        }
    } catch (error) {
        showError(error.message || 'An unexpected error occurred. Please try again.');
    }
}

/**
 * Load preview data for visualization
 */
async function loadPreviewData(latitude, longitude, startDate, endDate) {
    try {
        const url = `/api/preview?latitude=${latitude}&longitude=${longitude}&start_date=${startDate}&end_date=${endDate}`;
        const response = await fetch(url);

        if (response.ok) {
            const data = await response.json();
            visualizationData = data;
            drawWeatherChart();
        }
    } catch (error) {
        console.warn('Preview data load failed:', error);
    }
}

/**
 * Get date relative to today in YYYY-MM-DD format
 */
function getRelativeDate(daysOffset) {
    const date = new Date();
    date.setDate(date.getDate() + daysOffset);
    return date.toISOString().split('T')[0];
}

/**
 * Reset form for new composition
 */
function handleNewComposition(event) {
    DOM.resultSection.style.display = 'none';
    DOM.visualizationSection.style.display = 'none';
    DOM.statusMessage.innerHTML = '';
    DOM.playBtn.innerHTML = '';
    playbackId = null;
    playbackProgress = 0;

    // Focus on first input
    DOM.inputs.latitude.focus();
}

// Chart state
let chartCanvas = null;
let chartContext = null;
let visualizationData = null;

/**
 * Draw weather chart on canvas
 */
function drawWeatherChart() {
    if (!DOM.chartCanvas) return;

    const canvas = DOM.chartCanvas;
    const ctx = canvas.getContext('2d');

    // Set canvas size
    const parent = canvas.parentElement;
    canvas.width = parent.clientWidth;
    canvas.height = 200;

    chartContext = ctx;

    if (!visualizationData) return;

    const { pressure, temperature, times } = visualizationData.data;
    const width = canvas.width;
    const height = canvas.height;

    // Clear canvas
    ctx.clearRect(0, 0, width, height);

    // Chart padding
    const padding = { top: 20, right: 30, bottom: 40, left: 50 };
    const chartWidth = width - padding.left - padding.right;
    const chartHeight = height - padding.top - padding.bottom;

    // Scales
    const maxPressure = Math.max(...pressure) + 5;
    const minPressure = Math.min(...pressure) - 5;
    const maxTemp = Math.max(...temperature) + 5;
    const minTemp = Math.min(...temperature) - 5;

    const pressureScale = (val) => chartHeight - ((val - minPressure) / (maxPressure - minPressure)) * chartHeight;
    const tempScale = (val) => chartHeight - ((val - minTemp) / (maxTemp - minTemp)) * chartHeight;
    const timeScale = (i) => (i / (times.length - 1)) * chartWidth;

    // Draw pressure line (blue)
    ctx.beginPath();
    ctx.strokeStyle = '#6366f1';
    ctx.lineWidth = 2;

    pressure.forEach((val, i) => {
        const x = padding.left + timeScale(i);
        const y = padding.top + pressureScale(val);
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
    });
    ctx.stroke();

    // Draw temperature line (red)
    ctx.beginPath();
    ctx.strokeStyle = '#ef4444';
    ctx.lineWidth = 2;

    temperature.forEach((val, i) => {
        const x = padding.left + timeScale(i);
        const y = padding.top + tempScale(val);
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
    });
    ctx.stroke();

    // Draw axes
    ctx.strokeStyle = '#94a3b8';
    ctx.lineWidth = 1;

    // Y-axis labels for pressure
    ctx.fillStyle = '#94a3b8';
    ctx.font = '10px Inter';
    ctx.textAlign = 'right';
    ctx.fillText(`${Math.round(maxPressure)} hPa`, padding.left - 10, padding.top + 5);
    ctx.fillText(`${Math.round(minPressure)} hPa`, padding.left - 10, padding.top + chartHeight + 3);

    // Y-axis labels for temperature
    ctx.textAlign = 'left';
    ctx.fillText(`${Math.round(minTemp)} C`, width - padding.right + 5, padding.top + chartHeight + 3);
    ctx.fillText(`${Math.round(maxTemp)} C`, width - padding.right + 5, padding.top + 5);

    // X-axis time labels
    ctx.textAlign = 'center';
    const timeStep = Math.max(1, Math.floor(times.length / 5));
    for (let i = 0; i < times.length; i += timeStep) {
        const x = padding.left + timeScale(i);
        const timeStr = times[i].split('T')[1]?.substring(0, 5) || '';
        ctx.fillText(timeStr, x, height - 10);
    }

    // Draw legend
    const legendY = padding.top + 10;
    ctx.font = '10px Inter';
    ctx.fillText('Pressure (hPa)', padding.left, legendY);
    ctx.fillText('Temperature (C)', padding.left + 100, legendY);

    // Legend color indicators
    ctx.fillStyle = '#6366f1';
    ctx.fillRect(padding.left - 10, legendY - 8, 12, 8);
    ctx.fillStyle = '#ef4444';
    ctx.fillRect(padding.left + 90, legendY - 8, 12, 8);
}

/**
 * Initialize event listeners
 */
function init() {
    if (DOM.form) {
        DOM.form.addEventListener('submit', handleSubmit);
    }

    if (DOM.sampleBtn) {
        DOM.sampleBtn.addEventListener('click', handleSampleData);
    }

    if (DOM.newBtn) {
        DOM.newBtn.addEventListener('click', handleNewComposition);
    }

    // Clear errors on input changes
    Object.values(DOM.inputs).forEach(input => {
        input.addEventListener('input', () => {
            const field = input.id === 'startDate' ? 'start_date' :
                         input.id === 'endDate' ? 'end_date' :
                         input.id;
            if (DOM.errorMessages[field]) {
                DOM.errorMessages[field].textContent = '';
            }
        });
    });

    // Handle window resize for responsive chart
    window.addEventListener('resize', () => {
        if (chartCanvas) {
            drawWeatherChart();
        }
    });

    // Chart playback functionality
    let playbackId = null;
    let playbackProgress = 0;
    const playbackSpeed = 0.05; // Progress per frame

    if (DOM.playBtn) {
        DOM.playBtn.addEventListener('click', () => {
            if (playbackId) {
                // Stop playback
                cancelAnimationFrame(playbackId);
                playbackId = null;
                DOM.playBtn.innerHTML = `
                    <svg class="btn-icon" xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                        <polygon points="5 3 19 12 5 21 5 3"/>
                    </svg>
                    Play with Chart
                `;
            } else if (visualizationData) {
                // Start playback
                animateChartPlayback();
            }
        });
    }

    /**
     * Animate chart playback
     */
    function animateChartPlayback() {
        if (!chartContext || !visualizationData) return;

        const width = chartCanvas.width;
        const height = chartCanvas.height;
        const padding = { left: 50, right: 30, top: 20, bottom: 40 };
        const chartWidth = width - padding.left - padding.right;

        // Clear previous frame
        chartContext.clearRect(0, 0, width, height);

        // Redraw chart base
        drawWeatherChart();

        // Draw playhead
        const playheadX = padding.left + (chartWidth * playbackProgress);
        chartContext.strokeStyle = '#fbbf24';
        chartContext.lineWidth = 2;
        chartContext.beginPath();
        chartContext.moveTo(playheadX, padding.top);
        chartContext.lineTo(playheadX, height - padding.bottom);
        chartContext.stroke();

        // Update time display
        const times = visualizationData.data.times;
        const currentIndex = Math.floor(playbackProgress * times.length);
        if (times[currentIndex]) {
            DOM.currentTime.textContent = times[currentIndex].split('T')[1]?.substring(0, 5) || '';
        }

        // Update progress
        playbackProgress += playbackSpeed;

        if (playbackProgress >= 1) {
            playbackProgress = 0;
            playbackId = null;
            DOM.playBtn.innerHTML = `
                <svg class="btn-icon" xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <polygon points="5 3 19 12 5 21 5 3"/>
                </svg>
                Play with Chart
            `;
        } else {
            playbackId = requestAnimationFrame(animateChartPlayback);
        }
    }

    console.log('Atmos Symphony initialized');
}

// Initialize when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
} else {
    init();
}
