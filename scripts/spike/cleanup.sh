#!/usr/bin/env bash
# Deleting old images from a local registry.
set -uo pipefail
. scripts/spike/lib.sh
I=$1; R=localhost:5001/dojo/app; A=localhost:5001/v2/dojo/app
start() { docker rm -f reg >/dev/null 2>&1; docker run -d --name reg -p 5001:5000 -v regdata:/var/lib/registry "$@" "$I" >/dev/null; sleep 2; }
ACC='Accept: application/vnd.oci.image.index.v1+json, application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.v2+json, application/vnd.docker.distribution.manifest.list.v2+json'
dig() { curl -sI -H "$ACC" $A/manifests/$1 | tr -d '\r' | awk 'tolower($1)=="docker-content-digest:"{print $2}'; }
tags() { curl -s $A/tags/list; echo; }
size() { docker run --rm -v regdata:/d busybox:1.36.1 du -sk /d | cut -f1; }
img() { printf 'FROM busybox:1.36.1\nRUN head -c 5000000 /dev/urandom > /blob && echo %s > /v\n' "$1" | docker build -q --no-cache -t $R:$1 - >/dev/null; docker push -q $R:$1 >/dev/null; }
say "Without delete enabled"; start; img c1; img c2; img c3
docker tag $R:c1 $R:production; docker push -q $R:production >/dev/null; tags
curl -s -o /dev/null -w 'delete tag: %{http_code}\n' -X DELETE $A/manifests/c1
say "With delete enabled"; start -e REGISTRY_STORAGE_DELETE_ENABLED=true; tags; echo "c1 $(dig c1) production $(dig production)"; echo "size $(size) KB"
curl -s -w ' delete the tag c1: %{http_code}\n' -X DELETE $A/manifests/c1; tags; echo "production still: $(dig production)"
start -e REGISTRY_STORAGE_DELETE_ENABLED=true
docker tag $R:c1 $R:c1; docker push -q $R:c1 >/dev/null; tags
curl -s -w ' delete the digest of c1: %{http_code}\n' -X DELETE $A/manifests/$(dig c1); tags; echo "production now: '$(dig production)' (empty: gone)"
docker rmi -f $R:production $R:c1 >/dev/null 2>&1; docker pull $R:production 2>&1 | tail -1
say "Space"; D2=$(dig c2); curl -s -w ' delete the digest of c2: %{http_code}\n' -X DELETE $A/manifests/$D2; echo "size before garbage collection $(size) KB"
cfg=$(docker exec reg sh -c 'ls /etc/docker/registry/config.yml /etc/distribution/config.yml 2>/dev/null' | head -1); echo "config $cfg"
docker exec reg registry garbage-collect "$cfg" 2>&1 | tail -3; echo "size after $(size) KB"
say "Push a removed image again, without restarting the registry"
docker push $R:c2 2>&1 | tail -4; docker rmi -f $R:c2 >/dev/null; docker pull $R:c2 2>&1 | tail -2
say "and after a restart"; docker restart reg >/dev/null; sleep 2; docker pull $R:c2 2>&1 | tail -2; docker pull $R:c3 2>&1 | tail -1
exit 0
