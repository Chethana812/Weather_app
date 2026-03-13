"""
Weather API Service Module
Handles all interactions with the OpenWeatherMap API
"""
import math
import io
import requests
from typing import Dict, Optional, Tuple

try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


class WeatherAPI:
    """Service class for fetching weather data from OpenWeatherMap API"""
    
    def __init__(self, api_key: str):
        """
        Initialize the Weather API service
        
        Args:
            api_key: OpenWeatherMap API key
        """
        self.api_key = api_key
        self.base_url = "https://api.openweathermap.org/data/2.5"
        self.geocoding_url = "https://api.openweathermap.org/geo/1.0"
        
    def get_location_suggestions(self, location: str, limit: int = 10, country_code: str = None) -> list:
        """
        Get multiple location suggestions for autocomplete
        
        Args:
            location: Partial location name
            limit: Maximum number of suggestions to return
            country_code: Optional country code filter (e.g., "IN" for India)
            
        Returns:
            List of dictionaries with location info (name, country, state, lat, lon)
        """
        try:
            url = f"{self.geocoding_url}/direct"
            params = {
                "q": location,
                "limit": limit,
                "appid": self.api_key
            }
            
            # Add country code filter if provided
            if country_code:
                params["q"] = f"{location},{country_code}"
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if not isinstance(data, list):
                print(f"Geocoding API returned unexpected type: {type(data)} - {str(data)[:200]}")
                return []
            
            suggestions = []
            for item in data:
                name = item.get("name", "")
                country = item.get("country", "")
                state = item.get("state", "")
                
                # Filter for India if country_code is IN, or include all if not specified
                if country_code and country != country_code:
                    continue
                
                # Format display name
                if state:
                    display_name = f"{name}, {state}, {country}"
                else:
                    display_name = f"{name}, {country}"
                
                suggestions.append({
                    "display": display_name,
                    "name": name,
                    "country": country,
                    "state": state,
                    "lat": item.get("lat"),
                    "lon": item.get("lon")
                })
            
            return suggestions
        except requests.exceptions.HTTPError as e:
            if e.response is not None and getattr(e.response, 'status_code', None) == 401:
                print("Invalid API key (401). Get a new key from https://openweathermap.org/api")
            else:
                print(f"Geocoding API HTTP error: {e}")
            if hasattr(e, 'response') and e.response is not None and hasattr(e.response, 'text'):
                print(f"Response: {e.response.text[:300]}")
            return []
        except requests.exceptions.RequestException as e:
            print(f"Error getting location suggestions (network): {e}")
            return []
        except Exception as e:
            print(f"Error getting location suggestions: {e}")
            return []
    
    def get_coordinates(self, location: str) -> Optional[Tuple[float, float]]:
        """
        Get latitude and longitude for a given location name
        
        Args:
            location: City name or location string
            
        Returns:
            Tuple of (latitude, longitude) or None if not found
        """
        try:
            url = f"{self.geocoding_url}/direct"
            params = {
                "q": location,
                "limit": 1,
                "appid": self.api_key
            }
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if data and len(data) > 0:
                return (data[0]["lat"], data[0]["lon"])
            return None
        except Exception as e:
            print(f"Error getting coordinates: {e}")
            return None
    
    def get_current_weather(self, lat: float, lon: float, units: str = "metric") -> Optional[Dict]:
        """
        Get current weather data for given coordinates
        
        Args:
            lat: Latitude
            lon: Longitude
            units: Temperature units ("metric" for Celsius, "imperial" for Fahrenheit)
            
        Returns:
            Dictionary containing current weather data or None if error
        """
        try:
            url = f"{self.base_url}/weather"
            params = {
                "lat": lat,
                "lon": lon,
                "appid": self.api_key,
                "units": units
            }
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error fetching current weather: {e}")
            return None
        except Exception as e:
            print(f"Unexpected error: {e}")
            return None
    
    def get_forecast(self, lat: float, lon: float, units: str = "metric") -> Optional[Dict]:
        """
        Get 5-day weather forecast with 3-hour intervals
        
        Args:
            lat: Latitude
            lon: Longitude
            units: Temperature units ("metric" for Celsius, "imperial" for Fahrenheit)
            
        Returns:
            Dictionary containing forecast data or None if error
        """
        try:
            url = f"{self.base_url}/forecast"
            params = {
                "lat": lat,
                "lon": lon,
                "appid": self.api_key,
                "units": units
            }
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error fetching forecast: {e}")
            return None
        except Exception as e:
            print(f"Unexpected error: {e}")
            return None
    
    def get_one_call_forecast(self, lat: float, lon: float, units: str = "metric") -> Optional[Dict]:
        """
        Get comprehensive forecast including hourly and daily data
        Note: Requires One Call API subscription (free tier available)
        
        Args:
            lat: Latitude
            lon: Longitude
            units: Temperature units ("metric" for Celsius, "imperial" for Fahrenheit)
            
        Returns:
            Dictionary containing comprehensive forecast or None if error
        """
        try:
            url = f"https://api.openweathermap.org/data/3.0/onecall"
            params = {
                "lat": lat,
                "lon": lon,
                "appid": self.api_key,
                "units": units,
                "exclude": "minutely,alerts"
            }
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error fetching one call forecast: {e}")
            return None
        except Exception as e:
            print(f"Unexpected error: {e}")
            return None
    
    @staticmethod
    def _lat_lon_to_tile(lat: float, lon: float, zoom: int) -> Tuple[int, int]:
        """Convert lat/lon to tile x,y (Web Mercator)."""
        n = 2 ** zoom
        x = int((lon + 180) / 360 * n)
        lat_rad = math.radians(lat)
        y = int((1 - math.asinh(math.tan(lat_rad)) / math.pi) / 2 * n)
        return x, y
    
    def _fetch_tile(self, base_url: str, z: int, x: int, y: int, **params) -> Optional[bytes]:
        """Fetch a single map tile; returns PNG bytes or None."""
        try:
            url = f"{base_url}/{z}/{x}/{y}.png"
            headers = {"User-Agent": "WeatherApp/1.0 (Python)"}
            r = requests.get(url, params=params, timeout=10, headers=headers)
            r.raise_for_status()
            return r.content
        except Exception as e:
            print(f"Tile fetch error {z}/{x}/{y}: {e}")
            return None
    
    def get_map_image(self, lat: float, lon: float, layer: str = "clouds_new",
                      zoom: int = 8, grid_size: int = 3) -> Optional["Image.Image"]:
        """
        Build a composite map image centered on (lat, lon). Requires Pillow.
        """
        if not HAS_PIL:
            return None
        
        cx, cy = self._lat_lon_to_tile(lat, lon, zoom)
        tile_size = 256
        size = grid_size * tile_size
        
        osm_base = "https://tile.openstreetmap.org"
        owm_base = "https://tile.openweathermap.org/map/" + layer
        
        base_img = Image.new("RGB", (size, size), (200, 220, 240))
        overlay_img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        
        offset = grid_size // 2
        for row in range(grid_size):
            for col in range(grid_size):
                tx = cx - offset + col
                ty = cy - offset + row
                osm_data = self._fetch_tile(osm_base, zoom, tx, ty)
                if osm_data:
                    try:
                        tile = Image.open(io.BytesIO(osm_data)).convert("RGB")
                        base_img.paste(tile, (col * tile_size, row * tile_size))
                    except Exception:
                        pass
                owm_data = self._fetch_tile(owm_base, zoom, tx, ty, appid=self.api_key)
                if owm_data:
                    try:
                        tile = Image.open(io.BytesIO(owm_data)).convert("RGBA")
                        overlay_img.paste(tile, (col * tile_size, row * tile_size))
                    except Exception:
                        pass
        
        base_img = base_img.convert("RGBA")
        composite = Image.alpha_composite(base_img, overlay_img)
        out = composite.convert("RGB")
        
        try:
            from PIL import ImageDraw
            center = size // 2
            draw = ImageDraw.Draw(out)
            r = 8
            draw.ellipse([center - r, center - r, center + r, center + r],
                         outline=(200, 20, 20), width=3)
            draw.ellipse([center - 3, center - 3, center + 3, center + 3],
                         fill=(200, 20, 20))
        except Exception:
            pass
        
        return out
