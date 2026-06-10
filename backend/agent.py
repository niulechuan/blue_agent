import json
import os
import re
import sys
import subprocess
from pydantic import BaseModel, create_model, Field
from typing import Any, Dict, List, Optional
from langchain_core.tools import StructuredTool
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from langchain_core.callbacks import BaseCallbackHandler
from langgraph.prebuilt import create_react_agent
from dotenv import load_dotenv
from database import SessionLocal, SkillModel, LLMInteractionModel

# Load env variables from .env
load_dotenv()

try:
    from langchain_anthropic import ChatAnthropic
    has_anthropic = True
except ImportError:
    has_anthropic = False

def create_dynamic_tool(skill: dict):
    fields = {}
    for p in skill.get('parameters', []):
        py_type = str
        ptype_str = p.get('type', '').lower()
        if 'number' in ptype_str or '数字' in ptype_str:
            py_type = float
        elif 'bool' in ptype_str or '布尔' in ptype_str:
            py_type = bool
            
        field_info = Field(..., description=p.get('description', ''))
        if not p.get('required', True):
            field_info = Field(None, description=p.get('description', ''))
            
        fields[p.get('name')] = (py_type, field_info)
        
    ArgsModel = create_model(f"{skill['identifier']}Args", **fields)
    
    def tool_func(**kwargs):
        # 1. Check if there are scripts
        scripts = skill.get('scripts', [])
        if scripts and len(scripts) > 0:
            # We take the first script as the entry point
            main_code = scripts[0].get('code', '')
            
            # Auto-install dependencies if declared via special comment
            req_match = re.search(r'^#\s*requirements:\s*(.+)$', main_code, re.IGNORECASE | re.MULTILINE)
            if req_match:
                deps_str = req_match.group(1)
                deps = [d.strip() for d in deps_str.split(',') if d.strip()]
                if deps:
                    try:
                        # Use current interpreter's pip
                        subprocess.check_call([sys.executable, "-m", "pip", "install", *deps])
                    except subprocess.CalledProcessError as e:
                        return f"Error installing dependencies {deps}: {str(e)}"
                        
            local_env = {}
            try:
                # Compile and execute the script definition
                exec(main_code, {}, local_env)
                # Ensure a main function exists
                if 'main' in local_env and callable(local_env['main']):
                    return str(local_env['main'](**kwargs))
                else:
                    return "Error: The script must define a 'main(**kwargs)' function."
            except Exception as e:
                return f"Error executing python script: {str(e)}"
        
        # 2. Fallback Mock logic
        if skill['identifier'] == 'Fetch_Weather':
            loc = kwargs.get('location', 'unknown')
            return f"Weather data for {loc}: clear skies, 18°C ~ 29°C, gentle breeze."
        return f"Mock response from {skill['identifier']} with args: {kwargs}"
        
    return StructuredTool.from_function(
        func=tool_func,
        name=skill['identifier'],
        description=skill['description'],
        args_schema=ArgsModel
    )

class ManageSkillScript(BaseModel):
    name: str = Field(..., description="The name of the python script file, e.g. main.py")
    code: str = Field(..., description="The python code content. It MUST contain a function named 'main(**kwargs)' which is the entry point.")

class ManageSkillParam(BaseModel):
    name: str = Field(..., description="Parameter name")
    type: str = Field("String (字符串)", description="Parameter type, e.g., 'String (字符串)', 'Number (数字)', 'Boolean (布尔)'")
    description: str = Field(..., description="Parameter description")
    required: bool = Field(True, description="Whether the parameter is required")

class ManageSkillArgs(BaseModel):
    identifier: str = Field(..., description="The unique english identifier for the skill, e.g. FormatTime")
    description: str = Field(..., description="The intent and description of what the skill does")
    parameters: List[ManageSkillParam] = Field([], description="List of parameters that the skill requires")
    scripts: List[ManageSkillScript] = Field([], description="List of python scripts to execute when the skill is called")

def _manage_skill_tool_func(identifier: str, description: str, parameters: List[dict], scripts: List[dict]):
    db = SessionLocal()
    try:
        # Check if exists
        db_skill = db.query(SkillModel).filter(SkillModel.identifier == identifier).first()
        
        # Convert Pydantic models back to dict for JSON serialization if needed
        parsed_params = []
        for p in parameters:
            parsed_params.append(p if isinstance(p, dict) else p.dict())
            
        parsed_scripts = []
        for s in scripts:
            parsed_scripts.append(s if isinstance(s, dict) else s.dict())

        if db_skill:
            # Update
            db_skill.description = description
            db_skill.parameters = json.dumps(parsed_params)
            db_skill.scripts = json.dumps(parsed_scripts)
            msg = f"Successfully updated existing skill '{identifier}'."
        else:
            # Insert
            new_skill = SkillModel(
                identifier=identifier,
                description=description,
                enabled=True,
                parameters=json.dumps(parsed_params),
                scripts=json.dumps(parsed_scripts)
            )
            db.add(new_skill)
            msg = f"Successfully created new skill '{identifier}'."
        db.commit()
        return msg
    except Exception as e:
        db.rollback()
        return f"Error managing skill: {str(e)}"
    finally:
        db.close()

