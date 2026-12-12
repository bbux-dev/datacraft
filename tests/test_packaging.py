"""Checks that the package metadata stays consistent"""
import os
import re

import pytest

tomllib = pytest.importorskip("tomllib")  # python 3.11+

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))


@pytest.fixture(scope="module")
def project():
    with open(os.path.join(ROOT, "pyproject.toml"), "rb") as handle:
        return tomllib.load(handle)["project"]


def test_license_is_mit_everywhere(project):
    assert project["license"] == "MIT"
    assert os.path.exists(os.path.join(ROOT, project["license-files"][0]))
    with open(os.path.join(ROOT, project["license-files"][0]), encoding="utf-8") as handle:
        assert "MIT License" in handle.read()
    # license classifiers are replaced by the license expression
    assert not any(classifier.startswith("License ::") for classifier in project["classifiers"])


def test_python_versions_are_declared_consistently(project):
    floor = re.fullmatch(r">=3\.(\d+)", project["requires-python"])
    assert floor, "requires-python should be a simple lower bound"
    minors = sorted(int(c.rsplit(".", 1)[1]) for c in project["classifiers"]
                    if re.fullmatch(r"Programming Language :: Python :: 3\.\d+", c))
    assert minors, "no python version classifiers"
    assert minors[0] == int(floor.group(1))
    assert minors == list(range(minors[0], minors[-1] + 1))


def test_no_backport_or_build_only_runtime_dependencies(project):
    names = {re.split(r"[<>=!~ \[]", dep, maxsplit=1)[0].lower() for dep in project["dependencies"]}
    assert not names & {"setuptools", "importlib-resources", "importlib-metadata"}


def test_legacy_packaging_files_are_gone():
    for name in ("setup.py", "setup.cfg", "MANIFEST.in", "requirements.txt", "test-requirements.txt"):
        assert not os.path.exists(os.path.join(ROOT, name)), f"{name} duplicates what is in pyproject.toml"


def test_version_matches_docs(project):
    with open(os.path.join(ROOT, "docs", "source", "conf.py"), encoding="utf-8") as handle:
        conf = handle.read()
    assert f"version = '{project['version']}'" in conf


def test_version_is_latest_in_change_log(project):
    with open(os.path.join(ROOT, "CHANGES.md"), encoding="utf-8") as handle:
        assert handle.readline().strip() == f"v{project['version']}"


def test_ci_tests_every_declared_python_version(project):
    import yaml
    with open(os.path.join(ROOT, ".circleci", "config.yml"), encoding="utf-8") as handle:
        config = yaml.safe_load(handle)
    declared = sorted(c.rsplit(" ", 1)[1] for c in project["classifiers"]
                      if re.fullmatch(r"Programming Language :: Python :: 3\.\d+", c))
    tested = set()
    for workflow in config["workflows"].values():
        for job in workflow["jobs"]:
            if isinstance(job, dict):
                for settings in job.values():
                    tested.update(settings.get("matrix", {}).get("parameters", {}).get("python-version", []))
    assert sorted(tested) == declared


def test_readme_badges_point_at_default_branch():
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as handle:
        badges = [line for line in handle.read().splitlines() if line.startswith("[![")]
    assert badges
    assert not any("develop" in line for line in badges)
