"""严格验证 12 个可疑点 - 走 SSH 代理."""
from __future__ import annotations
import sys, time
from pathlib import Path
from datetime import datetime, timedelta
import pandas as pd

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))

# 强制 SOCKS5
import socket
import socks
socks.set_default_proxy(socks.SOCKS5, "127.0.0.1", 1080)
socket.socket = socks.socksocket

import requests
# 验证
ip = requests.get('https://api.ipify.org?format=json', timeout=10).json()['ip']
print(f"[*] 出口 IP: {ip}")
print(f"[*] 系统时间: {datetime.now()}")
print(f"[*] akshare 真实数据 - 严格验证")
print("="*70)

import akshare as ak
print(f"[*] akshare 版本: {ak.__version__}")
print()

# === B1: 北向资金数据是否真的滞后 2 年? ===
print("="*70)
print("B1. 北向资金 - 真实数据截止日")
print("="*70)
for sym in ["北向资金", "沪股通", "深股通"]:
    df = ak.stock_hsgt_hist_em(symbol=sym)
    valid = df.dropna(subset=['当日成交净买额']).copy()
    valid['日期'] = pd.to_datetime(valid['日期'])
    last = valid['日期'].max()
    print(f"  {sym:8s}: {len(valid):4d} 行有数据, 最新 = {last.date()} (距今 {(pd.Timestamp.now() - last).days} 天)")

# === B2: 业绩 TOP 10 真实性 ===
print()
print("="*70)
print("B2. 业绩预增 TOP 10 - 真实归类")
print("="*70)
df = ak.stock_yjyg_em(date="20251231")
top = df[df['业绩变动幅度'] > 1.0].sort_values('业绩变动幅度', ascending=False).head(20)
print(f"  字段: {list(df.columns)}")
print()
print(f"  {'代码':<8} {'名称':<8} {'同比%':>10} {'预告类型':<8} {'原因摘要'}")
for _, r in top.head(15).iterrows():
    code = str(r['股票代码'])
    name = str(r['股票简称'])
    yoy = r['业绩变动幅度'] * 100
    ptype = str(r.get('预告类型', ''))
    reason = str(r.get('业绩变动原因', ''))[:50]
    print(f"  {code:<8} {name:<8} {yoy:>+9.0f}% {ptype:<8} {reason}")
print()

# 分类: 排除续亏/扭亏/首盈/重组
real_top = top[~top['业绩变动原因'].astype(str).str.contains('重组|重大资产|会计|追溯|扭亏|首盈|续盈', na=False)]
print(f"  过滤后 (非重组/非扭亏/非续盈): {len(real_top)} 只 (原 {len(top)} 只)")
print(f"  --> 真正可能值得跟踪: TOP 10")
for _, r in real_top.head(10).iterrows():
    code = str(r['股票代码'])
    name = str(r['股票简称'])
    yoy = r['业绩变动幅度'] * 100
    ptype = str(r.get('预告类型', ''))
    np_value = r.get('预测数值', 0) / 1e8
    print(f"  {code:<8} {name:<8} {yoy:>+9.0f}% {ptype:<8} 预测净利: {np_value:>6.2f}亿")

# === B3: 龙虎榜 78 只强信号的后续表现 ===
print()
print("="*70)
print("B3. 龙虎榜 78 只强信号 - 实际后 1/2/5/10 日表现")
print("="*70)
end = datetime.now()
start = end - timedelta(days=7)
lhb = ak.stock_lhb_detail_em(start_date=start.strftime("%Y%m%d"),
                                end_date=end.strftime("%Y%m%d"))
print(f"  总: {len(lhb)} 条, 字段: {list(lhb.columns)[:8]}")
print()

# 模拟策略过滤
def is_strong(r, threshold=0.05):
    nba = float(r.get('龙虎榜净买额', 0) or 0)
    mt = float(r.get('市场总成交额', 0) or 0)
    tr = float(r.get('换手率', 0) or 0)
    if mt <= 0: return False
    ratio = nba / mt
    return ratio > threshold and 3.0 <= tr <= 30.0

strong = lhb[lhb.apply(is_strong, axis=1)]
print(f"  强信号: {len(strong)} 条")
print()

# 统计后 N 日收益
for col, label in [('上榜后1日', '后 1 日'), ('上榜后2日', '后 2 日'),
                     ('上榜后5日', '后 5 日'), ('上榜后10日', '后 10 日')]:
    if col in strong.columns:
        valid = strong[col].dropna()
        if len(valid) == 0:
            print(f"  {label} ({col}): 无数据 (太新)")
            continue
        mean = valid.mean()
        median = valid.median()
        pos = (valid > 0).sum()
        neg = (valid < 0).sum()
        zero = (valid == 0).sum()
        win_rate = pos / len(valid) * 100
        print(f"  {label:8s}: 平均 {mean:>+6.2f}%, 中位 {median:>+6.2f}%, 胜率 {win_rate:5.1f}% ({pos}正 {neg}负 {zero}平, n={len(valid)})")

# === B4: 严格回测 trend_20_60 的成交分布 ===
print()
print("="*70)
print("B4. 严格回测 trend_20_60 - 129 笔成交分布")
print("="*70)
# 跑一下 1 个策略, 看每笔成交的 PnL 分布
import json
with open("logs/compare_20260621_183158.json") as f:
    cmp_data = json.load(f)
trend_strict = cmp_data.get("trend_20_60", {}).get("strict", {})
print(f"  Sharpe: {trend_strict.get('sharpe', 'N/A')}")
print(f"  Return: {trend_strict.get('return_pct', 'N/A'):.2f}%")
print(f"  Trades: {trend_strict.get('n_orders', 'N/A')}")
print(f"  Fills: {trend_strict.get('n_fills', 'N/A')}")
print(f"  Rejections: {trend_strict.get('rejections', {})}")
print()
print(f"  关键问题: 129 笔成交 / 18 个月 = 月均 7 笔")
print(f"  --> Sharpe 1.21 来自极少样本, 统计不可靠")

# === B5: 涨停 91 只是否含未来日期 ===
print()
print("="*70)
print("B5. 今日涨停 91 只 - 真实日期")
print("="*70)
zt = ak.stock_zt_pool_em(date=datetime.now().strftime("%Y%m%d"))
print(f"  当日 ({datetime.now().date()}): {len(zt)} 只")
if len(zt) == 0:
    prev = datetime.now() - timedelta(days=1)
    zt = ak.stock_zt_pool_em(date=prev.strftime("%Y%m%d"))
    print(f"  上一个交易日 ({prev.date()}): {len(zt)} 只")
# 检查 字段
if '上榜日' in zt.columns or '日期' in zt.columns:
    date_col = '上榜日' if '上榜日' in zt.columns else '日期'
    if zt[date_col].dtype != 'O':
        zt[date_col] = pd.to_datetime(zt[date_col])
        unique_dates = zt[date_col].dt.date.unique()
        print(f"  涨停日期: {list(unique_dates)}")
else:
    print(f"  字段: {list(zt.columns)}")
print(f"  实际平均一天涨停: 30-50 只 (A 股 5400 只)")
print(f"  91 只 = {'异常 (需要检查)' if len(zt) > 70 else '正常'}")
