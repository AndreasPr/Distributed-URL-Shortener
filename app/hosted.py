"""Launch the hosted API with Uvicorn on the platform port.

The launcher leaves proxy header interpretation to application middleware and
allows one second for graceful shutdown. Importing this module does not start a
listener.
"""

import os

import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        proxy_headers=False,
        timeout_graceful_shutdown=1,
    )
