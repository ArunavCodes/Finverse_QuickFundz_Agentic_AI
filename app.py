import streamlit as st
from datetime import datetime
from groq import Groq
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
import io
import base64
import re

# ------------------ CONFIG ------------------
st.set_page_config(
    page_title="QuickFundz – AI Loan Assistant",
    page_icon="💰",
    layout="wide"
)

# ------------------ DATA ------------------
CUSTOMERS = {
    "9876543210": {
        "name": "Priya Sharma",
        "credit_score": 785,
        "pre_approved_limit": 300000,
        "monthly_salary": 75000,
        "pan": "ABCDE1234F"
    },
    "9123456789": {
        "name": "Rahul Verma",
        "credit_score": 720,
        "pre_approved_limit": 200000,
        "monthly_salary": 60000,
        "pan": "FGHIJ5678K"
    }
}

# ------------------ INIT ------------------
if "step" not in st.session_state:
    st.session_state.step = "sales"
    st.session_state.data = {}
    st.session_state.chat = []

client = Groq(api_key=st.secrets["GROQ_API_KEY"])

# ------------------ UI HEADER ------------------
st.markdown(
    "<h1 style='text-align:center'>💰 QuickFundz</h1>"
    "<p style='text-align:center'>Agentic AI Loan Sales Assistant<br>"
    "<b>Team Finverse | EY Techathon 6.0</b></p>",
    unsafe_allow_html=True
)

# ------------------ CHAT DISPLAY ------------------
for msg in st.session_state.chat:
    role, text = msg
    st.chat_message(role).write(text)

# ------------------ USER INPUT ------------------
user_input = st.chat_input("Type here...")

# ------------------ SALES AGENT ------------------
if user_input and st.session_state.step == "sales":
    st.session_state.chat.append(("user", user_input))

    numbers = re.findall(r"\d+", user_input)
    if "loan" in user_input.lower() and numbers:
        st.session_state.data["amount"] = int(numbers[0])
    if "month" in user_input.lower() and numbers:
        st.session_state.data["tenure"] = int(numbers[0])
    phone = re.search(r"\d{10}", user_input)
    if phone:
        st.session_state.data["phone"] = phone.group()

    prompt = f"""
You are a friendly loan sales agent.
Collected info: {st.session_state.data}
Ask politely for missing info (amount, tenure, phone).
Keep response under 40 words.
"""

    reply = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}]
    ).choices[0].message.content

    st.session_state.chat.append(("assistant", reply))

    if all(k in st.session_state.data for k in ["amount", "tenure", "phone"]):
        st.session_state.step = "verify"

    st.rerun()

# ------------------ VERIFICATION ------------------
if st.session_state.step == "verify":
    phone = st.session_state.data["phone"]
    if phone in CUSTOMERS:
        st.session_state.data.update(CUSTOMERS[phone])
        st.session_state.chat.append(
            ("assistant", f"✅ Verified {CUSTOMERS[phone]['name']}. Checking eligibility...")
        )
        st.session_state.step = "underwrite"
    else:
        st.session_state.chat.append(("assistant", "❌ Verification failed"))
        st.session_state.step = "end"
    st.rerun()

# ------------------ UNDERWRITING ------------------
if st.session_state.step == "underwrite":
    d = st.session_state.data
    amount = d["amount"]
    score = d["credit_score"]
    limit = d["pre_approved_limit"]

    if score < 700 or amount > 2 * limit:
        st.session_state.chat.append(("assistant", "❌ Loan rejected based on policy"))
        st.session_state.step = "end"
    else:
        st.session_state.chat.append(("assistant", "🎉 Loan approved! Generating sanction letter..."))
        st.session_state.step = "sanction"
    st.rerun()

# ------------------ SANCTION LETTER ------------------
if st.session_state.step == "sanction":
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    c.drawString(1*inch, 10*inch, "LOAN SANCTION LETTER")
    c.drawString(1*inch, 9*inch, f"Name: {st.session_state.data['name']}")
    c.drawString(1*inch, 8.5*inch, f"Amount: ₹{st.session_state.data['amount']}")
    c.drawString(1*inch, 8*inch, f"Date: {datetime.now().date()}")
    c.save()

    pdf = buffer.getvalue()
    st.download_button(
        "📄 Download Sanction Letter",
        pdf,
        file_name="QuickFundz_Sanction.pdf"
    )

    st.session_state.step = "end"

# ------------------ END ------------------
if st.session_state.step == "end":
    st.info("✅ Demo completed successfully")
