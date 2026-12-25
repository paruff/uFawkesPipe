#!/usr/bin/env bash
# Signing with a throwaway key, a local registry, and no public log.
set -uo pipefail
. scripts/spike/lib.sh
COSIGN=ghcr.io/sigstore/cosign/cosign:v3.1.3
docker network create lab >/dev/null
docker run -d --name lab-registry --network lab -p 5001:5000 registry:2 >/dev/null
for i in $COSIGN $COSIGN-dev gcr.io/projectsigstore/cosign:v3.1.3-dev ghcr.io/paruff/ufawkes-ci:latest ghcr.io/ufawkes/ufawkes-ci:latest; do
  if docker pull -q "$i" >/dev/null 2>&1; then echo "$i $(docker image inspect -f '{{.Size}}' "$i") shell: $(docker run --rm --entrypoint /bin/sh "$i" -c 'echo yes' 2>/dev/null || echo no)"; else echo "$i: not pullable"; fi
done
mkdir -p /tmp/k && chmod 777 /tmp/k
export COSIGN_PASSWORD=throwaway
# rekor, fulcio and the timestamp service resolve to nowhere, so nothing can be published.
c() { docker run --rm --network host --add-host rekor.sigstore.dev:127.0.0.1 --add-host log2025-1.rekor.sigstore.dev:127.0.0.1 \
  --add-host log2025-2.rekor.sigstore.dev:127.0.0.1 --add-host log2026-1.rekor.sigstore.dev:127.0.0.1 --add-host fulcio.sigstore.dev:127.0.0.1 --add-host timestamp.sigstore.dev:127.0.0.1 \
  -e COSIGN_PASSWORD -v /tmp/k:/k -w /k "$COSIGN" "$@"; }
c generate-key-pair 2>&1 | tail -3; ls -l /tmp/k; sudo chmod a+r /tmp/k/*
app=/tmp/a; make_app $app; R=localhost:5001/dojo/my-artifact-app
docker build -q -t $R:v1 $app; docker push -q $R:v1
D=$(docker inspect -f '{{index .RepoDigests 0}}' $R:v1); echo "digest $D"
say "Default flags (the public log is blocked here)"; try c sign --yes --key cosign.key "$D" 2>&1 | tail -6
say "Old flags"; try c sign --yes --key cosign.key --tlog-upload=false "$D" 2>&1 | tail -6
say "Old flags without a signing config"; try c sign --yes --key cosign.key --tlog-upload=false --use-signing-config=false "$D" 2>&1 | tail -6
say "Empty signing config"; c signing-config create > /tmp/k/sc.json; cat /tmp/k/sc.json; try c sign --yes --key cosign.key --signing-config sc.json "$D" 2>&1 | tail -6
echo "Tags now:"; curl -s $(echo $R | sed 's#/#/v2/#')/tags/list; echo
say "Verify"; try c verify --key cosign.pub "$D" 2>&1 | tail -4; try c verify --key cosign.pub --insecure-ignore-tlog=true "$D" 2>&1 | tail -5; try c verify --key cosign.pub --private-infrastructure "$D" 2>&1 | tail -4
say "A different image under the same tag"; echo "# changed" >> $app/src/app.py; docker build -q -t $R:v1 $app; docker push -q $R:v1
try c verify --key cosign.pub --insecure-ignore-tlog=true "$R:v1" 2>&1 | tail -4
say "Another key"; mkdir -p /tmp/k/o; docker run --rm -e COSIGN_PASSWORD -v /tmp/k/o:/k -w /k --user 0 $COSIGN generate-key-pair 2>&1 | tail -1; sudo chmod -R a+rX /tmp/k
try c verify --key o/cosign.pub --insecure-ignore-tlog=true "$D" 2>&1 | tail -4
say "Reach the registry by its network name instead of localhost"
N=lab-registry:5000/dojo/my-artifact-app@${D#*@}
n() { docker run --rm --network lab -e COSIGN_PASSWORD -v /tmp/k:/k -w /k "$COSIGN" "$@"; }
try n verify --key cosign.pub --insecure-ignore-tlog=true "$N" 2>&1 | tail -4
try n verify --key cosign.pub --insecure-ignore-tlog=true --allow-http-registry "$N" 2>&1 | tail -4
exit 0
