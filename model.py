"""
I06-V06
模型文件
根据 JSON 数据建立校园科技节耗材采购 MILP 模型。
"""

import coptpy as cp
from coptpy import COPT

def build_model(data):
    """根据 JSON 数据建立 COPT 模型。

    Args:
        data (dict): JSON 数据。

    Returns:
        tuple:
            model: COPT 模型。
            variables: 决策变量和主要表达式。
    """
    # 读取供应商集合和物资集合。
    suppliers = data["suppliers"]
    items = data["items"]

    # 创建 COPT 环境。
    env = cp.Envr()

    # 创建 COPT 模型。
    model = env.createModel("I06_V06_procurement")

    # ------------------------------------------------------------------
    # 1. 定义决策变量
    # ------------------------------------------------------------------

    # x[s, i] 表示从供应商 s 采购物资 i 的数量。
    # 采购量是非负连续变量。
    x = {}

    for supplier in suppliers:
        for item in items:
            x[supplier, item] = model.addVar(
                lb=0.0,
                vtype=COPT.CONTINUOUS,
                name=f"x_{supplier}_{item}",
            )

    # y[s] 表示供应商 s 是否启用。
    # y[s] = 1 表示启用，y[s] = 0 表示不启用。
    y = {}

    for supplier in suppliers:
        y[supplier] = model.addVar(
            vtype=COPT.BINARY,
            name=f"y_{supplier}",
        )

    # ------------------------------------------------------------------
    # 2. 构造目标函数
    # ------------------------------------------------------------------

    # 构造变动采购成本。
    variable_cost = cp.quicksum(
        data["unit_cost"][supplier][item]
        * x[supplier, item]
        for supplier in suppliers
        for item in items
    )

    # 构造供应商固定合作成本。
    fixed_cost = cp.quicksum(
        data["fixed_cost"][supplier] * y[supplier]
        for supplier in suppliers
    )

    # 综合采购成本等于变动成本和固定成本之和。
    total_cost = variable_cost + fixed_cost

    # 设置最小化综合采购成本目标。
    model.setObjective(total_cost, COPT.MINIMIZE)

    # ------------------------------------------------------------------
    # 3. 添加公共业务约束
    # ------------------------------------------------------------------

    # 3.1 需求满足约束。
    # 每种物资的采购总量必须等于对应需求量。
    for item in items:
        model.addConstr(
            cp.quicksum(
                x[supplier, item]
                for supplier in suppliers
            )
            == data["demand"][item],
            name=f"demand_{item}",
        )

    # 3.2 分品类供货能力约束。
    # 未启用供应商的采购量必须为 0。
    for supplier in suppliers:
        for item in items:
            model.addConstr(
                x[supplier, item]
                <= data["item_capacity"][supplier][item]
                * y[supplier],
                name=f"item_capacity_{supplier}_{item}",
            )

    # 3.3 供应商总供货能力约束。
    for supplier in suppliers:
        model.addConstr(
            cp.quicksum(
                x[supplier, item]
                for item in items
            )
            <= data["supplier_capacity"][supplier]
            * y[supplier],
            name=f"supplier_capacity_{supplier}",
        )

    # 3.4 最低订单量约束。
    # 供应商启用后，总采购量必须达到最低订单量。
    for supplier in suppliers:
        model.addConstr(
            cp.quicksum(
                x[supplier, item]
                for item in items
            )
            >= data["min_order"][supplier]
            * y[supplier],
            name=f"min_order_{supplier}",
        )

    # 3.5 启用供应商数量约束。
    selected_supplier_count = cp.quicksum(
        y[supplier]
        for supplier in suppliers
    )

    model.addConstr(
        selected_supplier_count
        >= data["min_suppliers"],
        name="min_suppliers",
    )

    model.addConstr(
        selected_supplier_count
        <= data["max_suppliers"],
        name="max_suppliers",
    )

    # 构造全部物资的总采购量表达式。
    total_purchase = cp.quicksum(
        x[supplier, item]
        for supplier in suppliers
        for item in items
    )

    # 3.6 可靠供应商最低供货比例约束。
    reliable_purchase = cp.quicksum(
        x[supplier, item]
        for supplier in data["reliable_suppliers"]
        for item in items
    )

    model.addConstr(
        reliable_purchase
        >= data["min_reliable_share"]
        * total_purchase,
        name="reliable_share",
    )

    # ------------------------------------------------------------------
    # 4. 添加 V06 版本专属约束
    # ------------------------------------------------------------------

    # 稳定供应商组至少启用规定数量。
    # 对本实例而言：
    # y[供应商B] + y[供应商C] >= 1。
    model.addConstr(
        cp.quicksum(
            y[supplier]
            for supplier in data["stable_suppliers"]
        )
        >= data["min_stable_suppliers"],
        name="min_stable_suppliers",
    )

    # 保存模型变量和表达式，供求解后提取结果。
    variables = {
        "x": x,
        "y": y,
        "variable_cost": variable_cost,
        "fixed_cost": fixed_cost,
        "total_cost": total_cost,
        "total_purchase": total_purchase,
    }

    return model, variables