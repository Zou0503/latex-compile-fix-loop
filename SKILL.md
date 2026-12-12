---
name: latex-compile-fix-loop
description: LaTeX 写作材料转源、编译错误定位与修复闭环。当需要把 Word/PDF 等科研材料整理为可维护的 .tex 工程，编译 .tex 稿件，将报错定位到文件+行号+根因，处理公式、表格、图片、交叉引用与 BibTeX，反复编译验证，或记录可复现构建环境时使用。不适用于不要求 LaTeX 产物的纯文本写作、润色、翻译或 Word 排版。
---

# LaTeX 编译错误定位与修复闭环

## 职责与边界

本 Skill 解决一个明确问题：从实际科研材料或既有 LaTeX 工程出发，做到**来源可回溯、编译得通、定位得准、修得正确、复现得了**。

- 交付物是结构清楚、可继续编辑和维护的 **.tex 源码及全部配套输入文件**，不是 PDF、截图或无法编译的片段；PDF 仅作为编译验证的副产品。
- 每条报错必须定位到 **文件 + 行号 + 根因**，不能停在第一条错误信息上，也不能只给修复建议而不重新编译验证。
- 数字、术语、公式、表格、图片与引用均须能回溯到输入材料。材料内部冲突、信息不足和需要作者确认之处分别标注，不自行统一或补造。
- 本 Skill 只含流程、规则与字段定义。处理实际案例时读取实际输入文件（如评测环境中为 `/input/case.json` 与 `task.md`），不得依据文件名或领域标签臆测源码内容，不得使用预制答案。

## 输入与工作目录

1. 读取任务说明、事实底稿和输出契约，确认主 `.tex`、模板类文件、`.bib`、图片、字体及其他依赖是否齐备。若输入含 `output_contract`，最终 JSON 必须保留其**全部原始字段与 `case_id`**，再补充本 Skill 规定的证据字段，不得丢弃或改名。
2. 评测环境约定：原始输入在 `/input/`，在 `/app/work` 下工作，最终源码、配套资源与 `result.json` 写入 `/app/output/`；其他环境在工程副本中工作，输出至独立的 `output/` 目录。不得修改原始输入。
3. 输入为 `.docx`、`.pdf` 等科研材料而非现成 LaTeX 工程时，先建立可维护的源码结构，再进入编译闭环。可用 Pandoc 等已有工具辅助转换，但必须逐项检查转换结果；缺少工具不构成编造转换成功的理由。不得为使用外部服务而上传用户材料。
4. 尽早写出诚实的部分 `result.json`（至少含 `case_id`、`compile_success: false`、`status`、已确认的环境与不确定性），每轮修复后更新；最终版本再补齐全部字段。

## 科研材料转源规则

1. **正文与域代码分离**：Word 的 `instrText`、EndNote 域、`REF`、`SEQ`、`STYLEREF` 等域代码不是正文。保留渲染后的可见文本，将交叉引用转换为 `\label`/`\ref`/`\eqref`，将文献引用转换为 `\cite` 与真实 `.bib` 条目；清除域代码前须核对可见编号没有丢失。
2. **公式保真**：依据 OMML 分子、分母、上下标等结构转换，不能依赖去除 XML 标签后的扁平字符串猜测分式。保留原公式编号与正文引用关系；变量、单位、上下标和正斜体按原意处理。
3. **表格保真**：逐行核对单元格数值、合并单元格和续表关系。`tabular` 声明列数必须与数据行结构一致；宽表通过列宽、换行或跨页环境处理，不靠整体缩放掩盖。
4. **图片与格式**：抽取原始媒体并记录来源关系。TIFF 等格式须先确认引擎支持；不支持时无损转换为 PNG/PDF，保留原图并记录转换。不得用空白占位图冒充原图。
5. **特殊字符与单位**：检查未转义的 `%`、`&`、`_`、`#`，以及 `10^6`、`cm^{-1}`、`mW/cm^2` 等上下标。文本中的百分号必须写为 `\%`，不能把注释截断造成的缺字当作编译成功。
6. **参考文献**：可见参考文献列表与 EndNote 嵌入记录可互为核对；只录入材料中实际出现的元数据。正文引用键、`.bib` 键与参考文献条目一一对应，不根据题名补造 DOI、卷期或页码。
7. **冲突与受众**：中英文摘要、正文、图表或结论之间若有事实差异，保留各出处并列入 `uncertainties`，要求作者确认；不得选择较顺畅的一版直接覆盖另一版。模板未提供时，通用文档类只能用于编译测试，不能声称满足特定期刊或学校版式。

