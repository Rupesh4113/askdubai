"""
CivicResolve AI - Interactive Conversational Response Service
Generates contextual, multi-turn, multilingual advisory and dispute responses
grounded in UAE Federal Law No. 15 of 2020 and Dubai DET Consumer Protection directives.
Supports: English (en), Arabic (ar), Urdu (ur), Hindi (hi), Malayalam (ml), Filipino (fil).
"""
import re
from typing import Dict, Any, List, Optional, Tuple
from agents.llm_client import call_llm

def detect_language(text: str, declared_lang: Optional[str] = "en") -> str:
    """Detects script-based language if text clearly differs from declared language."""
    if declared_lang and declared_lang in ["ar", "ur", "hi", "ml", "fil"]:
        return declared_lang

    clean = text.strip()
    # Arabic / Urdu script
    if re.search(r"[\u0600-\u06FF]", clean):
        # Check for specific Urdu markers
        if re.search(r"(کیا|ہوں|ہیں|تھا|تھی|شکایت|کریں|والا|کے لیے)", clean):
            return "ur"
        return "ar"
    # Devanagari script (Hindi)
    if re.search(r"[\u0900-\u097F]", clean):
        return "hi"
    # Malayalam script
    if re.search(r"[\u0D00-\u0D7F]", clean):
        return "ml"
    
    return declared_lang if declared_lang in ["en", "ar", "ur", "hi", "ml", "fil"] else "en"


def is_advisory_or_inquiry(text: str) -> bool:
    """
    Determines if the user's message is an advisory inquiry, legal question,
    procedure request, or general dialogue rather than a detailed dispute narrative.
    """
    lower = text.strip().lower()
    
    # Short inquiries or specific advisory phrases
    advisory_patterns = [
        r"\b(advise|advice|can i advise|should i advise|inform|tell the company|formal notice)\b",
        r"\b(can i (file|complain|sue|report|take action|dispute|return|get refund))\b",
        r"\b(how (can|do|to) (i|we) (complain|file|resolve|contact|report|get refund|return))\b",
        r"\b(what (are my|is the) (rights|law|procedure|time limit|warranty))\b",
        r"\b(is (it legal|warranty mandatory|receipt required|return allowed))\b",
        r"\b(who (do i contact|is responsible|handles this))\b",
        r"\b(hello|hi|hey|good morning|good evening|help me|assist me|what can you do)\b",
        r"\bcompany can i advise\b"
    ]
    
    for pat in advisory_patterns:
        if re.search(pat, lower):
            return True

    # Multilingual advisory triggers
    # Arabic
    if re.search(r"(هل يمكنني|كيف اشتكي|ما هي حقوقي|إخطار الشركة|استشارة|نصيحة|حماية المستهلك|سلام عليكم|مرحبا|كيف اقدم شكوى)", text):
        return True
    # Urdu
    if re.search(r"(کیا میں|کیسے شکایت|میرے حقوق|دکان دار کو نوٹس|مشورہ|رہنمائی|کیا قانون ہے)", text):
        return True
    # Hindi
    if re.search(r"(क्या मैं|कैसे शिकायत|उपभोक्ता अधिकार|कानूनी नोटिस|सलाह|मदद चाहिए|क्या अधिकार हैं)", text):
        return True
    # Malayalam
    if re.search(r"(എനിക്ക് പരാതി|എങ്ങനെ പരാതിപ്പെടാം|അവകാശങ്ങൾ|സഹായം|നോട്ടീസ് നൽകാൻ)", text):
        return True
    # Filipino
    if re.search(r"(pwede ba|paano magreklamo|ano ang karapatan|humingi ng payo|abiso sa kumpanya)", lower):
        return True

    # Very short inputs without amounts/invoices are often inquiries
    if len(lower.split()) <= 6 and not re.search(r"\b(aed|dhs|inv|\d{3,})\b", lower):
        return True

    return False


