import os
from pathlib import Path
from threading import Thread
from transformers import AutoModelForCausalLM, AutoTokenizer, TextIteratorStreamer

# 模型相关：只负责加载和推理，不做 HTTP/前端逻辑

BASE_DIR = Path(__file__).resolve().parent
PROMPTS_DIR = BASE_DIR / "prompts"
DEFAULT_MODEL_DIR = BASE_DIR / "Qwen3-0.6B"
MODEL_PATH = os.getenv("MODEL_PATH", str(DEFAULT_MODEL_DIR))

print(f"Loading model from {MODEL_PATH}...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
model = AutoModelForCausalLM.from_pretrained(
    MODEL_PATH,
    torch_dtype="auto",
    device_map="auto",
)

# detect think token id in a more robust way
think_token_id = None
vocab = tokenizer.get_vocab()
for candidate in [" Creed", "Hui", "think"]:
    if candidate in vocab:
        think_token_id = vocab[candidate]
        break
if think_token_id is None:
    think_token_id = 151668


def load_prompt_text(name: str) -> str:
    """从 src/prompts 目录加载指定名称的 txt 提示词.

    例如 name="chat" 会读取 prompts/chat.txt。
    """

    path = PROMPTS_DIR / f"{name}.txt"
    if not path.exists():
        raise FileNotFoundError(f"Prompt file not found: {path}")
    return path.read_text(encoding="utf-8")


def generate_response_stream(
    prompt: str,
    enable_thinking: bool = True,
    max_new_tokens: int = 512,
    temperature: float = 0.7,
    do_sample: bool = True,
    system_prompt_name: str | None = None,
    system_prompt_content: str | None = None,
):
    """对单轮用户输入进行推理，返回一个生成器，流式输出 content。"""

    if not prompt:
        raise ValueError("Prompt is required")

    system_prompt = None
    if system_prompt_content:
        system_prompt = system_prompt_content
    elif system_prompt_name:
        system_prompt = load_prompt_text(system_prompt_name)

    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})
    text = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=enable_thinking,
    )
    model_inputs = tokenizer([text], return_tensors="pt").to(model.device)
    
    streamer = TextIteratorStreamer(tokenizer, skip_prompt=True, skip_special_tokens=True)

    generation_kwargs = dict(
        **model_inputs,
        streamer=streamer,
        max_new_tokens=max_new_tokens,
        temperature=temperature,
        do_sample=do_sample,
    )
    
    thread = Thread(target=model.generate, kwargs=generation_kwargs)
    thread.start()

    # 流式输出，并手动处理 "thinking" 部分
    thinking_content_printed = False
    buffer = ""
    for new_text in streamer:
        buffer += new_text
        # 使用 "think" token 的字符串形式来分割
        # 注意：这里可能需要根据实际情况微调分隔符
        think_separator = "翙" 
        if not thinking_content_printed and think_separator in buffer:
            parts = buffer.split(think_separator, 1)
            thinking_content = parts[0]
            # 服务器端可以打印思考过程，但不会发送给客户端
            print(f"Thinking: {thinking_content.strip()}")
            buffer = parts[1]
            thinking_content_printed = True
        
        if thinking_content_printed:
            yield buffer
            buffer = ""
    
    if buffer: # 输出剩余部分
        yield buffer


def generate_response(
    prompt: str,
    enable_thinking: bool = True,
    max_new_tokens: int = 512,
    temperature: float = 0.7,
    do_sample: bool = True,
    system_prompt_name: str | None = None,
    system_prompt_content: str | None = None,
):
    """对单轮用户输入进行推理，返回一个生成器，流式输出 content。"""

    if not prompt:
        raise ValueError("Prompt is required")

    system_prompt = None
    if system_prompt_content:
        system_prompt = system_prompt_content
    elif system_prompt_name:
        system_prompt = load_prompt_text(system_prompt_name)

    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})
    text = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=enable_thinking,
    )
    model_inputs = tokenizer([text], return_tensors="pt").to(model.device)
    
    streamer = TextIteratorStreamer(tokenizer, skip_prompt=True, skip_special_tokens=True)

    generation_kwargs = dict(
        **model_inputs,
        streamer=streamer,
        max_new_tokens=max_new_tokens,
        temperature=temperature,
        do_sample=do_sample,
    )
    
    thread = Thread(target=model.generate, kwargs=generation_kwargs)
    thread.start()

    # 流式输出，并手动处理 "thinking" 部分
    thinking_content_printed = False
    buffer = ""
    for new_text in streamer:
        buffer += new_text
        # 使用 "think" token 的字符串形式来分割
        # 注意：这里可能需要根据实际情况微调分隔符
        think_separator = "翙" 
        if not thinking_content_printed and think_separator in buffer:
            parts = buffer.split(think_separator, 1)
            thinking_content = parts[0]
            # 服务器端可以打印思考过程，但不会发送给客户端
            print(f"Thinking: {thinking_content.strip()}")
            buffer = parts[1]
            thinking_content_printed = True
        
        if thinking_content_printed:
            yield buffer
            buffer = ""
    
    if buffer: # 输出剩余部分
        yield buffer
