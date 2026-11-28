"""Start the quiz site on this computer (stage 4).

Run:  python run.py
Then the browser opens at http://localhost:8000 . Stop with Ctrl+C.
"""
import threading
import webbrowser

import uvicorn

URL = "http://localhost:8000"

if __name__ == "__main__":
    # Open the browser a moment after the server starts.
    threading.Timer(1.5, lambda: webbrowser.open(URL)).start()
    print(f"The quiz is running at {URL}  (Ctrl+C to stop)")
    uvicorn.run("api:app", host="127.0.0.1", port=8000)
