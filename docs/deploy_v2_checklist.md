# Hướng dẫn Deploy Toàn bộ Hệ thống PronunAI v2.0 (GitHub + Hugging Face Spaces + Vercel)

Toàn bộ mã nguồn, trọng số SOTA Phase 4 (`stage2_w2v2_tstcc_rnc_v2`, chỉ `4.9 MB`), file chuẩn hóa `data/metadata/*.json` (`40 KB`), Docker Hugging Face Spaces và Next.js `web/` đã được đóng gói sẵn. Thực hiện đúng **3 bước** sau để đưa ứng dụng lên Internet:

---

## Bước 1: Đẩy mã nguồn lên GitHub (Kích hoạt CI/CD tự động)

1. Repository GitHub đã được gắn sẵn làm `origin`: `https://github.com/tranvanh10205-ctrl/English_pronunciation-hub.git`
2. Mở PowerShell tại thư mục dự án `D:\CĐ` và đẩy nhánh `main` (nếu chưa đẩy tự động):
   ```powershell
   git push -u origin main
   ```
   *(Yên tâm: `.env`, `web/.env.local`, `info.docx`, dữ liệu thô và các file báo cáo Word/PDF đều đã nằm trong `.gitignore` nên không bị đẩy lên GitHub).*

---

## Bước 2: Deploy AI Backend lên Hugging Face Spaces (100% Miễn phí — SDK Gradio + CPU 16 GB RAM)

*(Lưu ý: SDK Docker trên Hugging Face yêu cầu gói PRO trả phí, còn **SDK Gradio + CPU basic (16 GB RAM)** là **MIỄN PHÍ HOÀN TOÀN ($0, không cần thẻ)** và vẫn chạy đầy đủ FastAPI `/api/health`, `/api/predict` thông qua `app.py`!)*

1. Tạo Space mới tại https://huggingface.co/new-space:
   - **Space name:** ví dụ `pronun-ai-api`
   - **SDK:** chọn **Gradio** (chọn **Blank**)
   - **Space hardware:** **CPU basic — 2 vCPU, 16 GB RAM (Free)**
   - **Visibility:** Public (để Vercel gọi HTTPS, vẫn bảo vệ chặt bằng `X-API-Key` bí mật)
2. Vào **Settings → Variables and secrets** của Space vừa tạo, thêm:
   - **Secret `AI_API_SECRET`**: nhập đúng chuỗi bí mật trong file `.env` của bạn.
   - **Variable `REQUIRE_AUTH`**: `1`
   - **Variable `SUPABASE_JWKS_URL`**: `https://qleqrdktmippjnkpivrh.supabase.co/auth/v1/.well-known/jwks.json`
3. Mở PowerShell tại `D:\CĐ`, đăng nhập Hugging Face rồi chạy 1 lệnh đẩy bản đóng gói sạch lên Space:
   ```powershell
   hf auth login
   .venv\Scripts\python.exe scripts\deploy_hf_space.py --space-id <TEN-HF-CUA-BAN>/pronun-ai-api
   ```
4. Chờ Space build xong (~3–5 phút lần đầu), sau đó kiểm tra URL API của bạn:
   ```text
   https://<TEN-HF-CUA-BAN>-pronun-ai-api.hf.space/api/health
   ```
   Thấy JSON `"status": "ok"` và `"default_model_run": "stage2_w2v2_tstcc_rnc_v2"` là thành công!

---

## Bước 3: Deploy Frontend Next.js lên Vercel (HTTPS cho Micro & Preview PR)

1. Truy cập https://vercel.com/new → chọn **Import Git Repository** → chọn repo `pronun-ai-v2` vừa đẩy ở Bước 1.
2. Trong mục **Configure Project**:
   - **Root Directory:** bấm *Edit* và chọn **`web`** *(rất quan trọng!)*
   - **Framework Preset:** Next.js (tự động nhận diện).
3. Mở mục **Environment Variables**, thêm đúng 4 biến sau:
   - `NEXT_PUBLIC_SUPABASE_URL` = `https://qleqrdktmippjnkpivrh.supabase.co`
   - `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` = `sb_publishable_dJGPNNa5xzCssfvxT-N9mg_uNkUeXI_`
   - `AI_API_BASE_URL` = `https://<TEN-HF-CUA-BAN>-pronun-ai-api.hf.space`
   - `AI_API_SECRET` = `<đúng chuỗi bí mật bạn đã nhập ở Hugging Face Space>`
4. Nhấn **Deploy**! Sau ~1 phút bạn sẽ có tên miền HTTPS (ví dụ `https://pronun-ai-v2.vercel.app`).
5. *(Khuyến nghị bảo mật)* Vào lại **Supabase Dashboard → Authentication → URL Configuration** (`https://supabase.com/dashboard/project/qleqrdktmippjnkpivrh/auth/url-configuration`) để thêm `https://<domain-vercel-cua-ban>.vercel.app/**` vào **Redirect URLs** và **Site URL**.

---

## Bước 4 (Tùy chọn): Bật Auto-Deploy CI/CD trên GitHub Actions

Vào **GitHub Repo → Settings → Secrets and variables → Actions**, thêm 4 Secrets sau để mỗi khi bạn `git push` vào `main`, GitHub Actions tự kiểm định Model Gate, tự cập nhật Hugging Face Space và tự bắn Smoke Test kiểm tra `/api/predict`:
- `HF_TOKEN` (Hugging Face Write Token tại https://huggingface.co/settings/tokens)
- `HF_SPACE_ID` (ví dụ `<TEN-HF-CUA-BAN>/pronun-ai-api`)
- `AI_API_BASE_URL` (`https://<TEN-HF-CUA-BAN>-pronun-ai-api.hf.space`)
- `AI_API_SECRET` (`<chuỗi bí mật API>`)
