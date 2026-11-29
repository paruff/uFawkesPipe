"""Behaviour of reusable-manifests.yml: rendering, schema and policy checks (#325, #336)."""

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

WORKFLOW = (
    Path(__file__).parents[2] / ".github" / "workflows" / "reusable-manifests.yml"
)

# Each stub logs its call, and the content of a --values file. kustomize and helm print a
# manifest unless the target is named "empty", and fail when it is named "broken" or is a
# local directory that does not exist.
STUB = """#!/bin/sh
prev=""
for arg in "$@"; do
  [ "$prev" != --values ] || sed -n 's/^..*/values: &/p' "$arg" >> "$LOG"
  prev=$arg
done
echo "$(basename "$0") $*" >> "$LOG"
case "$*" in *broken*) exit 1 ;; esac
case "$(basename "$0") $1" in
  "kustomize build") dir=$2 ;;
  "helm template") dir=$3 ;;
  *) exit 0 ;;
esac
case "$*" in *--repo*|*oci://*) ;; *) [ -d "$dir" ] || exit 1 ;; esac
case "$dir" in *empty*) ;; *) echo "kind: ConfigMap" ;; esac
"""


def job():
    return yaml.safe_load(WORKFLOW.read_text())["jobs"]["manifests"]


def step(name):
    return next(s for s in job()["steps"] if s.get("name") == name)


def run(name, cwd, files=(), dirs=(), **env):
    for path in files:
        file = cwd / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("kind: ConfigMap\n")
    for path in dirs:
        (cwd / path).mkdir(parents=True, exist_ok=True)
    bin_dir = cwd / "bin"
    bin_dir.mkdir(exist_ok=True)
    for tool in ("kustomize", "helm", "kubeconform", "conftest"):
        (bin_dir / tool).write_text(STUB)
        (bin_dir / tool).chmod(0o755)
    log = cwd / "log"
    log.write_text("")
    base = {
        "KUSTOMIZE_DIRS": "",
        "CHART_DIRS": "",
        "MANIFEST_PATHS": "",
        "APPLICATION_PATHS": "",
        "EXCLUDE_PATHS": "",
        "POLICY_PATHS": "",
        "POLICY_DIRECTORY": "",
        "REPOSITORY": "https://github.com/acme/platform",
        "KUBERNETES_VERSION": "master",
        "IGNORE_MISSING_SCHEMAS": "false",
        "SCHEMA_LOCATIONS": "",
        "RENDERED": str(cwd / "rendered"),
    }
    result = subprocess.run(
        ["bash", "-eo", "pipefail", "-c", step(name)["run"]],
        cwd=cwd,
        env={
            **base,
            **env,
            "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
            "LOG": str(log),
        },
        capture_output=True,
        text=True,
    )
    return result, log.read_text().splitlines()


def rendered(cwd):
    return sorted(p.name for p in (cwd / "rendered").iterdir())


def test_renders_each_kustomize_directory_a_glob_matches(tmp_path):
    result, calls = run(
        "Render manifests",
        tmp_path,
        dirs=["k/a", "k/b"],
        KUSTOMIZE_DIRS="k/*\n",
    )
    assert result.returncode == 0, result.stderr
    assert calls == ["kustomize build k/a", "kustomize build k/b"]
    assert len(rendered(tmp_path)) == 2


def test_lints_and_templates_each_chart(tmp_path):
    result, calls = run(
        "Render manifests",
        tmp_path,
        dirs=["c/a"],
        CHART_DIRS="c/a",
        KUBERNETES_VERSION="1.34.0",
    )
    assert result.returncode == 0, result.stderr
    assert "helm lint c/a" in calls
    assert (
        "helm template release-name c/a --include-crds --kube-version 1.34.0" in calls
    )
    assert len(rendered(tmp_path)) == 1


def test_copies_every_manifest_under_a_path(tmp_path):
    result, _ = run(
        "Render manifests",
        tmp_path,
        files=["m/a.yaml", "m/sub/a.yaml", "m/b.yml", "m/c.json", "m/README.md"],
        MANIFEST_PATHS="m",
    )
    assert result.returncode == 0, result.stderr
    assert len(rendered(tmp_path)) == 4


