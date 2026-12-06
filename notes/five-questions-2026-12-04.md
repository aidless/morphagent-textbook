# 五问：morphagent-textbook（2026-12-04） <!-- 来源: 用户任务；题面 `.agent-memory/prompts/five-questions.md` -->

**只审不改**：未改源码/数据/配置，未 commit、未 push（来源：`cd morphagent-textbook && git status --porcelain` 无输出；AGENTS.md 第 3 条）。本轮从机器层 auto 基线 `.agent-memory/five-questions/morphagent-textbook.md` 升级为 full。

底物实测：这是一本教科书 + 教学实验库，不是服务：`find . -path ./.git -prune -o -name '*.py' -print | wc -l` → `68` 个 Python 文件，`find . -path ./.git -prune -o -name '*.py' -print0 | xargs -0 wc -l | tail -1` → `9042 total`（命令输出）；`find chapters -name '*.md' | wc -l` → `31` 章；`find experiments -maxdepth 1 -type d -name 'exp-*' | wc -l` → `31` 个实验（命令输出）。`git rev-parse HEAD` → `471bd13796b8aa3d33d6801fc5f916669eb20c94`（命令输出）。

## verifier（本轮实跑；数字行均带命令原文或路径来源）

- `python3 scripts/resource-guard.py --check` → `EXIT=1`（本轮命令输出；按任务要求仅记录，重活一律 `nice -n 10`、单命令 `timeout` ≤ `120s`）。
- `cd morphagent-textbook && nice -n 10 timeout 120 python3 scripts/validate_chapters.py` → `VALIDATE_EXIT=0`、`All chapters passed validation.`；`WALL=0.13 USER=0.10 SYS=0.02 RSS=13852KB`（`/usr/bin/time` 输出）；`WARNINGS (1 files): [WARN] 04-prompt-engineering.md Line 274: 'hack'`（命令输出）。
- `cd morphagent-textbook && nice -n 10 timeout 120 python3 scripts/word_count.py --json` → `WC_EXIT=0`，`WALL=0.08 USER=0.06 SYS=0.01 RSS=13384KB`（`/usr/bin/time` 输出）；`total_cjk_chars=80787`、`total_en_words=18494`、`total_word_equivalent=99281`、`total_lines=7744`、`estimated_pages=182.7`、`chapters=31`（`/tmp/fq-wordcount.json` 实跑输出）。
- 内存语法编译：`compile(Path(f).read_text(), str(f), 'exec')` 遍历 `Path('.').rglob('*.py')` → `compiled 68 bad 0`（本轮命令输出；未生成 `__pycache__`）。
- AST 死定义扫描（本轮临时脚本，非项目文件）：`FILES 68 DEFS 296 DEAD 4`（命令输出，逐项见第 2 节）。
- 规模计数：`find experiments -name main.py | wc -l` → `31`；`find experiments -name run.py | wc -l` → `31`；`grep -l 'open("results.json", "w"' experiments/*/main.py | wc -l` → `30`（命令输出）；`grep -c '^@' references.bib` → `143`；`find assets/figures -name '*.svg' | wc -l` → `10`；`find research -type f -name 'r-note-*' | wc -l` → `14`；`find research -type f -name 'r-paper-*' | wc -l` → `35`（命令输出）。
- 运行时与依赖：`python3 -V` → `Python 3.12.3`；`python3 -c 'import yaml,markdown; print(...)'` → `pyyaml 6.0.3 markdown 3.11`（命令输出）。

---

## 1. 把这段代码的性能提升 100 倍 <!-- 来源: 题面 `.agent-memory/prompts/five-questions.md:29` -->

**裁决：不采纳（本轮只审不改；实测提升 `0` 倍，且目标量纲不匹配）。** 证据：`git status --porcelain` 无输出（命令），未做任何优化。

