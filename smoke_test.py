import tkinter as tk
import importlib.util, sys, os

os.chdir(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("app", "app.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

root = tk.Tk()
app = mod.BossTraderApp(root)
root.update()
print("UI build OK")
# test price engine (paper)
prices = app.get_prices()
print("prices OK:", len(prices), list(prices.items())[:2])
app.update_tree(prices)
print("tree OK, rows:", len(app.tree.get_children()))
sym, score = app.pick_symbol(prices)
print("pick OK:", sym, round(score,3))
qty = app.calc_qty(prices.get(sym, 100))
print("qty calc OK:", qty)
root.destroy()
print("ALL SMOKE TESTS PASSED")
