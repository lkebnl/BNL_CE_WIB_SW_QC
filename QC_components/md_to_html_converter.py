#!/usr/bin/env python3
"""
Markdown to HTML Converter for FEMB QC Reports
将 Markdown 格式的测试报告转换为专业科研风格的 HTML 报告
"""

import os
import sys
import glob
import re


def get_html_template(title, content):
    """生成完整的 HTML 文档，包含专业科研风格的 CSS"""
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>
        /* 工程报告风格样式 */
        * {{ box-sizing: border-box; }}
        body {{
            font-family: 'Segoe UI', 'Helvetica Neue', Arial, sans-serif;
            font-size: 14px;
            line-height: 1.5;
            color: #1f2328;
            background-color: #eef0f2;
            margin: 0;
            padding: 24px 16px;
        }}
        .container {{
            max-width: 1280px;
            margin: 0 auto;
            background-color: #fff;
            padding: 32px 40px;
            border: 1px solid #d0d7de;
        }}
        h1 {{
            font-size: 1.6em;
            font-weight: 700;
            margin: 0 0 16px;
            padding-bottom: 10px;
            border-bottom: 3px solid #1f2328;
        }}
        h2 {{
            font-size: 1.3em;
            font-weight: 700;
            margin: 32px 0 12px;
            padding: 6px 10px;
            background-color: #f3f4f6;
            border-left: 5px solid #1f2328;
        }}
        h3 {{
            font-size: 1.1em;
            font-weight: 700;
            margin: 24px 0 8px;
            padding-bottom: 4px;
            border-bottom: 1px solid #d0d7de;
        }}
        h4 {{ font-size: 1em; font-weight: 700; margin: 16px 0 6px; }}
        p {{ margin: 8px 0; }}
        hr {{ border: none; border-top: 1px solid #d0d7de; margin: 24px 0; }}

        /* 表格: 紧凑、细线、表头浅灰 */
        table {{
            border-collapse: collapse;
            margin: 10px 0 16px;
            font-size: 0.95em;
            font-variant-numeric: tabular-nums;
        }}
        th, td {{
            border: 1px solid #c9d1d9;
            padding: 4px 10px;
            text-align: left;
            vertical-align: top;
        }}
        thead th {{ background-color: #e9ecef; font-weight: 700; }}
        tbody tr:nth-child(even) {{ background-color: #fafbfc; }}

        /* 图片与图注 */
        img {{ max-width: 100%; margin: 8px 0; border: 1px solid #e1e4e8; background: #fff; }}
        img:not([height]) {{ height: auto; }}
        p > em:only-child {{ color: #57606a; font-size: 0.92em; }}

        /* 警告 / 问题列表 */
        blockquote {{
            margin: 10px 0;
            padding: 8px 14px;
            background-color: #fff8c5;
            border-left: 4px solid #9a6700;
        }}

        details {{ margin: 12px 0; padding: 6px 12px; border: 1px solid #d0d7de; }}
        summary {{ cursor: pointer; font-weight: 700; padding: 4px 0; }}

        a {{ color: #0969da; text-decoration: none; }}
        a:hover {{ text-decoration: underline; }}
        sub {{ color: #57606a; }}
        ul, ol {{ margin: 8px 0 8px 24px; }}
        code {{
            background-color: #f3f4f6;
            padding: 1px 5px;
            border-radius: 3px;
            font-family: Consolas, 'Courier New', monospace;
            font-size: 0.9em;
        }}

        @media print {{
            body {{ background: #fff; padding: 0; font-size: 11px; }}
            .container {{ border: none; padding: 0; max-width: none; }}
            h2 {{ page-break-after: avoid; }}
            img, table {{ page-break-inside: avoid; }}
            details {{ border: none; padding: 0; }}
            @page {{ margin: 1.5cm; }}
        }}
    </style>
</head>
<body>
<div class="container">
{content}
</div>
</body>
</html>
'''


def markdown_to_html(md_content):
    """
    Markdown 到 HTML 转换
    优先使用 python-markdown (支持表格、#### 标题、<details> 内的 Markdown)，
    未安装时退回到下面的简单正则转换
    """
    try:
        import markdown
    except ImportError:
        return _simple_markdown_to_html(md_content)
    # <details>/<div> 内的内容默认不解析，加 markdown="1" 让 md_in_html 处理
    md_content = re.sub(r'<(details|div)(?![^>]*markdown=)([^>]*)>', r'<\1 markdown="1"\2>', md_content)
    return markdown.markdown(md_content, extensions=['tables', 'md_in_html'])


def _simple_markdown_to_html(md_content):
    """
    简单的 Markdown 到 HTML 转换
    处理常见的 Markdown 语法
    """
    html = md_content

    # 转换标题 (必须先处理长的，再处理短的)
    html = re.sub(r'^#### (.+)$', r'<h4>\1</h4>', html, flags=re.MULTILINE)
    html = re.sub(r'^### (.+)$', r'<h3>\1</h3>', html, flags=re.MULTILINE)
    html = re.sub(r'^## (.+)$', r'<h2>\1</h2>', html, flags=re.MULTILINE)
    html = re.sub(r'^# (.+)$', r'<h1>\1</h1>', html, flags=re.MULTILINE)

    # 转换水平线
    html = re.sub(r'^---+$', r'<hr>', html, flags=re.MULTILINE)
    html = re.sub(r'^___ +$', r'<hr>', html, flags=re.MULTILINE)

    # 转换图片 ![alt](src)
    html = re.sub(r'!\[([^\]]*)\]\(([^\)]+)\)', r'<img src="\2" alt="\1">', html)

    # 转换链接 [text](url)
    html = re.sub(r'\[([^\]]+)\]\(([^\)]+)\)', r'<a href="\2">\1</a>', html)

    # 转换粗体 **text** 或 __text__
    html = re.sub(r'\*\*([^\*]+)\*\*', r'<strong>\1</strong>', html)
    html = re.sub(r'(?<!\w)__([^_\n]+)__(?!\w)', r'<strong>\1</strong>', html)

    # 转换斜体 *text* 或 _text_
    html = re.sub(r'\*([^\*]+)\*', r'<em>\1</em>', html)
    html = re.sub(r'(?<!\w)_([^_\n]+)_(?!\w)', r'<em>\1</em>', html)

    # 转换代码 `code`
    html = re.sub(r'`([^`]+)`', r'<code>\1</code>', html)

    # 转换段落 (连续的非空行)
    lines = html.split('\n')
    in_paragraph = False
    result_lines = []

    for i, line in enumerate(lines):
        stripped = line.strip()

        # 跳过已经是 HTML 标签的行
        if stripped.startswith('<h') or stripped.startswith('<hr') or \
           stripped.startswith('<img') or stripped.startswith('<table') or \
           stripped.startswith('</table') or stripped.startswith('<div'):
            if in_paragraph:
                result_lines.append('</p>')
                in_paragraph = False
            result_lines.append(line)
        elif stripped == '':
            if in_paragraph:
                result_lines.append('</p>')
                in_paragraph = False
            result_lines.append(line)
        else:
            if not in_paragraph and not stripped.startswith('|'):  # 不包裹表格
                result_lines.append('<p>')
                in_paragraph = True
            result_lines.append(line)

    if in_paragraph:
        result_lines.append('</p>')

    html = '\n'.join(result_lines)

    return html


def convert_md_to_html(md_file, output_file=None):
    """
    转换单个 Markdown 文件为 HTML

    Args:
        md_file: Markdown 文件路径
        output_file: 输出 HTML 文件路径 (如果为 None，则自动生成)

    Returns:
        输出文件路径
    """
    # 读取 Markdown 文件
    with open(md_file, 'r', encoding='utf-8') as f:
        md_content = f.read()

    # 提取标题 (第一个 # 标题)
    title_match = re.search(r'^#\s+(.+)$', md_content, re.MULTILINE)
    title = title_match.group(1) if title_match else "FEMB QC Test Report"

    # 转换 Markdown 到 HTML
    html_content = markdown_to_html(md_content)

    # 生成完整的 HTML 文档
    full_html = get_html_template(title, html_content)

    # 确定输出文件名
    if output_file is None:
        output_file = os.path.splitext(md_file)[0] + '.html'

    # 写入 HTML 文件
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(full_html)

    print(f"✓ 已转换: {md_file} → {output_file}")
    return output_file


def batch_convert(directory='.', pattern='report_FEMB_*.md'):
    """
    批量转换目录中的 Markdown 文件

    Args:
        directory: 要搜索的目录
        pattern: 文件匹配模式

    Returns:
        转换的文件数量
    """
    search_pattern = os.path.join(directory, pattern)
    md_files = glob.glob(search_pattern)

    if not md_files:
        print(f"未找到匹配的文件: {search_pattern}")
        return 0

    print(f"找到 {len(md_files)} 个 Markdown 文件")
    print("=" * 60)

    converted_count = 0
    for md_file in md_files:
        try:
            convert_md_to_html(md_file)
            converted_count += 1
        except Exception as e:
            print(f"✗ 转换失败: {md_file}")
            print(f"  错误: {e}")

    print("=" * 60)
    print(f"转换完成: {converted_count}/{len(md_files)} 个文件")

    return converted_count


def main():
    """主函数"""
    if len(sys.argv) > 1:
        # 如果提供了参数，转换指定文件或目录
        arg = sys.argv[1]
        if os.path.isfile(arg):
            convert_md_to_html(arg)
        elif os.path.isdir(arg):
            batch_convert(arg)
        else:
            print(f"错误: 文件或目录不存在: {arg}")
            sys.exit(1)
    else:
        # 否则转换当前目录的所有报告文件
        batch_convert('.')


if __name__ == '__main__':
    main()