## 总体流程

1. **建立来源映射与部分结果**：记录输入标识、材料位置、模板要求、初始缺口，写出部分 `result.json`。
2. **静态预审**：运行 `scripts/audit_latex_project.py`，检查结构、域代码、特殊字符、引用键、标签、图片和基础表格列数；逐项核对脚本结果。
3. **环境探测**：确认编译器存在并确定引擎与命令。
4. **首轮编译**：按轮次规则运行完整编译循环，捕获完整 `.log`；编译器不可用则保留静态审计结果并按异常规则结束。
5. **日志解析**：运行 `scripts/parse_latex_log.py`，提取错误、警告、Rerun 状态、引擎版本和 PDF 输出信息。
6. **定位与修复**：按优先级区分表面位置和实际根因，从首个根因开始修复并保留差异记录。
7. **修复后验证**：每次修复后重新运行完整编译循环，直至通过或判定需人工处理。
8. **最终核验与交付**：检查最终日志、PDF、引用、表格及来源映射，交付全部可编辑文件和结构化结果。

## 环境探测与编译轮次规则

### 引擎与命令选择

- 依次检查 `latexmkrc`/`.latexmkrc`、源码首行 magic comment、模板说明；无法判断时：含 `fontspec`、`ctex` 或中文内容用 `xelatex`，含 `unicode-math` 用 `lualatex`，否则默认 `pdflatex`。
- **首次普查**使用 `-interaction=nonstopmode -file-line-error`，尽量收集一轮中的全部独立错误；不要在日志尚未完整时只凭终端首条报错下结论。
- **逐根因修复阶段**可加 `-halt-on-error` 抑制级联，每修一处重新编译。解析器必须同时支持 `!` 形式和 `file.tex:NN:` 形式，不能因命令行模式变化漏报。
- 若 `latexmk` 可用，可用 `latexmk -pdf`（或 `-xelatex`/`-lualatex`）自动完成轮次；`build_environment.compile_command` 与 `compile_rounds` 必须记录实际展开的命令，而非只写工具名称。
- 若使用 Tectonic，可运行 `tectonic MAIN.tex --keep-intermediates --keep-logs --print`，由其自动执行 TeX/BibTeX 轮次；记录实际 CLI、观察到的轮次和 `build_tool: Tectonic <版本>`。缓存目录权限不足时，将 `TECTONIC_CACHE_DIR` 指向工作区内的可写目录，不因此申请宽泛的系统目录权限。

### 编译轮次规则（必须遵守）

- 含 `\cite` / `\ref` 的文档**至少编译 2 遍**：第一遍把标签与引用信息写入 `.aux`，第二遍由 `\begin{document}` 读入并解析。`\bibitem` 将 `\bibcite{key}{label}` 写入 `jobname.aux`；新增或修改引用后出现 `Label(s) may have changed. Rerun to get cross-references right`，应再编译而非改生成文件。
- 含 BibTeX 的文档需要完整循环：`latex → bibtex → latex → latex`。使用 biber 时对应为 `latex → biber → latex → latex`。
- **每次修复后必须重新编译，直到日志中无错误、无 `Rerun` 类警告，且无未定义引用或重复标签**。轮次不足导致的 `Rerun` 警告不视为编译通过。

### 复现验证

- 重复构建时分别记录**文本/视觉内容是否一致**与 **PDF 字节哈希是否一致**。默认构建的时间戳、字体子集标签或 trailer ID 可能使哈希不同，不能仅凭哈希不同判定内容回归。
- 任务要求字节级复现时，使用工具实际支持的确定性机制（如 Tectonic `-Z deterministic-mode` 或显式 `SOURCE_DATE_EPOCH`），在相同源码和资源下至少构建两次并比较 SHA-256；将命令、模式、哈希和结果写入 `reproducibility`。未执行重复构建时标记未验证。

