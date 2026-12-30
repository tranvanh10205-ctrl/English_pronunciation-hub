import { redirect } from "next/navigation";
import { Navbar } from "@/components/Navbar";
import { TeacherPortalClient } from "@/components/TeacherPortalClient";
import { createClient } from "@/lib/supabase/server";
import type { AttemptRow, UserProfile, UserRole } from "@/types/pronunciation";

export const dynamic = "force-dynamic";

export default async function TeacherPage() {
  const supabase = await createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();

  if (!user) {
    redirect("/login");
  }

  const { data: profile } = await supabase
    .from("users")
    .select("email, full_name, role")
    .eq("id", user.id)
    .single();

  const role = (profile?.role as UserRole) || "student";
  if (role !== "teacher") {
    redirect("/studio");
  }

  const [{ data: usersData }, { data: attemptsData }] = await Promise.all([
    supabase
      .from("users")
      .select("*")
      .order("created_at", { ascending: false }),
    supabase
      .from("attempts")
      .select("*")
      .order("created_at", { ascending: false })
      .limit(100),
  ]);

  const usersList = (usersData as UserProfile[]) || [];
  const userMap = new Map(usersList.map((u) => [u.id, u]));
  const enrichedAttempts = ((attemptsData as AttemptRow[]) || []).map((a) => ({
    ...a,
    student_name: userMap.get(a.user_id)?.full_name || "",
    student_email: userMap.get(a.user_id)?.email || a.user_id.slice(0, 8),
  }));

  return (
    <div className="min-h-screen bg-slate-50">
      <Navbar
        email={profile?.email || user.email || ""}
        fullName={profile?.full_name || ""}
        role={role}
      />
      <main className="mx-auto max-w-6xl px-4 py-6">
        <TeacherPortalClient
          students={usersList}
          attempts={enrichedAttempts}
        />
      </main>
    </div>
  );
}
