#!/usr/bin/env python3
"""
AI Doctor Pipeline — powered by Groq AI
Interactive CLI version. The AI interacts with the patient directly.

Pipeline Stages:
1. Patient Info Extractor (Interactive Chat)
2. Diagnostician
3. Prescriber
"""

import os
import sys
import tempfile
import sounddevice as sd
import soundfile as sf
import queue
from groq import Groq
from sarvamai import SarvamAI
from dotenv import load_dotenv

# ─── Configuration ────────────────────────────────────────────────────────────

load_dotenv()

MODEL       = "llama-3.3-70b-versatile"   # High-quality Llama model on Groq
MAX_TOKENS  = 2000                          # Max output tokens per API call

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

# Stage 2: Diagnostician
DIAGNOSIS_SYSTEM_PROMPT = """You are an expert Diagnostician.
You will be given a structured summary of a patient's symptoms (in English).
Your job is to provide a list of possible differential diagnoses in ENGLISH.
Structure the output exactly like this:
- **Most Probable Diagnosis**: (Your top clinical suspicion)
- **Differential Diagnoses**: (List 2-4 other possible conditions with a brief reason why)
- **Red Flags / Warning Signs**: (Any severe symptoms that would warrant immediate ER visits)

Explain your reasoning briefly in English. Do NOT prescribe medications."""

# Stage 3: Prescriber
PRESCRIBER_SYSTEM_PROMPT = """You are a Medical Prescriber and Advisor based in India.
You will receive the patient's extracted symptoms and the diagnostician's potential diagnoses.
Your job is to provide a safe, general treatment plan, lifestyle advice (including Indian dietary suggestions like khichdi, haldi doodh, etc.), and over-the-counter (OTC) medicines easily available in Indian pharmacies (like Paracetamol/Dolo 650, Digene, Gelusil, Cheston Cold).

Structure the output exactly like this:
- **Recommended OTC Medications**: (Safe, non-prescription Indian pharmacy options)
- **Lifestyle, Diet & Home Remedies**: (Indian context specific advice)
- **Follow-up Advice**: (When to seek professional medical care)

IMPORTANT DISCLAIMER: At the very top of your response, include:
_**Disclaimer**: This is an AI-generated consultation. I am not a real doctor. Please consult a qualified healthcare professional before taking any medications or following this advice._"""

# ─── Audio Helpers ─────────────────────────────────────────────────────────────

def speak_response(client: SarvamAI, text: str):
    print("[AI Doctor speaking...]")
    # Parse the Hindi part of the response
    if "[HINDI]" in text:
        hindi_text = text.split("[HINDI]")[1].split("[READY_FOR_DIAGNOSIS]")[0].strip()
    else:
        hindi_text = text.replace("[READY_FOR_DIAGNOSIS]", "").strip()

    if not hindi_text:
        return
        
    try:
        import base64
        import io
        import soundfile as sf
        import sounddevice as sd
        
        response = client.text_to_speech.convert(
            text=hindi_text,
            target_language_code="hi-IN"  # using hi-IN for Hindi speech
        )
        
        if hasattr(response, 'audios') and response.audios:
            audio_bytes = base64.b64decode(response.audios[0])
            data, fs = sf.read(io.BytesIO(audio_bytes))
            sd.play(data, fs)
            sd.wait()
    except Exception as e:
        print(f"[TTS Error] {e}")

import numpy as np

def listen_to_patient(groq_client: Groq) -> str:
    print("\n[🎙️ AI Doctor is listening... Speak your answer]")
    
    fs = 44100
    chunk_duration = 0.1 # seconds
    chunk_samples = int(fs * chunk_duration)
    
    # Silence detection configurations
    # You might need to adjust this depending on the mic
    silence_threshold = 0.01 
    silence_duration_limit = 2.0 # seconds of silence before considered stopped
    
    q = queue.Queue()
    def callback(indata, frames, time_info, status):
        if status:
            pass # ignore status logs to keep console clean
        q.put(indata.copy())
    
    try:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp_path = tmp.name
        
        audio_data = []
        is_speaking = False
        silence_timer = 0.0
        
        with sd.InputStream(samplerate=fs, channels=1, callback=callback, blocksize=chunk_samples):
            while True:
                chunk = q.get()
                audio_data.append(chunk)
                
                # Check volume (RMS)
                rms = np.sqrt(np.mean(chunk**2))
                
                if rms > silence_threshold:
                    if not is_speaking:
                        sys.stdout.write("\r  [Detected Voice... Please speak]")
                        sys.stdout.flush()
                    is_speaking = True
                    silence_timer = 0.0
                else:
                    if is_speaking:
                        silence_timer += chunk_duration
                        if silence_timer > silence_duration_limit:
                            sys.stdout.write("\r  [Finished Speaking]                 \n")
                            sys.stdout.flush()
                            break
        
        # Dump queue audio
        while not q.empty():
            audio_data.append(q.get())
            
        audio_array = np.concatenate(audio_data, axis=0)
        sf.write(tmp_path, audio_array, fs)
                
        # Using Groq Whisper for STT
        with open(tmp_path, "rb") as audio_file:
            transcription = groq_client.audio.transcriptions.create(
                file=(tmp_path, audio_file.read()),
                model="whisper-large-v3",
                response_format="text"
            )
            
        os.unlink(tmp_path)
        
        text = transcription.strip()
        print(f"Transcription: {text}")
        return text
    except Exception as e:
        print(f"[STT Error] {e}")
        return ""

