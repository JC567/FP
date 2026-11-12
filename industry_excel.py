# -*- coding: utf-8 -*-
"""行业分类（astock_industry.xlsx）—— 列表展示"行业"字段的权威来源。

文件格式：两列 —— 股票代码（整数，前导零已丢失，如 1 = 000001）、行业（如 银行Ⅱ）。
本模块把代码补足 6 位后建立 {代码: 行业名称} 映射并进程内缓存（只读一次 Excel）。

设计约束：
- 文件缺失 / 读取失败 / 列名不符时返回 {}，绝不抛异常，调用方回退到其它行业来源；
- 不做行业名称标准化（Excel 里怎么写就怎么显示），保证与清单一致。
"""
import os
import threading

import pandas as pd

XLSX_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'astock_industry.xlsx')
CODE_COL = '股票代码'
INDUSTRY_COL = '行业'

_lock = threading.Lock()
_cache = {}          # {excel 绝对路径: {代码(6位): 行业}}


def norm_code(value):
    """把 Excel 中的代码（整数/浮点/字符串）统一成 6 位代码；无法解析返回 ''。"""
    if value is None:
        return ''
    if isinstance(value, float) and pd.isna(value):
        return ''
    try:
        text = str(int(float(value)))
    except (TypeError, ValueError):
        text = str(value).strip()
        if text.endswith('.0'):
            text = text[:-2]
    digits = ''.join(ch for ch in text if ch.isdigit())
    return digits.zfill(6)[-6:] if digits else ''


def load_map(path=None):
    """读取行业清单，返回 {代码(6位): 行业名称}；失败返回 {}（不缓存失败结果）。"""
    p = os.path.abspath(path or XLSX_PATH)
    with _lock:
        if p in _cache:
            return _cache[p]
    try:
        df = pd.read_excel(p)
    except Exception:
        return {}
    if df is None or df.empty:
        return {}
    code_col = CODE_COL if CODE_COL in df.columns else df.columns[0]
    ind_col = INDUSTRY_COL if INDUSTRY_COL in df.columns else df.columns[1] if len(df.columns) > 1 else None
    if ind_col is None:
        return {}
    out = {}
    for code, industry in zip(df[code_col], df[ind_col]):
        c = norm_code(code)
        text = '' if pd.isna(industry) else str(industry).strip()
        if c and text:
            out[c] = text
    with _lock:
        if out:
            _cache[p] = out
    return out


def lookup(code, path=None):
    """按股票代码取行业；未收录返回 ''。"""
    return load_map(path).get(norm_code(code), '')


def fill(frame, code_col='代码', industry_col='行业', path=None):
    """返回按代码映射出的行业 Series（与 frame 行对齐，未收录为 ''）。"""
    mp = load_map(path)
    if code_col not in frame.columns:
        return pd.Series([''] * len(frame), index=frame.index)
    return frame[code_col].map(lambda c: mp.get(norm_code(c), ''))


if __name__ == '__main__':
    m = load_map()
    print(f'行业清单数量: {len(m)}  ({XLSX_PATH})')
    for code in ('600519', '605368', '600210', '000001', '601398'):
        print(code, '->', m.get(code, '(未收录)'))
