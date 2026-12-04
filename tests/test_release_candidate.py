"""Offline rejection tests for security-sensitive release admission."""

import importlib.util
import io
import json
import tarfile
import zipfile
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import pytest

SPEC = importlib.util.spec_from_file_location(
    "check_release_candidate", Path(__file__).resolve().parents[1] / "scripts/check_release_candidate.py"
)
release = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(release)
COMMIT = "a" * 40


def valid_ci():
    run = {
        "repository": {"full_name": release.REPOSITORY},
        "path": ".github/workflows/ci.yml",
        "event": "push",
        "head_branch": "main",
        "head_sha": COMMIT,
        "status": "completed",
        "conclusion": "success",
    }
    jobs = {
        "total_count": 8,
        "jobs": [{"name": name, "status": "completed", "conclusion": "success"} for name in release.EXPECTED_JOBS],
    }
    return run, jobs


def test_current_reviewed_ci_matrix_is_admitted():
    release.validate_ci(*valid_ci(), COMMIT)


@pytest.mark.parametrize(
    "field,value",
    [
        ("event", "pull_request"),
        ("head_branch", "other"),
        ("head_sha", "b" * 40),
        ("path", ".github/workflows/unrelated.yml"),
        ("conclusion", "failure"),
        ("status", "in_progress"),
    ],
)
def test_unreviewed_or_incomplete_ci_is_rejected(field, value):
    run, jobs = valid_ci()
    run[field] = value
    with pytest.raises(ValueError):
        release.validate_ci(run, jobs, COMMIT)


@pytest.mark.parametrize("mutation", ["missing", "skipped", "duplicate", "truncated", "empty"])
def test_partial_success_cannot_replace_the_complete_matrix(mutation):
    run, jobs = valid_ci()
    if mutation == "missing":
        jobs["jobs"].pop()
        jobs["total_count"] -= 1
    elif mutation == "skipped":
        jobs["jobs"][0]["conclusion"] = "skipped"
    elif mutation == "duplicate":
        jobs["jobs"][0] = deepcopy(jobs["jobs"][1])
    elif mutation == "truncated":
        jobs["total_count"] += 1
    else:
        jobs = {"total_count": 0, "jobs": []}
    with pytest.raises(ValueError):
        release.validate_ci(run, jobs, COMMIT)


@pytest.mark.parametrize(
    "environment",
    [
        {},
        {"name": "pypi", "protection_rules": []},
        {"name": "pypi", "protection_rules": [{"type": "required_reviewers", "reviewers": []}]},
        {"name": "other", "protection_rules": [{"type": "required_reviewers", "reviewers": [1]}]},
    ],
)
def test_absent_or_unprotected_environment_is_rejected(environment):
    with pytest.raises(ValueError):
        release.validate_environment(environment)


def test_existing_required_reviewer_gate_is_admitted():
    release.validate_environment(
        {"name": "pypi", "protection_rules": [{"type": "required_reviewers", "reviewers": [{"type": "Team"}]}]}
    )


@pytest.mark.parametrize(
    "tag,commit,run",
    [
        ("v1.2.3; command", COMMIT, "1"),
        ("v1.2.3rc1", COMMIT, "1"),
        ("v1.2.3", "short", "1"),
        ("v1.2.3", COMMIT, "1/../../other"),
    ],
)
def test_inputs_cannot_change_ref_or_api_scope(tag, commit, run):
    with pytest.raises(ValueError):
        release.identifiers(tag, commit, run)


@pytest.mark.parametrize(
    "name",
    [
        "../secret",
        "/absolute",
        "package/.venv-package/pip.py",
        "package/evidence/token.json",
        "package/vendor/tool.exe",
        "package/runtime/host",
        "package/.git/config",
        "C:/absolute",
        "package/file:stream",
        "package/native.pyd",
    ],
)
def test_local_or_host_payloads_are_rejected(name):
    with pytest.raises(ValueError):
        release.safe_member(name)


def preflight_fixture(monkeypatch, tmp_path, *, publish=True, version="1.2.3", tag_commit=COMMIT):
    monkeypatch.setenv("GITHUB_REPOSITORY", release.REPOSITORY)
    monkeypatch.setenv("GITHUB_REF", "refs/heads/main")
    monkeypatch.setenv("GITHUB_EVENT_NAME", "workflow_dispatch")
    output = tmp_path / "outputs"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    calls = []
    run, jobs = valid_ci()
    run["run_attempt"] = 3

    def check_output(arguments, **kwargs):
        calls.append(arguments)
        if arguments[1] == "rev-parse":
            return tag_commit + "\n"
        assert arguments == ["git", "show", COMMIT + ":pyproject.toml"]
        return f'[project]\nname="{release.PROJECT}"\nversion="{version}"\n'

    def gh(path):
        calls.append(path)
        if path.endswith("/actions/runs/17"):
            return run
        if "/attempts/" in path:
            assert path.endswith("/attempts/3/jobs?per_page=100")
            return jobs
        assert path.endswith("/environments/pypi")
        return {"name": "pypi", "protection_rules": [{"type": "required_reviewers", "reviewers": [1]}]}

    monkeypatch.setattr(release.subprocess, "check_output", check_output)
    monkeypatch.setattr(release.subprocess, "run", lambda arguments, **kwargs: calls.append(arguments))
    monkeypatch.setattr(release, "gh_json", gh)
    return SimpleNamespace(tag="v1.2.3", commit=COMMIT, ci_run_id="17", publish=publish), calls, output


