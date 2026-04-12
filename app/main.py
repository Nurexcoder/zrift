from fastapi import FastAPI
from app.routers.search import router as search_router
from app.routers.chat import router as chat_router

app = FastAPI(title="Zrift")
app.include_router(search_router)
app.include_router(chat_router)


@app.get("/")
def read_root():
    return {"message": "Welcome to your new FastAPI project!"}
