"""
I06-V06
单参数敏感性分析文件
对稳定保底门槛、可靠份额门槛、启用家数分别做单参数扫描，
记录目标值变化，作为报告 5.4 节可靠性分析的可复现数据来源。
"""
import copy
from main import load_data, solve_model
from model import build_model
from analysis import extract_results


def _solve_once(data):
    """求解一次，返回目标值；不可行返回 None。"""
    model, variables = build_model(data)
    try:
        solve_model(model)
    except RuntimeError:
        return None
    return extract_results(model, variables, data)["objective_value"]


def scan_stable_threshold(data, values=(0, 1, 2)):
    """扫描稳定供应商保底门槛 sigma（min_stable_suppliers）。"""
    rows = []
    for v in values:
        d = copy.deepcopy(data)
        d["min_stable_suppliers"] = v
        rows.append((v, _solve_once(d)))
    return rows


def scan_reliable_share(data, values=(0, 0.4, 0.6, 0.9)):
    """扫描可靠供应商最低份额 rho（min_reliable_share）。"""
    rows = []
    for v in values:
        d = copy.deepcopy(data)
        d["min_reliable_share"] = v
        rows.append((v, _solve_once(d)))
    return rows


def scan_supplier_count(data, values=(2, 3, 4)):
    """强制启用恰好 n 家（min_suppliers = max_suppliers = n）。"""
    rows = []
    for n in values:
        d = copy.deepcopy(data)
        d["min_suppliers"] = n
        d["max_suppliers"] = n
        rows.append((n, _solve_once(d)))
    return rows


def print_scan(title, rows):
    print(f"\n=== {title} ===")
    for v, obj in rows:
        obj_str = f"{obj:.4f}" if obj is not None else "不可行"
        print(f"  参数={v} -> 目标值 {obj_str}")


if __name__ == "__main__":
    data = load_data("data/I06-V06.json")
    print_scan("稳定保底门槛扫描（本人实例）", scan_stable_threshold(data))
    print_scan("可靠份额门槛扫描（本人实例）", scan_reliable_share(data))
    print_scan("强制启用家数扫描（本人实例）", scan_supplier_count(data))
    check = load_data("data/I06-V06_check.json")
    print_scan("稳定保底门槛扫描（check）", scan_stable_threshold(check, values=(1, 2)))
    print_scan("可靠份额门槛扫描（check）", scan_reliable_share(check, values=(0.4, 0.9)))