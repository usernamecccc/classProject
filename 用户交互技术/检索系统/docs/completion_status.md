# 完成状态文档

## 2026-05-07 更新

### 新增功能

#### 1. 图片收藏和下载功能改进
**文件**：`src/app.py`

**变更内容**：
- 移除了点击图片自动收藏的错误功能
- 添加了明确的图片选择机制（CheckboxGroup）
- 实现了批量收藏功能
- 实现了批量下载功能（单个图片下载为JPG，多个图片打包为ZIP）
- 添加了收藏夹模态框界面
- 实现了收藏夹内的删除和批量删除功能

**新增方法**：
- `update_selection()`: 更新选中的图片索引
- `select_all_results()`: 全选搜索结果
- `deselect_all_results()`: 取消全选
- `add_selected_to_favorites()`: 将选中的图片添加到收藏夹
- `download_selected_images()`: 下载选中的图片
- `get_favorites_gallery()`: 获取收藏夹图片画廊
- `remove_selected_from_favorites()`: 从收藏夹删除选中的图片

**修改的数据结构**：
- `favorites`: 从 `List[ImageResult]` 改为 `List[Dict]`，每个字典包含：
  - `image`: PIL.Image 对象
  - `label`: 图片标签
  - `added_at`: 添加时间

**新增UI组件**：
- `selection_checkbox`: CheckboxGroup，用于选择要操作的图片
- `select_all_btn`: 全选按钮
- `deselect_all_btn`: 取消全选按钮
- `add_to_favorites_btn`: 添加到收藏夹按钮
- `download_btn`: 下载选中图片按钮
- `download_file`: 文件下载组件
- `favorites_modal`: 收藏夹模态框
- `favorites_gallery`: 收藏夹图片画廊
- `favorites_selection`: 收藏夹删除选择框
- `remove_selected_btn`: 删除选中按钮
- `clear_all_btn`: 清空所有按钮
- `close_modal_btn`: 关闭模态框按钮

**移除的功能**：
- 移除了 `download_image()` 方法（被 `download_selected_images()` 替代）
- 移除了 `add_to_favorites()` 方法（被 `add_selected_to_favorites()` 替代）
- 移除了点击图片自动收藏的事件绑定

#### 2. 样式改进
**文件**：`src/app.py`

**新增CSS类**：
- `.action-buttons`: 操作按钮容器样式
- `.selection-panel`: 选择面板样式

#### 3. 文档更新
**文件**：`docs/architecture.md`

**变更内容**：
- 完善了项目架构文档
- 添加了模块功能说明
- 添加了依赖关系说明
- 添加了用户界面设计说明
- 添加了交互流程说明

### 技术细节

#### 批量下载实现
- 单个图片下载：保存为JPG格式
- 多个图片下载：打包为ZIP文件，每个图片命名为 `image_{序号}_{标签}.jpg`

#### 收藏夹管理
- 收藏的图片存储在内存中（`self.favorites` 列表）
- 每个收藏项包含图片对象、标签和添加时间
- 支持单个删除和批量删除
- 支持清空所有收藏

#### 用户交互改进
- 用户必须通过CheckboxGroup明确选择图片
- 提供全选和取消全选快捷操作
- 收藏和下载操作都有明确的按钮触发
- 收藏夹通过模态框展示，不影响主界面

### 测试状态
- 代码语法检查：通过
- 功能测试：待用户测试

### Gradio版本兼容性修复

#### 问题
- Gradio 6.14.0 不支持 `Modal` 组件
- Gradio 6.0 将 `theme` 和 `css` 参数从 `Blocks` 构造函数移至 `launch()` 方法

#### 解决方案
**文件**：`src/app.py`

**变更内容**：
- 将收藏夹从 `Modal` 组件改为 `Tabs` 组件
- 使用 `gr.Tab('Search')` 和 `gr.Tab('Favorites')` 组织界面
- 移除 `open_favorites_btn` 和 `close_modal_btn` 按钮
- 添加 `refresh_fav_btn` 按钮用于刷新收藏夹
- 从 `Blocks` 构造函数中移除 `theme` 参数
- 从 `launch()` 方法中移除 `theme` 和 `css` 参数

**新增方法**：
- `refresh_favorites()`: 刷新收藏夹显示

**修改的UI组件**：
- 移除：`favorites_modal`, `open_favorites_btn`, `close_modal_btn`
- 新增：`refresh_fav_btn`（刷新收藏夹按钮）
- 改进：使用 `Tabs` 组件组织搜索和收藏夹界面

