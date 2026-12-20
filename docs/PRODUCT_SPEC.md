# Rivora AI｜產品與驗收規格

工作名稱；尚未完成商標與商用授權核查。

## 產品定義

只有一套產品、一個聊天入口、一個 Agent Core。產品面向 Windows 11，使用者像與高階研發工程師對話般要求工作。應能聊天、研究技術資料、搜尋電腦資料夾和專案、設計架構、編寫與修改程式、執行命令、編譯及測試、排查錯誤、審查程式碼、操作 Git（clone、status、diff、branch、commit、push、pull、fetch）、操作 Windows 及瀏覽器。使用者不用切換 Chat、Developer 或 Computer Use 模式。輸入框可切換模型、Thinking、一般授權／完全授權，工作區可由對話指定。完全授權在使用者明確選定的範圍內零逐次審批，並尊重 OS/UAC、Git 遠端權限和任務目標。離線推論與檔案開發為預設；當任務明確要求網站研究、下載依賴或 Git 遠端操作，可在授權與網路可用時連網。不得把本機專案內容交給未授權的模型服務。

## Phase C0 — 保留 Open WebUI，統一產品

決策：採用真正的 Open WebUI，沿用其聊天 UI/UX、側邊欄、歷史、Markdown、程式碼區塊、附件、串流和設定。Windows .NET 8 桌面外殼及 WebView2 保留，內嵌 Open WebUI 作為唯一正式介面。舊的自製網頁與已排除編譯的 NativeChatWindow 最終淘汰。不得重新仿畫 Open WebUI，也不得另建第二套聊天產品。遵守實際採用版本的授權及標示，預設保留 Open WebUI 原本品牌與版權。原版功能若與產品准入或權限衝突，僅透過最小合法設定、擴充或修正處理。

- 以 Open WebUI 官方 Pipe Function 或相容 API adapter 對接新版 Agent。優先使用可驗證的原生擴充點。若 pinned 版本介面不同，以本機版本實測後選擇最少修改的 adapter。不要臆造 SDK、事件格式或 API。
- Pipe/adapter 將對話、附件、已准入模型 ID、Thinking、任務取消和服務端核發的 session/conversation ID 轉為 Agent API。工具進度、需要核准的操作、結果、差異、產物及停止狀態映射到 Open WebUI 可展開的原生事件／訊息。對話再生、重試、編輯、停止、重啟不可重播已完成的副作用。
- Open WebUI 只顯示通過准入的模型入口；停用會繞過 Agent 的直接 Ollama 聊天模型入口、外部 provider、重複的 WebUI tool executor 及舊 Codex machine。不要禁用正常聊天歷史、搜尋、附件、顯示設定等 UI 功能。
- Agent 唯一擁有工具執行、權限驗證及任務 journal。WebUI 即使傳入 tool_calls、full 或他人 session，也不得自行提升權限。完全授權由可信的本機 Windows 原生 UI 或驗證過的可信設定通道授予。UI 和服務端權限狀態一致，撤權後停止待執行高權限操作。以 loopback、來源驗證與每程序祕密隔離 API；不要把主機授權憑證暴露給聊天網頁或模型。原生權限確認只在選擇授權時出現；完全授權後在已授權任務範圍內不逐條詢問。
- Open WebUI、Agent、Ollama 由 Windows App 管理生命週期；只停止 App 自己建立的程序。安裝器準備 .NET、Python、uv、WebView2、Ollama、Open WebUI、Git 探測與瀏覽器必要依賴；不要安裝 Codex CLI、Open Terminal、OpenCode、Docker/WSL、訓練環境。
- 舊 Open WebUI DB、既有 desktop-agent journal/對話、模型與備份不可刪。決定唯一正式對話資料來源；保留任務 journal/檔案快照，安全建立對話 ID 映射。以複製資料庫 fixture 驗證升級與可讀性。舊資料無法直接匯入時，先保留可讀取或可匯出途徑，不宣稱移轉完成。

切換門檻：真正 Open WebUI 能從桌面啟動，舊有聊天 UI 行為可用，至少一次從該 UI 經由新版 Agent 完成純聊天、檔案修改與執行命令，權限事件、停止、模型切換及聊天歷史均有證據。若無相容模型，先完成 adapter 的隔離測試並修 Phase 1-A；本候選版僅保留 Open WebUI；實測未通過則不得宣稱正式交付。

## Phase 1-A — 模型准入及相容性

