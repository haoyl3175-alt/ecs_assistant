"""项目路径配置，确保 langchain_cs 等模块可引入。"""

from __future__ import annotations

import sys  # 导入系统模块，用于修改 sys.path
from pathlib import Path  # 从pathlib导入Path类，用于处理文件系统路径

def setup_paths():  # 定义设置Python模块搜索路径的函数
    """将参考项目的模块路径添加到 sys.path。"""  # 函数文档字符串，说明功能
    ref_project = Path("D:/code001/project/new_assistant")  # 定义参考项目的绝对路径
    if ref_project.exists() and str(ref_project) not in sys.path:  # 如果参考项目目录存在且尚未添加到Python路径
        sys.path.insert(0, str(ref_project))  # 将参考项目路径插入到Python路径列表的最前面，使其优先级最高

    root = Path(__file__).resolve().parent.parent.parent  # 获取当前项目的根目录路径（向上三级）
    if str(root) not in sys.path:  # 如果项目根目录尚未添加到Python路径
        sys.path.insert(0, str(root))  # 将项目根目录路径插入到Python路径列表的最前面
