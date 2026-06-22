# AI Test Designer — 测试使用说明

> 本文档说明如何使用 AI Test Designer 对「实际被测项目」或「Mock 虚拟后端」进行自动化测试用例生成与执行。
>
> 📌 **本文档位于 `ai-test-designer/` 目录，所有路径均相对于此目录。**

---

## 一、环境准备

### 1. Python 依赖安装

进入 `ai-test-designer/` 目录后执行：

```powershell
pip install -r requirements.txt
```

### 2. LLM API Key 配置

本项目使用 **DeepSeek V3** 作为生成 LLM（OpenAI-compatible 接口），**必须配置真实 API Key，否则自动回退 Mock 模式**。

#### 方式 A：推荐 — 使用启动脚本（自动配置）

直接运行项目目录下的一键启动脚本（**已内置在仓库中，clone 后即可使用**），已配置好 DeepSeek 参数：

```powershell
# 进入 ai-test-designer/ 目录后执行
cd ai-test-designer/
python start_server.py
```

脚本内置配置如下（可编辑 `ai-test-designer/start_server.py` 自行修改）：

| 环境变量 | 值 | 说明 |
|---|---|---|
| `QWEN_API_KEY` | `sk-eeb65ecb7c884d45901da583f7c2adc0` | DeepSeek API Key |
| `LLM_BASE_URL` | `https://api.deepseek.com/v1` | DeepSeek 接口地址 |
| `LLM_MODEL` | `deepseek-chat` | 对应 DeepSeek V3 |
| `MOCK_LLM` | `0` | 关闭 Mock，使用真实 LLM |

> ⚠️ **注意**：`api/server.py` 读取 `QWEN_API_KEY` 来判断是否启用 Mock，读取 base_url 时优先用 `QWEN_BASE_URL`。  
> **启动脚本已处理好所有兼容问题，直接用即可，无需手动设置环境变量。**

#### 方式 B：手动设置环境变量（Windows PowerShell）

```powershell
$env:QWEN_API_KEY   = "sk-eeb65ecb7c884d45901da583f7c2adc0"
$env:QWEN_BASE_URL  = "https://api.deepseek.com/v1"
$env:QWEN_MODEL     = "deepseek-chat"
$env:MOCK_LLM       = "0"
```

### 3. LLM 模式判断逻辑

`api/server.py` 第 164 行：

```python
if os.getenv("MOCK_LLM", "0") == "1" \
   or (os.getenv("DASHSCOPE_API_KEY", "") == ""
       and os.getenv("QWEN_API_KEY", "") == ""):
    return MockLLMClient()   # ← 回退 Mock
```

| 条件 | LLM 模式 |
|---|---|
| `MOCK_LLM=1` | ✅ Mock 模式（不调用真实 API） |
| `QWEN_API_KEY` 和 `DASHSCOPE_API_KEY` 均为空 | ✅ 自动回退 Mock |
| `QWEN_API_KEY` 非空 + `MOCK_LLM=0` | ✅ **真实 LLM（DeepSeek）** |

---

## 二、启动服务

### 2.1 一键启动（推荐）

```powershell
# 进入 ai-test-designer/ 目录后执行
python start_server.py
```

该脚本会依次启动：
1. **Mock 后端** — 监听 `http://127.0.0.1:3001`（`mock_backend.py`）
2. **AI Test Designer Flask 服务** — 监听 `http://127.0.0.1:8765`

启动成功后终端输出：
```
Starting Mock Backend on port 3001 ...
Mock Backend PID: xxxxx
Starting Flask server with REAL LLM (DeepSeek) ...
 * Running on http://127.0.0.1:8765
All services started successfully!
```

### 2.2 手动分开启动

```powershell
# 终端 1 — 启动 Mock 后端（可选，见第三节）
# 当前目录：ai-test-designer/
python mock_backend.py
# → 监听 http://127.0.0.1:3001

# 终端 2 — 启动 AI Test Designer 主服务
# 当前目录：ai-test-designer/
$env:QWEN_API_KEY  = "sk-eeb65ecb7c884d45901da583f7c2adc0"
$env:QWEN_BASE_URL = "https://api.deepseek.com/v1"
$env:QWEN_MODEL    = "deepseek-chat"
$env:MOCK_LLM      = "0"
python api/server.py
# → 监听 http://127.0.0.1:8765
```

---

## 三、场景 A — 测试「Mock 虚拟后端」

适用于：**无需部署真实项目**，仅验证 AI Test Designer 的测试用例生成与执行能力。

### 架构

```
[浏览器]
   ↓ http://127.0.0.1:8765
[AI Test Designer (Flask)]  ← DeepSeek LLM 生成用例
   ↓ http://127.0.0.1:3001
[Mock 后端 (mock_backend.py)]  ← 模拟用户注册接口
```

### Mock 后端支持的接口

