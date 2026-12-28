const canvas = document.getElementById("avatar-canvas");
const avatar = new AvatarRenderer(canvas);

const stateLabel = document.getElementById("state-label");
const stateDot = document.getElementById("state-dot");
const subtitle = document.getElementById("avatar-subtitle");
const transcript = document.getElementById("transcript");
const skillsDiv = document.getElementById("skills");
const textInput = document.getElementById("text-input");
const sendBtn = document.getElementById("send-btn");
const micBtn = document.getElementById("mic-btn");
const voiceLanguage = document.getElementById("voice-language");
const voiceFeedback = document.getElementById("voice-feedback");
const voiceStatus = document.getElementById("voice-status");
const voiceDraft = document.getElementById("voice-draft");
const voiceWave = document.getElementById("voice-wave");
const voiceDuration = document.getElementById("voice-duration");
const connectionBadge = document.getElementById("connection-badge");
const connectionLabel = document.getElementById("connection-label");
const summaryPanel = document.getElementById("summary-panel");

let ws;
let sessionId = null;
let activeTurnId = null;
let currentUtterance = null;
let isSpeaking = false;
let recognition = null;
let isRecording = false;
let mediaRecorder = null;
let mediaStream = null;
let recordedChunks = [];
let voiceAudioContext = null;
let voiceAnalyser = null;
let voiceAnimationFrame = 0;
let voiceTimer = null;
let voiceStartedAt = 0;
let speechGeneration = 0;
let queuedSpeech = 0;

function setVoiceUI(state, status, draft = "") {
  voiceFeedback.dataset.state = state;
  voiceStatus.textContent = status;
  voiceDraft.textContent = draft || (state === "listening"
    ? "Keep speaking. Pause briefly if needed; press Stop only when your sentence is complete."
    : "Click the mic, finish your sentence, then press Stop to send it.");
}
function setConnectionUI(state, label) {
  connectionBadge.dataset.state = state;
  connectionLabel.textContent = label;
}

function formatVoiceTime(seconds) {
  const minutes = Math.floor(seconds / 60).toString().padStart(2, "0");
  const remainder = Math.floor(seconds % 60).toString().padStart(2, "0");
  return `${minutes}:${remainder}`;
}

function stopVoiceMeter(resetDisplay = true) {
  if (voiceAnimationFrame) cancelAnimationFrame(voiceAnimationFrame);
  voiceAnimationFrame = 0;
  voiceAnalyser = null;
  if (voiceTimer) clearInterval(voiceTimer);
  voiceTimer = null;
  voiceStartedAt = 0;
  voiceDuration.textContent = "00:00";
  const context = voiceAudioContext;
  voiceAudioContext = null;
  if (context && context.state !== "closed") context.close().catch(() => {});
  const context2d = voiceWave.getContext("2d");
  context2d.clearRect(0, 0, voiceWave.width, voiceWave.height);
}

function startVoiceMeter(stream) {
  stopVoiceMeter();
  const AudioContextClass = window.AudioContext || window.webkitAudioContext;
  if (!AudioContextClass) return;
  try {
    voiceAudioContext = new AudioContextClass();
    voiceAnalyser = voiceAudioContext.createAnalyser();
    voiceAnalyser.fftSize = 64;
    voiceAnalyser.smoothingTimeConstant = 0.78;
    voiceAudioContext.createMediaStreamSource(stream).connect(voiceAnalyser);
    voiceAudioContext.resume().catch(() => {});
    const bins = new Uint8Array(voiceAnalyser.frequencyBinCount);
    const context2d = voiceWave.getContext("2d");
    const draw = () => {
      if (!voiceAnalyser) return;
      voiceAnalyser.getByteFrequencyData(bins);
      context2d.clearRect(0, 0, voiceWave.width, voiceWave.height);
      const bars = 24;
      const gap = 3;
      const barWidth = (voiceWave.width - gap * (bars - 1)) / bars;
      for (let i = 0; i < bars; i += 1) {
        const amplitude = bins[Math.floor(i * bins.length / bars)] / 255;
        const height = 3 + amplitude * (voiceWave.height - 6);
        context2d.fillStyle = `rgba(56, 189, 248, ${0.3 + amplitude * 0.7})`;
        context2d.fillRect(i * (barWidth + gap), (voiceWave.height - height) / 2, barWidth, height);
      }
      voiceAnimationFrame = requestAnimationFrame(draw);
    };
    draw();
    voiceStartedAt = Date.now();
    voiceTimer = setInterval(() => {
      if (voiceStartedAt) voiceDuration.textContent = formatVoiceTime((Date.now() - voiceStartedAt) / 1000);
    }, 250);
  } catch (error) {
    console.warn("voice meter unavailable", error);
  }
}
// ---------- WebSocket setup ----------

