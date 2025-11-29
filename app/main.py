"""
Main Server Module
Entry point for the Sensibo-Flic automation server.
Runs Flask API server and Flic button listener concurrently.
"""

import os
import logging
from flask import Flask, jsonify, request
from dotenv import load_dotenv

from sensibo_client import SensiboClient
from flic_client import FlicButtonListener

# Load environment variables from .env file
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)

# Global clients (initialized in main)
sensibo_client = None
flic_listener = None


@app.route('/api/status', methods=['GET'])
def get_status():
    """
    GET /api/status
    Returns the current state of the AC unit.
    
    Returns:
        JSON: Current AC state including on/off, temperature, mode, etc.
    """
    try:
        state = sensibo_client.get_current_state()
        return jsonify({
            'success': True,
            'data': state
        }), 200
    except Exception as e:
        logger.error(f"Error getting status: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/toggle', methods=['POST'])
def toggle_power():
    """
    POST /api/toggle
    Toggles the AC power state (ON -> OFF or OFF -> ON).
    
    Returns:
        JSON: New AC state after toggling
    """
    try:
        new_state = sensibo_client.toggle_power()
        return jsonify({
            'success': True,
            'data': new_state,
            'message': f"AC power toggled to {'ON' if new_state.get('on') else 'OFF'}"
        }), 200
    except Exception as e:
        logger.error(f"Error toggling power: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/set', methods=['POST'])
def set_state():
    """
    POST /api/set
    Sets the AC state based on JSON payload.
    
    Expected JSON payload:
    {
        "on": true/false,
        "target_temp": 24,
        "mode": "cool",
        "fan_level": "high",
        "swing": "stopped"
    }
    
    Returns:
        JSON: New AC state after the change
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'error': 'No JSON data provided'
            }), 400
        
        # Extract parameters from request
        on = data.get('on')
        target_temp = data.get('target_temp')
        mode = data.get('mode')
        fan_level = data.get('fan_level')
        swing = data.get('swing')
        
        # Set the AC state
        new_state = sensibo_client.set_ac_state(
            on=on,
            target_temp=target_temp,
            mode=mode,
            fan_level=fan_level,
            swing=swing
        )
        
        return jsonify({
            'success': True,
            'data': new_state,
            'message': 'AC state updated successfully'
        }), 200
        
    except Exception as e:
        logger.error(f"Error setting state: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/health', methods=['GET'])
def health_check():
    """
    GET /health
    Health check endpoint for monitoring.
    
    Returns:
        JSON: Server health status
    """
    return jsonify({
        'status': 'healthy',
        'service': 'sensibo-flic-server',
        'flic_listener_running': flic_listener.running if flic_listener else False
    }), 200


def main():
    """Main entry point for the application."""
    global sensibo_client, flic_listener
    
    logger.info("Starting Sensibo-Flic Automation Server...")
    
    # Validate required environment variables
    required_vars = [
        'SENSIBO_API_KEY',
        'SENSIBO_DEVICE_ID',
        'FLIC_MAC_ADDRESS'
    ]
    
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    if missing_vars:
        logger.error(f"Missing required environment variables: {', '.join(missing_vars)}")
        logger.error("Please set these variables in your .env file or environment")
        return
    
    try:
        # Initialize Sensibo client
        logger.info("Initializing Sensibo client...")
        sensibo_client = SensiboClient()
        
        # Test Sensibo connection
        logger.info("Testing Sensibo connection...")
        current_state = sensibo_client.get_current_state()
        logger.info(f"Successfully connected to Sensibo. AC is currently {'ON' if current_state.get('on') else 'OFF'}")
        
        # Initialize Flic button listener
        logger.info("Initializing Flic button listener...")
        flic_listener = FlicButtonListener(sensibo_client)
        
        # Start Flic listener in background thread
        logger.info("Starting Flic button listener...")
        flic_listener.start_listening()
        
        # Get Flask configuration
        flask_port = int(os.getenv('FLASK_PORT', 5000))
        flask_host = os.getenv('FLASK_HOST', '0.0.0.0')
        
        # Start Flask server
        logger.info(f"Starting Flask server on {flask_host}:{flask_port}")
        logger.info("API Endpoints:")
        logger.info(f"  GET  http://{flask_host}:{flask_port}/api/status - Get AC status")
        logger.info(f"  POST http://{flask_host}:{flask_port}/api/toggle - Toggle AC power")
        logger.info(f"  POST http://{flask_host}:{flask_port}/api/set - Set AC state")
        logger.info(f"  GET  http://{flask_host}:{flask_port}/health - Health check")
        
        app.run(host=flask_host, port=flask_port, debug=False)
        
    except KeyboardInterrupt:
        logger.info("Received shutdown signal...")
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
    finally:
        # Cleanup
        if flic_listener:
            flic_listener.stop()
        logger.info("Server stopped")


if __name__ == '__main__':
    main()
