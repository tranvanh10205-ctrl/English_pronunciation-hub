"""Generate the comprehensive v2.0 step-by-step Word log (Ideas + Core Code + Benchmarks).

Outputs: `d:\\CĐ\\nhat_ky_trien_khai_v2.docx`
Security rule: NEVER reads `.env` or embeds any secret keys/passwords.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor


def _set_cell_bg(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def _set_table_borders(table, color: str = "CBD5E1") -> None:
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for border_name in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{border_name}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        borders.append(el)
    tblPr.append(borders)


def _add_styled_table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(table)

    hdr_cells = table.rows[0].cells
    for idx, text in enumerate(headers):
        _set_cell_bg(hdr_cells[idx], "1E3A8A")
        p = hdr_cells[idx].paragraphs[0]
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(text)
        run.bold = True
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for r_idx, row_vals in enumerate(rows):
        cells = table.add_row().cells
        bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row_vals):
            _set_cell_bg(cells[c_idx], bg)
            p = cells[c_idx].paragraphs[0]
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            run = p.add_run(val)
            run.font.size = Pt(9.0)
    doc.add_paragraph()


def _add_idea_box(doc: Document, title: str, text: str) -> None:
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(table, color="93C5FD")
    cell = table.rows[0].cells[0]
    _set_cell_bg(cell, "EFF6FF")
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(5)
    p.paragraph_format.space_after = Pt(5)
    r1 = p.add_run(f"Ý TƯỞNG — {title}:\n")
    r1.bold = True
    r1.font.size = Pt(10)
    r1.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
    r2 = p.add_run(text)
    r2.font.size = Pt(10)
    r2.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
    doc.add_paragraph()


def _add_code_box(doc: Document, caption: str, code: str) -> None:
    cap = doc.add_paragraph()
    cap.paragraph_format.space_before = Pt(3)
    cap.paragraph_format.space_after = Pt(2)
    r = cap.add_run(f"Code chính — {caption}")
    r.bold = True
    r.font.size = Pt(9.5)
    r.font.color.rgb = RGBColor(0x0F, 0x76, 0x6E)

    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(table, color="CBD5E1")
    cell = table.rows[0].cells[0]
    _set_cell_bg(cell, "F1F5F9")
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(5)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.line_spacing = 1.05
    run = p.add_run(code.strip("\n"))
    run.font.name = "Consolas"
    run.font.size = Pt(8.3)
    run.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
    doc.add_paragraph()


def _add_bullet(doc: Document, lead: str, body: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(3)
    r1 = p.add_run(lead)
    r1.bold = True
    r1.font.size = Pt(10)
    r2 = p.add_run(body)
    r2.font.size = Pt(10)


def build_progress_docx(output_path: Path, project_root: Path) -> None:
    doc = Document()

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)

    for section in doc.sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.8)
        section.right_margin = Inches(0.8)

    # Cover Title
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    t_run = title_p.add_run(
        "NHẬT KÝ TRIỂN KHAI CHI TIẾT DỰ ÁN V2.0\n"
        "HỆ THỐNG ĐÁNH GIÁ PHÁT ÂM TIẾNG ANH TỰ ĐỘNG\n"
        "(Ý TƯỞNG KHOA HỌC — CODE CHÍNH TỪNG BƯỚC — KẾT QUẢ KIỂM ĐỊNH)"
    )
    t_run.bold = True
    t_run.font.size = Pt(16)
    t_run.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)

    sub_p = doc.add_paragraph()
    sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    s_run = sub_p.add_run(
        "Kiến trúc 3 tầng: Next.js (Vercel) + Supabase Cloud (PostgreSQL/Auth/Storage) + FastAPI AI (TS-TCC + Rank-N-Contrast + Wav2Vec 2.0)\n"
        f"Cập nhật lần cuối: {datetime.now().strftime('%d/%m/%Y %H:%M')}"
    )
    s_run.italic = True
    s_run.font.size = Pt(9.5)
    s_run.font.color.rgb = RGBColor(0x47, 0x55, 0x69)

    # =========================================================================
    # SECTION 1: MASTER OVERVIEW TABLE
    # =========================================================================
    doc.add_heading("1. Tổng quan Lộ trình & Tiến độ Toàn bộ Dự án v2.0", level=1)
    doc.add_paragraph(
        "Tài liệu này lưu trữ trọn vẹn quá trình nâng cấp hệ thống từ phiên bản nghiên cứu v1.0 thành ứng dụng thực tế "
        "v2.0 phục vụ lớp học ~20 người dùng Việt Nam, với mỗi bước đều nêu rõ: (1) Ý tưởng & vấn đề cần giải quyết, "
        "(2) Đoạn mã nguồn cốt lõi (Core Code) và (3) Kết quả kiểm thử / thực nghiệm định lượng."
    )

    _add_styled_table(
        doc,
        ["Giai đoạn", "Trọng tâm Triển khai", "Trạng thái", "Kết quả Kiểm định Thực tế"],
        [
            [
                "Bước 0\nChuẩn bị",
                "Đọc info.docx (Supabase ref qleqrdktmippjnkpivrh), kiểm tra Python .venv, Git, Node.js, cấu hình .gitignore & .env an toàn.",
                "HOÀN THÀNH",
                "Python 3.13.9 CUDA; Node.js v26.15.1 / npm 11.21.3; .env được tách khỏi Git.",
            ],
            [
                "Giai đoạn 1\nSupabase DB &\nAI Backend v2",
                "5 bảng PostgreSQL + RLS + Triggers + Storage private + 77 câu hỏi IELTS; nâng cấp FastAPI (Auth, Semaphore(2), 10 MB, Rate Limit, VAD Chunking).",
                "HOÀN THÀNH",
                "Đã chạy 2 file SQL trên Supabase Cloud; pytest 9/9 PASS (tổng 26/26 PASS).",
            ],
            [
                "Giai đoạn 2\nFrontend Next.js\n(web/)",
                "Next.js 15.5.31 App Router + @supabase/ssr + BFF /api/assess + Ghi âm WAV 16kHz + Studio + Sổ tay Từ yếu + Tiến bộ + Góc Giáo viên.",
                "HOÀN THÀNH",
                "tsc --noEmit 0 lỗi; ESLint 0 lỗi; next build thành công 7/7 trang trong 6.4s.",
            ],
            [
                "Giai đoạn 3\nCI/CD & Model\nQuality Gate",
                "GitHub Actions ci.yml (SQL/Secret/Backend/Frontend), deploy.yml (GHCR + Smoke Test), scripts/verify_model_gate.py.",
                "HOÀN THÀNH",
                "Model Quality Gate tự động chặn phát hành nếu tụt tương quan hoặc lỗi completeness.",
            ],
            [
                "Giai đoạn 4\nDữ liệu VN &\nTS-TCC + RnC v2",
                "Pronunciation-Preserving Augmentations, Completeness Hard Negatives, Rank-N-Contrast (RnC), VN Corpus Curator (L2-ARCTIC/EdAcc/In-Domain), huấn luyện GPU & đánh giá Test.",
                "HOÀN THÀNH\n(SOTA mới)",
                "Spk PCC vọt lên 0.8755 / 0.9047 / 0.9013; Completeness Gap = 4.14 điểm; Model Gate 7/7 PASS.",
            ],
        ],
    )

    # =========================================================================
    # SECTION 2: PHASE 1
    # =========================================================================
    doc.add_heading("2. Giai đoạn 1: Cơ sở Dữ liệu Riêng (Supabase) & Nâng cấp AI Backend", level=1)

    doc.add_heading("2.1. Thiết kế 5 bảng PostgreSQL, Bảo mật RLS & Triggers Tự động", level=2)
    _add_idea_box(
        doc,
        "Tại sao dùng RLS và Trigger trực tiếp trong PostgreSQL?",
        "Với lớp học ~20 người dùng gồm Học viên và Giáo viên, nếu chỉ kiểm tra quyền ở giao diện web thì rất dễ lộ dữ liệu. "
        "Ta bật Row-Level Security (RLS) ở tầng Database để học viên A tuyệt đối không đọc được bài của học viên B, còn Giáo viên "
        "(kiểm tra qua hàm SECURITY DEFINER `public.is_teacher()`) được xem toàn lớp và ghi `teacher_note`. "
        "Ngoài ra, Trigger `trg_attempts_sync_weak_words` tự động lọc các từ bị tô Đỏ/Cam (`mean_prob < 0.65`) sau mỗi lượt chấm vào bảng `weak_words`, "
        "và tự đánh dấu `mastered = true` khi học viên phát âm đúng >= 0.70 trong 3 lần liên tiếp.",
    )
    _add_code_box(
        doc,
        "supabase/migrations/0001_initial_schema.sql (Triggers & RLS cốt lõi)",
        """-- Chống học viên tự nâng quyền role = 'teacher'