def build_advisory_response(text: str, lang: str, merchant: Optional[str] = None) -> Tuple[str, List[str]]:
    """
    Constructs a comprehensive, legally grounded advisory response in the user's preferred language.
    Explains rights under UAE Federal Law No. 15 of 2020 and concrete steps to advise a merchant.
    """
    store_name = merchant or "the commercial supplier / merchant"
    
    if lang == "ar":
        reply = (
            "**نعم، بالتأكيد يمكنك إخطار الشركة ومطالبتها رسمياً بحقوقك كمستهلك.**\n\n"
            "وفقاً لأحكام **القانون الاتحادي رقم 15 لسنة 2020 بشأن حماية المستهلك** في دولة الإمارات ولائحته التنفيذية (قرار مجلس الوزراء رقم 66 لسنة 2023)، "
            "فإن لك الحق الكامل في اتخاذ الخطوات القانونية التالية:\n\n"
            "### 1. توجيه إخطار رسمي للشركة (مهلة تصحيح 48 إلى 72 ساعة):\n"
            "• **إلزام المزود بالإصلاح أو الاستبدال أو رد القيمة (المادة 10):** عند اكتشاف أي عيب بالسلعة أو عدم مطابقتها للمواصفات، يلتزم المزود بتصليحها أو استبدالها أو إرجاع ثمنها دون تحميلك أي تكاليف إضافية.\n"
            "• **التزام خدمات ما بعد البيع والضمان (المادة 12):** المزود ملزم قانوناً بالوفاء بضمان الصانع وتوفير قطع الغيار الأصلية.\n\n"
            "### 2. المستندات والأدلة المطلوبة:\n"
            "• الفاتورة الضريبية الأصلية المتضمنة الرقم الضريبي (TRN).\n"
            "• بطاقة أو شهادة الضمان (إن وجدت).\n"
            "• صور أو مقاطع توثق العيب أو المراسلات السابقة مع التاجر.\n\n"
            "### 3. ما بعد انقضاء المهلة (التصعيد للجهات الرسمية):\n"
            "إذا لم تستجب الشركة خلال 72 ساعة، يحق لك فوراً تقديم شكوى رسمية إلى **قطاع الرقابة التجارية وحماية المستهلك بدائرة الاقتصاد والسياحة بدبي (DET CCCP)** "
            "عبر البوابة الرسمية (`consumerrights.gov.ae`) أو الرقم المجاني (600 545555).\n\n"
            "📌 **ما الذي تم إعداده لك الآن؟**\n"
            "قام وكلاؤنا السبعة بصياغة **إخطار قانوني رسمي موجه للتاجر** و**ملف شكوى حكومي معتمد** في قسم **المراجعة والاعتماد (Review & Approval)**. "
            "يرجى تزويدي باسم المتجر، أو قيمة الشراء، أو إرفاق الفاتورة لتخصيص الإخطار بالكامل."
        )
        questions = [
            "ما هو اسم الشركة أو المتجر المعني بدبي؟",
            "هل تملك الفاتورة الضريبية أو إيصال الدفع؟",
            "ما هو نوع العيب أو الخلاف (منتج معيب، تأخير تسليم، رفض ضمان، أم استرداد)؟"
        ]
        return reply, questions

    elif lang == "ur":
        reply = (
            "**جی ہاں، آپ بالکل کمپنی کو باضابطہ طور پر مطلع کر سکتے ہیں اور اپنے قانونی حقوق کا تقاضا کر سکتے ہیں۔**\n\n"
            "متحدہ عرب امارات کے **وفاقی قانون برائے تحفظِ صارفین (Federal Law No. 15 of 2020)** اور کابینہ کے فیصلے نمبر 66 (2023) کے تحت، "
            "ہر صارف کو قانونی تحفظ حاصل ہے اور آپ درج ذیل طریقے سے کارروائی کر سکتے ہیں:\n\n"
            "### 1. دکان دار کو قانونی نوٹس بھیجنا (48 سے 72 گھنٹے کی مہلت):\n"
            "• **تبدیلی، مرمت یا رقم کی واپسی (شق 10):** اگر سامان میں خرابی ہو یا وہ معیار کے مطابق نہ ہو، تو دکان دار بغیر کسی اضافی خرچ کے اسے ٹھیک کرنے، نیا دینے یا مکمل رقم واپس کرنے کا پابند ہے۔\n"
            "• **وارنٹی اور بعد از فروخت خدمات (شق 12):** کمپنی وارنٹی فراہم کرنے اور پرزے مہیا کرنے کی قانونی طور پر پابند ہے۔\n\n"
            "### 2. ضروری ثبوت اور دستاویزات:\n"
            "• دکان کی ٹیکس انوائس جس پر TRN نمبر درج ہو۔\n"
            "• وارنٹی کارڈ اور نقص کی تصاویر یا پیغامات۔\n\n"
            "### 3. سرکاری کارروائی اور شکایت کا اندراج:\n"
            "اگر کمپنی 72 گھنٹوں میں حل نہ کرے تو آپ براہ راست **دبئی ڈیپارٹمنٹ آف اکنامی اینڈ ٹورازم (DET - Consumer Rights)** کے پورٹل "
            "(`consumerrights.gov.ae`) یا ہیلپ لائن (600 545555) پر شکایت درج کروا سکتے ہیں۔\n\n"
            "📌 **ہمارے سسٹم نے کیا تیار کیا ہے؟**\n"
            "ہمارے 7 ایجنٹس نے **Review & Approval** ٹیب میں دکان دار کے نام قانونی نوٹس اور سرکاری شکایت کا فارم تیار کر دیا ہے۔ "
            "براہ کرم کمپنی کا نام اور مسئلہ بتائیں یا انوائس اپلوڈ کریں تاکہ اسے حتمی شکل دی جا سکے۔"
        )
        questions = [
            "اس دکان یا کمپنی کا نام کیا ہے؟",
            "کیا آپ کے پاس خریداری کا بل یا رسید موجود ہے؟",
            "مسئلہ کیا ہے (خراب پروڈکٹ، وارنٹی کا انکار، یا تاخیر)؟"
        ]
        return reply, questions

    elif lang == "hi":
        reply = (
            "**हाँ, आप निश्चित रूप से कंपनी को औपचारिक कानूनी नोटिस दे सकते हैं और समाधान मांग सकते हैं।**\n\n"
            "**यूएई संघीय उपभोक्ता संरक्षण कानून संख्या 15 (2020)** और कैबिनेट निर्णय संख्या 66 (2023) के तहत दुबई और पूरे यूएई में उपभोक्ताओं को पूर्ण कानूनी सुरक्षा प्राप्त है। "
            "आप निम्न प्रकार से कदम उठा सकते हैं:\n\n"
            "### 1. कंपनी को औपचारिक मांग पत्र (48 से 72 घंटे की समय-सीमा):\n"
            "• **मुफ्त रिपेयर, रिप्लेसमेंट या पूरा रिफंड (धारा 10):** यदि उत्पाद में कोई खराबी या विनिर्माण दोष है, तो विक्रेता बिना किसी अतिरिक्त शुल्क के उसे बदलने या पूरा पैसा वापस करने के लिए बाध्य है।\n"
            "• **वारंटी सुरक्षा (धारा 12):** निर्माता और विक्रेता अधिकृत वारंटी तथा मूल स्पेयर पार्ट्स देने के लिए कानूनन बाध्य हैं।\n\n"
            "### 2. आवश्यक साक्ष्य व दस्तावेज़:\n"
            "• टीआरएन (TRN) युक्त मूल टैक्स इनवॉइस/रसीद।\n"
            "• वारंटी कार्ड और खराबी का फोटो या पूर्व संदेश।\n\n"
            "### 3. सरकारी शिकायत दर्ज करना:\n"
            "यदि कंपनी 72 घंटों में समाधान नहीं करती, तो आप **दुबई आर्थिक एवं पर्यटन विभाग (DET CCCP)** के आधिकारिक पोर्टल "
            "(`consumerrights.gov.ae`) या टोल-फ्री 600 545555 पर शिकायत दर्ज कर सकते हैं।\n\n"
            "📌 **वर्तमान स्थिति:**\n"
            "हमारे 7 AI एजेंट्स ने **Review & Approval** टैब में कानूनी मांग पत्र (Merchant Notice) और सरकारी शिकायत डॉसियर तैयार कर दिया है। "
            "कंपनी का नाम, लेन-देन राशि साझा करें या इनवॉइस अपलोड करें ताकि इसे तुरंत अनुकूलित किया जा सके।"
        )
        questions = [
            "कंपनी अथवा विक्रेता का नाम क्या है?",
            "क्या आपके पास खरीद रसीद या टैक्स इनवॉइस उपलब्ध है?",
            "समस्या की प्रकृति क्या है (खराब सामान, वारंटी विवाद, या रिफंड इनकार)?"
        ]
        return reply, questions

    elif lang == "ml":
        reply = (
            "**അതെ, യുഎഇ ഉപഭോക്തൃ സംരക്ഷണ നിയമപ്രകാരം നിങ്ങൾക്ക് കമ്പനിക്ക് ഔദ്യോഗികമായി നോട്ടീസ് നൽകാനും അവകാശങ്ങൾ ആവശ്യപ്പെടാനും പൂർണ്ണ അധികാരമുണ്ട്.**\n\n"
            "**യുഎഇ ഫെഡറൽ നിയമം നമ്പർ 15 (2020)** ഒപ്പം കാബിനറ്റ് ഉത്തരവ് നമ്പർ 66 (2023) പ്രകാരം ഉപഭോക്താക്കൾക്ക് താഴെ പറയുന്ന സംരക്ഷണം ലഭിക്കുന്നു:\n\n"
            "### 1. വ്യാപാരിക്ക് ഔദ്യോഗിക നോട്ടീസ് (48 - 72 മണിക്കൂർ സമയം):\n"
            "• **ആർട്ടിക്കിൾ 10 (റീഫണ്ട് അല്ലെങ്കിൽ റീപ്ലേസ്മെന്റ്):** സാധനത്തിന് നിർമ്മാണ തകരാറുണ്ടെങ്കിൽ സൗജന്യമായി മാറ്റി നൽകാനോ മുഴുവൻ തുകയും തിരികെ നൽകാനോ വ്യാപാരി ബാധ്യസ്ഥനാണ്.\n"
            "• **ആർട്ടിക്കിൾ 12 (വാറന്റി സേവനം):** അംഗീകൃത വാറന്റിയും സ്പെയർ പാർട്സുകളും ഉറപ്പാക്കേണ്ടതുണ്ട്.\n\n"
            "### 2. ആവശ്യമായ രേഖകൾ:\n"
            "• TRN ഉള്ള ഒറിജിനൽ ടാക്സ് ഇൻവോയ്സ് അല്ലെങ്കിൽ രസീത്.\n"
            "• വാറന്റി കാർഡും തകരാർ കാണിക്കുന്ന ഫോട്ടോകളും.\n\n"
            "### 3. ദുബായ് സർക്കാർ തലത്തിലുള്ള പരാതി:\n"
            "വ്യാപാരി പരിഹാരം നൽകിയില്ലെങ്കിൽ **ദുബായ് ഇക്കണോമി ആൻഡ് ടൂറിസം വകുപ്പ് (DET CCCP - consumerrights.gov.ae)** അല്ലെങ്കിൽ 600 545555 വഴി പരാതി നൽകാം.\n\n"
            "📌 **തയ്യാറാക്കിയ രേഖകൾ:**\n"
            "നിങ്ങൾക്കായി ഞങ്ങളുടെ 7 ഏജന്റുകൾ **Review & Approval** ടാബിൽ വ്യാപാരിക്കുള്ള നോട്ടീസും ഔദ്യോഗിക പരാതിയും തയ്യാറാക്കിയിട്ടുണ്ട്. ഇൻവോയ്സ് വിവരങ്ങൾ നൽകി ഇത് പൂർത്തിയാക്കാം."
        )
        questions = [
            "ഏത് കമ്പനിയിൽ നിന്നാണ് സാധനം വാങ്ങിയത്?",
            "പർച്ചേസ് ഇൻവോയ്സ് നിങ്ങളുടെ പക്കലുണ്ടോ?",
            "പ്രശ്നം എന്താണെന്ന് വ്യക്തമാക്കാമോ (തകരാർ, വാറന്റി, അല്ലെങ്കിൽ ഡെലിവറി തടസ്സം)?"
        ]
        return reply, questions

    elif lang == "fil":
        reply = (
            "**Oo, tiyak na maaari mong padalhan ng pormal na abiso (legal demand notice) ang kumpanya.**\n\n"
            "Sa ilalim ng **UAE Federal Law No. 15 of 2020 on Consumer Protection** at Cabinet Decision No. 66 of 2023, "
            "protektado ang lahat ng mamimili sa Dubai. Narito ang mga nararapat mong gawin:\n\n"
            "### 1. Magpadala ng Pormal na Abiso (48 hanggang 72 oras na palugit):\n"
            "• **Artikulo 10 (Kumpuni, Pagpapalit, o Buong Refund):** Kung may depekto ang produkto o hindi tugma sa napagkasunduan, obligado ang merchant na palitan o ibalik ang buong bayad nang walang bawas.\n"
            "• **Artikulo 12 (Serbisyo sa Warranty):** Obligado silang tuparin ang warranty at magbigay ng orihinal na piyesa.\n\n"
            "### 2. Mga Katibayan at Dokumento:\n"
            "• Tax Invoice na may Tax Registration Number (TRN).\n"
            "• Warranty card at litrato ng depekto o palitan ng mensahe.\n\n"
            "### 3. Opisyal na Pagsumite sa Pamahalaan:\n"
            "Kung hindi tutugon ang merchant sa loob ng 72 oras, maaari kang maghain ng opisyal na reklamo sa "
            "**Dubai Department of Economy and Tourism (DET CCCP)** sa `consumerrights.gov.ae` o tumawag sa 600 545555.\n\n"
            "📌 **Inihanda ng CivicResolve AI:**\n"
            "Nakahanda na ang iyong formal notice at opisyal na dossier sa **Review & Approval** tab. Sabihin ang pangalan ng kumpanya at depekto para makumpleto ito."
        )
        questions = [
            "Ano ang pangalan ng kumpanya o tindahan sa Dubai?",
            "Mayroon ka bang kopya ng opisyal na resibo o tax invoice?",
            "Ano ang eksaktong naging problema sa produkto o serbisyo?"
        ]
        return reply, questions

    else: # English default
        reply = (
            "**Yes, absolutely. Under UAE consumer protection laws, you have the full legal right to formally advise and issue a statutory demand notice to the company.**\n\n"
            "Under **UAE Federal Law No. 15 of 2020 on Consumer Protection** and its Executive Regulations (**Cabinet Decision No. 66 of 2023**), "
            "all commercial suppliers operating in Dubai and the UAE are legally bound to uphold consumer guarantees. Here is how you can advise and resolve this:\n\n"
            "### 1. Issue a Formal Statutory Demand Notice (48 to 72-Hour Cure Window)\n"
            f"Before government escalation, formally notify {store_name} in writing. By law:\n"
            "• **Article 10 (Repair, Replacement, or Full Refund):** The supplier must immediately repair, replace, or refund the purchase price at no extra cost if any manufacturing defect, failure to perform, or non-conformity is found.\n"
            "• **Article 12 (Mandatory Warranty & After-Sales Obligations):** Suppliers cannot disclaim statutory warranty rights or delay repair beyond reasonable manufacturer timelines.\n"
            "• **Article 17 (Prohibition of Misleading Terms):** 'No refund / No exchange' clauses on defective goods are strictly illegal under UAE law.\n\n"
            "### 2. Gather Critical Statutory Evidence\n"
            "To ensure 100% legal enforceability, ensure you have:\n"
            "• The **Official Tax Invoice** containing the merchant's 15-digit TRN.\n"
            "• Warranty documentation, serial numbers, and photos/videos of the fault.\n"
            "• Timestamped communication logs (emails, WhatsApp, service center receipts).\n\n"
            "### 3. Regulatory Escalation (If Unresolved after 72h)\n"
            "If the merchant refuses or remains non-responsive, the matter escalates immediately to the **Dubai Department of Economy and Tourism (DET) - Commercial Compliance & Consumer Protection Sector (CCCP)** "
            "via `consumerrights.gov.ae`, the Dubai Consumer Smart App, or toll-free at **600 545555**.\n\n"
            "📌 **Action Ready in Review & Approval Tab:**\n"
            "Our 7 specialist agents have automatically drafted your **Formal Merchant Demand Notice** and **Official Government Filing Dossier** under the **Review & Approval** tab. "
            "You can review, copy, or authorize submission right now. Tell me the merchant name, dispute amount, or upload your invoice to fine-tune it!"
        )
        questions = [
            "What is the name of the merchant or company in Dubai?",
            "Do you have the tax invoice or proof of purchase?",
            "What specific remedy do you require (full refund, free replacement, or repair)?"
        ]
        return reply, questions


