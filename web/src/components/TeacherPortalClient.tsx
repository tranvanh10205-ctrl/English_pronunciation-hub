"use client";

import { useState } from "react";
import { Check, Play, PlusCircle, Users } from "lucide-react";
import { createClient } from "@/lib/supabase/client";
import type { AttemptRow, UserProfile } from "@/types/pronunciation";

interface TeacherAttempt extends AttemptRow {
  student_name: string;
  student_email: string;
}

interface Props {
  students: UserProfile[];
  attempts: TeacherAttempt[];
}

export function TeacherPortalClient({ students, attempts }: Props) {
  const [onlyNeedsHelp, setOnlyNeedsHelp] = useState(false);
  const [notes, setNotes] = useState<Record<string, string>>(() =>
    Object.fromEntries(attempts.map((a) => [a.id, a.teacher_note || ""]))
  );
  const [savedId, setSavedId] = useState<string | null>(null);
  const [audioUrls, setAudioUrls] = useState<Record<string, string>>({});

  // Quick add prompt state
  const [topicName, setTopicName] = useState("Custom Class Practice");
  const [part, setPart] = useState<"part1" | "part2" | "part3">("part1");
  const [questionText, setQuestionText] = useState("");
  const [sampleAnswer, setSampleAnswer] = useState("");
  const [promptMsg, setPromptMsg] = useState<string | null>(null);

  const studentStats = students.map((st) => {
    const rows = attempts.filter((a) => a.user_id === st.id);
    const avgAcc = rows.length
      ? rows.reduce((s, r) => s + Number(r.accuracy), 0) / rows.length
      : null;
    return { ...st, count: rows.length, avgAcc };
  });

  const visibleStudents = onlyNeedsHelp
    ? studentStats.filter((s) => s.avgAcc !== null && s.avgAcc < 6.0)
    : studentStats;

  async function saveNote(attemptId: string) {
    const supabase = createClient();
    const { error } = await supabase
      .from("attempts")
      .update({ teacher_note: notes[attemptId] || null })
      .eq("id", attemptId);
    if (!error) {
      setSavedId(attemptId);
      setTimeout(() => setSavedId(null), 2000);
    }
  }

  async function loadAudio(a: TeacherAttempt) {
    if (!a.audio_storage_path) return;
    const supabase = createClient();
    const { data } = await supabase.storage
      .from("recordings")
      .createSignedUrl(a.audio_storage_path, 300);
    if (data?.signedUrl) {
      setAudioUrls((prev) => ({ ...prev, [a.id]: data.signedUrl }));
    }
  }

  async function handleAddPrompt(e: React.FormEvent) {
    e.preventDefault();
    setPromptMsg(null);
    const supabase = createClient();
    const slug = `custom-${Date.now()}`;
    const { error } = await supabase.from("prompts").insert({
      slug,
      topic_name: topicName.trim(),
      part,
      question_text: questionText.trim(),
      sample_answer: sampleAnswer.trim() || null,
      difficulty: "intermediate",
      is_active: true,
    });
    if (error) {
      setPromptMsg(`Lỗi thêm đề: ${error.message}`);
    } else {
      setPromptMsg("Đã thêm câu hỏi mới vào ngân hàng đề lớp học!");
      setQuestionText("");
      setSampleAnswer("");
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="flex items-center gap-2 text-xl font-extrabold text-slate-900">
            <Users className="h-5 w-5 text-indigo-600" />
            Góc Giáo viên — Quản lý Lớp học ({students.length} học viên)
          </h1>
          <p className="mt-1 text-xs text-slate-500">
            Theo dõi điểm trung bình, lọc học viên cần hỗ trợ (Accuracy &lt;
            6.0), nghe lại audio và ghi nhận xét trực tiếp.
          </p>
        </div>
        <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2 text-xs font-bold text-amber-900">
          <input
            type="checkbox"
            checked={onlyNeedsHelp}
            onChange={(e) => setOnlyNeedsHelp(e.target.checked)}
            className="h-4 w-4 rounded border-amber-400 text-amber-600"
          />
          <span>Chỉ hiện học viên cần hỗ trợ (Accuracy &lt; 6.0)</span>
        </label>
      </div>

      {/* Student Roster */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {visibleStudents.map((st) => (
          <div
            key={st.id}
            className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm"
          >
            <p className="truncate text-sm font-bold text-slate-900">
              {st.full_name || st.email}
            </p>
            <p className="truncate text-[11px] text-slate-500">{st.email}</p>
            <div className="mt-2.5 flex items-center justify-between text-xs">
              <span className="text-slate-600">{st.count} lượt luyện</span>
              <span
                className={`font-extrabold ${
                  st.avgAcc === null
                    ? "text-slate-400"
                    : st.avgAcc < 6.0
                      ? "text-rose-600"
                      : "text-emerald-600"
                }`}
              >
                Acc: {st.avgAcc !== null ? st.avgAcc.toFixed(2) : "—"}
              </span>
            </div>
          </div>
        ))}
      </div>

      {/* Recent Class Attempts with inline Teacher Note */}
      <div className="overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm">
        <div className="border-b border-slate-100 px-5 py-3.5">
          <h2 className="text-sm font-extrabold text-slate-900">
            Bài luyện gần đây của lớp
          </h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-[11px] uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Học viên</th>
                <th className="px-4 py-3">Acc / Flu / Comp / Pro</th>
                <th className="px-4 py-3">Audio</th>
                <th className="px-4 py-3">Nhận xét Giáo viên</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {attempts.map((a) => (
                <tr key={a.id}>
                  <td className="px-4 py-3">
                    <p className="font-bold text-slate-900">
                      {a.student_name || a.student_email}
                    </p>
                    <p className="text-[11px] text-slate-400">
                      {new Date(a.created_at).toLocaleString("vi-VN")}
                    </p>
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 font-bold text-slate-800">
                    {Number(a.accuracy).toFixed(1)} /{" "}
                    {Number(a.fluency).toFixed(1)} /{" "}
                    {Number(a.completeness).toFixed(1)} /{" "}
                    {Number(a.prosodic).toFixed(1)}
                  </td>
                  <td className="px-4 py-3">
                    {a.audio_storage_path ? (
                      audioUrls[a.id] ? (
                        <audio
                          controls
                          src={audioUrls[a.id]}
                          className="h-8 w-44"
                        />
                      ) : (
                        <button
                          type="button"
                          onClick={() => loadAudio(a)}
                          className="inline-flex items-center gap-1 rounded-lg border border-indigo-200 bg-indigo-50 px-2.5 py-1 text-[11px] font-bold text-indigo-700"
                        >
                          <Play className="h-3 w-3" /> Nghe
                        </button>
                      )
                    ) : (
                      <span className="text-slate-400">—</span>
                    )}
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-2">
                      <input
                        type="text"
                        value={notes[a.id] || ""}
                        onChange={(e) =>
                          setNotes((prev) => ({
                            ...prev,
                            [a.id]: e.target.value,
                          }))
                        }
                        placeholder="Ghi góp ý phát âm..."
                        className="w-56 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs outline-none focus:border-indigo-500"
                      />
                      <button
                        type="button"
                        onClick={() => saveNote(a.id)}
                        className="inline-flex items-center gap-1 rounded-lg bg-indigo-600 px-2.5 py-1.5 text-[11px] font-bold text-white hover:bg-indigo-700"
                      >
                        {savedId === a.id ? (
                          <Check className="h-3.5 w-3.5" />
                        ) : (
                          "Lưu"
                        )}
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Add New Prompt Form */}
      <form
        onSubmit={handleAddPrompt}
        className="space-y-3 rounded-3xl border border-slate-200 bg-white p-5 shadow-sm"
      >
        <h2 className="flex items-center gap-1.5 text-sm font-extrabold text-slate-900">
          <PlusCircle className="h-4 w-4 text-teal-600" />
          Thêm câu hỏi luyện nói mới cho lớp
        </h2>
        <div className="grid gap-3 sm:grid-cols-2">
          <input
            type="text"
            required
            value={topicName}
            onChange={(e) => setTopicName(e.target.value)}
            placeholder="Tên chủ đề"
            className="rounded-xl border border-slate-300 px-3 py-2 text-xs outline-none focus:border-indigo-500"
          />
          <select
            value={part}
            onChange={(e) =>
              setPart(e.target.value as "part1" | "part2" | "part3")
            }
            className="rounded-xl border border-slate-300 px-3 py-2 text-xs outline-none focus:border-indigo-500"
          >
            <option value="part1">Part 1</option>
            <option value="part2">Part 2</option>
            <option value="part3">Part 3</option>
          </select>
        </div>
        <input
          type="text"
          required
          value={questionText}
          onChange={(e) => setQuestionText(e.target.value)}
          placeholder="Câu hỏi tiếng Anh..."
          className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs outline-none focus:border-indigo-500"
        />
        <textarea
          rows={2}
          value={sampleAnswer}
          onChange={(e) => setSampleAnswer(e.target.value)}
          placeholder="Câu trả lời mẫu để học viên luyện đọc (tùy chọn)..."
          className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs outline-none focus:border-indigo-500"
        />
        <div className="flex items-center justify-between">
          <span className="text-xs font-medium text-teal-700">
            {promptMsg || ""}
          </span>
          <button
            type="submit"
            className="rounded-xl bg-teal-600 px-4 py-2 text-xs font-bold text-white hover:bg-teal-700"
          >
            Thêm vào Ngân hàng đề
          </button>
        </div>
      </form>
    </div>
  );
}
