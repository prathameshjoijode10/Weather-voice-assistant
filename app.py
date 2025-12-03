from dotenv import load_dotenv   
import os                        
import requests
from datetime import datetime, timedelta, timezone

from livekit import agents, rtc
from livekit.agents import (
    AgentServer,
    AgentSession,
    Agent,
    room_io,
    function_tool,
    RunContext,
)
from livekit.plugins import noise_cancellation, silero
from livekit.plugins.turn_detector.multilingual import MultilingualModel

# Load .env in this folder
load_dotenv(".env")


@function_tool()
async def get_weather(context: RunContext, city: str) -> str:
    #Finds the current weather for a given city using OpenWeatherMap and returns a summary string.
        
    #- Handle Missing API key
    api_key = os.getenv("WEATHER_API_KEY")
    if not api_key:
        return "The weather service is not configured yet because the API key is missing."

    # Handle unclear speech / missing city
    if not city or not city.strip():
        return "I didn't catch the city name clearly. Please say the city name again."

    city = city.strip()

    #- handle network/API failure
    try:
        url = "https://api.openweathermap.org/data/2.5/weather"
        params = {"q": city, "appid": api_key, "units": "metric"}
        response = requests.get(url, params=params, timeout=10)
    except requests.RequestException:
        return "I could not reach the weather service right now. Please try again in a minute."

    data = response.json()

    # City not found or bad data
    if response.status_code == 404 or "main" not in data or "weather" not in data:
        return (
            f"I could not find weather information for the city named {city}. "
            "Please check the name or try a nearby city."
        )

    if response.status_code != 200:
        return "The weather service returned an unexpected error. Please try again later."


    #Store the dictionary received from Openweather 
    main = data["main"]
    weather_list = data["weather"]

    temp = main.get("temp")
    feels_like = main.get("feels_like")
    humidity = main.get("humidity")
    desc = weather_list[0].get("description", "unknown conditions")

    #Creating a string for response
    parts: list[str] = []
    if temp is not None:
        parts.append(
            f"The current weather in {city} is {desc} with a temperature of about {round(temp)} degrees Celsius."
        )
    else:
        parts.append(f"The current weather in {city} is {desc}.")

    if feels_like is not None:
        parts.append(f"It feels like around {round(feels_like)} degrees.")
    if humidity is not None:
        parts.append(f"Humidity is around {humidity} percent.")

    return " ".join(parts)


@function_tool()
async def get_tomorrow_weather(context: RunContext, city: str) -> str:
    
    #Look up the forecast for tomorrow in a given city using OpenWeatherMap 5-day forecast.
    
    # Handle missing api 
    api_key = os.getenv("WEATHER_API_KEY")
    if not api_key:
        return "The weather service is not configured yet because the API key is missing."

    # Handle unclear speech / missing city
    if not city or not city.strip():
        return "I didn't catch the city name clearly. Please say the city name again."

    city = city.strip()

    try:
        url = "https://api.openweathermap.org/data/2.5/forecast"
        params = {"q": city, "appid": api_key, "units": "metric"}
        response = requests.get(url, params=params, timeout=10)
    except requests.RequestException:
        return "I could not reach the weather service right now. Please try again in a minute."

    data = response.json()

    # City not found or bad data
    if response.status_code == 404 or "list" not in data:
        return (
            f"I could not find forecast information for the city named {city}. "
            "Please check the name or try a nearby city."
        )

    if response.status_code != 200:
        return "The weather service returned an unexpected error while fetching the forecast. Please try again later."

    forecast_list = data["list"]

    # Determine city's local "tomorrow" date using the timezone offset from the API
    city_info = data.get("city", {})
    tz_offset = city_info.get("timezone", 0)  # seconds offset from UTC

    now_utc = datetime.now(timezone.utc)          # gets universal time
    city_now = now_utc + timedelta(seconds=tz_offset)   #converts into users current local time
    tomorrow_date = (city_now + timedelta(days=1)).date() # identifies users tomorrow date from current time

    # Collect all forecast entries for tomorrow
    tomorrow_entries = []
    for entry in forecast_list:
        dt_utc = datetime.fromtimestamp(entry["dt"], tz=timezone.utc)  #conveting timestamp entry into datetime object
        dt_local = dt_utc + timedelta(seconds=tz_offset)  #converting datetime object into local date
        if dt_local.date() == tomorrow_date:     
            tomorrow_entries.append((dt_local, entry))   #saves tomorrows date if it matches the local date 

    if not tomorrow_entries:
        return f"I couldn't find a forecast for tomorrow in {city}. Please try again later."

    # Choose the entry closest to midday (12:00 local time)
    target_hour = 12
    best_dt, best_entry = min(
        tomorrow_entries,
        key=lambda pair: abs(pair[0].hour - target_hour),
    )

    main = best_entry.get("main", {})  #retrieve information from best entry we predicted above
    weather_list = best_entry.get("weather", [])

    temp = main.get("temp")
    feels_like = main.get("feels_like")
    humidity = main.get("humidity")
    desc = (weather_list[0].get("description") if weather_list else None) or "unknown conditions"

    time_str = best_dt.strftime("%I %p").lstrip("0")  # e.g. "12 PM", "3 PM"

    parts: list[str] = [
        f"For tomorrow in {city}, around {time_str}, the forecast is {desc}."
    ]

    if temp is not None:
        parts.append(f"The temperature is expected to be about {round(temp)} degrees Celsius.")
    if feels_like is not None:
        parts.append(f"It will feel like around {round(feels_like)} degrees.")
    if humidity is not None:
        parts.append(f"Humidity will be around {humidity} percent.")

    return " ".join(parts)


class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions="""
You are a helpful voice weather assistant.

When the user asks about the **current** weather, you MUST call the `get_weather` tool
with the correct city name. Do not guess the weather yourself.

When the user asks specifically about **tomorrow** (for example:
"what's the weather tomorrow in Mumbai", "tomorrow's forecast", "will it rain tomorrow in Delhi"),
you MUST call the `get_tomorrow_weather` tool with the correct city name.

If you are not sure which city the user meant, if they did not mention a city,
or the city name sounds unclear (for example "there", "my place", or a broken word),
ask a short clarification like:
"Which city should I check the weather for?"

Keep your answers short, natural, and friendly. No emojis or special symbols.
""",
            tools=[get_weather, get_tomorrow_weather],
        )


server = AgentServer() #Creates a LiveKit agent server that will run the assistant.


@server.rtc_session() #rtc - Real time communication
async def my_agent(ctx: agents.JobContext):
    session = AgentSession(
        stt="assemblyai/universal-streaming:en",
        llm="openai/gpt-4.1-mini",
        tts="cartesia/sonic-3:9626c31c-bec5-4cca-baa8-f8ba9e84c8bc",
        vad=silero.VAD.load(),
        turn_detection=MultilingualModel(),
    )

    await session.start(     #starts the session
        room=ctx.room,
        agent=Assistant(),
        room_options=room_io.RoomOptions(
            audio_input=room_io.AudioInputOptions(
                noise_cancellation=lambda params: noise_cancellation.BVC()
            ),
        ),
    )

    await session.generate_reply(
        instructions="Greet the user and tell them they can ask for today's or tomorrow's weather in any city."
    )


if __name__ == "__main__":    #waits for client to connect and starts the server
    agents.cli.run_app(server)
