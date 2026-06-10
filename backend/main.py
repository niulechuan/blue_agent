from fastapi import FastAPI, HTTPException, Request, UploadFile, File, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from typing import List
import json
import os
import shutil
import uuid
import uvicorn
import time
import concurrent.futures

from database import init_db, get_db, SessionLocal, SkillModel, ConversationModel, MessageModel, TaskModel
from models import SkillCreate, SkillResponse, ChatRequest, ConversationBase, ConversationResponse, MessageResponse
from agent import chat_with_agent
executor = concurrent.futures.ThreadPoolExecutor(max_workers=10)

# Ensure data directories exist
os.makedirs(os.path.join("data", "uploads"), exist_ok=True)
os.makedirs(os.path.join("data", "outputs"), exist_ok=True)

app = FastAPI(title="Universal Agent API")

# Setup CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/api/files", StaticFiles(directory="data"), name="files")

@app.on_event("startup")
def startup_event():
    init_db()

@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...)):
    ext = os.path.splitext(file.filename)[1]
    unique_filename = f"{uuid.uuid4().hex}{ext}"
    file_path = os.path.join("data", "uploads", unique_filename)
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    abs_path = os.path.abspath(file_path)
    url = f"http://localhost:8000/api/files/uploads/{unique_filename}"
    
    return {
        "url": url,
        "local_path": abs_path,
        "filename": file.filename
    }

@app.get("/api/conversations", response_model=List[ConversationResponse])
def get_conversations(db: Session = Depends(get_db)):
    rows = db.query(ConversationModel).order_by(ConversationModel.created_at.desc()).all()
    return [{"id": r.id, "title": r.title, "created_at": r.created_at.isoformat() if r.created_at else ""} for r in rows]

@app.post("/api/conversations", response_model=ConversationResponse)
def create_conversation(conv: ConversationBase, db: Session = Depends(get_db)):
    new_conv = ConversationModel(title=conv.title)
    db.add(new_conv)
    db.commit()
    db.refresh(new_conv)
    return {"id": new_conv.id, "title": new_conv.title, "created_at": new_conv.created_at.isoformat() if new_conv.created_at else ""}

@app.delete("/api/conversations/{conv_id}")
def delete_conversation(conv_id: int, db: Session = Depends(get_db)):
    conv = db.query(ConversationModel).filter(ConversationModel.id == conv_id).first()
    if conv:
        db.delete(conv)
        db.commit()
    return {"message": "Deleted"}

@app.get("/api/conversations/{conv_id}/messages", response_model=List[MessageResponse])
def get_messages(conv_id: int, db: Session = Depends(get_db)):
    rows = db.query(MessageModel).filter(MessageModel.conversation_id == conv_id).order_by(MessageModel.id.asc()).all()
    return [{"id": r.id, "conversation_id": r.conversation_id, "role": r.role, "content": r.content, "created_at": r.created_at.isoformat() if r.created_at else ""} for r in rows]

@app.get("/api/skills", response_model=List[SkillResponse])
def get_skills(db: Session = Depends(get_db)):
    skills = db.query(SkillModel).all()
    
    result = []
    for row in skills:
        result.append({
            "id": row.id,
            "identifier": row.identifier,
            "description": row.description,
            "enabled": bool(row.enabled),
            "parameters": json.loads(row.parameters) if row.parameters else [],
            "scripts": json.loads(row.scripts) if row.scripts else []
        })
    return result

@app.post("/api/skills", response_model=SkillResponse)
def create_skill(skill: SkillCreate, db: Session = Depends(get_db)):
    try:
        new_skill = SkillModel(
            identifier=skill.identifier,
            description=skill.description,
            enabled=skill.enabled,
            parameters=json.dumps([p.dict() for p in skill.parameters]),
            scripts=json.dumps([s.dict() for s in skill.scripts])
        )
        db.add(new_skill)
        db.commit()
        db.refresh(new_skill)
        return {**skill.dict(), "id": new_skill.id}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))

