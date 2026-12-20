# Rivora AI Windows 桌面安裝

執行 Windows x64 MSI，從開始功能表開啟 **Local AI**（相容性保留的捷徑；外殼顯示 Rivora AI）。首次準備 Open WebUI、Ollama、Python 及 WebView2 需要網路。安裝包不含模型。可以在桌面模型設定指定既有模型資料夾或下載模型。只有實際通過能力評測的模型會出現在聊天下拉選單。

桌面保留上游 Open WebUI 的帳戶和聊天資料。使用預設安裝路徑時，Open WebUI 資料位於 backend\.runtime\open-webui-data，Agent 任務證據和檔案快照位於 backend\.runtime\desktop-agent。升級前保留原版安裝檔，關閉桌面程式並執行既有備份流程。

**模型驗證**可查看模型是否通過。已存取的對話可從原生桌面 **工具權限**授予或撤銷完全授權。選擇工作區時，該目錄限定檔案及專案操作的範圍。關閉 App 時會停止它自己建立的服務。

[架構](ARCHITECTURE.md) · [換機與備份](PORTABILITY.md) · [驗收](ACCEPTANCE.md)

## 從原始碼建置及自動驗收

在 Windows 11 x64、Git、.NET 8 SDK、PowerShell 7、Node 22+ 及 uv 可用的環境下，先提交本版原始碼，再執行：

```powershell
uv sync --locked --extra browser
pwsh -NoProfile -File scripts/windows/Verify-LocalAgent.ps1 -RunId rivora-181 -Suite All -BuildInstaller
```

隔離測試使用既有安裝的 Open WebUI / Ollama 及模型目錄，另建工作區及資料庫。需要相容模型及真正可操作 Windows 桌面；模型評測可能耗時。未達成的正式 E/R/DEV/UX 項目仍為 BLOCKED/NOT_RUN，不能由 CPU 測試替代。隨機案例模組 `tests/engineering/task_cases.mjs` 保留原來的檔案/命令斷言，尚待接上原生 Open WebUI 測試控制器；目前的 `verify_engineering_webui.mjs` 只檢驗實際前端資源、身份、儲存與准入 API，不等同完整聊天 UI 驅動驗收。

候選 MSI 與報告寫入 `outputs/local-ai/rivora-181/package/` 與同次輸出目錄。最新全案狀態寫入 `docs/ENGINEERING_STATUS.md`。中斷時保留 RunId，可於同一程式碼提交加 `-Resume`。
