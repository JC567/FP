# -*- coding: utf-8 -*-
"""P0-9 数据查看页「行业」列回归测试。

来源：astock_industry.xlsx（代码→行业，权威）；未收录时回退东方财富行业板块缓存
（industry_map.build_industry_map，缓存于 vr_stocks）。
位置：紧贴 名称 之后。
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pandas as pd
from unittest import mock
import run_task as rt
import industry_map as indmap


def test_build_industry_map_logic():
    name_df = pd.DataFrame({'板块名称': ['白酒', '银行']})
    cons_baijiu = pd.DataFrame({'代码': ['600519', '000858'], '名称': ['贵州茅台', '五粮液']})
    cons_bank = pd.DataFrame({'代码': ['601398'], '名称': ['工商银行']})

    def fake_board_name_em():
        return name_df

    def fake_board_cons_em(symbol):
        return cons_baijiu if symbol == '白酒' else cons_bank

    with mock.patch('akshare.stock_board_industry_name_em',
                    side_effect=fake_board_name_em), \
         mock.patch('akshare.stock_board_industry_cons_em',
                    side_effect=fake_board_cons_em):
        mp = indmap.build_industry_map()
    assert mp.get('600519') == '白酒', mp
    assert mp.get('000858') == '白酒', mp
    assert mp.get('601398') == '银行', mp
    print('test_build_industry_map_logic OK')


def test_prepare_places_industry_after_name():
    df = pd.DataFrame({
        '排名': [1], '代码': ['600519'], '名称': ['贵州茅台'],
        '最新分红率': [2.0], 'EPS分红率': [50.0], '昨日分红率': [1.9],
        '当前PE': [30.0], '每股分红合计': [1.0], '最新价': [1700.0],
        '行业': ['白酒'],
    })
    out = rt.TaskApp._prepare_data_view(df, {})
    cols = list(out.columns)
    assert cols.index('行业') == cols.index('名称') + 1, cols
    assert 'EPS分红率' not in cols and '昨日分红率' not in cols
    assert '最新价格去年分红率' in cols
    print('test_prepare_places_industry_after_name OK')


def test_prepare_fills_industry_from_cache():
    df = pd.DataFrame({
        '排名': [1], '代码': ['600519'], '名称': ['贵州茅台'],
        '最新分红率': [2.0], '当前PE': [30.0], '每股分红合计': [1.0], '最新价': [1700.0],
    })
    from valresearch.data import industry_cache as ic
    with mock.patch.object(rt, 'excel_industry_map', return_value={}), \
         mock.patch.object(ic, '_industry_cache', {'600519': '白酒'}), \
         mock.patch.object(ic, '_cache_loaded', True):
        out = rt.TaskApp._prepare_data_view(df, {})
    cols = list(out.columns)
    assert out['行业'].iloc[0] == '白酒', '应从缓存补行业'
    assert cols.index('行业') == cols.index('名称') + 1, cols
    print('test_prepare_fills_industry_from_cache OK')


def test_prepare_uses_excel_industry():
    """astock_industry.xlsx 为权威来源：覆盖 CSV 旧值，并按代码（补齐 6 位）匹配。"""
    df = pd.DataFrame({
        '排名': [1, 2], '代码': [600519, 600210], '名称': ['贵州茅台', '紫江企业'],
        '最新分红率': [2.0, 5.0], '当前PE': [30.0, 10.0],
        '每股分红合计': [1.0, 1.0], '最新价': [1700.0, 20.0],
        '行业': ['食品行业', ''],
    })
    with mock.patch.object(rt, 'excel_industry_map',
                           return_value={'600519': '白酒Ⅱ', '600210': '包装印刷'}):
        out = rt.TaskApp._prepare_data_view(df, {})
    assert list(out['行业']) == ['白酒Ⅱ', '包装印刷'], out['行业'].tolist()
    cols = list(out.columns)
    assert cols.index('行业') == cols.index('名称') + 1, cols
    print('test_prepare_uses_excel_industry OK')


def test_industry_excel_lookup():
    """astock_industry.xlsx：代码补零 + 缺失文件不抛异常。"""
    import industry_excel as ie
    assert ie.norm_code(1) == '000001', ie.norm_code(1)
    assert ie.norm_code(605368) == '605368'
    assert ie.norm_code('002271') == '002271'
    assert ie.norm_code(None) == ''
    assert ie.load_map('no_such_industry_file.xlsx') == {}
    mp = ie.load_map()
    if mp:   # 文件存在时应可查到 600519
        assert mp.get('600519'), '应能从 Excel 取到 600519 的行业'
    print('test_industry_excel_lookup OK')


def test_save_config_ignores_industry_only_rows():
    """只有行业有值的行不算"已配置"，不得写入手动配置（否则会清空既有排除标记）。"""
    import tempfile

    class Dummy:
        cfg_rows = [
            {'代码': '600519', '名称': '贵州茅台', '行业': '白酒Ⅱ',
             '是否保留': '', '买入提醒pe': '', '买入提醒价格': '', '买入pb': ''},
            {'代码': '000001', '名称': '平安银行', '行业': '银行Ⅱ',
             '是否保留': '否', '买入提醒pe': '', '买入提醒价格': '', '买入pb': ''},
        ]

    fd, tmp = tempfile.mkstemp(suffix='.csv')
    os.close(fd)
    try:
        with mock.patch.object(rt, 'MANUAL', tmp), \
             mock.patch.object(rt, 'messagebox') as mb:
            mb.askyesno.return_value = False
            rt.TaskApp._save_config_impl(Dummy())
        d = pd.read_csv(tmp, encoding='utf-8-sig', dtype={'代码': str})
        assert list(d['代码']) == ['000001'], d['代码'].tolist()
        assert '行业' in d.columns
        assert d['行业'].iloc[0] == '银行Ⅱ'
    finally:
        os.remove(tmp)
    print('test_save_config_ignores_industry_only_rows OK')


if __name__ == '__main__':
    test_build_industry_map_logic()
    test_prepare_places_industry_after_name()
    test_prepare_fills_industry_from_cache()
    test_prepare_uses_excel_industry()
    test_industry_excel_lookup()
    test_save_config_ignores_industry_only_rows()
    print('== P0-9 数据查看页行业列 全部通过 ==')
