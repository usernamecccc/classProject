# 玉石 · 时光轨迹

叙事型单页应用：以滚动为主线介绍玉石文化。精简版，包含章节结构、滚动激活与导航。

## 技术栈

- **Vite** + TypeScript
- **Tailwind CSS**
- 原生 JS（Intersection Observer 驱动章节激活）

## 本地运行

```bash
npm install
npm run dev
```

浏览器打开终端显示的本地地址（通常 `http://localhost:5173`）。

## 构建与预览

```bash
npm run build
npm run preview
```

## 项目结构

- `index.html` — 单页骨架与头部/导航容器
- `src/main.ts` — 入口：渲染章节、初始化滚动与导航
- `src/data/chapters.ts` — 章节数据（标题、摘要、图片 URL）
- `src/renderChapters.ts` — 根据数据生成章节 DOM
- `src/modules/scrollActivation.ts` — 滚动进入视口时激活章节并更新 URL hash
- `src/modules/navigation.ts` — 顶部章节导航与高亮

## 后续可扩展

- 替换 `chapters.ts` 中的图片为本地 WebP 资源
- 增加更多章节或地图组件（如 Leaflet）
- 接入 GSAP ScrollTrigger 做更复杂动画
- 添加背景音频或按章节的音频
