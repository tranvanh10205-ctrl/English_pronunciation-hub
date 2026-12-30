# MASTER PLAN — PHÁT TRIỂN HỆ THỐNG ĐÁNH GIÁ PHÁT ÂM TIẾNG ANH TỰ ĐỘNG (v2.0)

> **Trạng thái:** Kế hoạch tổng thể (Chưa bắt đầu chỉnh sửa mã nguồn).  
> **Nền tảng hiện có (v1.0):** Đã hoàn thành Phases 0–8 + Stages 1–3 (`SpeechOcean762`, `PronunciationTSTCC`, `Stage 1 163-ch + BiGRU`, `Stage 2 Wav2Vec 2.0 + TS-TCC SSL + CTC Fusion`, `Audio Quality Gate`, `FastAPI`, `source.html`, `Dockerfile`, kiểm thử `pytest`).  
> **Mục tiêu v2.0:** Nâng cấp thành **ứng dụng thực tế hoàn chỉnh phục vụ ~20 người dùng Việt Nam** (lớp học / nhóm luyện Speaking) với **cơ sở dữ liệu riêng**, **hệ thống CI/CD tự động khi deploy (Vercel + Supabase + AI Backend)**, và **đột phá học tự giám sát TS-TCC / Contrastive Learning thích nghi giọng tiếng Anh người Việt**.

---

## 1. Kiến trúc Tổng thể Hệ thống v2.0

```mermaid
flowchart LR
    U["Người dùng (~20 học viên & giáo viên)\nTrình duyệt HTTPS (Web Audio WAV 16kHz)"]
    FE["Frontend (Next.js App Router)\nDeploy trên Vercel (CI/CD tự động)"]
    DB["Supabase\nPostgreSQL + Auth + Audio Storage"]
    AI["AI Inference Service (FastAPI + Docker)\nDeploy trên Modal / HF Spaces / VPS GPU\nSemaphore(2) + Quality Gate + Predictor"]
    ML["ML Pipeline (Offline / Model CD)\nTS-TCC SSL + Rank-N-Contrast + Domain Adaptation\nSpeechOcean762 + L2-ARCTIC VN + EdAcc + VN Set"]

    U <--> FE
    FE <--> DB
    FE <-->|"HTTPS + JWT / API Key"| AI
    AI -->|"Đọc/ghi kết quả & cache"| DB
    ML -->|"Model Quality Gate → ckp_best.pt"| AI
```

### Tại sao tách 3 tầng Deploy như trên?
1. **Vercel (Frontend):** Cung cấp HTTPS chuẩn toàn cầu (bắt buộc để trình duyệt điện thoại/laptop cho phép mở Micro `getUserMedia`), tối ưu tốc độ tải UI và Preview Deployment cho mọi Pull Request. *(Lưu ý: Vercel Serverless không chạy được PyTorch + Wav2Vec 2.0 do giới hạn bundle ~250 MB và không có GPU).*
2. **Supabase (Database + Auth + Storage):** Quản lý người dùng, lịch sử chấm điểm, bộ đề luyện nói, sổ tay từ yếu và file thu âm tập trung, có sẵn Row-Level Security (RLS).
3. **AI Inference Backend (Docker FastAPI):** Chạy độc lập [deployment/Dockerfile](deployment/Dockerfile) trên hạ tầng hỗ trợ PyTorch/GPU theo giây (**Modal** miễn phí/rẻ theo thời gian chạy thực tế cho 20 người, hoặc **Hugging Face Spaces / VPS**), tích hợp hàng đợi nhẹ `asyncio.Semaphore(2)` chống tràn VRAM khi nhiều học viên bấm chấm cùng lúc.

---

## 2. Trọng tâm Khoa học & Công nghệ: TS-TCC và Contrastive Learning

Dự án v2.0 giữ **TS-TCC (Time-Series Representation Learning via Temporal and Contextual Contrasting)** và **Contrastive Learning** làm trụ cột để giải quyết 3 bài toán khó nhất khi chuyển từ nghiên cứu sang giọng người Việt thực tế: *(1) Thiếu dữ liệu giọng Việt có gán nhãn 4 điểm; (2) Sai lệch miền giọng L1 Trung → L1 Việt; (3) Lệch phân bố `99,5%` điểm `Completeness = 10.0`.*

