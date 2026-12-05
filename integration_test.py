import tkinter as tk, importlib.util, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("app", "app.py")
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)

root = tk.Tk()
a = mod.BossTraderApp(root)
prices = a.get_prices()
sym, score = a.pick_symbol(prices)
key = next(w["instrument_key"] for w in a.cfg["watchlist"] if w["name"] == sym)
price = prices[sym]
qty = a.calc_qty(price)
print("BUY test:", sym, qty, price)
a.place_buy(sym, key, qty, price, "PAPER")
a.position = {"symbol": sym, "instrument_key": key, "qty": qty, "entry": price, "mode": "PAPER", "time": mod.now_str()}
sell_price = round(price * 1.01, 2)
a.place_sell(sym, key, qty, sell_price, "PAPER")
pnl = (sell_price - price) * qty
a.day_pnl += pnl
mod.log_trade([mod.now_str(), "PAPER", sym, "PNL", qty, f"{sell_price:.2f}", f"{sell_price*qty:.2f}", f"{pnl:.2f}", "integration test"])
print(f"SELL test OK, PnL = {pnl:.2f}")
print("log file exists:", os.path.exists("trade_log.csv"))
root.destroy()
print("INTEGRATION OK")
