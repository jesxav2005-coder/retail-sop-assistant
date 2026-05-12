import csv
import json
import os
import time
import uuid
from io import StringIO
from pathlib import Path

import requests
import streamlit as st


API_BASE = os.getenv("RETAIL_SOP_API", "http://127.0.0.1:9000")
BASE_DIR = Path(__file__).resolve().parent.parent
DOCS_DIR = BASE_DIR / "docs"
DOCS_DIR.mkdir(exist_ok=True)

ROLE_DETAILS = {
    "Customer": {
        "summary": "Customer-facing SOP help for orders, cancellations, and returns.",
        "access": ["Orders", "Cancellations", "Returns"],
        "blocked": ["Billing exceptions", "Stock operations"],
        "quick_questions": [
            "What is the return process?",
            "How can a customer cancel an order?",
            "What should I do for a damaged item return?",
        ],
    },
    "Cashier": {
        "summary": "Counter support for billing exceptions, returns, orders, and cancellations.",
        "access": ["Orders", "Cancellations", "Returns", "Billing exceptions"],
        "blocked": ["Stock operations"],
        "quick_questions": [
            "How should I handle a billing exception?",
            "What should I do if barcode scanning fails?",
            "What is the refund process for returns?",
            "How do I handle receipt or payment issues?",
        ],
    },
    "Manager": {
        "summary": "Store-level SOP access for billing, returns, and inventory operations.",
        "access": ["Orders", "Cancellations", "Returns", "Billing exceptions", "Stock operations"],
        "blocked": [],
        "quick_questions": [
            "What is the stock process?",
            "How should low stock be handled?",
            "How do managers approve billing exceptions?",
            "What is the escalation process for damaged returns?",
        ],
    },
}


def api_get(path, **params):
    response = requests.get(f"{API_BASE}{path}", params=params, timeout=30)
    response.raise_for_status()
    return response.json()


def api_post(path, payload=None):
    response = requests.post(f"{API_BASE}{path}", json=payload or {}, timeout=30)
    response.raise_for_status()
    return response.json()


