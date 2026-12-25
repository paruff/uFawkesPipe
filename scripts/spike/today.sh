#!/usr/bin/env bash
# What the generator on main does today.
set -uo pipefail
. scripts/spike/lib.sh
gen() { python3 scripts/generate_woodpecker_yml.py --contract "$1/.fawkespipe.yml" --output "$1/.woodpecker.yml"; }
pip install -q pyyaml
docker run -d --name lab-registry -p 5001:5000 registry:2 >/dev/null
docker run --rm "$CLI" exec --help | grep -iE 'deploy|event|branch|sha|repo|secret|volumes|privileged|network' || true

app=/tmp/a; make_app $app
say "1. A failing test, then build, push and deploy enabled"
cat > $app/.fawkespipe.yml <<'Y'
app: {name: my-artifact-app, language: python}
build:
  builder: docker
  image: {namespace: "localhost:5001/dojo", name: my-artifact-app}
stages:
  lint: {enabled: true, commands: [{language: python, cmd: "echo LINT; sleep 5"}]}
  test: {enabled: true, commands: [{language: python, cmd: "sleep 5; echo TEST FAILS; exit 1"}]}
  build: {enabled: true}
  push: {enabled: true}
Y
gen $app; cat $app/.woodpecker.yml
# The docker builder's steps have no socket today. Give them one, as the lab does, to see the order.
sed 's/image: docker:24-cli/&\n  volumes: ["\/var\/run\/docker.sock:\/var\/run\/docker.sock"]/' -i $app/.woodpecker.yml
wp $app push --pipeline-number 1 2>&1 | grep -vE '^\[.*(Step|#[0-9])' | tail -60
echo "In the registry after a run whose test failed:"; curl -s localhost:5001/v2/dojo/my-artifact-app/tags/list; echo

say "2. The Module 8 contract, exactly as generated (push event)"
app=/tmp/b; make_app $app
cat > $app/.fawkespipe.yml <<'Y'
app: {name: my-artifact-app, language: python}
build:
  builder: docker
  image: {namespace: "localhost:5001/dojo", name: my-artifact-app, tags: ["${GIT_COMMIT_SHORT}"]}
stages:
  build: {enabled: true}
  push: {enabled: true}
  deploy: {enabled: true, target: docker, port: 8080}
Y
gen $app; wp $app push 2>&1 | tail -15
echo "--- with a socket"
sed 's/image: docker:24-cli/&\n  volumes: ["\/var\/run\/docker.sock:\/var\/run\/docker.sock"]/' -i $app/.woodpecker.yml
wp $app push 2>&1 | tail -15
curl -s localhost:5001/v2/dojo/my-artifact-app/tags/list; echo
exit 0
