# 项目架构文档

## 文件结构

```
src/
├── __init__.py              # 包初始化文件
├── app.py                   # Gradio应用主文件
├── clip_encoder.py          # CLIP编码器
├── config.py                # 配置文件
├── data_processor.py        # 数据处理器
├── search_engine.py         # 搜索引擎
└── vector_store.py          # 向量存储
```

## 模块功能

### app.py
**功能**：Gradio Web应用主文件，提供用户界面和交互逻辑

**主要类**：
- `GradioApp`: 应用主类，管理搜索、收藏和下载功能

**核心功能**：
1. 图片搜索（文本搜索和图片搜索）
2. 图片收藏管理
3. 图片下载（单个和批量）
4. 收藏夹管理

**依赖关系**：
- 依赖 `search_engine.py` 进行图片搜索
- 依赖 `config.py` 获取配置信息
- 使用 Gradio 库提供Web界面

**数据结构**：
- `favorites`: List[Dict] - 收藏的图片列表，每个元素包含：
  - `image`: PIL.Image - 图片对象
  - `label`: str - 图片标签
  - `added_at`: str - 添加时间

### search_engine.py
**功能**：搜索引擎核心逻辑

**主要类**：
- `ImageResult`: 图片搜索结果数据类
- `SearchEngine`: 搜索引擎类

**依赖关系**：
- 依赖 `clip_encoder.py` 进行特征编码
- 依赖 `vector_store.py` 进行向量检索
- 依赖 `config.py` 获取配置信息

### clip_encoder.py
**功能**：CLIP模型编码器，用于文本和图片的特征提取

**依赖关系**：
- 使用 transformers 库加载 CLIP 模型
- 依赖 `config.py` 获取模型配置

### vector_store.py
**功能**：向量存储和检索

**依赖关系**：
- 使用 Upstash Vector 进行向量存储
- 依赖 `config.py` 获取 Upstash 配置

### config.py
**功能**：项目配置管理

**配置项**：
- `UPSTASH_VECTOR_URL`: Upstash Vector URL
- `UPSTASH_VECTOR_TOKEN`: Upstash Vector Token
- `CLIP_MODEL_NAME`: CLIP 模型名称
- `DATASET_PATH`: 数据集路径
- `MAX_RESULTS`: 最大搜索结果数
- `DEFAULT_TOP_K`: 默认返回结果数
- `DEVICE`: 运行设备（CPU/GPU）

### data_processor.py
**功能**：数据预处理和加载

**主要类**：
- `DataProcessor`: 数据处理器类

**核心功能**：
1. 加载类别信息（classes.csv）
2. 遍历数据集目录获取图片路径
3. 构建向量索引

**依赖关系**：
- 依赖 `config.py` 获取数据集路径
- 依赖 `clip_encoder.py` 进行图片编码
- 依赖 `vector_store.py` 存储向量

**数据集目录结构支持**：
支持两种不同的目录结构：

1. **有子类的结构**（如Apple、Melon、Pear）：
   ```
   {split}/{category}/{coarse_label}/{fine_label}/{image_file}
   例如：train/Fruit/Apple/Granny-Smith/Granny-Smith_001.jpg
   ```

2. **无子类的结构**（如Banana、Lemon、Kiwi）：
   ```
   {split}/{category}/{coarse_label}/{image_file}
   例如：train/Fruit/Banana/Banana_001.jpg
   ```

**主要方法**：
- `_load_classes()`: 加载classes.csv文件
- `get_image_paths()`: 获取指定split的所有图片路径和元数据
- `build_index()`: 构建向量索引

**元数据结构**：
每个图片的元数据包含：
- `path`: 相对于数据集根目录的路径
- `fine_label`: 细粒度标签
- `coarse_label`: 粗粒度标签
- `category`: 类别（Fruit/Vegetables/Packages）

## 数据流程

### 索引构建流程
1. **数据加载**：`DataProcessor.get_image_paths()` 遍历数据集目录
2. **图片编码**：`CLIPEncoder.encode_image()` 将图片转换为512维向量
3. **向量存储**：`VectorStore.upsert_vectors()` 将向量存储到Upstash Vector
4. **元数据存储**：每个向量关联图片路径、标签等元数据

### 搜索流程
1. **查询编码**：
   - 文本搜索：`CLIPEncoder.encode_text()` 将文本转换为512维向量
   - 图片搜索：`CLIPEncoder.encode_image()` 将图片转换为512维向量

2. **向量检索**：`VectorStore.query()` 在向量数据库中查找最相似的向量

3. **结果转换**：`SearchEngine._convert_results()` 将检索结果转换为`ImageResult`对象

4. **结果展示**：`GradioApp.search()` 在Gallery中展示搜索结果

### 数据流向图
```
数据集图片
    ↓
DataProcessor (遍历目录)
    ↓
CLIPEncoder (编码为向量)
    ↓
VectorStore (存储向量)
    ↓
用户查询 (文本/图片)
    ↓
CLIPEncoder (编码查询)
    ↓
VectorStore (向量检索)
    ↓
SearchEngine (结果转换)
    ↓
GradioApp (界面展示)
```

## 用户界面设计

### 主界面结构
应用使用 `Tabs` 组件组织两个主要标签页：

#### 1. 搜索标签页（Search Tab）
**搜索面板**：
- 文本搜索输入框
- 图片上传输入框
- 结果数量滑块
- 搜索按钮
- 收藏夹信息显示

**搜索结果区域**：
- 图片画廊（Gallery）
- 图片选择面板（CheckboxGroup）
- 全选/取消全选按钮
- 添加到收藏夹按钮
- 下载选中图片按钮

**使用说明卡片**：
- 操作步骤说明

#### 2. 收藏夹标签页（Favorites Tab）
**收藏夹管理界面**：
- 收藏图片画廊
- 删除选择面板（CheckboxGroup）
- 全选/取消全选按钮
- 删除选中按钮
- 清空所有按钮
- 刷新收藏夹按钮

### 交互流程
1. 用户在"Search"标签页输入搜索条件并点击搜索
2. 系统显示搜索结果和选择选项
3. 用户选择图片（可多选）
4. 用户可以：
   - 添加选中的图片到收藏夹
   - 下载选中的图片（单个下载为JPG，多个下载为ZIP）
5. 用户切换到"Favorites"标签页查看和管理收藏的图片
6. 在收藏夹中可以：
   - 刷新收藏夹显示
   - 删除单个或批量删除图片
   - 清空所有收藏
