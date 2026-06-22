# Grocery Image Retrieval System

## 系统简介

基于五阶段搜索框架的商品图像检索系统，支持**文字搜图**和**以图搜图**两种输入方式，使用 CLIP + Upstash Vector + Gradio 技术栈。

### 主要功能

- 📝 **文字搜图**: 输入商品描述（英文），返回相似图像
- 🖼️ **以图搜图**: 上传商品图片，返回相似图像
- 🎯 **相似度排序**: 结果按相似度从高到低排列
- ⭐ **收藏功能**: 收藏感兴趣的搜索结果
- 🎨 **友好界面**: 基于 Gradio 的现代化 Web 界面

## 技术栈

| 技术 | 版本 | 用途 |
|------|------|------|
| PyTorch | ≥2.0 | 深度学习框架 |
| Transformers | ≥4.30 | CLIP 模型加载 |
| Upstash Vector | ≥0.5.0 | 向量存储与检索 |
| Gradio | ≥4.0 | Web 界面 |
| Pillow | ≥10.0 | 图像处理 |

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env`，并填写 Upstash Vector 配置：

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```
UPSTASH_VECTOR_URL=https://your-vector-url.upstash.io
UPSTASH_VECTOR_TOKEN=your_token_here
```

### 3. 获取 Upstash Vector 凭证

1. 访问 [Upstash Console](https://console.upstash.com/)
2. 创建新的 Vector 索引
3. 复制 URL 和 TOKEN 到 `.env` 文件

### 4. 构建向量索引

首次运行需要构建向量索引：

```bash
python scripts/build_index.py
```

### 5. 启动应用

```bash
python main.py
```

应用将在 `http://localhost:7860` 启动。

## 项目结构

```
d:\软件工程课程\UI\作业三\
├── src/                          # 源代码目录
│   ├── __init__.py
│   ├── config.py                 # 配置管理
│   ├── clip_encoder.py           # CLIP 编码器
│   ├── vector_store.py           # 向量存储操作
│   ├── data_processor.py         # 数据预处理
│   ├── search_engine.py          # 搜索引擎
│   └── app.py                    # Gradio 应用
├── scripts/                      # 脚本目录
│   └── build_index.py            # 构建索引脚本
├── GroceryStoreDataset/          # 数据集目录
├── docs/                         # 文档目录
├── .env.example                  # 环境变量示例
├── requirements.txt              # Python 依赖
├── main.py                       # 主入口文件
└── README.md                     # 项目说明
```

## 使用说明

### 文字搜图

1. 在文本框输入商品描述（英文），如：
   - `red apple`
   - `banana`
   - `kiwi`
   - `lemon`
2. 点击「搜索」按钮
3. 查看返回的相似图像

### 以图搜图

1. 点击图片上传区域，选择商品图片
2. 点击「搜索」按钮
3. 查看返回的相似图像

### 调整结果数量

使用滑块调整返回结果数量（1-20），默认为 5。

## 硬件要求

- **CPU**: 现代多核处理器
- **内存**: ≥8GB（推荐 16GB）
- **显卡**: 不限（默认使用 CPU 运行）
- **存储**: ≥5GB 可用空间

### AMD 显卡说明

本系统默认使用 CPU 运行 CLIP 模型，无需 GPU。如需使用 AMD GPU 加速，需安装 ROCm 版本的 PyTorch。

## 数据集

使用 GroceryStoreDataset 数据集：

- **图像数量**: 5125 张
- **细粒度类别**: 81 个
- **粗粒度类别**: 42 个
- **类别**: 水果、蔬菜、纸盒商品

## 性能指标

| 指标 | 数值 |
|------|------|
| 单次搜索响应时间 | < 3 秒 |
| 索引构建时间 | 约 15 分钟 |
| 向量维度 | 512 维 |

## 故障排除

### 1. CLIP 模型下载失败

使用国内镜像源：

```bash
export HF_ENDPOINT=https://hf-mirror.com
```

### 2. Upstash Vector 连接失败

检查 `.env` 文件中的 URL 和 TOKEN 是否正确。

### 3. 内存不足

减小 `config.py` 中的 `BATCH_SIZE` 值（默认 16）。

## 许可证

本项目仅用于教学目的。

## 作者

同济大学计算机科学与技术学院
