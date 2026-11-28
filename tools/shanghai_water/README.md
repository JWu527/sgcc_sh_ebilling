# 上海供水 HA 集成桥接安装器

`sgcc_sh_ebilling` 的 Docker 采集器继续负责国家电网、上海燃气和浦东威立雅流程；上海供水是一个独立的 Home Assistant 自定义集成，不能由现有采集容器自动加载。本工具只把上游的 `custom_components/sh_water` 安装到 HA 配置目录，不会读取凭据、重启 HA 或覆盖已有组件。

上游项目：[sunflyonbed/ha-sh-water](https://github.com/sunflyonbed/ha-sh-water)。当前上游仓库没有发现 LICENSE 文件；使用子模块只固定引用和获取上游代码，不会把 Apache-2.0 自动转移给上游代码。请遵守作者仓库说明并保留作者来源。

## 从仓库子模块安装

仓库已将上游项目作为子模块固定在 `integrations/ha-sh-water`。首次克隆后运行：

```bash
git submodule update --init integrations/ha-sh-water
python3 tools/shanghai_water/install_sh_water.py /config --source-dir integrations/ha-sh-water
```

`/config` 换成实际的 HA 配置目录；路径含空格时用引号包起来。指定 `--source-dir` 后，如果路径不存在或不是包含 `custom_components/sh_water` 的源码目录，脚本会直接失败，不会改走网络下载。

## 不使用子模块时

也可以省略 `--source-dir`，脚本尝试浅克隆上游 `main` 分支；没有 git 或克隆失败时再从固定 GitHub 压缩包下载：

```bash
python3 tools/shanghai_water/install_sh_water.py /config
python3 tools/shanghai_water/install_sh_water.py /config --archive-only
```

该组件要求 Home Assistant 2025.1.0 或更高版本。安装完成后重启 Home Assistant，在“设置 → 设备与服务 → 添加集成”中搜索 `Shanghai Water`，然后填写上海供水小程序的手机号、密码和户号。上游接口是微信小程序使用的非官方接口，可能因接口或风控变化失效。不要把手机号、户号、密码、token、cookie 或日志提交到 GitHub。

## 本地测试

测试只使用临时伪造组件，不联网、不接触真实 HA：

```bash
python3 -m unittest discover -s tools/shanghai_water -v
```
