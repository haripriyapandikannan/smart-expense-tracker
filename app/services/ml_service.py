import re
from typing import Optional
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline

from app.models.transaction import Transaction


# Curated Indian-context labeled training corpus for NLP Expense & Income Classification
BASE_EXPENSE_SAMPLES = [
    # Food
    ("swiggy food delivery dinner", "Food"),
    ("zomato biryani order lunch", "Food"),
    ("bigbasket weekly groceries fruits vegetables", "Food"),
    ("blinkit milk bread snacks", "Food"),
    ("zepto instant grocery coffee tea", "Food"),
    ("dmart supermarket monthly ration rice dal", "Food"),
    ("hotel saravana bhavan breakfast idli dosa", "Food"),
    ("a2b adyar ananda bhavan sweets snacks", "Food"),
    ("dominos pizza cheese burst dinner", "Food"),
    ("kfc burger fries combo", "Food"),
    ("starbucks cafe coffee latte", "Food"),
    ("restaurant dinner with friends bar", "Food"),
    ("college canteen meals lunch tea", "Food"),
    ("bakery cake pastries biscuits", "Food"),
    ("organic vegetables and chicken meat", "Food"),
    ("mess bill monthly food tiffin", "Food"),

    # Transportation
    ("uber cab ride to office airport", "Transportation"),
    ("ola auto rickshaw local travel", "Transportation"),
    ("rapido bike taxi commute", "Transportation"),
    ("chennai metro cmrl smart card recharge", "Transportation"),
    ("mtc bus ticket daily pass", "Transportation"),
    ("petrol pump hpcl fuel fill up", "Transportation"),
    ("indian oil diesel bike petrol", "Transportation"),
    ("fastag highway toll recharge", "Transportation"),
    ("irctc train ticket booking railway", "Transportation"),
    ("redbus sleeper bus ticket travel", "Transportation"),
    ("indigo flight ticket travel", "Transportation"),
    ("vehicle parking charges mall", "Transportation"),
    ("bike servicing oil change puncture", "Transportation"),
    ("auto fare railway station", "Transportation"),

    # Shopping
    ("amazon online shopping order electronics", "Shopping"),
    ("flipkart mobile phone cover charger", "Shopping"),
    ("myntra dress shirt kurta clothing", "Shopping"),
    ("ajio jeans footwear sneakers", "Shopping"),
    ("meesho home decor accessories", "Shopping"),
    ("decathlon running shoes sportswear", "Shopping"),
    ("reliance trends clothes shopping", "Shopping"),
    ("phoenix marketcity mall shopping", "Shopping"),
    ("electronics headphones mouse keyboard", "Shopping"),
    ("gift watch perfume handbag", "Shopping"),
    ("zudio fashion apparel t-shirt", "Shopping"),
    ("croma appliance mixer grinder", "Shopping"),

    # Education
    ("udemy python machine learning course", "Education"),
    ("coursera certification subscription", "Education"),
    ("college tuition semester exam fee", "Education"),
    ("textbooks notebook pen stationery", "Education"),
    ("nptel exam registration fee", "Education"),
    ("library membership xerox study material", "Education"),
    ("coaching class workshop seminar fee", "Education"),
    ("sapna book house programming books", "Education"),
    ("record notebook lab manual printing", "Education"),
    ("gate preparation study guide", "Education"),

    # Bills and Utilities
    ("tneb electricity eb power bill", "Bills and Utilities"),
    ("bescom electricity bill payment", "Bills and Utilities"),
    ("airtel broadband wifi internet recharge", "Bills and Utilities"),
    ("jio fiber mobile prepaid recharge", "Bills and Utilities"),
    ("act fibernet monthly wifi bill", "Bills and Utilities"),
    ("indane lpg cooking gas cylinder booking", "Bills and Utilities"),
    ("hp gas refill utility bill", "Bills and Utilities"),
    ("water tax metro water bill", "Bills and Utilities"),
    ("tata play dth tv recharge", "Bills and Utilities"),
    ("vi vodafone postpaid mobile bill", "Bills and Utilities"),
    ("aws cloud server domain hosting renewal", "Bills and Utilities"),

    # Healthcare
    ("apollo pharmacy medicines tablets", "Healthcare"),
    ("medplus medical store syrup ointment", "Healthcare"),
    ("1mg online medicine lab test", "Healthcare"),
    ("pharmeasy health checkup blood test", "Healthcare"),
    ("hospital doctor consultation clinic fee", "Healthcare"),
    ("dental clinic tooth checkup cleaning", "Healthcare"),
    ("eye hospital spectacles lenses", "Healthcare"),
    ("annual medical health insurance premium", "Healthcare"),
    ("diagnostic scan x-ray mri report", "Healthcare"),
    ("kauvery hospital medical bill", "Healthcare"),

    # Entertainment
    ("netflix monthly streaming subscription", "Entertainment"),
    ("spotify premium music plan", "Entertainment"),
    ("amazon prime video hotstar disney", "Entertainment"),
    ("bookmyshow pvr cinema movie tickets", "Entertainment"),
    ("inox multiplex popcorn movie night", "Entertainment"),
    ("sathyam cinemas weekend movie", "Entertainment"),
    ("steam playstation gaming purchase", "Entertainment"),
    ("concert event show pass tickets", "Entertainment"),
    ("wonderla amusement theme park", "Entertainment"),
    ("bowling arcade fun zone", "Entertainment"),

    # Housing
    ("monthly house apartment rent payment", "Housing"),
    ("pg hostel room rent accommodation", "Housing"),
    ("society maintenance water charges", "Housing"),
    ("plumber electrician home repair", "Housing"),
    ("urban company home cleaning ac service", "Housing"),
    ("furniture table chair mattress", "Housing"),
    ("security deposit house advance", "Housing"),
    ("kitchen utensils bedsheet curtains", "Housing"),

    # Personal Care
    ("salon haircut grooming beard", "Personal Care"),
    ("naturals spa facial manicure", "Personal Care"),
    ("gym fitness membership monthly fee", "Personal Care"),
    ("nykaa skincare facewash sunscreen", "Personal Care"),
    ("shampoo conditioner soap toothpaste", "Personal Care"),
    ("laundry dry cleaning ironing clothes", "Personal Care"),
    ("yoga pilates wellness studio", "Personal Care"),
    ("perfume grooming kit personal care", "Personal Care"),

    # Other
    ("courier speed post parcel delivery", "Other"),
    ("temple donation charity trust", "Other"),
    ("xerox printout passport photo", "Other"),
    ("birthday gift wedding present", "Other"),
    ("miscellaneous sundry expenses", "Other"),
    ("atm bank service fee charge", "Other"),
    ("pet food vet care supplies", "Other"),
    ("luggage storage locker fee", "Other"),
]

