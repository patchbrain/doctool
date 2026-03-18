# Requirements: doc-tools

**Defined:** 2026-03-18
**Core Value:** 准确将论文中 Word 交叉引用上标从 [1][2][3]...[n] 合并为符合 GB/T 7714 规范的 [1-n] 格式，保留字段和上标样式

## v1 Requirements

### 核心处理 (CORE)

- [x] **CORE-01**: 工具能从 docx 文件中识别 Word REF 交叉引用字段上标（包括直接格式 `w:vertAlign` 和字符样式 `FootnoteReference` 两种来源）
- [x] **CORE-02**: 连续编号上标合并为连字符格式：`[1][2][3]` → `[1-3]`（使用 U+002D 连字符，非破折号）
- [x] **CORE-03**: 非连续编号上标合并为逗号格式：`[1][3][5]` → `[1,3,5]`
- [x] **CORE-04**: 混合情况正确处理：`[1][2][3][5][6]` → `[1-3,5,6]`
- [x] **CORE-05**: 按结构相邻性判断可合并组（同段落内、之间无非上标内容的相邻字段），不按数字相邻性
- [x] **CORE-06**: 合并后保留 Word REF 交叉引用字段结构（字段仍可在 Word 中更新）
- [x] **CORE-07**: 合并后保留上标格式（superscript 样式不丢失）
- [x] **CORE-08**: 处理结果输出到新文件，不覆盖原始文件

### GUI

- [x] **GUI-01**: 用户可以通过文件对话框或拖拽选择 docx 文件
- [x] **GUI-02**: 工具分析文件后，以列表形式预览所有将被合并的上标组（显示合并前 → 合并后）
- [x] **GUI-03**: 用户可在预览列表中逐组勾选/取消，只有勾选的组才会被合并
- [x] **GUI-04**: 用户确认后，工具生成处理后的新 docx 文件，并提示保存路径

### 分发

- [x] **DIST-01**: 工具可在 macOS 上作为独立应用运行（无需安装 Python 或其他依赖）
- [x] **DIST-02**: 工具可在 Windows 11 上作为独立可执行文件运行（无需安装依赖）

## v2 Requirements

### 高级功能

- **ADV-01**: CLI 命令行版本（适合批量处理）
- **ADV-02**: 重复引用去重（`[1][1][2]` → `[1,2]`）
- **ADV-03**: 修订模式检测（有未接受修订时给出警告）
- **ADV-04**: 批量处理多个文件

### 分发

- **DIST-03**: macOS 代码签名和公证（Apple Developer Program）
- **DIST-04**: Windows 代码签名（EV 证书）

## Out of Scope

| Feature | Reason |
|---------|--------|
| 处理普通文本形式的 `[1][2][3]` | v1 只处理 Word REF 字段，非字段文本不在范围内 |
| PDF、LaTeX 等其他格式 | 专注 Word docx |
| Word 插件 (Add-in) 形式 | 独立应用更易分发，无需 Word 插件框架 |
| 撤销/历史记录 | 输出到新文件本身就是"撤销"机制 |
| 实时预览（边改边看） | 一次性批处理流程已满足需求 |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| CORE-01 | Phase 1 | Complete |
| CORE-02 | Phase 1 | Complete |
| CORE-03 | Phase 1 | Complete |
| CORE-04 | Phase 1 | Complete |
| CORE-05 | Phase 1 | Complete |
| CORE-06 | Phase 1 | Complete |
| CORE-07 | Phase 1 | Complete |
| CORE-08 | Phase 1 | Complete |
| GUI-01 | Phase 2 | Complete |
| GUI-02 | Phase 2 | Complete |
| GUI-03 | Phase 2 | Complete |
| GUI-04 | Phase 2 | Complete |
| DIST-01 | Phase 3 | Complete |
| DIST-02 | Phase 3 | Complete |

**Coverage:**
- v1 requirements: 14 total
- Mapped to phases: 14
- Unmapped: 0 ✓

---
*Requirements defined: 2026-03-18*
*Last updated: 2026-03-18 after roadmap creation*