### 2.1. Ba trụ cột nâng cấp Contrastive Learning
1. **Cross-Accent TS-TCC Self-Supervised Pretraining (Không cần nhãn điểm):**
   - Kết hợp dữ liệu không nhãn tiếng Anh giọng Việt (**L2-ARCTIC Vietnamese**, **EdAcc VN/SEA**, **Speech Accent Archive VN**, **Common Voice EN-VN**, và dữ liệu ẩn danh thu từ lớp 20 người dùng) với `SpeechOcean762`.
   - Tiếp tục tối ưu mục tiêu kép của TS-TCC trên cả biểu diễn âm học `163-ch` và biểu diễn `768-d` Wav2Vec 2.0:
     $$\mathcal{L}_{\text{SSL}} = \lambda_{\text{TC}}\,\mathcal{L}_{\text{InfoNCE}}^{\text{Temporal}} + \lambda_{\text{CC}}\,\mathcal{L}_{\text{NT-Xent}}^{\text{Contextual}}$$
   - **Tăng cường dữ liệu bất biến thiết bị nhưng nhạy lỗi phát âm (Pronunciation-Preserving Augmentations):**
     - *Góc nhìn yếu (`aug1`):* Gain perturbation nhẹ + nhiễu phòng thực tế (SNR 15–25 dB) + mô phỏng đặc tuyến micro.
     - *Góc nhìn mạnh (`aug2`):* `SpecAugment` (Time/Freq Masking trong vùng `valid_mask`) + hoán vị đoạn ngắn đồng bộ mọi kênh (`pat[:, warp]`), **tránh** biến đổi làm méo Formant ($F_1, F_2$) hay xóa mất phụ âm cuối quá mức.
2. **Rank-N-Contrast (RnC) — Học Tương phản Có Thứ tự Liên tục cho Hồi quy Phát âm:**
   - Hạn chế của Contrastive Learning cổ điển (chỉ kéo cặp dương của chính câu đó) là chưa tận dụng được quan hệ thứ tự điểm số (`[0–10]`).
   - Bổ sung nhánh **Rank-N-Contrast (RnC)** ở giai đoạn Fine-tuning: trong một mini-batch, với câu mỏ neo $i$ có điểm $y_i$, các câu có khoảng cách điểm $|y_j - y_i|$ nhỏ hơn được kéo gần hơn trong không gian biểu diễn `128-d`/`160-d` so với các câu có $|y_k - y_i|$ lớn hơn:
     $$\mathcal{L}_{\text{Total}} = \mathcal{L}_{\text{MSE}} + 0.5\,(1 - \text{CCC}) + \gamma_{\text{RnC}}\,\mathcal{L}_{\text{RnC}}$$
   - *Lợi ích kỳ vọng:* Không gian đặc trưng sắp xếp trơn tru theo thang trình độ từ Band 4.0 → 8.0, tăng mạnh cả **PCC** lẫn **Lin's CCC** và giảm quá khớp khi fine-tune trên tập giọng Việt nhỏ (150–250 câu).
3. **Completeness-Aware Hard Negative Contrasting:**
   - Từ các câu đọc đủ trong `SpeechOcean762` và `L2-ARCTIC VN`, dùng timestamp từng từ của `Wav2Vec2Aligner` cắt bỏ ngẫu nhiên `10%–60%` số từ để sinh **Hard Negatives** (cùng người nói, cùng chất giọng, nhưng đọc thiếu từ).
   - Đẩy cặp `(câu đủ, câu bị cắt từ)` tách xa nhau trong không gian Contextual Contrasting và gán nhãn `completeness` chính xác theo tỷ lệ từ giữ lại → giúp mạng nơ-ron học phân biệt độ đầy đủ ngay từ tầng biểu diễn.

---

## 3. Lộ trình Thực hiện Chi tiết Theo 5 Giai đoạn (Phases)

