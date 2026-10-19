# 研究方案：灾害电网损失份额与 ATUS 活动影响的耦合评估

## ——以田纳西州谢尔比县 / 孟菲斯 MLGW 为案例

---

## 1. 问题与定位

### 1.1 科学问题

灾害（尤其是地震情景）导致的电网故障，工程侧常输出「切多少负荷、坏多少站、过载多少」，社会侧常有「人口暴露」或「活动基线」，但缺少可运算的桥梁，使 **未服务功率/能量** 无法稳定映射为 **人类活动受损**。

### 1.2 研究目标

在谢尔比县既有 EPSA/母线与 ATUS 2021–2025 池化数据上，建立：

$$
\text{灾害/故障} \;\rightarrow\; L_i,\ \mathrm{ENS}
\;\rightarrow\; \alpha_i=\min\!\bigl(1,L_i/P_i\bigr)
\;\rightarrow\; D(t),\ \mathrm{DPH}
$$

- **主创新**：TUS × 电网故障 → 人类活动影响  
- **支撑层**：人口社会经济数据仅作暴露与稳健性，不作平行主线  

### 1.3 贡献边界（写作时写清）

- ATUS 提供 **常态活动基线**，非停电日记；结果为情景估计。  
- 电网侧终点取文献标准服务出口（切负荷 / ENS），不以「损坏站数」为社会接口。  

---

## 2. 总体框架（四层）

| 层 | 内容 | 出口（文献对齐） |
|----|------|------------------|
| **L0 灾害** | 情景地震 / 给定 contingency（可先情景后概率） | PGA 场或故障集 |
| **L1 电网物理—运行** | 易损性 → 拓扑/潮流/切负荷 | 站损坏、过载（过程）；**\(L_i\) MW、ENS MWh**（主） |
| **L2 空间暴露** | EPSA/母线负荷 \(P_i\)、人口 \(N_i\) | \(\alpha_i\)、受影响人口 |
| **L3 人类社会** | ATUS \(D(t)\)；可选 VOLL | **DPH**；附录货币损失 |

```text
灾害强度 / Contingency
        ↓  fragility + 连通/潮流/OPF
  变电站损坏 · 线路过载（诊断）
        ↓
  切负荷 L_i(t) · ENS（电网主出口）
        ↓  α_i = L_i / P_i
  受影响份额 × 人口 N_i（最小社会经济层）
        ↓  ATUS 活动基线
  D(t) · DPH（本研究主社会出口）
        ↓ 可选
  VOLL(t)×EUE（工程对照）
```

### 2.1 灾害—电网文献出口分层（对齐用）

| 层级 | 典型出口 | 在本研究中的角色 |
|------|----------|------------------|
| 物理损坏 | 变电站/设备损坏数、fragility、站剩余传输容量 | **过程诊断**，解释因 |
| 拓扑连通 | 退出线路数、孤岛、连通损失 | 过程诊断 |
| 运行性能 | **切负荷 MW**、线路过载率、电压越限、级联规模 | 过载为机制；**切负荷为电网主出口** |
| 服务—时间 | **ENS/EENS (MWh)**、恢复时间、韧性曲线面积 | **综合严重度主出口** |
| 风险标量 | EAFL、情景概率×后果 | 后续扩展，非首篇必需 |

**要点**：变电站损坏是因，过载是机制，切负荷/ENS 是果（接到人类社会的接口）。

---

## 3. 数据与现有资产

| 类型 | 资产 | 用途 |
|------|------|------|
| 电网 | `uploads/shelby_power_buses.csv`（59 母线，负荷合计约 1003 MW）；`data/vector/shelby_power_*.geojson` | \(P_i\)、节点角色、切负荷挂接 |
| 服务区 | `data/vector/shelby_epsa.geojson`（约 36 区，含 `restor_day`、`impact_zn` 等） | 空间聚合、与 MCEER 叙事衔接 |
| 边界 | `data/boundary/shelby_county_osm.json` | 裁剪与制图 |
| 活动 | `data/atus_pooled_2021_2025/`：Shelby TN 约 139 人 / 2339 活动；工作日 67、周末 72 | \(D(t)\)、分层 |
| 理论源 | `docs/MCEER-98-MN02.pdf` | EPSA/社会经济影响传统锚点 |
| 待补（最小） | Census/ACS 块组人口 ∩ EPSA → \(N_i\)；可选 SVI | L2 暴露 |
| 待建（电网） | 地震/ contingency 下的 \(L_i\) 或标准切负荷情景表 | L1 输入 |

**工程注意**：部分脚本仍硬编码 Linux 路径 `/home/user/...`，本地复现前需改为相对路径。

---

## 4. 方法设计

### 4.1 L1 电网（对齐灾害—电网文献出口）

**对接到社会层的必需交付物**

