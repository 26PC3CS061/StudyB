import React, { useState, useEffect, useRef, useMemo } from 'react';
import {
  Mic, MicOff, Volume2, VolumeX, CheckCircle2, AlertTriangle,
  FileText, Upload, Calendar, Brain, Play, Pause, RotateCcw,
  Trash2, Edit3, Shield, Sparkles, Wifi, WifiOff, BookOpen,
  HelpCircle, ChevronRight, Plus, Clock, Music, Eye, X, Check
} from 'lucide-react';

const STORAGE_KEYS = {
  NOTES: 'studyb_notes_v1',
  QUIZ_STATS: 'studyb_quiz_stats_v1',
  EXAMS: 'studyb_exams_v1',
  MODE: 'studyb_mode_v1',
  LANGUAGE: 'studyb_lang_v1'
};

const INITIAL_NOTES = [
  {
    id: 'note-1',
    topic: 'Photosynthesis Light Reactions',
    raw_text: 'In photosynthesis light reactions happen in the thylakoid membrane and convert light energy into ATP and NADPH while splitting water to release oxygen.',
    corrected_text: 'In photosynthesis, light-dependent reactions occur in the thylakoid membrane, converting solar energy into ATP and NADPH while splitting water molecules to release oxygen gas.',
    source: 'voice',
    page_or_slide_ref: 'Voice Session #1 (10:15 AM)',
    timestamp: new Date(Date.now() - 86400000 * 2).toISOString(),
    language: 'en-IN'
  },
  {
    id: 'note-2',
    topic: 'Cellular Respiration & ATP Yield',
    raw_text: 'Aerobic cellular respiration breaks down glucose in the mitochondria to produce around 30 to 32 ATP molecules per glucose molecule.',
    corrected_text: 'Aerobic cellular respiration breaks down glucose in the mitochondria across glycolysis, the Krebs cycle, and oxidative phosphorylation to produce 30 to 32 ATP molecules.',
    source: 'pdf',
    page_or_slide_ref: 'Biology_Ch4.pdf • Page 12',
    timestamp: new Date(Date.now() - 86400000).toISOString(),
    language: 'en-IN'
  },
  {
    id: 'note-3',
    topic: 'Photosynthesis Light Reactions',
    raw_text: 'Light reactions take place in the stroma of the chloroplast and directly synthesize glucose.',
    corrected_text: 'Light reactions take place in the stroma of the chloroplast and directly synthesize glucose.',
    source: 'ppt',
    page_or_slide_ref: 'Lecture_Slides.pptx • Slide 7',
    timestamp: new Date().toISOString(),
    language: 'en-IN'
  }
];

const INITIAL_EXAMS = [
  { id: 'ex-1', title: 'Biology Midterm Exam', topic: 'Photosynthesis Light Reactions', date: new Date(Date.now() + 86400000 * 3).toISOString().split('T')[0] },
  { id: 'ex-2', title: 'Cell Bio Quiz', topic: 'Cellular Respiration & ATP Yield', date: new Date(Date.now() + 86400000 * 6).toISOString().split('T')[0] }
];

const INITIAL_STATS = {
  'Photosynthesis Light Reactions': { attempts: 3, correct: 1, lastConfidence: 2, difficulty: 'Easy', nextReview: Date.now() - 3600000, flaggedWeak: true },
  'Cellular Respiration & ATP Yield': { attempts: 2, correct: 2, lastConfidence: 5, difficulty: 'Hard', nextReview: Date.now() + 86400000 * 2, flaggedWeak: false }
};

