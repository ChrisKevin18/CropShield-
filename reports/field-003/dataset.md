# Field 003 dataset audit

Frozen data-clean-001. Seed 42. [Source inventory](../dataset-analysis.md).
3426 groups, 104 training images in multi-image groups. No group, exact digest, processed digest or identical perceptual hash crosses splits.
1 quality flags for review. 806 conflicting-label records remain excluded. No plant/session identifiers to verify independence.
Original dimensions (337, 6944) width, (306, 9248) height.
Counter({'JPEG': 3174, 'PNG': 257, 'MPO': 50})

|Class|Train|Validation|Test|Independent training groups|
|---|---:|---:|---:|---:|
|maize::aphid|34|8|7|32|
|maize::curvularia leaf spot|35|8|7|34|
|maize::fall armyworm|35|8|7|35|
|maize::healthy|35|8|7|35|
|maize::maydis leaf blight|35|8|7|35|
|maize::sorghum downy mildew|35|8|7|35|
|maize::turcicum leaf blight|35|8|7|35|
|rice::bacterial leaf blight|32|7|7|32|
|rice::brown spot|35|8|7|35|
|rice::healthy|380|82|81|374|
|rice::leaf scald|240|51|51|234|
|rice::rice blast|386|83|83|376|
|rice::rice leaffolder|180|39|39|179|
|rice::rice skipper|32|7|7|32|
|rice::rice tungro|127|27|27|126|
|rice::sheath blight|35|8|7|35|
|rice::white stem borer|36|8|7|34|
|rice::yellow stem borer|32|7|7|31|
|wheat::healthy|360|77|77|342|
|wheat::leaf rust|221|48|47|216|
|wheat::nitrogen deficiency|96|21|20|94|
