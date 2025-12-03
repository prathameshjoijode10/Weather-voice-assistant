# Voice Weather Assistant using LiveKit & OpenWeather API

#  Overview
This is a real-time voice-based weather assistant built using LiveKit Agents and the OpenWeather API.  
Users can speak naturally to ask about the current or tomorrow's weather for any city. The agent listens, processes speech, calls the appropriate weather tool, and responds verbally.


# Features
- Real-time voice interaction
- Current weather information for any city
- Tomorrow’s weather forecast
- Error handling for:
  - City not found
  - No or unclear speech input
  - API or network failure


### Project structure
```
WEATHER/
│
├── agent-starter-react         # Frontend
│
├── KMS/                        
│
├── venv/                       # Python virtual environment
│
├── .env                        # Stores environment variables 
│
├── app.py                      # Main backend server 

```


# Project Approach
To buid this voice-based weather assistant I followed the official documentation of the LiveKit Agents Framework. The backend is implemented in Python using LiveKit Agents, which enable real-time voice communication between the user and the AI assistant. The assistant uses Speech-to-Text (STT) to convert user's spoken queries into text, processes the request using an LLM model (OpenAI GPT-4.1-mini), and then returns a spoken response using Text-to-Speech (TTS) provided by Cartesia Sonic.

The assistant supports two key functions: current weather and tomorrow’s forecast. These are implemented using get_weather() and get_tomorrow_weather(), which call the OpenWeatherMap API to fetch live weather data. The assistant automatically selects the correct tool based on user intent. Both functions include error handling for missing city names, API failures, or unavailable forecast data.

The .env file is used to store the OpenWeather API key securely instead of hard-coding it in the code. Real-time communication is managed through a LiveKit room.

I have used the Livekit's agent-starter-react for frontend which runs on localhost:3000. The app.py contains all backend logic which runs the agent and connects it to the LiveKit room.


# Setup Instructions
-Clone the repository
    git clone  https://github.com/prathameshjoijode10/Weather-voice-assistant.git
    
    cd WEATHER

-Create a virtual environment
    `python -m venv venv`

-Activate the environment
    `venv\Scripts\activate`

-Install Backend Dependencies
   `pip install -r requirements.txt`

-Add .env file
    
    LIVEKIT_URL=Your_Livekit_url   
    LIVEKIT_API_KEY=Your_Livekit_api_key   
    LIVEKIT_API_SECRET=Your_Livekit_api_secret
    WEATHER_API_KEY=Your_openweather_api_key   
    OPENAI_API_KEY=Your_openai_api_key
    ASSEMBLYAI_API_KEY=your_api_key
    CARTESIA_API_KEY=your_api_key

-Setup Frontend (agent-starter-react UI)
   
    cd agent-starter-react
    npm i

#How to run
- Run the backend with `python app.py dev`
- Run the React frontend using `npm install` and `npm run dev` inside `agent-starter-react`

# Link to demo video
https://drive.google.com/file/d/1OaGljnm6Nplsk9NHl__KikAGIX1Wn48D/view?usp=sharing
