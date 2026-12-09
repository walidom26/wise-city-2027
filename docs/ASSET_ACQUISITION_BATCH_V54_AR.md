# WISE CITY RP — خطة اقتناء الأصول V54

**الفرع:** `assets/acquisition-batch-v54`  
**الأساس:** جرد المستودع الحالي على `main` بتاريخ 2026-12-09.  
**مهم:** هذا سجل مصادر ودفعة اقتناء قيد التنفيذ، وليس ادعاءً بأن الملفات الخارجية نُزّلت أو دُمجت بالفعل. لا يُعتمد أي أصل حتى يوجد ملفه الفعلي داخل المشروع ويجتاز فحص الترخيص وGLB/FBX والاستيراد والدمج.

## 1. الفجوات التي أكدها الجرد

- الشخصيات: توجد 12 شخصية مدنية GLB بحركات Idle/Walk/Run، لكنها ليست ملابس Modular للاعب.
- الملابس: فجوة مؤكدة؛ يلزم نظام قطع قابلة للتبديل ومتوافقة مع هيكل اللاعب الحالي.
- المركبات: يوجد 25 نموذجاً أصلياً GLB؛ يلزم توسيعها إلى 50+ مركبة مختلفة مع مقصورة وعجلات وأبواب ومرايا ومصابيح ومواد PBR، ثم اختبار القيادة والتصادم.
- المباني: توجد دفعة 29 مبنى CC0 و84 مساراً/أصلاً في دفعة سابقة، لكن تنزيل LFS والاستيراد والربط الوظيفي لم يثبت لكل ملف. المطلوب 100+ مبنى متنوع، وليس تكرار مبنى واحد.
- الحركة: الشخصيات المدنية لديها Idle/Walk/Run فقط؛ يلزم مكتبة تفاعلات RP أوسع مع إعادة توجيه Skeleton وفحصها على لاعبنا.
- الخامات: توجد 24 مادة PBR حسب الجرد السابق؛ يلزم توسيع asphalt/road paint/sidewalk/concrete/stone/sand/beach/soil/grass/metal/glass/wood/roof/wet surfaces/water.
- الصوت: يوجد 10 ملفات بحسب الجرد؛ يلزم تنويع محركات المركبات، الإطارات، المدينة، البحر، الميناء، المطار، الأبواب، الواجهات، الراديو والتنبيهات.
- المدينة: يلزم أصول طرق وجسور وأنفاق وحواجز ودهانات أرضية وإشارات وسماء/بحر/ساحل ومرفأ ومطار، مع الحفاظ على عالم متصل ومطار منفصل عبر جسر بحري طويل والميناء في الجهة المقابلة.

## 2. مصادر اقتناء مرشحة — لا تُنزّل دفعة كاملة عشوائياً

### الحركة البشرية — الأولوية P0
1. **KinemIQ Free Game Animations** — 35 حركة GLB/FBX بترخيص CC0، منها idle/walk/run/sprint/crouch/jump/roll/hit/death/get-up/sit/climb/pick-up/dance. تنزيل GLB من الإصدار:
   https://github.com/Kinemiq/free-game-animations/releases/tag/v1.0
   ملف GLB:
   https://github.com/Kinemiq/free-game-animations/releases/download/v1.0/KinemIQ_Free_Animations_CC0_GLB.zip
   الترخيص والمصدر:
   https://github.com/Kinemiq/free-game-animations
2. **EvonX rigged characters** — شخصيات CC0 مع 12 حركة داخل GLB؛ تفحص توافق الهيكل قبل استخدامها:
   https://evonx.ai/free-game-assets/rigged-3d-characters
3. **EvonX free animations** — 12 حركة CC0 GLB:
   https://evonx.ai/tools/free-animations

### شخصيات واقعية وملابس قابلة للتبديل — الأولوية P0
1. **3D Gen / MakeHuman** — مولّد مفتوح المصدر؛ بيانات الشخصيات CC0 وفق ملف الترخيص في المشروع، ويدعم الملابس والملحقات والتصدير المهيأ للمحركات. يجب تنزيل البيانات عبر setup-assets وفحص كل ناتج قبل إدخاله:
   https://github.com/olatunde85/3d-gen
2. لا تُعتبر أي شخصية بشرية ثابتة أو أي زي NPC حزمة ملابس Modular. المطلوب تصدير tops/bottoms/shoes/hats/hair/accessories منفصلة، ثم اختبارها على Skeleton اللاعب الحالي.

### المركبات — الأولوية P1
1. **Mint realistic vehicles** — كتالوج يعلن عن نماذج GLB فردية CC0؛ لا تُقبل إلا النماذج التي تُراجع صفحاتها وملفاتها منفردة:
   https://mint.gg/free-3d-models/style/realistic/cars
2. **Mint realistic vehicle collection** — سيارات، شاحنات، حافلات، طائرات وقوارب؛ CC0 وفق وصف الكتالوج:
   https://mint.gg/free-3d-models/collection/vehicles/realistic
3. لا تُقبل النماذج الثابتة كسيارات قابلة للقيادة قبل إضافة/فحص العجلات والمقاعد والأبواب والتصادم ومركز الثقل والـLOD والصوت.

### المباني — الأولوية P1
1. **Mint skyscrapers and city buildings** — كتالوج GLB يعلن CC0؛ انتقاء نماذج مختلفة مع فحص كل صفحة وقياسها:
   https://mint.gg/free-3d-models/collection/skyscrapers-and-city-buildings
2. استخدم الموجود أولاً: `assets/models/external/cc0_buildings/` وملفات الترخيص المرافقة. افحص LFS pointer قبل اعتبار أي نموذج موجوداً فعلياً.

