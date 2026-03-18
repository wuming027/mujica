from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os
import sys
import uvicorn
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from pathlib import Path
import asyncio

# 获取项目根目录
BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

# 将项目根目录添加到 sys.path，以便可以导入 src 包
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.model import generate_response_stream, generate_response
from src.scripts import get_divination_prompt, get_tarot_prompt, clean_tarot_response
import re

app = FastAPI()

class Prompt(BaseModel):
    prompt: str
    enable_thinking: bool = True
    divination_type: str = "zhouyi"  # "zhouyi" or "tarot"
    stream: bool = True # 新增字段，用于控制是否流式输出

@app.get("/")
async def read_index():
    # 只返回HTML，不挂载静态文件
    html_path = FRONTEND_DIR / "mujica.html"
    if not html_path.exists():
        raise HTTPException(status_code=404, detail=f"HTML file not found at {html_path}")
    return FileResponse(html_path)

# 单独挂载静态文件到/static路径（避免冲突）
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

@app.post("/api/generate")
async def generate(prompt: Prompt):
    if not prompt.prompt:
        raise HTTPException(status_code=400, detail="Prompt is required")

    if prompt.divination_type == 'tarot':
        divination_prompt = get_tarot_prompt(prompt.prompt)
    else:
        divination_prompt = get_divination_prompt(prompt.prompt)

    # 根据 stream 参数决定是否使用流式输出
    if not prompt.stream:
        try:
            result = generate_response(
                prompt=divination_prompt,
                enable_thinking=prompt.enable_thinking,
                max_new_tokens=2048,
                temperature=0.7,
                do_sample=True,
                system_prompt_name=None,
            )
            if prompt.divination_type == 'tarot' and result.get('content'):
                result['content'] = clean_tarot_response(result['content'])
            return result
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    # --- 流式输出逻辑 ---
    async def stream_generator():
        full_response = ""
        try:
            # generate_response_stream 是一个生成器
            response_generator = generate_response_stream(
                prompt=divination_prompt,
                enable_thinking=prompt.enable_thinking,
                max_new_tokens=2048,
                temperature=0.7,
                do_sample=True,
                system_prompt_name=None,
            )
            
            for chunk in response_generator:
                full_response += chunk
                yield chunk
                await asyncio.sleep(0.01) # 短暂休眠以允许其他任务运行

        except Exception as e:
            error_message = f"Error: {str(e)}"
            print(f"Streaming Error: {error_message}") # 在服务器端记录日志
            yield error_message
        
        # 注意：对于流式塔罗牌，清理逻辑变得复杂。
        # 一个简单的方案是在客户端完成清理。
        # 这里我们不在流中进行后处理，以保持流的纯净。

    return StreamingResponse(stream_generator(), media_type="text/plain")


if __name__ == '__main__':
    # Pass the application as an import string to enable auto-reload
    uvicorn.run("server:app", host="127.0.0.1", port=8000, reload=True)