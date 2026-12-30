"use client";

import Link from "next/link";
import { CheckCircle2, Mic, Volume2 } from "lucide-react";
import { speakEnglish } from "@/lib/audio/wavEncoder";
import type { WeakWordRow } from "@/types/pronunciation";

export function WeakWordsClient({ words }: { words: WeakWordRow[] }) {
  const activeWords = words.filter((w) => !w.mastered);
  const masteredWords = words.filter((w) => w.mastered);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-extrabold text-slate-900">
            Sổ tay Từ yếu Cá nhân
          </h1>
          <p className="mt-1 text-xs text-slate-500">
            Các từ bị phát âm chưa rõ (mean_prob &lt; 0.65) sẽ tự động lưu tại
            đây. Phát âm đúng liên tiếp 3 lần (&ge; 0.70) để hoàn thành!
          </p>
        </div>
        <div className="flex gap-2 text-xs font-bold">
          <span className="rounded-xl bg-amber-50 px-3 py-1.5 text-amber-800">
            Cần luyện: {activeWords.length}
          </span>
          <span className="rounded-xl bg-emerald-50 px-3 py-1.5 text-emerald-800">
            Đã thành thạo: {masteredWords.length}
          </span>
        </div>
      </div>

      {words.length === 0 ? (
        <div className="rounded-3xl border border-slate-200 bg-white p-10 text-center">
          <p className="text-sm font-semibold text-slate-700">
            Chưa có từ yếu nào được ghi nhận.
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Hãy vào mục Luyện nói và chấm thử một câu mẫu để hệ thống tự động
            tổng hợp các từ cần cải thiện.
          </p>
          <Link
            href="/studio"
            className="mt-4 inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 text-xs font-bold text-white hover:bg-indigo-700"
          >
            <Mic className="h-4 w-4" />
            <span>Đi tới Phòng Luyện nói</span>
          </Link>
        </div>
      ) : (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {words.map((w) => {
            const pct = Math.min(100, Math.round((w.success_streak / 3) * 100));
            return (
              <div
                key={w.id}
                className={`rounded-2xl border p-4 shadow-sm ${
                  w.mastered
                    ? "border-emerald-200 bg-emerald-50/40"
                    : "border-slate-200 bg-white"
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="text-lg font-extrabold text-slate-900">
                      {w.word}
                    </p>
                    <p className="text-[11px] text-slate-500">
                      Sai {w.miss_count} lần • Lần gần nhất:{" "}
                      {w.last_prob != null
                        ? `${Math.round(Number(w.last_prob) * 100)}%`
                        : "—"}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => speakEnglish(w.word, 0.85)}
                    className="rounded-xl border border-indigo-200 bg-indigo-50 p-2 text-indigo-700 hover:bg-indigo-100"
                    title="Nghe phát âm mẫu"
                  >
                    <Volume2 className="h-4 w-4" />
                  </button>
                </div>

                <div className="mt-3">
                  <div className="flex items-center justify-between text-[11px] font-semibold">
                    <span className="text-slate-600">
                      Chuỗi đúng liên tiếp: {w.success_streak}/3
                    </span>
                    {w.mastered && (
                      <span className="inline-flex items-center gap-1 text-emerald-700">
                        <CheckCircle2 className="h-3.5 w-3.5" /> Đã thuộc
                      </span>
                    )}
                  </div>
                  <div className="mt-1.5 h-2 w-full overflow-hidden rounded-full bg-slate-200">
                    <div
                      className={`h-full rounded-full transition-all ${
                        w.mastered ? "bg-emerald-500" : "bg-indigo-500"
                      }`}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>

                <div className="mt-3 flex justify-end">
                  <Link
                    href={`/studio?word=${encodeURIComponent(w.word)}`}
                    className="text-xs font-bold text-indigo-600 hover:text-indigo-800"
                  >
                    Luyện từ này →
                  </Link>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
