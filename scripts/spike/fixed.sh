#!/usr/bin/env bash
# The steps the plan proposes, written by hand and run by Woodpecker's own CLI.
set -uo pipefail
. scripts/spike/lib.sh
docker run -d --name lab-registry -p 5001:5000 registry:3 >/dev/null
R=localhost:5001/dojo/my-artifact-app; T=localhost:5001/v2/dojo/my-artifact-app
mkdir -p /tmp/k && chmod 777 /tmp/k
docker run --rm --user 0 -e COSIGN_PASSWORD=throwaway -v /tmp/k:/k -w /k ghcr.io/sigstore/cosign/cosign:v3.1.3 generate-key-pair 2>&1 | tail -1
sudo chmod a+r /tmp/k/*
app=/tmp/a; make_app $app; cp /tmp/k/cosign.pub $app/cosign.pub
python3 - <<'P'
import json; json.dump({"cosign_private_key": open("/tmp/k/cosign.key").read(), "cosign_password": "throwaway"}, open("/tmp/a.secrets.yaml","w"))
P
cat > $app/deploy.sh <<'S'
set -eu
ENV=${CI_PIPELINE_DEPLOY_TARGET:-staging}; [ -n "$ENV" ] || ENV=staging
case $ENV in staging) PORT=8091;; production) PORT=8092;; *) echo "no environment $ENV"; exit 1;; esac
docker pull -q "$REF:$TAG" >/dev/null
DIGEST=$(docker image inspect -f '{{range .RepoDigests}}{{println .}}{{end}}' "$REF:$TAG" | grep "^$REF@" | head -1)
docker run --rm -i --network host --entrypoint cosign ghcr.io/sigstore/cosign/cosign:v3.1.3 verify --key env://PUB --private-infrastructure "$DIGEST" >/dev/null 2>/tmp/verify && : || true
docker run --rm --network host -e PUB="$(cat cosign.pub)" ghcr.io/sigstore/cosign/cosign:v3.1.3 verify --key env://PUB --private-infrastructure "$DIGEST" >/dev/null 2>/tmp/v || { tail -1 /tmp/v; echo "REFUSED: $DIGEST has no valid signature"; exit 1; }
NAME=my-artifact-app-$ENV
docker rm -f "$NAME-previous" >/dev/null 2>&1 || true
if docker inspect "$NAME" >/dev/null 2>&1; then docker rename "$NAME" "$NAME-previous"; docker stop "$NAME-previous" >/dev/null; fi
docker run -d --init --name "$NAME" -p 127.0.0.1:$PORT:8080 --restart unless-stopped "$DIGEST" >/dev/null
i=0; while [ $i -lt 15 ]; do
  if docker run --rm --network "container:$NAME" busybox:1.36.1 wget -q -T 2 -O /dev/null http://127.0.0.1:8080/health 2>/dev/null; then
    docker rm -f "$NAME-previous" >/dev/null 2>&1 || true; echo "HEALTHY $ENV $DIGEST"; exit 0; fi
  i=$((i+1)); sleep 1; done
docker logs --tail 2 "$NAME" 2>&1; docker rm -f "$NAME" >/dev/null
if docker inspect "$NAME-previous" >/dev/null 2>&1; then docker rename "$NAME-previous" "$NAME"; docker start "$NAME" >/dev/null; echo "ROLLED BACK $ENV"; fi
exit 1
S
sed -i '/verify --key env:\/\/PUB.*&& : || true$/d' $app/deploy.sh
cat > $app/.woodpecker.yml <<'Y'
steps:
- name: lint
  image: busybox:1.36.1
  commands: ["echo LINT"]
  when: {event: [push, manual]}
- name: test
  image: busybox:1.36.1
  commands: ["sleep 3; test ! -f fail-tests || { echo TEST FAILS; exit 1; }"]
  depends_on: [lint]
  when: {event: [push, manual]}
- name: build
  image: docker:24-cli
  commands: ["docker build -q -t localhost:5001/dojo/my-artifact-app:${CI_COMMIT_SHA:0:7} ."]
  depends_on: [test]
  when: {event: [push, manual], branch: main}
- name: image-scan
  image: aquasec/trivy:0.74.0
  commands: ["trivy image --quiet --scanners vuln --severity CRITICAL --ignore-unfixed --exit-code 1 --format json --output /tmp/r.json localhost:5001/dojo/my-artifact-app:${CI_COMMIT_SHA:0:7}"]
  depends_on: [build]
  when: {event: [push, manual], branch: main}
- name: push
  image: docker:24-cli
  commands: ["docker push -q localhost:5001/dojo/my-artifact-app:${CI_COMMIT_SHA:0:7}"]
  depends_on: [image-scan]
  when: {event: [push, manual], branch: main}
- name: sign
  image: docker:24-cli
  environment:
    COSIGN_PRIVATE_KEY: {from_secret: cosign_private_key}
    COSIGN_PASSWORD: {from_secret: cosign_password}
  commands:
  - REF=localhost:5001/dojo/my-artifact-app
  - DIGEST=$(docker image inspect -f '{{range .RepoDigests}}{{println .}}{{end}}' "$REF:${CI_COMMIT_SHA:0:7}" | grep "^$REF@" | head -1)
  - docker rm -f sign >/dev/null 2>&1 || true
  - echo '{"mediaType":"application/vnd.dev.sigstore.signingconfig.v0.2+json","rekorTlogConfig":{},"tsaConfig":{}}' > /tmp/sc.json
  - docker create --name sign --network host -e COSIGN_PRIVATE_KEY -e COSIGN_PASSWORD ghcr.io/sigstore/cosign/cosign:v3.1.3 sign --yes --key env://COSIGN_PRIVATE_KEY --signing-config /tmp/sc.json "$DIGEST"
  - docker cp /tmp/sc.json sign:/tmp/sc.json
  - docker start -a sign
  - docker rm -f sign >/dev/null
  depends_on: [push]
  when: {event: [push, manual], branch: main}
- name: deploy
  image: docker:24-cli
  environment: {REF: "localhost:5001/dojo/my-artifact-app", TAG: "${CI_COMMIT_SHA:0:7}"}
  commands: ["sh deploy.sh"]
  depends_on: [sign]
  when: {event: [push, manual, deployment], branch: main}
Y
commit() { git -C $app add -A; git -C $app -c user.name=spike -c user.email=spike@example.invalid commit -qm "$1"; echo "commit $(git -C $app rev-parse --short=7 HEAD): $1"; }
run() { wp $app "$@" --repo-trusted-volumes --secrets-file /tmp/a.secrets.yaml 2>&1 | grep -vE 'Pull|Download|Waiting|Verifying|fs layer|Digest:|Status:|Consider|▶' | tail -14; echo "exit ${PIPESTATUS[0]}"; }
wp() { local d="$1" ev="$2"; shift 2
  docker run --rm --user 0 -v /var/run/docker.sock:/var/run/docker.sock -v "$d:$d" -v /tmp/a.secrets.yaml:/tmp/a.secrets.yaml -w "$d" "$CLI" \
    exec --local --repo-path "$d" --backend-engine docker --backend-docker-volumes /var/run/docker.sock:/var/run/docker.sock --pipeline-event "$ev" \
    --commit-branch main --commit-sha "$(git -C "$d" rev-parse HEAD)" --repo dojo/my-artifact-app "$@" .woodpecker.yml; }
show() { for e in staging:8091 production:8092; do echo "${e%:*}: $(curl -s -m 3 localhost:${e#*:}/ || echo none) $(docker inspect -f '{{.Config.Image}}' my-artifact-app-${e%:*} 2>/dev/null)"; done; curl -s $T/tags/list; echo; }
commit "Pipeline"
say "1. manual run: build once, sign, deploy to staging"; run manual; show; G1=$(git -C $app rev-parse HEAD)
say "2. the same commit to production: a deployment event, no rebuild"; run deployment --pipeline-deploy-to production; show
say "3. a failing test"; touch $app/fail-tests; commit "Break a test"; run manual; show
say "4. an image that never gets healthy"; rm $app/fail-tests; echo 'raise SystemExit("broken on purpose")' | cat - $app/src/app.py > /tmp/x && mv /tmp/x $app/src/app.py; commit "Break the app"; run manual; show
say "5. somebody replaces the image under the commit's tag"; git -C $app checkout -q $G1; S7=$(git -C $app rev-parse --short=7 HEAD)
printf 'FROM %s\nRUN echo tampered > /t\n' "$R:$S7" | docker build -q -t $R:$S7 - >/dev/null; docker push -q $R:$S7; run deployment --pipeline-deploy-to production; show
say "6. today's gate levels for this image"
for s in LOW,MEDIUM,HIGH,CRITICAL HIGH,CRITICAL CRITICAL; do echo "$s $(docker run --rm -v /var/run/docker.sock:/var/run/docker.sock aquasec/trivy:0.74.0 image --quiet --scanners vuln --severity $s --format json $R:$S7 | jq '[.Results[]?.Vulnerabilities[]?]|length') all, $(docker run --rm -v /var/run/docker.sock:/var/run/docker.sock aquasec/trivy:0.74.0 image --quiet --scanners vuln --ignore-unfixed --severity $s --format json $R:$S7 | jq '[.Results[]?.Vulnerabilities[]?]|length') with a fix"; done
exit 0
