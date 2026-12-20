# Rivora AI — 1.8.1 原始碼候選版

適用 `longmengua/local-ai` 的 Git 基線 `cbc83ddf079369434a8bf22cf7d297a1d33a2717`。完整專案來源在 `project/`；不是可直接執行的 MSI，不含模型、既有資料庫、憑證或已安裝 runtime。

## 套用現有專案（建議）

1. 關閉正在執行的開發工作，讓 Git 專案乾淨，確認 `git rev-parse HEAD` 是上面的基線。
2. 把 ZIP 解壓縮到 Git 專案以外，在解壓縮後的目錄開啟 PowerShell。
3. 執行下列指令，替換為實際 repo 路徑：

```powershell
pwsh -NoProfile -File .\Apply-Rivora.ps1 -ProjectRoot 'C:\Projects\local-ai'
```

如果無 pwsh，且有 Python 3.12：

```powershell
py -3.12 .\Apply-Rivora.py --project-root 'C:\Projects\local-ai'
```

可加 `-Preview`（Python 使用 `--preview`）先預覽，不寫入。腳本校驗 ZIP 內容雜湊、Git 基線及追蹤檔案清單；僅修改 33 個候選檔案、刪除 82 個舊追蹤路徑。不遞迴刪除資料夾、Git 歷史、模型或使用者資料。遇未提交變更、基線不符、新路徑已存在或重新解析點就停止；不提供強制覆蓋。若系統錯誤導致中途停止，保留 Git diff，請勿無差別清除或復原其他檔案。

套用完成後，可將候選版推送遠端（前提是已核對 diff）：

```powershell
git status --short
git add -A
git commit -m "refactor: Rivora AI 1.8.1 desktop engineering candidate"
git push origin main
```

如果不是原 Git 基線，也可另建新專案直接採用 `project/` 的整套來源。舊專案勿單純複製將其覆蓋：複製不會清除淘汰的檔案。

## 完整路徑

- `manifest.json`：基線、全部最終來源 SHA-256、刪除/修改/新增清單
- `DELETED_FILES.txt`：82 個刪除路徑（含搬移）
- `PROJECT_FILES.txt`：90 個最終原始碼路徑
- `project/AGENTS.md`：交給本地 AI 的工作規則
- `project/docs/ENGINEERING_STATUS.md`：唯一最新工程報告
- `project/docs/PRODUCT_SPEC.md`：產品目標、驗收規格與未來租用路線
- `project/docs/WINDOWS_DESKTOP.md`：建置與驗收
- `project/docs/ACCEPTANCE.md`：正式案例門檻

## 給接手的 AI

先完成上述候選版來源套用與提交，再依 ENGINEERING_STATUS、PRODUCT_SPEC、ACCEPTANCE 自動進行正式 Windows CI、真實模型准入、原生 Open WebUI 題目驗收、焦點失敗修復和 MSI 隔離驗證。不要要求使用者逐項驗收。無相容模型時保存可重現的探測數據，禁止使用假工具調用、降門檻及假 PASS。所有進度最後回寫 `docs/ENGINEERING_STATUS.md`。

Rivora AI 是暫定產品名。保留原版 Open WebUI 品牌與 UX、既有 LocalAI MSI 升級 GUID、安裝路徑及捷徑。商用前核實商標、上游及模型授權，並完成 安全審查、簽章及租用控制面。候選版目前沒有正式 Windows/GPU 驗收，不是已通過的可商用版本。
