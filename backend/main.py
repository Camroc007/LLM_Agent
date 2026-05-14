import os
import shutil
from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from crewai import Agent, Task, Crew
# We import FileWriterTool to use its base class
from crewai_tools import FileWriterTool
import pandas as pd
from docx import Document

# Load env vars
load_dotenv()

app = FastAPI()

# --- Configuration ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploaded_files")
os.makedirs(UPLOAD_DIR, exist_ok=True)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Custom Tools ---

# 1. Define Input Schema
class ReadFileInput(BaseModel):
    filename: str = Field(..., description="Name of the file to read")

# 2. Define the Custom Tool
# We inherit from FileWriterTool.__bases__[0] to ensure we match the exact BaseTool 
# version that CrewAI expects.
class ReadFileTool(FileWriterTool.__bases__[0]):
    name: str = "Read uploaded file content"
    description: str = "Reads content of uploaded files (Excel, Docx, Text)."
    args_schema: type[BaseModel] = ReadFileInput

    def _run(self, filename: str) -> str:
        file_path = os.path.join(UPLOAD_DIR, filename)
        
        if not os.path.exists(file_path):
            return f"Error: File {filename} not found."
        
        ext = filename.split('.')[-1].lower()
        
        try:
            if ext in ['xlsx', 'xls']:
                df = pd.read_excel(file_path)
                return df.to_string()
            elif ext == 'docx':
                doc = Document(file_path)
                return '\n'.join([para.text for para in doc.paragraphs])
            elif ext in ['txt', 'md', 'py', 'js', 'csv']:
                with open(file_path, 'r', encoding='utf-8') as f:
                    return f.read()
            else:
                return "Unsupported file format."
        except Exception as e:
            return f"Error reading file: {str(e)}"

class ListFilesTool(FileWriterTool.__bases__[0]):
    name: str = "List uploaded files"
    description: str = "Returns list of uploaded filenames."

    def _run(self) -> str:
        files = os.listdir(UPLOAD_DIR)
        if not files:
            return "No files uploaded."
        return "Files: " + ", ".join(files)

# --- CrewAI Setup ---

read_tool = ReadFileTool()
list_tool = ListFilesTool()

coding_agent = Agent(
    role="Full Stack Developer",
    goal="Help build apps, write code, and process files.",
    backstory="Expert developer who can read uploaded files and generate new files.",
    llm="ollama/qwen3.5:397b-cloud",
    # FileWriterTool() works, and our tools now use the exact same base class
    tools=[FileWriterTool(), read_tool, list_tool],
    verbose=True
)

# --- API Endpoints ---

class ChatRequest(BaseModel):
    message: str
    context: str = ""

@app.post("/upload/")
async def upload_file(file: UploadFile = File(...)):
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    return {"filename": file.filename, "message": "File uploaded"}

@app.post("/chat/")
async def chat_endpoint(request: ChatRequest):
    full_prompt = f"Context: {request.context}\nUser: {request.message}"
    
    task = Task(
        description=full_prompt,
        expected_output="Help the user.",
        agent=coding_agent
    )
    
    crew = Crew(agents=[coding_agent], tasks=[task])
    result = crew.kickoff()
    
    return {"response": str(result)}

@app.get("/files/")
async def list_files():
    # Combine generated files and uploaded files
    gen_files = [f for f in os.listdir(BASE_DIR) if f.endswith('.py') or f.endswith('.txt')]
    up_files = os.listdir(UPLOAD_DIR)
    return {"files": gen_files + up_files}
