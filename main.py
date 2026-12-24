"""CINDER application entry point."""

from __future__ import annotations

import os

import uvicorn

from src.cinder.api import app


def main() -> None:
    host = os.getenv("CINDER_HOST", "127.0.0.1")
    port = int(os.getenv("CINDER_PORT", "8000"))
    uvicorn.run(app, host=host, port=port, log_level=os.getenv("LOG_LEVEL", "info").lower())


if __name__ == "__main__":
    main()
