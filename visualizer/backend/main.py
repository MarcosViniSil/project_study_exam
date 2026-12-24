import asyncio
from pathlib import Path
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
import uvicorn

app = FastAPI()
LOGS_PATH = Path("../../logs")

def get_latest_log() -> Path | None:
    log_files = list(LOGS_PATH.rglob("*.log"))
    print("log_files ",log_files)
    if not log_files:
        return None
    return max(log_files, key=lambda f: f.name)

@app.websocket("/ws/logs")
async def websocket_logs(websocket: WebSocket):
    await websocket.accept()
    
    latest_log = get_latest_log()
    if not latest_log:
        await websocket.send_text("Nenhum arquivo de log encontrado.")
        await websocket.close()
        return

    try:
        with open(latest_log, "r", encoding="utf-8") as file:
            await websocket.send_text(file.read())

            while True:
                line = file.readline()
                if line:
                    await websocket.send_text(line)
                else:
                    current_latest = get_latest_log()
                    if current_latest and current_latest != latest_log:
                        latest_log = current_latest
                        break  
                    await asyncio.sleep(0.5)
    except WebSocketDisconnect:
        print("Cliente desconectado")


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True, lifespan="on")