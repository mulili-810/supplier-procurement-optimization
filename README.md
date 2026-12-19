# 多供应商采购决策优化

**Supplier selection and order allocation**

［python］ ［operations-research］ ［mixed-integer-programming］ ［copt］

同时决定启用哪些供应商、每种物资向谁采购多少，最小化固定合作费与采购费用之和。

A mixed-integer model combines binary supplier selection with continuous order quantities. It enforces demand, capacity, minimum orders and a reliable-supplier share.

## 本地运行 · Quick start

安装 COPT 并配置许可。With a licensed COPT installation, run the baseline case from the project root.

~~~sh
python -m pip install coptpy
python main.py --data data/I06-V06.json
~~~

## 使用说明 · Notes

[基础算例](data/I06-V06.json) 包含 5 家供应商，展板耗材、电子元件和包装材料的需求量分别为 85、70、90。

Inspect [model.py](model.py) for the constraints and [analysis.py](analysis.py) for independent solution checks. Larger cases live in data/generated.