@pytest.mark.parametrize(
    "env",
    [
        {},  # nothing to check must not pass
        {"KUSTOMIZE_DIRS": "missing"},
        {"KUSTOMIZE_DIRS": "k/*"},  # a glob that matches nothing
        {"KUSTOMIZE_DIRS": "empty"},
        {"KUSTOMIZE_DIRS": "broken"},
        {"CHART_DIRS": "broken"},
        {"CHART_DIRS": "empty"},
        {"MANIFEST_PATHS": "missing"},
        {"MANIFEST_PATHS": "docs"},  # a directory with no manifest in it
        {"MANIFEST_PATHS": "comments"},  # kubeconform passes zero resources
    ],
)
def test_render_fails(tmp_path, env):
    (tmp_path / "comments").mkdir()
    (tmp_path / "comments" / "a.yaml").write_text("# kind: nothing here\n")
    result, _ = run(
        "Render manifests",
        tmp_path,
        files=["docs/README.md"],
        dirs=["empty", "broken"],
        **env,
    )
    assert result.returncode != 0


def test_follows_symlinked_manifests_and_accepts_json(tmp_path):
    (tmp_path / "shared").mkdir()
    (tmp_path / "shared" / "a.json").write_text('{"kind": "ConfigMap"}\n')
    (tmp_path / "m").mkdir()
    (tmp_path / "m" / "link.json").symlink_to("../shared/a.json")
    result, _ = run("Render manifests", tmp_path, MANIFEST_PATHS="m")
    assert result.returncode == 0, result.stderr
    assert len(rendered(tmp_path)) == 1


def test_adds_chart_repositories_before_building_dependencies(tmp_path):
    (tmp_path / "c").mkdir()
    (tmp_path / "c" / "Chart.yaml").write_text("dependencies:\n")
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin" / "yq").write_text("#!/bin/sh\necho https://charts.test\n")
    (tmp_path / "bin" / "yq").chmod(0o755)
    result, calls = run("Render manifests", tmp_path, CHART_DIRS="c")
    assert result.returncode == 0, result.stderr
    assert calls[:2] == [
        "helm repo add --force-update dep-0-1 https://charts.test",
        "helm dependency build c",
    ]


@pytest.mark.parametrize("ignore", ["true", "false"])
def test_schema_check_is_strict_over_the_rendered_manifests(tmp_path, ignore):
    result, calls = run(
        "Validate schemas (kubeconform)", tmp_path, IGNORE_MISSING_SCHEMAS=ignore
    )
    assert result.returncode == 0, result.stderr
    *probe, call = calls
    # Skipping missing schemas would hide a mistyped version, so it is probed first.
    assert len(probe) == (ignore == "true")
    assert all("-ignore-missing-schemas" not in p for p in probe)
    assert "-strict" in call
    assert call.endswith(str(tmp_path / "rendered"))
    assert ("-ignore-missing-schemas" in call) == (ignore == "true")


def test_caller_schema_locations_are_searched_after_the_built_in_ones(tmp_path):
    template = "https://schemas.test/{{ .Group }}/{{ .ResourceKind }}.json"
    result, calls = run(
        "Validate schemas (kubeconform)",
        tmp_path,
        IGNORE_MISSING_SCHEMAS="true",
        # One per line: a template may contain spaces.
        SCHEMA_LOCATIONS=f"  {template}\n\nschemas/*.json  \n",
    )
    assert result.returncode == 0, result.stderr
    expected = f"-schema-location {template} -schema-location schemas/*.json"
    probe, call = calls
    assert expected in call
    assert call.index("-schema-location default") < call.index(expected)
    # A caller's copy of a core schema must not let a mistyped version pass the probe.
    assert "-schema-location default" in probe
    assert "schemas" not in probe


def policy(cwd, name, body):
    (cwd / "policy" / name).parent.mkdir(parents=True, exist_ok=True)
    (cwd / "policy" / name).write_text(body)


