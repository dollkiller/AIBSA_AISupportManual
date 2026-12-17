"""架空の価格改訂を構造化済み条件から確認する試験専用関数。"""
from datetime import date

def evaluate(fields, ctx, status):
    approved = status == '公開' and date.fromisoformat(ctx['order_date']) >= date(2027,1,10)
    if ctx['shop'] != '試験店A':
        return ('対象外',None)
    item, style, n = fields['item'], fields['style'], fields['quantity']
    if style == '別仕様':
        return ('個別見積',None)
    if item == '不明':
        return ('商品区分',None)
    if item in ['缶','化粧箱'] or style == '直のし':
        return ('案内可',0)
    if style != '包装後のし':
        return ('包装方法',None)
    if type(n) != int or n <= 0:
        return ('包装する個数',None)
    return ('案内可',n * (22 if approved else 0))
