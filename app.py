from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from uuid import uuid4 as uuid
from sqlalchemy import UUID
from flask_socketio import SocketIO, emit

class Base(DeclarativeBase):
    pass

app = Flask(__name__, template_folder="./templates", static_folder="./static")
socketio = SocketIO(app, cors_allowed_origins="*")
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///app.db'

# Secret key for session management
# In a real app, this should be kept in a .env or in a
# key vault like AWS Secrets Manager, Azure Key Vault, Infisical, etc...
app.config['SECRET_KEY'] = 'f4be30ccd98f6c7a569e7ead66789a08'
db = SQLAlchemy(model_class=Base)

# Database Models

class User(db.Model):
    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, unique=True, nullable=False)
    username: Mapped[str] = mapped_column(unique=True, nullable=False)

### Routes

@app.route('/')
def main() -> str:
    return render_template('login.html')

@app.route('/chat')
def chat() -> str:
    return render_template('chat.html', username=session.get('username'))

### Endpoints

@app.route("/api/login", methods = ['POST'])

def login():
    data = request.get_json()
    username = data['username']

    existing_user = User.query.filter_by(username = username).first()
    if not existing_user:
        new_user = User(id=uuid(), username = username)
        db.session.add(new_user)

        try:
            db.session.commit()
        except:
            db.session.rollback()
    else:
        new_user = existing_user
    
    session['username'] = username
    session['user_id'] =  new_user.id

    return jsonify({"ok": True, "message" : "Created user!"})

### SocketIO Events

@socketio.on('connect')
def handle_connect():
    username = session.get('username')
    if username:
        print(f'{username} connected')
        emit('user_connected', {'username': username}, broadcast=True)

@socketio.on('disconnect')
def handle_disconnect():
    username = session.get('username')
    if username:
        print(f'{username} disconnected')
        emit('user_disconnected', {'username': username}, broadcast=True)

@socketio.on('send_message')
def handle_message(data):
    username = session.get('username')
    message = data.get('message')

    if username and message:
        print(f'{username}: {message}')
        emit('receive_message', {
            'username': username,
            'message': message
        }, broadcast=True)

if __name__ == '__main__':
    db.init_app(app)
    with app.app_context():
        db.create_all()
    socketio.run(app)