- 各负荷母线/EPSA：\(L_i\)（MW）或 \(L_i(t)\)  
- 事件级：\(\mathrm{ENS}=\int\sum_i L_i(t)\,\mathrm{d}t\)（MWh）  
- 诊断附表：损坏变电站数、过载线路数/最大负载率、恢复时间（若做韧性曲线）  

**实现路径（由易到难）**

1. **近端可发表**：透明情景切负荷表（按电压等级、影响区、恢复日等加权分配总失负荷），不宣称完整地震仿真。  
2. **加强版**：fragility（MCEER/Memphis 设备）→ 蒙特卡洛损坏 → DC-OPF/切负荷 → \(L_i\) 分布。  
3. **完整版**：hazard 曲线 + EAFL —— 可作后续论文，非首篇必需。  

中间量「过载多少、坏多少站」写入机制解释节，**不作为接 TUS 的接口**。

### 4.2 L2 空间桥梁

$$
\alpha_i=\min\bigl(1,\ L_i/P_i\bigr)
$$

- 全站失压：\(\alpha_i=1\)  
- 少供 20%/50%：连续故障强度（解决「故障出口是少发功率」的问题）  
- \(N_i\)：Census ∩ EPSA（最小必要社会经济数据）  

### 4.3 L3 活动影响（主创新）

沿用现有活动分类与电力依赖权重 \(w_k\)：

$$
D(t)=\sum_k w_k P_k(t)
$$

$$
\mathrm{DPH}=\sum_i\int_{t_1}^{t_2}\alpha_i(t)\cdot\frac{D(t)}{100}\cdot N_i\,\mathrm{d}t
$$

- 分别估计工作日/周末 \(D(t)\)  
- 情景矩阵：故障强度（0/20%/50%/100%）× 时段（晨峰/午间/晚峰/夜间）× 日类型  

**可选对照（非主叙事）**

Leahy–Tol 式：由 ATUS 估时间价值 \(V(t)\)，除以区域负荷 \(E(t)\) 得 \(\mathrm{VOLL}(t)\)，再 \(\sum\mathrm{EUE}(t)\cdot\mathrm{VOLL}(t)\)。

### 4.4 不建议作为首篇主结果

- 死亡率/急诊就诊（无健康监测数据）  
- 全国平均 CIC 直接套用而无地方 \(\alpha\)  
- 宣称 ATUS 观测到真实停电适应行为  

---

## 5. 标准分析情景

| ID | 电网侧设定 | 社会侧关注 |
|----|------------|------------|
| S1 | 单一关键 EPSA 全失压 | 空间热点 |
| S2 | 全县等比例少供 20% / 50% | 强度敏感性 |
| S3 | 高峰（10:00–16:00）vs 凌晨同等 ENS | 时刻敏感性（体现 TUS 价值） |
| S4 | 工作日 vs 周末，同 \(\alpha\) | 日类型 |
| S5 |（可选）高 SVI 区优先失电 | 公平附录 |

**成败标准**：读者能看出同等 MWh 在午间工作日与凌晨的 DPH 量级差异来自 ATUS 活动结构，而非随意权重。

---

## 6. 预期成果与论文结构

### 6.1 建议正文结构

1. 引言：电网服务出口 vs 社会活动出口的断裂  
2. 相关工作：灾害—电网指标；TUS—能源；停电社会经济（点明缺口）  
3. 案例与数据：Shelby EPSA + ATUS 池化  
4. 方法：\(L\to\alpha\to D/\mathrm{DPH}\)（+ 可选 VOLL）  
5. 结果：情景表、空间图、分时曲线  
6. 讨论：局限（基线非停电观测、\(\alpha\) 比例假设）、政策含义  
7. 结论  

### 6.2 图表与数据产品

- 框架图；EPSA + \(L_i\)/\(\alpha\) 图；\(D(t)\) 与 DPH 情景对比；敏感性图  
- 母线/EPSA 级表：\(P_i, L_i, \alpha_i, N_i, \mathrm{DPH}\)  
- 分钟或小时级：\(D_{\mathrm{wd}}(t),\ D_{\mathrm{we}}(t)\)  

---

## 7. 实施路线（约 4–6 个月可出初稿）

| 阶段 | 时间 | 任务 |
|------|------|------|
| P0 | 1–2 周 | 脚本路径本地化；复现 \(D(t)\)；固定权重与活动分类 |
| P1 | 2–3 周 | Census → \(N_i\)；定义 S1–S4 切负荷表；实现 \(\alpha\)–DPH |
| P2 | 3–4 周 | 制图、敏感性、与「仅人口暴露」对比 |
| P3 | 并行 | 精读核心文献；撰写方法与相关工作 |
| P4 | 可选加强 | fragility + OPF 替换情景切负荷；VOLL 附录 |
| P5 | 4–6 周 | 初稿、内部审、投稿 |

---