CREATE OR REPLACE FUNCTION public.prevent_role_self_escalation() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public AS $$
BEGIN
    IF NEW.role IS DISTINCT FROM OLD.role AND NOT public.is_teacher() THEN
        RAISE EXCEPTION 'Only teachers or database admins may change user roles.';
    END IF;
    RETURN NEW;
END; $$;

-- Tự động cập nhật Sổ tay Từ yếu (weak_words) ngay khi lưu lượt chấm (attempts)
IF st IN ('unclear', 'missing_or_weak') OR prob < 0.65 THEN
    INSERT INTO public.weak_words (user_id, word, miss_count, success_streak, last_prob, mastered)
    VALUES (NEW.user_id, w, 1, 0, prob, false)
    ON CONFLICT (user_id, word) DO UPDATE SET
        miss_count = public.weak_words.miss_count + 1,
        success_streak = 0, last_prob = EXCLUDED.last_prob, mastered = false;
ELSIF prob >= 0.70 THEN
    UPDATE public.weak_words
    SET success_streak = success_streak + 1, last_prob = prob,
        mastered = (success_streak + 1 >= 3)
    WHERE user_id = NEW.user_id AND word = w;
END IF;

-- Bật RLS & tạo Storage private bucket `recordings` (tối đa 10 MB/file)
ALTER TABLE public.attempts ENABLE ROW LEVEL SECURITY;
CREATE POLICY "attempts_select_own_or_teacher" ON public.attempts
    FOR SELECT USING (auth.uid() = user_id OR public.is_teacher());""",
    )
    _add_bullet(
        doc,
        "Nạp 77 câu hỏi IELTS từ source.html (`scripts/generate_prompt_seed.py` -> `0002_seed_prompts.sql`): ",
        "Tự động trích xuất đủ 10 chủ đề (Part 1, Part 2 Cue Card, Part 3) kèm câu trả lời mẫu và từ gợi ý JSONB theo dạng idempotent (`ON CONFLICT (slug) DO UPDATE`).",
    )

    doc.add_heading("2.2. Cắt đoạn Âm thanh Dài bằng VAD Chunking & Bảo vệ Tài nguyên FastAPI", level=2)
    _add_idea_box(
        doc,
        "Giải quyết bài nói IELTS Part 2 dài (> 10s) & nhiều người dùng chấm cùng lúc",
        "Mô hình Wav2Vec 2.0 + TS-TCC có cửa sổ chuẩn `max_frames = 500` (~10 giây). Nếu học viên nói 45–90 giây ở Part 2 mà cắt thẳng tại giây thứ 10 sẽ mất 80% nội dung. "
        "Ta thiết kế `split_waveform_vad()` tính năng lượng RMS từng khung 20 ms với ngưỡng im lặng thích nghi, tìm khoảng lặng >= 200 ms để cắt bài nói thành các đoạn <= 10 giây, chấm từng đoạn rồi tổng hợp lại bằng `aggregate_session_results()`. "
        "Song song đó, FastAPI được bọc `asyncio.Semaphore(2)` (tối đa 2 tiến trình suy luận GPU đồng thời chống tràn VRAM), chặn file > 10 MB (HTTP 413), giới hạn tần suất trượt (HTTP 429) và xác thực `X-API-Key` / Supabase JWKS JWT (HTTP 401).",
    )
    _add_code_box(
        doc,
        "src/pronunciation/inference/chunking.py & deployment/api/app.py",
        """# 1) VAD Chunking (chunking.py): đo RMS khung 20ms & tìm khoảng lặng >= 200ms
