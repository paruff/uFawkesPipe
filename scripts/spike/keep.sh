#!/usr/bin/env bash
# Clean-up that keeps what runs: registry:3, deleting tags and never digests.
set -uo pipefail
. scripts/spike/lib.sh
docker run -d --name reg -p 5001:5000 -e REGISTRY_STORAGE_DELETE_ENABLED=true -v regdata:/var/lib/registry registry:3 >/dev/null; sleep 2
R=localhost:5001/dojo/app; A=localhost:5001/v2/dojo/app; C=ghcr.io/sigstore/cosign/cosign:v3.1.3
mkdir -p /tmp/k && chmod 777 /tmp/k; docker run --rm --user 0 -e COSIGN_PASSWORD=x -v /tmp/k:/k -w /k $C generate-key-pair 2>/dev/null
docker run --rm $C signing-config create > /tmp/k/sc.json; sudo chmod a+r /tmp/k/*
ACC='Accept: application/vnd.oci.image.index.v1+json, application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.v2+json, application/vnd.docker.distribution.manifest.list.v2+json'
dig() { curl -sI -H "$ACC" $A/manifests/$1 | tr -d '\r' | awk 'tolower($1)=="docker-content-digest:"{print $2}'; }
size() { docker run --rm -v regdata:/d busybox:1.36.1 du -sk /d | cut -f1; }
for c in aaaaaa1 aaaaaa2 aaaaaa3 aaaaaa4 aaaaaa5; do
  printf 'FROM busybox:1.36.1\nRUN head -c 5000000 /dev/urandom > /blob\nCMD ["sleep","999"]\n' | docker build -q --no-cache -t $R:$c - >/dev/null; docker push -q $R:$c >/dev/null
  docker run --rm --network host -e COSIGN_PASSWORD=x -v /tmp/k:/k -w /k $C sign --yes --key cosign.key --signing-config sc.json "$R@$(dig $c)" >/dev/null 2>&1; sleep 1; done
docker run -d --name app-production "$R@$(dig aaaaaa1)" >/dev/null   # production still runs the oldest
curl -s $A/tags/list | jq -c .tags; echo "size $(size) KB"
KEEP=2
running=$(docker ps -q | xargs docker inspect -f '{{.Config.Image}}' | grep "^$R@" | cut -d@ -f2)
created() { curl -s $A/blobs/$(curl -s -H "$ACC" $A/manifests/$1 | jq -r .config.digest) | jq -r .created; }
commits=$(curl -s $A/tags/list | jq -r '.tags[]' | grep -E '^[0-9a-f]{7}$' | while read -r t; do echo "$(created $t) $t"; done | sort -r | awk '{print $2}')
n=0; for t in $commits; do n=$((n+1)); d=$(dig $t)
  if [ $n -le $KEEP ]; then echo "keep   $t (newest $KEEP)"; elif echo "$running" | grep -q "$d"; then echo "keep   $t (running)"; else
    echo "delete $t $(curl -s -o /dev/null -w '%{http_code}' -X DELETE $A/manifests/$t), its signature $(curl -s -o /dev/null -w '%{http_code}' -X DELETE $A/manifests/sha256-${d#sha256:})"; fi; done
curl -s $A/tags/list | jq -c .tags; echo "size before garbage collection $(size) KB"
docker exec reg registry garbage-collect --help 2>&1 | grep -i untagged
docker exec reg registry garbage-collect /etc/distribution/config.yml >/dev/null 2>&1; echo "plain garbage collection: $(size) KB"
docker exec reg registry garbage-collect --delete-untagged /etc/distribution/config.yml >/dev/null 2>&1; echo "with --delete-untagged: $(size) KB"
for t in aaaaaa1 aaaaaa4 aaaaaa5; do docker pull -q $R:$t 2>&1 | tail -1; docker run --rm --network host -v /tmp/k:/k $C verify --key /k/cosign.pub --private-infrastructure "$R@$(dig $t)" >/dev/null 2>&1 && echo "$t signature ok" || echo "$t signature LOST"; done
exit 0
