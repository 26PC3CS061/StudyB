import json
import os
import re
import time
import urllib.error
import urllib.request
from datetime import datetime
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="StudyB — Offline & Online Voice Study Quiz",
    page_icon="🎙️",
    layout="centered",
)

# Notebook-inspired styling matching original StudyB palette
st.markdown(
    """
    <style>
    .stApp {
        background-color: #101314;
        color: #f2efe9;
    }
    .stTextArea textarea, .stTextInput input {
        background-color: #181d1f !important;
        color: #f2efe9 !important;
        border: 1px solid #2a3234 !important;
        border-radius: 10px !important;
    }
    .source-box {
        background-color: #181d1f;
        border: 1px solid #2a3234;
        border-left: 3px solid #5fa8d3;
        border-radius: 10px;
        padding: 12px 16px;
        margin-top: 10px;
    }
    .badge {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 8px;
        border: 1px solid #2a3234;
        background-color: #181d1f;
        font-size: 0.8rem;
        color: #9aa3a6;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

SAMPLE_NOTE = (
    "Photosynthesis takes place inside chloroplasts using chlorophyll to absorb sunlight. "
    "Plants convert carbon dioxide and water into glucose and release oxygen as a byproduct. "
    "The light-dependent reactions happen in the thylakoid membranes, while the Calvin cycle occurs in the stroma."
)

FALLBACK_DISTRACTORS = [
    "Cellular respiration in the mitochondria",
    "Osmosis across a semipermeable membrane",
    "Protein synthesis on rough endoplasmic reticulum",
    "Anaerobic fermentation in the cytoplasm",
    "Active transport using ATP pumps",
    "DNA replication during the S phase",
]

STOP_WORDS = {
    "about", "after", "again", "being", "below", "between", "could",
    "during", "every", "first", "found", "from", "have", "into", "other",
    "should", "since", "their", "there", "these", "those", "through",
    "under", "using", "where", "which", "while", "with", "would",
}


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    return [s.strip() for s in parts if len(s.split()) >= 4]


def shuffle_with_correct(correct: str, pool: list[str]) -> tuple[list[str], int]:
    unique_wrong = []
    seen = {correct.lower()}
    for item in pool:
        if item.lower() not in seen:
            seen.add(item.lower())
            unique_wrong.append(item)
        if len(unique_wrong) == 3:
            break

    idx = 0
    while len(unique_wrong) < 3:
        filler = FALLBACK_DISTRACTORS[idx % len(FALLBACK_DISTRACTORS)]
        idx += 1
        if filler.lower() not in seen:
            seen.add(filler.lower())
            unique_wrong.append(filler)

    combined = [correct] + unique_wrong
    shift = len(correct) % 4
    rotated = [combined[(i + shift) % 4] for i in range(4)]
    return rotated, rotated.index(correct)


def build_offline_quiz(note: str, count: int = 3) -> list[dict]:
    sentences = split_sentences(note)
    if not sentences:
        clean = note.strip() or SAMPLE_NOTE
        return [
            {
                "question": "Which statement directly matches your study note?",
                "options": [
                    clean,
                    "The process occurs exclusively without energy input.",
                    "None of the recorded terms apply to this topic.",
                    "The reaction reverses spontaneously at room temperature.",
                ],
                "correctIndex": 0,
                "sourceExcerpt": clean,
            }
        ]

    all_words = re.findall(r"\b[A-Za-z][A-Za-z-]{4,}\b", note)
    key_terms = []
    seen_terms = set()
    for w in all_words:
        wl = w.lower()
        if wl not in STOP_WORDS and wl not in seen_terms:
            seen_terms.add(wl)
            key_terms.append(w)

    selected = sentences[: max(1, count)]
    questions = []

    for idx, sentence in enumerate(selected):
        words_in_sentence = re.findall(r"\b[A-Za-z][A-Za-z-]{4,}\b", sentence)
        target_term = next(
            (w for w in words_in_sentence if w.lower() not in STOP_WORDS), None
        )

        if target_term and len(key_terms) >= 2:
            blanked = re.sub(rf"\b{re.escape(target_term)}\b", "________", sentence, count=1)
            other_terms = [t for t in key_terms if t.lower() != target_term.lower()]
            options, correct_idx = shuffle_with_correct(target_term, other_terms)
            questions.append(
                {
                    "question": f'Based on your note, which term completes this statement: "{blanked}"',
                    "options": options,
                    "correctIndex": correct_idx,
                    "sourceExcerpt": sentence,
                }
            )
        else:
            other_sentences = [s for i, s in enumerate(sentences) if i != idx]
            options, correct_idx = shuffle_with_correct(sentence, other_sentences)
            questions.append(
                {
                    "question": f"Which of the following points did you state in note #{idx + 1}?",
                    "options": options,
                    "correctIndex": correct_idx,
                    "sourceExcerpt": sentence,
                }
            )

    return questions


def get_anthropic_key() -> str:
    env_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if env_key:
        return env_key
    try:
        return str(st.secrets.get("ANTHROPIC_API_KEY", "")).strip()
    except Exception:
        return ""


def generate_online_ai_quiz(note: str, api_key: str, count: int = 3) -> list[dict] | None:
    payload = {
        "model": "claude-3-5-sonnet-20241022",
        "max_tokens": 1024,
        "system": (
            "You generate short multiple-choice quizzes strictly from the user's study note. "
            "Return ONLY valid JSON: an array of objects with keys: "
            '"question" (string), "options" (array of 4 strings), "correctIndex" (0-3), '
            'and "sourceExcerpt" (exact verbatim sentence from the user note).'
        ),
        "messages": [
            {
                "role": "user",
                "content": f"Create {count} multiple-choice questions from this note:\n\n{note}",
            }
        ],
    }

    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "content-type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            if resp.status != 200:
                return None
            data = json.loads(resp.read().decode("utf-8"))
            text_block = data.get("content", [{}])[0].get("text", "")
            match = re.search(r"\[[\s\S]*\]", text_block)
            if not match:
                return None
            parsed = json.loads(match.group(0))
            if isinstance(parsed, list) and len(parsed) > 0:
                return parsed
    except Exception:
        return None
    return None


def export_session_markdown(session: dict) -> str:
    lines = [
        f"# StudyB Session — {session['createdAt']}",
        "",
        "## Study Note",
        session["note"],
        "",
        "## Quiz & Source Trace",
        "",
    ]
    for i, q in enumerate(session["questions"], start=1):
        lines.append(f"### {i}. {q['question']}")
        for idx, opt in enumerate(q["options"]):
            marker = "[x]" if idx == q["correctIndex"] else "[ ]"
            lines.append(f"- {marker} {opt}")
        lines.append(f'> **Source sentence:** "{q["sourceExcerpt"]}"')
        lines.append("")
    return "\n".join(lines)


def render_browser_mic_widget():
    """Renders an optional browser Web Speech API recorder with one-click copy."""
    components.html(
        """
        <div style="font-family: system-ui, sans-serif; background:#181d1f; border:1px solid #2a3234; border-radius:10px; padding:12px; color:#f2efe9;">
          <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
            <button id="recBtn" type="button" style="background:#e8b339; color:#101314; border:none; border-radius:8px; padding:8px 14px; font-weight:600; cursor:pointer;">
              🎙️ Start Browser Mic
            </button>
            <button id="copyBtn" type="button" style="background:transparent; color:#f2efe9; border:1px solid #2a3234; border-radius:8px; padding:8px 12px; cursor:pointer;">
              Copy Transcript
            </button>
            <span id="status" style="font-size:0.85rem; color:#9aa3a6;">Speak a note, then copy & paste below (or type directly offline).</span>
          </div>
          <div id="transcript" style="margin-top:8px; font-size:0.9rem; color:#f2efe9; min-height:20px;"></div>
        </div>
        <script>
          const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
          const recBtn = document.getElementById("recBtn");
          const copyBtn = document.getElementById("copyBtn");
          const statusEl = document.getElementById("status");
          const outEl = document.getElementById("transcript");
          let recognition = null;
          let listening = false;
          let fullText = "";

          if (!SpeechRecognition) {
            recBtn.disabled = true;
            recBtn.style.opacity = "0.5";
            statusEl.textContent = "Browser speech capture unavailable here — type or paste your note below.";
          } else {
            recognition = new SpeechRecognition();
            recognition.lang = "en-US";
            recognition.interimResults = true;
            recognition.continuous = true;

            recognition.onresult = (e) => {
              let interim = "";
              for (let i = e.resultIndex; i < e.results.length; i++) {
                const t = e.results[i][0].transcript;
                if (e.results[i].isFinal) fullText += t + " ";
                else interim += t;
              }
              outEl.textContent = (fullText + interim).trim();
            };

            recognition.onerror = (e) => {
              listening = false;
              recBtn.textContent = "🎙️ Start Browser Mic";
              statusEl.textContent = e.error === "network"
                ? "Offline — type your note in the box below."
                : "Mic notice: " + e.error;
            };

            recognition.onend = () => {
              listening = false;
              recBtn.textContent = "🎙️ Start Browser Mic";
            };
          }

          recBtn.onclick = () => {
            if (!recognition) return;
            if (listening) {
              recognition.stop();
              listening = false;
              recBtn.textContent = "🎙️ Start Browser Mic";
              statusEl.textContent = "Stopped. Click Copy Transcript and paste below.";
            } else {
              fullText = "";
              outEl.textContent = "";
              recognition.start();
              listening = true;
              recBtn.textContent = "⏹️ Stop Recording";
              statusEl.textContent = "Listening...";
            }
          };

          copyBtn.onclick = async () => {
            const text = outEl.textContent.trim();
            if (!text) return;
            try {
              await navigator.clipboard.writeText(text);
              statusEl.textContent = "Copied! Paste into the study note box below.";
            } catch {
              statusEl.textContent = "Select and copy the text above.";
            }
          };
        </script>
        """,
        height=105,
    )


def render_speak_button(question_text: str, key_suffix: str):
    safe_json = json.dumps(question_text)
    components.html(
        f"""
        <button id="spk_{key_suffix}" type="button"
          style="font-family:system-ui,sans-serif; background:#181d1f; color:#f2efe9; border:1px solid #2a3234; border-radius:8px; padding:7px 14px; font-size:0.85rem; cursor:pointer;">
          🔊 Read question aloud
        </button>
        <script>
          document.getElementById("spk_{key_suffix}").onclick = () => {{
            if ("speechSynthesis" in window) {{
              window.speechSynthesis.cancel();
              const u = new SpeechSynthesisUtterance({safe_json});
              window.speechSynthesis.speak(u);
            }}
          }};
        </script>
        """,
        height=44,
    )


# Initialize session state
defaults = {
    "step": "capture",
    "draft_note": "",
    "confirmed_note": "",
    "questions": [],
    "mode": "offline-local",
    "q_index": 0,
    "selected_option": None,
    "score": 0,
    "saved_sessions": [],
    "offline_only": False,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

api_key = get_anthropic_key()

# Header bar
col_title, col_mode, col_saved = st.columns([2.2, 1.3, 1.1])
with col_title:
    st.markdown("### Study<span style='color:#e8b339;'>B</span>", unsafe_allow_html=True)
    st.caption("Speak or type a note → get a source-traced quiz")
with col_mode:
    st.session_state.offline_only = st.toggle(
        "Offline Mode",
        value=st.session_state.offline_only,
        help="Force 100% local offline quiz generation without network calls",
    )
    effective_online = (not st.session_state.offline_only) and bool(api_key)
    st.caption("🟢 Online AI Ready" if effective_online else "🟡 Offline Local Engine")
with col_saved:
    saved_label = f"Saved ({len(st.session_state.saved_sessions)})"
    if st.button(saved_label, use_container_width=True):
        st.session_state.step = "capture" if st.session_state.step == "saved" else "saved"
        st.rerun()

st.divider()

# STEP 1: CAPTURE
if st.session_state.step == "capture":
    st.subheader("Say what you're studying. Hear it come back as a quiz.")
    st.write(
        "Record a note using the browser mic or type/paste your study text below. "
        "Every quiz question traces straight back to your exact words."
    )

    render_browser_mic_widget()

    note_input = st.text_area(
        "Your study note",
        value=st.session_state.draft_note,
        height=150,
        placeholder="Type, paste, or dictate your study notes here (works 100% offline)...",
    )
    st.session_state.draft_note = note_input

    c1, c2 = st.columns([1.2, 2])
    with c1:
        if st.button("Review this note", type="primary", disabled=not note_input.strip(), use_container_width=True):
            st.session_state.confirmed_note = note_input.strip()
            st.session_state.step = "review"
            st.rerun()
    with c2:
        if st.button("Use a sample note instead"):
            st.session_state.draft_note = SAMPLE_NOTE
            st.rerun()

# STEP 2: REVIEW
elif st.session_state.step == "review":
    st.subheader("Check your note")
    st.caption("Fix anything the mic got wrong — the quiz is built from exactly this text.")

    edited_note = st.text_area(
        "Edit transcript before generating quiz",
        value=st.session_state.confirmed_note,
        height=160,
    )

    c1, c2 = st.columns([1, 1.5])
    with c1:
        if st.button("Back", use_container_width=True):
            st.session_state.draft_note = edited_note
            st.session_state.step = "capture"
            st.rerun()
    with c2:
        if st.button("Generate quiz", type="primary", disabled=not edited_note.strip(), use_container_width=True):
            clean_note = edited_note.strip()
            st.session_state.confirmed_note = clean_note

            questions = None
            used_mode = "offline-local"

            if not st.session_state.offline_only and api_key:
                with st.spinner("Generating quiz with Online AI..."):
                    questions = generate_online_ai_quiz(clean_note, api_key, count=3)
                    if questions:
                        used_mode = "online-ai"

            if not questions:
                questions = build_offline_quiz(clean_note, count=3)
                used_mode = "offline-local"

            st.session_state.questions = questions
            st.session_state.mode = used_mode
            st.session_state.q_index = 0
            st.session_state.selected_option = None
            st.session_state.score = 0

            session_entry = {
                "id": str(int(time.time() * 1000)),
                "createdAt": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "note": clean_note,
                "questions": questions,
                "mode": used_mode,
                "lastScore": None,
            }
            st.session_state.saved_sessions.insert(0, session_entry)
            st.session_state.step = "quiz"
            st.rerun()

# STEP 3: QUIZ
elif st.session_state.step == "quiz":
    questions = st.session_state.questions
    idx = st.session_state.q_index

    if idx >= len(questions):
        st.subheader(f"🎉 {st.session_state.score} / {len(questions)} correct")
        st.write("Nice work — StudyB built every question straight from your note.")

        if st.session_state.saved_sessions:
            st.session_state.saved_sessions[0]["lastScore"] = st.session_state.score
            md_content = export_session_markdown(st.session_state.saved_sessions[0])
        else:
            md_content = ""

        c1, c2 = st.columns(2)
        with c1:
            if st.button("Study another note", type="primary", use_container_width=True):
                st.session_state.draft_note = ""
                st.session_state.confirmed_note = ""
                st.session_state.questions = []
                st.session_state.step = "capture"
                st.rerun()
        with c2:
            st.download_button(
                "Export study sheet (.md)",
                data=md_content,
                file_name="studyb-quiz.md",
                mime="text/markdown",
                use_container_width=True,
            )
    else:
        current = questions[idx]
        mode_label = "Online AI mode" if st.session_state.mode == "online-ai" else "Offline local engine"
        st.markdown(
            f"<div style='display:flex; justify-content:space-between; align-items:center;'>"
            f"<span style='color:#9aa3a6;'>Question {idx + 1} of {len(questions)}</span>"
            f"<span class='badge'>{mode_label}</span>"
            f"</div>",
            unsafe_allow_html=True,
        )

        st.markdown(f"#### {current['question']}")
        render_speak_button(current["question"], f"{idx}")

        selected = st.session_state.selected_option
        for opt_i, option in enumerate(current["options"]):
            is_correct = opt_i == current["correctIndex"]
            prefix = ""
            if selected is not None:
                if is_correct:
                    prefix = "✅ "
                elif opt_i == selected:
                    prefix = "❌ "

            if st.button(
                f"{prefix}{option}",
                key=f"opt_{idx}_{opt_i}",
                disabled=(selected is not None),
                use_container_width=True,
            ):
                st.session_state.selected_option = opt_i
                if is_correct:
                    st.session_state.score += 1
                st.rerun()

        if selected is not None:
            st.markdown(
                f"<div class='source-box'>"
                f"<div style='font-size:0.75rem; text-transform:uppercase; color:#9aa3a6;'>From your note</div>"
                f"<div style='margin-top:4px; font-size:0.95rem;'>"{current['sourceExcerpt']}"</div>"
                f"</div>",
                unsafe_allow_html=True,
            )
            st.write("")
            next_label = "See results" if idx == len(questions) - 1 else "Next question"
            if st.button(next_label, type="primary"):
                st.session_state.selected_option = None
                st.session_state.q_index += 1
                st.rerun()

# STEP 4: SAVED SESSIONS
elif st.session_state.step == "saved":
    c1, c2 = st.columns([3, 1])
    with c1:
        st.subheader("Saved Study Sessions")
        st.caption("Retake any quiz generated during this session.")
    with c2:
        if st.button("Back", use_container_width=True):
            st.session_state.step = "capture"
            st.rerun()

    if not st.session_state.saved_sessions:
        st.info("No saved sessions yet. Record or type a note to generate your first quiz.")
    else:
        for s_idx, sess in enumerate(st.session_state.saved_sessions):
            with st.container(border=True):
                preview = sess["note"][:110] + ("..." if len(sess["note"]) > 110 else "")
                st.markdown(f"**{preview}**")
                score_txt = (
                    f" • Last score: {sess['lastScore']}/{len(sess['questions'])}"
                    if sess.get("lastScore") is not None
                    else ""
                )
                st.caption(f"{sess['createdAt']} • {len(sess['questions'])} questions{score_txt}")
                b1, b2 = st.columns([1, 1])
                with b1:
                    if st.button("Retake", key=f"retake_{sess['id']}_{s_idx}"):
                        st.session_state.confirmed_note = sess["note"]
                        st.session_state.questions = sess["questions"]
                        st.session_state.mode = sess["mode"]
                        st.session_state.q_index = 0
                        st.session_state.selected_option = None
                        st.session_state.score = 0
                        st.session_state.step = "quiz"
                        st.rerun()
                with b2:
                    if st.button("Delete", key=f"del_{sess['id']}_{s_idx}"):
                        st.session_state.saved_sessions.pop(s_idx)
                        st.rerun()
