# R-USER-REGISTER

## 需求描述

用户通过邮箱、密码和邀请码注册新账号。

## 接口信息

- **方法**：POST
- **路径**：`/auth/register`
- **Content-Type**：`application/json`

## 输入字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `email` | string | ✅ | 用户邮箱地址 |
| `password` | string | ✅ | 密码 |
| `invite_code` | string | ✅ | 邀请码 |

## 输入规则与等价类

### email
- 有效：合法邮箱格式，且未被注册过
- 无效：
  - 空字符串 / 缺失 → HTTP 400
  - 已注册过的邮箱 → HTTP 409（冲突）

### password
- 有效：满足以下全部规则
  - 长度 ≥ 8 位
  - 包含至少一个大写字母 `[A-Z]`
  - 包含至少一个小写字母 `[a-z]`
  - 包含至少一个数字 `[0-9]`
- 无效（任一规则违反）→ HTTP 400
  - 长度 < 8
  - 缺少大写字母
  - 缺少小写字母
  - 缺少数字

### invite_code
- 有效：恰好 6 位字母数字组合 `[A-Za-z0-9]{6}`
- 无效：
  - 非法格式（长度 ≠ 6 或含非字母数字字符）→ HTTP 400
  - 空字符串 / 缺失 → HTTP 400

## 预期响应

### 注册成功
```json
{
  "status": "success",
  "message": "注册成功",
  "data": { "user": { "email": "<email>" } }
}
```
HTTP 状态码：200

### 参数校验失败
```json
{
  "status": "error",
  "message": "<具体错误原因>"
}
```
HTTP 状态码：400

### 邮箱已注册
```json
{
  "status": "error",
  "message": "邮箱已被注册"
}
```
HTTP 状态码：409

### 服务器错误（模拟）
当 `password = "simulate_server_error"` 时返回 HTTP 500。

## 测试注意事项

- 每轮测试前系统会自动调用 `POST /reset` 清空已注册邮箱状态
- 同一邮箱不可重复注册成功
