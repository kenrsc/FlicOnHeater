"""
Sensibo Client Module
Handles all interactions with the Sensibo API for AC control.
"""

import os
import logging
import asyncio
from aiohttp import ClientSession
from pysensibo import SensiboClient as PySensiboClient

logger = logging.getLogger(__name__)


class SensiboClient:
    """Client for interacting with Sensibo API to control AC units."""
    
    def __init__(self, api_key=None, device_id=None):
        """
        Initialize the Sensibo client.
        
        Args:
            api_key: Sensibo API key (defaults to SENSIBO_API_KEY env var)
            device_id: Device ID to control (defaults to SENSIBO_DEVICE_ID env var)
        """
        self.api_key = api_key or os.getenv('SENSIBO_API_KEY')
        self.device_id = device_id or os.getenv('SENSIBO_DEVICE_ID')
        
        if not self.api_key:
            raise ValueError("SENSIBO_API_KEY is required")
        if not self.device_id:
            raise ValueError("SENSIBO_DEVICE_ID is required")
        
        self.client = None
        self.session = None
        self.loop = None
        logger.info(f"Initialized Sensibo client for device: {self.device_id}")
    
    def _ensure_loop(self):
        """Ensure we have an event loop."""
        if self.loop is None or self.loop.is_closed():
            try:
                self.loop = asyncio.get_event_loop()
            except RuntimeError:
                self.loop = asyncio.new_event_loop()
                asyncio.set_event_loop(self.loop)
        return self.loop
    
    async def _async_get_or_create_client(self):
        """Get or create the async Sensibo client."""
        if self.client is None:
            # Create session in the event loop
            if self.session is None:
                self.session = ClientSession()
            self.client = PySensiboClient(self.api_key, session=self.session)
        return self.client
    
    def _run_async(self, coro):
        """Run an async coroutine in a synchronous context."""
        loop = self._ensure_loop()
        return loop.run_until_complete(coro)
    
    def get_current_state(self):
        """
        Retrieve the current state of the AC unit.
        
        Returns:
            dict: Current AC state including on/off, temperature, mode, fan level
        """
        async def _get_state():
            client = await self._async_get_or_create_client()
            devices = await client.async_get_devices()
            return devices
        
        try:
            # Get device measurements and AC state
            devices_response = self._run_async(_get_state())
            
            # Handle different response formats
            if isinstance(devices_response, dict):
                # If response is a dict with 'result' key
                devices = devices_response.get('result', [devices_response])
            elif isinstance(devices_response, list):
                devices = devices_response
            else:
                devices = [devices_response]
            
            device = next((d for d in devices if d.get('id') == self.device_id), None)
            
            if not device:
                raise ValueError(f"Device {self.device_id} not found. Available devices: {[d.get('id') for d in devices]}")
            
            ac_state = device.get('acState', {})
            measurements = device.get('measurements', {})
            
            state = {
                'on': ac_state.get('on', False),
                'target_temperature': ac_state.get('targetTemperature'),
                'temperature_unit': ac_state.get('temperatureUnit', 'C'),
                'mode': ac_state.get('mode', 'cool'),
                'fan_level': ac_state.get('fanLevel', 'auto'),
                'swing': ac_state.get('swing', 'stopped'),
                'current_temperature': measurements.get('temperature'),
                'humidity': measurements.get('humidity')
            }
            
            logger.info(f"Current AC state: {state}")
            return state
            
        except Exception as e:
            logger.error(f"Error getting current state: {e}")
            raise
    
    def set_ac_state(self, on=None, target_temp=None, mode=None, fan_level=None, swing=None):
        """
        Set the desired state of the AC unit.
        
        Args:
            on: Turn AC on (True) or off (False)
            target_temp: Target temperature (int or float)
            mode: Operating mode ('cool', 'heat', 'fan', 'dry', 'auto')
            fan_level: Fan level ('low', 'medium', 'high', 'auto')
            swing: Swing mode ('stopped', 'rangeFull', etc.)
        
        Returns:
            dict: New AC state after the change
        """
        try:
            # Build the state change dictionary with only provided parameters
            new_state = {}
            
            if on is not None:
                new_state['on'] = on
            if target_temp is not None:
                new_state['targetTemperature'] = target_temp
            if mode is not None:
                new_state['mode'] = mode
            if fan_level is not None:
                new_state['fanLevel'] = fan_level
            if swing is not None:
                new_state['swing'] = swing
            
            if not new_state:
                logger.warning("No state changes provided")
                return self.get_current_state()
            
            logger.info(f"Setting AC state: {new_state}")
            
            async def _set_state():
                client = await self._async_get_or_create_client()
                result = await client.async_set_ac_states(self.device_id, new_state)
                return result
            
            # Send the state change to Sensibo
            result = self._run_async(_set_state())
            
            logger.info(f"AC state updated successfully: {result}")
            
            # Return the current state after the change
            return self.get_current_state()
            
        except Exception as e:
            logger.error(f"Error setting AC state: {e}")
            raise
    
    def toggle_power(self):
        """
        Toggle the AC power state (ON -> OFF or OFF -> ON).
        
        Returns:
            dict: New AC state after toggling
        """
        try:
            current_state = self.get_current_state()
            current_power = current_state.get('on', False)
            new_power = not current_power
            
            logger.info(f"Toggling AC power from {current_power} to {new_power}")
            
            return self.set_ac_state(on=new_power)
            
        except Exception as e:
            logger.error(f"Error toggling power: {e}")
            raise
    
    def close(self):
        """Close the client session."""
        if self.session:
            try:
                self._run_async(self.session.close())
            except:
                pass
        if self.loop and not self.loop.is_closed():
            try:
                self.loop.close()
            except:
                pass
