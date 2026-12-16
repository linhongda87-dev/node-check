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