### Giai đoạn 1: Cơ sở Dữ liệu Riêng (Supabase) & Nâng cấp AI Backend Sẵn sàng Production
**Mục tiêu:** Chuẩn hóa kho dữ liệu ứng dụng, bảo mật API và đảm bảo FastAPI chịu tải mượt cho ~20 người dùng đồng thời.

- **Thiết kế 5 bảng PostgreSQL trên Supabase (có Row-Level Security – RLS):**
  1. `users`: `id (uuid)`, `email`, `full_name`, `role ('student' | 'teacher')`, `target_band`, `consent_ssl_training (bool)`, `created_at`.
  2. `prompts`: `id`, `topic_name`, `part ('part1' | 'part2' | 'part3')`, `question_text`, `sample_answer`, `hints_json`, `difficulty`, `is_active`.
  3. `practice_sessions`: `id`, `user_id`, `started_at`, `ended_at`, `utterance_count`, `avg_accuracy`, `avg_fluency`, `avg_completeness`, `avg_prosodic`.
  4. `attempts`: `id`, `session_id`, `user_id`, `prompt_id`, `mode ('guided' | 'free')`, `model_run`, `audio_storage_path`, `duration_sec`, `accuracy`, `fluency`, `completeness`, `prosodic`, `derived_score`, `asr_transcript`, `speaking_rate_wpm`, `quality_gate_json`, `word_alignments_json`, `teacher_note`, `created_at`.
  5. `weak_words`: `id`, `user_id`, `word`, `miss_count`, `success_streak`, `last_prob`, `last_seen_at`, `mastered (bool)`.
- **Lưu trữ Audio (Supabase Storage):** Bucket riêng `recordings` (private, truy cập qua Signed URL), kèm lịch tự dọn audio cũ hơn 45–60 ngày (giữ lại toàn bộ điểm số, transcript và word alignments trong DB).
- **Nâng cấp `deployment/api/app.py`:**
  - Xác thực Bearer Token / API Key nội bộ giữa Vercel BFF và FastAPI.
  - Bổ sung `asyncio.Semaphore(2)` quản lý hàng đợi inference trên GPU/CPU.
  - Giới hạn kích thước file (`<= 10 MB`), thời lượng (`<= 120s` khi bật VAD Chunking) và Rate Limiting (`10 lượt/phút/user`).
  - Hỗ trợ **VAD Chunking** (tự cắt bài nói dài Part 2 `> 10s` tại khoảng lặng `>= 200 ms` thành các đoạn `<= 10s`, chấm từng đoạn và gộp bằng `aggregate_session_results()`).
  - Thêm chế độ fallback sang `stage1_supervised_bigru_cccmse` nếu cần độ trễ cực thấp.
- **Tiêu chí nghiệm thu (DoD):** Migration SQL chạy sạch; `pytest` pass 100% bao gồm test xác thực API, test file quá dung lượng, test đồng thời 5 request không OOM, và test VAD Chunking cho file 30 giây.

---

### Giai đoạn 2: Xây dựng Frontend Next.js & Deploy Chuẩn trên Vercel
**Mục tiêu:** Chuyển hóa [source.html](source.html) thành ứng dụng web hiện đại, đăng nhập đa người dùng, hoạt động ổn định trên cả máy tính và điện thoại.

- **Kiến trúc Frontend (`web/` — Next.js App Router + TypeScript + Tailwind CSS):**
  - Tách module rõ ràng: `AudioRecorder` (tái sử dụng thuật toán Web Audio API → WAV 16 kHz Mono 44-byte RIFF/WAVE), `PronunciationStudio`, `WordAlignmentChips`, `ProgressDashboard`, `WeakWordsDeck`, `TeacherPortal`.
  - Tích hợp **Supabase Auth** (Email/Password hoặc Google OAuth) và middleware phân quyền `student` / `teacher`.
  - Dùng Next.js Route Handlers (`/api/assess`) làm lớp **BFF Proxy**: xác thực session người dùng → gửi audio kèm API Key bí mật sang AI Backend → nhận JSON → lưu `attempts` + cập nhật `weak_words` vào PostgreSQL → trả về UI (không bao giờ lộ khóa AI Backend ra trình duyệt).
