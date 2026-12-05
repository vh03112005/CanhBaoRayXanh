import re

import bcrypt


def chuan_hoa_dien_thoai(phone):
    normalized = re.sub(r"[\s().-]", "", phone)
    if normalized.startswith("+"):
        normalized = normalized[1:]
    if not normalized.isdigit() or not 9 <= len(normalized) <= 15:
        raise ValueError("Số điện thoại cần có từ 9 đến 15 chữ số.")
    return normalized


def bam_mat_khau(password):
    encoded = password.encode("utf-8")
    if len(encoded) > 72:
        raise ValueError("Mật khẩu không được dài quá 72 byte.")
    return bcrypt.hashpw(encoded, bcrypt.gensalt(rounds=12)).decode("ascii")


def kiem_tra_mat_khau(password, password_hash):
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("ascii"))
    except (ValueError, TypeError):
        return False


def kiem_tra_mat_khau_moi(password):
    if len(password) < 8:
        raise ValueError("Mật khẩu phải có ít nhất 8 ký tự.")
    if len(password.encode("utf-8")) > 72:
        raise ValueError("Mật khẩu không được dài quá 72 byte.")
