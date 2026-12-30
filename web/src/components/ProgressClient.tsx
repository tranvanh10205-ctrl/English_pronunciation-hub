"use client";

import { useState } from "react";
import { Play, ShieldCheck } from "lucide-react";
import { createClient } from "@/lib/supabase/client";
import type { AttemptRow } from "@/types/pronunciation";

interface Props {
  attempts: AttemptRow[];
  initialConsent: boolean;
  userId: string;
}

export function ProgressClient({ attempts, initialConsent, userId }: Props) {
  const [consent, setConsent] = useState(initialConsent);
  const [savingConsent, setSavingConsent] = useState(false);
  const [playingId, setPlayingId] = useState<string | null>(null);
  const [audioUrls, setAudioUrls] = useState<Record<string, string>>({});

  const n = attempts.length;
  const avg = (key: "accuracy" | "fluency" | "completeness" | "prosodic") =>
    n ? (attempts.reduce((s, a) => s + Number(a[key]), 0) / n).toFixed(2) : "—";

  async function toggleConsent(nextVal: boolean) {
    setSavingConsent(true);
    setConsent(nextVal);
    const supabase = createClient();
    await supabase
      .from("users")
      .update({ consent_ssl_training: nextVal })
      .eq("id", userId);
    setSavingConsent(false);
  }

  async function handlePlayAudio(attempt: AttemptRow) {
    if (!attempt.audio_storage_path) return;
    if (audioUrls[attempt.id]) {
      setPlayingId(attempt.id);
      return;
    }
    const supabase = createClient();
    const { data } = await supabase.storage
      .from("recordings")
      .createSignedUrl(attempt.audio_storage_path, 300);
    if (data?.signedUrl) {
      setAudioUrls((prev) => ({ ...prev, [attempt.id]: data.signedUrl }));
      setPlayingId(attempt.id);
    }
  }

  // Build simple SVG trend polyline for last 12 attempts (chronological)
  const recent = [...attempts].slice(0, 12).reverse();
  const pointsFor = (key: "accuracy" | "fluency" | "prosodic") => {
    if (recent.length <= 1) return "";
    return recent
      .map((a, i) => {
        const x = (i / (recent.length - 1)) * 560 + 20;
        const y = 140 - (Math.max(0, Math.min(10, Number(a[key]))) / 10) * 120;
        return `${x.toFixed(1)},${y.toFixed(1)}`;
      })
      .join(" ");
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-extrabold text-slate-900">
            Dashboard Tiến bộ Cá nhân
          </h1>
          <p className="mt-1 text-xs text-slate-500">
            Tổng số lượt chấm đã lưu: <strong>{n}</strong> lượt
          </p>
        </div>

        <label className="flex cursor-pointer items-center gap-2.5 rounded-2xl border border-slate-200 bg-white px-4 py-2.5 text-xs shadow-sm">
          <ShieldCheck className="h-4 w-4 text-teal-600" />
          <span className="font-medium text-slate-700">
            Đồng ý đóng góp audio ẩn danh cho huấn luyện TS-TCC SSL giọng Việt
          </span>
          <input
            type="checkbox"
            disabled={savingConsent}
            checked={consent}
            onChange={(e) => toggleConsent(e.target.checked)}
            className="h-4 w-4 rounded border-slate-300 text-teal-600"
          />
        </label>
      </div>

      {/* KPI summary cards */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: "TB Độ chính xác", value: avg("accuracy"), cls: "text-indigo-600" },
          { label: "TB Độ trôi chảy", value: avg("fluency"), cls: "text-teal-600" },
          { label: "TB Độ đầy đủ", value: avg("completeness"), cls: "text-sky-600" },
          { label: "TB Ngữ điệu", value: avg("prosodic"), cls: "text-violet-600" },
        ].map((card) => (
          <div
            key={card.label}
            className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm"
          >
            <p className="text-xs font-bold text-slate-500">{card.label}</p>
            <p className={`mt-1 text-2xl font-extrabold ${card.cls}`}>
              {card.value}
            </p>
          </div>
        ))}
      </div>

      {/* Trend SVG Chart */}
      {recent.length >= 2 && (
        <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-extrabold text-slate-900">
              Xu hướng 12 lượt luyện gần nhất (thang 0–10)
            </h2>
            <div className="flex gap-3 text-[11px] font-semibold">
              <span className="text-indigo-600">● Accuracy</span>
              <span className="text-teal-600">● Fluency</span>
              <span className="text-violet-600">● Prosodic</span>
            </div>
          </div>
          <svg viewBox="0 0 600 160" className="h-44 w-full">
            {[0, 2.5, 5, 7.5, 10].map((tick) => {
              const y = 140 - (tick / 10) * 120;
              return (
                <g key={tick}>
                  <line
                    x1="20"
                    y1={y}
                    x2="580"
                    y2={y}
                    stroke="#e2e8f0"
                    strokeDasharray="4 4"
                  />
                  <text x="2" y={y + 3} fontSize="9" fill="#94a3b8">
                    {tick}
                  </text>
                </g>
              );
            })}
            <polyline
              fill="none"
              stroke="#4f46e5"
              strokeWidth="2.5"
              points={pointsFor("accuracy")}
            />
            <polyline
              fill="none"
              stroke="#0d9488"
              strokeWidth="2.5"
              points={pointsFor("fluency")}
            />
            <polyline
              fill="none"
              stroke="#7c3aed"
              strokeWidth="2.5"
              points={pointsFor("prosodic")}
            />
          </svg>
        </div>
      )}

      {/* History Table */}
      <div className="overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm">
        <div className="border-b border-slate-100 px-5 py-3.5">
          <h2 className="text-sm font-extrabold text-slate-900">
            Lịch sử Chấm điểm & Nhận xét Giáo viên
          </h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-[11px] uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Thời gian</th>
                <th className="px-4 py-3">Acc / Flu / Comp / Pro</th>
                <th className="px-4 py-3">ASR Transcript</th>
                <th className="px-4 py-3">Nhận xét GV</th>
                <th className="px-4 py-3">Audio</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {attempts.map((a) => (
                <tr key={a.id} className="hover:bg-slate-50/70">
                  <td className="whitespace-nowrap px-4 py-3 text-slate-600">
                    {new Date(a.created_at).toLocaleString("vi-VN")}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 font-bold text-slate-800">
                    {Number(a.accuracy).toFixed(1)} /{" "}
                    {Number(a.fluency).toFixed(1)} /{" "}
                    {Number(a.completeness).toFixed(1)} /{" "}
                    {Number(a.prosodic).toFixed(1)}
                  </td>
                  <td className="max-w-xs truncate px-4 py-3 text-slate-600">
                    {a.asr_transcript || "—"}
                  </td>
                  <td className="max-w-xs px-4 py-3 text-indigo-700">
                    {a.teacher_note || <span className="text-slate-400">—</span>}
                  </td>
                  <td className="px-4 py-3">
                    {a.audio_storage_path ? (
                      playingId === a.id && audioUrls[a.id] ? (
                        <audio
                          controls
                          autoPlay
                          src={audioUrls[a.id]}
                          className="h-8 w-44"
                        />
                      ) : (
                        <button
                          type="button"
                          onClick={() => handlePlayAudio(a)}
                          className="inline-flex items-center gap-1 rounded-lg border border-indigo-200 bg-indigo-50 px-2.5 py-1 text-[11px] font-bold text-indigo-700 hover:bg-indigo-100"
                        >
                          <Play className="h-3 w-3" /> Nghe lại
                        </button>
                      )
                    ) : (
                      <span className="text-slate-400">—</span>
                    )}
                  </td>
                </tr>
              ))}
              {attempts.length === 0 && (
                <tr>
                  <td
                    colSpan={5}
                    className="px-4 py-8 text-center text-slate-400"
                  >
                    Chưa có lượt chấm điểm nào.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
