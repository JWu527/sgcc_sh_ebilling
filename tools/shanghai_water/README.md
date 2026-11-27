# 上海供水 HA 集成桥接安装器

你的 `sgcc_sh_ebilling` 负责 Docker 中的国家电网、上海燃气和浦东威立雅流程；`ha-sh-water` 是另一个独立的 Home Assistant 自定义集成。这个目录提供安全安装脚本，把上游仓库 `main` 分支的 `custom_components/sh_water` 安装到现有 HA 配置目录。它不会把第三方代码合并进主项目，也不会自动重启 HA。

上游项目：[sunflyonbed/ha-sh-water](https://github.com/sunflyonbed/ha-sh-water)（当前使用其 `main` 分支）。上游仓库当前没有发现 LICENSE 文件，因此本工具只下载并安装上游组件，不重新发布其源代码；使用时请遵守上游作者的仓库说明和 GitHub 条款。

## 安装

在能访问 HA 配置目录的机器上，从本仓库根目录运行（将 `/config` 替换为实际的 Home Assistant 配置目录）：

```bash
python3 tools/shanghai_water/install_sh_water.py /config
```

如果没有 `git`，或希望直接使用 GitHub 源码压缩包：

```bash
python3 tools/shanghai_water/install_sh_water.py /config --archive-only
```

脚本只接受一个明确的配置目录，不通过 shell 拼接命令；目标若已经存在 `custom_components/sh_water`，会停止并保留原文件，不覆盖。下载失败或复制中断时会清理临时目录和不完整目标。路径包含空格时可以直接用引号包起来。

安装完成后，在 Home Assistant 中重启，再到“设置 → 设备与服务 → 添加集成”搜索 `Shanghai Water`。根据上游说明填写上海供水小程序的手机号、密码和户号。不要把这些信息、token、cookie 或日志提交到 GitHub。

也可以使用 HACS 安装：在 HACS 的自定义仓库中添加上游项目地址，类型选择 Integration，安装 Shanghai Water 后重启 HA 并添加集成。该组件需要 Home Assistant 2025.1.0 或更高版本。

此安装器不会自动修改 Docker Compose，也不会重启你现有的 `sgcc_sh_ebilling` 容器。上游接口是微信小程序使用的非官方接口，可能因接口或风控变化而失效；安装前请先备份 HA 配置。

## 本地测试

测试只使用临时目录中的伪造组件，不联网、不接触真实 HA：

```bash
python3 -m unittest discover -s tools/shanghai_water -v
```
