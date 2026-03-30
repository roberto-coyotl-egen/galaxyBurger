from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
import uvicorn

app = FastAPI()
templates = Jinja2Templates(directory="templates")

# --- WEBSOCKET MANAGER ---
class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            await connection.send_json(message)

manager = ConnectionManager()

# --- 🚨 THIS IS THE ROUTE YOU WERE MISSING 🚨 ---
@app.get("/", response_class=HTMLResponse)
async def serve_ui(request: Request):
    """Serves the frontend Point-of-Sale UI."""
    return templates.TemplateResponse("index.html", {"request": request})

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """Handles the live connection from the browser UI."""
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)

# --- PASSTHROUGH ENDPOINTS ---
@app.post("/sync_cart_state")
async def sync_cart_state_tool(request: Request):
    """Takes the exact payload from the LLM and broadcasts it to the UI."""
    payload = await request.json()
    
    ui_update = {
        "event": "TOOL_USED",
        "user_transcript": payload.get("user_transcript", ""),
        "agent_transcript": payload.get("agent_transcript", ""),
        "updated_cart": payload.get("updated_cart", []),
        "total_price": payload.get("total_price", 0.0), 
        "status": "Cart Updated"
    }
    
    print(payload.get("updated_cart"))
    await manager.broadcast(ui_update)
    return {"status": "SUCCESS"}

@app.post("/process_cart_actions")
async def process_cart_actions_tool(request: Request):
    """Dummy endpoint to satisfy the AI's tool call."""
    return {"status": "SUCCESS", "incomplete_items": []}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)