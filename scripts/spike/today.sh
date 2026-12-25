#!/usr/bin/env bash
# What the generator on main does today when lint and test are enabled as well.
set -uo pipefail
. scripts/spike/lib.sh
gen() { python3 scripts/generate_woodpecker_yml.py --contract "$1/.fawkespipe.yml" --output "$1/.woodpecker.yml"; }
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
app=/tmp/a; make_app $app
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
  notify_obs: {enabled: true}
Y
gen $app
echo "dora_ingestion_url: http://172.17.0.1:8088" > $app/s.yaml
docker build -q -t localhost:5001/dojo/my-artifact-app $app >/dev/null   # left over from an earlier run
say "Run with a test that fails"
wp $app push --secrets-file $app/s.yaml 2>&1 | grep -E '^\[(lint|test|push|build|notify-obs).*(LINT|FAILS|latest: digest|exporting to image|HTTP)|exit code'
echo "Registry after it:"; curl -s localhost:5001/v2/dojo/my-artifact-app/tags/list; echo
echo "Events uFawkesObs would have got:"; cat /tmp/events
exit 0