def feedback_csv(records):
    output = StringIO()
    fieldnames = [
        "id",
        "question",
        "feedback_type",
        "rating",
        "issue",
        "suggestion",
        "role",
        "citations",
        "review_status",
        "timestamp",
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for record in records:
        writer.writerow({field: record.get(field, "") for field in fieldnames})
    return output.getvalue()


def init_state():
    if "all_chats" not in st.session_state:
        st.session_state.all_chats = {
            "Customer": {},
            "Cashier": {},
            "Manager": {},
        }
    if "active_sid" not in st.session_state:
        st.session_state.active_sid = None
    if "feedback_form_for" not in st.session_state:
        st.session_state.feedback_form_for = None


def save_feedback(message, role, feedback_type, rating, issue="", suggestion=""):
    return api_post(
        "/feedback",
        {
            "question": message.get("question", ""),
            "answer": message.get("content", ""),
            "feedback_type": feedback_type,
            "role": role,
            "issue": issue,
            "suggestion": suggestion,
            "rating": rating,
            "citations": json.dumps(message.get("citations", []), ensure_ascii=True),
        },
    )


def ask_question(history, role, query):
    history.append({"role": "user", "content": query})
    try:
        payload = api_get("/ask", q=query, role=role)
        answer = payload.get("answer", "No response")
        citations = payload.get("citations", [])
    except Exception as exc:
        answer = f"Backend error: {exc}"
        citations = []

    history.append(
        {
            "role": "assistant",
            "content": answer,
            "citations": citations,
            "question": query,
        }
    )


def render_role_dashboard(role, history):
    details = ROLE_DETAILS[role]

    st.title(f"{role} SOP Assistant")
    st.caption(details["summary"])

    metric_col1, metric_col2, metric_col3 = st.columns(3)
    metric_col1.metric("Accessible SOP Areas", len(details["access"]))
    metric_col2.metric("Chat Messages", len(history))
    metric_col3.metric("Access Mode", "Full" if not details["blocked"] else "Limited")

    left, right = st.columns([2, 1])
    with left:
        st.subheader("Quick Questions")
        quick_cols = st.columns(2)
        for index, question in enumerate(details["quick_questions"]):
            with quick_cols[index % 2]:
                if st.button(question, key=f"quick_{role}_{index}", use_container_width=True):
                    ask_question(history, role, question)
                    st.rerun()

    with right:
        st.subheader("Role Access")
        st.success("Allowed: " + ", ".join(details["access"]))
        if details["blocked"]:
            st.warning("Restricted: " + ", ".join(details["blocked"]))
        else:
            st.info("This role can access all available SOP topics.")

    st.divider()


def render_admin():
    st.title("Admin Dashboard")
    st.caption("Upload SOP documents, refresh the knowledge base, and review answer feedback.")

    try:
        feedback_payload = api_get("/feedback")
    except Exception as exc:
        st.error(f"Backend is not reachable: {exc}")
        feedback_payload = {"summary": {}, "feedback": []}

    summary = feedback_payload.get("summary", {})
    feedback_records = feedback_payload.get("feedback", [])
    pending_count = sum(
        1 for item in feedback_records if item.get("review_status") == "Pending Review"
    )

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Feedback", summary.get("total", 0))
    col2.metric("Good", summary.get("good", 0))
    col3.metric("Bad", summary.get("bad", 0))
    col4.metric("Pending Review", pending_count)

    st.divider()
    st.subheader("Upload SOP Documents")
    files = st.file_uploader(
        "Upload .txt SOP files",
        type=["txt"],
        accept_multiple_files=True,
    )

    if st.button("Refresh Knowledge Base", type="primary", use_container_width=True):
        if not files:
            st.warning("Please choose at least one .txt file.")
        else:
            try:
                for uploaded_file in files:
                    target = DOCS_DIR / uploaded_file.name
                    target.write_bytes(uploaded_file.getbuffer())
                    api_post(
                        "/documents",
                        {
                            "file_name": uploaded_file.name,
                            "version": str(int(time.time())),
                            "uploaded_by": "Admin",
                        },
                    )
                api_post("/refresh")
                st.success("Knowledge base refreshed successfully.")
            except Exception as exc:
                st.error(f"Refresh failed: {exc}")

    st.divider()
    st.subheader("Feedback Records")
    if feedback_records:
        st.dataframe(feedback_records, use_container_width=True, height=300)
        st.download_button(
            "Download Feedback CSV",
            data=feedback_csv(feedback_records),
            file_name="retail_sop_feedback.csv",
            mime="text/csv",
            use_container_width=True,
        )
    else:
        st.info("No feedback submitted yet.")

    st.divider()
    st.subheader("Document Version History")
    try:
        documents = api_get("/documents").get("documents", [])
    except Exception:
        documents = []

    if documents:
        st.dataframe(documents, use_container_width=True, height=220)
    else:
        st.info("No document version records yet.")


def ensure_chat(role):
    if not st.session_state.active_sid or st.session_state.active_sid not in st.session_state.all_chats[role]:
        sid = str(uuid.uuid4())[:8]
        st.session_state.all_chats[role][sid] = []
        st.session_state.active_sid = sid
    return st.session_state.all_chats[role][st.session_state.active_sid]


def render_feedback_controls(message, role, index):
    feedback_key = f"{st.session_state.active_sid}_{index}"

    if message.get("feedback_saved"):
        st.success("Feedback saved.")
        return

    good_col, bad_col = st.columns(2)
    with good_col:
        if st.button("Good Answer", key=f"good_{feedback_key}", use_container_width=True):
            try:
                save_feedback(message, role, "GOOD", 5)
                message["feedback_saved"] = True
                st.rerun()
            except Exception as exc:
                st.error(f"Could not save feedback: {exc}")

    with bad_col:
        if st.button("Needs Improvement", key=f"bad_{feedback_key}", use_container_width=True):
            st.session_state.feedback_form_for = feedback_key

    if st.session_state.feedback_form_for == feedback_key:
        with st.form(f"feedback_form_{feedback_key}"):
            issue = st.selectbox(
                "Issue",
                [
                    "Answer is incomplete",
                    "Citation is incorrect",
                    "Policy is unclear",
                    "Access result seems wrong",
                    "Other",
                ],
            )
            rating = st.slider("Rating", min_value=1, max_value=5, value=2)
            suggestion = st.text_area("Suggested correction")
            submitted = st.form_submit_button("Submit Feedback", use_container_width=True)

            if submitted:
                try:
                    save_feedback(message, role, "BAD", rating, issue, suggestion)
                    message["feedback_saved"] = True
                    st.session_state.feedback_form_for = None
                    st.rerun()
                except Exception as exc:
                    st.error(f"Could not save feedback: {exc}")


def render_chat(role):
    history = ensure_chat(role)

    render_role_dashboard(role, history)

    if not history:
        st.info("Choose a quick question above or type your own SOP question below.")

    for index, message in enumerate(history):
        with st.chat_message("user" if message["role"] == "user" else "assistant"):
            st.write(message["content"])

            citations = message.get("citations", [])
            if citations:
                st.caption("Citations")
                for citation in citations:
                    st.code(
                        f"{citation.get('source', 'Unknown source')} | version {citation.get('version', 'unknown')}",
                        language=None,
                    )

            if message["role"] == "assistant":
                render_feedback_controls(message, role, index)

    query = st.chat_input("Ask SOP related question...")
    if query:
        ask_question(history, role, query)
        st.rerun()


st.set_page_config(page_title="Retail SOP Assistant", page_icon="RA", layout="wide")
init_state()

st.sidebar.title("Control Panel")
role = st.sidebar.selectbox("Switch Role", ["Customer", "Cashier", "Manager", "Admin"])

passwords = {
    "Cashier": "cash123",
    "Manager": "manager123",
    "Admin": "admin123",
}

if role != "Customer":
    password = st.sidebar.text_input("Password", type="password")
    if password != passwords[role]:
        st.sidebar.warning("Enter the correct password to continue.")
        st.stop()

if role != "Admin":
    if st.sidebar.button("+ New Chat", use_container_width=True):
        sid = str(uuid.uuid4())[:8]
        st.session_state.all_chats[role][sid] = []
        st.session_state.active_sid = sid
        st.rerun()

    st.sidebar.subheader("Chat History")
    for sid in reversed(list(st.session_state.all_chats[role].keys())):
        chat = st.session_state.all_chats[role][sid]
        label = chat[0]["content"][:28] if chat else "New Chat"
        if st.sidebar.button(label, key=f"chat_{sid}", use_container_width=True):
            st.session_state.active_sid = sid
            st.rerun()

if role == "Admin":
    render_admin()
else:
    render_chat(role)
