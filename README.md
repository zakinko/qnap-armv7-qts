# qnap-armv7-qts

QTS with Alpine Linux (musl) in place of its base system, for QNAP models with
an ARMv7 CPU (Annapurna Alpine). It is not a QNAP product, and QNAP has nothing to do with it.
The architectures are named as Alpine names them.

This is work in progress. There is nothing to install yet.

What all architectures share (the patches for musl and gcompat, the scripts that
put the image together, the tests) is in
[qts-alpine-ci](https://github.com/zakinko/qts-alpine-ci). This repository is for
what only these models need.

No file of QNAP, no image and no key is in here. The tests download the official
firmware from QNAP and throw it away after the run.

## Models

| Model | QTS | What the test does |
|---|---|---|
| TS-131K, TS-231K, TS-431K | 5.2 | build, first setup, update, https, SMB, NFS, signatures, LDAP, second start; not passed yet |
| TS-131P, TS-231P, TS-431P | 5.2 | opens the firmware and checks its sums, no more yet |

They share one firmware file of QNAP. GitHub has no machine with this CPU for
it, so QEMU emulates one, and a run takes hours.

The tests run after a change, and once a week with the newest firmware and the
newest packages of Alpine.

## Licence

BSD, see [LICENSE](LICENSE).
