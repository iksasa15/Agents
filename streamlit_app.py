"""
واجهة ويب للـ Agent باستخدام Streamlit.
"""

import os
from pathlib import Path
import streamlit as st
from dotenv import load_dotenv

# تحميل .env من مجلد المشروع (يعمل حتى لو شغّلت من مجلد آخر)
_env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(_env_path, override=True)

st.set_page_config(
    page_title="Top-3 Research Agent",
    page_icon="🔍",
    layout="centered",
)

# تحقق فعلي من المفاتيح (طلب حقيقي لكل خدمة)
def verify_openrouter():
    """يرسل طلباً قصيراً لـ OpenRouter ويرجع (نجح: bool, رسالة: str)"""
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not key or "your_" in key.lower():
        return False, "المفتاح غير موجود أو لا يزال القيمة الافتراضية"
    try:
        import requests
        r = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}"},
            json={
                "model": "nvidia/nemotron-3-nano-30b-a3b:free",
                "messages": [{"role": "user", "content": "hi"}],
                "max_tokens": 5,
            },
            timeout=15,
        )
        if r.status_code == 401:
            return False, "مرفوض (401): المفتاح غير صحيح أو منتهي"
        if r.status_code != 200:
            return False, f"خطأ من الخادم: {r.status_code}"
        return True, "يعمل بشكل صحيح"
    except Exception as e:
        return False, str(e)


def verify_tavily():
    """يرسل طلب بحث قصير لـ Tavily ويرجع (نجح: bool, رسالة: str)"""
    key = os.environ.get("TAVILY_API_KEY", "").strip()
    if not key or "your_tavily" in key.lower():
        return False, "المفتاح غير موجود أو لا يزال القيمة الافتراضية"
    try:
        from tavily import TavilyClient
        client = TavilyClient(api_key=key)
        client.search("test", max_results=1)
        return True, "يعمل بشكل صحيح"
    except Exception as e:
        err = str(e).lower()
        if "401" in err or "unauthorized" in err or "api key" in err or "invalid" in err:
            return False, "مرفوض: المفتاح غير صحيح أو منتهي"
        return False, str(e)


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

# الشريط الجانبي: تحقق من المفاتيح
with st.sidebar:
    st.subheader("🔑 تحقق من المفاتيح")
    if st.button("🔄 تحقق الآن"):
        with st.spinner("جاري التحقق..."):
            ok_or, msg_or = verify_openrouter()
            ok_tv, msg_tv = verify_tavily()
            st.session_state["verify_or"] = (ok_or, msg_or)
            st.session_state["verify_tv"] = (ok_tv, msg_tv)
    # عرض آخر نتيجة تحقق
    if "verify_or" in st.session_state:
        ok_or, msg_or = st.session_state["verify_or"]
        st.write("**OPENROUTER:**", "✅ " + msg_or if ok_or else "❌ " + msg_or)
    else:
        st.write("**OPENROUTER:**", "اضغط «تحقق الآن»")
    if "verify_tv" in st.session_state:
        ok_tv, msg_tv = st.session_state["verify_tv"]
        st.write("**TAVILY:**", "✅ " + msg_tv if ok_tv else "❌ " + msg_tv)
    else:
        st.write("**TAVILY:**", "اضغط «تحقق الآن»")
    st.caption("التحقق يرسل طلباً فعلياً لكل خدمة.")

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
                err = str(e)
                if "Unauthorized" in err or "invalid API key" in err.lower() or "API key" in err:
                    # تحقق فعلي لمعرفة أي مفتاح فشل
                    ok_or, msg_or = verify_openrouter()
                    ok_tv, msg_tv = verify_tavily()
                    parts = ["❌ **تحقق من المفاتيح:**\n"]
                    if not ok_or:
                        parts.append(f"• **OPENROUTER_API_KEY:** {msg_or} — [احصل على مفتاح](https://openrouter.ai/keys)")
                    else:
                        parts.append("• **OPENROUTER_API_KEY:** ✅ يعمل")
                    if not ok_tv:
                        parts.append(f"• **TAVILY_API_KEY:** {msg_tv} — [احصل على مفتاح](https://tavily.com)")
                    else:
                        parts.append("• **TAVILY_API_KEY:** ✅ يعمل")
                    if ok_or and ok_tv:
                        parts.append("\n_كلا المفتاحين يعملان؛ قد يكون الخطأ مؤقتاً. جرّب مرة أخرى._")
                    answer = "\n".join(parts)
                else:
                    answer = f"❌ حدث خطأ: {e}"

        st.markdown(answer or "(لا توجد إجابة)")

    st.session_state.messages.append({"role": "assistant", "content": answer or "(لا توجد إجابة)"})

# زر مسح المحادثة
st.markdown("---")
if st.button("🗑️ مسح المحادثة"):
    st.session_state.messages = []
    st.rerun()
