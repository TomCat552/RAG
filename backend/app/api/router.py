from fastapi import APIRouter

from app.api.routes import auth, graph, spaces, system, users


api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(graph.router, prefix="/graph", tags=["graph"])
api_router.include_router(spaces.router, prefix="/spaces", tags=["spaces"])
api_router.include_router(system.router, prefix="/system/configs", tags=["system"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