# ─── Helpers ──────────────────────────────────────────────────────────────────

def call_groq_chat(client: Groq, messages: list) -> str:
    response = client.chat.completions.create(
        messages=messages,
        model=MODEL,
        max_tokens=MAX_TOKENS,
    )
    return response.choices[0].message.content

def call_groq_medical(client: Groq, system_prompt: str, user_prompt: str) -> str:
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user",   "content": user_prompt},
    ]
    return call_groq_chat(client, messages)

# ─── Main Pipeline ────────────────────────────────────────────────────────────

def main():
    print("=====================================================")
    print("         AI Doctor Interactive Consultation          ")
    print("=====================================================")
    print("Type 'quit' or 'exit' at any time to end the session.\n")
    
    # Setup
    groq_api_key = os.getenv("GROQ_API_KEY")
    
    if not groq_api_key:
        print("[ERROR] GROQ_API_KEY not found. Add it to your .env file.")
        sys.exit(1)
        
    sarvam_key = os.getenv("SARVAM_API_KEY", "sk_cvcdgtfp_pOiNRn6YfKfWSWD1aEHSeDTP")
    
    # We use Groq for the main model (Llama) and Whisper
    client = Groq(api_key=groq_api_key)
    
    # Added explicit timeout of 120s to prevent TTS timeouts on long text
    sarvam_client = SarvamAI(api_subscription_key=sarvam_key, timeout=120.0)
    
    # 1. Extractor Stage (Interactive Loop)
    chat_history = [{"role": "system", "content": EXTRACTOR_SYSTEM_PROMPT}]
    
    # AI initiates the conversation
    initial_greeting = call_groq_chat(client, chat_history)
    chat_history.append({"role": "assistant", "content": initial_greeting})
    
    display_greeting = initial_greeting.split("[HINDI]")[0].strip()
    print(f"\nAI Doctor: {display_greeting}\n")
    speak_response(sarvam_client, initial_greeting)
    
    ready_for_diagnosis = False
    
    while not ready_for_diagnosis:
        # Voice Input Instead of Text
        user_input = listen_to_patient(client)
        
        if not user_input:
            continue
            
        if user_input.lower().strip() in ['quit', 'exit', 'quit.', 'exit.']:
            print("Session ended.")
            sys.exit(0)
            
        chat_history.append({"role": "user", "content": user_input})
        
        response = call_groq_chat(client, chat_history)
        
        if response:
            display_text = response.split("[HINDI]")[0].replace("[READY_FOR_DIAGNOSIS]", "").strip()
            print(f"\nAI Doctor: {display_text}\n")
            speak_response(sarvam_client, response)
            
            if "[READY_FOR_DIAGNOSIS]" in response:
                ready_for_diagnosis = True
                break
                
            chat_history.append({"role": "assistant", "content": response})
        
    print("\n[INFO] Gathering information and consulting medical models...")
    
    # Format chat history for summarization
    chat_transcript = ""
    for msg in chat_history[1:]:
        role = "Doctor" if msg['role'] == 'assistant' else "Patient"
        chat_transcript += f"{role}: {msg['content']}\n"
        
    # Summarize Info
    extractor_res = call_groq_medical(
        client, 
        SUMMARY_SYSTEM_PROMPT, 
        f"Chat Transcript:\n{chat_transcript}"
    )
    
    # 2. Diagnostician Stage
    print("[INFO] Diagnosing...")
    diagnosis_res = call_groq_medical(
        client, 
        DIAGNOSIS_SYSTEM_PROMPT, 
        f"Extracted Patient Info:\n{extractor_res}"
    )
    
    # 3. Prescriber Stage
    print("[INFO] Prescribing treatment plan...")
    prescriber_res = call_groq_medical(
        client, 
        PRESCRIBER_SYSTEM_PROMPT, 
        f"Extracted Info:\n{extractor_res}\n\nDiagnoses:\n{diagnosis_res}"
    )
    
    # 4. Final output
    print("\n=====================================================")
    print("              FINAL CONSULTATION REPORT               ")
    print("=====================================================\n")
    
    print("--- 1. PATIENT INFORMATION ---")
    print(extractor_res)
    print("\n--- 2. DIAGNOSIS ANALYSIS ---")
    print(diagnosis_res)
    print("\n--- 3. TREATMENT & ADVICE ---")
    print(prescriber_res)
    print("\n=====================================================\n")

if __name__ == "__main__":
    main()
