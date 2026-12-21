# 测试记录 / Test Log

每一次实测都记在这里：测试时间、版本、命令、目标、结果、结论。
新记录往下追加，不改旧记录；旧记录有误时新开一条更正并注明。

Every real test run is recorded here: time, version, command, target,
result, conclusion. Append new entries; never rewrite old ones.

记录格式 / Entry format:

```text
## YYYY-MM-DD HH:MM 时区 — 标题
- 版本 / Version:
- 环境 / Environment:
- 命令与结果 / Commands & results:
- 结论 / Conclusion:
```

---

## 2026-12-16 约 15:54 Asia/Shanghai — v0.1.0 首次实测（开发完成时）

- 版本 / Version: node-check 0.1.0
- 环境 / Environment: 开发机（云端 Linux，Python 3.12），出口经 Cloudflare WARP
- 命令与结果 / Commands & results:
  - `python -m unittest discover -s tests` → 11 个测试全部通过
  - `node-check ping 1.1.1.1 --count 5` → 5/5 成功，丢包 0%，avg 1.1ms
  - `node-check port 1.1.1.1 53 443` → 两个端口均 open
  - `node-check ip 1.1.1.1` → AS13335 Cloudflare，Type: hosting/datacenter，位置澳大利亚
  - `node-check ip`（查自己出口）→ 成功查到出口 IP，判为 proxy/VPN exit（Cloudflare WARP），与实际环境一致
  - `node-check check 1.1.1.1` → 全流程跑通（延迟+端口+IP 类型）
  - `node-check dns example.com` → 有解析结果（本机环境返回的地址）
- 结论 / Conclusion: 五个子命令全部可用；IP 类型判定与实际环境相符。

## 2026-12-16 15:55 Asia/Shanghai — v0.1.0 复测（交付前核对）

- 版本 / Version: node-check 0.1.0
- 环境 / Environment: 同上；`--help` 五个子命令参数逐个核对，与 README 一致
- 命令与结果 / Commands & results:
  - `node-check ping 1.1.1.1 --count 3` → 3/3 成功，loss 0.0%，min 0.27ms，avg 0.93ms，max 2.21ms，jitter 0.97ms
  - `node-check ip 1.1.1.1` → hosting/datacenter，AS13335 Cloudflare, Inc. (CLOUDFLARENET)，South Brisbane, Queensland, Australia，Flags: hosting
  - `node-check port 1.1.1.1 53 443` → 均 open
  - `python -m unittest discover -s tests` → Ran 11 tests, OK
- 结论 / Conclusion: 与首次实测一致，无回归。

## 2026-12-16 15:55:45–15:55:47 Asia/Shanghai — v0.1.0 文档完善后全量复测

- 版本 / Version: node-check 0.1.0（`node-check --version` 输出确认）
- 环境 / Environment: 同上
- 命令与结果 / Commands & results:
  - `python -m unittest discover -s tests -v` → Ran 11 tests in 0.001s, OK
  - `node-check ping 1.1.1.1 --count 5` → 5/5 成功，loss 0.0%，min 0.28ms，avg 0.62ms，max 1.9ms，jitter 0.4ms（逐次：1.90 / 0.32 / 0.31 / 0.31 / 0.28 ms，第一次偏高符合预期）
  - `node-check ip 1.1.1.1` → hosting/datacenter，AS13335 Cloudflare，Flags: hosting
  - `node-check port 1.1.1.1 53 443` → 均 open
  - `node-check dns example.com` → A: 198.18.41.205，AAAA: (none)。注：198.18.x.x 是本机代理环境的 fake-IP，不是 example.com 的公网地址；工具如实返回系统解析器结果，行为正确。
- 结论 / Conclusion: 全部通过。README 中的示例输出取自本次实测。

## 2026-12-16 16:03–16:09 Asia/Shanghai — 发布到 GitHub 与 CI 首跑

- 版本 / Version: node-check 0.1.0
- 仓库 / Repository: https://github.com/linhongda87-dev/node-check （公开，main 分支）
- 过程 / Process: Muse GitHub 应用 16:03 安装完成（All repositories）；整包推送因 git trees 接口 403 不可用，改为逐文件推送 12 个文件；CI 文件因应用无 workflows 权限，改在网页手动创建。
- 结果 / Result: 13 个文件全部在仓库中，README 完整显示；CI #1、#2 均 Success（Python 3.10/3.11/3.12 三个版本测试全过，约 13–15 秒）。
- 结论 / Conclusion: v0.1.0 已公开发布，CI 绿。

## 2026-12-21 10:25–10:27 Asia/Shanghai — v0.2.0 周维护：新增 batch 批量对比

- 版本 / Version: node-check 0.2.0（`node-check --version` 输出确认）
- 环境 / Environment: 开发机（云端 Linux，Python 3.12）
- 命令与结果 / Commands & results:
  - `PYTHONPATH=src python3 -m unittest discover -s tests -v` → Ran 13 tests, OK（新增 batch 解析/表格 2 个）
  - `node-check ping 1.1.1.1 --count 5` → 5/5 成功，loss 0.0%，min 0.37ms，avg 1.05ms，max 3.68ms，jitter 0.87ms
  - `node-check ip 1.1.1.1` → hosting/datacenter，AS13335 Cloudflare，Flags: hosting
  - `node-check batch --file nodes.txt --count 3`（文件含 1.1.1.1、8.8.8.8）→ 两行对比表按 avg 排序：8.8.8.8:443 avg 0.32ms、1.1.1.1:443 avg 0.87ms，均 loss 0.0%、3/3
  - `node-check batch 1.1.1.1 --count 2 --json` → JSON 数组正常，avg 1.14ms
- 结论 / Conclusion: batch 批量对比可用，旧命令无回归。
