from fastapi import FastAPI

app = FastAPI(title="Zrift")

@app.get("/")
def read_root():
    return {"message": "Welcome to your new FastAPI project!"}
