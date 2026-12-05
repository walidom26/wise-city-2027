# ابدأ من هنا — WISE CITY RP V63

## ما الذي تستلمه؟
مصدر مشروع Godot 4.7.2 مع أصوله، وBackend مبني على FastAPI. هذه نسخة تطوير/تحضير للبيتا وليست APK جاهزاً مثبتاً أو خادماً إنتاجياً منشوراً.

## تشغيل المدينة
المشهد الرئيسي هو scenes/main.tscn. المدينة قابلة للتشغيل محلياً دون Backend، لكن الحسابات والاقتصاد والدردشة وبعض أنظمة RP واللعب الجماعي تحتاج خادماً متاحاً. واجهة الاتصال تحفظ عنوان API في إعدادات المستخدم؛ عند الاختبار من الهاتف يجب استخدام عنوان خادم يمكن للهاتف الوصول إليه، وليس 127.0.0.1 إلا إذا كان الخادم يعمل على الهاتف نفسه.

## Android والبيتا
إعداد Android موجود في export_presets.cfg:
- Package ID: com.wisecity.rp
- Version: 0.63.0 / build 63
- Landscape، ARM64، min API 24، target API 35.

مسار البناء الآلي موجود في .github/workflows/android-build.yml. لكنه لم ينتج APK ناجحاً موثقاً في أحدث المحاولات التي راجعناها؛ فشلت وظائف Actions قبل تنفيذ خطوات البناء. راجع docs/ANDROID_EXPORT_GUIDE_AR.md وdocs/BETA_RELEASE_GATE_V63_AR.md للحالة الدقيقة. لا يوجد حالياً إثبات تثبيت APK أو اختبار على هاتف فعلي.

## الاختبارات
من جذر المشروع في بيئة Python 3.11 أو أحدث:

    python -m venv .venv
    . .venv/bin/activate
    python -m pip install -r backend/requirements-dev.txt
    python backend/tests/run_suite.py
    python tests/test_project_integrity.py
    python -m compileall -q backend/app backend/tests

استخدم backend/tests/run_suite.py بدلاً من تشغيل جميع ملفات Backend عبر pytest مباشرة؛ بعض الملفات القديمة سكربتات تأكيد وليست دوال pytest.

## متطلبات الخادم
ملف backend/docker-compose.yml يحتوي قيماً تجريبية مكان كلمات المرور والمفاتيح. يجب استبدالها بأسرار قوية خارج المستودع قبل أي نشر. لا تستخدم قاعدة wise_city_dev.db كقاعدة إنتاج. اللعب الجماعي الإنتاجي يحتاج PostgreSQL وHTTPS/WSS وإعدادات تشغيل ومراقبة واختبارات عدة عملاء.

## حدود البيتا
قبل توزيع النسخة يجب نجاح بناء APK، تثبيته على هاتف فعلي، تجربة تسجيل الدخول/الوضع المحلي والحفظ، والتحقق من الأداء والحرارة والاتصال. راجع تقرير بوابة الإصدار V63.
