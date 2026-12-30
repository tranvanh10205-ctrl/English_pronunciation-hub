import { NextResponse } from "next/server";
import { createClient } from "@/lib/supabase/server";
import type { PredictionResponse } from "@/types/pronunciation";

const MAX_UPLOAD_BYTES = 10 * 1024 * 1024; // 10 MB

export async function POST(request: Request) {
  const supabase = await createClient();
  const {
    data: { user },
    error: authError,
  } = await supabase.auth.getUser();

  if (authError || !user) {
    return NextResponse.json(
      { detail: "Vui lòng đăng nhập để chấm điểm và lưu lịch sử luyện nói." },
      { status: 401 }
    );
  }

  let incomingForm: FormData;
  try {
    incomingForm = await request.formData();
  } catch {
    return NextResponse.json(
      { detail: "Dữ liệu tải lên không hợp lệ (cần multipart/form-data)." },
      { status: 400 }
    );
  }

  const file = incomingForm.get("file");
  if (!(file instanceof File) || file.size === 0) {
    return NextResponse.json(
      { detail: "Thiếu file âm thanh hoặc file rỗng." },
      { status: 400 }
    );
  }
  if (file.size > MAX_UPLOAD_BYTES) {
    return NextResponse.json(
      { detail: "File âm thanh vượt quá giới hạn 10 MB." },
      { status: 413 }
    );
  }

  const referenceText = String(incomingForm.get("reference_text") || "").trim();
  const promptIdRaw = String(incomingForm.get("prompt_id") || "").trim();
  const sessionIdRaw = String(incomingForm.get("session_id") || "").trim();
  const mode = referenceText ? "guided" : "free";
  const modelRun = String(
    incomingForm.get("model_run") || "stage2_w2v2_tstcc_rnc_v2"
  ).trim();
  const enableChunking = String(
    incomingForm.get("enable_chunking") ?? "true"
  ).trim();

  // 1. Forward audio to FastAPI AI Backend with server-only X-API-Key
  const aiBase = (process.env.AI_API_BASE_URL || "http://127.0.0.1:8000").replace(
    /\/+$/,
    ""
  );
  const aiSecret = (process.env.AI_API_SECRET || "").trim();

  const forwardForm = new FormData();
  forwardForm.append("file", file, file.name || "recording.wav");
  if (referenceText) {
    forwardForm.append("reference_text", referenceText);
  }
  forwardForm.append("model_run", modelRun);
  forwardForm.append("enable_chunking", enableChunking);

  const headers: Record<string, string> = {
    "X-User-Id": user.id,
  };
  if (aiSecret) {
    headers["X-API-Key"] = aiSecret;
  }

  let prediction: PredictionResponse;
  try {
    const aiRes = await fetch(`${aiBase}/api/predict`, {
      method: "POST",
      headers,
      body: forwardForm,
      signal: AbortSignal.timeout(90000),
    });

    if (!aiRes.ok) {
      let errDetail = `AI Backend lỗi HTTP ${aiRes.status}`;
      try {
        const errJson = await aiRes.json();
        if (errJson?.detail) errDetail = String(errJson.detail);
      } catch {
        // ignore JSON parse failure
      }
      return NextResponse.json({ detail: errDetail }, { status: aiRes.status });
    }

    prediction = (await aiRes.json()) as PredictionResponse;
  } catch (err) {
    return NextResponse.json(
      {
        detail:
          err instanceof Error
            ? `Không kết nối được AI Backend (${aiBase}): ${err.message}`
            : "Không kết nối được AI Backend.",
      },
      { status: 503 }
    );
  }

  // 2. Upload recording to private Supabase Storage bucket (`recordings/<user_id>/...`)
  let audioStoragePath: string | null = null;
  try {
    const ext = (file.name.split(".").pop() || "wav").toLowerCase();
    const safeExt = ["wav", "mp3", "webm", "ogg", "m4a"].includes(ext)
      ? ext
      : "wav";
    const storagePath = `${user.id}/${Date.now()}_${crypto.randomUUID()}.${safeExt}`;
    const bytes = new Uint8Array(await file.arrayBuffer());
    const { error: uploadErr } = await supabase.storage
      .from("recordings")
      .upload(storagePath, bytes, {
        contentType: file.type || "audio/wav",
        upsert: false,
      });
    if (!uploadErr) {
      audioStoragePath = storagePath;
    }
  } catch {
    // Non-fatal: still persist scores & alignments even if storage upload fails
  }

  // 3. Persist attempt into PostgreSQL (triggers auto-update practice_sessions & weak_words)
  const wordAlignments = prediction.alignment?.word_alignments ?? [];
  const derivedScore = prediction.assessment?.overall_summary?.derived_score ?? null;

  const { data: savedAttempt, error: dbErr } = await supabase
    .from("attempts")
    .insert({
      user_id: user.id,
      session_id: sessionIdRaw || null,
      prompt_id: promptIdRaw || null,
      mode,
      model_run: prediction.model_run,
      audio_storage_path: audioStoragePath,
      duration_sec: prediction.duration_sec ?? null,
      accuracy: prediction.scores.accuracy,
      fluency: prediction.scores.fluency,
      completeness: prediction.scores.completeness,
      prosodic: prediction.scores.prosodic,
      derived_score: derivedScore,
      asr_transcript: prediction.asr_transcript,
      speaking_rate_wpm: prediction.speaking_rate_wpm,
      quality_gate_json: prediction.quality_gate ?? {},
      word_alignments_json: wordAlignments,
    })
    .select("id, created_at")
    .single();

  return NextResponse.json({
    prediction,
    saved: !dbErr,
    attempt_id: savedAttempt?.id ?? null,
    audio_storage_path: audioStoragePath,
    db_warning: dbErr ? dbErr.message : null,
  });
}
