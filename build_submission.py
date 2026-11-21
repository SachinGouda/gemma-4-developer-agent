"""Validate and package the Kaggle Gemma 4 Developer Agent submission.zip."""

from __future__ import annotations

import re
import zipfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent

ALLOWED_MODEL = "gemma-4-31b-it-qat-w4a16-ct"
ALLOWED_SUFFIXES = {".yaml", ".yml", ".md", ".txt", ".py", ".json", ".safetensors"}
ALLOWED_STATE_VARS = {"problem_description", "hints"}
ROOT_CONFIGS = {"agent.yaml", "agent.yml", "root_agent.yaml", "root_agent.yml"}
MAX_UNPACKED_BYTES = 3 * 2**30  # 3 GiB

SUBMISSION_FILES = [
    "agent.yaml",
    "eval_config.yaml",
    "configs/sampling_coder.yaml",
    "configs/sampling_analyzer.yaml",
    "prompts/system.md",
    "prompts/analyzer.md",
    "prompts/reviewer.md",
    "sub_agents/code_analyzer.yaml",
    "sub_agents/patch_reviewer.yaml",
]

OUTPUT_ZIPS = [
    ROOT / "submission.zip",
    ROOT / "submission_v7.zip",
]


def _make_loader():
    class IncludeLoader(yaml.SafeLoader):
        pass

    IncludeLoader.add_constructor(
        "!include", lambda loader, node: f"__INCLUDE__:{loader.construct_scalar(node)}"
    )
    return IncludeLoader


def validate_submission(files: list[str]) -> None:
    paths = [ROOT / rel for rel in files]
    missing = [rel for rel, p in zip(files, paths) if not p.is_file()]
    assert not missing, f"Missing required files: {missing}"

    root_cfgs = [rel for rel in files if "/" not in rel and rel in ROOT_CONFIGS]
    assert len(root_cfgs) == 1, f"Expected exactly 1 root config, found {root_cfgs}"

    total_bytes = 0
    declared_models: set[str] = set()
    loader = _make_loader()

    for rel, path in zip(files, paths):
        assert not path.is_symlink(), f"Symlinks are forbidden: {rel}"
        assert path.suffix in ALLOWED_SUFFIXES, f"Forbidden suffix for {rel}: {path.suffix}"
        size = path.stat().st_size
        total_bytes += size
        text = path.read_text(encoding="utf-8")

        if path.suffix in {".yaml", ".yml"}:
            data = yaml.load(text, Loader=loader) or {}
            assert isinstance(data, dict), f"YAML root must be a mapping: {rel}"

            # Verify every !include target exists inside submission root and is packaged
            for target in re.findall(r"!include\s+(\S+)", text):
                resolved = (path.parent / target).resolve()
                assert resolved.is_relative_to(ROOT), f"Include escapes root in {rel}: {target}"
                assert resolved.is_file(), f"Missing !include target in {rel}: {target}"
                target_rel = resolved.relative_to(ROOT).as_posix()
                assert target_rel in files, f"!include target not in SUBMISSION_FILES: {target_rel}"

            # Verify sub-agent / agent_tool config_path references
            for tool in data.get("tools", []) or []:
                if isinstance(tool, dict) and "agent_tool" in tool:
                    cfg = tool["agent_tool"]["config_path"]
                    assert cfg in files, f"Referenced agent_tool config_path not packaged: {cfg}"

            for sub in data.get("sub_agents", []) or []:
                if isinstance(sub, dict) and "config_path" in sub:
                    cfg = sub["config_path"]
                    assert cfg in files, f"Referenced sub_agent config_path not packaged: {cfg}"

            assert "adapter" not in data, f"Adapter unexpectedly configured in {rel}"

            if "model" in data:
                declared_models.add(data["model"])

        if path.suffix == ".md":
            # Ensure ADK state interpolation {var} only references valid session.state keys
            found_vars = set(re.findall(r"\{([A-Za-z_][A-Za-z0-9_]*)\??\}", text))
            unexpected = found_vars - ALLOWED_STATE_VARS
            assert not unexpected, f"Unexpected ADK template variable(s) in {rel}: {unexpected}"

    assert total_bytes < MAX_UNPACKED_BYTES, f"Unpacked size {total_bytes} exceeds 3 GiB"
    assert declared_models == {ALLOWED_MODEL}, (
        f"Expected single allowed model {{{ALLOWED_MODEL}}}, found {declared_models}"
    )

    print(
        f"Validation PASSED: {len(files)} files, {total_bytes:,} bytes unpacked, "
        f"model={ALLOWED_MODEL}, adapters=none"
    )


def build_zips(files: list[str]) -> None:
    for zip_path in OUTPUT_ZIPS:
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for rel in sorted(files):
                data = (ROOT / rel).read_bytes().replace(b"\r\n", b"\n")
                zf.writestr(rel, data)

        with zipfile.ZipFile(zip_path, "r") as zf:
            names = zf.namelist()
            assert "agent.yaml" in names, f"agent.yaml missing at root of {zip_path.name}"
            assert not any(n.endswith("/") for n in names), f"Directory entry found in {zip_path.name}"
            assert not any("\\" in n for n in names), f"Backslash path found in {zip_path.name}"
            assert not any(b"\r\n" in zf.read(n) for n in names), f"CRLF found in {zip_path.name}"

        print(f"Built {zip_path.name} ({zip_path.stat().st_size:,} bytes) with {len(names)} LF-clean files:")
        for n in names:
            print(f"  - {n}")


if __name__ == "__main__":
    validate_submission(SUBMISSION_FILES)
    build_zips(SUBMISSION_FILES)
