-- ============================================================================
-- Migration 0001: Initial Schema, Triggers, Row-Level Security (RLS) & Storage
-- Project: English Pronunciation Assessment v2.0 (SpeechOcean762 + TS-TCC)
-- Target: Supabase PostgreSQL (Hosted ref: qleqrdktmippjnkpivrh)
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ----------------------------------------------------------------------------
-- 1. Tables
-- ----------------------------------------------------------------------------

-- 1.1 Public user profile linked 1-to-1 with auth.users
CREATE TABLE IF NOT EXISTS public.users (
    id uuid PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    email text NOT NULL,
    full_name text NOT NULL DEFAULT '',
    role text NOT NULL DEFAULT 'student' CHECK (role IN ('student', 'teacher')),
    target_band numeric(3,1) NOT NULL DEFAULT 6.5 CHECK (target_band >= 0.0 AND target_band <= 9.0),
    consent_ssl_training boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

-- 1.2 Speaking practice prompts (IELTS Part 1 / Part 2 / Part 3 or custom drills)
CREATE TABLE IF NOT EXISTS public.prompts (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    slug text UNIQUE,
    topic_name text NOT NULL,
    topic_icon text NOT NULL DEFAULT 'fa-comments',
    part text NOT NULL CHECK (part IN ('part1', 'part2', 'part3')),
    order_index integer NOT NULL DEFAULT 0,
    question_text text NOT NULL,
    sample_answer text,
    hints_json jsonb NOT NULL DEFAULT '[]'::jsonb,
    difficulty text NOT NULL DEFAULT 'intermediate' CHECK (difficulty IN ('beginner', 'intermediate', 'advanced')),
    is_active boolean NOT NULL DEFAULT true,
    created_by uuid REFERENCES public.users(id) ON DELETE SET NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

-- 1.3 Multi-utterance practice sessions (for higher speaker-level reliability)
CREATE TABLE IF NOT EXISTS public.practice_sessions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    started_at timestamptz NOT NULL DEFAULT now(),
    ended_at timestamptz,
    utterance_count integer NOT NULL DEFAULT 0 CHECK (utterance_count >= 0),
    avg_accuracy numeric(4,2) CHECK (avg_accuracy IS NULL OR (avg_accuracy >= 0.0 AND avg_accuracy <= 10.0)),
    avg_fluency numeric(4,2) CHECK (avg_fluency IS NULL OR (avg_fluency >= 0.0 AND avg_fluency <= 10.0)),
    avg_completeness numeric(4,2) CHECK (avg_completeness IS NULL OR (avg_completeness >= 0.0 AND avg_completeness <= 10.0)),
    avg_prosodic numeric(4,2) CHECK (avg_prosodic IS NULL OR (avg_prosodic >= 0.0 AND avg_prosodic <= 10.0)),
    created_at timestamptz NOT NULL DEFAULT now()
);

-- 1.4 Individual pronunciation assessment attempts
CREATE TABLE IF NOT EXISTS public.attempts (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id uuid REFERENCES public.practice_sessions(id) ON DELETE SET NULL,
    user_id uuid NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    prompt_id uuid REFERENCES public.prompts(id) ON DELETE SET NULL,
    mode text NOT NULL DEFAULT 'guided' CHECK (mode IN ('guided', 'free')),
    model_run text NOT NULL DEFAULT 'stage2_w2v2_tstcc_finetune',
    audio_storage_path text,
    duration_sec numeric(6,2) CHECK (duration_sec IS NULL OR duration_sec >= 0.0),
    accuracy numeric(4,2) NOT NULL CHECK (accuracy >= 0.0 AND accuracy <= 10.0),
    fluency numeric(4,2) NOT NULL CHECK (fluency >= 0.0 AND fluency <= 10.0),
    completeness numeric(4,2) NOT NULL CHECK (completeness >= 0.0 AND completeness <= 10.0),
    prosodic numeric(4,2) NOT NULL CHECK (prosodic >= 0.0 AND prosodic <= 10.0),
    derived_score numeric(4,2) CHECK (derived_score IS NULL OR (derived_score >= 0.0 AND derived_score <= 10.0)),
    asr_transcript text,
    speaking_rate_wpm numeric(6,1),
    quality_gate_json jsonb NOT NULL DEFAULT '{}'::jsonb,
    word_alignments_json jsonb NOT NULL DEFAULT '[]'::jsonb,
    teacher_note text,
    created_at timestamptz NOT NULL DEFAULT now()
);

-- 1.5 Personal weak words notebook (spaced mastery tracking)
CREATE TABLE IF NOT EXISTS public.weak_words (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id uuid NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    word text NOT NULL,
    miss_count integer NOT NULL DEFAULT 0 CHECK (miss_count >= 0),
    success_streak integer NOT NULL DEFAULT 0 CHECK (success_streak >= 0),
    last_prob numeric(5,4),
    last_seen_at timestamptz NOT NULL DEFAULT now(),
    mastered boolean NOT NULL DEFAULT false,
    CONSTRAINT weak_words_user_word_unique UNIQUE (user_id, word)
);

-- ----------------------------------------------------------------------------
-- 2. Performance Indexes
-- ----------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_prompts_topic_part ON public.prompts (topic_name, part, order_index);
CREATE INDEX IF NOT EXISTS idx_prompts_active ON public.prompts (is_active) WHERE is_active = true;
CREATE INDEX IF NOT EXISTS idx_sessions_user_started ON public.practice_sessions (user_id, started_at DESC);
CREATE INDEX IF NOT EXISTS idx_attempts_user_created ON public.attempts (user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_attempts_session ON public.attempts (session_id);
CREATE INDEX IF NOT EXISTS idx_attempts_prompt ON public.attempts (prompt_id);
CREATE INDEX IF NOT EXISTS idx_weak_words_user_active ON public.weak_words (user_id, mastered, miss_count DESC);

-- ----------------------------------------------------------------------------
-- 3. Helper Functions & Automated Triggers
-- ----------------------------------------------------------------------------

-- 3.1 Keep updated_at fresh
CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_users_updated_at ON public.users;
CREATE TRIGGER trg_users_updated_at
    BEFORE UPDATE ON public.users
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

DROP TRIGGER IF EXISTS trg_prompts_updated_at ON public.prompts;
CREATE TRIGGER trg_prompts_updated_at
    BEFORE UPDATE ON public.prompts
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 3.2 Security-definer role check (prevents RLS recursion on public.users)
CREATE OR REPLACE FUNCTION public.is_teacher()
RETURNS boolean
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT EXISTS (
        SELECT 1
        FROM public.users
        WHERE id = auth.uid()
          AND role = 'teacher'
    );
$$;

-- 3.3 Prevent non-teachers from escalating their own role via UPDATE
CREATE OR REPLACE FUNCTION public.prevent_role_self_escalation()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
    IF NEW.role IS DISTINCT FROM OLD.role AND NOT public.is_teacher() THEN
        RAISE EXCEPTION 'Only teachers or database admins may change user roles.';
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_users_role_guard ON public.users;
CREATE TRIGGER trg_users_role_guard
    BEFORE UPDATE ON public.users
    FOR EACH ROW EXECUTE FUNCTION public.prevent_role_self_escalation();

-- 3.4 Auto-create public.users profile when a new Supabase Auth user signs up
CREATE OR REPLACE FUNCTION public.handle_new_auth_user()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
    INSERT INTO public.users (id, email, full_name, role)
    VALUES (
        NEW.id,
        COALESCE(NEW.email, ''),
        COALESCE(NEW.raw_user_meta_data->>'full_name', ''),
        'student'
    )
    ON CONFLICT (id) DO NOTHING;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
CREATE TRIGGER on_auth_user_created
    AFTER INSERT ON auth.users
    FOR EACH ROW EXECUTE FUNCTION public.handle_new_auth_user();

-- 3.5 Auto-aggregate practice_sessions when an attempt is inserted
CREATE OR REPLACE FUNCTION public.sync_session_stats_from_attempt()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
    IF NEW.session_id IS NOT NULL THEN
        UPDATE public.practice_sessions ps
        SET
            utterance_count = stats.cnt,
            avg_accuracy = stats.avg_acc,
            avg_fluency = stats.avg_flu,
            avg_completeness = stats.avg_comp,
            avg_prosodic = stats.avg_pro,
            ended_at = now()
        FROM (
            SELECT
                COUNT(*)::integer AS cnt,
                ROUND(AVG(accuracy), 2) AS avg_acc,
                ROUND(AVG(fluency), 2) AS avg_flu,
                ROUND(AVG(completeness), 2) AS avg_comp,
                ROUND(AVG(prosodic), 2) AS avg_pro
            FROM public.attempts
            WHERE session_id = NEW.session_id
        ) AS stats
        WHERE ps.id = NEW.session_id;
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_attempts_sync_session ON public.attempts;
CREATE TRIGGER trg_attempts_sync_session
    AFTER INSERT ON public.attempts
    FOR EACH ROW EXECUTE FUNCTION public.sync_session_stats_from_attempt();

-- 3.6 Auto-update personal weak_words notebook from attempt word_alignments_json
-- Rule (per plan.md):
--   - Unclear / missing_or_weak OR mean_prob < 0.65 -> increment miss_count, reset streak, mastered=false
--   - Existing weak word spoken with mean_prob >= 0.70 -> increment success_streak; mastered=true at streak >= 3
CREATE OR REPLACE FUNCTION public.sync_weak_words_from_attempt()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    item jsonb;
    w text;
    prob numeric(5,4);
    st text;
BEGIN
    IF jsonb_typeof(NEW.word_alignments_json) <> 'array' THEN
        RETURN NEW;
    END IF;

    FOR item IN SELECT * FROM jsonb_array_elements(NEW.word_alignments_json)
    LOOP
        w := lower(trim(COALESCE(item->>'word', '')));
        IF w = '' OR length(w) > 64 THEN
            CONTINUE;
        END IF;

        prob := COALESCE(NULLIF(item->>'mean_prob', '')::numeric, 0.0);
        st := lower(COALESCE(item->>'status', ''));

        IF st IN ('unclear', 'missing_or_weak') OR prob < 0.65 THEN
            INSERT INTO public.weak_words (user_id, word, miss_count, success_streak, last_prob, last_seen_at, mastered)
            VALUES (NEW.user_id, w, 1, 0, prob, now(), false)
            ON CONFLICT (user_id, word) DO UPDATE
            SET
                miss_count = public.weak_words.miss_count + 1,
                success_streak = 0,
                last_prob = EXCLUDED.last_prob,
                last_seen_at = now(),
                mastered = false;
        ELSIF prob >= 0.70 THEN
            UPDATE public.weak_words
            SET
                success_streak = success_streak + 1,
                last_prob = prob,
                last_seen_at = now(),
                mastered = (success_streak + 1 >= 3)
            WHERE user_id = NEW.user_id
              AND word = w;
        END IF;
    END LOOP;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_attempts_sync_weak_words ON public.attempts;
CREATE TRIGGER trg_attempts_sync_weak_words
    AFTER INSERT ON public.attempts
    FOR EACH ROW EXECUTE FUNCTION public.sync_weak_words_from_attempt();

-- ----------------------------------------------------------------------------
-- 4. Row-Level Security (RLS)
-- ----------------------------------------------------------------------------
ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.prompts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.practice_sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.attempts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.weak_words ENABLE ROW LEVEL SECURITY;

-- 4.1 public.users policies
DROP POLICY IF EXISTS "users_select_own_or_teacher" ON public.users;
CREATE POLICY "users_select_own_or_teacher" ON public.users
    FOR SELECT USING (auth.uid() = id OR public.is_teacher());

DROP POLICY IF EXISTS "users_update_own" ON public.users;
CREATE POLICY "users_update_own" ON public.users
    FOR UPDATE USING (auth.uid() = id)
    WITH CHECK (auth.uid() = id);

-- 4.2 public.prompts policies
DROP POLICY IF EXISTS "prompts_select_active" ON public.prompts;
CREATE POLICY "prompts_select_active" ON public.prompts
    FOR SELECT USING (is_active = true OR public.is_teacher());

DROP POLICY IF EXISTS "prompts_teacher_insert" ON public.prompts;
CREATE POLICY "prompts_teacher_insert" ON public.prompts
    FOR INSERT WITH CHECK (public.is_teacher());

DROP POLICY IF EXISTS "prompts_teacher_update" ON public.prompts;
CREATE POLICY "prompts_teacher_update" ON public.prompts
    FOR UPDATE USING (public.is_teacher())
    WITH CHECK (public.is_teacher());

DROP POLICY IF EXISTS "prompts_teacher_delete" ON public.prompts;
CREATE POLICY "prompts_teacher_delete" ON public.prompts
    FOR DELETE USING (public.is_teacher());

-- 4.3 public.practice_sessions policies
DROP POLICY IF EXISTS "sessions_select_own_or_teacher" ON public.practice_sessions;
CREATE POLICY "sessions_select_own_or_teacher" ON public.practice_sessions
    FOR SELECT USING (auth.uid() = user_id OR public.is_teacher());

DROP POLICY IF EXISTS "sessions_insert_own" ON public.practice_sessions;
CREATE POLICY "sessions_insert_own" ON public.practice_sessions
    FOR INSERT WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "sessions_update_own" ON public.practice_sessions;
CREATE POLICY "sessions_update_own" ON public.practice_sessions
    FOR UPDATE USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "sessions_delete_own" ON public.practice_sessions;
CREATE POLICY "sessions_delete_own" ON public.practice_sessions
    FOR DELETE USING (auth.uid() = user_id);

-- 4.4 public.attempts policies
DROP POLICY IF EXISTS "attempts_select_own_or_teacher" ON public.attempts;
CREATE POLICY "attempts_select_own_or_teacher" ON public.attempts
    FOR SELECT USING (auth.uid() = user_id OR public.is_teacher());

DROP POLICY IF EXISTS "attempts_insert_own" ON public.attempts;
CREATE POLICY "attempts_insert_own" ON public.attempts
    FOR INSERT WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "attempts_teacher_note_update" ON public.attempts;
CREATE POLICY "attempts_teacher_note_update" ON public.attempts
    FOR UPDATE USING (public.is_teacher())
    WITH CHECK (public.is_teacher());

DROP POLICY IF EXISTS "attempts_delete_own" ON public.attempts;
CREATE POLICY "attempts_delete_own" ON public.attempts
    FOR DELETE USING (auth.uid() = user_id);

-- 4.5 public.weak_words policies
DROP POLICY IF EXISTS "weak_words_select_own_or_teacher" ON public.weak_words;
CREATE POLICY "weak_words_select_own_or_teacher" ON public.weak_words
    FOR SELECT USING (auth.uid() = user_id OR public.is_teacher());

DROP POLICY IF EXISTS "weak_words_insert_own" ON public.weak_words;
CREATE POLICY "weak_words_insert_own" ON public.weak_words
    FOR INSERT WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "weak_words_update_own" ON public.weak_words;
CREATE POLICY "weak_words_update_own" ON public.weak_words
    FOR UPDATE USING (auth.uid() = user_id)
    WITH CHECK (auth.uid() = user_id);

DROP POLICY IF EXISTS "weak_words_delete_own" ON public.weak_words;
CREATE POLICY "weak_words_delete_own" ON public.weak_words
    FOR DELETE USING (auth.uid() = user_id);

-- ----------------------------------------------------------------------------
-- 5. Private Audio Storage Bucket (`recordings`) + Storage RLS Policies
-- ----------------------------------------------------------------------------
INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES (
    'recordings',
    'recordings',
    false,
    10485760,
    ARRAY['audio/wav', 'audio/x-wav', 'audio/mpeg', 'audio/webm', 'audio/ogg', 'audio/mp4']
)
ON CONFLICT (id) DO UPDATE
SET
    public = EXCLUDED.public,
    file_size_limit = EXCLUDED.file_size_limit,
    allowed_mime_types = EXCLUDED.allowed_mime_types;

DROP POLICY IF EXISTS "recordings_user_insert_own" ON storage.objects;
CREATE POLICY "recordings_user_insert_own" ON storage.objects
    FOR INSERT TO authenticated
    WITH CHECK (
        bucket_id = 'recordings'
        AND (storage.foldername(name))[1] = auth.uid()::text
    );

DROP POLICY IF EXISTS "recordings_user_or_teacher_select" ON storage.objects;
CREATE POLICY "recordings_user_or_teacher_select" ON storage.objects
    FOR SELECT TO authenticated
    USING (
        bucket_id = 'recordings'
        AND (
            (storage.foldername(name))[1] = auth.uid()::text
            OR public.is_teacher()
        )
    );

DROP POLICY IF EXISTS "recordings_user_delete_own" ON storage.objects;
CREATE POLICY "recordings_user_delete_own" ON storage.objects
    FOR DELETE TO authenticated
    USING (
        bucket_id = 'recordings'
        AND (storage.foldername(name))[1] = auth.uid()::text
    );