- 快路径基线：`/usr/bin/time -f 'wc=%e' nice -n 10 python3 scripts/word_count.py --json >/dev/null` 三次 → `wc=0.09`、`wc=0.08`、`wc=0.07`（命令输出）；`/usr/bin/time -f 'WALL=%e' nice -n 10 timeout 120 python3 scripts/validate_chapters.py` → `WALL=0.13`（命令输出）。
- 目标不可达依据：`/usr/bin/time -f 'empty=%e' nice -n 10 python3 -c pass` 三次 → `empty=0.04`、`empty=0.04`、`empty=0.04`（命令输出）。`100` 倍目标（题面 `.agent-memory/prompts/five-questions.md:29`）对应约 `0.0007–0.0013 s`（由 `wc=0.09/0.08/0.07 s` 与 `WALL=0.13 s` 除以 `100` 得出，来源：上述命令输出），低于 `0.04 s` 的 CPython 冷启动下限（命令输出）。
- profile 瓶颈（非猜测）：`nice -n 10 timeout 60 python3 -m cProfile -s cumulative scripts/word_count.py --json` → 总计 `0.067 s`，`word_count.py:52(count_text)` 调用 `31` 次累计 `0.018 s`，`{method 'findall' of 're.Pattern' objects}` 调用 `62` 次累计 `0.014 s`（命令输出）。热点是 `scripts/word_count.py:22-30,52-60` 的正则扫描与 `scripts/word_count.py:84-89` 的逐章读盘；这是离线出书工具，不为不可达的 `100` 倍重写。
- 真实可达收益：未实施，记为 `0` 倍（来源：`git status --porcelain` 无输出）；任何预计倍数均**未测量**，不写成收益。

## 2. 删掉一半代码，同时保留所有功能 <!-- 来源: 题面 `.agent-memory/prompts/five-questions.md:33-36` -->

**裁决：不采纳（可证安全删除量为 `0` 行）。** 证据：规模 `9042 total` 行 / `68` 文件（第 1 节 verifier 命令输出）；`git status --porcelain` 无输出（命令），未删任何代码。

- 功能保全判据：`.github/workflows/build.yml:24-31` 调用 `validate_chapters.py` / `build_book.py` / `word_count.py`；`.github/workflows/build.yml:54-63` 逐个运行全部 `31` 个 `exp-*/main.py`（`find experiments -name main.py | wc -l` → `31`，命令输出）。删任一脚本或实验都直接减少 CI 功能面。
- 证据不是冗余：`grep -l 'open("results.json", "w"' experiments/*/main.py | wc -l` → `30` 个实验把结果写进 `results.json`（命令输出）；本轮未跑这些 `main.py`，以免改写项目内证据（来源：`git status --porcelain` 无输出）。
- 死符号扫描：`FILES 68 DEFS 296 DEAD 4`（命令输出），四处为 `experiments/_shared/metrics.py:57 tool_call_accuracy`、`experiments/_shared/metrics.py:69 first_success_step`、`experiments/_shared/metrics.py:77 prompt_drift_score`、`experiments/_shared/agent_loop.py:159 format_react_prompt`。`experiments/_shared/metrics.py:1-6` 明示这些指标是供实验共用的公开 API；`first_success_step` 还是第 3 节漏洞的相关入口，保守可证安全删除量为 `0` 行（来源：扫描输出 + 上述路径）。
- 未删测试、未放宽断言、未缩功能（题面 `.agent-memory/prompts/five-questions.md:33-36`；`git status --porcelain` 无输出）。

## 3. 找出所有潜在的边界条件和逻辑漏洞 <!-- 来源: 题面 `.agent-memory/prompts/five-questions.md:37-41` -->

**裁决：采纳（六类枚举，发现 `4` 条可复现真漏洞；本轮只审不改，列待办）。** 「所有」不可证，故只报可复现项与已查判据。

### 3.1 eval 沙箱可绕过且可被 DoS（输入域 / 资源上限）— 真漏洞 <!-- 来源: 命令输出 E1 与 60s timeout；`experiments/exp-01-baseline/main.py:30` -->

- `eval(expression, {"__builtins__": {}}, {})` 出现在 `experiments/exp-01-baseline/main.py:30`、`experiments/exp-03-tool-description/main.py:54`、`experiments/exp-09-extended-mind/main.py:35`、`experiments/exp-14-tool-creation/main.py:16`（`grep -rn -E '\b(eval|exec)\(' --include='*.py' .` 输出）。复现：`eval("(1).__class__.__mro__[1].__subclasses__()[0].__name__", {"__builtins__": {}}, {})` → `type`（本轮命令输出 E1），证明空 builtins 不等于沙箱；`eval('9**9**9', {"__builtins__": {}}, {})` 在 `timeout 60` 下 `EXIT=124`（本轮命令输出），证明无代价上限。修法：`ast.parse` + 只允许四则运算节点；本轮不修。

### 3.2 finish 动作缺参/错型导致误成功或崩溃（输入域 / 失败注入）— 真漏洞 <!-- 来源: 本轮命令输出 E3/E4；`experiments/_shared/agent_loop.py:77-84` -->