rms = torch.sqrt(torch.mean(trimmed.pow(2), dim=1) + 1e-12)
active_ref = float(torch.quantile(positive_rms, 0.70).item())
silence_thresh = max(1e-4, active_ref * silence_rms_ratio)
# Quét ngược từ max_chunk_sec để cắt tại tâm khoảng lặng (fallback: đáy RMS nhỏ nhất)

# 2) Bảo vệ tải & hàng đợi GPU trong FastAPI (deployment/api/app.py)
auth = verify_api_auth(request)               # X-API-Key hoặc Supabase Bearer JWT -> 401
_enforce_rate_limit(request, auth)            # SlidingWindowRateLimiter -> 429 + Retry-After
_enforce_upload_size(raw_bytes)               # Giới hạn <= 10 MB -> 413
sem = _get_inference_semaphore()              # asyncio.Semaphore(MAX_CONCURRENT_INFERENCE=2)
async with sem:
    result = await asyncio.to_thread(
        _predict_single_or_chunked, predictor, tmp_path, reference_text, enable_chunking
    )""",
    )

    # =========================================================================
    # SECTION 3: PHASE 2
    # =========================================================================
    doc.add_heading("3. Giai đoạn 2: Xây dựng Frontend Next.js (`web/`) Chuẩn Vercel", level=1)
    _add_idea_box(
        doc,
        "Kiến trúc BFF (Backend-for-Frontend) & Ghi âm chuẩn 16 kHz trên trình duyệt",
        "Trình duyệt không bao giờ được chứa `AI_API_SECRET`. Mọi yêu cầu chấm điểm từ React đi qua Route Handler `/api/assess` trên server Next.js: "
        "(1) xác thực phiên đăng nhập bằng `supabase.auth.getUser()` (không dùng `getSession()` thiếu an toàn), "
        "(2) đính kèm `X-API-Key` bí mật gửi sang FastAPI, "
        "(3) tải file thu âm vào bucket private `recordings/<user_id>/...`, "
        "(4) ghi kết quả vào `public.attempts`. Phía trình duyệt, `wavEncoder.ts` dùng Web Audio API lấy mẫu trực tiếp về `16 kHz Mono PCM_16` (header 44-byte RIFF/WAVE) và cung cấp nút Nghe mẫu Shadowing qua Web Speech API.",
    )
    _add_code_box(
        doc,
        "web/src/app/api/assess/route.ts (Lớp Proxy BFF bảo mật)",
        """const supabase = await createClient();
