"""
命令行入口 - 个人助理交互循环
"""

import os
import sys

from dotenv import load_dotenv
from core.agent import PersonalAssistantAgent
from utils.logger import logger

# 加载环境变量
load_dotenv()


def main():
    """主函数：运行交互式命令行助手"""
    print("\n" + "=" * 50)
    print("欢迎使用 GoodPal 个人助理！")
    print("输入 'exit', 'quit' 或 'bye' 退出对话。")
    print("=" * 50 + "\n")

    # 初始化 Agent
    try:
        agent = PersonalAssistantAgent()
    except Exception as e:
        logger.error(f"Agent 初始化失败: {e}")
        print("程序启动失败，请检查配置和环境变量。")
        sys.exit(1)

    # 获取用户ID（简单起见，使用固定ID，实际应用中可以结合登录系统）
    user_id = input("请输入您的用户名（用于记忆关联，如 'alice'）：").strip()
    if not user_id:
        user_id = "default_user"
        logger.info(f"未输入用户名，使用默认ID: {user_id}")
    else:
        logger.info(f"当前用户ID: {user_id}")

    print(f"\n你好，{user_id}！有什么我可以帮你的？\n")

    # 主循环
    while True:
        try:
            user_input = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n再见！")
            break

        if not user_input:
            continue

        # 退出命令
        if user_input.lower() in ["exit", "quit", "bye"]:
            print("GoodPal: 再见！祝你有美好的一天！")
            break

        # 调用 Agent 处理
        response = agent.chat(user_input, user_id)
        print(f"GoodPal: {response}\n")


if __name__ == "__main__":
    main()