- 复现：`react_loop('x', lambda p: 'Action: {"name":"finish"}', {}, max_steps=1)` → `{'success': True, 'answer': ''}`（命令输出 E3），即模型未给答案也记成功；`arguments: null` → `AttributeError: 'NoneType' object has no attribute 'get'`，`arguments: "oops"` → `AttributeError: 'str' object has no attribute 'get'`（命令输出 E3/E4），崩溃点在 `experiments/_shared/agent_loop.py:80`。修法：要求 `arguments` 为 dict 且 `answer` 非空字符串，否则记 `success=False` 并写轨迹错误。

### 3.3 指标函数对文档声明的输入形态抛异常（输入域 / 失败注入）— 真漏洞 <!-- 来源: 本轮命令输出 P4/M1；`experiments/_shared/metrics.py:45-54,69-74` -->

- 复现：`first_success_step([{'step': 0, 'action': None}])` → `AttributeError: 'NoneType' object has no attribute 'get'`（命令输出 P4，崩溃点 `experiments/_shared/metrics.py:72`）；`action_consistency([{'action': {'name': 'a'}}], ['a'])` → `AttributeError: 'str' object has no attribute 'get'`（命令输出 M1，崩溃点 `experiments/_shared/metrics.py:51`），而函数签名声明 `trajectories: List[Dict]`（`experiments/_shared/metrics.py:45`），`react_loop` 产出的 `trajectory` 正是 `list`（命令输出 N1）。修法：对 `action` 做 `isinstance(dict)` 归一，并明确 `trajectory` 的嵌套层级。

### 3.4 校验器把结果累加到模块级全局（并发 / 时序）— 真漏洞 <!-- 来源: 本轮命令输出 G1；`scripts/validate_chapters.py:46-48,202-210` -->

- `passed` / `failed` / `warnings` 是模块级可变列表（`scripts/validate_chapters.py:46-48`），`_report` 只追加不清空（`scripts/validate_chapters.py:202-210`）。复现：同一进程内 `vc.validate_chapter(f)` 连调两次，清空后 `len(vc.passed)` 从 `1` 变 `2`（命令输出 G1）；库化/并发调用会把上一次结果算进下一次，CLI 单次运行不受影响，故严重度低。修法：把三个列表改为局部变量返回。

**已查无命中 / 未复现的类（给判据，不写「无需修改」）：**

- 并发：`grep -rn '^global\|^[A-Z_]* = ' --include='*.py' experiments/_shared scripts` 输出均为常量与路径（`scripts/word_count.py:18-34`、`scripts/build_book.py:17-59`），无跨请求共享可变状态；唯一例外是 3.4 的校验器列表（命令输出 G1）。
- 资源上限：`react_loop` 的 `max_steps` 有上限参数（`experiments/_shared/agent_loop.py:20,48`），但 `max_steps=-1` 会得到 `steps=-1`（命令输出 G2）；真正的资源风险是 3.1 的 eval 无代价上限（命令输出 `EXIT=124`）。本机重活已按 `python3 scripts/resource-guard.py --check` → `EXIT=1` 全部 `nice -n 10`（命令输出）。
- 时序 / 工作目录：`30` 个 `main.py` 用相对路径写 `results.json`（`grep -l ... | wc -l` → `30`，命令输出），从仓库根运行会把证据写到根；本轮为遵守只审不改未实际运行验证落点，记为待做而非已复现漏洞。
- 权限：`grep -rn -E '/home/|/Users/|C:\\' --include='*.py' .` 无命中（命令输出）；`experiments/exp-25-sandbox-escape/main.py:107` 的 `/sandbox/agent_001/` 是 mock 策略字符串（同文件 `:1-9` 声明 Mock 模式），非真实系统路径依赖。
- 失败注入：`experiments/_shared/agent_loop.py:150-154` 的 `except json.JSONDecodeError: pass` 静默吞掉畸形动作，`parse_react_response('Action: ["finish"]')` → `('', None)`（命令输出 P1），随后 `:60-70` 强制 finish 但 `success=False`；这是可观测性缺口，不单独计为真漏洞（列 5.3）。

## 4. 假设你有无限时间，重新审视整个技术方案 <!-- 来源: 题面 `.agent-memory/prompts/five-questions.md:41-44` -->

**裁决：采纳 `1` 条真该改的方向（把共享 helper 包测试化 + eval 白名单化），不采纳整体重写。** 证据（来源：下列命令与路径）。

