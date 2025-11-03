from flask import Flask, request, redirect, render_template, session, url_for, jsonify, flash
from transformers import pipeline
import mysql.connector
import bcrypt  # Import bcrypt for hashing
import requests  # Import requests for making API calls

app = Flask(__name__)

app.secret_key = 'zmdb'  # Change this to a random secret key
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg'}

# Database connection function
def get_db_connection():
    conn = mysql.connector.connect(
        host='localhost',
        user='root',  # your MySQL username
        password='',  # your MySQL password
        database='moodmapper'
    )
    return conn

# Load the emotion detection pipeline
emotion_classifier = pipeline('text-classification', model='bhadresh-savani/distilbert-base-uncased-emotion')

# Define emotion-to-genre mapping
emotion_to_genre = {
    'joy': 'happy',
    'sadness': 'sad',
    'anger': 'workout',
    'fear': 'chill',
    'surprise': 'party',
    'love': 'romance',
    'disgust': 'classical'
}

# Recommendations for emotions
recommendations = {
    'joy': 'Keep spreading the positivity!',
    'sadness': 'It’s okay to feel sad sometimes. Take care of yourself.',
    'anger': 'Try to take a deep breath and calm down.',
    'fear': 'Remember, it’s okay to feel scared. Stay strong!',
    'surprise': 'Wow! That sounds exciting!',
    'love': 'Love is in the air! Enjoy the moment.',
    'disgust': 'Stay away from things that make you feel this way.'
}

def get_jamendo_recommendations(genre):
    """Fetch Jamendo recommendations based on the genre."""
    url = "https://api.jamendo.com/v3.0/tracks"
    params = {
        'client_id': 'ea22879e',  # Replace with your Jamendo API client ID
        'format': 'json',
        'limit': 5,
        'tag': genre  # Use the genre from emotion mapping
    }
    response = requests.get(url, params=params)
    if response.status_code == 200:
        return response.json()['results']
    return []

@app.route('/')
def index():
    if not session.get('token_info'):
        return redirect(url_for('login'))

    return render_template('index.html')

@app.route('/analyze', methods=['GET', 'POST'])
def analyze():
    if request.method == 'POST':
        user_text = request.form['text']
        result = emotion_classifier(user_text)
        emotion = result[0]['label']
        recommendation = recommendations.get(emotion, "Stay positive and keep going!")

        # Get genre and Jamendo recommendations
        genre = emotion_to_genre.get(emotion, 'pop')
        jamendo_tracks = get_jamendo_recommendations(genre)
        return jsonify({"jamenod":jamendo_tracks})

        # Prepare tracks for rendering
        # tracks = [{'name': track['name'], 'artist': track['artist']['name'], 'uri': track['shareurl']} for track in jamendo_tracks]

        # return render_template(
        #     'analyze.html',
        #     text=user_text,
        #     emotion=emotion,
        #     recommendation=recommendation,
        #     tracks=tracks
        # )
    return render_template('analyze.html')

# (rest of your Flask app code remains unchanged)

if __name__ == '__main__':
    app.run(debug=True)
