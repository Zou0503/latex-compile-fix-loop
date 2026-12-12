# 常见 LaTeX 编译错误目录

本目录给出常见错误的日志特征、典型根因与修复动作。所有条目均为通用模式，不对应任何真实案例。修复动作只能作用于源码与 `.bib` 等真实输入文件，不得直接编辑 `.aux`/`.bbl`/`.toc` 等生成文件。

## 语法与命令类

| 日志特征 | 典型根因 | fix_action |
|---|---|---|
| `! Undefined control sequence.` | 命令拼写错误；命令所属宏包未加载；宏包加载顺序错误（如在某宏包之前使用了它定义的命令） | 核对拼写；在导言区补 `\usepackage{...}`；调整加载顺序 |
| `! Missing $ inserted.` | 文本模式误用 `_`、`^` 等数学符号；数学环境定界符不配对 | 将符号转义（`\_`）或移入数学模式；补齐 `$`/`$$`/环境定界 |
| `! Extra }, or forgotten $.` | 括号不配对；数学模式提前结束 | 配平 `{}`；检查数学环境边界 |
| `! Paragraph ended before ... was complete.` | 参数或环境内出现空行（`\par`） | 删除空行或改用允许多段的命令/环境 |
| `! LaTeX Error: \begin{...} on input line N ended by \end{...}.` | 环境名不匹配、环境未闭合 | 配平 `\begin`/`\end` |
| `! Missing \begin{document}.` | 导言区出现正文内容；`\documentclass` 缺失 | 恢复 `\documentclass` 与 `\begin{document}` 结构 |
| `! Double subscript` / `! Double superscript.` | `x_i_j` 一类连用上下标 | 用花括号分组：`x_{i_j}` |

## 文件与资源类

| 日志特征 | 典型根因 | fix_action |
|---|---|---|
| `! LaTeX Error: File 'xxx.sty' not found.` | 宏包未安装；名称拼写错误 | 给出对应 TeX Live 集合的安装建议；核对名称。**不伪造宏包文件** |
| `! LaTeX Error: File 'xxx.cls' not found.` | 模板类文件缺失 | 标记 `missing_template`，**不猜测、不补写模板内容** |
| `! Package pdftex Error: File 'fig.pdf' not found` | 图片文件名/路径错误；扩展名大小写不符 | 核对 `\includegraphics` 相对路径与实际文件名 |
| `Font ... not found` / `! Package fontspec Error: The font "..." cannot be found.` | 字体未安装（xelatex/lualatex） | 标记 `missing_font`，给出安装建议，**不伪造字体文件**；不得擅自替换论文指定字体而不标注 |

## 引用与参考文献类

| 日志特征 | 典型根因 | fix_action |
|---|---|---|
| `LaTeX Warning: Citation 'key' on page N undefined` | 编译轮次不足；`.bib` 中无此 key；BibTeX 未运行 | 先按轮次规则补跑 `latex→bibtex→latex→latex`；再查 `.blg` 与 `.bib` 条目 key |
| `LaTeX Warning: Reference 'fig:x' on page N undefined` | 轮次不足；`\label` 缺失或拼写不符 | 补跑轮次；核对 `\label`/`\ref` 拼写 |
| `LaTeX Warning: Label(s) may have changed. Rerun to get cross-references right.` | `.aux` 中标签在本轮更新 | **不是错误**：再编译一遍直至警告消失。机制：`\bibitem`/`\label` 写入 `.aux`，`\begin{document}` 读入，需写出与读入各一遍 |
| `LaTeX Warning: There were multiply-defined labels.` | 同一 `\label` 或 cite_key 使用两次 | 重命名重复标签/条目 |
| `.bbl` 文件中的 `!` 错误 | BibTeX 条目语法错误（缺逗号、特殊字符未转义、条目类型字段缺失） | `root_cause: generated_file`；用报错摘录文本在 `.bib` 中检索并修复条目，重新运行 bibtex |
| `.aux` / `.toc` 中的 `!` 错误 | 上一遍编译时源码中的脆弱命令写入辅助文件（如 `\section` 标题中含未保护命令） | `root_cause: generated_file`；在源码对应位置加 `\protect` 或改用可选参数形式，删除受损辅助文件后完整重编 |
| `.blg` 中 `Warning--empty journal in key` 等字段警告 | `.bib` 条目缺少样式所需字段；原材料本身可能未提供 | 回查原材料；有证据时补字段，无证据时保留警告并列人工确认，不编造元数据 |

## 版式类（通常为 warning，不影响 compile_success）

| 日志特征 | 说明 |
|---|---|
| `Overfull \hbox` / `Underfull \hbox` | 版式警告，多数不影响输出；仅当任务要求版式合规时处理（调列宽、断词、浮动体位置），不靠整体缩放掩盖 |
| `LaTeX Warning: Float too large for page` | 浮动体超出版心；调整尺寸或拆分 |
| `Package ... Warning: ... deprecated` | 宏包弃用提示；记录到 `warnings`，不强制更换 |

## 转源与静默内容损伤（可能不产生编译错误）

| 源码特征 | 典型根因 | fix_action |
|---|---|---|
| `ADDIN EN.CITE`、`REF _Ref...`、`STYLEREF`、`SEQ`、`MERGEFORMAT` | Word/EndNote 域代码被当作正文导出 | 回到原文可见结果与域结构，分别转换为正文、`\ref`/`\eqref` 或 `\cite`；清除域代码后核对编号 |
| 数字或 `wt` 后使用未转义 `%` | 朴素文本转换未处理 TeX 注释符 | 改为 `\%`；检查该行注释符后的内容是否曾被截断 |
| 正文中出现 `W_S`、`C_C` 一类下标 | 数学符号未进入数学模式 | 按原意改为 `$W_S$` 等；文本标识中的下划线则用 `\_` |
| 正文中出现未转义 `&` | 表格对齐符误入正文 | 正文改为 `\&`；真实表格中检查列结构 |
| 由扁平文本猜测分式，如无法区分 `a/b` 的分子分母 | 转换时丢失 OMML 的分子、分母结构 | 读取原 OMML/页面公式结构后重建，不以字符串顺序猜测 |
| `tabular` 声明列数与数据行 `&` 分隔所得列数不同 | 转换或手工编辑时列结构不一致 | 对照原表逐行核对并修正声明或单元格；含 `\multicolumn` 时按展开后的列数判断 |
| `\includegraphics` 引用 TIFF 等格式 | 引擎或驱动不支持该格式 | 先确认引擎支持；必要时无损转为 PNG/PDF，保留原图并记录映射 |

## 致命错误

| 日志特征 | 处理 |
|---|---|
| `! Emergency stop.` | 分类为 `fatal`；其根因通常是它**之前**的第一条 `!` 错误，向上回溯定位 |
| `! ==> Fatal error occurred, no output PDF file produced!` | 分类为 `fatal`；`compile_success` 必为 `false`，先修导致它的首个错误 |
| 编译超时 | 记录为异常；检查死循环宏、超大图片；如实写入 `uncertainties` |
