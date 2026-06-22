R-PAPER-LIST

描述：分页返回论文列表。
接口：GET /papers/list
输入变量：Query page、page_size（名称以 Swagger 为准）。

等价类：
- 默认分页；
- page=1、较大 page_size；
- 非法：非数字、page 或 page_size 为 0 或负数 -> HTTP 400，status=error（当前实现）。

预期（成功）：
- HTTP 200，status=success；data 中含论文数组与分页信息。