- **Tính năng thực tế cho ~20 người dùng:**
  - **Nghe mẫu & Shadowing (TTS):** Nút nghe giọng bản ngữ đọc câu mẫu (Web Speech API / Edge-TTS) để học viên nghe → nhại lại → chấm điểm.
  - **Sổ tay Từ yếu (`weak_words`):** Tự động gom từ bị tô Đỏ/Cam (`mean_prob < 0.65`); học viên ôn lại đạt `>= 0.70` trong 3 lần liên tiếp sẽ chuyển `mastered = true`.
  - **Dashboard Tiến bộ Cá nhân:** Biểu đồ đường 4 tiêu chí + WPM theo tuần; nút nghe lại bản thu cũ so với mới.
  - **Góc Giáo viên (~20 học viên):** Bảng theo dõi tiến độ lớp, lọc nhanh học viên cần hỗ trợ (`Accuracy < 6.0` hoặc bỏ từ nhiều), thêm/sửa đề luyện trong bảng `prompts`, nghe lại audio và ghi nhận xét (`teacher_note`).
- **Tiêu chí nghiệm thu (DoD):** Deploy thành công lên Vercel với HTTPS; 20 tài khoản thử nghiệm đăng nhập độc lập (RLS ngăn học viên A xem dữ liệu học viên B); ghi âm micro chạy tốt trên Chrome/Edge/Safari mobile.

---

### Giai đoạn 3: Thiết lập Pipeline CI/CD Tự động Toàn diện (GitHub Actions + Vercel + Model CD)
**Mục tiêu:** Mọi thay đổi mã nguồn Frontend, AI Backend, Database hay Model Checkpoint đều được kiểm tra tự động trước khi lên Production — không deploy thủ công dễ lỗi.

#### 3.1. Continuous Integration (CI — Chạy tự động trên mỗi Pull Request & Push)
- **Job 1 — Frontend CI (`web/`):**
  - `npm ci` → `npm run lint` (ESLint) → `npx tsc --noEmit` (TypeScript check) → `npm run build` (Next.js production build).
- **Job 2 — AI Backend & ML CI (`src/`, `deployment/`, `tests/`):**
  - Cài đặt môi trường nhẹ trên GitHub Runner (Python 3.13) → `ruff check` → `pytest -v` các bài test đơn vị (preprocessing, `Masked Z-Score`, `SpeechConvEncoder`, `TemporalContrasting`, `NTXentLoss`, `Quality Gate`, `Rubric`, API FastAPI với synthetic WAV).
- **Job 3 — Database & Security CI:**
  - Kiểm tra cú pháp SQL migration (`supabase/migrations/`) và quét lộ secret/API key (`gitleaks` / secret scanning).

#### 3.2. Continuous Deployment (CD — Tự động khi merge vào `main` hoặc gắn tag `v*`)
- **Frontend CD (Vercel Git Integration):**
  - Mọi Pull Request tự sinh **Vercel Preview URL** để kiểm thử giao diện trực quan.
  - Merge vào `main` (chỉ khi toàn bộ CI Jobs xanh) → Vercel tự động deploy lên **Production Domain**.
- **AI Backend CD (GitHub Actions → Container Registry → GPU Host):**
  - Build Docker image từ [deployment/Dockerfile](deployment/Dockerfile) với cache layer → Push lên **GHCR (`ghcr.io/<owner>/<repo>-api:<sha>`)**.
  - Tự động kích hoạt cập nhật dịch vụ trên **Modal / Hugging Face Spaces / VPS** thông qua Deploy Webhook / CLI token lưu trong GitHub Secrets.
  - **Post-Deploy Smoke Test & Rollback:** Workflow tự động gọi `GET /api/health` và `POST /api/predict` (với file WAV 1 giây chuẩn); nếu HTTP != 200 hoặc thời gian phản hồi vượt ngưỡng, workflow báo lỗi và giữ nguyên bản release cũ.
