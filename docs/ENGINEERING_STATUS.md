# Rivora AI｜最新工程交付狀態

- 產品：Rivora AI（暫定名），Windows 1.8.1 原始碼候選版。
- 來源：`longmengua/local-ai`，遠端基線 `cbc83ddf079369434a8bf22cf7d297a1d33a2717`。
- 2026-12-21（Asia/Taipei）。本次未直接修改或推送 GitHub，也未操作現有 Windows 安裝。
- 判定：原始碼候選版，尚非正式可租用的產品或完整 MSI。

## 變更內容

保留真正的 Open WebUI 0.13.5、WebView2、FastAPI Agent、Ollama、模型准入（16K/68 評測）、Thinking、原生授權、專案發現、檔案與 Git 工具、瀏覽器、Windows UIA、遷移與 MSI 測試。淘汰舊 Codex/Open Terminal/OpenCode、重複聊天 UI、WSL/Docker 與訓練教材、過時測試/報表入口。Windows 工具腳本移到 `src/local_ai/resources/windows_surface.ps1`；舊對話資料結構移到 Storage，保留歷史資料讀取測試。Git 新檔案批次暫存增加 ignore 預檢，避免混合忽略檔造成部分 index 寫入。

本次檔案清單：166 個基線路徑 → 90 個最終原始碼路徑；82 個舊路徑移除（含搬移），27 個內容更新，6 個新增。完整清單隨套件提供。

## 本次實際檢查

| 項目 | 結果 |
|---|---|
| 真實臨時 Git repo、bare remote、檔案操作、commit/push/readback、拒絕、hook、忽略檔案 | 6/6 PASS（Python unittest，無真模型，無外部遠端） |
| API 驗證與資源路徑（拒絕舊 UI/直連聊天、Pipe 不可提升授權、原生權杖授權/撤權） | 2/2 PASS（ASGI transport，無 Windows UI） |
| 安全覆蓋程式（隔離 Git clone、精確基線、82 個刪除、全部最終 SHA-256、髒工作樹/篡改拒絕、忽略資料保留） | PASS（Linux 的 Python 核心；Windows PowerShell 包裝未實跑） |
| Python compileall、JS node --check、git diff --check | PASS |
| Ruff/mypy/完整 pytest、.NET build/test、PowerShell AST、Windows MSI | NOT_RUN：本環境無完整工具依賴／Windows SDK |
| E01–E08、R01–R30、DEV01–DEV04、UX01 | NOT_RUN：本版未執行真機／相容模型；不沿用舊成功數 |
| 完全授權正式桌面彈窗數 | NOT_RUN；CPU 測試的 Agent 層 approval 計數 0 不是 UI 計數 |

## 歷史證據與阻塞（非本版測試）

遠端原報告受測提交 `1f44d7cee104e8edd91498792bdbe7e14b89fc24`：Windows MSI 1.8.0、113 Python/15 .NET 測試，以及隔離 Open WebUI 儲存和 Git 測試曾通過。當時唯一安裝的 `deepseek-r1:14b` 宣告工具能力但實測原生工具事件 0，正式相容模型數 0；E/R 工作流程受阻。Windows UIA 前景焦點受 OS 拒絕，DEV04 未通過。這些結果均非本次候選版的驗收通過證明。

目前 `verify_engineering_webui.mjs` 探測真實上游 UI 資源、登入、歷史、附件、准入防繞過；`tests/engineering/task_cases.mjs` 保存原隨機案例的可重用獨立斷言，仍需連接原生 Open WebUI 端到端任務控制器。完整正向模型、UI、視窗、MSI 驗收不得跳過。

## 下一步（給本地執行 AI）

1. 套用候選版、提交後啟動 Windows CI 和隔離全流程。見 `docs/WINDOWS_DESKTOP.md`，使用固定 RunId 並收集本次 source SHA。
2. 在真實 Ollama 已安裝模型上重新執行准入；若沒有相容模型，提供原生工具事件及不通過原因，不能放寬門檻或假裝呼叫工具。
3. 接通現行 Open WebUI 的隨機任務控制器，依 `ACCEPTANCE.md`、`PRODUCT_SPEC.md` 逐項真機驗收；修復 Windows 前景限制，保留焦點安全停止。
4. 更新本文件作為唯一最新報告，保留測試證據／退出碼，先完成驗收再進入商品化。未通過不得宣稱正式租用可用。
