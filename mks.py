import random
import re


def parse_questions(text):
    questions = []

    # 1. 首先，清理掉 `回答正确参考答案` 这种干扰项，只保留 `参考答案`。
    text = re.sub(r'回答正确参考答案', '参考答案', text)

    # 2. 尝试用“参考答案”作为分割点来获取问题块。
    question_blocks = []
    current_block_start = 0

    # 查找所有“参考答案”的位置
    for m in re.finditer(r'参考答案\s*([A-Z\.\u4e00-\u9fa5]+)\s*', text, re.DOTALL):
        block_end = m.end()
        question_blocks.append(text[current_block_start:block_end])
        current_block_start = block_end

    # 处理最后一个块（如果文件不是以“参考答案”结尾）
    if current_block_start < len(text):
        last_block = text[current_block_start:].strip()
        if last_block:
            question_blocks.append(last_block)

    print(f"找到 {len(question_blocks)} 个问题块。开始处理每个块...")

    # 对每个问题块进行详细解析
    for i, block_text in enumerate(question_blocks):
        # 初始化所有局部变量，确保它们在使用前被定义
        full_header = ""
        q_type_val = "未知类型"
        difficulty_val = "未知"
        final_question_text = ""
        options = []  # 确保 options 列表在每次循环开始时都被初始化
        parsed_answer = None

        # 尝试匹配块的开头，因为它可能是 ``
        source_tag_match = re.match(r'\\s*\n', block_text)
        if source_tag_match:
            block_text_cleaned = block_text[source_tag_match.end():].strip()
        else:
            block_text_cleaned = block_text.strip()

        # 尝试匹配题号和类型，这是问题的标准开头
        header_match = re.match(r'(\d+\.\s*(单选题|多选题|判断题)(?:（.*?）难度：(\S+))?)', block_text_cleaned)

        content_after_header = block_text_cleaned

        if header_match:
            full_header = header_match.group(1).strip()
            q_type_val = header_match.group(2).strip() if header_match.group(2) else "未知类型"
            difficulty_val = header_match.group(3).strip() if header_match.group(3) else "未知"
            content_after_header = block_text_cleaned[header_match.end():].strip()

        # 提取答案（在 `block_text` 的末尾）
        answer_match = re.search(r'参考答案\s*([A-Z\.\u4e00-\u9fa5]+)$', block_text, re.DOTALL)
        parsed_answer = answer_match.group(1).strip() if answer_match else None

        # 移除答案部分，剩下问题和选项
        if answer_match:
            content_without_answer = content_after_header[:answer_match.start(0) - (
                        len(block_text_cleaned) - len(content_after_header))].strip()
            content_without_answer = block_text_cleaned[:answer_match.start()].strip()
        else:
            content_without_answer = content_after_header

        # 现在 content_without_answer 包含了问题文本和选项

        question_text_lines = []
        current_option_lines = []
        in_options_section = False

        lines_to_process = content_without_answer.split('\n')

        is_judgment_question = (q_type_val == '判断题' or (
                    parsed_answer in ['对', '错'] and not re.search(r'^[A-D]\.', content_without_answer)))

        for line in lines_to_process:
            stripped_line = line.strip()
            if not stripped_line:
                continue  # 忽略空行

            # 对于判断题，如果遇到“对错”行，则标记为选项区开始
            if is_judgment_question and stripped_line in ['对错', '对', '错'] and not in_options_section:
                in_options_section = True
                if current_option_lines:
                    options.append(" ".join(current_option_lines).strip())
                    current_option_lines = []
                continue

            # 对于 A. B. C. D. 选项
            if re.match(r'^[A-D]\.', stripped_line):
                if not in_options_section:
                    in_options_section = True

                if current_option_lines:
                    options.append(" ".join(current_option_lines).strip())
                current_option_lines = [stripped_line]
            elif in_options_section:
                current_option_lines.append(stripped_line)
            else:
                question_text_lines.append(stripped_line)

        # 添加循环结束后可能还未添加的最后一个选项
        if current_option_lines:
            options.append(" ".join(current_option_lines).strip())

        # 最终的问题文本
        final_question_text = "\n".join(question_text_lines).strip()

        if is_judgment_question and not options:
            if parsed_answer in ['对', '错', '对错']:
                options = ['对', '错']

        questions.append({
            'type': q_type_val,
            'difficulty': difficulty_val,
            'question': final_question_text,
            'options': options,
            'answer': parsed_answer
        })
    print("所有匹配项处理完毕。")
    return questions


def ask_question(q):
    print("\n问题：" + q['question'])

    if q['type'] == '判断题':
        print("（请选择：对/错）")
    elif q['options']:
        for option in q['options']:
            print(option)
    else:
        print("（无选项，请根据问题作答）")

    user_answer = input("请输入你的答案（A/B/C/D/对/错）: ").strip().upper()

    correct_answer = q['answer'].strip().upper() if q['answer'] else None

    if user_answer == correct_answer:
        print("✅ 正确！")
    else:
        print(f"❌ 错误！正确答案是：{correct_answer or '未知'}")


def main():
    try:
        with open('questions.txt', 'r', encoding='utf-8') as f:
            text = f.read()
            print("文件读取成功，开始解析问题...")
            questions = parse_questions(text)
            print(f"解析到 {len(questions)} 个问题。")

        # 核心修改：移除询问是否继续的逻辑
        while True:
            if not questions:
                print("没有可回答的问题。")
                break
            q = random.choice(questions)
            ask_question(q)
            # 移除了询问用户是否继续答题的代码
            # 程序将自动进入下一题，直到被手动停止

    except FileNotFoundError:
        print("文件未找到，请确保文件路径正确。")
    except Exception as e:
        print(f"发生错误：{e}")


if __name__ == "__main__":
    main()