import asyncio
import websockets
import json
import logging
import os
import uuid
import gzip
import base64
import struct
import sys
import ctypes
import requests
import datetime  # 新增：用于获取时间
from io import BytesIO
from dotenv import load_dotenv

# === 0. 环境初始化 ===
print("=" * 30)
print("🔍 正在初始化环境 (Phase 2: Agency)...")
is_64bits = (struct.calcsize("P") * 8) == 64
print(f"👉 当前 Python 环境: {'64位' if is_64bits else '32位'}")
current_dir = os.path.dirname(os.path.abspath(__file__))


'''dll_names = ["opus.dll", "libopus-0.dll", "libopus.dll"]
dll_path = None
for name in dll_names:
    p = os.path.join(current_dir, name)
    if os.path.exists(p):
        dll_path = p
        break
if not dll_path:
    print(f"❌ 严重错误：找不到 opus.dll 或 libopus-0.dll！")
    sys.exit(1)
try:
    if hasattr(os, 'add_dll_directory'):
        os.add_dll_directory(current_dir)
    os.environ["PATH"] += os.pathsep + current_dir
    ctypes.cdll.LoadLibrary(dll_path)
    import opuslib

    print("✅ opuslib 导入成功！")
except Exception as e:
    print(f"❌ 加载失败: {e}")
    sys.exit(1)'''

# ✅ 替换为这段简单的代码
try:
    import opuslib
    print("✅ opuslib 导入成功！(Linux Mode)")
except Exception as e:
    print(f"❌ opuslib 加载失败: {e}")
    print("请确认已运行: apt install libopus0")
    sys.exit(1)

print("=" * 30)

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")

# === 配置 ===
VOLC_APP_KEY = os.getenv("VOLC_APP_KEY", "1045605535")
VOLC_ACCESS_TOKEN = os.getenv("VOLC_ACCESS_TOKEN")
VOLC_CLUSTER = "volcengine_input_common"
ARK_API_KEY = os.getenv("ARK_API_KEY")
ARK_ENDPOINT_ID = os.getenv("ARK_ENDPOINT_ID")

if not VOLC_ACCESS_TOKEN:
    logging.error("❌ 严重错误: .env 缺 VOLC_ACCESS_TOKEN！")

# === 1. ASR 部分 (官方协议) ===
PROTOCOL_VERSION = 0b0001
CLIENT_FULL_REQUEST = 0b0001
CLIENT_AUDIO_ONLY_REQUEST = 0b0010
SERVER_FULL_RESPONSE = 0b1001
SERVER_ERROR_RESPONSE = 0b1111
NO_SEQUENCE = 0b0000
NEG_SEQUENCE = 0b0010
JSON_SERIALIZATION = 0b0001
GZIP_COMPRESSION = 0b0001


def generate_header(message_type=CLIENT_FULL_REQUEST, message_type_specific_flags=NO_SEQUENCE,
                    serial_method=JSON_SERIALIZATION, compression_type=GZIP_COMPRESSION, reserved_data=0x00):
    header = bytearray()
    header.append((PROTOCOL_VERSION << 4) | 1)
    header.append((message_type << 4) | message_type_specific_flags)
    header.append((serial_method << 4) | compression_type)
    header.append(reserved_data)
    return header


def parse_response(res):
    header_size = res[0] & 0x0f
    message_type = res[1] >> 4
    message_compression = res[2] & 0x0f
    payload = res[header_size * 4:]
    result = {}
    payload_msg = None
    if message_type == SERVER_FULL_RESPONSE:
        payload_msg = payload[4:]
    elif message_type == SERVER_ERROR_RESPONSE:
        payload_msg = payload[8:]
    if payload_msg is None: return result
    if message_compression == GZIP_COMPRESSION:
        try:
            payload_msg = gzip.decompress(payload_msg)
        except:
            pass
    try:
        result['payload_msg'] = json.loads(str(payload_msg, "utf-8"))
    except:
        result['payload_raw'] = payload_msg
    return result


