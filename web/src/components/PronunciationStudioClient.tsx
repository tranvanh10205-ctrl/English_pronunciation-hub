"use client";

import { useMemo, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Cpu,
  Layers,
  Volume2,
  VolumeX,
} from "lucide-react";
import { AudioRecorderCard } from "@/components/AudioRecorderCard";
import { WordAlignmentChips } from "@/components/WordAlignmentChips";
import { speakEnglish, stopSpeaking } from "@/lib/audio/wavEncoder";
import type { PredictionResponse, PromptItem } from "@/types/pronunciation";

interface Props {
  prompts: PromptItem[];
  initialRefText?: string;
}

const SCORE_LABELS: Record<
  "accuracy" | "fluency" | "completeness" | "prosodic",
  { vn: string; color: string }
> = {
  accuracy: { vn: "Độ chính xác", color: "text-indigo-600" },
  fluency: { vn: "Độ trôi chảy", color: "text-teal-600" },
  completeness: { vn: "Độ đầy đủ", color: "text-sky-600" },
  prosodic: { vn: "Ngữ điệu", color: "text-violet-600" },
};

export function PronunciationStudioClient({ prompts, initialRefText }: Props) {
  const topics = useMemo(() => {
    const unique: string[] = [];
    for (const p of prompts) {
      if (!unique.includes(p.topic_name)) unique.push(p.topic_name);
    }
    return unique;
  }, [prompts]);

  const [selectedTopic, setSelectedTopic] = useState<string>(topics[0] ?? "");
  const [selectedPart, setSelectedPart] = useState<"part1" | "part2" | "part3">(
    "part1"
  );
  const [selectedPromptId, setSelectedPromptId] = useState<string>(
    prompts[0]?.id ?? ""
  );
  const [referenceText, setReferenceText] = useState<string>(
    initialRefText || prompts[0]?.sample_answer || ""
  );
  const [modelRun, setModelRun] = useState<string>("stage2_w2v2_tstcc_rnc_v2");
  const [enableChunking, setEnableChunking] = useState<boolean>(true);
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [result, setResult] = useState<PredictionResponse | null>(null);
  const [savedNotice, setSavedNotice] = useState<string | null>(null);

  const filteredPrompts = useMemo(
    () =>
      prompts.filter(
        (p) => p.topic_name === selectedTopic && p.part === selectedPart
      ),
    [prompts, selectedTopic, selectedPart]
  );

  const activePrompt =
    prompts.find((p) => p.id === selectedPromptId) ?? filteredPrompts[0] ?? null;

  function handleSelectTopic(topic: string) {
    setSelectedTopic(topic);
    const first = prompts.find(
      (p) => p.topic_name === topic && p.part === selectedPart
    );
    if (first) {
      setSelectedPromptId(first.id);
      setReferenceText(first.sample_answer || "");
    }
  }

  function handleSelectPart(part: "part1" | "part2" | "part3") {
    setSelectedPart(part);
    const first = prompts.find(
      (p) => p.topic_name === selectedTopic && p.part === part
    );
    if (first) {
      setSelectedPromptId(first.id);
      setReferenceText(first.sample_answer || "");
    }
  }

  function handleSelectPrompt(p: PromptItem) {
    setSelectedPromptId(p.id);
    setReferenceText(p.sample_answer || "");
  }

  async function handleSubmitAudio(blob: Blob, fileName: string) {
    setIsSubmitting(true);
    setErrorMsg(null);
    setSavedNotice(null);

    try {
      const form = new FormData();
      form.append("file", blob, fileName);
      if (referenceText.trim()) {
        form.append("reference_text", referenceText.trim());
      }
      if (activePrompt?.id) {
        form.append("prompt_id", activePrompt.id);
      }
      form.append("model_run", modelRun);
      form.append("enable_chunking", enableChunking ? "true" : "false");

      const res = await fetch("/api/assess", {
        method: "POST",
        body: form,
      });
      const data = await res.json();
      if (!res.ok) {
        setErrorMsg(data.detail || `Lỗi chấm điểm (HTTP ${res.status})`);
        return;
      }

      setResult(data.prediction as PredictionResponse);
      setSavedNotice(
        data.saved
          ? "Đã lưu kết quả, file thu âm và cập nhật Sổ tay Từ yếu vào Supabase."
          : `Đã chấm xong (cảnh báo lưu DB: ${data.db_warning || "chưa rõ"}).`
      );
    } catch (err) {
      setErrorMsg(
        err instanceof Error
          ? err.message
          : "Không thể gửi yêu cầu chấm điểm."
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-12">
      {/* Sidebar: Topic & Question Picker */}
      <aside className="space-y-4 lg:col-span-4">
        <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
          <h2 className="text-sm font-extrabold text-slate-900">
            1. Chọn Chủ đề IELTS ({topics.length} chủ đề)
          </h2>
          <select
            value={selectedTopic}
            onChange={(e) => handleSelectTopic(e.target.value)}
            className="mt-2.5 w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-xs font-semibold text-slate-800 outline-none focus:border-indigo-500"
          >
            {topics.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>

          <div className="mt-3 grid grid-cols-3 gap-1.5 rounded-xl bg-slate-100 p-1 text-xs font-bold">
            {(["part1", "part2", "part3"] as const).map((part) => (
              <button
                key={part}
                type="button"
                onClick={() => handleSelectPart(part)}
                className={`rounded-lg py-1.5 uppercase transition ${
                  selectedPart === part
                    ? "bg-white text-indigo-700 shadow-sm"
                    : "text-slate-500 hover:text-slate-800"
                }`}
              >
                {part.replace("part", "Part ")}
              </button>
            ))}
          </div>

          <div className="mt-3 space-y-2">
            {filteredPrompts.map((p, idx) => {
              const selected = activePrompt?.id === p.id;
              return (
                <button
                  key={p.id}
                  type="button"
                  onClick={() => handleSelectPrompt(p)}
                  className={`w-full rounded-2xl border p-3 text-left text-xs transition ${
                    selected
                      ? "border-indigo-400 bg-indigo-50/70 text-indigo-950"
                      : "border-slate-200 bg-white text-slate-700 hover:border-slate-300 hover:bg-slate-50"
                  }`}
                >
                  <p className="font-bold">
                    Q{idx + 1}. {p.question_text}
                  </p>
                </button>
              );
            })}
            {filteredPrompts.length === 0 && (
              <p className="py-4 text-center text-xs text-slate-400">
                Chưa có câu hỏi cho mục này.
              </p>
            )}
          </div>
        </div>

        {/* Model & Chunking settings */}
        <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
          <h3 className="flex items-center gap-1.5 text-xs font-extrabold uppercase tracking-wide text-slate-700">
            <Cpu className="h-4 w-4 text-indigo-600" />
            Cấu hình Mô hình AI
          </h3>
          <select
            value={modelRun}
            onChange={(e) => setModelRun(e.target.value)}
            className="mt-2.5 w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-xs font-semibold text-slate-800 outline-none focus:border-indigo-500"
          >
            <option value="stage2_w2v2_tstcc_rnc_v2">
              Phase 4 SOTA: Wav2Vec 2.0 + TS-TCC SSL + RnC (Mặc định)
            </option>
            <option value="stage1_supervised_bigru_cccmse">
              Stage 1 BiGRU 163-ch (Nhanh • Độ trễ thấp)
            </option>
          </select>

          <label className="mt-3 flex cursor-pointer items-center gap-2 text-xs font-medium text-slate-600">
            <input
              type="checkbox"
              checked={enableChunking}
              onChange={(e) => setEnableChunking(e.target.checked)}
              className="h-4 w-4 rounded border-slate-300 text-indigo-600"
            />
            <span>Tự động cắt đoạn VAD cho bài nói dài (&gt;10s)</span>
          </label>
        </div>
      </aside>

      {/* Main Studio Panel */}
      <section className="space-y-5 lg:col-span-8">
        {/* Prompt & Shadowing Card */}
        <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <span className="inline-block rounded-full bg-indigo-50 px-3 py-1 text-[11px] font-bold uppercase text-indigo-700">
                {activePrompt
                  ? `${activePrompt.part.toUpperCase()} • ${activePrompt.difficulty}`
                  : "Free Speech"}
              </span>
              <h1 className="mt-2 text-lg font-extrabold text-slate-900">
                {activePrompt?.question_text ||
                  "Luyện nói tự do hoặc nhập câu mẫu bên dưới"}
              </h1>
            </div>

            {referenceText.trim() && (
              <div className="flex items-center gap-1.5">
                <button
                  type="button"
                  onClick={() => speakEnglish(referenceText, 0.82)}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-teal-200 bg-teal-50 px-3 py-1.5 text-xs font-bold text-teal-800 transition hover:bg-teal-100"
                >
                  <Volume2 className="h-3.5 w-3.5" />
                  <span>Nghe chậm (0.8x)</span>
                </button>
                <button
                  type="button"
                  onClick={() => speakEnglish(referenceText, 1.0)}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-bold text-indigo-800 transition hover:bg-indigo-100"
                >
                  <Volume2 className="h-3.5 w-3.5" />
                  <span>Nghe chuẩn</span>
                </button>
                <button
                  type="button"
                  onClick={stopSpeaking}
                  className="rounded-xl border border-slate-200 p-1.5 text-slate-500 hover:bg-slate-100"
                  title="Dừng đọc mẫu"
                >
                  <VolumeX className="h-3.5 w-3.5" />
                </button>
              </div>
            )}
          </div>

          <div className="mt-4">
            <div className="flex items-center justify-between">
              <label className="text-xs font-bold text-slate-700">
                Câu mẫu đối chiếu (để trống nếu muốn chấm chế độ Nói tự do / Free
                Speech)
              </label>
              {referenceText && (
                <button
                  type="button"
                  onClick={() => setReferenceText("")}
                  className="text-[11px] font-semibold text-slate-500 hover:text-rose-600"
                >
                  Xóa để nói tự do
                </button>
              )}
            </div>
            <textarea
              rows={3}
              value={referenceText}
              onChange={(e) => setReferenceText(e.target.value)}
              placeholder="Nhập câu tiếng Anh mẫu để nhận phân tích từng từ (CTC Word Alignment)..."
              className="mt-1.5 w-full rounded-2xl border border-slate-300 bg-slate-50/60 p-3 text-sm leading-relaxed text-slate-800 outline-none focus:border-indigo-500 focus:bg-white"
            />
          </div>

          <div className="mt-4">
            <AudioRecorderCard
              onSubmitAudio={handleSubmitAudio}
              isSubmitting={isSubmitting}
            />
          </div>

          {errorMsg && (
            <div className="mt-4 flex items-start gap-2 rounded-2xl border border-rose-200 bg-rose-50 p-3.5 text-xs font-medium text-rose-800">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
              <span>{errorMsg}</span>
            </div>
          )}

          {savedNotice && (
            <div className="mt-4 flex items-center gap-2 rounded-2xl border border-emerald-200 bg-emerald-50 p-3 text-xs font-semibold text-emerald-800">
              <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
              <span>{savedNotice}</span>
            </div>
          )}
        </div>

        {/* AI Result Panel */}
        {result && (
          <div className="space-y-5 rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
              <div>
                <h2 className="text-base font-extrabold text-slate-900">
                  Kết quả Chấm điểm Phát âm AI
                </h2>
                <p className="mt-0.5 text-xs text-slate-500">
                  Mô hình: <code>{result.model_run}</code>
                  {result.speaking_rate_wpm
                    ? ` • Tốc độ nói: ${result.speaking_rate_wpm} WPM`
                    : ""}
                  {result.chunked
                    ? ` • VAD Chunking: ${result.chunk_count} đoạn`
                    : ""}
                </p>
              </div>
              <div className="rounded-2xl bg-gradient-to-r from-indigo-600 to-teal-500 px-4 py-2 text-right text-white">
                <p className="text-[10px] font-bold uppercase opacity-85">
                  Điểm tổng hợp tham khảo
                </p>
                <p className="text-xl font-extrabold">
                  {result.assessment.overall_summary.derived_score.toFixed(2)} /
                  10
                </p>
              </div>
            </div>

            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {(
                ["accuracy", "fluency", "completeness", "prosodic"] as const
              ).map((key) => {
                const card = result.assessment.criteria[key];
                const meta = SCORE_LABELS[key];
                return (
                  <div
                    key={key}
                    className="rounded-2xl border border-slate-200 bg-slate-50/70 p-4"
                  >
                    <p className="text-xs font-bold text-slate-500">
                      {meta.vn}
                    </p>
                    <p className={`mt-1 text-2xl font-extrabold ${meta.color}`}>
                      {card.score.toFixed(2)}
                    </p>
                    <p className="mt-1 text-[11px] font-semibold text-slate-700">
                      {card.level}
                    </p>
                    <p className="mt-1.5 text-[11px] leading-snug text-slate-500">
                      {card.explanation}
                    </p>
                  </div>
                );
              })}
            </div>

            {result.asr_transcript && (
              <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
                <p className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
                  Nội dung AI nghe được (Wav2Vec 2.0 ASR)
                </p>
                <p className="mt-1 text-sm font-medium text-slate-800">
                  {result.asr_transcript}
                </p>
              </div>
            )}

            {result.alignment?.word_alignments && (
              <WordAlignmentChips
                alignments={result.alignment.word_alignments}
              />
            )}

            {result.chunked && result.chunks && result.chunks.length > 0 && (
              <div className="rounded-2xl border border-indigo-100 bg-indigo-50/40 p-4">
                <p className="flex items-center gap-1.5 text-xs font-bold text-indigo-900">
                  <Layers className="h-4 w-4 text-indigo-600" />
                  Chi tiết từng đoạn VAD ({result.chunks.length} đoạn)
                </p>
                <div className="mt-2.5 grid gap-2 sm:grid-cols-2">
                  {result.chunks.map((c) => (
                    <div
                      key={c.chunk_index}
                      className="rounded-xl border border-indigo-100 bg-white p-3 text-xs"
                    >
                      <p className="font-bold text-slate-800">
                        Đoạn {c.chunk_index + 1} ({c.start_sec.toFixed(1)}s –{" "}
                        {c.end_sec.toFixed(1)}s)
                      </p>
                      <p className="mt-1 text-[11px] text-slate-600">
                        Acc {c.scores.accuracy} • Flu {c.scores.fluency} • Pro{" "}
                        {c.scores.prosodic}
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </section>
    </div>
  );
}
