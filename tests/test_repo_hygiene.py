"""依赖零的仓库卫生冒烟测试（由 scripts/ci_hardening.py 生成，可直接改）。

存在理由：本仓的 CI 曾被改成 `compileall || true` + `if command -v pytest ... else echo "no pytest"`，
于是「测试没装/没收集/语法坏」三种情况都是绿的。这个文件给出至少一条不依赖第三方包、
不依赖网络、跑得起来的断言，让 CI 绿有最低限度含义。

判据（都是可复算的）：
  * 所有 .json 文件能被 json 解析（数据集/产物损坏会在这里暴露）
  * 所有 .toml 文件能被 tomllib 解析（py>=3.11）
  * README 存在且非空
  * 扫描到的文件数 > 0（防止工作目录写错导致「什么都没检查也是绿」）
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build",
        ".mypy_cache", ".pytest_cache", ".ruff_cache", "site-packages", ".tox"}
MAX_FILES = 3000


def _walk(suffixes):
    n = 0
    for p in ROOT.rglob("*"):
        if n >= MAX_FILES:
            return
        if any(part in SKIP for part in p.relative_to(ROOT).parts):
            continue
        if p.is_file() and p.suffix.lower() in suffixes and p.stat().st_size < 5_000_000:
            n += 1
            yield p


def test_something_was_scanned():
    scanned = list(_walk({".py"}))
    assert scanned, f"没有在 {ROOT} 下扫到任何 .py —— 工作目录或 CHECKOUT 配置有问题"


def test_json_parses():
    bad, n = [], 0
    for p in _walk({".json"}):
        n += 1
        try:
            json.loads(p.read_text(encoding="utf-8-sig"))
        except Exception as exc:  # noqa: BLE001
            bad.append(f"{p.relative_to(ROOT)}: {exc}")
    assert not bad, f"{len(bad)} 个 JSON 解析失败（共 {n} 个）:\n" + "\n".join(bad[:5])


def test_toml_parses():
    if sys.version_info < (3, 11):
        return
    import tomllib

    bad, n = [], 0
    for p in _walk({".toml"}):
        n += 1
        try:
            tomllib.loads(p.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            bad.append(f"{p.relative_to(ROOT)}: {exc}")
    assert not bad, f"{len(bad)} 个 TOML 解析失败（共 {n} 个）:\n" + "\n".join(bad[:5])


def test_readme_nonempty():
    readme = next((p for p in ROOT.iterdir() if p.name.lower().startswith("readme")), None)
    assert readme is not None, "仓库根没有 README"
    assert readme.stat().st_size > 0, f"{readme.name} 是空文件"