async def recognize_audio_ws(pcm_data, appid, token, cluster):
    ws_url = "wss://openspeech.bytedance.com/api/v2/asr"
    uid = "moka_device"
    reqid = str(uuid.uuid4())
    request_params = {
        'app': {'appid': str(appid), 'cluster': cluster, 'token': token},
        'user': {'uid': uid},
        'request': {'reqid': reqid, 'nbest': 1,
                    'workflow': "audio_in,resample,partition,vad,fe,decode,itn,nlu_punctuate", 'result_type': "full",
                    "sequence": 1},
        'audio': {'format': "raw", 'rate': 16000, 'language': "zh-CN", 'bits': 16, 'channel': 1, 'codec': "raw"}
    }
    payload_bytes = gzip.compress(json.dumps(request_params).encode('utf-8'))
    full_request = bytearray(generate_header(message_type=CLIENT_FULL_REQUEST))
    full_request.extend((len(payload_bytes)).to_bytes(4, 'big'))
    full_request.extend(payload_bytes)
    headers = {'Authorization': f'Bearer; {token}'}
    final_text = ""
    try:
        async with websockets.connect(ws_url, additional_headers=headers) as ws:
            await ws.send(full_request)
            audio_payload = gzip.compress(pcm_data)
            audio_request = bytearray(
                generate_header(message_type=CLIENT_AUDIO_ONLY_REQUEST, message_type_specific_flags=NEG_SEQUENCE))
            audio_request.extend((len(audio_payload)).to_bytes(4, 'big'))
            audio_request.extend(audio_payload)
            await ws.send(audio_request)
            while True:
                try:
                    res = await asyncio.wait_for(ws.recv(), timeout=5.0)
                    result = parse_response(res)
                    if 'payload_msg' in result:
                        msg = result['payload_msg']
                        if 'result' in msg and len(msg['result']) > 0:
                            final_text = msg['result'][0]['text']
                            if msg.get('sequence', 0) < 0: break
                except:
                    break
    except Exception as e:
        logging.error(f"WS Exception: {e}")
    return final_text


# === 2. LLM 部分 (Function Calling 增强版) ===

# --- 工具函数定义 ---
def get_current_time(timezone="Asia/Shanghai"):
    """获取当前时间"""
    now = datetime.datetime.now()
    # 简单的格式化，实际可根据 timezone 参数调整
    return json.dumps({"current_time": now.strftime("%Y-%m-%d %H:%M:%S")})


def get_weather(location):
    """查询天气（目前为模拟数据）"""
    logging.info(f"🔍 正在查询 {location} 的天气...")
    # 这里未来可以替换为真实 API 调用
    return json.dumps({
        "location": location,
        "temperature": "25℃",
        "condition": "晴朗",
        "tips": "适合带 Moka 出去散步"
    })


# --- 工具 Schema (告诉 LLM 它有哪些能力) ---
TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "get_current_time",
            "description": "当用户询问当前时间、日期或几点时使用。",
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "当用户询问天气、气温或是否下雨时使用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "用户提到的地点，如'北京'、'上海'。如果用户没说地点，默认'北京'。",
                    },
                },
                "required": ["location"],
            },
        },
    },
]

# --- 函数映射表 ---
AVAILABLE_FUNCTIONS = {
    "get_current_time": get_current_time,
    "get_weather": get_weather,
}


