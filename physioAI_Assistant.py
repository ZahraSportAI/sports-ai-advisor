"""
دستیار هوشمند فیزیولوژی ورزشی
نسخه‌ی کامل با هشت ابزار: ضربان قلب + BMI + کالری مصرفی + برنامه تمرینی + آب‌وهوا + ماشین‌حساب + تبدیل تاریخ + جستجوی مقالات (RAG)
"""

import sys
import os
import re
import requests
import math

# اضافه کردن مسیر tools (اگر فایل heart_rate_zones.py در مسیر tools باشد)
# اگر ندارید، این خط را کامنت کنید و تابع محاسبه ضربان قلب را خودتان بنویسید
try:
    sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tools'))
    from heart_rate_zones import calculate_heart_rate_zones
except ImportError:
    # اگر فایل heart_rate_zones.py وجود ندارد، این تابع جایگزین را تعریف کنید
    def calculate_heart_rate_zones(age, resting_hr=None):
        """محاسبه مناطق ضربان قلب بر اساس سن"""
        max_hr = 220 - age
        if resting_hr is None:
            resting_hr = max_hr * 0.6  # تخمین ضربان استراحت

        zones = {
            "منطقه ۱ (گرم‌کردن)": f"{int(max_hr * 0.5)}-{int(max_hr * 0.6)}",
            "منطقه ۲ (چربی‌سوزی)": f"{int(max_hr * 0.6)}-{int(max_hr * 0.7)}",
            "منطقه ۳ (هوازی)": f"{int(max_hr * 0.7)}-{int(max_hr * 0.8)}",
            "منطقه ۴ (بی‌هوازی)": f"{int(max_hr * 0.8)}-{int(max_hr * 0.9)}",
            "منطقه ۵ (حداکثر)": f"{int(max_hr * 0.9)}-{int(max_hr)}"
        }
        return zones

# ===== تلاش برای import Chroma (برای RAG) =====
try:
    from langchain_community.vectorstores import Chroma
    from langchain_huggingface import HuggingFaceEmbeddings

    RAG_AVAILABLE = True
    print("✅ RAG فعال است.")
except ImportError:
    RAG_AVAILABLE = False
    print("⚠️ RAG غیرفعال است. کتابخانه‌های مورد نیاز نصب نیستند.")

# ===== بارگذاری پایگاه داده RAG =====
if RAG_AVAILABLE:
    try:
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        vector_db_path = os.path.join(project_root, 'vector_db')

        embedding_model = HuggingFaceEmbeddings(
            model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
        )
        vector_store = Chroma(
            persist_directory=vector_db_path,
            embedding_function=embedding_model
        )
        retriever = vector_store.as_retriever(search_kwargs={"k": 3})
        print("✅ پایگاه داده RAG بارگذاری شد.")
    except Exception as e:
        RAG_AVAILABLE = False
        print(f"⚠️ خطا در بارگذاری RAG: {e}")

# ===== دیکشنری ضرایب فعالیت (MET) =====
MET_VALUES = {
    "پیاده‌روی آهسته": 3.5,
    "پیاده‌روی تند": 5.0,
    "دویدن آهسته": 7.0,
    "دویدن تند": 10.0,
    "شنا": 8.0,
    "دوچرخه آهسته": 4.0,
    "دوچرخه تند": 8.0,
    "طناب‌زنی": 12.0,
    "یوگا": 3.0,
    "وزنه‌برداری": 6.0,
    "فوتبال": 7.0,
    "بسکتبال": 6.5,
    "والیبال": 4.0,
}


# ===== تابع محاسبه‌ی کالری =====
def calculate_calories(activity: str, weight: float, duration: int) -> dict:
    met = MET_VALUES.get(activity, 0)
    if met == 0:
        return {"error": f"❌ فعالیت '{activity}' در لیست موجود نیست."}
    calories = (met * weight * duration) / 60
    return {
        "activity": activity,
        "calories": round(calories, 1),
        "duration": duration,
        "weight": weight,
        "met": met,
        "message": f"🔥 در {duration} دقیقه {activity} با وزن {weight} کیلو، حدود **{round(calories, 1)}** کالری می‌سوزانید."
    }