@pytest.mark.parametrize(
    "head", ["deny contains msg if {", "warn_owner[msg] {", "violation[{}] {"]
)
def test_policy_check_tests_the_rendered_manifests(tmp_path, head):
    policy(tmp_path, "k8s/deny.rego", f"package main\n\n{head}\n}}\n")
    (tmp_path / "rendered").mkdir()
    (tmp_path / "rendered" / "1-a.yaml").write_text("kind: ConfigMap\n")
    result, calls = run(
        "Check policies (Conftest)", tmp_path, POLICY_DIRECTORY="policy"
    )
    assert result.returncode == 0, result.stderr
    assert calls == [
        f"conftest test --policy policy --all-namespaces {tmp_path / 'rendered'}"
    ]


@pytest.mark.parametrize(
    "name,body",
    [
        (None, ""),
        ("README.md", "deny contains msg if {\n"),
        ("deny_test.rego", "deny contains msg if {\n"),
        ("lib.rego", "package main\n\nhelper := true\n"),  # no rule to run
    ],
)
def test_policy_directory_without_policies_fails(tmp_path, name, body):
    if name:
        policy(tmp_path, name, body)
    result, calls = run(
        "Check policies (Conftest)", tmp_path, POLICY_DIRECTORY="policy"
    )
    assert result.returncode != 0
    assert "No policies" in result.stdout
    assert calls == []