async def call_doubao_llm(text):
    if not ARK_API_KEY or not ARK_ENDPOINT_ID:
        logging.warning("⚠️ 未配置 ARK_API_KEY，使用模拟回复")
        return f"我听到了：{text}。请配置 LLM Key。"

    url = "https://ark.cn-beijing.volces.com/api/v3/chat/completions"
    headers = {
        "Authorization": f"Bearer {ARK_API_KEY}",
        "Content-Type": "application/json"
    }

    # 初始对话上下文
    messages = [
        {"role": "system",
         "content": "你是一个叫Moka的智能助手，被李坤达开发。回复请保持简短（50字以内）、口语化。如果用户问时间或天气，请使用工具查询。"},
        {"role": "user", "content": text}
    ]

    # 构造请求 payload
    payload = {
        "model": ARK_ENDPOINT_ID,
        "messages": messages,
        "tools": TOOLS_SCHEMA,  # 注入工具能力
    }

    try:
        loop = asyncio.get_running_loop()

        # --- Round 1: 发送问题给 LLM ---
        logging.info("🧠 Moka 正在思考 (Round 1)...")
        resp = await loop.run_in_executor(None, lambda: requests.post(
            url, headers=headers, json=payload, verify=False, timeout=20,
            proxies={"http": None, "https": None}
        ))
        resp_data = resp.json()

        # 检查响应有效性
        if "choices" not in resp_data:
            logging.error(f"LLM 响应异常: {resp_data}")
            return "大脑有点乱，请再说一遍。"

        choice = resp_data["choices"][0]
        message = choice["message"]

        # --- 判断: LLM 是否想调用工具? ---
        if choice["finish_reason"] == "tool_calls" or "tool_calls" in message:
            logging.info("🛠️ Moka 决定使用工具...")

            # 1. 将 LLM 的“工具调用请求”加入历史消息
            messages.append(message)

            tool_calls = message.get("tool_calls", [])

            # 2. 执行所有请求的工具
            for tool_call in tool_calls:
                func_name = tool_call["function"]["name"]
                func_args_str = tool_call["function"]["arguments"]

                try:
                    func_args = json.loads(func_args_str)
                except:
                    func_args = {}

                logging.info(f"🔧 调用本地函数: {func_name} 参数: {func_args}")

                result_content = ""
                if func_name in AVAILABLE_FUNCTIONS:
                    function_to_call = AVAILABLE_FUNCTIONS[func_name]
                    # 运行本地 Python 函数
                    result_content = function_to_call(**func_args)
                else:
                    result_content = json.dumps({"error": "Function not found"})

                # 3. 将工具运行结果封装为 'tool' 类型的消息加入历史
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call["id"],
                    "content": result_content
                })

            # --- Round 2: 把结果发回给 LLM，生成最终回复 ---
            logging.info("🧠 Moka 正在根据结果生成回复 (Round 2)...")

            # 更新 payload 中的 messages (包含了 问 -> 想调工具 -> 工具结果)
            payload["messages"] = messages
            # 第二轮通常不需要再次传入 tools 定义，但为了保险可以保留，或者去掉以节省 token
            # payload.pop("tools")

            resp_2 = await loop.run_in_executor(None, lambda: requests.post(
                url, headers=headers, json=payload, verify=False, timeout=20,
                proxies={"http": None, "https": None}
            ))

            final_resp = resp_2.json()
            if "choices" in final_resp:
                return final_resp["choices"][0]["message"]["content"]
            else:
                return "工具调用后出错了。"

        else:
            # 不需要调用工具，直接返回文本
            return message["content"]

    except Exception as e:
        logging.error(f"LLM Error: {e}")
        return "大脑离家出走了，请检查网络或 Key。"


# === 3. TTS 部分 ===
async def call_doubao_tts(text, appid, token):
    if not token: return None
    url = "https://openspeech.bytedance.com/api/v1/tts"
    headers = {"Authorization": f"Bearer; {token}", "Content-Type": "application/json"}
    payload = {
        "app": {"appid": str(appid), "token": token, "cluster": "volcano_tts"},
        "user": {"uid": "moka_device"},
        "audio": {
            "voice_type": "BV001_streaming",
            "encoding": "wav",
            "speed_ratio": 1.0,
        },
        "request": {
            "reqid": str(uuid.uuid4()),
            "text": text,
            "operation": "query",
        }
    }
    try:
        loop = asyncio.get_running_loop()
        resp = await loop.run_in_executor(None, lambda: requests.post(url, headers=headers, json=payload, verify=False,
                                                                      timeout=10,
                                                                      proxies={"http": None, "https": None}))
        if resp.status_code == 200 and "data" in resp.json():
            audio_b64 = resp.json()["data"]
            return base64.b64decode(audio_b64)
        else:
            logging.error(f"TTS Error: {resp.text}")
            return None
    except Exception as e:
        logging.error(f"TTS Exception: {e}")
        return None


# === 4. 转码工具 (强制 16k 单声道) ===
def convert_wav_to_ogg_opus(wav_data):
    try:
        import subprocess
        with open("temp_tts.wav", "wb") as f:
            f.write(wav_data)

        # 🔴 关键配置：16000Hz, 单声道, Opus 编码
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "quiet",
            "-i", "temp_tts.wav",
            "-ar", "16000", "-ac", "1",
            "-c:a", "libopus", "-b:a", "32k", "-f", "opus",
            "temp_tts.opus"
        ], check=True)

        with open("temp_tts.opus", "rb") as f:
            return f.read()
    except Exception as e:
        logging.error(f"FFmpeg 转码失败: {e}")
        return None


