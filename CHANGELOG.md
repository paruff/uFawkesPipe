# Changelog

All notable changes to uFawkesPipe will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [3.1.2](https://github.com/paruff/uFawkesPipe/compare/v3.1.1...v3.1.2) (2026-12-11)


### Fixed

* **ci:** skip TypeScript lint when there is no package.json ([#354](https://github.com/paruff/uFawkesPipe/issues/354)) ([f557c85](https://github.com/paruff/uFawkesPipe/commit/f557c85e0c78afd7b26aa2975a5ffded49284136))

## [3.1.1](https://github.com/paruff/uFawkesPipe/compare/v3.1.0...v3.1.1) (2026-11-29)


### Fixed

* **ci:** pin this repo's reusable calls to v3.1.0 ([#345](https://github.com/paruff/uFawkesPipe/issues/345)) ([952f3b9](https://github.com/paruff/uFawkesPipe/commit/952f3b969c25683b0e77aaa7a2430c9aacee4df8))

## [3.1.0](https://github.com/paruff/uFawkesPipe/compare/v3.0.0...v3.1.0) (2026-11-29)


### Added

* **ci:** add excludes and policy-only checks to reusable-manifests ([#344](https://github.com/paruff/uFawkesPipe/issues/344)) ([8329b44](https://github.com/paruff/uFawkesPipe/commit/8329b4406908b93886e73c5a4030fa95eb7190b2))
* **ci:** render Argo CD Application sources in reusable-manifests ([#342](https://github.com/paruff/uFawkesPipe/issues/342)) ([b92144a](https://github.com/paruff/uFawkesPipe/commit/b92144af7502d77405e09b9f70bdeb68c0db9ffb))
* **ci:** validate custom resources against caller schemas ([#343](https://github.com/paruff/uFawkesPipe/issues/343)) ([77a80b9](https://github.com/paruff/uFawkesPipe/commit/77a80b973e3b7aa51dcaf7f18a291c77b27ed0a7))


### Fixed

* **ci:** add job-start fields and the main CI guard timeout ([#339](https://github.com/paruff/uFawkesPipe/issues/339)) ([8386ce8](https://github.com/paruff/uFawkesPipe/commit/8386ce8c050fddc9a4eadcdb49186402cd6ae14e))
* **ci:** time out the ci-tests summary job ([#341](https://github.com/paruff/uFawkesPipe/issues/341)) ([d35186c](https://github.com/paruff/uFawkesPipe/commit/d35186ce10323c1ee22d13a333d5ee07fcbc0290))

## [3.0.0](https://github.com/paruff/uFawkesPipe/compare/v2.0.1...v3.0.0) (2026-11-29)


### ⚠ BREAKING CHANGES

* **ci:** reusable job names are now Title Case plain text, so required checks on Main CI Health, Rollback and others must be renamed when a caller bumps its pin.

### Added

* **ci:** add a reusable workflow for manifest and policy checks ([#333](https://github.com/paruff/uFawkesPipe/issues/333)) ([0fc1bd4](https://github.com/paruff/uFawkesPipe/commit/0fc1bd40d5e2f0522c86fa305711045742e2764c))
* **ci:** add a reusable workflow for Terraform checks ([#331](https://github.com/paruff/uFawkesPipe/issues/331)) ([7287d3e](https://github.com/paruff/uFawkesPipe/commit/7287d3eb77eba21c2587c99fa66f8ff3bb65bf2c))
* **ci:** add image build, SBOM, signing and Python golden path reusables ([#337](https://github.com/paruff/uFawkesPipe/issues/337)) ([57de88c](https://github.com/paruff/uFawkesPipe/commit/57de88ce782257cc9660ca49fad79146c187af6b))
* **ci:** add make ci-exec and a pilot Woodpecker stack ([#297](https://github.com/paruff/uFawkesPipe/issues/297)) ([#304](https://github.com/paruff/uFawkesPipe/issues/304)) ([20af336](https://github.com/paruff/uFawkesPipe/commit/20af336a14293555d06cd7142e83365210ce9926))
* **ci:** add make lint-ci running woodpecker-cli lint in Docker ([#297](https://github.com/paruff/uFawkesPipe/issues/297)) ([#298](https://github.com/paruff/uFawkesPipe/issues/298)) ([b76d5d4](https://github.com/paruff/uFawkesPipe/commit/b76d5d4abdb215b11565a55099f755a011a935e3))
* **ci:** add opt-in lint and preflight gate options ([#338](https://github.com/paruff/uFawkesPipe/issues/338)) ([a202378](https://github.com/paruff/uFawkesPipe/commit/a2023787979713c5eeb8cd79dd46752d6740c1c4))
* **ci:** add scanners, skip-dirs and scan-type lists to scanning ([#330](https://github.com/paruff/uFawkesPipe/issues/330)) ([23fb55a](https://github.com/paruff/uFawkesPipe/commit/23fb55a66d061aabc73bf7304e30d7f8dabc690f))
* **ci:** lint pipeline and its shell in CI ([#297](https://github.com/paruff/uFawkesPipe/issues/297) task 8) ([#306](https://github.com/paruff/uFawkesPipe/issues/306)) ([231da70](https://github.com/paruff/uFawkesPipe/commit/231da703b89774ba743f88d4f63a8277335eabca))
* **ci:** print Trivy findings table beside SARIF ([#195](https://github.com/paruff/uFawkesPipe/issues/195)) ([#309](https://github.com/paruff/uFawkesPipe/issues/309)) ([21f8129](https://github.com/paruff/uFawkesPipe/commit/21f8129cd6852f6b7e395051f1a490f8d9030db1))
* **ci:** woodpecker-lint and woodpecker-shellcheck hooks ([#297](https://github.com/paruff/uFawkesPipe/issues/297)) ([#305](https://github.com/paruff/uFawkesPipe/issues/305)) ([a7b08fa](https://github.com/paruff/uFawkesPipe/commit/a7b08fa2ec362234877870ac62806598d84e11c3))
* **mcp:** add read-only woodpecker MCP server entry ([#297](https://github.com/paruff/uFawkesPipe/issues/297)) ([#303](https://github.com/paruff/uFawkesPipe/issues/303)) ([6857396](https://github.com/paruff/uFawkesPipe/commit/68573966c5f3a59bb4f9a6ef982a184f184099de))


### Fixed

* **ci-image:** bump compose to 5.8.0, time-box unfixed Trivy findings ([#315](https://github.com/paruff/uFawkesPipe/issues/315)) ([d470757](https://github.com/paruff/uFawkesPipe/commit/d470757acaafdb97b6e015f5b233cbd41481d912))
* **ci:** gate the filesystem scan on fail-on-critical ([#322](https://github.com/paruff/uFawkesPipe/issues/322)) ([#328](https://github.com/paruff/uFawkesPipe/issues/328)) ([827a821](https://github.com/paruff/uFawkesPipe/commit/827a8215a7062c565a42c3aea408439ab0d40544))
* **dast:** write ZAP reports to the workspace, make API scan optional ([#289](https://github.com/paruff/uFawkesPipe/issues/289)) ([#312](https://github.com/paruff/uFawkesPipe/issues/312)) ([4aac462](https://github.com/paruff/uFawkesPipe/commit/4aac46210bba1751086391469d2e2c044f9dc712))
* **defectdojo:** working security profile and failing upload step ([#290](https://github.com/paruff/uFawkesPipe/issues/290)) ([#313](https://github.com/paruff/uFawkesPipe/issues/313)) ([8dcf259](https://github.com/paruff/uFawkesPipe/commit/8dcf259300784dc34080fe620ccc1b2c81c88cd2))
* restore [#297](https://github.com/paruff/uFawkesPipe/issues/297) work reverted by the [#305](https://github.com/paruff/uFawkesPipe/issues/305) squash ([#308](https://github.com/paruff/uFawkesPipe/issues/308)) ([652aa1c](https://github.com/paruff/uFawkesPipe/commit/652aa1c59fdaa5aaf317d420cae3c9fa90f50e36))
* **sast:** run Trivy and Bandit in images that contain them ([#288](https://github.com/paruff/uFawkesPipe/issues/288)) ([#311](https://github.com/paruff/uFawkesPipe/issues/311)) ([5ba03a8](https://github.com/paruff/uFawkesPipe/commit/5ba03a81f47aa877d2618af2c9360afa8c26f0d1))
* **sast:** workspace path, credentials and bounded quality-gate poll ([#287](https://github.com/paruff/uFawkesPipe/issues/287)) ([#310](https://github.com/paruff/uFawkesPipe/issues/310)) ([d060b1a](https://github.com/paruff/uFawkesPipe/commit/d060b1adb9df719e41cb2d9e63df0af8e551d12a))
* **shift-left:** parity fails when CI runs an unconfigured hook id ([#293](https://github.com/paruff/uFawkesPipe/issues/293)) ([c87f1d0](https://github.com/paruff/uFawkesPipe/commit/c87f1d0c83b4de09cd934b7736ac3d87d3edf382))
* **shift-left:** parity ignores workflows nothing can trigger ([#145](https://github.com/paruff/uFawkesPipe/issues/145)) ([#294](https://github.com/paruff/uFawkesPipe/issues/294)) ([1707330](https://github.com/paruff/uFawkesPipe/commit/17073302c39b9412422b64bc0dc3aa56b6887495))


### Docs

* add pipeline-checks block and make precommit to AGENTS.md ([#297](https://github.com/paruff/uFawkesPipe/issues/297)) ([#300](https://github.com/paruff/uFawkesPipe/issues/300)) ([dfa5e43](https://github.com/paruff/uFawkesPipe/commit/dfa5e431ad77b84d70e1363c0a0f52136b88930f))
* **agents:** add reviewed woodpecker-authoring-pipelines skill ([#297](https://github.com/paruff/uFawkesPipe/issues/297)) ([#302](https://github.com/paruff/uFawkesPipe/issues/302)) ([6a4be30](https://github.com/paruff/uFawkesPipe/commit/6a4be3005a71d294c9be5d5ee4995d0c8e4ece44))
* **agents:** add woodpecker-pipeline-conventions skill ([#297](https://github.com/paruff/uFawkesPipe/issues/297)) ([#301](https://github.com/paruff/uFawkesPipe/issues/301)) ([6a0a36d](https://github.com/paruff/uFawkesPipe/commit/6a0a36deea868ecf4d313fe8b679af03bcf40bb7))
* DEVELOPING.md with the three pipeline checks ([#297](https://github.com/paruff/uFawkesPipe/issues/297) task 9) ([#307](https://github.com/paruff/uFawkesPipe/issues/307)) ([849ec6e](https://github.com/paruff/uFawkesPipe/commit/849ec6e5eb89719855a15adede476dbf0a40ff6d))
* link acceptance-suite design to spec.md ([#121](https://github.com/paruff/uFawkesPipe/issues/121)) ([#296](https://github.com/paruff/uFawkesPipe/issues/296)) ([37d5a6b](https://github.com/paruff/uFawkesPipe/commit/37d5a6bb779e052e5af9f653422399a40ef5cebc))


### Chores

* **deps:** bump DavidAnson/markdownlint-cli2-action ([#284](https://github.com/paruff/uFawkesPipe/issues/284)) ([715eb95](https://github.com/paruff/uFawkesPipe/commit/715eb95bd98e5a072547f7eb9262557d972996bc))
* **deps:** bump trufflesecurity/trufflehog from 3.99.8 to 3.99.9 ([#283](https://github.com/paruff/uFawkesPipe/issues/283)) ([e1bec99](https://github.com/paruff/uFawkesPipe/commit/e1bec9992774a68c9887009883b3cc517e348252))
* **portainer:** replace Portainer with optional Arcane behind ui profile ([#314](https://github.com/paruff/uFawkesPipe/issues/314)) ([f08f165](https://github.com/paruff/uFawkesPipe/commit/f08f165498e7450695b570256ea38e8097fff137))

## [2.0.1](https://github.com/paruff/uFawkesPipe/compare/v2.0.0...v2.0.1) (2026-11-19)


### Fixed

* **tests:** smoke tests match the stack's real ports and healthz ([#125](https://github.com/paruff/uFawkesPipe/issues/125)) ([#282](https://github.com/paruff/uFawkesPipe/issues/282)) ([b923435](https://github.com/paruff/uFawkesPipe/commit/b923435ca901b16d829c32c08858c62d15025eee))


### Chores

* **release:** drop release-as now that v2.0.0 has shipped ([#120](https://github.com/paruff/uFawkesPipe/issues/120)) ([#280](https://github.com/paruff/uFawkesPipe/issues/280)) ([e4c910d](https://github.com/paruff/uFawkesPipe/commit/e4c910d09a56681cef5279ed82bebae0b171a1ad))

## [2.0.0](https://github.com/paruff/uFawkesPipe/compare/v1.17.1-beta.1...v2.0.0) (2026-11-19)


### Added

* **ci:** main-ci-guard can judge main's HEAD, with a fallback ([#266](https://github.com/paruff/uFawkesPipe/issues/266)) ([#274](https://github.com/paruff/uFawkesPipe/issues/274)) ([0e472e2](https://github.com/paruff/uFawkesPipe/commit/0e472e20518b397fe73714c6c0e058f5b475803f))
* **compose:** configurable host ports for Woodpecker and Portainer ([#253](https://github.com/paruff/uFawkesPipe/issues/253)) ([5223c85](https://github.com/paruff/uFawkesPipe/commit/5223c858ec2d0f99675ab83f56017c0ea54c4550))
* **generator:** cnb build publishes a real image; optional notify-obs stage ([#123](https://github.com/paruff/uFawkesPipe/issues/123)) ([#267](https://github.com/paruff/uFawkesPipe/issues/267)) ([cfbda5d](https://github.com/paruff/uFawkesPipe/commit/cfbda5d76dda37a9ec162edd2ed1968f86a41f3b))
* **pipeline:** build-image runs a real CNB build ([#122](https://github.com/paruff/uFawkesPipe/issues/122)) ([#246](https://github.com/paruff/uFawkesPipe/issues/246)) ([30a727c](https://github.com/paruff/uFawkesPipe/commit/30a727cfdf750ff4a88e6a7372dd1db2164efa93))
* **pipeline:** DORA emission and pipeline-contract accuracy ([#223](https://github.com/paruff/uFawkesPipe/issues/223)) ([#248](https://github.com/paruff/uFawkesPipe/issues/248)) ([97e5bcf](https://github.com/paruff/uFawkesPipe/commit/97e5bcfdd0618071b3ce97efe66a5ed55d4a1472))
* **runner:** host unit for the ufawkes-ci runner ([#223](https://github.com/paruff/uFawkesPipe/issues/223)) ([#250](https://github.com/paruff/uFawkesPipe/issues/250)) ([ad2ba4a](https://github.com/paruff/uFawkesPipe/commit/ad2ba4a81dbf919d459fe56b270c78579e3d2216))
* **runner:** optional override to join the Obs network ([#223](https://github.com/paruff/uFawkesPipe/issues/223)) ([#254](https://github.com/paruff/uFawkesPipe/issues/254)) ([4ed332b](https://github.com/paruff/uFawkesPipe/commit/4ed332b5f2881b69149897e4e460bf81c12c0895))
* **runner:** reach Docker through a filtering socket proxy ([#223](https://github.com/paruff/uFawkesPipe/issues/223)) ([#251](https://github.com/paruff/uFawkesPipe/issues/251)) ([ae83236](https://github.com/paruff/uFawkesPipe/commit/ae832363ac79caea2e60564dafda98bd471fd22d))


### Fixed

* **generator:** reference the dora api key secret only when opted in ([#123](https://github.com/paruff/uFawkesPipe/issues/123)) ([#272](https://github.com/paruff/uFawkesPipe/issues/272)) ([df67e08](https://github.com/paruff/uFawkesPipe/commit/df67e08e63cd3a408a358303195f10a81a12b2fc))
* **pipeline:** drop braces on shell variables, give pack a docker socket ([#123](https://github.com/paruff/uFawkesPipe/issues/123)) ([#275](https://github.com/paruff/uFawkesPipe/issues/275)) ([43221a6](https://github.com/paruff/uFawkesPipe/commit/43221a6a3efee7bd75a9545dd4e6fc9d132af852))
* **pipeline:** pin pack 0.40.11-base, the first image with CA certs ([#123](https://github.com/paruff/uFawkesPipe/issues/123)) ([#276](https://github.com/paruff/uFawkesPipe/issues/276)) ([03f33ff](https://github.com/paruff/uFawkesPipe/commit/03f33ff000917ea61dcee6dce8ac22cba75a3b8a))
* **pipeline:** run pack from its -base image so Woodpecker has /bin/sh ([#123](https://github.com/paruff/uFawkesPipe/issues/123)) ([#271](https://github.com/paruff/uFawkesPipe/issues/271)) ([303febe](https://github.com/paruff/uFawkesPipe/commit/303febe1138933170ccecf81bce28c1dd8d86490))
* **pipeline:** Woodpecker 3 when/status filters, cnb build only on main ([#123](https://github.com/paruff/uFawkesPipe/issues/123)) ([#270](https://github.com/paruff/uFawkesPipe/issues/270)) ([dfa9f57](https://github.com/paruff/uFawkesPipe/commit/dfa9f5707883195c835485d970d0c034bd694b37))


### Docs

* **adr:** ADR-006 build-image is a real CNB build ([#122](https://github.com/paruff/uFawkesPipe/issues/122)) ([#244](https://github.com/paruff/uFawkesPipe/issues/244)) ([536bc87](https://github.com/paruff/uFawkesPipe/commit/536bc87b3ef00dfe75e4da2b653977372ba901cc))
* build-image is no longer called a placeholder ([#120](https://github.com/paruff/uFawkesPipe/issues/120)) ([#262](https://github.com/paruff/uFawkesPipe/issues/262)) ([368302d](https://github.com/paruff/uFawkesPipe/commit/368302d87939f8be6a043a1e5676d294439837de))
* consolidate planning docs under docs/ai-sdlc/v2.0.0 ([#96](https://github.com/paruff/uFawkesPipe/issues/96)) ([#260](https://github.com/paruff/uFawkesPipe/issues/260)) ([b9f5496](https://github.com/paruff/uFawkesPipe/commit/b9f54962bc7c8cd1058bbb6bcc63b29b27491bf1))
* merge the security-plane quickstart into QUICKSTART.md ([#96](https://github.com/paruff/uFawkesPipe/issues/96)) ([#261](https://github.com/paruff/uFawkesPipe/issues/261)) ([7e664e3](https://github.com/paruff/uFawkesPipe/commit/7e664e37b0cc74e65c4a9f640cb23ac7ca335df0))
* **plan:** propose the NAS as the test and integration env ([#249](https://github.com/paruff/uFawkesPipe/issues/249)) ([b85c818](https://github.com/paruff/uFawkesPipe/commit/b85c81827466f41f7c6e4c8e45590f10bd63894c))
* **plan:** record the first NAS deploy and the real DORA run ([#223](https://github.com/paruff/uFawkesPipe/issues/223)) ([#255](https://github.com/paruff/uFawkesPipe/issues/255)) ([4a1a67d](https://github.com/paruff/uFawkesPipe/commit/4a1a67d5bc04d938f4bed73d52bbaab2fd7791d8))
* **plan:** record the real run of a generated pipeline against Obs v1.0.1 ([#123](https://github.com/paruff/uFawkesPipe/issues/123)) ([#279](https://github.com/paruff/uFawkesPipe/issues/279)) ([4f65d07](https://github.com/paruff/uFawkesPipe/commit/4f65d078e1d416af997338db30b1ff46b06dd980))
* **plan:** runbook to deploy Obs and Pipe on the NAS ([#223](https://github.com/paruff/uFawkesPipe/issues/223)) ([#252](https://github.com/paruff/uFawkesPipe/issues/252)) ([8842531](https://github.com/paruff/uFawkesPipe/commit/88425316813ab448f978d7517f759ce35eea6127))


### Chores

* **compose:** update woodpecker server and agent to v3.20.1 ([#277](https://github.com/paruff/uFawkesPipe/issues/277)) ([#278](https://github.com/paruff/uFawkesPipe/issues/278)) ([5b88322](https://github.com/paruff/uFawkesPipe/commit/5b88322135a6031c12a58b3ad76f6e258ea3b1a0))
* **devcontainer:** update fawkes-space to 2.2.0 ([#245](https://github.com/paruff/uFawkesPipe/issues/245)) ([d1e413a](https://github.com/paruff/uFawkesPipe/commit/d1e413a6c07f15a5434b704244fabc378277f712))
* **release:** cut v2.0.0 as the first stable release ([#120](https://github.com/paruff/uFawkesPipe/issues/120)) ([#263](https://github.com/paruff/uFawkesPipe/issues/263)) ([c3e1727](https://github.com/paruff/uFawkesPipe/commit/c3e1727392927d21c55b2944902b2072cbf7f5e5))

## [1.17.1-beta.1](https://github.com/paruff/uFawkesPipe/compare/v1.17.0-beta.1...v1.17.1-beta.1) (2026-11-17)


### Fixed

* **ci:** send a token in the DORA mirror test, note contract details ([#218](https://github.com/paruff/uFawkesPipe/issues/218)) ([#240](https://github.com/paruff/uFawkesPipe/issues/240)) ([ff4c142](https://github.com/paruff/uFawkesPipe/commit/ff4c14254e6a31889690320e92084d8394bec0e0))


### Docs

* **docs:** define the pipeline-trigger contract ([#217](https://github.com/paruff/uFawkesPipe/issues/217)) ([#238](https://github.com/paruff/uFawkesPipe/issues/238)) ([826eb09](https://github.com/paruff/uFawkesPipe/commit/826eb09ce2c78fb5f6d48b7cab24fb5f3d5fff7c))


### Chores

* **infra:** make validate run the hooks too ([#216](https://github.com/paruff/uFawkesPipe/issues/216)) ([#236](https://github.com/paruff/uFawkesPipe/issues/236)) ([649c226](https://github.com/paruff/uFawkesPipe/commit/649c2264b197de4821ce5bfe565673111f02b1f2))

## [1.17.0-beta.1](https://github.com/paruff/uFawkesPipe/compare/v1.16.0-beta.1...v1.17.0-beta.1) (2026-11-15)


### Added

* **ci-image:** add syft, conftest, cosign for supply-chain reusables ([#188](https://github.com/paruff/uFawkesPipe/issues/188)) ([040b9ce](https://github.com/paruff/uFawkesPipe/commit/040b9ce929498248eaee95d8d246ddddc7f3fb0a))
* **ci-image:** add the Terraform and Kubernetes tools fawkes needs ([#186](https://github.com/paruff/uFawkesPipe/issues/186)) ([2d68d1b](https://github.com/paruff/uFawkesPipe/commit/2d68d1b473d2bf957e8196c3434bab081cfb2059))
* **plugins:** port graphify and shift-left to OpenCode V2 ([#226](https://github.com/paruff/uFawkesPipe/issues/226)) ([9a71111](https://github.com/paruff/uFawkesPipe/commit/9a711116689320198ab3923bccd944e5a71a403e))


### Fixed

* **ci-image:** bump actions-runner, docker-cli and compose for fixed CVEs ([#197](https://github.com/paruff/uFawkesPipe/issues/197)) ([76568cd](https://github.com/paruff/uFawkesPipe/commit/76568cd81c9d586a61d1dd86ee72dddf1a111464))
* **ci-image:** bump certifi to 2026.10.19 for GHSA-6q48-6c7w-9gw2 ([#198](https://github.com/paruff/uFawkesPipe/issues/198)) ([1d5de8a](https://github.com/paruff/uFawkesPipe/commit/1d5de8a84bdb566ea1dda8493515cd3d0ac62d47))
* **ci:** notify-obs waits for sign-image; emitter posts to dora-api (AF-07 15) ([#231](https://github.com/paruff/uFawkesPipe/issues/231)) ([bac58a4](https://github.com/paruff/uFawkesPipe/commit/bac58a4d41a852510aef32aa7f2ea124173fddee))
* **ci:** pin cosign, sync schema, deploy-marker needs SHA (AF-08 13 14) ([#234](https://github.com/paruff/uFawkesPipe/issues/234)) ([ce28ad8](https://github.com/paruff/uFawkesPipe/commit/ce28ad8178f8b73eba30782a99027ccd0f21414b))
* **compose:** suite mode without uFawkesRes; retire the June v0.2 plan ([#210](https://github.com/paruff/uFawkesPipe/issues/210)) ([a5d143c](https://github.com/paruff/uFawkesPipe/commit/a5d143cdfb4da44d6cb4cf0d20d8d4601f1e4786))


### Docs

* **docs:** interfaces, pipeline invariants and make commands ([#219](https://github.com/paruff/uFawkesPipe/issues/219)) ([9bdc49d](https://github.com/paruff/uFawkesPipe/commit/9bdc49d4cc2ab53904a6713762e8903802bdbe59))
* **docs:** v2.0.0 spec adds DORA and pipeline-contract criteria ([#223](https://github.com/paruff/uFawkesPipe/issues/223)) ([#224](https://github.com/paruff/uFawkesPipe/issues/224)) ([bf4077f](https://github.com/paruff/uFawkesPipe/commit/bf4077f1483c37b5f6414e320da2ad8ae40d82b7))
* **readme:** cite research basis (paruff/uFawkes.dev[#65](https://github.com/paruff/uFawkesPipe/issues/65)) ([#190](https://github.com/paruff/uFawkesPipe/issues/190)) ([856d36a](https://github.com/paruff/uFawkesPipe/commit/856d36a4e333a05e20b8c5c7ca09e3f3246177f5))
* retire docs/product and the v0.2 docs/plan.md ([#207](https://github.com/paruff/uFawkesPipe/issues/207)) ([7741d12](https://github.com/paruff/uFawkesPipe/commit/7741d1255d8784c3c73ef1468e4478fee56de8cc))
* **review:** REVIEW.md and the Project 7 workflow ([#200](https://github.com/paruff/uFawkesPipe/issues/200)) ([6905653](https://github.com/paruff/uFawkesPipe/commit/69056534c9bf006f19f61a6726a4a6b1bf2c5cbf))


### Chores

* **ci-image:** build ufawkes-ci on fawkes-core 2.2.0 ([#196](https://github.com/paruff/uFawkesPipe/issues/196)) ([6dfccae](https://github.com/paruff/uFawkesPipe/commit/6dfccae0ec8617c65a8b11eef74ac25a5db5e284))
* **deps:** bump actions/setup-node from 7.0.0 to 7.1.0 ([#192](https://github.com/paruff/uFawkesPipe/issues/192)) ([e703fdd](https://github.com/paruff/uFawkesPipe/commit/e703fddafd146a9b19e024d61253d0af190ab61c))
* **deps:** bump actions/setup-python from 7.0.0 to 7.1.0 ([#203](https://github.com/paruff/uFawkesPipe/issues/203)) ([20a07b3](https://github.com/paruff/uFawkesPipe/commit/20a07b3264f062607202413211ae2fd83101958d))
* **deps:** bump actions/upload-artifact from 7.0.1 to 7.0.2 ([#191](https://github.com/paruff/uFawkesPipe/issues/191)) ([fb125b7](https://github.com/paruff/uFawkesPipe/commit/fb125b7d5e5b418928af2d7d40b4c1eb7a7eecd1))
* **deps:** bump docker/login-action from 4.6.0 to 4.7.0 ([#201](https://github.com/paruff/uFawkesPipe/issues/201)) ([a4ca607](https://github.com/paruff/uFawkesPipe/commit/a4ca607866500e6a84771ee13ab25e023da769ec))
* **deps:** bump docker/login-action from 4.7.0 to 4.8.0 ([#213](https://github.com/paruff/uFawkesPipe/issues/213)) ([9e14315](https://github.com/paruff/uFawkesPipe/commit/9e14315639c3ed8f946b59fb5046b0d99de82f69))
* **deps:** bump github/codeql-action/upload-sarif ([#194](https://github.com/paruff/uFawkesPipe/issues/194)) ([7873457](https://github.com/paruff/uFawkesPipe/commit/787345713985224b57205141fd00fa6cf6b13be2))
* **deps:** bump github/codeql-action/upload-sarif ([#199](https://github.com/paruff/uFawkesPipe/issues/199)) ([53cb24a](https://github.com/paruff/uFawkesPipe/commit/53cb24a1bc4a49be216671442671a3ffa7d932ae))
* **deps:** bump github/codeql-action/upload-sarif ([#204](https://github.com/paruff/uFawkesPipe/issues/204)) ([7ab21af](https://github.com/paruff/uFawkesPipe/commit/7ab21af47465da8312b2f3e387ab29d62d6c7390))
* **deps:** bump github/codeql-action/upload-sarif ([#211](https://github.com/paruff/uFawkesPipe/issues/211)) ([0209073](https://github.com/paruff/uFawkesPipe/commit/020907350746b6ad647362fcd9919cacc75a5de8))
* **deps:** bump golangci/golangci-lint-action ([#206](https://github.com/paruff/uFawkesPipe/issues/206)) ([f4823ee](https://github.com/paruff/uFawkesPipe/commit/f4823ee538c0900ca0f731f910f2f45b9338d225))
* **deps:** bump golangci/golangci-lint-action ([#215](https://github.com/paruff/uFawkesPipe/issues/215)) ([a76a1f0](https://github.com/paruff/uFawkesPipe/commit/a76a1f0e86ecc21c54a751ff0d0e228324eb025a))
* **deps:** bump sigstore/cosign-installer from 4.1.2 to 4.1.3 ([#214](https://github.com/paruff/uFawkesPipe/issues/214)) ([2ad766b](https://github.com/paruff/uFawkesPipe/commit/2ad766b7ff2c09ecc3d25cd7a38436311e5a6b16))
* **deps:** bump trufflesecurity/trufflehog from 3.98.0 to 3.99.2 ([#193](https://github.com/paruff/uFawkesPipe/issues/193)) ([3759b8e](https://github.com/paruff/uFawkesPipe/commit/3759b8eb3219decc22ac013c8926f120c6e0d4fb))
* **deps:** bump trufflesecurity/trufflehog from 3.99.2 to 3.99.7 ([#202](https://github.com/paruff/uFawkesPipe/issues/202)) ([7e0dbad](https://github.com/paruff/uFawkesPipe/commit/7e0dbade6308e8c06a992f41569d478f7a4d5f12))
* **deps:** bump trufflesecurity/trufflehog from 3.99.7 to 3.99.8 ([#212](https://github.com/paruff/uFawkesPipe/issues/212)) ([bbf3e0f](https://github.com/paruff/uFawkesPipe/commit/bbf3e0f69f820a3984a34fadf23dc47446e3cfef))
* **infra:** adopt the OpenCode shift-left plugin ([#153](https://github.com/paruff/uFawkesPipe/issues/153)) ([#189](https://github.com/paruff/uFawkesPipe/issues/189)) ([a4079d9](https://github.com/paruff/uFawkesPipe/commit/a4079d905cbe12a5612a245ad9bd2eb90de04842))

## [1.16.0-beta.1](https://github.com/paruff/uFawkesPipe/compare/v1.15.1-beta.1...v1.16.0-beta.1) (2026-10-12)


### Added

* **ci:** scan container images in reusable-security-scanning ([#184](https://github.com/paruff/uFawkesPipe/issues/184)) ([9903ac7](https://github.com/paruff/uFawkesPipe/commit/9903ac7f5c6685bd10ea763ae98645aa0d3409d9))


### Fixed

* **ci-image:** stop find|grep -q failing the build under pipefail ([#182](https://github.com/paruff/uFawkesPipe/issues/182)) ([9b2c25d](https://github.com/paruff/uFawkesPipe/commit/9b2c25d3a49e6b514a991e3f61887759b7a61548))

## [1.15.1-beta.1](https://github.com/paruff/uFawkesPipe/compare/v1.15.0-beta.1...v1.15.1-beta.1) (2026-10-12)


### Chores

* **ci:** call the released reusables at v1.15.0-beta.1 ([#181](https://github.com/paruff/uFawkesPipe/issues/181)) ([#181](https://github.com/paruff/uFawkesPipe/issues/181)) ([110a55d](https://github.com/paruff/uFawkesPipe/commit/110a55d0b8bcc617228e0458344269f1a49203d5))

## [1.15.0-beta.1](https://github.com/paruff/uFawkesPipe/compare/v1.14.0-beta.1...v1.15.0-beta.1) (2026-10-12)


### Added

* **ci-image:** record the fawkes-core digest; add pipe-ci release-match ([#178](https://github.com/paruff/uFawkesPipe/issues/178)) ([1d6309b](https://github.com/paruff/uFawkesPipe/commit/1d6309b0ce23f4a61e550a8bb81f626a3b19cf78))
* **ci:** check CI image and devcontainer are from one release ([#180](https://github.com/paruff/uFawkesPipe/issues/180)) ([cc2c171](https://github.com/paruff/uFawkesPipe/commit/cc2c171f2db533ece05355ce586f85040e302cbc))
* **ci:** run pre-flight's hook stages in the digest-pinned CI image ([#176](https://github.com/paruff/uFawkesPipe/issues/176)) ([f2ccc88](https://github.com/paruff/uFawkesPipe/commit/f2ccc88f5c715259259bce7e67c1c4040e3924c3))


### Docs

* **ci:** the released reusables' contract; scripts/suite-bump.sh ([#179](https://github.com/paruff/uFawkesPipe/issues/179)) ([b78bd82](https://github.com/paruff/uFawkesPipe/commit/b78bd824a80df470042d1ffbf33a595ae1ee43bf))

## [1.14.0-beta.1](https://github.com/paruff/uFawkesPipe/compare/v1.13.1-beta.1...v1.14.0-beta.1) (2026-10-12)


### Added

* **ci-image:** ufawkes-ci image with verified fetch, semgrep, runner and pipe-ci (PR A of [#166](https://github.com/paruff/uFawkesPipe/issues/166)) ([#170](https://github.com/paruff/uFawkesPipe/issues/170)) ([bcb03f4](https://github.com/paruff/uFawkesPipe/commit/bcb03f4a358dceacf17a26fb37945ff753b47aa1))
* **ci:** dispatch-gated runner input for reusable pre-flight ([#171](https://github.com/paruff/uFawkesPipe/issues/171)) ([ea5ef23](https://github.com/paruff/uFawkesPipe/commit/ea5ef232e49dc1667142400326a473f1e32e743c))
* **ci:** publish ufawkes-ci image with signing and gates ([#172](https://github.com/paruff/uFawkesPipe/issues/172)) ([b47e8b0](https://github.com/paruff/uFawkesPipe/commit/b47e8b017266932a529cdbcaf6892b02cd86dbb6))


### Fixed

* **ci-image:** gate what the image adds, report fawkes-core's findings ([#175](https://github.com/paruff/uFawkesPipe/issues/175)) ([634c8ad](https://github.com/paruff/uFawkesPipe/commit/634c8add503be11a16c9ebef856496aa604e8d2a))
* **ci:** stop the nim-proxy with docker rm -f instead of || true ([#180](https://github.com/paruff/uFawkesPipe/issues/180)) ([#168](https://github.com/paruff/uFawkesPipe/issues/168)) ([bd29634](https://github.com/paruff/uFawkesPipe/commit/bd29634985cbd78128cc80ce2e75819218e807fe))


### Chores

* **deps:** bump trufflesecurity/trufflehog from 3.97.9 to 3.98.0 ([#174](https://github.com/paruff/uFawkesPipe/issues/174)) ([129c58a](https://github.com/paruff/uFawkesPipe/commit/129c58ace20e8b1061ed41327f231dd441978191))

## [1.13.1-beta.1](https://github.com/paruff/uFawkesPipe/compare/v1.13.0-beta.1...v1.13.1-beta.1) (2026-10-10)


### Fixed

* **ci:** remove silent passes from the security and coverage gates ([#180](https://github.com/paruff/uFawkesPipe/issues/180)) ([#167](https://github.com/paruff/uFawkesPipe/issues/167)) ([c9c7b3b](https://github.com/paruff/uFawkesPipe/commit/c9c7b3bf9fc10e059a2ed66a31d573ef6e62d1b0))
* **templates:** repair issue-form schema and PR gate commands ([#164](https://github.com/paruff/uFawkesPipe/issues/164)) ([8c8595a](https://github.com/paruff/uFawkesPipe/commit/8c8595a9e3a220cb7b03b639423d07ff67c3345b))


### Docs

* **issue-templates:** add bug_report, feature, security templates ([#161](https://github.com/paruff/uFawkesPipe/issues/161)) ([aafadf4](https://github.com/paruff/uFawkesPipe/commit/aafadf41da9fc65317244d5bc267e87d37a610a3))
* **pr-template:** add standardized PR template ([#160](https://github.com/paruff/uFawkesPipe/issues/160)) ([0e0f21a](https://github.com/paruff/uFawkesPipe/commit/0e0f21a26b1a0d5e68cc00ab25efdfc7b782e0a7))


### Chores

* **templates:** drop dangling label references from issue templates ([#163](https://github.com/paruff/uFawkesPipe/issues/163)) ([88c908a](https://github.com/paruff/uFawkesPipe/commit/88c908aba37caef2feff0317b45f411ae1fe9870))

## [1.13.0-beta.1](https://github.com/paruff/uFawkesPipe/compare/v1.12.0-beta.1...v1.13.0-beta.1) (2026-10-07)


### Added

* **shift-left:** keep Pipe's own clones in step with its hook config ([#157](https://github.com/paruff/uFawkesPipe/issues/157)) ([ca66c85](https://github.com/paruff/uFawkesPipe/commit/ca66c850563af9da2b83f3c869b305cc8c504d1e))

## [1.12.0-beta.1](https://github.com/paruff/uFawkesPipe/compare/v1.11.1-beta.1...v1.12.0-beta.1) (2026-10-07)


### Added

* **shift-left:** doctor D7 and the OpenCode plugin ([#149](https://github.com/paruff/uFawkesPipe/issues/149)) ([09ba84f](https://github.com/paruff/uFawkesPipe/commit/09ba84f84ef8cd4fae0f4646e81b87b5ccdfe2cf))
* **shift-left:** lint Pipe's own workflows and config schemas ([#151](https://github.com/paruff/uFawkesPipe/issues/151)) ([46d5e41](https://github.com/paruff/uFawkesPipe/commit/46d5e419cdd99d80ad002024fec8c31efbfde674))
* **shift-left:** reinstall git hooks when the hook config adds a stage ([#154](https://github.com/paruff/uFawkesPipe/issues/154)) ([312fa48](https://github.com/paruff/uFawkesPipe/commit/312fa4870b698081fb5d4bd96c48e91be04faf74))
* **types:** type-check Pipe's Python script and OpenCode plugin ([#153](https://github.com/paruff/uFawkesPipe/issues/153)) ([80d4f36](https://github.com/paruff/uFawkesPipe/commit/80d4f366cec3afe5e90e3d731f8dc9de37f93cad))


### Docs

* **ci-runner-image:** add ufawkes-ci implementation plan ([#156](https://github.com/paruff/uFawkesPipe/issues/156)) ([ef719be](https://github.com/paruff/uFawkesPipe/commit/ef719bedd0b9ebc8ae5dfc942e6ace89691b2b7a))
* **ci-runner-image:** add ufawkes-ci runner image spec ([#146](https://github.com/paruff/uFawkesPipe/issues/146)) ([3033420](https://github.com/paruff/uFawkesPipe/commit/3033420852f2c51336df8e5109ebd0fa86d5f4cf))
* **ci-runner-image:** resolve OQ1 - bake semgrep in the CI layer ([#148](https://github.com/paruff/uFawkesPipe/issues/148)) ([2a62c5c](https://github.com/paruff/uFawkesPipe/commit/2a62c5c27295ab5158fafde01ac7c9612e3009a0))

## [1.11.1-beta.1](https://github.com/paruff/uFawkesPipe/compare/v1.11.0-beta.1...v1.11.1-beta.1) (2026-10-04)


### Fixed

* **shift-left:** parity counts a single-hook CI run for that hook only (P6) ([#143](https://github.com/paruff/uFawkesPipe/issues/143)) ([9732fe1](https://github.com/paruff/uFawkesPipe/commit/9732fe18d211cbbe3a15f2e649adbeef175edd99))

## [1.11.0-beta.1](https://github.com/paruff/uFawkesPipe/compare/v1.10.0-beta.1...v1.11.0-beta.1) (2026-10-04)


### Added

* **shift-left:** uFawkesPipe runs its own shift-left hooks (P5a) ([#142](https://github.com/paruff/uFawkesPipe/issues/142)) ([acc95ef](https://github.com/paruff/uFawkesPipe/commit/acc95eff323748cef9ae18451d17b814d36132c4))


### Fixed

* **ci:** clear what Pipe's first SAST and pin checks find (P5b) ([#140](https://github.com/paruff/uFawkesPipe/issues/140)) ([64a8ca1](https://github.com/paruff/uFawkesPipe/commit/64a8ca180d75f9377d52e4917b4f9f5dae952f26))

## [1.10.0-beta.1](https://github.com/paruff/uFawkesPipe/compare/v1.9.0-beta.1...v1.10.0-beta.1) (2026-10-04)


### Added

* **shift-left:** the semgrep hook, pinned and pip-installable (P3) ([#136](https://github.com/paruff/uFawkesPipe/issues/136)) ([483697a](https://github.com/paruff/uFawkesPipe/commit/483697a1ae0ce4fd191c088b64e8d924967e8162))


### Fixed

* **shift-left:** stop git maintenance racing the doctor tests' copies ([#139](https://github.com/paruff/uFawkesPipe/issues/139)) ([8c2631f](https://github.com/paruff/uFawkesPipe/commit/8c2631f943b996b8f3daf186fa48bc85833e536c))

## [1.9.0-beta.1](https://github.com/paruff/uFawkesPipe/compare/v1.8.3-beta.1...v1.9.0-beta.1) (2026-10-04)


### Added

* **shift-left:** publish the suite's shift-left hooks and consumer shim (P1) ([#132](https://github.com/paruff/uFawkesPipe/issues/132)) ([9214b4d](https://github.com/paruff/uFawkesPipe/commit/9214b4da2060d5c1f6e0ba5388c4f2beb036b92f))
* **shift-left:** the agent gate, hooks before an agent stops (P2a) ([#134](https://github.com/paruff/uFawkesPipe/issues/134)) ([4660c24](https://github.com/paruff/uFawkesPipe/commit/4660c242f2a5b1ff417e79af27fbb07dcce34a83))
* **shift-left:** the doctor, know when checks aren't running (P2b) ([#135](https://github.com/paruff/uFawkesPipe/issues/135)) ([9943655](https://github.com/paruff/uFawkesPipe/commit/994365529015586565b8581ca4f40e929fa0ef2d))

## [1.8.3-beta.1](https://github.com/paruff/uFawkesPipe/compare/v1.8.2-beta.1...v1.8.3-beta.1) (2026-10-03)


### Chores

* **devcontainer:** declare hostRequirements (2 CPUs, 4 GB) ([#130](https://github.com/paruff/uFawkesPipe/issues/130)) ([b1b0446](https://github.com/paruff/uFawkesPipe/commit/b1b044639f768a8cd7b97e796c8c39d39f32c867))

## [1.8.2-beta.1](https://github.com/paruff/uFawkesPipe/compare/v1.8.1-beta.1...v1.8.2-beta.1) (2026-10-03)


### Chores

* **devcontainer:** use the shared fawkes-space CDE (2.0.0-rc.1) ([#127](https://github.com/paruff/uFawkesPipe/issues/127)) ([79d14af](https://github.com/paruff/uFawkesPipe/commit/79d14afd465c18afd7f1516a7c64ba051812c71b))

## [1.8.1-beta.1](https://github.com/paruff/uFawkesPipe/compare/v1.8.0-beta.1...v1.8.1-beta.1) (2026-10-03)


### Docs

* **design:** point to the suite design reference ([#124](https://github.com/paruff/uFawkesPipe/issues/124)) ([588489a](https://github.com/paruff/uFawkesPipe/commit/588489afa22cb322dba2fafad437609c5598715b))
* stop naming retired planes and Jenkins as current in the README ([#116](https://github.com/paruff/uFawkesPipe/issues/116)) ([5081ba0](https://github.com/paruff/uFawkesPipe/commit/5081ba0d7d876deb1101634cc2dbb348fbec81ea))

## [1.8.0-beta.1](https://github.com/paruff/uFawkesPipe/compare/v1.7.4-beta.1...v1.8.0-beta.1) (2026-10-02)


### Added

* **ci:** unified pre-commit, unit-test suites, ruff config, harness parity ([#104](https://github.com/paruff/uFawkesPipe/issues/104)) ([a4a8b37](https://github.com/paruff/uFawkesPipe/commit/a4a8b3710d25acffb90585e6436b2d4dd1aa9ddf))
* **devcontainer:** use unified GHCR image ghcr.io/paruff/ufawkesai-devcontainer:latest ([#106](https://github.com/paruff/uFawkesPipe/issues/106)) ([7167fbc](https://github.com/paruff/uFawkesPipe/commit/7167fbcaaaefd8724f55eeb4ce2110e986dab203))


### Fixed

* **ci:** check only pushed commits in the push-time format check ([#109](https://github.com/paruff/uFawkesPipe/issues/109)) ([336143e](https://github.com/paruff/uFawkesPipe/commit/336143e97b29ed56a7d272508e0c28232a6406df))
* **ci:** main-ci-guard skips cancelled/skipped runs on main ([#107](https://github.com/paruff/uFawkesPipe/issues/107)) ([b71b8da](https://github.com/paruff/uFawkesPipe/commit/b71b8da36353bf4de534ce2e8bf7709e39c22c96))


### Chores

* **agents:** use the shared uFawkesAI agents instead of local copies ([#108](https://github.com/paruff/uFawkesPipe/issues/108)) ([4f892f2](https://github.com/paruff/uFawkesPipe/commit/4f892f2b817bd22989812725681df7e7d5eae6d3))

## [1.7.4-beta.1](https://github.com/paruff/uFawkesPipe/compare/v1.7.3-beta.1...v1.7.4-beta.1) (2026-09-28)


### Fixed

* **suite:** sync 4 agents, hooks, model routing from uFawkesAI template ([#102](https://github.com/paruff/uFawkesPipe/issues/102)) ([d8f2031](https://github.com/paruff/uFawkesPipe/commit/d8f203188d4d644136fd557c7f9231fd028d49e0))

## [1.7.3-beta.1](https://github.com/paruff/uFawkesPipe/compare/v1.7.2-beta.1...v1.7.3-beta.1) (2026-09-28)


### Docs

* finish uFawkesRes/fawkes corrections in README and AGENTS.md ([#100](https://github.com/paruff/uFawkesPipe/issues/100)) ([2c5ee29](https://github.com/paruff/uFawkesPipe/commit/2c5ee292d153ee751adb5709f31187c0a8769df2)), closes [#97](https://github.com/paruff/uFawkesPipe/issues/97)

## [1.7.2-beta.1](https://github.com/paruff/uFawkesPipe/compare/v1.7.1-beta.1...v1.7.2-beta.1) (2026-09-27)


### Docs

* add INTENT.md; mark suite mode's uFawkesRes dependency unsupported ([#98](https://github.com/paruff/uFawkesPipe/issues/98)) ([a6a6a9b](https://github.com/paruff/uFawkesPipe/commit/a6a6a9ba97387771a1b91b1bbd2e7eecf8f4e7ef)), closes [#96](https://github.com/paruff/uFawkesPipe/issues/96)


### Chores

* **deps:** bump trufflesecurity/trufflehog from 3.97.4 to 3.97.6 ([#95](https://github.com/paruff/uFawkesPipe/issues/95)) ([00780ce](https://github.com/paruff/uFawkesPipe/commit/00780ce7b81c44c6379deacc8a8a7cd7b09eb29d))

## [1.7.1-beta.1](https://github.com/paruff/uFawkesPipe/compare/v1.7.0-beta.1...v1.7.1-beta.1) (2026-09-19)


### Chores

* stop tracking graphify-out/ ([#93](https://github.com/paruff/uFawkesPipe/issues/93)) ([554a16d](https://github.com/paruff/uFawkesPipe/commit/554a16d54ebbba747c111af8371ce60122e828ac))

## [1.7.0-beta.1](https://github.com/paruff/uFawkesPipe/compare/v1.6.0-beta.1...v1.7.0-beta.1) (2026-09-19)


### Added

* **woodpecker:** persistent Maven cache for the CI agent ([#91](https://github.com/paruff/uFawkesPipe/issues/91)) ([13cf78b](https://github.com/paruff/uFawkesPipe/commit/13cf78baecd8ed11d70203ac07261ef15a847e1d))


### Fixed

* **generator:** Java 21 test image + consistent build image reference ([#90](https://github.com/paruff/uFawkesPipe/issues/90)) ([0271408](https://github.com/paruff/uFawkesPipe/commit/0271408620337cc9cc5ba28ed6d3ea298e7ced21))

## [1.6.0-beta.1](https://github.com/paruff/uFawkesPipe/compare/v1.5.0-beta.1...v1.6.0-beta.1) (2026-09-18)


### Added

* **observability:** wire OTEL, Alloy logs, DefectDojo ingestion ([#88](https://github.com/paruff/uFawkesPipe/issues/88)) ([51537bd](https://github.com/paruff/uFawkesPipe/commit/51537bda6240a8872cf4ebb2c16ee4fd9677ec55))

## [1.5.0-beta.1](https://github.com/paruff/uFawkesPipe/compare/v1.4.0-beta.1...v1.5.0-beta.1) (2026-09-16)


### Added

* **security:** add deploy stage + bootstrap-secrets + Bandit/DAST + ShellCheck fixes ([#86](https://github.com/paruff/uFawkesPipe/issues/86)) ([33f8d98](https://github.com/paruff/uFawkesPipe/commit/33f8d980348a29da174c93172485dc0f3cff38e0))

## [1.4.0-beta.1](https://github.com/paruff/uFawkesPipe/compare/v1.3.0-beta.1...v1.4.0-beta.1) (2026-09-15)


### Added

* **ci:** add release-please, pin opencode-ai off [@latest](https://github.com/latest) ([#78](https://github.com/paruff/uFawkesPipe/issues/78)) ([b3c504f](https://github.com/paruff/uFawkesPipe/commit/b3c504fd90454821e02138242deaeeb5425ba12e))
* **docs:** host shared DORA event contracts, sourced from uFawkesObs ([#69](https://github.com/paruff/uFawkesPipe/issues/69)) ([d399061](https://github.com/paruff/uFawkesPipe/commit/d39906149a9971c89e6da4b083c2ca827d7c9051))
* **planning:** add 4-tier planning cascade (VISION, MILESTONES, EXECUTION_QUEUE, plan-for-the-day) ([#82](https://github.com/paruff/uFawkesPipe/issues/82)) ([76e5457](https://github.com/paruff/uFawkesPipe/commit/76e5457895903cb8e49dbb56f4d8675b3c09d964))
* **security:** add Bandit SAST and ZAP DAST to pipeline contract ([#84](https://github.com/paruff/uFawkesPipe/issues/84)) ([4b96cba](https://github.com/paruff/uFawkesPipe/commit/4b96cba098b3613496da230336e771e228459d48))


### Fixed

* **ci:** allow external_directory writes for opencode ([#73](https://github.com/paruff/uFawkesPipe/issues/73)) ([32326eb](https://github.com/paruff/uFawkesPipe/commit/32326eb059dac2c0431853cb8cc0619986082037))
* **dora:** send deployment events to uFawkesObs REST /event endpoint ([#70](https://github.com/paruff/uFawkesPipe/issues/70)) ([9a9b8b8](https://github.com/paruff/uFawkesPipe/commit/9a9b8b8e2fdb3423ecb8fc1dd1b8e9c9465e2298))


### Docs

* document never-swallow-exceptions principle in coding standards ([#72](https://github.com/paruff/uFawkesPipe/issues/72)) ([6fc8ab0](https://github.com/paruff/uFawkesPipe/commit/6fc8ab0109663f55b21ecbf849902a0e6ca427dc))
* **dora:** document OTLP telemetry contract, add commit-format guidance ([#71](https://github.com/paruff/uFawkesPipe/issues/71)) ([7f5a090](https://github.com/paruff/uFawkesPipe/commit/7f5a09052360b0579646dbc63d5aca59aefe386e))


### Chores

* **deps:** bump actions/checkout from 4 to 7 ([#74](https://github.com/paruff/uFawkesPipe/issues/74)) ([4c9e618](https://github.com/paruff/uFawkesPipe/commit/4c9e618ded73c57fbe4d7e3c4fa0c71ffacb59b9))
* **deps:** bump actions/setup-node from 4 to 7 ([#75](https://github.com/paruff/uFawkesPipe/issues/75)) ([62fcf53](https://github.com/paruff/uFawkesPipe/commit/62fcf531a21a22c91d9bc68244d52fcdaad59a37))
* **deps:** bump googleapis/release-please-action from 4.4.1 to 5.0.0 ([#80](https://github.com/paruff/uFawkesPipe/issues/80)) ([84c647d](https://github.com/paruff/uFawkesPipe/commit/84c647d29ac45f539f17d16150eb3b1f829bd129))
* **deps:** bump hadolint/hadolint-action from 3.4.0 to 3.5.0 ([#77](https://github.com/paruff/uFawkesPipe/issues/77)) ([2a2e153](https://github.com/paruff/uFawkesPipe/commit/2a2e1534d1136cc13c0573657e484b9ba08a0dbf))
* **deps:** bump trufflesecurity/trufflehog from 3.97.0 to 3.97.1 ([#76](https://github.com/paruff/uFawkesPipe/issues/76)) ([fe0fcad](https://github.com/paruff/uFawkesPipe/commit/fe0fcad085ad19c1e50f3bacd2f3cddccb33169e))
* **deps:** bump trufflesecurity/trufflehog from 3.97.1 to 3.97.4 ([#81](https://github.com/paruff/uFawkesPipe/issues/81)) ([ccad93c](https://github.com/paruff/uFawkesPipe/commit/ccad93c72512713761637eeaf0553556f0a6c051))

## [1.3.0-beta.1] - 2026-08-10

### Added

- `.fawkespipe.yml` → `.woodpecker.yml` pipeline contract generator (`make generate-pipeline` / `make check-pipeline`), resolving beta blocker B-1 (PIPE-009, #64)
- GitOps lifecycle gates (#55)
- Pre-commit hook validation for conventional commits
- Pre-push hook running all pre-commit checks
- `make validate-agents` target for agent/skill validation
- `make fix-and-commit` target for automated formatting + commit
- GitHub Actions issue templates (bug_report, feature_request)
- METRICS.md documentation for DORA metrics collection
- `docs/BETA_RELEASE_PLAN.md` beta-readiness audit and action plan (#63)

### Changed

- Migrated remaining agent/skill definitions and scripts from Jenkins to Woodpecker CI (#60)
- Updated observability-agent for OTEL/DORA integration with uFawkesObs
- Updated pipeline-library-agent for Woodpecker pipeline definitions
- Updated security-agent for Woodpecker secret handling
- Updated smoke-test-agent for Woodpecker health endpoints
- Updated workflow-agent for GitHub Actions standards
- Updated pipeline-contract skill for Woodpecker config loading

### Removed

- Legacy `shared/vars/*.groovy` Jenkins shared library files
- Legacy `jenkins/` directory (JCasC, plugin lists, seed jobs)
- Legacy `docker-compose.yml` (Jenkins-based stack)
- Legacy `k8s/` manifests (Jenkins-based, superseded by `compose.yaml` + `.woodpecker.yml`)

### Fixed

- Pre-push hook argument handling (`pass_filenames: false`)
- Agent/skill validation warnings (applies globs, context references)
- Preflight job no longer fails when the PR-size comment lacks `issues:write` permission (#59)

## [1.2.0] - 2026-07-18

### Added

- `policy-check` pipeline step for Rego policy validation (#49)
- `generate-sbom` and `sign-image` supply-chain pipeline steps (#48)
- `make health` / `make health-suite` targets for container health status (#44)
- `reusable-main-ci-guard` and `reusable-rollback` GitHub Actions workflows (#54)

### Changed

- `allow-latest` input added for documented `:latest` image-tag exceptions (#43)

## [1.1.1] - 2026-07-02

### Added

- Automated golden-path acceptance test suite, AC-01–AC-14 (#42)
- `validate-agents` Woodpecker CI step (PIPE-008, #41)
- Staged pipeline restructure with consolidated test suites (WP-009, #37)
- `notify-obs` deployment event step (WP-006, #34)
- `upload-defectdojo` telemetry collector step (WP-005, #33)
- `vuln-scan-fs` / `vuln-scan-image` Trivy steps (WP-004, #31)
- `secrets-scan` (Gitleaks) hard-gate step (WP-003, #27)
- `fawkes-net` external network for suite mode (WP-002, #25)
- `ARCHITECTURE.md`, `KNOWN_LIMITATIONS.md`, `GOLDEN_PATH.md`, `MODEL_POLICY.md`, plus suite-mode compose (#24)
- uFawkesPipe v0.2 specification document (#23)

### Changed

- Agents/skills migrated from Jenkins to Woodpecker CI, plus Score integration (#30)
- README and `QUICKSTART.md` updated for the v0.2 Woodpecker CI stack (#35, #36)

### Fixed

- Pre-push guardrail added; pre-commit runs read-only in CI; flaky SBOM pre-check removed (#28, #29, #32)

## [1.1.0] - 2026-06-27

### Fixed

- Coverage-threshold enforcement and e2e test defaults added (#21)

## [1.0.0] - 2026-06-27

### Added

- GitHub Actions CI workflow for the repo itself (DY-002)

### Changed

- Renamed `deliveryd` → `uFawkesPipe` across identity, metadata, platform config, and K8s manifests
- Renamed pipeline contract file `.deliveryd.yml` → `.fawkespipe.yml`

### Fixed

- CI workflow failures, yamllint failures, invalid shellcheck action, Node.js 24 deprecation warning

## [0.3.0] - 2026-06-30

### Added

- Gitleaks secret scanning as hard gate in CI
- Woodpecker CI pipeline (`.woodpecker.yml`)
- Structured JSON logging for all pipeline steps
- DORA deployment event emission (`notify-obs` step)
- Suite mode with uFawkesRes + uFawkesObs integration
- SonarQube SAST integration
- Trivy vulnerability scanning (filesystem + image)
- OWASP Dependency-Check integration

### Changed

- CI/CD engine migrated from Jenkins to Woodpecker
- Pipeline contract renamed from `.deliveryd.yml` to `.fawkespipe.yml`
- Builder images updated to Paketo Buildpacks base
- Service labels standardized: `plane=ufawkespipe`, `managed-by=fawkes`

### Deprecated

- `.deliveryd.yml` contract filename (use `.fawkespipe.yml`)
- Jenkins-based pipeline definitions

## [0.2.0] - 2026-06-15

### Added

- Suite mode compose files (`compose.suite.yaml`)
- External network `fawkes-backbone-net` for uFawkesRes integration
- OTEL Collector integration for uFawkesObs
- Valkey cache service
- Authelia SSO integration
- Traefik ingress for suite mode

### Changed

- Architecture documentation updated
- Known limitations documented
- Golden path workflow documented

## [0.1.0] - 2026-06-01

### Added

- Initial uFawkesPipe release
- Jenkins-based CI/CD stack
- Pipeline contract specification
- Shared Groovy pipeline library
- Buildpack language packs (Java, Python, Node.js, Go)
- Docker Compose standalone deployment
- Basic security scanning (Trivy, Gitleaks)