@app.put("/api/skills/{skill_id}", response_model=SkillResponse)
def update_skill(skill_id: int, skill: SkillCreate, db: Session = Depends(get_db)):
    db_skill = db.query(SkillModel).filter(SkillModel.id == skill_id).first()
    if not db_skill:
        raise HTTPException(status_code=404, detail="Skill not found")
        
    db_skill.identifier = skill.identifier
    db_skill.description = skill.description
    db_skill.enabled = skill.enabled
    db_skill.parameters = json.dumps([p.dict() for p in skill.parameters])
    db_skill.scripts = json.dumps([s.dict() for s in skill.scripts])
    
    db.commit()
    return {**skill.dict(), "id": skill_id}

@app.delete("/api/skills/{skill_id}")
def delete_skill(skill_id: int, db: Session = Depends(get_db)):
    db_skill = db.query(SkillModel).filter(SkillModel.id == skill_id).first()
    if db_skill:
        db.delete(db_skill)
        db.commit()
    return {"message": "Skill deleted successfully"}

def run_chat_task(task_id: str, message: str, conv_id: int):
    # Using a new DB session for the background thread
    db = SessionLocal()
    try:
        task = db.query(TaskModel).filter(TaskModel.id == task_id).first()
        if task:
            task.status = "running"
            db.commit()
        
        # Fetch history from DB
        history_rows = db.query(MessageModel).filter(MessageModel.conversation_id == conv_id).order_by(MessageModel.id.asc()).all()
        history = [{"role": r.role, "content": r.content} for r in history_rows]
        
        # Save user message
        user_msg = MessageModel(conversation_id=conv_id, role="user", content=message)
        db.add(user_msg)
        db.commit()
        
        # Fetch enabled skills
        skill_rows = db.query(SkillModel).filter(SkillModel.enabled == True).all()
        skills = []
        for row in skill_rows:
            skills.append({
                "id": row.id,
                "identifier": row.identifier,
                "description": row.description,
                "parameters": json.loads(row.parameters) if row.parameters else [],
                "scripts": json.loads(row.scripts) if row.scripts else []
            })
            
        # Run agent with timeout
        future = executor.submit(chat_with_agent, message, history, skills, conv_id)
        try:
            # 6 minutes timeout
            response = future.result(timeout=360)
        except concurrent.futures.TimeoutError:
            response = {"role": "assistant", "content": "请求超时（超过6分钟）。"}
        except Exception as e:
            response = {"role": "assistant", "content": f"系统错误: {str(e)}"}
            
        # Save assistant message
        assistant_msg = MessageModel(conversation_id=conv_id, role=response["role"], content=response["content"])
        db.add(assistant_msg)
        db.commit()
        
        if task:
            task.status = "completed"
            task.result = json.dumps({"conversation_id": conv_id, "role": response["role"], "content": response["content"]})
            db.commit()
        
    except Exception as e:
        if task:
            task.status = "error"
            task.result = json.dumps({"error": str(e)})
            db.commit()
    finally:
        db.close()


@app.post("/api/chat")
def chat(request: ChatRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    conv_id = request.conversation_id
    
    # 1. Prepare conversation
    if not conv_id:
        title = request.message[:20] + "..." if len(request.message) > 20 else request.message
        new_conv = ConversationModel(title=title)
        db.add(new_conv)
        db.commit()
        db.refresh(new_conv)
        conv_id = new_conv.id
        
    # Generate task ID and save to DB
    task_id = str(uuid.uuid4())
    new_task = TaskModel(id=task_id, conversation_id=conv_id, status="pending")
    db.add(new_task)
    db.commit()
    
    # Add to background task
    background_tasks.add_task(run_chat_task, task_id, request.message, conv_id)
    
    return {"task_id": task_id, "conversation_id": conv_id, "status": "pending"}

@app.get("/api/tasks/{task_id}")
def get_task_status(task_id: str, db: Session = Depends(get_db)):
    task = db.query(TaskModel).filter(TaskModel.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
        
    return {
        "status": task.status,
        "result": json.loads(task.result) if task.result else None
    }

@app.get("/api/conversations/{conv_id}/tasks/active")
def get_active_tasks(conv_id: int, db: Session = Depends(get_db)):
    tasks = db.query(TaskModel).filter(
        TaskModel.conversation_id == conv_id, 
        TaskModel.status.in_(["pending", "running"])
    ).all()
    return [{"id": t.id, "status": t.status} for t in tasks]

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
