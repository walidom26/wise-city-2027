# حزمة أنظمة اللعب V64 — WISE CITY RP

## الخدمات المسجلة
- `ContractSystem`: لوحة عقود مؤقتة، قبول وظيفة معتمدة، إنشاء JobRun من الخادم، عدّاد وقت، وإلغاء الخادم عند انتهاء المهلة. لا يمنح العميل المكافآت؛ الخادم يحسب المال والخبرة عند إكمال JobRun.
- `VitalsVehicleSystem`: يقرأ الجوع والعطش من `GET /needs` ويستهلك العناصر عبر `POST /inventory/use`. قفل المركبة وإصلاحها وتعبئتها يمر عبر نقاط API الحالية. تشغيل المحرك/إيقافه يصدر إشارة لوحدة القيادة، ولا يعتبر مثبتاً على الخادم بمجرد الإشارة.
- `WantedReputationSystem`: سجل مخالفات محلي للواجهة، سمعة ومطلوبية مع إشارات، وطلبات احتجاز محددة بـ5/10/20 دقيقة. يجب أن تمر قرارات المطلوبية والاحتجاز الفعلية من صلاحيات الشرطة/الحرس والتحقق من القيود الموجودة على الخادم.
- `ProfileAchievementsSystem`: إحصائيات الملف الشخصي، ألقاب وإنجازات، ويربط إكمال العقود وتغير السمعة بتقييم الإنجازات. مكافآت الإنجازات تصدر كطلب مزامنة ولا تُضاف إلى رصيد العميل.

## الإشارات الأساسية
- العقود: `contracts_updated`, `contract_accepted`, `contract_tick`, `contract_completed`, `contract_failed`, `contract_error`.
- الحالة والمركبات: `vitals_changed`, `vitals_warning`, `vehicle_state_changed`, `vehicle_action_requested`, `vehicle_action_rejected`, `server_sync_required`.
- المطلوبية والسمعة: `wanted_changed`, `reputation_changed`, `offence_recorded`, `custody_requested`, `custody_state_changed`, `jurisdiction_denied`.
- الملف والإنجازات: `statistic_changed`, `achievement_unlocked`, `profile_updated`, `reward_sync_required`.

## بيانات الاختبار
`data/systems_test_profile.json` ملف fixture ثابت للتطوير والاختبارات فقط، وليس حساباً أو حالة إنتاجية. لا يتم تحميله تلقائياً ولا يفعّل أي صلاحيات اختبار.

## حدود التحقق
اختبارات سلامة النصوص لا تثبت نجاح استيراد Godot 4.7 أو تجربة اللعب على Android. يلزم تشغيل CI، استيراد المشروع في Godot، اختبار الحساب والخادم، ثم APK وتثبيته على جهاز. كذلك فإن سجل المخالفات والإنجازات/السمعة يحتاجان نقاط API دائمة وسياسات منح مكافآت على الخادم قبل اعتباره نظاماً إنتاجياً كاملاً.
