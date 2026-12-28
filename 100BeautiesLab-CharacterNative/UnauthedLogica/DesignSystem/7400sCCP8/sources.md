# 番号と根拠の索引

[設計方針](README.md) ・ [機体別設計](concepts.md) ・ [比較画面](index.html)

7400SeriesProcessor `77c347b` の `hw/cards/<カード名>/card.json` の部品番号と実型番、`hw/system.json` のローダ側ブロックを併記。TI資料欄は `hw/pinspec/74x<番号>.json` の照合記録。表にリンクのある7種は対応するpinspecがないため、TIの同番号品で機能とDIPピン数を参照した。ローダの実型番や全ピン配線は未確定。760はTI SDAS141Aの端子表とrsel U4の8本に従う。

既存の寸法はCreationsDB `4580c0cd` の `data/Works_UnauthedLogica/DataBases/db_Mobs7274.json` の区分で照合。左から通常高 / 武装高、本体重量 / 武装単体重量。ID1の値を141には当てはめない。図は同縮尺ではない。

| 74x | 扱い・寸法 | 輪郭の主役 | カード・部品・型番、またはローダの役割 | ピン | TI資料 |
| --- | --- | --- | --- | ---: | --- |
| [00](index.html#00) | 既存 ノアンド ・ 74 / 145 cm ・ 18 / 245 kg | 四隅が独立した低い箱 | ctrl U5 SN74AS00N · ctrl U6 SN74ALS00AN · loader LGLUE | 14 | SDAD001B / D2661 p.2-3 (PDF 42) |
| [05](index.html#05) | 既存 インベルト ・ 78 / 150 cm ・ 17 / 255 kg | 細い二脚と背の隙間 | clk U8 SN74ALS05AN · ctrl U12 SN74ALS05AN | 14 | SDAS190A p.1 |
| [10](index.html#10) | 新案 ・ 未設定 | 逆三角の肩と内巻きの膝 | loader LGLUE | 14 | [SN74HC10](https://www.ti.com/product/SN74HC10) 参照例 |
| [11](index.html#11) | 既存 トラインアンド ・ 73 / 143 cm ・ 18 / 245 kg | 一脚を正面に出す三角塔 | ctrl U7 SN74ALS11AN · pmem U14 CD74HCT11E | 14 | SDAD001B p.2-31 (PDF 70) |
| [14](index.html#14) | 既存 シュミッツ ・ 74 / 145 cm ・ 18 / 244 kg | 二重の目と段のある踵 | loader KSOSC | 14 | [SN74HC14](https://www.ti.com/product/SN74HC14) 参照例 |
| [30](index.html#30) | 既存 オクタナ ・ 76 / 150 cm ・ 19 / 270 kg | 八角の頭から一点に絞る腰 | ctrl U8 SN74ALS30AN | 14 | SDAD001B p.2-55 (PDF 94) |
| [32](index.html#32) | 新案 ・ 未設定 | 外へ膨らむ四枚の肩 | ctrl U9 SN74AS32N · ctrl U10 SN74ALS32N · pmem U12 SN74HCT32N | 14 | SDAD001B / D2661 p.2-59 (PDF 98) |
| [74](index.html#74) | 新案 ・ 未設定 | 独立した二つの縦枠 | clk U5 SN74ALS74AN · ctrl U4 SN74ALS74AN · ctrl U13 SN74ALS74AN · pmem U13 SN74HCT74N | 14 | SDAS143C p.1 |
| [89](index.html#89) | 既存 ラム64 ・ 60 / 154 cm ・ 19 / 289 kg | 開いた格子と幅のある平足 | ram U1 SN7489N | 16 | D1416 p.5-3, 5-4 |
| [93](index.html#93) | 既存 カウンタフ ・ 61 / 146 cm ・ 17 / 253 kg | 頭の一段と胸の三段 | loader KSCNT | 14 | [SN74LS93](https://www.ti.com/product/SN74LS93) 参照例 |
| [109](index.html#109) | 新案 ・ 未設定 | 向かい合う大小の顎 | clk U4 SN74F109N | 16 | SDFS047A p.1 |
| [124](index.html#124) | 既存 オシレティスト ・ 78 / 146 cm ・ 19 / 294 kg | 独立した二つの丸い計器 | clk U1 SN74S124N | 16 | SDLS201A p.1–2 |
| [132](index.html#132) | 新案 ・ 未設定 | 二段の膝を持つ低い四脚 | clk U3 SN74HC132N · pmem U11 CD74HCT132E | 14 | SCLS034H p.3, 10 |
| [138](index.html#138) | 新案 ・ 未設定 | 一方向へ張り出す扇 | io U1 SN74F138N · io U2 SN74ALS138AN | 16 | SDFS051B p.1–2, 4–5 |
| [139](index.html#139) | 新案 ・ 未設定 | 左右別向きの四角い冠 | clk U7 SN74LS139AN | 16 | SDLS013A p.1 |
| [141](index.html#141) | 別案 ・ 未設定 | 切れ目のある十枚の環 | nixie_141 U1 SN74141N | 16 | TI The TTL Data Book Vol. 2 (1985), SN74141 p.3-539–540 (PDF 590–591) |
| [151](index.html#151) | 新案 ・ 未設定 | 幅広い背から二股の鼻先へ | ctrl U2 SN74F151BN · ctrl U3 SN74ALS151N | 16 | D2661 p.2-129 (PDF 168) |
| [153](index.html#153) | 新案 ・ 未設定 | 二本の細い漏斗 | loader KSCOL | 16 | [SN74HC153](https://www.ti.com/product/SN74HC153) 参照例 |
| [154](index.html#154) | 新案 ・ 未設定 | 四方に張る十六枚の裾 | ctrl U1 CD74HCT154E | 24 | SCHS152D p.1–2 |
| [156](index.html#156) | 新案 ・ 未設定 | 横に開く二つの櫛 | loader KSROW | 16 | [SN74ALS156](https://www.ti.com/product/SN74ALS156) 参照例 |
| [157](index.html#157) | 新案 ・ 未設定 | 四つの分岐を跨ぐ一本橋 | bsel U1 SN74AS157N · bsel U2 SN74F157AN · clk U6 SN74F157AN · pmem U1 SN74HCT157N · pmem U2 CD74ACT157E | 16 | D2661 / SDAS081C p.2-141 (PDF 180) / 1 |
| [161](index.html#161) | 新案 ・ 未設定 | 横一線の四つの踵 | pc U1 SN74HC161N · pc U2 SN74F161AN | 16 | SCLS297D p.1–2 |
| [181](index.html#181) | 既存 アリス ・ 58 / 150 cm ・ 18 / 288 kg | 大輪の間の細い腰と板腕 | alu8 U1 SN74S181NC · alu8 U2 SN74S181NC | 24 | SDLS136 p.1-4 |
| [182](index.html#182) | 既存 ルッカ ・ 52 / 138 cm ・ 17 / 262 kg | 腕を持たない低い四脚 | alu8 U3 SN74S182N | 16 | SDLS206 p.1 |
| [189](index.html#189) | 既存 トラムス ・ 60 / 154 cm ・ 19 / 289 kg | 格子を横切る四段の戸 | ram U2 SN74LS189AN | 16 | D2417 p.5-19 (PDF 1) |
| [193](index.html#193) | 新案 ・ 未設定 | 両端がせり上がる舟形 | loader LADDR | 16 | SCLS122D p.1–2, 4 |
| [221](index.html#221) | 新案 ・ 未設定 | 時間差のある二本の筒 | loader KSDEB | 16 | [SN74LS221](https://www.ti.com/product/SN74LS221) 参照例 |
| [240](index.html#240) | 新案 ・ 未設定 | 内へ返る巻き肩 | acc U2 SN74ALS240AN · pmem U6 SN74LS240N · pmem U7 SN74ALS240AN · ram U3 SN74LS240N | 20 | SDAS214E (ALS) / SDLS144D (LS) p.ALS 1–2 / LS 3, 12 |
| [241](index.html#241) | 新案 ・ 未設定 | 上下から噛む二つの庇 | ctrl U11 SN74LS241N | 20 | SDLS144D p.3–6, 13 |
| [244](index.html#244) | 新案 ・ 未設定 | 同じ高さの二つの直線桁 | bsel U3 SN74ALS244CN · io U3 SN74ALS244CN · pmem U3 SN74LS244N · pmem U4 SN74ALS244CN | 20 | SDAS142C p.1 |
| [257](index.html#257) | 新案 ・ 未設定 | 中央が抜ける二本橋 | rsel U1 SN74ALS257AN · rsel U2 SN74F257N | 16 | SDAS124C p.1 |
| [273](index.html#273) | 既存 オクトフリッパー ・ 63 / 153 cm ・ 18 / 273 kg | 八窓の上を横切る長い梁 | loader LDATA | 20 | [SN74HC273](https://www.ti.com/product/SN74HC273) 参照例 |
| [284](index.html#284) | 新案 ・ 未設定 | 肩まで上がる斜めの四段 | mul U1 SN74284N | 16 | SN74284,SN74285.pdf p.3-922, 3-923 |
| [285](index.html#285) | 新案 ・ 未設定 | 床へ開く斜めの四段 | mul U2 SN74285N | 16 | SN74284,SN74285.pdf p.3-922, 3-923 |
| [374](index.html#374) | 新案 ・ 未設定 | 交互に出る短い歯と深い胸 | acc U1 SN74ALS374AN | 20 | SDAS167C p.1–2 |
| [393](index.html#393) | 新案 ・ 未設定 | 同じ長さの二本の階段 | clk U2 SN74LS393N | 14 | SDLS107 p.1, 9 |
| [521](index.html#521) | 新案 ・ 未設定 | 向かい合う二つの櫛と一条の隙間 | rsel U3 SN74ALS521N | 20 | SDAS224B p.1 |
| [541](index.html#541) | 新案 ・ 未設定 | 一直線に通る幅広い橋床 | pmem U5 SN74HC541N · loader LBUF | 20 | SCLS305E p.3–7, 16 |
| [573](index.html#573) | 新案 ・ 未設定 | 奥まで見通せる門 | pc U3 CD74ACT573E | 20 | SCHS291 p.1–2 (PDF) |
| [574](index.html#574) | 新案 ・ 未設定 | 片側から反対へ抜ける平たい箱 | reg8_574 U1 SN74ABT574AN | 20 | SCBS191F p.1 |
| [760](index.html#760) | 新案 ・ 未設定 | 下へ開いた八本の鉤 | rsel U4 SN74ALS760N | 20 | SDAS141A p.1–2 |

## 入力の照合

作業時のローカル版。DBの2ファイルは参照コミット `4580c0cd` のGitオブジェクトの本文を用いた。ファイルのSHA-256は改行を含む。既存VRMの個別のハッシュは[配置台帳](../../models.json)の file と sha256 を参照。

- `system.json`　`a8889837f94a5500736751492851407c5b7ec37f80bec8948f85d90d50e55893`
- `default.json`　`b5ffc080cea69d330ad6fe90383fddc9cdeb54171eb8a8afa811fbe13a7986ba`
- `db_Mobs7274.json`　`c5d7e9eea1303d06c6693da8a9325c38e0dac62207070f8bd2553e56cd3ef699`
- `db_Mobs755.json`　`51bac7fdd4aa76b6cd0cecaff1fd52872bdc7151ca438cbc6219f8672f302206`
- `models.json`　`4158ecafd155921d5eb0c0296e8f06bb986d853a2aa4b731dacb91db9536e1f3`

作業中の更新も照合した。Processor `ad3998a` まで上記のハードウェア定義に変更なし。DB `581a6829` の作業コピーではID1の対応欄が LogicAlt から SameLogica_DBLink に移り、74x141への対応は同じ。7274の対象12機にも変更なし。
