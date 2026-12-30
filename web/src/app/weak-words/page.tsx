import { redirect } from "next/navigation";
import { Navbar } from "@/components/Navbar";
import { WeakWordsClient } from "@/components/WeakWordsClient";
import { createClient } from "@/lib/supabase/server";
import type { UserRole, WeakWordRow } from "@/types/pronunciation";

export const dynamic = "force-dynamic";

export default async function WeakWordsPage() {
  const supabase = await createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();

  if (!user) {
    redirect("/login");
  }

  const [{ data: profile }, { data: words }] = await Promise.all([
    supabase
      .from("users")
      .select("email, full_name, role")
      .eq("id", user.id)
      .single(),
    supabase
      .from("weak_words")
      .select("*")
      .eq("user_id", user.id)
      .order("mastered", { ascending: true })
      .order("miss_count", { ascending: false }),
  ]);

  return (
    <div className="min-h-screen bg-slate-50">
      <Navbar
        email={profile?.email || user.email || ""}
        fullName={profile?.full_name || ""}
        role={(profile?.role as UserRole) || "student"}
      />
      <main className="mx-auto max-w-6xl px-4 py-6">
        <WeakWordsClient words={(words as WeakWordRow[]) || []} />
      </main>
    </div>
  );
}
