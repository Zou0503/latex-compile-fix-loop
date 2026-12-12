# result.json 输出契约

每个案例返回一份结构化 `result.json`，保留输入标识、主结果、证据/来源定位、运行状态与不确定性。若输入的 `output_contract` 还规定了其他字段，必须全部保留并填写；本文件规定的是最低补充要求，不替代原契约。

## 顶层字段

| 字段 | 类型 | 要求 |
|---|---|---|
| `case_id` | string | 来自输入案例的标识（评测环境中来自 `/input/case.json`） |
| `compile_success` | boolean | 最终完整编译循环无错误、无 `Rerun`、无未定义引用或重复标签警告，且 PDF 实际存在并页数非零时为 `true`；未运行编译一律为 `false` |
| `status` | string | `success` / `partial` / `needs_manual` / `无法判断` 之一 |
| `errors` | array | 诊断闭环中出现的错误；字段见下表，已修复项也保留 |
| `warnings` | array | 警告（含 `rerun` 与 `layout` 类），每条含 `message`、`location`（可空）、`type` |
| `build_environment` | object | 实际构建环境，见下表 |
| `reproducibility` | object | 重复构建命令、内容一致性、PDF SHA-256 与字节一致性；未执行时标 `verified: false` |
| `regressions` | array | 修复引入的新错误：`introduced_by`、`error`、`action`（`rolled_back`/`needs_manual`） |
| `uncertainties` | array | 材料缺口、内部冲突、无法判断项及原因，逐条独立说明 |
| `sources` | array | 实际输入材料：`source_id`、`file`、`locator`（段落/页码/表格/公式）、`kind`；不列未读取的来源 |
| `fact_source_mappings` | array | 关键事实映射：`output_location`、`content`（数值/论断/公式等）、`source_id`、`source_locator`、`change`（原样/转写/格式转换） |
| `change_records` | array | 每个修改位置：`file`、`location`、`before`、`after`、`reason` |
| `artifacts` | array | 交付文件：`path`、`kind`（tex/bib/image/template/pdf/log 等）、`role`；路径相对输出目录 |

## errors 数组元素

| 字段 | 类型 | 要求 |
|---|---|---|
| `type` | string | `fatal` / `error` / `warning` |
| `message` | string | 日志错误信息摘录；静态预审发现的问题须注明检查类型，不伪造成编译器报错 |
| `location` | string | `file:line`；无法定位时记录定位尝试与结果 |
| `root_cause` | string | 如 `source` / `generated_file` / `missing_template` / `missing_font` / `missing_package` / `unknown` |
| `fix_action` | string | 实际修复动作；未修复时写建议动作 |
| `fix_location` | string | 实际修复的 `file:line`；未修复时为空 |
| `confidence` | string | `high` / `medium` / `low`，按 SKILL.md 的定位优先级填写 |
| `resolution` | string | `fixed` / `unresolved` / `needs_manual`；不得为保持数组为空而删除已修复错误 |

`parse_latex_log.py` 的 `summary.compile_candidate` 仅用于日志初筛，不能直接复制为 `compile_success`。Tectonic 日志中的输出可以是 `.xdv`；此时用 `output.format` 和 `output.pages` 记录中间产物，并另行确认最终 PDF 文件。

## build_environment 对象

| 字段 | 要求 |
|---|---|
| `tex_engine` | `pdflatex` / `xelatex` / `lualatex` |
| `tex_version` | 实际探测到的发行版与版本，如日志 banner 中的发行版信息 |
| `compile_command` | 实际运行的完整命令及参数 |
| `compile_rounds` | 每轮实际命令，如 `pdflatex → bibtex → pdflatex → pdflatex` 的逐项数组 |
| `texlive_snapshot` | 可选；仅在配置或环境实际提供时记录 |
| `source_date_epoch` | 可选；仅在实际设置时记录 |
| `template_packages_fonts` | 可选；模板、关键宏包与字体版本，能探测多少记录多少 |
| `build_tool` | 可选；实际构建工具与版本，如 Tectonic 0.17.0 |
| `bundle` | 可选；实际使用的 Tectonic bundle 或等价资源快照 |
| `deterministic_mode` | 可选；实际使用的确定性构建选项 |

材料未提供且环境无法探测到的项填 `[环境未知: 需作者确认]`，不得编造。无编译器时不虚构引擎或版本。

## 状态与异常一致性

- `success`：编译及任务要求均完成，未知项不妨碍交付。
- `partial`：部分产物可用，但仍有明确未完成项。
- `needs_manual`：存在需作者决定或第三方模板/宏包根因，无法安全自动修复。
- `无法判断`：缺少编译器等关键条件，无法判断编译是否通过；可同时交付静态审计与部分源码，但必须注明实际编译未执行。

## 最小调用示例（以下全部为虚构内容，仅说明接口与流程，不是任何正式案例结果）

输入：虚构材料 `fictional-notes.md` 与虚构工程 `demo/`（`main.tex` + `refs.bib`）。虚构日志给出 `main.tex:17: Undefined control sequence.`，随后出现 `Label(s) may have changed. Rerun`。

调用方式：

```bash
python scripts/audit_latex_project.py demo/main.tex --out audit.json
cd demo
pdflatex -interaction=nonstopmode -file-line-error main.tex
bibtex main
pdflatex -interaction=nonstopmode -file-line-error main.tex
pdflatex -interaction=nonstopmode -file-line-error main.tex
cd ..
python scripts/parse_latex_log.py demo/main.log --out parse.json
```

示意输出（虚构示例）：

```json
{
  "case_id": "fictional-demo-001",
  "compile_success": true,
  "status": "success",
  "errors": [
    {
      "type": "error",
      "message": "Undefined control sequence.",
      "location": "main.tex:17",
      "root_cause": "source",
      "fix_action": "补入提供该命令的宏包并替换未定义命令",
      "fix_location": "main.tex:5",
      "confidence": "high",
      "resolution": "fixed"
    }
  ],
  "warnings": [],
  "build_environment": {
    "tex_engine": "pdflatex",
    "tex_version": "TeX Live 2025",
    "compile_command": "pdflatex -interaction=nonstopmode -file-line-error main.tex",
    "compile_rounds": ["pdflatex main", "bibtex main", "pdflatex main", "pdflatex main"]
  },
  "reproducibility": {"verified": false, "note": "虚构示例未执行重复构建"},
  "regressions": [],
  "uncertainties": [],
  "sources": [
    {"source_id": "S1", "file": "fictional-notes.md", "locator": "paragraph 2", "kind": "fact-sheet"}
  ],
  "fact_source_mappings": [
    {"output_location": "main.tex:12", "content": "虚构结果值 42", "source_id": "S1", "source_locator": "paragraph 2", "change": "原样转写"}
  ],
  "change_records": [
    {"file": "main.tex", "location": "main.tex:5", "before": "(无)", "after": "补入所需宏包", "reason": "修复未定义命令"}
  ],
  "artifacts": [
    {"path": "main.tex", "kind": "tex", "role": "可编辑主文件"},
    {"path": "refs.bib", "kind": "bib", "role": "参考文献数据库"},
    {"path": "main.pdf", "kind": "pdf", "role": "编译验证产物"}
  ]
}
```
