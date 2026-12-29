"""Small arithmetic cross-checks. No external libraries, clinical judgments or raw-data inference."""
import argparse
from decimal import Decimal, InvalidOperation, localcontext
import sys


def number(s):
    try:
        v=Decimal(s)
    except InvalidOperation:
        raise argparse.ArgumentTypeError("需要十进制数")
    if not v.is_finite() or abs(v.adjusted())>250 or len(v.as_tuple().digits)>150:
        raise argparse.ArgumentTypeError("数值不是有限常规统计量")
    return v


def assess(a):
    if a.op=="rate":
        if not (0<=a.event<=a.total and a.total>0 and 0<=a.percent<=100):
            raise ValueError("需满足 0 ≤ 事件数 ≤ 分母，分母为正，百分数在 0 至 100 之间")
        actual=Decimal(a.event)*100/Decimal(a.total)
        digits=max(0,-a.percent.as_tuple().exponent)
        tolerance=Decimal('0.5')*(Decimal(10)**-digits)
        delta=abs(actual-a.percent)
        result=("与显示精度相容" if delta<tolerance else
                "在舍入边界，查原值及舍入规则" if delta==tolerance else "超出普通四舍五入范围")
        return f"{a.event}/{a.total} × 100 = {actual:.12g}%，报告 {a.percent}%，相差 {delta:.12g} 个百分点。{result}。先确认同一人群、时点及分母，排除权重或模型估计。"
    if a.op=="flow":
        if a.start<0 or any(n<0 for n in a.parts):
            raise ValueError("样本计数应为非负整数")
        used=sum(a.parts)
        return f"基数 {a.start}，去向合计 {used}，差额 {a.start-used}。仅对同一单位、互斥且穷尽的去向有意义。先查重叠、缺测和分析集。"
    if not 0<=a.p<=1 or not 0<a.alpha<1 or a.lower>a.upper:
        raise ValueError("请核对 p、显著性水平和区间端点")
    inside=a.lower<=a.null<=a.upper
    findings=["区间包含指定零效应值" if inside else "区间排除指定零效应值",
              f"p {('<' if a.p<a.alpha else '=' if a.p==a.alpha else '>')} {a.alpha}"]
    if a.p==a.alpha or a.null in (a.lower,a.upper):
        findings.append("显示值位于边界，请查未舍入数值")
    elif not a.matched:
        findings.append("未确认检验与区间条件相同，暂不比较")
    elif inside==(a.p<a.alpha):
        findings.append("方向提示不一致，请核对方法、舍入、数据和原文，不直接判错")
    else:
        findings.append("两种显示在给定条件下未见方向冲突")
    return "。".join(findings)+"。"


def main():
    parser=argparse.ArgumentParser(description="仅检查录入的数字，计算不代表审查结论。")
    sub=parser.add_subparsers(dest="op",required=True)
    t=sub.add_parser("rate",help="计数与报告百分数的舍入核对")
    t.add_argument("event",type=int)
    t.add_argument("total",type=int)
    t.add_argument("percent",type=number,help="百分数，20.0%% 输入 20.0")
    t=sub.add_parser("flow",help="基数与互斥去向的守恒")
    t.add_argument("start",type=int)
    t.add_argument("parts",type=int,nargs="+")
    t=sub.add_parser("interval",help="同一估计量的双侧检验与相应区间，需显式指定零效应值")
    for k in ("lower","upper","p","null","alpha"):
        t.add_argument(k,type=number)
    t.add_argument("--matched",action="store_true",help="已经确认同一估计、数据、双侧方法、调整、零假设及与 alpha 配套的置信水平")
    args=parser.parse_args()
    try:
        with localcontext() as ctx:
            ctx.prec=200
            print(assess(args))
        return 0
    except (ValueError,ArithmeticError)as exc:
        print("未核实 "+str(exc),file=sys.stderr)
        return 1

if __name__=="__main__":
    if hasattr(sys.stdout,"reconfigure"):sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
