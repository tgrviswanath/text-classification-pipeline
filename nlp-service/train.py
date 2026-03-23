import pickle
import os
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
from datasets import load_dataset
from app.core.preprocess import clean_text

os.makedirs("models", exist_ok=True)

CATEGORIES = {0: "World", 1: "Sports", 2: "Business", 3: "Technology"}


def load_data():
    print("Loading AG News dataset...")
    dataset = load_dataset("ag_news", split="train")
    df = pd.DataFrame({"text": dataset["text"], "label": dataset["label"]})
    # use 10k samples for faster training locally
    df = df.sample(n=10000, random_state=42).reset_index(drop=True)
    df["label_name"] = df["label"].map(CATEGORIES)
    return df


def train():
    df = load_data()
    print("Preprocessing text with spaCy...")
    df["clean"] = df["text"].apply(clean_text)

    label_encoder = LabelEncoder()
    y = label_encoder.fit_transform(df["label_name"])

    X_train, X_test, y_train, y_test = train_test_split(
        df["clean"], y, test_size=0.2, random_state=42
    )

    print("Training SVM classifier...")
    vectorizer = TfidfVectorizer(max_features=10000, ngram_range=(1, 2))
    X_train_vec = vectorizer.fit_transform(X_train)
    X_test_vec = vectorizer.transform(X_test)

    model = LinearSVC(max_iter=1000)
    model.fit(X_train_vec, y_train)

    print("\nEvaluation:")
    print(classification_report(y_test, model.predict(X_test_vec),
                                target_names=label_encoder.classes_))

    pickle.dump(model, open("models/model.pkl", "wb"))
    pickle.dump(vectorizer, open("models/vectorizer.pkl", "wb"))
    pickle.dump(label_encoder, open("models/label_encoder.pkl", "wb"))
    print("Model saved to nlp-service/models/")


if __name__ == "__main__":
    train()
