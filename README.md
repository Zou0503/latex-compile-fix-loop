# 使用与方法说明

## 1. 用途与适用条件

`latex-compile-fix-loop` 用于从既有 LaTeX 工程或 Word/PDF 科研材料出发，完成来源可回溯的转源、静态预审、编译错误定位、源码修复和复现验证。最终交付以可继续编辑的 `.tex`、`.bib`、模板和图片资源为主，PDF 是运行时的验证产物。

适用输入包括：

- 含 `.tex`、`.bib`、`.cls`、`.sty` 和图片的 LaTeX 工程；
- 需要转为可维护 LaTeX 的 `.docx`、`.pdf` 及配套科研材料；
- 需要定位文件、行号和根因的真实 TeX 编译日志。

本 Skill 不适用于不要求 LaTeX 产物的纯文本润色、翻译或 Word 排版。缺少模板、字体、科研数据或文献元数据时，不猜测或补造。

## 2. 文件与依赖

```text
SKILL.md                              主流程与强制规则
SUBMISSION.md                         作品、使用方式和效果说明
docs/usage-and-methods.md             本说明
docs/minimal-call.md                  完全虚构的最小调用案例
scripts/audit_latex_project.py        零依赖静态预审
scripts/parse_latex_log.py            零依赖 .log/.blg 解析
references/error-catalog.md           错误特征、根因与修复动作
references/output-contract.md         result.json 字段契约及虚构示例
```

运行条件：

- 两个脚本只需要 Python 3 标准库，不依赖联网服务、第三方 Python 包或作者个人文件。
- 实际编译需要环境中已有 `pdflatex`、`xelatex`、`lualatex`、`latexmk` 或 Tectonic 之一；脚本本身不会安装 TeX 发行版。
- Word 转源可使用已有 Pandoc 等工具，也可以依据实际 DOCX XML 人工转写；PDF 转源必须读取实际页面或提取文本。
- `pdftotext` 和 PDF 渲染工具用于检查未解析标记及代表页版式；不可用时应明确标记未检查，不得声称已完成视觉核验。
- 路径均相对于加载后的 Skill 目录解析。下文以 `<SKILL_DIR>` 表示该目录，不绑定任何个人机器路径。

## 3. 输入、工作目录与输出

评测运行时：

1. 读取 `/input/case.json`、`task.md` 及平台提供的实际科研材料。
2. 在 `/app/work` 中建立工程副本并保留完整日志，不修改原始输入。
3. 将最终可编辑源码、配套资源和 `result.json` 写入 `/app/output/`。
4. 保留输入 `output_contract` 的全部原始字段和 `case_id`，不得用本说明中的示例字段替代原契约。

其他环境采用相同流程，但使用用户指定的工程副本和独立输出目录。尽早保存诚实的部分 `result.json`，随后随修复轮次更新。

主要输出：

- `main.tex` 及递归引用的子文件；
- `.bib`、模板、字体说明和真实图片资源；
- `result.json`，记录错误、警告、修改、来源映射、构建环境、不确定性和产物路径；
- 运行时生成的 PDF、日志及必要的检查记录。PDF 不放入只收文本文件的 Skill 提交包。

## 4. 完整调用步骤

### 4.1 读取材料并建立来源映射

记录输入文件、段落或页码、表格、公式、图片和参考文献位置。Word 的 `instrText`、EndNote、`REF`、`SEQ` 等域代码不是正文；公式应依据 OMML 结构而不是扁平字符串重建。材料内部冲突写入 `uncertainties`，交作者确认。

### 4.2 静态预审

```bash
python <SKILL_DIR>/scripts/audit_latex_project.py /app/work/main.tex --out /app/work/audit.json
```

脚本检查递归输入、标签和引用、BibTeX 键、重复标签、Word 域代码、常见未转义字符、文本模式下标、图片依赖及简单 `tabular` 列数。每条结果回到源码确认；零问题不等于编译通过。

### 4.3 选择引擎并执行完整编译

优先读取 `latexmkrc`、magic comment 和模板说明。含中文、`ctex` 或 `fontspec` 时通常选择 XeLaTeX；含 `unicode-math` 时通常选择 LuaLaTeX；无法判断的普通英文文档可使用 pdfLaTeX。

含 BibTeX 的 XeLaTeX 示例：

```bash
cd /app/work
xelatex -interaction=nonstopmode -file-line-error main.tex
bibtex main
xelatex -interaction=nonstopmode -file-line-error main.tex
xelatex -interaction=nonstopmode -file-line-error main.tex
```

若日志仍要求 `Rerun`，继续编译直至收敛。逐根因修复时可以增加 `-halt-on-error`，但每次修复后仍须完成适用于该工程的完整轮次。

Tectonic 示例：

```bash
tectonic /app/work/main.tex --outdir /app/work/build --keep-intermediates --keep-logs --print --color never
```

缓存或配置目录不可写时，将 `TECTONIC_CACHE_DIR`、`XDG_CACHE_HOME` 和 `XDG_CONFIG_HOME` 指向工作区内的可写目录。记录实际命令、工具版本和观察到的 TeX/BibTeX 轮次。

### 4.4 解析日志并定位根因

