# 实验装置图与技术路线图 · Skill

郑州大学第二期分站赛第 04 题作品，题目 ID `challenge-9034312d`，补充工单 `apparatus_and_technical_route`。

本仓库是正式提交的 Skill 资源包（UTF-8 文本），入口为 [`SKILL.md`](SKILL.md)。评审无需登录即可浏览本仓库。

## Skill 做什么

把装配说明、方法原文、实验清单或已有原图，转成可编辑的实验装置图、物料流程图和编号技术路线图，并交付实渲染预览与来源记录。它只负责结构、时序、流向和阶段依赖的图形表达，不做数据拟合、方案科学性评价或论文排版。

## 目录

| 文件 | 作用 |
|---|---|
| `SKILL.md` | Skill 入口：触发条件、取图路径、执行步骤、收尾核对 |
| `guide.md` | 使用方法：模型字段、图元规则、空间装配、局部修改、环境与失败处理 |
| `draw.py` | 由证据关联的 JSON 模型生成分层可编辑 SVG，并调用导出 |
| `export.py` | 把 SVG 导出为 PDF/PNG，写 `*.render.json` 渲染记录（引擎、像素、有效 DPI、字体） |
| `examples/` | 自拟练习材料与最小示例模型，仅演示用法，不是平台固定案例结果 |

## 最小调用示例

```sh
S=/skills/weekly-skill
python3 -B "$S/draw.py" /app/output/setup.json      # 新图：模型 -> SVG/PDF/PNG + render.json
python3 -B "$S/export.py" /app/output/revised.svg 300   # 已有 SVG：只做导出与检查
```

模型包含 `title`、`nodes`、`edges`；节点填 `id,label,src`，边填 `id,from,to,kind,src`。`kind` 取 `flow / light / energy / signal / step / depends / return / waste / link`，每种关系都必须有能回到原文的 `src`。

## 依赖

Python 3.9+ 标准库即可出 SVG。PDF/PNG 预览按 Inkscape 1.x → PyMuPDF 1.23+ → CairoSVG 2.7+ 顺序尝试，缺失时如实降级并在 `*.render.json` 记录。

## 边界

自动布局适用于短标签、少量分支的拓扑示意。多回路、跨列连线、同一对端点存在多种关系或严格空间布局时，直接改用原生工具按坐标绘制，再用 `export.py` 检查导出件。缺少依据的部件、管路或接口一律留空并记为待确认，不按常识补齐。
