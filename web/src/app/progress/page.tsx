import { redirect } from "next/navigation";
import { Navbar } from "@/components/Navbar";
import { ProgressClient } from "@/components/ProgressClient";
import { createClient } from "@/lib/supabase/server";
import type { AttemptRow, UserRole } from "@/types/pronunciation";

export const dynamic = "force-dynamic";

export default async function ProgressPage() {
  const supabase = await createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();

  if (!user) {
    redirect("/login");
  }

  const [{ data: profile }, { data: attempts }] = await Promise.all([
    supabase
      .from("users")
      .select("email, full_name, role, consent_ssl_training")
      .eq("id", user.id)
      .single(),
    supabase
      .from("attempts")
      .select("*")
      .eq("user_id", user.id)
      .order("created_at", { ascending: false })
      .limit(50),
  ]);

  return (
    <div className="min-h-screen bg-slate-50">
      <Navbar
        email={profile?.email || user.email || ""}
        fullName={profile?.full_name || ""}
        role={(profile?.role as UserRole) || "student"}
      />
      <main className="mx-auto max-w-6xl px-4 py-6">
        <ProgressClient
          attempts={(attempts as AttemptRow[]) || []}
          initialConsent={Boolean(profile?.consent_ssl_training)}
          userId={user.id}
        />
      </main>
    </div>
  );
}