## 静态预审规则

运行：

```bash
python scripts/audit_latex_project.py MAIN.tex --out audit.json
```

脚本检查：递归 `\input`/`\include`、标签与引用对应、引用键与 `.bib`/`\bibitem` 对应、重复标签、Word 域代码、数值后的未转义 `%`、文本模式 `_`、非对齐环境 `&`、图片依赖及简单 `tabular` 的列数。脚本只提供确定性初筛：

- 所有 `file:line` 均须回到源码核对；复杂表格、宏定义和嵌套数学可能超出静态规则，不能据“零问题”宣称编译成功。
- 静态审计通过而编译器不存在时，`compile_success` 仍为 `false`，`status` 按「无编译器」规则填写。
- 对未解析的交叉引用和引用键，先完成规定轮次再判断；静态缺失键与轮次不足应在记录中区分。

## 日志解析规则

运行：

```bash
python scripts/parse_latex_log.py MAIN.log --out parse.json
```

1. 捕获**完整** `.log`，同时保留实际终端命令和退出状态；不要只看终端摘要。
2. 提取所有 `!` 错误与 `file.tex:NN:` 错误、`l.XXX` 行号及源码摘录、所有 LaTeX/Package/Class 警告、`Overfull`/`Underfull` 版式警告和 `Rerun` 标志。
3. 错误三级分类：`fatal`（阻止 PDF）、`error`（普通编译错误）、`warning`（不影响输出的提示）。`Emergency stop` 通常是前面根因的级联，不作为唯一修复对象。
4. 利用脚本输出的 `engine_banner.distribution`、`output.file`、`output.format` 与 `output.pages` 填写环境及产物证据。Tectonic 的最终 TeX 日志可能只记录 `.xdv`，此时仍须在文件系统确认 `.pdf` 实际存在且页数非零。`summary.compile_candidate` 只是日志初筛，不能直接作为 `compile_success`。
5. 使用 BibTeX 时同时解析 `.blg`：`python scripts/parse_latex_log.py MAIN.blg --out parse-blg.json`，将空字段、文献样式等警告并入 `warnings`。缺字段不能靠猜测补齐。
6. 文件栈无法确定当前文件时，解析器可用日志 basename 推断主文件并标 `file_inferred: true`；此类位置必须回到源码确认，置信度不得标为直接文件证据的 `high`。

## 错误定位与根因判定规则（必须遵守）

编译报错时，**先判断错误的表面位置是否在用户编辑的 `.tex` 文件中**。若错误位于 `.aux`、`.bbl`、`.toc` 等生成文件，根因可能在上一次编译的源码 `\cite`/`\ref` 或 BibTeX 条目里，**不能只改生成文件**。

行号定位优先级（从高到低）：

1. `.log` 的 `l.XXX` 或 `file.tex:NN:` 指向用户 `.tex` → 定位该文件该行，`confidence: high`。
2. 错误位于 `.aux`/`.bbl`/`.toc` → `root_cause: generated_file`，用报错摘录回溯源码或 `.bib`，`confidence: medium`；只修真实输入文件。
3. 行号指向模板或宏包 → 先核对调用方式与宏包顺序；不能确认宏包内部根因时标 `needs_manual`，不得擅改系统宏包。
4. 无行号 → 将 `\end{document}` 移到中部，按是否报错二分；必要时进入 `\input`/`\include` 子文件，直至定位到具体段落或行，按收敛程度标 `low`/`medium`。

级联错误从日志中第一条根因开始修；普查时已列出的后续独立错误仍须保留记录，每轮重编后更新其状态，不能因首条修复就直接删除其余条目。

## 修复策略规则

对每条错误给出 `fix_action` 与 `fix_location`。完整清单见 `references/error-catalog.md`，高频规则包括：

