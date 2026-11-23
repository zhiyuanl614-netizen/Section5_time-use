"""08—09时20%切负荷情景；python 计算示例受扰指标.py。
依赖与绘制活动曲线.py相同。原始及四张处理表均不修改。
"""
from pathlib import Path
import runpy,tempfile,warnings
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.backends.backend_pdf import PdfPages
ROOT=Path(__file__).resolve().parent
HELP=runpy.run_path(str(ROOT/'绘制活动曲线.py'))
CATS=HELP['CATEGORIES'];CONFIG=HELP['CONFIG']
OUT=ROOT/'scenario_08_09_20pct';OUT.mkdir(exist_ok=True)
rows=[]
for typ in CONFIG:
    df=pd.read_csv(ROOT/'data/derived'/f'atus_hourly_mean_minutes_{typ}.csv')
    df=df[df['sample'].eq('memphis_msa') & df.clock_hour.eq(8)]
    assert len(df)==(2 if typ=='overall' else 4)
    for _,r in df.iterrows():
        for cat,label in CATS:
            m=float(r[cat+'_minutes']);p=.2*m/60
            rows.append(dict(scenario='example_08_09_20pct',sample=r['sample'],day_type=r.day_type,
                dimension=r.dimension,group=r['group'],time_start='08:00',time_end='09:00',
                load_shed_mw=300,baseline_demand_mw=1500,load_shed_fraction=.2,
                activity=cat,activity_label=label,mean_activity_minutes=m,activity_time_share=m/60,
                potential_disruption_index=p,index_scaled_100=p*100,
                n=r.n,n_eff=r.n_eff))