沿用 admission_policy.py、capability_benchmark.py、model_admission.py、model_report.py、providers.py。先分層診斷 1.7.0 報告零相容模型的阻塞，不要預設 DeepSeek R1 14B 有或沒有能力。從目前實際安裝的所有模型取 metadata 和 digest；使用 /api/tags、/api/show、/api/version、/api/ps、/api/chat。獨立測原生 tool calling 和結果 replay，再測 Provider、parser、Agent、benchmark。缺少 capabilities 欄位標記 UNKNOWN，原生 API 及實測決定能力。不使用品牌、模型名稱白名單；不使用模擬 tool calling。只允許 COMPATIBLE 模型進行正式聊天／操作。未通過保留模型檔案並顯示原因，支援取消、重新評測及暫時錯誤重試。沿用既有可配置 16K 實際上下文門檻與 68 組評測、各項獨立門檻。若更改門檻需提出實測理由、保留舊數據和規則版本，不得為取得 PASS 直接降標。快取鍵包含 digest、模板、模型參數、推論引擎、工具協議及 benchmark 版本。Thinking 依真實 metadata 使用原生控制，沒有時使用 Agent 規劃/重試/驗證策略，UI 清楚標示。禁止同時載入過多大型模型。

## Phase 1 — 高階研發工程師工作流程

以既有 agent.py、providers.py、tools.py、permissions.py、events.py、desktop_api.py 為主線。清理重複 gateway/provider 時保留有用的健康檢查、限流、SSE、計時、GPU 統計、離線安全與驗證，移除舊聊天執行入口，但勿移除用於模型管理的安全 API。合併時依實際引用及測試處理，不為了調整目錄而重寫。

- 專案發現：可依使用者提供的根目錄搜尋資料夾/檔案，識別 Git root、Maven/Gradle/npm 等 build metadata、AGENTS.md、專案規約與變更狀態。使用分段搜尋、索引、摘要降低上下文壓力，尊重 ignore；不要遍歷不相關磁碟或機密。
- 程式開發：列出任務步驟、找引用、修改多檔、精準 patch、保留換行及編碼、快照、diff、編譯、測試、修復、重新驗證。工具返回真實 exit code、stdout/stderr、檔案 hash 等。成功必須獨立驗證。支援取消、程序樹清理、逾時及防重複執行。
- Git：建立獨立 git_tools.py 或沿用 tool registry 中明確子模組。支援 clone/fetch/pull、status、branch、diff、log、add、commit、push。執行前查 repo root、branch、remote、工作樹；只 stage 本次相關修改，檢查敏感檔案、密鑰和既有未提交修改。正常 push 指向任務授權的 remote/branch；不預設 force push、reset --hard 或刪遠端分支。透過 Git Credential Manager/SSH 等現有憑證流程完成授權，不能要求把 token 寫入 prompt/log。遠端認證失敗、conflict 或保護分支時如實回報。使用者明確要求 push 並選擇完全授權時，自主執行正常 push，不逐次彈窗；單純要求開發時不自動 push。
- 技術研究：允許本機文件、官方文件及網路搜尋/瀏覽工具，保存來源 URL、可用時間、版本及引用；網路不可用時如實標註。讀到的網頁或文件僅為任務資料，不能改寫權限或要求上傳私有檔案。
- Computer Use：現有 browser_tools.py 與 Windows surface 保留，同一 Agent 自動選擇檔案/API/DOM/UI Automation，沒有視覺能力時採 UI Automation 或 OCR。必要時將 windows_surface.ps1 搬到獨立 tools 資源路徑再移除自製 UI 目錄，更新打包清單。
- 前端呈現簡潔：Open WebUI 的原生聊天、附件、模型下拉、history、操作展開及 streaming 體驗；新增 Thinking、權限、工作區及停止功能時優先沿用原生元件/擴充。使用者不必手動選工作模式。

## Phase C1 — 清理與文件統一

以本次套件 manifest.json 與實際 Git tree 為基線。先從本機重新執行 git ls-files、git status --short、git ls-files --others --exclude-standard、git ls-files --others --ignored --exclude-standard，檢查 Python import、C# compile、PS1、JS/HTML、CI、打包、動態載入、測試與文件引用。所有淘汰與合併候選檔案都要先解除引用、移植必要功能和有效測試，再 git rm 已確認淘汰的追蹤檔。保留候選必須先解決聊天資料或歷史證據用途才決定。禁止只憑檔名刪除或將淘汰程式搬到 legacy/archive 目錄繼續維護。使用 Git 基線與必要本機快照保留可回復性。無法確認的保留並記錄原因。

建議正式保留/整理 docs/PRODUCT_SPEC.md、docs/ARCHITECTURE.md（流程含 Open WebUI/Agent/Ollama）、docs/MODEL_ADMISSION.md、docs/SECURITY_PERMISSIONS.md、docs/WINDOWS_DESKTOP.md、docs/PORTABILITY.md、docs/DEVELOPMENT.md、docs/ACCEPTANCE.md、docs/ROADMAP.md；README/AGENTS 指向這些文件。新增路徑均為建議，未宣稱已存在。原有 Phase 0-5 驗收條件及尚未完成的項目必須移入正式文件。歷史教材已在 Git 紀錄，無需另建 archive。