### الخامات والبيئة — الأولوية P1
1. **ambientCG** — خامات PBR CC0: asphalt, concrete, paving, sand, soil, grass, stone, metal, wood, plaster, water-related surfaces:
   https://ambientcg.com/
   الترخيص:
   https://ambientcg.com/license
2. **Poly Haven** — خامات ونماذج وHDRI CC0:
   https://polyhaven.com/
   الترخيص:
   https://polyhaven.com/license
3. الأولويات: asphalt variants، road markings، concrete curb، sidewalk paving، wet asphalt، beach sand، coastal rock، soil، grass، glass facade، brushed metal، wood، roof tile، sea/water shader references، clear/cloudy/sunset/night HDRI.

## 3. الكميات المستهدفة للدفعات

| الحزمة | الحد الأدنى المستهدف | شروط القبول |
|---|---:|---|
| سيارات مدنية/فاخرة/رياضية/كلاسيكية | 30 | اختلاف تصميم فعلي، PBR، مقصورة، عجلات، تصادم |
| شرطة/إسعاف/جيش/حرس جمهوري/تاكسي/خدمات | 12 | هوية أصلية غير منسوخة، تجهيزات ومقاعد |
| شاحنات/حافلات/دراجات/قوارب | 8 | أبعاد وقيادة/تصادم حسب النوع |
| مبانٍ خارجية | 100+ | تنوع معماري، LOD، تصادم، مقياس واقعي |
| مبانٍ/مجموعات داخلية | 30+ | غرف قابلة للدخول، أثاث، إضاءة، أبواب تفاعلية |
| شخصيات NPC | 30+ | تنوع ملابس وأجسام، Skeleton موحد أو موثق |
| قطع ملابس Modular | 40+ | قمصان/سترات/سراويل/أحذية/قبعات/زي الفصائل |
| حركات RP | 60+ | retarget ناجح على هيكل اللاعب |
| مجموعات PBR | 40+ | Color/Normal/Roughness/AO عند توفرها |
| أصوات | 50+ | ملفات أصلية مرخصة ومقسمة حسب الفئة |
| عناصر طرق/مدينة | 60+ | إشارات، إنارة، أرصفة، حواجز، مواقف، أثاث شارع |

هذه أهداف جرد وليست أعداداً موجودة حالياً.

## 4. تصنيف الحركة المطلوب

- أساسيات: idle variants, walk, jog, run, sprint, stop, turn, jump, fall, land, crouch, prone.
- تفاعل: wave, point, nod, shake head, clap, phone use, typing, sitting, standing, leaning, smoking-free idle gestures.
- مركبات: enter/exit driver, enter/exit passenger, seat idle, steering, gear shift, trunk/hood interaction, refuel.
- RP: handcuff, uncuff, frisk, escort, arrest, surrender, carry, put down, revive, CPR, stretcher push, medical examination, repair, mechanic work, shopping, cash exchange, door open/close.
- أسلحة داخل اللعبة: draw/holster, aim, reload, recoil, safe handling, taser interaction. يجب أن تكون الرسوم حركات لعبة عامة وليست تعليمات واقعية لاستخدام سلاح.
- راديو: press-to-talk pose, shoulder radio use, microphone use.

## 5. سياسة الدمج والتحقق

1. التنزيل إلى مجلد مؤقت، حفظ صفحة المصدر والترخيص وتاريخ التنزيل وSHA-256.
2. رفض أي ملف لا يملك ترخيصاً واضحاً أو يتعارض مع الترخيص التجاري.
3. كشف Git LFS pointers والملفات الفارغة/التالفة قبل الاستيراد.
4. فحص GLB header وmesh count وtriangle count وmaterials وtextures وskeleton/animation names.
5. تحويل الخامات إلى أحجام مناسبة للهاتف، وإنشاء LOD/collision حسب الفئة.
6. توحيد مقياس واتجاه النماذج، وفحص skeleton retarget على لاعب المشروع.
7. ربط الأصل بمشهد/كتالوج/نظام حقيقي، لا الاكتفاء بوضعه في مجلد.
8. تشغيل اختبارات Godot وCI، ثم Android import/export واختبار جهاز فعلي.
9. حفظ كل دفعة في commit مستقل مع تقرير يذكر: downloaded / validated / imported / integrated / runtime-tested / Android-tested.

## 6. ممنوعات الجودة
- لا أصول OneState أو ملفات مستخرجة من ألعاب تجارية.
- لا تكرار مبانٍ لملء العدد، ولا low-poly أو مكعبات كبديل لأصول الواجهة القريبة.
- لا اعتبار أصل catalog-only أو رابط تنزيل على أنه أصل مدمج.
- لا اعتماد سيارة ثابتة على أنها قابلة للقيادة.
- لا اعتماد زي NPC على أنه نظام ملابس للاعب.
- لا اعتماد لقطة شاشة أو اختبار CI منفرد على أنه نجاح APK أو أداء هاتف.

## 7. حالة هذه الدفعة
- تم إنشاء هذا السجل على فرع مستقل من `main`.
- تم التحقق من وجود رابط إصدار KinemIQ GLB وبياناته المنشورة: 35 حركة CC0 وحزمة GLB ZIP بحجم 2,224,141 بايت في صفحة الإصدار.
- لم يتم نقل ZIP الثنائي إلى المستودع من خلال موصل GitHub النصي؛ يجب تنزيل الملف الثنائي الفعلي ثم فحصه ورفعه عبر Git LFS قبل اعتباره مدمجاً.
- لم يتم اعتماد أي من كتالوج Mint أو EvonX كملفات داخل المشروع حتى الآن.
