# Plan: build once, deploy, sign and clean up

**Traces to:** [#292](https://github.com/uFawkes/uFawkesPipe/issues/292), and the Dojo lab review
of 2026-12-25.
**Status:** Draft. It needs the owner's answers under [Owner decisions](#owner-decisions), and
approval of the [contract changes](#contract-changes).

## Problem

The Dojo's Module 8 teaches what happens to an image after it's built. Today the learner
hand-edits the generated pipeline to get a deploy, and is told that tags, promotion, signing and
retention don't work. #292 lists those gaps. All of them are still in the generator on `main`
(`4c1b521`).

The trial for this plan found one more, and it comes first: **a failing test doesn't stop a
release.** The generator gives `test` a `depends_on`. In Woodpecker, one `depends_on` makes every
step without its own start at once
([docs](https://woodpecker-ci.org/docs/usage/workflow-syntax)). So when a contract enables both
`lint` and `test`, nothing else waits for them. In a run whose test failed, `main` pushed the
image and sent uFawkesObs a successful production deployment, before the test had started.
Module 7 turns on both and adds an image scan, so its scan can start before the image exists.

| Module 8 needs | uFawkesPipe today |
| --- | --- |
| Nothing ships when a check fails | **Broken** when `lint` and `test` are both on |
| An image that names its commit | **Missing** for `builder: docker`. It pushes `latest` only and ignores `build.image.tags` |
| Build steps that can reach Docker | **Missing** for `builder: docker`. The build stops with "Cannot connect to the Docker daemon" |
| A scan gate with a level | **Ignored.** Any finding fails, whatever `severity` and `fail_on` say |
| A deploy that works | **Broken.** Empty image name, a tag nobody pushed, fixed port 8000, not on manual runs |
| Staging, then the same image to production | **Missing** |
| Signing, and refusing an unsigned image | **Missing.** A `sign` stage is ignored without a word |
| Removing old images safely | **Missing** |
| A contract to copy from | **Broken.** The generator refuses `.fawkespipe.yml.example`, and the Java and Node examples |

## What the learner will do

1. Build one image, tagged with its commit, and see a failing test stop it.
2. Set the scan gate to `HIGH` and see it stop the push, then choose a level they can defend.
3. Deploy the image to staging, break it, and see the last good one come back.
4. Send the same image to production without building it again.
5. Sign it, swap the image behind the tag, and see production refuse the swap.
6. Clean up old images without losing the one production runs.

## The design

**Order.** Each generated step names the steps it waits for. Checks still start together, which
Module 6 teaches. `build` waits for all of them, then scan, push, sign, deploy, and `notify-obs`
last. A step may only wait for steps that run on the same events. Woodpecker refuses the whole
file otherwise ("depends on step 'sign' which is filtered out").

**One image, named by its digest.** `build` always adds the commit tag, plus any in
`build.image.tags`. `sign` and `deploy` work on the digest, because a tag can move.

**Deploy.** It checks the signature, starts the new container and waits for `/health`. If that
fails, it puts the last good container back and the step fails. There is a short gap while
containers swap, and the lab says so.

**Promotion** uses Woodpecker's own `deployment` event. It runs one step, for the commit that
already passed, and builds nothing.

**Signing** uses Cosign with a key pair the learner makes. Cosign 3 contacts Sigstore's public
services by default, even with your own key. The step gives it an empty signing configuration, so
nothing leaves the machine.

**Clean-up** is a command, `make registry-clean`. It keeps the newest images and everything that is
running, and only prints what it would delete until it's told to delete.

**Not included:** deploying to Kubernetes, which `VISION.md` rules out and Green Belt covers, and
pushing to several registries. Both get a clear warning instead of silence.

## Contract changes

All are optional. A contract without them keeps its meaning, apart from the two changes below.

| Field | Meaning | Default |
| --- | --- | --- |
| `stages.deploy.container_port` | The port the app listens on | `8000`, as now |
| `stages.deploy.environments` | Names, each with a `port` and an optional `env_file`. The first is deployed on `main`, the others by promotion | None: one container, as now |
| `stages.deploy.verify_key` | Public key file in the repo. When set, an image without a valid signature is refused | None |
| `stages.sign.enabled` | Sign the pushed image. Needs the secrets `cosign_private_key` and `cosign_password` | `false` |

Two existing fields start to do what the reference says: `build.image.tags`, and
`image_scan.severity` with `fail_on`. **The second makes the default gate looser.** Today any finding
fails the scan. The documented default fails on `CRITICAL` only. The release notes must say so.

`compose.yaml` gets one new setting, `WOODPECKER_ADMIN`, if decision 1 goes as suggested.

## Owner decisions

| # | Question | Suggested | What it costs |
| --- | --- | --- | --- |
| 1 | How do build steps reach Docker? | Per repository, as the `cnb` builder already does | Only a Woodpecker admin can mark a repository trusted, and the stack names no admin. So `compose.yaml` gets `WOODPECKER_ADMIN`, and the learner does one more setup step. The other way, one setting on the agent, is simpler but gives every step of every repository control of the machine |
| 2 | Which signing key? | The learner's own key, off the public log | Someone has to look after the key, and it differs from the keyless signing in our GitHub workflows. Keyless needs an identity service and writes to a public log |
| 3 | Is clean-up a pipeline step? | No, a command | Somebody has to run it. As a step it would delete images on every push, and freeing space needs the registry to be idle |
| 4 | Do we keep two ways to deploy? | Yes: uFawkesDevX's `make deploy` for Module 4, this stage for Module 8 | Two pieces of code to maintain. They share the ports (8091, 8092) and the `/health` check. `make deploy` builds from a folder on the laptop, so a pipeline can't use it |

## What was tried

On GitHub's Linux machines on 2026-12-25, with uFawkesDevX's Python template and the Woodpecker
CLI at the stack's version (3.20.1). The scripts are on the branch `spike/module-8-pipeline`, which
isn't for merging. The proposed steps were written by hand there, not generated.

| Tried | Result |
| --- | --- |
| `main` with a failing test ([run](https://github.com/uFawkes/uFawkesPipe/actions/runs/51828408892)) | Image pushed; a "success" deployment event sent before the test started |
| The proposed order with a failing test ([run](https://github.com/uFawkes/uFawkesPipe/actions/runs/51827952195)) | Nothing built or pushed |
| Build, scan, push, sign, deploy to staging | Healthy about a second after the deploy step started |
| The same commit to production | Same digest as staging, nothing rebuilt |
| A version that crashes on start | The last good container was back after 16 seconds, nearly all of them waiting for `/health` |
| Another image pushed under the commit's tag | Refused: "no signatures found". Production kept running |
| Signing with Sigstore's services blocked ([run](https://github.com/uFawkes/uFawkesPipe/actions/runs/51827548402)) | Fails by default. Works with an empty signing configuration |
| Clean-up on `registry:3`, production on the oldest of five images | Two images and their signatures removed. The rest could still be pulled and verified. 27.5 MB went down to 17.6 MB |
| The scan gate on the template's image | 201 findings, 53 of them `HIGH`, none `CRITICAL` |

**Three traps the work has to avoid:**

1. **`registry:2` can delete what production runs.** It can't remove one tag, only a digest, and
   that took the `production` tag of the same image with it. An image pushed again after a clean-up
   could not be pulled either. `registry:3` had neither problem, so the lab moves to it.
2. **Plain garbage collection freed nothing.** `--delete-untagged` did. The registry's
   [own docs](https://distribution.github.io/distribution/about/garbage-collection/) say to stop
   writes while it runs.
3. **Cosign's image has no shell,** and Woodpecker needs one. The step runs it from the Docker CLI
   image instead.

**Not tried:** a real Woodpecker server, so decision 1's trusted setting and the promotion button are
from its docs. Also a Mac, the `cnb` builder with signing or deploy, the `ssh` and `compose`
targets, and a pull request run.

## The path

Each step is one pull request under 400 changed lines, tests first. The last column is what the
Dojo can teach once a release has the step.

| # | Where | What | Done when | The Dojo can then teach |
| --- | --- | --- | --- | --- |
| 1 | uFawkesPipe | Every step waits for what it needs | With a failing test, nothing is built, pushed or reported. `lint` and `dependency-scan` still overlap | Module 7's image scan always has an image to scan, and any module can add a build |
| 2 | uFawkesPipe | A warning for each field that does nothing. The reference contract and all examples generate | A test generates every example. A `kubernetes:` section prints a warning | Module 6: copy any example contract |
| 3 | uFawkesPipe | `builder: docker`: commit tag, `tags`, Docker access. A live check runs a generated pipeline in Live Acceptance | The registry lists the commit's tag, from an unedited pipeline | Module 8, part 1: an image you can trace |
| 4 | uFawkesPipe | `severity` and `fail_on` | The template's image fails at `HIGH` and passes at `CRITICAL` | Modules 7 and 8, part 2: a gate you choose |
| 5 | uFawkesPipe | Deploy by digest, with the health check and going back | The live check deploys, breaks and recovers the template | Module 8, part 3: deploy and recover, with no hand edits |
| 6 | uFawkesPipe | First release | The owner merges the release pull request | Parts 1 to 3 can be written |
| 7 | uFawkesPipe | Environments and promotion. Only a production deploy sends the DORA event | Staging and production report the same digest. One event per production deploy | Module 8, part 4: build once, promote |
| 8 | uFawkesPipe | `sign`, and `verify_key` in deploy | A swapped image is refused, and the last good one keeps running | Module 8, part 5: signing |
| 9 | uFawkesPipe | `make registry-clean` | With production on the oldest image, a clean-up keeps it | Module 8, part 6: retention |
| 10 | uFawkesPipe | Second release | The owner merges the release pull request | Parts 4 to 6 can be written |
| 11 | uFawkesDevX | Templates: `image` moves under `build`, and Node says `nodejs` | The generator accepts all four | The Yellow Belt assessment's second app can be Node |
| 12 | Dojo | Module 7 moves to the first release | Its steps are run for real, without the workarounds for faults fixed in v3.0.0 | |
| 13 | Dojo | Module 8's lab, in two pull requests: parts 1 to 3, then 4 to 6 | A nightly runs the lab's pipeline with the Woodpecker CLI | |
| 14 | Dojo | Module 8's theory page and quiz, cut to what the lab does | No claim about a field the generator ignores | |

Step 11 can happen at any time. Steps 12 and 13 don't depend on Module 4's new lab or on
uFawkesDevX 1.5.0. Module 5 stays as it is.

If only one step gets done, it should be step 1. It corrupts delivery metrics for any contract that
turns on `lint`, `test` and `notify_obs` together.

## Research behind it

| What Module 8 teaches | Source | How strong |
| --- | --- | --- |
| Same package and same process for every environment | [DORA, deployment automation](https://dora.dev/capabilities/deployment-automation/) | Guidance. The page gives no figures |
| Let people check that a release wasn't changed, and keep what they need to do it | [NIST SP 800-218](https://nvlpubs.nist.gov/nistpubs/specialpublications/nist.sp.800-218.pdf), PS.2.1 and PS.3.1 | Guidance from a standards body, not evidence of effect |
| Make the pipeline sign, rather than asking people to | [Schorlemmer and others, signing in four public registries](https://arxiv.org/abs/2401.14635v2) | A measurement study: required signing raised the number of signed packages, and dedicated tools improved their quality. It covers public package maintainers, not teams with a shared pipeline |

No source was found that measures whether signing or image clean-up improves a team's delivery. The
module must not claim it.

## Verification Strategy

| Criterion | Evidence | How |
| --- | --- | --- |
| A failing check stops everything after it | No image, no event | Unit test on the generated order, and a live run with a failing test |
| No step waits for one that other events filter out | `woodpecker-cli` accepts every example for `push`, `manual`, `pull_request` and `deployment` | Unit test over the examples |
| Nothing is ignored in silence | A warning names the field | Unit test per field |
| The image names its commit | The registry lists the seven-character commit | Live check |
| Staging and production ran the same image | Same digest | Live check |
| A bad release doesn't stay | The old container answers again | Live check |
| A swapped image never runs | The deploy step fails and production's digest is unchanged | Live check |
| Signing stays private | It works with Sigstore's hosts blocked | Live check |
| Clean-up never removes a running image | The oldest image is in production and can still be pulled | Live check |
| It works on a real server | One run on the Woodpecker stack, with the trusted setting | By hand before the first release. It needs the owner's GitHub OAuth app |
