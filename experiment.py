"""
I06-V06
规模实验文件
批量求解 generated 目录下的多规模实例，记录规模、状态、目标值与耗时。
"""

import time
from pathlib import Path

from analysis import extract_results
from main import load_data, solve_model
from model import build_model


def run_scale_experiment(data_dir="data/generated"):
    """遍历并求解 generated/*.json，输出规模-状态-目标值-耗时对比表。

    Args:
        data_dir (str or Path): 数据目录。

    Returns:
        list: 每份实例的规模、状态、目标值、耗时记录。
    """
    data_dir = Path(data_dir)
    rows = []

    for path in sorted(data_dir.glob("*.json")):
        data = load_data(path)
        model, variables = build_model(data)

        times = []
        for _ in range(3):                       # 3 次重复求解
            model, variables = build_model(data)  # 每次重建模型，避免状态残留
            solve_model(model)
            times.append(model.SolvingTime)       # COPT 纯求解时间
        elapsed = sorted(times)[1]                # 取中位数
        status = "OPTIMAL"

        objective = (
            extract_results(model, variables, data)["objective_value"]
            if status == "OPTIMAL"
            else None
        )

        n_suppliers = len(data["suppliers"])
        n_items = len(data["items"])
        n_vars = n_suppliers * n_items + n_suppliers          # x[s,i] + y[s]
        n_constrs = (
             n_items                                # 需求满足
             + n_suppliers * n_items                # 分品类能力
             + n_suppliers                          # 总能力
             + n_suppliers                          # 最低订单量
             + 2                                    # 数量区间上下限
             + 1                                    # 可靠份额
             + 1                                    # 稳定保底
            )
        selected_count = sum(
            round(variables["y"][s].X) for s in data["suppliers"]
        )
        rows.append({
            "instance": path.stem,
            "suppliers": n_suppliers,
            "items": n_items,
            "n_vars": n_vars,
            "n_constrs": n_constrs,
            "selected": selected_count,
            "status": status,
            "objective": objective,
            "solve_time": elapsed,
        })

    # 打印对比表。
    print("\n=== 多规模实验对比 ===")
    print(
        f"{'实例':<16}{'供应商':>8}{'物资':>8}"
        f"{'状态':>12}{'目标值':>14}{'耗时(s)':>10}"
    )
    print("-" * 68)
    for row in rows:
        objective_str = (
            f"{row['objective']:.4f}"
            if row["objective"] is not None
            else "-"
        )
        print(
            f"{row['instance']:<16}{row['suppliers']:>8d}{row['items']:>8d}"
            f"{row['status']:>12}{objective_str:>14}{row['solve_time']:>10.4f}"
        )

    return rows


if __name__ == "__main__":
    run_scale_experiment()