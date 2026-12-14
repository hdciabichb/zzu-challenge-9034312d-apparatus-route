# 画图、修改与复核 · 1.0

本目录的图元、脚本和练习材料随 Skill 提供。输入 UTF-8，无需账户、外部模板或在线服务。以下均为自拟示例，不能用作正式案例结果。

## 最小示例

从 [练习原文和核对答案](examples/notes.md) A1–A2 得到 [装置模型](examples/bench.json)。在 Skill 目录执行，练习输出写到独立目录。

```sh
mkdir -p demo
cp examples/bench.json examples/route.json examples/notes.md demo/
python3 -B draw.py demo/bench.json
python3 -B draw.py demo/route.json
```

示意输出为 `demo/bench.svg`、`bench.png`、`bench.pdf`、`bench.render.json`，第二张同理。保留模型便于改数据重绘。打开 bench.svg 的 F 组和 loop 组可查出流量计及其回流依据。看成品时从储液罐入口逆着回水找 OUT，再从记录仪逆着信号找 F1。两条线都来自 F1，只有水路闭合。

[路线模型](examples/route.json) 演示原文 B1–B3。先遮住模型读图，能否看出判定 A 和 B 都到齐才能汇总？交换两条并行支路的节点录入顺序后重画，上下位置可以互换，依赖和原始步号应不变。去掉一条依赖时，模型仍可渲染，但与 B3 矛盾。用原材料检出这种错误。

## 图元和来源

每张图一个 JSON，保留真实文件名、版本与可定位的证据。自定义字段留在模型，脚本只读取绘图字段。例如下面是 A1 里的一条边。

```json
{"id":"line","from":"P","to":"F","kind":"flow","label":"IN","src":"notes.md A1","to_port":"IN","evidence":"经循环泵送入流量计 F1 的 IN 口"}
```

| 位置 | 输入及作用 |
|---|---|
| 顶层 | `title` 为短标题，`nodes` 为非空节点数组，`edges` 为边数组。可附 `uncertainties`、版本、改动和证据表。宽度 `width_mm` 默认 180，`dpi` 默认 300，高度随内容调整。按工单覆盖。 |
| 节点 | `id` 为全图唯一短字符串，`label` 为原名或步号加动作，`src` 为来源位置。可选 `note` 写参数、判据或产物。可见文字放在 label、note 或边 label，其他字段只供追溯。 |
| 外形 | `shape` 默认 `box`。可选 `tank` 罐、`pump` 泵、`cell` 样品池、`decision` 判定、`milestone` 里程碑。符号不说明实际内部构造或比例。 |
| 边 | `id,from,to,kind,src`，可选 `label` 标介质、端口或条件。from 和 to 引用实例 ID。方向不明但相连有据时用 `link`，两端只表示相连。不要用边表达未经证实的假设。 |
| 图例 | `flow` 物料、`light` 光路、`energy` 能量、`signal` 信号、`step` 先后、`depends` 依赖、`return` 回流、`waste` 废物流、`link` 无向。图例与连线共用样式。可用顶层 `"legend":{"return":"未通过，返回复核"}` 等更换术语或语言。 |

主线依据前向关系的最长路径分列；回流、无向边不参与排序。同列按节点数组顺序从上到下排列。可用节点 `col` 指定整数列，例如把无向连接的两件设备放在 0、1 列。顶部标题、对象、连线、线标、图例分组，SVG 组 ID 对应模型 ID，预留 `layer-`、`label-` 前缀。线端按相邻节点分开，回线绕外圈。图例以颜色、线宽和箭头共同编码，粗实心箭头与细开口箭头可在灰度下区分。

**适用范围**　自动图适合短标签、少量分支的拓扑示意。框内每行约 8 个汉字，可用 JSON 的 `\n` 分两行。菱形用短问句，条件写在分支上。边文字较长时调大顶层 `gap`（默认 110 个绘图单位），留意整图缩小后的字号。多回路、跨列连线、同一对端点有多种关系或严格空间布局时，单独移动线段和标注或直接画 SVG。脚本不自动避开所有障碍，不把端口字段换算成实际坐标。连线样式在 draw.py 的 STYLE 与 wire，图元在 part。改动后复跑两例检查。

## 空间装配

自拟练习 D1，“透明腔内有一块样片。光从顶部窗口 W 垂直照到样片中心。”先画腔壁和窗口，定位样片，再用同一横坐标对齐 W、光轴和箭尖。腔壁在窗口处断开，不能让入射箭头穿过实壁。样片下面没有给出光路。下面的坐标是示意布局，无尺寸含义。将代码保存为 `chamber.svg` 后用 export.py 导出。

