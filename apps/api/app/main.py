from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.api.edge import router as edge_router
from app.api.router import router as api_router
from app.core.config import settings

app=FastAPI(title="VIS IA Platform API",version="0.1.0",docs_url="/docs" if settings.env!="production" else None)
app.add_middleware(CORSMiddleware,allow_origins=settings.cors_list,allow_credentials=False,allow_methods=["*"],allow_headers=["*"])
app.include_router(api_router,prefix="/api/v1")
app.include_router(edge_router,prefix="/api/v1/edge",tags=["Edge"])

@app.get("/health")
def health(): return {"status":"ok","service":"visia-platform-api"}

@app.exception_handler(Exception)
async def unexpected(_:Request,exc:Exception):
    return JSONResponse(status_code=500,content={"detail":"Error interno controlado","type":type(exc).__name__})

