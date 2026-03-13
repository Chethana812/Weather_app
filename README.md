# Weather App

A graphical weather application built with Python and Tkinter that provides detailed weather information including current conditions, hourly forecasts, and daily forecasts.

## Features

- 🌍 **Location Search**: Enter any city name to get weather data
- 🌡️ **Temperature Units**: Toggle between Celsius (°C) and Fahrenheit (°F)
- 📊 **Current Weather**: Display current temperature, feels-like temperature, humidity, pressure, wind speed, and conditions
- ⏰ **Hourly Forecast**: View weather predictions for the next 24 hours (3-hour intervals)
- 📅 **Daily Forecast**: See 5-day weather forecast with high/low temperatures
- 💨 **Wind Information**: Wind speed and direction
- 🎨 **User-Friendly GUI**: Clean and intuitive interface built with Tkinter
- ⚠️ **Error Handling**: Comprehensive error handling for API failures and invalid inputs

## Requirements

- Python 3.7 or higher
- Internet connection (for API calls)
- OpenWeatherMap API key (free tier available)

## Installation

1. **Clone or download this repository**

2. **Install required packages:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Get an API key from OpenWeatherMap:**
   - Visit [OpenWeatherMap](https://openweathermap.org/api)
   - Sign up for a free account
   - Navigate to API keys section
   - Copy your API key

4. **Configure the API key:**
   
   **Option 1: Using config.json (Recommended)**
   - The app will prompt you to enter the API key on first run
   - It will be saved in `config.json` for future use
   
   **Option 2: Using environment variable**
   ```bash
   # Windows PowerShell
   $env:OPENWEATHER_API_KEY="your_api_key_here"
   
   # Windows CMD
   set OPENWEATHER_API_KEY=your_api_key_here
   
   # Linux/Mac
   export OPENWEATHER_API_KEY="your_api_key_here"
   ```

## Usage

1. **Run the application:**
   ```bash
   python weather_app.py
   ```

2. **Enter a location:**
   - Type a city name in the location field (e.g., "London", "New York", "Tokyo")
   - Press Enter or click the "Search" button

3. **View weather data:**
   - Current weather information will appear in the main display
   - Switch between "Hourly Forecast" and "Daily Forecast" tabs to see predictions

4. **Toggle temperature units:**
   - Click the "°C" or "°F" button in the top-right corner to switch between Celsius and Fahrenheit

## Project Structure

```
Weather_app/
│
├── weather_app.py      # Main GUI application
├── weather_api.py      # Weather API service module
├── requirements.txt    # Python dependencies
├── config.json         # API key configuration (created automatically)
└── README.md          # This file
```

## API Information

This application uses the OpenWeatherMap API:
- **Current Weather API**: For real-time weather data
- **5 Day / 3 Hour Forecast API**: For hourly and daily forecasts
- **Geocoding API**: For converting location names to coordinates

Free tier includes:
- 60 calls/minute
- 1,000,000 calls/month

## Key Concepts Implemented

✅ **API Integration**: Connects to OpenWeatherMap API and parses JSON data  
✅ **User Input Handling**: Validates and processes location input  
✅ **GUI Design**: User-friendly interface with input fields and data displays  
✅ **Error Handling**: Comprehensive error handling for API failures and invalid inputs  
✅ **Data Visualization**: Weather data displayed in an organized, readable format  
✅ **Unit Conversion**: Toggle between Celsius and Fahrenheit  

## Troubleshooting

**"Location not found" error:**
- Make sure you've entered a valid city name
- Try including country code (e.g., "London, UK")

**"Failed to fetch weather data" error:**
- Verify your API key is correct
- Check your internet connection
- Ensure you haven't exceeded API rate limits

**Import errors:**
- Make sure all dependencies are installed: `pip install -r requirements.txt`

## Future Enhancements

Potential improvements for advanced versions:
- GPS integration for automatic location detection
- Weather icons/images instead of emoji
- Weather maps and radar
- Historical weather data
- Multiple location favorites
- Weather alerts and notifications

## License

This project is created for educational/internship purposes.

## Credits

- Weather data provided by [OpenWeatherMap](https://openweathermap.org/)
- Built with Python, Tkinter, and the requests library
