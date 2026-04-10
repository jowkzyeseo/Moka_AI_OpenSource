# ESP32 Moka AI 开源版配置指南（ESP32S3 N16R8）

本项目包含两部分：

- **固件（ESP32 / ESP-IDF）**：`Moka-esp32-main/`
- **本地 AI/WebSocket 服务（Python）**：`moka_server/AI_Server/`

设备侧通过 WebSocket 连接到你电脑/服务器上的 Python 服务，完成语音识别（火山 ASR）、豆包大模型对话（ARK）、语音合成（火山 TTS）等流程。

---

## 1. 固件侧（ESP32S3 N16R8）配置与编译

### 1.1 必填变量

固件需要配置 **本地 WebSocket 服务地址**：

- `MOKA_WS_URL`：例如 `ws://192.168.1.10:8000/ws`

### 1.2 创建配置文件

在 `Moka-esp32-main/main/` 下：

1. 复制 `config.example.h` 为 `config.h`
2. 打开 `config.h`，填写：
   - `MOKA_WS_URL`

> 注意：`config.h` 只放本地私有配置，不建议提交到 GitHub。

### 1.3 编译/烧录（ESP-IDF）

前置条件：

- ESP-IDF **>= 5.4**
- 已正确安装并能运行 `idf.py`

在 `Moka-esp32-main/` 目录下执行（示例）：

```bash
idf.py set-target esp32s3
idf.py build
idf.py flash monitor
```

### 1.4 关于 N16R8（16MB Flash / 8MB PSRAM）

本工程当前 `sdkconfig` 已启用：

- `CONFIG_IDF_TARGET="esp32s3"`
- `CONFIG_ESPTOOLPY_FLASHSIZE="16MB"`
- `CONFIG_SPIRAM=y`（Octal PSRAM）

分区表使用：

- `partitions/v2/16m.csv`

---

## 2. Python 服务端配置与运行（本地 WebSocket + 火山/豆包）

### 2.1 必填变量（`.env`）

在 `moka_server/AI_Server/` 下创建 `.env`，以下变量必须填写：

- **火山鉴权**
  - `VOLC_ACCESS_KEY`
  - `VOLC_SECRET_KEY`
- **ASR/TTS**
  - `VOLC_APP_KEY`
  - `VOLC_ACCESS_TOKEN`
- **豆包大模型（ARK）**
  - `ARK_API_KEY`
  - `ARK_ENDPOINT_ID`

### 2.2 如何获取 Key（指引）

你需要在火山引擎/豆包（ARK）控制台创建应用/密钥：

- **VOLC_ACCESS_KEY / VOLC_SECRET_KEY**：火山账号的访问密钥（AK/SK）
- **VOLC_ACCESS_TOKEN**：语音服务鉴权所需 Token（按你当前服务配置生成）
- **VOLC_APP_KEY**：语音应用 AppID/Key（按火山语音控制台创建的应用）
- **ARK_API_KEY / ARK_ENDPOINT_ID**：豆包大模型（ARK）里创建 Key 和 Endpoint

不同账号体系/控制台入口可能略有差异，但原则是：**把控制台里创建出来的 AK/SK、Token、AppKey、ARK Key/Endpoint 填入 `.env`**。

### 2.3 创建 `.env`

在 `moka_server/AI_Server/` 下：

1. 复制 `.env.example` 为 `.env`
2. 填入你自己的真实值

### 2.4 安装依赖

建议使用虚拟环境：

```bash
python -m venv .venv
```

激活后安装依赖：

```bash
pip install -r requirements.txt
```

### 2.5 系统依赖

`server.py` 会调用 `ffmpeg` 做音频转码，请确保系统已安装并在 PATH 中可用：

- Linux：`apt install ffmpeg`
- Windows：安装 FFmpeg 并把 `ffmpeg.exe` 加入 PATH

另外 `opuslib` 可能依赖系统的 `libopus`：

- Linux：`apt install libopus0`

### 2.6 启动服务

在 `moka_server/AI_Server/` 下运行：

```bash
python server.py
```

默认监听：

- `0.0.0.0:8000`
- WebSocket 路径：`/ws`

你需要把固件侧 `MOKA_WS_URL` 配成你这台机器的局域网 IP，例如：

- `ws://192.168.1.10:8000/ws`

---

## 3. 安全与开源建议

- 不要把 `.env`、`config.h` 提交到公开仓库。
- 不要在日志里打印 WiFi 密码 / Token / Key。