- **Model CD — Cổng Kiểm định Mô hình (Model Quality Gate):**
  - Checkpoint mới (`ckp_best.pt`) chỉ được đóng gói release lên Object Storage / Registry khi vượt qua script đánh giá tự động đạt đủ 3 điều kiện:
    1. Không tụt hiệu năng trên `SpeechOcean762 Test` (`Speaker PCC >= 0.86 / 0.89 / 0.89`).
    2. Cải thiện (hoặc giữ vững) trên `Vietnamese Test Set`.
    3. Pass test tách biệt `Completeness > 2.0` điểm giữa câu đọc đủ và câu đọc thiếu.

---

### Giai đoạn 4: Nâng cấp Dữ liệu Giọng Việt & Huấn luyện TS-TCC / Contrastive Learning v2
**Mục tiêu:** Dùng chính ứng dụng đã deploy kết hợp các bộ dữ liệu mở chọn lọc để xây dựng mô hình thích nghi sâu với người Việt.

#### 4.1. Tuyển chọn & Chuẩn hóa 4 Nguồn Dữ liệu Bổ sung
| Nguồn dữ liệu | Loại dữ liệu | Mục đích sử dụng trong Pipeline Contrastive & Training |
| :--- | :--- | :--- |
| **1. L2-ARCTIC (Vietnamese: `HQTV`, `PNV`, `THV`, `TLV`)** | ~4 giờ tiếng Anh giọng Việt + nhãn lỗi âm vị (`sub/del/add`) | **TS-TCC SSL Pretraining** + hiệu chỉnh ngưỡng CTC cho giọng Việt + nền tảng phản hồi IPA |
| **2. EdAcc (`edinburghcstr/edacc`) + Speech Accent Archive (`vietnamese`) + Common Voice EN-VN** | Tiếng Anh giọng Việt / ĐNÁ tự nhiên (không nhãn điểm) | **TS-TCC SSL Pretraining** (tăng sức bền nhiễu phòng & ngữ điệu Free Speech) |
| **3. Synthetic Incomplete Augmentation** | `1.000–2.000` câu cắt `10%–60%` từ theo timestamp CTC | **Hard Negative Contrasting** + huấn luyện trực tiếp đầu ra `Completeness` |
| **4. Tập Hiệu chỉnh Giọng Việt (In-Domain VN Set)** | `300–500` câu từ ~20–30 người Việt (Bắc–Trung–Nam, có sự đồng thuận) | `150–250` câu được chấm 4 điểm làm **Fine-tune Domain Adaptation** (`RnC + CCC-MSE`); phần còn lại làm **Vietnamese Test Set** cố định (*speaker-disjoint*) |

*(Lưu ý: Không gộp các bộ dữ liệu nói tiếng Việt như VIVOS / VietMDD vào bài toán chấm tiếng Anh; mọi file đều qua `quality.py` lọc chuẩn `16 kHz Mono PCM_16`, `active_speech_ratio >= 25%`, `clip_frac <= 1%`).*

#### 4.2. Quy trình Huấn luyện 3 Bước (Chú trọng TS-TCC & Contrastive Learning)
1. **Bước 4.2.1 — Cross-Accent TS-TCC SSL Pretraining:**
   - Pretrain `SpeechW2V2FusionModel` (768-d) và `PronunciationTSTCC` (163-ch) trên tập không nhãn hợp nhất (`SpeechOcean762 Train + L2-ARCTIC VN + EdAcc VN + Audio ẩn danh đã đồng thuận`) với **Pronunciation-Preserving Augmentations** + **Completeness Hard Negatives**.
   - Theo dõi `val_tc_loss`, `val_cc_loss` và trực quan hóa không gian nhúng (UMAP/t-SNE) để xác nhận không bị sụp đổ biểu diễn (*representation collapse*).
2. **Bước 4.2.2 — Supervised Contrastive (`RnC`) + Multi-Task Fine-Tuning (`CCC + MSE`):**
   - Fine-tune giai đoạn 1 trên `SpeechOcean762 Train` + `Synthetic Incomplete Data` với hàm mục tiêu kết hợp:
     $$\mathcal{L} = \mathcal{L}_{\text{MSE}} + 0.5\,(1 - \text{CCC}) + \gamma_{\text{RnC}}\,\mathcal{L}_{\text{RnC}}$$
   - Fine-tune giai đoạn 2 (Domain Adaptation với `lr = 5e-5`, đóng băng/giảm lr encoder) trên tập giọng Việt đã chấm mẫu (kết hợp replay một phần `SpeechOcean762` để chống quên kiến thức cũ — *catastrophic forgetting*).