- `Undefined control sequence`：核对拼写、宏包及加载顺序。
- `Missing $ inserted`：检查文本模式中的数学符号和数学定界符配对。
- `File not found`：核对文件名、相对路径、模板、宏包与图片格式；不伪造资源。
- `Rerun`：增加轮次，不是源码错误。
- 引用 `[?]`：先查轮次，再查 `.blg`、`.bib` 与引用键。
- 表格声明列数与数据列数不符：以原表格为准修正声明或单元格，不增删科研数据。

只修改源码、`.bib` 和真实资源；不直接编辑生成文件，不删除模板必填结构，不改变原文科学内容、数值与结论。

## 修复后验证规则（必须遵守）

1. 每次修复后重新运行**完整编译循环**（含 BibTeX 时为全部 4 步）。
2. 通过标准：最终日志无编译错误、无 `Rerun` 警告、无未定义 citation/reference 或重复标签警告，PDF 实际生成且页数非零；任务要求的模板、引用、公式、表格和来源映射另行核验。
3. 用 `pdftotext` 检查 PDF 中是否仍有 `[?]` 等未解析标记，并渲染代表页检查公式、表格、图片和参考文献。不得仅凭进程退出码判定版式正确。
4. 若修复引入新错误，记入 `regressions`（新错误、引发它的修复、处置），**回退该修复**或将条目标为 `needs_manual`，不得带着回归叠加改动。
5. 已修复错误保留在 `errors` 中并标 `resolution: fixed`；最终未解决项标 `unresolved` 或 `needs_manual`。由此保留完整诊断链，而非只报告最终剩余错误。

## 输出结构

结果写入 `result.json`（评测环境写入 `/app/output/result.json`）。字段定义见 `references/output-contract.md`，必须包含：

- `case_id`、输入契约要求的全部原始字段；
- `compile_success`（布尔）、`status`（`success`/`partial`/`needs_manual`/`无法判断`）；
- `errors`：`type`、`message`、`location`、`root_cause`、`fix_action`、`fix_location`、`confidence`、`resolution`；
- `warnings`、`regressions`、`uncertainties`；
- `build_environment`：`tex_engine`、`tex_version`、`compile_command`、`compile_rounds`；可补充 `build_tool`、bundle、模板/宏包/字体版本与 `source_date_epoch`。无法从材料或实际环境确认的项填 `[环境未知: 需作者确认]`；
- `reproducibility`：重复构建命令、内容一致性、PDF SHA-256 与字节一致性；未执行时明确标记；
- `sources` 与 `fact_source_mappings`：来源文件、段落/页码/表格/公式定位、输出位置和修改关系；
- `change_records`：每个修改文件的 `file`、`location`、`before`、`after`、`reason`；
- `artifacts`：最终 `.tex`、`.bib`、图片、模板及 PDF 的相对路径和作用。

材料缺口、无法判断和运行失败分别说明。部分交付须写明已完成与未验证的边界。

## 异常处理

- **无 LaTeX 编译器**：仍完成可行的静态审计并交付源码，`compile_success: false`、`status: "无法判断"`，`uncertainties` 写明「环境无 LaTeX 编译器，未执行实际编译」；不伪造日志、PDF 或版本信息。
- **模板类文件缺失**：标记 `missing_template`，不猜测、不补写模板内容；若仅为通用语法测试另建最小工程，必须明确其不证明模板合规。
- **字体缺失**：标记 `missing_font`，给出建议安装命令，不伪造字体文件，不静默替换指定字体。
- **转换工具缺失**：说明未自动转换的部分，可依据实际 XML/页面内容人工建立源码并记录定位，但不声称使用了不存在的工具。
- **缓存或配置目录不可写**：优先将工具缓存/配置重定向到工作区；记录实际目录，不把权限修复伪称为源码修复。

## 资源

- `scripts/audit_latex_project.py`：零依赖静态预审，输出结构、引用、资源与转换缺陷的 `file:line` 证据。
- `scripts/parse_latex_log.py`：零依赖 `.log`/`.blg` 解析，兼容两类错误格式、换行警告、Rerun、XDV/PDF 输出与主文件推断标记。
- `references/error-catalog.md`：常见编译及转源错误的特征、根因与修复动作。
- `references/output-contract.md`：`result.json` 字段契约、状态枚举与虚构最小示例。