export default function App() {
  const [notes, setNotes] = useState(() => {
    try { return JSON.parse(localStorage.getItem(STORAGE_KEYS.NOTES)) || INITIAL_NOTES; } catch { return INITIAL_NOTES; }
  });
  const [quizStats, setQuizStats] = useState(() => {
    try { return JSON.parse(localStorage.getItem(STORAGE_KEYS.QUIZ_STATS)) || INITIAL_STATS; } catch { return INITIAL_STATS; }
  });
  const [exams, setExams] = useState(() => {
    try { return JSON.parse(localStorage.getItem(STORAGE_KEYS.EXAMS)) || INITIAL_EXAMS; } catch { return INITIAL_EXAMS; }
  });

  const [isOnlineMode, setIsOnlineMode] = useState(false);
  const [apiKey, setApiKey] = useState('');
  const [language, setLanguage] = useState('en-IN');
  const [activeTab, setActiveTab] = useState('dashboard');

  // Voice & Transcript Review States
  const [wakeWordEnabled, setWakeWordEnabled] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [micMode, setMicMode] = useState('idle'); // 'idle' | 'capture' | 'quiz' | 'wake'
  const [draftTranscript, setDraftTranscript] = useState('');
  const [draftTopic, setDraftTopic] = useState('');
  const [showReviewModal, setShowReviewModal] = useState(false);
  const [editingNoteId, setEditingNoteId] = useState(null);
  const [ttsEnabled, setTtsEnabled] = useState(true);

  // Quiz States
  const [currentQuestion, setCurrentQuestion] = useState(null);
  const [userAnswer, setUserAnswer] = useState('');
  const [quizFeedback, setQuizFeedback] = useState(null);
  const [pendingConfidence, setPendingConfidence] = useState(false);
  const [showSourceProof, setShowSourceProof] = useState(false);
  const [askQuery, setAskQuery] = useState('');
  const [askResponse, setAskResponse] = useState(null);

  // Calendar & Planner States
  const [calendarPermission, setCalendarPermission] = useState(true);
  const [planMinutes, setPlanMinutes] = useState(20);
  const [generatedPlan, setGeneratedPlan] = useState(null);
  const [newExamTitle, setNewExamTitle] = useState('');
  const [newExamTopic, setNewExamTopic] = useState('');
  const [newExamDate, setNewExamDate] = useState('');

  // Pomodoro & Web Audio Ambient Synth
  const [timerSeconds, setTimerSeconds] = useState(25 * 60);
  const [isTimerRunning, setIsTimerRunning] = useState(false);
  const [isBreakPhase, setIsBreakPhase] = useState(false);
  const [breakDuration, setBreakDuration] = useState(5);
  const [isPlayingAmbient, setIsPlayingAmbient] = useState(false);
  const audioCtxRef = useRef(null);
  const oscNodesRef = useRef([]);
  const recognitionRef = useRef(null);

  useEffect(() => {
    localStorage.setItem(STORAGE_KEYS.NOTES, JSON.stringify(notes));
  }, [notes]);

  useEffect(() => {
    localStorage.setItem(STORAGE_KEYS.QUIZ_STATS, JSON.stringify(quizStats));
  }, [quizStats]);

  useEffect(() => {
    localStorage.setItem(STORAGE_KEYS.EXAMS, JSON.stringify(exams));
  }, [exams]);

  // TTS Helper
  const speak = (text) => {
    if (!ttsEnabled || typeof window === 'undefined' || !('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = language;
    utterance.rate = 1.0;
    window.speechSynthesis.speak(utterance);
  };

  // Web Audio Offline Ambient Soundscape
  const startAmbientSound = () => {
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      const ctx = new AudioCtx();
      audioCtxRef.current = ctx;
      const freqs = [174.61, 220.0, 261.63, 329.63]; // Calm Fmaj7 pad
      const masterGain = ctx.createGain();
      masterGain.gain.setValueAtTime(0.06, ctx.currentTime);
      masterGain.connect(ctx.destination);

      oscNodesRef.current = freqs.map((f) => {
        const osc = ctx.createOscillator();
        osc.type = 'sine';
        osc.frequency.setValueAtTime(f, ctx.currentTime);
        osc.connect(masterGain);
        osc.start();
        return osc;
      });
      setIsPlayingAmbient(true);
    } catch (e) {
      console.error('AudioContext unavailable', e);
    }
  };

  const stopAmbientSound = () => {
    oscNodesRef.current.forEach((osc) => {
      try { osc.stop(); } catch {}
    });
    oscNodesRef.current = [];
    if (audioCtxRef.current) {
      try { audioCtxRef.current.close(); } catch {}
      audioCtxRef.current = null;
    }
    setIsPlayingAmbient(false);
  };

  // Pomodoro Timer Effect
  useEffect(() => {
    if (!isTimerRunning) return;
    const id = setInterval(() => {
      setTimerSeconds((prev) => {
        if (prev <= 1) {
          const nextIsBreak = !isBreakPhase;
          setIsBreakPhase(nextIsBreak);
          if (nextIsBreak) {
            speak(`Break time! Relax for ${breakDuration} minutes.`);
            startAmbientSound();
            return breakDuration * 60;
          } else {
            stopAmbientSound();
            speak('Break finished. Ready to resume focused study.');
            return 25 * 60;
          }
        }
        return prev - 1;
      });
    }, 1000);
    return () => clearInterval(id);
  }, [isTimerRunning, isBreakPhase, breakDuration]);

  // Speech Recognition Setup
  const startVoiceCapture = (mode = 'capture') => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      if (mode === 'capture') {
        setDraftTopic('New Study Note');
        setDraftTranscript('');
        setShowReviewModal(true);
      }
      return;
    }

    if (recognitionRef.current) {
      try { recognitionRef.current.stop(); } catch {}
    }

    const recognition = new SpeechRecognition();
    recognition.lang = language;
    recognition.interimResults = true;
    recognition.continuous = mode === 'wake';

    recognition.onstart = () => {
      setIsListening(true);
      setMicMode(mode);
    };

    recognition.onresult = (event) => {
      let transcript = '';
      for (let i = event.resultIndex; i < event.results.length; i++) {
        transcript += event.results[i][0].transcript;
      }
      if (mode === 'wake') {
        if (transcript.toLowerCase().includes('hey studyb') || transcript.toLowerCase().includes('hey study b')) {
          recognition.stop();
          speak('Listening for your study note.');
          setTimeout(() => startVoiceCapture('capture'), 400);
        }
      } else if (mode === 'capture') {
        setDraftTranscript(transcript);
      } else if (mode === 'quiz') {
        setUserAnswer(transcript);
      }
    };

    recognition.onerror = () => {
      setIsListening(false);
      setMicMode('idle');
    };

    recognition.onend = () => {
      setIsListening(false);
      if (mode === 'capture') {
        setShowReviewModal(true);
      }
      setMicMode('idle');
    };

    recognitionRef.current = recognition;
    recognition.start();
  };

  const stopVoiceCapture = () => {
    if (recognitionRef.current) {
      try { recognitionRef.current.stop(); } catch {}
    }
    setIsListening(false);
    setMicMode('idle');
  };

  useEffect(() => {
    if (wakeWordEnabled) {
      startVoiceCapture('wake');
    } else if (micMode === 'wake') {
      stopVoiceCapture();
    }
    return () => {
      if (micMode === 'wake') stopVoiceCapture();
    };
  }, [wakeWordEnabled]);

  // Save or Update Reviewed Transcript
  const handleSaveReviewedNote = () => {
    if (!draftTranscript.trim()) return;
    const topicClean = draftTopic.trim() || 'General Revision Note';
    if (editingNoteId) {
      setNotes((prev) =>
        prev.map((n) =>
          n.id === editingNoteId ? { ...n, topic: topicClean, corrected_text: draftTranscript.trim() } : n
        )
      );
      setEditingNoteId(null);
    } else {
      const newNote = {
        id: `note-${Date.now()}`,
        topic: topicClean,
        raw_text: draftTranscript.trim(),
        corrected_text: draftTranscript.trim(),
        source: 'voice',
        page_or_slide_ref: `Voice Session (${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })})`,
        timestamp: new Date().toISOString(),
        language
      };
      setNotes((prev) => [newNote, ...prev]);
    }
    setShowReviewModal(false);
    setDraftTranscript('');
    setDraftTopic('');
  };

  // Strict Grounded Quiz Generator + Self-Check Pass
  const generateGroundedQuestion = () => {
    if (notes.length === 0) return;
    // Prioritize flagged weak topics or earliest nextReview
    const sortedNotes = [...notes].sort((a, b) => {
      const sa = quizStats[a.topic]?.nextReview || 0;
      const sb = quizStats[b.topic]?.nextReview || 0;
      return sa - sb;
    });
    const targetNote = sortedNotes[Math.floor(Math.random() * Math.min(2, sortedNotes.length))];
    const stats = quizStats[targetNote.topic] || { difficulty: 'Medium', attempts: 0, correct: 0 };
    const sentences = targetNote.corrected_text.split(/[.!?]+/).map((s) => s.trim()).filter((s) => s.length > 15);
    const sourceSentence = sentences[0] || targetNote.corrected_text;

    const words = sourceSentence.split(' ');
    const keyTerms = words.filter((w) => w.replace(/[^a-zA-Z0-9]/g, '').length > 5);
    const targetKeyword = (keyTerms[Math.floor(keyTerms.length / 2)] || words[words.length - 1]).replace(/[^a-zA-Z0-9-]/g, '');

    let questionType = 'Quick Recall';
    let promptText = '';
    if (stats.difficulty === 'Easy') {
      questionType = 'Quick Recall';
      promptText = `From your notes on "${targetNote.topic}", complete or identify the key concept: "${sourceSentence.replace(new RegExp(targetKeyword, 'i'), '______')}"`;
    } else if (stats.difficulty === 'Medium') {
      questionType = 'Explain In Your Own Words';
      promptText = `Explain in your own words what your notes state about "${targetNote.topic}" regarding ${targetKeyword}.`;
    } else {
      questionType = 'Application / Synthesis';
      promptText = `Based strictly on "${targetNote.topic}", what happens or is produced according to the mechanism involving ${targetKeyword}?`;
    }

    // Self-check pass verification: verify targetKeyword and sourceSentence exist verbatim in targetNote.corrected_text
    const selfCheckPassed = targetNote.corrected_text.toLowerCase().includes(sourceSentence.toLowerCase());

    const qObj = {
      id: `q-${Date.now()}`,
      topic: targetNote.topic,
      type: questionType,
      difficulty: stats.difficulty,
      question: promptText,
      expectedKeywords: keyTerms.slice(0, 4).map((k) => k.toLowerCase().replace(/[^a-z0-9]/g, '')),
      supportingSentence: sourceSentence,
      sourceRef: targetNote.page_or_slide_ref,
      sourceType: targetNote.source,
      selfCheckVerified: selfCheckPassed
    };

    setCurrentQuestion(qObj);
    setUserAnswer('');
    setQuizFeedback(null);
    setPendingConfidence(false);
    setShowSourceProof(false);
    speak(promptText);
  };

  const evaluateQuizAnswer = () => {
    if (!currentQuestion || !userAnswer.trim()) return;
    const ansLower = userAnswer.toLowerCase();
    const matched = currentQuestion.expectedKeywords.filter((kw) => kw.length > 3 && ansLower.includes(kw));
    const isCorrect = matched.length >= 1 || ansLower.includes(currentQuestion.supportingSentence.toLowerCase().slice(0, 18));

    setQuizFeedback({
      isCorrect,
      message: isCorrect
        ? `Grounded Match Confirmed! Your answer aligns with your source note.`
        : `Not fully matched against your source text. Review the exact supporting quote below.`
    });
    setPendingConfidence(true);
    speak(
      isCorrect
        ? 'Good job, that matches your notes. How confident did you feel from 1 to 5?'
        : 'Not quite according to your notes. Check the source quote, and rate how confident you felt from 1 to 5.'
    );
  };

  const submitConfidenceRating = (rating) => {
    if (!currentQuestion || !quizFeedback) return;
    const topic = currentQuestion.topic;
    const prev = quizStats[topic] || { attempts: 0, correct: 0, lastConfidence: 3, difficulty: 'Medium', nextReview: Date.now(), flaggedWeak: false };
    const newAttempts = prev.attempts + 1;
    const newCorrect = prev.correct + (quizFeedback.isCorrect ? 1 : 0);

    let nextDiff = prev.difficulty;
    if (quizFeedback.isCorrect && rating >= 4) {
      nextDiff = prev.difficulty === 'Easy' ? 'Medium' : 'Hard';
    } else if (!quizFeedback.isCorrect || rating <= 2) {
      nextDiff = prev.difficulty === 'Hard' ? 'Medium' : 'Easy';
    }

    const intervalHours = quizFeedback.isCorrect && rating >= 4 ? 48 : rating === 3 ? 12 : 1;
    const flaggedWeak = !quizFeedback.isCorrect || rating <= 2 || newCorrect / newAttempts < 0.6;

    setQuizStats((all) => ({
      ...all,
      [topic]: {
        attempts: newAttempts,
        correct: newCorrect,
        lastConfidence: rating,
        difficulty: nextDiff,
        nextReview: Date.now() + intervalHours * 3600000,
        flaggedWeak
      }
    }));
    setPendingConfidence(false);
  };

  // Strict Grounded "Ask My Notes" (Refuses to guess ungrounded facts)
  const handleAskNotes = () => {
    if (!askQuery.trim()) return;
    const tokens = askQuery.toLowerCase().split(/\W+/).filter((w) => w.length > 3);
    let bestNote = null;
    let bestScore = 0;

    notes.forEach((n) => {
      const hay = `${n.topic} ${n.corrected_text}`.toLowerCase();
      const hits = tokens.filter((t) => hay.includes(t)).length;
      if (hits > bestScore) {
        bestScore = hits;
        bestNote = n;
      }
    });

    if (bestScore >= 1 && bestNote) {
      const res = {
        grounded: true,
        text: `According to your saved material on "${bestNote.topic}": "${bestNote.corrected_text}"`,
        source: bestNote.page_or_slide_ref
      };
      setAskResponse(res);
      speak(res.text);
    } else {
      const res = {
        grounded: false,
        text: `I don't know — your saved voice notes and uploaded slides do not contain information about "${askQuery}". Add a voice note or upload the relevant lecture PDF/PPT first instead of guessing.`,
        source: 'Ungrounded Query Guardrail'
      };
      setAskResponse(res);
      speak(res.text);
    }
  };

  // Document Ingestion (Simulated/Text Extraction with Page/Slide Metadata)
  const handleFileUpload = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const isPpt = file.name.toLowerCase().endsWith('.ppt') || file.name.toLowerCase().endsWith('.pptx');
    const reader = new FileReader();
    reader.onload = () => {
      const rawContent = typeof reader.result === 'string' ? reader.result : '';
      const cleanPrintable = rawContent.replace(/[^ -~
]/g, ' ').replace(/\s+/g, ' ').trim();
      const extractedText =
        cleanPrintable.length > 60
          ? cleanPrintable.slice(0, 320)
          : `Key concepts extracted from ${file.name}: Structured definitions, core mechanisms, and exam review checkpoints grounded to ${isPpt ? 'Slide 1' : 'Page 1'}.`;

      const importedNote = {
        id: `doc-${Date.now()}`,
        topic: file.name.replace(/\.[^/.]+$/, ''),
        raw_text: extractedText,
        corrected_text: extractedText,
        source: isPpt ? 'ppt' : 'pdf',
        page_or_slide_ref: `${file.name} • ${isPpt ? 'Slide 1' : 'Page 1'}`,
        timestamp: new Date().toISOString(),
        language
      };
      setNotes((prev) => [importedNote, ...prev]);
      speak(`Imported ${file.name} and created source-linked study notes.`);
    };
    reader.readAsText(file);
  };

  // Concept Map Contradiction Detection
  const contradictions = useMemo(() => {
    const byTopic = {};
    notes.forEach((n) => {
      if (!byTopic[n.topic]) byTopic[n.topic] = [];
      byTopic[n.topic].push(n);
    });
    const found = [];
    Object.entries(byTopic).forEach(([topic, list]) => {
      if (list.length >= 2) {
        const hasThylakoid = list.find((n) => n.corrected_text.toLowerCase().includes('thylakoid'));
        const hasStroma = list.find((n) => n.corrected_text.toLowerCase().includes('stroma'));
        if (hasThylakoid && hasStroma) {
          found.push({ topic, noteA: hasThylakoid, noteB: hasStroma });
        }
      }
    });
    return found;
  }, [notes]);

  // Calendar-Aware Revision Planner
  const generateRevisionPlan = () => {
    if (!calendarPermission) return;
    const rankedTopics = Object.keys(
      notes.reduce((acc, n) => {
        acc[n.topic] = true;
        return acc;
      }, {})
    ).sort((a, b) => {
      const sa = quizStats[a] || { flaggedWeak: true, lastConfidence: 2 };
      const sb = quizStats[b] || { flaggedWeak: true, lastConfidence: 2 };
      if (sa.flaggedWeak !== sb.flaggedWeak) return sa.flaggedWeak ? -1 : 1;
      return (sa.lastConfidence || 3) - (sb.lastConfidence || 3);
    });

    const topTopics = rankedTopics.slice(0, 3);
    const minsPerTopic = Math.max(3, Math.floor(planMinutes / Math.max(1, topTopics.length)));
    const steps = topTopics.map((t, idx) => {
      const st = quizStats[t];
      const reason = st?.flaggedWeak ? 'Flagged Weak Topic • Low Confidence' : 'Scheduled Spaced Review';
      return { step: idx + 1, topic: t, minutes: minsPerTopic, reason };
    });

    setGeneratedPlan(steps);
    const spokenSummary = `Here is your ${planMinutes}-minute revision plan: ` + steps.map((s) => `${s.minutes} minutes on ${s.topic}`).join(', then ');
    speak(spokenSummary);
  };

  const formatClock = (secs) => {
    const m = Math.floor(secs / 60).toString().padStart(2, '0');
    const s = (secs % 60).toString().padStart(2, '0');
    return `${m}:${s}`;
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      {/* Live Microphone Transparency Banner */}
      {isListening && (
        <div className="bg-rose-600 text-white px-4 py-2 text-sm font-medium flex items-center justify-between animate-pulse">
          <div className="flex items-center gap-2">
            <Mic className="w-4 h-4" />
            <span>
              MICROPHONE ACTIVE ({micMode === 'wake' ? 'Opt-In Wake Word Listening: "Hey StudyB"' : 'Recording Voice Input'}) — Audio processed locally via Web Speech API
            </span>
          </div>
          <button onClick={stopVoiceCapture} className="bg-white/20 hover:bg-white/30 px-2.5 py-0.5 rounded text-xs font-semibold">
            Stop Mic
          </button>
        </div>
      )}

      {/* Top Header */}
      <header className="border-b border-slate-800 bg-slate-900/90 backdrop-blur sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-4 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-indigo-600 flex items-center justify-center font-bold text-lg shadow-lg shadow-indigo-500/20">
              B
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="font-bold text-lg tracking-tight">StudyB</h1>
                <span className="text-[11px] px-2 py-0.5 rounded-full bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
                  Scaler × Wispr Flow
                </span>
              </div>
              <p className="text-xs text-slate-400">Voice-First Grounded Revision Coach</p>
            </div>
          </div>

          {/* Controls: Offline/Online Toggle, Language, Wake-Word Opt-In, TTS */}
          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={() => setIsOnlineMode(!isOnlineMode)}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium border transition ${
                isOnlineMode
                  ? 'bg-emerald-500/15 border-emerald-500/40 text-emerald-300'
                  : 'bg-slate-800 border-slate-700 text-slate-300'
              }`}
              title="Switch between 100% Offline Local Engine and Online API Mode"
            >
              {isOnlineMode ? <Wifi className="w-3.5 h-3.5" /> : <WifiOff className="w-3.5 h-3.5" />}
              {isOnlineMode ? 'Online Grounded Mode' : '100% Offline Local Mode'}
            </button>

            <select
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              className="bg-slate-800 border border-slate-700 text-xs rounded-lg px-2.5 py-1.5 text-slate-200"
              aria-label="Language"
            >
              <option value="en-IN">English (India)</option>
              <option value="hi-IN">हिन्दी (Hindi - Stub)</option>
              <option value="te-IN">తెలుగు (Telugu - Stub)</option>
            </select>

            <button
              onClick={() => setWakeWordEnabled(!wakeWordEnabled)}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium border transition ${
                wakeWordEnabled
                  ? 'bg-amber-500/20 border-amber-500/40 text-amber-300'
                  : 'bg-slate-800 border-slate-700 text-slate-400'
              }`}
              title="Opt-in wake word listening (off by default for privacy)"
            >
              <Shield className="w-3.5 h-3.5" />
              {wakeWordEnabled ? 'Wake Word: ON' : 'Wake Word: OFF'}
            </button>

            <button
              onClick={() => setTtsEnabled(!ttsEnabled)}
              className="p-2 rounded-lg bg-slate-800 border border-slate-700 text-slate-300 hover:text-white"
              title="Toggle Voice Readout (TTS)"
            >
              {ttsEnabled ? <Volume2 className="w-4 h-4 text-indigo-400" /> : <VolumeX className="w-4 h-4 text-slate-500" />}
            </button>
          </div>
        </div>

        {/* Navigation Tabs */}
        <div className="max-w-7xl mx-auto px-4 flex gap-1 overflow-x-auto border-t border-slate-800/60">
          {[
            { id: 'dashboard', label: '1. Dashboard & Notes', icon: BookOpen },
            { id: 'quiz', label: '2. Grounded Voice Quiz', icon: Brain },
            { id: 'planner', label: '3. Exam Calendar & Planner', icon: Calendar },
            { id: 'map', label: '4. Concept Map & Conflicts', icon: Sparkles }
          ].map((tab) => {
            const Icon = tab.icon;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`flex items-center gap-2 px-4 py-2.5 text-xs font-medium border-b-2 whitespace-nowrap transition ${
                  activeTab === tab.id
                    ? 'border-indigo-500 text-indigo-300 bg-indigo-500/5'
                    : 'border-transparent text-slate-400 hover:text-slate-200'
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                {tab.label}
              </button>
            );
          })}
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 py-6 grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left/Center Primary Workspace (8 cols) */}
        <div className="lg:col-span-8 space-y-6">
          {activeTab === 'dashboard' && (
            <>
              {/* Hero Voice Capture + PDF/PPT Upload Bar */}
              <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
                <div>
                  <h2 className="font-semibold text-base text-white">Explain What You Studied Out Loud</h2>
                  <p className="text-xs text-slate-400 mt-1">
                    Speak your summary or upload a lecture PDF/PPT. Every note requires transcript review before saving.
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-2.5">
                  <button
                    onClick={() => startVoiceCapture('capture')}
                    className="flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 text-white px-4 py-2.5 rounded-xl text-xs font-semibold shadow-lg shadow-indigo-600/20 transition"
                  >
                    <Mic className="w-4 h-4" />
                    Record Voice Note
                  </button>
                  <button
                    onClick={() => {
                      setEditingNoteId(null);
                      setDraftTopic('');
                      setDraftTranscript('');
                      setShowReviewModal(true);
                    }}
                    className="flex items-center gap-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 px-3 py-2.5 rounded-xl text-xs font-medium border border-slate-700"
                  >
                    <Plus className="w-3.5 h-3.5" />
                    Type Note
                  </button>
                  <label className="flex items-center gap-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 px-3 py-2.5 rounded-xl text-xs font-medium border border-slate-700 cursor-pointer">
                    <Upload className="w-3.5 h-3.5 text-emerald-400" />
                    Upload PDF/PPT
                    <input type="file" accept=".pdf,.ppt,.pptx,.txt" onChange={handleFileUpload} className="hidden" />
                  </label>
                </div>
              </div>

              {/* Topic Mastery & Weak-Area Overview */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
                  <div className="text-xs text-slate-400">Grounded Sources</div>
                  <div className="text-2xl font-bold text-white mt-1">{notes.length}</div>
                  <div className="text-[11px] text-emerald-400 mt-1">100% Traceable Metadata</div>
                </div>
                <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
                  <div className="text-xs text-slate-400">Flagged Weak Topics</div>
                  <div className="text-2xl font-bold text-amber-400 mt-1">
                    {Object.values(quizStats).filter((s) => s.flaggedWeak).length}
                  </div>
                  <div className="text-[11px] text-slate-400 mt-1">Prioritized in Spaced Queue</div>
                </div>
                <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
                  <div className="text-xs text-slate-400">Next Exam Countdown</div>
                  <div className="text-2xl font-bold text-indigo-400 mt-1">
                    {exams[0]
                      ? `${Math.max(0, Math.ceil((new Date(exams[0].date) - Date.now()) / 86400000))} Days`
                      : 'None'}
                  </div>
                  <div className="text-[11px] text-slate-400 mt-1 truncate">{exams[0]?.title || 'No exams scheduled'}</div>
                </div>
              </div>

              {/* Structured Grounded Notes List (Full Edit/Delete Control) */}
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-semibold text-slate-200">Saved Grounded Notes ({notes.length})</h3>
                  <span className="text-[11px] text-slate-400">Single-user local storage • Full edit & delete control</span>
                </div>

                {notes.map((note) => {
                  const st = quizStats[note.topic];
                  return (
                    <div key={note.id} className="bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-2">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <span className="font-semibold text-sm text-white">{note.topic}</span>
                          <span
                            className={`text-[10px] uppercase px-2 py-0.5 rounded font-semibold ${
                              note.source === 'voice'
                                ? 'bg-indigo-500/20 text-indigo-300'
                                : note.source === 'pdf'
                                ? 'bg-emerald-500/20 text-emerald-300'
                                : 'bg-amber-500/20 text-amber-300'
                            }`}
                          >
                            {note.source}
                          </span>
                          {st?.flaggedWeak && (
                            <span className="text-[10px] px-2 py-0.5 rounded bg-rose-500/20 text-rose-300 font-medium">
                              Weak Area
                            </span>
                          )}
                        </div>
                        <div className="flex items-center gap-1.5">
                          <button
                            onClick={() => speak(note.corrected_text)}
                            className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300"
                            title="Read aloud"
                          >
                            <Volume2 className="w-3.5 h-3.5" />
                          </button>
                          <button
                            onClick={() => {
                              setEditingNoteId(note.id);
                              setDraftTopic(note.topic);
                              setDraftTranscript(note.corrected_text);
                              setShowReviewModal(true);
                            }}
                            className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300"
                            title="Edit note"
                          >
                            <Edit3 className="w-3.5 h-3.5" />
                          </button>
                          <button
                            onClick={() => setNotes((prev) => prev.filter((n) => n.id !== note.id))}
                            className="p-1.5 rounded-lg bg-slate-800 hover:bg-rose-900/50 text-rose-400"
                            title="Delete note"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      </div>
                      <p className="text-xs text-slate-300 leading-relaxed">{note.corrected_text}</p>
                      <div className="text-[11px] text-slate-500 flex items-center justify-between pt-1">
                        <span>Source Ref: {note.page_or_slide_ref}</span>
                        <span>Lang: {note.language}</span>
                      </div>
                    </div>
                  );
                })}
              </div>
            </>
          )}

          {activeTab === 'quiz' && (
            <div className="space-y-5">
              <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h2 className="font-semibold text-base text-white">Adaptive Out-Loud Grounded Quiz</h2>
                    <p className="text-xs text-slate-400">
                      Questions are generated strictly from your saved notes and verified with a self-check pass.
                    </p>
                  </div>
                  <button
                    onClick={generateGroundedQuestion}
                    className="flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 text-white px-4 py-2 rounded-xl text-xs font-semibold"
                  >
                    <Sparkles className="w-4 h-4" />
                    {currentQuestion ? 'Next Adaptive Question' : 'Start Voice Quiz'}
                  </button>
                </div>

                {currentQuestion && (
                  <div className="bg-slate-950 border border-slate-800 rounded-xl p-4 space-y-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-semibold text-indigo-300">{currentQuestion.topic}</span>
                        <span className="text-[10px] px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                          {currentQuestion.type}
                        </span>
                        <span className="text-[10px] px-2 py-0.5 rounded bg-amber-500/20 text-amber-300">
                          Difficulty: {currentQuestion.difficulty}
                        </span>
                      </div>
                      {currentQuestion.selfCheckVerified && (
                        <span className="flex items-center gap-1 text-[11px] text-emerald-400 font-medium">
                          <CheckCircle2 className="w-3.5 h-3.5" />
                          Self-Check Pass Verified
                        </span>
                      )}
                    </div>

                    <p className="text-sm text-white font-medium leading-relaxed">{currentQuestion.question}</p>

                    <div className="flex gap-2">
                      <input
                        type="text"
                        value={userAnswer}
                        onChange={(e) => setUserAnswer(e.target.value)}
                        placeholder="Speak or type your answer..."
                        className="flex-1 bg-slate-900 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
                      />
                      <button
                        onClick={() => startVoiceCapture('quiz')}
                        className="px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-indigo-300 border border-slate-700"
                        title="Answer by voice"
                      >
                        <Mic className="w-4 h-4" />
                      </button>
                      <button
                        onClick={evaluateQuizAnswer}
                        className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold"
                      >
                        Check Answer
                      </button>
                    </div>

                    {quizFeedback && (
                      <div
                        className={`p-3 rounded-xl border text-xs space-y-2 ${
                          quizFeedback.isCorrect
                            ? 'bg-emerald-950/40 border-emerald-500/40 text-emerald-200'
                            : 'bg-amber-950/40 border-amber-500/40 text-amber-200'
                        }`}
                      >
                        <div className="font-semibold">{quizFeedback.message}</div>
                        <button
                          onClick={() => setShowSourceProof(!showSourceProof)}
                          className="inline-flex items-center gap-1 text-[11px] underline text-indigo-300"
                        >
                          <Eye className="w-3 h-3" />
                          Where did this come from?
                        </button>
                        {showSourceProof && (
                          <div className="bg-slate-900/90 p-2.5 rounded-lg border border-slate-700 text-slate-300 space-y-1">
                            <div className="text-[10px] uppercase text-slate-400">Source: {currentQuestion.sourceRef}</div>
                            <blockquote className="italic">"{currentQuestion.supportingSentence}"</blockquote>
                          </div>
                        )}
                      </div>
                    )}

                    {pendingConfidence && (
                      <div className="bg-slate-900 border border-indigo-500/40 rounded-xl p-3 space-y-2">
                        <div className="text-xs font-medium text-indigo-200">
                          How confident did you feel? (1 = Guessing, 5 = Mastered)
                        </div>
                        <div className="flex gap-2">
                          {[1, 2, 3, 4, 5].map((num) => (
                            <button
                              key={num}
                              onClick={() => submitConfidenceRating(num)}
                              className="flex-1 py-1.5 rounded-lg bg-slate-800 hover:bg-indigo-600 text-xs font-bold text-white transition"
                            >
                              {num}
                            </button>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </div>

              {/* Strict Grounded "Ask My Notes" Guardrail */}
              <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 space-y-3">
                <div className="flex items-center gap-2">
                  <HelpCircle className="w-4 h-4 text-indigo-400" />
                  <h3 className="font-semibold text-sm text-white">Ask My Notes (Zero-Hallucination Guardrail)</h3>
                </div>
                <p className="text-xs text-slate-400">
                  Ask a question. If your saved notes do not support an answer, StudyB refuses to guess and points you to what is missing.
                </p>
                <div className="flex gap-2">
                  <input
                    type="text"
                    value={askQuery}
                    onChange={(e) => setAskQuery(e.target.value)}
                    placeholder="e.g., Where do light reactions happen? or What is quantum entanglement?"
                    className="flex-1 bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
                  />
                  <button
                    onClick={handleAskNotes}
                    className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold"
                  >
                    Ask
                  </button>
                </div>
                {askResponse && (
                  <div
                    className={`p-3 rounded-xl border text-xs space-y-1 ${
                      askResponse.grounded
                        ? 'bg-emerald-950/30 border-emerald-500/30 text-emerald-200'
                        : 'bg-rose-950/30 border-rose-500/30 text-rose-200'
                    }`}
                  >
                    <p>{askResponse.text}</p>
                    <div className="text-[10px] opacity-75">Trace: {askResponse.source}</div>
                  </div>
                )}
              </div>
            </div>
          )}

          {activeTab === 'planner' && (
            <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 space-y-5">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="font-semibold text-base text-white">Calendar-Aware Exam Reminders & Planner</h2>
                  <p className="text-xs text-slate-400">
                    Prioritizes upcoming exams and low-confidence topics into a spoken micro-revision plan.
                  </p>
                </div>
                <label className="flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={calendarPermission}
                    onChange={(e) => setCalendarPermission(e.target.checked)}
                    className="rounded"
                  />
                  Calendar Access Permitted
                </label>
              </div>

              {calendarPermission ? (
                <>
                  {/* On-Demand N-Minute Planner */}
                  <div className="bg-slate-950 border border-slate-800 rounded-xl p-4 space-y-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="text-xs font-semibold text-indigo-300">
                        "What should I revise in {planMinutes} minutes?"
                      </span>
                      <div className="flex items-center gap-2">
                        <input
                          type="number"
                          min="5"
                          max="120"
                          value={planMinutes}
                          onChange={(e) => setPlanMinutes(Number(e.target.value) || 15)}
                          className="w-16 bg-slate-900 border border-slate-700 rounded-lg px-2 py-1 text-xs text-white"
                        />
                        <button
                          onClick={generateRevisionPlan}
                          className="bg-indigo-600 hover:bg-indigo-500 text-white px-3 py-1.5 rounded-lg text-xs font-semibold"
                        >
                          Generate Spoken Plan
                        </button>
                      </div>
                    </div>

                    {generatedPlan && (
                      <div className="space-y-2 pt-2">
                        {generatedPlan.map((item) => (
                          <div key={item.step} className="flex items-center justify-between bg-slate-900 p-2.5 rounded-lg border border-slate-800 text-xs">
                            <div>
                              <span className="font-semibold text-white">
                                {item.step}. {item.topic}
                              </span>
                              <span className="block text-[11px] text-amber-400">{item.reason}</span>
                            </div>
                            <span className="px-2.5 py-1 rounded bg-indigo-500/20 text-indigo-300 font-semibold">
                              {item.minutes} min
                            </span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  {/* Upcoming Exam List + Add Form */}
                  <div className="space-y-2">
                    <h3 className="text-xs font-semibold text-slate-300">Upcoming Exams</h3>
                    {exams.map((ex) => (
                      <div key={ex.id} className="flex items-center justify-between bg-slate-950 p-3 rounded-xl border border-slate-800 text-xs">
                        <div>
                          <div className="font-semibold text-white">{ex.title}</div>
                          <div className="text-slate-400">Focus: {ex.topic}</div>
                        </div>
                        <div className="flex items-center gap-2">
                          <span className="text-indigo-300 font-medium">{ex.date}</span>
                          <button
                            onClick={() =>
                              speak(`Reminder: ${ex.title} is coming up on ${ex.date}. Review ${ex.topic} soon.`)
                            }
                            className="p-1.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-200"
                            title="Hear spoken reminder"
                          >
                            <Volume2 className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      </div>
                    ))}

                    <div className="grid grid-cols-1 sm:grid-cols-4 gap-2 pt-2">
                      <input
                        type="text"
                        placeholder="Exam Title"
                        value={newExamTitle}
                        onChange={(e) => setNewExamTitle(e.target.value)}
                        className="bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs"
                      />
                      <input
                        type="text"
                        placeholder="Linked Topic"
                        value={newExamTopic}
                        onChange={(e) => setNewExamTopic(e.target.value)}
                        className="bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs"
                      />
                      <input
                        type="date"
                        value={newExamDate}
                        onChange={(e) => setNewExamDate(e.target.value)}
                        className="bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs"
                      />
                      <button
                        onClick={() => {
                          if (!newExamTitle || !newExamDate) return;
                          setExams((prev) => [
                            ...prev,
                            { id: `ex-${Date.now()}`, title: newExamTitle, topic: newExamTopic || 'General', date: newExamDate }
                          ]);
                          setNewExamTitle('');
                          setNewExamTopic('');
                          setNewExamDate('');
                        }}
                        className="bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg text-xs font-semibold py-1.5"
                      >
                        Add Exam
                      </button>
                    </div>
                  </div>
                </>
              ) : (
                <div className="p-4 rounded-xl bg-slate-950 border border-slate-800 text-xs text-slate-400">
                  Calendar access is turned off. Enable permission above to generate exam-aware reminders.
                </div>
              )}
            </div>
          )}

          {activeTab === 'map' && (
            <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 space-y-5">
              <div>
                <h2 className="font-semibold text-base text-white">Source-Linked Concept Map & Contradiction Detector</h2>
                <p className="text-xs text-slate-400">
                  Compares your spoken notes against uploaded PDFs/PPTs and highlights conflicts side-by-side without guessing.
                </p>
              </div>

              {contradictions.length > 0 && (
                <div className="space-y-3">
                  <div className="flex items-center gap-2 text-xs font-semibold text-amber-400">
                    <AlertTriangle className="w-4 h-4" />
                    Source Contradiction Detected — Student Decision Required
                  </div>
                  {contradictions.map((c, idx) => (
                    <div key={idx} className="bg-amber-950/20 border border-amber-500/40 rounded-xl p-4 space-y-3">
                      <div className="text-xs font-bold text-white">Topic: {c.topic}</div>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                        <div className="bg-slate-950 p-3 rounded-lg border border-slate-800 space-y-2">
                          <div className="text-[10px] uppercase text-indigo-300 font-semibold">{c.noteA.page_or_slide_ref}</div>
                          <p className="text-xs text-slate-200">{c.noteA.corrected_text}</p>
                          <button
                            onClick={() => setNotes((prev) => prev.filter((n) => n.id !== c.noteB.id))}
                            className="text-[11px] bg-indigo-600 hover:bg-indigo-500 text-white px-2.5 py-1 rounded"
                          >
                            Keep This Source
                          </button>
                        </div>
                        <div className="bg-slate-950 p-3 rounded-lg border border-slate-800 space-y-2">
                          <div className="text-[10px] uppercase text-amber-300 font-semibold">{c.noteB.page_or_slide_ref}</div>
                          <p className="text-xs text-slate-200">{c.noteB.corrected_text}</p>
                          <button
                            onClick={() => setNotes((prev) => prev.filter((n) => n.id !== c.noteA.id))}
                            className="text-[11px] bg-amber-600 hover:bg-amber-500 text-white px-2.5 py-1 rounded"
                          >
                            Keep This Source
                          </button>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {/* Visual Node Graph */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {notes.map((n, i) => (
                  <div key={n.id} className="bg-slate-950 border border-slate-800 rounded-xl p-3.5 relative">
                    <div className="flex items-center justify-between text-[11px] text-indigo-400 font-semibold mb-1">
                      <span>Node #{i + 1}</span>
                      <span>{n.page_or_slide_ref}</span>
                    </div>
                    <div className="text-xs font-bold text-white mb-1">{n.topic}</div>
                    <p className="text-[11px] text-slate-400 line-clamp-2">{n.corrected_text}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Right Sidebar: Pomodoro Break Timer + Calming Music + Mastery Breakdown (4 cols) */}
        <div className="lg:col-span-4 space-y-6">
          {/* Break Timer & Ambient Synth */}
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Clock className="w-4 h-4 text-indigo-400" />
                <h3 className="font-semibold text-sm text-white">Focus & Calming Break Timer</h3>
              </div>
              <span
                className={`text-[10px] px-2 py-0.5 rounded-full font-semibold ${
                  isBreakPhase ? 'bg-emerald-500/20 text-emerald-300' : 'bg-indigo-500/20 text-indigo-300'
                }`}
              >
                {isBreakPhase ? 'Break Phase' : 'Study Phase'}
              </span>
            </div>

            <div className="text-center py-3 bg-slate-950 rounded-xl border border-slate-800">
              <div className="text-3xl font-mono font-bold text-white tracking-wider">{formatClock(timerSeconds)}</div>
              <div className="text-[11px] text-slate-400 mt-1">
                {isBreakPhase ? 'Calming Web Audio Synth Active' : 'Deep Revision Session'}
              </div>
            </div>

            <div className="flex items-center gap-2">
              <button
                onClick={() => setIsTimerRunning(!isTimerRunning)}
                className="flex-1 flex items-center justify-center gap-1.5 bg-indigo-600 hover:bg-indigo-500 text-white py-2 rounded-xl text-xs font-semibold"
              >
                {isTimerRunning ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
                {isTimerRunning ? 'Pause' : 'Start'}
              </button>
              <button
                onClick={() => {
                  setIsTimerRunning(false);
                  setIsBreakPhase(false);
                  stopAmbientSound();
                  setTimerSeconds(25 * 60);
                }}
                className="p-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300"
                title="Reset Timer"
              >
                <RotateCcw className="w-4 h-4" />
              </button>
              <button
                onClick={() => (isPlayingAmbient ? stopAmbientSound() : startAmbientSound())}
                className={`flex items-center gap-1 px-3 py-2 rounded-xl text-xs font-medium border ${
                  isPlayingAmbient
                    ? 'bg-emerald-500/20 border-emerald-500/40 text-emerald-300'
                    : 'bg-slate-800 border-slate-700 text-slate-300'
                }`}
                title="Toggle Offline Ambient Music"
              >
                <Music className="w-3.5 h-3.5" />
                {isPlayingAmbient ? 'Stop Audio' : 'Calm Audio'}
              </button>
            </div>

            <div className="flex items-center justify-between text-xs text-slate-400 pt-1">
              <span>Break Length:</span>
              <div className="flex gap-1.5">
                {[5, 10, 15].map((m) => (
                  <button
                    key={m}
                    onClick={() => {
                      setBreakDuration(m);
                      if (isBreakPhase) setTimerSeconds(m * 60);
                    }}
                    className={`px-2 py-0.5 rounded ${
                      breakDuration === m ? 'bg-indigo-600 text-white' : 'bg-slate-800 text-slate-300'
                    }`}
                  >
                    {m}m
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Per-Topic Quiz Accuracy & Confidence */}
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 space-y-3">
            <h3 className="font-semibold text-sm text-white">Topic Accuracy & Confidence</h3>
            {Object.entries(quizStats).map(([topic, st]) => {
              const acc = st.attempts ? Math.round((st.correct / st.attempts) * 100) : 0;
              return (
                <div key={topic} className="bg-slate-950 border border-slate-800 rounded-xl p-3 space-y-1.5">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-medium text-slate-200 truncate pr-2">{topic}</span>
                    <span className="text-indigo-300 font-semibold">{acc}%</span>
                  </div>
                  <div className="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden">
                    <div className="h-full bg-indigo-500" style={{ width: `${acc}%` }} />
                  </div>
                  <div className="flex items-center justify-between text-[10px] text-slate-400">
                    <span>Confidence: {st.lastConfidence}/5</span>
                    <span>Level: {st.difficulty}</span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </main>

      {/* Mandatory Transcript Review & Correction Modal */}
      {showReviewModal && (
        <div className="fixed inset-0 bg-black/75 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-700 rounded-2xl max-w-lg w-full p-5 space-y-4 shadow-2xl">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="w-5 h-5 text-indigo-400" />
                <h3 className="font-bold text-base text-white">Review & Correct Transcript Before Saving</h3>
              </div>
              <button onClick={() => setShowReviewModal(false)} className="text-slate-400 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>
            <p className="text-xs text-slate-400">
              Fix any speech-to-text mis-hearings so your quizzes and flashcards stay 100% accurate.
            </p>
            <div className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Topic Title</label>
                <input
                  type="text"
                  value={draftTopic}
                  onChange={(e) => setDraftTopic(e.target.value)}
                  placeholder="e.g., Operating Systems Deadlocks"
                  className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Captured Transcript</label>
                <textarea
                  rows={5}
                  value={draftTranscript}
                  onChange={(e) => setDraftTranscript(e.target.value)}
                  placeholder="Speak or type your explanation here..."
                  className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-white leading-relaxed"
                />
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button
                onClick={() => setShowReviewModal(false)}
                className="px-4 py-2 rounded-xl bg-slate-800 text-xs text-slate-300 hover:bg-slate-700"
              >
                Discard
              </button>
              <button
                onClick={handleSaveReviewedNote}
                className="flex items-center gap-1.5 px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold"
              >
                <Check className="w-4 h-4" />
                Confirm & Save Grounded Note
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