- 当前方案最贵的决定：教科书与 `31` 个可运行实验绑定为同一交付物，每个实验自带 `results.json` 证据与 `main.py` / `run.py` 双轨（`find experiments -name main.py | wc -l` → `31`、`find experiments -name run.py | wc -l` → `31`、`find experiments -name 'results*.json' | wc -l` → `32`，命令输出；`experiments/exp-01-baseline/main.py:1-9`、`experiments/exp-01-baseline/run.py:1-10`）。代价：`9042 total` 行 Python（第 1 节 `wc -l` 输出）与 `30` 个相对写盘点（`grep -l` 输出），一个共享 helper 的边界 bug 会同时打到多个实验（3.2 / 3.3 复现）。
- 如果今天重做：`experiments/_shared/agent_loop.py` 与 `experiments/_shared/metrics.py` 作为有单测的公共包先行，`31` 个 `main.py` 只留教学壳；`eval` 全部换 AST 白名单（对应 3.1 的四处 `path:line`）；`results.json` 路径用 `Path(__file__).resolve().parent`（`experiments/exp-01-baseline/run.py:32` 已有 BASE_DIR 范式）。
- 迁移成本与回滚点：影响面为 `31` 个 `main.py` + `31` 个 `run.py`（`find` 命令输出）与 `4` 处 eval（`grep` 命令输出）；工作树干净（`git status --porcelain` 无输出），回滚点 `git revert 471bd13796b8aa3d33d6801fc5f916669eb20c94`（`git rev-parse HEAD` 输出）。人力与墙钟**未测量**，不写估算数字。
- 真该改 vs 更优雅：真该改 = 3.1 / 3.2 / 3.3 与 5.2 的 CI 假绿；只更优雅 = 合并 `31` 个实验为单一 CLI，会破坏 `.github/workflows/build.yml:54-63` 的逐实验可复现性，不采纳。
- 交叉检查：方案层改动不改变第 1 条结论——`100` 倍仍受 `python3 -c pass` → `0.04 s` 的启动下限约束（命令输出）；第 2 条「删一半」仍不成立，因为 `.github/workflows/build.yml:54-63` 逐个执行实验、`:24-31` 执行三个脚本（文件路径来源）。

## 5. 以顶级工程师的标准，把这个项目重新打磨一遍 <!-- 来源: 题面 `.agent-memory/prompts/five-questions.md:45-48` -->

**裁决：采纳（只列 `5` 项有判据的差距；本轮只审不改，改动列待办）。**

| # | 现状证据（来源） | 差距 | 改法 | 验证方式 |
|---|---|---|---|---|
| 5.1 | `README.md:13` 写 `178 页 / 96,742 字`、`README.md:272` 写 `96,742 words`，而 `python3 scripts/word_count.py --json` 实跑 → `99281` / `182.7`（命令输出）；`README.md:31` 写 `143` 而 `README.md:74` 写 `144`，`grep -c '^@' references.bib` → `143`（命令输出）；`README.md:28` 写 `31` 而 `README.md:99` 写 `30`，`find experiments -maxdepth 1 -type d -name 'exp-*' | wc -l` → `31`（命令输出） | 同一事实多处口径漂移，读者按 README 复算对不上 | 数字只在统计表出现一次，其余引用该表；CI 增加 README 数字与 `word_count.py --json` 的对账 | `word_count.py --json` 输出与 README 表格逐项相等；对账断言注入错数必须 exit≠0 |
| 5.2 | `.github/workflows/pr-checks.yml:16` 为 `python -m compileall -q . \|\| true`、`:19` 为 `pip install ... \|\| true`（文件路径）；`.github/workflows/mutation-control.yml:12-16` 仍称 `build.yml` 用 `\|\| true`，但 `.github/workflows/build.yml:49-65` 已改为累计失败并 `exit "$rc"`（文件路径） | 门会吞语法/依赖错误；反向证明注释引用已过期的旧门 | 去掉 `pr-checks.yml` 的两处 `\|\| true`，同步更新 mutation-control 注释 | 注入一个语法错误的文件，`pr-checks` 必须 exit≠0；本轮只审不改，未注入 |
| 5.3 | `experiments/_shared/agent_loop.py:150-154` 对 `json.JSONDecodeError` 直接 `pass`；`parse_react_response('Action: ["finish"]')` → `('', None)`（命令输出 P1） | 畸形动作被静默转成 forced finish，轨迹里无错误计数 | 解析失败写 `trajectory[i]['error']` 并计数，`success=False` | 喂畸形 action 后轨迹含 error 字段；现有正常动作路径输出不变 |
| 5.4 | `grep -l 'open("results.json", "w"' experiments/*/main.py | wc -l` → `30`（命令输出）；`experiments/exp-01-baseline/run.py:32` 已有 `BASE_DIR` 范式 | 证据文件落点随 cwd 变化，从仓库根跑会污染根 | 30 处改写为 `Path(__file__).resolve().parent / "results.json"` | 在仓库根与实验目录各跑一次，`results.json` 都落在实验目录 |
| 5.5 | `nice -n 10 timeout 120 python3 scripts/validate_chapters.py` → `WARNINGS (1 files)`、`VALIDATE_EXIT=0`（命令输出）；`scripts/validate_chapters.py:257-267` 支持 `--strict` 把 warning 变失败，但 `.github/workflows/build.yml:24-25` 未带该参数（文件路径） | CI 对章节里的 `hack` 标记只警告不阻断，门有但没拧到严格档 | 清理 `chapters/04-prompt-engineering.md:274` 的标记，或 CI 改用 `python scripts/validate_chapters.py --strict` | 严格模式对当前提示必须 exit≠0（脚本 `:257-267` 判据），清理后恢复 exit=0 |