data=pd.DataFrame(rows)
assert len(data)==150
assert np.allclose(data.groupby(['dimension','group','day_type']).potential_disruption_index.sum(),.2)
data.to_csv(OUT/'08至09时_20pct_活动潜在受扰指数.csv',index=False,encoding='utf-8-sig')
with tempfile.TemporaryDirectory() as temp,warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter('always');font=HELP['get_font'](temp);fp=FontProperties(fname=str(font))
    plt.rcParams.update({'axes.unicode_minus':False,'pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False})
    xmax=np.ceil(data.potential_disruption_index.max()*1.18*100)/100
    with PdfPages(OUT/'孟菲斯都会区_08至09时_潜在受扰指数.pdf') as pdf:
        for typ,(title,groups) in CONFIG.items():
            fig,axes=plt.subplots(1,len(groups),figsize=(15,10),squeeze=False)
            dim={'overall':'overall','sex':'sex','age':'age2'}[typ]
            for ax,(g,gl) in zip(axes.flat,groups):
                q=data[data.dimension.eq(dim)&data['group'].eq(g)]
                y=np.arange(len(CATS))
                for day,dl,offset,color in [('weekday','工作日',-.19,'#1768AC'),('weekend','周末',.19,'#D16B20')]:
                    d=q[q.day_type.eq(day)].set_index('activity').loc[[c for c,_ in CATS]]
                    bars=ax.barh(y+offset,d.potential_disruption_index,height=.34,color=color,label=dl)
                    for bar,v in zip(bars,d.potential_disruption_index):
                        ax.text(v+.00055,bar.get_y()+bar.get_height()/2,f'{v:.3f}',va='center',fontproperties=fp,fontsize=8)
                ax.set_yticks(y);ax.set_yticklabels([label for _,label in CATS],fontproperties=fp,fontsize=11)
                ax.invert_yaxis();ax.set_xlim(0,xmax);ax.grid(axis='x',alpha=.17);ax.set_axisbelow(True)
                ax.set_title(gl,fontproperties=fp,fontsize=15,pad=12)
                ax.set_xlabel('活动潜在受扰指数（无量纲）',fontproperties=fp,fontsize=12,labelpad=10)
                for t in ax.get_xticklabels():t.set_fontproperties(fp)
                ax.legend(prop=fp,frameon=False,loc='lower right')
            fig.text(.04,.956,f'孟菲斯都会区 | 08:00—09:00 | {title}',fontproperties=fp,fontsize=22,color='#16324F')
            fig.text(.04,.918,'示例：切负荷300 MW，占无故障需求20%（对应需求1500 MW）；不是实际故障观测。',fontproperties=fp,fontsize=11,color='#526579')
            fig.text(.04,.064,'计算：切负荷率 × 小时活动时间份额；以活动结构对供电缺额进行线性加权，不作人口暴露换算。',fontproperties=fp,fontsize=11,color='#526579')
            fig.text(.04,.035,'各组指数合计0.20；不是中断概率或人数比例。0值仅表示样本该时段未观察到该活动。',fontproperties=fp,fontsize=11,color='#526579')
            fig.subplots_adjust(left=.19,right=.96,bottom=.15,top=.85,wspace=.65)
            fig.savefig(OUT/f'{typ}_08至09时_潜在受扰指数.png',dpi=200);pdf.savefig(fig);plt.close(fig)
    missing=[str(w.message) for w in caught if 'Glyph' in str(w.message) and 'missing' in str(w.message)]
    assert not missing,missing
report='''# 08:00—09:00活动潜在受扰指数：20%切负荷示例

## 情景与含义

仅计算孟菲斯都会区样本、08:00—09:00。切负荷300 MW，切负荷占无故障需求20%，对应基准需求1500 MW；持续1小时对应ENS 300 MWh。这是用户确认的示例，不是实测电网故障；不将其他小时填零或推定为无故障。工作日/周末是两个替代情景，不是同一次故障同时发生在两类日期。

指数 I[k,h] = alpha[h] × mean_minutes[k,h] / 60，本示例alpha=0.20。

将活动时间份额作为线性权重，对供电缺额程度进行时序耦合表征。该式是研究指标的定义，不是实际事件概率模型，不假设负荷削减率等于人口暴露比例，也不估计实际失供人数。未识别活动特定电力依赖或受阻系数，不能解释为实际活动损失。15个分量（14个实质活动及残余类）合计0.20，因此不能用合计判断哪组综合影响更严重。

每个性别或年龄组采用同样20%的电网切负荷情景进行活动结构加权，组间差异仅来自活动时间分配，不代表差异化失供或脆弱性。所有活动均值含0分钟受访者。实际观察为0不代表需求不存在。当前无正式设计置信区间；分组样本较小，不作显著性推断。

## 总体结果

| 活动 | 工作日均分钟 | 工作日指数 | 周末均分钟 | 周末指数 |
|---|---:|---:|---:|---:|
'''
a=data[data.dimension.eq('overall')]
for cat,label in CATS:
    x=a[a.activity.eq(cat)].set_index('day_type');w=x.loc['weekday'];e=x.loc['weekend']
    report+=f'| {label} | {w.mean_activity_minutes:.3f} | {w.potential_disruption_index:.3f} | {e.mean_activity_minutes:.3f} | {e.potential_disruption_index:.3f} |\n'
report+='| 合计 | 60.000 | 0.200 | 60.000 | 0.200 |\n\n## 各组主要潜在受扰活动\n\n'
for (dim,g,day),d in data.groupby(['dimension','group','day_type']):
    top=d.nlargest(3,'potential_disruption_index')
    report+=f'- {dim} / {g} / {day}（n={int(d.iloc[0].n)}，n_eff={d.iloc[0].n_eff:.1f}）：'+'；'.join(f'{r.activity_label} {r.potential_disruption_index:.4f}' for r in top.itertuples())+'。\n'
report+='''
## 文件与验证

- CSV含150行：10个样本分组与日类型组合 × 15个活动分量。potential_disruption_index为无量纲指数；index_scaled_100仅为指数乘100的展示缩放，不是百分概率。图表使用原始0—1指数。
- PDF共3页（总体、性别、年龄），另附3张PNG；所有图采用一致横轴尺度。
- 校验每组指标合计为0.20；未发现中文缺字警告。
- 情景结果单独存放，不改动原有4张处理后CSV及上游摘录。脚本为项目根目录的`计算示例受扰指标.py`，依赖`绘制活动曲线.py`的字体与类别配置。
'''
(OUT/'情景结果说明.md').write_text(report,encoding='utf-8')
print(a[['day_type','activity_label','mean_activity_minutes','index_scaled_100']].to_string(index=False))
print('Validated 150 rows, 10 group sums = 0.20; PDF + PNGs generated without missing glyphs.')
