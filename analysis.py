"""
I06-V06
结果分析文件
负责提取 COPT 结果、独立复核约束和输出结果。
"""

from math import isclose

TOLERANCE = 1e-5

def extract_results(model, variables, data):
    """提取 COPT 求解结果。

    Args:
        model (coptpy.Model): 已求解的 COPT 模型。
        variables (dict): 决策变量和目标表达式。
        data (dict): JSON 数据。

    Returns:
        dict: 目标值、采购量、启用状态和汇总结果。
    """
    # 读取集合。
    suppliers = data["suppliers"]
    items = data["items"]

    # 读取决策变量。
    x = variables["x"]
    y = variables["y"]

    # 提取采购量。
    purchase = {}

    for supplier in suppliers:
        purchase[supplier] = {}

        for item in items:
            purchase[supplier][item] = x[supplier, item].X

    # 提取供应商启用状态。
    selected = {}

    for supplier in suppliers:
        selected[supplier] = int(round(y[supplier].X))

    # 计算每家供应商的总采购量。
    supplier_total = {}

    for supplier in suppliers:
        supplier_total[supplier] = sum(
            purchase[supplier][item]
            for item in items
        )

    # 计算每类物资的总采购量。
    item_total = {}

    for item in items:
        item_total[item] = sum(
            purchase[supplier][item]
            for supplier in suppliers
        )

    # 重新计算变动采购成本。
    variable_cost = sum(
        data["unit_cost"][supplier][item]
        * purchase[supplier][item]
        for supplier in suppliers
        for item in items
    )

    # 重新计算固定合作成本。
    fixed_cost = sum(
        data["fixed_cost"][supplier]
        * selected[supplier]
        for supplier in suppliers
    )

    # 重新计算综合采购成本。
    total_cost = variable_cost + fixed_cost

    return {
        "objective_value": model.ObjVal,
        "purchase": purchase,
        "selected": selected,
        "supplier_total": supplier_total,
        "item_total": item_total,
        "variable_cost": variable_cost,
        "fixed_cost": fixed_cost,
        "total_cost": total_cost,
    }

def validate_solution(data, results):
    """独立复核求解结果，显式校验并汇总所有检查项。

    Args:
        data (dict): JSON 数据。
        results (dict): 求解结果。

    Returns:
        dict: 复核指标，含 ``passed``、``checks``、``failed`` 及各项汇总值。

    Raises:
        ValueError: 存在未通过的约束时抛出，并列出明细。
    """
    # 读取数据和结果。
    suppliers = data["suppliers"]
    items = data["items"]
    purchase = results["purchase"]
    selected = results["selected"]
    supplier_total = results["supplier_total"]
    item_total = results["item_total"]

    # 计算总采购量。
    total_purchase = sum(item_total.values())

    # 汇总所有检查项：(名称, 是否通过, 说明)。
    checks = []

    def record(name, ok, detail=""):
        checks.append({
            "name": name,
            "passed": bool(ok),
            "detail": detail,
        })

    # 1. 复核物资需求约束。
    for item in items:
        ok = isclose(
            item_total[item],
            data["demand"][item],
            abs_tol=TOLERANCE,
        )
        record(
            "物资需求",
            ok,
            f"{item}：采购 {item_total[item]:.4f} vs 需求 "
            f"{data['demand'][item]:.4f}",
        )

    # 2. 复核分品类供货能力约束。
    for supplier in suppliers:
        for item in items:
            upper_bound = (
                data["item_capacity"][supplier][item]
                * selected[supplier]
            )
            ok = purchase[supplier][item] <= upper_bound + TOLERANCE
            record("分品类能力", ok, f"{supplier}-{item}")

    # 3. 复核供应商总能力和最低订单量。
    for supplier in suppliers:
        upper_bound = (
            data["supplier_capacity"][supplier]
            * selected[supplier]
        )
        lower_bound = (
            data["min_order"][supplier]
            * selected[supplier]
        )
        record(
            "供应商总能力",
            supplier_total[supplier] <= upper_bound + TOLERANCE,
            supplier,
        )
        record(
            "最低订单量",
            supplier_total[supplier] >= lower_bound - TOLERANCE,
            supplier,
        )

    # 4. 复核供应商数量约束。
    selected_count = sum(selected.values())
    record(
        "供应商数量下限",
        selected_count >= data["min_suppliers"],
        f"{selected_count} >= {data['min_suppliers']}",
    )
    record(
        "供应商数量上限",
        selected_count <= data["max_suppliers"],
        f"{selected_count} <= {data['max_suppliers']}",
    )

    # 5. 复核可靠供应商最低供货比例。
    reliable_purchase = sum(
        supplier_total[supplier]
        for supplier in data["reliable_suppliers"]
    )
    record(
        "可靠供应商比例",
        reliable_purchase
        >= data["min_reliable_share"] * total_purchase - TOLERANCE,
        f"{reliable_purchase:.4f} >= "
        f"{data['min_reliable_share'] * total_purchase:.4f}",
    )

    # 6. 复核 V06 稳定供应商保底规则。
    stable_count = sum(
        selected[supplier]
        for supplier in data["stable_suppliers"]
    )
    record(
        "稳定供应商保底",
        stable_count >= data["min_stable_suppliers"],
        f"{stable_count} >= {data['min_stable_suppliers']}",
    )

    # 7. 复核 COPT 目标值和重新计算目标值。
    record(
        "目标值一致性",
        isclose(
            results["objective_value"],
            results["total_cost"],
            abs_tol=TOLERANCE,
        ),
        f"{results['objective_value']:.4f} vs {results['total_cost']:.4f}",
    )

    # 汇总并决定是否抛异常。
    failed = [check for check in checks if not check["passed"]]

    result = {
        "passed": not failed,
        "checks": checks,
        "failed": failed,
        "total_purchase": total_purchase,
        "selected_count": selected_count,
        "reliable_purchase": reliable_purchase,
        "stable_count": stable_count,
    }

    if failed:
        lines = "\n".join(
            f"  - {check['name']}：{check['detail']}"
            for check in failed
        )
        raise ValueError(
            f"独立复核未通过，共 {len(failed)} 项：\n{lines}"
        )

    return result

