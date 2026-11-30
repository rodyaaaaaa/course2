from fastapi import FastAPI

try:
    from . import routers
except ImportError:
    from __init__ import routers

app = FastAPI()

for router in routers:
    app.include_router(router)