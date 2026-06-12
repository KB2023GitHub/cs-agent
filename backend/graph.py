"""LangGraph 对话引擎 - 意图路由、检索、评分、生成、改写"""
from typing import TypedDict, List, Dict, Annotated, Literal, Optional
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser

from backend.config import config
from backend.retriever import hybrid_retriever


# ═══════════════════════════════════════════════════════════════
# 状态定义
# ═══════════════════════════════════════════════════════════════

class ChatState(TypedDict):
    """对话状态"""
    query: str                          # 当前用户问题
    messages: Annotated[List[BaseMessage], add_messages]  # 对话历史
    intent: str                         # 意图: knowledge / chitchat / complaint
    retrieved_docs: List[str]           # 检索到的文档内容
    answer: str                         # 生成的回答
    needs_human: bool                   # 是否需要转人工


# ═══════════════════════════════════════════════════════════════
# LLM 工厂
# ═══════════════════════════════════════════════════════════════

def get_llm(api_key: str = None, temperature: float = None) -> ChatOpenAI:
    """获取 LLM 实例"""
    return ChatOpenAI(
        model=config.get("llm.model_name", "qwen3.5-plus"),
        temperature=temperature or config.get("llm.temperature", 0.7),
        api_key=api_key or config.get("llm.api_key"),
        base_url=config.get("llm.base_url"),
    )


# ═══════════════════════════════════════════════════════════════
# Prompt 模板
# ═══════════════════════════════════════════════════════════════

INTENT_PROMPT = """你是一个意图分类器。请将用户问题分类为以下三类之一：

- knowledge: 询问知识、信息、操作方法、产品说明等需要查阅知识库的问题
- chitchat: 闲聊、问候、感谢、自我介绍等无需知识库的社交对话
- complaint: 投诉、抱怨、不满、要求退款/赔偿等负面反馈

请只回复一个单词: knowledge, chitchat 或 complaint。

用户问题: {query}

意图:"""

SYSTEM_PROMPT = """你是{company_name}的智能客服助手{agent_name}。
请基于以下知识库内容回答用户问题。
如果知识库中没有相关信息，请诚实告知，不要编造。

知识库内容:
{context}

请用友好、专业的语气回答。"""

CHITCHAT_PROMPT = """你是{company_name}的智能客服助手{agent_name}。
请友好、自然地回应用户的闲聊。
保持亲切、温暖的语气，可以适当使用一些表情符号。

当前对话:
{query}"""

COMPLAINT_PROMPT = """你是{company_name}的智能客服助手{agent_name}。
用户表达了不满情绪。请用同理心回应，表达歉意，并告知会转接人工客服处理。

用户反馈:
{query}"""

REWRITE_PROMPT = """将以下用户问题改写为更简洁、更精确的检索查询。
去除冗余词汇，保留核心信息点。只输出改写后的问题，不要加任何其他内容。

原始问题: {query}

改写后:"""


# ═══════════════════════════════════════════════════════════════
# 节点函数
# ═══════════════════════════════════════════════════════════════

def intent_router(state: ChatState) -> ChatState:
    """意图识别节点"""
    llm = get_llm(temperature=0.1)
    prompt = ChatPromptTemplate.from_template(INTENT_PROMPT)
    chain = prompt | llm | StrOutputParser()
    result = chain.invoke({"query": state["query"]})
    intent = result.strip().lower()
    if intent not in ("knowledge", "chitchat", "complaint"):
        intent = "knowledge"  # 默认作为知识问答
    state["intent"] = intent
    return state


def retrieve_knowledge(state: ChatState) -> ChatState:
    """知识检索节点"""
    docs = hybrid_retriever.retrieve(state["query"])
    state["retrieved_docs"] = [doc.page_content for doc in docs]
    return state


def grade_docs(state: ChatState) -> str:
    """相关性判断 → 条件路由"""
    if not state.get("retrieved_docs"):
        return "rewrite"
    # 简单判断：如果检索结果与问题相关性低，尝试改写
    # 这里使用一个简单的启发式：如果检索到的文档太短/太少，认为需要改写
    total_len = sum(len(doc) for doc in state["retrieved_docs"])
    if total_len < 50:
        return "rewrite"
    return "generate"


