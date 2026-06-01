from __future__ import annotations

import os

import uvicorn

from app.main import app


if __name__ == "__main__":
    port = int(os.environ.get("QUIZ_DRAW_PORT", "39123"))
    uvicorn.run(app, host="127.0.0.1", port=port)