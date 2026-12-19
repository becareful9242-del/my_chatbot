AMAR ADVISOR - MAC SETUP

1. Put app.py, index.html, and requirements.txt in the same folder.
2. Open Terminal and move into that folder. Example:
   cd ~/Desktop/AmarAdvisor
3. Install dependencies:
   python3 -m pip install -r requirements.txt
4. Set your Anthropic API key in Terminal (replace with your own key):
   export ANTHROPIC_API_KEY="YOUR_API_KEY"
5. Start the app:
   python3 app.py
6. Open this address in your browser:
   http://127.0.0.1:5055
7. To stop the app, return to Terminal and press Control+C.

IMPORTANT:
- Keep your API key private. Do not paste it into app.py or index.html.
- The app uses Anthropic API and API usage may cost money. Check your account's billing first.
- Your profile and chat history are saved in data.json in this folder.
- The app binds to 127.0.0.1, so it is intended for use on this computer only.
