# `browser-selection-range-mutations-22794` (ClawHunt Order #22794 · Bid #99648)

**选题**：《文本范围方向及 anchor/focus，在文本节点分裂、插入、删除、合并时维持一致》（B6 Feature Implementation · 浏览器引擎 · 专家 · `#13781`）  
**运行环境**：Python 3.12 纯标准库离线 Harbor v1.0 工程（`network = false`），Linux & Docker 离线复验。

## 仓库结构
- `task.toml`, `instruction.md`, `task.md`: 完整任务规范（含码点偏移、边界亲和、先同步更新 `anchor`/`focus` 再投影有序范围、整棵子树删除按父节点原位置回落，以及原标经典用例 `"abcd"` 选区 `[1, 3)` 在偏移 `2` 分裂为 `"ab"`/`"cd"` → `(left, 1)` 到 `(right, 1)` 且逆向方向与 `"bc"` 一致）
- `environment/Dockerfile`, `ENVIRONMENT.md`: 离线 `python:3.12-slim` 容器
- `starter/`: 静态 DOM 与选区基线工程 `engine.py`、`sample.json`、`SEED.txt` 与 8 项基线测试 `test_base.py`
- `solution/`: 规范对齐参考解 `engine.py`、20 项自测 `test.py`、`answer.patch`、`solve.sh`、`notes.md`
- `tests/`: 独立**展平文本 + 实时哨兵标记** Oracle (`oracle.py`)、44 项隐藏评测场景 (`cases.py`: 20 `core` + 18 `edge` + 6 `legacy`)、10 项语义变异体 (`mutation.json`，含显式方向反转与端点丢失变异体)、六维 100 分可执行 Rubric (`40/20/15/15/5/5`) 与 9 项阻断评测器 (`runner.py`)、Harbor 入口 (`test.sh`)
- `RUBRIC.md`, `BLOCKING.md`, `SOURCES.md`, `verify.py`, `SHA256SUMS`
- `evidence/`: 宿主机 + 离线 Docker 容器双对照、每用例 diff / 首例失败输入原始输出及 10/10 变异测试实跑日志

## 一键复现命令
```bash
python3 verify.py --all --report-out evidence/report.json
bash tests/test.sh solution
sha256sum -c SHA256SUMS
```
