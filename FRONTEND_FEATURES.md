# AI Health Consult - Complete Frontend Implementation

## Overview
The new frontend (`chat.html`) is a complete web-based implementation that supports all features from the CLI version (`ai_doctor.py`) with an enhanced user experience.

## Key Features

### 1. **Dual Input Modes**
- **Text Mode**: Type your responses for users who prefer written input
- **Voice Mode**: Speak your responses using the microphone with real-time transcription

### 2. **Bilingual Support (English + Hindi)**
- **Written Display**: English text shown in the chat interface
- **Spoken Output**: AI Doctor responds in Hindi using Web Speech API (TTS)
- **Smart Parsing**: Messages are automatically split using the `[HINDI]` marker
- **Cultural Context**: All medical advice includes Indian-specific recommendations

### 3. **Voice Features (when in Voice Mode)**
- **Speech-to-Text**: Groq Whisper integration for accurate transcription
- **Visual Feedback**: Real-time recording status and transcription preview
- **Auto-Silence Detection**: Automatically detects when user stops speaking
- **Text-to-Speech**: Hindi responses are spoken back to the user
- **Recording Indicators**: Clear visual feedback with pulse animations and status messages

### 4. **Three-Stage Medical Pipeline**
1. **Patient Assessment Phase**
   - Interactive questioning to gather symptoms
   - Demographic information collection
   - Medical history extraction
   - One question at a time approach for clarity

2. **Diagnosis Generation Phase**
   - Analysis of collected symptoms
   - Differential diagnoses with reasoning
   - Red flags and warning signs identification
   - Automatic report generation

3. **Treatment Plan Phase**
   - OTC medication recommendations (India-specific)
   - Lifestyle and dietary advice
   - Home remedies using Indian ingredients
   - Follow-up guidance

### 5. **Real-Time Report Generation**
- Automatic conversion to professional medical report
- Markdown formatting with proper structure
- Three sections: Patient Info, Diagnosis, Treatment
- Print-friendly HTML layout
- Dark mode support

### 6. **Session Management**
- Persistent session tracking via cookies
- Server-side chat history storage
- Automatic session initialization
- Clean session isolation between users

## Frontend Architecture

### Components

**Header**
- Session status display
- Voice/Text mode toggle
- Report review button (appears when ready)

**Sidebar (Desktop)**
- Consultation progress tracking
- Stage indicator (1: Assessment, 2: Report Generation, ✓: Complete)
- Stage descriptions
- Helpful tips about the consultation

**Main Chat Area**
- Scrollable message container
- User messages (right-aligned, blue background)
- AI Doctor messages (left-aligned, neutral background)
- Bilingual display with English (main) and Hindi (italic, below)
- Typing indicators during AI response

**Input Areas**

*Text Mode:*
- Text input field with character support
- Send button with responsive styling
- Disclaimer message

*Voice Mode:*
- Large microphone button with pulse animation
- Recording status display
- Transcription preview showing what was heard
- Submit button (enabled after successful transcription)
- Clear button to reset recording
- Status messages (Ready, Recording, Processing, Ready to submit)

### Technical Implementation

**Frontend Technology Stack:**
- Tailwind CSS for responsive design
- Material Symbols for icons
- Vanilla JavaScript (no frameworks)
- Web Speech API for TTS
- MediaRecorder API for audio capture

**Key JavaScript Functions:**
- `startConsultation(mode)` - Initialize text or voice mode
- `appendMessage(role, text)` - Add messages to chat
- `initializeVoiceRecording()` - Setup microphone access
- `toggleRecording()` - Start/stop recording
- `sendAudioToServer(audioBlob)` - Send audio for transcription
- `handleReady()` - Trigger report generation

## Backend Enhancements

### New Endpoints

**POST /api/transcribe**
- Accepts: WAV audio file via multipart form data
- Uses: Groq Whisper API for speech-to-text
- Returns: Transcribed text as JSON
- Session-based security

**POST /api/chat** (existing, optimized)
- Handles both text and voice inputs
- Maintains chat history
- Detects readiness for diagnosis
- Returns clean responses without markers

**POST /api/generate_report** (existing, enhanced)
- Runs three-stage pipeline
- Summarizes patient info
- Generates differential diagnoses
- Creates treatment plan
- Stores as HTML in session

### System Prompts

All prompts are designed to:
- Be empathetic and culturally aware
- Ask one question at a time
- Maintain clarity (English written, Hindi spoken)
- Use India-specific medical references
- Avoid over-diagnosis or prescription
- Flag severe symptoms requiring ER

## User Experience Flow

1. **Start Screen**
   - Choose between Text or Voice mode
   - Two clear CTA buttons

