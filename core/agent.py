"""
Agent 核心模块 - 使用 LangGraph 构建对话流程图，集成 Mem0 记忆
实现：接收输入 → 检索记忆 → 调用 LLM → 执行工具（预留） → 存储记忆
"""

import os
from typing import Annotated, List, TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langchain_openai import ChatOpenAI
from langchain.chat_models import init_chat_model
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

from core.memory_client import MemoryClientWrapper
from utils.logger import logger


# ==================== 状态定义 ====================
class AgentState(TypedDict):
    """
    LangGraph 状态定义
    """
    messages: Annotated[List[HumanMessage | AIMessage], add_messages]
    mem0_user_id: str


# ==================== Agent 类 ====================
class PersonalAssistantAgent:
    """个人助理 Agent，管理对话流程与记忆"""

    def __init__(self, model_name: str = None, api_key: str = None,
                 base_url: str = None, model_provider: str = None,
                 mem0_api_key: str = None):
        """
        初始化 Agent

        Args:
            model_name: 模型名称，默认从环境变量 MODEL_NAME 读取
            api_key: API 密钥，默认从环境变量 BAILIAN_API_KEY 或 OPENAI_API_KEY 读取
            base_url: API 基础 URL，默认从环境变量 BAILIAN_BASE_URL 或 OPENAI_BASE_URL 读取
            model_provider: 模型提供商，默认 "openai"（阿里云百炼兼容 OpenAI 协议）
            mem0_api_key: Mem0 API 密钥，默认从环境变量 MEM0_API_KEY 读取
        """
        # 显式变量定义（保留并优先使用传入参数，否则从环境变量读取）
        model_name = model_name or os.getenv("MODEL_NAME", "qwen-plus")
        api_key = api_key or os.getenv("BAILIAN_API_KEY") or os.getenv("OPENAI_API_KEY")
        base_url = base_url or os.getenv("BAILIAN_BASE_URL") or os.getenv("OPENAI_BASE_URL")
        model_provider = model_provider or os.getenv("MODEL_PROVIDER", "openai")
        mem0_api_key = mem0_api_key or os.getenv("MEM0_API_KEY")

        # 使用 init_chat_model 初始化 LLM
        self.llm = init_chat_model(
            model=model_name,
            model_provider=model_provider,
            api_key=api_key,
            base_url=base_url
        )
        logger.info(f"LLM 初始化完成，模型: {model_name}，提供商: {model_provider}")

        # 初始化 Mem0 客户端
        self.memory_client = MemoryClientWrapper(api_key=mem0_api_key)

        # 构建 LangGraph 图
        self.graph = self._build_graph()
        logger.info("LangGraph 图构建完成")

    def _build_graph(self) -> StateGraph:
        """
        构建 LangGraph 状态图

        Returns:
            StateGraph: 编译后的图
        """
        # 创建状态图
        graph_builder = StateGraph(AgentState)

        # 添加节点：聊天处理节点
        graph_builder.add_node("chatbot", self._chatbot_node)

        # 设置入口和边
        graph_builder.add_edge(START, "chatbot")
        graph_builder.add_edge("chatbot", END)  # 单轮对话结束，不循环（CLI 循环在外层）

        return graph_builder.compile()

    def _chatbot_node(self, state: AgentState) -> dict:
        """
        聊天处理节点：检索记忆、生成回复、存储记忆

        Args:
            state: 当前状态

        Returns:
            dict: 更新后的状态（包含新消息）
        """
        messages = state["messages"]
        user_id = state["mem0_user_id"]

        # 获取用户最后一条消息
        if not messages:
            logger.warning("收到空消息列表")
            return {"messages": []}

        user_message = messages[-1].content

        try:
            # 1. 检索相关记忆
            memories = self.memory_client.search_memories(user_message, user_id)
            context = "相关信息来自之前的对话记忆：\n"
            if memories:
                for mem in memories:
                    context += f"- {mem}\n"
            else:
                context += "暂无相关历史记忆。\n"

            # 2. 构建系统提示词
            system_prompt = f"""你是一个贴心的个人助理。你可以帮助用户处理日常事务、提供建议、记录重要信息。
请利用提供的对话记忆上下文，提供个性化、连贯的帮助。如果记忆中有用户偏好或历史信息，请自然地融入回复。
如果记忆中没有相关信息，就根据当前对话内容提供最佳帮助。

{context}"""

            # 3. 调用 LLM
            full_messages = [SystemMessage(content=system_prompt)] + messages
            response = self.llm.invoke(full_messages)
            assistant_content = response.content

            # 4. 存储本轮交互到 Mem0
            self.memory_client.add_interaction(
                user_message=user_message,
                assistant_response=assistant_content,
                user_id=user_id
            )

            # 5. 返回新增的 AI 消息
            return {"messages": [AIMessage(content=assistant_content)]}

        except Exception as e:
            logger.error(f"处理对话时发生错误: {e}", exc_info=True)
            # 降级回复（不使用记忆）
            try:
                fallback_response = self.llm.invoke(messages)
                return {"messages": [fallback_response]}
            except Exception as fallback_e:
                logger.error(f"降级回复也失败了: {fallback_e}")
                error_msg = AIMessage(content="抱歉，我暂时无法处理您的请求，请稍后再试。")
                return {"messages": [error_msg]}

    def chat(self, user_input: str, user_id: str) -> str:
        """
        执行一轮对话

        Args:
            user_input: 用户输入文本
            user_id: 用户唯一标识

        Returns:
            str: 助手回复内容
        """
        # 构建初始状态
        initial_state = {
            "messages": [HumanMessage(content=user_input)],
            "mem0_user_id": user_id
        }

        # 配置（可用于追踪线程）
        config = {"configurable": {"thread_id": user_id}}

        # 运行图
        try:
            final_state = self.graph.invoke(initial_state, config)
            # 提取最后一条 AI 消息
            if final_state and "messages" in final_state and final_state["messages"]:
                last_message = final_state["messages"][-1]
                if isinstance(last_message, AIMessage):
                    return last_message.content
                else:
                    logger.warning("最终消息不是 AIMessage 类型")
                    return str(last_message)
            else:
                return "（无响应）"
        except Exception as e:
            logger.error(f"Agent 执行失败: {e}", exc_info=True)
            return "抱歉，我遇到了一些问题，请稍后再试。"

    def stream_chat(self, user_input: str, user_id: str):
        """
        流式对话生成器（预留接口，若需要流式输出可扩展）

        Args:
            user_input: 用户输入
            user_id: 用户ID

        Yields:
            str: 逐步生成的文本片段
        """
        # 注：当前 LangGraph 与流式结合需进一步配置，此处留作扩展接口
        yield self.chat(user_input, user_id)