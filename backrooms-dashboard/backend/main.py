"""
Backrooms Dashboard - FastAPI Backend

Main entry point for the API server that provides:
- REST endpoints for models, templates, and conversation management
- WebSocket connections for real-time message streaming
"""

import sys
from pathlib import Path

# Add parent directory to path for backrooms module imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from routes.conversations import router as conversations_router
from routes.websocket import router as websocket_router

app = FastAPI(
    title="Backrooms Dashboard API",
    description="Control and monitor AI conversations in the Backrooms",
    version="1.0.0"
)

# CORS configuration for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for local development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(conversations_router, prefix="/api", tags=["conversations"])
app.include_router(websocket_router, tags=["websocket"])


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "service": "backrooms-dashboard"}


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "Backrooms Dashboard API",
        "version": "1.0.0",
        "docs": "/docs"
    }


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