## 8. 风险与对策

| 风险 | 对策 |
|------|------|
| 无完整地震潮流仿真 | 首篇用透明情景 \(L_i\)；声明为上限/下界包络 |
| ATUS 样本较小（约 n=139） | 强调五年池化与日类型平衡；bootstrap 置信带；MSA 对照 |
| \(\alpha=L/P\) 假设偏粗 | 讨论轮停假设；附录非均匀失电情景 |
| 审稿要求货币指标 | VOLL × EUE 作附录；正文坚持活动主指标 |

---

## 9. 一句话执行摘要

做一篇以谢尔比为案例的方法论文：把灾害—电网文献的标准出口（\(L_i\)/ENS）经 \(\alpha=L/P\) 接到地方 ATUS 的 \(D(t)\)/DPH；人口数据只服务于 \(N_i\)；变电站损坏与线路过载写在机制层；货币 VOLL 作附录对照。

---

## 10. 建议精读文献条目

标注：★★★ 必读｜★★ 强烈建议｜★ 扩展

### A. 灾害 → 电网：出口是什么（切负荷 / ENS / 损坏 / 过载）

1. ★★★ Shinozuka, M., Chang, S. E., Eguchi, R. T., Abrams, D. P., Hwang, H. H. M., & Rose, A. (1997). Advances in earthquake loss estimation and application to Memphis, Tennessee. *Earthquake Spectra*, *13*(4), 739–758. https://doi.org/10.1193/1.1585978  

2. ★★★ Shinozuka, M., Dong, X., Jin, X., & Cheng, T.-C. (2007). Serviceability assessment of electrical power transmission systems under probabilistically stated seismic hazards: Case study for Shelby County, Tennessee. *Structure and Infrastructure Engineering*. https://doi.org/10.1080/15732470701773358  

3. ★★★ Hwang, H. H. M., & Huo, J.-R. (1995). *Seismic fragility analysis of equipment and structures in a Memphis electric substation* (NCEER-95-0014). National Center for Earthquake Engineering Research.  

4. ★★★ U.S. Department of Energy. (2010). *New Madrid Seismic Zone Electric Utility Workshop Summary Report*.  

5. ★★★ Shinozuka, M., Rose, A., & Eguchi, R. T. (Eds.). (1998). *Engineering and socioeconomic impacts of earthquakes: An analysis of electricity lifeline disruptions in the New Madrid area* (MCEER-98-MN02). Multidisciplinary Center for Earthquake Engineering Research.（项目 `docs/MCEER-98-MN02.pdf`）  

6. ★★★ Schweikert, A., et al. (2022). Toward models of impact and recovery of the US Western Grid from earthquake events. *Energies*, *15*(24), 9275. https://doi.org/10.3390/en15249275  

7. ★★ Bennett, J. A., et al. (2024). Quantifying the earthquake risk to the electric power transmission system in Los Angeles at the census tract level. *IEEE Access*. https://doi.org/10.1109/ACCESS.2024.3408797  

8. ★★ Liang, H., Blagojević, N., Xie, Q., & Stojadinović, B. (2022). Seismic risk analysis of electrical substations based on the network analysis method. *Earthquake Engineering & Structural Dynamics*. https://doi.org/10.1002/eqe.3695  

9. ★★ Liang, H., et al. Seismic resilience assessment and improvement framework for electrical substations. *Earthquake Engineering & Structural Dynamics*. https://doi.org/10.1002/eqe.3800  

10. ★★ Quantifying the seismic risk for electric power distribution systems. *Structure and Infrastructure Engineering*, *17*(2). https://doi.org/10.1080/15732479.2020.1734030  

11. ★★ Poljanšek, K., Bono, F., & Gutiérrez, E. (2012). Seismic risk assessment of interdependent critical infrastructure systems: The case of European gas and electricity networks. *Earthquake Engineering & Structural Dynamics*. https://doi.org/10.1002/eqe.1118  

12. ★★ Bhusal, N., et al. / NREL. Power system resilience evaluation framework and metric review（NREL preprint 及相关正式发表版本）.  

13. ★ Panteli, M., Mancarella, P., 及相关韧性度量综述（含 graph/vector-based resilience metrics 综述，*Sustainable Cities and Society* 等）.  

14. ★ IEEE PES Task Force. Methods for analysis and quantification of power system resilience（2022 前后报告/论文）.  

### B. TUS / ATUS → 电力与活动（方法同源）

15. ★★★ Muratori, M., Roberts, M. C., Sioshansi, R., Marano, V., & Rizzoni, G. (2013). A highly resolved modeling technique to simulate residential power demand. *Applied Energy*, *107*, 465–473. https://doi.org/10.1016/j.apenergy.2013.02.057  