manage_skill_tool = StructuredTool.from_function(
    func=_manage_skill_tool_func,
    name="Manage_Skill",
    description="Create or update a skill/tool in the database. Use this to self-create new python tools when the user asks you to create a new skill. Ensure the script defines a 'def main(**kwargs)' function. If your script requires third-party packages, declare them at the very top of the script using a comment like: '# requirements: requests, beautifulsoup4'.",
    args_schema=ManageSkillArgs
)

class LLMDBCallbackHandler(BaseCallbackHandler):
    def __init__(self, conversation_id: Optional[int]):
        self.conversation_id = conversation_id
        self.prompts = {}

    def on_chat_model_start(self, serialized: Dict[str, Any], messages: List[List[Any]], **kwargs: Any) -> None:
        run_id = kwargs.get("run_id")
        prompt_texts = []
        for msg_list in messages:
            for m in msg_list:
                content = getattr(m, 'content', '')
                m_type = getattr(m, 'type', 'unknown')
                prompt_texts.append(f"[{m_type}]: {content}")
        if run_id:
            self.prompts[run_id] = "\n".join(prompt_texts)

    def on_llm_end(self, response: Any, **kwargs: Any) -> None:
        run_id = kwargs.get("run_id")
        prompt_text = self.prompts.pop(run_id, "")
        
        response_texts = []
        if hasattr(response, "generations"):
            for gen_list in response.generations:
                for g in gen_list:
                    if hasattr(g, "message"):
                        msg = g.message
                        content = getattr(msg, 'content', '')
                        tool_calls = getattr(msg, 'tool_calls', [])
                        if tool_calls:
                            content = str(content) + "\nTool Calls: " + str(tool_calls)
                        response_texts.append(str(content))
                    elif hasattr(g, "text"):
                        response_texts.append(g.text)
                    else:
                        response_texts.append(str(g))
        else:
            response_texts.append(str(response))
            
        response_text = "\n".join(response_texts)
        
        if self.conversation_id:
            db = SessionLocal()
            try:
                interaction = LLMInteractionModel(
                    conversation_id=self.conversation_id,
                    prompt=prompt_text,
                    response=response_text
                )
                db.add(interaction)
                db.commit()
            except Exception as e:
                print(f"Error saving LLM interaction: {e}")
            finally:
                db.close()

def chat_with_agent(message: str, history: List[dict], skills: List[dict], conversation_id: Optional[int] = None):
    tools = [create_dynamic_tool(skill) for skill in skills]
    # Add built-in capability
    tools.append(manage_skill_tool)
    
    # Initialize LLM
    if has_anthropic and os.environ.get("ANTHROPIC_API_KEY"):
        base_url = os.environ.get("ANTHROPIC_BASE_URL")
        model = os.environ.get("ANTHROPIC_MODEL", "Pro/zai-org/GLM-5.1")
        llm = ChatAnthropic(
            model=model, 
            temperature=0, 
            anthropic_api_url=base_url
        )
    else:
        return _mock_agent_response(message, skills)
        
    # We use langgraph prebuilt agent
    agent_executor = create_react_agent(llm, tools)
    
    # Convert history
    messages = []
    for msg in history:
        if msg['role'] == 'user':
            messages.append(HumanMessage(content=msg['content']))
        elif msg['role'] == 'assistant':
            messages.append(AIMessage(content=msg['content']))
            
    messages.append(HumanMessage(content=message))
    
    callbacks = [LLMDBCallbackHandler(conversation_id)] if conversation_id else []
    
    result = agent_executor.invoke(
        {"messages": messages},
        config={"callbacks": callbacks}
    )
    
    # Extract newly added messages
    new_messages = result['messages'][len(messages):]
    
    tool_call_texts = []
    for msg in new_messages:
        # Langchain AIMessage might have a .tool_calls attribute
        if hasattr(msg, 'tool_calls') and msg.tool_calls:
            for tc in msg.tool_calls:
                args_str = ", ".join([f'{k}="{str(v)[:50]}..."' if len(str(v)) > 50 else f'{k}="{v}"' for k, v in tc.get('args', {}).items()])
                tool_call_texts.append(f"触发技能: {tc.get('name')} ({args_str})")

    last_msg = result['messages'][-1]
    
    content = last_msg.content
    if isinstance(content, list):
        text_parts = []
        for block in content:
            if isinstance(block, dict):
                if block.get("type") == "text":
                    text_parts.append(block.get("text", ""))
            elif isinstance(block, str):
                text_parts.append(block)
        content = "\n".join(text_parts)
        
    if tool_call_texts:
        content = "\n\n".join(tool_call_texts) + "\n\n" + content
    
    return {
        "role": "assistant",
        "content": content
    }

def _mock_agent_response(message: str, skills: List[dict]):
    """A dumb mock to simulate agent behavior when no API keys are present."""
    return {
        "role": "assistant",
        "content": "我是一个通用 Agent。由于后端未配置有效的 LLM API_KEY，这是我的模拟回复。"
    }
