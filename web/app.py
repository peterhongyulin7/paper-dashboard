# -*- coding: utf-8 -*-
"""
原纸海关数据 · 交互网页版
老板端: 选地区/国家 + 进出口方向 + 起止月份 → 实时出图
维护端: 每月把新 CSV 传到 data/进口 和 data/出口 文件夹即可
"""
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import matplotlib.cm as cm
import glob, os

# ==================== 页面设置 ====================
st.set_page_config(page_title="原纸海关数据看板", page_icon="📊", layout="wide")

# ==================== 中文字体 ====================
# 云端 Linux 用打包进仓库的字体文件; 本地 Mac 用系统字体
FONT_CANDIDATES = [
    os.path.join(os.path.dirname(__file__), 'fonts', 'NotoSansSC-Regular.otf'),
    '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
    '/System/Library/Fonts/PingFang.ttc',
]
for fp in FONT_CANDIDATES:
    if os.path.exists(fp):
        try:
            fm.fontManager.addfont(fp)
        except Exception:
            pass
plt.rcParams['font.sans-serif'] = [
    'Noto Sans SC', 'Noto Sans CJK JP', 'Noto Sans CJK SC',
    'PingFang SC', 'Arial Unicode MS', 'SimHei',
]
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['axes.unicode_minus'] = False

# ==================== 地区分组 ====================
REGIONS = {
    "东南亚": ["越南","马来西亚","泰国","印度尼西亚","菲律宾","新加坡","缅甸","柬埔寨","老挝","文莱","东帝汶"],
    "东北亚": ["日本","韩国","中国台湾","中国香港","中国澳门","蒙古","朝鲜"],
    "南亚": ["印度","巴基斯坦","孟加拉国","斯里兰卡","尼泊尔","马尔代夫","不丹","阿富汗"],
    "西欧发达": ["德国","法国","英国","荷兰","比利时","意大利","西班牙","瑞典","芬兰","奥地利",
              "瑞士","丹麦","爱尔兰","葡萄牙","挪威","卢森堡","希腊","冰岛","马耳他","塞浦路斯"],
    "中东欧独联体": ["俄罗斯","波兰","捷克","乌克兰","白俄罗斯","罗马尼亚","匈牙利","斯洛伐克",
                "保加利亚","克罗地亚","斯洛文尼亚","塞尔维亚","爱沙尼亚","拉脱维亚","立陶宛",
                "波斯尼亚和黑塞哥维那","北马其顿","黑山","阿尔巴尼亚","摩尔多瓦","哈萨克斯坦",
                "乌兹别克斯坦","阿塞拜疆","格鲁吉亚","亚美尼亚","土库曼斯坦","吉尔吉斯斯坦","塔吉克斯坦"],
    "北美": ["美国","加拿大","墨西哥"],
    "中东": ["土耳其","沙特阿拉伯","阿联酋","以色列","伊朗","卡塔尔","科威特","阿曼","巴林",
            "约旦","黎巴嫩","伊拉克","叙利亚","也门","巴勒斯坦"],
}

# ==================== 数据加载 (带缓存) ====================
BASE = os.path.dirname(os.path.abspath(__file__))

@st.cache_data
def load(direction):
    """direction: '进口' or '出口' → 读 data/进口 或 data/出口 下全部 CSV"""
    folder = os.path.join(BASE, 'data', direction)
    files = sorted(glob.glob(os.path.join(folder, '*.csv')))
    if not files:
        return None
    frames = []
    for f in files:
        try:
            df = pd.read_csv(f, encoding='gbk')
        except Exception:
            df = pd.read_csv(f, encoding='utf-8')
        if 'Unnamed: 10' in df.columns:
            df = df.drop(columns=['Unnamed: 10'])
        frames.append(df)
    d = pd.concat(frames, ignore_index=True)
    d['贸易伙伴名称'] = d['贸易伙伴名称'].astype(str).str.strip()
    d['美元'] = d['美元'].astype(str).str.replace(',', '').str.strip().replace('', 0).astype(float)
    d['第一数量'] = d['第一数量'].astype(str).str.replace(',', '').str.strip().replace('', 0).astype(float)
    d['吨'] = d['第一数量'] / 1000
    d['年月'] = pd.to_datetime(d['数据年月'].astype(str), format='%Y%m')
    return d

# ==================== 图函数 ====================
def _filter(d, countries, start, end):
    dd = d[(d['年月'] >= start) & (d['年月'] <= end)].copy()
    if countries is not None:
        dd = dd[dd['贸易伙伴名称'].isin(countries)]
    return dd