def build_dispute_response(
    complaint_data: Dict[str, Any],
    rights_info: Dict[str, Any],
    action_package: Optional[Dict[str, Any]],
    lang: str
) -> Tuple[str, List[str]]:
    """
    Constructs an interactive, empathetic, and detailed response for an active dispute
    in the user's preferred language, with legal articles, merchant details, and next steps.
    """
    cat = complaint_data.get("category", "other")
    cat_label = complaint_data.get("category_label", "Consumer Dispute")
    merchant = complaint_data.get("merchant") or "the merchant / supplier"
    amount = complaint_data.get("amount")
    currency = complaint_data.get("currency", "AED")
    amount_str = f"{currency} {amount:,.2f}" if amount else "as stated on purchase invoice"
    desc = complaint_data.get("problem_description") or ""
    authority = rights_info.get("primary_authority", "Dubai Department of Economy and Tourism (DET CCCP)")

    if lang == "ar":
        reply = (
            f"لقد قمت بتحليل مشكلتك وتصنيفها بدقة كـ **{cat_label}** ضد **{merchant}**.\n\n"
            f"### ⚖️ الأساس القانوني لحقوقك في دولة الإمارات:\n"
            f"بموجب **القانون الاتحادي رقم 15 لسنة 2020 ولائحته التنفيذية (قرار مجلس الوزراء رقم 66 لسنة 2023)**، تقع هذه المعاملة تحت اختصاص **{authority}**:\n"
            f"• **المادة 10 (الالتزام بالاستبدال أو الاسترداد):** إذا وجد أي عيب في السلعة، يلزم المزود باستبدالها أو إصلاحها أو رد قيمتها بالكامل دون مقابل.\n"
            f"• **المادة 12 (خدمات ما بعد البيع والضمان):** المزود ملزم بتقديم خدمات الصيانة وقطع الغيار طوال فترة الضمان القانوني.\n"
            f"• **المادة 17:** بطلان أي شروط تعسفية أو عبارات 'البضاعة لا ترد ولا تستبدل' في حال وجود عيب مصنعي.\n\n"
            f"### 📋 ملخص التقييم والبيانات:\n"
            f"• **المزود / التاجر:** {merchant}\n"
            f"• **القيمة المطالب بها:** {amount_str}\n"
            f"• **الإجراء الموصى به:** توجيه إخطار رسمي للتاجر خلال 48-72 ساعة، يليه فتح ملف شكوى رسمي لدى اقتصادية دبي.\n\n"
            f"✅ **جاهز للمراجعة والاعتماد:**\n"
            f"تمت صياغة **ملف الشكوى الحكومي المعتمد** و**الإخطار القانوني للتاجر** بنجاح. يمكنك الانتقال إلى قسم **المراجعة والاعتماد (Review & Approval)** لمراجعتها ونسخها بضغطة زر."
        )
        questions = [
            "هل وافق المتجر على استلام المنتج للفحص أم رفض الطلب مباشرة؟",
            "هل ترغب في طلب استرداد مالي كامل أم استبدال بمنتج جديد مطابق؟"
        ]
        return reply, questions

    elif lang == "ur":
        reply = (
            f"میں نے آپ کے مسئلے کا تفصیلی جائزہ لیا ہے اور اسے **{cat_label}** کے تحت رجسٹر کیا ہے (مد مقابل: **{merchant}**).\n\n"
            f"### ⚖️ متحدہ عرب امارات کے قوانین کے تحت آپ کے حقوق:\n"
            f"**وفاقی قانون برائے تحفظِ صارفین (Federal Law No. 15 of 2020)** کے تحت یہ معاملہ **{authority}** کے دائرہ اختیار میں آتا ہے:\n"
            f"• **شق 10 (مرمت، تبدیلی یا رقم کی واپسی):** اگر پروڈکٹ میں کوئی خرابی پائی جائے تو دکان دار بغیر کسی اضافی فیس کے مرمت، تبدیلی یا رقم واپس کرنے کا پابند ہے۔\n"
            f"• **شق 12 (وارنٹی کی پابندی):** کمپنی قانونی وارنٹی اور بعد از فروخت خدمات مہیا کرنے کی ذمہ دار ہے۔\n"
            f"• **شق 17:** عیب دار اشیاء پر 'نہ واپسی نہ تبدیلی' کا اصول قانوناً باطل ہے۔\n\n"
            f"### 📋 کیس کا جائزہ:\n"
            f"• **دکان / وینڈر:** {merchant}\n"
            f"• **متنازع رقم:** {amount_str}\n"
            f"• **اگلا قدم:** دکان دار کو 48 سے 72 گھنٹے کا قانونی نوٹس، بصورتِ دیگر ڈی ای ٹی (DET) کے پاس باقاعدہ شکایت۔\n\n"
            f"✅ **دستاویزات تیار ہیں:**\n"
            f"آپ کی قانونی نوٹس اور سرکاری شکایت کا ڈرافٹ **Review & Approval** ٹیب میں تیار کر دیا گیا ہے۔ آپ اسے ابھی چیک اور منظور کر سکتے ہیں۔"
        )
        questions = [
            "کیا دکان دار نے کوئی تحریری جواب یا انکار کا میسج دیا ہے؟",
            "کیا آپ رقم کی واپسی چاہتے ہیں یا نیا پروڈکٹ؟"
        ]
        return reply, questions

    elif lang == "hi":
        reply = (
            f"मैंने आपके मामले का विस्तृत विश्लेषण किया है और इसे **{cat_label}** के रूप में वर्गीकृत किया है (प्रतिवादी: **{merchant}**)।\n\n"
            f"### ⚖️ यूएई उपभोक्ता संरक्षण कानून के तहत आपके अधिकार:\n"
            f"**यूएई संघीय कानून संख्या 15 (2020)** तथा कैबिनेट निर्णय संख्या 66 (2023) के अनुसार यह मामला **{authority}** के अधिकार क्षेत्र में आता है:\n"
            f"• **धारा 10 (रिपेयर, रिप्लेसमेंट या पूरा रिफंड):** यदि खरीदे गए उत्पाद में कोई खराबी है, तो विक्रेता बिना किसी अतिरिक्त लागत के उसे बदलने, ठीक करने या पूरा पैसा वापस करने के लिए बाध्य है।\n"
            f"• **धारा 12 (वारंटी सेवाएं):** विक्रेता निर्धारित वारंटी का सम्मान करने और स्पेयर पार्ट्स देने का कानूनी पाबंद है।\n"
            f"• **धारा 17:** दोषपूर्ण उत्पाद पर 'नो रिटर्न/नो एक्सचेंज' की शर्त कानूनन अमान्य है।\n\n"
            f"### 📋 विवाद सारांश:\n"
            f"• **विक्रेता / स्टोर:** {merchant}\n"
            f"• **दावा राशि:** {amount_str}\n"
            f"• **अनुशंसित कार्रवाई:** व्यापारी को 48-72 घंटे का वैधानिक नोटिस, जिसके बाद दुबई डीईटी (DET CCCP) में आधिकारिक शिकायत।\n\n"
            f"✅ **दस्तावेज़ तैयार हैं:**\n"
            f"आपका औपचारिक मांग पत्र और आधिकारिक शिकायत डॉसियर **Review & Approval** टैब में तैयार कर दिया गया है। आप इसे एक क्लिक में कॉपी व अधिकृत कर सकते हैं।"
        )
        questions = [
            "क्या स्टोर ने लिखित में रिफंड देने से मना किया है?",
            "क्या आप पूरा रिफंड चाहते हैं या नया रिप्लेसमेंट?"
        ]
        return reply, questions

    elif lang == "ml":
        reply = (
            f"നിങ്ങളുടെ പ്രശ്നം വിശദമായി പരിശോധിക്കുകയും **{cat_label}** എന്ന വിഭാഗത്തിൽ ഉൾപ്പെടുത്തുകയും ചെയ്തിരിക്കുന്നു (എതിർകക്ഷി: **{merchant}**).\n\n"
            f"### ⚖️ യുഎഇ നിയമപ്രകാരമുള്ള നിങ്ങളുടെ അവകാശങ്ങൾ:\n"
            f"**യുഎഇ ഫെഡറൽ ഉപഭോക്തൃ സംരക്ഷണ നിയമം നമ്പർ 15 (2020)** പ്രകാരം ഇത് **{authority}** ന്റെ അധികാരപരിധിയിൽ വരുന്നതാണ്:\n"
            f"• **ആർട്ടിക്കിൾ 10:** സാധനത്തിന് തകരാറുണ്ടെങ്കിൽ സൗജന്യമായി നന്നാക്കാനോ, മാറ്റി നൽകാനോ, മുഴുവൻ പണം നൽകാനോ വ്യാപാരി ബാധ്യസ്ഥനാണ്.\n"
            f"• **ആർട്ടിക്കിൾ 12:** അംഗീകൃത വാറന്റിയും സ്പെയർ പാർട്സുകളും ഉറപ്പാക്കേണ്ടതുണ്ട്.\n\n"
            f"### 📋 കേസ് വിവരങ്ങൾ:\n"
            f"• **വ്യാപാരി:** {merchant}\n"
            f"• **തുക:** {amount_str}\n"
            f"• **അടുത്ത നടപടി:** വ്യാപാരിക്ക് 48-72 മണിക്കൂർ ലീഗൽ നോട്ടീസ് നൽകുക, പരിഹാരമില്ലെങ്കിൽ ദുബായ് DET വഴി ഔദ്യോഗിക പരാതി.\n\n"
            f"✅ **ഡ്രാഫ്റ്റ് തയ്യാറാണ്:**\n"
            f"നിങ്ങൾക്കുള്ള ലീഗൽ ഡിമാൻഡ് നോട്ടീസും ഔദ്യോഗിക പരാതിയും **Review & Approval** ടാബിൽ തയ്യാറാക്കിയിട്ടുണ്ട്."
        )
        questions = [
            "വ്യാപാരിയുടെ ഭാഗത്തുനിന്നും എന്തെങ്കിലും മറുപടി ലഭിച്ചിരുന്നോ?",
            "പണം തിരികെ ലഭിക്കാനാണോ അതോ പുതിയ സാധനം ലഭിക്കാനാണോ താത്പര്യം?"
        ]
        return reply, questions

    elif lang == "fil":
        reply = (
            f"Sinuri ko ang iyong isyu at ikinategorya ito bilang **{cat_label}** laban sa **{merchant}**.\n\n"
            f"### ⚖️ Ang Iyong mga Karapatan sa Ilalim ng Batas ng UAE:\n"
            f"Sa ilalim ng **UAE Federal Law No. 15 of 2020** at Cabinet Decision No. 66 of 2023, saklaw ito ng **{authority}**:\n"
            f"• **Artikulo 10 (Kumpuni, Pagpapalit, o Buong Refund):** Kung may depekto ang produkto, obligado ang nagtinda na palitan ito o ibalik ang buong bayad nang walang singil.\n"
            f"• **Artikulo 12 (Serbisyo sa Warranty):** Obligado silang tuparin ang garantiya ng tagagawa at magbigay ng orihinal na piyesa.\n\n"
            f"### 📋 Buod ng Kaso:\n"
            f"• **Tindahan / Merchant:** {merchant}\n"
            f"• **Halagang Sangkot:** {amount_str}\n"
            f"• **Susunod na Hakbang:** Pormal na 72-hour notice sa merchant, kasunod ang pagdulog sa Dubai DET CCCP.\n\n"
            f"✅ **Nakahanda na ang Dokumento:**\n"
            f"Nasa **Review & Approval** tab na ang iyong pormal na demand notice at opisyal na complaint dossier. Maaari mo itong suriin at kopyahin ngayon."
        )
        questions = [
            "Mayroon ka bang natanggap na nakasulat na pagtanggi mula sa merchant?",
            "Nais mo ba ng buong refund o bagong kapalit na unit?"
        ]
        return reply, questions

    else: # English default
        reply = (
            f"I have thoroughly reviewed your dispute regarding **{cat_label}** with **{merchant}**.\n\n"
            f"### ⚖️ Statutory Legal Protections under UAE Law:\n"
            f"Under **UAE Federal Law No. 15 of 2020 on Consumer Protection** and its Executive Regulations (**Cabinet Decision No. 66 of 2023**), "
            f"this matter falls directly under the jurisdiction of the **{authority}**:\n"
            f"• **Article 10 (Mandatory Repair, Replacement, or Full Refund):** The merchant is legally obligated to repair, replace the good with a defect-free unit, or issue a complete refund at the consumer's discretion without imposing restocking fees or vouchers.\n"
            f"• **Article 12 (After-Sales Services & Warranty Fulfillment):** The supplier must honor all terms of the statutory warranty and ensure the availability of certified spare parts.\n"
            f"• **Article 17 (Unfair Terms):** Any merchant disclaimer stating 'No Returns or Exchanges on Discounted / Opened Items' is null and void when a genuine manufacturing defect is present.\n\n"
            f"### 📋 Factual Assessment & Evidence Summary:\n"
            f"• **Respondent Commercial Establishment:** {merchant}\n"
            f"• **Disputed Financial Exposure:** {amount_str}\n"
            f"• **Enforcement Authority:** {authority}\n"
            f"• **Recommended Action Strategy:** Issue the statutory 48 to 72-hour formal demand notice. If unresolved, initiate immediate escalation via Dubai Consumer Protection (`consumerrights.gov.ae` / 600 545555).\n\n"
            f"✅ **Legal Action Package Ready:**\n"
            f"Our 7 agents have drafted your **Statutory Merchant Demand Notice** and **Official Government Filing Dossier** under the **Review & Approval** tab. "
            f"You can review, copy to clipboard, or approve it for official submission."
        )
        questions = [
            "Did the merchant provide a written refusal or service inspection report?",
            "Are you seeking an immediate full refund or a brand-new replacement unit?",
            "Do you have the tax invoice with the merchant's 15-digit TRN?"
        ]
        return reply, questions


