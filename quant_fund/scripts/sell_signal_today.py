"""综合信号: 用真实数据生成明日执行清单 (含北向修正)."""
from __future__ import annotations
import sys, json
from pathlib import Path
from datetime import datetime, timedelta
import pandas as pd

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))
from loguru import logger
logger.remove()

import akshare as ak
from quant_fund.data.china_specific.longhubang import LonghubangRecord
from quant_fund.strategies.china_specific.longhubang_follow import LonghubangFollowStrategyLITE
from quant_fund.strategies.china_specific.northbound_follow import NorthboundFlowStrategyLITE


def to_record(row):
    code = str(row.get("代码", ""))
    if code.startswith(("60", "68", "11", "13")): sym = code + ".SH"
    elif code.startswith(("00", "30", "20")): sym = code + ".SZ"
    elif code.startswith(("8", "43", "92")): sym = code + ".BJ"
    else: sym = code + ".SH"
    return LonghubangRecord(
        date=pd.to_datetime(row.get("上榜日")).to_pydatetime(),
        symbol=sym, name=str(row.get("名称", "")),
        close=float(row.get("收盘价", 0) or 0),
        change_pct=float(row.get("涨跌幅", 0) or 0),
        net_buy_amount=float(row.get("龙虎榜净买额", 0) or 0),
        buy_amount=float(row.get("龙虎榜买入额", 0) or 0),
        sell_amount=float(row.get("龙虎榜卖出额", 0) or 0),
        turnover=float(row.get("龙虎榜成交额", 0) or 0),
        market_turnover=float(row.get("市场总成交额", 0) or 0),
        turnover_rate=float(row.get("换手率", 0) or 0),
        free_market_cap=float(row.get("流通市值", 0) or 0),
        reason=str(row.get("上榜原因", "")),
        after_1d=float(row.get("上榜后1日", 0) or 0),
        after_2d=float(row.get("上榜后2日", 0) or 0),
        after_5d=float(row.get("上榜后5日", 0) or 0),
        after_10d=float(row.get("上榜后10日", 0) or 0),
    )


