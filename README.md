<div dir="rtl">

# طبِ معصومینؑ انسٹاگرام ایجنٹ

- **ہر ہفتے** اگلی 35 پوسٹس بنا کر ایک issue کھولتا ہے، جس میں تصویریں اور خانے ہوتے ہیں۔
- **آپ** فون یا کمپیوٹر سے ٹھیک پوسٹس پر نشان لگاتے ہیں اور پھر issue بند کر دیتے ہیں۔
- **ہر پانچ گھنٹے بعد** ایک منظور شدہ پوسٹ انسٹاگرام پر چلی جاتی ہے۔ بغیر نشان کچھ پوسٹ نہیں ہوتا۔

پہلے ہفتے کی 35 پوسٹس تیار ہیں۔

## سیٹ اپ (ایک بار)

### 1. انسٹاگرام
Settings میں اکاؤنٹ کو Professional (Creator یا Business) کریں۔

### 2. Meta ٹوکن
1. [developers.facebook.com/apps](https://developers.facebook.com/apps) پر **Create App**، use case: **Manage messaging & content on Instagram**
2. **Use cases > Customize > API setup with Unified login**
3. Business portfolio بنائیں اور اس میں انسٹاگرام اکاؤنٹ شامل کریں۔
4. **Create new configuration > Create from template** (اس میں `instagram_content_publish` ہونا چاہیے)
5. **Generate access tokens > Add account**، Instagram Tester کی دعوت instagram.com پر قبول کریں، پھر **Generate token**
6. ٹوکن کی میعاد configuration کے Preview میں لکھی ہوتی ہے۔ وہ "never expire" ہو تو `GH_PAT` کی ضرورت نہیں۔

### 3. GitHub
ایک نیا **public** repository بنائیں (انسٹاگرام کو تصویر کا کھلا لنک چاہیے)، پھر اس فولڈر میں:

</div>

```
git init -b main
git add .
git commit -m "Tibb agent"
git remote add origin https://github.com/USERNAME/REPO.git
git push -u origin main
```

<div dir="rtl">

پھر **Settings > Secrets and variables > Actions** میں یہ ڈالیں:

| نام | کیا ہے | ضروری؟ |
|---|---|---|
| `IG_TOKEN` | Meta والا ٹوکن | ہاں |
| `ANTHROPIC_API_KEY` | دوسرے ہفتے سے نئی احادیث کا ترجمہ (الگ سے پیسے لگتے ہیں) | دوسرے ہفتے سے |
| `GH_PAT` | fine-grained GitHub token، صرف اسی repo پر، Secrets: Read and write۔ صرف پرانے Instagram Login ٹوکن (IG سے شروع) کو تازہ کرنے کے لیے | عام طور پر نہیں |

ٹوکن کبھی کسی فائل یا چیٹ میں نہ لکھیں۔

### 4. شروع کریں
**Actions > 1 Weekly posts > Run workflow**۔ چند منٹ میں منظوری والا issue کھل جائے گا۔ ایک پوسٹ پر نشان لگائیں، پھر **2 Post to Instagram** چلا کر آزمائیں۔

## جاننے کی باتیں

- **ترجمہ بدلنا ہو:** `queue/queue.json` میں بدلیں اور Weekly posts دوبارہ چلائیں، تصویر نئی بن جائے گی۔
- **پیج کا نام، ہیش ٹیگ:** `config.json`
- **حفاظت:** عربی متن `data/source.json` کے متن سے لفظ بہ لفظ نہ ملے تو پوسٹ رک جاتی ہے۔ ترجمہ AI کا ہے، اسی لیے آپ کی منظوری ضروری ہے۔
- **`publishing` پر رکی پوسٹ:** انسٹاگرام کا جواب نہیں ملا۔ پیج دیکھ لیں، دوبارہ خود نہیں بھیجی جاتی تاکہ دو بار نہ لگ جائے۔
- **روکنا ہو:** Actions میں workflow کو Disable کر دیں۔

## متن کا ماخذ
عربی متن اور حوالے thaqalayn.net کے ہیں، جو [ThaqalaynAPI](https://github.com/MohammedArab1/ThaqalaynAPI) (GPL-3.0) سے لیے گئے۔ حدیث نمبر باب کے اندر کا نمبر ہے۔ لائبریری میں صرف الکافی کی وہ احادیث ہیں جن کا درجہ علامہ مجلسی نے صحیح، حسن یا موثق (یا اس کے قریب) بتایا ہے۔ فونٹ: Amiri, Noto Nastaliq Urdu, Lora (OFL)۔

</div>