const { data: { user } } = await supabase.auth.getUser();
if (!user) return NextResponse.json({ detail: "Unauthorized" }, { status: 401 });

const headers: Record<string, string> = { "X-User-Id": user.id };
if (process.env.AI_API_SECRET) headers["X-API-Key"] = process.env.AI_API_SECRET;

const aiRes = await fetch(`${aiBase}/api/predict`, { method: "POST", headers, body: forwardForm });
const prediction = (await aiRes.json()) as PredictionResponse;

// Lưu audio private vào Supabase Storage & lưu điểm vào bảng public.attempts
await supabase.storage.from("recordings").upload(storagePath, bytes, { contentType: "audio/wav" });
await supabase.from("attempts").insert({
  user_id: user.id, prompt_id: promptIdRaw || null, mode, model_run: prediction.model_run,
  accuracy: prediction.scores.accuracy, fluency: prediction.scores.fluency,
  completeness: prediction.scores.completeness, prosodic: prediction.scores.prosodic,
  word_alignments_json: prediction.alignment?.word_alignments ?? [],
});""",
    )
    _add_bullet(
        doc,
        "4 màn hình chính đã hoàn thiện & build thành công (`Next.js 15.5.31`, 0 lỗi TS/ESLint, 7/7 trang): ",
        "`/studio` (77 câu hỏi IELTS, Shadowing 0.8x/1.0x, VAD Chunking, Word Alignment Chips bấm nghe từng từ), "
        "`/weak-words` (Sổ tay Từ yếu & chuỗi đúng 3/3), `/progress` (Biểu đồ xu hướng 12 lượt, Signed URL nghe lại audio, cờ đồng thuận SSL `consent_ssl_training`), "
        "và `/teacher` (Góc Giáo viên lọc học viên `Accuracy < 6.0`, ghi `teacher_note`, thêm đề mới).",
    )

    # =========================================================================
    # SECTION 4: PHASE 3
    # =========================================================================
    doc.add_heading("4. Giai đoạn 3: Pipeline CI/CD Tự động & Model Quality Gate", level=1)
    _add_idea_box(
        doc,
        "Kiểm soát chất lượng tự động từ Code, SQL, Bảo mật đến Trọng số AI (Model CD)",
        "Mọi thay đổi đều phải vượt qua 3 lớp bảo vệ trước khi lên Production: "
        "(1) `ci.yml` kiểm tra không có file `.env` / `sb_secret_` bị đẩy lên Git, kiểm tra cấu trúc 5 bảng + RLS, chạy toàn bộ `pytest` và build Next.js; "
        "(2) `scripts/verify_model_gate.py` kiểm định mô hình mới không được tụt ngưỡng PCC trên tập Test chuẩn (`Spk Acc >= 0.85, Flu >= 0.88, Pro >= 0.88`) và phải phân tách `Completeness Gap >= 2.0`; "
        "(3) `deploy.yml` build Docker image lên GHCR và chạy Post-Deploy Smoke Test gửi file WAV 1.2 giây kiểm tra `/api/health` và `/api/predict`.",
    )
    _add_code_box(
        doc,
        "scripts/verify_model_gate.py (Cổng kiểm định mô hình trước khi phát hành)",
        """DEFAULT_THRESHOLDS = {
    "speaker_accuracy_pcc": 0.85, "speaker_fluency_pcc": 0.88, "speaker_prosodic_pcc": 0.88,
    "utterance_accuracy_pcc": 0.65, "utterance_fluency_pcc": 0.72, "utterance_prosodic_pcc": 0.72,
}
# Kiểm tra thêm ngưỡng tách biệt câu đọc đủ vs câu đọc thiếu (>= 2.0 điểm)
if "completeness_gap" in vn:
    checks.append({"metric": "vn_completeness_gap", "observed": gap, "passed": gap >= 2.0})""",
    )

    # =========================================================================
    # SECTION 5: PHASE 4 (DEEP DIVE: IDEAS + CORE CODE + REAL GPU RESULTS)
    # =========================================================================
    doc.add_heading("5. Giai đoạn 4: Nâng cấp Dữ liệu Giọng Việt & TS-TCC / Contrastive Learning v2", level=1)
    doc.add_paragraph(
        "Giai đoạn 4 là trọng tâm nghiên cứu khoa học của phiên bản v2.0, giải quyết trực diện 3 nút thắt khó nhất: "
        "(1) Không gian biểu diễn hồi quy chưa có thứ tự mượt từ Band thấp → cao; "
        "(2) Lệch phân bố `99.5%` nhãn `Completeness = 10.0` khiến mạng nơ-ron không tự phân biệt được câu đọc thiếu từ; "
        "(3) Sai lệch miền giọng từ tiếng Anh giọng Trung (`SpeechOcean762`) sang giọng Việt Nam."
    )

    doc.add_heading("5.1. Trụ cột 1 — Rank-N-Contrast (RnC) cho Hồi quy Phát âm Liên tục", level=2)
    _add_idea_box(
        doc,
        "Tại sao bổ sung Rank-N-Contrast (RnC) vào hàm mục tiêu Fine-tuning?",
        "Contrastive Learning tự giám sát cổ điển (NT-Xent) chỉ kéo 2 góc nhìn của CÙNG MỘT câu lại gần nhau mà bỏ qua quan hệ thứ tự điểm số `[0–10]`. "
        "Với Rank-N-Contrast (Zha et al., NeurIPS 2023), trong mỗi mini-batch trên không gian biểu diễn hợp nhất `160-d` (`joint`), "
        "với câu mỏ neo i, mọi cặp câu (i, j) có khoảng cách điểm số có trọng số |y_i - y_j| NHỎ hơn sẽ được kéo gần nhau hơn so với mọi câu k có |y_i - y_k| >= |y_i - y_j|. "
        "Hàm mất mát tổng hợp: L_Total = L_MSE + 0.5*(1 - CCC) + 0.15 * L_RnC (ép chạy ở `float32` để an toàn với AMP FP16 trên GPU). "
        "Kết quả: không gian đặc trưng sắp xếp mượt theo thang trình độ, tăng mạnh đồng thời cả PCC lẫn Lin's CCC và chống quá khớp khi fine-tune tập giọng Việt nhỏ.",
    )
    _add_code_box(
        doc,
        "src/pronunciation/models/loss.py — RankNContrastLoss (AMP-safe float32)",
        """class RankNContrastLoss(nn.Module):
    def forward(self, embeddings: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        with torch.amp.autocast(device_type=embeddings.device.type, enabled=False):
            emb = F.normalize(embeddings.float(), dim=-1)  # (B, 160)
            y = targets.float()                            # (B, 4)
            # Khoảng cách nhãn L1 có trọng số (Acc=0.40, Flu=0.25, Comp=0.10, Pro=0.25)
            label_dist = (torch.abs(y.unsqueeze(1) - y.unsqueeze(0)) * weights).sum(dim=-1)
            logits = torch.matmul(emb, emb.transpose(0, 1)).float() / self.temperature

            eye = torch.eye(bsz, device=emb.device, dtype=torch.bool)
            row_max = logits.masked_fill(eye, -1e9).max(dim=1, keepdim=True).values.detach()
            exp_logits = torch.exp(logits - row_max).masked_fill(eye, 0.0)

            # Mẫu số tổng hợp tất cả k != i có khoảng cách điểm d(i,k) >= d(i,j)
            harder_or_equal = (label_dist.unsqueeze(1) >= (label_dist.unsqueeze(2) - 1e-6)) & (~eye).unsqueeze(1)
            denom = (exp_logits.unsqueeze(1) * harder_or_equal.to(exp_logits.dtype)).sum(dim=-1).clamp(min=1e-12)
            log_prob = (logits - row_max) - torch.log(denom)
            return -log_prob[~eye].mean()""",
    )

    doc.add_heading("5.2. Trụ cột 2 — Pronunciation-Preserving Augmentations & Completeness Hard Negatives", level=2)
    _add_idea_box(
        doc,
        "Tăng cường bất biến micro nhưng giữ nguyên lỗi phát âm + Đẩy xa Hard Negatives thiếu từ",
        "1) `PronunciationPreservingAugmenter`: Góc nhìn yếu (`aug1`) thêm độ lợi nhẹ + độ nghiêng tuyến tính theo kênh (`mic_tilt`) mô phỏng đáp tuyến micro khác nhau + nhiễu phòng mà KHÔNG làm méo formant F1/F2. "
        "Góc nhìn mạnh (`aug2`) giới hạn độ rộng time-mask <= 15% độ dài câu để không xóa mất các phụ âm cuối ngắn (`/t, d, k, s/` — lỗi kinh điển của người Việt).\n"
        "2) `CompletenessHardNegativeLoss` & `make_completeness_hard_negative()`: Với mỗi câu trong batch SSL, tự sinh một mẫu Hard Negative của CÙNG NGƯỜI NÓI nhưng cắt bỏ 20%–55% đoạn tiếng nói liên tiếp (cắt cuối câu hoặc cắt giữa câu). "
        "Hàm mất mát biên margin `ReLU(cos(z_full, z_incomp) - cos(z_full, z_pos) + 0.35)` ép bộ mã hóa tách bạch câu đủ từ và câu thiếu từ ngay từ giai đoạn tự giám sát.\n"
        "3) `SyntheticIncompleteFeatureDataset`: Khi fine-tune, bổ sung 25% mẫu thiếu từ tổng hợp (cắt 15%–60% khung hình, điều chỉnh vector alignment và gán nhãn `completeness = orig_comp * keep_ratio`), trực tiếp chữa dứt điểm hiện tượng mạng nơ-ron luôn đoán `completeness ≈ 9.95`.",
    )
    _add_code_box(
        doc,
        "src/pronunciation/models/loss.py & multimodal.py & data/augmentations.py",
        """# 1) Margin Contrastive Loss đẩy câu thiếu từ (hard_neg) ra xa câu đủ từ (anchor/pos)
class CompletenessHardNegativeLoss(nn.Module):
    def forward(self, z_anchor, z_positive, z_hard_negative):
        a, p, n = F.normalize(z_anchor.float(), -1), F.normalize(z_positive.float(), -1), F.normalize(z_hard_negative.float(), -1)
        return F.relu((a * n).sum(-1) - (a * p).sum(-1) + self.margin).mean()

# 2) Trong SpeechW2V2FusionModel.forward_pretrain():
if hard_neg is not None and lambda_hn > 0.0:
    feat_hn, _, hn_lengths = self.encoder(hard_neg, valid_mask=hard_neg_mask)
    _, z_hn = self.temporal_contrasting(F.normalize(feat_hn, dim=1), F.normalize(feat_hn, dim=1), valid_lengths=hn_lengths)
    hn_loss = self.hn_loss(zis, zjs, z_hn)
total_loss = self.lambda_tc * tc_loss + self.lambda_cc * cc_loss + lambda_hn * hn_loss

# 3) Trong SyntheticIncompleteFeatureDataset.__getitem__():
keep_ratio = float(new_vlen) / float(max(1, vlen))
new_targets[2] = round(max(0.0, min(10.0, orig_comp * keep_ratio)), 2)  # Nhãn completeness chính xác""",
    )

    doc.add_heading("5.3. Trụ cột 3 — Pipeline Tuyển chọn Dữ liệu Giọng Việt & Chống Rò rỉ Người nói", level=2)
    _add_idea_box(
        doc,
        "Chuẩn hóa 4 nguồn dữ liệu tiếng Anh giọng Việt + Domain Adaptation có Replay chống quên",
        "Xây dựng module `src/pronunciation/data/vietnamese_corpus.py` và CLI `scripts/prepare_vietnamese_data.py` hỗ trợ nạp 4 nguồn dữ liệu: "
        "(1) `L2-ARCTIC Vietnamese` (4 người nói `HQTV, PNV, THV, TLV`), (2) `EdAcc / Speech Accent Archive VN / Common Voice EN-VN` (không nhãn cho Cross-Accent SSL), "
        "(3) `Synthetic Incomplete` (cắt theo timestamp có fade-in/out 10 ms), và (4) Tập hiệu chỉnh giọng Việt có chấm điểm (`in_domain_vn.csv`, chỉ nạp mẫu đã bật `consent_ssl = true`). "
        "Mọi file đều đi qua `filter_records_with_quality_gate()` (`16 kHz Mono`, `active_speech_ratio >= 25%`, `clip_frac <= 1%`) và bắt buộc qua cổng `assert_speaker_disjoint()` ngăn tuyệt đối rò rỉ `speaker_id` giữa Train / Val / VN Test. "
        "Khi fine-tune Domain Adaptation trên tập VN nhỏ, `trainer.py` hỗ trợ giảm tốc độ học riêng cho Encoder (`encoder_lr_scale = 0.2`, `lr = 5e-5`) kết hợp trộn replay `SpeechOcean762` để chống quên kiến thức cũ (*catastrophic forgetting*).",
    )
    _add_code_box(
        doc,
        "src/pronunciation/data/vietnamese_corpus.py & scripts/prepare_vietnamese_data.py",
        """# Cổng bắt buộc kiểm tra không trùng người nói giữa Train / Val / Test / VN Test
def assert_speaker_disjoint(splits: dict[str, Sequence[str]]) -> None:
    speaker_sets = {name: set(ids) for name, ids in splits.items()}
    for a, b in pairs(speaker_sets):
        overlap = speaker_sets[a] & speaker_sets[b]
        if overlap:
            raise ValueError(f"Speaker leakage detected between '{a}' and '{b}': {sorted(overlap)[:5]}")

# Câu lệnh chuẩn bị dữ liệu giọng Việt thực tế khi đã tải L2-ARCTIC / EdAcc / thu thập lớp học:
# .venv\\Scripts\\python.exe scripts\\prepare_vietnamese_data.py \\
#     --l2-arctic-dir data/raw_vn/l2_arctic --edacc-dir data/raw_vn/edacc_vn \\
#     --vn-labeled-csv data/raw_vn/in_domain_vn.csv --vn-test-speakers vn_spk01 vn_spk02 \\
#     --extract-features --device cuda""",
    )

    doc.add_heading("5.4. Kết quả Huấn luyện & Đánh giá Thực tế trên GPU (v1.0 vs Phase 4 v2.0)", level=2)
    doc.add_paragraph(
        "Đã chạy huấn luyện đầy đủ trên GPU NVIDIA RTX 4050 (`CUDA`, AMP FP16 + RnC FP32) bằng `scripts/train_phase4_v2.py`: "
        "Bước 4.2.1 (`stage2_w2v2_tstcc_ssl_v2`, 15 epochs, `lambda_hn=0.35`, Peak VRAM `364 MB`, `val_loss` giảm từ `8.4616` xuống `4.2608` tại epoch 13) "
        "→ Bước 4.2.2 (`stage2_w2v2_tstcc_rnc_v2`, fine-tune với `rnc_weight=0.15`, `ccc_weight=0.5`, `incomplete_frac=0.25`, Peak VRAM `192 MB`, hội tụ sớm tại epoch 13). "
        "Đánh giá độc lập trên tập **SpeechOcean762 Test chính thức (`N = 2.500` câu, `125` người nói hoàn toàn tách biệt)** và bài kiểm tra tách biệt **200 cặp câu đủ vs thiếu từ**:"
    )

    _add_styled_table(
        doc,
        ["Tiêu chí Đánh giá (Official Test N=2,500)", "v1.0 Default\n(stage2_w2v2_tstcc_finetune)", "v2.0 Phase 4 (MỚI)\n(stage2_w2v2_tstcc_rnc_v2)", "Mức Cải thiện"],
        [
            ["Utterance Accuracy (MAE / PCC / CCC)", "0.8397 / 0.6751 / 0.6399", "0.8142 / 0.6922 / 0.6697", "+0.0171 PCC | +0.0298 CCC"],
            ["Utterance Fluency (MAE / PCC / CCC)", "0.6816 / 0.7539 / 0.7267", "0.6678 / 0.7653 / 0.7437", "+0.0114 PCC | +0.0170 CCC"],
            ["Utterance Prosodic (MAE / PCC / CCC)", "0.6814 / 0.7571 / 0.7246", "0.6763 / 0.7613 / 0.7401", "+0.0042 PCC | +0.0155 CCC"],
            ["Speaker Accuracy (125 spk: MAE / PCC / CCC)", "0.4628 / 0.8655 / 0.8336", "0.4329 / 0.8755 / 0.8590", "+0.0100 PCC | +0.0254 CCC"],
            ["Speaker Fluency (125 spk: MAE / PCC / CCC)", "0.4121 / 0.8958 / 0.8653", "0.4053 / 0.9047 / 0.8808", "+0.0089 PCC (Vượt 0.90!)"],
            ["Speaker Prosodic (125 spk: MAE / PCC / CCC)", "0.4056 / 0.8962 / 0.8565", "0.4034 / 0.9013 / 0.8760", "+0.0051 PCC (Vượt 0.90!)"],
            ["Speaker Macro RMSE (4 tiêu chí)", "0.5245", "0.5045", "Giảm 0.0200 RMSE"],
            ["Completeness Separation (200 cặp Đủ vs Thiếu)", "Mạng nơ-ron ~9.95 (không tách)", "9.8295 (Đủ) vs 5.6859 (Thiếu)", "Gap = +4.1436 điểm (Gate >= 2.0)"],
            ["Model Quality Gate (scripts/verify_model_gate.py)", "6/6 PASS (không có neural gap)", "7/7 PASS (Đạt toàn diện)", "Sẵn sàng phát hành v2.0"],
        ],
    )

    # Embed real Phase 4 test scatter plot if present
    plot_path = (
        project_root
        / "experiments"
        / "plots"
        / "stage2_w2v2_tstcc_rnc_v2"
        / "stage2_w2v2_tstcc_rnc_v2_pred_vs_true.png"
    )
    if plot_path.exists():
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.add_run().add_picture(str(plot_path), width=Inches(6.2))
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        rc = cap.add_run(
            "Hình 1: Biểu đồ dự đoán so với nhãn thực (Pred vs True) của mô hình Phase 4 "
            "stage2_w2v2_tstcc_rnc_v2 trên tập SpeechOcean762 Test chính thức (N = 2.500 câu)."
        )
        rc.italic = True
        rc.font.size = Pt(9)
        rc.font.color.rgb = RGBColor(0x47, 0x55, 0x69)

    # =========================================================================
    # SECTION 6: DEPLOYMENT PACKAGING (GITHUB + HF SPACES + VERCEL)
    # =========================================================================
    doc.add_heading("6. Đóng gói & Triển khai Production (GitHub + Hugging Face Spaces + Vercel)", level=1)
    _add_idea_box(
        doc,
        "Đóng gói gọn nhẹ 8.50 MB cho Hugging Face Spaces Docker & Tách biệt tuyệt đối Secret khỏi Git",
        "Thay vì đẩy hàng trăm MB dữ liệu huấn luyện lên máy chủ deploy, ta chỉ mở ngoại lệ `.gitignore` cho duy nhất 2 file trọng số production "
        "(`stage2_w2v2_tstcc_rnc_v2/ckp_best.pt` = 4.90 MB, `stage1_supervised_bigru_cccmse/ckp_best.pt` = 3.08 MB) và `data/metadata/*.json` (40 KB). "
        "File `deployment/Dockerfile.hf` sử dụng PyTorch CPU gọn nhẹ, chạy bằng user non-root `uid=1000` trên cổng `7860` chuẩn Hugging Face Spaces "
        "(miễn phí 16 GB RAM) và tải sẵn trọng số `WAV2VEC2_ASR_BASE_960H` ngay trong lúc build image để tránh độ trễ lần gọi đầu tiên. "
        "Cả `deployment/api/app.py`, `deployment/Dockerfile*` và giao diện `web/` đều đã chuyển mặc định sang bản SOTA Phase 4 (`stage2_w2v2_tstcc_rnc_v2`).",
    )
    _add_code_box(
        doc,
        "deployment/Dockerfile.hf & scripts/deploy_hf_space.py (Đóng gói HF Spaces 8.50 MB)",
        """# Dockerfile.hf: chạy chuẩn Hugging Face Spaces (non-root uid=1000, port 7860, CPU PyTorch)
FROM python:3.11-slim
RUN useradd -m -u 1000 user
USER user
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.6.0 torchaudio==2.6.0
COPY --chown=user:user data/metadata ./data/metadata
COPY --chown=user:user experiments/checkpoints/stage2_w2v2_tstcc_rnc_v2/ckp_best.pt ./experiments/checkpoints/stage2_w2v2_tstcc_rnc_v2/ckp_best.pt
ENV DEVICE=cpu ALLOW_CPU=1 PRONUNCIATION_MODEL_RUN=stage2_w2v2_tstcc_rnc_v2
EXPOSE 7860
CMD ["uvicorn", "deployment.api.app:app", "--host", "0.0.0.0", "--port", "7860"]

# Lệnh đóng gói & đẩy thẳng lên Hugging Face Space (đã dry-run thành công: 87 files / 8.50 MB):
# .venv\\Scripts\\python.exe scripts\\deploy_hf_space.py --space-id <hf-user>/pronun-ai-api""",
    )
    _add_bullet(
        doc,
        "1. GitHub Repository & CI/CD: ",
        "Đã khởi tạo Git nhánh `main` gắn remote `https://github.com/tranvanh10205-ctrl/English_pronunciation-hub.git`, kiểm chứng `.env`, `web/.env.local`, `info.docx` và các file Word/PDF đều bị `.gitignore` chặn tuyệt đối. Khi đẩy lên `main`, `.github/workflows/ci.yml` và `deploy.yml` (có sẵn job `deploy-hf-space` và Model Quality Gate 7/7) sẽ tự kích hoạt.",
    )
    _add_bullet(
        doc,
        "2. Deploy Hugging Face Spaces & Vercel: ",
        "Làm theo 3 bước chi tiết trong `docs/deploy_v2_checklist.md`: (a) Tạo HF Space Docker Free và chạy `scripts/deploy_hf_space.py`, nhập `AI_API_SECRET` & `REQUIRE_AUTH=1`; "
        "(b) Import repo `English_pronunciation-hub` vào Vercel với Root Directory = `web` và khai báo 4 biến môi trường; "
        "(c) Thêm URL Vercel vào Supabase Auth Redirect URLs.",
    )
    _add_bullet(
        doc,
        "3. Mở rộng Domain Adaptation khi thu thập thêm audio giọng Việt thực: ",
        "Chạy `scripts/prepare_vietnamese_data.py --extract-features` rồi `scripts/train_phase4_v2.py --vn-ssl-cache ... --vn-train-cache ... --amp` để cập nhật mô hình giọng Việt mới qua Model Quality Gate.",
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_path))


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    out = root / "nhat_ky_trien_khai_v2.docx"
    build_progress_docx(out, root)
    print(f"Saved comprehensive Word progress document to: {out}")


if __name__ == "__main__":
    main()