def fig_trend(d, countries, title, sub, start, end):
    dd = _filter(d, countries, start, end)
    m = dd.groupby('年月')['吨'].sum().reset_index().sort_values('年月')
    m['MA12'] = m['吨'].rolling(12, min_periods=1).mean()
    fig, ax = plt.subplots(figsize=(11, 4.5))
    ax.fill_between(m['年月'], m['吨'], color='#5a9bd5', alpha=0.35)
    ax.plot(m['年月'], m['吨'], color='#5a9bd5', lw=1.3)
    ax.plot(m['年月'], m['MA12'], color='#c0392b', lw=2.4)
    ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
    ax.text(0.5, 1.02, sub, transform=ax.transAxes, ha='center', fontsize=8.5, color='#666')
    ax.set_ylabel('吨'); ax.grid(axis='y', alpha=0.3)
    ax.spines[['top', 'right']].set_visible(False)
    fig.tight_layout(); return fig

def fig_yoy(d, countries, title, sub, start, end):
    dd = d.copy()
    if countries is not None:
        dd = dd[dd['贸易伙伴名称'].isin(countries)]
    m = dd.groupby('年月')['吨'].sum().reset_index().sort_values('年月')
    m['yoy'] = (m['吨'] / m['吨'].shift(12) - 1) * 100
    m = m[(m['年月'] >= start) & (m['年月'] <= end)].dropna(subset=['yoy'])
    colors = ['#27ae60' if v >= 0 else '#c0392b' for v in m['yoy']]
    fig, ax = plt.subplots(figsize=(11, 4))
    ax.bar(m['年月'], m['yoy'], width=20, color=colors, alpha=0.85)
    ax.axhline(0, color='#333', lw=0.8)
    ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
    ax.text(0.5, 1.03, sub, transform=ax.transAxes, ha='center', fontsize=8.5, color='#666')
    ax.set_ylabel('同比 %'); ax.grid(axis='y', alpha=0.3)
    ax.spines[['top', 'right']].set_visible(False)
    fig.tight_layout(); return fig

def fig_structure(d, countries, title, sub, start, end):
    dd = _filter(d, countries, start, end)
    topN = dd.groupby('贸易伙伴名称')['吨'].sum().sort_values(ascending=False).head(8).index.tolist()
    dd['g'] = dd['贸易伙伴名称'].where(dd['贸易伙伴名称'].isin(topN), '其他')
    piv = dd.groupby(['年月', 'g'])['吨'].sum().unstack(fill_value=0)
    order = [c for c in topN + ['其他'] if c in piv.columns]
    piv = piv[order]
    fig, ax = plt.subplots(figsize=(11, 5))
    colors = list(cm.tab20.colors)[:len(piv.columns)]
    ax.stackplot(piv.index, [piv[c] for c in piv.columns], labels=list(piv.columns), colors=colors, alpha=0.85)
    ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
    ax.text(0.5, 1.02, sub, transform=ax.transAxes, ha='center', fontsize=8.5, color='#666')
    ax.set_ylabel('吨'); ax.legend(loc='upper left', fontsize=8, ncol=3, framealpha=0.9)
    ax.grid(axis='y', alpha=0.3); ax.spines[['top', 'right']].set_visible(False)
    fig.tight_layout(); return fig

def fig_net(imp, exp, countries, title, sub, start, end, export=False):
    def monthly(d):
        dd = _filter(d, countries, start, end)
        return dd.groupby('年月')['吨'].sum()
    mi, me = monthly(imp), monthly(exp)
    idx = mi.index.union(me.index)
    if export:
        net = me.reindex(idx, fill_value=0) - mi.reindex(idx, fill_value=0)
        up_color, dn_color = '#27ae60', '#c0392b'
    else:
        net = mi.reindex(idx, fill_value=0) - me.reindex(idx, fill_value=0)
        up_color, dn_color = '#5a9bd5', '#c0392b'
    net = net.reset_index(); net.columns = ['年月', 'v']; net = net.sort_values('年月')
    fig, ax = plt.subplots(figsize=(11, 4.5))
    pos = net['v'] >= 0
    ax.fill_between(net['年月'], net['v'], 0, where=pos, color=up_color, alpha=0.4)
    ax.fill_between(net['年月'], net['v'], 0, where=~pos, color=dn_color, alpha=0.4)
    ax.plot(net['年月'], net['v'], color='#c0392b', lw=2)
    ax.axhline(0, color='#333', lw=1)
    ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
    ax.text(0.5, 1.02, sub, transform=ax.transAxes, ha='center', fontsize=8.5, color='#666')
    ax.set_ylabel('吨'); ax.grid(axis='y', alpha=0.3)
    ax.spines[['top', 'right']].set_visible(False)
    fig.tight_layout(); return fig

