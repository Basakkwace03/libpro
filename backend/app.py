from fastapi import FastAPI


app = FastAPI(
    title="Library Pro Management System"
)


@app.get("/")
def home():

    return {
        "message":
        "Library Pro API is running"
    }
