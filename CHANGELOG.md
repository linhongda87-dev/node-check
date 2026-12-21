# 更新日志 / Changelog

## 0.2.0 — 2026-12-21

- 新增 `batch` 子命令（路线图第一项）：一次测多个节点出对比表，
  按平均延迟排序；目标可直接写在命令行，也可 `--file nodes.txt`
  从文件读（一行一个，`#` 开头是注释），支持 `--port/--count/--timeout/--json`
- 单元测试 11 → 13 个（新增批量列表解析与对比表渲染）
- User-Agent 更新为 node-check/0.2.0 并带仓库地址

## 0.1.0 — 2026-12-16

首个版本。五个子命令，零第三方依赖（Python 3.10+ 标准库）：

- `ping`：TCP 连接延迟多次采样，输出 min/avg/max/抖动/丢包，支持 `--json`
- `ip`：查自己出口 IP（ipify/ifconfig.me/icanhazip 三服务轮询兜底），
  或查任意 IP 的 ASN/运营商/位置/IP 类型（ip-api.com 公开接口，
  归纳为代理出口/机房/移动/住宅）
- `dns`：A/AAAA 解析，支持 `--json`
- `port`：多端口 TCP 连通检查
- `check`：一键全查（DNS+延迟+端口+IP 类型）

配套：中英双语 README（含详细使用说明）、MIT LICENSE、GitHub Actions CI
（Python 3.10/3.11/3.12）、11 个单元测试、测试记录 TESTING.md。
