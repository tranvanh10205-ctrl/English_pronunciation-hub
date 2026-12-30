export type UserRole = "student" | "teacher";

export interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  target_band: number;
  consent_ssl_training: boolean;
  created_at: string;
}

export interface PromptPart2Hints {
  bullets?: string[];
  outline?: Array<{ label: string; text: string }>;
}

export interface PromptItem {
  id: string;
  slug: string | null;
  topic_name: string;
  topic_icon: string;
  part: "part1" | "part2" | "part3";
  order_index: number;
  question_text: string;
  sample_answer: string | null;
  hints_json: string[] | PromptPart2Hints;
  difficulty: "beginner" | "intermediate" | "advanced";
  is_active: boolean;
}

export interface WordAlignment {
  word: string;
  mean_prob: number;
  min_prob?: number;
  start_sec?: number;
  end_sec?: number;
  status: "good" | "unclear" | "missing_or_weak" | string;
}

export interface CriterionCard {
  score: number;
  range: [number, number];
  level: string;
  reliable: boolean;
  explanation: string;
}

export interface QualityGateResult {
  ok?: boolean;
  passed?: boolean;
  duration_sec?: number;
  active_speech_ratio?: number;
  warnings?: string[];
  issues?: string[];
  [key: string]: unknown;
}

export interface ChunkSummary {
  chunk_index: number;
  start_sec: number;
  end_sec: number;
  duration_sec: number;
  asr_transcript: string | null;
  scores: {
    accuracy: number;
    fluency: number;
    completeness: number;
    prosodic: number;
  };
}

export interface PredictionResponse {
  model_run: string;
  architecture: string;
  device: string;
  has_reference_text: boolean;
  reference_text: string | null;
  asr_transcript: string | null;
  speaking_rate_wpm: number | null;
  was_truncated: boolean;
  duration_sec?: number;
  chunked?: boolean;
  chunk_count?: number;
  chunks?: ChunkSummary[];
  file_name?: string;
  scores: {
    accuracy: number;
    fluency: number;
    completeness: number;
    prosodic: number;
  };
  assessment: {
    criteria: Record<"accuracy" | "fluency" | "completeness" | "prosodic", CriterionCard>;
    overall_summary: {
      derived_score: number;
      range: [number, number];
      level: string;
      note: string;
    };
  };
  quality_gate: QualityGateResult;
  alignment: {
    word_alignments?: WordAlignment[];
    word_coverage?: number;
    mean_token_log_prob?: number;
  } | null;
}

export interface AttemptRow {
  id: string;
  session_id: string | null;
  user_id: string;
  prompt_id: string | null;
  mode: "guided" | "free";
  model_run: string;
  audio_storage_path: string | null;
  duration_sec: number | null;
  accuracy: number;
  fluency: number;
  completeness: number;
  prosodic: number;
  derived_score: number | null;
  asr_transcript: string | null;
  speaking_rate_wpm: number | null;
  quality_gate_json: QualityGateResult;
  word_alignments_json: WordAlignment[];
  teacher_note: string | null;
  created_at: string;
}

export interface WeakWordRow {
  id: string;
  user_id: string;
  word: string;
  miss_count: number;
  success_streak: number;
  last_prob: number | null;
  last_seen_at: string;
  mastered: boolean;
}
