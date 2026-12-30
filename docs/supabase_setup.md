# Hướng dẫn Triển khai Cơ sở Dữ liệu Supabase Cloud (v2.0)

Tài liệu này hướng dẫn đẩy toàn bộ cấu trúc **5 bảng PostgreSQL**, **Row-Level Security (RLS)**, **Triggers tự động**, **Storage bucket `recordings`** và **dữ liệu đề luyện Speaking (10 chủ đề IELTS)** lên dự án Supabase Cloud (`qleqrdktmippjnkpivrh`).

---

## Bước 1: Điền Secret Key vào file `.env` cục bộ (chỉ trên máy bạn)

File `.env` đã được tạo sẵn với các thông tin công khai và nằm trong `.gitignore` (không bao giờ bị đẩy lên Git). Bạn mở file `.env` và điền 3 giá trị bí mật sau:

1. `SUPABASE_SECRET_KEY`: Lấy tại [Supabase API Keys](https://supabase.com/dashboard/project/qleqrdktmippjnkpivrh/settings/api-keys) (khóa `sb_secret_...`).
2. `DATABASE_URL`: Lấy mật khẩu DB tại [Supabase Database Settings](https://supabase.com/dashboard/project/qleqrdktmippjnkpivrh/database/settings), ghép vào chuỗi Pooler:
   ```text
   postgresql://postgres.qleqrdktmippjnkpivrh:<YOUR-DATABASE-PASSWORD>@aws-1-ap-northeast-1.pooler.supabase.com:6543/postgres
   ```
3. `AI_API_SECRET`: Tự tạo một chuỗi ngẫu nhiên dài (ví dụ `python -c "import secrets; print(secrets.token_urlsafe(32))"`) dùng làm khóa bảo mật giữa Next.js BFF (Vercel) và FastAPI AI Backend.

---

## Bước 2: Chạy 2 file SQL Migration lên Supabase Cloud

### Cách A (Nhanh nhất — Không cần cài Node.js/CLI)
1. Mở **SQL Editor** của dự án tại:
   `https://supabase.com/dashboard/project/qleqrdktmippjnkpivrh/sql/new`
2. Copy toàn bộ nội dung file `supabase/migrations/0001_initial_schema.sql`, dán vào SQL Editor và nhấn **Run**.
   - Tạo 5 bảng: `users`, `prompts`, `practice_sessions`, `attempts`, `weak_words`.
   - Kích hoạt **Row-Level Security (RLS)** cho cả 5 bảng (học viên chỉ xem dữ liệu của mình; giáo viên xem toàn lớp và sửa `prompts` / `teacher_note`).
   - Tạo Trigger tự động tạo hồ sơ `public.users` khi người dùng đăng ký Auth, tự cộng dồn `practice_sessions`, và tự cập nhật sổ tay `weak_words`.
   - Tạo private Storage bucket `recordings` (tối đa `10 MB/file`, chỉ cho phép định dạng audio).
3. Mở tab mới trong SQL Editor, copy nội dung file `supabase/migrations/0002_seed_prompts.sql` và nhấn **Run** để nạp toàn bộ câu hỏi Part 1, Part 2, Part 3 của 10 chủ đề IELTS.

### Cách B (Dùng Supabase CLI — sau khi cài Node.js LTS)
```powershell
npx supabase login
npx supabase link --project-ref qleqrdktmippjnkpivrh
npx supabase db push
```

---

## Bước 3: Cấp quyền Giáo viên (`teacher`) cho tài khoản quản trị

Mặc định, mọi tài khoản mới đăng ký qua Supabase Auth đều có `role = 'student'` (được bảo vệ bằng trigger `trg_users_role_guard` để học viên không thể tự nâng quyền). Sau khi bạn đăng ký tài khoản giáo viên trên ứng dụng, hãy chạy câu lệnh sau trong SQL Editor:

```sql
UPDATE public.users
SET role = 'teacher'
WHERE email = 'your-teacher-email@example.com';
```

---

## Bước 4: Kiểm tra sau khi chạy Migration

Chạy nhanh truy vấn kiểm chứng trong SQL Editor:
```sql
SELECT part, COUNT(*) AS prompt_count FROM public.prompts GROUP BY part ORDER BY part;
SELECT id, public, file_size_limit FROM storage.buckets WHERE id = 'recordings';
```
Kết quả kỳ vọng: có đủ câu hỏi ở cả `part1`, `part2`, `part3` và bucket `recordings` có `public = false`, `file_size_limit = 10485760`.
