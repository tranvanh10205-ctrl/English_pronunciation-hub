import Link from "next/link";
import {
  ArrowRight,
  Award,
  BookOpen,
  Mic,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

export default function HomePage() {
  const features = [
    {
      icon: Mic,
      title: "Ghi âm 16 kHz & Cắt đoạn tự động",
      desc: "Thu âm trực tiếp trên trình duyệt (Web Audio PCM_16) và tự động tách bài nói dài IELTS Part 2 bằng VAD Chunking.",
    },
    {
      icon: Award,
      title: "Chấm 4 tiêu chí chuẩn SpeechOcean762",
      desc: "Đánh giá độc lập Độ chính xác, Độ trôi chảy, Độ đầy đủ và Ngữ điệu bằng Wav2Vec 2.0 + TS-TCC SSL.",
    },
    {
      icon: BookOpen,
      title: "Sổ tay Từ yếu & Nghe mẫu Shadowing",
      desc: "Tự động gom từ bị phát âm chưa rõ (mean_prob < 0.65) và theo dõi chuỗi luyện đúng 3 lần liên tiếp.",
    },
    {
      icon: ShieldCheck,
      title: "Phân quyền Học viên & Giáo viên (RLS)",
      desc: "Dữ liệu lưu riêng trên Supabase PostgreSQL + Storage private, hỗ trợ lớp học ~20 học viên.",
    },
  ];

  return (
    <main className="min-h-screen bg-gradient-to-b from-indigo-50/70 via-white to-slate-50">
      <div className="mx-auto max-w-5xl px-4 py-16 sm:py-24">
        <div className="text-center">
          <span className="inline-flex items-center gap-2 rounded-full border border-indigo-200 bg-indigo-50 px-4 py-1.5 text-xs font-bold text-indigo-700">
            <Sparkles className="h-3.5 w-3.5" />
            Phiên bản 2.0 • Next.js + Supabase + TS-TCC FastAPI
          </span>
          <h1 className="mt-6 text-3xl font-extrabold tracking-tight text-slate-900 sm:text-5xl">
            Hệ thống Đánh giá Phát âm Tiếng Anh Tự động
          </h1>
          <p className="mx-auto mt-4 max-w-2xl text-base text-slate-600 sm:text-lg">
            Luyện nói IELTS Part 1–2–3 với 77 câu hỏi mẫu, chấm điểm chi tiết
            từng từ bằng Forced Alignment CTC và theo dõi tiến bộ cá nhân mỗi
            ngày.
          </p>

          <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
            <Link
              href="/studio"
              className="inline-flex items-center gap-2 rounded-2xl bg-gradient-to-r from-indigo-600 to-teal-500 px-6 py-3.5 text-sm font-bold text-white shadow-md transition hover:from-indigo-700 hover:to-teal-600"
            >
              <span>Bắt đầu Luyện nói</span>
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              href="/login"
              className="inline-flex items-center gap-2 rounded-2xl border border-slate-300 bg-white px-6 py-3.5 text-sm font-bold text-slate-700 transition hover:border-indigo-300 hover:text-indigo-700"
            >
              Đăng nhập / Tạo tài khoản
            </Link>
          </div>
        </div>

        <div className="mt-16 grid gap-5 sm:grid-cols-2">
          {features.map(({ icon: Icon, title, desc }) => (
            <div
              key={title}
              className="rounded-3xl border border-slate-200/80 bg-white p-6 shadow-sm"
            >
              <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-600">
                <Icon className="h-5 w-5" />
              </div>
              <h2 className="mt-4 text-base font-bold text-slate-900">
                {title}
              </h2>
              <p className="mt-1.5 text-sm leading-relaxed text-slate-600">
                {desc}
              </p>
            </div>
          ))}
        </div>
      </div>
    </main>
  );
}