3. **Bước 4.2.3 — Đánh giá & Kiểm định Model Quality Gate:**
   - So sánh định lượng v1.0 vs v2.0 trên cả **SpeechOcean762 Test (`2.500` câu)** và **Vietnamese Test Set** (tuyệt đối không trùng người nói).
   - Hiệu chỉnh lại ngưỡng `mean_prob` của `aligner.py` trên nhãn lỗi thủ công của `L2-ARCTIC VN` để tối ưu F1 phát hiện từ đọc sai cho người Việt.

---

### Giai đoạn 5: Mở rộng Chuyên sâu & Vận hành Bền vững (Post-Launch)
- **Phản hồi chi tiết tới từng âm vị IPA:** Kết hợp `lexicon.txt` + mô hình căn chỉnh mức âm vị tinh chỉnh trên `L2-ARCTIC VN` để chỉ ra lỗi cụ thể *(ví dụ: "Thiếu âm cuối `/s/` trong `books`", "Nhầm `/θ/` thành `/t/` trong `think`")*.
- **Giám sát & Observability:** Ghi log độ trễ inference (p50/p95), tỷ lệ cảnh báo Quality Gate, cảnh báo hết quota GPU/Storage, và sao lưu định kỳ PostgreSQL.
- **Vòng lặp cải tiến liên tục (Active Learning):** Mỗi tháng chọn các mẫu có độ bất định cao (người dùng đã bật `consent_ssl_training = true`) để đưa vào vòng **TS-TCC SSL Pretraining** tiếp theo và phát hành qua **Model CD**.

---

## 4. Ma trận Quản trị Rủi ro & Biện pháp Phòng ngừa

| Rủi ro | Mức độ | Biện pháp xử lý trong kế hoạch |
| :--- | :---: | :--- |
| **Nhiều học viên chấm cùng lúc làm tràn GPU VRAM** | Cao | Dùng `asyncio.Semaphore(2)` + giới hạn upload `<= 10 MB` + fallback `stage1_supervised_bigru_cccmse`. |
| **Cold start khi dùng Serverless GPU (Modal)** | Trung bình | Cấu hình keep-warm trong khung giờ lớp học hoặc tải trước weight trong Docker image (`torch_hub` baked-in). |
| **Rò rỉ giọng người nói khi ghép thêm dữ liệu VN** | Cao | Bắt buộc kiểm tra `speaker_id` tách biệt hoàn toàn giữa Train / Val / VN Test trong CI trước khi huấn luyện. |
| **Quên kiến thức cũ (Catastrophic Forgetting) khi fine-tune tập VN nhỏ** | Trung bình | Kết hợp **TS-TCC SSL + Rank-N-Contrast** và trộn tỷ lệ replay `SpeechOcean762` khi fine-tune `lr = 5e-5`. |
| **Quyền riêng tư bản ghi âm của 20 người dùng** | Cao | Bucket private + Signed URL, cờ đồng thuận `consent_ssl_training` rõ ràng, tự xóa audio sau 45–60 ngày. |

---

## 5. Thứ tự Khởi động Đề xuất (Next Action Khi Bạn Sẵn sàng)

1. **Bước đầu tiên:** Khởi tạo cấu trúc **Supabase (5 bảng SQL + Auth + Storage)** và **CI/CD GitHub Actions cơ bản**.
2. **Bước thứ hai:** Dựng **Next.js Frontend** từ [source.html](source.html) → deploy lên **Vercel** và nối **FastAPI Docker Backend**.
3. **Bước thứ ba:** Tải & chuẩn hóa **L2-ARCTIC (Vietnamese)** + **EdAcc** + **Synthetic Incomplete Data** → triển khai **TS-TCC SSL + Rank-N-Contrast** và kiểm định qua **Model Quality Gate**.