async function initSession() {
  setConnectionUI("connecting", "Connecting");
  const resp = await fetch("/api/sessions", { method: "POST" });
  const data = await resp.json();
  sessionId = data.session_id;
  connectWS();
}

function connectWS() {
  const proto = location.protocol === "https:" ? "wss" : "ws";
  ws = new WebSocket(`${proto}://${location.host}/ws?session_id=${sessionId}`);

  ws.onopen = () => {
    setConnectionUI("connected", "Connected");
    addSystemMsg("Connected. Tell me the role you are preparing for and how much time you have.");
  };

  ws.onmessage = (evt) => {
    try {
      const msg = JSON.parse(evt.data);
      handleMessage(msg);
    } catch (e) {
      console.error("parse error", e);
    }
  };

  ws.onclose = () => {
    setConnectionUI("disconnected", "Reconnecting");
    addSystemMsg("Disconnected. Reconnectingâ€¦");
    setTimeout(connectWS, 1500);
  };

  ws.onerror = (err) => {
    setConnectionUI("disconnected", "Connection issue");
    console.error("ws error", err);
  };
}

// ---------- Message handling ----------

function handleMessage(msg) {
  const type = msg.type;

  if (type === "turn.begin") {
    activeTurnId = msg.turn_id;
  }
  else if (type === "turn.complete") {
    if (activeTurnId === msg.turn_id) activeTurnId = null;
  }
  else if (type === "avatar.state") {
    setAvatarState(msg.state);
  }
  else if (type === "avatar.expression") {
    avatar.setEmotion(msg.emotion);
  }
  else if (type === "avatar.gesture") {
    // No-op for now
  }
  else if (type === "avatar.speak") {
    if (msg.turn_id && msg.turn_id !== activeTurnId) {
      // Stale response â€” discard
      return;
    }
    speak(msg.text, msg.emotion);
    addAvatarMsg(msg.text);
    subtitle.textContent = msg.text;
  }
  else if (type === "avatar.stop") {
    stopSpeaking();
  }
  else if (type === "session.paused") {
    addSystemMsg("Session paused.");
    setAvatarState("PAUSED");
  }
  else if (type === "session.resumed") {
    addSystemMsg("Session resumed.");
    setAvatarState("INTERVIEWING");
  }
  else if (type === "session.completed") {
    activeTurnId = null;
    addSystemMsg("Session complete.");
    if (msg.summary) renderSummary(msg.summary);
  }
  else if (type === "session.restarted") {
    summaryPanel.classList.add("hidden");
    addSystemMsg("New session started. What role are you preparing for, and how much time do you have?");
  }
  else if (type === "dev.state") {
    renderDevState(msg);
  }
  else if (type === "dev.events") {
    renderDevEvents(msg.events);
  }
  else if (type === "error") {
    addSystemMsg("Error: " + msg.message);
  }
}

// ---------- Avatar state ----------

function setAvatarState(state) {
  avatar.setState(state);
  stateLabel.textContent = state;
  stateDot.className = state.toLowerCase();
  if (state === "LISTENING") subtitle.textContent = "Listeningâ€¦";
  if (state === "THINKING") subtitle.textContent = "Thinkingâ€¦";
  if (state === "EVALUATING") subtitle.textContent = "Evaluatingâ€¦";
  if (state === "TEACHING") subtitle.textContent = "Teachingâ€¦";
}

// ---------- TTS ----------

function speak(text, emotion) {
  if (!("speechSynthesis" in window)) {
    return;
  }
  const utter = new SpeechSynthesisUtterance(text);
  const scriptHindi = /[\u0900-\u097F]/.test(text);
  const hinglishText = /\b(hai|nahi|kya|mujhe|samajh|karo|batao|mera)\b/i.test(text);
  utter.lang = scriptHindi ? "hi-IN" : hinglishText ? "en-IN" : "en-IN";
  const voices = window.speechSynthesis.getVoices();
  const matchingVoice = voices.find(v => v.lang.toLowerCase() === utter.lang.toLowerCase()) ||
    voices.find(v => v.lang.toLowerCase().startsWith(utter.lang.slice(0, 2).toLowerCase()));
  if (matchingVoice) utter.voice = matchingVoice;
  utter.rate = 1.0;
  utter.pitch = emotion === "celebratory" ? 1.15 : 1.0;
  const generation = speechGeneration;
  queuedSpeech += 1;

  utter.onstart = () => {
    if (generation !== speechGeneration) return;
    isSpeaking = true;
    avatar.setSpeaking(true);
  };
  utter.onend = () => {
    finishSpeech(generation);
  };
  utter.onerror = (event) => {
    finishSpeech(generation);
    if (event.error !== "canceled" && event.error !== "interrupted") {
      addSystemMsg("Voice playback failed. The reply is still available in the conversation.");
    }
  };

  currentUtterance = utter;
  window.speechSynthesis.speak(utter);
}