不属于本轮的差距：CI 工作流共 `6` 个（`find .github/workflows -maxdepth 1 -name '*.yml' | wc -l` → `6`，命令输出），本轮未验证远端实跑结果；本机 `Python 3.12.3` / `pyyaml 6.0.3` / `markdown 3.11`（命令输出）满足 `requirements.txt:1-3` 的下界，未发现版本冲突。

---

## 待办 / 未做 <!-- 来源: 题面 `.agent-memory/prompts/five-questions.md:23`、收尾要求 `:52-56` -->

- **未做（本轮只审不改）**：3.1 AST 白名单替换四处 eval；3.2 finish 参数校验；3.3 指标函数输入归一；3.4 校验器去全局；5.1–5.5 的文档/CI/相对路径/严格模式修补。建议顺序：先 3.2 / 3.3 的最小负例与修复，再 3.1，然后 5.5 / 5.2，最后 3.4 / 5.1 / 5.4（来源：第 3 节复现命令与第 5 节证据路径）。
- **做不到**：`100` 倍性能目标（`wc=0.07–0.09 s` / `empty=0.04 s`，均来自本轮 `/usr/bin/time` 输出；`git status --porcelain` 无输出说明优化未实施）；「找出所有边界」的穷尽性证明（六类已枚举，`4` 条可复现真漏洞见第 3 节）；从仓库根运行实验写 `results.json` 的实际落点复现（运行会改写项目内证据，违反只审不改；来源：`grep -l 'open("results.json", "w"' ... | wc -l` → `30`）；`31` 个 `main.py` 的完整本地回归（会写 `30` 个 `results.json`，改由 `.github/workflows/build.yml:54-63` 的 CI 覆盖）。
- **没做**：未改源码/数据/配置、未 commit、未 push（`git status --porcelain` 无输出；AGENTS.md 第 3 条）。
- **一句话总结**：先修 `experiments/_shared/agent_loop.py:77-84` 的 finish 无参误成功——`{'success': True, 'answer': ''}` 的复现输出（命令 E3）说明「模型没给答案」会被静默记成成功，这是教科书里最容易被读者复制的错误语义。

## 收尾裁决 <!-- 来源: 题面 `.agent-memory/prompts/five-questions.md:52-56` -->

- 第 1 条 性能 ×100：不采纳（`0` 倍实测提升；`empty=0.04 s` 下限；来源：第 1 节命令输出）。
- 第 2 条 删一半：不采纳（可证安全删除 `0` 行；`DEAD 4` 均为公开 API；来源：第 2 节扫描与 CI 路径）。
- 第 3 条 边界与漏洞：采纳（六类枚举，`4` 条可复现真漏洞，本轮不修；来源：第 3 节 `path:line` + 复现）。
- 第 4 条 方案重审：采纳 `1` 条真该改方向，不采纳整体重写（来源：第 4 节迁移成本与回滚点）。
- 第 5 条 顶级打磨：采纳（`5` 项有判据差距，本轮只列待办；来源：第 5 节表格逐项证据）。