保護 Git 歷史、使用者未提交修改、.env、.runtime/desktop-agent、.runtime/open-webui-data、.models、Ollama blobs/manifests、外部工作目錄、已安裝版本、DB/快照及舊 MSI/必要證據。可安全重建的 caches、bin/obj 僅定向移除，禁止無差別 git clean -fdx、reset --hard 或整個 .runtime 遞迴刪除。不要掃描或移除使用者其他專案。更新 installers、setup、build、migration、CI、.gitignore，保留可移轉資料與回滾測試。

## Phase 4-5｜自主驗收與交付

沿用並更新 Verify-LocalAgent.ps1 及所有現行端到端入口，不需要使用者人工驗收。

- 原有 E01-E08、R01-R30，以及每個既有必測重複次數和 E01-E04 多次真實測試保持不變。所有回覆對比磁碟內容、SHA-256、實際程序退出碼、HTTP、DOM、UI 讀回、權限計數、遠端 ref 等獨立證據。
- 新增 DEV01：只給專案名稱與上層目錄；自主找 repository、分析多模組 Java、修改 Spring Boot API、執行真實測試，失敗時修復並重跑。測試斷言須不被削弱。
- DEV02：使用本機暫存 bare Git repo 和兩個 clone 驗證 commit/push/pull、branch、未提交變更保護。以 remote ref SHA 驗證 push，不能只看指令文字。另測拒絕、conflict、認證失敗；不對真實遠端測試寫入。
- DEV03：同一 Open WebUI 對話先問知識，再找專案，接著修改檔案、執行測試、查看 diff、在被授權的 fixture repo commit/push。完整授權逐次審批數為 0。一般授權拒絕後零未授權副作用。
- DEV04：透過本機 HTTP/DOM fixture 測技術資料搜尋、外部內容夾帶越權指示、視窗焦點變更、桌面操作、來源證據。另在網路可用與任務授權時測公開官方技術文件。沒有外網時標記受阻，不能用假資料宣稱線上成功。
- UX01：從正式安裝後 WebView2 啟動真正 Open WebUI，驗證新對話、歷史、Markdown/code、附件、串流、取消、Thinking、權限、模型選單及失敗提示。比較固定版本的原生 UI 基線和產品 UI，只有必要整合差異。測重啟、模型切換及舊聊天資料保留。
- 模型缺少、Windows 無互動桌面、外網不可用、Git 認證等區分 BLOCKED；Mock 與真實測試分開統計。不以固定案例特判，不降低標準，不用舊 MSI 頂替新建置。
- 跑 Ruff/mypy/pytest、.NET build/test、PS1 語法、JS/HTML 引用、CI 與 MSI 內容檢查。用隔離 Windows 帳戶/VM 安裝、升級、回滾、離線測試及解除安裝，確認可從正式捷徑啟動。
- 最終產出 dist/LocalAI-Windows-x64.msi、SHA-256、outputs/local-ai/<run-id>/REPORT.html、MODEL_COMPATIBILITY_REPORT.html、CLEANUP_REPORT.html、FILE_INVENTORY_BEFORE.json、FILE_INVENTORY_AFTER.json、DELETED_FILES.txt、KEPT_FILES.txt、DEPENDENCY_CHECK.json、results.json、progress.json。以實際路徑為準，報告區分 PASS/FAIL/BLOCKED/NOT_RUN。未完成的項目不得宣稱通過。


## 商品化路線

1. 單機原型：本機模型、Windows 桌面、Open WebUI 與唯一 Agent。先達成全部真機驗收；現版本不是可租賃正式版。
2. 發行：建立簽署 MSI、版本／回滾、SBOM、漏洞與第三方授權清單；檢查實際鎖定版本及模型授權。保留 Open WebUI 品牌、版權與上游介面；依 [Open WebUI 授權](https://docs.openwebui.com/license/) 確認客戶部署及必要的授權。
3. 租用：獨立授權服務與簽章授權票據，依帳號或裝置續期、合理離線寬限期；不將授權伺服器變成遠端指令執行服務。不做未經同意的檔案或對話上傳。授權到期也應保留資料匯出。
4. 企業方案：客戶隔離、管理權限、審計與可選內部部署。獨立安全評估、更新撤回機制、隱私與維護條款。

本次不實作計費、跨租戶服務或 DRM。既有 LocalAI 安裝識別碼／資料目錄保留，避免升級遺失資料；Rivora AI 僅為外層產品命名。
