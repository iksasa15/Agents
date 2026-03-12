"""
واجهة ويب للـ Agent باستخدام Streamlit.
"""

import os
import streamlit as st
from dotenv import load_dotenv

load_dotenv(override=True)

st.set_page_config(
    page_title="Top-3 Research Agent",
    page_icon="🔍",
    layout="centered",
)

# تحميل الـ agent بعد التأكد من المفاتيح
def get_agent():
    if "agent" not in st.session_state:
        if not os.environ.get("OPENROUTER_API_KEY"):
            st.error("⛔ **OPENROUTER_API_KEY** غير موجود. أضفه في ملف `.env`")
            st.stop()
        if not os.environ.get("TAVILY_API_KEY"):
            st.error("⛔ **TAVILY_API_KEY** غير موجود. أضفه في ملف `.env`")
            st.stop()
        from agent_top3_research import agent
        st.session_state.agent = agent
    return st.session_state.agent


# ترويسة
st.title("🔍 Top-3 Research Agent")
st.caption("يسأل سؤالاً → يبحث → يقرأ أفضل 3 نتائج → يجيب من محتواها فقط")

st.markdown("---")

# سجل المحادثة في الجلسة
if "messages" not in st.session_state:
    st.session_state.messages = []

# عرض الرسائل السابقة
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# حقل الإدخال
if prompt := st.chat_input("اكتب سؤالك هنا..."):
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("جاري البحث والقراءة والإجابة..."):
            try:
                agent = get_agent()
                from langchain_core.messages import HumanMessage
                result = agent.invoke({"messages": [HumanMessage(content=prompt)]})
                messages = result.get("messages", [])
                # آخر رسالة من الـ agent هي الإجابة النهائية
                last = messages[-1] if messages else None
                answer = getattr(last, "content", None) if last else None
                if not answer and last:
                    answer = str(last)
            except Exception as e:
                answer = f"❌ حدث خطأ: {e}"

        st.markdown(answer or "(لا توجد إجابة)")

    st.session_state.messages.append({"role": "assistant", "content": answer or "(لا توجد إجابة)"})

# زر مسح المحادثة
st.markdown("---")
if st.button("🗑️ مسح المحادثة"):
    st.session_state.messages = []
    st.rerun()
