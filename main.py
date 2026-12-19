""" 管理建模与智能优化——个人期中项目。
任务编号:I06-V06
学号:0000000000
姓名:Student
日期:2026-10-1
文件说明:读取指定 JSON 数据，建立本人版本的 COPT 模型，求解后输出主要决策、约束复核结果并生成必要图表。
数据/配置：通过 --data 参数传入 JSON 文件路径。
AI 工具使用：使用 ChatGPT 和Deepseek-v4-pro辅助检查 Python 报错和代码注释；
模型、代码实现与结果解释均由本人核对。
"""
import argparse
import json
from pathlib import Path

from coptpy import COPT
from analysis import extract_results, print_results, validate_solution
from model import build_model

# 状态码 -> 可读名称（用于输出真实求解状态）。
STATUS_NAMES = {
    COPT.OPTIMAL: "OPTIMAL",
    COPT.INFEASIBLE: "INFEASIBLE",
    COPT.UNBOUNDED: "UNBOUNDED",
}

def load_data(data_path):
    """读取 JSON 数据文件。

    Args:
        data_path (str or Path): JSON 数据文件路径。

    Returns:
        dict: JSON 数据。

    Raises:
        FileNotFoundError: 数据文件不存在。
        ValueError: JSON 顶层结构不是字典。
    """
    # 将输入路径转换为 Path 对象。
    path = Path(data_path)

    # 检查数据文件是否存在。
    if not path.exists():
        raise FileNotFoundError(f"未找到数据文件：{path}")

    # 使用 UTF-8 编码读取 JSON 文件。
    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    # 检查 JSON 顶层结构。
    if not isinstance(data, dict):
        raise ValueError("JSON 顶层结构必须是字典。")
    
    return data


def solve_model(model):
    """求解 COPT 模型。

    Args:
        model (coptpy.Model): 已建立的 COPT 模型。

    Returns:
        coptpy.Model: 求解完成的模型。

    Raises:
        RuntimeError: COPT 未返回最优解。
    """
    # 调用 COPT 求解器。
    model.solve()

    # 检查是否获得最优解。
    # 注意：OPTIMAL 是 COPT 模块级常量，不是 model 的属性。
    if model.Status != COPT.OPTIMAL:
        raise RuntimeError(
            f"COPT 求解失败，当前状态为：{model.Status}"
        )

    return model


def parse_args():
    """解析命令行参数。

    Returns:
        argparse.Namespace: 命令行参数。
    """
    # 创建命令行参数解析器。
    parser = argparse.ArgumentParser(
        description="求解 I06-V06 采购优化模型。"
    )

    # 指定 JSON 数据文件路径。
    parser.add_argument(
        "--data",
        required=True,
        help="JSON 数据文件路径，例如 data/I06-V06.json",
    )

    return parser.parse_args()


def main():
    """执行数据读取、建模、求解和结果复核。"""
    # 读取命令行参数。
    args = parse_args()

    # 读取 JSON 数据。
    data = load_data(args.data)

    # 建立 COPT 模型。
    model, variables = build_model(data)

    # 求解 COPT 模型。
    solve_model(model)

    # 提取最优解。
    results = extract_results(model, variables, data)

    # 独立复核主要业务约束。
    validation = validate_solution(data, results)

    # 输出求解结果和复核结果。
    print_results(
        data,
        results,
        validation,
        status=STATUS_NAMES.get(model.Status, f"状态码 {model.Status}")
    )

if __name__ == "__main__":
    main()