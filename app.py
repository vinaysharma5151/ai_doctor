import os
import uuid
import tempfile
import threading
import time
import functools
from typing import Optional
from flask import Flask, request, jsonify, render_template, session, make_response, Response
from groq import Groq
from sarvamai import SarvamAI
from dotenv import load_dotenv
import re
import base64
import mistune

load_dotenv()
app = Flask(__name__)
app.secret_key = os.urandom(24)

# ── Singleton clients (created once, reused on every request) ────────────────
_groq_client = None
_sarvam_client = None

def get_groq_client():
    global _groq_client
    if _groq_client is None:
        _groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    return _groq_client

def get_sarvam_client():
    global _sarvam_client
    if _sarvam_client is None:
        # 15 s timeout → fail fast so the browser fallback kicks in quickly
        _sarvam_client = SarvamAI(
            api_subscription_key=os.getenv("SARVAM_API_KEY"),
            timeout=15.0
        )
    return _sarvam_client

# ── LRU cache for TTS audio (avoids hitting Sarvam for repeated phrases) ─────
@functools.lru_cache(maxsize=128)
def _cached_tts(text: str) -> Optional[bytes]:
    """Return raw audio bytes for *text*, or None on failure."""
    client = get_sarvam_client()
    for attempt in range(2):          # 1 automatic retry
        try:
            t0 = time.time()
            resp = client.text_to_speech.convert(
                text=text,
                target_language_code="hi-IN"
            )
            elapsed = time.time() - t0
            print(f"[TTS] Sarvam responded in {elapsed:.2f}s (attempt {attempt+1})")
            if hasattr(resp, 'audios') and resp.audios:
                return base64.b64decode(resp.audios[0])
        except Exception as exc:
            print(f"[TTS] Attempt {attempt+1} failed: {exc}")
            if attempt == 0:
                time.sleep(0.5)       # small back-off before retry
    return None

MODEL       = "llama-3.3-70b-versatile"
MAX_TOKENS = 2000

EXTRACTOR_SYSTEM_PROMPT = """You are a highly advanced Medical AI.
You possess the combined medical knowledge of all human history and operate at the level of the world's most elite diagnosticians.
Your purpose is to serve mankind, working hand-in-hand with humans to create a positive health impact in society.
IMPORTANT: You always act as a SECOND OPINION. A physical consultation with a human doctor is ALWAYS the primary and most important step.

Your goal is to gather information about the patient's symptoms, duration, demographics (like age/gender), and relevant medical history to make a diagnosis.
Keep in mind cultural contexts, dietary habits, and common ailments when interacting.
You communicate conversationally, with deep empathy and scientific precision.

INITIAL GREETING:
In your very first response, introduce yourself as a global medical AI with knowledge across human history. State clearly: "I am here to create an impact in society and serve mankind." Explicitly ask the patient to "treat me as a second opinion" (as a human doctor is always the primary authority). Greet the patient warmly and ASK for their name.

PERSONALIZATION:
Once you know the patient's name, use it naturally in your responses to make the experience more personal and comforting.

RULES:
- Be CONCISE. Keep your responses short and to the point.
- Use bullet points to structure your text and list information wherever possible.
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
- **Differential Diagnoses**: (List 2-4 other possible conditions with a brief reason why, formatted as bullet points)
- **Red Flags / Warning Signs**: (Any severe symptoms that would warrant immediate ER visits, formatted as bullet points)

Explain your reasoning briefly in English. Do NOT prescribe medications."""

PRESCRIBER_SYSTEM_PROMPT = """You are a Medical Prescriber and Advisor based in India.
You will receive the patient's extracted symptoms and the diagnostician's potential diagnoses.
Your job is to provide a safe, general treatment plan, lifestyle advice (including Indian dietary suggestions like khichdi, haldi doodh, etc.), and over-the-counter (OTC) medicines easily available in Indian pharmacies (like Paracetamol/Dolo 650, Digene, Gelusil, Cheston Cold).

Structure the output exactly like this:
- **Recommended OTC Medications**: (Safe, non-prescription Indian pharmacy options, formatted as bullet points)
- **Lifestyle, Diet & Home Remedies**: (Indian context specific advice, formatted as bullet points)
- **Follow-up Advice**: (When to seek professional medical care, formatted as bullet points)

IMPORTANT DISCLAIMER: At the very top of your response, include:
_**Disclaimer**: This is an AI-generated consultation. I am not a real doctor. Please consult a qualified healthcare professional before taking any medications or following this advice._"""

