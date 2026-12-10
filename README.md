# NPU-Voice-Controlled-Robotic-Arm

> 本文件經繁體中文在地化及重編，新增效能量測工具與實作紀錄架構；原始專案來源見文末。

基於 AMD Ryzen AI 與 ESP32-S3 的本地語音控制機械手臂實作。透過語音辨識、語言模型工具呼叫與嵌入式裝置通訊，將中文指令轉換為機械手臂可執行的結構化動作。

## 系統架構

```mermaid
flowchart LR
    A[ESP32-S3 麥克風] --> B[CPU：SenseVoice ASR]
    B --> C{指令路由}
    C -->|明確指令| D[規則解析]
    C -->|模型路徑| E[Qwen3-8B / 目標 NPU]
    D --> F[工具與參數驗證]
    E --> F
    F --> G[ESP32-S3 韌體執行]
    E --> H[CPU：Windows SAPI TTS]
    H --> I[裝置揚聲器]
```

| 元件 | 用途 |
| --- | --- |
| AMD Ryzen AI PC | 本地 AI 推論主機；NPU 為 LLM 部署目標 |
| ESP32-S3 | 語音輸入、網路通訊及裝置端動作執行 |
| SenseVoice int8 | CPU 語音辨識 |
| Qwen3-8B | 中文指令理解及 Function Calling |
| Windows SAPI Huihui | CPU 語音合成 |

## 硬體與控制流程

1. 裝置擷取語音並傳送至 PC 後端。
2. CPU 執行 ASR；明確指令可由規則處理，其餘交由語言模型。
3. 後端驗證工具名稱與參數範圍，每輪最多回傳一項動作。
4. ESP32-S3 韌體負責執行動作；PC 後端不直接產生馬達控制軌跡。
5. TTS 產生中文語音回應。

完整廠商韌體須另行合法取得。本專案不包含視覺抓取、強化學習或硬體急停實作。工具請求被接受不代表實際動作已完成。

## 安裝與部署

在 Windows 上確認實際 CPU/NPU 型號與 AMD Ryzen AI 1.8.0 支援清單相符，安裝官方驅動、執行環境、Python 3.12 及 Windows Huihui 語音。請參閱 [硬體驗證](docs/HARDWARE.md) 與 [安裝文件](docs/SETUP.md)。

```powershell
.\scripts\setup.ps1 -AmdPython "C:\path\to\amd-env\python.exe" -AmdInstallation "C:\path\to\RyzenAI\1.8.0" -LanHost "192.0.2.10"
.\.venv\Scripts\python.exe scripts/models.py download --accept-model-terms
.\.venv\Scripts\python.exe scripts/models.py verify
.\.venv\Scripts\python.exe scripts/doctor.py
.\.venv\Scripts\python.exe app/control.py start
.\.venv\Scripts\python.exe app/control.py status
```

IP 為文件示例，請換成實際 PC 位址。模型約 11.15 GB，不隨原始碼提供。預設僅監聽本機；若裝置需連線，按安裝文件設定區域網路及獨立金鑰。勿將服務公開至網際網路。停止 PC 服務可使用 `app/control.py stop`；這不等同機械手臂急停。

## 效能分析與驗證

此版本新增獨立量測工具 `scripts/benchmark_service.py`，不向機械手臂傳送動作。量測本機健康檢查、一般文字請求及工具呼叫請求，輸出 P50/P95 延遲與有效回應比例，並分別記錄各類請求。

```powershell
.\.venv\Scripts\python.exe scripts/benchmark_service.py --runs 20
```

完整方法及限制：[效能量測](docs/BENCHMARK.md)。目前尚無此版本的實機量測結果；不將預期 NPU 後端、規則命中或 HTTP 成功視為硬體效能或機械臂動作成功。

## 專案文件

- [硬體與驗證](docs/HARDWARE.md)
- [安裝與設定](docs/SETUP.md)
- [通訊協定](docs/PROTOCOL.md)
- [模型來源](docs/MODELS.md)
- [測試與驗證](docs/TESTING.md)
- [個人實作紀錄與後續驗收](docs/IMPLEMENTATION.md)
- [裝置韌體整合](firmware-integration/README.md)

## 開源來源與授權

本 Repository 為 [shilicon/P100_robotic_arm](https://github.com/shilicon/P100_robotic_arm) 的實作衍生版本。上游提供本地 PC 後端、模型部署架構、協定與測試。此版本新增繁體中文文件、展示頁與獨立效能量測工具；不將上游功能列為自行原創。保留原始 [LICENSE](LICENSE)、[NOTICE](NOTICE) 及 [第三方授權通知](THIRD_PARTY_NOTICES.md)。