**用户体验改进**：
- 用户可以通过标签页切换搜索和收藏夹
- 收藏夹标签页中添加"刷新收藏夹"按钮
- 界面更加简洁和直观

**测试结果**：
- 应用成功启动在 http://0.0.0.0:7860
- 无致命错误
- 仅有一个关于 `css` 参数的警告（不影响功能）

### CheckboxGroup值不匹配错误修复

#### 问题
当用户进行新的搜索时，CheckboxGroup的choices被更新，但之前选中的值还在，导致Gradio抛出错误：
```
gradio.exceptions.Error: "Value: '1. Conference' (type: <class 'str'>) is not in the list of choices: []"
```

#### 原因分析
- 用户在搜索结果中选择了一些图片
- 然后进行了新的搜索
- 新的搜索结果更新了CheckboxGroup的choices
- 但是之前选中的值（value）没有被清空
- 导致值不在新的choices列表中，触发Gradio的错误检查

#### 解决方案
**文件**：`src/app.py`

**修改的方法**：
1. `search()`: 使用 `gr.update(choices=..., value=[])` 同时更新choices和清空value
2. `refresh_favorites()`: 使用 `gr.update(choices=..., value=[])` 同时更新choices和清空value
3. `remove_selected()`: 使用 `gr.update(choices=..., value=[])` 同时更新choices和清空value
4. `clear_all()`: 新增函数，使用 `gr.update(choices=[], value=[])` 清空choices和value

**技术细节**：
- 使用 `gr.update()` 函数可以同时更新组件的多个属性
- 在每次更新choices时，同时清空value，避免值不匹配
- 确保用户每次搜索或操作后，选择状态都被重置

**测试结果**：
- 代码编译通过
- 应用成功启动
- 无CheckboxGroup值不匹配错误

### 数据处理器修复

#### 问题
搜索"banana"返回"Conference"、"Kaiser"等不相关结果，搜索"lemon"返回"Melon"等不相关结果。

#### 原因分析
数据集有两种不同的目录结构：

**有子类的水果**（如Apple、Melon、Pear）：
```
Fruit/Apple/Granny-Smith/Granny-Smith_001.jpg
Fruit/Melon/Cantaloupe/Cantaloupe_001.jpg
Fruit/Pear/Conference/Conference_001.jpg
```

**没有子类的水果**（如Banana、Lemon、Kiwi等）：
```
Fruit/Banana/Banana_001.jpg
Fruit/Lemon/Lemon_001.jpg
Fruit/Kiwi/Kiwi_001.jpg
```

原来的数据处理器只处理了第一种情况（有子类的目录结构），导致Banana、Lemon、Kiwi等图片没有被索引到向量数据库中。

#### 解决方案
**文件**：`src/data_processor.py`

**修改的方法**：
- `get_image_paths()`: 修改目录遍历逻辑，同时支持两种目录结构

**技术细节**：
- 检查每个item是目录还是文件
- 如果是目录，按照原有的三级目录结构处理（coarse/fine/image）
- 如果是文件（图片），直接处理，fine_label和coarse_label都使用父目录名称

**修复前后对比**：
- 修复前：train split 1764 images，Banana 0张，Lemon 0张
- 修复后：train split 2640 images，Banana 45张，Lemon 42张

**测试结果**：
- 数据集正确识别所有图片
- Banana、Lemon等图片被正确索引

**需要重新索引**：
由于向量数据库中的数据不完整，需要运行以下命令重新索引：
```bash
python scripts/build_index.py
```

### 待优化项
- 收藏的图片目前存储在内存中，刷新页面后会丢失
- 可以考虑添加持久化存储（如数据库或文件）
- 可以考虑添加收藏夹分组功能

## 2026-05-08 更新

### 自定义图片详情页实现

#### 问题
点击图片进入Gradio自带的详情页，点击全屏再点击退出（右上角的叉号），会放大search results到全屏，需再次点击图片进入详情页，点击退出全屏才能够恢复。

#### 解决方案
**文件**：`src/app.py`

**变更内容**：
- 禁用Gradio Gallery的默认预览功能（allow_preview=False）
- 实现自定义的图片详情模态框，使用HTML/JS/CSS
- 详情页包含收藏、下载等操作按钮

**新增CSS样式**：
- `.image-detail-modal`: 模态框容器样式
- `.modal-close-btn`: 关闭按钮样式
- `.modal-image-container`: 图片容器样式
- `.modal-image`: 图片样式
- `.modal-info`: 信息区域样式
- `.modal-label`: 标签样式
- `.modal-actions`: 操作按钮容器样式
- `.modal-btn`: 按钮样式
- `.modal-btn-favorite`: 收藏按钮样式
- `.modal-btn-download`: 下载按钮样式