@pytest.mark.parametrize(
    "exclude",
    [
        "m/vendor */node_modules",
        "./m/vendor/\n*/node_modules/\n",  # a leading ./ or trailing / changes nothing
        "m/vendor/* */node_modules/*",
    ],
)
def test_excluded_files_are_not_checked(tmp_path, exclude):
    result, _ = run(
        "Render manifests",
        tmp_path,
        files=["m/a.yaml", "m/vendor/b.yaml", "m/x/node_modules/c.yaml"],
        MANIFEST_PATHS="./m/",
        EXCLUDE_PATHS=exclude,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    (name,) = rendered(tmp_path)
    assert name.endswith("m_a.yaml")


def test_excluded_directories_are_not_built(tmp_path):
    result, calls = run(
        "Render manifests",
        tmp_path,
        dirs=["k/a", "k/empty", "c/a", "c/broken"],
        KUSTOMIZE_DIRS="k/*/",
        CHART_DIRS="c/*",
        EXCLUDE_PATHS="k/empty c/broken",
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert [c for c in calls if "empty" in c or "broken" in c] == []
    assert len(rendered(tmp_path)) == 2


@pytest.mark.parametrize(
    "env",
    [{"MANIFEST_PATHS": "m"}, {"KUSTOMIZE_DIRS": "m"}, {"POLICY_PATHS": "m"}],
)
def test_excluding_everything_fails(tmp_path, env):
    result, _ = run(
        "Render manifests",
        tmp_path,
        files=["m/a.yaml"],
        EXCLUDE_PATHS="m",
        POLICY_DIRECTORY="policy",
        **env,
    )
    assert result.returncode != 0
    assert "::error::" in result.stdout


@pytest.mark.parametrize("kind", ["KUSTOMIZE_DIRS", "CHART_DIRS"])
def test_excluding_a_whole_directory_list_fails_beside_other_inputs(tmp_path, kind):
    result, _ = run(
        "Render manifests",
        tmp_path,
        files=["m/a.yaml"],
        dirs=["k/a"],
        MANIFEST_PATHS="m",
        EXCLUDE_PATHS="k",
        **{kind: "k/*"},
    )
    assert result.returncode != 0
    assert "::error::" in result.stdout


def listed(cwd, kind):
    return sorted((cwd / f"rendered.{kind}").read_text().splitlines())


def test_policy_only_paths_are_listed_and_not_rendered(tmp_path):
    result, calls = run(
        "Render manifests",
        tmp_path,
        files=[
            "p/values.yaml",
            "p/b.json",
            "p/Dockerfile",
            "p/sub/Dockerfile.dev",
            "p/api.Dockerfile",
            "p/Dockerfile.dockerignore",
            "p/vendor/Dockerfile",
            "p/vendor/c.yaml",
            "p/README.md",
            "Dockerfile",
        ],
        POLICY_PATHS="p Dockerfile",
        EXCLUDE_PATHS="p/vendor",
        POLICY_DIRECTORY="policy",
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert calls == []
    assert rendered(tmp_path) == []
    assert listed(tmp_path, "files") == ["p/b.json", "p/values.yaml"]
    assert listed(tmp_path, "dockerfiles") == [
        "Dockerfile",
        "p/Dockerfile",
        "p/api.Dockerfile",
        "p/sub/Dockerfile.dev",
    ]


@pytest.mark.parametrize(
    "env",
    [
        {"POLICY_PATHS": "p"},  # no policy-directory: nothing would check them
        {"POLICY_PATHS": "missing", "POLICY_DIRECTORY": "policy"},
        {"POLICY_PATHS": "docs", "POLICY_DIRECTORY": "policy"},
    ],
)
def test_policy_only_paths_that_would_check_nothing_fail(tmp_path, env):
    result, _ = run(
        "Render manifests", tmp_path, files=["p/a.yaml", "docs/README.md"], **env
    )
    assert result.returncode != 0
    assert "::error::" in result.stdout


@pytest.mark.parametrize("failing", ["", "a.yaml"])
def test_policy_check_covers_policy_only_files_and_dockerfiles(tmp_path, failing):
    policy(tmp_path, "deny.rego", "deny contains msg if {\n}\n")
    (tmp_path / "rendered").mkdir()
    values = f"p/broken-{failing}" if failing else "p/a.yaml"
    (tmp_path / "rendered.files").write_text(f"{values}\np/b.yaml\n")
    (tmp_path / "rendered.dockerfiles").write_text("p/Dockerfile\n")
    result, calls = run(
        "Check policies (Conftest)", tmp_path, POLICY_DIRECTORY="policy"
    )
    # A failure in one group still reports the others.
    assert (result.returncode != 0) == bool(failing)
    common = "conftest test --policy policy --all-namespaces"
    assert calls == [
        f"{common} {values} p/b.yaml",
        f"{common} --parser dockerfile p/Dockerfile",
    ]


# GitHub's runners ship yq; the Woodpecker unit-test image does not.
needs_yq = pytest.mark.skipif(shutil.which("yq") is None, reason="needs yq")

IN_REPO = "https://github.com/Acme/platform.git"


def application(cwd, *sources, name="apps/web-application.yaml", multi=False):
    spec = {"destination": {"namespace": "web-ns"}}
    if multi:
        spec["sources"] = list(sources)
    elif sources:
        spec["source"] = sources[0]
    doc = {
        "apiVersion": "argoproj.io/v1alpha1",
        "kind": "Application",
        "metadata": {"name": "web"},
        "spec": spec,
    }
    file = cwd / name
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(yaml.safe_dump(doc))


def render_apps(cwd, paths="apps", **kwargs):
    result, calls = run("Render manifests", cwd, APPLICATION_PATHS=paths, **kwargs)
    # The values file is a temporary one; its name says nothing.
    return result, [re.sub(r"--values \S+", "--values F", c) for c in calls]


def chart(**extra):
    return {
        "repoURL": "https://charts.test",
        "chart": "api",
        "targetRevision": "1.2.3",
        **extra,
    }


@needs_yq
def test_templates_a_remote_chart_with_values(tmp_path):
    application(tmp_path, chart(helm={"values": "replicas: 2\n"}))
    result, calls = render_apps(tmp_path, KUBERNETES_VERSION="1.34.0")
    assert result.returncode == 0, result.stdout + result.stderr
    assert calls == [
        "values: replicas: 2",
        (
            "helm template web api --repo https://charts.test --version 1.2.3"
            " --namespace web-ns --values F --kube-version 1.34.0 --include-crds"
        ),
    ]
    assert len(rendered(tmp_path)) == 1


@needs_yq
@pytest.mark.parametrize(
    "repo,ref",
    [
        ("registry.test/charts", "oci://registry.test/charts/api"),
        ("registry.test/api", "oci://registry.test/api/api"),
        ("oci://registry.test/charts", "oci://registry.test/charts/api"),
        # With the scheme, repoURL may already be the whole chart reference.
        ("oci://registry.test/charts/api", "oci://registry.test/charts/api"),
    ],
)
def test_templates_an_oci_chart(tmp_path, repo, ref):
    helm = {"releaseName": "rel", "valuesObject": {"a": {"b": 1}}, "skipCrds": True}
    application(tmp_path, chart(repoURL=repo, helm=helm))
    result, calls = render_apps(tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    assert calls == [
        "values: a:",
        "values:   b: 1",
        f"helm template rel {ref} --version 1.2.3 --namespace web-ns --values F",
    ]


@needs_yq
def test_renders_in_repo_kustomize_and_chart_paths_of_every_source(tmp_path):
    for file in ("k/kustomization.yaml", "c/Chart.yaml"):
        (tmp_path / file).parent.mkdir()
        (tmp_path / file).write_text("name: x\n")
    application(
        tmp_path,
        {"repoURL": IN_REPO, "path": "k"},
        {"repoURL": "git@github.com:acme/platform.git", "path": "c"},
        multi=True,
    )
    result, calls = render_apps(tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    assert calls == [
        "kustomize build k",
        "helm template web c --namespace web-ns --values F --include-crds",
    ]
    assert len(rendered(tmp_path)) == 2


@needs_yq
@pytest.mark.parametrize(
    "directory,names",
    [
        ({}, {"a", "b"}),
        ({"recurse": True}, {"a", "b", "c"}),
        ({"recurse": True, "include": "*a.yaml"}, {"a"}),
        ({"recurse": True, "exclude": "sub/*"}, {"a", "b"}),
    ],
)
def test_renders_an_in_repo_plain_directory(tmp_path, directory, names):
    for name, file in {"a": "d/a.yaml", "b": "d/b.yml", "c": "d/sub/c.yaml"}.items():
        (tmp_path / file).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / file).write_text(f"kind: ConfigMap\nname: {name}")
    application(tmp_path, {"repoURL": IN_REPO, "path": "d", "directory": directory})
    result, _ = render_apps(tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    (out,) = (tmp_path / "rendered").iterdir()
    docs = list(yaml.safe_load_all(out.read_text()))
    assert {d["name"] for d in docs if d} == names


@needs_yq
def test_renders_only_the_applications_under_a_path(tmp_path):
    application(tmp_path, chart())
    (tmp_path / "apps" / "set.yaml").write_text("kind: ApplicationSet\n")
    (tmp_path / "apps" / "template.yaml").write_text("{{ not yaml\n")
    result, calls = render_apps(tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    assert len([c for c in calls if c.startswith("helm template")]) == 1


@needs_yq
@pytest.mark.parametrize(
    "source",
    [
        None,  # no source at all
        chart(chart="broken"),
        chart(chart="empty"),
        chart(targetRevision=""),
        chart(helm={"parameters": [{"name": "a", "value": "b"}]}),
        chart(helm={"valueFiles": ["prod.yaml"]}),
        {"repoURL": IN_REPO},  # neither chart nor path
        {"repoURL": IN_REPO, "path": "missing"},
        {"repoURL": IN_REPO, "path": "d/../d"},
        {"repoURL": "https://github.com/acme/other", "path": "d"},
        {"repoURL": IN_REPO, "path": "d", "kustomize": {"namePrefix": "x-"}},
        {"repoURL": IN_REPO, "path": "d", "directory": {"jsonnet": {}}},
        {"repoURL": IN_REPO, "path": "d", "directory": {"include": "{a,b}.yaml"}},
        {"repoURL": IN_REPO, "path": "d", "directory": {"include": "none.yaml"}},
        {"repoURL": IN_REPO, "path": "jsonnet"},
    ],
)
def test_an_application_that_cannot_be_rendered_fails(tmp_path, source):
    application(tmp_path, *([source] if source else []))
    result, _ = render_apps(
        tmp_path, files=["d/a.yaml", "jsonnet/a.yaml", "jsonnet/b.jsonnet"]
    )
    assert result.returncode != 0
    assert "::error::" in result.stdout or "broken" in str(source)


HEAD = '"apiVersion": "argoproj.io/v1alpha1", "kind": "Application"'


@needs_yq
@pytest.mark.parametrize(
    "text",
    [
        "{" + HEAD + ', "metadata": {"name": "x"}, "spec": {}}\n',
        "{apiVersion: argoproj.io/v1alpha1, kind: Application, spec: {}}\n",
        "apiVersion: argoproj.io/v1alpha1\nkind: !!str Application\nspec: {}\n",
        "  apiVersion: argoproj.io/v1alpha1\n  kind: Application\n  spec: {}\n",
        "kind: Application\n{{ not yaml\n",
        "apiVersion: v1\nkind: List\nitems:\n- {" + HEAD + ", spec: {}}\n",
        "apiVersion: argoproj.io/v1\nkind: Application\nspec: {}\n",
    ],
)
def test_no_way_of_writing_an_application_skips_it(tmp_path, text):
    # Next to a good one, so "holds no Application" cannot be what fails it.
    application(tmp_path, chart())
    (tmp_path / "apps" / "other.yaml").write_text(text)
    result, _ = render_apps(tmp_path)
    assert result.returncode != 0
    assert "::error::" in result.stdout


@needs_yq
@pytest.mark.parametrize(
    "files,extra",
    [
        (["d/kustomization.yaml"], {"helm": {"values": "a: 1"}}),
        (["d/a.yaml"], {"helm": {"releaseName": "x"}}),
        (["d/kustomization.yaml"], {"directory": {"recurse": True}}),
        (["d/Chart.yaml"], {"directory": {"recurse": True}}),
        (["d/a.yaml", "d/.argocd-source.yaml"], {}),
        (["d/a.yaml", "d/.argocd-source-web.yaml"], {}),
    ],
)
def test_settings_argo_cd_would_apply_differently_fail(tmp_path, files, extra):
    application(tmp_path, {"repoURL": IN_REPO, "path": "d", **extra})
    result, calls = render_apps(tmp_path, files=files)
    assert result.returncode != 0
    assert "::error::" in result.stdout
    assert calls == []


@needs_yq
@pytest.mark.parametrize(
    "source",
    [
        chart(helm={"releaseName": "--post-renderer=sh"}),
        chart(chart="--post-renderer=sh"),
        chart(targetRevision="--post-renderer=sh"),
    ],
)
def test_a_value_helm_would_read_as_a_flag_fails(tmp_path, source):
    application(tmp_path, source)
    result, calls = render_apps(tmp_path)
    assert result.returncode != 0
    assert calls == []


@needs_yq
def test_an_excluded_application_is_not_rendered(tmp_path):
    application(tmp_path, chart())
    application(tmp_path, chart(chart="broken"), name="apps/vendor/application.yaml")
    result, _ = render_apps(tmp_path, EXCLUDE_PATHS="apps/vendor")
    assert result.returncode == 0, result.stdout + result.stderr
    assert len(rendered(tmp_path)) == 1


@needs_yq
@pytest.mark.parametrize("paths", ["missing", "apps"])
def test_application_path_without_an_application_fails(tmp_path, paths):
    result, _ = render_apps(tmp_path, paths=paths, files=["apps/a.yaml"])
    assert result.returncode != 0
    assert "::error::" in result.stdout


def test_job_shape():
    manifests = job()
    assert manifests["timeout-minutes"] == "${{ inputs.timeout-minutes }}"
    assert manifests["permissions"] == {"contents": "read"}
    steps = manifests["steps"]
    assert steps[0]["name"] == "job-start"
    assert steps[-1]["name"] == "job-finish"
    assert steps[-1]["if"] == "always()"
    assert step("Checkout code")["with"]["persist-credentials"] is False
    assert step("Check policies (Conftest)")["if"] == "inputs.policy-directory != ''"
    # Every downloaded tool is checked against its publisher's checksum.
    assert len(re.findall(r'^fetch "', step("Install tools")["run"], re.MULTILINE)) == 4
    assert "sha256sum -c" in step("Install tools")["run"]