# === 5. Opus 解码器 ===
OPUS_DECODER = opuslib.Decoder(16000, 1)


def decode_opus(frame_bytes):
    try:
        return OPUS_DECODER.decode(frame_bytes, 960)
    except:
        return b""


# === 主流程 ===
async def handle_connection(websocket):
    logging.info("Moka 已连接! (Phase 2 Ready)")
    # 发送 Hello
    await websocket.send(json.dumps({
        "type": "hello", "transport": "websocket",
        "audio_params": {"sample_rate": 16000, "channels": 1, "format": "opus"}
    }))

    pcm_buffer = bytearray()

    async for message in websocket:
        if isinstance(message, bytes):
            # 接收音频数据
            decoded = decode_opus(message)
            if decoded: pcm_buffer.extend(decoded)
        else:
            # 接收控制指令
            try:
                data = json.loads(message)
                if data.get("type") == "listen" and data.get("state") == "stop":
                    logging.info(f"🛑 录音结束。PCM 大小: {len(pcm_buffer)}")

                    # === 核心修改逻辑开始 ===

                    # 情况 1: 录音有效 (大于 0.5秒)
                    if len(pcm_buffer) > 8000:  # 改成 8000 (0.5秒) 体验更好，不用非要 1秒
                        logging.info("👂 正在识别...")

                        # 调用 ASR
                        user_text = await recognize_audio_ws(pcm_buffer, VOLC_APP_KEY, VOLC_ACCESS_TOKEN, VOLC_CLUSTER)

                        if user_text:
                            logging.info(f"✅ 用户说: {user_text}")

                            # 调用 LLM
                            reply_text = await call_doubao_llm(user_text)
                            logging.info(f"🤖 豆包回复: {reply_text}")

                            # 调用 TTS
                            wav_data = await call_doubao_tts(reply_text, VOLC_APP_KEY, VOLC_ACCESS_TOKEN)

                            if wav_data:
                                # 成功拿到音频，正常播放
                                opus_data = convert_wav_to_ogg_opus(wav_data)
                                if opus_data:
                                    duration = len(wav_data) / 32000
                                    await websocket.send(
                                        json.dumps({"type": "tts", "state": "sentence_start", "text": reply_text}))
                                    await websocket.send(opus_data)
                                    await asyncio.sleep(duration + 0.5)
                                    # 播放完毕，发送结束信号
                                    await websocket.send(json.dumps({"type": "tts", "state": "stop"}))
                                    logging.info("✅ 交互完成")
                                else:
                                    # 转码失败，也要结束
                                    logging.error("转码失败")
                                    await websocket.send(json.dumps({"type": "tts", "state": "stop"}))
                            else:
                                # TTS 失败，也要结束
                                logging.error("TTS 失败")
                                await websocket.send(json.dumps({"type": "tts", "state": "stop"}))

                        else:
                            # 情况 2: ASR 没识别出文字 (比如只是噪音)
                            logging.warning("⚠️ 未识别到文字 (可能是噪音或说话太轻)")
                            # 关键！必须告诉 ESP32 结束，否则它会卡死
                            await websocket.send(json.dumps({"type": "tts", "state": "stop"}))

                    else:
                        # 情况 3: 录音太短 (误触)
                        logging.info(f"⚠️ 录音太短，忽略 (Size: {len(pcm_buffer)})")
                        # 关键！必须告诉 ESP32 结束
                        await websocket.send(json.dumps({"type": "tts", "state": "stop"}))

                    # === 核心修改逻辑结束 ===

                    # 清空缓冲区，准备下一次
                    pcm_buffer = bytearray()

            except Exception as e:
                logging.error(f"Error: {e}")
                # 出错时也要尝试释放 ESP32
                await websocket.send(json.dumps({"type": "tts", "state": "stop"}))


async def main():
    logging.info("启动 Moka 智能助手服务端 (Port 8000)...")
    async with websockets.serve(handle_connection, "0.0.0.0", 8000):
        await asyncio.Future()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass