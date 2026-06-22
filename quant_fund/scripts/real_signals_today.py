"""真实数据 → LITE 策略 → 今日信号 (end-to-end 跑通).

输入: akshare 实时数据 (北向/龙虎榜/业绩/限售)
输出: 各策略生成的 BUY/SELL 信号, 明日可执行清单
"""
from __future__ import annotations
import sys, json, time
from pathlib import Path
from datetime import datetime, timedelta
import pandas as pd

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))
from loguru import logger
logger.remove()

import akshare as ak

from quant_fund.data.china_specific.longhubang import LonghubangRecord
from quant_fund.data.china_specific.northbound import NorthboundFlow
from quant_fund.strategies.china_specific.northbound_follow import NorthboundFlowStrategyLITE
from quant_fund.strategies.china_specific.longhubang_follow import LonghubangFollowStrategyLITE
from quant_fund.strategies.china_specific.limit_up_follow import LimitUpFollowStrategy
from quant_fund.strategies.china_specific.earnings_drive import EarningsDriveStrategy
from quant_fund.strategies.china_specific.restricted_filter import ReleasePressureFilter, ReleaseEvent
from quant_fund.core.enums import Side
from quant_fund.core.types import Signal


def to_record(row):
    """龙虎榜 row → LonghubangRecord."""
    code = str(row.get("代码", ""))
    if code.startswith(("60", "68", "11", "13")):
        sym = code + ".SH"
    elif code.startswith(("00", "30", "20")):
        sym = code + ".SZ"
    elif code.startswith(("8", "43", "92")):
        sym = code + ".BJ"
    else:
        sym = code + ".SH"
    return LonghubangRecord(
        date=pd.to_datetime(row.get("上榜日")).to_pydatetime(),
        symbol=sym,
        name=str(row.get("名称", "")),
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
    today = datetime.now().strftime("%Y-%m-%d")
    print("="*70)
    print(f"  真实数据 → 今日信号 ({today})")
    print("="*70)

    all_signals = {}
    
    # ===== 1. 北向资金择时 =====
    print()
    print("="*70)
    print("1) 北向资金 5 日累计择时 (NorthboundFlowStrategyLITE)")
    print("="*70)
    try:
        df = ak.stock_hsgt_fund_flow_summary_em()
        # df 包含沪股通/深股通/南向; 取北向
        # 行结构: 交易日 类型 板块 资金方向 成交净买额 资金净流入 ...
        # 资金方向 = "北向" 表示北向 (沪股通或深股通)
        df['成交净买额'] = pd.to_numeric(df['成交净买额'], errors='coerce')
        daily = {}
        for _, row in df.iterrows():
            d = str(row['交易日'])
            if row.get('资金方向') == '北向':
                # 沪股通 + 深股通 累计 (每天可能有多行)
                daily[d] = daily.get(d, 0) + row['成交净买额']  # 单位: 亿
        # 保留最近 30 个交易日
        sorted_dates = sorted(daily.keys(), reverse=True)[:30]
        daily_totals = {d: daily[d] for d in sorted_dates}
        print(f"  数据点: {len(daily_totals)} 个交易日")
        for d in sorted_dates[:5]:
            print(f"    {d}: 北向净流入 {daily[d]:+8.2f} 亿")
        cum5 = sum(daily[d] for d in sorted_dates[:5])
        print(f"  --> 5 日累计: {cum5:+.2f} 亿")
        if cum5 > 50:
            print(f"  信号: ** 北向强势流入, 满仓沪深 300 ETF (510300) **")
        elif cum5 < -50:
            print(f"  信号: ** 北向强势流出, 清仓回避 **")
        else:
            print(f"  信号: 中性, 维持现有仓位")
        
        strat = NorthboundFlowStrategyLITE(target_symbol="510300.SH",
                                            strong_inflow=50, strong_outflow=-50)
        strat.set_daily_totals(daily_totals)
        all_signals['northbound'] = {
            'cum5_yi': cum5,
            'daily_recent': {d: daily[d] for d in sorted_dates[:10]},
            'action': 'BUY_510300' if cum5 > 50 else 'SELL_510300' if cum5 < -50 else 'HOLD',
        }
    except Exception as e:
        print(f"  FAIL: {e}")
        all_signals['northbound'] = {'error': str(e)}

    # ===== 2. 龙虎榜跟随 =====
    print()
    print("="*70)
    print("2) 龙虎榜跟随 (LonghubangFollowStrategyLITE, 净买 > 5%)")
    print("="*70)
    try:
        end = datetime.now()
        start = end - timedelta(days=7)
        df = ak.stock_lhb_detail_em(start_date=start.strftime("%Y%m%d"),
                                       end_date=end.strftime("%Y%m%d"))
        print(f"  数据: {len(df)} 条龙虎榜")
        records = [to_record(r) for _, r in df.iterrows()]
        # 用 5% 净买比阈值
        strat = LonghubangFollowStrategyLITE(net_buy_ratio_threshold=0.05,
                                              turnover_rate_min=3.0,
                                              turnover_rate_max=30.0)
        strat.set_records(records)
        # 模拟 T+1 调用: 拉日线, 然后调 on_bars
        # 取每个有信号的股票, 拉日线
        signals = []
        for rec in records:
            if not rec.is_strong_buy(threshold=0.05):
                continue
            if not (3.0 <= rec.turnover_rate <= 30.0):
                continue
            signals.append({
                'symbol': rec.symbol,
                'name': rec.name,
                'date': rec.date.strftime("%Y-%m-%d"),
                'net_buy_yi': rec.net_buy_amount / 1e8,
                'net_buy_ratio': rec.net_buy_ratio(),
                'turnover_pct': rec.turnover_rate,
                'change_pct': rec.change_pct,
                'reason': rec.reason,
                'after_1d': rec.after_1d,
                'after_5d': rec.after_5d,
            })
        # 按净买额排序
        signals.sort(key=lambda x: -x['net_buy_yi'])
        print(f"  强信号: {len(signals)} 只 (净买 > 5%, 换手 3-30%)")
        if signals:
            print(f"  TOP 10 净买入:")
            print(f"  {'代码':<12} {'名称':<8} {'上榜日':<11} {'净买亿':>8} {'占比%':>6} {'换手%':>6} {'当日%':>7} {'后1日%':>7} {'后5日%':>7}")
            for s in signals[:15]:
                print(f"  {s['symbol']:<12} {s['name']:<8} {s['date']} {s['net_buy_yi']:>7.2f} {s['net_buy_ratio']*100:>5.2f}% {s['turnover_pct']:>5.1f}% {s['change_pct']:>+6.2f}% {s['after_1d']:>+6.2f}% {s['after_5d']:>+6.2f}%")
        all_signals['longhubang'] = {
            'total_records': len(records),
            'strong_signals': len(signals),
            'top10': signals[:10],
        }
    except Exception as e:
        print(f"  FAIL: {e}")
        all_signals['longhubang'] = {'error': str(e)}

    # ===== 3. 业绩驱动 (最新季) =====
    print()
    print("="*70)
    print("3) 业绩驱动 (EarningsDriveStrategy, 净利同比 > 100%)")
    print("="*70)
    try:
        # 取最新可用的业绩预告季
        # 优先 2025-12-31 年报季 (披露日 1.31, 现在 6 月应该已披露)
        for d in ["20251231", "20250930", "20250630"]:
            try:
                df = ak.stock_yjyg_em(date=d)
                if df is not None and len(df) > 0:
                    print(f"  报告期: {d}, 共 {len(df)} 条")
                    break
            except Exception:
                continue
        # 取净利同比 > 100% 的
        # 字段: 业绩变动幅度 (已经是百分比数字, 如 100 表示 +100%)
        if '业绩变动幅度' in df.columns:
            top = df[df['业绩变动幅度'] > 1.0].copy()  # > 100%
            top = top.sort_values('业绩变动幅度', ascending=False)
            print(f"  净利同比 > 100%: {len(top)} 只")
            # 转 LITE 格式: 取前 20 (top_pct=0.10 of ~200)
            # 注意: akshare 返回的 股票代码 是 6 位纯数字
            top_list = []
            for _, r in top.head(20).iterrows():
                code = str(r['股票代码']).zfill(6)
                if code.startswith(("60", "68", "11", "13")):
                    sym = code + ".SH"
                elif code.startswith(("00", "30", "20")):
                    sym = code + ".SZ"
                else:
                    sym = code + ".BJ"
                top_list.append({
                    'symbol': sym,
                    'name': r['股票简称'],
                    'yoy_pct': float(r['业绩变动幅度']) * 100,  # 转成 %
                    'change_reason': str(r.get('业绩变动原因', ''))[:60],
                    'announce_date': str(r.get('公告日期', '')),
                })
            print(f"  TOP 10 业绩预增榜:")
            print(f"  {'代码':<12} {'名称':<8} {'净利同比%':>10} {'公告日':<11} {'原因摘要'}")
            for s in top_list[:10]:
                print(f"  {s['symbol']:<12} {s['name']:<8} {s['yoy_pct']:>+9.0f}% {s['announce_date']} {s['change_reason']}")
            # 注入 LITE 策略
            strat = EarningsDriveStrategy(top_pct=0.05, bottom_pct=0.05)
            symbols = [s['symbol'] for s in top_list]
            # 季格式: 根据 d 推
            if d == "20251231": q = "2025Q4"
            elif d == "20250930": q = "2025Q3"
            else: q = "2025Q2"
            strat.set_quarter_picks(q, top=symbols, bottom=[])
            all_signals['earnings'] = {
                'report_date': d, 'quarter': q,
                'top_picks': top_list, 'count': len(top_list),
            }
        else:
            print(f"  字段没业绩变动幅度: {list(df.columns)}")
    except Exception as e:
        print(f"  FAIL: {e}")
        all_signals['earnings'] = {'error': str(e)}

    # ===== 4. 限售解禁压力扫描 =====
    print()
    print("="*70)
    print("4) 限售解禁压力 (ReleasePressureFilter, 未来 20 日)")
    print("="*70)
    try:
        df = ak.stock_restricted_release_queue_em()
        print(f"  字段: {list(df.columns)}")
        print(f"  数据: {len(df)} 条")
        # 找解禁占比 > 5% 的
        if '占总市值比例' in df.columns:
            high = df[df['占总市值比例'] > 0.05].copy()
            high = high.sort_values('占总市值比例', ascending=False)
            print(f"  解禁占比 > 5%: {len(high)} 条")
            print(f"  TOP 10 高压力股:")
            for _, r in high.head(10).iterrows():
                code = str(r.get('股票代码', '')).zfill(6)
                if code.startswith(("60", "68")): sym = code + ".SH"
                elif code.startswith(("00", "30")): sym = code + ".SZ"
                else: sym = code + ".BJ"
                pct = r.get('占总市值比例', 0) * 100
                # 解禁日期
                d = r.get('解禁时间', '')
                print(f"  {sym:<12} {str(r.get('股票简称', '')):<8} 解禁日: {str(d)[:10]} 占比: {pct:.2f}% 市值: {r.get('实际解禁数量市值', 0)/1e8:.1f}亿")
            all_signals['release'] = {
                'count_high': len(high),
                'top10': high.head(10).to_dict('records'),
            }
        else:
            print(f"  字段不对, 实际: {list(df.columns)}")
            print(df.head(3).to_string())
    except Exception as e:
        print(f"  FAIL: {e}")
        all_signals['release'] = {'error': str(e)}

    # ===== 5. 今日涨停封单榜 =====
    print()
    print("="*70)
    print("5) 今日涨停封单榜 (用作题材强度 + 限售过滤)")
    print("="*70)
    try:
        df = ak.stock_zt_pool_em(date=datetime.now().strftime("%Y%m%d"))
        if len(df) == 0:
            # 试前一天
            prev = datetime.now() - timedelta(days=1)
            df = ak.stock_zt_pool_em(date=prev.strftime("%Y%m%d"))
        if len(df) > 0:
            print(f"  涨停股: {len(df)} 只")
            if '封板资金' in df.columns:
                df = df.sort_values('封板资金', ascending=False)
                print(f"  封单 TOP 10 (大单强度):")
                print(f"  {'代码':<12} {'名称':<8} {'封单亿':>8} {'换手%':>6} {'连板':>4} {'所属行业'}")
                for _, r in df.head(10).iterrows():
                    code = str(r['代码']).zfill(6)
                    if code.startswith(("60", "68")): sym = code + ".SH"
                    elif code.startswith(("00", "30")): sym = code + ".SZ"
                    else: sym = code + ".BJ"
                    print(f"  {sym:<12} {str(r['名称']):<8} {r['封板资金']/1e8:>7.2f} {r['换手率']:>5.1f}% {r['连板数']:>4} {str(r['所属行业'])}")
            all_signals['zt_today'] = {'count': len(df), 'top10': df.head(10).to_dict('records')}
    except Exception as e:
        print(f"  FAIL: {e}")
        all_signals['zt_today'] = {'error': str(e)}

    # ===== 6. 可转债打新 + 双低 =====
    print()
    print("="*70)
    print("6) 可转债 (打新 + 双低轮动)")
    print("="*70)
    try:
        df = ak.bond_zh_cov()
        df.to_csv("data/today/convertible_full.csv", index=False, encoding="utf-8-sig")
        # 待发可转债 (打新)
        try:
            new_df = ak.bond_zh_cov_info()
            print(f"  待发可转债: {len(new_df)} 只 (准备打新)")
            for _, r in new_df.iterrows():
                print(f"    {r.get('债券简称', '')} | 申购日: {r.get('申购日期', '')} | 正股: {r.get('正股简称', '')} | 转股价值: {r.get('转股价值', '')}")
        except Exception as e:
            print(f"  待发: {e}")
        # 现价可转债数
        spot = ak.bond_zh_hs_cov_spot()
        print(f"  现价可转债: {len(spot)} 只")
        # 价格 < 110 + 转股溢价率 < 30% = 双低
        if 'pricechange' in spot.columns and 'changepercent' in spot.columns:
            # bond_zh_hs_cov_spot 是简化的, 详细的需要 bond_zh_cov_value_analysis
            print(f"  用 bond_zh_cov_value_analysis 算双低...")
        try:
            v_df = ak.bond_zh_cov_value_analysis()
            v_df.to_csv("data/today/convertible_value.csv", index=False, encoding="utf-8-sig")
            if '转股溢价率' in v_df.columns and '转债价' in v_df.columns:
                low = v_df[(v_df['转债价'] < 115) & (v_df['转股溢价率'] < 30)]
                print(f"  双低 (价<115, 溢价<30%): {len(low)} 只")
                print(f"  TOP 10 (按价格升序):")
                cols_to_show = [c for c in ['债券代码','债券简称','转债价','转股价值','转股溢价率','纯债价值'] if c in low.columns]
                if cols_to_show:
                    print(low[cols_to_show].sort_values('转债价').head(10).to_string())
        except Exception as e:
            print(f"  双低: {e}")
        all_signals['convertible'] = {'total': len(spot)}
    except Exception as e:
        print(f"  FAIL: {e}")
        all_signals['convertible'] = {'error': str(e)}

    # ===== 7. 北向重仓 (top 持仓) =====
    print()
    print("="*70)
    print("7) 北向今日重仓变化 (top 30 by 持仓市值)")
    print("="*70)
    try:
        df = ak.stock_hsgt_board_rank_em()
        df.to_csv("data/today/north_holdings.csv", index=False, encoding="utf-8-sig")
        print(f"  字段: {list(df.columns)[:8]}")
        print(f"  数据: {len(df)} 行")
        if len(df) > 0:
            print(df.head(10).to_string())
    except Exception as e:
        print(f"  FAIL: {e}")

    # ===== 输出 =====
    out = ROOT / "logs" / f"signals_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(all_signals, indent=2, ensure_ascii=False, default=str))
    print()
    print("="*70)
    print(f"  所有信号已写入: {out}")
    print("="*70)
    return 0


if __name__ == "__main__":
    sys.exit(main())