```bash
python <SKILL_DIR>/scripts/parse_latex_log.py /app/work/main.log --out /app/work/parse-log.json
python <SKILL_DIR>/scripts/parse_latex_log.py /app/work/main.blg --out /app/work/parse-blg.json
```

定位顺序：

1. 用户 `.tex` 中的 `file:line` 或 `l.XXX`；
2. `.aux`、`.bbl`、`.toc` 等生成文件中的表面错误，回溯源码或 `.bib`；
3. 模板和宏包调用、加载顺序；
4. 无行号时移动 `\end{document}` 进行二分定位。

从首个根因开始修复，同时保留后续独立错误。不得只编辑生成文件，不得把 `Emergency stop` 当作唯一根因。文件只能由日志 basename 推断时，解析结果带 `file_inferred: true`，必须回源确认。

### 4.5 修复后复编与产物检查

通过条件同时包括：

- 最终日志无编译错误；
- 无 `Rerun`、未定义 citation/reference 或重复标签；
- PDF 实际存在且页数非零；
- PDF 文本无 `[?]` 等未解析标记；
- 代表页的公式、表格、图片和参考文献显示正确；
- 模板必填项、来源映射和任务指定改动均已核对。

若修复引入新错误，将其写入 `regressions` 并回退或标记 `needs_manual`，不得带着回归继续叠加修改。

### 4.6 可复现构建

至少区分两种结果：

- 文本或视觉内容一致；
- PDF 字节及 SHA-256 一致。

默认构建的时间戳、字体子集标签或 trailer ID 可能使哈希不同，不能仅凭哈希变化判定内容回归。任务要求字节级复现时，可使用工具实际支持的确定性选项，例如：

```bash
tectonic /app/work/main.tex --outdir /app/work/repro-a --keep-intermediates --keep-logs -Z deterministic-mode
tectonic /app/work/main.tex --outdir /app/work/repro-b --keep-intermediates --keep-logs -Z deterministic-mode
```

比较两次 PDF 的 SHA-256，并把命令、模式、哈希和结果写入 `reproducibility`。未执行重复构建时写 `verified: false`。

## 5. 关键方法

- **来源保真**：数字、术语、公式、表格、图片和引用均保留来源定位及修改关系，不新增材料外事实。
- **静态与动态互补**：静态审计发现静默内容损伤，真实日志发现引擎、宏包和运行期错误，两者不能互相替代。
- **根因闭环**：错误定位到文件、行号和根因；每处修复记录前后差异并重新编译。
- **生成文件回溯**：`.aux`、`.bbl`、`.toc` 只作为诊断线索，实际修改作用于真实输入文件。
- **收敛判定**：进程退出码只是证据之一，还需检查日志、引用和实际 PDF。
- **诚实部分交付**：缺少关键条件时保留已经完成的源码和审计证据，同时明确未验证边界。

## 6. 异常处理

| 异常 | 处置 |
|---|---|
| 无 LaTeX 编译器 | `compile_success: false`、`status: "无法判断"`；交付可行的静态审计和源码，不伪造 PDF 或版本 |
| 模板类文件缺失 | 标记 `missing_template`，不补写猜测模板；通用文档类只用于明确标注的语法测试 |
| 字体缺失 | 标记 `missing_font`，给出安装建议，不伪造字体或静默替换指定字体 |
| 宏包缺失 | 核对拼写与 TeX Live 集合并给出安装建议，不伪造 `.sty` |
| 缓存或配置权限不足 | 重定向到工作区可写目录，记录实际环境修复，不将其伪称为源码修复 |
| 转换工具缺失 | 说明未自动转换的部分；只有实际读取材料后才能人工转写 |
| 文献字段缺失 | 回查原材料；无证据时保留 `.blg` 警告并列入人工确认 |
| 修复后出现新错误 | 记录回归，回退或转人工处理 |

## 7. 自查方法

1. 检查 `SKILL.md` frontmatter 只含 `name` 和 `description`，资源相对路径均存在。
2. 对两个脚本运行 `--help`，确认输入、输出和缺失文件的非零退出行为。
3. 用 `docs/minimal-call.md` 的虚构输入执行一次静态审计、首轮编译、日志解析、修复和完整复编。
4. 检查 `result.json` 保留原契约字段，错误具有位置、根因、修复和状态，来源映射可回查。
5. 检查最终日志、PDF 页数、未解析标记和代表页，而不只检查进程退出码。
6. 提交 Skill 前确认只含 UTF-8 文本文件，无符号链接、凭证、API Key、正式案例答案或测试产物；每文件不超过 500KB，总量不超过 2MB。

## 8. 限制

- 文件栈追踪是启发式方法，复杂宏和特殊日志格式仍需人工回源。
- 表格列数检查覆盖简单 `tabular`；合并单元格、长表和自定义宏需人工复核。
- Word/PDF 自动转换依赖运行环境已有工具，转换结果必须对照原材料。
- 通用文档类编译成功不证明符合特定学校或期刊模板。
- 本地验证结果不等于平台固定案例得分。

编译错误应按完整日志处理并重新编译验证。 [Overleaf Fixing LaTeX errors](https://docs.overleaf.com/troubleshooting-and-support/fixing-latex-errors) `\bibitem` 与 `.aux` 中 `\bibcite` 的关系用于确定交叉引用和参考文献轮次。 [latexref \bibitem](https://latexref.xyz/_005cbibitem.html)
