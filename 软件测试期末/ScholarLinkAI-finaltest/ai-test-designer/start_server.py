"""
一键启动脚本 — AI Test Designer + Mock 后端

使用方法：
    cd ai-test-designer/
    python start_server.py

功能：
    1. 启动 Mock 后端（端口 3001）
    2. 启动 AI Test Designer Flask 服务（端口 8765，使用真实 DeepSeek LLM）

环境变量说明：
    - QWEN_API_KEY: DeepSeek API Key（硬编码在下方，可自行修改）
    - LLM_BASE_URL:  DeepSeek 接口地址
    - LLM_MODEL:     模型名称
    - MOCK_LLM:       设为 "0" 使用真实 LLM，"1" 使用 Mock
"""

import os
import subprocess
import sys
import time
from pathlib import Path

# ── 路径配置（相对于本脚本位置）──────────────────────────────
SCRIPT_DIR = Path(__file__).resolve().parent   # ai-test-designer/

# ── LLM 环境变量配置 ─────────────────────────────────────────
env = os.environ.copy()
env["MOCK_LLM"]      = "0"
env["QWEN_API_KEY"]  = "sk-eeb65ecb7c884d45901da583f7c2adc0"
env["LLM_BASE_URL"] = "https://api.deepseek.com/v1"
env["LLM_MODEL"]    = "deepseek-chat"


# ── 1. 启动 Mock 后端（端口 3001）────────────────────────────
print("Starting Mock Backend on port 3001 ...")
mock_proc = subprocess.Popen(
    [sys.executable, "mock_backend.py"],
    cwd=str(SCRIPT_DIR),
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
)
time.sleep(1)  # 等待 Mock 绑定端口
print(f"Mock Backend PID: {mock_proc.pid}")


# ── 2. 启动 Flask 主服务（端口 8765）─────────────────────────
print("\nStarting Flask server with REAL LLM (DeepSeek) ...")
proc = subprocess.Popen(
    [sys.executable, "api/server.py"],
    cwd=str(SCRIPT_DIR),
    env=env,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=1,
)


# ── 输出启动日志 ─────────────────────────────────────────────
print("=" * 50)
print("  AI Test Designer — 一键启动")
print("  Mock Backend : http://127.0.0.1:3001")
print("  Flask Server : http://127.0.0.1:8765")
print("  LLM Provider : DeepSeek V3 (deepseek-chat)")
print("=" * 50 + "\n")

for line in iter(proc.stdout.readline, ""):
    print(line, end="")
    if "Running on" in line:
        print("\n✅ All services started successfully!")
        break