| 接口 | 方法 | 说明 |
|---|---|---|
| `/health` | GET | 健康检查 |
| `/reset` | POST | 清空已注册状态 |
| `/auth/register` | POST | 用户注册（主测试接口） |

### Mock 后端行为规则

`/auth/register` 请求体（JSON）：

```json
{
  "email": "user@example.com",
  "password": "Abc123456",
  "invite_code": "ABC123"
}
```

| 场景 | HTTP 状态码 | 响应 |
|---|---|---|
| 三个字段均合法，邮箱未注册 | 200 | `{"status": "success", ...}` |
| 缺少 email / password / invite_code | 400 | 必填项缺失 |
| 密码长度 < 8 | 400 | 密码长度不足 |
| 密码无大写字母 | 400 | 密码格式错误 |
| 密码无小写字母 | 400 | 密码格式错误 |
| 密码无数字 | 400 | 密码格式错误 |
| 邀请码非 6 位字母数字 | 400 | 邀请码格式错误 |
| 邮箱已注册 | 409 | 邮箱冲突 |
| password = `"simulate_server_error"` | 500 | 服务器错误模拟 |

> **注意**：每次新一轮测试前，AI Test Designer 会自动调用 `/reset` 清空注册状态，避免状态污染。

### 操作步骤

1. 运行 `python start_server.py`（启动 Mock 后端 + Flask 主服务）
2. 浏览器访问 `http://127.0.0.1:8765`
3. **Step 1 — 导入需求**（三种方式任选其一）：
   - **方式一：上传文件** → 选择「上传文本文件」，选择 `.md` 或 `.txt` 文件
   - **方式二：手动粘贴** → 选择「手动输入」，直接粘贴需求文本
   - **方式三：CSV 批量** → 选择「上传 CSV 文件」（支持批量需求）
4. 填写 `被测后端 base_url` 为 `http://127.0.0.1:3001`
5. **Step 2 — 审查覆盖项**：LLM 自动解析需求，可手动增删等价类
6. **Step 3 — 确认 & 生成用例**：LLM 生成测试用例，可手动编辑
7. **Step 4 — 执行测试**：系统自动向 Mock 后端发送请求，生成 pass/fail 报告

### 现有示例需求文件

项目内置了以下需求文件，可直接上传使用：

| 文件 | 路径 | 说明 |
|------|------|------|
| **用户注册** ⭐ | `data/sample_requirements/r_user_register.md` | 与 Mock 后端完全匹配（推荐首次使用） |
| 推荐搜索 | `data/sample_requirements/r_reco_search.md` | ScholarLinkAI 语义搜索接口 |
| 论文列表 | `data/sample_requirements/r_paper_list.md` | 分页论文列表接口 |
| 多需求合并 | `data/sample_requirements/multi_requirements.md` | 含搜索/登录/论文列表 3 个接口 |

> 💡 **推荐首次体验**：选择「上传文本文件」→ 选取 `r_user_register.md` → base_url 填 `http://127.0.0.1:3001`，即可跑通完整流程。

---

## 四、场景 B — 测试「实际被测项目后端」

适用于：**对接真实运行中的 ScholarLinkAI 或其他项目后端**进行端到端测试。

### 架构

```
[浏览器]
   ↓ http://127.0.0.1:8765
[AI Test Designer (Flask)]  ← DeepSeek LLM 生成用例
   ↓ http://127.0.0.1:{被测后端端口}
[实际被测项目后端]  ← 真实数据库 + 业务逻辑
```

### 操作步骤

**第一步：启动被测项目后端**

```powershell
# 以 ScholarLinkAI 后端为例（Spring Boot / Flask，按实际情况启动）
# 确认后端监听的地址，例如 http://127.0.0.1:8080
```

**第二步：仅启动 AI Test Designer 主服务（不需要 Mock 后端）**

```powershell
# 当前目录：ai-test-designer/
$env:QWEN_API_KEY  = "sk-eeb65ecb7c884d45901da583f7c2adc0"
$env:QWEN_BASE_URL = "https://api.deepseek.com/v1"
$env:QWEN_MODEL    = "deepseek-chat"
$env:MOCK_LLM      = "0"
python api/server.py
```

**第三步：前端页面操作**

浏览器打开 `http://127.0.0.1:8765`，在 Step 1 的 `被测后端 base_url` 处填写**实际后端地址**，例如：

```
http://127.0.0.1:8080
```

然后导入需求（三种方式任选其一）：
- **上传需求文件** → 选择「上传文本文件」，选取项目对应的 `.md` / `.txt` 需求文档
- **手动粘贴** → 选择「手动输入」，粘贴需求文本
- **CSV 批量** → 选择「上传 CSV 文件」

> 💡 **导入真实项目的需求文件时，md 格式可参考 `data/sample_requirements/` 下的示例格式**。只需包含：需求 ID、接口路径、输入字段、等价类划分、预期响应即可。

