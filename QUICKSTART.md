# Quick Start Guide - AI Health Consult Frontend

## Setup

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Environment Setup
Create or verify your `.env` file contains:
```
GROQ_API_KEY=your_api_key_here
SARVAM_API_KEY=your_sarvam_key_here  # Optional for CLI version
```

### 3. Run the Application
```bash
python app.py
```

The application will start on `http://localhost:5000`

## Using the Frontend

### Text Mode
1. Open the application in your browser
2. Click **"Text Mode"** on the start screen
3. Type your response to each question
4. Click the send button or press Enter
5. Continue until the assessment is complete
6. Wait for the report to generate
7. Click **"Review Report"** to see your personalized medical report

### Voice Mode (New Feature!)
1. Open the application in your browser
2. Click **"Voice Mode"** on the start screen
3. Allow microphone access when prompted
4. Click the large **microphone button** to start recording
5. Speak your answer clearly (e.g., "I have a headache for 2 days")
6. Click the microphone button again to stop recording
7. Your speech is automatically transcribed
8. Review the transcription, then click **"Submit"** to send
9. The AI will respond in both English (written) and Hindi (spoken)
10. Continue the conversation naturally
11. When complete, your medical report will be generated automatically

## Features Explained

### Text Input Area
- **Input Field**: Type your medical information
- **Send Button**: Submit your message (also works with Enter key)
- **Disclaimer**: Reminder that this is AI-generated, not a substitute for professional medical advice

### Voice Input Area
- **Microphone Button** (large circular): Start/stop recording
  - Blue = Ready to record
  - Red + pulsing = Currently recording
- **Status Display**: Shows what the AI heard
- **Submit Button**: Send the transcribed message
- **Clear Button**: Reset and try recording again

### Progress Sidebar (Desktop Only)
- **Stage Indicator**: Shows which phase of consultation you're in
  - "1" = Patient Assessment
  - "2" = Report Generation
  - "✓" = Complete
- **Stage Description**: Explains what's happening
- **Helpful Tips**: Guidance on how to respond

### Report Page
- **Professional Layout**: Formatted medical report
- **Three Sections**:
  1. Patient Information & Symptoms
  2. Clinical Diagnosis Analysis
  3. Recommended Treatment & Advice
- **Dark Mode**: Automatic support for system dark mode preference
- **Print Button**: Top right - ready to print or save as PDF

## Common Questions

**Q: Which mode should I use?**
A: Voice mode is more natural and allows the AI to hear your concerns naturally. Text mode is good if you're in a quiet workspace or prefer typing.

**Q: Will my voice be recorded permanently?**
A: No. Voice is only transcribed by Groq Whisper API. Temporary audio files are deleted after transcription. Only the text is stored in your session.

**Q: Can I switch between text and voice mode?**
A: For the current session, you choose at the start. To switch modes, start a new consultation.

**Q: What language should I speak in voice mode?**
A: You can speak in English. The AI will respond with English text and Hindi audio. Hindi speech input is also supported by the backend.

**Q: How long should the consultation take?**
A: Usually 5-10 minutes depending on your condition and how detailed your answers are.

**Q: Can I review my chat history?**
A: Your chat history is available in the current session. After closing, you'd need database integration to retrieve past consultations.

**Q: What if transcription doesn't work?**
A: 
- Check microphone permissions in your browser
- Ensure you're on HTTPS (for production)
- Try a different browser if issues persist
- Fall back to text mode

**Q: Can the AI diagnose serious conditions?**
A: The AI is designed to provide general guidance. It includes red flag warnings for serious symptoms and always recommends consulting a doctor for confirmation.

## Example Conversations

### Text Mode Example
```
Doctor: How are you feeling today? What brings you to the consultation?
Patient: I have had fever for 3 days and my body aches.
Doctor: I'm sorry to hear that. How high has your fever been? Do you have a thermometer reading?
...
```

### Voice Mode Example
```
Doctor: "How can I help you today? [HINDI] आज मैं आपकी कैसे मदद कर सकता हूँ?"
[User speaks: "I have been having severe headaches and sensitivity to light"]
System: [Transcribes] "I have been having severe headaches and sensitivity to light"
Doctor: "How long have you had these symptoms? [HINDI] आपको ये लक्षण कितने समय से हैं?"
...
```

## Backend API Reference

### POST /api/chat
Submit a text message to the AI Doctor

**Request:**
```json
{
  "message": "I have a headache"
}
```

**Response:**
```json
{
  "response": "How long have you had this headache? [HINDI] आपको यह सिरदर्द कितने समय से है?",
  "ready": false
}
```

### POST /api/transcribe
Submit audio for transcription

**Request:**
- multipart/form-data
- Field: `audio` (wav file)

**Response:**
```json
{
  "transcription": "I have been coughing for a week"
}
```

### POST /api/generate_report
Trigger report generation after assessment is complete

**Response:**
```json
{
  "success": true
}
```

### GET /report
View the generated medical report

## Troubleshooting

### "Session not found"
- Cookies might be disabled
- Browser console may show security warnings
- Solution: Clear cookies, refresh the page

### Microphone permission denied
- Browser needs microphone permission
- Solution: Check browser settings, reload page, and grant permission

### Transcription showing error
- Audio might be too quiet
- Network connection issue
- Solution: Speak louder, check internet, try again

### Report not appearing
- Groq API might be rate-limited
- Session data might be incomplete
- Solution: Wait a moment, check browser console for errors

### Hindi audio not playing
- Browser may not support TTS
- Language pack might be missing
- Solution: Try different browser, check volume

## Tips for Best Results

1. **Be Specific**: Provide detailed descriptions of your symptoms
2. **Answer Completely**: Answer all questions asked by the AI Doctor
3. **Be Honest**: Include all relevant medical history
4. **Speak Clearly** (voice mode): Pronounce words clearly for better transcription
5. **Allow Time**: Give the AI time to process and generate responses
6. **Follow Up**: Read the complete report before consulting a real doctor

## Security & Privacy

- Your session data is stored server-side, not in local storage
- No personal data is sent to external services except Groq API
- Each consultation gets a unique session ID
- Sessions are isolated from other users
- Audio is temporarily processed then deleted

## Performance Tips

- Clear browser cache if the interface loads slowly
- Close unnecessary tabs to improve performance
- Use wired internet for more stable connection
- Allow 5-10 seconds for report generation to complete

## Next Steps

1. Try the text mode first to get familiar with the interface
2. Then try voice mode with a simple concern
3. Read the generated report carefully
4. Share the report with your healthcare provider
5. Follow the recommendations in consultation with a real doctor

---

For more detailed information, see FRONTEND_FEATURES.md
