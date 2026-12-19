"""
I06-V06
多规模实验数据生成文件
根据本人实例生成不同供应商数量和物资数量的实验数据。
"""

import json
import random
import math
from pathlib import Path

def generate_instance(
    supplier_count,
    item_count,
    seed,
    output_path,
):
    """生成一个多规模采购实验实例。

    Args:
        supplier_count (int): 供应商数量。
        item_count (int): 物资数量。
        seed (int): 随机种子。
        output_path (str or Path): 输出 JSON 文件路径。
    """
    # 固定随机种子，保证实验能够复现。
    random.seed(seed)

    # 生成供应商名称。
    suppliers = [
        f"供应商{i + 1}"
        for i in range(supplier_count)
    ]

    # 生成物资名称。
    items = [
        f"物资{i + 1}"
        for i in range(item_count)
    ]

    # 随机生成每类物资需求量。
    demand = {
        item: random.randint(50, 100)
        for item in items
    }

    # 随机生成单位采购成本。
    unit_cost = {
        supplier: {
            item: round(random.uniform(5.0, 12.0), 2)
            for item in items
        }
        for supplier in suppliers
    }

    # 随机生成供应商固定合作成本。
    fixed_cost = {
        supplier: random.randint(30, 80)
        for supplier in suppliers
    }

    # 随机生成分品类供货能力。
    item_capacity = {
        supplier: {
            item: random.randint(35, 80)
            for item in items
        }
        for supplier in suppliers
    }

    # 计算总需求量。
    total_demand = sum(demand.values())

    # 根据规模设置最多启用的供应商数量。
    max_suppliers = min(
        supplier_count,
        max(4, math.ceil(supplier_count * 0.6)),
    )

    # 确保在最多启用 max_suppliers 家供应商时，
    # 供应商总能力能够覆盖全部需求，并预留一定余量。
    minimum_supplier_capacity = math.ceil(
        total_demand / max_suppliers * 1.25
    )

    supplier_capacity = {
        supplier: max(
            random.randint(90, 150),
            minimum_supplier_capacity,
        )
        for supplier in suppliers
    }

    # 生成供应商最低订单量。
    min_order = {
        supplier: random.randint(15, 35)
        for supplier in suppliers
    }

    # 至少选择前两家供应商作为可靠供应商。
    reliable_suppliers = suppliers[:max(2, supplier_count // 2)]

    # 至少选择两家供应商作为稳定供应商。
    stable_suppliers = suppliers[:2]

    # 组装 JSON 数据。
    data = {
        "suppliers": suppliers,
        "items": items,
        "demand": demand,
        "unit_cost": unit_cost,
        "fixed_cost": fixed_cost,
        "item_capacity": item_capacity,
        "supplier_capacity": supplier_capacity,
        "min_order": min_order,
        "min_suppliers": 2,
        # 启用数量上限随规模扩大，保证在上限内仍能覆盖总需求。
        "max_suppliers": max_suppliers,
        "reliable_suppliers": reliable_suppliers,
        "min_reliable_share": 0.4,
        "stable_suppliers": stable_suppliers,
        "min_stable_suppliers": 1,
        "mother_id": "I06",
        "version": "V06",
        "variant_title": "稳定供应商保底",
        "instance_kind": "generated",
        "seed": seed,
        "objective_label": "综合采购成本",
        "objective_sense": "min",
        "version_rule": (
            "稳定供应商组至少启用规定数量；"
            "目标最小化综合成本。"
        ),
    }

    # 创建输出目录。
    output_path = Path(output_path)
    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    # 写入 JSON 文件。
    with output_path.open("w", encoding="utf-8") as file:
        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=2,
        )

def main():
    """生成三组多规模实验数据。"""
    # 以脚本所在目录为基准，避免依赖当前工作目录。
    base_dir = Path(__file__).resolve().parent

    # 生成小规模实例。
    generate_instance(
        supplier_count=5,
        item_count=3,
        seed=1001,
        output_path=base_dir / "data/generated/scale_small.json",
    )

    # 生成中规模实例。
    generate_instance(
        supplier_count=10,
        item_count=6,
        seed=1002,
        output_path=base_dir / "data/generated/scale_medium.json",
    )

    # 生成较大规模实例。
    generate_instance(
        supplier_count=20,
        item_count=10,
        seed=1003,
        output_path=base_dir / "data/generated/scale_large.json",
    )

    print("多规模实验数据生成完成。")

if __name__ == "__main__":
    main()
