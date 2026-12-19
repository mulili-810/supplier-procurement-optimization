""" 管理建模与智能优化——个人期中项目。
任务编号:I06-V06
学号:0000000000
姓名:Student
日期:2026-10-09
文件说明:根据 COPT 求解结果生成报告第 6、7 章图表（莫兰迪学术风格：
低饱和配色、纯白背景、深灰细边框、四边内向刻度、数值直标与圆角统计注释框）。
内含数据加载、模型求解与绘图全流程，可独立运行，也可作为模块调用。
数据/配置:图表数据全部取自求解结果 results，不与求解结果脱钩；
通过 --data 参数传入 JSON 文件路径（默认 data/I06-V06.json）。
AI 工具使用:使用 Deepseek-v4-pro 辅助绘图风格设计与代码注释；
配色参照本人提供的科研图表色卡，代码逻辑与数值由本人核对。
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # 无 GUI 环境下也能保存图片。
import matplotlib.pyplot as plt
import numpy as np

# 将项目根目录加入 sys.path，便于导入 main/model/analysis/scenario 模块。
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# ==========================================================================
# 一、莫兰迪配色与全局绘图风格
# （色卡取自参考图表的标注色，整体低饱和、柔和、适合学术排版）
# ==========================================================================
PALETTE = {
    "sage":     "#749861",  # 鼠尾草绿——物资 1 / 主色
    "teal":     "#83B7B0",  # 青瓷蓝绿——物资 2 / 基线方案
    "khaki":    "#AEA05C",  # 橄榄卡其——物资 3 / 固定成本
    "cream":    "#E1DA94",  # 奶油黄——备选
    "tan":      "#D4B797",  # 浅驼——情景方案
    "rose":     "#DFBDBF",  # 灰玫瑰——备选
    "blue":     "#A3B5D3",  # 雾蓝——备选
    "lavender": "#B9ABCA",  # 藕紫——备选
    "ink":      "#3A3A3A",  # 文字与边框深灰
    "muted":    "#9A9A9A",  # 次要文字灰（如"未启用"标注）
    "grid":     "#E4E4E4",  # 浅色横向网格
}
# 三类物资的堆叠配色（按 items 顺序循环取用）。
ITEM_COLORS = [PALETTE["sage"], PALETTE["teal"], PALETTE["khaki"]]


def apply_style():
    """应用全局绘图风格：白底、细边框、四边内向短刻度、中文字体。

    说明：matplotlib 默认字体不含中文，这里统一配置 Microsoft YaHei
    （回退 SimHei），保证图中中文正常显示，使用方无需再作字体设置。
    """
    plt.rcParams.update({
        # 字体：中文优先微软雅黑，回退黑体（参考图的无衬线学术风）。
        "font.family": "sans-serif",
        "font.sans-serif": ["Microsoft YaHei", "SimHei", "Arial Unicode MS"],
        "axes.unicode_minus": False,
        # 字号层级：标题加粗居中，与参考图一致。
        "font.size": 10.5,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.labelsize": 10.5,
        "xtick.labelsize": 10,
        "ytick.labelsize": 10,
        "legend.fontsize": 9.5,
        # 边框与刻度：深灰细线，四边均布内向短刻度（Nature 风格）。
        "axes.linewidth": 0.9,
        "axes.edgecolor": PALETTE["ink"],
        "axes.labelcolor": PALETTE["ink"],
        "xtick.color": PALETTE["ink"],
        "ytick.color": PALETTE["ink"],
        "xtick.direction": "in",
        "ytick.direction": "in",
        "xtick.top": True,
        "ytick.right": True,
        "xtick.major.size": 3.5,
        "ytick.major.size": 3.5,
        # 图例无边框、纯白背景、300 dpi 输出。
        "legend.frameon": False,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
    })


def _grid(ax):
    """添加浅色横向网格并置于图形元素之下（参考图 PERS 系列的底网格）。"""
    ax.grid(axis="y", color=PALETTE["grid"], linewidth=0.6, zorder=0)
    ax.set_axisbelow(True)


# ==========================================================================
# 二、图 6-1：各供应商采购量与物资构成（基线方案，堆叠柱状图）
# ==========================================================================
def fig_supplier_purchase(data, results, out_path):
    """堆叠柱状图：x 轴为供应商，柱内按物资分层，段内直标数值，柱顶标注合计。"""
    suppliers = list(data["suppliers"])
    items = list(data["items"])
    totals = np.array([results["supplier_total"][s] for s in suppliers])
    ymax = max(totals.max(), 1e-9) * 1.22  # 顶部留白，容纳合计标签

    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    xpos = np.arange(len(suppliers))
    bottom = np.zeros(len(suppliers))
    for k, item in enumerate(items):
        vals = np.array([results["purchase"][s][item] for s in suppliers])
        ax.bar(xpos, vals, width=0.58, bottom=bottom,
               color=ITEM_COLORS[k % len(ITEM_COLORS)],
               edgecolor="white", linewidth=0.8, label=item, zorder=3)
        # 段内数值标签：仅当段高足够时标注，避免文字挤出色块。
        for xi, (v, b) in enumerate(zip(vals, bottom)):
            if v > ymax * 0.035:
                ax.text(xi, b + v / 2, f"{v:.2f}", ha="center", va="center",
                        fontsize=8.5, color="white", fontweight="bold", zorder=4)
        bottom += vals

    # 柱顶合计标签（加粗）；未启用的供应商在底部给灰色斜体说明。
    for xi, s in enumerate(suppliers):
        if totals[xi] > 1e-9:
            ax.text(xi, totals[xi] + ymax * 0.018, f"{totals[xi]:.2f}",
                    ha="center", va="bottom", fontsize=9.5,
                    color=PALETTE["ink"], fontweight="bold")
        else:
            ax.text(xi, ymax * 0.012, "未启用", ha="center", va="bottom",
                    fontsize=9, color=PALETTE["muted"], style="italic")

    ax.set_xticks(xpos)
    ax.set_xticklabels(suppliers)
    ax.set_xlabel("供应商")
    ax.set_ylabel("采购量")
    ax.set_ylim(0, ymax)
    ax.set_title("各供应商采购量与物资构成（基线方案）", pad=12)
    ax.legend(loc="upper right")  # 右侧为未启用供应商，上方区域空闲
    _grid(ax)
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)
    return out_path


# ==========================================================================
# 三、图 6-2：综合采购成本构成（变动 vs 固定）
# ==========================================================================
def fig_cost_breakdown(results, out_path):
    """柱状图：标注数值与占比，并以虚线参考线标出综合成本（借鉴参考图观测值线）。"""
    var_c = results["variable_cost"]
    fix_c = results["fixed_cost"]
    total = results["total_cost"]
    ymax = total * 1.24

    fig, ax = plt.subplots(figsize=(6.2, 4.4))
    labels = ["变动采购成本", "固定合作成本"]
    vals = [var_c, fix_c]
    colors = [PALETTE["teal"], PALETTE["khaki"]]
    bars = ax.bar(labels, vals, width=0.46, color=colors,
                  edgecolor="white", linewidth=0.8, zorder=3)
    # 柱顶：数值 + 占比（单行，避免与参考线文字重叠）。
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + total * 0.018,
                f"{v:.2f}（{v / total * 100:.1f}%）",
                ha="center", va="bottom", fontsize=9.5, color=PALETTE["ink"])

    # 综合成本虚线参考线 + 左侧标注，呼应参考图"观测值竖线"的表达逻辑。
    ax.axhline(total, color=PALETTE["ink"], linewidth=1.0,
               linestyle=(0, (5, 4)), zorder=2)
    ax.text(-0.42, total + total * 0.014, f"综合采购成本 = {total:.2f}",
            ha="left", va="bottom", fontsize=9.5, color=PALETTE["ink"])

    ax.set_ylabel("成本")
    ax.set_ylim(0, ymax)
    ax.set_xlim(-0.55, 1.55)
    ax.set_title("综合采购成本构成", pad=12)
    _grid(ax)
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)
    return out_path


# ==========================================================================
# 四、图 7-1：情景重求解前后对比（分组柱状图）
# ==========================================================================
def fig_scenario_comparison(data, comp, out_path):
    """分组柱：基线 vs 情景，数值直标、变化括号标注与目标值圆角统计框。"""
    suppliers = list(data["suppliers"])
    base = np.array([comp["base_supplier_total"][s] for s in suppliers])
    scen = np.array([comp["scenario_supplier_total"][s] for s in suppliers])
    base_obj = comp["base_objective"]
    scen_obj = comp["scenario_objective"]
    delta = scen_obj - base_obj

    fig, ax = plt.subplots(figsize=(7.6, 4.9))
    xpos = np.arange(len(suppliers))
    w = 0.36
    ax.bar(xpos - w / 2, base, w, label="基线方案",
           color=PALETTE["teal"], edgecolor="white", linewidth=0.8, zorder=3)
    ax.bar(xpos + w / 2, scen, w,
           label=f"情景方案（{comp['supplier']} 供应能力 −10%）",
           color=PALETTE["tan"], edgecolor="white", linewidth=0.8, zorder=3)

    ymax = max(base.max(), scen.max(), 1e-9) * 1.30
    # 数值直标：两柱均非零时分别标注；均为零时只标一次"未启用"。
    for xi in range(len(suppliers)):
        if base[xi] <= 1e-9 and scen[xi] <= 1e-9:
            ax.text(xpos[xi], ymax * 0.012, "未启用", ha="center", va="bottom",
                    fontsize=9, color=PALETTE["muted"], style="italic")
        else:
            if base[xi] > 1e-9:
                ax.text(xpos[xi] - w / 2, base[xi] + ymax * 0.012,
                        f"{base[xi]:.2f}", ha="center", va="bottom",
                        fontsize=8.2, color=PALETTE["ink"])
            if scen[xi] > 1e-9:
                ax.text(xpos[xi] + w / 2, scen[xi] + ymax * 0.012,
                        f"{scen[xi]:.2f}", ha="center", va="bottom",
                        fontsize=8.2, color=PALETTE["ink"])

    # 变化最大的供应商：柱顶画括号并标注增量（借鉴参考图显著性括号）。
    deltas = scen - base
    xi_max = int(np.argmax(deltas))
    if deltas[xi_max] > 1e-6:
        h = max(base[xi_max], scen[xi_max]) + ymax * 0.07
        x0, x1 = xpos[xi_max] - w / 2, xpos[xi_max] + w / 2
        ax.plot([x0, x0, x1, x1],
                [h - ymax * 0.015, h, h, h - ymax * 0.015],
                color=PALETTE["ink"], linewidth=0.9, zorder=4)
        ax.text((x0 + x1) / 2, h + ymax * 0.008, f"+{deltas[xi_max]:.2f}",
                ha="center", va="bottom", fontsize=9, color=PALETTE["ink"])

    # 左上角圆角统计框：目标值前后对比（借鉴参考图 λ_min 注释框）。
    ax.text(0.02, 0.985,
            f"目标值：{base_obj:.2f} → {scen_obj:.2f}\n"
            f"变化：+{delta:.2f}（+{delta / base_obj * 100:.3f}%）",
            transform=ax.transAxes, ha="left", va="top", fontsize=9.5,
            bbox=dict(boxstyle="round,pad=0.45", facecolor="white",
                      edgecolor=PALETTE["ink"], linewidth=0.8))

    ax.set_xticks(xpos)
    ax.set_xticklabels(suppliers)
    ax.set_xlabel("供应商")
    ax.set_ylabel("采购量")
    ax.set_ylim(0, ymax)
    ax.set_title("情景重求解前后各供应商采购量对比", pad=12)
    ax.legend(loc="upper right")
    _grid(ax)
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)
    return out_path


# ==========================================================================
# 五、对外入口：一次生成全部报告图表
# ==========================================================================
def create_figures(data, results, output_dir="figures"):
    """生成报告第 6、7 章全部图表并保存为 PNG。

    Args:
        data (dict): load_data() 读入的数据字典。
        results (dict): analysis.extract_results() 提取的基线结果。
        output_dir (str or Path): 图片输出目录（相对当前工作目录或绝对路径）。

    Returns:
        dict: 三张图的保存路径，键为
              supplier_purchase_stacked / cost_breakdown / scenario_comparison。
    """
    apply_style()
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    # 情景重求解：run_scenario 内部会复制数据、选取采购量最大的供应商
    # 并将其供应能力下调 10%，再重新构建并求解 COPT 模型。
    from scenario import run_scenario
    comp = run_scenario(data, results)

    paths = {
        "supplier_purchase_stacked": fig_supplier_purchase(
            data, results, out / "supplier_purchase_stacked.png"),
        "cost_breakdown": fig_cost_breakdown(
            results, out / "cost_breakdown.png"),
        "scenario_comparison": fig_scenario_comparison(
            data, comp, out / "scenario_comparison.png"),
    }
    print("已生成图表：")
    for key, path in paths.items():
        print(f"  {key} -> {path}")
    return paths


# ==========================================================================
# 六、数据加载与命令行入口
# ==========================================================================
def load_and_solve(data_path=None):
    """加载数据 → 构建 COPT 模型 → 求解 → 提取结果（绘图的数据准备流程）。

    Args:
        data_path (str or Path, optional): JSON 数据路径，
            默认为项目根目录下的 data/I06-V06.json。

    Returns:
        tuple: (data, results) 数据字典与基线求解结果字典。
    """
    from main import load_data, solve_model
    from model import build_model
    from analysis import extract_results

    path = Path(data_path) if data_path is not None else ROOT / "data" / "I06-V06.json"
    data = load_data(str(path))
    model, variables = build_model(data)
    solve_model(model)
    results = extract_results(model, variables, data)
    return data, results


if __name__ == "__main__":
    # 在项目根目录执行 python figures/figures.py 即可复现报告全部图表。
    import argparse

    parser = argparse.ArgumentParser(description="生成 I06-V06 报告图表（莫兰迪风格）")
    parser.add_argument("--data", default=None,
                        help="数据 JSON 路径（默认 data/I06-V06.json）")
    parser.add_argument("--out", default=str(ROOT / "figures"),
                        help="图片输出目录（默认 项目根/figures）")
    args = parser.parse_args()

    _data, _results = load_and_solve(args.data)
    create_figures(_data, _results, output_dir=args.out)
