# 最小调用案例（完全虚构）

本案例只说明输入、调用方式和示意输出。所有文件、报错、版本和结果均为虚构接口示例，不是正式测试案例、预制答案或真实编译记录。实际运行时必须读取平台提供的原始材料并重新生成结果。

## 1. 示例目标

修复虚构工程中的未定义命令，完成 BibTeX 和交叉引用轮次，交付可编辑源码、PDF 及结构化 `result.json`。

## 2. 一组最小输入

### `case.json`

```json
{
  "case_id": "fictional-latex-demo-001",
  "output_contract": {
    "case_id": "string",
    "compile_success": "boolean",
    "errors": "array",
    "sources": "array",
    "uncertainties": "array"
  }
}
```

### `task.md`

```markdown
修复 main.tex 的编译错误，保留数值 42 和文献引用。
交付 main.tex、refs.bib、main.pdf 和 result.json。
```

### `fictional-notes.md`

```markdown
虚构实验记录：示例测量值为 42。该数值仅用于接口演示。
```

### `main.tex`（修复前）

```latex
\documentclass{article}
\begin{document}
\section{Fictional demo}
The recorded value is 42.
\emphp{demonstration}
A fictional citation is \cite{demo2025}.
\bibliographystyle{plain}
\bibliography{refs}
\end{document}
```

### `refs.bib`

```bibtex
@article{demo2025,
  author = {Demo, Alex},
  title = {A Completely Fictional Article},
  journal = {Journal of Fictional Examples},
  year = {2025}
}
```

将上述文件放入独立工作目录 `demo/`。示例唯一编译根因是第 5 行把 `\emph` 错写为 `\emphp`。

## 3. 调用方式

设 `<SKILL_DIR>` 为加载后的 Skill 目录。

### 第一步：静态预审

```bash
python <SKILL_DIR>/scripts/audit_latex_project.py demo/main.tex --out demo/audit.json
```

该例的引用键存在，静态审计不能替代编译器发现所有未定义命令。

### 第二步：首轮完整编译

```bash
cd demo
pdflatex -interaction=nonstopmode -file-line-error main.tex
bibtex main
pdflatex -interaction=nonstopmode -file-line-error main.tex
pdflatex -interaction=nonstopmode -file-line-error main.tex
cd ..
```

示意日志包含：

```text
./main.tex:5: Undefined control sequence.
l.5 \emphp{demonstration}
```

### 第三步：解析日志

```bash
python <SKILL_DIR>/scripts/parse_latex_log.py demo/main.log --out demo/parse-log.json
python <SKILL_DIR>/scripts/parse_latex_log.py demo/main.blg --out demo/parse-blg.json
```

预期错误定位到 `main.tex:5`，根因类别为 `source`，修复位置为同一行。

### 第四步：最小修复

仅修改：

```diff
-\emphp{demonstration}
+\emph{demonstration}
```

数值 42、引用键和参考文献内容保持不变。

### 第五步：修复后完整复编

重新执行第二步的全部命令，不能仅复用旧 `.aux`、`.bbl` 或旧 PDF。随后再次解析最终 `.log` 和 `.blg`，并检查：

- 无错误、`Rerun`、未定义引用或重复标签；
- `main.pdf` 存在且页数非零；
- PDF 文本仍包含 42 和已解析的文献引用；
- 代表页版式与任务要求一致。

若需验证字节级复现，在工具支持确定性构建时，以相同输入分别构建两次并比较 SHA-256；本虚构案例未实际执行，因此示例中标记为未验证。

## 4. 示意输出

实际交付目录应包含：

```text
demo/
├── main.tex
├── refs.bib
├── main.pdf
└── result.json
```

以下为完全虚构的 `result.json` 示意，不是脚本自动运行结果：

```json
{
  "case_id": "fictional-latex-demo-001",
  "compile_success": true,
  "status": "success",
  "errors": [
    {
      "type": "error",
      "message": "Undefined control sequence.",
      "location": "main.tex:5",
      "root_cause": "source",
      "fix_action": "将误写的 \\emphp 改为 \\emph",
      "fix_location": "main.tex:5",
      "confidence": "high",
      "resolution": "fixed"
    }
  ],
  "warnings": [],
  "build_environment": {
    "tex_engine": "pdflatex",
    "tex_version": "TeX Live 2025（虚构示例值）",
    "compile_command": "pdflatex -interaction=nonstopmode -file-line-error main.tex",
    "compile_rounds": [
      "pdflatex main.tex",
      "bibtex main",
      "pdflatex main.tex",
      "pdflatex main.tex"
    ]
  },
  "reproducibility": {
    "verified": false,
    "note": "虚构示例未执行重复构建"
  },
  "regressions": [],
  "uncertainties": [],
  "sources": [
    {
      "source_id": "S1",
      "file": "fictional-notes.md",
      "locator": "paragraph 1",
      "kind": "fact-sheet"
    }
  ],
  "fact_source_mappings": [
    {
      "output_location": "main.tex:4",
      "content": "虚构测量值 42",
      "source_id": "S1",
      "source_locator": "paragraph 1",
      "change": "原样转写"
    }
  ],
  "change_records": [
    {
      "file": "main.tex",
      "location": "main.tex:5",
      "before": "\\emphp{demonstration}",
      "after": "\\emph{demonstration}",
      "reason": "修复命令拼写"
    }
  ],
  "artifacts": [
    {"path": "main.tex", "kind": "tex", "role": "修复后的可编辑主文件"},
    {"path": "refs.bib", "kind": "bib", "role": "虚构参考文献数据库"},
    {"path": "main.pdf", "kind": "pdf", "role": "示意编译产物"}
  ]
}
```

## 5. 失败路径自查

删除或暂时移走 `main.log` 后执行：

```bash
python <SKILL_DIR>/scripts/parse_latex_log.py demo/main.log --out demo/should-not-exist.json
```

应返回非零退出码并报告日志不可读，不能生成虚构解析结果。若运行环境没有 LaTeX 编译器，则保持 `compile_success: false`、`status: "无法判断"`，只交付真实完成的静态审计和源码，不声称上述 PDF 已生成。
