"""
记忆客户端模块 - 对 Mem0 SDK 的薄封装
提供统一的记忆存取接口
"""

from typing import List, Dict, Any, Optional
from mem0 import MemoryClient
from utils.logger import logger


class MemoryClientWrapper:
    """Mem0 记忆客户端封装类，简化调用并增加错误处理"""

    def __init__(self, api_key: Optional[str] = None):
        """
        初始化 Mem0 客户端

        Args:
            api_key: Mem0 API 密钥，若为 None 则从环境变量读取
        """
        try:
            self.client = MemoryClient(api_key=api_key)
            logger.info("Mem0 记忆客户端初始化成功")
        except Exception as e:
            logger.error(f"Mem0 客户端初始化失败: {e}")
            raise

    def search_memories(self, query: str, user_id: str, limit: int = 10) -> List[str]:
        """
        根据查询内容搜索相关记忆

        Args:
            query: 搜索查询文本
            user_id: 用户唯一标识
            limit: 返回记忆数量上限

        Returns:
            List[str]: 记忆文本列表
        """
        try:
            response = self.client.search(
                query,
                filters={"user_id": user_id},
                limit=limit
            )
            # 处理响应格式：response 是字典，包含 'results' 列表
            if isinstance(response, dict) and 'results' in response:
                memories = [item.get('memory', '') for item in response['results']]
                logger.debug(f"为用户 {user_id} 检索到 {len(memories)} 条记忆")
                return memories
            else:
                logger.warning(f"Mem0 搜索返回格式异常: {response}")
                return []
        except Exception as e:
            logger.error(f"搜索记忆失败: {e}")
            return []

    def add_interaction(self, user_message: str, assistant_response: str, user_id: str) -> bool:
        """
        将一轮对话存入记忆

        Args:
            user_message: 用户消息内容
            assistant_response: 助手回复内容
            user_id: 用户唯一标识

        Returns:
            bool: 是否成功存储
        """
        try:
            interaction = [
                {"role": "user", "content": user_message},
                {"role": "assistant", "content": assistant_response}
            ]
            result = self.client.add(interaction, user_id=user_id)
            added_count = len(result.get('results', [])) if isinstance(result, dict) else 0
            logger.info(f"为用户 {user_id} 添加了 {added_count} 条记忆")
            return True
        except Exception as e:
            logger.error(f"添加记忆失败: {e}")
            return False

    def get_user_memories(self, user_id: str) -> List[Dict[str, Any]]:
        """
        获取用户的所有记忆（用于调试或管理）

        Args:
            user_id: 用户唯一标识

        Returns:
            List[Dict]: 记忆列表
        """
        try:
            # 注意：Mem0 SDK 可能需要使用特定方法获取所有记忆，此处假设使用 search 空查询
            # 实际使用时请参考 Mem0 文档，这里仅作占位实现
            response = self.client.search("", filters={"user_id": user_id}, limit=100)
            if isinstance(response, dict) and 'results' in response:
                return response['results']
            return []
        except Exception as e:
            logger.error(f"获取用户记忆失败: {e}")
            return []