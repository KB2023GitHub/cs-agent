"""FastAPI 服务入口 - 智能客服系统 API"""
import json
import uuid
import time
import asyncio
from pathlib import Path
from typing import List, Optional
from datetime import datetime

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.messages import HumanMessage, AIMessage

from backend.config import config
from backend.models import (
    ChatRequest, ChatResponse,
    KBUploadResponse, KBInfo, KBActivateRequest,
    SessionCreateRequest, SessionInfo, SessionMessage,
    SettingsRequest, SettingsInfo,
)
from backend.kb_manager import kb_manager
from backend.retriever import hybrid_retriever
from backend.graph import chat_graph

# ─── FastAPI 应用 ─────────────────────────────────

app = FastAPI(
    title="智能客服系统",
    description="基于 LangGraph + RAG 的企业级智能客服",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── 简易会话存储（内存） ──────────────────────────

_sessions: dict = {}  # session_id → {title, messages, created_at, updated_at}


def _get_or_create_session(session_id: str, title: str = "新对话") -> dict:
    if session_id not in _sessions:
        _sessions[session_id] = {
            "id": session_id,
            "title": title,
            "messages": [],
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
        }
    return _sessions[session_id]


# ═══════════════════════════════════════════════════════════════
# 聊天 API
# ═══════════════════════════════════════════════════════════════

@app.post("/api/chat/stream")
async def chat_stream(request: ChatRequest):
    """SSE 流式对话"""
    api_key = request.api_key or config.get("llm.api_key")
    session = _get_or_create_session(request.session_id)
    session["messages"].append({
        "role": "user",
        "content": request.question,
        "timestamp": datetime.now().isoformat(),
    })

    async def event_generator():
        try:
            # Step 1: 使用 LangGraph 处理对话（非流式获取完整意图和检索）
            initial_state = {
                "query": request.question,
                "messages": [
                    HumanMessage(content=m["content"]) if m["role"] == "user"
                    else AIMessage(content=m["content"])
                    for m in session["messages"][-6:-1]
                ],
                "intent": "",
                "retrieved_docs": [],
                "answer": "",
                "needs_human": False,
            }

            result = chat_graph.invoke(initial_state)
            intent = result.get("intent", "knowledge")
            retrieved_docs = result.get("retrieved_docs", [])
            needs_human = result.get("needs_human", False)

            # 发送意图信息
            yield f"data: {json.dumps({'type': 'intent', 'content': intent}, ensure_ascii=False)}\n\n"

            # 发送检索来源
            if retrieved_docs:
                sources_preview = [doc[:150] for doc in retrieved_docs[:3]]
                yield f"data: {json.dumps({'type': 'sources', 'content': sources_preview}, ensure_ascii=False)}\n\n"

            # Step 2: 流式生成答案
            context = "\n\n---\n\n".join(retrieved_docs) if retrieved_docs else "无相关文档"
            company_name = config.get("agent.company_name", "智能客服")
            agent_name = config.get("agent.agent_name", "小智")

            system_prompt = f"""你是{company_name}的智能客服助手{agent_name}。
请基于以下知识库内容回答用户问题。
如果知识库中没有相关信息，请诚实告知，不要编造。

知识库内容:
{context}

请用友好、专业的语气回答。"""

            if intent == "chitchat":
                system_prompt = f"你是{company_name}的智能客服助手{agent_name}。请友好、自然地回应用户。"
            elif intent == "complaint":
                system_prompt = f"你是{company_name}的智能客服助手{agent_name}。用户表达了不满，请用同理心回应并告知转人工。"

            llm = ChatOpenAI(
                model=config.get("llm.model_name", "qwen3.5-plus"),
                temperature=config.get("llm.temperature", 0.7),
                api_key=api_key,
                base_url=config.get("llm.base_url"),
                streaming=True,
            )

            prompt = ChatPromptTemplate.from_messages([
                ("system", system_prompt),
                ("user", "{question}"),
            ])
            chain = prompt | llm | StrOutputParser()

            full_answer = ""
            async for chunk in chain.astream({"question": request.question}):
                if chunk:
                    full_answer += chunk
                    yield f"data: {json.dumps({'type': 'token', 'content': chunk}, ensure_ascii=False)}\n\n"

            # 保存到会话
            session["messages"].append({
                "role": "assistant",
                "content": full_answer,
                "timestamp": datetime.now().isoformat(),
            })
            session["updated_at"] = datetime.now().isoformat()
            if len(session["messages"]) <= 2:
                session["title"] = request.question[:30]

            yield f"data: {json.dumps({'type': 'done', 'content': ''})}\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'content': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """非流式对话"""
    api_key = request.api_key or config.get("llm.api_key")
    session = _get_or_create_session(request.session_id)
    session["messages"].append({
        "role": "user",
        "content": request.question,
        "timestamp": datetime.now().isoformat(),
    })

    try:
        initial_state = {
            "query": request.question,
            "messages": [
                HumanMessage(content=m["content"]) if m["role"] == "user"
                else AIMessage(content=m["content"])
                for m in session["messages"][-6:-1]
            ],
            "intent": "",
            "retrieved_docs": [],
            "answer": "",
            "needs_human": False,
        }

        result = chat_graph.invoke(initial_state)
        answer = result["answer"]
        intent = result.get("intent", "")
        sources = [doc[:200] for doc in result.get("retrieved_docs", [])]

        session["messages"].append({
            "role": "assistant",
            "content": answer,
            "timestamp": datetime.now().isoformat(),
        })
        session["updated_at"] = datetime.now().isoformat()
        if len(session["messages"]) <= 2:
            session["title"] = request.question[:30]

        return ChatResponse(answer=answer, sources=sources, intent=intent)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ═══════════════════════════════════════════════════════════════
# 知识库 API
# ═══════════════════════════════════════════════════════════════

@app.post("/api/kb/upload", response_model=KBUploadResponse)
async def upload_knowledge_base(files: List[UploadFile] = File(...)):
    """上传知识库文件"""
    upload_dir = Path("data/uploads")
    upload_dir.mkdir(parents=True, exist_ok=True)

    file_paths = []
    for file in files:
        file_path = upload_dir / file.filename
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        file_paths.append(str(file_path))

    try:
        doc_count, chunk_count = kb_manager.build_knowledge_base(file_paths)
        return KBUploadResponse(
            message=f"知识库构建完成",
            document_count=doc_count,
            chunk_count=chunk_count,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/kb/list", response_model=List[KBInfo])
async def list_knowledge_bases():
    """知识库列表"""
    kb_list = kb_manager.list_knowledge_bases()
    return [KBInfo(**kb) for kb in kb_list]


@app.post("/api/kb/activate")
async def activate_knowledge_base(request: KBActivateRequest):
    """激活指定知识库"""
    kb_manager._collection_name = request.name
    return {"message": f"知识库 [{request.name}] 已激活", "status": "active"}


@app.delete("/api/kb/clear")
async def clear_knowledge_base():
    """清空知识库"""
    kb_manager.delete_collection(kb_manager._collection_name)
    return {"message": "知识库已清空"}


# ═══════════════════════════════════════════════════════════════
# 会话 API
# ═══════════════════════════════════════════════════════════════

@app.post("/api/session/create", response_model=SessionInfo)
async def create_session(request: SessionCreateRequest):
    """创建会话"""
    session_id = str(uuid.uuid4())
    session = _get_or_create_session(session_id, request.title)
    return SessionInfo(
        id=session["id"],
        title=session["title"],
        created_at=session["created_at"],
        updated_at=session["updated_at"],
        message_count=0,
    )


@app.get("/api/session/list", response_model=List[SessionInfo])
async def list_sessions():
    """会话列表"""
    result = []
    for sid, s in _sessions.items():
        result.append(SessionInfo(
            id=s["id"],
            title=s["title"],
            created_at=s["created_at"],
            updated_at=s["updated_at"],
            message_count=len(s["messages"]),
        ))
    result.sort(key=lambda x: x.updated_at, reverse=True)
    return result


@app.get("/api/session/{session_id}/messages", response_model=List[SessionMessage])
async def get_session_messages(session_id: str):
    """获取会话历史"""
    if session_id not in _sessions:
        return []
    return [
        SessionMessage(**m)
        for m in _sessions[session_id]["messages"]
    ]


@app.delete("/api/session/{session_id}")
async def delete_session(session_id: str):
    """删除会话"""
    _sessions.pop(session_id, None)
    return {"message": "会话已删除"}


# ═══════════════════════════════════════════════════════════════
# 设置 API
# ═══════════════════════════════════════════════════════════════

@app.get("/api/settings", response_model=SettingsInfo)
async def get_settings():
    """获取设置"""
    return SettingsInfo(
        model_name=config.get("llm.model_name", ""),
        temperature=config.get("llm.temperature", 0.7),
        provider=config.get("llm.provider", "qwen"),
    )


@app.put("/api/settings")
async def update_settings(request: SettingsRequest):
    """更新设置"""
    if request.model_name is not None:
        config.set("llm.model_name", request.model_name)
    if request.temperature is not None:
        config.set("llm.temperature", request.temperature)
    if request.api_key is not None:
        config.set("llm.api_key", request.api_key)
    if request.base_url is not None:
        config.set("llm.base_url", request.base_url)
    return {"message": "设置已更新"}


# ═══════════════════════════════════════════════════════════════
# 健康检查
# ═══════════════════════════════════════════════════════════════

@app.get("/api/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "kb_documents": kb_manager.get_document_count(),
        "model": config.get("llm.model_name"),
    }


# ─── 启动入口 ──────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    host = config.get("server.host", "0.0.0.0")
    port = config.get("server.port", 8000)
    print(f"智能客服系统启动中... http://{host}:{port}")
    print(f"API 文档: http://{host}:{port}/docs")
    uvicorn.run(app, host=host, port=port)