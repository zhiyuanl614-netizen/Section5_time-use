# 孟菲斯/谢尔比县 EPSA 电力服务区地理空间与多年度时间利用防灾韧性综合项目空间

本工作空间已完成系统性深度精简与规范化整理，移除了所有中间过程文件、单年探索性冗余数据、未经验证的代码及失效图件，形成了集**电力服务区空间拓扑（EPSA）、电网母线节点（MLGW 1,003 MW）、五年池化时间利用微观调查基线（ATUS 2021–2025）与停电社会活动定量受损评估**于一体的生产级工作空间。

---

## 📁 规范化目录结构概览

```text
/home/user/
│
├── README.md                                  # 项目结构、资产索引与空间参数技术说明文档
│
├── data/                                      # 核心结构化数据资产目录
│   ├── vector/                                # EPSA 数字化核心矢量与电网拓扑图层
│   │   ├── shelby_epsa.geojson                # 标准 GeoJSON（WGS84 EPSG:4326，含 11 项工程/防灾属性）
│   │   ├── shelby_epsa_shapefile.zip          # 标准 ESRI Shapefile 完整压缩包（一键分发/下载）
│   │   ├── shelby_epsa_shp/                   # Shapefile 展开要素目录 (.shp, .shx, .dbf, .prj, .cpg)
│   │   ├── shelby_power_gens.geojson          # 8 个发电厂/门站节点 (Gens) 空间矢量图层
│   │   ├── shelby_power_substations.geojson   # 37 个变电站节点 (Substations, 1,003 MW) 矢量图层
│   │   └── shelby_power_buses_active.geojson  # 45 个运行中电网母线拓扑节点图层
│   ├── boundary/                              # 法定地理基准与县界数据
│   │   └── shelby_county_osm.json             # 官方谢尔比县法定县界真值多边形 (US Census / OSM)
│   └── atus_pooled_2021_2025/                 # 2021–2025 五年池化高质量时间利用微观数据库
│       ├── shelby_tn_atusresp_pooled_2021_2025.csv # 田纳西孟菲斯/谢尔比县 139 位受访者微观画像库
│       ├── shelby_tn_atusact_pooled_2021_2025.csv  # 田纳西孟菲斯/谢尔比县 2,339 条高精度连续活动日志
│       ├── memphis_msa_atusresp_pooled_2021_2025.csv # 孟菲斯大都会区全域 176 位受访者画像库
│       ├── memphis_msa_atusact_pooled_2021_2025.csv  # 孟菲斯大都会区全域 2,900+ 条活动日志
│       └── shelby_pooled_stratified_means_hours.csv  # 12 类交叉分层单元日均时长基准统计表
│
├── docs/                                      # 理论基础与源文献资料
│   └── MCEER-98-MN02.pdf                      # 权威专著《Engineering and Socioeconomic Impacts of Earthquakes》
│
├── reports/                                   # 空间核验制图、空白底图与综合评估成果
│   ├── shelby_pooled_outage_impact_evaluation.png # 300 DPI 工作日/周末活动基线与停电破坏严重度评估三联图
│   ├── shelby_pooled_outage_impact_evaluation.svg # 可无限缩放矢量 SVG 停电综合评估图
│   ├── shelby_epsa_power_nodes.png            # 300 DPI 发电门站(实心方块)与变电站(实心圆)叠加高清图
│   ├── shelby_epsa_power_nodes.svg            # 可无限缩放矢量 SVG 格式
│   ├── shelby_power_nodes_verification_comparison.png # 200 DPI 双栏图3.1与GIS坐标实证比对核验图
│   ├── shelby_epsa_base_map.png               # 300 DPI 纯净空白矢量底图
│   ├── shelby_epsa_base_map.svg               # 可无限缩放矢量 SVG 空白底图
│   ├── shelby_epsa_registration_comparison.png # 200 DPI 高清四象限空间核验图
│   └── shelby_epsa_registration_report.html   # 交互式综合核验仪表板（内嵌全属性表）
│
├── scripts/                                   # 模块化生产级数据处理与绘图管线
│   ├── build_pooled_2021_2025.py              # 五年池化微观数据提取与地理匹配管道
│   ├── analyze_pooled_stratification.py       # 多维交叉分层（性别/年龄/工作日/活动）统计分析
│   ├── plot_pooled_outage_impact.py           # 工作日 vs 周末基线对比及停电影响指数定量绘图脚本
│   ├── plot_epsa_power_nodes.py               # 电力节点空间关联与地图绘制脚本
│   ├── verify_power_nodes_with_source.py       # 专著图 3.1 配准比对验证脚本
│   ├── plot_epsa_basemap.py                   # 空白矢量底图绘制脚本
│   └── update_and_verify_epsa.py              # 一键全流程复现脚本（提取/拓扑/配准/验核/出图）
│
└── uploads/                                   # 用户上传原始数据
    └── shelby_power_buses.csv                 # MLGW 电网母线原始数据表（59个节点）
```

---

## ⚡ 核心电网参数 (Shelby Power Grid Summary)

* **电网节点全口径**：共 59 个母线节点（8 个电源/门站，37 个实际带负荷变电站，14 个虚拟联络节点）。
* **全县基准负荷总计**：**1,003 MW**（分布在 37 座变电站中）。
  * 23 kV 电压等级：17 座变电站，负荷合计 **562 MW**。
  * 12 kV 电压等级：20 座变电站，负荷合计 **441 MW**。
* **节点符号标注规范**：
  * 发电厂 / 关口门站（Gens, n=8）：红色实心方形（■），编码 `G1` ~ `G8`。
  * 负荷变电站（Substations, n=37）：蓝色实心圆形（●），编码 `S1` ~ `S37`。

---

## ⏱️ 时间利用调查与停电冲击评估模型 (ATUS 2021–2025)

* **样本库构成**：连续 5 年（2021–2025）田纳西州孟菲斯大都会区样本，涵盖 139 位受访者、2,339 条无缝活动日志。
* **工作日 vs 周末平衡**：工作日 67 人，周末 72 人（消除单年抽样偏差，实现 1:1 平衡）。
* **停电影响严重度指数模型**：
  $$D(t) = \sum_{k=1}^K w_k P_k(t)$$
  * $P_k(t)$：时刻 $t$ 人口从事第 $k$ 类活动的百分比；
  * $w_k$：该活动的电力依赖系数（工作 0.90，购物/教育 0.85，烹饪/家务 0.80，休闲 0.70，睡眠 0.35，出行 0.20）。
* **受阻人·小时（Disrupted Person-Hours, DPH）**：
  $$\text{DPH} = \int_{t_1}^{t_2} \left( \frac{D(t)}{100} \times N_{\text{affected}} \right) dt$$
