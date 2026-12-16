import os
import requests
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt


def fetch_funding_history(symbol: str = "BTCUSDT", limit: int = 270) -> pd.DataFrame:
    """Fetch historical 8h funding rates from Binance Futures with OKX fallback."""
    try:
        url = "https://fapi.binance.com/fapi/v1/fundingRate"
        resp = requests.get(url, params={"symbol": symbol, "limit": limit}, timeout=10)
        if resp.status_code == 200:
            df = pd.DataFrame(resp.json())
            df["time"] = pd.to_datetime(df["fundingTime"], unit="ms")
            df["fundingRate"] = df["fundingRate"].astype(float)
            return df[["time", "fundingRate"]].sort_values("time").reset_index(drop=True)
    except Exception:
        pass

    okx_sym = symbol.replace("USDT", "-USDT-SWAP")
    url = "https://www.okx.com/api/v5/public/funding-rate-history"
    resp = requests.get(url, params={"instId": okx_sym, "limit": min(limit, 100)}, timeout=10)
    df = pd.DataFrame(resp.json().get("data", []))
    df["time"] = pd.to_datetime(df["fundingTime"].astype(int), unit="ms")
    df["fundingRate"] = df["fundingRate"].astype(float)
    return df[["time", "fundingRate"]].sort_values("time").reset_index(drop=True)


def run_backtest(
    df: pd.DataFrame,
    capital: float = 10_000.0,
    fee_rate: float = 0.0002,
    leverage: int = 3,
    exit_neg_streak: int = 3,
    enter_pos_streak: int = 2,
) -> pd.DataFrame:
    """Simulate 1x Static, Leveraged Filtered, and Leveraged Static carry strategies."""
    res = df.copy()

    # 1. Baseline 1x Static Carry
    pos_1x = capital * 0.5
    fee_1x = pos_1x * fee_rate * 4
    res["pnl_1x_static"] = (pos_1x * res["fundingRate"]).cumsum() - fee_1x

    # 2. Leveraged Carry with Negative-Streak Regime Filter
    pos_lx = capital * (leverage / (leverage + 1))
    one_way_fee = pos_lx * fee_rate * 2
    in_pos = True
    cum_pnl = -one_way_fee
    neg_streak, pos_streak = 0, 0
    pnl_filtered = []

    for rate in res["fundingRate"]:
        if in_pos:
            cum_pnl += pos_lx * rate
            neg_streak = neg_streak + 1 if rate < 0 else 0
            if neg_streak >= exit_neg_streak:
                in_pos = False
                cum_pnl -= one_way_fee
                pos_streak = 0
        else:
            pos_streak = pos_streak + 1 if rate > 0 else 0
            if pos_streak >= enter_pos_streak:
                in_pos = True
                cum_pnl -= one_way_fee
                neg_streak = 0
        pnl_filtered.append(cum_pnl)

    if in_pos:
        pnl_filtered[-1] -= one_way_fee
    res["pnl_lx_filtered"] = pnl_filtered

    # 3. Leveraged Static Carry
    fee_lx_static = pos_lx * fee_rate * 4
    res["pnl_lx_static"] = (pos_lx * res["fundingRate"]).cumsum() - fee_lx_static

    return res


def plot_results(df: pd.DataFrame, symbol: str, leverage: int, output_path: str = "assets/funding_arb_90d.png") -> None:
    """Generate and save equity curve comparison chart."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    plt.figure(figsize=(11, 5))
    plt.plot(df["time"], df["pnl_1x_static"], linestyle="--", linewidth=1.8, label="1. 1x Static Carry ($)")
    plt.plot(df["time"], df["pnl_lx_filtered"], linestyle=":", linewidth=1.8, label=f"2. {leverage}x + Regime Filter ($)")
    plt.plot(df["time"], df["pnl_lx_static"], linewidth=2.4, label=f"3. {leverage}x Static Carry ($)")

    plt.axhline(0, color="black", linewidth=0.8, alpha=0.6)
    plt.fill_between(df["time"], df["pnl_lx_static"], 0, where=(df["pnl_lx_static"] >= 0), alpha=0.12)
    plt.title(f"{symbol} Delta-Neutral Funding Arbitrage: Capital Efficiency & Turnover Impact")
    plt.ylabel("Net Cumulative PnL ($)")
    plt.xlabel("Date")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(output_path, dpi=150)
    plt.close()


if __name__ == "__main__":
    SYMBOL = "BTCUSDT"
    CAPITAL = 10_000.0
    LEVERAGE = 3

    raw_df = fetch_funding_history(symbol=SYMBOL, limit=270)
    results_df = run_backtest(raw_df, capital=CAPITAL, fee_rate=0.0002, leverage=LEVERAGE)
    plot_results(results_df, symbol=SYMBOL, leverage=LEVERAGE)

    days = (results_df["time"].iloc[-1] - results_df["time"].iloc[0]).total_seconds() / 86400
    for col, label in [
        ("pnl_1x_static", "1x Static"),
        ("pnl_lx_filtered", f"{LEVERAGE}x Filtered"),
        ("pnl_lx_static", f"{LEVERAGE}x Static"),
    ]:
        net = results_df[col].iloc[-1]
        apr = (net / CAPITAL) * (365 / days) * 100
        print(f"{label:15s} | Net PnL: ${net:6.2f} | APR: {apr:5.2f}%")
