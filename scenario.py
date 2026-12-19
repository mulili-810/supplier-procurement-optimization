"""
I06-V06
情景重求解文件
对承担较多采购量的供应商降低供货能力后重新求解，比较采购转移。
"""

import copy
import time

from analysis import extract_results
from main import solve_model
from model import build_model


def select_busiest_supplier(data, results):
    """选出当前承担采购量最大的供应商。"""
    return max(
        data["suppliers"],
        key=lambda supplier: results["supplier_total"][supplier],
    )


def run_scenario(data, results, supplier=None, factor=0.9):
    """将指定供应商总供货能力降低约 10% 后重新求解。

    Args:
        data (dict): 原始 JSON 数据。
        results (dict): 基线求解结果（用于确定"承担较多采购量"的供应商）。
        supplier (str, optional): 指定降能力的供应商；不指定则自动选采购量最大者。
        factor (float): 能力缩放系数，默认 0.9（即降低 10%）。

    Returns:
        dict: 基线方案、情景方案及采购转移对比。
    """
    if supplier is None:
        supplier = select_busiest_supplier(data, results)

    # 深拷贝数据，避免污染原始数据。
    scenario_data = copy.deepcopy(data)
    old_capacity = scenario_data["supplier_capacity"][supplier]
    scenario_data["supplier_capacity"][supplier] = round(
        old_capacity * factor, 4
    )

    # 重新建模并求解。
    model, variables = build_model(scenario_data)
    t0 = time.perf_counter()
    solve_model(model)
    elapsed = time.perf_counter() - t0

    scenario_results = extract_results(model, variables, scenario_data)

    # 计算各供应商采购量变化（采购转移）。
    transfer = {
        s: scenario_results["supplier_total"][s]
        - results["supplier_total"][s]
        for s in data["suppliers"]
    }

    return {
        "supplier": supplier,
        "old_capacity": old_capacity,
        "new_capacity": scenario_data["supplier_capacity"][supplier],
        "base_objective": results["objective_value"],
        "scenario_objective": scenario_results["objective_value"],
        "objective_delta": (
            scenario_results["objective_value"]
            - results["objective_value"]
        ),
        "base_supplier_total": results["supplier_total"],
        "scenario_supplier_total": scenario_results["supplier_total"],
        "transfer": transfer,
        "solve_time": elapsed,
    }


def print_scenario_comparison(comparison):
    """打印情景前后对比表。"""
    print("\n=== 情景重求解对比 ===")
    print(f"被降能力供应商：{comparison['supplier']}")
    print(
        f"能力变化：{comparison['old_capacity']:.4f} -> "
        f"{comparison['new_capacity']:.4f}"
    )
    print(f"基线综合成本：{comparison['base_objective']:.4f}")
    print(f"情景综合成本：{comparison['scenario_objective']:.4f}")
    print(f"成本变化：{comparison['objective_delta']:+.4f}")
    print("\n各供应商采购量变化（采购转移）：")
    print(f"{'供应商':<12}{'基线采购量':>14}{'情景采购量':>14}{'变化':>14}")
    print("-" * 56)
    for supplier in comparison["base_supplier_total"]:
        base = comparison["base_supplier_total"][supplier]
        scen = comparison["scenario_supplier_total"][supplier]
        print(
            f"{supplier:<12}{base:>14.4f}{scen:>14.4f}"
            f"{scen - base:>+14.4f}"
        )

if __name__ == "__main__":
    from main import load_data, solve_model
    from model import build_model
    from analysis import extract_results

    data = load_data("data/I06-V06.json")
    model, variables = build_model(data)
    solve_model(model)
    results = extract_results(model, variables, data)
    comparison = run_scenario(data, results)
    print_scenario_comparison(comparison)