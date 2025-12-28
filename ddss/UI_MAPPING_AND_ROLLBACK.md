# 前端字段映射与回滚指南

## 字段映射
- 源数据：后端返回 `result.data`，示例字段：
  - `total_count`: 总词频计数
  - `all_words`: 形如 `[word, count]` 的数组
  - `top_words`: Top-N 词频数组
  - `pos_stats`: 词性分布数组，形如 `{ name, value }`
  - `sentiment`: `{ score, label, trend? }`
- 仪表盘视图模型：
  - KPI
    - 总词数 ← `total_count`（若缺失则以 `sum(all_words[*].count)` 近似）
    - 句数 ← 暂无（显示 `--`，后续可由后端提供）
    - 正向率 ← `sentiment.score`（0–1），前端显示为百分比
    - 处理时长 ← 前端测算 `响应耗时(ms)`
  - 词性分布 ← `pos_stats`
  - 词云 ← `all_words` 转换为 `{ name, value }`
  - 排行表 ← `top_words`
  - 趋势图 ← 若后端有 `sentiment.trend`，则分别映射 `positive|negative|neutral`；否则显示当前得分

## 受影响文件
- 页面结构：[index.html](file:///d:/360MoveData/Users/r'r/Desktop/ddss/templates/index.html)
- 样式：[style.css](file:///d:/360MoveData/Users/r'r/Desktop/ddss/static/css/style.css)
- 逻辑与渲染：[main.js](file:///d:/360MoveData/Users/r'r/Desktop/ddss/static/js/main.js)
- 原型参考：`ui-preset/` 目录

## 替换与回滚
- 替换步骤：
  1. 保持后端不变，直接使用改造后的 `templates/static`。
  2. 若需要对比，请用浏览器打开 `ui-preset/index.html` 查看原型。
  3. 若后端追加字段（如句数或趋势），`main.js` 将自动适配。
- 回滚步骤：
  1. 用版本管理或备份还原改动前的 `index.html`、`style.css`、`main.js`。
  2. 删除新增的仪表盘容器（`#dashboardArea`）相关 DOM。
  3. 如需彻底移除原型，删除 `ui-preset/` 目录。

## 验证清单
- 文本粘贴与文件上传均可分析并展示结果
- 进度条在上传与处理阶段均有反馈，超时给出提示
- 仪表盘 KPI、词云、排行、词性图与原结果一致
- 主题切换能重绘图表与颜色