def main():
    print("="*70)
    print(f"  真实数据 → 明日执行清单 ({datetime.now().strftime('%Y-%m-%d')})")
    print("="*70)
    today_dir = Path("data/today")
    today_dir.mkdir(parents=True, exist_ok=True)

    actions = []
    
    # ---- 1. 北向资金 (用 hist 接口 + 真实合并) ----
    print()
    print("1) 北向资金 5 日累计")
    sh = ak.stock_hsgt_hist_em(symbol="沪股通")
    sz = ak.stock_hsgt_hist_em(symbol="深股通")
    sh = sh.dropna(subset=['当日成交净买额']).copy()
    sz = sz.dropna(subset=['当日成交净买额']).copy()
    sh['日期'] = pd.to_datetime(sh['日期'])
    sz['日期'] = pd.to_datetime(sz['日期'])
    merged = pd.merge(sh[['日期','当日成交净买额']].rename(columns={'当日成交净买额':'sh'}),
                      sz[['日期','当日成交净买额']].rename(columns={'当日成交净买额':'sz'}),
                      on='日期', how='outer').sort_values('日期')
    merged['total'] = merged['sh'].fillna(0) + merged['sz'].fillna(0)
    
    cum5 = float(merged.tail(5)['total'].sum())
    cum10 = float(merged.tail(10)['total'].sum())
    cum20 = float(merged.tail(20)['total'].sum())
    last_date = merged['日期'].max().strftime("%Y-%m-%d")
    
    print(f"  数据截止: {last_date}")
    print(f"  5 日累计: {cum5:+.2f} 亿")
    print(f"  10 日累计: {cum10:+.2f} 亿")
    print(f"  20 日累计: {cum20:+.2f} 亿")
    
    strat_nb = NorthboundFlowStrategyLITE(target_symbol="510300.SH",
                                           strong_inflow=50, strong_outflow=-50)
    daily_totals = {d.strftime("%Y-%m-%d"): float(v) 
                    for d, v in zip(merged['日期'], merged['total'])}
    strat_nb.set_daily_totals(daily_totals)
    # 用最新日期作为 current_time 触发 on_bars
    from datetime import datetime as dt_cls
    last_dt = merged['日期'].max().to_pydatetime()
    sigs = strat_nb.on_bars({"510300.SH": pd.DataFrame()}, last_dt)
    sig_summary = [{"symbol": s.symbol, "side": s.side.value, "strength": s.strength,
                    "metadata": s.metadata} for s in sigs]
    
    if cum5 > 50:
        action = "BUY 510300.SH (沪深 300 ETF) - 满仓"
    elif cum5 < -50:
        action = "SELL 510300.SH (沪深 300 ETF) - 清仓"
    else:
        action = "HOLD 510300.SH - 维持现有仓位"
    print(f"  --> {action}")
    actions.append({
        "strategy": "northbound_flow",
        "action": action,
        "strength": 1.0 if cum5 > 50 else -1.0 if cum5 < -50 else 0,
        "data_date": last_date,
        "cum5_yi": cum5, "cum10_yi": cum10, "cum20_yi": cum20,
        "signals": sig_summary,
    })

    # ---- 2. 龙虎榜跟随 ----
    print()
    print("2) 龙虎榜跟随 (近 7 日, 净买占比 > 5%, 换手 3-30%)")
    end = datetime.now()
    start = end - timedelta(days=7)
    lhb = ak.stock_lhb_detail_em(start_date=start.strftime("%Y%m%d"),
                                   end_date=end.strftime("%Y%m%d"))
    records = [to_record(r) for _, r in lhb.iterrows()]
    strat_lhb = LonghubangFollowStrategyLITE(net_buy_ratio_threshold=0.05,
                                              turnover_rate_min=3.0,
                                              turnover_rate_max=30.0)
    strat_lhb.set_records(records)
    
    strong = []
    for r in records:
        if not r.is_strong_buy(threshold=0.05): continue
        if not (3.0 <= r.turnover_rate <= 30.0): continue
        strong.append({
            "symbol": r.symbol, "name": r.name,
            "date": r.date.strftime("%Y-%m-%d"),
            "net_buy_yi": r.net_buy_amount / 1e8,
            "net_buy_ratio": r.net_buy_ratio(),
            "turnover_pct": r.turnover_rate,
            "change_pct": r.change_pct,
            "after_1d": r.after_1d,
        })
    strong.sort(key=lambda x: -x['net_buy_yi'])
    print(f"  总记录: {len(records)}, 强信号: {len(strong)} 只")
    print(f"  TOP 10 净买入 (T+1 开盘买入, 持有 3-5 日):")
    print(f"  {'代码':<12} {'名称':<8} {'净买亿':>7} {'占比%':>6} {'换手%':>6} {'当日%':>7} {'后1日%':>7}")
    for s in strong[:10]:
        print(f"  {s['symbol']:<12} {s['name']:<8} {s['net_buy_yi']:>6.2f} {s['net_buy_ratio']*100:>5.1f}% {s['turnover_pct']:>5.1f}% {s['change_pct']:>+6.2f}% {s['after_1d']:>+6.2f}%")
    actions.append({
        "strategy": "longhubang_follow",
        "action": f"BUY TOP {min(10, len(strong))} 强信号股 (T+1 开盘, 持有 3-5 日, 止损 -5%)",
        "count": len(strong),
        "top10": strong[:10],
    })

    # ---- 3. 业绩驱动 ----
    print()
    print("3) 业绩驱动 (最新季 2025-12-31, 净利同比 > 100%)")
    for d in ["20251231", "20250930", "20250630"]:
        try:
            df = ak.stock_yjyg_em(date=d)
            if df is not None and len(df) > 0: break
        except Exception: pass
    if '业绩变动幅度' in df.columns:
        top = df[df['业绩变动幅度'] > 1.0].copy()
        top = top.sort_values('业绩变动幅度', ascending=False)
        # 过滤: 排除 ST, 排除业绩变动原因含"重大资产重组"等非经常损益
        if '业绩变动原因' in top.columns:
            # 简单过滤: 保留有正常业绩原因 (含 "营收" "业务" "订单" 等) 的
            # 排除明显非经常: 重大资产出售/重组/会计调整
            mask = ~top['业绩变动原因'].astype(str).str.contains('重组|重大资产|会计|追溯', na=False)
            top = top[mask]
        print(f"  业绩预增 (排除重组) 后: {len(top)} 只")
        # 选前 20
        picks = []
        for _, r in top.head(20).iterrows():
            code = str(r['股票代码']).zfill(6)
            if code.startswith(("60", "68", "11", "13")): sym = code + ".SH"
            elif code.startswith(("00", "30", "20")): sym = code + ".SZ"
            else: sym = code + ".BJ"
            picks.append({
                "symbol": sym, "name": r['股票简称'],
                "yoy_pct": float(r['业绩变动幅度']) * 100,
                "announce_date": str(r.get('公告日期', '')),
            })
        print(f"  TOP 10 (T+1 开盘买入, 持有 30 日):")
        for s in picks[:10]:
            print(f"    {s['symbol']:<12} {s['name']:<8} 同比: {s['yoy_pct']:>+8.0f}%  公告: {s['announce_date']}")
        actions.append({
            "strategy": "earnings_drive",
            "action": f"BUY TOP {len(picks)} 业绩超预期股 (T+1 开盘, 持有 30 日)",
            "report_date": d,
            "count": len(picks),
            "top10": picks[:10],
        })

    # ---- 4. 限售解禁 + 今日涨停 (风控 + 题材) ----
    print()
    print("4) 持仓风控: 限售解禁压力股 + 今日涨停")
    try:
        release = ak.stock_restricted_release_queue_em()
        # 未来 30 日
        if '解禁时间' in release.columns:
            release['解禁时间'] = pd.to_datetime(release['解禁时间'], errors='coerce')
            future = release[(release['解禁时间'] >= datetime.now()) & 
                            (release['解禁时间'] <= datetime.now() + timedelta(days=30))]
            if '占总市值比例' in future.columns:
                high = future[future['占总市值比例'] > 0.05]
                print(f"  未来 30 日解禁占比 > 5%: {len(high)} 条")
                actions.append({
                    "strategy": "release_filter",
                    "action": f"避免/减仓: 未来 30 日解禁占比 > 5% 的 {len(high)} 只",
                    "count": len(high),
                })
    except Exception as e:
        print(f"  限售 FAIL: {e}")
    
    # 今日涨停 - 题材观察
    try:
        zt = ak.stock_zt_pool_em(date=datetime.now().strftime("%Y%m%d"))
        if len(zt) == 0:
            zt = ak.stock_zt_pool_em(date=(datetime.now() - timedelta(days=1)).strftime("%Y%m%d"))
        print(f"  今日涨停: {len(zt)} 只")
        # 找板块效应 (同行业 > 3 只涨停)
        if '所属行业' in zt.columns:
            industry_count = zt['所属行业'].value_counts()
            hot = industry_count[industry_count >= 3]
            if len(hot) > 0:
                print(f"  板块效应: {dict(hot)}")
                actions.append({
                    "strategy": "limit_up_theme",
                    "action": f"题材: {list(hot.index)} 板块强势, 关注龙头股",
                    "industries": dict(hot),
                })
    except Exception as e:
        print(f"  涨停 FAIL: {e}")

    # ---- 5. 可转债 ----
    print()
    print("5) 可转债")
    try:
        spot = ak.bond_zh_hs_cov_spot()
        print(f"  现价可转债: {len(spot)} 只")
        # 简单双低: 价格 < 110
        if 'trade' in spot.columns:
            cheap = spot[spot['trade'] < 110]
            print(f"  价格 < 110: {len(cheap)} 只")
            actions.append({
                "strategy": "convertible_dual_low",
                "action": f"双低: 价格 < 110 的 {len(cheap)} 只, 进一步筛溢价率",
                "count": len(cheap),
            })
    except Exception as e:
        print(f"  可转债 FAIL: {e}")
    
    # 写报告
    out = ROOT / "logs" / f"action_plan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({
        "generated_at": datetime.now().isoformat(),
        "data_asof": last_date,
        "actions": actions,
    }, indent=2, ensure_ascii=False, default=str))
    print()
    print("="*70)
    print(f"  ✓ 报告: {out}")
    print("="*70)
    return 0


if __name__ == "__main__":
    sys.exit(main())