BASE_INCOME_SAMPLES = [
    ("monthly salary tech corp payroll", "Salary"),
    ("internship stipend software company", "Salary"),
    ("annual bonus salary credit", "Salary"),
    ("wages payroll credit bank", "Salary"),
    ("pocket money parents family transfer", "Allowance"),
    ("monthly hostel living allowance", "Allowance"),
    ("home allowance cash from father", "Allowance"),
    ("freelance web design project payment", "Freelance"),
    ("client consulting fee upwork fiverr", "Freelance"),
    ("ui ux project milestone payout", "Freelance"),
    ("merit scholarship college grant", "Scholarship"),
    ("government scholarship education stipend", "Scholarship"),
    ("university fellowship award", "Scholarship"),
    ("cashback reward refund amazon pay", "Other Income"),
    ("bank interest dividend credit", "Other Income"),
    ("prize money hackathon award gift", "Other Income"),
]


def _normalize_text(text: str) -> str:
    """Clean and normalize transaction description for TF-IDF feature extraction."""
    cleaned = (text or "").lower()
    cleaned = re.sub(r"[^a-z0-9\s]", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


class MLService:
    """
    Machine Learning Transaction Auto-Categorizer using TF-IDF N-gram Vectorization
    and Multinomial Naive Bayes with personalized user transaction adaptation.
    """

    _base_expense_pipeline: Optional[Pipeline] = None
    _base_income_pipeline: Optional[Pipeline] = None
    _cached_metrics: Optional[dict] = None

    @staticmethod
    def _build_pipeline() -> Pipeline:
        return Pipeline([
            ("tfidf", TfidfVectorizer(
                ngram_range=(1, 2),
                sublinear_tf=True,
                min_df=1,
                stop_words="english"
            )),
            ("clf", MultinomialNB(alpha=0.25))
        ])

    @classmethod
    def _get_base_pipeline(cls, transaction_type: str = "EXPENSE") -> Pipeline:
        t_type = (transaction_type or "EXPENSE").upper()
        if t_type == Transaction.TYPE_INCOME:
            if cls._base_income_pipeline is None:
                texts = [_normalize_text(t) for t, _ in BASE_INCOME_SAMPLES]
                labels = [lbl for _, lbl in BASE_INCOME_SAMPLES]
                pipe = cls._build_pipeline()
                pipe.fit(texts, labels)
                cls._base_income_pipeline = pipe
            return cls._base_income_pipeline

        if cls._base_expense_pipeline is None:
            texts = [_normalize_text(t) for t, _ in BASE_EXPENSE_SAMPLES]
            labels = [lbl for _, lbl in BASE_EXPENSE_SAMPLES]
            pipe = cls._build_pipeline()
            pipe.fit(texts, labels)
            cls._base_expense_pipeline = pipe
        return cls._base_expense_pipeline

    @classmethod
    def _get_adaptive_pipeline(cls, transaction_type: str, user_id: Optional[int]) -> tuple[Pipeline, int]:
        """
        Combine curated Indian corpus with user's historical labeled transactions
        so predictions adapt to the user's personal merchants and habits.
        """
        t_type = (transaction_type or "EXPENSE").upper()
        base_samples = BASE_INCOME_SAMPLES if t_type == Transaction.TYPE_INCOME else BASE_EXPENSE_SAMPLES

        if not user_id:
            return cls._get_base_pipeline(t_type), 0

        user_txns = Transaction.query.filter(
            Transaction.user_id == user_id,
            Transaction.transaction_type == t_type,
            Transaction.description.isnot(None),
            Transaction.description != ""
        ).order_by(Transaction.id.desc()).limit(250).all()

        user_samples = []
        valid_categories = set(
            Transaction.INCOME_CATEGORIES if t_type == Transaction.TYPE_INCOME else Transaction.EXPENSE_CATEGORIES
        )
        for txn in user_txns:
            norm = _normalize_text(txn.description)
            if norm and len(norm) >= 2 and txn.category in valid_categories:
                # Weight user's own historical categorization higher (x2) for personalization
                user_samples.append((norm, txn.category))
                user_samples.append((norm, txn.category))

        if not user_samples:
            return cls._get_base_pipeline(t_type), 0

        texts = [_normalize_text(t) for t, _ in base_samples] + [t for t, _ in user_samples]
        labels = [lbl for _, lbl in base_samples] + [lbl for _, lbl in user_samples]
        pipe = cls._build_pipeline()
        pipe.fit(texts, labels)
        return pipe, len(user_samples) // 2

    @classmethod
    def predict_category(
        cls,
        description: str,
        transaction_type: str = "EXPENSE",
        user_id: Optional[int] = None
    ) -> dict:
        """
        Predict the most likely category and top-3 probabilities for a description.
        """
        t_type = (transaction_type or "EXPENSE").upper()
        default_cat = "Other Income" if t_type == Transaction.TYPE_INCOME else "Other"
        normalized = _normalize_text(description)

        if not normalized or len(normalized) < 2:
            return {
                "predicted_category": default_cat,
                "confidence": 0.0,
                "top_predictions": [],
                "personalized_samples": 0,
                "model": "TF-IDF + MultinomialNB"
            }

        pipeline, user_count = cls._get_adaptive_pipeline(t_type, user_id)
        proba = pipeline.predict_proba([normalized])[0]
        classes = pipeline.classes_

        ranked = sorted(zip(classes, proba), key=lambda x: x[1], reverse=True)
        top_cat, top_prob = ranked[0]

        # If vocabulary had zero overlap with description, probabilities stay near uniform prior
        if top_prob < 0.16 and t_type == Transaction.TYPE_EXPENSE:
            top_cat = "Other"

        return {
            "predicted_category": str(top_cat),
            "confidence": round(float(top_prob) * 100, 1),
            "top_predictions": [
                {"category": str(c), "confidence": round(float(p) * 100, 1)}
                for c, p in ranked[:3]
            ],
            "personalized_samples": user_count,
            "model": "TF-IDF N-gram + Multinomial Naive Bayes"
        }

    @classmethod
    def get_model_metrics(cls) -> dict:
        """
        Evaluate base NLP classifier using 5-fold Stratified Cross-Validation
        for transparent reporting in the Analytics & Academic Defense dashboard.
        """
        if cls._cached_metrics is not None:
            return cls._cached_metrics

        texts = [_normalize_text(t) for t, _ in BASE_EXPENSE_SAMPLES]
        labels = [lbl for _, lbl in BASE_EXPENSE_SAMPLES]

        pipe = cls._build_pipeline()
        cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
        scores = cross_val_score(pipe, texts, labels, cv=cv, scoring="accuracy")

        # Fit once to inspect vocabulary size
        fitted = cls._get_base_pipeline("EXPENSE")
        vocab_size = len(fitted.named_steps["tfidf"].vocabulary_)

        cls._cached_metrics = {
            "algorithm": "TF-IDF (1,2-gram) + Multinomial Naive Bayes",
            "cv_folds": 5,
            "accuracy_pct": round(float(scores.mean()) * 100, 1),
            "std_dev_pct": round(float(scores.std()) * 100, 1),
            "expense_samples": len(BASE_EXPENSE_SAMPLES),
            "income_samples": len(BASE_INCOME_SAMPLES),
            "expense_classes": len(Transaction.EXPENSE_CATEGORIES),
            "income_classes": len(Transaction.INCOME_CATEGORIES),
            "vocabulary_size": vocab_size
        }
        return cls._cached_metrics
