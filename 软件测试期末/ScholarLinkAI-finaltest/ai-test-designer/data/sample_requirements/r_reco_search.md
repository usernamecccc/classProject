# R-RECO-SEARCH

- 接口: `GET /recommendationOrchestrator/search`
- 描述: 基于向量相似度执行语义搜索。
- 输入:
  - `query` 必填，不能为空
  - `topk` 可选，默认 5，超过 10 裁剪到 10，非法值回退到 5
- 预期:
  - `query` 为空或缺失 -> HTTP 400 + `status=error`
  - `query` 有效 -> HTTP 200 + `status=success`
  - 成功响应包含 `data.results`、`data.query`、`data.topk`

