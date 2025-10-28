import os
import threading
import time
import random
import logging
from typing import Dict, Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, PlainTextResponse
from prometheus_client import Counter, Gauge, generate_latest, CONTENT_TYPE_LATEST
from pythonjsonlogger import jsonlogger

# ===== Logging setup =====
LOG_DIR = os.getenv("LOG_DIR", "/app/logs")
os.makedirs(LOG_DIR, exist_ok=True)
log_file_path = os.path.join(LOG_DIR, "demo_app.log")

logger = logging.getLogger("demo_app")
logger.setLevel(logging.INFO)
fh = logging.FileHandler(log_file_path)
formatter = jsonlogger.JsonFormatter(fmt='{"ts": "%(asctime)s", "level": "%(levelname)s", "msg": "%(message)s"}')
fh.setFormatter(formatter)
logger.addHandler(fh)

# ===== Metrics =====
REQUESTS_TOTAL = Counter("demo_app_requests_total", "Total requests to demo app", ["endpoint"])
ERROR_RATE = Gauge("demo_app_error_rate", "Current simulated error rate")

# initialize error rate
ERROR_RATE.set(float(os.getenv("ERROR_RATE_DEFAULT", "0.1")))

app = FastAPI(title="Demo Observability App", version="1.0.0")


@app.get("/health")
def health():
    REQUESTS_TOTAL.labels(endpoint="/health").inc()
    return {"status": "ok"}


@app.get("/metrics")
def metrics():
    REQUESTS_TOTAL.labels(endpoint="/metrics").inc()
    data = generate_latest()
    return PlainTextResponse(content=data, media_type=CONTENT_TYPE_LATEST)


@app.get("/set_error_rate")
def set_error_rate(value: float):
    REQUESTS_TOTAL.labels(endpoint="/set_error_rate").inc()
    value = max(0.0, min(1.0, value))
    ERROR_RATE.set(value)
    logger.warning(f"level=WARNING set_error_rate value={value}")
    return {"ok": True, "error_rate": value}


@app.get("/trigger_high_error")
def trigger_high_error():
    REQUESTS_TOTAL.labels(endpoint="/trigger_high_error").inc()
    ERROR_RATE.set(0.9)
    logger.error("level=ERROR triggered high error rate")
    return {"ok": True, "error_rate": 0.9}


@app.get("/reset_error")
def reset_error():
    REQUESTS_TOTAL.labels(endpoint="/reset_error").inc()
    ERROR_RATE.set(0.1)
    logger.info("level=INFO reset error rate")
    return {"ok": True, "error_rate": 0.1}


@app.get("/log")
def log(level: str = "info", msg: str = "demo log"):
    REQUESTS_TOTAL.labels(endpoint="/log").inc()
    level = level.lower()
    if level == "error":
        logger.error(f"level=ERROR {msg}")
    elif level == "warning":
        logger.warning(f"level=WARNING {msg}")
    else:
        logger.info(f"level=INFO {msg}")
    return {"ok": True}


@app.post("/alert-webhook")
async def alert_webhook(request: Request):
    payload: Dict[str, Any] = await request.json()
    REQUESTS_TOTAL.labels(endpoint="/alert-webhook").inc()
    # Simplify the log payload
    summaries = []
    try:
        for alert in payload.get("alerts", []):
            summaries.append({
                "name": alert.get("labels", {}).get("alertname", "unknown"),
                "status": alert.get("status", "unknown"),
                "severity": alert.get("labels", {}).get("severity", "unknown"),
                "description": alert.get("annotations", {}).get("description", "")
            })
    except Exception:
        summaries.append({"error": "failed to parse alert payload"})

    logger.warning(f"level=WARNING alert received summaries={summaries}")
    return JSONResponse({"ok": True, "received": len(summaries)})


@app.post("/api/reports")
async def save_report(request: Request):
    """保存监控报告的API端点"""
    try:
        payload: Dict[str, Any] = await request.json()
        REQUESTS_TOTAL.labels(endpoint="/api/reports").inc()
        
        # 记录报告内容
        report_data = payload.get("report", {})
        logger.info(f"level=INFO report saved: {report_data}")
        
        # 这里可以添加实际的报告保存逻辑，比如保存到数据库或文件
        # 目前只是记录日志
        
        return JSONResponse({
            "ok": True, 
            "message": "Report saved successfully",
            "report_id": f"report_{int(time.time())}"
        })
    except Exception as e:
        logger.error(f"level=ERROR failed to save report: {str(e)}")
        return JSONResponse(
            {"ok": False, "error": str(e)}, 
            status_code=500
        )


@app.get("/api/reports")
async def get_reports():
    """获取报告列表的API端点"""
    REQUESTS_TOTAL.labels(endpoint="/api/reports").inc()
    # 返回示例报告列表
    return JSONResponse({
        "ok": True,
        "reports": [
            {
                "id": "report_1",
                "timestamp": "2024-01-01T00:00:00Z",
                "status": "completed"
            }
        ]
    })


# ===== Background log generator =====
stop_flag = False

def background_worker():
    levels = ["INFO", "WARNING", "ERROR"]
    while not stop_flag:
        # generate a random log line every 2 seconds
        lvl = random.choices(levels, weights=[0.7, 0.2, 0.1])[0]
        msg = f"background message level={lvl}"
        if lvl == "ERROR":
            logger.error(f"level=ERROR {msg}")
            # slightly nudge error rate
            current = ERROR_RATE._value.get()
            ERROR_RATE.set(min(1.0, current + 0.01))
        elif lvl == "WARNING":
            logger.warning(f"level=WARNING {msg}")
        else:
            logger.info(f"level=INFO {msg}")
        time.sleep(2)


threading.Thread(target=background_worker, daemon=True).start()
