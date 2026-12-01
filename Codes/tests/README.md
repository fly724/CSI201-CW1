# 测试计划

采用 Python 标准库 `unittest`。在课程 Docker 环境的 `Codes/` 目录运行：

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

2026-11-24 在课程 Dockerfile 构建的 Python 3.12.16 容器中执行，共 86 项通过。协议 22 项、客户端 21 项、M2 网络集成 9 项、M3 房间业务 28 项、M3 配对集成 6 项。具体环境、命令、覆盖与限制见 [M3 交接](../../docs/member3-handoff.md)。

`unit/` 包含协议、客户端与房间规则测试；`integration/` 包含真实 TCP、CLI 子进程、并发和故障测试；`fixtures/` 放测试专用题库或消息样本，客户端运行代码不能借此绕过网络读题。

`test_rooms.py` 用可控时钟测试截止边界、重排计时和旧回调。`test_member3.py` 覆盖真实 5 秒超时、10 个 TCP 客户端的双房间比赛、两个 M1 CLI 答完整场和重赛拒收旧答案。`test_client.py` 覆盖迟到回包、200 字符选项和三种答题输入。M5 的题库边界覆盖和最终集成结果见本文下方及 M5 交接。

| 测试 ID | 计划覆盖 |
| --- | --- |
| T01 | 缺失/空/超限文件，UTF-8/JSON 错误，全字段类型和边界，额外字段、重复 ID、非法 options；失败不监听 |
| T02 | 合法题库启动、指定端口、SERVER_READY 顺序、Ctrl+C 资源释放 |
| T03 | 多人登录、重复 ID、显示名及会话规则 |
| T04 | 目录、创建、加入、成员列表、准备、开赛、离开 |
| T05 | 题序、题目关闭、正确/错误/缺失/迟到/重复答案、计分、最终排序 |
| T06 | 至少 10 客户端和 2 个同时运行的房间，事件/答案/计时/计分隔离 |
| T07 | TCP 分片、合并、长度限制、非法 UTF-8/JSON/字段与未知消息 |
| T08 | 大厅/答题中断连，慢客户端，房主离开，错误输入不影响其他会话 |
| T09 | 目录不泄露题目或选项，开放题目不泄露答案，客户端不读取题库 |

每项用例应记录环境镜像及标签、命令、输入、预期结果、实际结果、日期、对应需求和证据路径。正式证据保存在 `Documentation/evidence/`，只有真实运行后才能填写结果。

## Member 4 并发、计时与清理

新增 `unit/test_member4.py` 的 5 项以及 `integration/test_member4.py` 的 7 项测试。包含 10 客户端双房间同时答题、合并重复答案、写超时故障注入、活动房间队列溢出、查询突发、取消安全清理和活动双房间 SIGINT。复用原辅助方法，不重复计入 M3 测试。Linux SIGINT 子进程用例在 Windows 下跳过，应在 Docker 运行。

从仓库根目录运行：

```sh
docker compose run --rm -T --entrypoint python python -B -W always::ResourceWarning -m unittest tests.unit.test_member4 tests.integration.test_member4 -v
```

本轮 Docker Python 3.12.16 实测：原 86 项基线通过，新增 M4 的 12 项通过，全量 98 项通过（45.581 秒）。真实 SIGINT 用例已执行，没有跳过。全量输出见 `Documentation/evidence/member4/04_full_regression.txt`；设计理由、故障注入边界、环境身份及详细需求映射见 [M4 交接](../../docs/member4-handoff.md)。

## M5 总测试计划与验收

M5 新增题库校验与跨模块启动验收，具体用例、环境身份、证据和局限见 [M5 交接](../../docs/member5-handoff.md)。历史 M3/M4 结果保留为历史记录，最终回归以 `Documentation/evidence/member5/06_final_regression.txt` 为准。

### 分工和层次

| 责任人 | 模块验证 | 集成责任 |
| --- | --- | --- |
| M1 | 协议和客户端单元测试 | 客户端消息和交互兼容性 |
| M2 | 网络、身份、分帧和启动测试 | 原生 TCP 与会话流程 |
| M3 | 房间、计时业务、计分单元测试 | 两个真实 CLI 完成全场及重赛 |
| M4 | 并发调度与清理测试 | 十连接双房间、慢连接、超时及 SIGINT |
| M5 | 题库字段、范围、文件错误测试 | 替换题库、校验先于监听、统一全量回归和证据 |

### 执行与门槛

1. 在课程 Docker 环境确认 Python 3.12 和挂载源码版本，记录镜像身份及被测文件摘要。
2. 先运行受改动影响的 unittest 模块；失败时记录输入、预期、实际、所属模块及修复。
3. 运行完整 discover，要求非零测试数、全部通过；Docker 下不得以跳过 Linux SIGINT 测试代替验证。
4. 检查 Traceback、ResourceWarning、超时和遗留进程；调度耗时提示如实保留，不据此推断硬实时性能。
5. 修复后重跑相关用例和必要的全量回归。保留失败证据，最终报告引用明确的最终记录。
6. 提交前检查两个入口及 README、有效 questions.json、测试、源码模块和最终报告；视频和贡献记录由全组确认。

随机端口由操作系统分配后用于进程启动；极端竞争下可能被抢占，应记录而非隐藏重试。所有子进程均有超时和清理；测试专用临时题库与 socket 在用例结束后释放。控制时钟测试边界，真实计时测试端到端；两者不能互相替代。

### 最终验收覆盖

| 计划 | 实际入口 |
| --- | --- |
| T01 | `unit/test_question_bank.py`、`integration/test_member5.py` |
| T02–T03 | `integration/test_member2.py`、`integration/test_member4.py` |
| T04–T05 | `unit/test_rooms.py`、`integration/test_member3.py` |
| T06 | `integration/test_member3.py`、`integration/test_member4.py` |
| T07 | `unit/test_protocol.py`、`integration/test_member2.py` |
| T08 | `unit/test_member4.py`、`integration/test_member4.py` |
| T09 | `unit/test_rooms.py`、目录网络验证及 M5 替换题库 CLI |

长时负载、跨主机 WAN、全服务器内存上限及持续恶意流量不在本轮已验证范围。最终报告、视频、官方环境更新核对和完整 ZIP 审查仍为发布门槛，不能用自动测试通过替代。

2026-12-01 最终回归：Python 3.12.16，108 项全部通过，耗时 22.876 秒，无跳过用例。完整输出保留于 M5 最终回归记录。
