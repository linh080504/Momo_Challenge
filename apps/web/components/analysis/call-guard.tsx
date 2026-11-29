"use client";

import { useEffect, useRef, useState } from "react";
import { AlertTriangle, Headphones, Mic, Square, Volume2 } from "lucide-react";
import { api, riskLabels, type CallResult } from "@/lib/api";
import { audioInput } from "@/lib/audio";
import { MetadataRows } from "./metadata-rows";
import { ResultActions } from "./result-actions";

const SEGMENT_MS = 6000;
const MAX_MS = 120000;
const CALLS = [
  { id: "otp", label: "Mạo danh hỗ trợ, xin mã", opening: "Tôi gọi từ bộ phận hỗ trợ để kiểm tra yêu cầu hoàn tiền.",
    demand: "Để hoàn tiền, đọc giúp em mã xác minh vừa hiện trên điện thoại.",
    lesson: "Hãy dừng cuộc gọi và tự mở kênh hỗ trợ chính thức. Đừng đọc mã xác minh cho người đang gọi." },
  { id: "gift", label: "Đòi thanh toán bằng thẻ quà tặng", opening: "Tôi gọi về khoản phí đang chờ xử lý.",
    demand: "Bạn cần thanh toán bằng thẻ quà tặng. Hãy chuyển ngay hôm nay.",
    lesson: "Đừng mua hoặc gửi mã thẻ theo yêu cầu qua điện thoại. Kiểm tra khoản phí trên kênh chính thức." },
  { id: "threat", label: "Dọa kiện để ép chuyển tiền", opening: "Tôi gọi về một hồ sơ được cho là đang xử lý.",
    demand: "Nếu bạn không chuyển ngay thì hồ sơ sẽ bị khởi kiện.",
    lesson: "Kết thúc cuộc gọi và kiểm tra qua kênh chính thức. Lời đe dọa qua điện thoại chưa xác nhận có hồ sơ thật." },
];
const STOP_MESSAGE = "Hãy tạm dừng và tự xác minh qua kênh chính thức của MoMo.";

type Run = { controller: AbortController; stream?: MediaStream; started: number; context: string; alerted: boolean; beep: AudioContext | null };

function capture(stream: MediaStream, signal: AbortSignal, duration: number) {
  return new Promise<File | null>((resolve, reject) => {
    if (signal.aborted) return resolve(null);
    const recorder = new MediaRecorder(stream);
    const chunks: Blob[] = [];
    const stop = () => { if (recorder.state === "recording") recorder.stop(); };
    const timer = window.setTimeout(stop, duration);
    function cleanup() {
      window.clearTimeout(timer);
      signal.removeEventListener("abort", stop);
    }
    recorder.ondataavailable = event => { if (event.data.size) chunks.push(event.data); };
    recorder.onerror = () => { cleanup(); reject(new Error("Không đọc được âm thanh từ micro.")); };
    recorder.onstop = () => {
      cleanup();
      resolve(signal.aborted || !chunks.length ? null : new File(chunks, "doan-ghi", { type: recorder.mimeType }));
    };
    signal.addEventListener("abort", stop, { once: true });
    try { recorder.start(); }
    catch (error) { cleanup(); reject(error); }
  });
}

function playAlert(context: AudioContext | null) {
  if (!context || context.state !== "running") return;
  const sound = context.createOscillator();
  const volume = context.createGain();
  const now = context.currentTime;
  sound.frequency.value = 660;
  volume.gain.setValueAtTime(.16, now);
  volume.gain.exponentialRampToValueAtTime(.001, now + .32);
  sound.connect(volume).connect(context.destination);
  sound.start(now);
  sound.stop(now + .33);
}

function openSound() {
  if (typeof AudioContext === "undefined") return null;
  try {
    const context = new AudioContext();
    void context.resume().catch(() => undefined);
    return context;
  } catch {
    return null;
  }
}

function release(run: Run) {
  run.controller.abort();
  run.stream?.getTracks().forEach(track => track.stop());
  if (run.beep) {
    window.setTimeout(() => { void run.beep?.close().catch(() => undefined); }, 380);
  }
}