def test_preflight_binds_tag_main_ancestry_exact_ci_attempt_and_existing_reviewer(monkeypatch, tmp_path):
    args, calls, output = preflight_fixture(monkeypatch, tmp_path)
    result = release.preflight(args)
    assert result == {"commit": COMMIT, "tag": "v1.2.3", "version": "1.2.3", "publish": True}
    assert ["git", "merge-base", "--is-ancestor", COMMIT, "refs/remotes/origin/main"] in calls
    assert f"repos/{release.REPOSITORY}/environments/pypi" in calls
    assert f"repos/{release.REPOSITORY}/actions/runs/17/attempts/3/jobs?per_page=100" in calls
    assert output.read_text().splitlines() == [f"commit={COMMIT}", "tag=v1.2.3", "version=1.2.3", "publish=true"]


@pytest.mark.parametrize(
    "kind", ["repository", "ref", "event", "tag", "version", "dev-version", "ancestor", "environment"]
)
def test_preflight_stops_before_outputs_when_source_or_publication_admission_fails(monkeypatch, tmp_path, kind):
    args, calls, output = preflight_fixture(
        monkeypatch,
        tmp_path,
        version="0.1.0.dev0" if kind == "dev-version" else "2.0.0" if kind == "version" else "1.2.3",
        tag_commit="b" * 40 if kind == "tag" else COMMIT,
    )
    if kind in {"repository", "ref", "event"}:
        monkeypatch.setenv(
            {"repository": "GITHUB_REPOSITORY", "ref": "GITHUB_REF", "event": "GITHUB_EVENT_NAME"}[kind], "other"
        )
    if kind == "ancestor":

        def not_ancestor(*args, **kwargs):
            raise release.subprocess.CalledProcessError(1, "git merge-base")

        monkeypatch.setattr(release.subprocess, "run", not_ancestor)
    if kind == "environment":
        original = release.gh_json
        monkeypatch.setattr(
            release, "gh_json", lambda path: {} if path.endswith("/environments/pypi") else original(path)
        )
    with pytest.raises((ValueError, release.subprocess.CalledProcessError)):
        release.preflight(args)
    assert not output.exists()


def test_build_only_preflight_does_not_request_publisher_environment(monkeypatch, tmp_path):
    args, calls, output = preflight_fixture(monkeypatch, tmp_path, publish=False)
    assert release.preflight(args)["publish"] is False
    assert not any(isinstance(call, str) and "/environments/" in call for call in calls)
    assert output.read_text().endswith("publish=false\n")


def make_distributions(directory, *, mutation=None):
    directory.mkdir(parents=True)
    version, prefix = "1.2.3", "dcc_mcp_craft-1.2.3"
    metadata = (
        f"Metadata-Version: 2.4\nName: {release.PROJECT}\nVersion: {version}\n"
        "License-Expression: MIT\nRequires-Python: >=3.10\n"
    )
    points = (
        "[dcc_mcp.adapters]\ndeckcraft = dcc_mcp_craft.deckcraft.server:DeckCraftMcpServer\n"
        "effectcraft = dcc_mcp_craft.effectcraft.server:EffectCraftMcpServer\n"
        "[console_scripts]\ndcc-mcp-craft = dcc_mcp_craft.cli:main\n"
    )
    if mutation == "entrypoint":
        points = points.replace("EffectCraftMcpServer", "WrongServer")
    if mutation == "license":
        metadata = metadata.replace("MIT", "unknown")
    if mutation == "version":
        metadata = metadata.replace("Version: 1.2.3", "Version: 2.0.0")
    members = {
        prefix + ".dist-info/METADATA": metadata,
        prefix + ".dist-info/entry_points.txt": points,
        prefix + ".dist-info/licenses/LICENSE": "MIT License\n",
    }
    for product in ("deckcraft", "effectcraft"):
        for asset in ("SKILL.md", "tools.yaml"):
            members[f"dcc_mcp_craft/{product}/skills/{product}-core/{asset}"] = "present"
    if mutation == "skill":
        members.pop("dcc_mcp_craft/effectcraft/skills/effectcraft-core/tools.yaml")
    if mutation == "vendor":
        members["vendor/host.exe"] = "not executable"
    with zipfile.ZipFile(directory / (prefix + "-py3-none-any.whl"), "w") as wheel:
        for name, value in members.items():
            wheel.writestr(name, value)
    with tarfile.open(directory / (prefix + ".tar.gz"), "w:gz") as source:
        source_members = {prefix + "/PKG-INFO": metadata, prefix + "/LICENSE": "MIT License\n"}
        for product in ("deckcraft", "effectcraft"):
            for asset in ("SKILL.md", "tools.yaml"):
                source_members[f"{prefix}/src/dcc_mcp_craft/{product}/skills/{product}-core/{asset}"] = "present"
        if mutation == "sdist-skill":
            source_members.pop(prefix + "/src/dcc_mcp_craft/deckcraft/skills/deckcraft-core/tools.yaml")
        for name, value in source_members.items():
            payload = value.encode()
            entry = tarfile.TarInfo(name)
            entry.size = len(payload)
            source.addfile(entry, io.BytesIO(payload))
        if mutation == "sdist-link":
            entry = tarfile.TarInfo(prefix + "/link")
            entry.type, entry.linkname = tarfile.SYMTYPE, "../../outside"
            source.addfile(entry)
    if mutation == "extra":
        (directory / "unexpected.txt").write_text("not a distribution")


