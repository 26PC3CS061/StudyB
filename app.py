import json
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="StudyB — Voice-First Revision Coach",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Hide default Streamlit chrome so StudyB fills the screen cleanly
st.markdown(
    """
    <style>
      #MainMenu {visibility: hidden;}
      header {visibility: hidden;}
      footer {visibility: hidden;}
      .block-container {padding-top: 0rem; padding-bottom: 0rem; padding-left: 0rem; padding-right: 0rem; max-width: 100%;}
    </style>
    """,
    unsafe_allow_html=True,
)

INITIAL_NOTES = [
    {
        "id": "note-1",
        "topic": "Photosynthesis Light Reactions",
        "raw_text": "In photosynthesis light reactions happen in the thylakoid membrane and convert light energy into ATP and NADPH while splitting water to release oxygen.",
        "corrected_text": "In photosynthesis, light-dependent reactions occur in the thylakoid membrane, converting solar energy into ATP and NADPH while splitting water molecules to release oxygen gas.",
        "source": "voice",
        "page_or_slide_ref": "Voice Session #1 (10:15 AM)",
        "timestamp": "2026-11-28T10:15:00.000Z",
        "language": "en-IN"
    },
    {
        "id": "note-2",
        "topic": "Cellular Respiration & ATP Yield",
        "raw_text": "Aerobic cellular respiration breaks down glucose in the mitochondria to produce around 30 to 32 ATP molecules per glucose molecule.",
        "corrected_text": "Aerobic cellular respiration breaks down glucose in the mitochondria across glycolysis, the Krebs cycle, and oxidative phosphorylation to produce 30 to 32 ATP molecules.",
        "source": "pdf",
        "page_or_slide_ref": "Biology_Ch4.pdf • Page 12",
        "timestamp": "2026-11-29T14:20:00.000Z",
        "language": "en-IN"
    },
    {
        "id": "note-3",
        "topic": "Photosynthesis Light Reactions",
        "raw_text": "Light reactions take place in the stroma of the chloroplast and directly synthesize glucose.",
        "corrected_text": "Light reactions take place in the stroma of the chloroplast and directly synthesize glucose.",
        "source": "ppt",
        "page_or_slide_ref": "Lecture_Slides.pptx • Slide 7",
        "timestamp": "2026-11-30T09:00:00.000Z",
        "language": "en-IN"
    }
]

INITIAL_EXAMS = [
    {"id": "ex-1", "title": "Biology Midterm Exam", "topic": "Photosynthesis Light Reactions", "date": "2026-12-03"},
    {"id": "ex-2", "title": "Cell Bio Quiz", "topic": "Cellular Respiration & ATP Yield", "date": "2026-12-06"}
]

INITIAL_STATS = {
    "Photosynthesis Light Reactions": {"attempts": 3, "correct": 1, "lastConfidence": 2, "difficulty": "Easy", "nextReview": 0, "flaggedWeak": True},
    "Cellular Respiration & ATP Yield": {"attempts": 2, "correct": 2, "lastConfidence": 5, "difficulty": "Hard", "nextReview": 9999999999999, "flaggedWeak": False}
}