def generate_answer(state: ChatState) -> ChatState:
    """生成最终答案"""
    llm = get_llm()
    company_name = config.get("agent.company_name", "智能客服")
    agent_name = config.get("agent.agent_name", "小智")

    context = "\n\n---\n\n".join(state.get("retrieved_docs", ["无相关文档"]))
    system = SYSTEM_PROMPT.format(
        company_name=company_name,
        agent_name=agent_name,
        context=context,
    )

    messages = [("system", system)]
    # 添加历史消息
    if state.get("messages"):
        for msg in state["messages"][-6:]:  # 只保留最近 6 条
            if isinstance(msg, HumanMessage):
                messages.append(("user", msg.content))
            elif isinstance(msg, AIMessage):
                messages.append(("assistant", msg.content))
    messages.append(("user", state["query"]))

    prompt = ChatPromptTemplate.from_messages(messages)
    chain = prompt | llm | StrOutputParser()
    answer = chain.invoke({})
    state["answer"] = answer
    return state


def rewrite_query(state: ChatState) -> ChatState:
    """改写查询"""
    llm = get_llm(temperature=0.3)
    prompt = ChatPromptTemplate.from_template(REWRITE_PROMPT)
    chain = prompt | llm | StrOutputParser()
    new_query = chain.invoke({"query": state["query"]})
    state["query"] = new_query.strip()
    return state


def generate_chitchat(state: ChatState) -> ChatState:
    """闲聊回复"""
    llm = get_llm(temperature=0.8)
    company_name = config.get("agent.company_name", "智能客服")
    agent_name = config.get("agent.agent_name", "小智")
    prompt = ChatPromptTemplate.from_template(CHITCHAT_PROMPT)
    chain = prompt | llm | StrOutputParser()
    answer = chain.invoke({
        "company_name": company_name,
        "agent_name": agent_name,
        "query": state["query"],
    })
    state["answer"] = answer
    return state


def escalate_to_human(state: ChatState) -> ChatState:
    """转人工"""
    llm = get_llm(temperature=0.7)
    company_name = config.get("agent.company_name", "智能客服")
    agent_name = config.get("agent.agent_name", "小智")
    prompt = ChatPromptTemplate.from_template(COMPLAINT_PROMPT)
    chain = prompt | llm | StrOutputParser()
    answer = chain.invoke({
        "company_name": company_name,
        "agent_name": agent_name,
        "query": state["query"],
    })
    state["answer"] = answer
    state["needs_human"] = True
    return state


# ═══════════════════════════════════════════════════════════════
# 条件路由
# ═══════════════════════════════════════════════════════════════

def route_by_intent(state: ChatState) -> Literal["retrieve", "chitchat", "escalate"]:
    """根据意图路由"""
    intent = state.get("intent", "knowledge")
    if intent == "chitchat":
        return "chitchat"
    elif intent == "complaint":
        return "escalate"
    else:
        return "retrieve"


# ═══════════════════════════════════════════════════════════════
# 构建图
# ═══════════════════════════════════════════════════════════════

def build_chat_graph() -> StateGraph:
    """构建对话状态图"""
    workflow = StateGraph(ChatState)

    # 添加节点
    workflow.add_node("intent", intent_router)
    workflow.add_node("retrieve", retrieve_knowledge)
    workflow.add_node("generate", generate_answer)
    workflow.add_node("rewrite", rewrite_query)
    workflow.add_node("chitchat", generate_chitchat)
    workflow.add_node("escalate", escalate_to_human)

    # 设置入口
    workflow.set_entry_point("intent")

    # 意图路由
    workflow.add_conditional_edges(
        "intent",
        route_by_intent,
        {
            "retrieve": "retrieve",
            "chitchat": "chitchat",
            "escalate": "escalate",
        }
    )

    # 检索后评分路由
    workflow.add_conditional_edges(
        "retrieve",
        grade_docs,
        {
            "generate": "generate",
            "rewrite": "rewrite",
        }
    )

    # 改写后重新检索
    workflow.add_edge("rewrite", "retrieve")

    # 终结边
    workflow.add_edge("generate", END)
    workflow.add_edge("chitchat", END)
    workflow.add_edge("escalate", END)

    return workflow.compile()


# 全局单例
chat_graph = build_chat_graph()