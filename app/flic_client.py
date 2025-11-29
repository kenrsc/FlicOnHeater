"""
Flic Client Module
Handles connection to Flic daemon and button press events.
"""

import os
import logging
import threading
import time

# Try to import fliclib (Linux-only), gracefully handle if not available
try:
    from fliclib import FlicClient, ButtonConnectionChannel, ClickType
    FLIC_AVAILABLE = True
except ImportError:
    FLIC_AVAILABLE = False
    logger_import = logging.getLogger(__name__)
    logger_import.warning("fliclib not available (Linux-only). Flic button functionality will be disabled.")

logger = logging.getLogger(__name__)


class FlicButtonListener:
    """Listener for Flic button events that triggers AC control."""
    
    def __init__(self, sensibo_client, mac_address=None, daemon_ip=None, daemon_port=None):
        """
        Initialize the Flic button listener.
        
        Args:
            sensibo_client: Instance of SensiboClient to control AC
            mac_address: MAC address of the Flic button (defaults to FLIC_MAC_ADDRESS env var)
            daemon_ip: IP address of Flic daemon (defaults to FLIC_DAEMON_IP env var)
            daemon_port: Port of Flic daemon (defaults to FLIC_DAEMON_PORT env var)
        """
        self.sensibo_client = sensibo_client
        self.mac_address = mac_address or os.getenv('FLIC_MAC_ADDRESS')
        self.daemon_ip = daemon_ip or os.getenv('FLIC_DAEMON_IP', '127.0.0.1')
        self.daemon_port = int(daemon_port or os.getenv('FLIC_DAEMON_PORT', '5551'))
        
        if not self.mac_address:
            raise ValueError("FLIC_MAC_ADDRESS is required")
        
        self.client = None
        self.channel = None
        self.running = False
        self.thread = None
        
        logger.info(f"Initialized Flic listener for button: {self.mac_address}")
        logger.info(f"Flic daemon: {self.daemon_ip}:{self.daemon_port}")
    
    def handle_button_press(self, channel, click_type, was_queued, time_diff):
        """
        Callback function executed when the Flic button is pressed.
        
        Args:
            channel: The button connection channel
            click_type: Type of click (ButtonClick, ButtonSingleClick, ButtonDoubleClick, ButtonHold)
            was_queued: Whether the event was queued
            time_diff: Time difference since last event
        """
        try:
            click_type_name = click_type.name if hasattr(click_type, 'name') else str(click_type)
            logger.info(f"Button press detected: {click_type_name} (queued: {was_queued}, time_diff: {time_diff})")
            
            # Trigger AC toggle on single click
            if FLIC_AVAILABLE and (click_type == ClickType.ButtonSingleClick or click_type == ClickType.ButtonClick):
                logger.info("Single click detected - toggling AC power")
                result = self.sensibo_client.toggle_power()
                logger.info(f"AC toggled successfully. New state: on={result.get('on')}")
            else:
                logger.info(f"Ignoring {click_type_name} - only single clicks trigger AC toggle")
                
        except Exception as e:
            logger.error(f"Error handling button press: {e}", exc_info=True)
    
    def on_create_connection_channel_response(self, channel, error, connection_status):
        """Callback when connection channel is created."""
        if error:
            logger.error(f"Failed to create connection channel: {error}")
            return
        
        logger.info(f"Connection channel created. Status: {connection_status}")
    
    def on_connection_status_changed(self, channel, connection_status, disconnect_reason):
        """Callback when connection status changes."""
        logger.info(f"Connection status changed: {connection_status}")
        if disconnect_reason:
            logger.warning(f"Disconnect reason: {disconnect_reason}")
    
    def on_button_click_or_hold(self, channel, click_type, was_queued, time_diff):
        """Callback for button click or hold events."""
        self.handle_button_press(channel, click_type, was_queued, time_diff)
    
    def start_listening(self):
        """
        Start listening for Flic button events in a background thread.
        """
        if not FLIC_AVAILABLE:
            logger.warning("Flic library not available - button listener disabled (API endpoints still work)")
            return
        
        if self.running:
            logger.warning("Flic listener is already running")
            return
        
        self.running = True
        self.thread = threading.Thread(target=self._listen_loop, daemon=True)
        self.thread.start()
        logger.info("Flic listener thread started")
    
    def _listen_loop(self):
        """
        Main loop for listening to Flic button events.
        Runs in a separate thread.
        """
        retry_delay = 5
        max_retry_delay = 60
        
        while self.running:
            try:
                logger.info(f"Connecting to Flic daemon at {self.daemon_ip}:{self.daemon_port}")
                
                # Create Flic client
                self.client = FlicClient(self.daemon_ip, self.daemon_port)
                
                # Create connection channel for the button
                self.channel = ButtonConnectionChannel(self.mac_address)
                
                # Set up event handlers
                self.channel.on_create_connection_channel_response = self.on_create_connection_channel_response
                self.channel.on_connection_status_changed = self.on_connection_status_changed
                self.channel.on_button_click_or_hold = self.on_button_click_or_hold
                
                # Add the channel to the client
                self.client.add_connection_channel(self.channel)
                
                logger.info("Connected to Flic daemon, listening for button events...")
                
                # Start the event loop (this blocks until connection is lost)
                self.client.handle_events()
                
            except ConnectionRefusedError:
                logger.error(f"Connection refused to Flic daemon at {self.daemon_ip}:{self.daemon_port}")
                logger.info(f"Retrying in {retry_delay} seconds...")
                time.sleep(retry_delay)
                retry_delay = min(retry_delay * 2, max_retry_delay)
                
            except Exception as e:
                logger.error(f"Error in Flic listener loop: {e}", exc_info=True)
                logger.info(f"Retrying in {retry_delay} seconds...")
                time.sleep(retry_delay)
                retry_delay = min(retry_delay * 2, max_retry_delay)
            
            finally:
                if self.client:
                    try:
                        self.client.close()
                    except:
                        pass
                    self.client = None
                    self.channel = None
        
        logger.info("Flic listener stopped")
    
    def stop(self):
        """Stop the Flic listener."""
        logger.info("Stopping Flic listener...")
        self.running = False
        
        if self.client:
            try:
                self.client.close()
            except:
                pass
        
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=5)
        
        logger.info("Flic listener stopped")