2. **Initial Greeting**
   - AI Doctor welcomes user
   - First question is asked
   - Status shows "Patient Assessment Phase"

3. **Interactive Chat**
   - User responds (text or voice)
   - Typing indicator appears
   - AI responds with bilingual message
   - Conversation continues naturally

4. **Readiness Detection**
   - When AI has enough info
   - `[READY_FOR_DIAGNOSIS]` marker is removed from display
   - Stage progresses to "Report Generation"
   - Loading indicator shows report is being generated

5. **Report Review**
   - "Review Report" button appears
   - Comprehensive medical report is ready
   - Professional HTML formatting
   - Print-friendly layout

## Styling & Accessibility

**Dark Mode Support**
- Automatic detection via `dark:` Tailwind classes
- All components have proper contrast
- Readable in both light and dark modes

**Responsive Design**
- Mobile-first approach
- Sidebar hidden on small screens
- Touch-friendly button sizes
- Proper spacing on all device sizes

**Animations**
- Smooth message fade-in (300ms)
- Pulse ring on microphone button
- Recording blink animation
- Loading dots animation
- Transitions on hover states

## API Integration

### Groq API Calls

1. **Chat Completion** (Llama 3.3-70B)
   - Main conversational model
   - Used for interactive questioning
   - Bilingual response generation

2. **Whisper Transcription** (Speech-to-Text)
   - Converts user's voice to text
   - Supports multiple languages
   - High accuracy for medical terminology

3. **Medical Processing Pipeline**
   - Summarization (patient info extraction)
   - Diagnosis analysis
   - Treatment planning

## Error Handling

**Frontend Error Cases:**
- No session found → Display error message
- Microphone access denied → Alert user
- Transcription failed → Show retry option
- Network errors → Graceful fallback

**Backend Error Cases:**
- Invalid session → Return 400 error
- API failures → Log and return error JSON
- Missing audio file → Return 400 with message

## Performance Considerations

- Session data stored in memory (suitable for MVP)
- Lazy loading of chat messages
- Efficient DOM updates
- Minimal re-renders
- Web Worker-compatible (for future enhancement)

## Security Features

- Session ID via secure cookies
- Server-side session validation
- Input sanitization
- HTTPS-ready architecture
- No sensitive data in frontend code

## Future Enhancement Possibilities

1. **Database Integration**
   - Persistent session storage
   - Historical consultation retrieval
   - Analytics and insights

2. **Advanced Voice Features**
   - Background noise suppression
   - Multi-language support
   - Accent recognition

3. **Medical Integrations**
   - Drug interaction checking
   - Lab result integration
   - Prescription generation

4. **User Features**
   - Account creation
   - Multiple consultations
   - Report export (PDF)
   - Family member profiles

## Testing the Frontend

### Test Scenario 1: Text Mode
1. Click "Text Mode" button
2. Type "I have a headache for 2 days"
3. Continue answering questions
4. Watch report generation
5. Click "Review Report" to see formatted output

### Test Scenario 2: Voice Mode
1. Click "Voice Mode" button
2. Grant microphone access
3. Click microphone button
4. Speak "I have been coughing for a week"
5. Click Submit
6. Repeat for follow-up questions

### Test Scenario 3: Mode Switching
1. Start in Text mode
2. After a few responses, mode can be switched
3. Alternatively, start fresh for Voice mode

## Troubleshooting

**Issue: Microphone not working**
- Solution: Check browser permissions, ensure HTTPS (if not localhost), try different browser

**Issue: Transcription showing as "Recording..."**
- Solution: Wait a few seconds, ensure audio file is being sent correctly, check network

**Issue: Report not generating**
- Solution: Ensure Groq API key is set, check console for errors, verify chat history is complete

**Issue: Hindi text not speaking**
- Solution: Install language pack for Hindi, check volume, verify browser supports Web Speech API

## File Structure

```
/templates/
├── chat.html              # Main interactive chat interface
├── report.html            # Report viewing/printing interface
└── mobile_flow.html       # (Optional) Mobile-specific flow

/static/
└── (CSS/JS loaded from CDN - Tailwind, Material Icons)

app.py                     # Flask backend with API endpoints
requirements.txt           # Python dependencies
```

## Dependencies

**Backend:**
- Flask (web framework)
- Groq API (AI model and transcription)
- mistune (markdown rendering)
- python-dotenv (environment variables)

**Frontend:**
- Tailwind CSS (styling)
- Material Symbols (icons)
- Web Speech API (built-in)
- MediaRecorder API (built-in)

## Deployment Notes

- Ensure GROQ_API_KEY is set in environment
- Use HTTPS for production (required for microphone access)
- Set appropriate CORS headers if served separately
- Consider session timeout for security
- Enable database integration for production persistence
