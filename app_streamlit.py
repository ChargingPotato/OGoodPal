# app_streamlit.py
import os
import streamlit as st
from dotenv import load_dotenv
from core.agent import PersonalAssistantAgent

load_dotenv()

st.set_page_config(page_title="GoodPal 助理", page_icon="🤖", layout="wide")


# 缓存 Agent 实例，避免反复初始化
@st.cache_resource
def get_agent():
    return PersonalAssistantAgent()


agent = get_agent()

# 侧边栏配置
with st.sidebar:
    st.title("⚙️ 设置")
    user_id = st.text_input("👤 用户标识", value="alice", key="mem_user_id")
    st.divider()
    if st.button("🗑️ 清空当前会话记录", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    st.markdown("---")
    st.markdown("### ℹ️ 关于")
    st.markdown("基于 LangGraph + Mem0 构建的记忆型个人助理")

# 主界面标题
st.title("🧠 GoodPal 个人助理")
st.caption("我可以记住你的偏好，提供个性化帮助。")

# 初始化聊天历史
if "messages" not in st.session_state:
    st.session_state.messages = []

# 渲染历史消息
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# 处理用户输入
if prompt := st.chat_input("告诉我你需要什么帮助..."):
    # 显示用户消息
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # 调用 Agent 获取回复
    with st.chat_message("assistant"):
        with st.spinner("思考中..."):
            # 注意：这里传入的是 session_state 中的 user_id
            response = agent.chat(prompt, st.session_state.get("mem_user_id", "alice"))
            st.markdown(response)

    st.session_state.messages.append({"role": "assistant", "content": response})