# ===== تابع دریافت آب‌وهوا =====
def get_weather(city: str) -> str:
    try:
        city = city.strip()
        url = f"https://wttr.in/{city}?format=%C+%t"
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            return f"🌤️ آب‌وهوای {city}: {response.text}"
        else:
            return f"❌ خطا در دریافت آب‌وهوای {city} (کد خطا: {response.status_code})"
    except requests.exceptions.ConnectionError:
        return "❌ خطا: اتصال به اینترنت برقرار نیست."
    except requests.exceptions.Timeout:
        return "❌ خطا: زمان پاسخ‌گویی API به پایان رسید."
    except Exception as e:
        return f"❌ خطا: {str(e)}"


# ===== تابع تبدیل تاریخ شمسی به میلادی =====
def convert_date(date_str: str, direction: str = "shamsi_to_miladi") -> str:
    try:
        import jdatetime
        import datetime

        if direction == "shamsi_to_miladi":
            parts = re.split(r'[/\-]', date_str.strip())
            if len(parts) == 3:
                year = int(parts[0])
                month = int(parts[1])
                day = int(parts[2])
                miladi_date = jdatetime.date(year, month, day).togregorian()
                return f"📅 **تاریخ میلادی:** {miladi_date.year}/{miladi_date.month:02d}/{miladi_date.day:02d}"
            else:
                return "❌ فرمت تاریخ نامعتبر. مثال: ۱۴۰۴/۰۱/۱۵"

        elif direction == "miladi_to_shamsi":
            parts = re.split(r'[/\-]', date_str.strip())
            if len(parts) == 3:
                year = int(parts[0])
                month = int(parts[1])
                day = int(parts[2])
                shamsi_date = jdatetime.date.fromgregorian(year=year, month=month, day=day)
                return f"📅 **تاریخ شمسی:** {shamsi_date.year}/{shamsi_date.month:02d}/{shamsi_date.day:02d}"
            else:
                return "❌ فرمت تاریخ نامعتبر. مثال: 2025/04/05"

    except Exception as e:
        return f"❌ خطا: {str(e)}"


# ===== تابع ماشین‌حساب =====
def calculate_expression(expression: str) -> str:
    try:
        expression = expression.strip()

        if "√" in expression:
            num_match = re.search(r'√\s*(\d+\.?\d*)', expression)
            if num_match:
                num = float(num_match.group(1))
                if num < 0:
                    return "❌ خطا: جذر عدد منفی تعریف نشده است"
                result = math.sqrt(num)
                return f"√{num} = {result}"
            else:
                return "❌ فرمت نامعتبر. مثال: √16"

        if "+" in expression:
            parts = expression.split("+")
            result = sum(float(p.strip()) for p in parts)
            return f"{expression} = {result}"
        elif "-" in expression:
            parts = expression.split("-")
            result = float(parts[0].strip())
            for p in parts[1:]:
                result -= float(p.strip())
            return f"{expression} = {result}"
        elif "*" in expression:
            parts = expression.split("*")
            result = float(parts[0].strip())
            for p in parts[1:]:
                result *= float(p.strip())
            return f"{expression} = {result}"
        elif "/" in expression:
            parts = expression.split("/")
            result = float(parts[0].strip())
            for p in parts[1:]:
                if float(p.strip()) == 0:
                    return "❌ خطا: تقسیم بر صفر مجاز نیست"
                result /= float(p.strip())
            return f"{expression} = {result}"
        elif "^" in expression:
            parts = expression.split("^")
            if len(parts) == 2:
                result = float(parts[0].strip()) ** float(parts[1].strip())
                return f"{parts[0]} ^ {parts[1]} = {result}"
        else:
            try:
                result = float(expression)
                return f"{expression} = {result}"
            except:
                return "❌ فرمت نامعتبر"
    except Exception as e:
        return f"❌ خطا: {str(e)}"
    return "❌ فرمت نامعتبر"


# ===== تابع جستجوی RAG =====
def rag_search(query: str) -> str:
    """جستجو در پایگاه داده‌ی مقالات و کتاب‌ها"""
    if not RAG_AVAILABLE:
        return "❌ سرویس جستجو در دسترس نیست. لطفاً کتابخانه‌های مورد نیاز را نصب کنید."

    try:
        docs = retriever.invoke(query)
        if not docs:
            return "📚 **نتیجه جستجو:** هیچ مطلب مرتبطی یافت نشد."

        result = f"📚 **نتایج جستجو از مقالات فیزیولوژی:**\n\n"
        for i, doc in enumerate(docs, 1):
            content = doc.page_content[:300] + "..." if len(doc.page_content) > 300 else doc.page_content
            result += f"--- بخش {i} ---\n{content}\n\n"
        return result
    except Exception as e:
        return f"❌ خطا در جستجو: {str(e)}"


