"""从现存三张CSV绘制孟菲斯都会区曲线。依赖：pandas numpy matplotlib fonttools。
运行：python 绘制活动曲线.py；不修改输入数据。
中文字体：优先提取系统Noto简体中文字体；也可用环境变量ATUS_CJK_FONT指定中文TTF/OTF。
"""
from pathlib import Path
import os
import tempfile
import warnings
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.backends.backend_pdf import PdfPages
from fontTools.ttLib import TTCollection

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'figures'
OUT.mkdir(exist_ok=True)
CATEGORIES = [
 ('sleep','睡眠'),('personal_care','个人卫生与自我护理'),
 ('eating_drinking','用餐与饮食'),('travel','交通出行'),
 ('work','劳动就业与求职'),('education','学习教育'),
 ('housework','家务劳动与家庭管理'),('caregiving','陪伴与照料亲友'),
 ('shopping_services','购买商品或服务'),('medical_services','看病就医'),
 ('exercise','运动健身'),('leisure','文化休闲娱乐'),
 ('socializing','社会交往'),('public_participation','公共与社会参与'),
 ('unclassified','其他与无法识别')]
CONFIG = {
 'overall':('总体', [('all','总体')]),
 'sex':('性别分组', [('male','男性'),('female','女性')]),
 'age':('年龄分组', [('15-64','15至64岁'),('65+','65岁及以上')])}

def get_font(temp):
    custom = os.getenv('ATUS_CJK_FONT')
    if custom:
        return Path(custom)
    src = Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    if not src.exists():
        raise RuntimeError('缺少中文字体。请设置ATUS_CJK_FONT为支持中文的TTF/OTF文件路径。')
    collection = TTCollection(src)
    for f in collection.fonts:
        names = [n.toUnicode() for n in f['name'].names if n.nameID in (1,16)]
        if 'Noto Sans CJK SC' in names:
            dest = Path(temp) / 'NotoSansCJK-SC.otf'
            f.save(dest)
            collection.close()
            return dest
    collection.close()
    raise RuntimeError('字体集合中未找到简体中文SC字型。')

def main():
    tables = {k: pd.read_csv(ROOT/'data'/'derived'/f'atus_hourly_mean_minutes_{k}.csv') for k in CONFIG}
    tables = {k: d[d['sample'].eq('memphis_msa')].copy() for k,d in tables.items()}
    limits = {c: min(60, max(1, max(t[c+'_minutes'].max() for t in tables.values())*1.12)) for c,_ in CATEGORIES}
    with tempfile.TemporaryDirectory() as temp, warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter('always')
        font_path = get_font(temp)
        fp = FontProperties(fname=str(font_path))
        plt.rcParams.update({'axes.unicode_minus':False, 'pdf.fonttype':42,
            'ps.fonttype':42, 'font.size':10, 'axes.spines.top':False,
            'axes.spines.right':False, 'savefig.facecolor':'white'})
        with PdfPages(OUT/'孟菲斯都会区_十四类逐小时活动曲线.pdf') as pdf:
            for kind,(title,groups) in CONFIG.items():
                data = tables[kind]
                fig, axes = plt.subplots(4,4,figsize=(18,13.5))
                for ax,(cat,label) in zip(axes.flat,CATEGORIES):
                    for gi,(group,group_label) in enumerate(groups):
                        for day,dl,style in [('weekday','工作日','-'),('weekend','周末','--')]:
                            q = data[data['group'].eq(group)&data.day_type.eq(day)].sort_values('clock_hour')
                            assert len(q)==24 and q.clock_hour.nunique()==24
                            color = ('#1768AC' if day=='weekday' else '#D16B20') if kind=='overall' else ['#1768AC','#B44869'][gi]
                            legend = dl if kind=='overall' else f'{group_label} / {dl}'
                            ax.plot(q.clock_hour+0.5,q[cat+'_minutes'],color=color,ls=style,lw=1.8,
                                    marker='o',ms=2.2,label=legend)
                    ax.set_title(label,fontproperties=fp,fontsize=12,pad=12,loc='left')
                    ax.set_xlim(0,24); ax.set_ylim(0,limits[cat])
                    ax.set_xticks([0,6,12,18,24]);ax.set_xticklabels(['00','06','12','18','24'])
                    ax.tick_params(axis='both',labelsize=9,pad=4)
                    ax.grid(axis='y',color='#DDE3EA',lw=.7);ax.set_axisbelow(True)
                    for text in ax.get_xticklabels()+ax.get_yticklabels()+[ax.yaxis.get_offset_text()]:
                        text.set_fontproperties(fp);text.set_fontsize(9)
                la = axes.flat[-1];la.axis('off')
                handles,labels = axes.flat[0].get_legend_handles_labels()
                la.legend(handles,labels,loc='upper left',prop=FontProperties(fname=str(font_path),size=11),
                          frameon=False,handlelength=3,labelspacing=1.2,bbox_to_anchor=(0,.98))
                la.text(0,0,'各活动纵轴不同；\n同一活动跨图纵轴一致。',
                        transform=la.transAxes,fontproperties=fp,fontsize=10,color='#475569',va='bottom',linespacing=1.6)
                fig.text(.065,.966,f'孟菲斯都会区 | {title}',fontproperties=fp,fontsize=24,color='#16324F')
                fig.text(.065,.935,'ATUS 2021至2025年合并摘录 · 14类活动及残余类 · 全体对应受访者加权平均',
                         fontproperties=fp,fontsize=12,color='#526579')
                fig.text(.015,.51,'每人每小时平均活动分钟',rotation=90,ha='center',va='center',fontproperties=fp,fontsize=13)
                fig.text(.52,.068,'自然钟点（小时均值绘于区间中点）',ha='center',fontproperties=fp,fontsize=12)
                fig.text(.065,.035,'说明：包含未参与该活动者的零分钟；折线仅连接小时均值，不做平滑，不表示置信区间。',
                         fontproperties=fp,fontsize=10,color='#526579')
                fig.text(.065,.014,'日记从04时起记录24小时，00至04时沿用整份日记的日类型。曲线不表示停电中断时长或受扰概率。',
                         fontproperties=fp,fontsize=10,color='#526579')
                fig.subplots_adjust(left=.065,right=.98,top=.875,bottom=.13,hspace=.58,wspace=.30)
                fig.savefig(OUT/f'memphis_msa_{kind}_十四类曲线.png',dpi=200)
                pdf.savefig(fig)
                plt.close(fig)
        missing = [str(w.message) for w in captured if 'Glyph' in str(w.message) and 'missing' in str(w.message)]
        if missing:
            raise RuntimeError('存在缺失字形：'+'; '.join(sorted(set(missing))))
        print('已生成3张PNG与3页PDF；未发现缺失字形警告。中文字体：Noto Sans CJK SC（或用户指定字体）。')

if __name__ == '__main__':
    main()
