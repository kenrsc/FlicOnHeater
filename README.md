# Sensibo-Flic Home Automation Server

A robust, containerized Python application that integrates Flic button input with Sensibo AC control. Press your Flic button to toggle your AC unit, or control it via REST API endpoints.

## Features

- 🔘 **Flic Button Integration**: Physical button press to toggle AC power
- 🌡️ **Sensibo API Control**: Full control of your AC unit via Sensibo
- 🌐 **REST API**: HTTP endpoints for external control and monitoring
- 🐳 **Dockerized**: Easy deployment with Docker
- 🔄 **Concurrent Services**: Flic listener and Flask API run simultaneously
- 📊 **Comprehensive Logging**: Detailed logs for debugging and monitoring

## Architecture

The system runs as a single server with two concurrent services:

1. **Flic Client Listener**: Background thread that listens for Flic button events
2. **Flask API Server**: HTTP endpoints for external control and monitoring

## Prerequisites

### Hardware & Services
- Flic button (any generation)
- Flic daemon/SDK running on your network
- Sensibo device connected to your AC unit
- Sensibo API key and device ID

### Software
- Docker (for containerized deployment)
- OR Python 3.11+ (for local development)

## Quick Start

### 1. Clone and Configure

```bash
cd /path/to/FlicOnHeater
cp .env.example .env
```

### 2. Edit `.env` with Your Configuration

```bash
# Sensibo Configuration
SENSIBO_API_KEY=your_sensibo_api_key_here
SENSIBO_DEVICE_ID=your_device_id_here

# Flic Configuration
FLIC_MAC_ADDRESS=80:E4:DA:XX:XX:XX
FLIC_DAEMON_IP=127.0.0.1
FLIC_DAEMON_PORT=5551

# Flask Configuration
FLASK_PORT=5000
```

#### Getting Your Sensibo Credentials

1. **API Key**: Log into your Sensibo account at https://home.sensibo.com/me/api
2. **Device ID**: Use the API or check your device in the Sensibo app

#### Getting Your Flic Button MAC Address

Use the Flic daemon tools or check your Flic app settings.

### 3. Run with Docker

#### Build the Image

```bash
docker build -t sensibo-flic-server .
```

#### Run the Container

**Option A: Using host network (recommended for Flic daemon access)**

```bash
docker run -d \
  --name sensibo-flic \
  --network host \
  --env-file .env \
  --restart unless-stopped \
  sensibo-flic-server
```

**Option B: With port mapping**

```bash
docker run -d \
  --name sensibo-flic \
  -p 5000:5000 \
  --env-file .env \
  -e FLIC_DAEMON_IP=<host_ip> \
  --restart unless-stopped \
  sensibo-flic-server
```

Replace `<host_ip>` with your host machine's IP address where the Flic daemon is running.

### 4. Verify It's Running

```bash
# Check logs
docker logs -f sensibo-flic

# Test the API
curl http://localhost:5000/health
curl http://localhost:5000/api/status
```

## API Endpoints

### GET `/health`
Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "service": "sensibo-flic-server",
  "flic_listener_running": true
}
```

### GET `/api/status`
Get current AC state.

**Response:**
```json
{
  "success": true,
  "data": {
    "on": true,
    "target_temperature": 24,
    "temperature_unit": "C",
    "mode": "cool",
    "fan_level": "high",
    "swing": "stopped",
    "current_temperature": 26.5,
    "humidity": 65
  }
}
```

### POST `/api/toggle`
Toggle AC power (ON ↔ OFF).

**Response:**
```json
{
  "success": true,
  "data": { /* new AC state */ },
  "message": "AC power toggled to ON"
}
```

### POST `/api/set`
Set AC state with specific parameters.

**Request Body:**
```json
{
  "on": true,
  "target_temp": 24,
  "mode": "cool",
  "fan_level": "high",
  "swing": "stopped"
}
```

**Parameters (all optional):**
- `on`: `true` or `false`
- `target_temp`: Number (temperature)
- `mode`: `"cool"`, `"heat"`, `"fan"`, `"dry"`, `"auto"`
- `fan_level`: `"low"`, `"medium"`, `"high"`, `"auto"`
- `swing`: `"stopped"`, `"rangeFull"`, etc.

**Response:**
```json
{
  "success": true,
  "data": { /* new AC state */ },
  "message": "AC state updated successfully"
}
```

## Local Development (Without Docker)

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Environment Variables

```bash
# Copy and edit .env
cp .env.example .env
# Edit .env with your credentials
```

### 3. Run the Server

```bash
python app/main.py
```

## Environment Variables Reference

| Variable | Description | Required | Default |
|----------|-------------|----------|---------|
| `SENSIBO_API_KEY` | Your Sensibo API key | Yes | - |
| `SENSIBO_DEVICE_ID` | Target AC device ID | Yes | - |
| `FLIC_MAC_ADDRESS` | Flic button MAC address | Yes | - |
| `FLIC_DAEMON_IP` | Flic daemon IP address | No | `127.0.0.1` |
| `FLIC_DAEMON_PORT` | Flic daemon port | No | `5551` |
| `FLASK_HOST` | Flask server host | No | `0.0.0.0` |
| `FLASK_PORT` | Flask server port | No | `5000` |

## Flic Daemon Setup

The Flic daemon must be running on your network for the button to work.

### Linux

1. Download Flic SDK for Linux from https://github.com/50ButtonsEach/fliclib-linux-hci
2. Run the daemon:
   ```bash
   ./flicd -f flic.sqlite
   ```
3. Pair your button using the provided tools

### Docker Considerations

- If running Flic daemon on the same host, use `--network host`
- If running on a different host, set `FLIC_DAEMON_IP` to that host's IP
- Ensure the Flic daemon port (default 5551) is accessible

## Troubleshooting

### Flic Button Not Responding

1. **Check Flic daemon is running:**
   ```bash
   # Check if daemon is listening
   netstat -an | grep 5551
   ```

2. **Verify MAC address is correct:**
   - Check your `.env` file
   - Ensure format is `XX:XX:XX:XX:XX:XX`

3. **Check container logs:**
   ```bash
   docker logs sensibo-flic
   ```

4. **Network connectivity:**
   - If using Docker, ensure proper network configuration
   - Try `--network host` mode

### Sensibo API Errors

1. **Verify API key and device ID:**
   ```bash
   curl http://localhost:5000/api/status
   ```

2. **Check Sensibo service status:**
   - Visit https://home.sensibo.com
   - Ensure your device is online

3. **API rate limits:**
   - Sensibo has rate limits; avoid excessive requests

### Container Won't Start

1. **Check environment variables:**
   ```bash
   docker run --rm --env-file .env sensibo-flic-server env
   ```

2. **View startup logs:**
   ```bash
   docker logs sensibo-flic
   ```

## Project Structure

```
FlicOnHeater/
├── app/
│   ├── main.py              # Flask server and entry point
│   ├── sensibo_client.py    # Sensibo API client
│   └── flic_client.py       # Flic button listener
├── requirements.txt         # Python dependencies
├── Dockerfile              # Docker configuration
├── .env.example            # Example environment variables
└── README.md              # This file
```

## Contributing

Feel free to submit issues and enhancement requests!

## License

This project is provided as-is for personal use.

## Acknowledgments

- [Sensibo](https://sensibo.com/) - Smart AC controller
- [Flic](https://flic.io/) - Smart button
- [pysensibo](https://github.com/andrey-git/pysensibo) - Python Sensibo library
- [fliclib-linux-hci](https://github.com/50ButtonsEach/fliclib-linux-hci) - Flic Linux library
