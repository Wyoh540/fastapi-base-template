"""FastAPI 参考应用。

按领域（``auth``、``posts``）而不是文件类型组织模块；跨领域导入须显式写出模块名：

    from backend.apps.auth import service as auth_service
"""
