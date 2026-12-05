# Censitive

Demo cục bộ của phương pháp Censitive. Qwen3 1.7B chạy trên máy viết lại và che yêu cầu trước khi gửi tới OpenAI. Câu trả lời được tổng hợp lại trên máy.

## Yêu cầu

- Windows x64
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- [Node.js](https://nodejs.org/en/download) ≥ 20.19 hoặc ≥ 22.12
- Một kết nối tới OpenAI: OpenAI API hoặc Codex (xem bên dưới)

## Chạy

```
cd src
demo.cmd
```

Lần chạy đầu cần Internet. `demo.cmd` sẽ:

1. `uv sync`: cài Python 3.12 và các thư viện.
2. `npm ci` và `npm run build`: build giao diện vào `src/backend/privacy_gateway/web/`.
3. Tải llama.cpp và Qwen3 1.7B Q4_K_M (~1,3 GB) vào `src/.local/`.
4. Khởi động llama-server (`127.0.0.1:8011`) và ứng dụng (`http://127.0.0.1:8765`), rồi mở trình duyệt.

Các lần sau bỏ qua bước 1–3. Dừng bằng `Ctrl+C`.

## Kết nối OpenAI

Chọn kết nối và mô hình trong mục **Kết nối AI** ở góc trên bên phải giao diện.

### OpenAI API

1. Tạo API key tại [platform.openai.com/api-keys](https://platform.openai.com/api-keys). Dự án OpenAI phải còn hạn mức hoặc đã có thanh toán.
2. Đặt biến môi trường trước khi chạy `demo.cmd`:

   ```
   setx OPENAI_API_KEY "sk-..."
   ```

   `setx` chỉ có hiệu lực với terminal mở sau đó: đóng terminal hiện tại, mở terminal mới rồi chạy `demo.cmd`. Nếu chỉ cần cho một phiên terminal:

   ```
   set OPENAI_API_KEY=sk-...          (cmd)
   $env:OPENAI_API_KEY = "sk-..."     (PowerShell)
   ```

3. Mô hình mặc định là `gpt-4o-mini-2024-07-18`. Danh sách mô hình trong **Kết nối AI** được lấy từ `/v1/models` của key.

Key được đọc một lần khi khởi động. Đổi key thì phải dừng và chạy lại `demo.cmd`.

### Codex

Dùng tài khoản ChatGPT có quyền dùng Codex, không cần API key.

1. Cài Codex CLI:

   ```
   npm install -g @openai/codex
   ```

   Kiểm tra bằng `codex --version`. Lệnh `codex` phải có trong `PATH` của terminal chạy `demo.cmd`.
2. Đăng nhập ChatGPT theo một trong hai cách:
   - Trong terminal: `codex login`.
   - Trong ứng dụng: mở **Kết nối AI**, chọn **Codex**, bấm **Đăng nhập bằng trình duyệt**. Ứng dụng chạy `codex login` và mở trình duyệt; phải hoàn tất trong 5 phút.
3. Trong **Kết nối AI**, chọn **Codex**, bấm **Kiểm tra kết nối** (ứng dụng chạy `codex login status`), rồi bấm **Dùng cho hội thoại này**.
4. Mô hình mặc định là `gpt-6.1-sol`. Danh sách lấy từ `codex debug models --bundled`.

Ứng dụng chỉ đăng nhập bằng ChatGPT; đăng nhập Codex bằng API key không được dùng.

## Ghi chú

- Sau khi sửa `src/frontend`, chạy `npm run build` trong `src/frontend`.
- Cài lại từ đầu: xóa `src/.local/`, `src/.venv/`, `src/backend/privacy_gateway/web/`.
- Ứng dụng chỉ nghe trên `127.0.0.1` và không có xác thực.

## Nguồn

Bước viết lại và bước tổng hợp dùng [prompt PAPILLON cho Llama 3.1 8B Instruct](https://raw.githubusercontent.com/Columbia-NLP-Lab/PAPILLON/9db28b7d87eb682e9bd2840a4764521458dcc26f/papillon/optimized_prompts/llama_31_8b_instruct_prompt.json) ([MIT](src/backend/privacy_gateway/adapters/PAPILLON_LICENSE)). Prompt kiểm tra cụm còn sót là của Censitive. Tài liệu tham khảo nằm trong [references/](references/).
