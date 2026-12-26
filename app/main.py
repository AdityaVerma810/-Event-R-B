from fastapi import FastAPI
app=FastAPI()

@app.get('/')
def greetings():
    return {"Helooo good morning"}

         