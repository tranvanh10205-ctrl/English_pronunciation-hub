import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "PronunAI — Đánh giá Phát âm Tiếng Anh (TS-TCC + Wav2Vec 2.0)",
  description:
    "Ứng dụng luyện nói & chấm điểm phát âm tiếng Anh 4 tiêu chí dành cho học viên Việt Nam.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="vi">
      <body className="min-h-screen bg-slate-50 text-slate-900 antialiased">
        {children}
      </body>
    </html>
  );
}