def fig_price(d, countries, title, sub, start, end):
    dd = _filter(d, countries, start, end).copy()
    dd['up'] = dd['美元'] / dd['第一数量'].replace(0, pd.NA)
    dd = dd[(dd['up'].isna()) | (dd['up'] <= 10)]
    m = dd.groupby('年月').agg(美元=('美元', 'sum'), 吨=('吨', 'sum')).reset_index()
    m['均价'] = m['美元'] / (m['吨'] * 1000)
    fig, ax = plt.subplots(figsize=(11, 4))
    ax.plot(m['年月'], m['均价'], color='#8e44ad', lw=2.2, marker='o', markersize=3)
    ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
    ax.text(0.5, 1.03, sub, transform=ax.transAxes, ha='center', fontsize=8.5, color='#666')
    ax.set_ylabel('美元/千克'); ax.grid(axis='y', alpha=0.3)
    ax.spines[['top', 'right']].set_visible(False)
    fig.tight_layout(); return fig

# ==================== 界面 ====================
st.title("📊 原纸海关数据看板")

IMP = load('进口')
EXP = load('出口')

if IMP is None or EXP is None:
    st.error("⚠️ 未找到数据。请把进口 CSV 放到 data/进口/ 文件夹，出口 CSV 放到 data/出口/ 文件夹。")
    st.stop()

# ---- 侧边栏: 老板的选择 ----
with st.sidebar:
    st.header("筛选条件")

    # 1. 地区/国家选择
    mode = st.radio("看哪个范围", ["按地区", "全球总体", "单个国家"], index=0)
    if mode == "按地区":
        region = st.selectbox("选择地区", list(REGIONS.keys()))
        countries = REGIONS[region]
        area_name = region
    elif mode == "全球总体":
        countries = None
        area_name = "全球"
    else:
        all_c = sorted(set(IMP['贸易伙伴名称']) | set(EXP['贸易伙伴名称']))
        pick = st.selectbox("选择国家/地区", all_c)
        countries = [pick]
        area_name = pick

    # 2. 起止月份 (滑块)
    all_months = sorted(set(IMP['年月']) | set(EXP['年月']))
    min_m, max_m = all_months[0], all_months[-1]
    start, end = st.select_slider(
        "时间范围",
        options=all_months,
        value=(all_months[max(0, len(all_months) - 24)], max_m),  # 默认近24个月
        format_func=lambda d: d.strftime('%Y-%m'),
    )

    st.caption(f"数据范围: {min_m.strftime('%Y-%m')} ~ {max_m.strftime('%Y-%m')}")

# ---- 主区: 图表 ----
st.caption(f"当前查看: **{area_name}**  |  时间: {start.strftime('%Y-%m')} ~ {end.strftime('%Y-%m')}")

tab1, tab2, tab3 = st.tabs(["📈 进口", "📤 出口", "⚖️ 净方向 & 价格"])

with tab1:
    st.pyplot(fig_trend(IMP, countries, f"中国从{area_name}进口原纸·月度量",
                        "红线=12个月移动平均，看大趋势", start, end))
    st.pyplot(fig_yoy(IMP, countries, f"中国从{area_name}进口·同比增速",
                      "与去年同月比，绿=增加 红=减少", start, end))
    st.pyplot(fig_structure(IMP, countries, f"中国从{area_name}进口·来源国构成",
                            "看从哪些国家买，份额有无转移", start, end))

with tab2:
    st.pyplot(fig_trend(EXP, countries, f"中国向{area_name}出口原纸·月度量",
                        "红线=12个月移动平均，看大趋势", start, end))
    st.pyplot(fig_yoy(EXP, countries, f"中国向{area_name}出口·同比增速",
                      "与去年同月比，绿=增加 红=减少", start, end))
    st.pyplot(fig_structure(EXP, countries, f"中国向{area_name}出口·目的国构成",
                            "看卖到哪些国家", start, end))

with tab3:
    st.pyplot(fig_net(IMP, EXP, countries, f"中国从{area_name}净进口原纸(进口−出口)",
                      "在0上方=中国是买方(净进口)，跌破0=中国变卖方", start, end, export=False))
    st.pyplot(fig_net(IMP, EXP, countries, f"中国向{area_name}净出口原纸(出口−进口)",
                      "在0上方=中国是卖方(净出口)，跌破0=中国是买方", start, end, export=True))
    st.pyplot(fig_price(IMP, countries, f"中国从{area_name}进口原纸·到岸均价(涨价监测)",
                        "单价=金额÷重量，加权均价已剔除样品异常", start, end))