# ===== Agent اصلی =====
def simple_agent(question: str) -> str:
    question_lower = question.lower()

    # ===== بخش ۱: ضربان قلب =====
    if "ضربان قلب" in question_lower or "مناطق" in question_lower:
        age_match = re.search(r'(\d+)\s*سال', question)
        age = int(age_match.group(1)) if age_match else 25
        hr_match = re.search(r'ضربان\s*قلب\s*استراحت\s*(\d+)', question)
        resting_hr = int(hr_match.group(1)) if hr_match else None
        zones = calculate_heart_rate_zones(age, resting_hr)
        result = f"📊 **مناطق ضربان قلب برای سن {age} سال**"
        if resting_hr:
            result += f" با ضربان استراحت {resting_hr}"
        result += ":\n\n"
        for zone, range_ in zones.items():
            result += f"• {zone}: {range_} bpm\n"
        result += "\n💡 **توصیه تمرینی:**\n"
        result += "• منطقه ۱-۲: گرم‌کردن و ریکاوری\n"
        result += "• منطقه ۳-۴: تمرینات هوازی و افزایش استقامت\n"
        result += "• منطقه ۵: تمرینات سرعتی و حداکثر توان\n"
        return result

    # ===== بخش ۲: برنامه تمرینی =====
    elif "تمرین" in question_lower or "برنامه" in question_lower:
        return """📋 **برای برنامه‌ی تمرینی شخصی‌سازی‌شده، لطفاً اطلاعات زیر را به صورت کامل بفرمایید:**

1. سن
2. وزن
3. قد
4. سطح آمادگی (مبتدی/متوسط/پیشرفته)
5. هدف (کاهش وزن/افزایش عضله/استقامت/عملکرد)

**مثال:** "سن من ۲۵ سالمه، وزن من ۷۰ کیلو، قد من ۱٫۷۵، سطح آمادگی متوسط، هدف افزایش استقامت"

پس از دریافت اطلاعات کامل، برنامه تمرینی شما را خواهم ساخت."""

    # ===== بخش ۳: کالری =====
    elif "کالری" in question_lower or "می‌سوزاند" in question_lower or "کالری مصرفی" in question_lower:
        weight_match = re.search(r'وزن\s*(\d+\.?\d*)', question)
        weight = float(weight_match.group(1)) if weight_match else None
        duration_match = re.search(r'(\d+\.?\d*)\s*دقیقه', question)
        duration = int(float(duration_match.group(1))) if duration_match else None
        if weight is None and duration is None:
            numbers = re.findall(r'(\d+\.?\d*)', question)
            if len(numbers) >= 2:
                if float(numbers[0]) < float(numbers[1]):
                    duration = int(float(numbers[0]))
                    weight = float(numbers[1])
                else:
                    weight = float(numbers[0])
                    duration = int(float(numbers[1]))
        activity = None
        for act in MET_VALUES.keys():
            if act in question:
                activity = act
                break
        if not activity:
            if "دویدن" in question:
                activity = "دویدن تند" if "تند" in question else "دویدن آهسته"
            elif "پیاده" in question or "پیاده‌روی" in question:
                activity = "پیاده‌روی تند" if "تند" in question else "پیاده‌روی آهسته"
            elif "شنا" in question:
                activity = "شنا"
            elif "دوچرخه" in question:
                activity = "دوچرخه تند" if "تند" in question else "دوچرخه آهسته"
            elif "طناب" in question:
                activity = "طناب‌زنی"
            elif "یوگا" in question:
                activity = "یوگا"
            elif "وزنه" in question:
                activity = "وزنه‌برداری"
            elif "فوتبال" in question:
                activity = "فوتبال"
            elif "بسکتبال" in question:
                activity = "بسکتبال"
            elif "والیبال" in question:
                activity = "والیبال"
        if activity and weight is not None and duration is not None:
            result = calculate_calories(activity, weight, duration)
            if "error" in result:
                return result["error"]
            return f"""🔥 **کالری مصرفی:**

• فعالیت: {result['activity']}
• وزن: {result['weight']} کیلوگرم
• مدت زمان: {result['duration']} دقیقه
• ضریب MET: {result['met']}

📊 **کالری مصرفی: {result['calories']} کالری**

💡 {result['message']}"""
        else:
            missing = []
            if not activity:
                missing.append("فعالیت")
            if weight is None:
                missing.append("وزن")
            if duration is None:
                missing.append("مدت زمان")
            return f"""📋 لطفاً اطلاعات زیر را کامل بگویید:
{', '.join(missing)} را مشخص کنید.

**مثال:** "دویدن تند ۳۰ دقیقه با وزن ۷۰ کیلو چند کالری می‌سوزاند؟"

**فعالیت‌های موجود:**
• پیاده‌روی آهسته/تند
• دویدن آهسته/تند
• شنا
• دوچرخه آهسته/تند
• طناب‌زنی
• یوگا
• وزنه‌برداری
• فوتبال - بسکتبال - والیبال"""

    # ===== بخش ۴: BMI =====
    elif "bmi" in question_lower or "شاخص توده" in question_lower or (
            "وزن" in question_lower and "قد" in question_lower):
        numbers = re.findall(r'(\d+\.?\d*)', question)
        if len(numbers) >= 2:
            weight = float(numbers[0])
            height = float(numbers[1])
            if height > 3:
                height = height / 100
            bmi = weight / (height ** 2)
            if bmi < 18.5:
                status = "کم‌وزن (Underweight)"
                advice = "⚠️ بهتر است با مشاور تغذیه صحبت کنید و وزن خود را افزایش دهید."
            elif 18.5 <= bmi < 25:
                status = "نرمال (Normal)"
                advice = "✅ وزن شما در محدوده‌ی ایده‌آل است. آن را حفظ کنید."
            elif 25 <= bmi < 30:
                status = "اضافه‌وزن (Overweight)"
                advice = "📌 کاهش ۵-۱۰ درصد وزن می‌تواند سلامت شما را بهبود بخشد."
            else:
                status = "چاق (Obese)"
                advice = "⚠️ توصیه می‌شود با پزشک مشورت کنید و برنامه‌ی کاهش وزن شروع کنید."
            return f"""📊 **نتیجه‌ی BMI شما:**

• BMI: {round(bmi, 1)}
• وضعیت: {status}
• توصیه: {advice}

📌 BMI بین ۱۸.۵ تا ۲۴.۹ نرمال محسوب می‌شود."""
        else:
            return "📋 لطفاً وزن و قد خود را به این صورت بگویید:\nمثال: 'وزن ۷۰ کیلو، قد ۱٫۷۵ متر' یا 'وزن 70، قد 175'"

    # ===== بخش ۵: آب‌وهوا =====
    elif "آب‌وهوا" in question_lower or "هوا" in question_lower:
        city_match = re.search(r'آب‌وهوای\s*(\w+)', question)
        if not city_match:
            city_match = re.search(r'هوای\s*(\w+)', question)
        if not city_match:
            city_match = re.search(r'(\w+)\s*چطوره', question)
        if city_match:
            city = city_match.group(1)
            return get_weather(city)
        else:
            return "📋 لطفاً نام شهر را بگویید، مثلاً:\n'آب‌وهوای تهران چطوره؟' یا 'هوای شیراز چطوره؟'"

    # ===== بخش ۶: ماشین‌حساب =====
    elif "ماشین حساب" in question_lower or "محاسبه" in question_lower or "ریشه" in question_lower or "sqrt" in question_lower or "√" in question:
        expression = question_lower
        expression = expression.replace("ریشه", "√").replace("sqrt", "√")
        expression = re.sub(r'(ماشین\s*حساب|محاسبه|چند\s*است|چقدر\s*است|حاصل\s*چیست)', '', expression)
        expression = expression.strip()

        if not expression:
            return """📋 **ماشین‌حساب پیشرفته**

من می‌توانم عملیات زیر را انجام دهم:
• جمع (+): مثال 'ماشین حساب ۱۲ + ۵'
• تفریق (-): مثال 'ماشین حساب ۲۰ - ۸'
• ضرب (*): مثال 'ماشین حساب ۶ * ۷'
• تقسیم (/): مثال 'ماشین حساب ۱۵ / ۳'
• توان (^): مثال 'ماشین حساب ۲ ^ ۴'
• جذر (√): مثال '√16' یا 'ریشه ۱۶'

لطفاً عبارت ریاضی خود را کامل وارد کنید."""

        result = calculate_expression(expression)
        return f"📊 **نتیجه:** {result}"

    # ===== بخش ۷: تبدیل تاریخ =====
    elif "تاریخ" in question_lower or "تبدیل تاریخ" in question_lower:
        date_match = re.search(r'(\d{4}[/\-]\d{1,2}[/\-]\d{1,2})', question)

        if not date_match:
            return """📋 **تبدیل تاریخ**

برای تبدیل تاریخ، یکی از فرمت‌های زیر را استفاده کنید:

**شمسی به میلادی:**
• 'تبدیل تاریخ ۱۴۰۴/۰۱/۱۵ به میلادی'
• 'تاریخ 1404/1/15 به میلادی'

**میلادی به شمسی:**
• 'تبدیل تاریخ 2025/04/05 به شمسی'
• 'تاریخ 2025-04-05 به شمسی'

لطفاً تاریخ را با فرمت سال/ماه/روز وارد کنید."""

        date_str = date_match.group(1)

        if "میلادی" in question_lower:
            return convert_date(date_str, "shamsi_to_miladi")
        elif "شمسی" in question_lower:
            return convert_date(date_str, "miladi_to_shamsi")
        else:
            return "📋 لطفاً مشخص کنید که تاریخ را به میلادی یا شمسی تبدیل کنم.\nمثال: 'تبدیل تاریخ ۱۴۰۴/۰۱/۱۵ به میلادی'"

    # ===== بخش ۸: جستجوی مقالات (RAG) =====
    elif "جستجو" in question_lower or "مقاله" in question_lower or "مطلب" in question_lower or "اطلاعات" in question_lower:
        if "فیزیولوژی" in question_lower or "ورزش" in question_lower or "قلب" in question_lower or "تنفس" in question_lower or "عضله" in question_lower:
            return rag_search(question)
        else:
            return "📚 برای جستجوی مقالات و مطالب علمی، سوال خود را درباره‌ی فیزیولوژی ورزشی بپرسید.\nمثال: 'اطلاعات درباره فیزیولوژی قلب' یا 'مقاله در مورد تنفس'"

    # ===== بخش ۹: پیش‌فرض =====
    else:
        return """❌ سوال را متوجه نشدم.

من می‌توانم در موارد زیر به شما کمک کنم:
• محاسبه‌ی مناطق ضربان قلب
• محاسبه‌ی BMI
• محاسبه‌ی کالری مصرفی فعالیت‌های ورزشی
• ارائه‌ی برنامه‌ی تمرینی
• دریافت آب‌وهوای شهرها
• محاسبات ریاضی (جمع، تفریق، ضرب، تقسیم، توان، جذر)
• تبدیل تاریخ شمسی به میلادی و برعکس
• جستجوی مقالات فیزیولوژی ورزشی

لطفاً سوال خود را دقیق‌تر بپرسید."""