def test_real_archive_inspection_records_exact_two_format_hashes(tmp_path):
    directory = tmp_path / "dist"
    make_distributions(directory)
    manifest = release.inspect_dist(directory, "v1.2.3", COMMIT)
    assert manifest["project"] == release.PROJECT and manifest["commit"] == COMMIT
    assert len(manifest["artifacts"]) == 2
    assert all(len(item["sha256"]) == 64 and item["size"] > 0 for item in manifest["artifacts"])


@pytest.mark.parametrize(
    "mutation", ["entrypoint", "license", "version", "skill", "sdist-skill", "vendor", "sdist-link", "extra"]
)
def test_archive_inspection_rejects_wrong_package_or_omitted_product_payload(tmp_path, mutation):
    directory = tmp_path / "dist"
    make_distributions(directory, mutation=mutation)
    with pytest.raises((ValueError, KeyError)):
        release.inspect_dist(directory, "v1.2.3", COMMIT)


def test_workflow_authority_and_same_run_manifest_are_enforced(tmp_path, monkeypatch):
    from dcc_mcp_core import yaml_loads

    workflow = yaml_loads((Path(__file__).resolve().parents[1] / ".github/workflows/release.yml").read_text())
    assert set(workflow["on"]) == {"workflow_dispatch"}
    assert workflow["on"]["workflow_dispatch"]["inputs"]["publish"]["default"] is False
    build, publish = workflow["jobs"]["build"], workflow["jobs"]["publish"]
    assert "id-token" not in build["permissions"] and publish["permissions"]["id-token"] == "write"
    assert [step["id"] for step in build["steps"] if "GH_TOKEN" in step.get("env", {})] == ["admission"]
    assert not any("checkout@" in step.get("uses", "") for step in publish["steps"])
    (download,) = [step for step in publish["steps"] if "download-artifact@" in step.get("uses", "")]
    assert not {"run-id", "github-token", "repository"}.intersection(download["with"])
    assert publish["environment"]["name"] == "pypi"
    assert "refs/heads/main" in publish["if"] and "inputs.publish" in publish["if"]
    upload = publish["steps"][-1]
    assert upload["uses"] == "pypa/gh-action-pypi-publish@dc37677b2e1c63e2034f94d8a5b11f265b73ba33"
    assert upload["with"]["skip-existing"] is False
    (verification,) = [step["run"] for step in publish["steps"] if "manifest" in step.get("run", "")]
    python = verification.split("python - <<'PY'\n", 1)[1].rsplit("\nPY", 1)[0]
    root = tmp_path / "release-bundle"
    make_distributions(root / "dist")
    manifest = release.inspect_dist(root / "dist", "v1.2.3", COMMIT)
    (root / "release-manifest.json").write_text(json.dumps(manifest))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("RELEASE_COMMIT", COMMIT)
    monkeypatch.setenv("RELEASE_TAG", "v1.2.3")
    monkeypatch.setenv("RELEASE_VERSION", "1.2.3")
    exec(compile(python, "publish-artifact-gate", "exec"), {})
    wheel = next((root / "dist").glob("*.whl"))
    wheel.write_bytes(wheel.read_bytes() + b"tampered")
    with pytest.raises(AssertionError):
        exec(compile(python, "publish-artifact-gate", "exec"), {})
