# SE-Program-ScholarLinkAI

所有测试相关内容，位于ai-test-designer文件夹下

### 数据库字段设计

#### 元数据数据库

表1：papers
paper_id, abstract, pdf_url, title, author

表2：users
user_id, username, password, interest

表3：recommendations
user_id, paper_id, blog
