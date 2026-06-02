from pydantic import BaseModel
from typing import List, Optional, Dict, Any

class ParameterDef(BaseModel):
    name: str
    type: str
    description: str
    required: bool

class ScriptDef(BaseModel):
    name: str
    code: str

class SkillBase(BaseModel):
    identifier: str
    description: str
    enabled: bool = True
    parameters: List[ParameterDef] = []
    scripts: List[ScriptDef] = []

class SkillCreate(SkillBase):
    pass

class SkillResponse(SkillBase):
    id: int

class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[int] = None

class ConversationBase(BaseModel):
    title: str

class ConversationResponse(ConversationBase):
    id: int
    created_at: str

class MessageBase(BaseModel):
    role: str
    content: str

class MessageResponse(MessageBase):
    id: int
    conversation_id: int
    created_at: str