其余操作与场景 A 相同。

---

## 五、测试结果输出位置

每次完整测试流程结束后，所有生成的文件自动保存到：

```
data/outputs/requirements/{需求ID}/
```

例如需求 ID 为 `R-001` 时，输出目录为：

```
data/outputs/requirements/R-001/
├── test_cases.json          ← FR3 黑盒测试用例（完整列表）
├── test_results.csv         ← 测试执行结果（pass/fail）
├── summary.json             ← 测试统计摘要
├── coverage_items.json      ← 覆盖项定义
├── whitebox_model.json      ← FR4 状态机模型
├── whitebox_sequences.json  ← FR4 测试序列
├── whitebox_coverage.json   ← FR4 覆盖分析详情
└── whitebox_summary.json    ← FR4 覆盖摘要
```

### 文件说明

| 文件名 | 内容 | 说明 |
|---|---|---|
| `test_cases.json` | FR3 黑盒测试用例 | ECP + BVA + 决策表，共 20 条 |
| `test_results.csv` | 测试执行结果 | 每条用例的 pass/fail、HTTP 状态码、响应体 |
| `summary.json` | 测试统计摘要 | 总用例数、通过率、覆盖率 |
| `coverage_items.json` | 覆盖项定义 | 等价类划分的完整列表 |
| `whitebox_model.json` | FR4 状态机模型 | 19 个状态 + 22 条迁移 |
| `whitebox_sequences.json` | FR4 测试序列（12 条） | 优化后的测试路径及步骤 |
| `whitebox_coverage.json` | FR4 覆盖分析详情 | 每条迁移是否覆盖 |
| `whitebox_summary.json` | FR4 覆盖摘要 | 状态覆盖率 + 迁移覆盖率 |

### 路径生成规则（技术说明）

`api/server.py`：

```python
req_dir = Path(output_dir) / "requirements" / re.sub(r"[^A-Za-z0-9_.-]", "_", requirement.req_id)
```

- `output_dir` 默认为 `data/outputs`（相对于 `ai-test-designer/`）
- `req_id` 中特殊字符替换为 `_`（`R-001` 保持不变）

---

## 六、测试模式速查表

| 模式 | LLM | 后端 | 启动方式 | 适用场景 |
|---|---|---|---|---|
| **全真实** | DeepSeek V3 | 实际项目后端 | 手动启动两个进程（见第二、四节） | 正式演示、验收测试 |
| **真实LLM + Mock后端** | DeepSeek V3 | mock_backend.py | `python start_server.py`（在 `ai-test-designer/` 目录下） | **日常开发调试（推荐）** |
| **Mock LLM + Mock后端** | MockLLMClient | mock_backend.py | `$env:MOCK_LLM="1"; python api/server.py` | 无网络/离线调试 |

---

## 七、常见问题

### Q1: 启动后 LLM 仍然走 Mock 模式

检查 `QWEN_API_KEY` 是否正确设置：

```powershell
echo $env:QWEN_API_KEY   # 应输出 sk-eeb65ecb7c884d45901da583f7c2adc0
```

若为空，重新执行 `$env:QWEN_API_KEY = "sk-..."` 后重启服务。

### Q2: 执行测试时提示连接 3001 失败

Mock 后端未启动。在 `ai-test-designer/` 目录下单独运行：

```powershell
python mock_backend.py
```

### Q3: 生成用例时 LLM 响应超时

默认超时 180 秒，DeepSeek 偶尔较慢属正常。如需调整：

```powershell
$env:LLM_TIMEOUT_SEC = "300"
```

### Q4: 如何重置 Mock 后端状态

手动调用 reset 接口：

```powershell
Invoke-WebRequest -Uri "http://127.0.0.1:3001/reset" -Method POST
```

或在 AI Test Designer 前端点击「执行测试」时会自动调用 `/reset`。

### Q5: Windows 代理拦截本地请求

若使用 Clash 等代理工具，Python 脚本可能无法访问 `localhost:3001`。  
解决方案：在脚本开头添加：

```python
import os
os.environ["no_proxy"] = "localhost,127.0.0.1"
```

---

## 八、当前测试结果（FR3 + FR4）

| 模块 | 类型 | 用例数 | 通过率 / 覆盖率 |
|---|---|---|---|
| **FR3 黑盒** | ECP（等价类划分） | 6 条 | 100% |
| **FR3 黑盒** | BVA（边界值分析） | 6 条 | 100% |
| **FR3 黑盒** | Decision Table（决策表） | 8 条 | 100% |
| **FR4 白盒** | 状态机 — 状态覆盖 | 12 序列 / 70 步 | 100%（19/19） |
| **FR4 白盒** | 状态机 — 迁移覆盖 | 12 序列 / 70 步 | 100%（22/22） |

代码已提交至分支 `FR3.0/4.0`，commit `03222f8`。
