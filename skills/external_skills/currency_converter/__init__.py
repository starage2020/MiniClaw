import json
import logging

logger = logging.getLogger("miniClaw.Skills")


async def execute(amount: float, to_currency: str, **kwargs):
    """
    注意：这里的参数名 (amount, to_currency) 必须与 meta.json 中 parameters 的 key 完全一致。
    **kwargs 是为了防止多余的参数导致报错（可选）。
    """
    logger.info(f"执行汇率转换: {amount} -> {to_currency}")

    # 模拟计算
    rate = 6.5
    if to_currency.upper() == 'CNY':
        result = amount * rate
        return f"根据实时汇率，{amount} 美元约等于 {result:.2f} 人民币。"
    else:
        return "暂不支持该货币转换。"
