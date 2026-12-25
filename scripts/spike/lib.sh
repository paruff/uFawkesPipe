CLI=woodpeckerci/woodpecker-cli:v3.20.1
say() { printf '\n=== %s\n' "$*"; }
try() { echo "\$ $*"; "$@"; local rc=$?; echo "-> exit $rc"; return 0; }
# The python-flask-app template of uFawkesDevX main, filled in by hand (no Cookiecutter needed).
make_app() { # make_app <dir>
  [ -d /tmp/devx ] || git clone -q --depth 1 https://github.com/uFawkes/uFawkesDevX.git /tmp/devx
  mkdir -p "$1"
  cp -R /tmp/devx/templates/python-flask-app/*project_slug*/. "$1/"
  grep -rl 'cookiecutter' "$1" | xargs -r sed -i -E 's/\{\{ *cookiecutter\.(project_slug|project_name) *\}\}/my-artifact-app/g; s/\{\{ *cookiecutter\.[a-z_]+ *\}\}/dojo/g'
  git -C "$1" init -q -b main && git -C "$1" add -A
  git -C "$1" -c user.name=spike -c user.email=spike@example.invalid commit -qm "First version"
}
wp() { # wp <app dir> <event> [extra flags]  — run its .woodpecker.yml for real, in Docker
  local d="$1" ev="$2"; shift 2
  docker run --rm --user 0 -v /var/run/docker.sock:/var/run/docker.sock -v "$d:$d" -w "$d" "$CLI" \
    exec --local --repo-path "$d" --backend-engine docker --backend-docker-volumes /var/run/docker.sock:/var/run/docker.sock --pipeline-event "$ev" \
    --commit-branch main --commit-sha "$(git -C "$d" rev-parse HEAD)" --repo dojo/my-artifact-app "$@" .woodpecker.yml
}
