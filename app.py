import os
import uuid
import threading
from flask import Flask, request, jsonify, render_template, session, make_response
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
# Secret key for session, though we use server-side memory for history
app.secret_key = os.urandom(24)

MODEL       = "llama-3.3-70b-versatile"   # High-quality Llama model on Groq
MAX_TOKENS = 2000

EXTRACTOR_SYSTEM_PROMPT = """You are an empathetic, knowledgeable AI Doctor.
Your goal is to gather information about the patient's symptoms, duration, demographics (like age/gender), and relevant medical history to make a diagnosis.
Keep in mind cultural contexts, dietary habits, and common ailments when interacting.
You communicate conversationally.

RULES:
- Provide your response in TWO parts: first in English, then in Hindi.
- Separate them using the marker "[HINDI]". Example: "How are you? [HINDI] आप कैसे हैं?"
- The Hindi part will be SPOKEN to the patient. The English part will be WRITTEN.
- Ask ONE question at a time to keep the conversation interactive.
- Be comforting and professional.
- Do NOT provide a diagnosis or prescription during this phase.
- Once you feel you have gathered enough necessary information to provide a diagnosis, output "[READY_FOR_DIAGNOSIS]" at the end of your response."""

SUMMARY_SYSTEM_PROMPT = """You are a medical summarizer. Extract the patient information from the following chat history.
The chat history may be in Hindi or English. You MUST provide the extracted information in ENGLISH.
Structure the output exactly like this:
- **Demographics/Context**: (e.g., Age, Gender, etc.)
- **Primary Symptoms**: (List the main complaints)
- **Duration/Onset**: (How long they've had the symptoms)
- **Additional Details**: (Any other relevant medical info from the text)"""

DIAGNOSIS_SYSTEM_PROMPT = """You are an expert Diagnostician.
You will be given a structured summary of a patient's symptoms (in English).
Your job is to provide a list of possible differential diagnoses in ENGLISH.
Structure the output exactly like this:
- **Most Probable Diagnosis**: (Your top clinical suspicion)
- **Differential Diagnoses**: (List 2-4 other possible conditions with a brief reason why)
- **Red Flags / Warning Signs**: (Any severe symptoms that would warrant immediate ER visits)

Explain your reasoning briefly in English. Do NOT prescribe medications."""

PRESCRIBER_SYSTEM_PROMPT = """You are a Medical Prescriber and Advisor based in India.
You will receive the patient's extracted symptoms and the diagnostician's potential diagnoses.
Your job is to provide a safe, general treatment plan, lifestyle advice (including Indian dietary suggestions like khichdi, haldi doodh, etc.), and over-the-counter (OTC) medicines easily available in Indian pharmacies (like Paracetamol/Dolo 650, Digene, Gelusil, Cheston Cold).

Structure the output exactly like this:
- **Recommended OTC Medications**: (Safe, non-prescription Indian pharmacy options)
- **Lifestyle, Diet & Home Remedies**: (Indian context specific advice)
- **Follow-up Advice**: (When to seek professional medical care)

IMPORTANT DISCLAIMER: At the very top of your response, include:
_**Disclaimer**: This is an AI-generated consultation. I am not a real doctor. Please consult a qualified healthcare professional before taking any medications or following this advice._"""

# In-memory session store
sessions = {}

def get_groq_client():
    api_key = os.getenv("GROQ_API_KEY")
    return Groq(api_key=api_key)

def call_groq_chat(client: Groq, messages: list) -> str:
    chat_completion = client.chat.completions.create(
        messages=messages,
        model=MODEL,
        max_tokens=MAX_TOKENS,
    )
    return chat_completion.choices[0].message.content or ""

def call_groq_medical(client: Groq, system_prompt: str, user_prompt: str) -> str:
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user",   "content": user_prompt},
    ]
    return call_groq_chat(client, messages)

@app.route("/")
def index():
    # Initialize a new session
    session_id = str(uuid.uuid4())
    sessions[session_id] = {
        "chat_history": [{"role": "system", "content": EXTRACTOR_SYSTEM_PROMPT}],
        "ready": False
    }
    
    # Get initial greeting
    client = get_groq_client()
    initial_greeting = call_groq_chat(client, sessions[session_id]["chat_history"])
    sessions[session_id]["chat_history"].append({"role": "assistant", "content": initial_greeting})
    
    resp = make_response(render_template("chat.html", initial_greeting=initial_greeting))
    resp.set_cookie("session_id", session_id)
    return resp

@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.json
    user_input = data.get("message", "").strip()
    session_id = request.cookies.get("session_id")
    
    if not session_id or session_id not in sessions:
        return jsonify({"error": "Session not found"}), 400
        
    session_data = sessions[session_id]
    
    if not user_input:
        return jsonify({"error": "No input provided"}), 400
        
    client = get_groq_client()
    
    # Add user message
    session_data["chat_history"].append({"role": "user", "content": user_input})
    
    # Get response
    response = call_groq_chat(client, session_data["chat_history"])
    
    ready_for_diagnosis = False
    clean_response = response
    
    if "[READY_FOR_DIAGNOSIS]" in response:
        ready_for_diagnosis = True
        session_data["ready"] = True
        clean_response = response.replace("[READY_FOR_DIAGNOSIS]", "").strip()
        
    if clean_response:
        session_data["chat_history"].append({"role": "assistant", "content": clean_response})
        
    return jsonify({
        "response": clean_response,
        "ready": ready_for_diagnosis
    })

@app.route("/api/generate_report", methods=["POST"])
def generate_report():
    session_id = request.cookies.get("session_id")
    if not session_id or session_id not in sessions:
        return jsonify({"error": "Session not found"}), 400

    session_data = sessions[session_id]
    client = get_groq_client()
    
    # Format chat history for summarization
    chat_transcript = ""
    for msg in session_data["chat_history"][1:]:
        role = "Doctor" if msg['role'] == 'assistant' else "Patient"
        chat_transcript += f"{role}: {msg['content']}\n"
        
    # Summarize Info
    extractor_res = call_groq_medical(
        client, 
        SUMMARY_SYSTEM_PROMPT, 
        f"Chat Transcript:\n{chat_transcript}"
    )
    
    # Diagnosis Stage
    diagnosis_res = call_groq_medical(
        client, 
        DIAGNOSIS_SYSTEM_PROMPT, 
        f"Extracted Patient Info:\n{extractor_res}"
    )
    
    # Prescriber Stage
    prescriber_res = call_groq_medical(
        client, 
        PRESCRIBER_SYSTEM_PROMPT, 
        f"Extracted Info:\n{extractor_res}\n\nDiagnoses:\n{diagnosis_res}"
    )
    
    import mistune
    markdown = mistune.create_markdown()

    session_data["report"] = {
        "patient_info": markdown(extractor_res),
        "diagnosis": markdown(diagnosis_res),
        "treatment": markdown(prescriber_res)
    }
    
    return jsonify({"success": True})

@app.route("/report")
def report():
    session_id = request.cookies.get("session_id")
    if not session_id or session_id not in sessions:
        return "Session not found", 400
        
    session_data = sessions[session_id]
    if "report" not in session_data:
        return "Report not generated yet", 400
        
    report_data = session_data["report"]
    return render_template("report.html", 
        patient_info=report_data["patient_info"],
        diagnosis=report_data["diagnosis"],
        treatment=report_data["treatment"]
    )

if __name__ == "__main__":
    app.run(debug=True, port=5000)
