import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, accuracy_score
import joblib

# Load the dataset
def load_data(file_path):
    return pd.read_csv(file_path)

# Preprocess the data
def preprocess_data(df):
    # Encode emotions to numerical labels
    label_encoder = LabelEncoder()
    df['emotion_encoded'] = label_encoder.fit_transform(df['emotion'])
    
    # Split the data into training and testing sets
    X_train, X_test, y_train, y_test = train_test_split(df['text'], df['emotion_encoded'], test_size=0.2, random_state=42)
    
    # Vectorize the text data using TF-IDF
    tfidf_vectorizer = TfidfVectorizer(max_features=5000, stop_words='english')
    X_train_tfidf = tfidf_vectorizer.fit_transform(X_train)
    X_test_tfidf = tfidf_vectorizer.transform(X_test)
    
    return X_train_tfidf, X_test_tfidf, y_train, y_test, label_encoder, tfidf_vectorizer

# Train the model
def train_model(X_train, y_train):
    model = LogisticRegression(max_iter=1000)
    model.fit(X_train, y_train)
    return model

# Evaluate the model
def evaluate_model(model, X_test, y_test, label_encoder):
    y_pred = model.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)
    report = classification_report(y_test, y_pred, target_names=label_encoder.classes_)
    return accuracy, report

# Save the model and encoders
def save_model(model, label_encoder, tfidf_vectorizer, model_path, encoder_path, vectorizer_path):
    joblib.dump(model, model_path)
    joblib.dump(label_encoder, encoder_path)
    joblib.dump(tfidf_vectorizer, vectorizer_path)

# Main function
def main():
    # Paths
    data_path = 'emotional_tweets_dataset.csv'
    model_path = 'emotion_model.pkl'
    encoder_path = 'label_encoder.pkl'
    vectorizer_path = 'tfidf_vectorizer.pkl'
    
    # Load and preprocess data
    df = load_data(data_path)
    X_train, X_test, y_train, y_test, label_encoder, tfidf_vectorizer = preprocess_data(df)
    
    # Train the model
    model = train_model(X_train, y_train)
    
    # Evaluate the model
    accuracy, report = evaluate_model(model, X_test, y_test, label_encoder)
    print(f'Accuracy: {accuracy}\n')
    print(f'Classification Report:\n{report}')
    
    # Save the model and encoders
    save_model(model, label_encoder, tfidf_vectorizer, model_path, encoder_path, vectorizer_path)

if __name__ == "__main__":
    main()
