-- ============================================================================
-- Migration 0003: Explicit Data API Table Privileges for anon & authenticated
-- Note: Row-Level Security (RLS) policies from 0001 still strictly enforce
-- row ownership and teacher-only write rules on every table.
-- ============================================================================

GRANT USAGE ON SCHEMA public TO anon, authenticated;

GRANT SELECT ON public.prompts TO anon, authenticated;
GRANT INSERT, UPDATE, DELETE ON public.prompts TO authenticated;

GRANT SELECT, INSERT, UPDATE, DELETE ON public.users TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.practice_sessions TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.attempts TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.weak_words TO authenticated;

GRANT EXECUTE ON FUNCTION public.is_teacher() TO anon, authenticated;
