#!/usr/bin/env bash
# The generator from fix/step-order, run by Woodpecker's CLI. Not for merge.
set -uo pipefail
. scripts/spike/lib.sh
pip install -q pyyaml
docker run -d --name lab-registry -p 5001:5000 registry:3 >/dev/null
cat > /tmp/obs.py <<'P'
import http.server
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        b = self.rfile.read(int(self.headers["Content-Length"])); open("/tmp/events", "ab").write(b + b"\n"); self.send_response(201); self.end_headers()
http.server.HTTPServer(("0.0.0.0", 8088), H).serve_forever()
P
python3 /tmp/obs.py >/dev/null 2>&1 &
app=/tmp/a; make_app $app; echo "dora_ingestion_url: http://172.17.0.1:8088" > $app/s.yaml
contract() { # contract <builder> <test command> <extra stages>
  cat > $app/.fawkespipe.yml <<Y
app: {name: my-artifact-app, language: python}
build:
  builder: $1
  image: {namespace: "localhost:5001/dojo", name: my-artifact-app}
stages:
  lint: {enabled: true, commands: [{language: python, cmd: "echo LINT; sleep 5"}]}
  test: {enabled: true, commands: [{language: python, cmd: "$2"}]}
  dependency_scan: {enabled: true}
  build: {enabled: true}
  push: {enabled: true}
  notify_obs: {enabled: true}
$3
Y
  python3 scripts/generate_woodpecker_yml.py --contract $app/.fawkespipe.yml --output $app/.woodpecker.yml; }
show() { grep -E '^\[[a-z-]+:L0:|FAILS|TESTS OK|HTTP [0-9]|exit code|fatal|filtered|❌' | cut -c1-150; echo "tags: $(curl -s localhost:5001/v2/dojo/my-artifact-app/tags/list)"; echo "events: $(grep -o '"status":"[a-z]*"' /tmp/events 2>/dev/null | tr '\n' ' ')"; }
docker build -q -t localhost:5001/dojo/my-artifact-app $app >/dev/null   # left over from an earlier run
ts() { while IFS= read -r l; do echo "$l"; done; }
say "1. push, the test fails"; contract docker "sleep 3; echo TEST FAILS; exit 1" ""; wp $app push --repo-trusted-volumes --secrets-file $app/s.yaml 2>&1 | show
say "2. push, the test passes"; contract docker "sleep 3; echo TESTS OK" ""; wp $app push --repo-trusted-volumes --secrets-file $app/s.yaml 2>&1 | show
say "3. manual, with deploy (which still fails for the docker builder, #292)"; contract docker "echo TESTS OK" "  deploy: {enabled: true, port: 8080}"; wp $app manual --repo-trusted-volumes --secrets-file $app/s.yaml 2>&1 | show
say "4. pull request, cnb with image_scan and deploy: the file is accepted and only the checks run"
contract cnb "echo TESTS OK" "  image_scan: {enabled: true}
  deploy: {enabled: true}"; wp $app pull_request --repo-trusted-volumes --secrets-file $app/s.yaml 2>&1 | show
exit 0
