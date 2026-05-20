"""
main.py — FastAPI application entry point
Serves static UI and exposes POST /convert endpoint
"""
import json
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from contextlib import asynccontextmanager
import uvicorn

from parser import parse_file
from prompt_builder import build_prompt
from llm import call_llm, parse_json_response


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(title="BDD Feature Generator", lifespan=lifespan)


@app.post("/convert")
async def convert(
    file: UploadFile = File(...),
    feature_name: str = Form(...),
    bdd_style: str = Form("both"),
    extra_rules: str = Form(""),
):
    """
    Accepts an uploaded Excel or Word file plus metadata,
    parses it, builds a GPT-4o prompt, calls OpenAI, and
    returns a JSON array of Gherkin scenario objects.
    """
    filename = file.filename or ""
    ext = filename.rsplit(".", 1)[-1].lower()

    if ext not in ("xlsx", "xls", "docx"):
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Please upload .xlsx, .xls or .docx"
        )

    file_bytes = await file.read()

    # Parse the uploaded file into structured data
    parsed = parse_file(file_bytes, ext, filename)

    # Build the full prompt string
    prompt = build_prompt(
        parsed=parsed,
        feature_name=feature_name,
        bdd_style=bdd_style,
        extra_rules=extra_rules,
    )

    # Call OpenAI GPT-4o
    raw_response = await call_llm(prompt)

    # Parse the JSON array from the response
    scenarios = parse_json_response(raw_response)

    return JSONResponse(content={"scenarios": scenarios})


# Serve static files (UI)
app.mount("/", StaticFiles(directory="static", html=True), name="static")


if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
