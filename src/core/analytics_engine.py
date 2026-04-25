"""
Real-time playback analytics and anomaly detection.
"""

import statistics
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, List, Optional


@dataclass
class TelemetryEvent:
    """Playback telemetry event."""
    session_id: str
    event_type: str  # play, pause, buffer_start, buffer_end, error, quality_change
    timestamp: datetime
    metadata: Dict = None


@dataclass
class MetricWindow:
    """Aggregated metrics for a time window."""
    window_start: datetime
    window_end: datetime
    total_sessions: int
    buffer_events: int
    error_events: int
    avg_bitrate: float
    abandonment_rate: float


@dataclass
class Anomaly:
    """Detected anomaly."""
    timestamp: datetime
    metric_name: str
    expected_value: float
    actual_value: float
    severity: str  # low, medium, high, critical
    description: str


class AnalyticsEngine:
    """
    Real-time analytics engine for playback telemetry.
    
    Aggregates events and detects anomalies using statistical methods.
    """
    
    def __init__(
        self,
        window_size_minutes: int = 5,
        z_score_threshold: float = 2.5
    ):
        self.window_size = timedelta(minutes=window_size_minutes)
        self.z_score_threshold = z_score_threshold
        
        # Event storage
        self.events: List[TelemetryEvent] = []
        self.metric_history: List[MetricWindow] = []
        self.anomalies: List[Anomaly] = []
        
        # Baseline statistics
        self.baseline_means: Dict[str, float] = {}
        self.baseline_stds: Dict[str, float] = {}
    
    def ingest_event(self, event: TelemetryEvent) -> None:
        """Ingest a telemetry event."""
        self.events.append(event)
        
        # Clean old events (keep last 24 hours)
        cutoff = datetime.utcnow() - timedelta(hours=24)
        self.events = [e for e in self.events if e.timestamp > cutoff]
    
    def aggregate_window(
        self,
        start_time: datetime,
        end_time: datetime
    ) -> MetricWindow:
        """
        Aggregate metrics for a time window.
        
        Args:
            start_time: Window start
            end_time: Window end
            
        Returns:
            Aggregated metrics
        """
        window_events = [
            e for e in self.events
            if start_time <= e.timestamp < end_time
        ]
        
        # Count unique sessions
        sessions = set(e.session_id for e in window_events)
        total_sessions = len(sessions)
        
        # Count events by type
        event_counts = defaultdict(int)
        for e in window_events:
            event_counts[e.event_type] += 1
        
        # Calculate abandonment (sessions with errors relative to total)
        error_sessions = set(
            e.session_id for e in window_events
            if e.event_type == "error"
        )
        abandonment_rate = len(error_sessions) / max(total_sessions, 1)
        
        # Mock bitrate calculation
        bitrates = []
        for e in window_events:
            if e.event_type == "quality_change" and e.metadata:
                bitrates.append(e.metadata.get("bitrate", 0))
        
        avg_bitrate = statistics.mean(bitrates) if bitrates else 0
        
        return MetricWindow(
            window_start=start_time,
            window_end=end_time,
            total_sessions=total_sessions,
            buffer_events=event_counts.get("buffer_start", 0),
            error_events=event_counts.get("error", 0),
            avg_bitrate=avg_bitrate,
            abandonment_rate=abandonment_rate
        )
    
    def detect_anomalies(
        self,
        window: MetricWindow
    ) -> List[Anomaly]:
        """
        Detect anomalies in metrics.
        
        Uses z-score to detect deviations from baseline.
        
        Args:
            window: Current metric window
            
        Returns:
            List of detected anomalies
        """
        detected = []
        
        # Need at least 5 history points for baseline
        if len(self.metric_history) < 5:
            return detected
        
        # Calculate baselines for each metric
        metrics_to_check = [
            ("abandonment_rate", "Abandonment Rate"),
            ("buffer_events", "Buffer Events"),
            ("error_events", "Error Events"),
            ("avg_bitrate", "Average Bitrate")
        ]
        
        for metric_name, display_name in metrics_to_check:
            # Get historical values
            history = [
                getattr(m, metric_name) for m in self.metric_history[-20:]
            ]
            
            if len(history) < 3:
                continue
            
            mean = statistics.mean(history)
            std = statistics.stdev(history) if len(history) > 1 else 0
            
            if std == 0:
                continue
            
            # Calculate z-score for current value
            current_value = getattr(window, metric_name)
            z_score = (current_value - mean) / std
            
            # Check if anomalous
            if abs(z_score) > self.z_score_threshold:
                severity = self._determine_severity(abs(z_score))
                
                description = self._generate_description(
                    display_name,
                    current_value,
                    mean,
                    z_score
                )
                
                anomaly = Anomaly(
                    timestamp=window.window_end,
                    metric_name=display_name,
                    expected_value=round(mean, 3),
                    actual_value=round(current_value, 3),
                    severity=severity,
                    description=description
                )
                
                detected.append(anomaly)
        
        return detected
    
    def _determine_severity(self, z_score: float) -> str:
        """Determine anomaly severity from z-score."""
        if z_score > 4:
            return "critical"
        elif z_score > 3:
            return "high"
        elif z_score > 2.5:
            return "medium"
        return "low"
    
    def _generate_description(
        self,
        metric_name: str,
        actual: float,
        expected: float,
        z_score: float
    ) -> str:
        """Generate human-readable anomaly description."""
        direction = "above" if actual > expected else "below"
        
        return (
            f"{metric_name} is {direction} expected range. "
            f"Actual: {actual:.3f}, Expected: {expected:.3f} "
            f"(z-score: {z_score:.2f})"
        )
    
    def process_current_window(self) -> List[Anomaly]:
        """Process the current time window and detect anomalies."""
        end_time = datetime.utcnow()
        start_time = end_time - self.window_size
        
        # Aggregate metrics
        window = self.aggregate_window(start_time, end_time)
        self.metric_history.append(window)
        
        # Keep history limited
        if len(self.metric_history) > 100:
            self.metric_history = self.metric_history[-100:]
        
        # Detect anomalies
        anomalies = self.detect_anomalies(window)
        self.anomalies.extend(anomalies)
        
        return anomalies
    
    def get_summary(self, hours: int = 1) -> Dict:
        """Get analytics summary for recent period."""
        cutoff = datetime.utcnow() - timedelta(hours=hours)
        recent_events = [e for e in self.events if e.timestamp > cutoff]
        
        recent_anomalies = [a for a in self.anomalies if a.timestamp > cutoff]
        
        return {
            "period_hours": hours,
            "total_events": len(recent_events),
            "total_sessions": len(set(e.session_id for e in recent_events)),
            "anomaly_count": len(recent_anomalies),
            "anomalies_by_severity": self._count_by_severity(recent_anomalies)
        }
    
    def _count_by_severity(self, anomalies: List[Anomaly]) -> Dict:
        """Count anomalies by severity."""
        counts = defaultdict(int)
        for a in anomalies:
            counts[a.severity] += 1
        return dict(counts)
