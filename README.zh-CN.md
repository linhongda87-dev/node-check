# node-check 节点测速检查工具

![node-check](docs/banner.png)

![demo](docs/demo.png)

测宽带节点速度的，看看节点快不快、稳不稳，是不是真住宅 IP。

网页版直接测：https://linhongda87-dev.github.io/node-check/

一个命令行小工具，专门回答自建/租用代理节点和服务器时最常问的几个问题：

1. 这个节点延迟多少、稳不稳、丢不丢包？
2. 我的出口 IP 是什么？是住宅 IP、机房 IP、移动网络，还是已被标记的代理/VPN 出口？
3. 服务器的端口到底通不通？防火墙/安全组放行了没有？
4. 域名解析到哪个 IP？A 记录和 AAAA 记录都有吗？

零第三方依赖，只用 Python 3.10+ 标准库。下载下来就能跑，不用装一堆包。

[English README](README.md) · [测试记录 TESTING.md](TESTING.md) · [更新日志 CHANGELOG.md](CHANGELOG.md)

## 功能一览

| 命令 | 做什么 | 典型场景 |
| --- | --- | --- |
| `ping` | TCP 连接延迟，多次采样，给最小/平均/最大/抖动/丢包 | 比较几个节点的快慢和稳定性 |
| `ip` | 查自己出口 IP，或查任意 IP 的 ASN/运营商/位置/IP 类型 | 验证商家说的"住宅 IP"是不是机房 IP |
| `dns` | 解析域名的 A / AAAA 记录 | 域名刚解析完，确认生效没有 |
| `port` | 检查一个或多个 TCP 端口通不通 | 改完安全组/防火墙，确认端口真的开了 |
| `check` | 一键全查：DNS + 延迟 + 端口 + IP 类型 | 拿到一台新服务器，先整体摸一遍 |
| `batch` | 一次测多个节点，出按平均延迟排序的对比表 | 几个节点一次测完挑最快的 |

## 安装

要求：Python 3.10 或更高版本。先确认版本：

```bash
python3 --version
```

方式一：安装成命令（推荐，装完任何目录都能用 `node-check`）：

```bash
cd node-check
pip install .
node-check --version
```

方式二：免安装直接跑（在项目目录里）：

```bash
# macOS / Linux
PYTHONPATH=src python3 -m node_check.cli --help

# Windows PowerShell
$env:PYTHONPATH="src"; python -m node_check.cli --help
```

## 详细使用说明

### 1. ping —— 测延迟和稳定性

```bash
node-check ping 1.1.1.1 --port 443 --count 5
```

参数：

- `host`（必填）：IP 或域名，也可以直接写 `host:port`，例如 `node-check ping example.com:8443`；IPv6 写 `[::1]:443` 这种格式。
- `--port`：测哪个端口，默认 443。如果 `host` 里已经带了端口，以 `--port` 为准。
- `--count`：测几次，默认 5 次。想看稳定性建议 10–20 次。
- `--timeout`：单次超时秒数，默认 3 秒。跨国节点慢的话可以加大到 5。
- `--json`：输出 JSON，方便写脚本记录。

输出示例（2026-12-16 15:55 实测，见 [TESTING.md](TESTING.md)）：

```text
  #1 1.90 ms
  #2 0.32 ms
  #3 0.31 ms
  #4 0.31 ms
  #5 0.28 ms
1.1.1.1:443 sent=5 received=5 loss=0.0% min=0.28ms avg=0.62ms max=1.9ms jitter=0.4ms
```

怎么看结果：

- `avg` 平均延迟：粗略参考——50ms 内很跟手，50–150ms 日常使用没问题，150–300ms 跨国线路常见、能用但别指望跟手，300ms 以上直播/游戏会明显难受。具体还要看距离，跨太平洋物理延迟本身就高。
- `jitter` 抖动：相邻两次延迟差的平均值。越小越稳。抖动大说明线路忽快忽慢，直播推流、语音通话最怕这个。
- `loss` 丢包率：只要不是 0% 就值得警惕，说明连接有失败，可能是线路拥堵、端口被限速或服务器负载高。
- 第一次采样常常偏高（包含 DNS 解析和连接预热），看后面几次和平均值更准。