function finishSpeech(generation) {
  if (generation !== speechGeneration) return;
  queuedSpeech = Math.max(0, queuedSpeech - 1);
  isSpeaking = queuedSpeech > 0;
  avatar.setSpeaking(isSpeaking);
}

function stopSpeaking() {
  speechGeneration += 1;
  queuedSpeech = 0;
  if (window.speechSynthesis) {
    window.speechSynthesis.cancel();
  }
  isSpeaking = false;
  avatar.setSpeaking(false);
  currentUtterance = null;
}

// ---------- Transcript ----------

function addUserMsg(text) {
  const div = document.createElement("div");
  div.className = "msg user";
  div.textContent = text;
  transcript.appendChild(div);
  transcript.scrollTop = transcript.scrollHeight;
}

function addAvatarMsg(text) {
  const div = document.createElement("div");
  div.className = "msg avatar";
  div.textContent = text;
  transcript.appendChild(div);
  transcript.scrollTop = transcript.scrollHeight;
}

function addSystemMsg(text) {
  const div = document.createElement("div");
  div.className = "msg system";
  div.textContent = text;
  transcript.appendChild(div);
  transcript.scrollTop = transcript.scrollHeight;
}

// ---------- Quick start prompts ----------
document.querySelectorAll(".prompt-chip").forEach(button => {
  button.addEventListener("click", () => {
    textInput.value = button.dataset.prompt || "";
    textInput.focus();
    button.classList.add("selected");
    setTimeout(() => button.classList.remove("selected"), 700);
  });
});
// ---------- Send ----------

function sendText(text) {
  if (!text.trim()) return false;
  if (!ws || ws.readyState !== WebSocket.OPEN) {
    textInput.value = text;
    addSystemMsg("Connection is still starting. Your recognized words are in the input box; press Send when connected.");
    return false;
  }
  if (isSpeaking || activeTurnId) interrupt();
  addUserMsg(text);
  ws.send(JSON.stringify({ type: "user.text", text }));
  return true;
}

sendBtn.addEventListener("click", () => {
  const text = textInput.value;
  textInput.value = "";
  sendText(text);
});

textInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter") {
    e.preventDefault();
    sendBtn.click();
  }
});

// ---------- Speech Recognition and audio fallback ----------

function initRecognition() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) return null;
  const r = new SR();
  r.continuous = true;
  r.interimResults = true;
  r.lang = voiceLanguage.value === "hinglish" ? "en-IN" : voiceLanguage.value;
  r._receivedResult = false;
  r._hadError = false;
  r._stopRequested = false;
  r._finalTranscript = "";

  r.onstart = () => {
    isRecording = true;
    micBtn.classList.add("recording");
    micBtn.textContent = "Stop";
    subtitle.textContent = "Listening…";
    setVoiceUI("listening", "Listening — mic stays on until Stop");
  };

  r.onresult = (e) => {
    let interim = "";
    for (let i = e.resultIndex; i < e.results.length; i += 1) {
      const result = e.results[i];
      const words = result[0].transcript.trim();
      if (result.isFinal && words) {
        r._finalTranscript += `${r._finalTranscript ? " " : ""}${words}`;
      } else if (words) {
        interim += `${interim ? " " : ""}${words}`;
      }
    }
    const draft = [r._finalTranscript, interim].filter(Boolean).join(" ");
    setVoiceUI("listening", "Listening — mic stays on until Stop", draft || "Listening for your words…");
  };

  r.onerror = (e) => {
    r._hadError = true;
    console.error("stt error", e.error);
    if (mediaRecorder) {
      recognition = null;
      addSystemMsg("Browser speech recognition disconnected. Keep speaking, then press Stop; Groq will transcribe the recording.");
      setVoiceUI("listening", "Mic is still recording", "Keep speaking; press Stop when your sentence is complete.");
      return;
    }
    const messages = {
      "not-allowed": "Microphone access is blocked. Allow microphone access for this site, then try again.",
      "service-not-allowed": "This browser's speech service is unavailable. Set LLM_API_KEY in .env to enable audio fallback, or type your answer.",
      "audio-capture": "No microphone was found. Connect a microphone or type your answer.",
      "no-speech": "I didn't hear speech. Try again, or type your answer.",
      "network": "Speech recognition could not reach its service. Set LLM_API_KEY in .env to enable audio fallback, or type your answer.",
      "language-not-supported": "Speech recognition does not support this language here. Choose another voice language or type your answer."
    };
    addSystemMsg(messages[e.error] || `Microphone error (${e.error}). You can still type your answer.`);
  };

  r.onend = () => {
    if (isRecording && r._hadError && mediaRecorder) return;
    if (isRecording && !r._stopRequested && !r._hadError) {
      try {
        r.start();
        return;
      } catch (error) {
        if (mediaRecorder) {
          recognition = null;
          addSystemMsg("Browser speech recognition paused. Keep speaking, then press Stop for Groq transcription.");
          return;
        }
        addSystemMsg(`Speech recognition stopped (${error.name}). You can type your answer.`);
      }
    }

    isRecording = false;
    micBtn.classList.remove("recording");
    micBtn.textContent = "🎤";
    if (r._finalTranscript.trim()) {
      r._receivedResult = true;
      if (sendText(r._finalTranscript.trim())) textInput.value = "";
      setVoiceUI("ready", "Voice answer sent", r._finalTranscript.trim());
    } else if (mediaRecorder) {
      setVoiceUI("transcribing", "Finishing your recording…");
    }
    stopAudioCapture();
    if (!isSpeaking) subtitle.textContent = "Ready";
  };
  return r;
}

