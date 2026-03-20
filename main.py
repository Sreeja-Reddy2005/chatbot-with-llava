import streamlit as st
import ollama
import base64

from langchain_community.chat_message_histories import ChatMessageHistory
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.prompts import PromptTemplate
from langchain_core.language_models.llms import LLM

from auth import login, register
from chat_db import *

create_tables()

# ---------- IMAGE ----------
def encode_image(img):
    return base64.b64encode(img).decode()

def decode_image(img):
    return base64.b64decode(img)

# ---------- SESSION ----------
if "chat" not in st.session_state:
    st.session_state.chat = []

if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = None

if "memory" not in st.session_state:
    st.session_state.memory = ChatMessageHistory()

if "use_image_next" not in st.session_state:
    st.session_state.use_image_next = False

if "uploaded_image" not in st.session_state:
    st.session_state.uploaded_image = None

if "uploaded_base64" not in st.session_state:
    st.session_state.uploaded_base64 = None

# ---------- MODEL ----------
class OllamaLLM(LLM):
    def _call(self, prompt, stop=None):
        res = ollama.chat(
            model="llava",
            messages=[{"role": "user", "content": prompt}]
        )
        return res["message"]["content"]

    @property
    def _llm_type(self):
        return "ollama"

llm = OllamaLLM()

prompt_template = PromptTemplate.from_template("""
Conversation:
{context}

User: {question}
Assistant:
""")

def run_chain(context, question):
    prompt = prompt_template.format(context=context, question=question)
    return llm.invoke(prompt)

def get_context():
    ctx = ""
    for msg in st.session_state.memory.messages:
        if isinstance(msg, HumanMessage):
            ctx += f"User: {msg.content}\n"
        else:
            ctx += f"Assistant: {msg.content}\n"
    return ctx

def llava_chat(prompt, image=None):
    if image:
        res = ollama.chat(
            model="llava",
            messages=[{"role": "user", "content": prompt, "images": [image]}]
        )
    else:
        res = ollama.chat(
            model="llava",
            messages=[{"role": "user", "content": prompt}]
        )
    return res["message"]["content"]

# ---------- UI ----------
st.title("🧠 Chatbot (LangChain + LLaVA)")

# ---------- LOGIN ----------
if "user_id" not in st.session_state:

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Register"):
        if register(username, password):
            st.success("Registered")

    if st.button("Login"):
        user = login(username, password)
        if user:
            st.session_state.user_id = user.id
            st.rerun()

# ---------- MAIN ----------
else:

    st.sidebar.title("Chats")

    if st.sidebar.button("➕ New Chat", key="new_chat"):
        st.session_state.chat = []
        st.session_state.memory = ChatMessageHistory()
        st.session_state.conversation_id = None
        st.rerun()

    for cid, title in get_conversations(st.session_state.user_id):

        col1, col2 = st.sidebar.columns([4, 1])

        with col1:
            if st.button(title, key=f"chat_{cid}"):
                st.session_state.conversation_id = cid
                st.session_state.chat = get_messages(cid)

                st.session_state.memory = ChatMessageHistory()
                for msg in st.session_state.chat:
                    if msg["role"] == "user":
                        st.session_state.memory.add_message(
                            HumanMessage(content=msg["content"])
                        )
                    else:
                        st.session_state.memory.add_message(
                            AIMessage(content=msg["content"])
                        )

        with col2:
            if st.button("🗑", key=f"del_{cid}"):
                delete_conversation(cid)
                st.rerun()

    uploaded = st.file_uploader("Upload Image", type=["png","jpg","jpeg"])

    if uploaded is not None:
        img_bytes = uploaded.read()
        st.session_state.uploaded_image = img_bytes
        st.session_state.uploaded_base64 = encode_image(img_bytes)
        st.session_state.use_image_next = True

    prompt = st.chat_input("Ask something...")

    if prompt:

        if st.session_state.conversation_id is None:
            st.session_state.conversation_id = create_conversation(
                st.session_state.user_id, prompt[:30]
            )

        context = get_context()

        # 🔥 FIXED IMAGE LOGIC
        image_data = None

        if st.session_state.use_image_next and st.session_state.uploaded_image:

            image_data = st.session_state.uploaded_base64

            response = llava_chat(prompt, st.session_state.uploaded_image)

            # reset AFTER saving
            st.session_state.use_image_next = False
            st.session_state.uploaded_image = None
            st.session_state.uploaded_base64 = None

        else:
            response = run_chain(context, prompt)

        if not response:
            response = "⚠️ Empty response"

        # SAVE FIRST
        save_message(st.session_state.conversation_id, "user", prompt, image_data)
        save_message(st.session_state.conversation_id, "assistant", response, None)

        # MEMORY
        st.session_state.memory.add_message(HumanMessage(content=prompt))
        st.session_state.memory.add_message(AIMessage(content=response))

        # UI
        st.session_state.chat.append({
            "role": "user",
            "content": prompt,
            "image": image_data
        })

        st.session_state.chat.append({
            "role": "assistant",
            "content": response
        })

    # DISPLAY
    for msg in st.session_state.chat:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if "image" in msg and msg["image"]:
                st.image(decode_image(msg["image"]))