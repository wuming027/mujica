import random
import re

# 64卦的卦名、卦辞、爻辞等信息
from .zhouyi_const import GUA_DATA
from .tarot_const import TAROT_DATA

def tarot_divination():
    """
    进行塔罗牌占卜（时间之流牌阵：过去、现在、未来）。
    随机抽取3张牌，并随机决定正逆位。
    """
    # 随机抽取3张不重复的牌
    selected_cards = random.sample(TAROT_DATA, 3)
    result = []
    
    positions = ["过去", "现在", "未来"]
    
    for i, card in enumerate(selected_cards):
        is_upright = random.choice([True, False])
        position_name = positions[i]
        
        card_info = {
            "name": card["name"],
            "name_en": card["name"].split('(')[-1].strip(')'), # Extract English name if needed
            "position": position_name,
            "is_upright": is_upright,
            "orientation": "正位" if is_upright else "逆位",
            "meaning": card["meaning_up"] if is_upright else card["meaning_rev"]
        }
        result.append(card_info)
        
    return result

def da_yan_zhi_shu():
    """
    使用大衍之数进行占卜，返回本卦、变卦的卦象和爻辞信息。
    """
    lines = []
    changing_lines_indices = []

    for i in range(6):
        # 第一次变换
        n = 49
        n -= 1  # 衍一
        left = random.randint(1, n - 1)
        right = n - left
        
        rem_right = right % 4
        if rem_right == 0:
            rem_right = 4
        
        rem_left = left % 4
        if rem_left == 0:
            rem_left = 4
            
        first_rem = 1 + rem_right + rem_left

        # 第二次变换
        n = 49 - first_rem
        left = random.randint(1, n - 1)
        right = n - left

        rem_right = right % 4
        if rem_right == 0:
            rem_right = 4

        rem_left = left % 4
        if rem_left == 0:
            rem_left = 4
            
        second_rem = 1 + rem_right + rem_left

        # 第三次变换
        n = 49 - first_rem - second_rem
        left = random.randint(1, n - 1)
        right = n - left

        rem_right = right % 4
        if rem_right == 0:
            rem_right = 4
            
        rem_left = left % 4
        if rem_left == 0:
            rem_left = 4

        third_rem = 1 + rem_right + rem_left
        
        line_val = (49 - first_rem - second_rem - third_rem) // 4
        lines.append(line_val)

        if line_val == 6: # 老阴
            changing_lines_indices.append(i)
        elif line_val == 9: # 老阳
            changing_lines_indices.append(i)

    # 确定本卦
    original_lines = []
    for l in lines:
        if l in [7, 9]: # 少阳、老阳 -> 阳爻
            original_lines.append(1)
        else: # 少阴、老阴 -> 阴爻
            original_lines.append(0)
    
    original_hex_key = "".join(map(str, original_lines))
    original_hex_info = GUA_DATA[original_hex_key]

    # 确定变卦
    if not changing_lines_indices:
        changed_hex_info = None
        changing_lines_details = []
    else:
        changed_lines = list(original_lines)
        changing_lines_details = []
        for i in changing_lines_indices:
            changed_lines[i] = 1 - changed_lines[i] # 阴阳互变
            line_text = original_hex_info['lines'][i]
            changing_lines_details.append(f"第{i+1}爻（{line_text}）")

        changed_hex_key = "".join(map(str, changed_lines))
        changed_hex_info = GUA_DATA[changed_hex_key]

    return {
        "original_hex": original_hex_info,
        "changed_hex": changed_hex_info,
        "changing_lines": changing_lines_details
    }

from pathlib import Path

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"

def load_prompt_template(name: str) -> str:
    path = PROMPTS_DIR / f"{name}.txt"
    if not path.exists():
        raise FileNotFoundError(f"Prompt file not found: {path}")
    return path.read_text(encoding="utf-8")


try:
    import emoji
except ImportError:
    emoji = None