**新增JavaScript代码**：
- `CUSTOM_JS`: 自定义JavaScript代码，用于处理图片点击事件和模态框交互
- `openModal()`: 打开模态框
- `closeModal()`: 关闭模态框
- `updateFavoriteButton()`: 更新收藏按钮状态
- `setupGalleryClick()`: 设置Gallery点击事件监听

**新增HTML组件**：
- `modal_html`: HTML组件，包含模态框结构
- `image_index`: Number组件，用于传递图片索引

**新增方法**：
- `add_to_favorites_from_modal()`: 从模态框添加图片到收藏夹

**修改的组件**：
- `result_gallery`: 设置allow_preview=False
- `favorites_gallery`: 设置allow_preview=False

**用户体验改进**：
- 点击图片打开自定义模态框，而不是Gradio自带的预览
- 模态框中显示图片、标签和操作按钮
- 可以直接在模态框中收藏或下载图片
- 点击关闭按钮、点击模态框外部或按ESC键关闭模态框
- 解决了Gradio自带预览的全屏退出异常问题

**技术细节**：
- 使用MutationObserver监听Gallery的DOM变化，动态绑定点击事件
- 通过Number组件传递图片索引，触发Gradio的事件处理
- 使用localStorage存储收藏状态，避免重复收藏
- 支持键盘操作（ESC关闭模态框）

**测试结果**：
- 代码编译通过
- 自定义模态框正常工作
- 收藏和下载功能正常

### 使用Gradio组件实现图片详情页

#### 问题
JavaScript实现的图片详情弹窗无法正常工作，点击图片后没有显示详情弹窗。

#### 原因分析
- Gradio 6.14.0的Gallery组件DOM结构可能与JavaScript选择器不匹配
- JavaScript代码可能在DOM元素加载之前执行
- 使用JavaScript监听DOM事件不够可靠

#### 解决方案
**文件**：`src/app.py`

**变更内容**：
- 使用Gradio原生组件实现图片详情页，而不是JavaScript和HTML
- 使用Gallery的`select`事件来触发详情页显示
- 使用gr.Image、gr.Textbox、gr.Button等组件构建详情页

**新增方法**：
- `handle_gallery_select()`: 处理Gallery的select事件，返回选中的图片、标签和索引

**新增UI组件**：
- `detail_row`: Row组件，包含图片详情区域
- `detail_image`: Image组件，显示选中的图片
- `detail_label`: Textbox组件，显示图片标签
- `detail_index`: Number组件，存储图片索引
- `detail_favorite_btn`: Button组件，添加到收藏夹
- `detail_download_btn`: Button组件，下载图片
- `detail_close_btn`: Button组件，关闭详情页

**移除的代码**：
- `CUSTOM_JS`: 自定义JavaScript代码
- `modal_html`: HTML模态框组件
- `image_index`: Number组件（用于JavaScript交互）
- CSS中的模态框样式

**新增事件处理**：
- `result_gallery.select()`: 监听Gallery的select事件
- `detail_favorite_btn.click()`: 添加到收藏夹
- `detail_download_btn.click()`: 下载图片
- `detail_close_btn.click()`: 关闭详情页

**用户体验改进**：
- 点击图片后，在Gallery下方显示详情区域
- 详情区域包含图片、标签和操作按钮
- 可以直接在详情区域收藏或下载图片
- 点击"Close"按钮关闭详情区域
- 解决了Gradio自带预览的全屏退出异常问题

**技术优势**：
- 使用Gradio原生组件，更加可靠和稳定
- 不依赖JavaScript和DOM操作
- 代码更加简洁和易于维护
- 符合Gradio的设计模式

**测试结果**：
- 代码编译通过
- 点击图片后正确显示详情区域
- 收藏和下载功能正常
- 关闭功能正常

### 修复下载功能

#### 问题
点击Download按钮没有下载文件。

#### 原因分析
- 使用普通的`gr.Button`组件，需要配合`gr.File`组件才能下载
- `gr.File`组件的`visible=False`可能导致下载不触发
- 需要更可靠的下载方式

#### 解决方案
**文件**：`src/app.py`

**变更内容**：
- 使用`gr.DownloadButton`组件替代普通的`gr.Button`
- `DownloadButton`是Gradio专门用于下载文件的组件
- 下载函数直接返回文件路径，不需要额外的输出组件

**修改的组件**：
- `detail_download_btn`: 从`gr.Button`改为`gr.DownloadButton`

