"""
简易 Mock 后端，用于 FR3 测试执行。
运行：python mock_backend.py
端口：3001
"""
from __future__ import annotations

from flask import Flask, jsonify, request

app = Flask(__name__)

# ── 内存"数据库" ──────────────────────────────────────────────
registered_emails: set = set()
# 邀请码规则：6 位字母数字组合（与需求文本一致）
import re
def _invite_code_ok(code: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9]{6}", code))


# ── 工具函数 ────────────────────────────────────────────────────
def _resp(status: str, code: int, **kwargs) -> tuple:
    """统一响应格式"""
    body = {"status": status, "message": kwargs.get("message", "")}
    if "data" in kwargs:
        body["data"] = kwargs["data"]
    return jsonify(body), code


# ── 健康检查 ───────────────────────────────────────────────────
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200


# ── 重置状态（用于测试前清空）────────────────────────────────────
@app.route("/reset", methods=["POST"])
def reset():
    """清空已注册邮箱，方便重复测试"""
    registered_emails.clear()
    return jsonify({"status": "ok", "message": "状态已重置"}), 200


# ── 注册 ────────────────────────────────────────────────────────
# POST /auth/register  body: {email, password, invite_code}
@app.route("/auth/register", methods=["POST"])
def register():
    body = request.get_json(silent=True) or {}
    email    = (body.get("email")    or "").strip().lower()
    password = (body.get("password") or "").strip()
    code     = (body.get("invite_code") or "").strip()

    # 模拟服务器错误（用于测试 500 响应）
    if password == "simulate_server_error":
        return _resp("error", 500, message="服务器内部错误（模拟）")

    # 参数校验
    if not email or not password or not code:
        return _resp("error", 400, message="email / password / invite_code 均为必填项")

    # 密码规则：length >= 8, contains uppercase, lowercase, digit
    if len(password) < 8:
        return _resp("error", 400, message="密码长度至少为 8 位")
    if not re.search(r'[A-Z]', password):
        return _resp("error", 400, message="密码必须包含至少一个大写字母")
    if not re.search(r'[a-z]', password):
        return _resp("error", 400, message="密码必须包含至少一个小写字母")
    if not re.search(r'\d', password):
        return _resp("error", 400, message="密码必须包含至少一个数字")

    if not _invite_code_ok(code):
        return _resp("error", 400, message="邀请码必须为 6 位字母数字组合")

    if email in registered_emails:
        return _resp("error", 409, message="邮箱已被注册")

    # 注册成功
    registered_emails.add(email)
    return _resp("success", 200, message="注册成功", data={"user": {"email": email}})


# ── 登录 ────────────────────────────────────────────────────────
# POST /auth/login  body: {email, password}
@app.route("/auth/login", methods=["POST"])
def login():
    body = request.get_json(silent=True) or {}
    email    = (body.get("email")    or "").strip().lower()
    password = (body.get("password") or "").strip()

    if not email or not password:
        return _resp("error", 400, message="email / password 均为必填项")

    if email not in registered_emails:
        return _resp("error", 404, message="账号不存在")

    # 简化：不校验密码正确性，只要邮箱存在就登录成功
    return _resp("success", 200, message="登录成功", data={"email": email, "token": "mock-jwt-token"})


# ── 启动 ────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("Mock 后端启动：http://127.0.0.1:3001")
    print("  端点：")
    print("    GET  /health")
    print("    POST /auth/register  {email, password, invite_code}")
    print("    POST /auth/login     {email, password}")
    app.run(host="0.0.0.0", port=3001, debug=True)
