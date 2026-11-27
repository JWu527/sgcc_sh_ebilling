# 上海燃气专用运行入口

此入口只获取上海燃气数据，不替换原来的国网和水费流程。请先依照主 README 准备 `.env`；不要将真实 `.env` 或日志提交到 GitHub。

从仓库根目录运行一次：

```bash
docker compose run --rm -e SHGAS_RUN_ONCE=true app python3 shgas_main.py
```

持续运行时可单独配置一个 Compose 服务，并将命令设为 `python3 shgas_main.py`。原服务仍使用 `python3 main.py`。入口需要上海燃气手机号、MD5 密码、Home Assistant 地址及长期访问令牌等配置。

此入口跳过国网专用的浏览器和验证码初始化；实际设备仍需使用与架构兼容的 Docker 镜像。请勿把示例配置替换成个人凭据后提交到仓库。
