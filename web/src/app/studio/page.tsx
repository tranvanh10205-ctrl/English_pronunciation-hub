import { redirect } from "next/navigation";
import { Navbar } from "@/components/Navbar";
import { PronunciationStudioClient } from "@/components/PronunciationStudioClient";
import { createClient } from "@/lib/supabase/server";
import type { PromptItem, UserRole } from "@/types/pronunciation";

export const dynamic = "force-dynamic";

export default async function StudioPage({
  searchParams,
}: {
  searchParams: Promise<{ word?: string }>;
}) {
  const params = await searchParams;
  const supabase = await createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();

  if (!user) {
    redirect("/login");
  }

  const [{ data: profile }, { data: prompts }] = await Promise.all([
    supabase
      .from("users")
      .select("email, full_name, role")
      .eq("id", user.id)
      .single(),
    supabase
      .from("prompts")
      .select(
        "id, slug, topic_name, topic_icon, part, order_index, question_text, sample_answer, hints_json, difficulty, is_active"
      )
      .eq("is_active", true)
      .order("slug", { ascending: true }),
  ]);

  const role = (profile?.role as UserRole) || "student";

  return (
    <div className="min-h-screen bg-slate-50">
      <Navbar
        email={profile?.email || user.email || ""}
        fullName={profile?.full_name || ""}
        role={role}
      />
      <main className="mx-auto max-w-6xl px-4 py-6">
        <PronunciationStudioClient
          prompts={(prompts as PromptItem[]) || []}
          initialRefText={params.word ? `Please practice saying ${params.word} clearly.` : undefined}
        />
      </main>
    </div>
  );
}
