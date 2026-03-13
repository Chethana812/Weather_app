
"""
Weather App - Main GUI Application
A graphical weather application with Tkinter
"""
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from weather_api import WeatherAPI
from datetime import datetime, timedelta
import json
import os
import threading
from typing import Optional, Tuple

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


class WeatherApp:
    """Main application class for the Weather GUI"""
    
    def __init__(self, root):
        """Initialize the weather application"""
        self.root = root
        self.root.title("Weather App")
        self.root.geometry("900x700")
        self.root.resizable(True, True)
        
        # Try to load API key from config file or environment
        self.api_key = self.load_api_key()
        if not self.api_key:
            self.show_api_key_dialog()
        
        self.weather_api = WeatherAPI(self.api_key)
        self.current_units = "metric"  # "metric" for Celsius, "imperial" for Fahrenheit
        self.current_location = None
        self.current_coords = None
        
        # Create GUI components
        self.create_widgets()
        
    def load_api_key(self) -> Optional[str]:
        """Load API key from config.json or environment variable"""
        # Check environment variable first
        api_key = os.getenv("OPENWEATHER_API_KEY")
        if api_key:
            return api_key
        
        # Check config file
        if os.path.exists("config.json"):
            try:
                with open("config.json", "r") as f:
                    config = json.load(f)
                    return config.get("api_key")
            except Exception:
                pass
        return None
    
    def save_api_key(self, api_key: str):
        """Save API key to config.json"""
        config = {"api_key": api_key}
        with open("config.json", "w") as f:
            json.dump(config, f, indent=2)
    
    def show_api_key_dialog(self):
        """Show dialog to enter API key"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Set API Key")
        dialog.geometry("420x180")
        dialog.transient(self.root)
        dialog.grab_set()
        
        tk.Label(dialog, text="OpenWeatherMap API Key:", font=("Arial", 10)).pack(pady=(10, 2))
        tk.Label(dialog, text="(Get a free key at openweathermap.org/api — invalid key causes 'No locations found')",
                 font=("Arial", 8), fg="gray").pack()
        api_key_entry = tk.Entry(dialog, width=40, show="*")
        api_key_entry.pack(pady=5)
        api_key_entry.focus()
        
        def save_and_close():
            api_key = api_key_entry.get().strip()
            if api_key:
                self.api_key = api_key
                self.weather_api.api_key = api_key
                self.save_api_key(api_key)
                dialog.destroy()
                self.update_status("API key updated. Try searching again.")
            else:
                messagebox.showerror("Error", "Please enter a valid API key")
        
        tk.Button(dialog, text="Save", command=save_and_close, width=15).pack(pady=10)
        api_key_entry.bind("<Return>", lambda e: save_and_close())
    
    def create_widgets(self):
        """Create all GUI widgets"""
        # Main container
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # Bind click events to hide suggestions when clicking outside
        self.root.bind("<Button-1>", self.on_root_click)
        
        # Menu for API key
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Settings", menu=file_menu)
        file_menu.add_command(label="Set API Key...", command=self.show_api_key_dialog)
        
        # Header frame
        header_frame = ttk.Frame(main_frame)
        header_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Title
        title_label = tk.Label(header_frame, text="Weather App", 
                               font=("Arial", 24, "bold"), fg="#2c3e50")
        title_label.pack(side=tk.LEFT)
        
        # Unit toggle button
        self.unit_button = tk.Button(header_frame, text="°C", 
                                     command=self.toggle_units,
                                     font=("Arial", 12), bg="#3498db", fg="white",
                                     relief=tk.RAISED, padx=10, pady=5)
        self.unit_button.pack(side=tk.RIGHT, padx=5)
        
        # Location input frame
        input_frame = ttk.LabelFrame(main_frame, text="Location", padding="10")
        input_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        input_frame.columnconfigure(1, weight=1)
        
        # First row: Label, Entry, Filter, Search button
        tk.Label(input_frame, text="Enter Location:", font=("Arial", 10)).grid(row=0, column=0, padx=5, sticky=tk.W)
        
        # Location entry
        self.location_entry = tk.Entry(input_frame, font=("Arial", 11), width=30)
        self.location_entry.grid(row=0, column=1, padx=5, sticky=(tk.W, tk.E))
        self.location_entry.bind("<KeyRelease>", self.on_location_entry_change)
        self.location_entry.bind("<Return>", self.on_return_key)
        self.location_entry.bind("<Down>", lambda e: self.on_arrow_key("down"))
        self.location_entry.bind("<Up>", lambda e: self.on_arrow_key("up"))
        self.location_entry.bind("<Escape>", lambda e: self.hide_suggestions())
        
        # Country filter option
        filter_frame = ttk.Frame(input_frame)
        filter_frame.grid(row=0, column=2, padx=5, sticky=tk.W)
        
        self.filter_india = tk.BooleanVar(value=True)  # Default to India filter
        filter_check = tk.Checkbutton(filter_frame, text="India Only", variable=self.filter_india,
                                     font=("Arial", 9), command=self.on_filter_change)
        filter_check.pack()
        
        search_button = tk.Button(input_frame, text="Search", command=self.fetch_weather,
                                 font=("Arial", 11), bg="#27ae60", fg="white",
                                 relief=tk.RAISED, padx=15, pady=5)
        search_button.grid(row=0, column=3, padx=5, sticky=tk.W)
        
        # Suggestions shown in popup (listbox created in show_suggestions)
        self.suggestions_listbox = None
        self.location_suggestions = []
        self.selected_suggestion_index = -1
        self._suggestions_popup = None
        self._suggestions_debounce_id = None
        
        # Current weather frame
        current_frame = ttk.LabelFrame(main_frame, text="Current Weather", padding="10")
        current_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        current_frame.columnconfigure(0, weight=1)
        
        self.current_weather_label = tk.Label(current_frame, text="Enter a location to see weather data",
                                              font=("Arial", 12), fg="#7f8c8d")
        self.current_weather_label.pack(pady=20)
        
        # Forecast frame (using notebook for tabs)
        forecast_notebook = ttk.Notebook(main_frame)
        forecast_notebook.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S))
        main_frame.rowconfigure(3, weight=1)
        
        # Hourly forecast tab
        hourly_frame = ttk.Frame(forecast_notebook, padding="10")
        forecast_notebook.add(hourly_frame, text="Hourly Forecast")
        
        hourly_scroll = scrolledtext.ScrolledText(hourly_frame, wrap=tk.NONE,
                                                  font=("Consolas", 10), height=10)
        hourly_scroll.pack(fill=tk.BOTH, expand=True)
        self.hourly_text = hourly_scroll
        
        # Daily forecast tab
        daily_frame = ttk.Frame(forecast_notebook, padding="10")
        forecast_notebook.add(daily_frame, text="Daily Forecast")
        
        daily_scroll = scrolledtext.ScrolledText(daily_frame, wrap=tk.NONE,
                                                 font=("Consolas", 10), height=10)
        daily_scroll.pack(fill=tk.BOTH, expand=True)
        self.daily_text = daily_scroll
        
        # Map tab - real-time weather map
        map_frame = ttk.Frame(forecast_notebook, padding="10")
        forecast_notebook.add(map_frame, text="Map")
        map_frame.columnconfigure(0, weight=1)
        map_frame.rowconfigure(1, weight=1)
        
        map_controls = ttk.Frame(map_frame)
        map_controls.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 5))
        map_controls.columnconfigure(1, weight=1)
        
        ttk.Label(map_controls, text="Layer:").grid(row=0, column=0, padx=(0, 5))
        self.map_layer_var = tk.StringVar(value="clouds_new")
        map_layer_combo = ttk.Combobox(map_controls, textvariable=self.map_layer_var,
                                       values=["clouds_new", "precipitation_new", "temp_new", "wind_new"],
                                       state="readonly", width=18)
        map_layer_combo.grid(row=0, column=1, padx=5)
        # Bind combobox to auto-refresh the map when changed
        map_layer_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_map())
        
        self.map_refresh_btn = tk.Button(map_controls, text="Refresh map", command=self.refresh_map,
                                         font=("Arial", 9), bg="#3498db", fg="white", relief=tk.RAISED, padx=10, pady=3)
        self.map_refresh_btn.grid(row=0, column=2, padx=5)
        
        self.map_placeholder = tk.Label(map_frame, text="Search a location to see the weather map.",
                                         font=("Arial", 11), fg="#7f8c8d")
        self.map_placeholder.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.map_label = tk.Label(map_frame)  # Will hold the map image
        self._map_photo = None  # Keep reference to avoid GC
        self._map_job = None  # Pending after() for load
        
        # Status bar
        self.status_label = tk.Label(main_frame, text="Ready", relief=tk.SUNKEN,
                                    anchor=tk.W, font=("Arial", 9), fg="#7f8c8d")
        self.status_label.grid(row=4, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(10, 0))
    
    def toggle_units(self):
        """Toggle between Celsius and Fahrenheit"""
        if self.current_units == "metric":
            self.current_units = "imperial"
            self.unit_button.config(text="°F")
        else:
            self.current_units = "metric"
            self.unit_button.config(text="°C")
        
        # Refresh weather data if location is set
        if self.current_coords:
            self.fetch_weather_for_coords()
    
    def update_status(self, message: str):
        """Update status bar message"""
        self.status_label.config(text=message)
        self.root.update_idletasks()
    
    def refresh_map(self):
        """Load and display the weather map for current location."""
        if not self.current_coords:
            self.update_status("Search a location first to view the map.")
            return
        if not HAS_PIL:
            self.update_status("Install Pillow to display the map.")
            return
        if self._map_job:
            self.root.after_cancel(self._map_job)
        self.map_placeholder.grid()
        self.map_label.grid_remove()
        self.update_status("Loading map...")
        self._map_job = self.root.after(50, self._do_load_map)
    
    def _do_load_map(self):
        """Fetch map image in a background thread and show when ready."""
        self._map_job = None
        lat, lon = self.current_coords
        layer = self.map_layer_var.get().strip() or "clouds_new"
        
        def load():
            try:
                img = self.weather_api.get_map_image(lat, lon, layer=layer, zoom=8, grid_size=3)
                self.root.after(0, lambda: self._show_map(img))
            except Exception as e:
                self.root.after(0, lambda: self._show_map_error(str(e)))
        
        threading.Thread(target=load, daemon=True).start()
    
    def _show_map(self, img):
        """Display the map image (called from main thread)."""
        if img is None:
            self.update_status("Map unavailable.")
            return
        try:
            max_side = 500
            w, h = img.size
            if w > max_side or h > max_side:
                r = min(max_side / w, max_side / h)
                from PIL import Image as PILImage
                resample = getattr(PILImage, "Resampling", PILImage).LANCZOS
                img = img.resize((int(w * r), int(h * r)), resample)
            self._map_photo = ImageTk.PhotoImage(img)
            self.map_label.config(image=self._map_photo)
            self.map_placeholder.grid_remove()
            self.map_label.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
            self.update_status("Map loaded. © OpenStreetMap © OpenWeatherMap")
        except Exception as e:
            self.update_status(f"Map error: {str(e)}")
    
    def _show_map_error(self, msg: str):
        self.update_status(f"Map error: {msg}")
        self.map_placeholder.config(text=f"Map could not be loaded: {msg}")
        self.map_placeholder.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
    
    def fetch_weather(self):
        """Fetch weather data for the entered location"""
        location = self.location_entry.get().strip()
        
        if not location:
            messagebox.showerror("Error", "Please enter a location")
            return
        
        # Hide suggestions when searching
        self.hide_suggestions()
        
        self.update_status("Fetching weather data...")
        
        try:
            # Get coordinates for location
            coords = self.weather_api.get_coordinates(location)
            
            if not coords:
                messagebox.showerror("Error", f"Location '{location}' not found. Please try again.")
                self.update_status("Error: Location not found")
                return
            
            lat, lon = coords
            self.current_coords = (lat, lon)
            self.current_location = location
            
            # Fetch current weather
            current_data = self.weather_api.get_current_weather(lat, lon, self.current_units)
            
            if not current_data:
                messagebox.showerror("Error", "Failed to fetch current weather data. Check your API key.")
                self.update_status("Error: Failed to fetch data")
                return
            
            # Fetch forecast
            forecast_data = self.weather_api.get_forecast(lat, lon, self.current_units)
            
            # Update displays
            self.display_current_weather(current_data)
            self.display_hourly_forecast(forecast_data)
            self.display_daily_forecast(forecast_data)
            
            self.update_status(f"Weather data loaded for {location}")
            self.refresh_map()
            
        except Exception as e:
            messagebox.showerror("Error", f"An error occurred: {str(e)}")
            self.update_status(f"Error: {str(e)}")
        finally:
            self.location_entry.focus_set()
    
    def display_current_weather(self, data: dict):
        try:
            city = data.get("name", "Unknown")
            country = data.get("sys", {}).get("country", "")
            temp = data.get("main", {}).get("temp", 0)
            feels_like = data.get("main", {}).get("feels_like", 0)
            humidity = data.get("main", {}).get("humidity", 0)
            pressure = data.get("main", {}).get("pressure", 0)
            wind_speed = data.get("wind", {}).get("speed", 0)
            wind_deg = data.get("wind", {}).get("deg", 0)
            
            weather_info = data.get("weather", [])
            description = weather_info[0].get("description", "").title() if weather_info else "Unknown"
            icon_code = weather_info[0].get("icon", "") if weather_info else ""
            
            unit_symbol = "°C" if self.current_units == "metric" else "°F"
            speed_unit = "m/s" if self.current_units == "metric" else "mph"
            
            # Wind direction
            wind_direction = self.get_wind_direction(wind_deg)
            
            weather_text = f"""
