# GrowthBrief

<p align="center"><img src="docs/banner.svg" alt="GrowthBrief banner"></p>

[English](README.md)

**خطّط لنمو 30 يومًا دون ادعاءات بلا دليل.**

الإصدار العام الأول v0.1.0 يحوّل موجز نمو تُدخله يدويًا إلى خطة مرتبة لمدة 30 يومًا، وفحص لبيانات الصفحات، ومراجعة لمقتطفات المنافسين، ومسودة إعلان، وسجل للادعاءات، وبطاقة متابعة يدوية.

## تثبيت سريع

```bash
npx skills add QidarSarhan/growthbrief
```

## البدء السريع

تضم اختبارات التكامل المستمر إصدارات Python من 3.11 إلى 3.13 على Ubuntu وWindows. نفّذ الأوامر التالية من جذر المستودع.

```sh
python3 -I skills/growthbrief/scripts/growthbrief.py validate examples/synthetic-brief.json
python3 -I skills/growthbrief/scripts/growthbrief.py plan examples/synthetic-brief.json -o sample-plan
python3 -I skills/growthbrief/scripts/growthbrief.py demo -o sample-demo
```

على Windows استبدل `python3 -I` بـ `py -3 -I`. استخدم مسارات نسبية داخل مساحة العمل. اختر مجلد إخراج جديدًا داخل مجلد موجود. على Linux استخدم `/`، إذ تُرفض الشرطة المائلة العكسية.

تتطلب القراءة على Linux دعم `O_PATH` وإمكانية الوصول إلى `/proc/self/fd`. ويتطلب نشر التقارير توفر `renameat2` في مكتبة libc ودعم نظام الملفات لخيار `RENAME_NOREPLACE`. يجب أن يملك المستخدم الفعلي مساحة العمل وكل مجلد أب للإخراج داخلها. تؤدي صلاحية الكتابة للمجموعة أو للآخرين إلى الخطأ `untrusted_directory`.

الحد الأقصى للموجز 256 KiB. عند تجاوزه يظهر `too_large`. أضف `--format json` للحصول على نتيجة منظّمة. يعني رمز الخروج 0 نجاح التحقق أو إنشاء التقارير، وقد تظل بعض الادعاءات بلا دليل مطابق وتظهر بعلامة `UNPROVEN`. يشير رمز الخروج 2 إلى خطأ في الاستعمال أو التحقق أو الإدخال والإخراج. عند تعذّر عرض النتيجة افحص مجلد التقارير قبل إعادة المحاولة.

## قراءة التقارير

ابدأ بملف `30-day-plan.md` لمعرفة الخطوة الأولى وقائمة المتابعة الأسبوعية. راجع مسودة `ad-copy.md` قبل النشر، وافحص الأدلة في `claim-ledger.md` أو `claim-ledger.json`. أدخل القياسات يدويًا في `scorecard.csv`. يعرض `growthbrief.md` سياق العمل، ويقتصر `seo-audit.md` و`competitor-brief.md` على البيانات المقدّمة. قارن النتيجة مع [المقتطف التجريبي](docs/demo/growthbrief-output.txt).

## استخدام المهارة وتثبيتها

احذف بيانات الدخول والسجلات الحساسة قبل مشاركة الموجز. راجع [صيغة الإدخال](skills/growthbrief/references/input-format.md) و[حدود التحليل](skills/growthbrief/references/limits.md). اطلب صراحةً من `$growthbrief` إعداد خطة من ملف الموجز وجرّب أولًا بيانات اصطناعية.

لإنشاء `dist/growthbrief-skill.zip` شغّل `python3 -I tools/build.py --dist --expect-tag v0.1.0` من جذر المستودع قبل وجود مجلد `dist/`. يحتوي الأرشيف على مجلد `growthbrief/` وفيه `growthbrief/SKILL.md`. يمكنك أيضًا نسخ مجلد `skills/growthbrief/` كاملًا إلى [مسار التثبيت الخاص بالتطبيق](README.md#install). استخدم `validate` و`plan` بعد التثبيت. يتطلب `demo` ملف المثال في المستودع.

راجع [تعليمات البناء](CONTRIBUTING.md) و[افتراضات الأمان](SECURITY.md) و[نتائج الاختبارات](https://github.com/QidarSarhan/growthbrief/actions/workflows/ci.yml). الترخيص Apache-2.0.