```xml
<svg xmlns="http://www.w3.org/2000/svg" width="120mm" height="68mm" viewBox="0 0 600 340"
     font-family="sans-serif" font-size="19" fill="#162e47">
  <rect width="600" height="340" fill="white"/>
  <g id="housing" data-src="D1">
    <path d="M205 104H70V286H396V104H261" fill="#f2f8fa" stroke="#274760" stroke-width="4"/>
    <text x="92" y="265">透明腔</text>
    <g id="window" data-src="D1">
      <rect x="205" y="98" width="56" height="12" fill="#c8e8e8" stroke="#007b76" stroke-width="2"/>
      <path d="M261 98L290 70H341" stroke="#455e73" fill="none"/>
      <text x="351" y="76">顶部窗口 W</text>
    </g>
    <g id="sample" data-src="D1">
      <rect x="160" y="221" width="146" height="12" fill="#007b76"/>
      <path d="M306 227H424" stroke="#455e73"/>
      <text x="435" y="233">样片</text>
    </g>
  </g>
  <g id="incident" data-src="D1" fill="#ac5700">
    <path d="M233 28V212" stroke="#ac5700" stroke-width="3"/>
    <path d="M226 206H240L233 221Z"/>
    <text x="145" y="50">入射光</text>
  </g>
</svg>
```

本例用嵌套表示所属，细引线只做标注，有方向的光路才用箭头。局部放大可复制对应组到独立视图，分配新 ID 并注明与主图同一实例，避免把放大视图计为第二件装置。

## 局部修改

练习 A3 只改 R 的名称。在上面示例的目录执行以下 Python 片段，再运行 `python3 -B export.py demo/bench-v2.svg 300`。这是保留原格式的单处文字修改示例，若有重名，先按对象 ID 和父组定位到具体文本，避免全文替换。

```python
from pathlib import Path
from xml.etree import ElementTree as ET

src = Path("demo/bench.svg")
raw = src.read_bytes()
group = ET.fromstring(raw).find(".//*[@id='R']")
old, new = ">记录仪<".encode(), ">数据记录仪<".encode()
if group is not None and "记录仪" in group.itertext() and raw.count(old) == 1:
    src.with_name("bench-v2.svg").write_bytes(raw.replace(old, new, 1))
```

示例修改记录可写为“依据 notes.md A3，R 由记录仪改为数据记录仪。对比两版 SVG，核对无其他差异；查看新预览确认文字仍在框内。”按实际检查情况填写。若以模型为主源，也更新模型副本相应字段，保留 A3 和基版关系。修改原生 Office 或其他格式时使用其对象模型，直接导出修改版预览。

## 环境和失败处理

- Python 3.9+ 标准库可生成 SVG。预览可用已安装的 Inkscape 1.x、PyMuPDF 1.23+ 或 CairoSVG 2.7+（需系统 Cairo），按此顺序尝试。可安装依赖的本地环境用 `python3 -m pip install "PyMuPDF>=1.23"` 即可。评测时先用现有工具。运行脚本使用实际安装目录，别把示例和脚本复制进正式成果。
- `*.render.json` 记录 SVG 摘要、本次真实文件、后端、像素和提示。有 PyMuPDF 时还尝试读取 PDF 页面尺寸、字体程序是否可提取、绘图路径数和有效 DPI。字体条目为 true 表示提取到了字体数据，仍需肉眼检查缺字。目标像素约等于毫米数除以 25.4 再乘 DPI。像素量与 PNG 文件头的 DPI 元数据是不同检查项。
- 有漏边提示时检查端点拼写和类型，回原文核对后更新模型。环路未标明时脚本可能退回录入顺序，此时查明回边或指定列。提示只辅助定位，缺少提示也可能画错。XML 解析失败先查转义和命名空间。
- 自带图元用真实路径画箭头。外来 SVG 的 marker、虚线、CSS、裁剪或外链字体在不同后端可能失真，优先用原生渲染器。若只有 rsvg-convert，可用 `rsvg-convert -f pdf -o fig.pdf fig.svg` 和 `rsvg-convert -d 300 -p 300 -o fig.png fig.svg` 导出物理尺寸明确的源图。中文字体缺失时检查实际可用的 CJK 字体，保留源文字，避免把整图栅格化。
- 在新目录或新文件名下重试，检查本轮文件清单，避免把旧预览算作成功。脚本不代填任意案例的 result.json，不判断事实依据。将实际版本、输入位置、命令、文件和检查发现对应起来即可。