def generate_interactive_chat_response(
    message: str,
    language: Optional[str] = "en",
    pipeline_result: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Main entry point: generates a fine, contextual conversational response
    including details, explanations, and action items in the user's preferred language.
    """
    effective_lang = detect_language(message, language)
    complaint = (pipeline_result and pipeline_result.get("complaint")) or {}
    rights = (pipeline_result and pipeline_result.get("rights")) or {}
    action_pkg = pipeline_result and pipeline_result.get("action_package")

    # Check if this is an advisory query or general question
    if is_advisory_or_inquiry(message):
        merchant = complaint.get("merchant")
        reply, follow_ups = build_advisory_response(message, effective_lang, merchant=merchant)
        category = "consumer_advisory_inquiry"
        confidence = 0.95
        jurisdiction = "Dubai Department of Economy and Tourism (DET - Consumer Rights CCCP)"
        next_step = "gather_evidence_and_details"
    else:
        reply, follow_ups = build_dispute_response(complaint, rights, action_pkg, effective_lang)
        category = complaint.get("category", "other")
        confidence = complaint.get("confidence", 0.85)
        jurisdiction = rights.get("jurisdiction", "Dubai Department of Economy and Tourism (DET CCCP)")
        next_step = pipeline_result.get("next_step", "awaiting_user_approval") if pipeline_result else "review"

    return {
        "reply_text": reply,
        "complaint_category": category,
        "confidence": confidence,
        "jurisdiction": jurisdiction,
        "next_step": next_step,
        "follow_up_questions": follow_ups,
        "language_applied": effective_lang
    }