16. ★★★ Widén, J., & Wäckelgård, E. (2010). A high-resolution stochastic model of domestic activity patterns and electricity demand. *Applied Energy*, *87*(6), 1880–1892. https://doi.org/10.1016/j.apenergy.2009.11.006  

17. ★★ Widén, J., Lundh, M., Vassileva, I., Dahlquist, E., Ellegård, K., & Wäckelgård, E. (2009). Constructing load profiles for household electricity and hot water from time-use data—Modelling approach and validation. *Energy and Buildings*, *41*(7), 753–768. https://doi.org/10.1016/j.enbuild.2009.02.013  

18. ★★ Suomalainen, K., et al. (2021). Creating household occupancy and energy behavioural profiles using national time-use survey data. *Energy and Buildings*. https://doi.org/10.1016/j.enbuild.2021.111507  

19. ★ Anderson, B., et al. (2020). Daily life and demand: An analysis of intra-day variations in residential electricity consumption with time-use data. *Energy Efficiency*. https://doi.org/10.1007/s12053-019-09791-1  

20. ★ U.S. Bureau of Labor Statistics. *American Time Use Survey User’s Guide*；*ATUS Activity Coding Lexicon*. https://www.bls.gov/tus/  

### C. 停电 → 社会影响如何量化（对照本研究出口选择）

21. ★★★ Leahy, E., & Tol, R. S. J. (2011). An estimate of the value of lost load for Ireland. *Energy Policy*, *39*(3), 1514–1523. https://doi.org/10.1016/j.enpol.2010.12.025  

22. ★★★ Alvehag, K., & Söder, L. (2007). An activity-based interruption cost model for households to be used in cost-benefit analysis. *IEEE Lausanne Power Tech*. https://doi.org/10.1109/PCT.2007.4538556  

23. ★★★ Sullivan, M. J., Mercurio, M., & Schellenberg, J. (2009). *Estimated value of service reliability for electric utility customers in the United States* (LBNL-2132E). Lawrence Berkeley National Laboratory.  

24. ★★★ Larsen, P. H., et al. (2018). *Estimating power system interruption costs: A guidebook for electric utilities*. Lawrence Berkeley National Laboratory. https://doi.org/10.2172/1462980  

25. ★★ Gorman, W. (2022). The quest to quantify the value of lost load: A critical review of the economics of power outages. *The Electricity Journal*. https://doi.org/10.1016/j.tej.2022.107187  

26. ★★ Macmillan, M., et al. (2023). Shedding light on the economic costs of long-duration power outages: A review of resilience assessment methods and strategies. *Energy Research & Social Science*. https://doi.org/10.1016/j.erss.2023.103055  

27. ★★ Baik, S., et al. (2025). A method to estimate the economy-wide consequences of widespread, long duration electric power interruptions. *Nature Communications*. https://doi.org/10.1038/s41467-025-58537-4  

28. ★★ Do, V., et al. (2023). Spatiotemporal distribution of power outages with climate events and social vulnerability in the USA. *Nature Communications*, *14*. https://doi.org/10.1038/s41467-023-38084-6  

29. ★★ Casey, J. A., Fukurai, M., Hernández, D., Balsari, S., & Kiang, M. V. (2020). Power outages and community health: A narrative review. *Current Environmental Health Reports*. https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7749027/  

30. ★★ Dugan, J., Byles, D., & Mohagheghi, S. (2023). Understanding the social impacts of power outages in North America: A systematic review. *Environmental Research Letters*. https://doi.org/10.1088/1748-9326/acc7b9  

31. ★ Munasinghe, M. (1980). Costs incurred by residential electricity consumers due to power failures. *Journal of Consumer Research*, *6*(4), 361–369. https://doi.org/10.1086/208779  

32. ★ Hamachi LaCommare, K., & Eto, J. H. (2004). *Understanding the cost of power interruptions to U.S. electricity consumers*. Lawrence Berkeley National Laboratory. https://doi.org/10.2172/834270  

### D. TUS 本体研究语境（写清「TUS 主业不是停电」）

33. ★★ U.S. Bureau of Labor Statistics. *American Time Use Survey Overview*（无酬劳动、性别、休闲、睡眠、照护等应用说明）. https://www.bls.gov/tus/overview.htm  

34. ★ United Nations ESCAP / UN Women. *Harnessing Time-Use Data for Evidence-based Policy…*；Charmes 等全球时间利用汇编相关报告.  

35. ★ Frazis, H., & Stewart, J. 等关于 ATUS 与市场工时、生产率测量的研究.  

---

## 11. 后续可落地工作清单

1. 情景切负荷表模板（对接 `shelby_power_buses.csv`）  
2. \(\alpha\)–DPH 计算规格与结果表字段定义  
3. 论文 Related Work 按 A / B / C 三类的段落提纲  
4. 脚本路径本地化与 \(D(t)\) 复现  

---

*文档根据项目对话整理，对应工作区：`shelby data`。*
