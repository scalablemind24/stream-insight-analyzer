# Stream Insight Analyzer

> **Real-Time Playback Analytics** — Telemetry Processing and Anomaly Detection

---

## 🚀 Problem Statement

Video streaming platforms need to detect playback issues in real-time:

- **Buffering Events**: Detect patterns leading to user abandonment
- **Quality Drops**: Identify bitrate adaptation problems
- **Error Spikes**: Catch CDN or encoder issues quickly
- **Engagement Drops**: Detect anomalous viewing patterns

---

## 💡 Solution Overview

Stream Insight Analyzer processes playback telemetry:

```
Telemetry Stream → Aggregation → Anomaly Detection → Alerts
      ↓               ↓              ↓
   Events         Metrics       Statistical
                              Thresholds/ML
```

---

## 🔑 Features

### 📊 Telemetry Processing
- Event ingestion (start, pause, buffer, error)
- Real-time aggregation (windows: 1m, 5m, 1h)
- QoS metrics calculation

### 🔍 Anomaly Detection
- Z-score based detection
- Moving average thresholds
- Configurable sensitivity

### 🚨 Alerting
- Webhook notifications
- Severity classification
- Alert deduplication

---

## 📡 API

### Ingest Event
```bash
curl -X POST http://localhost:8000/api/v1/events \
  -d '{
    "session_id": "sess_123",
    "event_type": "buffer_start",
    "timestamp": "2024-01-15T10:30:00Z",
    "metadata": {"duration_ms": 5000}
  }'
```

### Get Anomalies
```bash
curl http://localhost:8000/api/v1/anomalies?time_window=5m
```

---

## License

MIT
