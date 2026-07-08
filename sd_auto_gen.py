import os
import socket
import json
import urllib.request
import urllib.error
import base64
import io
import random

try:
    from PIL import Image
except ImportError:
    Image = None

# ==========配置区，小白只改这里==========
# SD本地接口地址，不要修改
SD_URL = "http://127.0.0.1:7860/sdapi/v1/txt2img"
# 图片输出文件夹，默认使用脚本同目录下的 ai_output 文件夹
SAVE_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "ai_output"))
# UDP端口，和人体追踪程序统一5055
UDP_IP = "127.0.0.1"
UDP_PORT = 5055
# 异兽词库
beast_list = ["white ze","nine tailed fox","ying dragon","lu shu","taotie"]
# 三张山水关键词
mountain_list = ["kunlun mountain ink wash","east sea misty landscape","ancient desert mountain"]
# =======================================

# 固定正反提示词
POS_PROMPT = "ming jiang yinggao shanhaijing woodblock print, {}, minimalist oriental line art, xuan paper texture, low saturation, ancient book pattern, 8k, ultra detailed, ink wash"
NEG_PROMPT = "cartoon, anime, 3d render, bright plastic color, deformed, blurry, ugly, text, watermark"

# 创建输出目录
os.makedirs(SAVE_PATH, exist_ok=True)

# UDP监听
try:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((UDP_IP, UDP_PORT))
except OSError as e:
    print(f"启动UDP监听失败：{e}")
    raise

print("SD自动生成监听启动，等待手势信号...")

# 记录当前山水序号
scene_idx = 0

def generate_img(word, save_name):
    payload = {
        "prompt": POS_PROMPT.format(word),
        "negative_prompt": NEG_PROMPT,
        "width": 768,
        "height": 768,
        "steps": 20,
        "cfg_scale": 7
    }

    try:
        req = urllib.request.Request(
            SD_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=60) as res:
            data = json.load(res)
    except urllib.error.URLError as e:
        print(f"调用 SD 接口失败：{e}")
        return
    except ValueError as e:
        print(f"解析 SD 返回结果失败：{e}")
        return

    try:
        img_b64 = data["images"][0]
    except (KeyError, IndexError, TypeError):
        print("SD 接口返回中没有有效图片")
        return

    if Image is None:
        print("未安装 Pillow，请先执行：pip install pillow")
        return

    try:
        img_byte = base64.b64decode(img_b64)
        img = Image.open(io.BytesIO(img_byte)).convert("RGBA")
    except Exception as e:
        print(f"处理图片失败：{e}")
        return

    output_path = os.path.join(SAVE_PATH, f"{save_name}.png")
    img.save(output_path)
    print(f"图片已生成：{os.path.basename(output_path)}")

while True:
    try:
        data, addr = sock.recvfrom(4096)
        msg = json.loads(data.decode())
        sig = msg.get("signal", {})
    except (UnicodeDecodeError, json.JSONDecodeError, ConnectionResetError) as e:
        print(f"收到无效 UDP 消息：{e}")
        continue

    if not isinstance(sig, dict):
        print("收到的信号格式不正确")
        continue

    # 1.双手画圈：生成异兽 beast.png
    if sig.get("gen_beast", False):
        beast_word = random.choice(beast_list)
        generate_img(beast_word, "beast")

    # 2.双手上下滑动：切换山水，生成对应三张图
    if sig.get("switch_scene", False):
        scene_idx = (scene_idx + 1) % 3
        mountain_word = mountain_list[scene_idx]
        generate_img(mountain_word, ["kunlun", "sea", "desert"][scene_idx])