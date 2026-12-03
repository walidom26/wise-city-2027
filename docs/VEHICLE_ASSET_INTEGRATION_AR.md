# دمج نماذج المركبات عالية التفاصيل — WISE CITY RP

## الهدف
استبدال بعض نماذج المركبات الإجرائية الصغيرة بنماذج GLB أعلى تفصيلاً، مع إبقاء معرّفات المركبات التي يستخدمها الخادم وكتالوج الشراء دون تغيير.

## الربط الحالي
| معرّف اللعبة | الأصل المرئي |
|---|---|
| compact_sedan | user_retro_city_car |
| family_sedan | user_sport_sedan |
| luxury_sedan | user_executive_sedan |
| electric_sedan | user_electric_fastback |
| taxi_sedan | user_yellow_city_cab |
| sport_coupe | user_mid_engine_supercar |
| family_suv | user_luxury_suv |
| offroad_4x4 | user_boxy_off_roader |
| police_sedan | user_police_car |
| police_suv | user_police_suv |
| delivery_van | نموذج حزمة مركبات المدينة |
| pickup | نموذج حزمة مركبات المدينة |
| ems_van | نموذج إسعاف حزمة مركبات المدينة |

## ما تغير في المصنع
- أصبحت سيارات السيدان الخمس أعلاه تستخدم ملفات GLB مختلفة بدلاً من مشاركة نموذج سيارة واحد.
- يقرأ المصنع مسارات حزمة المستخدم من `user_vehicle_manifest.json` بدلاً من تثبيت المسارات العربية داخل كود اللعبة.
- يُحسب صندوق التصادم من حدود MeshInstance3D الفعلية للنموذج، ثم يُنسخ BoxShape3D قبل تعديله حتى لا تتشارك المركبات مورد تصادم قابل للتغيير.
- تُوضع المصابيح الأمامية اعتماداً على حدود النموذج.
- تبقى معرّفات الخادم والأسعار والملكية والفصائل كما هي؛ هذا التغيير بصري ولا يمنح المركبة صلاحيات جديدة.

## الإسناد والترخيص
تحتفظ ملفات `رخصة` بجوار النماذج الأصلية بإسناد أصحابها وشروط الاستخدام. النماذج التالية منسوبة إلى vinish.dev بترخيص CC BY 4.0:
- Retro City Car
- Sport Sedan
- Executive Sedan
- Electric Fastback
- Yellow City Cab
- Mid-Engine Supercar
- Luxury SUV
- Boxy Off-Roader
- Police Car
- Police SUV

يجب الإبقاء على ملفات الإسناد مع أي توزيع للعبة، ومراجعة ملفات الرخصة الفعلية بجوار كل أصل قبل النشر التجاري. لا يعني وجود الأصل في المستودع وحده أن فحص جودة عرضه أو أدائه على هاتف قد اكتمل.

## الاختبارات المطلوبة
- التأكد من أن كل معرّف سيدان أساسي يحل إلى أصل GLB مستقل.
- فحص وجود كل ملف في manifest وتحميله في Godot.
- فحص حدود التصادم والمصابيح على النماذج المختلفة.
- فحص 25 مركبة في مشهد واحد، ثم اختبار القيادة والكاميرا والأداء على Android.
- هذه التغييرات لا تثبت بعد أن الأسطول كله بمستوى بصري نهائي؛ ما زالت بقية المركبات بحاجة إلى مراجعة جودة وتوحيد.

## الملفات
- `scripts/vehicle_visual_factory.gd`
- `assets/models/user_pack/user_vehicle_manifest.json`
- `assets/models/vehicles/vehicle_asset_manifest.json`
- `tests/test_vehicle_assets.py`