说明：这里测的是 **TCP 连接建立时间**，不是 ICMP ping。好处是很多服务器禁 ICMP 也能测，而且更接近代理 TCP 流量的真实感受。缺点是它不测带宽——延迟低不等于下载快，带宽要另外用测速工具。

注意 UDP 节点：Hysteria2、WireGuard 这类走 UDP 的协议，没法用 TCP ping 测它自己的端口。办法是测同一台服务器的一个 TCP 端口（比如 443 或 22）看线路延迟，或者连上节点后用下面的 `ip` 命令看出口。

### 2. ip —— 查出口 IP 和 IP 类型

查自己的出口 IP（不带参数）：

```bash
node-check ip
```

**关键用法**：先连上你的代理节点（开全局/TUN 模式，确保命令行流量也走节点），再跑这条命令，查到的就是节点的出口 IP 和类型。连节点前先跑一次、连上后再跑一次，两次对比就能确认流量到底走没走节点。

查任意一个 IP：

```bash
node-check ip 1.1.1.1
```

输出示例（2026-12-16 15:55 实测）：

```text
IP:       1.1.1.1
Type:     hosting/datacenter
ASN:      AS13335 Cloudflare, Inc. (CLOUDFLARENET)
ISP/Org:  Cloudflare, Inc / APNIC and Cloudflare DNS Resolver project
Location: South Brisbane, Queensland, Australia
Flags:    hosting
```

字段说明：

- `Type` IP 类型，四种：`proxy/VPN exit`（已被标记的代理/VPN 出口）、`hosting/datacenter`（机房/数据中心）、`mobile carrier`（移动运营商网络）、`residential/ISP`（没被标记为以上三类，通常是住宅/宽带运营商）。
- `ASN`：这个 IP 属于哪个自治系统，括号里是 ASN 名字。看 ASN 就能大致知道 IP 是谁家的——云厂商的 ASN 基本就是机房 IP。
- `ISP/Org`：运营商和组织名。
- `Location`：IP 注册地位置，仅供参考，不等于服务器物理位置。
- `Flags`：原始标记，`proxy` / `hosting` / `mobile`，没有就是 `none`。

IP 类型判定顺序：`proxy` > `hosting` > `mobile` > 都没有才归为住宅/ISP。

**重要提醒**：`residential/ISP` 的意思是"没被公开数据库标记"，不是"铁证是干净住宅 IP"。共享池、刚换段、数据库没更新的 IP 都可能标错。商家宣称"真住宅"时，这个工具能帮你排除明显是机房的，但不能单独作为干净程度的证明，要结合 ASN、运营商名和实际使用表现一起看。

