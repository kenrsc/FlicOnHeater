# Quick Start Guide - Mac Testing

This guide will help you run the Sensibo-Flic server locally on your Mac for testing.

## ⚠️ Important Notes

- **Flic button will NOT work on Mac** (fliclib is Linux-only)
- **All API endpoints work perfectly** for controlling your Sensibo AC
- Use this for testing the Sensibo integration before deploying to Linux

## 🚀 Setup Steps

### 1. Create Virtual Environment

```bash
cd /Users/kenrsc/src/FlicOnHeater
python3 -m venv venv
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment

Your `.env` file is already configured with:
- Sensibo API credentials ✅
- Flask port: 5001 (avoiding macOS AirPlay on port 5000)

### 4. Run the Server

```bash
source venv/bin/activate  # if not already activated
python app/main.py
```

You should see:
```
Successfully connected to Sensibo. AC is currently OFF
Flic library not available - button listener disabled (API endpoints still work)
Starting Flask server on 0.0.0.0:5001
```

## 🧪 Testing the API

### Health Check
```bash
curl http://localhost:5001/health
```

### Get AC Status
```bash
curl http://localhost:5001/api/status
```

### Toggle AC Power
```bash
curl -X POST http://localhost:5001/api/toggle
```

### Set AC State
```bash
curl -X POST http://localhost:5001/api/set \
  -H "Content-Type: application/json" \
  -d '{
    "on": true,
    "target_temp": 24,
    "mode": "cool",
    "fan_level": "high"
  }'
```

## 📊 Example Response

```json
{
  "success": true,
  "data": {
    "on": false,
    "target_temperature": 24,
    "temperature_unit": "C",
    "mode": "heat",
    "fan_level": "auto",
    "swing": "stopped",
    "current_temperature": 23.9,
    "humidity": 37.8
  }
}
```

## 🐳 Next Steps: Deploy to Linux

Once you've tested the API locally, deploy to your Linux server:

1. Copy the project to your Linux server
2. Ensure Flic daemon is running
3. Build and run with Docker:
   ```bash
   docker build -t sensibo-flic-server .
   docker run -d --name sensibo-flic --network host --env-file .env sensibo-flic-server
   ```

## 🛑 Stopping the Server

Press `Ctrl+C` in the terminal where the server is running.

## 🔧 Troubleshooting

### Port Already in Use
If port 5001 is also in use, change `FLASK_PORT` in `.env`:
```bash
FLASK_PORT=5002
```

### Sensibo API Errors
- Verify your API key at https://home.sensibo.com/me/api
- Check your device ID is correct
- Ensure your Sensibo device is online

## 📝 What's Working

✅ Flask API server  
✅ Sensibo API integration  
✅ All HTTP endpoints  
✅ AC status retrieval  
✅ AC control (toggle, set state)  
❌ Flic button (Linux-only)  

The Flic button will work once deployed to Linux with the Flic daemon running!
