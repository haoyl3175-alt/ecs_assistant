"""知识库文档加载器：解析 knowledge_base/ 下的 .docx 政策文件。"""  # 模块级文档字符串，说明本模块的功能

from __future__ import annotations  # 启用延迟注解求值，允许使用未来类型的注解语法

import logging  # 导入日志模块，用于记录运行时信息
import os  # 导入操作系统模块（当前未直接使用，保留兼容性）
from dataclasses import dataclass, field  # 导入数据类装饰器和字段默认值工具
from pathlib import Path  # 导入路径操作类，用于处理文件路径
from typing import Iterator  # 导入迭代器类型注解（当前未直接使用）

from docx import Document  # 导入 python-docx 的 Document 类，用于解析 .docx 文件

logger = logging.getLogger(__name__)  # 创建当前模块的日志记录器

_KB_ROOT = Path(__file__).resolve().parent.parent.parent.parent / "knowledge_base"  # 计算知识库根目录的绝对路径（项目根下的 knowledge_base 文件夹）


@dataclass  # 装饰器：将类转换为数据类，自动生成 __init__、__repr__ 等方法
class KnowledgeDoc:  # 定义知识库文档的数据结构类
    """表示一份解析后的知识库文档及其元数据。"""  # 类的文档字符串

    file_name: str  # 源文件名字段
    """源文件名，如 '退换货政策.docx'"""  # 字段的文档字符串

    category: str  # 文档分类字段
    """文档分类，自动从文件名提取（去掉 '.docx' 后缀）"""  # 字段的文档字符串

    title: str  # 文档标题字段
    """文档标题（取自 .docx 第一段或文件名）"""  # 字段的文档字符串

    chapters: list[dict] = field(default_factory=list)  # 章节列表字段，默认为空列表
    """章节列表，每项格式: {"heading": str, "content": str}"""  # 字段的文档字符串


def get_knowledge_base_files() -> list[Path]:  # 定义获取知识库文件列表的函数
    """获取 knowledge_base/ 目录下所有 .docx 文件列表。"""  # 函数文档字符串
    if not _KB_ROOT.exists():  # 如果知识库目录不存在
        logger.warning("知识库目录不存在: %s", _KB_ROOT)  # 记录警告日志
        return []  # 返回空列表
    return sorted(_KB_ROOT.glob("*.docx"))  # 返回所有 .docx 文件的排序列表


def parse_docx(file_path: Path) -> KnowledgeDoc | None:  # 定义解析单个 .docx 文件的函数
    """解析单个 .docx 文件，返回结构化的 KnowledgeDoc。

    文档结构约定:
      - 首段（Title 样式）→ 文档标题
      - Heading 1 样式 → 章节标题
      - Normal 样式 → 章节正文
    """  # 函数文档字符串，说明解析规则
    try:  # 尝试执行以下代码
        doc = Document(str(file_path))  # 使用 python-docx 打开 .docx 文件
    except Exception as e:  # 捕获所有异常
        logger.error("解析失败 %s: %s", file_path.name, e)  # 记录错误日志
        return None  # 返回 None 表示解析失败

    category = file_path.stem  # 去掉 .docx 后缀，提取文件名作为分类
    paragraphs = [p for p in doc.paragraphs if p.text.strip()]  # 过滤掉空段落，保留有内容的段落

    if not paragraphs:  # 如果过滤后没有段落
        logger.warning("空文档: %s", file_path.name)  # 记录警告日志
        return None  # 返回 None

    # 首段作为标题
    title = paragraphs[0].text.strip()  # 取第一个段落的文本作为文档标题

    # 按 Heading 1 切分章节
    chapters: list[dict] = []  # 初始化章节列表
    current_heading = "概述"  # 设置默认章节标题为"概述"
    current_content: list[str] = []  # 初始化当前章节内容列表

    for p in paragraphs[1:]:  # 遍历第一个段落之后的所有段落
        text = p.text.strip()  # 获取段落文本并去除首尾空白
        if not text:  # 如果文本为空
            continue  # 跳过该段落
        if p.style.name.startswith("Heading"):  # 如果段落样式以"Heading"开头（即标题样式）
            # 保存上一章
            if current_content:  # 如果当前章节有内容
                chapters.append({"heading": current_heading, "content": "\n".join(current_content)})  # 将上一章节添加到章节列表
            current_heading = text  # 更新当前章节标题
            current_content = []  # 重置当前章节内容
        else:  # 普通段落
            current_content.append(text)  # 将文本追加到当前章节内容

    # 最后一章
    if current_content:  # 如果最后一章有内容
        chapters.append({"heading": current_heading, "content": "\n".join(current_content)})  # 将最后一章添加到章节列表

    return KnowledgeDoc(  # 返回构造的 KnowledgeDoc 对象
        file_name=file_path.name,  # 文件名
        category=category,  # 分类
        title=title,  # 标题
        chapters=chapters,  # 章节列表
    )


def load_knowledge_docs() -> list[KnowledgeDoc]:  # 定义加载所有知识库文档的函数
    """加载 knowledge_base/ 下所有 .docx 文件并解析。"""  # 函数文档字符串
    files = get_knowledge_base_files()  # 获取所有 .docx 文件路径列表
    if not files:  # 如果没有文件
        logger.warning("知识库目录为空，无文件可加载")  # 记录警告日志
        return []  # 返回空列表

    docs: list[KnowledgeDoc] = []  # 初始化已解析文档列表
    for fp in files:  # 遍历每个文件路径
        doc = parse_docx(fp)  # 解析 .docx 文件
        if doc:  # 如果解析成功
            docs.append(doc)  # 将文档添加到列表

    logger.info("共加载 %d 份知识库文档（共 %d 个文件）", len(docs), len(files))  # 记录加载结果日志
    return docs  # 返回所有已解析的文档列表


def docx_to_plain_text(file_path: Path) -> str | None:  # 定义将 .docx 转为纯文本的函数
    """将 .docx 转为纯文本（调试用）。"""  # 函数文档字符串，说明仅用于调试
    doc = parse_docx(file_path)  # 解析 .docx 文件
    if not doc:  # 如果解析失败
        return None  # 返回 None
    lines = [f"# {doc.title}"]  # 第一行添加标题（Markdown格式）
    for ch in doc.chapters:  # 遍历每个章节
        lines.append(f"\n## {ch['heading']}")  # 添加章节标题（Markdown格式）
        lines.append(ch["content"])  # 添加章节内容
    return "\n".join(lines)  # 将所有行拼接为字符串并返回
