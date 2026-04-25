"""
FastAPI application for playback analytics.
"""

from datetime import datetime
from typing import List, Optional

from fastapi import FastAPI
from pydantic import BaseModel

from src.core.analytics_engine import (
    AnalyticsEngine,
    TelemetryEvent,
    Anomaly
)

app = FastAPI(title="Stream Insight Analyzer", version="1.0.0")

# Initialize engine
engine = AnalyticsEngine()


class EventRequest(BaseModel):
    session_id: str
    event_type: str  # play, pause, buffer_start, buffer_end, error, quality_change
    timestamp: Optional[str] = None
    metadata: Optional[dict] = {}


class AnomalyResponse(BaseModel):
    timestamp: str
    metric_name: str
    expected_value: float
    actual_value: float
    severity: str
    description: str


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.post("/api/v1/events")
async def ingest_event(request: EventRequest):
    """Ingest a telemetry event."""
    timestamp = datetime.utcnow()
    if request.timestamp:
        timestamp = datetime.fromisoformat(request.timestamp)
    
    event = TelemetryEvent(
        session_id=request.session_id,
        event_type=request.event_type,
        timestamp=timestamp,
        metadata=request.metadata
    )
    
    engine.ingest_event(event)
    
    return {"status": "ingested"}


@app.post("/api/v1/events/batch")
async def ingest_batch(events: List[EventRequest]):
    """Ingest multiple events."""
    for request in events:
        timestamp = datetime.utcnow()
        if request.timestamp:
            timestamp = datetime.fromisoformat(request.timestamp)
        
        event = TelemetryEvent(
            session_id=request.session_id,
            event_type=request.event_type,
            timestamp=timestamp,
            metadata=request.metadata
        )
        engine.ingest_event(event)
    
    return {"status": "ingested", "count": len(events)}


@app.get("/api/v1/anomalies", response_model=List[AnomalyResponse])
async def get_anomalies(time_window: str = "5m"):
    """Get detected anomalies."""
    # Process current window to get latest anomalies
    anomalies = engine.process_current_window()
    
    return [
        AnomalyResponse(
            timestamp=a.timestamp.isoformat(),
            metric_name=a.metric_name,
            expected_value=a.expected_value,
            actual_value=a.actual_value,
            severity=a.severity,
            description=a.description
        )
        for a in engine.anomalies[-50:]  # Return recent
    ]


@app.get("/api/v1/summary")
async def get_summary(hours: int = 1):
    """Get analytics summary."""
    return engine.get_summary(hours)


@app.post("/api/v1/process")
async def process_window():
    """Manually trigger window processing."""
    anomalies = engine.process_current_window()
    return {
        "anomalies_detected": len(anomalies),
        "anomalies": [
            {"metric": a.metric_name, "severity": a.severity}
            for a in anomalies
        ]
    }
