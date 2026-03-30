from django.shortcuts import render
from .models import NewsPrediction
import joblib
import requests

# Load ML models
news_model = joblib.load("ml_model/news_model.pkl")
news_vectorizer = joblib.load("ml_model/news_vectorizer.pkl")

sms_model = joblib.load("ml_model/sms_model.pkl")
sms_vectorizer = joblib.load("ml_model/sms_vectorizer.pkl")


# -------------------------
# 🔥 REAL-TIME NEWS VERIFY
# -------------------------
def verify_news(query):

    API_KEY = "1a61992456e34afe831ec383b1284b9e"   

    url = f"https://newsapi.org/v2/everything?q={query}&apiKey={API_KEY}"

    try:
        response = requests.get(url)
        data = response.json()

        articles = []

        if data.get("status") == "ok" and data.get("totalResults") > 0:

            for item in data["articles"][:3]:
                articles.append({
                    "title": item["title"],
                    "url": item["url"],
                    "source": item["source"]["name"]
                })

            return True, articles

        else:
            return False, []

    except:
        # ✅ ERROR HANDLING (VERY IMPORTANT)
        return False, []


# -------------------------
# 🧠 ML PREDICTION
# -------------------------
def predict_text(text):

    text_lower = text.lower()
    words = text_lower.split()

    # Spam keywords
    spam_keywords = [
        "click link","winner","won","prize",
        "lottery","free iphone","urgent",
        "verify account"
    ]

    for word in spam_keywords:
        if word in text_lower:
            return "Spam Message", 95

    # News keywords
    news_keywords = [
        "government","president","minister",
        "scientists","research","study",
        "vaccine","election","policy",
        "university","climate","economy"
    ]

    for word in news_keywords:
        if word in words:
            vector = news_vectorizer.transform([text])
            prediction = news_model.predict(vector)[0]
            prob = news_model.predict_proba(vector).max() * 100
            return prediction, round(prob, 2)

    # Short headline
    if len(words) <= 6:
        vector = news_vectorizer.transform([text])
        prediction = news_model.predict(vector)[0]
        prob = news_model.predict_proba(vector).max() * 100
        return prediction, round(prob, 2)

    # SMS detection
    if len(words) < 12:
        vector = sms_vectorizer.transform([text])
        prediction = sms_model.predict(vector)[0]
        prob = sms_model.predict_proba(vector).max() * 100
        return prediction, round(prob, 2)

    # Default news
    vector = news_vectorizer.transform([text])
    prediction = news_model.predict(vector)[0]
    prob = news_model.predict_proba(vector).max() * 100
    return prediction, round(prob, 2)


# -------------------------
# 🏠 HOME PAGE
# -------------------------
def home(request):

    news = ""
    prediction = None
    confidence = None
    explanation = None
    is_verified = None
    articles = []

    if request.method == "POST":

        news = request.POST.get("news")

        # Short input check
        if len(news.split()) < 4:
            prediction = "⚠ Please enter a longer news sentence"
            confidence = 0
            explanation = "Input text too short"
            is_verified = None
            articles = []

            return render(request, "index.html", {
                "prediction": prediction,
                "confidence": confidence,
                "explanation": explanation,
                "is_verified": is_verified,
                "articles": articles,
                "news": news
            })

        # ML Prediction
        prediction, confidence = predict_text(news)

        # Real-time verification
        is_verified, articles = verify_news(news)

        # 🔥 FINAL SMART DECISION
        if is_verified:
            prediction = "Real News"
            confidence = max(confidence, 85)

        elif not is_verified and prediction == "Real News":
            prediction = "Suspicious News"

        # Explanation logic
        suspicious_words = [
            "secret","conspiracy","shocking",
            "miracle","exposed","breaking",
            "urgent","lottery","winner"
        ]

        explanation = "No suspicious keywords detected"

        for word in suspicious_words:
            if word in news.lower():
                explanation = f"Suspicious keyword detected: {word}"
                break

        # Save to DB
        NewsPrediction.objects.create(
            text=news,
            result=prediction,
            confidence=confidence
        )

    return render(request, "index.html", {
        "prediction": prediction,
        "confidence": confidence,
        "explanation": explanation,
        "is_verified": is_verified,
        "articles": articles,
        "news": news
    })


# -------------------------
# 📜 HISTORY PAGE
# -------------------------
def history(request):

    predictions = NewsPrediction.objects.all().order_by('-created_at')

    return render(request, "history.html", {
        "predictions": predictions
    })


# -------------------------
# 📊 DASHBOARD PAGE
# -------------------------
def dashboard(request):

    total = NewsPrediction.objects.count()

    fake_news = NewsPrediction.objects.filter(result="Fake News").count()
    real_news = NewsPrediction.objects.filter(result="Real News").count()

    spam_sms = NewsPrediction.objects.filter(result="Spam Message").count()
    legit_sms = NewsPrediction.objects.filter(result="Legitimate Message").count()

    return render(request, "dashboard.html", {
        "total": total,
        "fake_news": fake_news,
        "real_news": real_news,
        "spam_sms": spam_sms,
        "legit_sms": legit_sms
    })