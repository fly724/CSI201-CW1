# Member 5 交接：题库校验、集成测试与 Docker 验收

## 范围与交付

M5 负责题库格式验收、跨模块集成、总测试计划与环境证据。M1–M4 继续负责各自模块的单元测试和缺陷修复；本轮没有复制其测试，也没有改动现有协议或业务规则。

- `Codes/tests/unit/test_question_bank.py`：8 个测试方法，内部使用 subTest 覆盖各字段与边界组合。
- `Codes/tests/integration/test_member5.py`：2 个真实进程集成用例，验证启动顺序和替换题库兼容性。
- `Codes/tests/README.md`：统一测试计划、分工、验收门槛和缺陷处理。
- `Documentation/evidence/member5/`：真实 Docker 输出、环境身份、Dockerfile 比对和被测源码 SHA256。

现有 `quiz_server/question_bank.py` 已实现强制 schema，本轮新增验收未发现需要修改的生产缺陷，因此保留实现。

## 校验设计与边界

服务器调用 `load_and_validate_questions()` 读取并完整校验题库，然后才构造运行中的监听服务。读取上限为 1,000,001 字节，超过 1,000,000 字节即拒绝，避免为了判断超限而读入整个大文件。1 MB 沿用项目的十进制解释；这是明确的实现约定，若教师另行指定边界需要同步调整。

验证内容包括根对象、必需字段、精确整数类型（拒绝 bool）、quiz/题目数量、ID 字符集及全文件唯一性、可见文本长度、A/B/C/D 的完整选项键集、答案集合、时限与分数范围。非 options 对象允许额外字段，保留数组顺序和 Unicode 文本。NaN 等非标准 JSON 常量被拒绝。任一错误使整个文件无效，不跳过坏题。

| 新增用例 | 验证范围 | 需求 |
| --- | --- | --- |
| `test_distributed_banks` | 两份交付题库均通过，至少两个 quiz | REQ-01、REQ-11 |
| `test_every_required_field_missing_or_wrong_type` | 每个必需字段缺失、null、错误容器/标量类型、bool/浮点数 | REQ-01 |
| `test_string_and_integer_boundaries` | 字符长度、ID 长度、schema、时限和分数上下界及越界 | REQ-01 |
| `test_array_bounds_and_global_identifiers` | quiz 1/20、题目 5/50、越界及跨 quiz 重复题号 | REQ-01 |
| `test_options_answers_and_visible_strings` | 选项缺键/多键/空值/超长/错误类型，非法答案、ID、不可见题干 | REQ-01 |
| `test_non_object_array_items_and_visible_metadata` | 非对象数组成员、空白或含控制字符的元数据 | REQ-01 |
| `test_additional_fields_unicode_and_order_preserved` | 额外字段兼容、Unicode 及数组顺序 | REQ-01 |
| `test_file_errors_and_exact_byte_limit` | 缺失、空文件、非法 UTF-8/JSON/根对象、精确文件大小边界 | REQ-01 |
| `test_invalid_banks_fail_validation_before_binding_occupied_port` | 真实服务器进程先校验最后一题等错误，再尝试绑定端口；错误退出且无 READY | REQ-01、REQ-06、REQ-09 |
| `test_submitted_client_reads_replacement_catalog_over_tcp` | 真实 server.py + client.py 使用三套新 ID 的题库；客户端工作目录没有题库，仍能读取目录并正常退出 | REQ-03、REQ-08、REQ-09 |

占用端口的用例通过对照组区分阶段：无效题库必须报告校验错误；同一端口和合法题库则到达 bind 并报告端口占用。这验证启动顺序，不能用“没有打印 READY”代替全部网络验证。替换题库 CLI 用例验证网络获取目录，不声称对客户端进行文件访问沙箱隔离。

## Docker 复现

从仓库根目录运行：

```sh
docker compose config --quiet
docker compose build python
docker compose run --rm -T --entrypoint python python -B -W always::ResourceWarning -m unittest discover -s tests -p 'test_*.py' -v
```

只运行 M5：

```sh
docker compose run --rm -T --entrypoint python python -B -m unittest tests.unit.test_question_bank tests.integration.test_member5 -v
```

使用 `--entrypoint python` 覆盖 Compose 的常驻 `sleep infinity`。测试通过 `sys.executable` 启动实际 server.py/client.py，全部进程处于同一 Python 3.12 容器，不安装第三方包。

2026-12-01 的环境为 Python 3.12.16、Linux aarch64，镜像标识见 `01_image.txt`。仓库 Dockerfile 与本项目提供的环境 Dockerfile 逐字节相同，见 `05_dockerfile_comparison.txt`。这不等同于已确认 Learning Mall 后续是否公布了新镜像或标签；最终提交前仍应比对公告。成员历史日志来自各自执行环境，不将历史耗时或镜像 ID 当作本轮实测。

## 执行记录与缺陷

- `03_regression.txt`：初版新增 8 项后共 106 项通过。
- `04_final_regression.txt`：扩展至 108 项的中间运行出现 5 个 subTest 失败；该文件保留原始名称和失败输出，不是最终通过记录。
- 原因是新增测试将合法字符串 `wrong` 误用于字符串字段的“错误类型”断言。修正测试数据分类，没有放宽生产校验。
- `06_final_regression.txt`：最终 **108 项全部通过，22.876 秒**，无跳过用例；包含原 98 项和新增 10 项。subTest 组合不单独算作 unittest 方法数。
- `source_sha256.json` 标识最终被测 Python、JSON 和 Docker 配置内容；文档编辑不影响这些被测文件。

## 总体验收与责任边界

全量回归还执行 M1 协议/客户端、M2 身份/网络、M3 房间/计分/配对 CLI、M4 并发/超时/故障/停服测试，覆盖至少 10 连接、两个同时比赛的房间、真实 5 秒时限和真实 SIGINT。各模块用例仍归原成员维护；M5 负责将集成失败定位到对应模块并组织复验。

最终团队交付仍需完整 `Development_Documentation.pdf`、成员贡献声明和全员参与的视频。这些不能由测试日志替代。未完成的整组交付物不标记为已验收，不制造 PDF 或视频占位成果。提交 ZIP 只包含规定的 Codes 和 Documentation 文件，不包含 Dockerfile、镜像、虚拟环境、缓存、IDE 文件或本地配置。

## 报告与演示准备

报告可说明校验发生在网络服务启动前、为何 bool 不能当整数、为何题号跨 quiz 唯一、额外字段与 options 键集的不同兼容策略，以及字节限制不同于字符长度。演示先使用合法题库启动，再将最后一题 points 改为 bool，展示清晰失败及无 READY，最后恢复文件并用实际客户端取得替换题库目录。

应能解释测试为何区分单元、真实 TCP、真实 CLI 和故障注入；为什么保留失败记录；为什么 108 个方法不等于覆盖所有输入；以及为什么当前环境复现不能取代最终官方环境身份核对。