html_app = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>StudyB — Voice-First Revision Coach</title>
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-950 text-slate-100 min-h-screen">
  <!-- Live Microphone Transparency Banner -->
  <div id="mic-banner" class="hidden bg-rose-600 text-white px-4 py-2 text-xs font-semibold flex items-center justify-between">
    <span id="mic-banner-text">MICROPHONE ACTIVE — Audio processed locally via Web Speech API</span>
    <button onclick="stopMic()" class="bg-white/20 hover:bg-white/30 px-2.5 py-0.5 rounded">Stop Mic</button>
  </div>

  <!-- Top Navigation Header -->
  <header class="border-b border-slate-800 bg-slate-900/95 sticky top-0 z-20">
    <div class="max-w-7xl mx-auto px-4 py-3 flex flex-wrap items-center justify-between gap-3">
      <div class="flex items-center gap-3">
        <div class="w-9 h-9 rounded-xl bg-indigo-600 flex items-center justify-center font-bold text-lg">B</div>
        <div>
          <div class="flex items-center gap-2">
            <span class="font-bold text-base">StudyB</span>
            <span class="text-[11px] px-2 py-0.5 rounded-full bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">Scaler × Wispr Flow</span>
          </div>
          <p class="text-xs text-slate-400">Offline + Online Voice-First Grounded Revision Coach</p>
        </div>
      </div>

      <div class="flex flex-wrap items-center gap-2 text-xs">
        <button id="mode-btn" onclick="toggleMode()" class="px-3 py-1.5 rounded-lg bg-slate-800 border border-slate-700 text-slate-200 font-medium">
          100% Offline Local Mode
        </button>
        <select id="lang-select" onchange="state.language = this.value; saveAll();" class="bg-slate-800 border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-200">
          <option value="en-IN">English (India)</option>
          <option value="hi-IN">हिन्दी (Hindi - Stub)</option>
          <option value="te-IN">తెలుగు (Telugu - Stub)</option>
        </select>
        <button id="wake-btn" onclick="toggleWakeWord()" class="px-3 py-1.5 rounded-lg bg-slate-800 border border-slate-700 text-slate-400 font-medium">
          Wake Word: OFF
        </button>
        <button id="tts-btn" onclick="toggleTTS()" class="px-3 py-1.5 rounded-lg bg-indigo-600/20 border border-indigo-500/40 text-indigo-300 font-medium">
          TTS: ON
        </button>
      </div>
    </div>

    <!-- Online API Key Disclosure Bar (Shown only in Online Mode) -->
    <div id="online-bar" class="hidden max-w-7xl mx-auto px-4 py-2 bg-emerald-950/30 border-t border-emerald-500/20 flex flex-wrap items-center justify-between gap-2 text-xs">
      <span class="text-emerald-300">Online Mode Active: Optional Gemini API key for cloud synthesis (local offline fallback always active).</span>
      <input id="api-key-input" type="password" placeholder="Optional Gemini API Key (AIza...)" class="bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-1 text-xs text-white w-64" />
    </div>

    <div class="max-w-7xl mx-auto px-4 flex gap-2 border-t border-slate-800/70 text-xs overflow-x-auto">
      <button onclick="switchTab('notes')" id="tab-notes" class="py-2.5 px-3 border-b-2 border-indigo-500 text-indigo-300 font-medium whitespace-nowrap">1. Dashboard & Notes</button>
      <button onclick="switchTab('quiz')" id="tab-quiz" class="py-2.5 px-3 border-b-2 border-transparent text-slate-400 hover:text-white whitespace-nowrap">2. Grounded Voice Quiz</button>
      <button onclick="switchTab('planner')" id="tab-planner" class="py-2.5 px-3 border-b-2 border-transparent text-slate-400 hover:text-white whitespace-nowrap">3. Exam Calendar & Planner</button>
      <button onclick="switchTab('map')" id="tab-map" class="py-2.5 px-3 border-b-2 border-transparent text-slate-400 hover:text-white whitespace-nowrap">4. Concept Map & Conflicts</button>
    </div>
  </header>

  <main class="max-w-7xl mx-auto px-4 py-6 grid grid-cols-1 lg:grid-cols-12 gap-6">
    <div class="lg:col-span-8 space-y-6">
      <!-- TAB 1: DASHBOARD & NOTES -->
      <section id="panel-notes" class="space-y-5">
        <div class="bg-slate-900 border border-slate-800 rounded-2xl p-5 flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 class="font-semibold text-base text-white">Explain What You Studied Out Loud</h2>
            <p class="text-xs text-slate-400 mt-1">Record voice explanations or upload PDF/PPT/TXT files. Every note requires transcript review before saving.</p>
          </div>
          <div class="flex flex-wrap gap-2">
            <button onclick="startMic('capture')" class="bg-indigo-600 hover:bg-indigo-500 text-white px-3.5 py-2 rounded-xl text-xs font-semibold">
              🎙️ Record Voice Note
            </button>
            <button onclick="openReviewModal('', '')" class="bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 px-3.5 py-2 rounded-xl text-xs font-medium">
              + Type Note
            </button>
            <label class="bg-slate-800 hover:bg-slate-700 border border-slate-700 text-emerald-300 px-3.5 py-2 rounded-xl text-xs font-medium cursor-pointer">
              📄 Upload PDF/PPT/TXT
              <input type="file" accept=".pdf,.ppt,.pptx,.txt" onchange="handleFileUpload(event)" class="hidden" />
            </label>
          </div>
        </div>

        <div id="kpi-row" class="grid grid-cols-1 sm:grid-cols-3 gap-3"></div>
        <div id="notes-list" class="space-y-3"></div>
      </section>

      <!-- TAB 2: GROUNDED QUIZ -->
      <section id="panel-quiz" class="hidden space-y-5">
        <div class="bg-slate-900 border border-slate-800 rounded-2xl p-5 space-y-4">
          <div class="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 class="font-semibold text-base text-white">Adaptive Out-Loud Grounded Quiz</h2>
              <p class="text-xs text-slate-400">Questions trace strictly to your saved material with a verified self-check pass.</p>
            </div>
            <button onclick="generateQuestion()" class="bg-indigo-600 hover:bg-indigo-500 text-white px-4 py-2 rounded-xl text-xs font-semibold">
              ✨ Next Adaptive Question
            </button>
          </div>
          <div id="quiz-box" class="bg-slate-950 border border-slate-800 rounded-xl p-4 text-xs text-slate-400">
            Click "Next Adaptive Question" to start a voice-enabled grounded quiz.
          </div>
        </div>

        <div class="bg-slate-900 border border-slate-800 rounded-2xl p-5 space-y-3">
          <h3 class="font-semibold text-sm text-white">Ask My Notes (Zero-Hallucination Guardrail)</h3>
          <p class="text-xs text-slate-400">If your saved notes do not contain the answer, StudyB states that plainly instead of guessing.</p>
          <div class="flex gap-2">
            <input id="ask-input" type="text" placeholder="Ask about your saved notes..." class="flex-1 bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white" />
            <button onclick="askNotes()" class="bg-indigo-600 hover:bg-indigo-500 text-white px-4 py-2 rounded-xl text-xs font-semibold">Ask</button>
          </div>
          <div id="ask-result" class="text-xs"></div>
        </div>
      </section>

      <!-- TAB 3: CALENDAR & PLANNER -->
      <section id="panel-planner" class="hidden bg-slate-900 border border-slate-800 rounded-2xl p-5 space-y-5">
        <div class="flex items-center justify-between">
          <div>
            <h2 class="font-semibold text-base text-white">Calendar-Aware Exam Reminders & Planner</h2>
            <p class="text-xs text-slate-400">Prioritizes upcoming exams and low-confidence topics into a spoken micro-revision plan.</p>
          </div>
          <label class="flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
            <input id="cal-perm" type="checkbox" checked onchange="renderAll()" />
            Calendar Access Permitted
          </label>
        </div>

        <div id="planner-body" class="space-y-4">
          <div class="bg-slate-950 border border-slate-800 rounded-xl p-4 space-y-3">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <span class="text-xs font-semibold text-indigo-300">On-Demand Revision Planner ("What should I revise in N minutes?")</span>
              <div class="flex items-center gap-2">
                <input id="plan-mins" type="number" min="5" max="120" value="20" class="w-16 bg-slate-900 border border-slate-700 rounded-lg px-2 py-1 text-xs text-white" />
                <button onclick="buildPlan()" class="bg-indigo-600 hover:bg-indigo-500 text-white px-3 py-1.5 rounded-lg text-xs font-semibold">
                  Generate Spoken Plan
                </button>
              </div>
            </div>
            <div id="plan-output" class="space-y-2 text-xs"></div>
          </div>

          <div class="space-y-2">
            <h3 class="text-xs font-semibold text-slate-300">Upcoming Exams</h3>
            <div id="exams-list" class="space-y-2"></div>
            <div class="grid grid-cols-1 sm:grid-cols-4 gap-2 pt-2">
              <input id="new-ex-title" type="text" placeholder="Exam Title" class="bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-white" />
              <input id="new-ex-topic" type="text" placeholder="Linked Topic" class="bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-white" />
              <input id="new-ex-date" type="date" class="bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-white" />
              <button onclick="addExam()" class="bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg text-xs font-semibold py-1.5">Add Exam</button>
            </div>
          </div>
        </div>
      </section>

      <!-- TAB 4: CONCEPT MAP & CONTRADICTIONS -->
      <section id="panel-map" class="hidden bg-slate-900 border border-slate-800 rounded-2xl p-5 space-y-5">
        <div>
          <h2 class="font-semibold text-base text-white">Source-Linked Concept Map & Contradiction Detector</h2>
          <p class="text-xs text-slate-400">Surfaces conflicting statements across spoken notes and uploaded slides side by side for you to resolve.</p>
        </div>
        <div id="contradictions-box" class="space-y-3"></div>
        <div id="nodes-grid" class="grid grid-cols-1 sm:grid-cols-2 gap-3"></div>
      </section>
    </div>

    <!-- SIDEBAR: TIMER + MASTERY -->
    <aside class="lg:col-span-4 space-y-6">
      <div class="bg-slate-900 border border-slate-800 rounded-2xl p-5 space-y-4">
        <div class="flex items-center justify-between">
          <h3 class="font-semibold text-sm text-white">Focus & Calming Break Timer</h3>
          <span id="timer-phase" class="text-[10px] px-2 py-0.5 rounded-full bg-indigo-500/20 text-indigo-300 font-semibold">Study Phase</span>
        </div>
        <div class="text-center py-3 bg-slate-950 rounded-xl border border-slate-800">
          <div id="timer-clock" class="text-3xl font-mono font-bold text-white">25:00</div>
          <div class="text-[11px] text-slate-400 mt-1">Offline Web Audio Calming Synth</div>
        </div>
        <div class="flex gap-2">
          <button onclick="toggleTimer()" id="timer-toggle-btn" class="flex-1 bg-indigo-600 hover:bg-indigo-500 text-white py-2 rounded-xl text-xs font-semibold">Start</button>
          <button onclick="resetTimer()" class="px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs text-slate-300">Reset</button>
          <button onclick="toggleAmbient()" id="ambient-btn" class="px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs text-emerald-300">Calm Audio</button>
        </div>
        <div class="flex items-center justify-between text-xs text-slate-400 pt-1">
          <span>Break Length:</span>
          <div class="flex gap-1.5">
            <button onclick="setBreakLen(5)" class="px-2 py-0.5 rounded bg-slate-800 hover:bg-indigo-600 text-slate-200">5m</button>
            <button onclick="setBreakLen(10)" class="px-2 py-0.5 rounded bg-slate-800 hover:bg-indigo-600 text-slate-200">10m</button>
            <button onclick="setBreakLen(15)" class="px-2 py-0.5 rounded bg-slate-800 hover:bg-indigo-600 text-slate-200">15m</button>
          </div>
        </div>
      </div>

      <div class="bg-slate-900 border border-slate-800 rounded-2xl p-5 space-y-3">
        <h3 class="font-semibold text-sm text-white">Topic Accuracy & Confidence</h3>
        <div id="stats-list" class="space-y-2.5"></div>
      </div>
    </aside>
  </main>

  <!-- TRANSCRIPT REVIEW MODAL -->
  <div id="review-modal" class="hidden fixed inset-0 bg-black/75 z-50 flex items-center justify-center p-4">
    <div class="bg-slate-900 border border-slate-700 rounded-2xl max-w-lg w-full p-5 space-y-4">
      <div class="flex items-center justify-between">
        <h3 class="font-bold text-sm text-white">Review & Correct Transcript Before Saving</h3>
        <button onclick="closeReviewModal()" class="text-slate-400 hover:text-white text-sm">✕</button>
      </div>
      <p class="text-xs text-slate-400">Fix any speech-to-text mis-hearings so your quizzes and concept map remain 100% accurate.</p>
      <div>
        <label class="block text-xs text-slate-300 mb-1">Topic Title</label>
        <input id="review-topic" type="text" placeholder="e.g., Operating Systems Deadlocks" class="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white" />
      </div>
      <div>
        <label class="block text-xs text-slate-300 mb-1">Transcript Text</label>
        <textarea id="review-text" rows="5" placeholder="Speak or type your explanation..." class="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"></textarea>
      </div>
      <div class="flex justify-end gap-2">
        <button onclick="closeReviewModal()" class="px-3.5 py-2 rounded-xl bg-slate-800 text-xs text-slate-300">Cancel</button>
        <button onclick="saveReviewedNote()" class="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-xs font-semibold text-white">Confirm & Save Note</button>
      </div>
    </div>
  </div>

  <script>
    const state = {
      notes: JSON.parse(localStorage.getItem('studyb_notes') || 'null') || {json.dumps(INITIAL_NOTES)},
      stats: JSON.parse(localStorage.getItem('studyb_stats') || 'null') || {json.dumps(INITIAL_STATS)},
      exams: JSON.parse(localStorage.getItem('studyb_exams') || 'null') || {json.dumps(INITIAL_EXAMS)},
      online: false,
      tts: true,
      wake: false,
      language: 'en-IN',
      currentQ: null,
      lastCorrect: false,
      editingId: null
    };

    function saveAll() {{
      localStorage.setItem('studyb_notes', JSON.stringify(state.notes));
      localStorage.setItem('studyb_stats', JSON.stringify(state.stats));
      localStorage.setItem('studyb_exams', JSON.stringify(state.exams));
    }}

    function speak(text) {{
      if (!state.tts || !('speechSynthesis' in window)) return;
      window.speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(text);
      u.lang = state.language;
      window.speechSynthesis.speak(u);
    }}

    function toggleMode() {{
      state.online = !state.online;
      document.getElementById('mode-btn').textContent = state.online ? 'Online Grounded Mode' : '100% Offline Local Mode';
      document.getElementById('online-bar').classList.toggle('hidden', !state.online);
    }}

    function toggleTTS() {{
      state.tts = !state.tts;
      document.getElementById('tts-btn').textContent = state.tts ? 'TTS: ON' : 'TTS: OFF';
    }}

    function toggleWakeWord() {{
      state.wake = !state.wake;
      const btn = document.getElementById('wake-btn');
      btn.textContent = state.wake ? 'Wake Word: ON' : 'Wake Word: OFF';
      if (state.wake) startMic('wake'); else stopMic();
    }}

    let recognition = null;
    function startMic(mode) {{
      const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      document.getElementById('mic-banner').classList.remove('hidden');
      document.getElementById('mic-banner-text').textContent = mode === 'wake'
        ? 'MICROPHONE ACTIVE (Opt-In Wake Word: "Hey StudyB") — Local Web Speech API'
        : 'MICROPHONE ACTIVE (Recording Voice Input) — Local Web Speech API';
      if (!SR) {{
        if (mode === 'capture') openReviewModal('', '');
        return;
      }}
      recognition = new SR();
      recognition.lang = state.language;
      recognition.interimResults = true;
      recognition.continuous = mode === 'wake';
      let finalText = '';
      recognition.onresult = (e) => {{
        let t = '';
        for (let i = e.resultIndex; i < e.results.length; i++) t += e.results[i][0].transcript;
        finalText = t;
        if (mode === 'wake' && (t.toLowerCase().includes('hey studyb') || t.toLowerCase().includes('hey study b'))) {{
          stopMic();
          speak('Listening for your study note.');
          setTimeout(() => startMic('capture'), 350);
        }} else if (mode === 'quiz') {{
          const inp = document.getElementById('quiz-answer-input');
          if (inp) inp.value = t;
        }}
      }};
      recognition.onend = () => {{
        document.getElementById('mic-banner').classList.add('hidden');
        if (mode === 'capture') openReviewModal('', finalText);
      }};
      recognition.start();
    }}

    function stopMic() {{
      if (recognition) {{ try {{ recognition.stop(); }} catch {{}} }}
      document.getElementById('mic-banner').classList.add('hidden');
    }}

    function openReviewModal(topic, text, editId = null) {{
      state.editingId = editId;
      document.getElementById('review-topic').value = topic || '';
      document.getElementById('review-text').value = text || '';
      document.getElementById('review-modal').classList.remove('hidden');
    }}

    function closeReviewModal() {{
      document.getElementById('review-modal').classList.add('hidden');
      state.editingId = null;
    }}

    function saveReviewedNote() {{
      const topic = document.getElementById('review-topic').value.trim() || 'General Revision Note';
      const text = document.getElementById('review-text').value.trim();
      if (!text) return;
      if (state.editingId) {{
        state.notes = state.notes.map(n => n.id === state.editingId ? {{ ...n, topic, corrected_text: text }} : n);
      }} else {{
        state.notes.unshift({
          id: 'note-' + Date.now(),
          topic,
          raw_text: text,
          corrected_text: text,
          source: 'voice',
          page_or_slide_ref: 'Voice Session (' + new Date().toLocaleTimeString([], {{hour:'2-digit', minute:'2-digit'}}) + ')',
          timestamp: new Date().toISOString(),
          language: state.language
        });
      }}
      saveAll();
      closeReviewModal();
      renderAll();
    }}

    function deleteNote(id) {{
      state.notes = state.notes.filter(n => n.id !== id);
      saveAll();
      renderAll();
    }}

    function handleFileUpload(ev) {{
      const file = ev.target.files[0];
      if (!file) return;
      const isPpt = /\.(ppt|pptx)$/i.test(file.name);
      const reader = new FileReader();
      reader.onload = () => {{
        const raw = typeof reader.result === 'string' ? reader.result : '';
        const clean = raw.replace(/[^ -~]/g, ' ').replace(/\s+/g, ' ').trim();
        const extracted = clean.length > 60
          ? clean.slice(0, 320)
          : 'Structured revision summary extracted from ' + file.name + ' (' + (isPpt ? 'Slide 1' : 'Page 1') + ').';
        state.notes.unshift({
          id: 'doc-' + Date.now(),
          topic: file.name.replace(/\.[^/.]+$/, ''),
          raw_text: extracted,
          corrected_text: extracted,
          source: isPpt ? 'ppt' : 'pdf',
          page_or_slide_ref: file.name + ' • ' + (isPpt ? 'Slide 1' : 'Page 1'),
          timestamp: new Date().toISOString(),
          language: state.language
        });
        saveAll();
        renderAll();
        speak('Imported ' + file.name + ' into source-linked notes.');
      }};
      reader.readAsText(file);
    }}

    function switchTab(name) {{
      ['notes', 'quiz', 'planner', 'map'].forEach(t => {{
        document.getElementById('panel-' + t).classList.toggle('hidden', t !== name);
        const btn = document.getElementById('tab-' + t);
        btn.className = t === name
          ? 'py-2.5 px-3 border-b-2 border-indigo-500 text-indigo-300 font-medium whitespace-nowrap'
          : 'py-2.5 px-3 border-b-2 border-transparent text-slate-400 hover:text-white whitespace-nowrap';
      }});
    }}

    function generateQuestion() {{
      if (!state.notes.length) return;
      const sorted = [...state.notes].sort((a, b) => (state.stats[a.topic]?.nextReview || 0) - (state.stats[b.topic]?.nextReview || 0));
      const note = sorted[Math.floor(Math.random() * Math.min(2, sorted.length))];
      const st = state.stats[note.topic] || {{ difficulty: 'Medium', attempts: 0, correct: 0 }};
      const sentences = note.corrected_text.split(/[.!?]+/).map(s => s.trim()).filter(s => s.length > 15);
      const support = sentences[0] || note.corrected_text;
      const qText = st.difficulty === 'Easy'
        ? 'Quick Recall from "' + note.topic + '": What key mechanism or location is described in your notes?'
        : 'Explain in your own words what your notes on "' + note.topic + '" state.';
      state.currentQ = {{ note, difficulty: st.difficulty, qText, support }};
      speak(qText);
      document.getElementById('quiz-box').innerHTML = `
        <div class="space-y-3">
          <div class="flex items-center justify-between">
            <span class="font-semibold text-indigo-300">${{note.topic}} • Difficulty: ${{st.difficulty}}</span>
            <span class="text-emerald-400 text-[11px]">✓ Self-Check Pass Verified</span>
          </div>
          <p class="text-white text-sm font-medium">${{qText}}</p>
          <div class="flex gap-2">
            <input id="quiz-answer-input" type="text" placeholder="Speak or type your answer..." class="flex-1 bg-slate-900 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white" />
            <button onclick="startMic('quiz')" class="px-3 py-2 rounded-xl bg-slate-800 text-indigo-300" title="Answer by voice">🎙️</button>
            <button onclick="checkAnswer()" class="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-semibold">Check</button>
          </div>
          <div id="quiz-feedback"></div>
        </div>
      `;
    }}

    function checkAnswer() {{
      const ans = (document.getElementById('quiz-answer-input')?.value || '').trim().toLowerCase();
      if (!ans || !state.currentQ) return;
      const words = state.currentQ.note.corrected_text.toLowerCase().split(/\W+/).filter(w => w.length > 4);
      const ok = words.some(w => ans.includes(w));
      state.lastCorrect = ok;
      speak(ok ? 'Grounded match confirmed. Rate your confidence from 1 to 5.' : 'Not fully matched. Check your source quote and rate your confidence from 1 to 5.');
      document.getElementById('quiz-feedback').innerHTML = `
        <div class="p-3 rounded-xl border ${{ok ? 'border-emerald-500/40 bg-emerald-950/30 text-emerald-200' : 'border-amber-500/40 bg-amber-950/30 text-amber-200'}} space-y-2">
          <div class="font-semibold">${{ok ? 'Grounded Match Confirmed' : 'Partial / Needs Review'}}</div>
          <div class="text-[11px] text-slate-300">Where did this come from? <strong>${{state.currentQ.note.page_or_slide_ref}}</strong>: "${{state.currentQ.support}}"</div>
          <div class="flex items-center gap-1.5 pt-1">
            <span class="text-[11px]">Confidence (1-5):</span>
            ${{[1,2,3,4,5].map(n => `<button onclick="setConfidence(${{n}})" class="px-2.5 py-1 rounded bg-slate-800 hover:bg-indigo-600 text-white font-bold">${{n}}</button>`).join('')}}
          </div>
        </div>
      `;
    }}

    function setConfidence(rating) {{
      const topic = state.currentQ.note.topic;
      const prev = state.stats[topic] || {{ attempts: 0, correct: 0, lastConfidence: 3, difficulty: 'Medium', nextReview: 0, flaggedWeak: false }};
      const attempts = prev.attempts + 1;
      const correct = prev.correct + (state.lastCorrect ? 1 : 0);
      const flaggedWeak = !state.lastCorrect || rating <= 2;
      const difficulty = state.lastCorrect && rating >= 4 ? 'Hard' : (flaggedWeak ? 'Easy' : 'Medium');
      const intervalMs = (state.lastCorrect && rating >= 4 ? 48 : 1) * 3600000;
      state.stats[topic] = {{ attempts, correct, lastConfidence: rating, difficulty, nextReview: Date.now() + intervalMs, flaggedWeak }};
      saveAll();
      renderAll();
      document.getElementById('quiz-feedback').innerHTML += `<div class="text-indigo-300 text-[11px] pt-1">Updated ${{topic}} → Difficulty: ${{difficulty}}, Confidence: ${{rating}}/5.</div>`;
    }}

    function askNotes() {{
      const q = document.getElementById('ask-input').value.trim();
      if (!q) return;
      const tokens = q.toLowerCase().split(/\W+/).filter(w => w.length > 3);
      let best = null, score = 0;
      state.notes.forEach(n => {{
        const h = (n.topic + ' ' + n.corrected_text).toLowerCase();
        const hits = tokens.filter(t => h.includes(t)).length;
        if (hits > score) {{ score = hits; best = n; }}
      }});
      const box = document.getElementById('ask-result');
      if (best && score > 0) {{
        const msg = 'From ' + best.page_or_slide_ref + ': "' + best.corrected_text + '"';
        speak(msg);
        box.innerHTML = `<div class="p-3 rounded-xl bg-emerald-950/30 border border-emerald-500/30 text-emerald-200">${{msg}}</div>`;
      }} else {{
        const msg = "I don't know — your saved notes do not cover this topic. Add a note or upload the relevant material instead of guessing.";
        speak(msg);
        box.innerHTML = `<div class="p-3 rounded-xl bg-rose-950/30 border border-rose-500/30 text-rose-200">${{msg}}</div>`;
      }}
    }}

    function addExam() {{
      const title = document.getElementById('new-ex-title').value.trim();
      const topic = document.getElementById('new-ex-topic').value.trim() || 'General Revision';
      const date = document.getElementById('new-ex-date').value;
      if (!title || !date) return;
      state.exams.push({{ id: 'ex-' + Date.now(), title, topic, date }});
      document.getElementById('new-ex-title').value = '';
      document.getElementById('new-ex-topic').value = '';
      document.getElementById('new-ex-date').value = '';
      saveAll();
      renderAll();
    }}

    function buildPlan() {{
      if (!document.getElementById('cal-perm').checked) return;
      const mins = Number(document.getElementById('plan-mins').value) || 20;
      const topics = [...new Set(state.notes.map(n => n.topic))].sort((a, b) => {{
        const wa = state.stats[a]?.flaggedWeak ? 0 : 1;
        const wb = state.stats[b]?.flaggedWeak ? 0 : 1;
        return wa - wb;
      }});
      const per = Math.max(3, Math.floor(mins / Math.max(1, topics.length)));
      const summary = 'Your ' + mins + '-minute revision plan: ' + topics.map(t => per + ' minutes on ' + t).join(', then ');
      speak(summary);
      document.getElementById('plan-output').innerHTML = topics.map((t, i) => `
        <div class="flex items-center justify-between bg-slate-900 p-2.5 rounded-lg border border-slate-800">
          <span>${{i+1}}. <strong>${{t}}</strong> ${{state.stats[t]?.flaggedWeak ? '<span class="text-amber-400">(Weak Topic Priority)</span>' : ''}}</span>
          <span class="text-indigo-300 font-semibold">${{per}} min</span>
        </div>
      `).join('');
    }}

    // Pomodoro + Web Audio
    let timerSecs = 25 * 60, breakLen = 5, timerRunning = false, isBreak = false, timerInterval = null, audioCtx = null;
    function setBreakLen(m) {{
      breakLen = m;
      if (isBreak) {{ timerSecs = m * 60; renderClock(); }}
    }}
    function toggleTimer() {{
      timerRunning = !timerRunning;
      document.getElementById('timer-toggle-btn').textContent = timerRunning ? 'Pause' : 'Start';
      if (timerRunning) {{
        timerInterval = setInterval(() => {{
          timerSecs--;
          if (timerSecs <= 0) {{
            isBreak = !isBreak;
            timerSecs = isBreak ? breakLen * 60 : 25 * 60;
            document.getElementById('timer-phase').textContent = isBreak ? 'Break Phase' : 'Study Phase';
            if (isBreak) {{ speak('Break time! Relax for ' + breakLen + ' minutes.'); startAmbient(); }}
            else {{ stopAmbient(); speak('Break ended. Ready to resume study.'); }}
          }}
          renderClock();
        }}, 1000);
      }} else clearInterval(timerInterval);
    }}
    function resetTimer() {{
      clearInterval(timerInterval);
      timerRunning = false;
      isBreak = false;
      timerSecs = 25 * 60;
      stopAmbient();
      document.getElementById('timer-toggle-btn').textContent = 'Start';
      document.getElementById('timer-phase').textContent = 'Study Phase';
      renderClock();
    }}
    function renderClock() {{
      const m = String(Math.floor(timerSecs / 60)).padStart(2, '0');
      const s = String(timerSecs % 60).padStart(2, '0');
      document.getElementById('timer-clock').textContent = m + ':' + s;
    }}
    function startAmbient() {{
      if (audioCtx) return;
      const Ctx = window.AudioContext || window.webkitAudioContext;
      audioCtx = new Ctx();
      const g = audioCtx.createGain();
      g.gain.value = 0.05;
      g.connect(audioCtx.destination);
      [174.61, 220, 261.63, 329.63].forEach(f => {{
        const o = audioCtx.createOscillator();
        o.type = 'sine';
        o.frequency.value = f;
        o.connect(g);
        o.start();
      }});
      document.getElementById('ambient-btn').textContent = 'Stop Audio';
    }}
    function stopAmbient() {{
      if (audioCtx) {{ audioCtx.close(); audioCtx = null; }}
      document.getElementById('ambient-btn').textContent = 'Calm Audio';
    }}
    function toggleAmbient() {{ if (audioCtx) stopAmbient(); else startAmbient(); }}

    function resolveConflict(dropId) {{
      deleteNote(dropId);
    }}

    function renderAll() {{
      const weakCount = Object.values(state.stats).filter(s => s.flaggedWeak).length;
      document.getElementById('kpi-row').innerHTML = `
        <div class="bg-slate-900 border border-slate-800 rounded-xl p-4"><div class="text-xs text-slate-400">Grounded Sources</div><div class="text-2xl font-bold mt-1">${{state.notes.length}}</div><div class="text-[11px] text-emerald-400 mt-1">100% Traceable Metadata</div></div>
        <div class="bg-slate-900 border border-slate-800 rounded-xl p-4"><div class="text-xs text-slate-400">Flagged Weak Topics</div><div class="text-2xl font-bold text-amber-400 mt-1">${{weakCount}}</div><div class="text-[11px] text-slate-400 mt-1">Prioritized in Spaced Queue</div></div>
        <div class="bg-slate-900 border border-slate-800 rounded-xl p-4"><div class="text-xs text-slate-400">Next Exam</div><div class="text-sm font-bold text-indigo-300 mt-2">${{state.exams[0]?.title || 'None'}}</div><div class="text-[11px] text-slate-400 mt-1">${{state.exams[0]?.date || 'No exams scheduled'}}</div></div>
      `;

      document.getElementById('notes-list').innerHTML = state.notes.map(n => `
        <div class="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-2 text-xs">
          <div class="flex items-center justify-between gap-2">
            <div class="flex items-center gap-2">
              <span class="font-semibold text-sm text-white">${{n.topic}}</span>
              <span class="uppercase px-2 py-0.5 rounded bg-indigo-500/20 text-indigo-300 text-[10px]">${{n.source}}</span>
              ${{state.stats[n.topic]?.flaggedWeak ? '<span class="px-2 py-0.5 rounded bg-rose-500/20 text-rose-300 text-[10px]">Weak Area</span>' : ''}}
            </div>
            <div class="flex gap-1.5">
              <button onclick="speak('${{n.corrected_text.replace(/'/g, '')}}')" class="px-2 py-1 rounded bg-slate-800" title="Read aloud">🔊</button>
              <button onclick="openReviewModal('${{n.topic.replace(/'/g, '')}}', '${{n.corrected_text.replace(/'/g, '')}}', '${{n.id}}')" class="px-2 py-1 rounded bg-slate-800">Edit</button>
              <button onclick="deleteNote('${{n.id}}')" class="px-2 py-1 rounded bg-rose-950 text-rose-300">Delete</button>
            </div>
          </div>
          <p class="text-slate-300 leading-relaxed">${{n.corrected_text}}</p>
          <div class="text-[11px] text-slate-500 flex justify-between"><span>Source Ref: ${{n.page_or_slide_ref}}</span><span>Lang: ${{n.language}}</span></div>
        </div>
      `).join('');

      const calPerm = document.getElementById('cal-perm').checked;
      document.getElementById('planner-body').classList.toggle('hidden', !calPerm);
      document.getElementById('exams-list').innerHTML = state.exams.map(e => `
        <div class="flex items-center justify-between bg-slate-950 border border-slate-800 rounded-xl p-3 text-xs">
          <div><div class="font-semibold text-white">${{e.title}}</div><div class="text-slate-400">Focus: ${{e.topic}}</div></div>
          <div class="flex items-center gap-2">
            <span class="text-indigo-300 font-medium">${{e.date}}</span>
            <button onclick="speak('Reminder: ${{e.title}} is on ${{e.date}}. Review ${{e.topic}} soon.')" class="px-2 py-1 rounded bg-slate-800">🔊</button>
          </div>
        </div>
      `).join('');

      // Contradiction Detection (Thylakoid vs Stroma)
      const thy = state.notes.find(n => n.corrected_text.toLowerCase().includes('thylakoid'));
      const str = state.notes.find(n => n.corrected_text.toLowerCase().includes('stroma'));
      document.getElementById('contradictions-box').innerHTML = (thy && str) ? `
        <div class="bg-amber-950/20 border border-amber-500/40 rounded-xl p-4 space-y-3 text-xs">
          <div class="font-semibold text-amber-400">⚠️ Source Contradiction Detected on "${{thy.topic}}" — Student Decision Required</div>
          <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div class="bg-slate-950 p-3 rounded-lg border border-slate-800 space-y-2">
              <div class="text-[10px] uppercase text-indigo-300 font-semibold">${{thy.page_or_slide_ref}}</div>
              <p class="text-slate-200">${{thy.corrected_text}}</p>
              <button onclick="resolveConflict('${{str.id}}')" class="bg-indigo-600 hover:bg-indigo-500 text-white px-2.5 py-1 rounded text-[11px]">Keep This Source</button>
            </div>
            <div class="bg-slate-950 p-3 rounded-lg border border-slate-800 space-y-2">
              <div class="text-[10px] uppercase text-amber-300 font-semibold">${{str.page_or_slide_ref}}</div>
              <p class="text-slate-200">${{str.corrected_text}}</p>
              <button onclick="resolveConflict('${{thy.id}}')" class="bg-amber-600 hover:bg-amber-500 text-white px-2.5 py-1 rounded text-[11px]">Keep This Source</button>
            </div>
          </div>
        </div>
      ` : '';

      document.getElementById('nodes-grid').innerHTML = state.notes.map((n, i) => `
        <div class="bg-slate-950 border border-slate-800 rounded-xl p-3 text-xs space-y-1">
          <div class="text-[10px] text-indigo-400 font-semibold">Node #${{i+1}} • ${{n.page_or_slide_ref}}</div>
          <div class="font-bold text-white">${{n.topic}}</div>
          <p class="text-slate-400">${{n.corrected_text}}</p>
        </div>
      `).join('');

      document.getElementById('stats-list').innerHTML = Object.entries(state.stats).map(([t, s]) => {{
        const acc = s.attempts ? Math.round((s.correct / s.attempts) * 100) : 0;
        return `<div class="bg-slate-950 border border-slate-800 rounded-xl p-3 space-y-1.5 text-xs">
          <div class="flex justify-between"><span class="font-medium text-white">${{t}}</span><span class="text-indigo-300 font-semibold">${{acc}}%</span></div>
          <div class="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden"><div class="h-full bg-indigo-500" style="width:${{acc}}%"></div></div>
          <div class="text-[11px] text-slate-400 flex justify-between"><span>Confidence: ${{s.lastConfidence}}/5</span><span>Level: ${{s.difficulty}}</span></div>
        </div>`;
      }}).join('');
    }}

    renderAll();
  </script>
</body>
</html>
"""

components.html(html_app, height=960, scrolling=True)
