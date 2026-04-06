# backend/app/external/exceptions.py

class QWeatherError(Exception):
    """和风天气 API 基础异常"""
    pass


class RateLimitExceeded(QWeatherError):
    """请求次数超限"""
    pass


class APIResponseError(QWeatherError):
    """API 响应错误"""
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(f"API Error [{code}]: {message}")


class NetworkError(QWeatherError):
    """网络错误"""
    pass


# 错误码映射
ERROR_CODES = {
    "200": "请求成功",
    "204": "请求成功，但无数据",
    "400": "请求错误",
    "401": "认证错误",
    "402": "超过访问次数",
    "403": "无访问权限",
    "404": "查询的数据不存在",
    "429": "请求超过限制",
    "500": "服务器错误",
}