# ===== بخش تست =====
if __name__ == "__main__":
    print("🧠 **دستیار هوشمند فیزیولوژی ورزشی**")
    print("=" * 60)

    test_questions = [
        "BMI من چنده؟ وزن 70 کیلو، قد 1.75 متر",
        "وزن 80 کیلو، قد 1.80 متر، BMI من چقدر است؟",
        "من ۲۵ سالمه و ضربان قلب استراحتم ۶۰ است. مناطق ضربان قلب من را محاسبه کن.",
        "دویدن تند ۳۰ دقیقه با وزن ۷۰ کیلو چند کالری می‌سوزاند؟",
        "شنا ۲۰ دقیقه با وزن ۶۵ کیلو چقدر کالری می‌سوزاند؟",
        "وزن من 72 و قدم 164 است bmi من چند است",
        "آب‌وهوای تهران چطوره؟",
        "ماشین حساب ۱۲ + ۵",
        "ماشین حساب ۲۰ - ۸",
        "ماشین حساب ۶ * ۷",
        "ماشین حساب ۱۵ / ۳",
        "ماشین حساب ۲ ^ ۴",
        "√16",
        "ریشه ۲۵",
        "تبدیل تاریخ ۱۴۰۴/۰۱/۱۵ به میلادی",
        "تبدیل تاریخ 2025/04/05 به شمسی",
        "اطلاعات درباره فیزیولوژی قلب",
        "مقاله در مورد تنفس",
        "جستجو در مورد عضلات",
        "سلام چطوری؟"
    ]

    for q in test_questions:
        print(f"\n📝 **سوال:** {q}")
        print("-" * 50)
        response = simple_agent(q)
        print(response)
        print("=" * 60)