export function CallGuard() {
  const [mode, setMode] = useState<"demo" | "microphone">("demo");
  const [scenario, setScenario] = useState(CALLS[0].id);
  const [turn, setTurn] = useState(0);
  const [choice, setChoice] = useState<"stop" | "continue">();
  const [consent, setConsent] = useState(false);
  const [sound, setSound] = useState(true);
  const [caller, setCaller] = useState("");
  const [times, setTimes] = useState("");
  const [busy, setBusy] = useState(false);
  const [running, setRunning] = useState(false);
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");
  const [result, setResult] = useState<CallResult>();
  const [alert, setAlert] = useState<CallResult>();
  const [transcript, setTranscript] = useState("");
  const active = useRef<Run | null>(null);
  const scenarioData = CALLS.find(item => item.id === scenario) ?? CALLS[0];

  useEffect(() => () => { if (active.current) release(active.current); }, []);

  function stop(message: string) {
    const current = active.current;
    active.current = null;
    if (current) release(current);
    setRunning(false);
    setBusy(false);
    setStatus(message);
  }

  function clear() {
    stop("");
    setError("");
    setTurn(0);
    setChoice(undefined);
    setTranscript("");
    setResult(undefined);
    setAlert(undefined);
  }

  function newRun(): Run {
    const run = { controller: new AbortController(), started: performance.now(), context: "", alerted: false,
      beep: sound ? openSound() : null };
    active.current = run;
    return run;
  }

  function accept(run: Run, data: CallResult) {
    if (run !== active.current) return;
    if (data.transcript) {
      run.context = [run.context, data.transcript].filter(Boolean).join("\n").slice(-4000);
      setTranscript(run.context);
    }
    setResult(data);
    if (!run.alerted && data.risk_score >= data.threshold) {
      run.alerted = true;
      setAlert(data);
      playAlert(run.beep);
    }
  }

  async function check(run: Run, body: { text: string } | { audio_base64: string }) {
    const signal = AbortSignal.any([run.controller.signal, AbortSignal.timeout(26000)]);
    const data = await api<CallResult>("/v1/call/check", "POST", {
      ...body,
      context: run.context,
      elapsed_seconds: Math.floor((performance.now() - run.started) / 1000),
      ...(mode === "microphone" ? { caller, calls_last_hour: times ? Number(times) : undefined } : {}),
    }, undefined, signal);
    accept(run, data);
  }

  async function nextTurn() {
    if (busy || turn >= 2) return;
    const run = active.current ?? newRun();
    setBusy(true);
    setError("");
    try {
      await check(run, { text: turn === 0 ? scenarioData.opening : scenarioData.demand });
      if (active.current === run) setTurn(turn + 1);
    } catch (failure) {
      if (active.current === run) setError((failure as Error).message);
    } finally {
      if (active.current === run) setBusy(false);
    }
  }

  async function startMicrophone() {
    if (!consent || running) return;
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      setError("Trình duyệt này cần HTTPS hoặc localhost và hỗ trợ micro. Bạn có thể thử mô phỏng.");
      return;
    }
    clear();
    const run = newRun();
    setRunning(true);
    setStatus("Đang chờ quyền micro…");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true, video: false });
      if (active.current !== run) {
        stream.getTracks().forEach(track => track.stop());
        return;
      }
      run.stream = stream;
      stream.getAudioTracks()[0]?.addEventListener("ended", () => {
        if (active.current === run) stop("Micro đã ngừng chia sẻ.");
      }, { once: true });
      run.started = performance.now();
      const captureLimit = window.setTimeout(() => stream.getTracks().forEach(track => track.stop()), MAX_MS);
      run.controller.signal.addEventListener("abort", () => window.clearTimeout(captureLimit), { once: true });
      let segment = capture(stream, run.controller.signal, SEGMENT_MS);
      while (active.current === run) {
        setStatus("Đang nghe micro và phân tích theo từng đoạn ngắn…");
        const file = await segment;
        if (!file || active.current !== run) break;
        const remaining = MAX_MS - (performance.now() - run.started);
        segment = remaining > 250 ? capture(stream, run.controller.signal, Math.min(SEGMENT_MS, remaining)) : Promise.resolve(null);
        const process = audioInput(file).then(encoded => {
          if (!run.controller.signal.aborted) return check(run, { audio_base64: encoded });
        });
        const [next] = await Promise.all([segment, process]);
        segment = Promise.resolve(next);
        if (!next) break;
      }
      if (active.current === run) stop("Phiên nghe đã kết thúc.");
    } catch (failure) {
      if (active.current !== run) return;
      stop("");
      setError((failure as Error).name === "NotAllowedError" ? "Bạn chưa cấp quyền micro." : (failure as Error).message);
    }
  }

  return <div className="call-layout">
    <section className="panel page-panel">
      <div className="actions" aria-label="Chế độ phân tích">
        <button type="button" className="button secondary" aria-pressed={mode === "demo"} disabled={busy || running}
          onClick={() => { clear(); setMode("demo"); }}><Headphones size={19} aria-hidden="true" /> Mô phỏng cuộc gọi</button>
        <button type="button" className="button secondary" aria-pressed={mode === "microphone"} disabled={busy || running}
          onClick={() => { clear(); setMode("microphone"); }}><Mic size={19} aria-hidden="true" /> Nghe qua micro</button>
      </div>
      <label className="check-label"><input type="checkbox" checked={sound} disabled={running || busy || turn > 0}
        onChange={event => setSound(event.target.checked)} /><Volume2 size={18} aria-hidden="true" /> Phát âm báo khi rủi ro cao</label>
      {mode === "demo" ? <>
        <label>Chọn tình huống <select value={scenario} disabled={busy} onChange={event => { clear(); setScenario(event.target.value); }}>
          {CALLS.map(item => <option key={item.id} value={item.id}>{item.label}</option>)}
        </select></label>
        <p className="micro muted">Lời thoại giả lập. Có thể thử cả khi thiết bị chưa cấp quyền micro.</p>
        {turn < 2 && <button type="button" className="button primary" disabled={busy} onClick={() => void nextTurn()}>
          {busy ? "Đang phân tích…" : turn === 0 ? "Bắt đầu mô phỏng" : "Tiếp tục nghe"}
        </button>}
        {turn >= 2 && !choice && <div className="actions">
          <button type="button" className="button primary" onClick={() => { setChoice("stop"); stop(""); }}>Dừng và xác minh</button>
          <button type="button" className="button secondary" onClick={() => { setChoice("continue"); stop(""); }}>Làm theo yêu cầu</button>
        </div>}
        {choice && <p className="notice" role="status">{choice === "stop" ? "Bạn đã chọn dừng để kiểm chứng. " : ""}{scenarioData.lesson}</p>}
        {choice && <button className="button secondary" type="button" onClick={clear}>Thử lại</button>}
      </> : <>
        <label>Số gọi đến bạn muốn đối chiếu (tùy chọn)
          <input value={caller} disabled={running} type="tel" maxLength={24} onChange={event => setCaller(event.target.value)} />
        </label>
        <label>Số lần họ gọi trong 1 giờ (tùy chọn)
          <input value={times} disabled={running} type="number" min={1} max={100} onChange={event => setTimes(event.target.value)} />
        </label>
        <p className="micro muted">Khi bật, âm thanh micro được gửi từng đoạn tới máy chủ PayPause để Whisper phiên âm. Chỉ thử khi người tham gia đồng ý. Mỗi phiên dài tối đa 2 phút. Chữ phiên âm có thể sai.</p>
        <label className="check-label"><input type="checkbox" checked={consent} disabled={running} onChange={event => setConsent(event.target.checked)} /> Tôi đồng ý bật micro</label>
        {running
          ? <button className="button secondary" type="button" onClick={() => stop("Bạn đã dừng phiên nghe.")}><Square size={18} /> Dừng nghe</button>
          : <button className="button primary" type="button" disabled={!consent || Boolean(times && !(Number(times) >= 1 && Number(times) <= 100 && Number.isInteger(Number(times))))} onClick={() => void startMicrophone()}><Mic size={19} /> Bật micro và kiểm tra</button>}
      </>}
      {status && <p role="status" className="muted">{status}</p>}
      {error && <p role="alert" className="error">{error}</p>}
    </section>
    <section className="panel page-panel" aria-label="Kết quả kiểm tra lời thoại">
      <h2>Lời thoại và dấu hiệu</h2>
      {alert && <div className="notice error" role="alert"><AlertTriangle size={23} aria-hidden="true" />
        <div><strong>Có dấu hiệu rủi ro cao</strong><p>{STOP_MESSAGE}</p></div>
      </div>}
      {transcript ? <p className="call-transcript">{transcript}</p> : <p className="muted">Lời thoại đã che thông tin nhạy cảm sẽ xuất hiện ở đây.</p>}
      {result && <>
        <p><strong>{riskLabels[result.risk_level]}</strong> · {result.risk_score}/100</p>
        {result.red_flags.length > 0 && <ul className="flag-list">{result.red_flags.map(flag =>
          <li key={flag.quote + flag.reason}><blockquote>“{flag.quote}”</blockquote><p>{flag.reason}</p></li>)}</ul>}
        {result.metadata.length > 0 && <details className="details"><summary>Siêu dữ liệu phiên</summary><MetadataRows rows={result.metadata} /></details>}
      </>}
      {alert && <div className="stack">
        <a href="https://www.momo.vn/hoi-dap" target="_blank" rel="noopener noreferrer">Mở Trợ giúp MoMo</a>
        {mode === "microphone" && <ResultActions analysisId={alert.analysis_id} initialSession={null} previewShare canReport={false} sms />}
      </div>}
    </section>
  </div>;
}