def print_result_table(rows):
    """输出统一格式的结果表。

    Args:
        rows (list): 由指标名称、数值和备注组成的元组列表。
    """
    # 输出表头。
    print("\n=== 结果表 ===")
    print(f"{'指标名称':<24}{'数值':>14} {'备注'}")
    print("-" * 65)

    # 逐行输出结果；整数不加小数，浮点数保留四位。
    for name, value, note in rows:
        if isinstance(value, int):
            print(f"{name:<24}{value:>14d} {note}")
        else:
            print(f"{name:<24}{value:>14.4f} {note}")

def print_results(data, results, validation, status="OPTIMAL"):
    """输出求解结果和独立复核结果。

    Args:
        data (dict): JSON 数据。
        results (dict): 求解结果。
        validation (dict): 复核结果。
        status (str): 求解状态名称（如 "OPTIMAL"）。
    """
    # 输出基本信息。
    print("\n=== I06-V06 采购优化结果 ===")
    print(f"版本名称：{data['variant_title']}")
    print(f"求解状态：{status}")
    # 输出目标值和成本分解。
    print_result_table(
        [
            (
                "综合采购成本",
                results["objective_value"],
                "COPT目标值",
            ),
            (
                "变动采购成本",
                results["variable_cost"],
                "单位采购成本之和",
            ),
            (
                "固定合作成本",
                results["fixed_cost"],
                "启用供应商固定成本",
            ),
        ]
    )

    # 输出供应商启用状态和采购总量。
    print("\n=== 供应商启用与采购量 ===")
    print(
        f"{'供应商':<12}"
        f"{'是否启用':>12}"
        f"{'总采购量':>14}"
    )
    print("-" * 42)

    for supplier in data["suppliers"]:
        print(
            f"{supplier:<12}"
            f"{results['selected'][supplier]:>12d}"
            f"{results['supplier_total'][supplier]:>14.4f}"
        )

    # 输出各类物资需求满足情况。
    print("\n=== 物资需求复核 ===")
    print(
        f"{'物资':<16}"
        f"{'采购量':>14}"
        f"{'需求量':>14}"
        f"{'差额':>14}"
    )
    print("-" * 58)

    for item in data["items"]:
        purchase_quantity = results["item_total"][item]
        demand_quantity = data["demand"][item]

        print(
            f"{item:<16}"
            f"{purchase_quantity:>14.4f}"
            f"{demand_quantity:>14.4f}"
            f"{purchase_quantity - demand_quantity:>14.4f}"
        )

    # 输出版本专属规则和主要比例复核结果。
    print_result_table(
        [
            (
                "启用供应商数量",
                validation["selected_count"],
                (
                    f"允许范围："
                    f"{data['min_suppliers']}-"
                    f"{data['max_suppliers']}"
                ),
            ),
            (
                "可靠供应商采购量",
                validation["reliable_purchase"],
                "满足最低比例要求",
            ),
            (
                "稳定供应商启用数量",
                validation["stable_count"],
                (
                    f"最低要求："
                    f"{data['min_stable_suppliers']}"
                ),
            ),
        ]
    )

    # 输出复核结论。
    print("\n公共业务约束复核：通过")
    print("V06稳定供应商保底规则复核：通过")