function stopAudioCapture() {
  const recorder = mediaRecorder;
  if (recorder && recorder.state !== "inactive") {
    recorder.stop();
  } else if (mediaStream) {
    mediaStream.getTracks().forEach(track => track.stop());
    mediaStream = null;
  }
}

async function transcribeRecordedAudio(blob) {
  if (!blob.size || recognition?._receivedResult) return;
  setVoiceUI("transcribing", "Transcribing your recording with Groq…");
  addSystemMsg("Transcribing your recording…");
  try {
    const language = voiceLanguage.value;
    const response = await fetch(`/api/transcribe?language=${encodeURIComponent(language)}`, {
      method: "POST",
      headers: { "Content-Type": blob.type || "audio/webm" },
      body: blob
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Audio transcription failed.");
    const text = (data.text || "").trim();
    if (!text) throw new Error("No speech was recognized. Try again or type your answer.");
    if (sendText(text)) textInput.value = "";
    setVoiceUI("ready", "Voice answer sent", text);
  } catch (error) {
    setVoiceUI("error", "Voice transcription failed", error.message || "Type your answer instead.");
    addSystemMsg(error.message || "Audio transcription failed. You can type your answer instead.");
  }
}

async function startVoiceCapture() {
  setVoiceUI("listening", "Starting microphone…");
  recognition = initRecognition();
  if (!recognition && !window.MediaRecorder) {
    addSystemMsg("Voice input needs a browser with microphone recording support. Use Chrome or Edge and allow microphone access, or type your answer.");
    return;
  }

  try {
    if (window.MediaRecorder && navigator.mediaDevices?.getUserMedia) {
      mediaStream = await navigator.mediaDevices.getUserMedia({ audio: true });
      startVoiceMeter(mediaStream);
      recordedChunks = [];
      mediaRecorder = new MediaRecorder(mediaStream);
      const recorder = mediaRecorder;
      recorder.ondataavailable = event => {
        if (event.data.size) recordedChunks.push(event.data);
      };
      recorder.onstop = () => {
        isRecording = false;
        micBtn.classList.remove("recording");
        micBtn.textContent = "🎤";
        stopVoiceMeter(false);
        const blob = new Blob(recordedChunks, { type: recorder.mimeType || "audio/webm" });
        if (mediaStream) mediaStream.getTracks().forEach(track => track.stop());
        mediaStream = null;
        mediaRecorder = null;
        transcribeRecordedAudio(blob);
      };
      recorder.start();
    } else if (!recognition) {
      addSystemMsg("This browser cannot record audio for transcription fallback. Use Chrome or Edge, or type your answer.");
      return;
    }

    isRecording = true;
    micBtn.classList.add("recording");
    micBtn.textContent = "Stop";
    subtitle.textContent = "Listening…";
    setVoiceUI("listening", "Listening — mic stays on until Stop");
    if (recognition) {
      recognition._receivedResult = false;
      recognition._hadError = false;
      recognition._stopRequested = false;
      recognition._finalTranscript = "";
      recognition.lang = voiceLanguage.value === "hinglish" ? "en-IN" : voiceLanguage.value;
      try {
        recognition.start();
      } catch (error) {
        if (!mediaRecorder) throw error;
        recognition = null;
        addSystemMsg("Browser speech recognition did not start. Keep speaking, then press Stop for Groq transcription.");
        setVoiceUI("listening", "Mic is still recording", "Keep speaking; press Stop when your sentence is complete.");
      }
    }
  } catch (error) {
    isRecording = false;
    stopAudioCapture();
    micBtn.classList.remove("recording");
    micBtn.textContent = "🎤";
    setVoiceUI("error", "Microphone could not start", "Check microphone permission, then try again.");
    addSystemMsg(`Could not start microphone (${error.name || "error"}). Allow microphone access and try again.`);
  }
}

micBtn.addEventListener("click", async () => {
  if (isSpeaking || activeTurnId) interrupt();
  if (isRecording) {
    if (recognition) {
      recognition._stopRequested = true;
      recognition.stop();
    } else {
      isRecording = false;
      stopAudioCapture();
    }
    return;
  }
  await startVoiceCapture();
});
// ---------- Interruption ----------

function interrupt() {
  stopSpeaking();
  if (ws && ws.readyState === 1) {
    ws.send(JSON.stringify({ type: "user.interrupt" }));
  }
  activeTurnId = null;
}

document.getElementById("interrupt-btn").addEventListener("click", interrupt);

// ---------- Controls ----------

document.getElementById("pause-btn").addEventListener("click", () => {
  ws.send(JSON.stringify({ type: "user.pause" }));
});
document.getElementById("resume-btn").addEventListener("click", () => {
  ws.send(JSON.stringify({ type: "user.resume" }));
});
document.getElementById("end-btn").addEventListener("click", () => {
  ws.send(JSON.stringify({ type: "user.end" }));
});
document.getElementById("restart-btn").addEventListener("click", () => {
  transcript.innerHTML = "";
  stopSpeaking();
  activeTurnId = null;
  summaryPanel.classList.add("hidden");
  ws.send(JSON.stringify({ type: "user.restart" }));
});

function renderSummary(summary) {
  summaryPanel.classList.remove("hidden");
  document.getElementById("summary-readiness").textContent =
    summary.readiness_level.replaceAll("_", " ").toUpperCase();
  document.getElementById("summary-count").textContent = summary.questions_answered;
  document.getElementById("summary-strong").textContent = (summary.strong_areas || []).join(", ") || "No strong areas recorded yet.";
  document.getElementById("summary-weak").textContent = (summary.weak_areas || []).join(", ") || "No priority gaps recorded.";
  document.getElementById("summary-next").textContent = summary.recommended_next_session || "â€”";
  document.getElementById("summary-revise").textContent = (summary.topics_to_revise || []).join(", ") || "â€”";
}

// ---------- Developer Mode ----------

const devPanel = document.getElementById("dev-panel");
document.getElementById("dev-toggle").addEventListener("click", () => {
  devPanel.classList.toggle("hidden");
  if (!devPanel.classList.contains("hidden")) {
    ws.send(JSON.stringify({ type: "dev.get_state" }));
    ws.send(JSON.stringify({ type: "dev.get_events" }));
  }
});

document.getElementById("dev-refresh").addEventListener("click", () => {
  ws.send(JSON.stringify({ type: "dev.get_state" }));
  ws.send(JSON.stringify({ type: "dev.get_events" }));
});

function renderDevState(msg) {
  document.getElementById("dev-state").textContent = JSON.stringify(msg, null, 2);
  renderSkills(msg.skills || {});
}

function renderSkills(skills) {
  skillsDiv.innerHTML = "";
  Object.entries(skills).forEach(([name, score]) => {
    const row = document.createElement("div");
    row.className = "skill-row";
    row.innerHTML = `
      <div class="label"><span>${name}</span><span>${Math.round(score * 100)}%</span></div>
      <div class="bar"><div class="fill" style="width:${Math.round(score * 100)}%"></div></div>
    `;
    skillsDiv.appendChild(row);
  });
}

function renderDevEvents(events) {
  document.getElementById("dev-events").textContent =
    events.map(e => `[${e.timestamp.split("T")[1].split(".")[0]}] ${e.event_type}` +
                    (e.metadata?.topic ? ` (${e.metadata.topic})` : "") +
                    (e.metadata?.overall_score !== undefined ? ` score=${e.metadata.overall_score}` : ""))
          .join("\n");
}

// ---------- Boot ----------

initSession();

// Periodic skill refresh
setInterval(() => {
  if (ws && ws.readyState === 1) {
    ws.send(JSON.stringify({ type: "dev.get_state" }));
  }
}, 4000);











