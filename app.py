import os
import re
from flask import Flask, render_template, request, redirect, url_for, session, flash
from datetime import datetime

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')

# In-memory storage (slop tier: resets on restart)
posts = []
comments = {}  # post_id -> list of comments
reactions = {}  # post_id -> {'like': int, 'heart': int}
next_post_id = 1

# Word blocklist (banger tier: simple filter)
BLOCKLIST = {'spam', 'badword', 'offensive'}

def contains_blocked(text):
    words = set(re.findall(r'\w+', text.lower()))
    return words & BLOCKLIST

@app.route('/', methods=['GET', 'POST'])
def feed():
    global next_post_id
    if request.method == 'POST':
        song = request.form.get('song', '').strip()
        artist = request.form.get('artist', '').strip()
        mood = request.form.get('mood', '').strip()
        content = request.form.get('content', '').strip()
        if not song or not artist:
            flash('Song and artist are required.')
            return redirect(url_for('feed'))
        if contains_blocked(song + ' ' + artist + ' ' + mood + ' ' + content):
            flash('Your post contains blocked words. Please edit.')
            return redirect(url_for('feed'))
        author = session.get('username', 'Anonymous')
        post = {
            'id': next_post_id,
            'author': author,
            'song': song,
            'artist': artist,
            'mood': mood if mood else 'chill',
            'content': content if content else 'No description',
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        posts.insert(0, post)
        comments[next_post_id] = []
        reactions[next_post_id] = {'like': 0, 'heart': 0}
        next_post_id += 1
        return redirect(url_for('feed'))
    return render_template('feed.html', posts=posts, reactions=reactions, comments_count={pid: len(comments.get(pid, [])) for pid in reactions})

@app.route('/posts/<int:post_id>', methods=['GET', 'POST'])
def post_detail(post_id):
    post = next((p for p in posts if p['id'] == post_id), None)
    if not post:
        flash('Post not found.')
        return redirect(url_for('feed'))
    if request.method == 'POST':
        comment_text = request.form.get('comment', '').strip()
        if comment_text:
            if contains_blocked(comment_text):
                flash('Your comment contains blocked words. Please edit.')
                return redirect(url_for('post_detail', post_id=post_id))
            author = session.get('username', 'Anonymous')
            comment = {
                'author': author,
                'text': comment_text,
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            comments.setdefault(post_id, []).append(comment)
        return redirect(url_for('post_detail', post_id=post_id))
    return render_template('post_detail.html', post=post, comments=comments.get(post_id, []), reactions=reactions.get(post_id, {'like': 0, 'heart': 0}))

@app.route('/react/<int:post_id>/<reaction_type>')
def react(post_id, reaction_type):
    if reaction_type not in ('like', 'heart'):
        flash('Invalid reaction.')
        return redirect(url_for('feed'))
    if post_id in reactions:
        reactions[post_id][reaction_type] += 1
    return redirect(request.referrer or url_for('feed'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        if username:
            session['username'] = username
            flash(f'Logged in as {username}')
            return redirect(url_for('feed'))
        else:
            flash('Username cannot be empty.')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('username', None)
    flash('Logged out.')
    return redirect(url_for('feed'))

if __name__ == '__main__':
    app.run(debug=True)
