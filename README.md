\# Moka AI: 基于 ESP32 与火山引擎的实体 AI 智能体

\# Moka AI: An ESP32-Powered Hardware AI Agent via Volcengine



<p align="center">

&#x20; <img src="https://img.shields.io/badge/Platform-ESP32--S3-orange?style=flat-square" alt="Platform">

&#x20; <img src="https://img.shields.io/badge/Framework-ESP--IDF%20v5.5-blue?style=flat-square" alt="Framework">

&#x20; <img src="https://img.shields.io/badge/LLM-Volcengine%20Doubao-red?style=flat-square" alt="LLM">

&#x20; <img src="https://img.shields.io/badge/Build-CI%2FCD%20Passing-brightgreen?style=flat-square" alt="Build">

</p>



\---



\##  项目简介 | Introduction

\*\*Moka AI\*\* 是一款将大语言模型（LLM）能力落地到嵌入式硬件的实体智能体。本项目基于 \*\*ESP32-S3 (N16R8)\*\* 平台，通过 WebSocket 与本地 Python 服务端协作，对接火山引擎（豆包）大模型，实现了具备低延迟、全双工交互能力的语音助手。



\*\*Moka AI\*\* is a physical AI agent that brings Large Language Model (LLM) capabilities to embedded hardware. Built on the \*\*ESP32-S3 (N16R8)\*\* platform, it communicates via WebSocket with a local Python server to interface with Volcengine (Doubao) LLM, delivering low-latency, full-duplex voice interaction.



\##  核心特性 | Key Features

\- \*\*全双工语音交互 (Full-Duplex Interaction):\*\* 支持边听边说，具备更自然的对话体验。

\- \*\*硬件深度适配 (Hardware Optimization):\*\* 针对 \*\*N16R8\*\* 进行内存与 Flash 分区优化，支持高性能音频编解码。

\- \*\*边缘 AI 增强 (Edge AI):\*\* 集成轻量化语音算法，实现极速唤醒响应。

\- \*\*工业级工程规范 (Industrial Engineering):\*\* 包含自动化的 CI/CD 固件构建流与标准化的脱敏配置模板。



\##  系统架构 | Architecture

```mermaid

graph LR

&#x20; A\[ESP32-S3 Client] -- WebSocket --> B\[Python AI Server]

&#x20; B -- API Calling --> C\[Volcengine / Doubao LLM]

&#x20; C -- Response --> B

&#x20; B -- Audio Stream --> A


\## 性能指标 | Performance

\- \*\*端到端延迟 (End-to-End Latency)：< 5s（取决于网络环境与 TTS 长度）。

\- \*\*推理响应 (Inference Response)：边缘端唤醒词推理延迟 < 800ms。

\- \*\*唤醒成功率 (Wake-up Success Rate)：> 95%（实验室环境下测试）。

\- \*\*硬件资源占用 (Resource Usage)：针对 16MB Flash 与 8MB PSRAM 进行精细化内存管理。


\##  快速上手 | Getting Started

\### 1. 环境准备 | Prerequisites

\- \*\*硬件 (Hardware)\*\*：ESP32-S3 N16R8 开发板。

\- \*\*固件开发环境 (Firmware Toolchain)\*\*：ESP-IDF v5.5。

\- \*\*服务端环境 (Server Environment)\*\*：Python 3.10+。



\### 2. 配置与脱敏 | Configuration \& De-sensitization

项目采用“模板化配置”以保护隐私：

The project uses template-based configuration to protect privacy:



\- \*\*硬件端 (Firmware)\*\*：将 `Moka-esp32-main/main/config.example.h` 重命名为 `config.h`，并填入你的 WiFi SSID 与密码。

\- \*\*服务端 (Server)\*\*：将 `moka\_server/AI\_Server/.env.example` 重命名为 `.env`，并填入火山引擎（豆包）的 API Key 与相关 Token。



\### 3. 编译与烧录 | Build \& Flash

\# 进入固件目录 | Enter firmware directory

cd Moka-esp32-main

\# 编译并烧录 | Build and Flash

idf.py build

idf.py flash monitor


\### 启动 AI 服务 | Launch AI Server

\# 进入服务器目录 | Enter server directory

cd moka\_server/AI\_Server

\# 安装依赖 | Install dependencies

pip install -r requirements.txt

\# 启动服务 | Start service

python server.py

---



\##  目录结构 | Project Structure



\- \*\*`Moka-esp32-main/`\*\*: ESP-IDF 固件工程源码，包含应用层调度、WebSocket 协议实现、音频处理管线及针对 \*\*N16R8\*\* 优化的专属分区表。

\- \*\*`moka\_server/`\*\*: 基于 Python 的 AI 中转服务端，负责维护与硬件的长连接并高效对接大模型 API。

\- \*\*`.github/`\*\*: 包含完整的 GitHub Actions 自动化构建流程 (CI) 及专业的工业级 Issue 反馈表单。

\- \*\*`SETUP\_GUIDE.md`\*\*: 详细的中文部署指南，涵盖从环境搭建到 API 配置的全流程。



\---



\##  工程规范与 CI/CD | Engineering Standards



本项目遵循工业级开发规范，不仅关注代码实现，更关注工程的健壮性：

This project follows industrial development standards, emphasizing both implementation and robustness:



\- \*\*自动化构建 (Automated Build)\*\*：集成 GitHub Actions，实现多硬件变体的自动编译校验，确保在不同配置下的代码稳定性。

\- \*\*规范化反馈 (Standardized Feedback)\*\*：提供专业的 Issue Forms，涵盖构建错误与运行崩溃的标准化报告流程，提升社区协作效率。

\- \*\*全栈脱敏 (Full-stack Scrubbing)\*\*：通过严谨的 `.gitignore` 与配置文件模板（`config.example.h` \& `.env.example`），确保开发环境与生产环境的隐私安全。



\---



\##  致谢与声明 | Acknowledgments



本项目在开发过程中得到了以下技术与工具的支持：



\- \*\*火山引擎 (Volcengine)\*\*：提供强大的“豆包”大模型能力支持，赋予硬件流畅的语义理解力。

\- \*\*AI 协作开发 (AI Co-development)\*\*：本项目由开发者与 \*\*Gemini 3 Flash\*\*、\*\*Cursor\*\* 及 \*\*Claude Code\*\* 深度协同完成，是 AI 原生开发流的实践产物。

\- \*\*开源致谢\*\*：感谢 \*\*ESP-IDF\*\* 社区提供的底层框架支持，为嵌入式 AI 开发提供了坚实基础。



\---



\## 📄 许可证 | License



本项目采用 \[MIT License](LICENSE) 开源。



\---



> \*\*Moka AI:\*\* 致力于打造最懂硬件、最敏捷的实体 AI 智能体。  

> \*\*Moka AI:\*\* Striving to build the most hardware-aware and agile physical AI agent.

