"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  BookOpen,
  GraduationCap,
  LineChart,
  LogOut,
  Mic,
  Sparkles,
} from "lucide-react";
import { createClient } from "@/lib/supabase/client";
import type { UserRole } from "@/types/pronunciation";

interface NavbarProps {
  email: string;
  fullName?: string;
  role: UserRole;
}

export function Navbar({ email, fullName, role }: NavbarProps) {
  const pathname = usePathname();
  const router = useRouter();

  const navItems = [
    { href: "/studio", label: "Luyện nói", icon: Mic },
    { href: "/progress", label: "Tiến bộ", icon: LineChart },
    { href: "/weak-words", label: "Sổ tay Từ yếu", icon: BookOpen },
    ...(role === "teacher"
      ? [{ href: "/teacher", label: "Góc Giáo viên", icon: GraduationCap }]
      : []),
  ];

  async function handleSignOut() {
    const supabase = createClient();
    await supabase.auth.signOut();
    router.push("/login");
    router.refresh();
  }

  return (
    <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/90 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3">
        <Link
          href="/studio"
          className="flex items-center gap-2.5 font-bold text-slate-900"
        >
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-600 to-teal-500 text-white shadow-sm">
            <Sparkles className="h-5 w-5" />
          </span>
          <span className="leading-tight">
            <span className="block text-sm font-extrabold tracking-tight">
              PronunAI v2.0
            </span>
            <span className="block text-[11px] font-medium text-slate-500">
              TS-TCC + Wav2Vec 2.0
            </span>
          </span>
        </Link>

        <nav className="flex items-center gap-1 overflow-x-auto">
          {navItems.map(({ href, label, icon: Icon }) => {
            const active = pathname.startsWith(href);
            return (
              <Link
                key={href}
                href={href}
                className={`flex items-center gap-1.5 whitespace-nowrap rounded-xl px-3 py-2 text-xs font-semibold transition sm:text-sm ${
                  active
                    ? "bg-indigo-50 text-indigo-700"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`}
              >
                <Icon className="h-4 w-4" />
                <span>{label}</span>
              </Link>
            );
          })}
        </nav>

        <div className="flex items-center gap-2.5">
          <div className="hidden text-right md:block">
            <p className="text-xs font-semibold text-slate-800">
              {fullName || email}
            </p>
            <p className="text-[11px] font-medium uppercase tracking-wide text-indigo-600">
              {role === "teacher" ? "Giáo viên" : "Học viên"}
            </p>
          </div>
          <button
            type="button"
            onClick={handleSignOut}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 px-3 py-2 text-xs font-semibold text-slate-700 transition hover:border-rose-200 hover:bg-rose-50 hover:text-rose-700"
            title="Đăng xuất"
          >
            <LogOut className="h-4 w-4" />
            <span className="hidden sm:inline">Đăng xuất</span>
          </button>
        </div>
      </div>
    </header>
  );
}
