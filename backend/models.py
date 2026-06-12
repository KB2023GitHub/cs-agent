"""Pydantic 数据模型"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


# ─── 聊天 ───────────────────────────────────────────

class ChatRequest(BaseModel):
    """对话请求"""
    question: str = Field(..., description="用户问题")
    session_id: str = Field(default="default", description="会话ID")
    api_key: Optional[str] = Field(default=None, description="API Key（可选，覆盖配置）")
    stream: bool = Field(default=True, description="是否流式输出")


class ChatResponse(BaseModel):
    """非流式对话响应"""
    answer: str
    sources: List[str] = []
    intent: str = ""


# ─── 知识库 ─────────────────────────────────────────

class KBUploadResponse(BaseModel):
    """知识库上传响应"""
    message: str
    document_count: int
    chunk_count: int


class KBInfo(BaseModel):
    """知识库信息"""
    name: str
    document_count: int
    status: str  # active / inactive


class KBActivateRequest(BaseModel):
    """激活知识库请求"""
    name: str


# ─── 会话 ───────────────────────────────────────────

class SessionCreateRequest(BaseModel):
    """创建会话请求"""
    title: Optional[str] = Field(default="新对话")


class SessionInfo(BaseModel):
    """会话信息"""
    id: str
    title: str
    created_at: str
    updated_at: str
    message_count: int


class SessionMessage(BaseModel):
    """会话消息"""
    role: str  # user / assistant
    content: str
    timestamp: str


# ─── 设置 ───────────────────────────────────────────

class SettingsRequest(BaseModel):
    """设置请求"""
    model_name: Optional[str] = None
    temperature: Optional[float] = None
    api_key: Optional[str] = None
    base_url: Optional[str] = None


class SettingsInfo(BaseModel):
    """设置信息"""
    model_name: str
    temperature: float
    provider: str