数据来源：IP 信息查公开接口 [ip-api.com](https://ip-api.com)；出口 IP 依次试 `api.ipify.org`、`ifconfig.me`、`icanhazip.com` 三个公开服务，第一个成功就用。也就是说跑 `ip` 命令时，你的出口 IP 会被这些服务看到、被查询的 IP 会发给 ip-api.com——这是查 IP 类型的必然代价，介意的话不要用这条命令查敏感 IP。

### 3. dns —— 查域名解析

```bash
node-check dns example.com
```

输出 A 记录（IPv4）和 AAAA 记录（IPv6）。走的是你本机系统的解析器，所以结果受你当前 DNS 设置影响；刚改完解析记录时用它确认是否生效。支持 `--json`。

### 4. port —— 查端口通不通

```bash
node-check port example.com 22 80 443 8443
```

一次可以查多个端口。输出 `open` 表示能连上；`closed/filtered` 表示连不上——注意这个结果分不清是"端口没开服务"还是"被防火墙/安全组拦了"，两种情况在外面看都一样，需要去服务器上确认服务在跑、安全组放行了。`--timeout` 可调单端口超时，默认 3 秒。

### 5. check —— 一键全查

```bash
node-check check example.com --ports 22,80,443 --count 5
```

一条命令依次做：DNS 解析（域名才做）→ 主端口延迟统计 → 逐个端口连通 → IP 类型查询。参数：`--port` 主端口（默认 443，或 `host:port` 里的端口）、`--ports` 要探的端口列表（逗号分隔，默认 `22,80,443`）、`--count` 延迟采样次数（默认 5）。

拿到一台新服务器/新节点时先跑这个，基本情况一屏看完。

### 6. batch —— 多个节点一次测完对比

```bash
node-check batch 1.1.1.1 8.8.8.8 --count 10
node-check batch --file nodes.txt --count 10
```

`nodes.txt` 一行一个 `地址` 或 `地址:端口`，空行和 `#` 开头的注释行
自动跳过。结果按平均延迟从低到高排成对比表，测不通的排最后、延迟
显示 `-`。`--port` 改默认端口（默认 443），`--json` 给脚本用。
至少一个节点有回复退出码 0，全没回复退出码 1。

实测示例（2026-12-21 10:27 Asia/Shanghai，`--count 3`）：

```text
target                        loss%      avg   jitter      min      max  recv/sent
8.8.8.8:443                     0.0     0.32     0.23     0.16     0.47  3/3
1.1.1.1:443                     0.0     0.87     0.85     0.28     1.99  3/3
(latency in ms, sorted by avg; '-' = no reply)
```

### 全局参数

```bash
node-check --version   # 看版本
node-check --help      # 看帮助，每个子命令也能加 --help
```

退出码：成功 0；测不通/无结果 1；参数或查询错误 2。写脚本定时监控时可以用退出码判断。

## 常见使用流程

**流程一：验证商家说的"美国住宅 IP"**
1. 不连节点跑 `node-check ip`，记下自己真实出口。
2. 连上节点（全局模式）再跑 `node-check ip`。
3. 出口变了说明流量走了节点；看 `Type` 是不是 `residential/ISP`、`ASN` 是不是美国宽带运营商（比如 Verizon、AT&T、Comcast 这类），而不是云厂商。如果显示 `hosting/datacenter`，那就不是住宅 IP。

**流程二：几个节点比快慢**
把节点写进 `nodes.txt`，跑 `node-check batch --file nodes.txt --count 10` 一次测完，比 `avg` 和 `jitter`，两个都小的胜出。不同时间段各测一次，晚高峰的表现最说明问题。

**流程三：服务器连不上了，先定位问题**
跑 `node-check check 服务器地址`：DNS 没结果是解析问题；延迟 100% 丢包是服务器或线路问题；延迟通但某个端口 `closed/filtered` 是服务没起或安全组没放行。

**流程四：改完防火墙/安全组确认**
跑 `node-check port 服务器地址 端口号`，显示 `open` 才算真的通了，不要只看控制台里"已保存"。

## 测试记录

每次实测都记录在 [TESTING.md](TESTING.md)，包含测试时间、命令、目标和结果，方便回溯和对比。最新一条：2026-12-21 10:27（Asia/Shanghai），13 个单元测试全过，`batch/ping/ip` 对公开地址实测均正常。

## 常见问题

**为什么 ping 延迟和测速网站不一样？**
测速网站测的是下载/上传带宽，这里测的是连接建立延迟，是两个不同的指标。延迟低、带宽小，或者反过来，都可能发生。

**为什么第一次延迟明显比后面高？**
第一次包含 DNS 解析和连接预热，属正常现象，看平均值和后面几次。

**显示 residential 就一定是干净住宅 IP 吗？**
不一定，见上面 `ip` 一节的重要提醒。它只能排除明显被标记的机房/代理 IP。

**端口显示 closed/filtered，但我明明开了服务？**
依次查：服务是否真的在监听这个端口、服务器防火墙、安全组/云厂商控制台的入站规则、端口号有没有写错。

**能测 UDP 端口吗？**
当前版本只测 TCP。UDP 节点（Hysteria2、WireGuard）用同服务器的 TCP 端口测线路延迟，连上后用 `ip` 查出口。

## 开发

```bash
python3 -m unittest discover -s tests -v
```

项目结构：

```text
src/node_check/
  cli.py    命令行入口，六个子命令
  core.py   核心逻辑：延迟统计、IP 分类、DNS、端口、出口 IP
tests/
  test_core.py   单元测试（主机解析、延迟统计、IP 分类等）
```

CI：GitHub Actions 在 Python 3.10 / 3.11 / 3.12 上跑单元测试。

## 路线图（计划中，未实现）

- 导出 Markdown/CSV 报告，方便存档和分享
- 定时监控模式：间隔复测，丢包或延迟超阈值时提醒

## 使用边界

只测你自己拥有或有权测试的主机。端口检查是单次正常连接，不是端口扫描工具，不要拿它扫别人的服务器。

## 许可证

MIT © Hongda Lin