def get_divination_prompt(question: str) -> str:
    """
    生成包含占卜问题和卦象信息的完整提示词。
    """
    result = da_yan_zhi_shu()
    original = result['original_hex']
    changed = result['changed_hex']
    changing_lines = result['changing_lines']

    # 准备填充数据
    try:
        template = load_prompt_template("zhouyi")
        if emoji:
            template = emoji.emojize(template, language='alias')
    except Exception as e:
        # Fallback if template loading fails (e.g. strict environment), though it shouldn't
        return f"Error loading template: {e}"

    # 变卦部分
    changed_hex_section = ""
    if changed:
        section = f":down_arrow:\n变卦：{changed['symbol']} {changed['name']}卦"
        if emoji:
            section = emoji.emojize(section, language='alias')
        changed_hex_section = section
    
    # 动爻部分
    changing_lines_section = ""
    if changing_lines:
        changing_lines_section = "\n".join(changing_lines)
    else:
        changing_lines_section = "无动爻"

    # 替换占位符
    prompt = template.replace("{{question}}", question)

    prompt = prompt.replace("{{original_hex_symbol}}", original['symbol'])
    prompt = prompt.replace("{{original_hex_name}}", original['name'])
    prompt = prompt.replace("{{changed_hex_section}}", changed_hex_section)
    prompt = prompt.replace("{{original_decision}}", original['decision'])
    prompt = prompt.replace("{{changing_lines_section}}", changing_lines_section)

    return prompt

def get_tarot_prompt(question: str) -> str:
    """
    生成包含塔罗牌占卜信息的提示词。
    """
    result = tarot_divination()
    
    # 准备填充数据
    try:
        template = load_prompt_template("tarot")
        if emoji:
            template = emoji.emojize(template, language='alias')
    except Exception as e:
        return f"Error loading template: {e}"

    # 替换占位符
    prompt = template.replace("{{question}}", question)

    # Card 1: Past
    card1 = result[0]
    prompt = prompt.replace("{{card1_name}}", card1['name'])
    prompt = prompt.replace("{{card1_pos}}", card1['orientation'])
    prompt = prompt.replace("{{card1_meaning}}", card1['meaning'])

    # Card 2: Present
    card2 = result[1]
    prompt = prompt.replace("{{card2_name}}", card2['name'])
    prompt = prompt.replace("{{card2_pos}}", card2['orientation'])
    prompt = prompt.replace("{{card2_meaning}}", card2['meaning'])

    # Card 3: Future
    card3 = result[2]
    prompt = prompt.replace("{{card3_name}}", card3['name'])
    prompt = prompt.replace("{{card3_pos}}", card3['orientation'])
    prompt = prompt.replace("{{card3_meaning}}", card3['meaning'])

    return prompt

def clean_tarot_response(text: str) -> str:
    """
    清洗塔罗牌生成的回复，添加Emoji并优化排版。
    """
    # 1. Remove horizontal rules
    text = re.sub(r'\n\s*---\s*\n', '\n', text)
    
    # 2. Normalize headers: Convert ### **Title** or ### Title to 【Title】
    # Using regex to capture title content
    def header_replacer(match):
        title = match.group(1).strip()
        # Remove markdown bolding if present inside the capture
        title = title.replace('**', '')
        return f'\n\n【{title}】'

    text = re.sub(r'###\s+(.*)', header_replacer, text)

    # 3. Add emojis to specific section headers if missing
    # Past
    text = re.sub(r'【(.*过去.*)】', r'【:rewind: \1】', text)
    # Present
    text = re.sub(r'【(.*现在.*)】', r'【:play_button: \1】', text)
    # Future
    text = re.sub(r'【(.*未来.*)】', r'【:fast_forward: \1】', text)
    # Advice/Summary
    text = re.sub(r'【(.*建议.*)】', r'【:light_bulb: \1】', text)

    # 4. Reduce multiple newlines to max two
    text = re.sub(r'\n{3,}', '\n\n', text)
    
    if emoji:
        text = emoji.emojize(text, language='alias')

    return text.strip()
