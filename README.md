# qnap-armv7-qts

QNAP の QTS を Alpine Linux の土台で動かす firmware のうち、ARMv7 (Annapurna Alpine) の機種の分。
系統の名前は Alpine の architecture の名前に合わせている。

どの系統にも使う物 (gcompat と musl へのパッチ、Alpine のプログラムを入れる
スクリプト、試験) は qts-alpine に置く。ここに置くのは、この系統だけの物
(機種ごとの設定、カーネル、起動の手順、試験の結果) に限る。

QNAP の file、できたイメージ、鍵は入れない。

## 対象

- TS-131K、TS-231K、TS-431K (QTS 5.2)
- TS-131P、TS-231P、TS-431P (QTS 5.2、同じ firmware の file)

これから始める。カーネルと rootfs は全機種で共通で、機種の違いは u-boot に付いた
device tree に在る。u-boot には触らない。
