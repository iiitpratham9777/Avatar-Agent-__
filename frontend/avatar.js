// Canvas-based procedural avatar with explicit behavioral states.
// Not a real 3D face — it's a deliberate, controllable, graceful fallback
// that proves the state-machine → avatar contract works end-to-end.

const STATES = {
  IDLE:        { breath: 0.5, gaze: 0.2, mouth: 0, blink: 1.0, color: "#38bdf8" },
  LISTENING:   { breath: 0.6, gaze: 0.7, mouth: 0, blink: 0.8, color: "#22c55e" },
  THINKING:    { breath: 0.4, gaze: 0.3, mouth: 0, blink: 0.4, color: "#f59e0b" },
  SPEAKING:    { breath: 0.7, gaze: 0.5, mouth: 1, blink: 0.6, color: "#38bdf8" },
  EVALUATING:  { breath: 0.5, gaze: 0.1, mouth: 0, blink: 0.5, color: "#a855f7" },
  TEACHING:    { breath: 0.6, gaze: 0.6, mouth: 1, blink: 0.7, color: "#06b6d4" },
  CELEBRATING: { breath: 0.8, gaze: 0.5, mouth: 0, blink: 0.9, color: "#eab308" },
  CONFUSED:    { breath: 0.5, gaze: 0.9, mouth: 0, blink: 1.2, color: "#fb923c" },
  ERROR:       { breath: 0.3, gaze: 0.2, mouth: 0, blink: 0.3, color: "#ef4444" },
  PAUSED:      { breath: 0.2, gaze: 0.1, mouth: 0, blink: 0.5, color: "#64748b" },
};

window.AvatarRenderer = class AvatarRenderer {
  constructor(canvas) {
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");
    this.state = "IDLE";
    this.emotion = "neutral";
    this.t = 0;
    this.speaking = false;
    this.mouthOpen = 0;
    this.raf = null;
    this.eyeTarget = { x: 0, y: 0 };
    this.eyeCurrent = { x: 0, y: 0 };
    this.start();
  }

  setState(state) {
    if (STATES[state]) this.state = state;
  }

  setEmotion(emotion) {
    this.emotion = emotion || "neutral";
  }

  setSpeaking(isSpeaking) {
    this.speaking = isSpeaking;
  }

  start() {
    const tick = () => {
      this.t += 0.016;
      this.draw();
      this.raf = requestAnimationFrame(tick);
    };
    tick();
  }

  stop() {
    if (this.raf) cancelAnimationFrame(this.raf);
  }

  draw() {
    const ctx = this.ctx;
    const w = this.canvas.width;
    const h = this.canvas.height;
    const cx = w / 2;
    const cy = h / 2;

    const cfg = STATES[this.state] || STATES.IDLE;

    ctx.clearRect(0, 0, w, h);

    // Background gradient
    const bg = ctx.createRadialGradient(cx, cy, 20, cx, cy, w * 0.7);
    bg.addColorStop(0, "#111a2b");
    bg.addColorStop(1, "#0a0e16");
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, w, h);

    // Breathing offset
    const breath = Math.sin(this.t * 1.2) * 4 * cfg.breath;
    const headY = cy + breath;

    // Head
    ctx.fillStyle = "#1e293b";
    ctx.strokeStyle = cfg.color;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.ellipse(cx, headY, 78, 88, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    // Face area
    ctx.fillStyle = "#26324a";
    ctx.beginPath();
    ctx.ellipse(cx, headY + 6, 62, 72, 0, 0, Math.PI * 2);
    ctx.fill();

    // Eyes
    const eyeY = headY - 12;
    const gazeAmp = 6 * cfg.gaze;
    const eyeOffX = Math.sin(this.t * 0.8) * gazeAmp * 0.3;
    const eyeOffY = Math.cos(this.t * 0.6) * gazeAmp * 0.3;

    const drawEye = (ex) => {
      ctx.fillStyle = "#e2e8f0";
      ctx.beginPath();
      ctx.ellipse(ex, eyeY, 10, 12, 0, 0, Math.PI * 2);
      ctx.fill();

      // Pupil
      ctx.fillStyle = "#0f172a";
      ctx.beginPath();
      ctx.arc(ex + eyeOffX, eyeY + eyeOffY, 5, 0, Math.PI * 2);
      ctx.fill();

      // Highlight
      ctx.fillStyle = "rgba(255,255,255,0.7)";
      ctx.beginPath();
      ctx.arc(ex + eyeOffX - 1.5, eyeY + eyeOffY - 2, 1.5, 0, Math.PI * 2);
      ctx.fill();

      // Blink
      const blinkCycle = Math.sin(this.t * 0.7) * 0.5 + 0.5;
      const blinkThreshold = 1 - 0.08 * cfg.blink;
      if (blinkCycle > 0.95 * cfg.blink) {
        ctx.fillStyle = "#26324a";
        ctx.fillRect(ex - 12, eyeY - 4, 24, 8);
      }
    };
    drawEye(cx - 24);
    drawEye(cx + 24);

    // Eyebrows (emotion-driven)
    const browTilt = {
      neutral: 0, curious: -2, supportive: 2, encouraging: 1,
      thoughtful: -3, confident: -1, celebratory: -3, concerned: 3,
    }[this.emotion] || 0;
    ctx.strokeStyle = "#94a3b8";
    ctx.lineWidth = 2.5;
    ctx.beginPath();
    ctx.moveTo(cx - 36, eyeY - 22 + browTilt);
    ctx.lineTo(cx - 14, eyeY - 24 - browTilt);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(cx + 14, eyeY - 24 - browTilt);
    ctx.lineTo(cx + 36, eyeY - 22 + browTilt);
    ctx.stroke();

    // Mouth — lip sync proxy
    const mouthY = headY + 36;
    if (this.speaking || cfg.mouth > 0) {
      // Simulated lip movement during speaking
      const open = this.speaking
        ? Math.abs(Math.sin(this.t * 12)) * 10 + 4
        : 4;
      ctx.fillStyle = "#0f172a";
      ctx.beginPath();
      ctx.ellipse(cx, mouthY, 14, open, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = cfg.color;
      ctx.lineWidth = 1.5;
      ctx.stroke();
    } else {
      // Closed smile based on emotion
      const smile = ["celebratory", "confident", "encouraging"].includes(this.emotion) ? 8 : 3;
      ctx.strokeStyle = "#94a3b8";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(cx, mouthY - 4, 12, 0.15 * Math.PI, (1 - 0.15) * Math.PI - smile * 0.01);
      ctx.stroke();
    }

    // State ring
    ctx.strokeStyle = cfg.color;
    ctx.lineWidth = 3;
    ctx.globalAlpha = 0.5;
    ctx.beginPath();
    ctx.arc(cx, headY, 100, this.t, this.t + Math.PI * 1.4);
    ctx.stroke();
    ctx.globalAlpha = 1;
  }
}