📍 {city}, {country}

🌡️  Temperature: {temp:.1f}{unit_symbol}
   Feels like: {feels_like:.1f}{unit_symbol}

☁️  Condition: {description}

💨 Wind: {wind_speed:.1f} {speed_unit} {wind_direction}

💧 Humidity: {humidity}%
📊 Pressure: {pressure} hPa
            """
            
            self.current_weather_label.config(text=weather_text.strip(), 
                                              font=("Arial", 11), fg="#2c3e50",
                                              justify=tk.LEFT)
        except Exception as e:
            self.current_weather_label.config(text=f"Error displaying weather: {str(e)}",
                                              fg="red")
    
    def display_hourly_forecast(self, forecast_data: Optional[dict]):
        """Display hourly forecast (next 24 hours from 3-hour intervals)"""
        self.hourly_text.delete(1.0, tk.END)
        
        if not forecast_data:
            self.hourly_text.insert(tk.END, "Forecast data not available")
            return
        
        try:
            unit_symbol = "°C" if self.current_units == "metric" else "°F"
            speed_unit = "m/s" if self.current_units == "metric" else "mph"
            
            forecasts = forecast_data.get("list", [])[:8]  # Next 24 hours (8 x 3-hour intervals)
            
            # Column widths for alignment (monospace font)
            w_time, w_temp, w_cond, w_wind, w_hum = 18, 10, 18, 12, 8
            total_len = w_time + w_temp + w_cond + w_wind + w_hum + 4  # +4 for spaces between
            
            header = f"{'Time':<{w_time}} {'Temp':<{w_temp}} {'Condition':<{w_cond}} {'Wind':<{w_wind}} {'Humidity':<{w_hum}}\n"
            self.hourly_text.insert(tk.END, header)
            self.hourly_text.insert(tk.END, "-" * total_len + "\n")
            
            for item in forecasts:
                dt = datetime.fromtimestamp(item.get("dt", 0))
                time_str = dt.strftime("%Y-%m-%d %H:%M")
                temp = item.get("main", {}).get("temp", 0)
                
                weather_info = item.get("weather", [])
                description = (weather_info[0].get("description", "") if weather_info else "")[:w_cond].title()
                
                wind_speed = item.get("wind", {}).get("speed", 0)
                humidity = item.get("main", {}).get("humidity", 0)
                
                temp_str = f"{temp:.1f}{unit_symbol}"
                wind_str = f"{wind_speed:.1f} {speed_unit}"
                line = f"{time_str:<{w_time}} {temp_str:<{w_temp}} {description:<{w_cond}} {wind_str:<{w_wind}} {humidity:>3}%\n"
                self.hourly_text.insert(tk.END, line)
                
        except Exception as e:
            self.hourly_text.insert(tk.END, f"Error displaying hourly forecast: {str(e)}")
    
    def display_daily_forecast(self, forecast_data: Optional[dict]):
        """Display daily forecast (grouped by day)"""
        self.daily_text.delete(1.0, tk.END)
        
        if not forecast_data:
            self.daily_text.insert(tk.END, "Forecast data not available")
            return
        
        try:
            unit_symbol = "°C" if self.current_units == "metric" else "°F"
            speed_unit = "m/s" if self.current_units == "metric" else "mph"
            
            forecasts = forecast_data.get("list", [])
            
            # Group by day
            daily_data = {}
            for item in forecasts:
                dt = datetime.fromtimestamp(item.get("dt", 0))
                day_key = dt.date()
                
                if day_key not in daily_data:
                    daily_data[day_key] = {
                        "temps": [],
                        "conditions": [],
                        "wind": [],
                        "humidity": []
                    }
                
                daily_data[day_key]["temps"].append(item.get("main", {}).get("temp", 0))
                
                weather_info = item.get("weather", [])
                daily_data[day_key]["conditions"].append(weather_info[0].get("description", "") if weather_info else "")
                
                daily_data[day_key]["wind"].append(item.get("wind", {}).get("speed", 0))
                daily_data[day_key]["humidity"].append(item.get("main", {}).get("humidity", 0))
            
            # Column widths for alignment (monospace font)
            w_date, w_hl, w_cond, w_wind, w_hum = 24, 14, 16, 10, 8
            total_len = w_date + w_hl + w_cond + w_wind + w_hum + 4
            
            header = f"{'Date':<{w_date}} {'High/Low':<{w_hl}} {'Condition':<{w_cond}} {'Wind':<{w_wind}} {'Humidity':<{w_hum}}\n"
            self.daily_text.insert(tk.END, header)
            self.daily_text.insert(tk.END, "-" * total_len + "\n")
            
            for day, data in list(daily_data.items())[:5]:  # Next 5 days
                max_temp = max(data["temps"])
                min_temp = min(data["temps"])
                avg_wind = sum(data["wind"]) / len(data["wind"])
                avg_humidity = sum(data["humidity"]) / len(data["humidity"])
                
                # Filter out empty conditions before finding the most common one
                valid_conditions = [c for c in data["conditions"] if c]
                most_common_condition = ""
                if valid_conditions:
                    most_common_condition = (max(set(valid_conditions), key=valid_conditions.count).title())[:w_cond]
                
                day_name = day.strftime("%Y-%m-%d (%A)")
                hl_str = f"{max_temp:.1f}/{min_temp:.1f}{unit_symbol}"
                wind_str = f"{avg_wind:.1f} {speed_unit}"
                line = f"{day_name:<{w_date}} {hl_str:<{w_hl}} {most_common_condition:<{w_cond}} {wind_str:<{w_wind}} {avg_humidity:>3.0f}%\n"
                self.daily_text.insert(tk.END, line)
                
        except Exception as e:
            self.daily_text.insert(tk.END, f"Error displaying daily forecast: {str(e)}")
    
    def on_root_click(self, event):
        """Hide suggestions when clicking outside the entry and popup."""
        if not self._suggestions_popup:
            return
        try:
            w = event.widget
            top = w.winfo_toplevel()
            if top == self._suggestions_popup:
                return
            self.hide_suggestions()
        except Exception:
            self.hide_suggestions()
    
    def on_location_entry_change(self, event):
        """Handle location entry text changes for autocomplete (debounced)."""
        if event.keysym in ["Down", "Up", "Return", "Escape"]:
            return
        
        query = self.location_entry.get().strip()
        
        if len(query) < 2:
            self.hide_suggestions()
            return
        
        # Debounce: cancel previous and schedule new after 350ms
        if self._suggestions_debounce_id:
            self.root.after_cancel(self._suggestions_debounce_id)
        self._suggestions_debounce_id = self.root.after(350, lambda: self._do_update_suggestions(query))
    
    def _do_update_suggestions(self, query: str):
        self._suggestions_debounce_id = None
        self.update_suggestions(query)
    
    def on_filter_change(self):
        """Handle filter checkbox change"""
        query = self.location_entry.get().strip()
        if len(query) >= 2:
            self.update_suggestions(query)
    
    def check_focus(self):
        """Optional: hide suggestions when focus leaves entry and popup."""
        if not self._suggestions_popup:
            return
        focused = self.root.focus_get()
        try:
            if focused != self.location_entry and focused != self.suggestions_listbox:
                if self._suggestions_popup and not self._suggestions_popup.focus_get():
                    pass  # Keep popup open so user can click listbox
        except Exception:
            pass
    
    def on_listbox_click(self, event):
        """Handle click on listbox - select item under cursor."""
        if not self.suggestions_listbox:
            return
        index = self.suggestions_listbox.nearest(event.y)
        if 0 <= index < self.suggestions_listbox.size():
            self.suggestions_listbox.selection_clear(0, tk.END)
            self.suggestions_listbox.selection_set(index)
            self.suggestions_listbox.see(index)
    
    def update_suggestions(self, query: str):
        """Update location suggestions (called after debounce)."""
        self.update_status("Searching locations...")
        
        country_code = "IN" if self.filter_india.get() else None
        suggestions = self.weather_api.get_location_suggestions(query, limit=10, country_code=country_code)
        
        # If API key is invalid, show helpful message
        if not suggestions and len(query) >= 2:
            self.update_status("No results. Check API key (Settings) or try unchecking India Only.")
        
        if suggestions:
            self.location_suggestions = suggestions
            self.show_suggestions(suggestions)
            self.update_status(f"Found {len(suggestions)} location(s) — click one to load weather")
        else:
            self.hide_suggestions()
            if len(query) >= 2:
                self.update_status("No locations found. Check API key or try: Kochi, Thiruvananthapuram; or uncheck India Only.")
            else:
                self.update_status("Ready")
            return
        
        self.update_status("Ready")
    
    def show_suggestions(self, suggestions: list):
        """Show location suggestions in a popup window below the entry."""
        self.hide_suggestions()
        
        display_suggestions = suggestions[:8]
        if not display_suggestions:
            return
        
        # Create popup window
        popup = tk.Toplevel(self.root)
        popup.wm_overrideredirect(True)
        popup.wm_geometry("+0+0")
        
        # Frame for listbox and padding
        frame = tk.Frame(popup, bg="white", relief=tk.SOLID, borderwidth=1)
        frame.pack(fill=tk.BOTH, expand=True)
        
        listbox = tk.Listbox(frame, font=("Arial", 10), height=min(len(display_suggestions), 8),
                             selectmode=tk.SINGLE, relief=tk.FLAT, borderwidth=0,
                             bg="white", fg="#2c3e50", highlightthickness=0)
        listbox.pack(fill=tk.BOTH, expand=True)
        
        for s in display_suggestions:
            listbox.insert(tk.END, s["display"])
        
        # Changed from <Double-Button-1> to <ButtonRelease-1> for better UX
        listbox.bind("<ButtonRelease-1>", self.on_suggestion_select)
        listbox.bind("<Button-1>", self.on_listbox_click)
        listbox.bind("<Return>", lambda e: self.on_suggestion_select(None))
        
        self.suggestions_listbox = listbox
        self._suggestions_popup = popup
        
        # Position popup below location entry
        self.root.update_idletasks()
        try:
            x = self.location_entry.winfo_rootx()
            y = self.location_entry.winfo_rooty() + self.location_entry.winfo_height() + 2
            w = max(320, self.location_entry.winfo_width())
            h = min(len(display_suggestions), 8) * 22 + 4
            popup.wm_geometry(f"{w}x{h}+{x}+{y}")
        except Exception:
            popup.wm_geometry("320x200+100+100")
        
        popup.transient(self.root)
        popup.lift()
        
        def on_popup_focus_out(evt=None):
            # Hide when focus leaves popup and entry
            self.root.after(150, self._focus_out_check)
        
        def on_close():
            self.hide_suggestions()
        
        popup.bind("<FocusOut>", on_popup_focus_out)
        listbox.bind("<FocusOut>", on_popup_focus_out)
        popup.protocol("WM_DELETE_WINDOW", on_close)
        
        self.selected_suggestion_index = -1
    
    def _focus_out_check(self):
        if not self._suggestions_popup:
            return
        try:
            f = self.root.focus_get()
            if f is None:
                return
            # If focus is on main window but not on entry, hide (user clicked elsewhere)
            if self._suggestions_popup.winfo_exists():
                popup_win = self._suggestions_popup
                if f != self.location_entry and f != self.suggestions_listbox:
                    # Check if focus is inside popup
                    try:
                        if not (f.winfo_toplevel() == popup_win or str(f).startswith(str(popup_win))):
                            self.hide_suggestions()
                    except Exception:
                        self.hide_suggestions()
        except Exception:
            pass
    
    def hide_suggestions(self):
        """Hide the suggestions popup."""
        if self._suggestions_popup:
            try:
                self._suggestions_popup.destroy()
            except Exception:
                pass
            self._suggestions_popup = None
        self.suggestions_listbox = None
        self.location_suggestions = []
        self.selected_suggestion_index = -1
    
    def on_suggestion_select(self, event):
        """Handle selection of a location suggestion (double-click or Enter)."""
        if not self.location_suggestions or not self.suggestions_listbox:
            return
        selection = self.suggestions_listbox.curselection()
        if selection:
            index = selection[0]
            if 0 <= index < len(self.location_suggestions):
                selected = self.location_suggestions[index]
                self.location_entry.delete(0, tk.END)
                self.location_entry.insert(0, selected["display"])
                self.hide_suggestions()
                self.current_coords = (selected["lat"], selected["lon"])
                self.current_location = selected["display"]
                self.fetch_weather_for_coords()
                # Return focus to entry so user can search another location
                self.root.after(50, lambda: self.location_entry.focus_set())
    
    def on_arrow_key(self, direction: str):
        """Handle arrow key navigation in suggestions."""
        if not self.suggestions_listbox or not self.location_suggestions:
            return
        n = self.suggestions_listbox.size()
        if n == 0:
            return
        if direction == "down":
            self.selected_suggestion_index = min(self.selected_suggestion_index + 1, n - 1)
        elif direction == "up":
            self.selected_suggestion_index = max(self.selected_suggestion_index - 1, 0)
        if 0 <= self.selected_suggestion_index < n:
            self.suggestions_listbox.selection_clear(0, tk.END)
            self.suggestions_listbox.selection_set(self.selected_suggestion_index)
            self.suggestions_listbox.see(self.selected_suggestion_index)
    
    def on_return_key(self, event):
        """Handle Return key press on location entry."""
        if self._suggestions_popup and self.selected_suggestion_index >= 0:
            self.on_suggestion_select(None)
        else:
            self.fetch_weather()
    
    def fetch_weather_for_coords(self):
        """Fetch weather data using stored coordinates"""
        if not self.current_coords:
            return
        
        lat, lon = self.current_coords
        self.update_status("Fetching weather data...")
        
        try:
            # Fetch current weather
            current_data = self.weather_api.get_current_weather(lat, lon, self.current_units)
            
            if not current_data:
                messagebox.showerror("Error", "Failed to fetch current weather data. Check your API key.")
                self.update_status("Error: Failed to fetch data")
                return
            
            # Fetch forecast
            forecast_data = self.weather_api.get_forecast(lat, lon, self.current_units)
            
            # Update displays
            self.display_current_weather(current_data)
            self.display_hourly_forecast(forecast_data)
            self.display_daily_forecast(forecast_data)
            
            self.update_status(f"Weather data loaded for {self.current_location}")
            self.refresh_map()
            
        except Exception as e:
            messagebox.showerror("Error", f"An error occurred: {str(e)}")
            self.update_status(f"Error: {str(e)}")
        finally:
            # Keep focus on entry so user can search another location
            self.location_entry.focus_set()
    
    def get_wind_direction(self, degrees: float) -> str:
        """Convert wind degrees to direction string"""
        directions = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
                     "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
        index = int((degrees + 11.25) / 22.5) % 16
        return directions[index]


def main():
    """Main entry point"""
    root = tk.Tk()
    app = WeatherApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()