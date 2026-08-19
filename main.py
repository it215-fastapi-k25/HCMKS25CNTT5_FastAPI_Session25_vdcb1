import re
import uuid
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse

app = FastAPI()

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

ALLOWED_COURSES = [
    "Python Basic",
    "FastAPI",
    "Data Analysis",
]

# Định dạng ảnh được phép, ánh xạ content-type -> phần mở rộng chuẩn
ALLOWED_IMAGE_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
}

MAX_AVATAR_SIZE = 2 * 1024 * 1024  # 2 MB

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_REGEX = re.compile(r"^\d{10}$")


def error_response(status_code: int, message: str):
    """Trả lỗi kèm mã HTTP phù hợp, không lưu bất kỳ file nào."""
    raise HTTPException(status_code=status_code, detail=message)


@app.post("/students/register")
async def register_student(
    full_name: str = Form(...),
    email: str = Form(...),
    phone: str = Form(...),
    course: str = Form(...),
    avatar: UploadFile = File(...),
):
    # 1. Họ và tên: strip() trước khi kiểm tra rỗng
    full_name = full_name.strip()
    if full_name == "":
        error_response(400, "Full name is required")

    # 2. Email: kiểm tra định dạng cơ bản
    email = email.strip()
    if not EMAIL_REGEX.match(email):
        error_response(400, "Invalid email format")

    # 3. Số điện thoại: đúng 10 chữ số, không cho ký tự khác
    phone = phone.strip()
    if not PHONE_REGEX.match(phone):
        error_response(400, "Phone number must contain exactly 10 digits")

    # 4. Khóa học: phải thuộc danh sách cho phép
    if course not in ALLOWED_COURSES:
        error_response(400, "Course is not available")

    # 5. Định dạng ảnh: chỉ JPG hoặc PNG (kiểm tra theo content_type)
    content_type = (avatar.content_type or "").lower()
    if content_type not in ALLOWED_IMAGE_TYPES:
        error_response(400, "Avatar must be a JPG or PNG image")

    # 6. Đọc nội dung file và kiểm tra kích thước TRƯỚC khi ghi ra đĩa
    content = await avatar.read()
    if len(content) > MAX_AVATAR_SIZE:
        error_response(413, "Avatar file size must not exceed 2 MB")

    # 7. Sinh tên file mới, không dùng trực tiếp tên do người dùng gửi lên
    #    -> tránh ghi đè và tránh path traversal
    extension = ALLOWED_IMAGE_TYPES[content_type]
    new_filename = f"{uuid.uuid4().hex}{extension}"
    file_path = UPLOAD_DIR / new_filename

    # 8. Chỉ ghi file sau khi TẤT CẢ các trường đã hợp lệ
    with open(file_path, "wb") as file:
        file.write(content)

    return JSONResponse(
        status_code=200,
        content={
            "success": True,
            "message": "Registration successful",
            "data": {
                "full_name": full_name,
                "email": email,
                "phone": phone,
                "course": course,
                "avatar": str(file_path),
            },
        },
    )