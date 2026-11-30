# StudyB — Voice-First Hands-Free Revision Coach

Built for the **Scaler × Wispr Flow Hackathon**, **StudyB** is an offline-first and online-capable voice revision coach. Students explain what they studied out loud, review and correct transcripts before saving, and get quizzed back aloud strictly from their own grounded material.

## Core Features

- **Offline + Online Dual-Mode**: Works 100% offline using `localStorage`, browser Web Speech API (`SpeechRecognition` & `SpeechSynthesis`), client-side document chunking, and a deterministic source-verification engine—with optional Online Gemini Grounded mode.
- **Voice Capture & Mandatory Transcript Review**: Opt-in `"Hey StudyB"` wake-word trigger (default OFF with a live microphone status banner) + one-tap voice capture with a mandatory transcript review and correction step before saving.
- **Strict Grounding & Self-Check Verification**: Every quiz question, flashcard, and concept-map edge traces directly to a saved voice note or document page/slide, backed by a verified **Self-Check Pass** and *"Where did this come from?"* proof viewer.
- **Adaptive Out-Loud Quiz & Spaced Repetition**: Mixes recall, explain-in-your-own-words, and application prompts; collects a `1–5` confidence rating after each answer; adapts difficulty (`Easy` / `Medium` / `Hard`); and flags weak topics.
- **Calendar-Aware Revision Planner**: Permission-gated exam countdown and *"What should I revise in N minutes?"* spoken planner prioritizing low-confidence and low-score topics.
- **Document Ingestion & Contradiction-Detecting Concept Map**: Extracts page/slide-linked notes and flashcards and surfaces conflicts between spoken notes and uploaded slides side-by-side.
- **Pomodoro Break Timer & Ambient Soundscapes**: Built-in Web Audio API calm soundscapes that work completely offline.

## Quick Start

```bash
npm install
npm run dev
```

Build for production:

```bash
npm run build
```
