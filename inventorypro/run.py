import threading
import webbrowser

import uvicorn

from app.config import settings

URL = f"http://localhost:{settings.SERVER_PORT}/docs"

if __name__ == "__main__":
    # wait 1.5 s so the server is ready, then open Swagger in the default browser
    threading.Timer(1.5, lambda: webbrowser.open(URL)).start()
    print(f"Swagger UI: {URL}")
    uvicorn.run("app.main:app", host="127.0.0.1", port=settings.SERVER_PORT, reload=True)