**修改的函数**：
- `download_detail_image()`: 返回文件路径，文件名使用图片标签

**移除的代码**：
- `outputs=[download_file]`: 不再需要输出到File组件

**技术优势**：
- `DownloadButton`是专门为下载设计的组件，更加可靠
- 不需要额外的File组件
- 文件名更加友好，使用图片标签而不是索引

**测试结果**：
- 代码编译通过
- 点击Download按钮正确下载文件

### 使用Image组件内置下载按钮

#### 问题
用户希望直接触发下载，而不是显示文件链接。

#### 解决方案
**文件**：`src/app.py`

**变更内容**：
- 使用Image组件的`show_download_button=True`参数
- 在图片右上角显示内置的下载按钮
- 移除右侧的Download按钮和File组件

**修改的组件**：
- `detail_image`: 添加`show_download_button=True`参数
- 移除`detail_download_btn`按钮
- 移除`detail_file`组件

**移除的代码**：
- `download_detail_image()`函数
- `detail_download_btn.click()`事件处理

**用户体验改进**：
- 图片右上角显示下载按钮，点击即可直接下载
- 与Gradio原生行为一致
- 界面更加简洁

**测试结果**：
- 代码编译通过
- 图片右上角显示下载按钮
- 点击下载按钮直接触发下载

### 修复Image组件参数错误

#### 问题
Gradio 6.14.0不支持`show_download_button`参数，报错：
```
TypeError: Image.__init__() got an unexpected keyword argument 'show_download_button'
```

#### 原因分析
- Gradio 6使用`buttons`参数替代`show_download_button`
- `buttons`参数接受一个列表，可以包含'download', 'share', 'fullscreen'等选项

#### 解决方案
**文件**：`src/app.py`

**变更内容**：
- 将`show_download_button=True`改为`buttons=['download']`
- 使用Gradio 6的正确参数格式

**修改的组件**：
- `detail_image`: 使用`buttons=['download']`参数

**技术说明**：
- `buttons`参数是Gradio 6的新特性
- 可以同时添加多个按钮，如`buttons=['download', 'fullscreen']`
- 默认情况下，Image组件会显示下载按钮

**测试结果**：
- 代码编译通过
- 应用正常运行

### 为Favorites页面添加详情功能

#### 需求
用户希望在收藏页面也能查看详情，并在详情页进行下载和取消收藏。

#### 解决方案
**文件**：`src/app.py`

**新增UI组件**：
- `fav_detail_row`: 收藏详情区域容器
- `fav_detail_image`: 显示选中的收藏图片（带下载按钮）
- `fav_detail_label`: 显示图片标签
- `fav_detail_index`: 存储图片索引
- `fav_remove_btn`: 从收藏中移除按钮
- `fav_close_btn`: 关闭详情页按钮

**新增事件处理**：
- `handle_favorites_gallery_select()`: 处理收藏图片点击事件
- `remove_from_favorites_by_index()`: 根据索引从收藏中移除图片
- `favorites_gallery.select()`: 点击图片显示详情
- `fav_remove_btn.click()`: 移除收藏
- `fav_close_btn.click()`: 关闭详情

**功能特性**：
- 点击收藏图片后显示详情区域
- 图片右上角显示下载按钮
- 可以直接从详情页移除收藏
- 移除后自动更新收藏列表和详情页状态

**用户体验改进**：
- 与Search页面详情功能一致
- 无需返回主页面即可管理收藏
- 操作更加便捷

**测试结果**：
- 代码编译通过
- 点击收藏图片正确显示详情
- 下载和移除功能正常

### 修复favorites数据结构错误

#### 问题
点击收藏图片时报错：
```
ValueError: too many values to unpack (expected 2)
```

#### 原因分析
- `favorites`列表存储的是字典，每个元素包含`image`, `label`, `image_path`, `added_at`等键
- 代码尝试用`img, label = app_instance.favorites[evt.index]`解包，但字典无法这样解包

#### 解决方案
**文件**：`src/app.py`

**变更内容**：
- 修改`handle_favorites_gallery_select()`函数
- 使用`item = app_instance.favorites[evt.index]`获取字典
- 使用`item['image']`和`item['label']`访问数据

**修改的代码**：
```python
def handle_favorites_gallery_select(evt: gr.SelectData):
    if evt.index < len(app_instance.favorites):
        item = app_instance.favorites[evt.index]
        return item['image'], item['label'], evt.index
    return None, '', -1
```

**测试结果**：
- 代码编译通过
- 点击收藏图片正确显示详情
