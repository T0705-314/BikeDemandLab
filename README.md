# 周一预测未来七天的共享单车需求

[逐周交互报告](https://t0705-314.github.io/BikeDemandLab/)　·　[滚动验证代码](forecast.py)　·　[364 个预测日](results/daily.csv)　·　[分步 Notebook](analysis.ipynb)　·　[验证记录](https://github.com/T0705-314/BikeDemandLab/actions)

每周排班前，只知道上周日及以前的骑行量。用过去四个星期的同一天做平均，已经是一个很强的基准。加入趋势、季节性、节假日与近期需求后，还能减少多少误差？

**在 52 周的历史验证中，岭回归将日均绝对误差从 941.4 次降至 888.5 次，下降 5.62%。** 它在 29 周胜过四周同日均值。换成上周同日做对照，降幅为 19.76%。判断模型价值时应该保留两个基准。

![三种预测方法的日均绝对误差对比](docs/compare.svg)

| 方法 | 日均绝对误差（次） | WAPE | 绝对误差 P90（次） |
|---|---:|---:|---:|
| 上周同日 | 1,107.3 | 19.71% | 2,495 |
| 近四周同日均值 | 941.4 | 16.76% | 2,029 |
| 岭回归 | **888.5** | **15.82%** | **1,922** |

WAPE 为绝对误差总和除以实际骑行量总和。P90 是每日绝对误差的第 90 百分位数。计算保留原精度，表中只为阅读做了舍入。

## 最值得看的一周

2012-10-29 的实际骑行量只有 22 次，模型预测约 6,403 次。三种方法当天都明显高估。全年平均表现会掩盖这种失误。用于排班之前，应单独收集停运公告和预测时点可见的天气预报，验证能否降低突发事件下的误差。当前数据只支持全市总量分析，不能据此计算站点缺车或人力成本节省。

## 如何避免提前看到未来

1. **固定时点。** 将 731 天按周一切分。预测从 2012-01-02 到 2012-12-30，共 52 个不重叠的完整周。每次同时生成 7 个预测，剔除末尾不完整周。
2. **限定输入。** 保留趋势、年周期正余弦项、星期、节假日、上周及近四周的同日值与全周均值。每天只使用预测周开始前的历史，排除未来实测天气和构成总量的两类用户数。
3. **重新拟合。** 训练样本从 2011 年首个拥有四周历史的周一开始。每个预测周使用此前所有完整周重新标准化、拟合岭回归。惩罚系数固定为 10，截距不受惩罚，负预测截断到 0。
4. **反向检查。** [测试](tests/test_forecast.py)把某个周一及以后的所有真实骑行量替换为极端值，要求已经发出的七日预测完全不变。另有基准对齐、常数列、零骑行日和完整周检查。

## 分步运行

[analysis.ipynb](analysis.ipynb) 已附本地运行结果和参数练习。可以在 Kaggle 添加文末数据集后运行，也可以在本地先执行 `python source.py`，再用安装了 pandas 和 NumPy 的 Jupyter 打开。

## 复现

建议 Python 3.12。在仓库根目录运行以下命令。网页直接使用 [逐日结果](results/daily.csv) 和 [汇总指标](results/metrics.csv)，重新生成网页无需网络。

~~~bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python forecast.py
python report.py
~~~

首次执行从 [Kaggle Bike Sharing Dataset v1](https://www.kaggle.com/datasets/lakshmi25npathi/bike-sharing-dataset) 下载压缩包并校验 `day.csv`。也可以手动将压缩包放入 `data/bike-sharing-dataset.zip`。该日表与 [UCI 原始发布版](https://archive.ics.uci.edu/dataset/275/bike+sharing+dataset) 的 SHA-256 一致。打开 `docs/index.html` 即可离线查看报告。

公开数据练习，使用 AI 辅助开发与测试。原始数据为 H. Fanaee-T（2013）的 [Bike Sharing](https://doi.org/10.24432/C5W894)，UCI Machine Learning Repository，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。本项目按周重组日表并添加预测、误差和比较结果。
