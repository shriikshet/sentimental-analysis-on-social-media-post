from flask import Flask, request, redirect, render_template, session, url_for,jsonify,flash
from transformers import pipeline
import spotipy
from spotipy.oauth2 import SpotifyOAuth
import mysql.connector
import bcrypt  # Import bcrypt for hashing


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


# Spotify API credentials
SPOTIFY_CLIENT_ID = '2bf17eb6282248cd860652b5fa9df04a'
SPOTIFY_CLIENT_SECRET = '4fff4eddf2764c49badc0bee6e419814'
SPOTIFY_REDIRECT_URI = 'http://127.0.0.1:5000/callback'

# Spotify OAuth configuration
sp_oauth = SpotifyOAuth(
    client_id=SPOTIFY_CLIENT_ID,
    client_secret=SPOTIFY_CLIENT_SECRET,
    redirect_uri=SPOTIFY_REDIRECT_URI,
    scope="user-read-recently-played user-top-read"
)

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

def get_spotify_recommendations(genre):
    """Fetch Spotify recommendations based on the genre."""
    sp = spotipy.Spotify(auth=session.get('token_info')['access_token'])
    results = sp.search(q=f'genre:{genre}', type='track', limit=5)
    tracks = []
    for item in results['tracks']['items']:
        tracks.append({
            'name': item['name'],
            'artist': item['artists'][0]['name'],
            'uri': item['uri'],  # Spotify URI for embedding
        })
    return tracks


@app.route('/')
def index():
    if not session.get('token_info'):
        return redirect(url_for('login'))

    return render_template('index.html')

@app.route('/login-spotify')
def loginspotify():
    """Start Spotify login process."""
    auth_url = sp_oauth.get_authorize_url()
    return redirect(auth_url)

@app.route('/callback')
def callback():
    """Handle Spotify callback."""
    code = request.args.get('code')
    token_info = sp_oauth.get_access_token(code)
    session['token_info'] = token_info
    return redirect(url_for('analyze'))

@app.route('/analyze', methods=['GET', 'POST'])
def analyze():
    if request.method == 'POST':
        user_text = request.form['text']
        result = emotion_classifier(user_text)
        emotion = result[0]['label']
        recommendation = recommendations.get(emotion, "Stay positive and keep going!")

        # Get genre and Spotify recommendations
        genre = emotion_to_genre.get(emotion, 'pop')
        spotify_tracks = get_spotify_recommendations(genre)

        return render_template(
            'analyze.html',
            text=user_text,
            emotion=emotion,
            recommendation=recommendation,
            tracks=spotify_tracks
        )
    return render_template('analyze.html')






@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        # username = request.form['username']
        email = request.form['email']
        password = request.form['password']
     

        # Hash the password
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())

        conn = get_db_connection()
        cursor = conn.cursor()

        # Check if the email already exists
        cursor.execute("SELECT email FROM user WHERE email = %s", (email,))
        existing_user = cursor.fetchone()

        if existing_user:
            cursor.close()
            conn.close()
            return render_template('login.html', response='Email already exists!')

        # Insert the new user
        cursor.execute(
            "INSERT INTO user ( email, password) VALUES (%s, %s)",
            ( email, hashed_password)
        )
        conn.commit()
        cursor.close()
        conn.close()
        return render_template('login.html', response='Registration successful!')

    return render_template('register.html')





@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        conn = get_db_connection()
        cursor = conn.cursor()

        # Check the user table
        cursor.execute("SELECT u_id, username, password FROM user WHERE email = %s", (email,))
        user = cursor.fetchone()
        print(user)
        if user and bcrypt.checkpw(password.encode('utf-8'), user[2].encode('utf-8')):
            session['user_id'] = user[0]
            session['username'] = user[1]
          
            flash('User login successful!', 'success')
            cursor.close()
            conn.close()
            return redirect(url_for('index'))

        # If no match is found in any table
        flash('Invalid email or password. Please try again.', 'danger')
        cursor.close()
        conn.close()

    return render_template('login.html')


@app.route('/user_logout')
def user_logout():
    # Remove only the user-related session data
    session.pop('user_id', None)
    session.pop('username', None)

    
    # Flash a logout success message
    flash('You have been logged out successfully.', 'info')
    
    # Redirect to the home page or login page
    return redirect(url_for('index'))


@app.route('/bookmark', methods=['POST'])
def bookmark_track():
    """Bookmark a track."""
    data = request.json
    user_id = session.get('user_id')  # Assume user authentication sets this
    if not user_id:
        return jsonify({'error': 'User not logged in'}), 401
    conn = get_db_connection()
    cursor = conn.cursor()

    query = """
    INSERT INTO bookmarks (u_id, track_name, artist, track_uri)
    VALUES (%s, %s, %s, %s)
    """
    values = (user_id, data['track_name'], data['artist'], data['uri'])

    cursor.execute(query, values)
    conn.commit()
    return jsonify({'message': 'Track bookmarked successfully!'}), 200



@app.route('/bookmarks', methods=['GET'])
def get_bookmarks():
    """Get user's bookmarked tracks."""
    user_id = session.get('user_id')  # Assume user authentication sets this
    if not user_id:
        return jsonify({'error': 'User not logged in'}), 401
    conn = get_db_connection()
    cursor = conn.cursor()

    query = "SELECT track_name, artist, track_uri FROM bookmarks WHERE u_id = %s"
    cursor.execute(query, (user_id,))
    bookmarks = cursor.fetchall()
    return jsonify({'bookmarks': bookmarks}), 200


@app.route('/my-bookmarks')
def my_bookmarks():
    """Render the bookmarks page."""
    user_id = session.get('user_id')  # Assume user authentication sets this
    if not user_id:
        return render_template('error.html', message='Please log in to view bookmarks')
    conn = get_db_connection()
    cursor = conn.cursor()

    query = "SELECT track_name, artist, track_uri,b_id FROM bookmarks WHERE u_id = %s"
    cursor.execute(query, (user_id,))
    bookmarks = cursor.fetchall()
    return render_template('bookmarks.html', bookmarks=bookmarks)



@app.route('/remove-bookmark/<int:bookmark_id>', methods=['DELETE'])
def remove_bookmark(bookmark_id):
    """Remove a bookmark."""
    user_id = session.get('user_id')  # Ensure user authentication
    if not user_id:
        return jsonify({'error': 'User not logged in'}), 401
    
    conn = get_db_connection()
    cursor = conn.cursor()

    query = "DELETE FROM bookmarks WHERE b_id = %s AND u_id = %s"
    cursor.execute(query, (bookmark_id, user_id))
    conn.commit()

    return jsonify({'message': 'Bookmark removed successfully'}), 200




if __name__ == '__main__':
    app.run(debug=True)