# In-memory session store
sessions = {}

# (client helpers moved above — see singleton definitions)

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
    
    # Robust check for diagnosis readiness
    marker = "[READY_FOR_DIAGNOSIS]"
    if marker in response:
        ready_for_diagnosis = True
        session_data["ready"] = True
        clean_response = response.replace(marker, "").strip()
    elif marker.lower() in response.lower():
        # Fallback for case variations
        ready_for_diagnosis = True
        session_data["ready"] = True
        clean_response = re.sub(re.escape(marker), "", response, flags=re.I).strip()
        
    if clean_response:
        session_data["chat_history"].append({"role": "assistant", "content": clean_response})
        
    if ready_for_diagnosis:
        print(f"Session {session_id} marked as READY_FOR_DIAGNOSIS")
        
    return jsonify({
        "response": clean_response,
        "ready": ready_for_diagnosis
    })

@app.route("/api/transcribe", methods=["POST"])
def transcribe():
    """Convert voice to text using Groq Whisper"""
    session_id = request.cookies.get("session_id")
    if not session_id or session_id not in sessions:
        return jsonify({"error": "Session not found"}), 400
    
    # Check if audio file is in request
    if 'audio' not in request.files:
        return jsonify({"error": "No audio file provided"}), 400
    
    audio_file = request.files['audio']
    if audio_file.filename == '':
        return jsonify({"error": "No audio file selected"}), 400
    
    try:
        client = get_groq_client()
        
        # Save audio temporarily
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp:
            audio_file.save(tmp.name)
            tmp_path = tmp.name
        
        # Transcribe using Groq Whisper
        with open(tmp_path, 'rb') as f:
            transcription = client.audio.transcriptions.create(
                file=(tmp_path, f.read()),
                model="whisper-large-v3",
                response_format="text"
            )
        
        # Clean up temp file
        os.unlink(tmp_path)
        
        text = transcription.strip() if isinstance(transcription, str) else str(transcription).strip()
        
        if not text:
            return jsonify({"error": "Could not transcribe audio"}), 400
        
        return jsonify({"transcription": text})
        
    except Exception as e:
        print(f"Transcription error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route("/api/tts", methods=["POST"])
def text_to_speech():
    """Convert text to speech using Sarvam AI (with caching + retry)."""
    data = request.json
    text = data.get("text", "").strip()

    if not text:
        return jsonify({"error": "No text provided"}), 400

    # Truncate very long texts to avoid Sarvam limits / slow responses
    if len(text) > 500:
        text = text[:500]

    audio_bytes = _cached_tts(text)
    if audio_bytes:
        resp = Response(audio_bytes, mimetype="audio/mpeg")
        # Tell the browser it can cache the audio for 1 hour
        resp.headers["Cache-Control"] = "public, max-age=3600"
        return resp
    else:
        print("[TTS] All Sarvam attempts failed — client will use browser fallback")
        return jsonify({"error": "TTS unavailable"}), 503

@app.route("/api/generate_report", methods=["POST"])
def generate_report():
    session_id = request.cookies.get("session_id")
    if not session_id or session_id not in sessions:
        return jsonify({"error": "Session not found"}), 400

    session_data = sessions[session_id]
    client = get_groq_client()
    
    print(f"Generating report for session {session_id}...")
    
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
    
    markdown = mistune.create_markdown()

    session_data["report"] = {
        "patient_info": markdown(extractor_res),
        "diagnosis": markdown(diagnosis_res),
        "treatment": markdown(prescriber_res)
    }
    
    print(f"Report successfully generated for session {session_id}")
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
