"use client";

import { Volume2 } from "lucide-react";
import { speakEnglish } from "@/lib/audio/wavEncoder";
import type { WordAlignment } from "@/types/pronunciation";

interface Props {
  alignments: WordAlignment[];
}

export function WordAlignmentChips({ alignments }: Props) {
  if (!alignments.length) {
    return null;
  }

  return (
    <div className="space-y-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h4 className="text-xs font-bold uppercase tracking-wide text-slate-500">
          Phân tích phát âm từng từ (Bấm vào từ để nghe mẫu)
        </h4>
        <div className="flex items-center gap-3 text-[11px] font-medium text-slate-500">
          <span className="inline-flex items-center gap-1">
            <span className="h-2.5 w-2.5 rounded-full bg-emerald-500" /> Rõ
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="h-2.5 w-2.5 rounded-full bg-amber-500" /> Chưa rõ
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="h-2.5 w-2.5 rounded-full bg-rose-500" /> Thiếu / Yếu
          </span>
        </div>
      </div>

      <div className="flex flex-wrap gap-2">
        {alignments.map((item, idx) => {
          const pct = Math.round((item.mean_prob ?? 0) * 100);
          const colorCls =
            item.status === "missing_or_weak" || pct < 35
              ? "border-rose-200 bg-rose-50 text-rose-800 hover:bg-rose-100"
              : item.status === "unclear" || pct < 65
                ? "border-amber-200 bg-amber-50 text-amber-800 hover:bg-amber-100"
                : "border-emerald-200 bg-emerald-50 text-emerald-800 hover:bg-emerald-100";

          return (
            <button
              key={`${item.word}-${idx}`}
              type="button"
              onClick={() => speakEnglish(item.word, 0.85)}
              title={`Xác suất CTC: ${pct}% (${item.status}) — Bấm để nghe phát âm chuẩn`}
              className={`inline-flex items-center gap-1.5 rounded-xl border px-2.5 py-1 text-xs font-semibold transition ${colorCls}`}
            >
              <span>{item.word}</span>
              <span className="text-[10px] opacity-75">{pct}%</span>
              <Volume2 className="h-3 w-3 opacity-60" />
            </button>
          );
        })}
      </div>
    </div>
  );
}
